"""Self sign-up for a free trial (ADR-053, T-070 step 6). Public page: /start on the admin site.

1. request_code(): the trader fills in the shop, passes the Cloudflare Turnstile bot check and gets a
   6-digit code by email. Nothing is created yet; the details wait in the cache for 15 minutes.
2. confirm(): the right code (5 tries) makes the Tenant (source "Self sign-up", status trial, plan from
   Control Settings) and queues "create". First sign-in details are handed over by the platform
   owner (the page says "we will call you"), never emailed.

Protection: on/off switch, bot check, per-IP rate limits, one trial per email and per phone, a daily
cap, codes stored only as a salted hash, no different answer for "already registered" (no probing
which shops exist: a known email is told by email, a known phone is refused only after the code). Guests can do only these two calls; elevated rights are used only to insert the
Tenant and queue its creation after every check has passed (ADR-053).
"""

import contextlib
import hashlib
import hmac
import pickle
import re
import secrets

import frappe
import requests
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import getdate, now_datetime, today

from erp_control import rules
from erp_control.erp_control.doctype.tenant.tenant import shop_site

CODE_MINUTES = 15
CODE_TRIES = 5
TURNSTILE_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
NAME_RE = re.compile(r"\A[^<>{}\[\]\\/@#$%^*=|~`\r\n\t\x00-\x1f\x7f\u0085\u2028\u2029]{2,80}\Z")  # letters of any script, digits, spaces, . , & ' ( ) -
PHONE_RE = re.compile(r"\A[6-9]\d{9}\Z")
EMAIL_RE = re.compile(r"\A[^@\s<>]+@[^@\s<>]+\.[a-z]{2,}\Z")
SORRY = "We could not start a trial with these details. Please call us and we will help."


class SignupRefused(frappe.ValidationError):
    pass


def _settings():
    return frappe.get_cached_doc("Control Settings")


def _refuse(message):
    frappe.throw(_(message), SignupRefused)


def _key(request_id):
    return f"erp_control:signup:{request_id}"


def _hash(code, salt):
    return hashlib.sha256(f"{salt}:{code}".encode()).hexdigest()


def clean_phone(phone):
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    return digits


def abbr_for(shop_name):
    letters = "".join(w[0] for w in re.findall(r"[A-Za-z0-9]+", shop_name or "")).upper()
    return (letters if len(letters) >= 2 else (re.sub(r"[^A-Z0-9]", "", (shop_name or "").upper()) + "SH"))[:6] or "SH"


def check_open():
    s = _settings()
    if not s.allow_self_signup:
        _refuse("Free trials are not open right now. Please call us to start.")
    if not s.signup_plan:
        _refuse(SORRY)
    started = frappe.db.count("Tenant", {"source": "Self sign-up", "creation": [">=", getdate(today())]})
    if started >= int(s.daily_signup_cap or 0):
        _refuse("Today's free trials are all taken. Please try again tomorrow.")
    return s


def verify_turnstile(token):
    s = _settings()
    if s.domain == "localhost":
        return True  # laptop only (Control Settings refuses sign-up on a real domain without keys)
    secret = s.get_password("turnstile_secret", raise_exception=False)
    if not (secret and token):
        return False
    try:
        reply = requests.post(TURNSTILE_URL, data={"secret": secret, "response": token,
                                                   "remoteip": getattr(frappe.local, "request_ip", None) or ""}, timeout=10).json()
    except (requests.RequestException, ValueError):
        return False
    return bool(reply.get("success"))


def registered(d):
    """Is there already a shop for this email or phone? One trial per email and per phone."""
    return bool(frappe.db.exists("Tenant", {"owner_email": d["email"]}) or frappe.db.exists("Tenant", {"owner_phone": d["phone"]}))


