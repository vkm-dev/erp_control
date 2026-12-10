"""Admin panel sign-in page: same look as the shops, own name and line (2026-12-10). Rolled back.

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

    def test_panel_sign_in_says_admin_panel(self):
        frappe.set_user("Guest")
        set_request(method="GET", path="/login")
        html = get_response().get_data(as_text=True)
        self.assertIn('"note": "Sign in to the admin panel."', html)
        self.assertIn("/assets/erp_control/css/login.css", html)
        self.assertIn("/assets/erp_control/js/login_page.js", html)

    def test_same_files_as_the_shops(self):
        shop = APPS / "erp_core" / "erp_core" / "public"
        if not shop.exists():
            self.skipTest("erp_core is not on this bench")
        panel = APPS / "erp_control" / "erp_control" / "public"
        for rel in ("css/login.css", "js/login_page.js"):
            self.assertEqual((panel / rel).read_text(), (shop / rel).read_text(), rel)
