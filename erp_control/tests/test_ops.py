"""Operations engine rules (T-070 step 3). Shop and bench steps are replaced by stand-ins here; the
real end-to-end run is in docs/PROGRESS.md (shop t070-b made from the panel). Every test is rolled back.

Run: bash deploy/dev.sh test admin.localhost erp_control --module erp_control.tests.test_ops
"""

import importlib.util
import json
import os
import unittest
from unittest import mock

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, add_to_date, now_datetime, today

from erp_control import ops, rules
from erp_control.tests.test_doctypes import ControlCase, tenant


# Create imports erp_mandi (shop setup steps). The CI bench has only erp_control (ci/check.sh), so
# those tests skip there, like test_rules.test_catalogue_matches_erp_mandi (audit 2026-11-28).
NEEDS_MANDI = unittest.skipUnless(importlib.util.find_spec("erp_mandi"), "erp_mandi is not on this bench")


def open_actions(name):
    return frappe.get_all("Tenant Action", filters={"tenant": name, "status": ["in", ["queued", "running"]]}, pluck="action")


class TestQueue(ControlCase):
    def test_create_is_queued_once_and_enqueued_on_long(self):
        t = tenant(owner_email="ramesh@sharma.example.com").insert()
        with mock.patch.object(frappe, "enqueue") as enqueue:
            name = ops.queue_action(t.name, "create")
            with self.assertRaises(frappe.ValidationError):
                ops.queue_action(t.name, "create")  # second click while the first is open
        self.assertEqual(open_actions(t.name), ["create"])
        kwargs = enqueue.call_args.kwargs
        self.assertEqual((enqueue.call_args.args[0], kwargs["queue"], kwargs["action_name"]), ("erp_control.ops.run_action", "long", name))
        self.assertTrue(kwargs["enqueue_after_commit"])

    def test_send_changes_goes_on_the_short_queue(self):
        """2026-12-03: Send changes waited behind every shop's long jobs on the one long worker."""
        self.assertEqual([ops.action_queue(a) for a in ("create", "backup", "apply", "pause", "owner_password", "health")],
                         ["long", "long", "short", "short", "short", "short"])

    def test_panel_shows_progress_of_the_open_action(self):
        t = tenant(owner_email="ramesh@sharma.example.com").insert()
        t.db_set("provisioned", 1)
        with mock.patch.object(frappe, "enqueue"):
            name = ops.queue_action(t.name, "apply")
        job = mock.Mock(**{"get_position.return_value": 2})
        with mock.patch("frappe.utils.background_jobs.get_job", return_value=job):
            state = ops.panel_state(t.name)["open"]
        self.assertEqual((state["name"], state["ahead"]), (name, 2))
        self.assertGreaterEqual(state["seconds"], 0)
        frappe.db.set_value("Tenant Action", name, {"status": "running", "started": frappe.utils.now_datetime()})
        frappe.flags.erp_control_action = name
        try:
            ops._show_step("apply")
        finally:
            frappe.flags.erp_control_action = None
        self.assertEqual(ops.panel_state(t.name)["open"]["step"], "Sending plan, features, Owner email and shop name")
        frappe.cache.delete_value(f"erp_control_step::{name}")

    def test_order_rules(self):
        t = tenant().insert()
        with mock.patch.object(frappe, "enqueue"):
            for action in ("apply", "pause", "health"):
                with self.assertRaises(frappe.ValidationError):
                    ops.queue_action(t.name, action)  # not created yet
            with self.assertRaises(frappe.ValidationError):
                ops.queue_action(t.name, "wipe")
            t.db_set({"provisioned": 1, "status": "closed"})
            with self.assertRaises(frappe.ValidationError):
                ops.queue_action(t.name, "create")  # already created
            with self.assertRaises(frappe.ValidationError):
                ops.queue_action(t.name, "apply")  # closed
            ops.queue_action(t.name, "resume")

    def test_only_system_manager(self):
        t = tenant().insert()
        user = frappe.get_doc({"doctype": "User", "email": "t070-ops@example.invalid", "first_name": "Ops",
                               "send_welcome_email": 0, "user_type": "System User"}).insert()
        frappe.set_user(user.name)
        with mock.patch.object(frappe, "enqueue"), self.assertRaises(frappe.PermissionError):
            ops.queue_action(t.name, "create")
        for fn in (ops.show_logins, ops.forget_logins):
            with self.assertRaises(frappe.PermissionError):
                fn(t.name)

    def test_lost_running_action_expires(self):
        t = tenant().insert()
        t.db_set("provisioned", 1)
        old = frappe.get_doc({"doctype": "Tenant Action", "tenant": t.name, "action": "health", "status": "running"}).insert()
        frappe.db.set_value("Tenant Action", old.name, "started", add_to_date(now_datetime(), hours=-(ops.STALE_HOURS + 1)))
        with mock.patch.object(frappe, "enqueue"):
            ops.queue_action(t.name, "health")
        self.assertEqual(frappe.db.get_value("Tenant Action", old.name, "status"), "failed")

    def test_lost_waiting_action_expires(self):
        t = tenant().insert()
        t.db_set("provisioned", 1)
        old = frappe.get_doc({"doctype": "Tenant Action", "tenant": t.name, "action": "apply", "status": "queued"}).insert()
        frappe.db.set_value("Tenant Action", old.name, "creation", add_to_date(now_datetime(), hours=-(ops.STALE_HOURS + 1)))
        self.assertIsNone(ops.panel_state(t.name)["open"])
        with mock.patch.object(frappe, "enqueue"):
            ops.queue_action(t.name, "health")
        self.assertEqual(frappe.db.get_value("Tenant Action", old.name, "status"), "failed")


