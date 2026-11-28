"""Self sign-up abuse and happy-path tests (T-070 step 6). Every test is rolled back.

Rate limits by IP are Frappe's own decorator and need a real request; they are checked over HTTP
(docs/PROGRESS.md). Run: bash deploy/dev.sh test admin.localhost erp_control --module erp_control.tests.test_signup
"""

import re
from unittest import mock

import frappe

from erp_control import signup
from erp_control.tests.test_doctypes import ControlCase, plan, tenant

FORM = {"shop_name": "Gupta Fruits", "owner_name": "Ramesh Gupta", "phone": "+91 98765 43210",
        "email": "ramesh@t070.example.invalid", "city": "Kota", "slug": "t070-gupta"}


class SignupCase(ControlCase):
    def setUp(self):
        super().setUp()
        s = frappe.get_doc("Control Settings")
        s.allow_self_signup, s.signup_plan, s.daily_signup_cap = 1, plan(), 20
        s.turnstile_site_key, s.turnstile_secret = "0x-test-site-key", "0x-test-secret"
        s.save()
        self.mail = mock.patch.object(frappe, "sendmail").start()
        self.enqueue = mock.patch.object(frappe, "enqueue").start()
        self.bot = mock.patch.object(signup, "verify_turnstile", return_value=True).start()
        self.addCleanup(mock.patch.stopall)
        self.addCleanup(self.forget_codes)
        frappe.set_user("Guest")

    def forget_codes(self):
        frappe.cache.delete_keys("erp_control:signup:")

    def ask(self, **change):
        return signup.request_code(**{**FORM, **change}, turnstile="token")

    def sent_code(self):
        return re.search(r"<b>(\d{6})</b>", self.mail.call_args.kwargs["message"]).group(1)

    def refused(self, fn, *words, **kw):
        with self.assertRaises(signup.SignupRefused) as caught:
            fn(**kw)
        for w in words:
            self.assertIn(w, str(caught.exception))
        return str(caught.exception)


