"""A moved ledger (SPEC *A moved ledger*) where a fixture cannot say it: what an edit makes an error, and what the
writers log."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import ledgerboard as L
from ledgerboard import ledger as W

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


class GateReading(unittest.TestCase):
    """How a person's gate and its sections are read off an entry (TD-435)."""

    STEP = "\n**Step:** Send it.\n"

    def held(self, body: str = "", fields: str = "", gate: str = "step (pat)") -> str:
        return entry(1, f"**Blocked by:** {gate}\n{fields}", body)

    def gate_of(self, text: str) -> dict:
        """The person's gate of ``text``, which has one."""
        got = L.person_gate(text)
        assert got is not None, text
        return got

    def flag_texts(self, text: str, kind: str) -> list[str]:
        return [r["text"] for r in L.check(text, "", today=TODAY) if r["kind"] == kind]

    def test_only_a_moved_ledger_has_a_steps_key(self):
        for raw in (None, "step (pat)"):
            with self.subTest(raw=raw):
                self.assertNotIn("steps", L.parse_gates(raw))
                self.assertIn("steps", L.parse_gates(raw, moved=True))

    def test_a_moved_ledger_flags_an_undeclared_field_but_no_gate_field(self):
        fields = "**Due:** 2026-02-01\n**Asks again:** 2026-01-20\n**Doer:** infra\n**Scope:** pat\n**Area:** x\n"
        text = "# Ledger\n\nLedgerboard: 4\nPeople: pat\nFields: Owner = a | b\n\n" + self.held(self.STEP, fields)
        flags = self.flag_texts(text, "undeclared-field")
        self.assertEqual(len(flags), 1, flags)
        self.assertIn("field 'area'", flags[0])

    def test_a_step_inside_a_comment_is_not_read(self):
        text = self.held("\n<!--\n\n**Step:** Hidden.\n\n-->\n" + self.STEP)  # its lead starts a section
        self.assertEqual(self.gate_of(text)["sentence"], "Send it.")
        self.assertEqual(self.flag_texts(ledger(text), "gate-no-sentence"), [])

    def test_a_day_that_is_no_date_is_not_given(self):
        for value in ("soon", "2026-02-30"):
            got = self.gate_of(self.held(self.STEP, f"**Due:** {value}\n**Asks again:** {value}\n"))
            with self.subTest(value=value):
                self.assertEqual((got["due"], got["asks_again"]), (None, None))
        got = self.gate_of(self.held(self.STEP, "**Due:** 2026-02-01\n**Asks again:** 2026-01-20\n"))
        self.assertEqual((got["due"], got["asks_again"]), ("2026-02-01", "2026-01-20"))

    def test_a_step_with_no_words_has_no_sentence_and_is_flagged(self):
        for lead in ("Step", "Last step"):
            text = self.held(f"\n**{lead}:**\n")
            with self.subTest(lead=lead):
                self.assertIsNone(self.gate_of(text)["sentence"])
                self.assertEqual(len(self.flag_texts(ledger(text), "gate-no-sentence")), 1)

    def test_a_step_that_runs_past_its_line_is_flagged(self):  # LB-589
        for lead in ("Step", "Last step"):
            for body in (f"**{lead}:** Send it,\nthen say so.", f"**{lead}:** Send it.\n\nThen say so.",
                         f"**{lead}:**\nSend it."):
                text = ledger(self.held(f"\n{body}\n"))
                with self.subTest(body=body):
                    flags = self.flag_texts(text, "field-lines")
                    self.assertEqual(len(flags), 1, flags)
                    self.assertIn(f"`**{lead.lower()}:**`", flags[0])
                    self.assertIn(f"`**{lead.capitalize()}:** <the step>`", flags[0])
                    self.assertNotIn("migrate-body", flags[0])
                    self.assertNotIn("Ask", flags[0])

    def test_a_step_below_ledgerboard_4_or_with_no_words_is_not_field_lines(self):  # LB-589
        over = ledger(self.held("\n**Step:** Send it,\nthen say so.\n"))
        self.assertEqual(self.flag_texts(over.replace("Ledgerboard: 4", "Ledgerboard: 3"), "field-lines"), [])
        for body in ("**Step:**", "**Step:** <!-- c -->", "<!--\n\n**Step:** a\nb\n\n-->"):
            with self.subTest(body=body):
                self.assertEqual(self.flag_texts(ledger(self.held(f"\n{body}\n")), "field-lines"), [])

    def test_an_edit_that_runs_a_step_past_its_line_is_an_error_and_an_old_one_stands(self):  # LB-589
        good = ledger(self.held("\n**Step:** Send it.\n"))
        over = ledger(self.held("\n**Step:** Send it,\nthen say so.\n"))
        self.assertIn(("TD-001", "field-lines", "error"), found(over, good))
        self.assertIn(("TD-001", "field-lines", "info"), found(over, over))
        moving = over.replace("Ledgerboard: 4", "Ledgerboard: 2")  # a move's own old entries are judged alike
        self.assertIn(("TD-001", "field-lines", "info"), found(over, moving))

    def test_words_below_an_empty_lead_are_not_the_sentence(self):  # LB-592
        for gate, lead in (("step (pat)", "Step"), ("step (pat)", "Last step"), ("decision (pat)", "Ask")):
            for body in (f"**{lead}:**\nSend it,\nthen say so.", f"**{lead}:**\n\nSend it.",
                         f"**{lead}:** <!-- c -->\nSend it.", f"**{lead}:** <!-- c\n--> Send it."):
                text = self.held(f"\n{body}\n", gate=gate)
                with self.subTest(body=body):
                    self.assertIsNone(self.gate_of(text)["sentence"])
                    self.assertEqual(len(self.flag_texts(ledger(text), "gate-no-sentence")), 1)
                    self.assertEqual(len(self.flag_texts(ledger(text), "field-lines")), 1)  # both, on purpose
                    need, = L.person_needs([ledger(text)], today=TODAY)
                    self.assertEqual(need["sentence"], "x")  # the title, never a line from below

    def test_a_comment_after_the_words_leaves_them_the_sentence(self):  # LB-592
        text = self.held("\n**Step:** Send it. <!-- c\n-->\n")
        self.assertEqual(self.gate_of(text)["sentence"], "Send it.")

    def test_a_header_ask_with_a_later_closing_comment_keeps_the_fields_after_it(self):  # LB-592
        for close in ("b -->", "b --> more"):
            text = self.held(f"\n{self.STEP}\n").replace(
                "**Blocked by:**", f"**Ask:** Go? <!-- a\n{close}\n**Due:** 2026-12-05\n**Blocked by:**")
            with self.subTest(close=close):
                read = L._entry_texts(ledger(text))["TD-001"]
                self.assertEqual(L.entries(read)[0]["fields"], L.entries(text)[0]["fields"])
                need, = L.person_needs([ledger(text)], today=TODAY)
                self.assertEqual(need["due"], "2026-12-05")

    def test_a_comment_closing_its_own_line_opens_no_section(self):  # LB-592
        for glued in ("**Last step:** Other.", "**Context:** Other."):
            text = self.held(f"\n**Step:** Send it. <!-- c\n-->\n{glued}\n")
            with self.subTest(glued=glued):
                need, = L.person_needs([ledger(text)], today=TODAY)
                self.assertEqual((need["sentence"], need["context"]), ("Send it.", None))
                self.assertEqual(self.flag_texts(ledger(text), "gate-no-sentence"), [])

    def test_words_glued_to_a_closing_comment_open_no_section_or_entry(self):  # LB-592
        for glued in ("**Context:** Other.", "## TD-009: Other"):
            text = self.held(f"\n**Step:** Send it. <!-- c\n-->{glued}\n")
            with self.subTest(glued=glued):
                self.assertEqual(list(L._entry_texts(ledger(text))), ["TD-001"])
                need, = L.person_needs([ledger(text)], today=TODAY)
                self.assertEqual((need["sentence"], need["context"]), ("Send it.", None))

    def test_a_comment_before_the_lead_still_leaves_the_line_empty(self):  # LB-592
        for before in ("<!-- z -->", "<!-- y\nz -->"):
            text = self.held(f"\n{before}**Step:** <!-- a\n--> Send it.\n")
            with self.subTest(before=before):
                self.assertIsNone(self.gate_of(text)["sentence"])
                self.assertEqual(len(self.flag_texts(ledger(text), "gate-no-sentence")), 1)

    def test_covers_are_a_decisions_alone(self):
        body = self.STEP + "\n**Ask:** Build it?\n\n**Covers:** TD-002\n"
        self.assertEqual(self.gate_of(self.held(body))["covers"], [])
        self.assertEqual(self.gate_of(self.held(body, gate="decision (pat)"))["covers"], ["TD-002"])

    def test_the_first_covers_is_the_one_read(self):  # TD-478: an empty one before it listed nothing to some
        body = "\n**Ask:** Build it?\n\n**Covers:**\n\n**Covers:** TD-002\n"
        top = self.held(body, gate="decision (pat)")
        part = entry(2, "**Part of:** TD-001\n**Blocked by:** decision (pat)\n")
        self.assertEqual(self.gate_of(top)["covers"], [])
        self.assertEqual(L.covered_parts(top, ledger(), [part]), [])

    def test_a_covers_list_ends_with_its_line(self):
        body = "\n**Ask:** Build it?\n\n**Covers:** TD-002, TD-003\nTD-004\n"
        top = self.held(body, gate="decision (pat)")
        parts = [entry(n, "**Part of:** TD-001\n**Blocked by:** decision (pat)\n") for n in (2, 3, 4)]
        self.assertEqual((L.person_gate(top) or {}).get("covers"), ["TD-002", "TD-003"])
        self.assertEqual(L.covered_parts(top, ledger(), parts), ["TD-002", "TD-003"])

    def test_a_renumber_rewrites_a_covers_list_that_names_the_entry_twice(self):
        top = self.held("\n**Ask:** Build it?\n\n**Covers:** TD-3, TD-003\n", gate="decision (pat)")
        self.assertIn("**Covers:** TD-130, TD-130\n",
                      L.edit_entry(top, "rename_ref", old="TD-3", new="TD-130", same_entry=True))

    def test_every_reader_of_a_covers_list_takes_the_one_split(self):  # TD-478
        def semicolons(words):
            out, at = [], 0
            for x in words.split("\n", 1)[0].split(";"):
                out.append((at + len(x) - len(x.lstrip()), x.strip()))
                at += len(x) + 1
            return out

        body = "\n**Ask:** Build it?\n\n**Covers:** TD-002; TD-003\n"
        top = self.held(body, gate="decision (pat)")
        parts = [entry(n, "**Part of:** TD-001\n**Blocked by:** decision (pat)\n") for n in (2, 3)]
        with mock.patch.object(L, "_covers_items", semicolons):
            self.assertEqual(self.gate_of(top)["covers"], ["TD-002", "TD-003"])
            self.assertEqual(L.covered_parts(top, ledger(), parts), ["TD-002", "TD-003"])
            self.assertEqual(L.question_sections(body)["covers"], "TD-002; TD-003")
            self.assertIn("**Covers:** TD-002; TD-13\n",
                          L.edit_entry(top, "rename_ref", old="TD-3", new="TD-13", same_entry=True))
            records = L.person_needs([ledger(top, *parts)], TODAY)
            self.assertEqual([(r["id"], r["covers"]) for r in records], [("TD-001", ["TD-002", "TD-003"])])

    def test_an_unknown_person_is_blamed_on_the_people_line_only_where_there_is_one(self):
        one = self.held(self.STEP)
        for text, why in (("# Ledger\n\nLedgerboard: 4\n\n" + one, "the ledger's README has no `People:` line"),
                          (ledger(one, people="robin"), "the ledger's `People:` does not list pat"),
                          (ledger(one, people=""), "the ledger's `People:` does not list pat")):
            flags = self.flag_texts(text, "gate-person-unknown")
            with self.subTest(why=why):
                self.assertEqual(len(flags), 1, flags)
                self.assertIn(why, flags[0])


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