def check_details(details, allow_registered=False):
    """Clean and check the form. Returns the cleaned dict; refuses with plain words."""
    d = {k: (details.get(k) or "").strip() for k in ("shop_name", "owner_name", "phone", "email", "city", "slug", "sells")}
    if d["sells"] not in rules.SELLS:
        d["sells"] = "Vegetables and fruits"
    d["email"] = d["email"].lower()
    d["phone"] = clean_phone(d["phone"])
    for field, label in (("shop_name", "Shop name"), ("owner_name", "Your name"), ("city", "City")):
        if not NAME_RE.fullmatch(d[field]):
            _refuse(f"{label}: 2 to 80 letters, without special signs.")
    if not PHONE_RE.match(d["phone"]):
        _refuse("Enter a 10-digit mobile number.")
    if not EMAIL_RE.match(d["email"]) or len(d["email"]) > 120:
        _refuse("Enter a working email address; the code is sent there.")
    d["slug"] = rules.normalise_slug(d["slug"] or d["shop_name"])
    problem = rules.slug_problem(d["slug"])
    taken = frappe.db.exists("Tenant", d["slug"])
    if problem or taken:
        others = rules.suggestions(d["slug"], set(frappe.get_all("Tenant", pluck="name")), d["city"])
        _refuse((problem if problem and not taken else f"{d['slug']} is already taken.") +
                (" Try: " + ", ".join(others) if others else ""))
    if not allow_registered and registered(d):
        _refuse(SORRY)  # one trial per email and per phone; same words as other refusals
    return d


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=60 * 60)
def request_code(shop_name=None, owner_name=None, phone=None, email=None, city=None, slug=None, sells=None, turnstile=None):
    check_open()
    if not verify_turnstile(turnstile):
        _refuse("The robot check did not pass. Please reload the page and try again.")
    # An email or phone that already has a shop gets the same answer as a new one here, so the form
    # cannot be used to find out who is a customer (audit 2026-11-27). The email's owner is told by
    # email instead; a phone already in use is refused only after the code (confirm).
    d = check_details({"shop_name": shop_name, "owner_name": owner_name, "phone": phone, "email": email,
                       "city": city, "slug": slug, "sells": sells}, allow_registered=True)
    known_email = bool(frappe.db.exists("Tenant", {"owner_email": d["email"]}))
    # At most 3 codes an hour to one address, so the form cannot be used to flood someone's inbox.
    sent_key = "erp_control:signup:sent:" + hashlib.sha256(d["email"].encode()).hexdigest()
    sent = int(frappe.cache.get_value(sent_key) or 0)
    if sent >= 3:
        _refuse("Too many codes sent to this email. Please wait an hour or call us.")
    frappe.cache.set_value(sent_key, sent + 1, expires_in_sec=60 * 60)
    code, salt, request_id = f"{secrets.randbelow(10**6):06d}", secrets.token_hex(8), secrets.token_urlsafe(24)
    if known_email:
        # Kept like a real request (wrong codes answer the same), but no code is ever sent for it.
        code = secrets.token_urlsafe(16)
    frappe.cache.set_value(_key(request_id), {**d, "salt": salt, "hash": _hash(code, salt), "tries": 0},
                           expires_in_sec=CODE_MINUTES * 60)
    name, shop = frappe.utils.escape_html(d["owner_name"]), frappe.utils.escape_html(d["shop_name"])
    if known_email:
        subject = "About your free trial request"
        message = (f"<p>Namaste {name},</p><p>Someone asked to start a free trial for {shop} with this email, "
                   "but this email already has a shop with us, so no new trial was started.</p>"
                   "<p>If it was you, please call us and we will help. If not, ignore this email.</p>")
    else:
        subject = f"Your code: {code}"
        message = (f"<p>Namaste {name},</p>"
                   f"<p>Your code to start the free trial for {shop} is "
                   f"<b>{code}</b>. It works for {CODE_MINUTES} minutes.</p>"
                   "<p>If you did not ask for this, ignore this email.</p>")
    try:
        frappe.sendmail(recipients=[d["email"]], subject=subject, delayed=False, message=message)
    except frappe.OutgoingEmailError:
        frappe.cache.delete_value(_key(request_id))
        frappe.log_error(title="Sign-up code email could not be sent")
        _refuse("We could not send the email right now. Please call us and we will start your trial.")
    return {"request": request_id, "minutes": CODE_MINUTES, "address": shop_site(d["slug"])}


