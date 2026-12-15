import json
from pathlib import Path
import subprocess
import sys
import unittest

from receipt import reconcile

ROOT = Path(__file__).resolve().parent


def row(id, sku="x", quantity=10):
    return dict(id=id, sku=sku, quantity=quantity)


def check(*receipts):
    return reconcile(dict(po="p", ordered={"x":10}, receipts=list(receipts)))


class Tests(unittest.TestCase):
    def test_demo_cli(self):
        run = subprocess.run([sys.executable, str(ROOT / "receipt.py"),
                              str(ROOT / "demo.json")], capture_output=True, text=True)
        self.assertEqual(run.returncode, 1)
        result = json.loads(run.stdout)
        self.assertEqual(result["exact_retries_ignored"], 1)
        self.assertEqual(result["lines"]["BINDER-CLIP"]["remaining"], 10)
        self.assertEqual(result["lines"]["TAPE-ROLL"]["counted"], 5)
        self.assertEqual(result["lines"]["LABEL-PACK"]["status"], "MATCH")

    def test_ready(self):
        self.assertEqual(check(row("a"))["status"], "READY")

    def test_partial(self):
        self.assertEqual(check(row("a", quantity=1))["lines"]["x"]["status"], "OPEN")

    def test_over(self):
        self.assertEqual(check(row("a", quantity=11))["lines"]["x"]["status"], "OVER")

    def test_no_delivery(self):
        self.assertEqual(check()["lines"]["x"]["remaining"], 10)

    def test_cross_sku_conflict(self):
        result = check(row("a"), row("a", sku="y"))
        self.assertEqual(result["conflicting_receipt_ids"], ["a"])
        for key in ("x", "y"):
            self.assertEqual(result["lines"][key]["status"], "REVIEW")
            self.assertEqual(result["lines"][key]["counted"], 0)

    def test_order_independent(self):
        entries = [row("a"), row("a"), row("a", quantity=1), row("b")]
        self.assertEqual(check(*entries), check(*reversed(entries)))

    def test_invalid_quantities(self):
        for quantity in (True, 0, -1, 1.5, "10"):
            with self.subTest(quantity=quantity), self.assertRaises(ValueError):
                check(row("a", quantity=quantity))

    def test_input_error_cli(self):
        run = subprocess.run([sys.executable, str(ROOT / "receipt.py"),
                              str(ROOT / "missing-file.json")], capture_output=True)
        self.assertEqual(run.returncode, 2)
        self.assertFalse(run.stdout)
