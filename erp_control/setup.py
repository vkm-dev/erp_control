"""Starting data for a new admin panel (ADR-053), so a shop can be made right after `erp.sh admin-site`.

Only when the panel has NO plan yet: one "Free trial" plan (every feature on, no limits, price 0),
also chosen as the plan for self sign-up trials (sign-up itself stays off). Everything here is
normal configuration the platform owner edits in the panel afterwards; nothing is ever overwritten.
Runs after install and after every migrate (safe to repeat).
"""

import frappe

from erp_control import rules

TRIAL_PLAN = "Free trial"


def seed():
    if frappe.db.count("Tenant Plan"):
        return None
    frappe.get_doc({
        "doctype": "Tenant Plan", "plan_name": TRIAL_PLAN, "product": rules.PRODUCTS[0], "enabled": 1,
        "is_trial_plan": 1, "price_month": 0, "max_users": 0, "max_bills_month": 0,
        "features": [{"feature": key, "enabled": 1} for key in rules.FEATURES],
    }).insert()
    if not frappe.db.get_single_value("Control Settings", "signup_plan"):
        frappe.db.set_single_value("Control Settings", "signup_plan", TRIAL_PLAN)
    frappe.db.commit()
    return TRIAL_PLAN
