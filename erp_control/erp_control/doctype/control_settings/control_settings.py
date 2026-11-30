"""Control plane settings (ADR-053)."""

import re

import frappe
from frappe import _
from frappe.model.document import Document

from erp_control import rules


class ControlSettings(Document):
    def validate(self):
        self.domain = (self.domain or "").strip().lower()
        # "localhost" / "deskanion.localhost" are for the laptop admin site only (shops: NAME.DOMAIN).
        if self.domain != "localhost" and not re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", self.domain):
            frappe.throw(_("Shop domain looks wrong, e.g. deskanion.com."))
        for field, low, high in (("trial_days", 1, 365), ("grace_days", 0, 60), ("daily_signup_cap", 1, 500)):
            if not low <= int(self.get(field) or 0) <= high:
                frappe.throw(_("{0}: {1} to {2}.").format(self.meta.get_label(field), low, high))
        if self.allow_self_signup and not self.signup_plan:
            frappe.throw(_("Choose the plan for new trials before allowing self sign-up."))
        # The bot check is required on a real domain; the laptop (domain localhost) may skip it.
        if self.allow_self_signup and not rules.is_laptop_domain(self.domain) and not (
                self.turnstile_site_key and self.get_password("turnstile_secret", raise_exception=False)):
            frappe.throw(_("Add the Cloudflare Turnstile keys before allowing self sign-up."))
