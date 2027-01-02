"""Operations engine (ADR-053, T-070 step 3): every panel action on a shop is a logged, queued,
retry-safe job.

- queue_action() locks the Tenant row, refuses a second open action for the same shop, writes a
  Tenant Action (queued) and enqueues run_action() on the `long` queue, all in one transaction.
- run_action() runs fixed steps. Shop steps run in their own process inside the shop
  (erp_control.shop_runner); bench steps (new-site, migrate, backup) run as bench commands.
  Every step is safe to repeat, so a failed action can simply be asked for again.
- Create refuses an address that already exists unless the shop carries this panel's marker, so
  the panel can never take over or overwrite a shop it did not make.
- Nothing here deletes a site, a database or a backup.
"""

import json
import os
import secrets
import subprocess

import frappe
from frappe import _
from frappe.utils import add_to_date, get_bench_path, now_datetime, today
from frappe.utils.password import get_decrypted_password, remove_encrypted_password, set_encrypted_password

from erp_control import rules
from erp_control.shop_runner import MARKER

RESULT = "ERP_CONTROL_RESULT="
STEP_TIMEOUT = 1800  # seconds per step; new-site and migrate are the slow ones
STALE_HOURS = 3  # a 'running' action older than this was lost (worker restart) and may be asked again
LOGINS_FIELD = "initial_logins"  # encrypted (__Auth), never a plain field
ADMIN_FIELD = "shop_admin_password"  # each shop's own Administrator password, encrypted (__Auth)
OWNER_FIELD = "owner_new_password"  # a new Owner password made by the panel, kept until shown once (T-073)


class StepFailed(Exception):
    """A step refused or failed; the message is plain words for the owner of the platform."""


# ---------------- queue ----------------

@frappe.whitelist(methods=["POST"])
def queue_action(tenant, action):
    frappe.only_for("System Manager")
    frappe.get_doc("Tenant", tenant).check_permission("write")
    return _queue(tenant, action)


def _queue(tenant, action):
    """Queue one action (also used by the nightly billing job). Callers check permission."""
    if action not in rules.ACTIONS:
        frappe.throw(_("Unknown action."))
    # Lock the shop's row so two clicks cannot both pass the "nothing running" check (rules §1.1).
    if not frappe.db.get_value("Tenant", tenant, "name", for_update=True):
        frappe.throw(_("Shop not found."))
    doc = frappe.get_doc("Tenant", tenant)
    _expire_lost_actions(tenant)
    if frappe.db.exists("Tenant Action", {"tenant": tenant, "status": ["in", ["queued", "running"]]}):
        frappe.throw(_("Another action for this shop is still running. Wait for it to finish."))
    if doc.status == "closed" and action not in ("health", "backup", "resume", "admin_password"):
        frappe.throw(_("This shop is closed. Resume it first."))
    if action != "create" and not doc.provisioned:
        frappe.throw(_("Create the shop first."))
    if action == "create" and doc.provisioned:
        frappe.throw(_("This shop is already created. Use Apply to send changes."))
    if action == "create" and not rules.valid_owner_email(doc.owner_email):
        # T-073: the Owner is the only sign-in made and gets the set-password link by email.
        frappe.throw(_("Add the owner's email first: the shop's sign-in link is sent there."))
    log = frappe.get_doc({"doctype": "Tenant Action", "tenant": tenant, "action": action, "status": "queued"}).insert()
    frappe.enqueue("erp_control.ops.run_action", queue=action_queue(action), timeout=3 * STEP_TIMEOUT,
                   action_name=log.name, job_id=job_id(log.name), deduplicate=True, enqueue_after_commit=True)
    return log.name


# Create needs the database root password, which only the long worker has (compose.server.yaml);
# Backup is slow. Everything else goes on the short queue, which BOTH workers take, so a
# Send changes does not wait behind every shop's hourly and nightly long jobs (2026-12-03).
LONG_ACTIONS = ("create", "backup")


def action_queue(action):
    return "long" if action in LONG_ACTIONS else "short"


def job_id(action_name):
    return f"erp_control::{action_name}"


