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


def remind(t, left):
    ends = max(filter(None, (rules.as_date(t.trial_ends), rules.as_date(t.paid_until))))
    what = "free trial" if t.status == "trial" else "paid period"
    message = f"Reminder: {left} day{'s' if left > 1 else ''} left in the {what} (ends {formatdate(ends)})."
    if frappe.db.exists("Tenant Action", {"tenant": t.name, "action": "reminder", "message": ["like", message + "%"]}):
        return  # already reminded for this day and end date
    if t.owner_email:
        support = frappe.get_cached_doc("Control Settings").support_contact or ""
        frappe.sendmail(recipients=[t.owner_email], subject=f"{t.shop_name}: {left} day{'s' if left > 1 else ''} left",
                        message=(f"<p>Namaste,</p><p>Your {what} for {frappe.utils.escape_html(t.shop_name)} ends on "
                                 f"{formatdate(ends)}. To keep using the shop, please pay and tell us the UPI reference."
                                 f"</p><p>Help: {frappe.utils.escape_html(support)}</p>"), delayed=True)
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
