"""0.60.150 (D-O-159): ITB subsidy of a plan -- settings, balance of each partner, Excel and PDF."""
import unittest

from core.errors import ApiError
from modules.exploration import critical, itb, pdf_synthesis, transfer


def settings(**more):
    s = {"hourly_rate": 100.0, "hours_per_week": 40.0, "contingency_pct": 10.0, "cost_contingency_pct": 20.0,
         "currency": "CAD", "country_rates": {"CH": 150.0}, "itb_usd": 100000.0, "usd_rate": 1.4, "itb_split": {"CA": 60.0, "CH": 30.0}}
    s.update(more)
    return s


TASKS = [
    {"code": "A", "country": "CA", "duration_weeks": 10, "start": "2027-01-04", "end": "2027-03-15", "non_hr": 5000.0, "costs": [{"category": "MAT", "amount": 5000, "label": "x"}]},
    {"code": "B", "country": "CH", "duration_weeks": 5, "start": "2027-01-04", "end": "2027-02-08", "costs": []},
]


class ItbTest(unittest.TestCase):
    def test_01_split_is_checked(self):
        self.assertEqual(itb.clean_split({"Canada": "60", "Suisse": "40 %", "FR": ""}), '{"CA": 60.0, "CH": 40.0}')
        for bad in ({"CA": 70, "CH": 40}, {"XX": 10}, {"CA": -1}, {"CA": "abc"}, ["CA"]):
            with self.assertRaises(ApiError):
                itb.clean_split(bad)
        out = critical.clean_settings({"itb_usd": "2 500 000", "usd_rate": "1,38256"})
        self.assertEqual(out, {"itb_usd": 2500000.0, "usd_rate": 1.3826})

    def test_02_balance_of_each_partner(self):
        sm = critical.summary([dict(t) for t in TASKS], __import__("datetime").date(2027, 1, 4), settings())
        b = sm["itb"]
        ca, ch = b["partners"]
        self.assertEqual((ca["code"], ca["usd"], ca["cad"]), ("CA", 60000.0, 84000.0))
        self.assertEqual(ca["total"], 10 * 40 * 100 + 5000)  # 45 000 CAD
        self.assertEqual(ca["with_reserve"], 54000.0)
        self.assertEqual(ca["balance"], 30000.0)
        self.assertEqual(ch["with_reserve"], 5 * 40 * 150 * 1.2)
        self.assertEqual(ch["balance"], 42000.0 - 36000.0)
        self.assertEqual((b["unallocated_pct"], b["unallocated_cad"]), (10.0, 14000.0))
        self.assertEqual(b["cost"], sm["cost_total"])
        self.assertAlmostEqual(b["balance"], ca["balance"] + ch["balance"] + b["unallocated_cad"], places=2)
        self.assertEqual(b["balance"], 140000.0 - sm["cost_total"])

    def test_03_partner_with_a_share_and_no_cost(self):
        sm = critical.summary([dict(TASKS[0])], __import__("datetime").date(2027, 1, 4), settings())
        self.assertEqual([p["code"] for p in sm["itb"]["partners"]], ["CA", "CH"])
        self.assertEqual(sm["itb"]["partners"][1]["balance"], 42000.0)

    def test_04_no_itb(self):
        sm = critical.summary([dict(TASKS[0])], __import__("datetime").date(2027, 1, 4), settings(itb_usd=0.0, itb_split={}))
        self.assertFalse(sm["itb"]["set"])
        self.assertEqual(pdf_synthesis.itb_group(sm, "CAD", "fr"), [])

    def test_05_pdf_and_excel(self):
        sm = critical.summary([dict(t) for t in TASKS], __import__("datetime").date(2027, 1, 4), settings())
        g = pdf_synthesis.itb_group(sm, "CAD", "en")[0]
        self.assertEqual(g["tiles"][0][1], "100,000 US$")
        self.assertIn("CAN$", g["tiles"][1][1])
        sheet = transfer._readme({"name": "N", "key": "K"}, __import__("datetime").date(2027, 1, 4), [], [], settings(itb_usd=2500000.0))
        rows = {r[0][0] if isinstance(r[0], tuple) else r[0]: r[1] for r in sheet.rows if len(r) > 1}
        self.assertEqual(rows["ITB (USD)"], "2500000 USD")
        self.assertEqual(rows["USD Rate (1 USD =)"], "1.4 CAD")
        self.assertEqual(rows["ITB Split CH (%)"], "30")


if __name__ == "__main__":
    unittest.main()
