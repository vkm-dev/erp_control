"""Public privacy notice (T-079, DPDP Act 2023): /privacy on the admin site (user decision
2026-11-30). Contents decided in DEPLOYMENT-LOG Q-18; a lawyer reads it once before paid customers."""

import frappe

from erp_control import rules

no_cache = 1
UPDATED = "30 November 2026"


def support_email(domain):
    return f"support@{domain}" if domain and not rules.is_laptop_domain(domain) else "support@example.invalid"


def get_context(context):
    s = frappe.get_cached_doc("Control Settings")
    context.no_cache = 1
    context.title = "Privacy notice"
    context.email = support_email(s.domain)
    context.phone = s.support_contact or ""
    context.updated = UPDATED
    return context