class TestRun(ControlCase):
    def queued(self, t, action):
        return frappe.get_doc({"doctype": "Tenant Action", "tenant": t.name, "action": action, "status": "queued"}).insert()

    def test_success_is_recorded(self):
        t = tenant().insert()
        log = self.queued(t, "health")
        with mock.patch.dict(ops.HANDLERS, {"health": lambda doc: ("Health checked.", {"users_count": 5})}), \
                mock.patch.object(frappe.db, "commit"):
            ops.run_action(log.name)
        log.reload()
        self.assertEqual((log.status, log.message), ("done", "Health checked."))
        self.assertIn('"users_count": 5', log.details)
        self.assertTrue(log.started and log.finished)

    def test_repeated_job_does_nothing(self):
        t = tenant().insert()
        log = self.queued(t, "health")
        frappe.flags.erp_control_runner = True
        log.status = "done"
        log.save()
        frappe.flags.erp_control_runner = False
        handler = mock.Mock()
        with mock.patch.dict(ops.HANDLERS, {"health": handler}):
            ops.run_action(log.name)
        handler.assert_not_called()

    def test_failure_is_recorded_and_status_change_undone(self):
        t = tenant().insert()
        t.db_set({"provisioned": 1, "status": "active"})
        log = self.queued(t, "pause")
        frappe.db.savepoint("before_run")

        def broken_shop(*args, **kwargs):
            raise ops.StepFailed("Step 'apply' did not finish: shop not reachable")

        # run_action commits; keep this test's data by turning commits into savepoint releases.
        with mock.patch.object(ops, "shop", broken_shop), mock.patch.object(frappe.db, "commit"), \
                mock.patch.object(frappe.db, "rollback", lambda *a, **k: frappe.db.sql("rollback to savepoint before_run")), \
                mock.patch.object(frappe, "log_error"):
            ops.run_action(log.name)
        log.reload()
        self.assertEqual(log.status, "failed")
        self.assertIn("shop not reachable", log.message)
        self.assertEqual(frappe.db.get_value("Tenant", t.name, "status"), "active")  # pause undone
        self.assertIn("pause:", frappe.db.get_value("Tenant", t.name, "last_error"))

    @NEEDS_MANDI
    def test_create_refuses_a_shop_it_did_not_make(self):
        t = tenant(slug="t070-handmade").insert()  # a name no real record uses
        with mock.patch.object(ops, "site_exists", return_value=True), mock.patch.object(ops, "site_marker", return_value=None), \
                mock.patch.object(ops, "shop") as shop, mock.patch.object(ops, "bench_cmd") as bench:
            with self.assertRaises(ops.StepFailed) as caught:
                ops._create(t)
        self.assertIn("was not made by this panel", str(caught.exception))
        shop.assert_not_called()
        bench.assert_not_called()

    @NEEDS_MANDI
    def test_create_without_root_password_stops_before_anything(self):
        t = tenant().insert()
        with mock.patch.object(ops, "site_exists", return_value=False), mock.patch.dict("os.environ", {"DB_ROOT_PASSWORD": ""}), \
                mock.patch.object(ops, "bench_cmd") as bench, mock.patch.object(ops, "make_site") as make:
            with self.assertRaises(ops.StepFailed):
                ops._create(t)
        bench.assert_not_called()
        make.assert_not_called()

    def test_apply_sends_record_features_and_two_step(self):
        t = tenant(two_step=0, feature_overrides=[{"feature": "khata_book", "enabled": 1}]).insert()
        with mock.patch.object(ops, "shop", return_value={"changed": ["erp_tenant"]}) as shop:
            message, details = ops._apply(t)
        args = shop.call_args.kwargs
        self.assertEqual(shop.call_args.args, (t.site_name, "apply"))
        self.assertEqual(args["tenant"]["status"], "trial")
        self.assertEqual(args["config"]["erp_mandi_khata_book_policy"], "mandi-khata-book-v1")
        self.assertEqual(args["config"]["erp_mandi_returns_policy"], "off")
        self.assertEqual(args["two_step"], 0)
        self.assertIn("Khata book entry", details["features_on"])

    def test_apply_sends_owner_email_and_says_when_two_step_is_held_back(self):
        # Audit 2026-11-28: two-step without a real Owner email or outgoing mail locks the Owner out.
        t = tenant(two_step=1, owner_email="ramesh@t070.example.invalid").insert()
        reply = {"changed": [], "two_step_skipped": "this server cannot send email yet"}
        with mock.patch.object(ops, "shop", return_value=reply) as shop:
            message, details = ops._apply(t)
        self.assertEqual(shop.call_args.kwargs["owner_email"], "ramesh@t070.example.invalid")
        self.assertIn("Two-step sign-in NOT switched on: this server cannot send email yet", message)
        self.assertEqual(details["two_step_skipped"], "this server cannot send email yet")

    def test_resume_status(self):
        day = today()
        self.assertEqual(rules.status_after_resume(None, add_days(day, 5), day), "active")
        self.assertEqual(rules.status_after_resume(add_days(day, 3), None, day), "trial")
        self.assertEqual(rules.status_after_resume(add_days(day, -1), add_days(day, -1), day), "grace")


