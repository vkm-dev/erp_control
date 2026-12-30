"""Billing and expiry (ADR-053, T-070 step 5). Manual payments; dates are worked out, never typed.

- "Paid until" is always recalculated from every kept (submitted) payment, so cancelling or amending
  a payment corrects it by itself (rules.paid_until).
- Each night every shop that is not closed is checked: trial or paid -> grace (payment due, keeps
  working) -> paused for non-payment. Reminders go out 7, 3 and 1 days before the end.
- A pause for non-payment is lifted by a payment; a pause made by hand is not.
- Every change is marked "waiting to be sent" and sent to the shop by an Apply action; if another
  action is running, it goes out right after it (ops.run_action) or on the next night.
"""

import frappe
from frappe.utils import formatdate, getdate

from erp_control import rules


def grace_days():
    return int(frappe.get_cached_doc("Control Settings").grace_days or 0)


def kept_payments(tenant):
    return [(p.paid_on, p.months) for p in frappe.get_all(
        "Tenant Payment", filters={"tenant": tenant, "docstatus": 1}, fields=["paid_on", "months"],
        order_by="paid_on asc, creation asc")]


def refresh(tenant, today=None):
    """Work out paid-until and status again. Returns (old status, new status). Closed shops and
    shops paused by hand keep their status."""
    today = getdate(today)
    t = frappe.get_doc("Tenant", tenant, for_update=True)
    paid = rules.paid_until(kept_payments(tenant), t.trial_ends, grace_days())
    old = t.status  # db_set below changes t in place
    status, reason = t.status, t.paused_reason
    if t.status not in ("closed",) and not (t.status == "paused" and t.paused_reason != "unpaid"):
        status = rules.status_on(today, t.trial_ends, paid, grace_days())
        reason = "unpaid" if status == "paused" else None
    changes = {"paid_until": paid, "status": status, "paused_reason": reason}
    before = {"paid_until": rules.as_date(t.paid_until), "status": t.status, "paused_reason": t.paused_reason or None}
    if before != changes:
        if t.provisioned:
            changes["needs_apply"] = 1
        t.db_set(changes, update_modified=False)
    return old, status


def send(tenant):
    """Queue an Apply for a created shop with changes waiting, unless an action is already open
    (that action sends it when it ends)."""
    t = frappe.db.get_value("Tenant", tenant, ["provisioned", "needs_apply", "status"], as_dict=True)
    if not (t and t.provisioned and t.needs_apply) or t.status == "closed":
        return None
    from erp_control import ops
    ops._expire_lost_actions(tenant)
    if frappe.db.exists("Tenant Action", {"tenant": tenant, "status": ["in", ["queued", "running"]]}):
        return None
    return ops._queue(tenant, "apply")


def note(tenant, action, message):
    frappe.get_doc({"doctype": "Tenant Action", "tenant": tenant, "action": action, "status": "done",
                    "message": message}).insert()


STATUS_WORDS = {
    "grace": "Payment due: the shop keeps working for {grace} more days.",
    "paused": "Not paid after the grace days: shop paused. Data is kept; recording a payment opens it again.",
    "active": "Paid: shop active.",
    "trial": "Free trial.",
}


def daily(today=None):
    """Nightly check of every shop that is not closed. One shop's problem never stops the others."""
    today = getdate(today)
    for name in frappe.get_all("Tenant", filters={"status": ["!=", "closed"]}, pluck="name", order_by="name"):
        try:
            check_one(name, today)
            frappe.db.commit()
        except Exception:
            frappe.db.rollback()
            frappe.log_error(title=f"Billing check failed for {name}", message=frappe.get_traceback())


def check_one(name, today):
    old, new = refresh(name, today)
    if new != old:
        note(name, "billing", STATUS_WORDS[new].format(grace=grace_days()))
    t = frappe.get_doc("Tenant", name)
    left = rules.reminder_due(today, t.trial_ends, t.paid_until) if t.status in ("trial", "active") else None
    if left:
        remind(t, left)
    send(name)
    if t.provisioned and t.status != "closed":
        # User 2026-12-29: the Health tab (Last backup, staff, bills, database size) was only refreshed when
        # someone pressed Check health, so it said "never" after nightly backups had run. Now every night,
        # in the background: one slow shop never holds up the others.
        frappe.enqueue("erp_control.billing.health", queue="long", tenant=name, enqueue_after_commit=True)


def health(tenant):
    """Background job: read the shop's health into its Tenant. A shop that cannot answer keeps its old figures."""
    from erp_control import ops

    try:
        ops._health(frappe.get_doc("Tenant", tenant))
        frappe.db.commit()
    except Exception:
        frappe.db.rollback()
        frappe.log_error(title=f"Health check failed for {tenant}", message=frappe.get_traceback())