@contextlib.contextmanager
def _cache_lock(name, timeout=15, blocking_timeout=10):
    """Serialize concurrent confirms when Redis is reachable."""
    import redis.exceptions

    lock = None
    acquired = False
    try:
        lock = frappe.cache.lock(frappe.cache.make_key(name), timeout=timeout, blocking_timeout=blocking_timeout)
        acquired = bool(lock.acquire(blocking=True))
    except (redis.exceptions.RedisError, AttributeError):
        lock = None
    if lock is not None and not acquired:
        _refuse("Please wait a moment and try again.")
    try:
        yield
    finally:
        if acquired and lock is not None:
            with contextlib.suppress(redis.exceptions.RedisError):
                lock.release()


def _claim(key):
    """Atomically pop `key` from cache so two concurrent confirms cannot both pass."""
    import redis.exceptions

    raw = frappe.cache.make_key(key)
    frappe.local.cache.pop(raw, None)
    try:
        val = frappe.cache.getdel(raw)
    except (redis.exceptions.RedisError, AttributeError):
        val = frappe.cache.get_value(key, use_local_cache=False)
        if val is not None:
            frappe.cache.delete_value(key)
        return val
    return pickle.loads(val) if val is not None else None


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60 * 60)
def confirm(request=None, code=None):
    if not request:
        _refuse("This code has run out. Please start again.")
    key = _key(request)
    with _cache_lock(f"{key}:lock"):
        held = frappe.cache.get_value(key, use_local_cache=False)
        if not held:
            _refuse("This code has run out. Please start again.")
        if not hmac.compare_digest(held["hash"], _hash((code or "").strip(), held["salt"])):
            held["tries"] += 1
            if held["tries"] >= CODE_TRIES:
                frappe.cache.delete_value(key)
                _refuse("Wrong code too many times. Please start again.")
            frappe.cache.set_value(key, held, expires_in_sec=CODE_MINUTES * 60)
            _refuse(f"Wrong code. {CODE_TRIES - held['tries']} tries left.")
        held = _claim(key)
        if not held:
            _refuse("This code has run out. Please start again.")
    _hold_until_saved("erp_control:signup:create")
    s = check_open()
    d = check_details(held)  # checked again: the address or the email may have been taken meanwhile
    return start_trial(d, s)


def _hold_until_saved(name, timeout=15, blocking_timeout=10):
    """Take the sign-up lock and keep it until this request's own commit or rollback, so a second
    confirm with the same email or phone (a different shop name) cannot pass check_details before
    this shop is visible to it (audit 2026-11-28). Released by whichever of commit/rollback comes
    first; the lock's timeout is the backstop. Without Redis, the database unique key on the shop
    address still holds."""
    import redis.exceptions

    try:
        lock = frappe.cache.lock(frappe.cache.make_key(name), timeout=timeout, blocking_timeout=blocking_timeout)
        if not lock.acquire(blocking=True):
            _refuse("Please wait a moment and try again.")
    except (redis.exceptions.RedisError, AttributeError):
        return

    def release():
        with contextlib.suppress(redis.exceptions.RedisError):
            lock.release()

    frappe.db.after_commit.add(release)
    frappe.db.after_rollback.add(release)


def start_trial(d, s):
    user = frappe.session.user
    frappe.set_user("Administrator")  # every check above has passed; a guest cannot insert a Tenant itself
    frappe.db.savepoint("erp_control_signup")
    try:
        t = frappe.get_doc({"doctype": "Tenant", "shop_name": d["shop_name"], "slug": d["slug"], "plan": s.signup_plan,
                            "abbr": abbr_for(d["shop_name"]), "owner_name": d["owner_name"], "owner_phone": d["phone"],
                            "owner_email": d["email"], "city": d["city"], "source": "Self sign-up", "sells": d["sells"],
                            "notes": f"Self sign-up {now_datetime():%Y-%m-%d %H:%M}"}).insert()
        frappe.get_doc({"doctype": "Tenant Action", "tenant": t.name, "action": "signup", "status": "done",
                        "message": "Free trial started from the sign-up page. Call the owner with the sign-in details."}).insert()
        from erp_control import ops
        ops._queue(t.name, "create")
    except frappe.DuplicateEntryError:
        frappe.db.rollback(save_point="erp_control_signup")
        _refuse(f"{d['slug']} is already taken.")
    finally:
        frappe.set_user(user)
    return {"address": t.site_name, "trial_ends": str(t.trial_ends)}
