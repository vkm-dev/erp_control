"""The panel's Rules page (user request 2026-11-30). Pure reads; rolled back.

Run: bash deploy/dev.sh test admin.localhost erp_control --module erp_control.tests.test_platform_rules
"""

import frappe
from frappe.tests import IntegrationTestCase

from erp_control import platform_rules


class TestRulesPage(IntegrationTestCase):
    def tearDown(self):
        frappe.set_user("Administrator")
        frappe.db.rollback()

    def test_every_rule_complete_and_numbers_from_settings(self):
        frappe.set_user("Administrator")
        out = platform_rules.get_rules()
        self.assertGreaterEqual(len(out), 6)
        text = []
        for section in out:
            self.assertTrue(section["rules"])
            for r in section["rules"]:
                self.assertTrue(all(r[k].strip() for k in ("rule", "why", "example", "source")), r)
                text.append(" ".join(r.values()))
        joined = " ".join(text)
        self.assertNotIn("{", joined)  # every placeholder filled
        s = frappe.get_cached_doc("Control Settings")
        self.assertIn(f"Free trial: {int(s.trial_days or 30)} days", joined)
        for words in ("never delete a shop's data on our own", "Open-source licences", "No password is ever sent by email",
                      "One look for every screen", "Every email we send has one look"):
            self.assertIn(words, joined)

    def test_only_system_manager(self):
        user = frappe.get_doc({"doctype": "User", "email": "rules-t076@example.invalid", "first_name": "Rules",
                               "send_welcome_email": 0, "user_type": "System User"}).insert()
        frappe.set_user(user.name)
        with self.assertRaises(frappe.PermissionError):
            platform_rules.get_rules()

    def test_page_and_sidebar_link_exist(self):
        frappe.set_user("Administrator")
        self.assertTrue(frappe.db.exists("Page", "platform-rules"))
        self.assertEqual(frappe.get_all("Has Role", filters={"parent": "platform-rules", "parenttype": "Page"}, pluck="role"),
                         ["System Manager"])
