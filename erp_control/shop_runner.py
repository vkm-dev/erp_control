"""Runs ONE fixed command inside ONE shop site, in its own process (ADR-053, T-070 step 3).

The control plane never opens a shop's database from the admin site's process. The operations
engine (erp_control/ops.py) starts:

    env/bin/python -m erp_control.shop_runner SITE COMMAND '<json args>'

and reads the single line `ERP_CONTROL_RESULT=<json>` it prints. Commands are a fixed list; each is
safe to run again. Results carry counts and settings only, never shop data (names, amounts).
"""

import json
import os
import sys

MARKER = "erp_control_tenant"  # set on every shop the panel made; Create refuses other shops


def _company(args):
    from erp_mandi.shop_setup import create_company
    create_company(args["shop_name"], args["abbr"])
    return {"done": "company"}


def _screens(args):
    from erp_mandi.shop_setup import screen_settings
    return screen_settings(args["mode"], args.get("customer_group", "Walk-in"), args.get("territory", "Local"))


def _enable(args):
    import frappe
    from erp_mandi.shop_setup import enable
    tax = args.get("mandi_tax_percent")
    enable(frappe.local.site, None if tax is None else str(tax), args.get("sells"), args.get("owner_email"))
    return {"done": "enable"}


def _passwords(args):
    import frappe
    from erp_mandi.shop_setup import set_passwords
    return {"lines": set_passwords(frappe.local.site)}


def _apply(args):
    """Write the tenant record, feature switches and two-step sign-in. Config writes are file-locked."""
    import frappe
    from frappe.installer import update_site_config
    changed = []
    wanted = {"erp_tenant": args["tenant"], **args["config"]}
    for key, value in wanted.items():
        if frappe.conf.get(key) != value:
            update_site_config(key, value)
            changed.append(key)
    from erp_mandi.shop_setup import PLACEHOLDER_DOMAIN, can_send_email, owner_user, set_owner_email
    skipped = None
    if args.get("owner_email"):
        try:  # placeholder only; never a real address. Pause/resume also run Apply: never fail it here
            set_owner_email(frappe.local.site, args["owner_email"])
        except ValueError as error:
            skipped = f"Owner email not used: {error}"
    two_step = 1 if args.get("two_step") else 0
    current = 1 if frappe.db.get_single_value("System Settings", "enable_two_factor_auth") else 0
    if two_step and not current:
        # Two-step emails the Owner a code / QR at its first sign-in. Switching it ON without a real
        # Owner email or a way to send mail would lock the Owner out (audit 2026-11-28). Two-step that
        # is already on is never switched off here: an Owner using an authenticator app needs no
        # email, and a broken mail setting must not quietly weaken sign-in (ADR-046).
        owner = owner_user(frappe.local.site) or ""
        if not owner or owner.endswith(PLACEHOLDER_DOMAIN):
            skipped = skipped or "no real Owner email (add it on the client and send changes again)"
            two_step = 0
        elif not can_send_email():
            skipped = "this server cannot send email yet (server.env SMTP_*, then erp.sh deploy)"
            two_step = 0
    if current != two_step:
        frappe.db.set_single_value("System Settings", "enable_two_factor_auth", two_step)
        changed.append("two_step")
    frappe.db.commit()
    name_skipped = None
    try:  # after the commit: a failed rename must never undo the plan/status sent above
        renamed, name_skipped = _rename_shop(args.get("shop_name"))
        if renamed:
            frappe.db.commit()
            changed.append("shop_name")
    except Exception as error:  # noqa: BLE001 - reported to the panel, never fails Pause/Resume
        frappe.db.rollback()
        name_skipped = str(error)[:200]
    frappe.clear_cache()
    numbers = None
    try:  # T-092: switch the bill number format now if the shop has no number in its current one yet
        for key in ("erp_mandi_numbers",):  # the format written to the file just above
            if key in wanted:
                frappe.local.conf[key] = wanted[key]
        from erp_mandi.numbers import _on, after_panel_change
        if _on():
            numbers = after_panel_change()
            frappe.db.commit()
    except Exception as error:  # noqa: BLE001 - reported to the panel, never fails Pause/Resume
        frappe.db.rollback()
        numbers = {"error": str(error)[:200]}
    return {"changed": changed, "two_step_skipped": skipped, "shop_name_skipped": name_skipped, "numbers": numbers}


def _owner_email(args):
    import frappe
    from erp_mandi.shop_setup import set_owner_email
    try:
        owner = set_owner_email(frappe.local.site, args.get("email"))
    except ValueError as error:
        raise RuntimeError(str(error)) from None
    frappe.db.commit()
    return {"owner": owner}


