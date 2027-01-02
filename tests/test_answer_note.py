"""The person's note beside an answer (SPEC *Asking, stepping and answering*): written after the answer's closing
quote, read apart from it, and deciding nothing."""

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import ledgerboard as L  # noqa: E402 the repo's root joins the path first
from ledgerboard import ledger as W  # noqa: E402 as above

TODAY = "2026-01-15"
GATE = "decision (pat)"
README = "# Ledger\n\nLedgerboard: 4\nPeople: pat, robin\nDelegates: lead for pat (wording)\n"
NOTE = 'only on "Fridays"; note the rota'


def entry(n=1, *, gate=GATE, more="", header="", sections="", log="gate added: decision (pat)"):
    return (f"## TD-{n:03}: Invented {n}\n\n**Priority:** Medium\n**Type:** debt\n**Added:** 2026-01-02\n"
            f"**Owner:** grinder\n**Kind:** build\n{header}**Status:** Open\n**Blocked by:** {gate}\n\n"
            f"**Why:** Invented.\n\n**Fix:** Write it.\n\n**Done when:** It is written.\n\n"
            f"**Ask:** Should the export be a file?\n\n**Lifts:** Go\n\n"
            f"**Answers:** Go — I'll build it | Wait — nothing changes | Not yet — nobody does anything\n\n{sections}"
            f"**Log:**\n- 2026-01-02: {log}\n{more}")


def answer(words, *, text=None, note=None, **kw):
    return L.answer_entry(text or entry(), README, words, "pat", today=TODAY, note=note, **kw)


def last(text):
    return L.log_lines(text)[-1]


def standing(text):
    got = L.answer_standing(text, GATE)
    assert got is not None, "no answer stands"
    return got


class Written(unittest.TestCase):
    def test_a_note_changes_nothing_but_its_own_bytes(self):
        for words, outcome, before in (("Go", "lifted", "\n"), ("Wait", "answered", "\n"),
                                       ("Not yet", "waiting", "; asks again")):
            with self.subTest(words=words):
                plain, got = answer(words)
                noted, also = answer(words, note=NOTE)
                self.assertEqual(got, also)
                self.assertEqual(got["outcome"], outcome)
                said = f'answer "{words}"'
                self.assertEqual(noted, plain.replace(said + before, f'{said}; note "{NOTE}"{before}'))
                self.assertNotEqual(noted, plain)

    def test_the_answer_and_the_note_read_back_apart(self):
        for words in ("Go", "Wait", "Not yet", 'use the "old" one', 'a "; note', 'ends with a quote"'):
            for note in (NOTE, 'x"; note "y', '"', "x; asks again 2026-02-01"):
                with self.subTest(words=words, note=note):
                    out, got = answer(words, note=note)
                    rec = last(out)
                    self.assertEqual((rec["label"], rec["note"]), (words, note))
                    if got["outcome"] == "waiting":
                        self.assertEqual(rec["asks_again"], "2026-02-14")

    def test_a_line_with_no_note_reads_as_before(self):
        out, _ = answer('say "Go"')
        self.assertNotIn("note", last(out))
        self.assertEqual(last(out)["label"], 'say "Go"')
        self.assertNotIn("note", standing(out))

    def test_the_standing_answer_gives_the_note_apart(self):
        out, _ = answer("Wait", note=NOTE)
        got = standing(out)
        self.assertEqual((got["words"], got["note"]), ("Wait", NOTE))

    def test_a_not_yet_still_waits_and_a_not_clear_still_answers_nothing(self):
        out, _ = answer("Not yet", note=NOTE)
        self.assertTrue(L.waiting_only(last(out)["label"]))
        self.assertIsNone(L.answer_standing(out, GATE))
        out, _ = answer("Not clear", note=NOTE)
        with self.assertRaisesRegex(L.Refused, "answers nothing"):
            L.applied_gate(out, README, "ao-1", "done", today=TODAY)


class Refusals(unittest.TestCase):
    def test_a_note_that_cannot_be_written(self):
        for why, note, said in (("empty", "", "needs its words"), ("blank", "  ", "needs its words"),
                                ("two lines", "a\nb", "one line"), ("too long", "x" * 501, "at most 500"),
                                ("a comment", "a <!-- b -->", "HTML comment")):
            with self.subTest(why=why), self.assertRaisesRegex(L.Refused, said):
                answer("Go", note=note)

    def test_five_hundred_characters_are_written(self):
        self.assertEqual(last(answer("Go", note="x" * 500)[0])["note"], "x" * 500)

    def test_a_delegate_takes_no_note(self):
        text = entry(header="**Scope:** wording\n")
        answer("Go", text=text, delegate="lead")  # the delegate's answer itself is written
        with self.assertRaisesRegex(L.Refused, "delegate's answer takes none"):
            answer("Go", text=text, delegate="lead", note=NOTE)

    def test_words_that_would_read_as_a_note_are_refused_by_every_writer(self):
        words = 'a"; note "b'
        with self.assertRaisesRegex(L.Refused, "start of a note"):
            answer(words)
        with self.assertRaisesRegex(L.Refused, "start of a note"):
            L.done_entry(entry(), README, today=TODAY, by="pat", words=words)
        for argv in (("set", "TD-1", "--blocked-by", "", "--by", "pat", "--answer", words),
                     ("lift", "TD-1", GATE, "--by", "pat", "--answer", words)):
            with self.subTest(argv=argv[0]), self.assertRaisesRegex(L.Refused, "start of a note"):
                if argv[0] == "set":
                    plan = W.plan_edit(led({"TD-001.md": entry()}), "set", "TD-1", fields={"Blocked by": ""}, by="pat",
                                       answer=words, today=TODAY)
                else:
                    plan = W.plan_lift(led({"TD-001.md": entry()}), "TD-1", GATE, "pat", answer=words, today=TODAY)
                self.fail(plan.changes)


