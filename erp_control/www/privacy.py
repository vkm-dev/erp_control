"""Public privacy notice (T-079, DPDP Act 2023): /privacy on the admin site (user decision
2026-11-30). Contents decided in DEPLOYMENT-LOG Q-18; a lawyer reads it once before paid customers."""

import re

import frappe

from erp_control import rules

no_cache = 1
UPDATED = "30 December 2026"  # Google Drive copy: 14 days, as the server keeps it (audit 2026-12-30)


def support_email(domain):
    return f"support@{domain}" if domain and not rules.is_laptop_domain(domain) else "support@example.invalid"


def get_context(context):
    s = frappe.get_cached_doc("Control Settings")
    context.no_cache = 1
    context.title = "Privacy notice"
    context.email = support_email(s.domain)
    # Control Settings calls it "Support phone or email" (2026-12-23: an email was printed as "Phone a@b").
    contact = (s.support_contact or "").strip()
    context.contact_email = contact if "@" in contact else ""
    context.phone = "" if "@" in contact else contact
    context.phone_link = re.sub(r"[^\d+]", "", context.phone)
    context.updated = UPDATED
    return context