STEP_WORDS = {"mark": "Getting the new shop ready", "company": "Setting up the shop's accounts",
              "screens": "Setting up the Mandi screens", "drain_jobs": "Finishing set-up",
              "enable": "Making the Owner sign-in", "apply": "Sending plan, features, Owner email and shop name",
              "health": "Checking the shop", "owner_link": "Sending the set-password link",
              "owner_password": "Setting the new Owner password", "owner_sign_in": "Changing the Owner sign-in email", "admin_password": "Setting the new Administrator password"}


def _show_step(command):
    """What the running action is doing now, for the client page (cache only: no database commit
    in the middle of an action, so a failed step still rolls everything back)."""
    name = frappe.flags.get("erp_control_action")
    if name and command in STEP_WORDS:
        frappe.cache.set_value(f"erp_control_step::{name}", STEP_WORDS[command], expires_in_sec=STALE_HOURS * 3600)


def _expire_lost_actions(tenant):
    cutoff = add_to_date(now_datetime(), hours=-STALE_HOURS)
    lost = frappe.get_all("Tenant Action", filters={"tenant": tenant, "status": "running", "started": ["<", cutoff]}, pluck="name", limit=20)
    # A job can also be lost before it starts (worker restarted or could not load the code).
    lost += frappe.get_all("Tenant Action", filters={"tenant": tenant, "status": "queued", "creation": ["<", cutoff]}, pluck="name", limit=20)
    for name in lost:
        _record(frappe.get_doc("Tenant Action", name), status="failed", finished=now_datetime(),
                message="Stopped without a result (the server restarted?). Ask for the action again.")


# ---------------- run ----------------

def run_action(action_name):
    log = frappe.get_doc("Tenant Action", action_name)
    if log.status != "queued":
        return  # a repeated job: this action already ran or is running
    _record(log, status="running", started=now_datetime())
    frappe.db.commit()
    tenant = frappe.get_doc("Tenant", log.tenant)
    frappe.flags.erp_control_action = log.name
    try:
        message, details = HANDLERS[log.action](tenant)
    except Exception as error:  # recorded below and in the Error Log, never hidden
        frappe.db.rollback()
        text = str(error) if isinstance(error, StepFailed) else f"{type(error).__name__}: {error}"
        log.reload()
        _record(log, status="failed", finished=now_datetime(), message=text[:1000])
        frappe.db.set_value("Tenant", tenant.name, "last_error", f"{log.action}: {text[:300]}", update_modified=False)
        frappe.log_error(title=f"Tenant action {log.action} failed", message=frappe.get_traceback())
    else:
        _record(log, status="done", finished=now_datetime(), message=message, details=json.dumps(details, default=str, indent=1))
        frappe.db.set_value("Tenant", tenant.name, "last_error", None, update_modified=False)
    finally:
        frappe.flags.erp_control_action = None
        frappe.cache.delete_value(f"erp_control_step::{log.name}")
    frappe.db.commit()
    if log.action != "apply" or log.status == "done":
        # A payment or edit that arrived while this ran is sent now (a failed Apply waits for the nightly job).
        from erp_control import billing
        billing.send(tenant.name)
        frappe.db.commit()


def _record(log, **values):
    frappe.flags.erp_control_runner = True
    try:
        log.update(values)
        log.save()
    finally:
        frappe.flags.erp_control_runner = False


# ---------------- talking to shops ----------------

STRIP_ENV = ("DB_ROOT_PASSWORD", "ADMIN_PASSWORD", "ERP_DB_ROOT_PASSWORD", "ERP_ADMIN_PASSWORD", "ERP_CONTROL_SECRET")


def _bench():
    return get_bench_path()


def _child_env(extra=None):
    """Environment for child processes: never pass DB_ROOT_PASSWORD or ADMIN_PASSWORD to shops/bench."""
    env = {k: v for k, v in os.environ.items() if k not in STRIP_ENV}
    env["ERP_BENCH"] = _bench()
    if extra:
        env.update(extra)
    return env


def _tail(result):
    return ((result.stdout or "") + (result.stderr or ""))[-600:].strip()


