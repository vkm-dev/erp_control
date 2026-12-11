"""Admin panel public pages: the shops' look (one shared kit in erp_core), the panel's own name, logo and
line (2026-12-10; shared kit 2026-12-11). Rolled back.

Run: bash deploy/dev.sh test admin.deskanion.localhost erp_control --module erp_control.tests.test_login_page
"""

from pathlib import Path

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import set_request
from frappe.website.serve import get_response

APPS = Path(__file__).resolve().parents[3]  # frappe-bench/apps


class TestLoginPage(IntegrationTestCase):
    def tearDown(self):
        frappe.set_user("Administrator")
        frappe.db.rollback()

    def page(self, path):
        frappe.set_user("Guest")
        set_request(method="GET", path=path)
        return get_response().get_data(as_text=True)

    def test_panel_sign_in_says_admin_panel(self):
        html = self.page("/login")
        self.assertIn('"note": "Sign in to the admin panel."', html)
        self.assertIn('"logo": "/assets/erp_control/images/brand/deskanion-logo.svg"', html)

    def test_uses_the_shared_kit_not_a_copy(self):
        html = self.page("/login")
        self.assertIn("/assets/erp_core/css/deskanion.css", html)
        self.assertIn("/assets/erp_core/js/deskanion_web.js", html)
        panel = APPS / "erp_control" / "erp_control" / "public"
        for rel in ("css/login.css", "js/login_page.js"):
            self.assertFalse((panel / rel).exists(), rel)

    def test_error_page_gets_the_logo_tag_once(self):
        html = self.page("/no-such-page-xyz")
        self.assertEqual(html.count('id="erp-login-brand"'), 1)
