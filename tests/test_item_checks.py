"""The refusals and faults of an item file's writers and of item_file_problem() that no fixture reaches (LB-577):
each test fails with its check switched off."""

import sys
import unittest
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import ledgerboard as L  # noqa: E402 the root must be on the path first

DETAIL = {"context": "c.", "question": "q?", "recommended": "go."}


def written(kind: str = "decide", context: str = "TD-4", **kw: Any) -> str:
    if kind == "decide":
        kw = {"answers": ["Go", "Not yet"], "detail": DETAIL, **kw}
    return L.item_file("Go on?", "2026-01-20", "2026-01-15", "w-1", None, context, kind=kind, **kw)


class Writers(unittest.TestCase):
    def refused(self, words: str, **kw: Any) -> None:
        with self.assertRaises(L.Refused) as r:
            written(**kw)
        self.assertIn(words, str(r.exception))

    def test_a_detail_list_holding_no_string_is_refused(self):
        self.refused("a string, or a list of strings", detail={**DETAIL, "context": ["c.", 5]})

    def test_a_team_doer_is_spelled_with_one_space(self):
        for doer in ("team  ops", "team\tops"):
            with self.subTest(doer=doer):
                self.refused("with one space", kind="act", doer=doer)

    def test_a_default_that_is_true_is_no_index(self):
        self.refused("default is the index", default=True)

    def test_go_alone_as_the_lifting_answer_is_not_written(self):
        self.assertNotIn("**Lifts:**", written(lifts=["go"]))

    def test_another_kinds_context_may_name_a_gate_and_two_entries(self):
        self.assertIn("**Context:** TD-4 TD-5 decision (pat)\n", written("act", "TD-4 TD-5 decision (pat)"))

    def test_a_decide_given_go_alone_to_lift_names_one_entry(self):
        for context in ("none", "TD-4 TD-5"):
            with self.subTest(context=context):
                self.refused("exactly one entry", context=context, lifts=["Go"])

    def test_a_hide_until_that_is_no_date_is_refused_as_one(self):
        for value in ("soon", "2026-02-30"):
            with self.subTest(value=value):
                self.refused("hide_until as YYYY-MM-DD", hide_until=value)

    def test_a_reply_names_who_in_at_most_40_characters(self):
        for who in (None, "  ", "k" * 41):
            with self.subTest(who=who), self.assertRaises(L.Refused) as r:
                L.edit_item(written(), "reply", reply="ok", by=who, today=date(2026, 1, 16))
            self.assertIn("who replied is a name", str(r.exception))


if __name__ == "__main__":
    unittest.main()
