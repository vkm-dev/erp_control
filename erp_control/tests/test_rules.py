"""Pure tests for control-plane rules (T-070 step 2). No site or database needed for most checks."""

import datetime
import unittest

from erp_control import rules


class TestSlugs(unittest.TestCase):
    def test_good_slugs(self):
        for slug in ("sharma-jaipur", "abc", "a1b", "gupta-fruits-2", "x" * 40):
            self.assertIsNone(rules.slug_problem(slug), slug)

    def test_bad_slugs_have_plain_reasons(self):
        for slug in ("", "ab", "-abc", "abc-", "a--b", "Sharma", "sharma jaipur", "sharma_jaipur", "x" * 41, "शर्मा", "abc\n"):
            self.assertTrue(rules.slug_problem(slug), slug)

    def test_reserved_and_staging_names_blocked(self):
        for slug in ("www", "admin", "api", "login", "billing", "deskanion"):
            self.assertIn("reserved", rules.slug_problem(slug), slug)
        self.assertIn("stg-", rules.slug_problem("stg-sharma"))

    def test_normalise_and_suggest(self):
        self.assertEqual(rules.normalise_slug("Sharma Fruits, Jaipur!"), "sharma-fruits-jaipur")
        self.assertEqual(rules.normalise_slug("  --Gupta__&__Sons--  "), "gupta-sons")
        options = rules.suggestions("sharma", taken={"sharma", "sharma-jaipur"}, city="Jaipur")
        self.assertEqual(options[0], "sharma-mandi")
        self.assertEqual(len(options), 3)
        self.assertTrue(all(rules.slug_problem(s) is None for s in options))
        self.assertEqual(rules.suggestions("admin", taken=set(), city="Kota")[0], "admin-kota")

    def test_site_names(self):
        self.assertEqual(rules.site_name("sharma", "deskanion.com"), "sharma.deskanion.com")
        self.assertEqual(rules.site_name("sharma", "deskanion.com", staging=True), "stg-sharma.deskanion.com")


class TestFeatures(unittest.TestCase):
    def test_plan_then_override(self):
        plan = [{"feature": "offline_bills", "enabled": 1}, {"feature": "reports", "enabled": 1}, {"feature": "nope", "enabled": 1}]
        override = [{"feature": "reports", "enabled": 0}, {"feature": "khata_book", "enabled": 1}]
        got = rules.resolve_features(plan, override)
        self.assertEqual(set(got), set(rules.FEATURES))
        self.assertTrue(got["offline_bills"])
        self.assertFalse(got["reports"])
        self.assertTrue(got["khata_book"])
        self.assertFalse(got["returns"])

    def test_config_values(self):
        config = rules.config_for_features({"offline_bills": True, "reports": False, "nope": True})
        self.assertEqual(config, {"erp_mandi_offline_policy": "mandi-offline-cash-v1", "erp_mandi_reports_policy": "off"})

    def test_catalogue_matches_erp_mandi(self):
        """The 'on' values must be exactly what erp_mandi checks, or switching on would do nothing."""
        try:
            from erp_mandi import shop_setup
            from erp_mandi.cash_sale import OFFLINE_POLICY
            from erp_mandi.khata_book import POLICY as KHATA, SETTING as KHATA_KEY
        except ImportError:
            self.skipTest("erp_mandi is not on this bench")
        known = {**shop_setup.POLICIES, "erp_mandi_offline_policy": OFFLINE_POLICY, KHATA_KEY: KHATA}
        for key, (_, config_key, on_value) in rules.FEATURES.items():
            self.assertEqual(known.get(config_key), on_value, key)


class TestTenantRecord(unittest.TestCase):
    def test_record_shape(self):
        record = rules.tenant_record("sharma", "Starter", "trial", trial_ends=datetime.date(2026, 12, 26),
                                     max_users=5, max_bills_month=0, support="+91 90000 00000")
        self.assertEqual(record, {"slug": "sharma", "plan": "Starter", "status": "trial", "limits": {"users": 5},
                                  "trial_ends": "2026-12-26", "support": "+91 90000 00000"})

    def test_record_is_what_erp_core_reads(self):
        try:
            from erp_core import tenant
        except ImportError:
            self.skipTest("erp_core is not on this bench")
        record = rules.tenant_record("sharma", "Starter", "paused", max_users=3)
        self.assertEqual(tenant.read({"erp_tenant": record}), record)
        self.assertTrue(tenant.is_blocked(record, "owner@sharma.example.invalid"))
        self.assertEqual(tenant.limit(record, "users"), 3)

    def test_unknown_status_refused(self):
        with self.assertRaises(ValueError):
            rules.tenant_record("sharma", "Starter", "sleeping")


