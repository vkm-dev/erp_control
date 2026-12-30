"""A client shop (ADR-053). Tenant records only: never shop data."""

from decimal import Decimal, InvalidOperation

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, getdate, today

from erp_control import rules


def settings():
    return frappe.get_cached_doc("Control Settings")


def shop_site(slug):
    """The shop's address. The staging server (site config erp_control_staging, set by
    erp.sh admin-site) puts stg- in front, so staging never takes a production address."""
    return rules.site_name(slug, settings().domain, staging=bool(frappe.conf.get("erp_control_staging")))


def duplicate_features(rows):
    seen, dupes = set(), set()
    for row in rows or ():
        (dupes if row.feature in seen else seen).add(row.feature)
    return sorted(dupes)


class Tenant(Document):
    def autoname(self):
        # The record name is the address name; clean it before Frappe names the record (naming runs
        # before validate).
        self.slug = (self.slug or "").strip().lower()
        self.name = self.slug

    def validate(self):
        self.set_special_summary()
        self.slug = (self.slug or "").strip().lower()
        problem = rules.slug_problem(self.slug)
        if problem:
            frappe.throw(_(problem), title=_("Address name"))
        self.set_short_code()
        self.set_number_format()
        self.set_unit_sizes()
        self.set_crate_money()
        if not (self.provisioned and self.site_name):  # a created shop keeps its address
            self.site_name = shop_site(self.slug)
        plan = frappe.get_cached_doc("Tenant Plan", self.plan)
        if not plan.enabled and self.has_value_changed("plan"):
            frappe.throw(_("Plan {0} can no longer be chosen.").format(self.plan))
        if plan.product != self.product:
            frappe.throw(_("Plan {0} is for {1}, not {2}.").format(self.plan, plan.product, self.product))
        if self.status == "trial" and not self.trial_ends:
            self.trial_ends = add_days(today(), int(settings().trial_days or 30))
        try:
            tax = Decimal(str(self.mandi_tax_percent or 0))
        except InvalidOperation:
            tax = Decimal(-1)
        if not Decimal(0) <= tax <= Decimal(100):
            frappe.throw(_("Mandi tax must be between 0 and 100 %."))
        unpaid_pause = self.status == "paused" and self.paused_reason == "unpaid"
        if not self.is_new() and self.has_value_changed("trial_ends") and (self.status in ("trial", "grace") or unpaid_pause):
            # A moved trial end takes effect at once (more free days can lift a pause for non-payment).
            self.status = rules.status_on(today(), self.trial_ends, self.paid_until, int(settings().grace_days or 0))
            self.paused_reason = "unpaid" if self.status == "paused" else None
        dupes = duplicate_features(self.feature_overrides)
        if dupes:
            frappe.throw(_("Each feature only once: {0}").format(", ".join(dupes)))

    def set_short_code(self):
        """Made from the shop name when left empty; unique among clients; can be changed until the
        shop is created (it is then part of the shop's account names, e.g. "Cash - SM")."""
        self.abbr = (self.abbr or "").strip().upper()
        if self.provisioned and not self.is_new() and self.has_value_changed("abbr"):
            frappe.throw(_("The short code cannot change after the shop is created."), title=_("Short code"))
        others = frappe.get_all("Tenant", filters={"name": ["!=", self.name or ""]}, pluck="abbr")
        if not self.abbr:
            self.abbr = rules.short_code(self.shop_name, others)
        if not rules.ABBR_RE.match(self.abbr):
            frappe.throw(_("Short code: 2 to 6 capital letters or digits, e.g. SM."), title=_("Short code"))
        if (self.is_new() or self.has_value_changed("abbr")) and self.abbr in {o.upper() for o in others if o}:
            frappe.throw(_("Short code {0} is used by another shop. Try {1}.").format(
                self.abbr, rules.short_code(self.abbr, others)), title=_("Short code"))

    def set_number_format(self):
        """T-092: bill number format sent to the shop (GST rule: at most 16 characters). Empty code: the short
        code, shortened to fit."""
        from erp_mandi import numbers

        self.number_style = self.number_style or "slash"
        self.number_code = (self.number_code or "").strip().upper() or numbers.default_code(self.abbr, self.number_style)
        problem = numbers.problem(self.number_style, self.number_code)
        if problem:
            frappe.throw(_(problem), title=_("Bill number format"))

    def set_unit_sizes(self):
        """T-095: typical unit sizes and weight-check % for this client (the shop's own values win)."""
        from erp_mandi import units

        try:
            sizes = units.parse_panel_text(self.unit_sizes)
            pct = units.parse_tolerance(self.unit_tolerance)
        except units.UnitError as exc:
            frappe.throw(_(str(exc)), title=_("Unit sizes"))
        self.unit_sizes = "\n".join(f"{k} = {v:f}" for k, v in sizes.items())
        self.unit_tolerance = format(pct, "f") if pct is not None else ""

    def set_crate_money(self):
        """T-110: this client's usual crate price (sold) and crate rent; the shop's own values win."""
        from erp_mandi import charges
        from erp_mandi.cash_sale import CashSaleError

        try:
            price = charges.parse_price(self.crate_price)
            rent = charges.parse_price(self.crate_rent, "Crate rent", "3")
        except CashSaleError as exc:
            frappe.throw(_(str(exc)), title=_("Crates"))
        self.crate_price = format(price, "f") if price else ""
        self.crate_rent = format(rent, "f") if rent else ""

    def amount_bill_config(self):
        """T-111: sent to the shop as site config erp_mandi_amount_bill (Send changes)."""
        modes = {"On: Bill amount and Paid now": "whole", "On: only the amount left": "left", "Off": "off"}
        return {"mode": modes.get(self.amount_bill_mode or "", "whole"), "tax": 1 if self.amount_bill_tax else 0}

    def crates_config(self):
        """Sent to the shop as site config erp_mandi_crates (Send changes)."""
        return {"price": self.crate_price or "", "rent": self.crate_rent or ""}

    def units_config(self):
        """Sent to the shop as site config erp_mandi_units (Send changes)."""
        from erp_mandi import units

        return {"sizes": {k: format(v, "f") for k, v in units.parse_panel_text(self.unit_sizes).items()},
                "tolerance": self.unit_tolerance or ""}

    def number_format(self):
        return {"style": self.number_style or "slash", "code": self.number_code}

    def on_update(self):
        if self.provisioned:
            self.db_set("needs_apply", 1, update_modified=False)  # sent by "Send changes" or the nightly job

    def on_trash(self):
        frappe.throw(_("A shop is never deleted from here. Set its status to closed instead."), frappe.PermissionError)

    # ---- what the shop gets (used by the operations engine, T-070 step 3) ----
    def resolved_features(self):
        plan = frappe.get_cached_doc("Tenant Plan", self.plan)
        return rules.resolve_features([r.as_dict() for r in plan.features], [r.as_dict() for r in self.feature_overrides])

    def tenant_record(self):
        plan = frappe.get_cached_doc("Tenant Plan", self.plan)
        return rules.tenant_record(self.slug, self.plan, self.status, trial_ends=self.trial_ends, paid_until=self.paid_until,
                                   max_users=plan.max_users, max_bills_month=plan.max_bills_month,
                                   support=settings().support_contact)

    def set_special_summary(self):
        """T-077: the discount line of a special price, kept in step with the plan's prices."""
        if not self.special_first_year:
            self.special_later_year = self.special_summary = None  # both prices or none
            return
        price, setup = frappe.db.get_value("Tenant Plan", self.plan, ["price_month", "setup_charge"]) if self.plan else (0, 0)
        self.special_summary = rules.special_summary(price, setup, self.special_first_year, self.special_later_year)
