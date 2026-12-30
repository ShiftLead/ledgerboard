"""*A new entry* (SPEC): a section that opens with a list, a table or a code block is written under its lead by every
writer of a section's text, and reads back as the text given (TD-572). The ``ledger_edit/`` fixtures hold the shapes
``entry_text()`` and ``edit`` write."""

import unittest

import ledgerboard as L

TODAY = "2026-01-15"
LEDGER = "# Ledger\n\nLedgerboard: 4\n\nPeople: Pat\n"
ENTRY = "## TD-001: x\n\n**Priority:** Low\n**Status:** Open\n\n**Why:** Invented.\n"
LIST = "- one\n- two"
NUMBERED = "3. three\n4. four"
TABLE = "a | b\n--|--\n1 | 2"
CODE = "```\nmake it\n\n**Name:** in the block\n```"


def sections(text: str) -> dict[str, str]:
    """{lead: the words after it, blank lines at both ends dropped}."""
    body = text.split("\n\n", 2)[2].rstrip("\n")
    return {lead: section[len(lead) + 4:].strip("\n ") for lead, section in L._entry_sections(body) if lead}


class UnderTheLead(unittest.TestCase):
    def test_each_shape_reads_back_as_given(self):
        for words in (LIST, NUMBERED, TABLE, CODE):
            with self.subTest(words=words):
                new = L.entry_text("TD-001", "x", {"Priority": "Low"}, [("Why", words), ("Fix", "after it.")])
                edited = L.edit_entry(ENTRY, "edit", section="Fix", words=words)
                self.assertEqual(sections(new)["Why:"], words)
                self.assertEqual(sections(edited)["Fix:"], words)
                self.assertEqual(L.canonical(new), new)
                self.assertEqual(L.canonical(edited), edited)

    def test_the_marker_decides_the_blank_line(self):
        for words, gap in (("1. one", "\n"), ("1) one", "\n"), ("+ one", "\n"), ("7) seven", "\n\n"),
                           ("-\n  under it", "\n\n"), ("   - indented", "\n"), ("~~~\nx\n~~~", "\n"),
                           ("|a|\n|:-:|\n|1|", "\n"), ("**Bold** words", " "), ("```x``` is code", " "),
                           ("1.5 times", " "), ("-1 is returned", " "), ("* * *", " "), ("a\n---", " ")):
            with self.subTest(words=words):
                got = L.edit_entry(ENTRY, "edit", section="Fix", words=words)
                self.assertIn(f"**Fix:**{gap}{words}", got)

    def test_a_question_writes_its_prose_sections_so_too(self):
        question = {"ask": "Should it ship?", "context": LIST, "recommended": TABLE, "caveats": CODE}
        got = L.ask_entry(ENTRY, LEDGER, "Pat", question, today=TODAY)
        for lead, words in (("Context:", LIST), ("Recommended:", TABLE), ("Caveats:", CODE)):
            self.assertIn(f"**{lead}**\n{words}", got)
        self.assertIn("**Ask:** Should it ship?", got)
        held = L.person_gate(got) or {}
        self.assertEqual((held.get("context"), held.get("recommended"), held.get("caveats")), (LIST, TABLE, CODE))

    def test_a_step_keeps_its_sentence_and_moves_its_context(self):
        got = L.step_entry(ENTRY, LEDGER, "Pat", "1. Turn it on.", context=NUMBERED, today=TODAY)
        self.assertIn("**Step:** 1. Turn it on.", got)
        self.assertIn(f"**Context:**\n\n{NUMBERED}", got)
        self.assertEqual((L.person_gate(got) or {}).get("context"), NUMBERED)

    def test_a_tool_question_moves_its_context(self):
        got = L.ask_gate(ENTRY, "Pat", "Should it ship?", LIST, ["Go", "Not yet"], ["Go"], "abc123", TODAY)
        self.assertIn(f"**Context:**\n{LIST}", got)


if __name__ == "__main__":
    unittest.main()