def shop(site, command, secret=None, **args):
    """Run one shop_runner command inside `site`; returns its JSON result. `secret` goes in the
    environment, never in the arguments."""
    _show_step(command)
    bench = _bench()
    env = _child_env({"ERP_CONTROL_SECRET": secret} if secret else None)
    result = subprocess.run([os.path.join(bench, "env", "bin", "python"), "-m", "erp_control.shop_runner", site, command,
                             json.dumps(args, default=str)], cwd=bench, env=env,
                            capture_output=True, text=True, timeout=STEP_TIMEOUT, stdin=subprocess.DEVNULL)
    lines = [line for line in result.stdout.splitlines() if line.startswith(RESULT)]
    if result.returncode or len(lines) != 1:
        raise StepFailed(f"Step '{command}' did not finish: {_tail(result)}")
    return json.loads(lines[-1][len(RESULT):])


def bench_cmd(*args):
    result = subprocess.run(["bench", *args], cwd=_bench(), env=_child_env(), capture_output=True, text=True,
                            timeout=STEP_TIMEOUT, stdin=subprocess.DEVNULL)
    if result.returncode:
        shown = [a for a in args if not a.startswith("--db-root-password") and not a.startswith("--admin-password")]
        raise StepFailed(f"bench {' '.join(shown[:3])} did not finish: {_tail(result)}")
    return result.stdout


def make_site(site, root, admin, apps, slug=None):
    """bench new-site with both passwords in the environment, not on the command line, where any
    process on the server could read them (erp_control.site_maker). slug: the panel's marker, written with the site."""
    bench = _bench()
    env = _child_env({"ERP_DB_ROOT_PASSWORD": root, "ERP_ADMIN_PASSWORD": admin, **({"ERP_TENANT_SLUG": slug} if slug else {})})
    result = subprocess.run([os.path.join(bench, "env", "bin", "python"), "-m", "erp_control.site_maker", site, *apps],
                            cwd=bench, env=env, capture_output=True, text=True, timeout=STEP_TIMEOUT, stdin=subprocess.DEVNULL)
    if result.returncode:
        raise StepFailed(f"bench new-site {site} did not finish: {_tail(result).replace(root, '***').replace(admin, '***')}")
    return result.stdout


def site_exists(site):
    return os.path.isfile(os.path.join(_bench(), "sites", site, "site_config.json"))


def site_marker(site):
    with open(os.path.join(_bench(), "sites", site, "site_config.json")) as stream:
        return json.load(stream).get(MARKER)


# ---------------- actions ----------------

def _create(t):
    from erp_mandi.shop_setup import POLICY, POLICY_KEY, problems
    site, steps = t.site_name, []
    if site_exists(site):
        if site_marker(site) != t.slug:
            raise StepFailed(f"A shop at {site} already exists on this server and was not made by this panel. Nothing was changed.")
        steps.append("site kept (made earlier by this panel)")
    else:
        root = os.environ.get("DB_ROOT_PASSWORD")
        if not root:
            raise StepFailed("This server cannot create shops yet: the worker has no database root password (Developer guide part G).")
        # Each shop its own Administrator password, kept (encrypted) before the site exists so it
        # cannot be lost if a later step fails.
        admin = new_admin_password()
        set_encrypted_password("Tenant", t.name, admin, ADMIN_FIELD)
        frappe.db.commit()
        make_site(site, root, admin, ("erpnext", "erp_core", "erp_mandi"), slug=t.slug)
        steps.append("site created")
    shop(site, "mark", slug=t.slug, host_name=None if site.endswith(".localhost") else f"https://{site}")
    shop(site, "company", shop_name=t.shop_name, abbr=t.abbr)
    steps.append("company")
    missing = shop(site, "screens", mode="preflight")["missing"]
    if missing:
        raise StepFailed("Shop not ready: " + "; ".join(missing))
    shop(site, "screens", mode="apply")
    bench_cmd("--site", site, "set-config", POLICY_KEY, POLICY)
    bench_cmd("--site", site, "migrate")
    shop(site, "drain_jobs")  # queued Role/Module Profile jobs for this shop only (never other shops)
    left = problems(shop(site, "screens", mode="verify")["state"], "Walk-in", "Local")
    if left:
        raise StepFailed("Mandi screens not set: " + "; ".join(left))
    steps.append("Mandi screens")
    # T-073 (ADR-057): only the Owner is made, with the client's email; staff are added by the Owner
    # on the Staff screen. No passwords are made or kept: the Owner gets a set-password link.
    shop(site, "enable", mandi_tax_percent=t.mandi_tax_percent, sells=rules.sells_key(t.sells),
         owner_email=t.owner_email)
    steps.append("Mandi features and the Owner sign-in")
    if not get_decrypted_password("Tenant", t.name, ADMIN_FIELD, raise_exception=False):
        _admin_password(t)  # site made earlier by this panel, password not kept: make a new one
        steps.append("Administrator password made")
    t.db_set("provisioned", 1, update_modified=False)
    message, details = _apply(t)
    _health(t)
    # Last, so a retried Create (after a failed later step) does not send a second mail first.
    message += " " + _mail_words(shop(site, "owner_link", welcome=1))
    return f"Shop created at {site}. " + message, {"steps": steps, **details}