class TestLogins(ControlCase):
    def test_show_once_logged_then_forget(self):
        t = tenant().insert()
        with self.assertRaises(frappe.ValidationError):
            ops.show_logins(t.name)
        ops.set_encrypted_password("Tenant", t.name, '["Shop: https://x", "owner  o@x.invalid  pw"]', ops.LOGINS_FIELD)
        self.assertEqual(ops.show_logins(t.name)[1], "owner  o@x.invalid  pw")
        self.assertNotIn("pw", str(frappe.get_doc("Tenant", t.name).as_dict()))  # never a plain field
        self.assertEqual(frappe.db.count("Tenant Action", {"tenant": t.name, "action": "logins"}), 1)
        ops.forget_logins(t.name)
        with self.assertRaises(frappe.ValidationError):
            ops.show_logins(t.name)


class TestPanel(ControlCase):
    def test_page_state(self):
        t = tenant().insert()
        state = ops.panel_state(t.name)
        self.assertEqual((state["open"], state["recent"], state["has_logins"]), (None, [], False))
        lost = frappe.get_doc({"doctype": "Tenant Action", "tenant": t.name, "action": "health", "status": "running"}).insert()
        frappe.db.set_value("Tenant Action", lost.name, "started", add_to_date(now_datetime(), hours=-(ops.STALE_HOURS + 1)))
        self.assertIsNone(ops.panel_state(t.name)["open"])  # a lost action does not block the buttons
        self.assertEqual(frappe.db.get_value("Tenant Action", lost.name, "status"), "running")  # and nothing is written
        waiting = frappe.get_doc({"doctype": "Tenant Action", "tenant": t.name, "action": "apply", "status": "queued"}).insert()
        ops.set_encrypted_password("Tenant", t.name, '["x"]', ops.LOGINS_FIELD)
        state = ops.panel_state(t.name)
        self.assertEqual(state["open"].name, waiting.name)
        self.assertTrue(state["has_logins"])
        self.assertNotIn('"x"', frappe.as_json(state))  # never the passwords themselves

    def test_page_state_only_system_manager(self):
        t = tenant().insert()
        user = frappe.get_doc({"doctype": "User", "email": "t070-panel@example.invalid", "first_name": "Panel",
                               "send_welcome_email": 0, "user_type": "System User"}).insert()
        frappe.set_user(user.name)
        with self.assertRaises(frappe.PermissionError):
            ops.panel_state(t.name)


