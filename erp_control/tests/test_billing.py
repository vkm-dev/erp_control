"""Billing and expiry (T-070 step 5), with fixed dates. Every test is rolled back.

Run: bash deploy/dev.sh test admin.localhost erp_control --module erp_control.tests.test_billing
"""

import datetime
from unittest import mock

import frappe

from erp_control import billing
from erp_control.tests.test_doctypes import ControlCase, tenant

D = datetime.date
TRIAL = D(2026, 12, 26)


def made(slug="t070-bill", **kw):
    t = tenant(slug=slug, trial_ends=TRIAL, owner_email="owner@t070.example.invalid", **kw).insert()
    t.db_set({"provisioned": 1, "needs_apply": 0}, update_modified=False)
    return t.name


def pay(name, paid_on, months=1, submit=True):
    p = frappe.get_doc({"doctype": "Tenant Payment", "tenant": name, "amount": 299, "months": months, "paid_on": paid_on,
                        "mode": "UPI", "reference": "UTR-T070"}).insert()
    if submit:
        p.submit()
    return p


def shop(name):
    return frappe.db.get_value("Tenant", name, ["status", "paused_reason", "paid_until", "needs_apply"], as_dict=True)


def notes(name, action):
    return frappe.get_all("Tenant Action", filters={"tenant": name, "action": action}, pluck="message", order_by="creation")


class BillingCase(ControlCase):
    def setUp(self):
        super().setUp()
        self.enqueue = mock.patch.object(frappe, "enqueue").start()
        self.sendmail = mock.patch.object(frappe, "sendmail").start()
        # Fixed "today" for billing, and payments dated up to then are allowed.
        self.today = D(2026, 12, 20)
        mock.patch("erp_control.billing.getdate", side_effect=lambda d=None: frappe.utils.getdate(d) if d else self.today).start()
        mock.patch("erp_control.erp_control.doctype.tenant_payment.tenant_payment.today", side_effect=lambda: str(self.today)).start()
        self.addCleanup(mock.patch.stopall)

    def night(self, day):
        with mock.patch.object(frappe.db, "commit"):
            billing.daily(day)


class TestPayments(BillingCase):
    def test_payment_sets_paid_until_and_is_sent(self):
        name = made()
        pay(name, D(2026, 12, 20))
        s = shop(name)
        self.assertEqual((s.paid_until, s.status), (D(2027, 1, 26), "active"))
        self.assertEqual(frappe.db.get_value("Tenant Action", {"tenant": name, "action": "apply"}, "status"), "queued")
        self.assertIn("Paid until", notes(name, "payment")[0])

    def test_cancel_recalculates(self):
        name = made()
        first = pay(name, D(2026, 12, 19))
        pay(name, D(2026, 12, 20), months=2)
        self.assertEqual(shop(name).paid_until, D(2027, 3, 26))  # trial end 26 Dec + 1 + 2 months
        first.cancel()
        self.assertEqual(shop(name).paid_until, D(2027, 2, 26))  # only the 2-month payment is left

    def test_payment_waits_while_an_action_runs(self):
        name = made()
        frappe.get_doc({"doctype": "Tenant Action", "tenant": name, "action": "backup", "status": "running",
                        "started": frappe.utils.now_datetime()}).insert()
        pay(name, D(2026, 12, 20))
        self.assertEqual(shop(name).needs_apply, 1)
        self.assertFalse(frappe.db.exists("Tenant Action", {"tenant": name, "action": "apply"}))

    def test_future_payment_refused(self):
        with self.assertRaises(frappe.ValidationError):
            pay(made(), D(2026, 12, 21), submit=False)


class TestNightly(BillingCase):
    def test_trial_to_grace_to_paused_then_payment_opens(self):
        name = made()
        self.night(D(2026, 12, 26))
        self.assertEqual(shop(name).status, "trial")
        self.night(D(2026, 12, 27))
        self.assertEqual(shop(name).status, "grace")
        self.night(D(2027, 1, 3))
        s = shop(name)
        self.assertEqual((s.status, s.paused_reason, s.needs_apply), ("paused", "unpaid", 1))
        self.assertEqual(len(notes(name, "billing")), 2)
        self.night(D(2027, 1, 4))
        self.assertEqual(len(notes(name, "billing")), 2)  # no repeat
        self.today = D(2027, 1, 10)
        pay(name, D(2027, 1, 10))
        s = shop(name)
        self.assertEqual((s.status, s.paused_reason, s.paid_until), ("active", None, D(2027, 2, 9)))

    def test_hand_pause_is_not_lifted_by_payment(self):
        name = made()
        frappe.db.set_value("Tenant", name, {"status": "paused", "paused_reason": "manual"})
        pay(name, D(2026, 12, 20))
        self.night(D(2026, 12, 21))
        self.assertEqual((shop(name).status, shop(name).paid_until), ("paused", D(2027, 1, 26)))

    def test_closed_shop_left_alone(self):
        name = made()
        frappe.db.set_value("Tenant", name, "status", "closed")
        self.night(D(2027, 3, 1))
        self.assertEqual(shop(name).status, "closed")
        self.assertFalse(notes(name, "billing"))

    def test_reminders_once_on_7_3_1(self):
        name = made()
        for day in range(15, 27):
            self.night(D(2026, 12, day))
            self.night(D(2026, 12, day))  # the job running twice in a night sends nothing twice
        self.assertEqual(len(notes(name, "reminder")), 3)
        # Only this shop's mails: other shops on the panel (e.g. the dev demo shop) get their own.
        mine = [c for c in self.sendmail.call_args_list if c.kwargs.get("recipients") == ["owner@t070.example.invalid"]]
        self.assertEqual(len(mine), 3)
        self.assertIn("7 days left in the free trial", notes(name, "reminder")[0])

    def test_one_broken_shop_does_not_stop_the_rest(self):
        bad, good = made("t070-bad"), made("t070-good")
        real = billing.check_one
        with mock.patch.object(billing, "check_one", side_effect=lambda n, d: (_ for _ in ()).throw(RuntimeError("x")) if n == bad else real(n, d)), \
                mock.patch.object(frappe.db, "rollback"), mock.patch.object(frappe, "log_error") as logged:
            self.night(D(2026, 12, 27))
        self.assertEqual(shop(good).status, "grace")
        logged.assert_called_once()

    def test_nightly_health_is_queued(self):
        """User 2026-12-29: Last backup said "never" after backups ran; health is now read every night."""
        name = made()
        frappe.db.set_value("Tenant", name, "provisioned", 1)
        self.night(D(2026, 12, 21))
        self.assertTrue(any(c.args and c.args[0] == "erp_control.billing.health" and c.kwargs.get("tenant") == name
                            for c in self.enqueue.call_args_list))

    def test_moving_trial_end_reopens(self):
        name = made()
        self.night(D(2027, 1, 3))
        t = frappe.get_doc("Tenant", name)
        # 10 days past both the real today and the old end (on 2026-12-16, today + 10 WAS the old end: no change)
        t.trial_ends = frappe.utils.add_days(max(frappe.utils.getdate(), TRIAL), 10)
        t.save()
        s = shop(name)
        self.assertEqual((s.status, s.paused_reason, s.needs_apply), ("trial", None, 1))
