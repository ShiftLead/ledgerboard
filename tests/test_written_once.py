"""LB-591, LB-593: a rule two judges share is written once, and a helper takes only what it reads."""
import ast
import inspect
import unittest
from datetime import date
from unittest import mock

import ledgerboard as L
from ledgerboard import board as B
from ledgerboard import ledger as W


class Seen(Exception):
    """The shared helper was reached."""


class WrittenOnce(unittest.TestCase):
    def test_sweep_lifts_dates_and_commits_are_the_verdicts(self):
        with mock.patch.object(L, "_verdict_dates", side_effect=Seen), mock.patch.object(L, "tripwire", return_value=[]):
            self.assertRaises(Seen, L.sweep_lifts_verdict, {}, {}, [], "", 1, "2026-01-15", None, "acme/widgets")

    def test_a_persons_write_dates_are_the_verdicts(self):
        with mock.patch.object(W, "_verdict_days", side_effect=Seen):
            self.assertRaises(Seen, W.person_pr_verdict, {}, {}, "", "2026-01-15")

    def test_a_persons_write_takes_the_log_window(self):
        tree = {f"{L.LEDGER_DIR}/{L.LEDGER_README}": f"# Ledger\n\nLedgerboard: {L.MOVED_MAJOR}\n"}
        with mock.patch.object(W, "_log_window", side_effect=Seen):
            self.assertRaises(Seen, W._person_judged, tree, tree, "", date(2026, 1, 15), None, None)

    def test_the_writers_gates_are_the_needs_gates(self):
        with mock.patch.object(L, "_need_gates", side_effect=Seen):
            self.assertRaises(Seen, L._person_gates, {"id": "TD-1", "blocked_raw": "decision (pat)"})

    def test_the_merge_checks_gates_are_the_needs_gates(self):
        entry = "## TD-1: A thing\n\n**Blocked by:** decision (pat)\n"
        with mock.patch.object(L, "_need_gates", side_effect=Seen):
            self.assertRaises(Seen, L._gates_of, entry)

    def test_a_helper_reads_every_parameter(self):
        for helper in (L._grant_problems, L._answer_names, L._check_item_edit, L._covered_missing, L._load_board,
                       L._read_board_dir, B._decide_ledger, W._one_write):
            with self.subTest(helper=helper.__name__):
                tree = ast.parse(inspect.getsource(helper))
                read = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
                self.assertEqual([p for p in inspect.signature(helper).parameters if p not in read], [])


if __name__ == "__main__":
    unittest.main()