class TestAdminPassword(ControlCase):
    def test_new_password_set_in_shop_then_kept(self):
        t = tenant().insert()
        t.db_set("provisioned", 1)
        with mock.patch.object(ops, "shop", return_value={"done": "admin_password"}) as shop:
            ops._admin_password(t)
        secret = shop.call_args.kwargs["secret"]
        self.assertEqual(shop.call_args.args, (t.site_name, "admin_password"))
        self.assertGreaterEqual(len(secret), 20)
        self.assertNotIn(secret, frappe.as_json(shop.call_args.args))  # never in the command arguments
        self.assertEqual(ops.show_admin_password(t.name), secret)
        self.assertTrue(frappe.db.exists("Tenant Action", {"tenant": t.name, "message": "Administrator password shown"}))
        self.assertTrue(ops.panel_state(t.name)["has_admin_password"])
        self.assertNotIn(secret, frappe.as_json(frappe.get_doc("Tenant", t.name).as_dict()))

    def test_shop_refused_keeps_old_password(self):
        t = tenant().insert()
        ops.set_encrypted_password("Tenant", t.name, "old-password-kept-1234", ops.ADMIN_FIELD)
        with mock.patch.object(ops, "shop", side_effect=ops.StepFailed("shop not reachable")), self.assertRaises(ops.StepFailed):
            ops._admin_password(t)
        self.assertEqual(ops.show_admin_password(t.name), "old-password-kept-1234")

    @NEEDS_MANDI
    def test_each_shop_its_own_password_kept_before_the_site_exists(self):
        t = tenant().insert()
        seen = {}

        def new_site(site, root, admin, apps, slug=None):
            seen["given"] = admin
            seen["kept"] = ops.get_decrypted_password("Tenant", t.name, ops.ADMIN_FIELD, raise_exception=False)
            raise ops.StepFailed("stop here")

        with mock.patch.object(ops, "site_exists", return_value=False), mock.patch.dict("os.environ", {"DB_ROOT_PASSWORD": "x"}), \
                mock.patch.object(ops, "make_site", side_effect=new_site), mock.patch.object(frappe.db, "commit"), \
                self.assertRaises(ops.StepFailed):
            ops._create(t)
        self.assertEqual(seen["given"], seen["kept"])
        self.assertNotEqual(ops.new_admin_password(), ops.new_admin_password())

    def test_new_site_passwords_never_on_the_command_line(self):
        # Audit 2026-11-27: `ps` on the server showed both passwords while a shop was being made.
        with mock.patch.object(ops.subprocess, "run", return_value=mock.Mock(returncode=0, stdout="", stderr="")) as run:
            ops.make_site("t070-x.localhost", "root-secret-1", "admin-secret-2", ("erpnext", "erp_core"))
        argv, env = run.call_args.args[0], run.call_args.kwargs["env"]
        self.assertFalse([a for a in argv if "secret" in a])
        self.assertEqual((env["ERP_DB_ROOT_PASSWORD"], env["ERP_ADMIN_PASSWORD"]), ("root-secret-1", "admin-secret-2"))
        failed = mock.Mock(returncode=1, stdout="", stderr="Access denied with root-secret-1")
        with mock.patch.object(ops.subprocess, "run", return_value=failed), self.assertRaises(ops.StepFailed) as caught:
            ops.make_site("t070-x.localhost", "root-secret-1", "admin-secret-2", ())
        self.assertNotIn("root-secret-1", str(caught.exception))

    def test_marker_is_written_with_the_site(self):
        """Audit 2027-01-02 (D-12): the marker was written in a later step; a stop in between left a site every retry
        refused as "not made by this panel". It now goes in with the site (site_maker), so a retry continues."""
        import json
        import tempfile

        from erp_control import site_maker
        from erp_control.shop_runner import MARKER

        with mock.patch.object(ops.subprocess, "run", return_value=mock.Mock(returncode=0, stdout="", stderr="")) as run:
            ops.make_site("t070-x.localhost", "root-secret-1", "admin-secret-2", ("erpnext",), slug="t070-x")
        self.assertEqual(run.call_args.kwargs["env"]["ERP_TENANT_SLUG"], "t070-x")
        with tempfile.TemporaryDirectory() as sites:
            site = os.path.join(sites, "t070-x.localhost")
            os.makedirs(site)
            with open(os.path.join(site, "site_config.json"), "w") as f:
                json.dump({"db_name": "x"}, f)
            site_maker.mark(site, "t070-x")
            site_maker.mark(site, None)  # no slug (bench use): nothing written
            with open(os.path.join(site, "site_config.json")) as f:
                self.assertEqual(json.load(f), {"db_name": "x", MARKER: "t070-x"})

    def test_failed_new_site_is_undone_and_an_existing_site_never(self):
        # Audit 2026-11-27: bench new-site undoes a failure only after asking at a keyboard; the panel
        # has none, so a half-made site stayed and Create refused it for ever.
        import os
        import tempfile

        import frappe.installer

        from erp_control import site_maker

        undone = []

        def fail(*args, rollback_callback=None, **kwargs):
            rollback_callback.add(lambda: undone.append("removed"))
            raise SystemExit(1)  # what Frappe's installer does on many errors

        here = os.getcwd()
        with tempfile.TemporaryDirectory() as bench:
            os.mkdir(os.path.join(bench, "sites"))
            env = {"ERP_BENCH": bench, "ERP_DB_ROOT_PASSWORD": "r", "ERP_ADMIN_PASSWORD": "a"}
            try:
                with mock.patch.dict("os.environ", env), mock.patch.object(frappe, "init"), \
                        mock.patch.object(frappe, "destroy"), \
                        mock.patch.object(frappe.installer, "_new_site", side_effect=fail) as made:
                    with self.assertRaises(SystemExit):
                        site_maker.main("t070-y.localhost", ["erpnext"])
                    self.assertEqual(undone, ["removed"])
                    os.mkdir(os.path.join(bench, "sites", "t070-z.localhost"))
                    with self.assertRaises(SystemExit):
                        site_maker.main("t070-z.localhost", ["erpnext"])
                    self.assertEqual(made.call_count, 1)  # existing site: installer never started
            finally:
                os.chdir(here)

    def test_only_system_manager_sees_it(self):
        t = tenant().insert()
        ops.set_encrypted_password("Tenant", t.name, "secret-1234567890", ops.ADMIN_FIELD)
        user = frappe.get_doc({"doctype": "User", "email": "t070-adm@example.invalid", "first_name": "Adm",
                               "send_welcome_email": 0, "user_type": "System User"}).insert()
        frappe.set_user(user.name)
        with self.assertRaises(frappe.PermissionError):
            ops.show_admin_password(t.name)

    def test_child_processes_do_not_inherit_root_or_admin_passwords(self):
        # Audit 2026-11-27: queue-long holds DB_ROOT_PASSWORD; shop_runner and bench child processes must never see it.
        dirty = {"DB_ROOT_PASSWORD": "root-secret", "ADMIN_PASSWORD": "admin-secret",
                 "ERP_DB_ROOT_PASSWORD": "stale-root", "ERP_ADMIN_PASSWORD": "stale-admin",
                 "ERP_CONTROL_SECRET": "stale-secret"}
        ok = mock.Mock(returncode=0, stdout='ERP_CONTROL_RESULT={"ok": true}\n', stderr="")
        with mock.patch.dict("os.environ", dirty), mock.patch.object(ops.subprocess, "run", return_value=ok) as run:
            ops.shop("t070-x.localhost", "health")
            shop_env = run.call_args.kwargs["env"]
            ops.bench_cmd("--site", "t070-x.localhost", "migrate")
            bench_env = run.call_args.kwargs["env"]
            ops.make_site("t070-x.localhost", "new-root", "new-admin", ("erpnext",))
            make_env = run.call_args.kwargs["env"]
        for key in dirty:
            self.assertNotIn(key, shop_env)
            self.assertNotIn(key, bench_env)
        self.assertNotIn("DB_ROOT_PASSWORD", make_env)
        self.assertNotIn("ADMIN_PASSWORD", make_env)
        self.assertNotIn("ERP_CONTROL_SECRET", make_env)
        self.assertEqual((make_env["ERP_DB_ROOT_PASSWORD"], make_env["ERP_ADMIN_PASSWORD"]), ("new-root", "new-admin"))

    @NEEDS_MANDI
    def test_create_drains_only_this_shops_jobs_never_global_worker(self):
        # Audit 2026-11-27: `bench worker --burst` inside Create ran queued jobs for every shop on the server.
        t = tenant().insert()
        calls = []

        def fake_shop(site, command, **kw):
            calls.append((site, command, kw.get("mode")))
            if command == "screens" and kw.get("mode") == "preflight":
                return {"missing": []}
            if command == "screens" and kw.get("mode") == "verify":
                return {"state": {}}
            if command == "passwords":
                return {"lines": ["x"]}
            if command == "apply":
                return {"changed": []}
            if command == "health":
                return {"users_count": 5, "bills_this_month": 0, "db_size_mb": 1.0,
                        "last_sign_in": None, "last_backup": None}
            return {"ok": 1}

        with mock.patch.object(ops, "site_exists", return_value=True), \
                mock.patch.object(ops, "site_marker", return_value=t.slug), \
                mock.patch.object(ops, "shop", side_effect=fake_shop), \
                mock.patch.object(ops, "bench_cmd") as bench, \
                mock.patch("erp_mandi.shop_setup.problems", return_value=[]):
            ops._create(t)
        self.assertIn((t.site_name, "drain_jobs", None), calls)
        self.assertFalse(any(c.args and c.args[0] == "worker" for c in bench.call_args_list))


