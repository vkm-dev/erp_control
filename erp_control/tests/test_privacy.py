"""Public privacy notice on the admin site (T-079). Rolled back.

Run: bash deploy/dev.sh test admin.localhost erp_control --module erp_control.tests.test_privacy
"""

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import set_request
from frappe.website.serve import get_response

from erp_control.www import privacy


class TestPrivacyPage(IntegrationTestCase):
    def tearDown(self):
        frappe.set_user("Administrator")
        frappe.db.rollback()
        frappe.clear_document_cache("Control Settings", "Control Settings")

    def page(self, path):
        frappe.set_user("Guest")  # public: no sign-in
        set_request(method="GET", path=path)
        response = get_response()
        return response.status_code, response.get_data(as_text=True)

    def test_public_page_with_the_decided_contents(self):
        frappe.set_user("Administrator")
        s = frappe.get_doc("Control Settings")
        s.domain = "deskanion.com"
        s.save()
        status, html = self.page("privacy")
        self.assertEqual(status, 200)
        for words in ("Privacy notice", "Digital Personal Data Protection Act, 2023", "Oracle Cloud, Mumbai",
                      "15 days", "about one year", "Cloudflare", "Brevo", "Google Drive for 14 days", "within 30 days", "support@deskanion.com",
                      "We do not sell data", "We never delete a shop's data on our own"):
            self.assertIn(words, html)
        self.assertIn('name="robots" content="noindex"', html)

    def test_support_contact_phone_or_email(self):
        # Control Settings allows a phone or an email there; an email was printed as "Phone a@b" (2026-12-23).
        frappe.set_user("Administrator")
        s = frappe.get_doc("Control Settings")
        s.domain = "deskanion.com"
        s.support_contact = "help@example.com"
        s.save()
        status, html = self.page("privacy")
        self.assertEqual(status, 200)
        self.assertIn('href="mailto:help@example.com"', html)
        self.assertNotIn("Phone help@example.com", html)
        frappe.set_user("Administrator")
        s.reload()
        s.support_contact = "+91 98765 43210"
        s.save()
        frappe.clear_document_cache("Control Settings", "Control Settings")
        status, html = self.page("privacy")
        self.assertIn('href="tel:+919876543210"', html)

    def test_dev_never_shows_a_real_address(self):
        self.assertEqual(privacy.support_email("localhost"), "support@example.invalid")
        self.assertEqual(privacy.support_email("deskanion.com"), "support@deskanion.com")

    def test_sign_up_page_links_to_it(self):
        frappe.set_user("Administrator")
        s = frappe.get_doc("Control Settings")
        s.allow_self_signup = 1
        if not s.signup_plan:
            self.skipTest("No sign-up plan on this panel")
        s.save()
        status, html = self.page("start")
        self.assertEqual(status, 200)
        self.assertIn('href="/privacy"', html)