class CoveredArchived(unittest.TestCase):
    """Which parts of an entry are refused an archive as covered (SPEC *A covered part's gate goes with the
    question*), TD-484."""

    GATE = "**Blocked by:** decision (pat)\n"
    ASK = "\n**Ask:** Build it?\n"
    ANSWERED = '\n**Log:**\n- 2026-01-03: answered: decision (pat) — by pat; answer "Stop"\n'

    def plan(self, covers: str, major: int = 4) -> dict:
        """The plan to archive TD-003: an answered part of TD-002, which is not the ledger's first entry and whose
        question covers ``covers``."""
        first = entry(1)
        top = entry(2, self.GATE, f"{self.ASK}\n**Covers:** {covers}\n")
        part = entry(3, f"**Part of:** TD-002\n{self.GATE}", self.ASK + self.ANSWERED)
        return L.archive_plan(ledger(first, top, part, entry(4, "**Part of:** TD-002\n"), major=major), "", "TD-003")

    def test_a_covered_part_is_refused_where_its_parent_is_not_the_first_entry(self):
        with self.assertRaisesRegex(L.Refused, "TD-003 is a covered part of TD-002"):
            self.plan("TD-003")

    def test_a_part_its_parents_question_does_not_cover_is_archived(self):
        self.assertEqual(self.plan("TD-004"), {"successor": None, "rewire": []})

    def test_below_4_no_part_is_covered(self):
        self.assertEqual(self.plan("TD-003", major=2), {"successor": None, "rewire": []})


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