class TestShopApplyTwoStep(IntegrationTestCase):
    """Inside the shop (shop_runner._apply): two-step is switched on only when the Owner has a real
    email AND the server can send mail (audit 2026-11-28). Config writes and commits are mocked."""

    def _apply(self, owner, can_mail, current=0):
        from erp_control import shop_runner
        with mock.patch("frappe.installer.update_site_config"), mock.patch.object(frappe.db, "commit"), \
                mock.patch.object(frappe, "clear_cache"), \
                mock.patch.object(frappe.db, "get_single_value", return_value=current), \
                mock.patch.object(frappe.db, "set_single_value") as set_value, \
                mock.patch("erp_mandi.shop_setup.owner_user", return_value=owner), \
                mock.patch("erp_mandi.shop_setup.set_owner_email"), \
                mock.patch("erp_mandi.shop_setup.can_send_email", return_value=can_mail):
            out = shop_runner._apply({"tenant": {}, "config": {}, "two_step": 1, "owner_email": "r@x.example.com"})
        return out, set_value

    @NEEDS_MANDI
    def test_on_only_with_real_owner_email_and_mail(self):
        out, set_value = self._apply("r@x.example.com", True)
        self.assertIsNone(out["two_step_skipped"])
        set_value.assert_called_once_with("System Settings", "enable_two_factor_auth", 1)

    @NEEDS_MANDI
    def test_held_back_without_mail_or_with_placeholder(self):
        out, set_value = self._apply("r@x.example.com", False)
        self.assertIn("cannot send email", out["two_step_skipped"])
        set_value.assert_not_called()  # stays off (was off)
        out, _ = self._apply("owner@x.example.invalid", True)
        self.assertIn("no real Owner email", out["two_step_skipped"])

    @NEEDS_MANDI
    def test_two_step_already_on_is_never_switched_off_by_missing_mail(self):
        # Audit 2026-11-29: an emptied SMTP_* or a placeholder must not quietly weaken sign-in.
        for owner, can_mail in (("r@x.example.com", False), ("owner@x.example.invalid", True)):
            out, set_value = self._apply(owner, can_mail, current=1)
            self.assertIsNone(out["two_step_skipped"])
            set_value.assert_not_called()  # stays on

    @NEEDS_MANDI
    def test_panel_can_still_switch_two_step_off(self):
        from erp_control import shop_runner
        with mock.patch("frappe.installer.update_site_config"), mock.patch.object(frappe.db, "commit"), \
                mock.patch.object(frappe, "clear_cache"), \
                mock.patch.object(frappe.db, "get_single_value", return_value=1), \
                mock.patch.object(frappe.db, "set_single_value") as set_value, \
                mock.patch("erp_mandi.shop_setup.set_owner_email"):
            shop_runner._apply({"tenant": {}, "config": {}, "two_step": 0})
        set_value.assert_called_once_with("System Settings", "enable_two_factor_auth", 0)


class TestEncryptionKeyAtCreation(unittest.TestCase):
    """Audit 2026-11-29: Frappe makes the key lazily; two processes made two keys on staging."""

    def _site(self, conf):
        import tempfile
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "x.localhost"))
        with open(os.path.join(root, "x.localhost", "site_config.json"), "w") as f:
            json.dump(conf, f)
        return root

    def test_key_added_when_missing_and_never_replaced(self):
        from erp_control.site_maker import ensure_encryption_key
        root = self._site({"db_name": "x"})
        cwd = os.getcwd()
        try:
            os.chdir(root)
            self.assertTrue(ensure_encryption_key("x.localhost"))
            key = json.load(open("x.localhost/site_config.json"))["encryption_key"]
            self.assertEqual(len(key), 44)  # a Fernet key
            self.assertFalse(ensure_encryption_key("x.localhost"))
            self.assertEqual(json.load(open("x.localhost/site_config.json"))["encryption_key"], key)
        finally:
            os.chdir(cwd)


