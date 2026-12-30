import csv
import unittest
from datetime import date
from decimal import Decimal
from io import StringIO
from pathlib import Path

from audit import audit, review

DAY = date(2026, 12, 10)
DATA = Path("sample.csv").read_text()
BASE = next(csv.DictReader(StringIO(DATA)))


class NoticeTests(unittest.TestCase):
    def test_snapshot(self):
        rows = audit(StringIO(DATA), DAY)
        self.assertEqual([r["status"] for r in rows],
                         ["overdue_unverified", "open_unverified", "open_unverified", "late", "timely"])
        self.assertEqual(sum(r["uncovered"] for r in rows), 20000)

    def test_deadline_inclusive(self):
        self.assertEqual(review(BASE, DAY)["status"], "timely")
        row = BASE | dict(proof_ref="", notice_days="9")
        self.assertEqual(review(row, DAY)["status"], "open_unverified")

    def test_evidence(self):
        for patch in [dict(delivered_on="2026-12-11"), dict(delivered_on="2026-11-29"),
                      dict(delivered_to="Other"), dict(proof_ref="")]:
            self.assertEqual(review(BASE | patch, DAY)["status"], "overdue_unverified")

    def test_balance(self):
        self.assertEqual(review(BASE | dict(approved="9999.99"), DAY)["uncovered"], Decimal("0.01"))
        self.assertEqual(review(BASE | dict(approved="11000"), DAY)["uncovered"], 0)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            audit(StringIO(DATA.replace("C02", "c01")), DAY)

    def test_bad_input(self):
        for patch in [dict(incurred="-1"), dict(approved="NaN"), dict(notice_days="0.5"),
                      dict(trigger="2026-12-11"), dict(required_recipient="")]:
            with self.assertRaises(ValueError):
                review(BASE | patch, DAY)
