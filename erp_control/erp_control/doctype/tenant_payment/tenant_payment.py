"""A payment a trader made by UPI, bank or cash, recorded by the platform owner (ADR-053, manual in v1).

Submitted payments are history: correct a mistake by cancelling and amending, never by editing.
Submit and cancel recalculate the shop's "paid until" and status (billing.py, T-070 step 5).
"""

from decimal import Decimal

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import fmt_money, getdate, today

from erp_control import billing


class TenantPayment(Document):
    def validate(self):
        if Decimal(str(self.amount or 0)) <= 0:
            frappe.throw(_("Enter the amount received."))
        if not 1 <= int(self.months or 0) <= 36:
            frappe.throw(_("Months paid for: 1 to 36."))
        if self.mode in ("UPI", "Bank transfer") and not (self.reference or "").strip():
            frappe.throw(_("Enter the UPI or bank reference, so the payment can be found later."))
        if frappe.db.get_value("Tenant", self.tenant, "status") == "closed":
            frappe.throw(_("This shop is closed."))
        if getdate(self.paid_on) > getdate(today()):
            frappe.throw(_("Paid on cannot be a future date."))

    def on_submit(self):
        billing.payment_changed(self, f"Payment {self.name} of {fmt_money(self.amount, currency='INR')} for {self.months} month(s) recorded.")

    def on_cancel(self):
        billing.payment_changed(self, f"Payment {self.name} cancelled.")
