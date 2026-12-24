"""The gate sweep's lifts passed together (TD-401): the choices its fixtures hold, said as tests."""
import unittest

import ledgerboard as L

ENTRY = L.canonical("## TD-1: invented\n\n**Priority:** Medium\n**Type:** debt\n**Added:** 2026-01-02\n"
                    "**Status:** Open\n**Blocked by:** until 2026-01-10\n\n**Why:** invented.\n")
PATH = "docs/ledger/TD-001.md"
BASE = {"docs/ledger/README.md": "# Ledger\n\nLedgerboard: 2\n", PATH: ENTRY}


def verdict(n: int = 1, day: str = "2026-01-15", merged: str = "2026-01-15") -> dict:
    head = {**BASE, PATH: L.lift_gate(ENTRY, "until 2026-01-10", "host", today=day)}
    return L.sweep_lifts_verdict(BASE, head, [PATH], L.sweep_subject("2026-01-15", n), 1, "2026-01-15", merged,
                                 "acme/widgets")


class SweepLifts(unittest.TestCase):
    def test_no_named_kind_passes_the_subject(self):
        for n in (1, 2):
            said = L.sweep_subject("2026-01-15", n)
            self.assertIsNone(L.subject_kind(said))
            self.assertIsNone(L.lift_subject_parts(said))
            self.assertEqual(L.sweep_subject_parts(said), {"day": "2026-01-15", "n": n})
        self.assertIsNone(L.sweep_subject_parts(None))

    def test_the_count_is_the_lifts(self):
        self.assertTrue(verdict()["carve_out"])
        got = verdict(n=2)
        self.assertEqual((got["carve_out"], got["review"][0][0]), (False, "sweep-count"))

    def test_a_log_line_dated_after_the_merge(self):
        self.assertTrue(verdict(day="2026-01-16", merged=None)["carve_out"])
        self.assertEqual(verdict(day="2026-01-16")["review"][0][0], "sweep-log-date")


if __name__ == "__main__":
    unittest.main()