def led(files):
    held = {"ledger/README.md": README, **{f"ledger/{n}": t for n, t in files.items()}}
    return W.Ledger("ledger", held, v2=True)


def run(files, *argv):
    """``argv`` run on a ledger of ``files``: (code, stderr, its files after)."""
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp, "ledger")
        d.mkdir()
        for name, text in {"README.md": README, **files}.items():
            (d / name).write_text(text, encoding="utf-8")
        q = Path(tmp, "q.md")
        q.write_text("**Ask:** Should the export be a file?\n", encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = W.main([str(q) if a == "Q" else a for a in argv] + ["--ledger", str(d), "--today", TODAY])
        return code, err.getvalue(), {str(p.relative_to(d)): p.read_text(encoding="utf-8") for p in d.rglob("*.md")}


STEP = ("## TD-001: Invented 1\n\n**Priority:** Medium\n**Type:** debt\n**Added:** 2026-01-02\n**Owner:** grinder\n"
        "**Kind:** build\n**Status:** Open\n**Blocked by:** step (pat)\n\n**Why:** Invented.\n\n**Fix:** Write it.\n\n"
        "**Done when:** It is written.\n\n**Last step:** Flip the switch.\n\n**Log:**\n- 2026-01-02: gate added: step (pat)\n")


class Judged(unittest.TestCase):
    """The merge check makes a noted answer again, and no tripwire is raised for it."""

    def pressed(self, files, plan, action="answer"):
        base = {"docs/ledger/README.md": README, **{f"docs/ledger/{n}": t for n, t in files.items()}}
        changes = plan(W.Ledger("docs/ledger", base, v2=True)).changes
        head = {k: v for k, v in {**base, **changes}.items() if v is not None}
        return base, head, f"shiftlead: person {action} TD-001 (session n/a)"

    def passes(self, base, head, subject):
        got = W.person_pr_verdict(base, head, subject, TODAY)
        self.assertEqual((got["carve_out"], got["review"]), (True, []))
        self.assertEqual(L.tripwire(base, head, subject, "acme/widgets"), [])

    def answering(self, words, note=NOTE):
        return lambda led: W.plan_answer(led, "TD-001", words, "pat", note=note, today=TODAY)

    def test_a_press_with_a_note(self):
        for words in ("Go", "Wait", "Not yet"):
            with self.subTest(words=words):
                base, head, subject = self.pressed({"TD-001.md": entry()}, self.answering(words))
                self.assertIn(f'; note "{NOTE}"', head["docs/ledger/TD-001.md"])
                self.passes(base, head, subject)

    def test_a_last_step(self):
        base, head, subject = self.pressed({"TD-001.md": STEP}, self.answering("Done"))
        self.assertIn(f'; note "{NOTE}"', head["docs/ledger/archive/TD-001.md"])
        self.passes(base, head, subject)

    def test_a_covered_part_carries_the_note(self):
        part = entry(2, header="**Part of:** TD-001\n").replace("**Ask:** Should the export be a file?\n\n", "")
        files = {"TD-001.md": entry(sections="**Covers:** TD-002\n\n"), "TD-002.md": part}
        base, head, subject = self.pressed(files, self.answering("Go"))
        self.assertIn(f'- {TODAY}: gate lifted: decision (pat) — by pat; answer "Go"; note "{NOTE}"\n',
                      head["docs/ledger/TD-002.md"])
        self.passes(base, head, subject)

    def test_a_left_answer(self):
        base, head, _ = self.pressed({"TD-001.md": entry()}, lambda led: W.plan_left_answer(
            led, "pat", "**Ask:** Should the export be a file?\n", "Wait", about="TD-001", note=NOTE, today=TODAY))
        self.assertIn(f'; note "{NOTE}"', head["docs/ledger/TD-001.md"])
        self.passes(base, head, "shiftlead: person left-answer TD-001 (session n/a)")

    def test_a_note_over_the_limit_is_refused(self):
        base, head, subject = self.pressed({"TD-001.md": entry()}, self.answering("Go", "x" * 500))
        head["docs/ledger/TD-001.md"] = head["docs/ledger/TD-001.md"].replace("x" * 500, "x" * 501)
        got = W.person_pr_verdict(base, head, subject, TODAY)
        self.assertFalse(got["carve_out"])
        self.assertIn("at most 500", got["review"][0][1])


class Command(unittest.TestCase):
    def test_answer_and_left_answer_take_the_note(self):
        for argv in (("answer", "TD-1", "Wait", "--by", "pat"),
                     ("left-answer", "--person", "pat", "--file", "Q", "--answer", "Wait", "--about", "TD-1")):
            with self.subTest(command=argv[0]):
                code, err, after = run({"TD-001.md": entry()}, *argv, "--note", NOTE)
                self.assertEqual(code, 0, err)
                self.assertEqual(last(after["TD-001.md"])["note"], NOTE)


if __name__ == "__main__":
    unittest.main()