def _move_owner_email(email):
    """The Owner email on the client page may not have reached the shop yet (shop made without it,
    or changes not sent). Move the placeholder first, or a password / link goes to a sign-in with
    no mailbox (2026-12-03). An address used by another user is never touched from outside."""
    import frappe
    from erp_mandi.shop_setup import set_owner_email
    if email:
        try:
            set_owner_email(frappe.local.site, email)
        except ValueError:
            pass  # the result names the real sign-in


def _rename_shop(new_name):
    """Shop name changed on the client page → rename the shop's Company (2026-12-03). ERPNext renames
    every link to it; account and store names use the short code, which never changes. The shop's
    tab/sign-in name follows only where it still is the old name (the shop's own choice is kept).
    Returns (renamed, why not)."""
    import frappe
    new_name = (new_name or "").strip()
    names = frappe.get_all("Company", pluck="name")
    if not new_name or names == [new_name]:
        return False, None
    if len(names) != 1:
        return False, "this shop has more than one company"
    old = names[0]
    if frappe.db.exists("Company", new_name):
        return False, f"a company named {new_name} already exists"
    from frappe.model.rename_doc import get_link_fields, rename_doc, update_link_field_values
    rename_doc("Company", old, new_name, show_alert=False, ignore_permissions=True)
    for doctype, fields in (("Website Settings", ("app_name", "footer_powered")), ("System Settings", ("app_name",))):
        for field in fields:
            if frappe.db.get_single_value(doctype, field) == old:
                frappe.db.set_single_value(doctype, field, new_name)
    if frappe.db.get_default("app_name") == old:  # System Settings keeps a copy among the defaults
        frappe.db.set_default("app_name", new_name)
    frappe.db.commit()
    # A bill being saved during the rename can wait on its locks and then commit with the old name.
    # Sweep once more a few seconds later so no row is left pointing at a Company that is gone.
    import time
    time.sleep(5)
    update_link_field_values(get_link_fields("Company"), old, new_name, "Company")
    return True, None


def _owner_link(args):
    """Email the Owner a set-password link (welcome mail at Create, or "send again" from the panel,
    T-073). The link is never returned or logged; only whether a mail was queued."""
    import frappe
    from erp_mandi.shop_setup import can_send_email
    from erp_mandi.staff import owner_user, send_set_password_link
    _move_owner_email(args.get("owner_email"))
    owner = owner_user()
    if not owner:
        raise RuntimeError("This shop has no Owner sign-in.")
    if not can_send_email():
        return {"owner": owner, "sent": False, "why": "this server cannot send email yet"}
    sent = send_set_password_link(owner, welcome=bool(args.get("welcome")))
    frappe.db.commit()
    return {"owner": owner, "sent": sent, "why": None if sent else "the Owner has no real email"}


def _owner_password(args):
    """Set a new Owner password given in the environment (ERP_CONTROL_SECRET, never the command
    line) and sign the Owner out everywhere. For an Owner whose mail does not arrive (T-073)."""
    import frappe
    from frappe.sessions import clear_sessions
    from frappe.utils.password import update_password
    from erp_mandi.staff import owner_user
    secret = os.environ.get("ERP_CONTROL_SECRET") or ""
    if len(secret) < 12:
        raise RuntimeError("No new password was given.")
    _move_owner_email(args.get("owner_email"))
    owner = owner_user()
    if not owner:
        raise RuntimeError("This shop has no Owner sign-in.")
    update_password(owner, secret)
    clear_sessions(user=owner, force=True)
    frappe.db.commit()
    return {"owner": owner}


def _owner_sign_in(args):
    """Change the Owner's sign-in email when the owner asks (2026-12-03), also after they have signed
    in. Frappe's rename keeps everything with the person: password, bills and records they made, Who
    did what rows; it signs them out everywhere. Then a set-password link goes to the new address
    (the old password also still works with the new email, so a mail that does not arrive locks
    nobody out). Refused if another person in the shop already uses the address."""
    import frappe
    from frappe.model.rename_doc import rename_doc
    from frappe.utils import validate_email_address
    from erp_mandi import audit
    from erp_mandi.shop_setup import PLACEHOLDER_DOMAIN, can_send_email
    from erp_mandi.staff import owner_user, send_set_password_link
    email = (args.get("email") or "").strip().lower()
    if not validate_email_address(email) or email.endswith(PLACEHOLDER_DOMAIN):
        raise RuntimeError(f"{email or 'The new email'} is not a valid address.")
    old = owner_user()
    if not old:
        raise RuntimeError("This shop has no Owner sign-in.")
    if old == email:
        return {"old": old, "owner": email, "changed": False, "sent": False, "why": "already this email"}
    from erp_mandi.shop_setup import enabled_owners
    owners = enabled_owners()
    if len(owners) > 1:  # never guess which person to rename
        raise RuntimeError(f"This shop has more than one Owner sign-in ({', '.join(sorted(owners))}). "
                           "Nothing was changed; ask support to sort it out on the server.")
    if frappe.db.exists("User", email):
        raise RuntimeError(f"{email} already signs in to this shop as another person. Nothing was changed.")
    rename_doc("User", old, email, show_alert=False, ignore_permissions=True)
    audit.record(audit.OWNER_SIGN_IN, details=f"Owner sign-in changed from {old} to {email} by Deskanion support, "
                                              "at the owner's request. Signed out everywhere.")
    frappe.db.commit()
    sent, why = False, None
    if not can_send_email():
        why = "this server cannot send email yet"
    else:
        sent = send_set_password_link(email)
        why = None if sent else "the new address cannot get mail"
        frappe.db.commit()
    return {"old": old, "owner": email, "changed": True, "sent": sent, "why": why}


