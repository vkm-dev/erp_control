"""Control-plane records on the admin site (T-070 step 2). Every test is rolled back.

Run: bash deploy/dev.sh test admin.localhost erp_control
"""

from unittest import mock

import frappe

from erp_control import rules
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, getdate, today


def plan(name="T070 Starter", **kw):
    if not frappe.db.exists("Tenant Plan", name):
        frappe.get_doc({"doctype": "Tenant Plan", "plan_name": name, "product": "Mandi", "price_month": 299,
                        "max_users": 5, "max_bills_month": 3000,
                        "features": [{"feature": "offline_bills", "enabled": 1}, {"feature": "reports", "enabled": 1}], **kw}).insert()
    return name


def tenant(slug="t070-sharma", **kw):
    return frappe.get_doc({"doctype": "Tenant", "shop_name": "Sharma Mandi", "slug": slug, "plan": plan(), **kw})  # short code made from the name (T-076)


class ControlCase(IntegrationTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        s = frappe.get_doc("Control Settings")
        s.domain, s.trial_days, s.grace_days, s.daily_signup_cap = "deskanion.com", 30, 7, 20
        s.support_contact = "+91 90000 00000"
        s.save()

    def tearDown(self):
        frappe.set_user("Administrator")
        frappe.db.rollback()
        frappe.clear_document_cache("Control Settings", "Control Settings")


class TestTenant(ControlCase):
    def test_new_trial_shop(self):
        t = tenant(slug="T070-Sharma").insert()
        self.assertEqual(t.name, "t070-sharma")
        self.assertEqual(t.site_name, "t070-sharma.deskanion.com")
        self.assertEqual(t.status, "trial")
        self.assertEqual(getdate(t.trial_ends), getdate(add_days(today(), 30)))

    def test_staging_server_puts_stg_in_front_and_created_shops_keep_their_address(self):
        frappe.conf.erp_control_staging = 1
        try:
            t = tenant(slug="t070-stg").insert()
            self.assertEqual(t.site_name, "stg-t070-stg.deskanion.com")
        finally:
            frappe.conf.pop("erp_control_staging", None)
        t.db_set("provisioned", 1)
        t.reload()
        t.save()
        self.assertEqual(t.site_name, "stg-t070-stg.deskanion.com")  # not moved to the production address

    def test_bad_names_refused_with_plain_words(self):
        for slug, words in (("admin", "reserved"), ("stg-x1", "stg-"), ("a b", "small letters"), ("ab", "small letters")):
            with self.assertRaises(frappe.ValidationError) as caught:
                tenant(slug=slug).insert()
            self.assertIn(words, str(caught.exception), slug)

    def test_same_name_twice_refused(self):
        tenant().insert()
        with self.assertRaises(frappe.DuplicateEntryError):
            tenant().insert()

    def test_short_code_tax_and_feature_rows(self):
        with self.assertRaises(frappe.ValidationError):
            tenant(abbr="sharma mandi").insert()
        self.assertEqual(tenant(abbr="sm").insert().abbr, "SM")
        with self.assertRaises(frappe.ValidationError):
            tenant(slug="t070-taken", abbr="SM").insert()  # typed code of another shop
        with self.assertRaises(frappe.ValidationError):
            tenant(slug="t070-tax", mandi_tax_percent=101).insert()
        with self.assertRaises(frappe.ValidationError):
            tenant(slug="t070-dup", feature_overrides=[{"feature": "returns", "enabled": 1}, {"feature": "returns", "enabled": 0}]).insert()

    def test_address_cannot_change_and_shop_cannot_be_deleted(self):
        t = tenant().insert()
        t.slug = "t070-other"
        t.save()
        self.assertEqual(frappe.db.get_value("Tenant", t.name, "slug"), "t070-sharma")  # set only once
        with self.assertRaises(frappe.PermissionError):
            t.delete()

    def test_what_the_shop_gets(self):
        t = tenant(feature_overrides=[{"feature": "reports", "enabled": 0}, {"feature": "khata_book", "enabled": 1}]).insert()
        features = t.resolved_features()
        self.assertTrue(features["offline_bills"])
        self.assertFalse(features["reports"])
        self.assertTrue(features["khata_book"])
        record = t.tenant_record()
        self.assertEqual(record["status"], "trial")
        self.assertEqual(record["limits"], {"users": 5, "bills_month": 3000})
        self.assertEqual(record["support"], "+91 90000 00000")
        self.assertEqual(record["trial_ends"], str(t.trial_ends))

    def test_only_system_manager_sees_shops(self):
        tenant().insert()
        user = frappe.get_doc({"doctype": "User", "email": "t070-staff@example.invalid", "first_name": "Staff",
                               "send_welcome_email": 0, "user_type": "System User"}).insert()
        for doctype in ("Tenant", "Tenant Plan", "Tenant Payment", "Tenant Action", "Control Settings"):
            self.assertFalse(frappe.has_permission(doctype, "read", user=user.name), doctype)


class TestPlanPaymentLog(ControlCase):
    def test_plan_limits_and_delete_guard(self):
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc({"doctype": "Tenant Plan", "plan_name": "T070 Bad", "product": "Mandi", "max_users": -1}).insert()
        tenant().insert()
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc("Tenant Plan", plan()).delete()

    def test_payment_rules(self):
        t = tenant().insert()
        base = {"doctype": "Tenant Payment", "tenant": t.name, "months": 1, "paid_on": today(), "mode": "UPI", "reference": "UTR123"}
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc({**base, "amount": 0}).insert()
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc({**base, "amount": 299, "reference": ""}).insert()
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc({**base, "amount": 299, "months": 0}).insert()
        frappe.get_doc({**base, "amount": 299, "mode": "Cash", "reference": ""}).insert()  # cash needs no reference
        t.db_set("status", "closed")
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc({**base, "amount": 299}).insert()

    def test_action_log_cannot_be_edited_or_deleted(self):
        log = frappe.get_doc({"doctype": "Tenant Action", "tenant": tenant().insert().name, "action": "create"}).insert()
        self.assertEqual(log.requested_by, "Administrator")
        log.message = "changed by hand"
        with self.assertRaises(frappe.PermissionError):
            log.save()
        with self.assertRaises(frappe.PermissionError):
            log.delete()
        frappe.flags.erp_control_runner = True
        try:
            log.reload()  # the refused save above left this copy stale
            log.status = "done"
            log.save()  # the operations engine may record the result
        finally:
            frappe.flags.erp_control_runner = False

    def test_settings_rules(self):
        s = frappe.get_doc("Control Settings")
        s.domain = "not a domain"
        with self.assertRaises(frappe.ValidationError):
            s.save()
        s = frappe.get_doc("Control Settings")
        s.allow_self_signup, s.signup_plan = 1, None
        with self.assertRaises(frappe.ValidationError):
            s.save()
        s = frappe.get_doc("Control Settings")
        s.allow_self_signup, s.signup_plan = 1, plan()
        with self.assertRaises(frappe.ValidationError):
            s.save()  # a real domain needs the bot-check keys first
        s = frappe.get_doc("Control Settings")
        s.allow_self_signup, s.signup_plan = 1, plan()
        s.turnstile_site_key, s.turnstile_secret = "0x-test-site-key", "0x-test-secret"
        s.save()


class TestStartingPlan(ControlCase):
    def test_free_trial_plan_only_when_the_panel_has_none(self):
        # A fresh admin panel can make a shop at once (no hand-made plan needed); never overwrites.
        from erp_control import setup
        with mock.patch.object(frappe.db, "commit"):
            if frappe.db.count("Tenant Plan"):
                self.assertIsNone(setup.seed())  # plans exist: nothing added or changed
                for name in frappe.get_all("Tenant Plan", pluck="name"):
                    frappe.db.delete("Tenant Feature", {"parent": name})
                frappe.db.delete("Tenant Plan")  # rolled back at the end of the test class
            self.assertEqual(setup.seed(), setup.TRIAL_PLAN)
        p = frappe.get_doc("Tenant Plan", setup.TRIAL_PLAN)
        self.assertTrue(p.enabled and p.is_trial_plan)
        self.assertEqual((p.max_users, p.max_bills_month), (0, 0))
        self.assertEqual({r.feature for r in p.features if r.enabled}, set(rules.FEATURES))


class TestShortCode(ControlCase):
    """T-076 (Q-21): the short code is made from the shop name, unique, changeable until Create."""

    def test_made_from_name_and_numbered_when_taken(self):
        first = tenant(slug="t076-a").insert()
        second = tenant(slug="t076-b").insert()
        third = tenant(slug="t076-c", shop_name="Annapurna").insert()
        self.assertEqual((first.abbr, second.abbr, third.abbr), ("SM", "SM2", "ANNA"))

    def test_can_change_until_created_then_locked(self):
        t = tenant(slug="t076-d").insert()
        t.abbr = "shrm"
        t.save()
        self.assertEqual(t.abbr, "SHRM")
        t.db_set("provisioned", 1)
        t.reload()
        t.abbr = "XY"
        with self.assertRaises(frappe.ValidationError):
            t.save()
        t.reload()
        t.mandi_tax_percent = 5  # other changes still save
        t.save()
        self.assertEqual(t.abbr, "SHRM")

