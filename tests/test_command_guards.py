"""The ledger writer's guards on its commands that no other test holds (LB-583): each case here fails with its
condition switched off."""

import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ledgerboard as L
from ledgerboard import ledger as W
from tests.test_ledger_writer import E1, ledger, run, tree
from tests.test_new_set_gates import Case

TODAY = "2026-01-02"
MOVED = "# Ledger\n\nLedgerboard: 4\nPeople: pat\n"
NUMBERLESS = "unnumbered/2026-01-02-0a0a0a0a.md"


def gated(tmp: str, gate: str) -> W.Ledger:
    entry = E1.replace("**Status:** Open\n", f"**Status:** Open\n**Blocked by:** {gate}\n")
    return W.Ledger.open(ledger(tmp, **{"TD-001.md": entry}))


class Files(unittest.TestCase):
    def test_a_numberless_folder_is_nothing_of_a_ledger_below_4(self):
        for readme, read in (("# Ledger\n\nLedgerboard: 2\n", False), (MOVED, True)):
            with self.subTest(read=read), tempfile.TemporaryDirectory() as tmp:
                d = ledger(tmp, **{"README.md": readme})
                Path(d, "unnumbered").mkdir()
                Path(d, NUMBERLESS).write_text("## A file with no number\n", encoding="utf-8")
                self.assertEqual(any("unnumbered" in p for p in W.Ledger.open(d).files), read)


class Numbering(unittest.TestCase):
    def test_a_file_that_is_not_in_the_numberless_form_is_not_numbered(self):
        text = "## A file with no number\n\n**Status:** Open\n\n## A second heading\n"
        why = L.unnumbered_problem(text)
        assert why is not None
        # a ledger built in memory: Ledger.open() refuses such a file first, in words that hold these
        led = W.Ledger("ledger", {"ledger/README.md": MOVED, f"ledger/{NUMBERLESS}": text}, v2=True)
        with self.assertRaises(L.Refused) as cm:
            W.plan_number(led, [(NUMBERLESS, "TD-2", None)], today=TODAY)
        self.assertEqual(str(cm.exception), f"{NUMBERLESS}: {why}")


class Gates(unittest.TestCase):
    def refused(self, want: str, gate: str, value: str, **kw) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(W.Unusable) as cm:
                W.plan_edit(gated(tmp, gate), "set", "TD-001", fields={"Blocked by": value}, today=TODAY, **kw)
        self.assertIn(want, str(cm.exception))

    def test_a_reassign_adds_one_decision(self):
        self.refused("a reassign replaces one decision by one other", "decision (pat)",
                     "decision (kim), decision (sam)", by="pat", why="away")

    def test_an_override_lift_takes_neither_an_answer_nor_a_board_flag(self):
        for extra in ({"answer": "Go"}, {"suffix": "no board item"}):
            with self.subTest(extra=extra):
                self.refused("an override lift takes --by and its why", "decision (pat)", "", by="kim",
                             override="away", **extra)


class Migrate(unittest.TestCase):
    def test_the_board_hint_is_for_a_moved_ledger_given_no_board_and_no_people_line(self):
        no_line, hint = L.Refused("the ledger has no `People:` line"), "give --board DIR"
        self.assertIn(hint, W._why_left(no_line, True, None))
        for refusal, moved, board in ((no_line, False, None), (no_line, True, "docs/user_attention"),
                                      (L.Refused("not UTF-8"), True, None)):
            with self.subTest(refusal=str(refusal), moved=moved, board=board):
                self.assertEqual(W._why_left(refusal, moved, board), str(refusal))


class PutBack(unittest.TestCase):
    def test_a_file_restored_from_the_default_branch_keeps_its_links(self):
        link = "[the entry](TD-011.md)\n"
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, **{f"TD-00{n}.md": E1.replace("TD-001", f"TD-00{n}") + link for n in (2, 3)})
            led = W.Ledger.open(d)
            kept, rewritten = (W._keyed_path(os.path.join(d, n)) for n in ("TD-002.md", "TD-003.md"))
            changes: dict[str, str | None] = {}
            moved = {W._keyed_path(os.path.join(d, "TD-011.md")): W._keyed_path(os.path.join(d, "TD-001.md"))}
            W._relinked_back(led, None, {}, changes, moved, {kept})
        self.assertNotIn(kept, changes)
        self.assertEqual(changes[rewritten], led.files[led.entry_file("TD-3")[0]].replace("TD-011.md", "TD-001.md"))


class Archive(unittest.TestCase):
    def test_a_superseded_or_dropped_archive_takes_no_flag_of_a_resolved_one(self):
        flags = (("--pr", "3"), ("--pointer", "the parser"), ("--as-is",))
        for kind in (("--superseded-by", "TD-7"), ("--dropped",)):
            for flag in flags:
                with self.subTest(kind=kind[0], flag=flag[0]), tempfile.TemporaryDirectory() as tmp:
                    d = ledger(tmp)
                    before = tree(d)
                    code, _, err = run("archive", "TD-1", "--why", "done", *kind, *flag, "--ledger", d,
                                       "--today", TODAY)
                    self.assertEqual(code, 2, err)
                    self.assertIn("--pr, --pointer and --as-is are a Resolved archive's", err)
                    self.assertEqual(tree(d), before)


class Commands(Case):
    def new(self, *extra: str) -> tuple[str, ...]:
        return ("new", "--id", "TD-2", "--title", "Another", "--why", self.words, "--type", "debt",
                "--priority", "Low", *extra)

    def written(self) -> str:
        return (self.dir / "TD-002.md").read_text(encoding="utf-8")

    def test_a_step_takes_a_doer(self):
        for name in ("--step", "--last-step"):
            with self.subTest(option=name):
                code, err = self.run_cmd(*self.new("--fix", self.words, "--done-when", self.words, name,
                                                  "Turn it on.", "--doer", "infra"))
                self.assertEqual((code, err), (0, ""))
                self.assertIn("infra", self.written())
                (self.dir / "TD-002.md").unlink()

    def test_an_empty_section_is_left_out(self):
        empty = self.file("empty.md", " \n")
        code, err = self.run_cmd(*self.new("--fix", empty, "--done-when", self.words))
        self.assertEqual(code, 0, err)
        self.assertIn("**Done when:**", self.written())
        self.assertNotIn("**Fix:**", self.written())

    def test_a_filed_by_line_names_a_missing_by(self):
        self.refused("--words: --by missing", *self.new("--session", "s-1", "--words", "invented"))

    def test_set_reads_one_section_from_stdin(self):
        with mock.patch.object(sys, "stdin", io.StringIO("Should it ship?\n")):
            self.refused("only one section can come from stdin", "set", "TD-1", "--ask", "-", "--context", "-")


if __name__ == "__main__":
    unittest.main()
