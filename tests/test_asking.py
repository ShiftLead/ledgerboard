"""*Asking, stepping and answering* (SPEC): what the gate writers refuse, where the ``asking/`` fixtures do not
reach. And the list at the top of ``fixtures/run.py`` names every one of those fixtures' cases."""

import json
import re
import unittest
from fnmatch import fnmatchcase
from pathlib import Path

import ledgerboard as L

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"

TODAY = "2026-01-15"
LEDGER = "# Ledger\n\nLedgerboard: 4\n\nPeople: Pat\n"
ENTRY = "## TD-001: x\n\n**Priority:** Low\n**Status:** Open\n\n**Why:** Invented.\n"
ASK = {"ask": "Should it ship?"}


def ask(question=ASK, entry=ENTRY, **kw):
    return L.ask_entry(entry, LEDGER, "Pat", question, today=TODAY, **kw)


def step(sentence="Turn it on.", **kw):
    return L.step_entry(ENTRY, LEDGER, "Pat", sentence, today=TODAY, **kw)


class Refusals(unittest.TestCase):
    def refused(self, why: str, call, *args, **kw):
        with self.assertRaisesRegex(L.Refused, why):
            call(*args, **kw)

    def test_a_comment_spanning_paragraphs_refuses_the_write(self):
        entry = ENTRY + "\n<!-- kept\n\nfor later -->\n"
        self.refused("spans paragraphs", ask, entry=entry)
        within = ENTRY + "\n<!-- kept\nfor later -->\n"
        self.assertIn("**Ask:** Should it ship?", ask(entry=within))

    def test_words_that_start_a_section_of_their_own_are_refused(self):
        words = "Both are built.\n\n**Note:** one is slow."
        self.refused("would not read back", ask, {**ASK, "context": words})
        self.refused("would not read back", step, context=words)

    def test_section_words_hold_no_comment(self):
        words = "Both are built. <!-- not yet -->"
        self.refused("hold an HTML comment", ask, {**ASK, "context": words})
        self.refused("hold an HTML comment", ask, {"ask": "Should it ship? <!-- soon -->"})
        self.refused("hold an HTML comment", step, "Turn it on. <!-- soon -->")

    def test_a_one_line_section_is_not_written_over_two_lines(self):
        self.refused("the Ask is one line", ask, {"ask": "Should it\nship?"})
        self.refused("the step is one line", step, "Turn it\non.")
        self.refused("the step is one line", step, "Turn it\non.", last=True)
        self.assertIn("Both are\nbuilt.", ask({**ASK, "context": "Both are\nbuilt."}))

    def test_a_question_file_holds_sections_alone(self):
        self.refused("holds sections alone", L.question_sections, "About the export.\n\n**Ask:** Should it ship?\n")

    def test_a_question_file_takes_one_of_each_section(self):
        self.refused("two Ask sections", L.question_sections,
                     "**Ask:** Should it ship?\n\n**Ask:** Should it wait?\n")

    def test_a_covers_line_is_a_list_of_ids(self):
        for words in ("the export entry", "TD-002 and TD-003", "TD-002,"):
            with self.subTest(covers=words):
                self.refused(r"\*\*Covers:\*\* names entries by their ids", L.question_sections,
                             f"**Ask:** Should it ship?\n\n**Covers:** {words}\n")
        got = L.question_sections("**Ask:** Should it ship?\n\n**Covers:** TD-002, TD-003\n")
        self.assertEqual(got["covers"], "TD-002, TD-003")

    def test_a_question_takes_its_own_sections_alone(self):
        why = "a question is a mapping with its ask"
        self.refused(why, ask, {**ASK, "step": "Turn it on."})
        self.refused(why, ask, {**ASK, "why": "Because."})
        self.refused(why, ask, {"context": "Both are built."})
        self.refused(why, ask, "Should it ship?")

    def test_a_scope_is_one_name(self):
        self.refused("a scope is one name", ask, scope="copy design")
        self.assertIn("**Scope:** copy\n", ask(scope="copy"))

    def test_lifts_with_no_answers_is_refused(self):
        self.refused("Answers", ask, {**ASK, "lifts": "Go"})