class TestOwnerOnlyCreate(ControlCase):
    """T-073 (ADR-057): Create makes only the Owner and emails a set-password link; no passwords kept."""

    def test_create_needs_a_real_owner_email(self):
        with mock.patch.object(frappe, "enqueue"):
            for email in (None, "owner@t073.example.invalid"):
                t = tenant(slug=f"t073-{'none' if not email else 'ph'}", owner_email=email).insert()
                with self.assertRaises(frappe.ValidationError):
                    ops.queue_action(t.name, "create")
                self.assertEqual(open_actions(t.name), [])
        self.assertTrue(rules.valid_owner_email(" Ramesh@Sharma.example.com "))
        self.assertFalse(rules.valid_owner_email("ramesh"))

    @NEEDS_MANDI
    def test_create_makes_owner_only_and_sends_the_welcome_link_last(self):
        t = tenant(owner_email="ramesh@sharma.example.com").insert()
        calls = []

        def fake_shop(site, command, **kw):
            calls.append((command, kw))
            if command == "screens":
                return {"missing": []} if kw.get("mode") == "preflight" else {"state": {}}
            if command == "apply":
                return {"changed": []}
            if command == "health":
                return {"users_count": 1, "bills_this_month": 0, "db_size_mb": 1.0, "last_sign_in": None, "last_backup": None}
            if command == "owner_link":
                return {"owner": "ramesh@sharma.example.com", "sent": True}
            return {"ok": 1}

        with mock.patch.object(ops, "site_exists", return_value=True), \
                mock.patch.object(ops, "site_marker", return_value=t.slug), \
                mock.patch.object(ops, "shop", side_effect=fake_shop), mock.patch.object(ops, "bench_cmd"), \
                mock.patch("erp_mandi.shop_setup.problems", return_value=[]):
            message, _ = ops._create(t)
        commands = [c for c, _ in calls]
        enable = next(kw for c, kw in calls if c == "enable")
        self.assertEqual(enable["owner_email"], "ramesh@sharma.example.com")
        self.assertNotIn("passwords", commands)  # no staff, no passwords made
        self.assertNotIn("owner_email", commands)
        self.assertEqual(calls[-1], ("owner_link", {"welcome": 1}))
        self.assertIn("Welcome email with a set-password link sent to ramesh@sharma.example.com", message)
        self.assertFalse(ops.get_decrypted_password("Tenant", t.name, ops.LOGINS_FIELD, raise_exception=False))

    def test_send_link_again_and_its_failure_words(self):
        t = tenant(owner_email="ramesh@sharma.example.com").insert()
        t.db_set("provisioned", 1)
        with mock.patch.object(ops, "shop", return_value={"owner": "ramesh@sharma.example.com", "sent": True}) as shop:
            message, _ = ops._owner_link(t)
        self.assertEqual(shop.call_args.args, (t.site_name, "owner_link"))
        self.assertIn("sent again", message)
        with mock.patch.object(ops, "shop", return_value={"owner": "x", "sent": False, "why": "this server cannot send email yet"}), \
                self.assertRaises(ops.StepFailed) as failed:
            ops._owner_link(t)
        self.assertIn("Make new Owner password", str(failed.exception))
        with mock.patch.object(frappe, "enqueue"):
            ops.queue_action(t.name, "owner_link")
        self.assertEqual(open_actions(t.name), ["owner_link"])

    def test_new_owner_password_set_in_shop_kept_then_shown_once(self):
        t = tenant(owner_email="ramesh@sharma.example.com").insert()
        t.db_set("provisioned", 1)
        with mock.patch.object(ops, "shop", return_value={"owner": "ramesh@sharma.example.com"}) as shop:
            ops._owner_password(t)
        secret = shop.call_args.kwargs["secret"]
        self.assertEqual(shop.call_args.args, (t.site_name, "owner_password"))
        self.assertRegex(secret, r"^[A-Za-z2-9]{4}-[A-Za-z2-9]{4}-[A-Za-z2-9]{4}$")
        self.assertNotIn(secret, frappe.as_json(shop.call_args.args))  # never in the command arguments
        self.assertTrue(ops.panel_state(t.name)["has_owner_password"])
        self.assertNotIn(secret, frappe.as_json(ops.panel_state(t.name)))
        self.assertNotIn(secret, frappe.as_json(frappe.get_doc("Tenant", t.name).as_dict()))
        self.assertEqual(shop.call_args.kwargs["owner_email"], "ramesh@sharma.example.com")
        self.assertEqual(ops.show_owner_password(t.name), {"owner": "ramesh@sharma.example.com", "password": secret})
        with self.assertRaises(frappe.ValidationError):
            ops.show_owner_password(t.name)  # only once
        self.assertFalse(ops.panel_state(t.name)["has_owner_password"])
        self.assertTrue(frappe.db.exists("Tenant Action", {"tenant": t.name, "action": "logins",
                                                           "message": ["like", "New Owner password shown%"]}))
        self.assertNotIn(secret, frappe.as_json(frappe.get_all("Tenant Action", filters={"tenant": t.name}, fields=["*"])))

    def test_shop_refused_keeps_nothing(self):
        t = tenant(owner_email="ramesh@sharma.example.com").insert()
        with mock.patch.object(ops, "shop", side_effect=ops.StepFailed("shop not reachable")), self.assertRaises(ops.StepFailed):
            ops._owner_password(t)
        self.assertFalse(ops.panel_state(t.name)["has_owner_password"])

    def test_owner_actions_only_system_manager(self):
        t = tenant(owner_email="ramesh@sharma.example.com").insert()
        user = frappe.get_doc({"doctype": "User", "email": "t073-panel@example.invalid", "first_name": "Panel",
                               "send_welcome_email": 0, "user_type": "System User"}).insert()
        frappe.set_user(user.name)
        for call in (lambda: ops.show_owner_password(t.name), lambda: ops.queue_action(t.name, "owner_password")):
            with self.assertRaises(frappe.PermissionError):
                call()