def _health(args):
    import datetime
    import glob

    import frappe
    from erp_core.tenant import month_range
    today = frappe.utils.getdate()
    start, end = month_range(today)
    staff = {"enabled": 1, "user_type": "System User", "name": ["not in", ["Administrator", "Guest"]]}
    newest = frappe.get_all("User", filters={**staff, "last_login": ["is", "set"]}, fields=["last_login"],
                            order_by="last_login desc", limit=1)
    last_login = newest[0].last_login if newest else None
    size = frappe.db.sql("select sum(data_length + index_length) from information_schema.tables where table_schema = %s",
                         frappe.conf.db_name)[0][0] or 0
    backup = frappe.conf.get("erp_last_backup")
    files = sorted(glob.glob(frappe.get_site_path("private", "backups", "*-database*.sql.gz")), key=os.path.getmtime)
    if files:
        # File times are UTC instants; show them in the shop's own time zone (Asia/Kolkata).
        utc = datetime.datetime.fromtimestamp(os.path.getmtime(files[-1]), datetime.timezone.utc).replace(tzinfo=None)
        newest = frappe.utils.convert_utc_to_system_timezone(utc).replace(tzinfo=None).isoformat(sep=" ", timespec="seconds")
        backup = max(filter(None, [backup, newest]))
    return {"users_count": frappe.db.count("User", staff),
            "bills_this_month": frappe.db.count("Sales Invoice", {"docstatus": 1, "is_return": 0, "posting_date": ["between", [start, end]]}),
            "last_sign_in": str(last_login) if last_login else None,
            "db_size_mb": round(float(size) / 1048576, 1),
            "last_backup": backup}


def _admin_password(args):
    """Set the shop's Administrator password. The password comes in the environment
    (ERP_CONTROL_SECRET), never on the command line where other processes could read it."""
    import frappe
    from frappe.utils.password import update_password
    secret = os.environ.get("ERP_CONTROL_SECRET") or ""
    if len(secret) < 16:
        raise RuntimeError("No new password was given.")
    update_password("Administrator", secret)
    frappe.db.commit()
    return {"done": "admin_password"}


def _mark(args):
    import frappe
    from frappe.installer import update_site_config
    if frappe.conf.get(MARKER) not in (None, args["slug"]):
        raise RuntimeError("This address belongs to another shop record.")
    if frappe.conf.get(MARKER) != args["slug"]:
        update_site_config(MARKER, args["slug"])
    if args.get("host_name") and frappe.conf.get("host_name") != args["host_name"]:
        update_site_config("host_name", args["host_name"])
    return {"done": "mark"}


def _drain_jobs(args):
    import frappe
    from erp_mandi.shop_setup import drain_site_jobs
    return {"ran": drain_site_jobs(frappe.local.site)}


COMMANDS = {"company": _company, "screens": _screens, "enable": _enable, "passwords": _passwords,
            "apply": _apply, "health": _health, "mark": _mark, "drain_jobs": _drain_jobs, "owner_email": _owner_email,
            "admin_password": _admin_password, "owner_link": _owner_link, "owner_password": _owner_password,
            "owner_sign_in": _owner_sign_in}


def main(site, command, raw):
    import frappe
    if command not in COMMANDS:
        raise SystemExit(f"Unknown command {command}")
    os.chdir(os.path.join(os.environ.get("ERP_BENCH") or _bench(), "sites"))
    frappe.init(site, sites_path=".")
    frappe.connect()
    try:
        frappe.set_user("Administrator")
        result = COMMANDS[command](json.loads(raw or "{}"))
    finally:
        frappe.destroy()
    print("ERP_CONTROL_RESULT=" + json.dumps(result, default=str))


def _bench():
    here = os.path.abspath(os.path.dirname(__file__))
    return os.path.abspath(os.path.join(here, "..", "..", ".."))  # apps/erp_control/erp_control -> bench


if __name__ == "__main__":
    main(*sys.argv[1:4])
