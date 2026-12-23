"""Admin panel screens and emails after the UI review (2026-12-11). Rolled back; sends no email.

Run: bash deploy/dev.sh test admin.deskanion.localhost erp_control --module erp_control.tests.test_panel_ui
"""

import json
from pathlib import Path

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import set_request
from frappe.website.serve import get_response

APP = Path(__file__).resolve().parents[1]  # erp_control/erp_control
CARDS = {"Shops Open": "Open shops", "Shops On Free Trial": "On free trial",
         "Shops Payment Due": "Payment due", "Shops Paused": "Paused"}


class TestPanelUi(IntegrationTestCase):
    def tearDown(self):
        frappe.set_user("Administrator")
        frappe.db.rollback()
        frappe.clear_cache()

    def test_shops_desk_count_cards(self):
        for name in CARDS:
            card = frappe.get_doc("Number Card", name)
            self.assertEqual((card.type, card.document_type), ("Document Type", "Tenant"), name)
        ws = frappe.get_doc("Workspace", "Shops")
        rows = {r.number_card_name: r.label for r in ws.number_cards}
        self.assertEqual(rows, CARDS)
        # Frappe finds a card's block by the row's label: a block naming the card itself stays empty.
        blocks = [b["data"]["number_card_name"] for b in json.loads(ws.content) if b["type"] == "number_card"]
        self.assertEqual(sorted(blocks), sorted(CARDS.values()))

    def test_card_counts_follow_status(self):
        filters = {n: json.loads(frappe.db.get_value("Number Card", n, "filters_json")) for n in CARDS}
        self.assertIn("paused", json.dumps(filters["Shops Paused"]))
        self.assertIn("trial", json.dumps(filters["Shops On Free Trial"]))
        # "Open shops" leaves out paused and closed ones.
        self.assertEqual(filters["Shops Open"], [["Tenant", "status", "not in", ["paused", "closed"]]])

    def test_needs_attention_counts(self):
        # 2026-12-23: Problem / Not sent to shop / Running now / Trial ends in 7 days, instead of repeating
        # the Payment due and Paused cards as shortcuts.
        ws = frappe.get_doc("Workspace", "Shops")
        cuts = {s.label: s for s in ws.shortcuts}
        for label in ("Problem", "Not sent to shop", "Running now", "Trial ends in 7 days", "Trials not paid", "New sign-ups"):
            self.assertIn(label, cuts)
        self.assertNotIn("Payment due", cuts)
        blocks = {b["data"].get("shortcut_name") for b in json.loads(ws.content) if b["type"] == "shortcut"}
        self.assertTrue({"Problem", "Not sent to shop", "Running now", "Trial ends in 7 days"} <= blocks)
        listed = lambda label: frappe.get_all(cuts[label].link_to, filters=json.loads(cuts[label].stats_filter), pluck="name")
        shop = frappe.get_all("Tenant", filters={"provisioned": 1, "status": ["!=", "closed"]}, pluck="name", limit=1)
        if not shop:
            self.skipTest("No made shop on this panel")
        frappe.db.set_value("Tenant", shop[0], {"last_error": None, "needs_apply": 0, "status": "active",
                                                "trial_ends": frappe.utils.add_days(frappe.utils.today(), 30)},
                            update_modified=False)
        for label in ("Problem", "Not sent to shop", "Trial ends in 7 days"):
            self.assertNotIn(shop[0], listed(label), label)
        frappe.db.set_value("Tenant", shop[0], {"last_error": "apply: test", "needs_apply": 1, "status": "trial",
                                                "trial_ends": frappe.utils.add_days(frappe.utils.today(), 3)},
                            update_modified=False)
        for label in ("Problem", "Not sent to shop", "Trial ends in 7 days"):
            self.assertIn(shop[0], listed(label), label)

    def test_plain_words_for_every_stored_value(self):
        # 2026-12-23: lists, filters and pages show words, not "owner_password" / "done" / "slash".
        js = (APP / "public" / "js" / "panel_words.js").read_text()
        self.assertIn("/assets/erp_control/js/panel_words.js", " ".join(frappe.get_hooks("app_include_js")))

        def block(name):
            start = js.index(f"w.{name} = {{")
            return js[start:js.index("};", start)]

        for doctype, field, name in (("Tenant Action", "action", "ACTION"), ("Tenant Action", "status", "RESULT"),
                                     ("Tenant", "number_style", "NUMBER_STYLE"), ("Tenant", "paused_reason", "PAUSED_REASON")):
            words = block(name)
            for value in filter(None, frappe.get_meta(doctype).get_field(field).options.split("\n")):
                self.assertRegex(words, rf"\b{value}:", f"{doctype}.{field} = {value} has no plain word")
        from erp_control import boot, rules

        info = frappe._dict()
        boot.boot_session(info)
        self.assertEqual(set(info.erp_panel_features), set(rules.FEATURES))
        options = set(frappe.get_meta("Tenant Feature").get_field("feature").options.split("\n"))
        self.assertEqual(options, set(rules.FEATURES))

    def test_action_log_list_columns(self):
        meta = frappe.get_meta("Tenant Action")
        self.assertEqual(meta.title_field, "tenant")
        self.assertEqual([f.fieldname for f in meta.fields if f.in_list_view], ["action", "started", "message"])

    def test_clients_list_tabs_and_flags(self):
        # 2026-12-23: tabs All / Free trial / Paid / Payment due / Paused / Problem; Problem and Not sent flags.
        js = (APP / "erp_control" / "doctype" / "tenant" / "tenant_list.js").read_text()
        for value in frappe.get_meta("Tenant").get_field("status").options.split("\n"):
            self.assertRegex(js, rf"\b{value}: \[", f"status {value} has no plain word in the list")
        for needed in ('"last_error", "is", "set"', "hide_name_column: true", '"needs_apply"', '"paused_reason"'):
            self.assertIn(needed, js)

    def test_payments_list_columns(self):
        # 2026-12-23: shop (title), amount, date, paid by, reference; button "Record payment".
        meta = frappe.get_meta("Tenant Payment")
        self.assertEqual(meta.title_field, "tenant")
        self.assertEqual([f.fieldname for f in meta.fields if f.in_list_view], ["amount", "paid_on", "mode", "reference"])
        js = (APP / "erp_control" / "doctype" / "tenant_payment" / "tenant_payment_list.js").read_text()
        self.assertIn('"Record payment"', js)

    def test_panel_loads_kit_then_its_own_css(self):
        files = [f.split("?")[0] for f in frappe.get_hooks("app_include_css")]
        self.assertLess(files.index("/assets/erp_core/css/deskanion.css"),
                        files.index("/assets/erp_control/css/panel.css"))

    def test_rules_page_has_no_inline_styles(self):
        js = (APP / "erp_control" / "page" / "platform_rules" / "platform_rules.js").read_text()
        self.assertNotIn("<style", js)
        self.assertNotIn("style=", js)

    def test_reset_email_uses_the_shared_look(self):
        # The panel does not install erp_core; template_apps + erp_control.emails read its files.
        html = frappe.get_template("templates/emails/password_reset.html").render(
            {"link": "https://x.example.invalid/update-password?key=k", "first_name": "Asha", "expiry_minutes": 1440})
        self.assertIn("Set a new password", html)
        self.assertIn("for 1 day", html)
        self.assertIn("erp_core", frappe.get_hooks("template_apps"))
        self.assertIn('embed="assets/erp_core/images/brand/deskanion-email-logo.png"', html)  # Deskanion logo on top

    def test_reset_email_subject_on_the_panel(self):
        from unittest import mock

        from erp_core.user_mail import DeskanionUser

        frappe.db.set_single_value("Website Settings", "app_name", "Deskanion")
        frappe.db.set_single_value("System Settings", "reset_password_template", None)
        frappe.clear_cache()
        user = frappe.get_doc("User", "Administrator")
        self.assertIsInstance(user, DeskanionUser)  # erp_core's class, through erp_control's hook
        with mock.patch.object(DeskanionUser, "send_login_mail") as send:
            user.password_reset_mail("https://x.example.invalid/update-password?key=k")
        self.assertEqual(send.call_args.args[0], "Set a new password for Deskanion")

    def test_start_page_closed_words(self):
        frappe.db.set_single_value("Control Settings", "allow_self_signup", 0)
        frappe.db.set_single_value("Control Settings", "support_contact", "+91 90000 00000")
        frappe.clear_cache()
        frappe.set_user("Guest")
        set_request(method="GET", path="/start")
        html = get_response().get_data(as_text=True)
        self.assertIn("Free trials are not open right now", html)
        self.assertIn("Call +91 90000 00000 and we will start your shop.", html)
        self.assertNotIn("<style", html.split("<body", 1)[1])
