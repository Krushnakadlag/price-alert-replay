import csv
from decimal import Decimal as D
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from alert_replay import Rule, classify, replay, read_rules

ROOT = Path(__file__).resolve().parent

class ReplayTests(unittest.TestCase):
    def test_thresholds_inclusive(self):
        rule = Rule(D(90), D(110))
        for price, expected in [(90, "LOWER"), (89, "LOWER"),
                                (100, "WITHIN"), (110, "UPPER"), (120, "UPPER")]:
            self.assertEqual(classify(rule, D(price), 0, 300), expected)

    def test_invalid(self):
        rule = Rule(D(90), D(110))
        for price in (None, D("NaN"), D("Infinity"), D(0), D(-1)):
            self.assertEqual(classify(rule, price, 0, 300), "MISSING_OR_INVALID")
        self.assertEqual(classify(rule, D(90), 301, 300), "STALE")
        self.assertEqual(classify(rule, D(90), 300, 300), "LOWER")
        self.assertEqual(classify(rule, D(90), -1, 300), "FUTURE_QUOTE")
        with self.assertRaises(ValueError):
            Rule(D(110), D(90))

    def test_replay_state(self):
        rows = list(replay(ROOT/"quotes.csv",
                           read_rules(ROOT/"rules.csv"), 300))
        self.assertEqual([r["alert"] for r in rows],
                         [False, True, False, False, False, False, True, True, False])
        self.assertEqual(rows[3]["status"], "STALE")
        self.assertEqual(rows[-1]["status"], "MISSING_OR_INVALID")

    def test_entrypoint(self):
        command = [sys.executable, str(ROOT/"alert_replay.py"),
                   "--rules", str(ROOT/"rules.csv"),
                   "--quotes", str(ROOT/"quotes.csv")]
        output = subprocess.run(command, check=True, capture_output=True, text=True)
        rows = [json.loads(line) for line in output.stdout.splitlines()]
        self.assertEqual(len(rows), 9)
        self.assertEqual(sum(row["alert"] for row in rows), 3)
        output = subprocess.run(command+["--max-age", "nan"], capture_output=True, text=True)
        self.assertNotEqual(output.returncode, 0)
        self.assertEqual(output.stdout, "")

    def test_bad_timestamp_rejects_entire_report(self):
        with tempfile.TemporaryDirectory() as temp:
            bad = Path(temp)/"bad.csv"
            bad.write_text((ROOT/"quotes.csv").read_text()+
                           "SAMPLE_A,2025-01-01T10:09:00,missing,100\n")
            output = subprocess.run([sys.executable, str(ROOT/"alert_replay.py"),
                         "--rules", str(ROOT/"rules.csv"), "--quotes", str(bad)],
                         capture_output=True, text=True)
            self.assertNotEqual(output.returncode, 0)
            self.assertEqual(output.stdout, "")

if __name__ == "__main__":
    unittest.main()