class TestSignup(SignupCase):
    def test_happy_path(self):
        r = self.ask()
        self.assertEqual(r["address"], "t070-gupta.deskanion.com")
        self.assertFalse(frappe.db.exists("Tenant", "t070-gupta"))  # nothing made before the code
        done = signup.confirm(request=r["request"], code=self.sent_code())
        frappe.set_user("Administrator")
        t = frappe.get_doc("Tenant", "t070-gupta")
        self.assertEqual((t.source, t.status, t.plan, t.owner_phone, t.abbr), ("Self sign-up", "trial", plan(), "9876543210", "GF"))
        self.assertEqual(done["trial_ends"], str(t.trial_ends))
        self.assertEqual(frappe.db.get_value("Tenant Action", {"tenant": t.name, "action": "create"}, "status"), "queued")
        self.assertTrue(frappe.db.exists("Tenant Action", {"tenant": t.name, "action": "signup"}))
        self.assertEqual(frappe.session.user, "Administrator")

    def test_what_you_sell_reaches_the_shop(self):
        # Sent like the page does: frappe.call drops any field the method does not name, so a missing
        # `sells` parameter made every trial "Vegetables and fruits".
        r = frappe.call("erp_control.signup.request_code", **FORM, sells="Fruits only", turnstile="token")
        signup.confirm(request=r["request"], code=self.sent_code())
        frappe.set_user("Administrator")
        self.assertEqual(frappe.db.get_value("Tenant", "t070-gupta", "sells"), "Fruits only")

    def test_guest_stays_guest(self):
        r = self.ask()
        signup.confirm(request=r["request"], code=self.sent_code())
        self.assertEqual(frappe.session.user, "Guest")  # elevated only inside start_trial
        self.assertFalse(frappe.has_permission("Tenant", "read"))

    def test_code_is_not_in_the_answer_or_cache_in_plain(self):
        r = self.ask()
        code = self.sent_code()
        self.assertNotIn(code, frappe.as_json(r))
        self.assertNotIn(code, frappe.as_json(frappe.cache.get_value(signup._key(r["request"]))))

    def test_switched_off(self):
        frappe.set_user("Administrator")
        frappe.db.set_single_value("Control Settings", "allow_self_signup", 0)
        frappe.clear_document_cache("Control Settings", "Control Settings")
        frappe.set_user("Guest")
        self.refused(self.ask, "not open")

    def test_bot_check_failed(self):
        self.bot.return_value = False
        self.refused(self.ask, "robot")
        self.mail.assert_not_called()

    def test_wrong_code_five_times_burns_it(self):
        r = self.ask()
        good = self.sent_code()
        bad = "000000" if good != "000000" else "111111"
        for left in (4, 3, 2, 1):
            self.refused(signup.confirm, f"{left} tries left", request=r["request"], code=bad)
        self.refused(signup.confirm, "too many", request=r["request"], code=bad)
        self.refused(signup.confirm, "run out", request=r["request"], code=good)  # even the right code now

    def test_code_works_once_and_unknown_request(self):
        r = self.ask()
        code = self.sent_code()
        signup.confirm(request=r["request"], code=code)
        self.refused(signup.confirm, "run out", request=r["request"], code=code)
        self.refused(signup.confirm, "run out", request="made-up", code="123456")
        self.refused(signup.confirm, "run out", request=None, code="123456")

    def test_daily_cap(self):
        frappe.set_user("Administrator")
        frappe.db.set_single_value("Control Settings", "daily_signup_cap", 1)
        frappe.clear_document_cache("Control Settings", "Control Settings")
        tenant(slug="t070-earlier", source="Self sign-up").insert()
        frappe.set_user("Guest")
        self.refused(self.ask, "all taken")

    def test_one_trial_per_email_and_phone_same_words(self):
        frappe.set_user("Administrator")
        tenant(slug="t070-old", owner_email=FORM["email"]).insert()
        tenant(slug="t070-old2", owner_phone="9876500000").insert()
        frappe.set_user("Guest")
        # The form answers exactly as for a new owner, so nobody can probe which shops exist.
        new = self.ask(email="new@t070.example.invalid", phone="9876511111")
        known = self.ask()  # this email already has a shop
        self.assertEqual(set(known), set(new))
        self.assertNotIn("<b>", self.mail.call_args.kwargs["message"])  # told by email, no code
        self.assertIn("already has a shop", self.mail.call_args.kwargs["message"])
        wrong = self.refused(signup.confirm, request=known["request"], code="000000")
        self.assertIn("tries left", wrong)  # same as a wrong code on a real request
        # A phone that already has a shop: refused after the code, with the same words.
        r = self.ask(email="other@t070.example.invalid", phone="9876500000")
        self.assertEqual(self.refused(signup.confirm, request=r["request"], code=self.sent_code()), signup.SORRY)

    def test_taken_and_reserved_addresses_get_suggestions(self):
        frappe.set_user("Administrator")
        tenant(slug="t070-gupta").insert()
        frappe.set_user("Guest")
        self.refused(self.ask, "already taken", "Try: t070-gupta-kota")
        self.refused(self.ask, "reserved", slug="admin")
        self.assertEqual(self.ask(slug="")["address"], "gupta-fruits.deskanion.com")  # made from the shop name

    def test_bad_input(self):
        for change, words in (({"phone": "12345"}, "10-digit"), ({"phone": "5876543210"}, "10-digit"),
                              ({"email": "not-an-email"}, "email"), ({"shop_name": "<script>x</script>"}, "Shop name"),
                              ({"shop_name": "Sharma\nMandi"}, "Shop name"),
                              ({"owner_name": "Ramesh\r\nGupta"}, "Your name"),
                              ({"city": "Ko\tta"}, "City"),
                              ({"owner_name": "a"}, "Your name"), ({"city": ""}, "City")):
            self.refused(self.ask, words, **change)
        self.assertIsNone(signup.NAME_RE.match("Sharma\n"))
        self.mail.assert_not_called()

    def test_concurrent_confirm_only_first_succeeds(self):
        # Audit 2026-11-27: two confirms arriving together with the right code both passed get_value before delete.
        r = self.ask()
        code = self.sent_code()
        target_key = signup._key(r["request"])
        held = frappe.cache.get_value(target_key, use_local_cache=False)
        real_get = frappe.cache.get_value

        def stale_get(key, *args, **kwargs):
            if key == target_key:
                return dict(held)
            return real_get(key, *args, **kwargs)

        # Simulate both requests having read `held` before either claimed it: only _claim decides who wins.
        with mock.patch.object(frappe.cache, "get_value", side_effect=stale_get):
            first = signup.confirm(request=r["request"], code=code)
            self.assertEqual(first["address"], "t070-gupta.deskanion.com")
            self.refused(signup.confirm, "run out", request=r["request"], code=code)
        self.assertEqual(frappe.session.user, "Guest")

    def test_duplicate_entry_on_insert_becomes_plain_refusal(self):
        # If another request or admin takes the slug right before insert, never leak raw DuplicateEntryError.
        r = self.ask()
        code = self.sent_code()
        real_get_doc = frappe.get_doc

        def dupe_tenant(arg=None, *args, **kwargs):
            doc = real_get_doc(arg, *args, **kwargs)
            if isinstance(arg, dict) and arg.get("doctype") == "Tenant":
                doc.insert = mock.Mock(side_effect=frappe.DuplicateEntryError("Tenant", arg["slug"], None))
            return doc

        with mock.patch.object(frappe, "get_doc", side_effect=dupe_tenant):
            self.refused(signup.confirm, "already taken", request=r["request"], code=code)
        self.assertEqual(frappe.session.user, "Guest")

    def test_flooding_one_inbox_is_limited(self):
        for n in range(3):
            self.ask()
        self.refused(self.ask, "Too many codes")
        self.assertEqual(self.mail.call_count, 3)

    def test_address_taken_while_waiting_for_code(self):
        r = self.ask()
        frappe.set_user("Administrator")
        tenant(slug="t070-gupta").insert()
        frappe.set_user("Guest")
        self.refused(signup.confirm, "already taken", request=r["request"], code=self.sent_code())

    def test_email_not_set_up_gives_plain_words(self):
        self.mail.side_effect = frappe.OutgoingEmailError("Please setup default outgoing Email Account")
        with mock.patch.object(frappe, "log_error"):
            self.refused(self.ask, "could not send the email")
        waiting = [k for k in frappe.cache.get_keys("erp_control:signup:") if ":sent:" not in str(k)]
        self.assertEqual(waiting, [])  # no code left waiting

    def test_settings_refuse_signup_without_keys_on_real_domain(self):
        frappe.set_user("Administrator")
        s = frappe.get_doc("Control Settings")
        s.turnstile_site_key = ""
        with self.assertRaises(frappe.ValidationError):
            s.save()