class PersonsOwn(unittest.TestCase):
    """What keeps a session from taking off what is the person's (TD-430)."""

    STEP = "\n**Step:** Send it.\n"

    def found(self, text: str, by: str = "s", gate: str | None = None):
        return L.found_gate(text, ledger(people="pat, robin"), by, "done", today=TODAY, gate=gate)

    def test_below_4_an_entry_with_a_decision_is_archived_as_before(self):
        one = entry(1, "**Blocked by:** decision (pat)\n")
        self.assertEqual(L.archive_plan(ledger(one, major=2), "", "TD-001"), {"successor": None, "rewire": []})
        with self.assertRaisesRegex(L.Refused, "the question is theirs"):
            L.archive_plan(ledger(one), "", "TD-001")

    def test_a_step_with_answers_or_lifts_alone_is_a_look(self):
        for lead in ("**Answers:** Works | Not right: <what>", "**Lifts:** Works"):
            text = entry(1, "**Blocked by:** step (pat)\n", f"{self.STEP}\n{lead}\n")
            with self.subTest(lead=lead), self.assertRaisesRegex(L.Refused, "is a look"):
                self.found(text)

    def test_found_takes_no_session_name_of_two_words(self):
        with self.assertRaisesRegex(L.Refused, "who found it, 'two words', is a session's name"):
            self.found(entry(1, "**Blocked by:** step (pat)\n", self.STEP), by="two words")

    def test_found_of_one_of_two_gates_keeps_what_was_written_with_them(self):
        kept = "**Due:** 2026-02-01\n**Asks again:** 2026-01-20\n**Doer:** infra\n**Scope:** docs\n"
        text = entry(1, f"**Blocked by:** decision (robin), step (pat)\n{kept}", self.STEP)
        out, _ = self.found(text, gate="step (pat)")
        self.assertIn("**Blocked by:** decision (robin)\n", out)
        self.assertIn(kept, out)

    def test_a_decision_taken_off_beside_a_step_keeps_what_was_written_with_them(self):
        readme = "# Ledger\n\nLedgerboard: 4\nPeople: pat, robin\n"
        kept = "**Due:** 2026-02-01\n**Asks again:** 2026-01-20\n**Doer:** infra\n**Scope:** docs\n"
        text = entry(1, f"**Blocked by:** decision (robin), step (pat)\n{kept}", self.STEP)
        led = W.Ledger("ledger", {"ledger/README.md": readme, "ledger/TD-001.md": text}, v2=True)
        left = {"Blocked by": "step (pat)"}
        writes = (
            ("lift", lambda: W.plan_lift(led, "TD-001", "decision (robin)", "robin", answer="Go", today=TODAY)),
            ("set", lambda: W.plan_edit(led, "set", "TD-001", fields=left, by="robin", today=TODAY)))
        for name, write in writes:
            with self.subTest(write=name):
                out = write().changes["ledger/TD-001.md"] or ""
                self.assertIn("**Blocked by:** step (pat)\n", out)
                for line in kept.splitlines(keepends=True):
                    self.assertIn(line, out)

    def test_a_last_step_found_done_leaves_an_entry_with_another_gate_open(self):
        readme = "# Ledger\n\nLedgerboard: 4\nPeople: pat, robin\n"
        text = entry(1, "**Blocked by:** decision (robin), step (pat)\n", "\n**Last step:** Send it.\n")
        led = W.Ledger("ledger", {"ledger/README.md": readme, "ledger/TD-001.md": text}, v2=True)
        plan = W.plan_found(led, "TD-001", "done", "s", gate_="step (pat)", today=TODAY)
        self.assertFalse(plan.info["archived"])
        self.assertEqual(list(plan.changes), ["ledger/TD-001.md"])
        self.assertIn("**Blocked by:** decision (robin)\n", plan.changes["ledger/TD-001.md"] or "")


