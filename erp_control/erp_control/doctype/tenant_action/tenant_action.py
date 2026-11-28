"""Log of every action on a shop (ADR-053): who asked, when, what happened. Never edited by hand."""

import frappe
from frappe import _
from frappe.model.document import Document


class TenantAction(Document):
    def validate(self):
        if not self.is_new() and not frappe.flags.erp_control_runner:
            frappe.throw(_("The action log cannot be changed."), frappe.PermissionError)
        if self.is_new():
            self.requested_by = frappe.session.user

    def on_trash(self):
        frappe.throw(_("The action log cannot be deleted."), frappe.PermissionError)
