"""The admin panel shows the Deskanion name and logo, never Frappe (2026-12-10). Rolled back.

Run: bash deploy/dev.sh test admin.deskanion.localhost erp_control --module erp_control.tests.test_brand
"""

from pathlib import Path

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import set_request
from frappe.website.serve import get_response

from erp_control import brand

PUBLIC = Path(__file__).resolve().parents[1] / "public"


class TestPanelBrand(IntegrationTestCase):
    def tearDown(self):
        frappe.set_user("Administrator")
        frappe.db.rollback()
        frappe.clear_cache()

    def _reset(self, **website):
        ws = frappe.get_single("Website Settings")
        for field in ("app_name", "app_logo", "splash_image", "favicon"):
            ws.set(field, website.get(field, ""))
        ws.flags.ignore_mandatory = True
        ws.save()
        frappe.db.set_single_value("System Settings", "app_name", "Frappe")
        frappe.db.set_single_value("Navbar Settings", "app_logo", "")

    def test_files_exist_and_are_clean(self):
        for url in (brand.LOGO, brand.MARK, brand.ICON, brand.FAVICON):
            path = PUBLIC / url.removeprefix("/assets/erp_control/")
            text = path.read_text()
            self.assertIn('aria-label="Deskanion"', text, url)
            self.assertNotIn("c2pa", text, url)  # provenance block stays in the masters only
            self.assertLess(len(text), 2000, url)

    def test_sets_frappe_defaults_and_is_safe_to_repeat(self):
        self._reset(app_name="Frappe", favicon="/assets/frappe/images/frappe-favicon.svg")
        brand.apply()
        ws = frappe.get_single("Website Settings")
        self.assertEqual((ws.app_name, ws.app_logo, ws.splash_image, ws.favicon),
                         (brand.NAME, brand.MARK, brand.LOGO, brand.FAVICON))
        self.assertEqual(frappe.db.get_single_value("System Settings", "app_name"), brand.NAME)
        self.assertEqual(frappe.db.get_single_value("Navbar Settings", "app_logo"), brand.MARK)
        self.assertEqual(brand.apply(), [])

    def test_keeps_a_choice_made_in_the_panel(self):
        self._reset(app_name="Our Panel", app_logo="/files/own.png")
        changed = brand.apply()
        ws = frappe.get_single("Website Settings")
        self.assertEqual((ws.app_name, ws.app_logo), ("Our Panel", "/files/own.png"))
        self.assertNotIn("Website Settings.app_name", changed)
        self.assertIn("Website Settings.favicon", changed)

    def test_app_tile_uses_our_icon(self):
        tiles = frappe.get_hooks("add_to_apps_screen", app_name="erp_control")
        self.assertEqual(tiles[0]["logo"], brand.ICON)

    def test_public_pages_show_the_logo(self):
        for path in ("/start", "/privacy"):
            frappe.set_user("Guest")
            set_request(method="GET", path=path)
            html = get_response().get_data(as_text=True)
            self.assertIn(brand.LOGO, html, path)
            self.assertIn(brand.FAVICON, html, path)
            self.assertNotIn("/images/mark.svg", html, path)