class TestBillingDates(unittest.TestCase):
    D = datetime.date

    def test_months_do_not_drift(self):
        D = self.D
        self.assertEqual(rules.months_after(D(2027, 1, 1), 1), D(2027, 1, 31))
        self.assertEqual(rules.months_after(D(2027, 1, 31), 1), D(2027, 2, 28))
        self.assertEqual(rules.months_after(D(2027, 3, 1), 1), D(2027, 3, 31))
        self.assertEqual(rules.months_after(D(2026, 12, 15), 12), D(2027, 12, 14))
        self.assertEqual(rules.months_after(D(2028, 1, 30), 1), D(2028, 2, 29))  # leap year

    def test_paid_until(self):
        D = self.D
        trial = D(2026, 12, 26)
        self.assertIsNone(rules.paid_until([], trial, 7))
        self.assertEqual(rules.paid_until([(D(2026, 12, 1), 1)], trial, 7), D(2027, 1, 26))  # early: trial days kept
        self.assertEqual(rules.paid_until([(D(2027, 1, 2), 1)], trial, 7), D(2027, 1, 26))  # within grace: no gap
        self.assertEqual(rules.paid_until([(D(2027, 1, 10), 1)], trial, 7), D(2027, 2, 9))  # late: starts on payment day
        two = [(D(2027, 1, 20), 2), (D(2026, 12, 20), 1)]  # order of entry does not matter
        self.assertEqual(rules.paid_until(two, trial, 7), D(2027, 3, 26))
        self.assertEqual(rules.paid_until([("2026-12-20", "3")], None, 0), D(2027, 3, 19))  # text dates, no trial

    def test_status_on(self):
        D = self.D
        trial, grace = D(2026, 12, 26), 7
        self.assertEqual(rules.status_on(D(2026, 12, 26), trial, None, grace), "trial")
        self.assertEqual(rules.status_on(D(2026, 12, 27), trial, None, grace), "grace")
        self.assertEqual(rules.status_on(D(2027, 1, 2), trial, None, grace), "grace")
        self.assertEqual(rules.status_on(D(2027, 1, 3), trial, None, grace), "paused")
        self.assertEqual(rules.status_on(D(2027, 1, 3), trial, D(2027, 1, 26), grace), "active")
        self.assertEqual(rules.status_on(D(2027, 1, 3), D(2027, 2, 1), D(2026, 12, 1), grace), "trial")  # trial moved later

    def test_reminder_days(self):
        D = self.D
        ends = D(2026, 12, 26)
        got = {day: rules.reminder_due(D(2026, 12, day), ends, None) for day in range(15, 27)}
        self.assertEqual({k: v for k, v in got.items() if v}, {19: 7, 23: 3, 25: 1})


class TestSells(unittest.TestCase):
    def test_labels_map_to_shop_setup_keys(self):
        self.assertEqual(rules.sells_key("Vegetables only"), "vegetables")
        self.assertEqual(rules.sells_key("Fruits only"), "fruits")
        self.assertEqual(rules.sells_key("Vegetables and fruits"), "both")
        self.assertEqual(rules.sells_key(None), "both")  # clients made before T-071
        self.assertEqual(rules.sells_key("flowers"), "both")


class TestShortCode(unittest.TestCase):
    """T-076 (DEPLOYMENT-LOG Q-21): pure; no database."""

    def test_from_shop_name(self):
        for name, code in (("Sharma Mandi", "SM"), ("sharma fruit & vegetable co", "SFVC"), ("Annapurna", "ANNA"),
                           ("A", "ASH"), ("", "SH"), ("Shri Ganesh Fruit Vegetable Trading Company Ltd", "SGFVTC"),
                           ("Raju 2 Sabzi", "R2S")):
            with self.subTest(name=name):
                self.assertEqual(rules.short_code(name), code)
                self.assertRegex(code, rules.ABBR_RE)

    def test_number_added_when_taken(self):
        self.assertEqual(rules.short_code("Sharma Mandi", ["sm"]), "SM2")
        self.assertEqual(rules.short_code("Sharma Mandi", ["SM", "SM2", "SM3"]), "SM4")
        self.assertEqual(rules.short_code("Shri Ganesh Fruit Vegetable Trading Co", ["SGFVTC"]), "SGFVT2")
        taken = ["SM"] + [f"SM{n}" for n in range(2, 10)]
        self.assertEqual(rules.short_code("Sharma Mandi", taken), "SM10")


class TestAmountDue(unittest.TestCase):
    """T-077: setup charge once, on the first payment."""

    def test_first_and_later_payments(self):
        from decimal import Decimal
        self.assertEqual(rules.amount_due(249, 2500, 1, False), (Decimal(2749), Decimal(2500)))
        self.assertEqual(rules.amount_due(249, 2500, 1, True), (Decimal(249), Decimal(0)))
        self.assertEqual(rules.amount_due(499, 2500, 12, False), (Decimal(8488), Decimal(2500)))
        self.assertEqual(rules.amount_due(0, 0, 3, False), (Decimal(0), Decimal(0)))  # free trial

    def test_laptop_domains(self):
        for domain, laptop in (("localhost", True), ("deskanion.localhost", True), ("deskanion.com", False),
                               ("localhost.com", False), ("evil-localhost.com", False)):
            with self.subTest(domain=domain):
                self.assertEqual(rules.is_laptop_domain(domain), laptop)


class TestSpecialPrice(unittest.TestCase):
    def test_discount_and_summary(self):
        from decimal import Decimal
        self.assertEqual(rules.list_prices(299, 2500), (Decimal(6088), Decimal(3588)))
        self.assertEqual(rules.discount_percent(6088, 4000), Decimal("34.3"))
        self.assertEqual(rules.discount_percent(3588, 2000), Decimal("44.3"))
        self.assertEqual(rules.discount_percent(100, 120), Decimal("-20.0"))
        self.assertIn("20.0% above", rules.special_summary(10, 0, 144, 120))

    def test_due_spreads_months_and_keeps_whole_years_exact(self):
        self.assertEqual(rules.special_due(4000, 2000, 0, 12), 4000)
        self.assertEqual(rules.special_due(4000, 2000, 12, 12), 2000)
        self.assertEqual(rules.special_due(4000, 2000, 0, 24), 6000)
        self.assertEqual(rules.special_due(4000, 2000, 6, 12), 3000)  # half of year 1 + half of year 2
        self.assertEqual(sum(rules.special_due(4000, 2000, m, 1) for m in range(12)), 4000)
        self.assertEqual(sum(rules.special_due(4000, 2000, m, 1) for m in range(12, 24)), 2000)