class Presses(unittest.TestCase):
    """Who may press **Done…** and **Back to design…**, and which presses are refused (TD-429)."""

    def presses(self, text: str, **kw):
        """Each press, as ``(name, fn)``."""
        return (("done_entry", lambda: L.done_entry(text, ledger(), today=TODAY, **kw)),
                ("design_entry", lambda: L.design_entry(text, ledger(), today=TODAY, pickable=True, waits=False,
                                                        **kw)))

    def refused(self, message: str, text: str = entry(1), **kw):
        for name, press in self.presses(text, **kw):
            with self.subTest(press=name, **kw), self.assertRaisesRegex(L.Refused, message):
                press()

    def test_exactly_one_of_by_and_session_says_who_pressed(self):
        for who in ({}, {"by": "pat", "session": "s"}):
            self.refused("say who pressed", **who)

    def test_a_session_name_of_two_words_is_not_who_pressed(self):
        self.refused("a session's name is of .*, not 'two words'", session="two words")

    def test_a_pr_that_is_not_the_forges_number_is_not_logged(self):
        for pr in (0, -1, True, "7", 7.0):
            with self.subTest(pr=pr), self.assertRaisesRegex(L.Refused, "a PR is the forge's number"):
                L.design_entry(entry(1), ledger(), by="pat", pickable=True, waits=False, today=TODAY,
                               pr=pr)  # pyright: ignore[reportArgumentType] no forge number: must be refused

    def test_design_writes_nothing_over_an_archived_parent_with_an_unknown_status(self):
        files = {"ledger/README.md": ledger(),
                 "ledger/TD-002.md": entry(2, "**Part of:** TD-001\n**Kind:** live-check\n"),
                 "ledger/archive/TD-001.md": entry(1).replace("Open", "Paused")}
        led = W.Ledger("ledger", files, v2=True)
        with self.assertRaisesRegex(L.Refused, "a Status outside the closed set, so it takes no Log line"):
            W.plan_design(led, "TD-002", by="pat", today=TODAY)

    def not_sent_back(self, one: str, two: str, resolve=None, old: str = ""):
        """``design TD-002`` is refused as one that nothing lets the press take; ``old`` is TD-001 archived."""
        files = {"ledger/README.md": ledger(), "ledger/TD-002.md": two}
        files["ledger/archive/TD-001.md" if old else "ledger/TD-001.md"] = old or one
        led = W.Ledger("ledger", files, v2=True)
        with self.assertRaisesRegex(L.Refused, "nothing sends it back to design"):
            W.plan_design(led, "TD-002", by="pat", resolve=resolve, today=TODAY)

    def test_design_asks_whether_the_entry_itself_is_pickable(self):
        self.not_sent_back(entry(1, "**Kind:** build\n"),
                           entry(2, "**Kind:** build\n**Blocked by:** until 2099-01-01\n"))

    def test_design_does_not_count_an_archived_blocker_as_one_still_open(self):
        self.not_sent_back("", entry(2, "**Kind:** design-first\n**Blocked by:** TD-001\n"),
                           old=entry(1).replace("Open", "Resolved"))

    def test_design_does_not_read_another_repos_blocker_as_the_open_entry_of_its_number(self):
        self.not_sent_back(entry(1), entry(2, "**Kind:** design-first\n**Blocked by:** other#TD-001\n"),
                           resolve=lambda item: ("archived", ""))

    def test_a_covered_part_with_a_step_alone_is_refused_for_its_step(self):
        parent = entry(1, "**Blocked by:** decision (pat)\n", "\n**Ask:** Build it?\n\n**Covers:** TD-002\n")
        part = entry(2, "**Part of:** TD-001\n**Blocked by:** step (pat)\n", "\n**Step:** Send it.\n")
        with self.assertRaisesRegex(L.Refused, "carries a step, which has its own Done"):
            L.done_entry(part, ledger(), by="pat", parent=parent, today=TODAY)
        with self.assertRaisesRegex(L.Refused, "waits on the person"):
            L.design_entry(part, ledger(), by="pat", pickable=True, waits=False, parent=parent, today=TODAY)


class PersonsGateGoing(unittest.TestCase):
    """Which heads account for a person's gate that an entry loses (SPEC *A gate that goes away*, TD-463)."""

    README = "docs/ledger/README.md"
    ONE, TWO, FIVE = (f"docs/ledger/TD-{n:03}.md" for n in (1, 2, 5))
    OLD = "docs/ledger/archive/TD-001.md"
    STEP = "**Blocked by:** step (pat)\n"
    LAST = "\n**Last step:** Send it.\n"
    ASK = "\n**Ask:** Build it?\n\n**Lifts:** Go\n\n**Answers:** Go | Not yet\n"

    def tree(self, files: dict) -> dict:
        return {self.README: ledger(people="pat, robin"), **files}

    def flags(self, base: dict, head: dict) -> list:
        return L.tripwire(self.tree(base), self.tree(head), "build: work (session s-1)", "acme/widgets")

    def kinds(self, base: dict, head: dict) -> list:
        return [kind for kind, _ in self.flags(base, head)]

    def written(self, base: dict, plan) -> dict:
        """The head a writer's plan makes of ``base``."""
        head = {**base, **plan(W.Ledger("docs/ledger", self.tree(base), v2=True)).changes}
        return {path: text for path, text in head.items() if text is not None and path != self.README}

    def test_only_a_plain_step_is_found_done(self):
        step = "\n**Step:** Send it.\n"
        for name, more, want in (
                ("a plain step", "", []),
                ("a look", "\n**Answers:** Works | Not right: <what>\n", ["tripwire-found"]),
                ("answers", "\n**Answers:** Sent | Held\n", ["tripwire-found"]),
                ("lifts", "\n**Lifts:** Sent\n", ["tripwire-found"])):
            head = entry(1, "", f"{step}{more}\n**Log:**\n- {TODAY}: gate found done: step (pat) — by s; sent\n")
            with self.subTest(step=name):
                self.assertEqual(self.kinds({self.ONE: entry(1, self.STEP, step + more)}, {self.ONE: head}), want)

    def test_done_is_no_press_on_an_entry_with_an_open_part(self):
        text = entry(1, "**Blocked by:** decision (pat)\n", self.ASK)
        made, why = L.done_entry(text, ledger(), by="pat", today=TODAY)
        gone = L.edit_entry(made, "archive", why=why, pointer=why, as_is=True, today=TODAY)
        part = entry(2, "**Part of:** TD-001\n")
        self.assertEqual(self.flags({self.ONE: text}, {self.OLD: gone}), [])
        [(kind, said)] = self.flags({self.ONE: text, self.TWO: part}, {self.OLD: gone, self.TWO: part})
        self.assertEqual(kind, "tripwire-road")
        self.assertIn("Done… is refused on an entry with an open part", said)

    def test_a_last_step_answered_leaves_an_entry_with_an_open_part_or_another_gate_open(self):
        part = {self.TWO: entry(2, "**Part of:** TD-001\n")}
        for name, base in (
                ("an open part", {self.ONE: entry(1, self.STEP, self.LAST), **part}),
                ("another gate", {self.ONE: entry(1, "**Blocked by:** decision (robin), step (pat)\n", self.LAST)})):
            with self.subTest(name):
                head = self.written(base, lambda led: W.plan_answer(led, "TD-001", "done", "pat",
                                                                    gate_="step (pat)", today=TODAY))
                self.assertIn(self.ONE, head)
                self.assertNotIn(self.OLD, head)
                self.assertEqual(self.flags(base, head), [])

    def test_an_entry_gone_from_its_number_is_read_only_at_a_new_one_that_holds_its_gate_lines(self):
        logged = f"\n**Step:** Send it.\n\n**Log:**\n- {TODAY}: gate added: step (pat)\n"
        one = entry(1, self.STEP, logged)
        same = entry(2, self.STEP, logged)  # another entry, alike in its title, its gate and its Log
        new = entry(5, self.STEP, logged)
        bare = entry(5, self.STEP, "\n**Step:** Send it.\n")
        with self.subTest("given a new number"):
            self.assertEqual(self.flags({self.ONE: one}, {self.FIVE: new}), [])
        for name, base, head in (
                ("an open entry the base held", {self.ONE: one, self.TWO: same}, {self.TWO: same}),
                ("an archived entry the base held",
                 {self.ONE: one, "docs/ledger/archive/TD-002.md": same}, {"docs/ledger/archive/TD-002.md": same}),
                ("a new one without its gate lines", {self.ONE: one}, {self.FIVE: bare})):
            with self.subTest(name):
                [(kind, said)] = self.flags(base, head)
                self.assertEqual(kind, "tripwire-unanswered")
                self.assertIn("TD-001 drops step (pat)", said)

    def test_a_lift_whose_covered_part_is_gone_is_no_write_of_the_persons(self):
        base = {self.ONE: entry(1, "**Blocked by:** decision (pat)\n", f"{self.ASK}\n**Covers:** TD-002\n"),
                self.TWO: entry(2, "**Part of:** TD-001\n**Blocked by:** decision (pat)\n")}
        head = self.written(base, lambda led: W.plan_answer(led, "TD-001", "Go", "pat", today=TODAY))
        self.assertEqual(self.flags(base, head), [])
        del head[self.TWO]
        self.assertIn(("tripwire-road", "TD-001 lifts decision (pat), and not by the person's own write: covered "
                       "part TD-002 lacks its file"), self.flags(base, head))


