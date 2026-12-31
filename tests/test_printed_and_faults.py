"""What the writers and the fixture runner print, and the faults they meet, that no other test runs (LB-585)."""

import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ledgerboard as L
from ledgerboard import board as B
from ledgerboard import ledger as W
from tests.test_ledger_writer import E1, ledger, run

ROOT = Path(__file__).resolve().parent.parent
TODAY = "2026-01-02"
MOVED = "# Ledger\n\nLedgerboard: 4\nPeople: pat\n"


class Faults(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name

    def test_a_ledger_folder_that_cannot_be_listed_is_unusable(self):
        d = ledger(self.tmp)
        with mock.patch.object(os, "listdir", side_effect=PermissionError("denied")), \
                self.assertRaisesRegex(W.Unusable, "cannot be listed: denied"):
            W.Ledger.open(d)

    def test_an_empty_or_numberless_file_is_no_entry_of_a_move(self):
        files = {"ledger/README.md": MOVED, "ledger/TD-001.md": E1, "ledger/TD-002.md": "",
                 "ledger/archive/TD-003.md": "",
                 "ledger/unnumbered/2026-01-02-0a0a0a0a.md": "## A file with no number\n"}
        led = W.Ledger("ledger", files, v2=True)
        self.assertEqual(W._open_and_archived(led), ({"ledger/TD-001.md": E1}, []))

    def test_a_board_path_goes_back_only_with_a_board_given(self):
        path = f"{W.BOARD_DIR}/README.md"
        with self.assertRaisesRegex(W.Unusable, "goes back: give --board"):
            W._path_here(path, {W.BOARD_DIR: None})

    def test_a_made_directory_something_has_filled_stays_and_the_others_go(self):
        outer, filled = Path(self.tmp, "outer"), Path(self.tmp, "outer", "filled")
        filled.mkdir(parents=True)
        (filled / "theirs").write_text("x", encoding="utf-8")
        empty = filled / "empty"
        empty.mkdir()
        B._drop_dirs([str(outer), str(filled), str(empty)])
        self.assertTrue((filled / "theirs").exists())
        self.assertFalse(empty.exists())

    def test_a_decide_lift_passes_over_an_id_with_no_file(self):
        led = W.Ledger.open(ledger(self.tmp))
        found, gone = B._where(["TD-1", "TD-9"], W._names(led), led.entry_file, led.files)
        self.assertEqual((list(found), gone), (["TD-001"], []))


class Printed(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name

    def test_a_format_check_names_the_file_it_refuses(self):
        d = ledger(self.tmp)
        Path(d, "TD-002.md").write_bytes(b"## TD-002: Not text\n\n**Status:** Open\n\n\xff\n")
        code, _, err = run("fmt", "--check", "--ledger", d)
        self.assertEqual(code, 1, err)
        self.assertIn("TD-002.md: refused, left alone — not UTF-8", err)

    def test_a_write_names_a_link_it_left_as_it_was(self):
        d = ledger(self.tmp)
        notes = Path(self.tmp, "notes.md")
        notes.write_text("[one](technical_debt.md#td-001-the-parser-drops-a-trailing-comment)\n"
                         "[gone](technical_debt.md#no-such-heading)\n", encoding="utf-8")
        code, out, err = run("relink", str(notes), "--ledger", d)
        self.assertEqual(code, 0, err)
        self.assertIn(str(notes), out)
        self.assertIn("note — a link left as it was: ", err)
        self.assertIn("no-such-heading", err)

    def test_a_renumber_names_the_old_id_left_in_prose(self):
        other = E1.replace("TD-001", "TD-003").replace("a comment at", "as TD-001 found, a comment at")
        d = ledger(self.tmp, **{"TD-003.md": other})
        code, _, err = run("renumber", "TD-1", "--id", "TD-2", "--ledger", d, "--today", TODAY)
        self.assertEqual(code, 0, err)
        self.assertIn("check — names TD-001 in prose: ", err)

    def test_an_empty_report_says_so(self):
        d = os.path.join(self.tmp, "ledger")
        os.makedirs(d)
        Path(d, "README.md").write_text("# Ledger\n\nLedgerboard: 2\n", encoding="utf-8")
        for argv, want in ((["--pickable"], "Pickable (0), in pick order:\n  (none)\n"),
                           (["--list"], "Entries (0), in pick order:\n  (none)\n"),
                           (["--counts", "type"], "     0\n")):
            with self.subTest(argv=argv):
                code, out, err = run(*argv, "--ledger", d)
                self.assertEqual((code, out), (0, want), err)

    def test_a_board_write_says_which_row_it_kept_and_why(self):
        Path(self.tmp, "README.md").write_text("# Notes\n\nLedgerboard: 3\n", encoding="utf-8")
        Path(self.tmp, "notes.md").write_text("no item\n", encoding="utf-8")
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            code = B.main(["fmt", "--board", self.tmp])
        self.assertEqual(code, 0, err.getvalue())
        self.assertIn("notes: kept: not an item file name", err.getvalue())


class Runner(unittest.TestCase):
    """``fixtures/run.py``'s own faults: it passes its cases only while it can tell a wrong one."""

    def setUp(self):
        spec = importlib.util.spec_from_file_location("_fixture_run_faults", ROOT / "fixtures" / "run.py")
        assert spec is not None
        assert spec.loader is not None
        self.run_py = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.run_py)

    def test_a_writer_case_that_differs_is_a_fault(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(self.run_py, "HERE", Path(tmp)):
            case = Path(tmp, "case")
            (case / "after").mkdir(parents=True)
            (case / "after" / "a.md").write_text("a\n", encoding="utf-8")
            (case / self.run_py.STDOUT).write_text("said\n", encoding="utf-8")
            (case / "expected.json").write_text(json.dumps({"exit": 0}), encoding="utf-8")
            after = self.run_py.tree(case / "after")

            def fault(**over):
                return self.run_py._writer_fault(case, {"exit": 0, "after": after, "stdout": "said\n", **over})

            self.assertIsNone(fault())
            self.assertEqual(fault(stdout="other\n"),
                             f"case: the writer's stdout differs from {self.run_py.STDOUT}")
            for over in ({"exit": 1}, {"after": {}}):
                with self.subTest(over=over):
                    self.assertEqual(fault(**over), "case: the writer's output or files differ from the expected")

    def test_a_delegates_case_naming_no_call_is_refused(self):
        with self.assertRaisesRegex(ValueError, "no such call: nothing"):
            self.run_py._delegates_call(L, {"fn": "nothing"})


if __name__ == "__main__":
    unittest.main()
