"""A board's `Not answers:` line (v4.0, TD-341, SPEC *The board*, *The merge gate's verdicts*): the texts a
consumer writes as a `Decided:` that answer nothing, read as no answer by lift_pr_verdict() and tripwire().
The verdicts themselves are fixtures/verdict/'s cases; these test the reader and the comparison."""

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

    def test_an_empty_line_and_a_second_are_faults(self):
        b = board("# Needs the user\n\nLedgerboard: 3\nPeople: pat\nNot answers:\nNot answers: x\n")
        self.assertEqual(L.board_not_answers(b), [])
        self.assertEqual([p for _, p in L.not_answers_problems(b)],
                         ["not answers: `Not answers:` declares no text",
                          "not answers: a second `Not answers:` line — the first is read"])


if __name__ == "__main__":
    unittest.main()