class Sweep(unittest.TestCase):
    """Which gates a moved ledger's sweep files a build entry for, and lifts (TD-431)."""

    def sweep(self, gates: str, results: dict) -> dict:
        text = ledger(entry(1, f"**Blocked by:** {gates}\n"))
        return L.sweep([text, ""], [], results, TODAY, TODAY, repo="acme/widgets")

    def test_an_entry_with_the_person_by_a_step_or_a_decision_files_no_build(self):
        results = {("TD-001", "feed"): "error"}
        for held in ("step (pat)", "decision (pat)"):
            with self.subTest(held=held):
                self.assertEqual(self.sweep(f"{held}, event (feed)", results)["builds"], [])
        self.assertEqual([b["gate"] for b in self.sweep("event (feed)", results)["builds"]], ["event (feed)"])

    def test_a_persons_gate_is_never_read_as_an_event(self):
        # an event named by the tail of the person's gate, cut as an event's is: the step is still not lifted by it
        got = self.sweep("step (pat), event (at)", {("TD-001", "at"): "passed"})
        self.assertEqual([x["gate"] for x in got["lifts"]], ["event (at)"])

    def test_a_gate_written_twice_is_run_once(self):
        for gate in ("until 2026-01-10", "event (feed)"):
            with self.subTest(lift=gate):
                got = self.sweep(f"{gate}, {gate}", {("TD-001", "feed"): "passed"})
                self.assertEqual([x["gate"] for x in got["lifts"]], [gate])
        got = self.sweep("event (feed), event (feed)", {("TD-001", "feed"): "error"})
        self.assertEqual([b["gate"] for b in got["builds"]], ["event (feed)"])

    def test_a_check_that_gave_no_evidence_has_none_written(self):
        got = self.sweep("event (feed)", {("TD-001", "feed"): "error"})["builds"]
        direct = L.check_build(entry(1), "event (feed)", "unwritten")
        for b in (*got, direct):
            with self.subTest(wrong=b["wrong"]):
                self.assertIsNone(b["evidence"])
                self.assertNotIn("What the sweep read", b["why"])
                self.assertNotIn("None", b["why"])

    def test_an_unknown_wrong_is_refused(self):
        with self.assertRaisesRegex(L.Refused, "not 'slow'"):
            L.check_build(entry(1), "event (feed)", "slow")

    def test_check_filed_gives_the_ids_of_its_own_gate_alone(self):
        text = entry(1)
        for gate, tid in (("event (feed)", "TD-7"), ("event (other)", "TD-8"), ("event (feed)", "TD-9")):
            text = L.log_check_filed(text, gate, tid, "host", TODAY)
        self.assertEqual(L.check_filed(text, "event (feed)"), ["TD-7", "TD-9"])
        self.assertEqual(L.check_filed(text, "event (other)"), ["TD-8"])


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


