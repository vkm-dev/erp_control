"""T-077 (user decision 2026-12-01): Business goes from ₹299 to ₹399 (Starter takes ₹299).
Changes the Business plan only while it is still the old ₹299 / 4 sign-ins and no payment was ever
recorded on this panel (user: no paid customer yet). A panel with payments is left alone."""
import frappe


def execute():
    if not frappe.db.exists("Tenant Plan", "Business") or frappe.db.count("Tenant Payment"):
        return
    plan = frappe.db.get_value("Tenant Plan", "Business", ["price_month", "max_users"], as_dict=True)
    if int(plan.price_month or 0) == 299 and int(plan.max_users or 0) == 4:
        frappe.db.set_value("Tenant Plan", "Business", "price_month", 399)
