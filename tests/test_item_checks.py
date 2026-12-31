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


def item(*header: str, heading: str = "## Go on?", log: tuple[str, ...] = ()) -> str:
    """A hand-written decide, with ``header``'s lines after its own."""
    lines = [heading, "", "**Kind:** decide", "**Added:** 2026-01-15", "**Context:** TD-4", "**Due:** 2026-01-20",
             *header]
    lines += ["", "**Log:**", *log] if log else []
    return "\n".join(lines) + "\n"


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


class Problems(unittest.TestCase):
    def fault(self, text: str, words: str) -> None:
        self.assertIn(words, L.item_file_problem(text) or "")

    def test_the_hand_written_file_is_sound(self):
        self.assertIsNone(L.item_file_problem(item("**Answers:** Go | No", log=("- 2026-01-16: kim: ok",))))

    def test_a_reply_line_out_of_its_form(self):
        for line in ("- 2026-02-30: kim: ok", "- 2026-01-16: kim:  ok", "- 2026-01-16: kim: ok\u00a0",
                     "- 2026-01-16: kim: \u00a0ok", "- kim: ok"):
            with self.subTest(line=line):
                self.fault(item("**Answers:** Go | No", log=(line,)), "is no reply")

    def test_a_file_ending_in_a_blank_line(self):
        self.fault(item("**Answers:** Go | No") + "\n", "ends in one newline")

    def test_a_file_with_no_heading(self):
        for heading in ("Go on?", "# Go on?", "##  Go on?"):
            with self.subTest(heading=heading):
                self.fault(item("**Answers:** Go | No", heading=heading), "heading: the file opens")

    def test_a_heading_alone_or_two_blank_lines_before_the_header(self):
        for text in ("## Go on?\n", item("**Answers:** Go | No").replace("\n\n", "\n\n\n", 1)):
            with self.subTest(text=text):
                self.fault(text, "one blank line, then the header block")

    def test_two_answers_with_one_label(self):
        self.fault(item("**Answers:** Go | Go"), "each answer has its own label")

    def test_an_empty_place_among_the_lifting_answers(self):
        for lifts in ("No |", "|"):
            with self.subTest(lifts=lifts):
                self.fault(item("**Answers:** Go | No", f"**Lifts:** {lifts}"), "names one or more of the answers")

    def test_a_decided_value_with_extra_spacing(self):
        for value in ("2026-01-16 —  Go", "2026-01-16 — \u00a0Go"):
            with self.subTest(value=value):
                self.fault(item("**Answers:** Go | No", f"**Decided:** {value}"), "decided: `Decided` is")


if __name__ == "__main__":
    unittest.main()