class HeaderFields(unittest.TestCase):
    """The header fields the question, step and answer writers set or keep (TD-426)."""

    STEP = "\n**Step:** Send it.\n"
    HELD = "**Due:** 2026-02-01\n**Asks again:** 2026-01-20\n**Doer:** infra\n**Scope:** docs\n"

    def test_a_due_that_is_no_date_is_refused(self):
        for write in (ask, step):
            with self.subTest(writer=write.__name__):
                with self.assertRaisesRegex(L.Refused, "Due is a date, YYYY-MM-DD, not 'soon'"):
                    write(due="soon")
                self.assertIn("**Due:** 2026-02-01\n", write(due="2026-02-01"))

    def test_a_header_ask_takes_the_new_sentence(self):
        entry = ENTRY.replace("**Status:** Open\n", "**Status:** Open\n**Ask:** Should it wait?\n")
        out = ask(entry=entry)
        self.assertIn("**Ask:** Should it ship?\n", out.split("**Why:**")[0])
        self.assertNotIn("Should it wait?", out)

    def test_a_step_takes_the_header_ask_off(self):
        entry = ENTRY.replace("**Status:** Open\n", "**Status:** Open\n**Ask:** Should it wait?\n")
        out = L.step_entry(entry, LEDGER, "Pat", "Turn it on.", today=TODAY)
        self.assertNotIn("**Ask:**", out)

    def answered(self, gates: str) -> str:
        """An entry waiting on ``gates``, an answer standing on ``decision (Pat)``."""
        entry = ENTRY.replace("**Status:** Open\n", f"**Status:** Open\n**Blocked by:** {gates}\n{self.HELD}")
        return f"{entry}{self.STEP}\n**Log:**\n\n- 2026-01-14: answered: decision (Pat) — by Pat; answer \"yes\"\n"

    def applied(self, gates="decision (Pat)", by="s", why="done"):
        return L.applied_gate(self.answered(gates), LEDGER, by, why, today=TODAY, gate="decision (Pat)")

    def test_applied_takes_no_session_name_of_two_words(self):
        with self.assertRaisesRegex(L.Refused, "who applied it, 'two words', is a session's name"):
            self.applied(by="two words")

    def test_applied_takes_no_why_that_names_a_covering_entry(self):
        with self.assertRaisesRegex(L.Refused, "a why may not begin `covered by `"):
            self.applied(why="covered by TD-002")

    def test_applied_of_the_one_gate_takes_off_what_was_written_with_it(self):
        out = self.applied()
        for name in ("Blocked by", "Due", "Asks again", "Doer", "Scope"):
            self.assertNotIn(f"**{name}:**", out)

    def test_applied_of_one_of_two_gates_keeps_what_was_written_with_them(self):
        out = self.applied("decision (Pat), step (Pat)")
        self.assertIn("**Blocked by:** step (Pat)\n", out)
        self.assertIn(self.HELD, out)

    def test_a_delegate_is_refused_as_waiting_only_before_the_not_yets_day(self):
        ledger = LEDGER + "\nDelegates: helper for Pat (docs)\n"
        entry = ask({**ASK, "answers": "Ship | Wait", "lifts": "Ship"}, scope="docs")
        waiting, _ = L.answer_entry(entry, ledger, "Not yet", "Pat", today=TODAY, until="2026-01-20")

        def delegated(day: str):
            return L.answer_entry(waiting, ledger, "Ship", "Pat", today=day, delegate="helper")[1]["outcome"]

        with self.assertRaisesRegex(L.Refused, "waiting until 2026-01-20"):
            delegated("2026-01-19")
        self.assertEqual(delegated("2026-01-20"), "lifted")
        self.assertEqual(delegated("2026-01-21"), "lifted")


class FixtureList(unittest.TestCase):
    def test_the_asking_paragraph_names_every_case(self):
        text = (FIXTURES / "run.py").read_text(encoding="utf-8")
        paragraph = text.split("\n- ``asking/cases.json``", 1)[1].split("\n- ``", 1)[0]
        patterns = re.findall(r"``([^`]+)``", paragraph)
        cases = json.loads((FIXTURES / "asking" / "cases.json").read_text(encoding="utf-8"))["cases"]
        unnamed = [c["name"] for c in cases if not any(fnmatchcase(c["name"], p) for p in patterns)]
        self.assertEqual(unnamed, [])


if __name__ == "__main__":
    unittest.main()
