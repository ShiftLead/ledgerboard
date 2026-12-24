"""*Asking, stepping and answering* (SPEC): what the gate writers refuse, where the ``asking/`` fixtures do not
reach."""

import unittest

import ledgerboard as L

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


if __name__ == "__main__":
    unittest.main()
