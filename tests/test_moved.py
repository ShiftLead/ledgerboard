"""A moved ledger (SPEC *A moved ledger*) where a fixture cannot say it: what an edit makes an error, and what the
writers log."""

import unittest

import ledgerboard as L

TODAY = "2026-01-15"


def ledger(*entries: str, major: int = 4, people: str = "pat") -> str:
    return f"# Ledger\n\nLedgerboard: {major}\n\nPeople: {people}\n\n" + "\n".join(entries)


def entry(n: int, fields: str = "", body: str = "") -> str:
    return f"## TD-{n:03}: x\n\n**Priority:** Low\n**Status:** Open\n{fields}\n**Why:** Invented.\n{body}"


def found(text: str, old: str) -> set[tuple[str | None, str, str]]:
    return {(r["id"], r["kind"], r["level"]) for r in L.check(text, "", old=old, today=TODAY)}


class Edits(unittest.TestCase):
    ASK = "\n**Ask:** Build it?\n"
    COVERS = ASK + "\n**Covers:** TD-002\n"
    PART = entry(2, "**Part of:** TD-001\n**Blocked by:** decision (pat)\n")

    def test_dropping_a_covers_makes_the_parts_flag_the_edits_own(self):
        gate = "**Blocked by:** decision (pat)\n"
        old = ledger(entry(1, gate, self.COVERS), self.PART)
        self.assertEqual(found(old, old), set())
        new = ledger(entry(1, gate, self.ASK), self.PART)
        self.assertEqual(found(new, old), {("TD-002", "gate-no-sentence", "error")})

    def test_an_untouched_entrys_flag_stands(self):
        old = ledger(entry(1, "**Blocked by:** step (robin)\n"))
        self.assertEqual({lvl for _, _, lvl in found(old, old)}, {"info"})

    def test_a_person_taken_off_the_people_line_is_the_edits_own(self):
        one = entry(1, "**Blocked by:** decision (pat)\n", self.ASK)
        self.assertEqual(found(ledger(one, people="robin"), ledger(one)),
                         {("TD-001", "gate-person-unknown", "error")})

    def test_below_4_none_of_it_is_read(self):
        text = ledger(entry(1, "**Blocked by:** step (pat)\n"), major=2)
        self.assertEqual([r["kind"] for r in L.check(text, "", today=TODAY)], ["blocked-item"])


class CoveredWrites(unittest.TestCase):
    def test_a_release_with_no_question_asked_again_is_refused(self):
        # no writer reaches this: ``ask`` alone takes --release, and it always asks
        ledger = "# Ledger\n\nLedgerboard: 4\nPeople: Pat\n"
        head = "**Priority:** High\n**Type:** debt\n**Added:** 2026-01-02\n**Status:** Open\n"
        gate = "**Blocked by:** decision (Pat)\n"
        top = f"## TD-1: x\n\n{head}{gate}\n**Why:** Invented.\n\n**Covers:** TD-2\n"
        part = f"## TD-2: y\n\n{head}{gate}**Part of:** TD-1\n\n**Why:** Invented.\n"
        with self.assertRaisesRegex(L.Refused, "--release goes with a question asked again"):
            L.covered_writes(top, ledger, top, [part], today=TODAY, release=["TD-2"])


class Writers(unittest.TestCase):
    def test_a_step_gate_is_ordered_and_logged_as_a_gate(self):
        text = L.entry_text("TD-1", "x", {"Blocked by": "until 2026-02-01, step (pat)"}, {"Step": "Send it."},
                            filed={"today": TODAY, "who": "a", "session": "s", "words": "w"})
        self.assertIn("**Blocked by:** step (pat), until 2026-02-01\n", text)
        self.assertIn("- 2026-01-15: gate added: step (pat)\n", text)
        later = L.edit_entry(entry(1), "set", fields={"Blocked by": "step (pat)"}, today=TODAY)
        self.assertIn("- 2026-01-15: gate added: step (pat)", later)

    def test_a_note_takes_no_new_writers_prefix(self):
        for words in ("answered: yes", "asked again: x", "gate applied: x", "gate found done: x",
                      "sent back to design", "check filed: x"):
            with self.subTest(words=words), self.assertRaises(L.Refused):
                L.edit_entry(entry(1), "note", words=words, today=TODAY)


if __name__ == "__main__":
    unittest.main()
