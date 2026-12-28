"""What the ``new`` and ``set`` commands refuse, and take, around a person's questions and steps (TD-427)."""

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ledgerboard import ledger as W

DAY = "2026-01-02"
README = "# Ledger\n\nLedgerboard: 4\nPeople: pat\n"
HELD = ("## TD-001: Invented\n\n**Priority:** Low\n**Type:** debt\n**Added:** 2026-01-02\n**Status:** Open\n\n"
        "**Why:** invented.\n")
QUESTION = "**Ask:** Should it ship?\n"


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.dir = self.tmp / "ledger"
        self.dir.mkdir()
        (self.dir / "README.md").write_text(README, encoding="utf-8")
        (self.dir / "TD-001.md").write_text(HELD, encoding="utf-8")
        self.words = self.file("words.md", "invented.\n")
        self.question = self.file("question.md", QUESTION)

    def file(self, name: str, text: str) -> str:
        (self.tmp / name).write_text(text, encoding="utf-8")
        return str(self.tmp / name)

    def run_cmd(self, *argv: str) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = W.main([*argv, "--ledger", str(self.dir), "--today", DAY])
            except SystemExit as e:
                assert isinstance(e.code, int), e.code  # argparse exits with a number
                code = e.code
        return code, err.getvalue()

    def ledger(self) -> dict[str, str]:
        return {p.name: p.read_text(encoding="utf-8") for p in self.dir.rglob("*.md")}

    def refused(self, why: str, *argv: str) -> None:
        before = self.ledger()
        code, err = self.run_cmd(*argv)
        self.assertEqual(code, 2, err)
        self.assertIn(why, err)
        self.assertEqual(self.ledger(), before)


class New(Case):
    def new(self, *extra: str, priority: bool = True) -> tuple[str, ...]:
        return ("new", "--id", "TD-2", "--title", "Another", "--why", self.words, "--fix", self.words,
                "--done-when", self.words, "--type", "debt", *(("--priority", "Low") if priority else ()), *extra)

    def filed(self, *extra: str, **kw) -> str:
        code, err = self.run_cmd(*self.new(*extra, **kw))
        self.assertEqual((code, err), (0, ""))
        return (self.dir / "TD-002.md").read_text(encoding="utf-8")

    def test_an_option_with_no_step_or_question_to_take_it(self):
        asked = ("--question", self.question)
        for why, extra in (
                ("--look is a step's", ("--look",)),
                ("--look is a step's", ("--look", *asked)),
                ("--doer is a step's", ("--doer", "infra")),
                ("--doer is a step's", ("--doer", "infra", *asked)),
                ("--scope is a question's", ("--scope", "docs")),
                ("--scope is a question's", ("--scope", "docs", "--step", "Turn it on.")),
                ("--due and --person go with", ("--due", "2026-02-01")),
                ("--due and --person go with", ("--person", "pat"))):
            with self.subTest(extra=extra):
                self.refused(why, *self.new(*extra))

    def test_a_question_file_takes_no_ask_or_context_beside_it(self):
        for name in ("--ask", "--context"):
            with self.subTest(option=name):
                self.refused("the question file holds the Ask and the Context",
                             *self.new("--question", self.question, name, self.words))

    def test_a_step_takes_no_ask(self):
        for name in ("--step", "--last-step"):
            with self.subTest(option=name):
                self.refused("a step has no Ask", *self.new(name, "Turn it on.", "--ask", self.words))

    def test_priority_is_required_outside_a_last_step(self):
        for extra in ((), ("--step", "Turn it on."), ("--question", self.question)):
            with self.subTest(extra=extra):
                self.refused("--priority is required", *self.new(*extra, priority=False))
        self.assertIn("**Priority:** Medium\n", self.filed("--last-step", "Turn it on.", priority=False))

    def test_a_steps_context_is_written_with_the_step(self):
        context = self.file("context.md", "The switch is off.\n")
        for name in ("--step", "--last-step"):
            with self.subTest(option=name):
                out = self.filed(name, "Turn it on.", "--context", context)
                self.assertEqual(out.count("**Context:** The switch is off.\n"), 1)
                self.assertNotIn("**Ask:**", out)
                (self.dir / "TD-002.md").unlink()

    def test_a_steps_context_is_read_once_from_stdin(self):
        with mock.patch.object(sys, "stdin", io.StringIO("The switch is off.\n")):
            out = self.filed("--step", "Turn it on.", "--context", "-")
        self.assertIn("**Context:** The switch is off.\n", out)

    def test_blocked_by_names_no_gate_beside_a_step_or_question(self):
        for extra, kind in ((("--step", "Turn it on."), "step"), (("--last-step", "Turn it on."), "step"),
                            (("--question", self.question), "decision")):
            for gate in (f"{kind} (pat)", "decision (pat)", "step (pat)", f"TD-1, {kind} (pat)"):
                with self.subTest(option=extra[0], gate=gate):
                    self.refused("writes its own gate", *self.new(*extra, "--blocked-by", gate))

    def test_blocked_by_an_entry_stands_beside_the_gate_written(self):
        out = self.filed("--step", "Turn it on.", "--blocked-by", "TD-1")
        self.assertIn("**Blocked by:** TD-1, step (pat)\n", out)
        self.assertNotIn("asked again", out)


class SetDue(Case):
    def test_due_is_given_once(self):
        for spelled in ("Due", "due"):
            with self.subTest(field=spelled):
                self.refused("a field is given twice: due", "set", "TD-1", "--field", f"{spelled}=2026-02-01",
                             "--due", "2026-03-01")

    def test_an_empty_due_takes_the_field_off(self):
        for empty in ("", "  "):
            with self.subTest(due=empty):
                self.assertEqual(self.run_cmd("set", "TD-1", "--due", "2026-02-01"), (0, ""))
                self.assertIn("**Due:** 2026-02-01\n", self.ledger()["TD-001.md"])
                self.assertEqual(self.run_cmd("set", "TD-1", "--due", empty), (0, ""))
                self.assertNotIn("**Due:**", self.ledger()["TD-001.md"])


if __name__ == "__main__":
    unittest.main()