def _mail_words(result):
    if result.get("sent"):
        return f"Welcome email with a set-password link sent to {result['owner']}."
    return (f"Welcome email NOT sent ({result.get('why')}). Use 'Make new Owner password' and give it "
            "to the owner on a call.")


def _owner_link(t):
    result = shop(t.site_name, "owner_link", owner_email=t.owner_email)
    if not result.get("sent"):
        raise StepFailed(_mail_words(result))
    return f"Set-password link sent again to {result['owner']}. It works once, for 3 days.", {"owner": result["owner"]}


def new_owner_password():
    """Easy to read out on a call: 12 letters/digits in 3 groups, no look-alikes (0/O, 1/l/I)."""
    letters = "abcdefghjkmnpqrstuvwxyzACDEFGHJKLMNPQRSTUVWXYZ23456789"
    raw = "".join(secrets.choice(letters) for _ in range(12))
    return f"{raw[:4]}-{raw[4:8]}-{raw[8:]}"


def _owner_password(t):
    """New Owner password: set in the shop first, then kept (encrypted) until shown once."""
    password = new_owner_password()
    owner = shop(t.site_name, "owner_password", secret=password, owner_email=t.owner_email)["owner"]
    # Kept with the sign-in it was set on: that can differ from the Owner email on the page.
    set_encrypted_password("Tenant", t.name, json.dumps({"owner": owner, "password": password}), OWNER_FIELD)
    return (f"New password set for {owner} and the Owner signed out everywhere. To see it (once): "
            "Owner sign-in → Show new Owner password."), {"owner": owner}


def _owner_sign_in(t):
    """Move the shop's Owner sign-in to the Owner email on this page, when the owner asks for it."""
    if not rules.valid_owner_email(t.owner_email):
        raise StepFailed("Put the owner's new email in Owner email and save first.")
    r = shop(t.site_name, "owner_sign_in", email=t.owner_email)
    if not r["changed"]:
        return f"Nothing to change: the Owner already signs in with {r['owner']}.", r
    words = (f"Owner sign-in changed from {r['old']} to {r['owner']}. The owner was signed out everywhere; "
             "the same password works with the new email.")
    if r["sent"]:
        words += f" A set-password link was sent to {r['owner']}."
    else:
        words += f" No link sent ({r['why']}): use 'Make new Owner password' if they forgot the password."
    return words, r


def _apply(t):
    t.db_set("needs_apply", 0, update_modified=False)  # cleared first: a change during the send sets it again
    features = t.resolved_features()
    config = {**rules.config_for_features(features), "erp_mandi_numbers": t.number_format(),  # T-092
              "erp_mandi_units": t.units_config(), "erp_mandi_crates": t.crates_config(),  # T-110
              "erp_mandi_amount_bill": t.amount_bill_config(),  # T-111
              "erp_mandi_khata_lines": 1 if t.khata_book_day_bills else 0}  # T-104
    result = shop(t.site_name, "apply", tenant=t.tenant_record(), config=config,
                  two_step=t.two_step, owner_email=t.owner_email, shop_name=t.shop_name)
    on = [rules.FEATURES[k][0] for k, v in features.items() if v]
    words = "Plan, features and sign-in settings sent to the shop; they take effect within a minute."
    if result.get("two_step_skipped"):
        words += f" Two-step sign-in NOT switched on: {result['two_step_skipped']}."
    if "shop_name" in result.get("changed", []):
        words += f" Shop name changed to {t.shop_name}: ask the staff to reload their screens."
    if result.get("shop_name_skipped"):
        words += f" Shop name NOT changed in the shop: {result['shop_name_skipped']}."
    words += _number_words(result.get("numbers"))
    return (words, {"status": t.status, "features_on": on, "changed": result["changed"],
                    "two_step_skipped": result.get("two_step_skipped")})


