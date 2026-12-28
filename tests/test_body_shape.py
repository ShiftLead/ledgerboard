"""The body's shape (v3.3, SPEC *The entry*, *The body's shape*, *The ledger writer*'s ``migrate-body``): what the
fixtures do not show — the ordinal's spelling, the Ask's one reading shared by ``check()`` and the sweep's item
text, the counting rule's prefix property, and ``migrate_body()``'s idempotence and its guard."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import ledgerboard as L  # noqa: E402
from ledgerboard import Refused  # noqa: E402

HEAD = "## TD-001: An invented entry\n\n**Priority:** Low\n**Added:** 2026-01-02\n**Status:** Open\n\n"


def entry(body: str) -> str:
    return HEAD + body + "\n"


def kinds(text: str) -> list[tuple[str, str]]:
    problems = L.body_problems(text)
    assert problems is not None, f"the entry is not read: {text!r}"
    return [(k, key) for k, key, _ in problems]


class EntryContext(unittest.TestCase):
    def test_read_and_fallbacks(self):
        self.assertEqual(L._entry_context(entry("**Why:** a.\n\n**Ask:** Go?\n\n**Context:** one\ntwo.")), "one two.")
        self.assertEqual(L._entry_context(entry("**Why:** a.\n\n**Ask:** Go?\n\n**Context**: because.")), "")
        self.assertEqual(L._entry_context(entry("**Why:** a.\n\n**Ask:** Go?")), "")
        self.assertEqual(L._entry_context("## TD-001: X\n\nnot a field\n"), "")

    def test_a_context_in_a_comment_is_not_the_sweeps(self):  # TD-262: the sweep reads its text comments dropped
        hidden = "<!-- t\n\n**Context:** template words\n-->"
        for body, want in ((f"{hidden}\n\n**Ask:** Go?\n\n**Context:** real.", "real."),
                           (f"**Ask:** Go?\n\n{hidden}", "")):
            texts = L._entry_texts(entry(body))
            self.assertEqual(L._entry_context(texts["TD-001"]), want)


class Ordinal(unittest.TestCase):
    def test_spelling(self):
        self.assertEqual([L._ordinal(n) for n in (1, 2, 3, 4, 11, 12, 13, 21, 22, 101, 111)],
                         ["1st", "2nd", "3rd", "4th", "11th", "12th", "13th", "21st", "22nd", "101st", "111th"])


class Leads(unittest.TestCase):
    def test_strict_lead(self):
        for line, name in (("**Why:** x", "Why"), ("**Why :** x", "Why"), ("**Fix (to design):** x", "Fix (to design)"),
                           ("**a:b:** x", "a:b")):
            lead = L.STRICT_LEAD_RE.match(line)
            assert lead, line
            self.assertEqual(lead.group("name"), name)
        for line in ("**:** x", "** Why:** x", "**Why** x", "**Why**: x"):
            self.assertIsNone(L.STRICT_LEAD_RE.match(line), line)

    def test_each_non_strict_form_is_lead_form(self):
        for lead, key in (("**Done when** x", "done when"), ("**Done when**: x", "done when"), ("**:** x", ""),
                          ("** Why:** x", "why")):
            self.assertEqual(kinds(entry(f"**Why:** a.\n\n{lead}")), [("lead-form", key)], lead)

    def test_a_refused_entry_is_not_read(self):
        self.assertIsNone(L.body_problems("no heading\n"))


class TheAsk(unittest.TestCase):
    def test_comment_spans_over_the_raw_body(self):
        text = entry("**Why:** a.\n\n**Ask:** Go? <!-- a\n\n**Context:** x -->")
        self.assertEqual(L.body_problems(text), [])
        self.assertEqual(L._entry_ask(text, "the title"), "Go?")

    def test_an_empty_ask_reads_the_title(self):
        text = entry("**Why:** a.\n\n**Ask:** <!-- c -->")
        self.assertEqual(kinds(text), [("field-lines", "ask")])
        self.assertEqual(L._entry_ask(text, "the title"), "the title")

    def test_the_ask_is_its_line(self):  # v4.0
        for past in ("\n\nThe review is done.", "\nor not?", "\n\n**Done when** it is."):
            text = entry(f"**Why:** a.\n\n**Ask:** Go?{past}")
            self.assertEqual(L._entry_ask(text, "t"), "Go?")
            self.assertIn(("field-lines", "ask"), kinds(text))
        self.assertEqual(L._entry_ask(entry("**Ask:**\nGo?"), "the title"), "the title")  # no value on its line

    def test_an_ask_in_another_case_is_the_entrys(self):  # TD-318: a lead's name is matched by field_key()
        for lead in ("**ask :**", "**ASK:**", "**Ask :**"):
            self.assertEqual(L._entry_ask(entry(f"**Why:** a.\n\n{lead} Go?"), "the title"), "Go?", lead)
            two = entry(f"**Why:** a.\n\n{lead} Go\nor not?")
            self.assertEqual(kinds(two), [("field-lines", "ask")], lead)
            self.assertEqual(L.migrate_body(two), entry(f"**Why:** a.\n\n{lead} Go or not?"), lead)

    def test_a_non_strict_ask_is_no_ask(self):  # v4.0
        for lead in ("**Ask** Go?", "**Ask**: Go?"):
            text = entry(f"**Why:** a.\n\n{lead}")
            self.assertEqual((L._entry_ask(text, "the title"), kinds(text)), ("the title", [("lead-form", "ask")]))

    def test_ask_missing_reads_the_section(self):  # v4.0; an entry the parts refuse is read from its heading down
        refused = "## TD-001: X\n\n**Status:** Open\nnot a field\n\n"
        for head in (HEAD, refused):
            for body, has in (("**Ask:** Go?", True), ("**ask :** Go?", True), ("**Why:** a.\n**Ask:** Go?", False),
                              ("```\n\n**Ask:** Go?\n```", False), ("**Ask** Go?", False), ("**Ask (later):** Go?", False)):
                self.assertEqual(L._has_ask(head + body + "\n"), has, (head, body))

    def test_the_first_ask_outside_a_comment_is_the_entrys(self):  # TD-207
        for hidden in ("**Ask:**", "**Ask:** Template?", "**Ask:** Template? --> and <!-- more"):
            body = f"**Why:** a.\n\n<!-- t\n\n{hidden}\n-->\n\n"
            self.assertEqual(L._entry_ask(entry(body + "**Ask:** Real question?"), "the title"), "Real question?")
            self.assertEqual(L._entry_ask(entry(body + "**Fix:** b."), "the title"), "the title")
        # after the real one, and a lead that only opens a comment
        self.assertEqual(L._entry_ask(entry("**Ask:** One?\n\n<!-- t\n\n**Ask:** Two?\n-->"), "t"), "One?")
        self.assertEqual(L._entry_ask(entry("**Ask:** One? <!-- t\n\n**Ask:** Two?\n-->"), "t"), "One?")

    def test_a_tab_indented_ask_is_not_flagged(self):
        self.assertEqual(kinds(entry("**Why:** a.\n\n\t**Ask:** Go?")), [])

    def test_a_lowercase_quoted_ask_is_flagged(self):
        self.assertEqual(kinds(entry("**Why:** a.\n\n> **ask:** Go?")), [("glued-lead", "ask")])

    def test_an_ask_inside_a_comment_is_never_flagged(self):
        # TD-176: a commented-out template's Ask, empty or running past its line, is no field-lines fault
        for hidden in ("**Ask:**", "**Ask:** Go?\nmore", "**Ask:** Go? -->\n<!-- x"):
            body = f"**Why:** a.\n\n<!-- template\n\n{hidden}\n-->\n\n**Fix:** b."
            self.assertEqual(L.body_problems(entry(body)), [], hidden)
            self.assertEqual(Counting.flags(Counting(), entry(body), entry("**Why:** a.\n\n**Fix:** b.")), [])
        # the Ask outside the comment is still read
        self.assertEqual(kinds(entry("<!-- t\n\n**Ask:**\n-->\n\n**Ask:**")), [("field-lines", "ask")])


class Counting(unittest.TestCase):
    LEDGER = "# Ledger\n\nLedgerboard: 2\n\n"

    def flags(self, new: str, old: str | None) -> list[tuple[str, str]]:
        return [(r["level"], r["text"].split(":", 1)[1].split("`")[0].strip())
                for r in L._body_records(self.LEDGER + new, None if old is None else self.LEDGER + old)]

    def test_a_lower_count_makes_no_new_text(self):
        two = entry("**Why:** a.\n\n**Done when** one.\n\n**Done when** two.")
        one = entry("**Why:** a.\n\n**Done when** one.")
        self.assertEqual(self.flags(one, two), [("info", "the 1st")])
        self.assertEqual(self.flags(two, one), [("info", "the 1st"), ("error", "the 2nd")])

    def test_respelling_keeps_the_text(self):
        a = L.body_problems(entry("**Why:** a.\n\n**Done when** x"))
        b = L.body_problems(entry("**Why:** a.\n\n**done when** x"))
        self.assertEqual(a, b)

    def test_old_none_is_info_and_not_standing(self):
        recs = L._body_records(self.LEDGER + entry("**Why** a."), None)
        self.assertEqual([(r["level"], r["standing"]) for r in recs], [("info", False)])


class Migrate(unittest.TestCase):
    def test_idempotent(self):
        text = entry("**Why** a.\n**Fix:** b.\n\n**Done when**: c.")
        once = L.migrate_body(text)
        self.assertNotEqual(once, text)
        self.assertEqual(L.migrate_body(once), once)
        self.assertEqual(L.body_problems(once), [])

    def test_a_clean_non_canonical_entry_is_left_as_it_is(self):
        text = "## TD-001: X\n\n**Status:** Open\n**Priority:** Low\n\n**Why:** a.\n\n\n"
        self.assertEqual(L.migrate_body(text), text)

    def test_an_entry_parts_refuses_is_refused(self):
        with self.assertRaises(Refused):
            L.migrate_body("## TD-001: X\n\nnot a field\n")

    def test_a_declared_name_is_refused(self):
        text = entry("**Why:** a.\n\n**Owner.** b.")
        with self.assertRaises(Refused):
            L.migrate_body(text, ("Owner",))
        with self.assertRaises(Refused):
            L.migrate_body(entry("**Why:** a.\n\n**Team.** b."), ("Team",))
        self.assertIn("**Note:** b.", L.migrate_body(entry("**Why:** a.\n\n**Note.** b.")))

    def test_an_ask_in_a_comment_is_neither_counted_nor_rewritten(self):  # TD-207
        hidden = "<!-- t\n\n**Ask:** Template\nover lines?\n-->"
        for body, want in (
                (f"{hidden}\n\n**Ask:** Real\nquestion?\n\nMore.",
                 f"{hidden}\n\n**Ask:** Real question?\n\n**Context:**\n\nMore."),
                (f"**Ask:** Real\nquestion?\n\n{hidden}\n\n**Fix:** b.",
                 f"**Ask:** Real question?\n\n{hidden}\n\n**Fix:** b."),
                (f"{hidden}\n\n**Why** a.", f"{hidden}\n\n**Why:** a.")):
            once = L.migrate_body(entry(body))
            self.assertEqual(once, L.canonical(entry(want)))
            self.assertEqual((L.migrate_body(once), L.body_problems(once)), (once, []))
        with self.assertRaisesRegex(Refused, "2 Ask sections"):
            L.migrate_body(entry(f"{hidden}\n\n**Ask:** One\nmore?\n\n**Ask:** Two?"))

    def test_a_context_in_a_comment_does_not_refuse_the_move(self):  # TD-262
        hidden = "<!-- t\n\n**Context:** template words\n-->"
        for body, want in (
                (f"{hidden}\n\n**Ask:** Real\nquestion?\n\nMore.",
                 f"{hidden}\n\n**Ask:** Real question?\n\n**Context:**\n\nMore."),
                (f"**Ask:** Real\nquestion?\n\nMore.\n\n{hidden}",
                 f"**Ask:** Real question?\n\n**Context:**\n\nMore.\n\n{hidden}")):
            once = L.migrate_body(entry(body))
            self.assertEqual(once, L.canonical(entry(want)))
            self.assertEqual((L.migrate_body(once), L.body_problems(once)), (once, []))
        with self.assertRaisesRegex(Refused, "Context section beside"):
            L.migrate_body(entry(f"{hidden}\n\n**Ask:** One\nmore?\n\nMore.\n\n**Context:** real."))

    def test_an_unmigrated_entry_is_read_by_its_old_leads(self):  # v4.0: migrate-body stays, for a late ledger
        old = "**Why** a.\n\n**Ask** Go?\n\nThe review is done.\n\n**Fix**: b.\n\n**Done when** c."
        want = "**Why:** a.\n\n**Ask:** Go?\n\n**Context:**\n\nThe review is done.\n\n**Fix:** b.\n\n**Done when:** c."
        self.assertEqual(L.migrate_body(entry(old)), entry(want))
        with self.assertRaisesRegex(Refused, "2 Ask sections"):
            L.migrate_body(entry("**Ask** One?\n\n**Ask:** Two?"))

    def test_an_old_lead_in_a_comment_ends_no_ask(self):  # v4.0 reads it as prose, so the words after it are the Ask's
        hidden = "<!-- t\n\n**Fix** hidden\n-->"
        once = L.migrate_body(entry(f"**Ask:** Go?\n\n{hidden}\n\nMore."))
        self.assertEqual(once, entry(f"**Ask:** Go?\n\n**Context:**\n\n{hidden}\n\nMore."))
        self.assertEqual((L.migrate_body(once), L.body_problems(once)), (once, []))

    def test_only_a_label_is_respelled(self):  # TD-404
        for para, want in (("**Done when** x", "**Done when:** x"), ("**Name.** x", "**Name:** x"),
                           ("**Name**: x", "**Name:** x"), ("**Name**", "**Name:**"),
                           ("**Name** <!-- c -->", "**Name:** <!-- c -->"), ("**Team** x", "**Team:** x")):
            self.assertEqual(L.migrate_body(entry(f"**Why:** a.\n\n{para}"), ("Team",)),
                             entry(f"**Why:** a.\n\n{want}"), para)

    def test_a_run_on_bold_opening_is_refused(self):  # TD-404
        for para in ("**12 open orders** wait.", "**Related work**\nThe other build.", "**Why ship?** Because."):
            with self.assertRaisesRegex(L.Refused, "runs on into its paragraph", msg=para):
                L.migrate_body(entry(f"**Why:** a.\n\n{para}"))

    def test_a_closer_that_opens_bold_is_refused(self):  # TD-404
        for para in ("**Step 2 (90%, **14** tests).** Merged.", "**Measured: **14** tests.** Then more.",
                     "**Step (**14** of 20).** x", "**Sum (of **all**).**",
                     "**Measured: **14\ntests** done."):
            with self.assertRaisesRegex(L.Refused, "opens another bold run", msg=para):
                L.migrate_body(entry(f"**Why:** a.\n\n{para}"))

    def test_what_stands_around_the_closer_says_whether_it_opens_bold(self):  # TD-436
        opens = [(f"Step {last}", ".") for last in (" ", "\t", "(", "[", "{")]  # whatever follows
        opens += [(f"Step{last}", after) for last in ",:.)]}%-\"" for after in ("a", "1")]  # before a letter or digit
        closes = [("Step ", ""), ("Step ", " a"), ("Step(", "\ta")]  # nothing, or whitespace, follows
        closes += [(f"Step{last}", after) for last in "s1" for after in ("a", "1", ".", "(")]
        closes += [(f"Step{last}", after) for last in ",:.)]}>%-\"" for after in (".", "(")]
        for want, cases in ((True, opens), (False, closes)):
            for bold, after in cases:
                self.assertIs(L._closer_opens(bold, after, f"{after} b**"), want, (bold, after))

    def test_a_closer_with_no_later_bold_in_its_paragraph_opens_none(self):  # TD-436
        for bold, after in (("Step ", "14"), ("Step (", "14"), ("Step:", "14")):
            self.assertFalse(L._closer_opens(bold, after, f"{after} tests.\nMore."), bold)
        for tail in ("", "\n\nSee **this**."):  # a later `**` in the next paragraph is not the closer's
            self.assertEqual(L.migrate_body(entry(f"**Why:** a.\n\n**Measured: **14 tests.{tail}")),
                             entry(f"**Why:** a.\n\n**Measured:**14 tests.{tail}"), tail)

    def test_a_comment_in_a_label_is_refused(self):
        with self.assertRaises(Refused):
            L.migrate_body(entry("**Why:** a.\n\n**Done <!-- c --> when** b."))

    def test_two_asks_are_refused(self):  # TD-221
        with self.assertRaisesRegex(Refused, "2 Ask sections"):
            L.migrate_body(entry("**Ask:** One\nmore?\n\n**Ask:** Two?"))

    def test_a_comment_in_a_wrapped_ask_is_refused(self):  # TD-221: joined, the comment would be gone
        for ask in ("Go <!-- c -->\nahead?", "Go\nahead? <!-- c -->", "Go\n<!-- c -->\nahead?", "Go <!-- a\nb --> ahead?",
                    "Go <!-- a\nb\nc --> ahead?"):
            with self.subTest(ask=ask), self.assertRaisesRegex(Refused, "holds a comment or a code span"):
                L.migrate_body(entry(f"**Why:** a.\n\n**Ask:** {ask}"))

    def test_a_hard_break_in_a_wrapped_ask_is_refused(self):
        with self.assertRaises(Refused):
            L.migrate_body(entry("**Why:** a.\n\n**Ask:** Go  \nahead?"))

    def test_a_heading_or_rule_in_a_wrapped_ask_is_refused(self):
        for line in ("# A heading", "---", "===", "***"):
            with self.assertRaises(Refused, msg=line):
                L.migrate_body(entry(f"**Why:** a.\n\n**Ask:** Go?\nmore\n{line}"))

    def test_the_event_names_are_refused(self):
        with self.assertRaises(Refused):
            L.migrate_body(entry("**Why:** a.\n\n**Event (live).** b."))


if __name__ == "__main__":
    unittest.main()