class TestTurnstile(SignupCase):
    def test_real_check_called_with_secret(self):
        mock.patch.stopall()
        mail = mock.patch.object(frappe, "sendmail").start()
        with mock.patch.object(signup.requests, "post") as post:
            post.return_value.json.return_value = {"success": False}
            self.assertFalse(signup.verify_turnstile("token"))
            self.assertEqual(post.call_args.kwargs["data"]["secret"], "0x-test-secret")
            post.return_value.json.return_value = {"success": True}
            self.assertTrue(signup.verify_turnstile("token"))
            self.assertFalse(signup.verify_turnstile(""))  # no token: not even asked
            post.side_effect = signup.requests.ConnectionError()
            self.assertFalse(signup.verify_turnstile("token"))  # Cloudflare unreachable: refused, not let through
        mail.stop()


class TestCreateLock(SignupCase):
    def test_lock_held_until_the_request_ends(self):
        # Audit 2026-11-28: the lock was released before the new shop was saved, so a second
        # confirm with the same email (another address) could pass. It now lasts until commit/rollback.
        name = "erp_control:signup:test-lock"
        signup._hold_until_saved(name)
        other = frappe.cache.lock(frappe.cache.make_key(name), timeout=5, blocking_timeout=0)
        self.assertFalse(other.acquire(blocking=False))  # a second confirm must wait
        frappe.db.rollback()  # end of the request (a refusal rolls back; success commits)
        self.assertTrue(other.acquire(blocking=False))  # released by the rollback
        other.release()
