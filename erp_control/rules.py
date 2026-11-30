"""Pure control-plane rules (ADR-051, ADR-053). No database; unit-tested in tests/test_rules.py.

- Shop names (slugs): unique across every product, small letters/digits/dashes, reserved words blocked.
- Feature catalogue: the switches a plan may turn on or off. Each one is an existing,
  server-enforced site-config key in the shop (erp_mandi); the panel only flips it.
- The `erp_tenant` record that erp_core/tenant.py enforces in each shop.
"""

import calendar
import datetime
import re

PRODUCTS = ("Mandi",)  # School and Kirana come later (ADR-051)
STATUSES = ("trial", "active", "grace", "paused", "closed")
SLUG_RE = re.compile(r"\A[a-z0-9](?:[a-z0-9]|-(?!-)){1,38}[a-z0-9]\Z")
# Never usable as a shop address. Keep in step with RESERVED in erp-platform deploy/server/erp.sh.
RESERVED = frozenset("""www api admin app apps mail smtp imap pop ftp login logout signup signin auth
    account accounts billing pay payment payments static assets cdn media files status health help
    support docs blog news shop shops store test stg staging dev deskanion root system""".split())
STAGING_PREFIX = "stg-"

# key -> (label, site-config key, value meaning "on"). Anything else in the shop means off.
# Selling, khata (credit), payments, rates and truck arrival are always on: a Mandi shop needs them.
FEATURES = {
    "offline_bills": ("Offline cash and UPI bills", "erp_mandi_offline_policy", "mandi-offline-cash-v1"),
    "khata_book": ("Khata book entry", "erp_mandi_khata_book_policy", "mandi-khata-book-v1"),
    "statement_share": ("Share statement links with customers", "erp_mandi_statement_share_policy", "mandi-statement-share-draft-v1"),
    "returns": ("Bill returns", "erp_mandi_returns_policy", "mandi-returns-draft-v1"),
    "refunds": ("Refunds to customers", "erp_mandi_refund_policy", "mandi-refund-draft-v1"),
    "stock_adjustment": ("Stock wastage and corrections", "erp_mandi_stock_adjustment_policy", "mandi-stock-adjustment-draft-v1"),
    "reports": ("Reports", "erp_mandi_reports_policy", "mandi-reports-draft-v1"),
}
OFF = "off"


def normalise_slug(text):
    """Suggest a slug from a shop name: 'Sharma Fruits, Jaipur' -> 'sharma-fruits-jaipur'."""
    slug = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return re.sub(r"-{2,}", "-", slug)[:40].strip("-")


def slug_problem(slug):
    """Plain reason why a slug cannot be used, or None when it is fine."""
    if not slug:
        return "Enter a shop address name."
    if not SLUG_RE.match(slug):
        return "Use 3 to 40 small letters, digits or single dashes, starting and ending with a letter or digit (e.g. sharma-jaipur)."
    if slug in RESERVED:
        return f"'{slug}' is a reserved word. Add the city or trade, e.g. {slug}-jaipur."
    if slug.startswith(STAGING_PREFIX):
        return "Names starting with 'stg-' are kept for test copies."
    return None


def suggestions(slug, taken, city=None):
    """Free alternatives for a taken or reserved slug, most readable first."""
    base = normalise_slug(slug) or "shop"
    options = [f"{base}-{normalise_slug(city)}"] if city and normalise_slug(city) else []
    options += [f"{base}-mandi", f"{base}-traders"] + [f"{base}-{n}" for n in range(2, 6)]
    taken = set(taken)
    return [s for s in dict.fromkeys(options) if s not in taken and not slug_problem(s)][:3]


ABBR_RE = re.compile(r"\A[A-Z0-9]{2,6}\Z")


def short_code(shop_name, taken=()):
    """The shop's short code (ERPNext company abbreviation, e.g. "Stores - SM"), made from the shop
    name (T-076, DEPLOYMENT-LOG Q-21): first letters of the words ("Sharma Mandi" -> SM); one word ->
    its first letters ("Annapurna" -> ANNA). Taken -> a number is added (SM2, SM3...). 2-6 capitals
    or digits."""
    words = re.findall(r"[A-Za-z0-9]+", shop_name or "")
    code = "".join(w[0] for w in words).upper()
    if len(code) < 2:
        code = "".join(words).upper()[:4]
    code = (code + "SH")[:6] if len(code) < 2 else code[:6]
    taken = {t.upper() for t in taken if t}
    if code not in taken:
        return code
    for n in range(2, 10000):
        tail = str(n)
        candidate = code[:6 - len(tail)] + tail
        if candidate not in taken:
            return candidate
    raise ValueError("no free short code")


def site_name(slug, domain, staging=False):
    return f"{STAGING_PREFIX if staging else ''}{slug}.{domain}"


