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


class WriterRefusals(unittest.TestCase):
    """What the writers of a question, a step and an answer must not write (TD-424)."""

    ASK = {"ask": "Build it?"}
    ASKED = "\n**Ask:** Build it?\n"

    def writers(self):
        """Each writer of a gate or an answer, as ``fn(text, ledger)``."""
        return {
            "ask_entry": lambda t, led: L.ask_entry(t, led, "pat", self.ASK, today=TODAY),
            "step_entry": lambda t, led: L.step_entry(t, led, "pat", "Send it.", today=TODAY),
            "answer_entry": lambda t, led: L.answer_entry(t, led, "yes", "pat", today=TODAY),
            "applied_gate": lambda t, led: L.applied_gate(t, led, "s", "done", today=TODAY),
            "found_gate": lambda t, led: L.found_gate(t, led, "s", "done", today=TODAY),
            "done_entry": lambda t, led: L.done_entry(t, led, by="pat", today=TODAY),
            "design_entry": lambda t, led: L.design_entry(t, led, by="pat", pickable=True, waits=False, today=TODAY),
            "live_gate_entry": lambda t, led: L.live_gate_entry(t, led, "TD-002", "r@main", "x.md", today=TODAY),
            "covered_parts": lambda t, led: L.covered_parts(t, led, []),
        }

    def refused(self, text, led, message: str):
        for name, write in self.writers().items():
            with self.subTest(writer=name, text=text), self.assertRaisesRegex(L.Refused, message):
                write(text, led)

    def test_an_archived_entry_is_not_written(self):
        for status in L.ARCHIVED_WORDS:
            text = entry(1, "**Blocked by:** decision (pat)\n", self.ASKED).replace("Open", status.title())
            self.refused(text, ledger(), "TD-001 is archived — only an open entry is written")

    def test_a_text_that_is_no_string_is_refused(self):
        for text, led in ((None, ledger()), (entry(1).encode(), ledger()), (entry(1), None)):
            self.refused(text, led, "this writer takes one entry's text and the ledger's")

    def test_a_text_that_is_not_one_entry_is_refused(self):
        for text in ("", "No heading here.\n", entry(1) + "\n" + entry(2)):
            self.refused(text, ledger(), "this writer takes one entry's text$")

    def test_an_item_that_reads_as_no_gate_is_not_left_beside_one(self):
        for item in ("decision pat", "step pat", "Decision: pat"):
            text = entry(1, f"**Blocked by:** {item}\n")
            for name in ("ask_entry", "step_entry"):
                with self.subTest(item=item, writer=name), self.assertRaisesRegex(L.Refused, "which is read as no gate"):
                    self.writers()[name](text, ledger())

    def test_a_gate_written_twice_is_one_gate(self):
        for twice in ("decision (pat), decision (pat)", "decision (pat), decision (Pat)"):
            with self.subTest(twice=twice):
                text = entry(1, f"**Blocked by:** {twice}\n", self.ASKED)
                out, got = L.answer_entry(text, ledger(), "not now, say more", "pat", today=TODAY)
                self.assertEqual((got["outcome"], got["gate"]), ("answered", "decision (pat)"))
                self.assertIn('- 2026-01-15: answered: decision (pat) — by pat', out)

    def test_a_ledger_with_no_people_line_is_refused(self):
        led = "# Ledger\n\nLedgerboard: 4\n"
        text = entry(1, "**Blocked by:** decision (pat)\n", self.ASKED)
        for name in ("ask_entry", "step_entry", "answer_entry", "done_entry", "design_entry"):
            with self.subTest(writer=name), self.assertRaisesRegex(L.Refused, "has no `People:` line"):
                self.writers()[name](entry(1) if name == "design_entry" else text, led)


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