class GoneGates(unittest.TestCase):
    """When a covered part may drop its gate, and what of a write the head must hold (TD-464)."""

    README = "# Ledger\n\nLedgerboard: 4\n\nPeople: pat, robin\n"
    GATE = "**Blocked by:** decision (pat)\n"
    QUESTION = "\n**Ask:** Build it?\n\n**Lifts:** Go\n\n**Answers:** Go | Stop\n"
    COVERS = QUESTION + "\n**Covers:** TD-002\n"
    STOOD = '- 2026-01-03: answered: decision (pat) — by pat; answer "Stop"\n'
    UNANSWERED = "which TD-001's question covers, and TD-001 takes no answer that lifts it"
    STILL_ASKED = "while TD-001's question still stands and was not asked again without it"

    def tree(self, top: str, part: str) -> dict[str, str]:
        return {"docs/ledger/README.md": self.README, "docs/ledger/TD-001.md": top, "docs/ledger/TD-002.md": part}

    def part(self, *lines: str, gate: str = "") -> str:
        return entry(2, f"**Part of:** TD-001\n{gate}", "\n**Log:**\n" + "".join(f"- {x}\n" for x in lines))

    def flags(self, part_lines: tuple[str, ...], top_lines: str = "", body: str = COVERS, stood: str = STOOD,
              gate: str = GATE):
        """The flags of a head whose part has lost its gate, over a base where ``stood`` is on the covering entry;
        ``gate`` is what the head's covering entry still waits on."""
        added = "2026-01-02: gate added: decision (pat)"
        base = self.tree(entry(1, self.GATE, self.COVERS + "\n**Log:**\n" + stood), self.part(added, gate=self.GATE))
        head = self.tree(entry(1, gate, body + "\n**Log:**\n" + stood + top_lines), self.part(added, *part_lines))
        return L.tripwire(base, head, "build: work (session s-1)", "acme/widgets")

    def refused(self, why: str, got) -> None:
        self.assertEqual([k for k, _ in got], ["tripwire-covered"], got)
        self.assertIn(why, got[0][1])

    def test_a_part_drops_its_gate_only_with_a_line_that_says_how(self):
        self.refused("with no gate applied or gate lifted line", self.flags(()))
        self.refused("with no gate applied or gate lifted line",
                     self.flags(("2026-01-15: gate applied: step (pat) — by s-1; did it",)))

    def test_a_parts_lift_needs_an_answer_that_lifts_that_gate_on_the_covering_entry(self):
        lifted = ('2026-01-15: gate lifted: decision (pat) — by pat; answer "Go"',)
        for name, top in (
                ("no line", ""),
                ("a lift that is no answer", "- 2026-01-15: gate lifted: decision (pat) — by pat; override: no time\n"),
                ("an answer on another gate", '- 2026-01-15: gate lifted: step (pat) — by pat; answer "done"\n')):
            with self.subTest(name):
                self.refused(self.UNANSWERED, self.flags(lifted, top))

    APPLIED = ("2026-01-15: gate applied: decision (pat) — by s-1; covered by TD-001; did it",)

    def test_an_applied_part_stays_covered_until_the_same_gate_is_asked_again_without_it(self):
        for name, top, body in (
                ("nothing new on the covering entry", "", self.COVERS),
                ("another line about the gate", '- 2026-01-15: answered: decision (pat) — by pat; answer "Stop"\n',
                 self.QUESTION),
                ("another gate asked again", "- 2026-01-15: asked again: step (pat)\n", self.QUESTION),
                ("asked again, still naming it", "- 2026-01-15: asked again: decision (pat)\n", self.COVERS)):
            with self.subTest(name):
                self.refused(self.STILL_ASKED, self.flags(self.APPLIED, top, body))

    def test_an_applied_part_is_released_by_the_question_asked_again_or_anew(self):
        for name, top in (("asked again", "- 2026-01-15: asked again: decision (pat)\n"),
                          ("applied, then another", "- 2026-01-15: gate applied: decision (pat) — by s-1; did it\n")):
            with self.subTest(name):
                self.assertEqual(self.flags(self.APPLIED, top, self.QUESTION), [])

    def test_another_line_about_the_gate_drops_it_from_no_part(self):
        asked = "- 2026-01-15: asked again: decision (pat)\n"
        applied = "- 2026-01-15: gate applied: decision (pat) — by s-1; did it\n"
        for line in ('answered: decision (pat) — by pat; answer "Stop"', "gate found done: decision (pat) — by s-1; did"):
            for name, kw in (("asked again without it", {"top_lines": asked, "body": self.QUESTION}),
                             ("the covering gate gone too", {"top_lines": applied, "gate": ""})):
                with self.subTest(line=line, top=name):
                    self.refused("with no gate applied or gate lifted line", self.flags((f"2026-01-15: {line}",), **kw))

    def test_an_applied_part_needs_an_answer_that_stood(self):
        self.refused("and no answer of the person's stood on TD-001's at the base",
                     self.flags(self.APPLIED, body=self.QUESTION, stood=""))


