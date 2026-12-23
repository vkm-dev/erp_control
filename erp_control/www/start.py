"""Public free-trial sign-up page (T-070 step 6): /start on the admin site. Logic in erp_control/signup.py."""

import frappe

from erp_control import rules

no_cache = 1


def get_context(context):
    s = frappe.get_cached_doc("Control Settings")
    context.no_cache = 1
    context.title = "Start your free trial"
    context.open = bool(s.allow_self_signup and s.signup_plan)
    context.trial_days = int(s.trial_days or 30)
    context.domain = s.domain
    # How a shop address looks on this server ("NAME.deskanion.com"; "stg-NAME…" on staging), for the
    # live preview under Shop address (2026-12-23).
    from erp_control.erp_control.doctype.tenant.tenant import shop_site

    context.site_pattern = shop_site("NAME")
    context.support = s.support_contact or ""
    # The bot check is skipped only on the laptop (domain localhost).
    context.turnstile_key = s.turnstile_site_key if not rules.is_laptop_domain(s.domain) else ""
    return context
