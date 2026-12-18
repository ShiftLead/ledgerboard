"""A board's `Not answers:` line (v4.0, TD-341, SPEC *The board*, *The merge gate's verdicts*): the texts a
consumer writes as a `Decided:` that answer nothing, read as no answer by lift_pr_verdict(), tripwire() and, through
covers()'s states, lift_form() and sweep() (TD-345). Those are fixtures/verdict/'s and fixtures/sweep/'s cases; these test the reader and the comparison."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import ledgerboard as L  # noqa: E402

NOT_CLEAR = "Not clear: rewrite this line — the person could not follow it."


def board(readme: str):
    files = {"b/README.md": readme}
    return L.load_board("b", lambda p: ["README.md"] if p == "b" else None, files.get)


class NotAnswers(unittest.TestCase):
    def test_no_line_declares_none(self):
        b = board("# Needs the user\n\nLedgerboard: 3\nPeople: pat\n")
        self.assertIsNone(L.board_not_answers(b))
        self.assertEqual(L.not_answers_problems(b), [])
        self.assertFalse(L.not_an_answer(NOT_CLEAR, L.board_not_answers(b)))

    def test_the_line_splits_as_answers_do(self):
        b = board(f"# Needs the user\n\nLedgerboard: 3\nPeople: pat\nNot answers: {NOT_CLEAR} | Can't \\| won't\n")
        self.assertEqual(L.board_not_answers(b), [NOT_CLEAR, "Can't | won't"])
        self.assertEqual(L.not_answers_problems(b), [])

    def test_compared_as_a_waiting_only_answer_is(self):
        nots = [NOT_CLEAR]
        self.assertTrue(L.not_an_answer(NOT_CLEAR, nots))
        self.assertTrue(L.not_an_answer("not clear:  rewrite this line — the person could not follow it", nots))
        self.assertFalse(L.not_an_answer("Go", nots))
        self.assertFalse(L.not_an_answer("Not clear", nots))
        self.assertFalse(L.not_an_answer(None, nots))
        self.assertFalse(L.not_an_answer(NOT_CLEAR, None))

    def test_covers_reads_the_state_by_the_items_own_board(self):
        entry = "## TD-1: An entry\n\n**Status:** Open\n**Blocked by:** decision (pat)\n"
        item = ("## Ship it?\n\n**Kind:** decide\n**Added:** 2026-10-01\n**Session:** w-1\n"
                "**Context:** TD-1 decision (pat)\n**Due:** 2026-11-20\n**Answers:** Go | Not yet\n"
                f"**Decided:** 2026-10-20 by pat — {NOT_CLEAR}\n")
        for line, want in ((f"Not answers: {NOT_CLEAR}\n", ["open", "closed"]), ("", ["decided", "closed-decided"])):
            files = {"b/README.md": f"# Needs the user\n\nLedgerboard: 3\nPeople: pat\n{line}",
                     "b/2026-10-01-00000001.md": item,
                     "b/archive/2026-10/2026-10-01-00000002.md": item + "**Closed:** 2026-10-21 — done\n"}
            names = {"b": ["2026-10-01-00000001.md", "README.md", "archive/"], "b/archive": ["2026-10/"],
                     "b/archive/2026-10": ["2026-10-01-00000002.md"]}
            got = L.covers(entry, "decision (pat)", [("", "w", L.load_board("b", names.get, files.get))], "w")
            self.assertEqual([state for _, _, state in got], want)

    def test_an_empty_line_and_a_second_are_faults(self):
        b = board("# Needs the user\n\nLedgerboard: 3\nPeople: pat\nNot answers:\nNot answers: x\n")
        self.assertEqual(L.board_not_answers(b), [])
        self.assertEqual([p for _, p in L.not_answers_problems(b)],
                         ["not answers: `Not answers:` declares no text",
                          "not answers: a second `Not answers:` line — the first is read"])


if __name__ == "__main__":
    unittest.main()
