"""Starting data for a new admin panel (ADR-053), so a shop can be made right after `erp.sh admin-site`.

Only when the panel has NO plan yet: one "Free trial" plan (every feature on, no limits, price 0),
also chosen as the plan for self sign-up trials (sign-up itself stays off). The decided paid plans
Business and Pro (T-077) are added when missing by name. A fresh panel's first-time wizard is
finished with India / Asia/Kolkata (there is no company on the panel). Everything here is
normal configuration the platform owner edits in the panel afterwards; nothing is ever overwritten.
Runs after install and after every migrate (safe to repeat).
"""

import frappe

from erp_control import brand, rules

TRIAL_PLAN = "Free trial"


REGION = {"language": "English", "country": "India", "timezone": "Asia/Kolkata", "currency": "INR"}


def finish_setup_wizard():
    """A fresh panel site has no use for Frappe's first-time wizard (no company lives here): finish it
    the standard way with India / Asia/Kolkata / English / INR. Never touches a site where it is done."""
    if frappe.is_setup_complete() or "erpnext" in frappe.get_installed_apps():
        return False
    from frappe.desk.page.setup_wizard.setup_wizard import setup_complete

    result = setup_complete(REGION)
    if not frappe.is_setup_complete():
        frappe.log_error("Admin panel: setup wizard not finished", str(result))
        return False
    return True


# T-077, decided by the user 2026-11-29/30 (DEPLOYMENT-LOG Q-19; Business ₹299 from 2026-11-30):
# max_users counts the Owner too.
# User decision 2026-12-01 (T-077): three plans. Starter = Owner + 1 staff, Business = Owner + 3, Pro = Owner + 10.
PAID_PLANS = (
    {"plan_name": "Starter", "price_month": 299, "setup_charge": 2500, "max_users": 2, "max_bills_month": 0},
    {"plan_name": "Business", "price_month": 399, "setup_charge": 2500, "max_users": 4, "max_bills_month": 0},
    {"plan_name": "Pro", "price_month": 499, "setup_charge": 2500, "max_users": 11, "max_bills_month": 0},
)


def ensure_paid_plans():
    """Add the decided paid plans when missing (by name). An existing plan is never changed."""
    made = []
    for row in PAID_PLANS:
        if frappe.db.exists("Tenant Plan", row["plan_name"]):
            continue
        frappe.get_doc({"doctype": "Tenant Plan", "product": rules.PRODUCTS[0], "enabled": 1, "is_trial_plan": 0, **row,
                        "features": [{"feature": key, "enabled": 1} for key in rules.FEATURES]}).insert()
        made.append(row["plan_name"])
    if made:
        frappe.db.commit()
    return made


def seed():
    finish_setup_wizard()
    brand.apply()
    trial = seed_trial_plan()
    ensure_paid_plans()
    return trial


def seed_trial_plan():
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
