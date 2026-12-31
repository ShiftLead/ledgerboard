"""Branches of the module and the fixture runner that no other test or fixture runs (LB-584)."""

import importlib.util
import sys
import types
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import ledgerboard as L  # noqa: E402 the root must be on the path first
from tests import test_ledgerboard  # noqa: E402 its classes by the module, so they are not run here again

ENTRY = L.canonical("## TD-1: invented\n\n**Priority:** Medium\n**Type:** debt\n**Added:** 2026-01-02\n"
                    "**Status:** Open\n**Blocked by:** event (e)\n\n**Why:** invented.\n\n"
                    "**Event:** pr-merged #1\n")
TWO_LOGS = ENTRY + "\n**Log:**\n- 2026-01-03: a\n\n**Log:**\n- 2026-01-04: b\n"
PATH = "docs/ledger/TD-001.md"
BOARD_README = "# Board\n\nLedgerboard: 3\nPeople: Pat\n"


class Items(unittest.TestCase):
    def test_a_line_that_is_no_item_has_no_words(self):
        self.assertEqual(L.item_words("Some prose about the board."), "")

    def test_a_reply_starts_its_own_line_in_a_file_that_ends_without_one(self):
        text = L.item_file("Go on?", "2026-01-20", "2026-01-15", "w-1", None, "TD-4", kind="act").rstrip("\n")
        got = L.edit_item(text, "reply", reply="ok", by="kim", today=date(2026, 1, 16))
        self.assertTrue(got.startswith(f"{text}\n\n**Log:**\n"), got)

    def test_a_plain_anchor_in_a_text_from_a_file_that_stays_is_left(self):
        self.assertEqual(L.relink("[a](#why)", "d", "d/e", here="d/kept.md"), "[a](#why)")


class UnreadableLogs(unittest.TestCase):
    """An entry with two Log sections has no age to read for its gate: the sweep files nothing and raises nothing."""

    def sweep(self, *ledger: str) -> dict:
        return L.sweep([*ledger, TWO_LOGS], [("url", "widgets", L.load_board("b", self.ls, self.read))],
                       {("TD-1", "e"): "not yet"}, "2026-06-01", "2026-06-01", repo="widgets")

    @staticmethod
    def ls(path: str) -> list[str] | None:
        return ["README.md"] if path == "b" else None

    @staticmethod
    def read(path: str) -> str | None:
        return BOARD_README if path == "b/README.md" else None

    def test_the_sweep(self):
        self.assertEqual(self.sweep()["to_file"], {})

    def test_the_sweep_of_a_moved_ledger(self):
        got = self.sweep("# Ledger\n\nLedgerboard: 4\n")
        self.assertEqual((got["to_file"], got["builds"]), ({}, []))


class Verdicts(unittest.TestCase):
    D = test_ledgerboard.MergeGateVerdicts.D
    trees = test_ledgerboard.MergeGateVerdicts.trees

    def lift(self, case: str, tid: str, who: str, head_edit: tuple[str, str] = ("", "")) -> dict:
        base, head = self.trees(case)
        path = f"docs/ledger/{tid}.md"
        head[path] = head[path].replace(*head_edit)
        files = sorted(p for p in {*base, *head} if base.get(p) != head.get(p))
        return L.ledger_lift_verdict(base, head, files, f"shiftlead: lift decision ({who}) on {tid} (session n/a)",
                                     1, "2026-01-15", "2026-01-15", "acme/widgets")

    def test_a_lift_dated_on_no_day_takes_review(self):
        got = self.lift("lift-none", "TD-160", "pat", ("- 2026-01-15: gate lifted", "- 2026-02-30: gate lifted"))
        self.assertEqual(got["review"], [("ledger-lift-log", "the lift's Log date 2026-02-30 is no day")])

    def test_a_close_the_writer_refuses_takes_review(self):
        # no item a tree's board reads is known to be refused: the writer is made to refuse
        with mock.patch.object(L, "edit_item", side_effect=L.Refused("no")):
            got = self.lift("lift-decided", "TD-100", "Pat")
        self.assertEqual([k for k, _ in got["review"]], ["ledger-lift-board"])
        self.assertIn("the done writer refuses the close", got["review"][0][1])

    def test_a_sweeps_log_that_cannot_be_read_takes_review(self):
        base = {"docs/ledger/README.md": "# Ledger\n\nLedgerboard: 2\n", PATH: ENTRY}
        # the tripwire reads the Logs first and raises: without it, the sweep's own reading must still hold
        with mock.patch.object(L, "tripwire", return_value=[]):
            got = L.sweep_lifts_verdict(base, {**base, PATH: TWO_LOGS}, [PATH], L.sweep_subject("2026-01-15", 1), 1,
                                        "2026-01-15", "2026-01-15", "acme/widgets")
        self.assertEqual([k for k, _ in got["review"]], ["sweep-log"])
        self.assertIn("TD-1's Log cannot be read", got["review"][0][1])