class CoveredAnew(unittest.TestCase):
    """Which writes of one entry would cover a part (SPEC *A covered part's gate goes with the question*), TD-466."""

    GATE = "**Blocked by:** decision (pat)\n"
    ASK = "\n**Ask:** Build it?\n"

    def led(self, part: str, covers: str = "TD-002") -> W.Ledger:
        """TD-001 asks, its Covers listing ``covers``; TD-002 is ``part``."""
        top = entry(1, self.GATE, f"{self.ASK}\n**Covers:** {covers}\n")
        files = {"ledger/README.md": ledger(), "ledger/TD-001.md": top, "ledger/TD-002.md": part,
                 "ledger/TD-003.md": entry(3)}
        return W.Ledger("ledger", files, v2=True)

    def part(self, fields: str = "**Part of:** TD-001\n", body: str = "") -> str:
        return entry(2, fields, body)

    def writes(self, led: W.Ledger) -> dict:
        """A ``set`` and an ``edit`` of TD-002 that leave its gate and its parent as they are."""
        return {"set": lambda: W.plan_edit(led, "set", "TD-002", fields={"Priority": "High"}, today=TODAY),
                "edit": lambda: W.plan_edit(led, "edit", "TD-002", section="Why", words="Changed.", today=TODAY)}

    def test_a_part_covered_already_takes_a_write_that_covers_nothing_new(self):
        held = self.part(f"**Part of:** TD-001\n{self.GATE}")
        for name, write in self.writes(self.led(held)).items():
            with self.subTest(write=name):
                self.assertIn("ledger/TD-002.md", write().changes)

    def test_the_covering_entry_takes_a_write_that_covers_nothing_new(self):  # TD-488
        led = self.led(self.part(f"**Part of:** TD-001\n{self.GATE}"))
        for name, write in (
                ("set", lambda: W.plan_edit(led, "set", "TD-001", fields={"Priority": "High"}, today=TODAY)),
                ("edit", lambda: W.plan_edit(led, "edit", "TD-001", section="Why", words="Changed.", today=TODAY))):
            with self.subTest(write=name):
                self.assertIn("ledger/TD-001.md", write().changes)

    def test_a_listed_part_without_the_gate_takes_a_write(self):
        for name, write in self.writes(self.led(self.part())).items():
            with self.subTest(write=name):
                self.assertIn("ledger/TD-002.md", write().changes)

    def test_a_part_its_parent_does_not_list_takes_the_parents_gate(self):
        led = self.led(self.part(), covers="TD-003")
        out = W.plan_edit(led, "set", "TD-002", fields={"Blocked by": "decision (pat)"}, ask="Build it?",
                          today=TODAY).changes["ledger/TD-002.md"] or ""
        self.assertIn(self.GATE, out)

    def test_a_listed_part_is_not_covered_by_a_set_or_an_ask_of_its_own(self):
        led = self.led(self.part())
        for name, write in (
                ("set", lambda: W.plan_edit(led, "set", "TD-002", fields={"Blocked by": "decision (pat)"},
                                            ask="Build it?", today=TODAY)),
                ("ask", lambda: W.plan_ask(led, "TD-002", "**Ask:** Build it?\n", today=TODAY))):
            with self.subTest(write=name), self.assertRaisesRegex(L.Refused, "TD-001's question would cover TD-002"):
                write()

    def test_a_question_covers_a_part_that_already_carries_its_gate(self):
        files = {"ledger/README.md": ledger(), "ledger/TD-001.md": entry(1),
                 "ledger/TD-002.md": self.part(f"**Part of:** TD-001\n{self.GATE}", self.ASK)}
        question = "**Ask:** Build it?\n\n**Covers:** TD-002\n"
        out = W.plan_ask(W.Ledger("ledger", files, v2=True), "TD-001", question, person="pat", today=TODAY).changes
        self.assertEqual(list(out), ["ledger/TD-001.md"])  # the part has the gate: nothing to write on it
        self.assertIn("**Covers:** TD-002", out["ledger/TD-001.md"] or "")

    def test_a_part_whose_own_question_covers_parts_is_not_covered(self):
        files = {"ledger/README.md": ledger(), "ledger/TD-001.md": entry(1),
                 "ledger/TD-002.md": self.part(f"**Part of:** TD-001\n{self.GATE}",
                                               f"{self.ASK}\n**Covers:** TD-003\n"),
                 "ledger/TD-003.md": entry(3, f"**Part of:** TD-002\n{self.GATE}")}
        with self.assertRaisesRegex(L.Refused, "TD-002, whose own question covers parts"):
            W.plan_ask(W.Ledger("ledger", files, v2=True), "TD-001", "**Ask:** Build it?\n\n**Covers:** TD-002\n",
                       person="pat", today=TODAY)

    def test_an_entry_with_the_gate_is_not_moved_under_a_question_that_lists_it(self):
        led = self.led(self.part(self.GATE, self.ASK))
        with self.assertRaisesRegex(L.Refused, "TD-001's question would cover TD-002"):
            W.plan_edit(led, "set", "TD-002", fields={"Part of": "TD-001"}, today=TODAY)


class LetsGo(unittest.TestCase):
    """What the writer's command line says of the parts a write released (TD-466)."""

    def test_a_release_names_the_parts_it_lets_go(self):
        gate = "**Blocked by:** decision (pat)\n"
        top = entry(1, gate, "\n**Ask:** Build it?\n\n**Covers:** TD-002, TD-003\n\n**Log:**\n\n"
                    '- 2026-01-14: answered: decision (pat) — by pat; answer "Stop"\n')
        with tempfile.TemporaryDirectory() as d:
            for name, text in (("README.md", ledger()), ("TD-001.md", top),
                               *((f"TD-{n:03}.md", entry(n, f"**Part of:** TD-001\n{gate}")) for n in (2, 3))):
                Path(d, name).write_text(text, encoding="utf-8")
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                code = W.main(["applied", "TD-1", "--why", "done", "--session", "s-1", "--ledger", d,
                               "--today", TODAY])
            self.assertEqual(code, 0, err.getvalue())
            self.assertIn("check — lets go: TD-002, TD-003 (read each: a session can take it at once)\n",
                          err.getvalue())


class ActMissing(unittest.TestCase):
    """What a write made that the head lacks, called as it stands (TD-464): none of the person road's writers changes
    a gate's section, or leaves a link unrewritten in one, so no tree reaches these."""

    BASE = entry(1, "**Blocked by:** decision (pat)\n", "\n**Context:** Old.\n")
    MADE = entry(1, "", "\n**Context:** See [the notes](TD-003.md).\n")

    def missing(self, head: str, archived: bool = False) -> str | None:
        return L._act_missing(self.BASE, self.MADE, head, archived)

    def test_a_section_the_write_changed_is_missed_unless_the_gate_is_asked_anew(self):
        lost = "the context section as that write leaves it"
        self.assertEqual(self.missing(entry(1)), lost)
        self.assertEqual(self.missing(self.BASE.replace("**Blocked by:** decision (pat)\n", "")), lost)
        self.assertIsNone(self.missing(entry(1, "**Blocked by:** decision (pat)\n")))
        self.assertEqual(self.missing(entry(1, "**Blocked by:** decision (pat)\n"), archived=True), lost)

    def test_an_archived_entrys_section_may_have_its_links_rewritten(self):
        moved = self.MADE.replace("(TD-003.md)", "(../TD-003.md)")
        self.assertIsNone(self.missing(moved, archived=True))
        self.assertIsNone(self.missing(self.MADE, archived=True))
        self.assertEqual(self.missing(moved), "the context section as that write leaves it")