class TestShopOwnerCommands(IntegrationTestCase):
    """Inside the shop (shop_runner): the link is never returned; no mail without a mail server."""

    @NEEDS_MANDI
    def test_link_needs_mail_and_never_returns_the_link(self):
        from erp_control import shop_runner
        with mock.patch("erp_mandi.staff.owner_user", return_value="ramesh@sharma.example.com"), \
                mock.patch("erp_mandi.shop_setup.can_send_email", return_value=False), \
                mock.patch("erp_mandi.staff.send_set_password_link") as send:
            out = shop_runner._owner_link({})
        send.assert_not_called()
        self.assertEqual((out["sent"], out["why"]), (False, "this server cannot send email yet"))
        with mock.patch("erp_mandi.staff.owner_user", return_value="ramesh@sharma.example.com"), \
                mock.patch("erp_mandi.shop_setup.can_send_email", return_value=True), \
                mock.patch.object(frappe.db, "commit"), \
                mock.patch("erp_mandi.staff.send_set_password_link", return_value=True) as send:
            out = shop_runner._owner_link({"welcome": 1})
        send.assert_called_once_with("ramesh@sharma.example.com", welcome=True)
        self.assertNotIn("update-password", frappe.as_json(out))

    @NEEDS_MANDI
    def test_owner_password_comes_only_from_the_environment(self):
        from erp_control import shop_runner
        with mock.patch.dict("os.environ", {"ERP_CONTROL_SECRET": ""}), self.assertRaises(RuntimeError):
            shop_runner._owner_password({})
        with mock.patch.dict("os.environ", {"ERP_CONTROL_SECRET": "abcd-efgh-jkmn"}), \
                mock.patch("erp_mandi.staff.owner_user", return_value="ramesh@sharma.example.com"), \
                mock.patch("frappe.utils.password.update_password") as update, \
                mock.patch("frappe.sessions.clear_sessions") as clear, mock.patch.object(frappe.db, "commit"):
            self.assertEqual(shop_runner._owner_password({}), {"owner": "ramesh@sharma.example.com"})
        update.assert_called_once_with("ramesh@sharma.example.com", "abcd-efgh-jkmn")
        clear.assert_called_once_with(user="ramesh@sharma.example.com", force=True)

    @NEEDS_MANDI
    def test_owner_password_moves_the_placeholder_to_the_page_email_first(self):
        """2026-12-03: the email had not reached the shop, so the password went to the placeholder."""
        from erp_control import shop_runner
        with mock.patch.dict("os.environ", {"ERP_CONTROL_SECRET": "abcd-efgh-jkmn"}), \
                mock.patch("erp_mandi.shop_setup.set_owner_email") as move, \
                mock.patch("erp_mandi.staff.owner_user", return_value="ramesh@example.com"), \
                mock.patch("frappe.utils.password.update_password") as update, \
                mock.patch("frappe.sessions.clear_sessions"), mock.patch.object(frappe.db, "commit"):
            self.assertEqual(shop_runner._owner_password({"owner_email": "ramesh@example.com"}), {"owner": "ramesh@example.com"})
        move.assert_called_once_with(frappe.local.site, "ramesh@example.com")
        update.assert_called_once_with("ramesh@example.com", "abcd-efgh-jkmn")
        with mock.patch.dict("os.environ", {"ERP_CONTROL_SECRET": "abcd-efgh-jkmn"}), \
                mock.patch("erp_mandi.shop_setup.set_owner_email", side_effect=ValueError("in use")), \
                mock.patch("erp_mandi.staff.owner_user", return_value="owner@t072.placeholder"), \
                mock.patch("frappe.utils.password.update_password"), \
                mock.patch("frappe.sessions.clear_sessions"), mock.patch.object(frappe.db, "commit"):
            # Address taken by another user: not touched; the result names the real sign-in.
            self.assertEqual(shop_runner._owner_password({"owner_email": "ramesh@example.com"}), {"owner": "owner@t072.placeholder"})


class TestShopNameSentToShop(ControlCase):
    """2026-12-03: a shop name changed on the client page reaches the shop (its Company is renamed)."""

    def test_apply_sends_the_shop_name(self):
        t = tenant(owner_email="ramesh@sharma.example.com").insert()
        with mock.patch.object(ops, "shop", return_value={"changed": ["shop_name"]}) as shop:
            ops._apply(t)
        self.assertEqual(shop.call_args.kwargs["shop_name"], t.shop_name)
        with mock.patch.object(ops, "shop", return_value={"changed": [], "shop_name_skipped": "in use"}):
            self.assertIn("Shop name NOT changed in the shop: in use", ops._apply(t)[0])

    def test_rename_only_when_one_company_and_name_differs(self):
        from erp_control import shop_runner
        with mock.patch.object(frappe, "get_all", return_value=["Sharma Mandi"]), \
                mock.patch("frappe.model.rename_doc.rename_doc") as rename:
            self.assertEqual(shop_runner._rename_shop("Sharma Mandi"), (False, None))
            self.assertEqual(shop_runner._rename_shop("  "), (False, None))
        rename.assert_not_called()
        with mock.patch.object(frappe, "get_all", return_value=["A", "B"]):
            self.assertEqual(shop_runner._rename_shop("C"), (False, "this shop has more than one company"))

    def test_owner_link_moves_the_placeholder_first(self):
        from erp_control import shop_runner
        with mock.patch.object(shop_runner, "_move_owner_email") as move, \
                mock.patch("erp_mandi.staff.owner_user", return_value="ramesh@example.com"), \
                mock.patch("erp_mandi.shop_setup.can_send_email", return_value=False):
            self.assertEqual(shop_runner._owner_link({"owner_email": "ramesh@example.com"})["owner"], "ramesh@example.com")
        move.assert_called_once_with("ramesh@example.com")