class Moving(unittest.TestCase):
    LEDGER = f"# Ledger\n\nLedgerboard: 4\nMoved from: {'a' * 40}\n"

    def take(self, item: L.BoardItem | None, *entries: str) -> dict:
        assert item is not None
        return L.take_board([item], [], {e: e for e in entries}, [], self.LEDGER, today="2026-01-15")

    def test_answers_that_cannot_be_read_are_not_asked_the_items_question(self):
        # the entry is refused (Priority twice) and its answers stand in its header block: _sections_of() reads
        # them, entry_answers() gives None, and only _asks_its_question() keeps it from _shown_answers()
        entry = ("## TD-1: invented\n**Answers:** Go \u2014 I ship it\n**Priority:** Low\n**Priority:** Low\n"
                 "**Blocked by:** decision (Pat)\n\n**Ask:** Go on?\n")
        item = L.parse_item("## Go on?\n\n**Kind:** decide\n**Added:** 2026-01-05\n**Context:** TD-1\n"
                            "**Answers:** Go \u2014 I ship it\n", "2026-01-05-00000001.md")
        assert item is not None
        got = L.take_board([item], [], {"TD-001": entry}, [], self.LEDGER + "People: Pat\n", today="2026-01-15")
        self.assertEqual((len(got["listed"]), got["rows"]), (1, []), got)

    def test_an_item_whose_file_name_is_no_id_is_left(self):
        got = self.take(L.parse_item("## Go on?\n\n**Kind:** act\n**Added:** 2026-01-05\n", "go-on.md"))
        self.assertEqual(got["listed"], [{"item": None, "why": "its file's name is no id"}])
        self.assertEqual((got["close"], got["rows"]), ({}, []))

    def test_a_put_back_passes_over_a_readme_the_branch_does_not_hold(self):
        ledger, board = "docs/ledger/README.md", "docs/user_attention/README.md"
        then = {ledger: self.LEDGER, board: BOARD_README}
        head = {ledger: self.LEDGER}
        now = {**then, board: BOARD_README.replace("Pat", "Pat, Sam")}
        got = L.put_back(head, then, now, commit="b" * 40)
        self.assertIn("line", [d["what"] for d in got["differs"]])
        self.assertNotIn(board, got["changes"])


class OlderModules(unittest.TestCase):
    """The fixture runner against a module that predates a function says so, and runs on."""

    def setUp(self):
        spec = importlib.util.spec_from_file_location("_older_run", ROOT / "fixtures" / "run.py")
        assert spec is not None and spec.loader is not None
        self.run_py = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.run_py)
        self.old = types.ModuleType("old")

    def test_no_log_lines(self):
        self.assertEqual(self.run_py._log_case(self.old, "", []),
                         {"missing": "the module has no log_lines — older than v2.4"})

    def test_no_archive_plan(self):
        self.assertEqual(self.run_py._archive_plan_case(self.old, {}, str),
                         {"missing": "the module has no archive_plan — older than v2.4"})


if __name__ == "__main__":
    unittest.main()
