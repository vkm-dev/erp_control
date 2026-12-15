"""The panel's Developer guide (user request 2026-12-15) and the shared guide engine (erp_core/guide.py).
Pure reads; rolled back.

Run: bash deploy/dev.sh test admin.deskanion.localhost erp_control --module erp_control.tests.test_developer_guide
"""

import re
from pathlib import Path

import frappe
from frappe.tests import IntegrationTestCase

from erp_control import developer_guide
from erp_core import guide

# Shapes of real secrets that must never be in a guide (placeholders like ACCESS_KEY_FROM_F4 are fine).
SECRETS = [
    r"AGE-SECRET-KEY-1[0-9A-Z]{20,}",                 # the backup private key
    r"\bgh[pousr]_[A-Za-z0-9]{30,}",                  # GitHub tokens
    r"xkeysib-[a-f0-9]{20,}",                         # Brevo keys
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----\s*\n[A-Za-z0-9+/=]{40,}",  # a pasted private key (its first line is only named)
    r"(?i)(password|passwd|secret_access_key)\s*[=:]\s*['\"]?(?!\$|@|<|YOUR|NEW_|ACCESS|SECRET|…|\.\.\.)[A-Za-z0-9!#%&*+/=?^_~-]{10,}",
]


class TestDeveloperGuide(IntegrationTestCase):
    def tearDown(self):
        frappe.set_user("Administrator")
        frappe.db.rollback()

    def test_every_chapter_complete(self):
        frappe.set_user("Administrator")
        out = developer_guide.get_guide()
        self.assertGreaterEqual(len(out), 15)
        self.assertEqual(out[0]["slug"], "start-here")
        self.assertEqual(len({c["slug"] for c in out}), len(out))  # one address per chapter
        for c in out:
            self.assertTrue(c["title"].strip(), c["slug"])
            self.assertRegex(c["changed"], r"^\d{4}-\d{2}-\d{2}$", c["slug"])
            self.assertTrue(c["html"].strip(), c["slug"])
            self.assertNotIn("<h1", c["html"], c["slug"])  # the title is the page's; inside, h2 and below
        joined = " ".join(c["title"] for c in out)
        for words in ("Check backups and practise a restore", "K. Backups", "J. Every new version", "Laptop: daily commands",
                      "Load-test shop", "P. The admin panel"):
            self.assertIn(words, joined)

    def test_no_secrets_in_any_chapter(self):
        for path in Path(developer_guide.FOLDER).glob("*.md"):
            text = path.read_text(encoding="utf-8")
            for pattern in SECRETS:
                self.assertIsNone(re.search(pattern, text), f"{path.name}: looks like a secret ({pattern})")

    def test_only_system_manager(self):
        user = frappe.get_doc({"doctype": "User", "email": "guide-t-dg@example.invalid", "first_name": "Guide",
                               "send_welcome_email": 0, "user_type": "System User"}).insert()
        frappe.set_user(user.name)
        with self.assertRaises(frappe.PermissionError):
            developer_guide.get_guide()


class TestGuideEngine(IntegrationTestCase):
    def test_facts_title_and_body(self):
        facts, title, body = guide.parse("<!-- changed: 2026-12-15 · for: Mandi Owner, Mandi Cashier · screen: /app/counter · part: Daily work -->\n"
                                         "# Counter bill\n\nType the items.\n")
        self.assertEqual(facts, {"changed": "2026-12-15", "for": ["Mandi Owner", "Mandi Cashier"], "screen": "/app/counter",
                                 "part": "Daily work"})
        self.assertEqual((title, body), ("Counter bill", "Type the items."))

    def test_chapter_without_title_is_refused(self):
        with self.assertRaises(ValueError):
            guide.parse("<!-- changed: 2026-12-15 -->\nno title here\n")

    def test_roles_choose_chapters(self):
        folder = Path(frappe.get_site_path("private", "guide-test"))
        folder.mkdir(parents=True, exist_ok=True)
        try:
            (folder / "01-all.md").write_text("<!-- changed: 2026-12-15 -->\n# For everyone\n\nx\n")
            (folder / "02-owner.md").write_text("<!-- changed: 2026-12-15 · for: Mandi Owner -->\n# Owner only\n\ny\n")
            names = lambda roles: [c["title"] for c in guide.chapters(folder, roles)]
            self.assertEqual(names(["Mandi Cashier"]), ["For everyone"])
            self.assertEqual(names(["Mandi Owner"]), ["For everyone", "Owner only"])
            self.assertEqual(names(None), ["For everyone", "Owner only"])
            self.assertEqual([c["slug"] for c in guide.chapters(folder)], ["all", "owner"])
        finally:
            for p in folder.glob("*.md"):
                p.unlink()
            folder.rmdir()
