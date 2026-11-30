"""A price plan: limits and features a shop gets (ADR-053)."""

from decimal import Decimal

import frappe
from frappe import _
from frappe.model.document import Document

from erp_control.erp_control.doctype.tenant.tenant import duplicate_features


class TenantPlan(Document):
    def validate(self):
        if Decimal(str(self.price_month or 0)) < 0:
            frappe.throw(_("Price cannot be below zero."))
        if Decimal(str(self.setup_charge or 0)) < 0:
            frappe.throw(_("Setup charge cannot be below zero."))
        for field in ("max_users", "max_bills_month"):
            if (self.get(field) or 0) < 0:
                frappe.throw(_("{0} cannot be below zero (0 means no limit).").format(self.meta.get_label(field)))
        dupes = duplicate_features(self.features)
        if dupes:
            frappe.throw(_("Each feature only once: {0}").format(", ".join(dupes)))

    def on_trash(self):
        if frappe.db.exists("Tenant", {"plan": self.name}):
            frappe.throw(_("Shops use this plan. Untick 'Can be chosen' instead of deleting it."))