def _number_words(n):
    """T-092: what the shop did with the bill number format, in plain words."""
    if not n:
        return ""
    if n.get("error"):
        return f" Bill number format NOT checked: {n['error']}."
    if n.get("from"):
        return (f" Bill numbers stay like {n['now']} for this year (the shop already has numbers in it);"
                f" the new format starts on {n['from']} ({n['later']}).")
    return f" Bill numbers: {n['now']}."


def _set_status(t, status, words, reason=None):
    t.db_set({"status": status, "paused_reason": reason}, update_modified=False)
    message, details = _apply(t)
    return f"{words} {message}", details


def _pause(t):
    return _set_status(t, "paused", "Shop paused: staff cannot sign in. Data is kept.", reason="manual")


def _resume(t):
    status = rules.status_after_resume(t.trial_ends, t.paid_until, today())
    words = f"Shop resumed ({status})."
    if rules.status_on(today(), t.trial_ends, t.paid_until, settings_grace()) == "paused":
        words += " Payment is overdue: it pauses again tonight unless a payment is recorded or the trial end is moved."
    return _set_status(t, status, words)


def _close(t):
    return _set_status(t, "closed", "Shop closed: staff cannot sign in. Data is kept; deleting a shop is a separate manual step.")


def settings_grace():
    return int(frappe.get_cached_doc("Control Settings").grace_days or 0)


def _health(t):
    h = shop(t.site_name, "health")
    t.db_set({"users_count": h["users_count"], "bills_this_month": h["bills_this_month"], "db_size_mb": h["db_size_mb"],
              "last_sign_in": h["last_sign_in"], "last_backup": h["last_backup"], "health_checked": now_datetime()},
             update_modified=False)
    return "Health checked.", h


def _backup(t):
    bench_cmd("--site", t.site_name, "backup", "--with-files")
    _health(t)
    return ("Backup saved on the server. The nightly backup also copies every shop off the server.",
            {"last_backup": frappe.db.get_value("Tenant", t.name, "last_backup")})


def new_admin_password():
    return secrets.token_urlsafe(18)


def _admin_password(t):
    """New random Administrator password: set in the shop first, then kept. Needs no old password,
    so it also recovers a password that was lost or changed inside the shop."""
    admin = new_admin_password()
    shop(t.site_name, "admin_password", secret=admin)
    set_encrypted_password("Tenant", t.name, admin, ADMIN_FIELD)
    return "New Administrator password set. To see it: Administrator → Show password.", {}


HANDLERS = {"create": _create, "apply": _apply, "pause": _pause, "resume": _resume, "close": _close,
            "health": _health, "backup": _backup, "admin_password": _admin_password,
            "owner_link": _owner_link, "owner_password": _owner_password, "owner_sign_in": _owner_sign_in}


# ---------------- first sign-in details ----------------

@frappe.whitelist(methods=["POST"])
def show_logins(tenant):
    """The shop's first sign-in passwords, for handing over. Shown only to a System Manager and logged."""
    frappe.only_for("System Manager")
    frappe.get_doc("Tenant", tenant).check_permission("write")
    value = get_decrypted_password("Tenant", tenant, LOGINS_FIELD, raise_exception=False)
    if not value:
        frappe.throw(_("No sign-in details are kept for this shop (never made, or already forgotten)."))
    frappe.get_doc({"doctype": "Tenant Action", "tenant": tenant, "action": "logins", "status": "done",
                    "message": "First sign-in details shown"}).insert()
    return json.loads(value)


