"""The gate sweep's lifts passed together (TD-401): the choices its fixtures hold, said as tests."""
import unittest

import ledgerboard as L

ENTRY = L.canonical("## TD-1: invented\n\n**Priority:** Medium\n**Type:** debt\n**Added:** 2026-01-02\n"
                    "**Status:** Open\n**Blocked by:** until 2026-01-10\n\n**Why:** invented.\n")
PATH = "docs/ledger/TD-001.md"
BASE = {"docs/ledger/README.md": "# Ledger\n\nLedgerboard: 2\n", PATH: ENTRY}


def verdict(n: int = 1, day: str = "2026-01-15", merged: str | None = "2026-01-15",
            commits: object = 1) -> dict:
    head = {**BASE, PATH: L.lift_gate(ENTRY, "until 2026-01-10", "host", today=day)}
    return L.sweep_lifts_verdict(BASE, head, [PATH], L.sweep_subject("2026-01-15", n), commits,  # pyright: ignore[reportArgumentType] a test passes what is no count
                                 "2026-01-15", merged, "acme/widgets")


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

    def test_merged_before_created_is_refused(self):
        with self.assertRaisesRegex(L.Refused, "is before created_at"):
            verdict(merged="2026-01-14")

    def test_commits_that_are_no_count_are_refused(self):
        for commits in (True, False, -1, 1.0, "1", None):
            with self.subTest(commits=commits), self.assertRaisesRegex(L.Refused, "commit count"):
                verdict(commits=commits)

    def test_a_v1_ledger_is_named_before_its_files(self):
        # a v1 ledger has no entry files, so without its own reason the PR's one file would fail `sweep-files`
        path = "docs/technical_debt.md"
        base = {path: "# Technical debt\n\n" + ENTRY}
        head = {path: base[path] + "\nchanged\n"}
        got = L.sweep_lifts_verdict(base, head, [path], L.sweep_subject("2026-01-15", 1), 1, "2026-01-15",
                                    "2026-01-15", "acme/widgets")
        self.assertEqual((got["carve_out"], [k for k, _ in got["review"]]), (False, ["sweep-v1"]))


if __name__ == "__main__":
    unittest.main()
