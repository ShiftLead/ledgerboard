"""What an answer whose asker is gone writes on each kind of entry (SPEC *Asking, stepping and answering*), and
two things beside it that no fixture holds: what a last step says waits on the entry, and a delegate's grant over
an entry."""

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import ledgerboard as L  # noqa: E402
from ledgerboard import ledger as W  # noqa: E402

TODAY = "2026-01-15"
README = "# Ledger\n\nLedgerboard: 4\nPeople: Pat, Robin\nFields: Owner = grinder | person; Kind = build | live-check\n"
ASK = "Should the export be a file or a link?"
QUESTION = f"**Ask:** {ASK}\n"
TITLE = "What Pat said about the export"


def entry(n=1, *, header="**Owner:** grinder\n**Kind:** build\n", gate=None, body=""):
    blocked = f"**Blocked by:** {gate}\n" if gate else ""
    return (f"## TD-{n:03}: Invented {n}\n\n**Priority:** High\n**Type:** feature\n**Added:** 2026-01-02\n{header}"
            f"**Status:** Open\n{blocked}\n**Why:** Invented.\n\n{body}**Fix:** Write it.\n\n"
            "**Done when:** It is written.\n")


def run(entries: dict, *argv: str, readme: str = README, question: str = QUESTION):
    """``argv`` run on a ledger of ``entries``: (code, stdout, stderr, the ledger's files after it)."""
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp, "ledger")
        d.mkdir()
        for name, text in {"README.md": readme, **entries}.items():
            (d / name).write_text(text, encoding="utf-8")
        q = Path(tmp, "q.md")
        q.write_text(question, encoding="utf-8")
        argv = [str(q) if a == "Q" else a for a in argv]
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = W.main([*argv, "--ledger", str(d), "--today", TODAY])
        after = {p.name: p.read_text(encoding="utf-8") for p in d.glob("*.md")}
        return code, out.getvalue(), err.getvalue(), after


class LeftAnswer(unittest.TestCase):
    def answer(self, entries, *more, **kw):
        code, _, err, after = run(entries, "left-answer", "--person", "Pat", "--file", "Q", "--answer", "Keep both",
                                  *more, **kw)
        self.assertEqual(code, 0, err)
        return after

    def on_its_own(self, entries, *more, **kw):
        """The new entry TD-010, the others left as they were."""
        after = self.answer(entries, "--id", "TD-10", "--title", TITLE, *more, **kw)
        for name, text in entries.items():
            self.assertEqual(after[name], text)
        return after["TD-010.md"]

    def test_answers_that_cannot_be_offered_never_refuse_the_words(self):
        for why, sections in (("two defaults", "**Answers:** File (default) | Link (default)\n"),
                              ("one answer", "**Answers:** File\n"),
                              ("only a waiting one", "**Answers:** Not yet\n"),
                              ("only a form", "**Answers:** Other: <which>\n"),
                              ("a form and a waiting one", "**Answers:** Other: <which> | Not yet\n"),
                              ("two waiting defaults", "**Answers:** Not yet (default) | Not yet (default)\n"),
                              ("lifts alone", "**Lifts:** File\n"),
                              ("lifts no answer has", "**Answers:** File | Link\n\n**Lifts:** Post\n")):
            question = f"{QUESTION}\n{sections}"
            for where, text in (("its own", self.on_its_own({}, question=question)),
                                ("the entry", self.answer({"TD-001.md": entry()}, "--about", "TD-1",
                                                          question=question)["TD-001.md"])):
                with self.subTest(why=why, where=where):
                    self.assertIn("**Lifts:** Go\n", text)
                    self.assertIn("**Answers:** Go | Not yet\n", text)
                    self.assertIn('answer "Keep both"', text)

    def test_the_same_ask_spelled_another_way_is_the_same_question(self):
        held = entry(gate="decision (Pat)", body=f"**Ask:** {ASK}\n\n")
        spelled = "**Ask:**  should the export be a  FILE or a link?.\n"
        for ask in (spelled, QUESTION.replace("?", "?.")):
            with self.subTest(ask=ask):
                after = self.answer({"TD-001.md": held}, "--about", "TD-1", question=ask)
                self.assertEqual(sorted(after), ["README.md", "TD-001.md"])
                self.assertIn('answer "Keep both"', after["TD-001.md"])

    def test_about_is_read_without_its_spaces(self):
        after = self.answer({"TD-001.md": entry()}, "--about", " TD-1 ")
        self.assertEqual(sorted(after), ["README.md", "TD-001.md"])
        self.assertIn('answer "Keep both"', after["TD-001.md"])

    def test_a_blank_about_is_about_no_entry(self):
        new = self.on_its_own({"TD-001.md": entry()}, "--about", "   ")
        self.assertIn(f"**Why:** {W.LEFT_WHY}\n", new)

    def test_an_ask_held_in_the_header(self):
        readme = README.replace("Kind = build | live-check", "Kind = build | live-check; Ask")
        held = entry(header=f"**Owner:** grinder\n**Kind:** build\n**Ask:** {ASK}\n", gate="decision (Pat)")
        after = self.answer({"TD-001.md": held}, "--about", "TD-1", readme=readme)
        self.assertEqual(sorted(after), ["README.md", "TD-001.md"])
        self.assertIn('answer "Keep both"', after["TD-001.md"])
        other = held.replace(ASK, "Should the export ship now?")
        new = self.on_its_own({"TD-001.md": other}, "--about", "TD-1", readme=readme)
        self.assertIn('answer "Keep both"', new)

    def test_the_same_ask_under_another_gate_is_not_the_same_question(self):
        for gate in ("decision (Robin)", "step (Pat)", "decision (Pat), decision (Robin)"):
            with self.subTest(gate=gate):
                held = entry(gate=gate, body=f"**Ask:** {ASK}\n\n")
                new = self.on_its_own({"TD-001.md": held}, "--about", "TD-1")
                self.assertIn('answered: decision (Pat) — by Pat; answer "Keep both"', new)

    def test_the_owner_given_stands(self):
        new = self.on_its_own({"TD-001.md": entry()}, "--owner", "person")
        self.assertIn("**Owner:** person\n", new)

    def test_the_owner_is_the_one_most_build_entries_have(self):
        grinder, person = "**Owner:** grinder\n**Kind:** build\n", "**Owner:** person\n**Kind:** build\n"
        check = "**Owner:** person\n**Kind:** live-check\n"
        for first, second in ((grinder, person), (person, grinder)):  # whichever Owner is met first
            headers = (first, second, grinder, check, check, check)
            entries = {f"TD-{n:03}.md": entry(n, header=h) for n, h in enumerate(headers, 1)}
            with self.subTest(first=first):
                self.assertIn("**Owner:** grinder\n", self.on_its_own(entries))

    def test_entries_with_no_owner_are_not_counted_for_it(self):
        none = "**Kind:** build\n"
        new = self.on_its_own({"TD-001.md": entry(1, header=none), "TD-002.md": entry(2, header=none),
                               "TD-003.md": entry(3)})
        self.assertIn("**Owner:** grinder\n", new)