def resolve_features(plan_rows, override_rows=()):
    """Plan features, then per-client overrides; unknown keys are ignored. Returns {key: bool}."""
    result = {key: False for key in FEATURES}
    for rows in (plan_rows, override_rows):
        for row in rows or ():
            key = row.get("feature")
            if key in FEATURES:
                result[key] = bool(row.get("enabled"))
    return result


def config_for_features(features):
    """Site-config values to write on the shop for these features."""
    return {FEATURES[key][1]: (FEATURES[key][2] if on else OFF) for key, on in features.items() if key in FEATURES}


def tenant_record(slug, plan, status, trial_ends=None, paid_until=None, max_users=None, max_bills_month=None, support=None):
    """The `erp_tenant` site-config value that erp_core/tenant.py reads in the shop."""
    if status not in STATUSES:
        raise ValueError(f"Unknown status {status!r}")
    limits = {k: int(v) for k, v in (("users", max_users), ("bills_month", max_bills_month)) if v and int(v) > 0}
    record = {"slug": slug, "plan": plan, "status": status, "limits": limits}
    for key, value in (("trial_ends", trial_ends), ("paid_until", paid_until), ("support", support)):
        if value:
            record[key] = str(value)
    return record


ACTIONS = ("create", "apply", "pause", "resume", "close", "health", "backup", "admin_password",
           "owner_link", "owner_password")
REMINDER_DAYS = (7, 3, 1)  # days before the trial or paid period ends


def as_date(value):
    if value in (None, ""):
        return None
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, datetime.date):
        return value
    return datetime.date.fromisoformat(str(value)[:10])


def months_after(start, months):
    """Last day covered when `months` months start on `start`: 1 Feb + 1 -> 28 Feb; 31 Jan + 1 -> 28 Feb.
    Counting from the first covered day keeps month ends from drifting (Feb 28 -> Mar 31, not Mar 28)."""
    index = start.month - 1 + months
    year, month = start.year + index // 12, index % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    end = start.replace(year=year, month=month, day=day)
    # Same day next month is the first day NOT covered, unless the month was too short to have that day.
    return end - datetime.timedelta(days=1) if day == start.day else end


def paid_until(payments, trial_ends, grace_days):
    """'Paid until' from every kept payment, oldest first: [(paid_on, months), ...].

    Paid before the trial or paid period ran out (or within the grace days after it): the new months
    follow on without a gap, so paying early never loses days. Paid later than that: the months
    start on the day paid."""
    covered, trial = None, as_date(trial_ends)
    grace = datetime.timedelta(days=int(grace_days or 0))
    for paid_on, months in sorted((as_date(day), int(months)) for day, months in payments):
        last = covered or trial
        start = last + datetime.timedelta(days=1) if last and paid_on <= last + grace else paid_on
        covered = months_after(start, months)
    return covered


def status_on(today, trial_ends, paid_until, grace_days):
    """What an unpaused shop's status should be today: trial, active, grace or paused (unpaid)."""
    today, trial, paid = as_date(today), as_date(trial_ends), as_date(paid_until)
    ends = max(filter(None, (trial, paid)), default=None)
    if not ends:
        return "trial"
    if today <= ends:
        return "active" if paid and today <= paid else "trial"
    if today <= ends + datetime.timedelta(days=int(grace_days or 0)):
        return "grace"
    return "paused"


def reminder_due(today, trial_ends, paid_until):
    """Days left when today is a reminder day (7, 3 or 1 before the end), else None."""
    ends = max(filter(None, (as_date(trial_ends), as_date(paid_until))), default=None)
    left = (ends - as_date(today)).days if ends else None
    return left if left in REMINDER_DAYS else None


def status_after_resume(trial_ends, paid_until, today):
    """Status a paused shop gets back: paid -> active; still in trial -> trial; otherwise grace
    (works, with a reminder; billing in T-070 step 5 decides what happens next)."""
    def on_or_after(value):
        return bool(value) and str(value) >= str(today)
    if on_or_after(paid_until):
        return "active"
    if on_or_after(trial_ends):
        return "trial"
    return "grace"


# What the shop sells (Tenant "Sells") -> erp_mandi.starter_items key (T-071).
SELLS = {"Vegetables and fruits": "both", "Vegetables only": "vegetables", "Fruits only": "fruits"}


def sells_key(label):
    """Panel/sign-up label -> 'both' / 'vegetables' / 'fruits'; empty or unknown = both."""
    return SELLS.get(str(label or "").strip(), "both")


OWNER_EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def valid_owner_email(email):
    """Create needs a real-looking Owner email (T-073): the set-password link is sent there.
    Placeholders (*.example.invalid) are refused."""
    email = (email or "").strip().lower()
    return bool(OWNER_EMAIL_RE.fullmatch(email)) and not email.endswith(".invalid")