@frappe.whitelist(methods=["POST"])
def show_admin_password(tenant):
    """The shop's Administrator password, for support work by the platform owner only. Logged."""
    frappe.only_for("System Manager")
    frappe.get_doc("Tenant", tenant).check_permission("write")
    value = get_decrypted_password("Tenant", tenant, ADMIN_FIELD, raise_exception=False)
    if not value:
        frappe.throw(_("No Administrator password is kept for this shop. Use 'Make new Administrator password'."))
    frappe.get_doc({"doctype": "Tenant Action", "tenant": tenant, "action": "logins", "status": "done",
                    "message": "Administrator password shown"}).insert()
    return value


@frappe.whitelist(methods=["POST"])
def show_owner_password(tenant):
    """The new Owner password, shown ONCE (removed as it is read) and logged (T-073)."""
    frappe.only_for("System Manager")
    frappe.get_doc("Tenant", tenant).check_permission("write")
    value = get_decrypted_password("Tenant", tenant, OWNER_FIELD, raise_exception=False)
    if not value:
        frappe.throw(_("No new Owner password is waiting. It is shown only once; make a new one if needed."))
    remove_encrypted_password("Tenant", tenant, OWNER_FIELD)
    frappe.get_doc({"doctype": "Tenant Action", "tenant": tenant, "action": "logins", "status": "done",
                    "message": "New Owner password shown (and removed from the panel)"}).insert()
    try:
        kept = json.loads(value)
    except ValueError:
        kept = None
    if not isinstance(kept, dict):  # kept before 2026-12-03: the password alone
        kept = {"owner": None, "password": value}
    return {"owner": kept.get("owner"), "password": kept.get("password")}


@frappe.whitelist(methods=["POST"])
def forget_logins(tenant):
    """Remove the kept first sign-in passwords once they are handed over."""
    frappe.only_for("System Manager")
    frappe.get_doc("Tenant", tenant).check_permission("write")
    remove_encrypted_password("Tenant", tenant, LOGINS_FIELD)
    frappe.get_doc({"doctype": "Tenant Action", "tenant": tenant, "action": "logins", "status": "done",
                    "message": "First sign-in details forgotten"}).insert()


# ---------------- what the client page shows (T-070 step 4) ----------------

@frappe.whitelist()
def panel_state(tenant):
    """Running action, recent results and whether sign-in details are kept. Counts and words only."""
    frappe.only_for("System Manager")
    frappe.get_doc("Tenant", tenant).check_permission("read")
    # Read only (a GET does not save): a lost 'running' action is just not shown as open; the next
    # queue_action marks it failed.
    cutoff = add_to_date(now_datetime(), hours=-STALE_HOURS)
    recent = frappe.get_all("Tenant Action", filters={"tenant": tenant}, order_by="creation desc", limit=5,
                            fields=["name", "action", "status", "message", "creation", "started", "finished"])
    is_open = lambda r: (r.status == "queued" and r.creation >= cutoff) or (r.status == "running" and r.started and r.started >= cutoff)
    open_action = next((r for r in recent if is_open(r)), None)
    if open_action:
        open_action.update(_progress(open_action))
    return {"open": open_action,
            "recent": recent,
            "has_logins": bool(get_decrypted_password("Tenant", tenant, LOGINS_FIELD, raise_exception=False)),
            "has_admin_password": bool(get_decrypted_password("Tenant", tenant, ADMIN_FIELD, raise_exception=False)),
            "has_owner_password": bool(get_decrypted_password("Tenant", tenant, OWNER_FIELD, raise_exception=False))}


def _progress(action):
    """Seconds so far; while queued, how many jobs are ahead; while running, the step."""
    since = action.started if action.status == "running" else action.creation
    out = {"seconds": max(0, int((now_datetime() - since).total_seconds()))}
    if action.status == "queued":
        try:
            from frappe.utils.background_jobs import get_job
            job = get_job(job_id(action.name))
            position = job.get_position() if job else None
            out["ahead"] = None if position is None else int(position)
        except Exception:  # noqa: BLE001 - progress is a nicety; the page works without it
            out["ahead"] = None
    else:
        out["step"] = frappe.cache.get_value(f"erp_control_step::{action.name}")
    return out


def can_open_panel():
    """Apps-screen tile: only the platform owner's System Managers."""
    return "System Manager" in frappe.get_roles()