class MoveTakesNoGateOff(unittest.TestCase):
    """The limits of the move check's one excuse, and of what it takes for a parted entry (TD-467)."""

    OLD = "# Ledger\n\nLedgerboard: 2\n"
    NEW = "# Ledger\n\nLedgerboard: 4\nMoved from: 0123abc\nPeople: pat\n"
    SAM = "decision (sam)"
    APPLIED = "2026-01-15: gate applied: decision (sam) — by s-1; did it"

    def tree(self, readme: str, *entries: str) -> dict[str, str]:
        return {"docs/ledger/README.md": readme,
                **{f"docs/ledger/{e.split()[1].rstrip(':')}.md": e for e in entries}}

    def held(self, n: int, *gates: str, log: tuple[str, ...] = (), fields: str = "", why: str = "Invented.") -> str:
        blocked = f"**Blocked by:** {', '.join(gates)}\n" if gates else ""
        text = entry(n, fields + blocked, "\n**Log:**\n" + "".join(f"- {x}\n" for x in log) if log else "")
        return text.replace("Invented.", why)

    def flagged(self, base: tuple[str, ...], head: tuple[str, ...]) -> list[str]:
        got = L.tripwire(self.tree(self.OLD, *base), self.tree(self.NEW, *head), "ledger: move", "acme/widgets")
        self.assertEqual({k for k, _ in got} - {"tripwire-move"}, set(), got)
        return [words.split(" at the base")[0] for _, words in got]

    def test_an_unlisted_persons_gate_goes_for_a_listed_persons_once_applied(self):
        head = self.held(1, "decision (pat)", log=(self.APPLIED,))
        self.assertEqual(self.flagged((self.held(1, self.SAM),), (head,)), [])

    def test_the_applied_line_is_a_new_one_for_that_gate(self):
        lost = [f"TD-001 held {self.SAM}"]
        for name, log in (("another person's gate", "2026-01-15: gate applied: decision (alex) — by s-1; did it"),
                          ("another kind of gate", "2026-01-15: gate applied: step (sam) — by s-1; did it"),
                          ("another act on the gate", "2026-01-15: gate lifted: decision (sam) — by sam; override: no time")):
            with self.subTest(name):
                head = self.held(1, "decision (pat)", log=(log,))
                self.assertEqual(self.flagged((self.held(1, self.SAM),), (head,)), lost)
        with self.subTest("a line the base had"):
            head = self.held(1, "decision (pat)", log=(self.APPLIED,))
            self.assertEqual(self.flagged((self.held(1, self.SAM, log=(self.APPLIED,)),), (head,)), lost)

    def test_what_stands_in_its_place_is_a_listed_persons_and_new(self):
        with self.subTest("another unlisted person's"):
            head = self.held(1, "decision (alex)", log=(self.APPLIED,))
            self.assertEqual(self.flagged((self.held(1, self.SAM),), (head,)), [f"TD-001 held {self.SAM}"])
        with self.subTest("a gate that already stood beside it"):
            base = self.held(1, self.SAM, "step (pat)")
            head = self.held(1, "step (pat)", log=(self.APPLIED,))
            self.assertEqual(self.flagged((base,), (head,)), [f"TD-001 held {self.SAM}"])

    def test_a_listed_persons_gate_has_no_such_excuse(self):
        base = self.held(1, "decision (pat)")
        head = self.held(1, "step (pat)", log=("2026-01-15: gate applied: decision (pat) — by s-1; did it",))
        self.assertEqual(self.flagged((base,), (head,)), ["TD-001 held decision (pat)"])

    def parted(self, part_of: str) -> str:
        return self.held(2, "decision (pat)", fields=f"**Part of:** {part_of}\n",
                         why=f"Parted from {part_of}, which carried two people's gates: one entry takes one person's.")

    def test_a_gate_parted_onto_a_new_entry_is_held(self):
        base = (self.held(1, "decision (pat)"),)
        self.assertEqual(self.flagged(base, (self.held(1), self.parted("TD-001"))), [])

    def test_an_entry_the_base_had_is_no_parted_one(self):
        base = (self.held(1, "decision (pat)"), self.parted("TD-001"))
        self.assertEqual(self.flagged(base, (self.held(1), self.parted("TD-001"))), ["TD-001 held decision (pat)"])

    def test_a_part_of_another_repos_entry_is_no_parted_one(self):
        base = (self.held(1, "decision (pat)"),)
        self.assertEqual(self.flagged(base, (self.held(1), self.parted("gadgets#TD-001"))),
                         ["TD-001 held decision (pat)"])


class PartedPart(unittest.TestCase):
    """What makes an entry ``Part of`` another a part parted from it: the note opening its Why or a Log line."""

    NOTE = "parted from TD-001, which carried two people's gates"
    WHY = "P" + NOTE[1:] + ": one entry takes one person's."

    def part_of(self, why: str = "Invented.", log: tuple[str, ...] = ()) -> int | None:
        held = MoveTakesNoGateOff().held(2, fields="**Part of:** TD-001\n", why=why, log=log)
        return L._parted_part_of(held)

    def test_the_why_alone_or_a_log_line_alone_says_so(self):
        self.assertEqual(self.part_of(why=self.WHY), 1)
        self.assertEqual(self.part_of(log=("2026-01-15: " + self.NOTE,)), 1)

    def test_a_note_that_opens_no_line_makes_no_part(self):
        self.assertIsNone(self.part_of())
        self.assertIsNone(self.part_of(why=f"It was {self.NOTE}."))
        self.assertIsNone(self.part_of(log=(f"2026-01-15: asked whether it was {self.NOTE}",)))


class UnreadBoardFiles(unittest.TestCase):
    """Which files of a board directory count as unread items (TD-467)."""

    def test_only_an_md_file_of_the_board_itself_that_is_not_the_readme(self):
        listing = {"b": ["README.md", "notes.md", "notes.txt", "old.md/", "archive/", "2026-01-05-00000001.md"],
                   "b/archive": ["stray.md", "2026-01/"], "b/archive/2026-01": ["notes.md"]}
        files = {"b/notes.md": "x", "b/notes.txt": "x", "b/archive/stray.md": "x", "b/archive/2026-01/notes.md": "x"}
        skipped = {p for p, _ in L.board_dir_problems("b", listing.get, files.get)}
        self.assertLessEqual({"README.md", "notes.txt", "old.md/", "archive/stray.md", "archive/2026-01/notes.md"},
                             skipped)  # each is skipped or unreadable, and still not one of these
        self.assertEqual([p for p, _ in L.unread_board_files("b", listing.get, files.get)],
                         ["2026-01-05-00000001.md", "notes.md"])


if __name__ == "__main__":
    unittest.main()