class TestChangeOwnerSignIn(ControlCase):
    """2026-12-03: the owner asks for a new sign-in email after using the shop."""

    def test_panel_sends_the_page_email_and_says_what_happened(self):
        t = tenant(owner_email="ramesh.new@example.com").insert()
        result = {"old": "ramesh@example.com", "owner": "ramesh.new@example.com", "changed": True, "sent": True, "why": None}
        with mock.patch.object(ops, "shop", return_value=result) as shop:
            words, _ = ops._owner_sign_in(t)
        self.assertEqual((shop.call_args.args[1], shop.call_args.kwargs), ("owner_sign_in", {"email": "ramesh.new@example.com"}))
        self.assertIn("from ramesh@example.com to ramesh.new@example.com", words)
        self.assertIn("same password", words)
        with mock.patch.object(ops, "shop", return_value={**result, "changed": False, "owner": "ramesh.new@example.com"}):
            self.assertIn("Nothing to change", ops._owner_sign_in(t)[0])
        with mock.patch.object(ops, "shop", return_value={**result, "sent": False, "why": "this server cannot send email yet"}):
            self.assertIn("No link sent", ops._owner_sign_in(t)[0])
        self.assertEqual(ops.action_queue("owner_sign_in"), "short")

    def test_needs_a_real_email_on_the_page(self):
        t = tenant(owner_email="ramesh.new@example.com").insert()
        t.owner_email = "owner@t072.example.invalid"
        with mock.patch.object(ops, "shop") as shop, self.assertRaises(ops.StepFailed):
            ops._owner_sign_in(t)
        shop.assert_not_called()

    @NEEDS_MANDI
    def test_shop_refuses_bad_or_taken_addresses_and_renames_otherwise(self):
        from erp_control import shop_runner
        owner = mock.patch("erp_mandi.staff.owner_user", return_value="ramesh@example.com")
        with owner, mock.patch("frappe.model.rename_doc.rename_doc") as rename, \
                mock.patch.object(frappe, "get_all", return_value=["ramesh@example.com", "other@example.com"]), \
                self.assertRaises(RuntimeError) as two:
            shop_runner._owner_sign_in({"email": "ramesh.new@example.com"})
        self.assertIn("more than one Owner", str(two.exception))
        rename.assert_not_called()
        owner = mock.patch("erp_mandi.staff.owner_user", return_value="ramesh@example.com")
        one_owner = mock.patch.object(frappe, "get_all", return_value=["ramesh@example.com"])
        with owner, mock.patch("frappe.model.rename_doc.rename_doc") as rename:
            for bad in ("", "not-an-email", "owner@t072.example.invalid"):
                with self.assertRaises(RuntimeError):
                    shop_runner._owner_sign_in({"email": bad})
            with mock.patch.object(frappe.db, "exists", return_value=True), self.assertRaises(RuntimeError):
                shop_runner._owner_sign_in({"email": "cashier@example.com"})  # another person's sign-in
            self.assertFalse(shop_runner._owner_sign_in({"email": "Ramesh@Example.com"})["changed"])
        rename.assert_not_called()
        with owner, one_owner, mock.patch("frappe.model.rename_doc.rename_doc") as rename, \
                mock.patch("erp_mandi.audit.record") as record, \
                mock.patch("erp_mandi.shop_setup.can_send_email", return_value=True), \
                mock.patch("erp_mandi.staff.send_set_password_link", return_value=True) as send, \
                mock.patch.object(frappe.db, "commit"):
            out = shop_runner._owner_sign_in({"email": "ramesh.new@example.com"})
        rename.assert_called_once_with("User", "ramesh@example.com", "ramesh.new@example.com", show_alert=False, ignore_permissions=True)
        send.assert_called_once_with("ramesh.new@example.com")
        self.assertEqual(record.call_args.args[0], "Owner sign-in email changed")
        self.assertEqual((out["changed"], out["sent"]), (True, True))

class TestNumberWords(unittest.TestCase):
    """T-092: the panel says what the shop did with the bill number format."""

    def test_words(self):
        self.assertEqual(ops._number_words(None), "")
        self.assertIn("FD/26-27/00001", ops._number_words({"now": "FD/26-27/00001", "from": None}))
        later = ops._number_words({"now": "DM-2627-00001", "from": "2027-04-01", "later": "FD/27-28/00001"})
        self.assertIn("2027-04-01", later)
        self.assertIn("FD/27-28/00001", later)
        self.assertIn("NOT checked", ops._number_words({"error": "x"}))