def remind(t, left):
    ends = max(filter(None, (rules.as_date(t.trial_ends), rules.as_date(t.paid_until))))
    what = "free trial" if t.status == "trial" else "paid period"
    message = f"Reminder: {left} day{'s' if left > 1 else ''} left in the {what} (ends {formatdate(ends)})."
    if frappe.db.exists("Tenant Action", {"tenant": t.name, "action": "reminder", "message": ["like", message + "%"]}):
        return  # already reminded for this day and end date
    if t.owner_email:
        support = frappe.get_cached_doc("Control Settings").support_contact or ""
        # Deskanion email look (erp_core/email_layout.py, 2026-12-11).
        from erp_core import email_layout as mail

        mail.send([t.owner_email], f"{t.shop_name}: {left} day{'s' if left > 1 else ''} left",
                  heading=f"{left} day{'s' if left > 1 else ''} left", greeting="Namaste,",
                  lines=[f"Your {what} for {t.shop_name} ends on {formatdate(ends)}. To keep using the shop, "
                         "please pay and tell us the UPI reference."],
                  after=[f"Help: {support}" if support else None], delayed=True)
        message += " Email queued to the owner."
    else:
        message += " No owner email: call the owner."
    note(t.name, "reminder", message)


# ---------------- payments (called from Tenant Payment) ----------------

def payment_changed(payment, words):
    old, new = refresh(payment.tenant)
    paid = frappe.db.get_value("Tenant", payment.tenant, "paid_until")
    note(payment.tenant, "payment", f"{words} Paid until {formatdate(paid) if paid else 'not set'}; status {new}.")
    send(payment.tenant)


def _kept(tenant, exclude=None, **extra):
    filters = {"tenant": tenant, "docstatus": 1, **extra}
    if exclude:
        filters["name"] = ["!=", exclude]
    return filters


def setup_paid(tenant, exclude=None):
    """Has this shop already paid a one-time setup charge? (a kept payment that carried one, or that
    was worked out from a special price, whose first year includes the setup)"""
    return bool(frappe.db.exists("Tenant Payment", _kept(tenant, exclude, setup_charge=[">", 0]))
                or frappe.db.exists("Tenant Payment", _kept(tenant, exclude, special_price=1)))


def months_paid(tenant, exclude=None):
    return sum(int(m or 0) for m in frappe.get_all("Tenant Payment", filters=_kept(tenant, exclude), pluck="months"))


def due(tenant, months, exclude=None):
    """What a payment of `months` months should be (T-077): {"amount", "setup_charge", "plan", "special"}.
    A shop with a special price pays by it (year 1 / later years); otherwise the plan price, with the
    one-time setup charge on the first payment."""
    t = frappe.db.get_value("Tenant", tenant, ["plan", "special_first_year", "special_later_year"], as_dict=True) or {}
    if t.get("special_first_year"):
        amount = rules.special_due(t.special_first_year, t.special_later_year, months_paid(tenant, exclude), months)
        return {"amount": amount, "setup_charge": 0, "plan": t.plan, "special": 1}
    price, setup = frappe.db.get_value("Tenant Plan", t.plan, ["price_month", "setup_charge"]) if t.get("plan") else (0, 0)
    amount, setup_part = rules.amount_due(price, setup, months, setup_paid(tenant, exclude))
    return {"amount": amount, "setup_charge": setup_part, "plan": t.get("plan"), "special": 0}


@frappe.whitelist()
def amount_due(tenant, months=1):
    """For the payment form: what the plan or special price asks for, so the owner types less and errs less."""
    frappe.only_for("System Manager")
    frappe.get_doc("Tenant", tenant).check_permission("read")
    return due(tenant, max(1, min(36, int(months or 1))))


@frappe.whitelist(methods=["POST"])
def set_special_price(tenant, plan, first_year=None, later_year=None, note=None):
    """The Special price window: the plan, and the final price for year 1 (setup included) and for
    each later year. Empty prices = back to the plan's normal price. Logged on the shop."""
    from decimal import Decimal, InvalidOperation
    from frappe.utils import fmt_money

    frappe.only_for("System Manager")
    t = frappe.get_doc("Tenant", tenant)
    t.check_permission("write")
    if not frappe.db.exists("Tenant Plan", plan):
        frappe.throw("Choose a plan.")

    def money(value, label):
        if value in (None, ""):
            return None
        try:
            number = Decimal(str(value).replace(",", "").strip())
        except InvalidOperation:
            frappe.throw(f"{label}: type an amount in rupees, like 4000.")
        if not number.is_finite() or number <= 0 or number > 10_000_000 or number != number.quantize(Decimal("0.01")):
            frappe.throw(f"{label}: more than 0, at most 2 decimals.")
        return number

    first, later = money(first_year, "First year"), money(later_year, "Each later year")
    note = (note or "").strip()
    if (first is None) != (later is None):
        frappe.throw("Type both prices (first year and each later year), or clear both to use the plan's price.")
    if first is not None and not note:
        frappe.throw("Write why (what was agreed with the shop).")
    if len(note) > 500:
        frappe.throw("Why: at most 500 characters.")
    t.plan = plan
    t.special_first_year, t.special_later_year = first, later
    t.special_note = note if first is not None else None
    t.save()
    if first is None:
        words = f"Special price removed: plan {plan} at its normal price."
    else:
        words = (f"Special price on plan {plan}: first year {fmt_money(first, currency='INR')}, each later year "
                 f"{fmt_money(later, currency='INR')} ({t.special_summary}). Why: {note}")
    note_action(t.name, words)
    return {"summary": t.special_summary}


def note_action(tenant, words):
    note(tenant, "billing", words[:1000])