class LeftWhy(unittest.TestCase):
    def test_what_is_written_is_read_back(self):
        for about in (None, "TD-001", "gadgets#TD-7"):
            with self.subTest(about=about):
                self.assertEqual(W._left_about(W._left_why(about)), about)

    def test_the_sentence_is_spelled_once(self):
        source = Path(W.__file__).read_text(encoding="utf-8")
        self.assertEqual(source.count("It was about"), 1)


class LastStep(unittest.TestCase):
    def test_what_waits_on_the_entry_is_printed(self):
        entries = {"TD-001.md": entry(1, header="**Part of:** TD-002\n"), "TD-002.md": entry(2),
                   "TD-003.md": entry(3, gate="TD-001"), "TD-004.md": entry(4, gate="TD-002")}
        code, _, err, _ = run(entries, "step", "TD-1", "--last-step", "Deploy it.", "--person", "Pat")
        self.assertEqual(code, 0, err)
        self.assertEqual([ln for ln in err.splitlines() if ln.startswith("check —")],
                         ["check — waits on it: TD-003", "check — it is Part of: TD-002",
                          "check — waits on that one: TD-004"])


class EntryDelegate(unittest.TestCase):
    ENTRY = entry(header="**Scope:** copy\n", gate="decision (Pat)")

    def problem(self, grant: str, delegate="Sam", person="Pat"):
        ledger = f"# Ledger\n\nLedgerboard: 4\nPeople: Pat, Robin\nAnswered by: any\nDelegates: {grant}\n"
        return L.delegate_problem(ledger, self.ENTRY, delegate, person)

    def test_a_grant_is_one_delegate_s_for_one_person(self):
        self.assertIsNone(self.problem("Sam for Pat (copy)"))
        for grant in ("Kim for Pat (copy)", "Sam for Robin (copy)", "Sam for Robin (copy), Kim for Pat (copy)"):
            with self.subTest(grant=grant):
                self.assertEqual(self.problem(grant), L.DELEGATE_RULES[2].format(delegate="Sam", person="Pat",
                                                                                  scope="copy"))


if __name__ == "__main__":
    unittest.main()
