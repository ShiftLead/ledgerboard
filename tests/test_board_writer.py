"""The board writer (``ledgerboard/board.py``, SPEC *The board writer*): what its fixtures do not show —
both-or-neither writes and the move on close, usage errors, the id's draw, a board a fixture cannot
hold (an empty directory, an unreadable ``README.md``), and the same bytes loading as a subpackage."""

import contextlib
import importlib.util
import io
import json
import os
import re
import sys
import tempfile
import time
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import ledgerboard as L  # noqa: E402
from ledgerboard import board as B  # noqa: E402
from tests.spec_text import spec_text  # noqa: E402 the path is set above

README = "# Board\n\nLedgerboard: 3\nPeople: pat\n"
ID = "2026-01-10-a1000001"
ITEM = L.item_file("Merge it", "2026-01-20", "2026-01-10", None, None, "PR #12", kind="act")
ARCHIVED = os.path.join("archive", "2026-01", f"{ID}.md")  # where a close on 2026-01-15 moves it
V2_BOARD = ("# Board\n\n## Needs the user\n\n"
            "- [ ] act 2026-01-10 (n/a) — Merge it. Context: PR #12. Due: 2026-01-20.\n"
            "- [x] act 2026-01-02 (n/a) — Tag it. Context: none. Due: 2026-01-05. Closed: 2026-01-06.\n")


def run(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = B.main(list(argv))
        except SystemExit as e:
            assert isinstance(e.code, int), e.code  # argparse exits with a number
            code = e.code
    return code, out.getvalue(), err.getvalue()


def make_board(root: str, files: dict[str, str] | None = None, readme: str | None = README) -> str:
    """A v3 board at ``<root>/board``: its README.md (none when None) and ``files`` (path to text, relative to
    the board; default the one open item ``ID``)."""
    d = os.path.join(root, "board")
    os.makedirs(d)
    if readme is not None:
        Path(d, "README.md").write_text(readme, encoding="utf-8")
    for rel, text in (files if files is not None else {f"{ID}.md": ITEM}).items():
        os.makedirs(os.path.dirname(os.path.join(d, rel)), exist_ok=True)
        Path(d, rel).write_text(text, encoding="utf-8")
    return d


def snapshot(d: str) -> dict[str, str]:
    """Every file under ``d``, by its relative path."""
    return {str(p.relative_to(d)): p.read_text(encoding="utf-8") for p in sorted(Path(d).rglob("*")) if p.is_file()}


class Boundary(unittest.TestCase):
    def test_the_header_and_no_shebang(self):
        first = (ROOT / "ledgerboard" / "board.py").read_text(encoding="utf-8").splitlines()[:2]
        self.assertTrue(first[0].startswith("# ledgerboard v"))
        self.assertIn("SYNCED FILE — canonical copy: ShiftLead/ledgerboard ledgerboard/board.py", first[1])

    def test_the_same_bytes_load_as_a_subpackage(self):
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "host" / "ledgerboard"
            pkg.mkdir(parents=True)
            for f in ("__init__.py", "board.py"):
                (pkg / f).write_bytes((ROOT / "ledgerboard" / f).read_bytes())
            (pkg.parent / "__init__.py").write_text("", encoding="utf-8")
            sys.path.insert(0, tmp)
            try:
                mod = importlib.import_module("host.ledgerboard.board")
                self.assertTrue(hasattr(mod, "plan_add"))
            finally:
                sys.path.remove(tmp)
                for name in [n for n in sys.modules if n == "host" or n.startswith("host.")]:
                    del sys.modules[name]


class BothOrNeither(unittest.TestCase):
    def test_a_failed_rename_restores_every_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            one, two = os.path.join(tmp, "one.md"), os.path.join(tmp, "two.md")
            Path(one).write_text("one\n", encoding="utf-8")
            Path(two).write_text("two\n", encoding="utf-8")
            plan = B.Plan("reply", None, {one: "one changed\n", two: "two changed\n"})
            real = os.replace
            calls = []

            def flaky(src, dst):
                calls.append(dst)
                if len(calls) == 2:
                    raise OSError("disk full")
                real(src, dst)

            with mock.patch.object(B.os, "replace", flaky):
                with self.assertRaises(OSError):
                    B.apply(plan)
            self.assertEqual((Path(one).read_text(encoding="utf-8"), Path(two).read_text(encoding="utf-8")), ("one\n", "two\n"))
            self.assertEqual(sorted(os.listdir(tmp)), ["one.md", "two.md"])  # no temporary file left

    def test_a_failed_rename_removes_a_file_it_created(self):
        with tempfile.TemporaryDirectory() as tmp:
            old, new = os.path.join(tmp, "old.md"), os.path.join(tmp, "new.md")
            Path(old).write_text("old\n", encoding="utf-8")
            plan = B.Plan("done", None, {new: "new\n", old: "changed\n"})  # the new file first

            def flaky(src, dst):
                if dst == old:
                    raise OSError("read-only")
                os.rename(src, dst)

            with mock.patch.object(B.os, "replace", flaky):
                with self.assertRaises(OSError):
                    B.apply(plan)
            self.assertEqual(Path(old).read_text(encoding="utf-8"), "old\n")
            self.assertEqual(os.listdir(tmp), ["old.md"])

    def test_a_missing_directory_followed_by_a_dot_is_made_once(self):  # LB-590
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "new", ".", "ledger", "one.md")
            B.write({path: "one\n"})
            self.assertEqual(Path(tmp, "new", "ledger", "one.md").read_text(encoding="utf-8"), "one\n")

    def test_the_command_says_so_and_exits_4(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            before = snapshot(board)
            with mock.patch.object(B.os, "replace", side_effect=OSError("no")):
                code, _, err = run("done", "--board", board, "--id", ID, "--today", "2026-01-15")
            self.assertEqual(code, 4)
            self.assertIn("every file restored", err)
            self.assertEqual(snapshot(board), before)
            self.assertFalse(os.path.exists(os.path.join(board, "archive")))  # the month it made is removed

    def test_a_plan_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            before = snapshot(board)
            code, out, _ = run("done", "--board", board, "--id", ID, "--today", "2026-01-15", "--plan")
            self.assertEqual(code, 0)
            got = json.loads(out)
            self.assertEqual([c["path"] for c in got["changes"]],
                             [os.path.join(board, ARCHIVED), os.path.join(board, f"{ID}.md")])
            self.assertIsNone(got["changes"][1]["text"])  # the open file removed
            self.assertEqual(snapshot(board), before)


class ReviewFixes(unittest.TestCase):
    """PR #306's review: ``--board .``, the edits' order, a why ending in marks and spaces."""

    def test_a_board_given_as_dot_is_gated_and_noted(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            here = os.getcwd()
            os.chdir(board)
            try:
                code, out, _ = run("add", "--board", ".", "--text", "Look later", "--kind", "act", "--due",
                                   "2026-01-30", "--hide-until", "2026-02-20", "--context", "PR #3",
                                   "--today", "2026-01-15", "--id", "2026-01-15-5eed0001", "--json")
            finally:
                os.chdir(here)
            self.assertEqual(code, 0)
            self.assertNotEqual(json.loads(out)["item_notes"], [])  # the new file is seen by the notes and the gate

    def test_an_unknown_id_is_refused_before_the_edits_own_refusals(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            code, _, err = run("reply", "--board", board, "--id", "2026-01-10-ffffffff", "--text", "hi", "--by", " ")
            self.assertEqual(code, 1)
            self.assertIn("no open item has the id", err)

    def test_a_why_ending_in_marks_and_spaces_has_no_final_period(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            self.assertEqual(run("done", "--board", board, "--id", ID, "--why", "merged. .", "--today",
                                 "2026-01-15")[0], 0)
            self.assertIn("**Closed:** 2026-01-15 — merged\n", Path(board, ARCHIVED).read_text(encoding="utf-8"))


class TheMove(unittest.TestCase):
    """``done``, and a ``decide`` that closes, write the archived file and remove the open one in one write (D2, D7):
    the archived file first, then the removal; nothing left on a failed write."""

    def test_the_archived_file_is_written_before_the_open_one_is_removed(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            plan = B.plan_edit(board, "done", ID, today="2026-01-15")
            self.assertEqual(list(plan.changes), [os.path.join(board, ARCHIVED), os.path.join(board, f"{ID}.md")])
            steps = []
            real_replace, real_unlink = os.replace, os.unlink

            def replace(src, dst):
                steps.append(("write", os.path.relpath(dst, board)))
                real_replace(src, dst)

            def unlink(path):
                if not os.path.basename(path).startswith(".ledgerboard-"):  # a temporary file's cleanup aside
                    steps.append(("remove", os.path.relpath(path, board)))
                real_unlink(path)

            with mock.patch.object(B.os, "replace", replace), mock.patch.object(B.os, "unlink", unlink):
                B.apply(plan)
            self.assertEqual(steps, [("write", ARCHIVED), ("remove", f"{ID}.md")])
            self.assertEqual(sorted(snapshot(board)), sorted(["README.md", ARCHIVED]))
            self.assertIn("**Closed:** 2026-01-15", Path(board, ARCHIVED).read_text(encoding="utf-8"))

    def test_a_failed_removal_leaves_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            before = snapshot(board)
            real_unlink = os.unlink
            open_file = os.path.join(board, f"{ID}.md")

            def unlink(path):
                if path == open_file:
                    raise OSError("read-only")
                real_unlink(path)

            with mock.patch.object(B.os, "unlink", unlink):
                code, _, err = run("done", "--board", board, "--id", ID, "--today", "2026-01-15")
            self.assertEqual(code, 4, err)
            self.assertEqual(snapshot(board), before)  # the archived file it wrote is removed again
            self.assertEqual(sorted(os.listdir(board)), sorted(["README.md", f"{ID}.md"]))  # and the months it made

    def test_an_archived_file_that_exists_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp, {f"{ID}.md": ITEM, ARCHIVED: "Notes kept by hand.\n"})
            before = snapshot(board)
            code, _, err = run("done", "--board", board, "--id", ID, "--today", "2026-01-15")
            self.assertEqual(code, 1)
            self.assertIn(f"{board}: {ARCHIVED} exists", err)
            self.assertEqual(snapshot(board), before)


DECIDE_ID = "2026-01-12-a1000007"
DECIDE_ITEM = L.item_file("Go on the export?", "2026-01-20", "2026-01-12", None, None, "TD-1 decision (robin)",
                          kind="decide", answers=["Go", "Not yet"], default=0,
                          detail={"context": "It waits.", "question": "Go?", "recommended": "ready"})
DECIDE_README = "# Board\n\nLedgerboard: 3\nPeople: robin\n"
DECIDE_ARCHIVED = os.path.join("archive", "2026-01", f"{DECIDE_ID}.md")
DECIDE_ENTRY = ("## TD-001: The export\n\n**Priority:** Medium\n**Added:** 2026-01-02\n**Status:** Open\n"
                "**Blocked by:** decision (robin)\n\n**Why:** it is wanted.\n\n**Ask:** say go.\n")


class AlsoAndBoardFiles(unittest.TestCase):
    """What a close rewrites (v4.0): the board's Markdown files and the caller's ``--also`` ones, and no other."""

    LINK = f"[the item]({ID}.md)\n"

    def test_an_edit_that_cannot_close_refuses_also(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            other = Path(tmp, "notes.md")
            other.write_text(f"[the item](board/{ID}.md)\n", encoding="utf-8")
            cases: tuple[tuple[str, dict[str, Any]], ...] = (
                ("snooze", {"to": "2026-01-29"}), ("due", {"to": "2026-01-29"}), ("reply", {"text": "seen", "by": "pat"}))
            for action, kw in cases:
                with self.subTest(action), self.assertRaises(L.Refused) as e:
                    B.plan_edit(board, action, ID, also=[str(other)], today="2026-01-15", **kw)
                self.assertIn("--also is a done's or a decide's", str(e.exception))

    def test_an_also_file_that_cannot_be_read_is_a_usage_fault(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            before = snapshot(board)
            missing = os.path.join(tmp, "no-such.md")
            code, _, err = run("done", "--board", board, "--id", ID, "--also", missing, "--today", "2026-01-15")
            self.assertEqual(code, 2, err)
            self.assertIn(f"{missing}: cannot be read", err)
            self.assertEqual(snapshot(board), before)

    def test_a_repeated_also_adds_to_the_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            others = [Path(tmp, n) for n in ("one.md", "two.md")]
            for p in others:
                p.write_text(f"[the item](board/{ID}.md)\n", encoding="utf-8")
            code, _, err = run("done", "--board", board, "--id", ID, "--also", str(others[0]), "--also",
                               str(others[1]), "--today", "2026-01-15")
            self.assertEqual(code, 0, err)
            for p in others:
                self.assertEqual(p.read_text(encoding="utf-8"), f"[the item](board/{Path(ARCHIVED).as_posix()})\n")

    def test_an_also_file_and_a_symlink_to_it_are_written_once_through_either(self):  # LB-590
        for order in (("CLAUDE.md", "AGENTS.md"), ("AGENTS.md", "CLAUDE.md"), ("CLAUDE.md",)):
            with self.subTest(also=order), tempfile.TemporaryDirectory() as tmp:
                board = make_board(tmp)
                real, link = Path(tmp, "AGENTS.md"), Path(tmp, "CLAUDE.md")
                real.write_text(f"[the item](board/{ID}.md)\n", encoding="utf-8")
                link.symlink_to("AGENTS.md")
                also = [x for n in order for x in ("--also", os.path.join(tmp, n))]
                code, _, err = run("done", "--board", board, "--id", ID, *also, "--today", "2026-01-15")
                self.assertEqual(code, 0, err)
                self.assertEqual(real.read_text(encoding="utf-8"), f"[the item](board/{Path(ARCHIVED).as_posix()})\n")
                self.assertTrue(link.is_symlink())

    def test_a_board_named_through_a_symlink_and_dot_dot_is_the_one_closed(self):  # LB-590
        with tempfile.TemporaryDirectory() as tmp:
            beside, there = Path(tmp, "repo"), Path(tmp, "elsewhere")
            (there / "inner").mkdir(parents=True)
            decoy, board = make_board(str(beside)), make_board(str(there))
            (beside / "sub").symlink_to(there / "inner")  # repo/sub/.. is elsewhere/, not repo/
            given = os.path.join(str(beside), "sub", "..", os.path.basename(board))
            before = snapshot(decoy)
            code, _, err = run("done", "--board", given, "--id", ID, "--today", "2026-01-15")
            self.assertEqual(code, 0, err)
            self.assertTrue(Path(board, ARCHIVED).is_file())
            self.assertEqual(snapshot(decoy), before)

    def test_a_close_rewrites_the_boards_markdown_files_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = os.path.join("archive", "2026-01", "old.txt")
            board = make_board(tmp, {f"{ID}.md": ITEM, "notes.txt": self.LINK, old: f"[the item](../../{ID}.md)\n"})
            Path(board, "README.md").write_text(README + "\n" + self.LINK, encoding="utf-8")
            before = snapshot(board)
            code, _, err = run("done", "--board", board, "--id", ID, "--today", "2026-01-15")
            self.assertEqual(code, 0, err)
            after = snapshot(board)
            self.assertEqual(after["README.md"], README + f"\n[the item]({Path(ARCHIVED).as_posix()})\n")
            self.assertEqual({p: after[p] for p in ("notes.txt", old)}, {p: before[p] for p in ("notes.txt", old)})

    def test_a_close_skips_a_board_file_that_cannot_be_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            dangling = Path(board, "archive", "2025-12", "gone.md")
            dangling.parent.mkdir(parents=True)
            dangling.symlink_to("no-such.md")
            code, _, err = run("done", "--board", board, "--id", ID, "--today", "2026-01-15")
            self.assertEqual(code, 0, err)
            self.assertTrue(Path(board, ARCHIVED).is_file())
            self.assertTrue(dangling.is_symlink())


class OfferedAnswers(unittest.TestCase):
    """A decide's answer is one the item offers, unless ``--own-words`` says it is the answerer's own (v4.0,
    TD-374)."""

    OFFERED = ["Yes, design it", "Not now \u2014 you wait", "Hold: <note>"]

    def decide(self, answer, *more, answers=OFFERED, readme=DECIDE_README, kind="decide", context="PR #12"):
        with tempfile.TemporaryDirectory() as tmp:
            given = ({"answers": answers, "default": 0, "detail": {"context": "It waits.", "question": "Go?",
                                                                  "recommended": "ready"}} if answers else {})
            item = L.item_file("Design it?", "2026-01-20", "2026-01-12", None, None, context, kind=kind, **given)
            board = make_board(tmp, {f"{DECIDE_ID}.md": item}, readme)
            before = snapshot(board)
            code, _, err = run("decide", "--board", board, "--id", DECIDE_ID, "--answer", answer,
                               "--today", "2026-01-15", *more)
            after = snapshot(board)
            return code, err, after[f"{DECIDE_ID}.md"], before == after

    def written(self, answer, said, *more, **kw):
        code, err, item, _ = self.decide(answer, *more, **kw)
        self.assertEqual(code, 0, err)
        self.assertIn(f"**Decided:** 2026-01-15 by robin \u2014 {said}\n", item)

    def test_an_unoffered_answer_is_refused_naming_the_offered_ones_and_the_option(self):
        for answer in ("Go", "Yes, design it.", "Yes", "Not now \u2014 you wait"):
            with self.subTest(answer):
                code, err, _, same = self.decide(answer)
                self.assertEqual((code, same), (1, True), err)
                self.assertIn("is none of the item's answers (Yes, design it | Not now | Hold: <note>)", err)
                self.assertIn("--own-words", err)

    def test_the_option_writes_it(self):
        self.written("Go", "Go", "--own-words")

    def test_an_offered_label_in_any_case_and_a_filled_form_pass(self):
        self.written("yes,  DESIGN it", "yes, DESIGN it")
        self.written("Not now", "Not now")
        self.written("hold: after the freeze", "Hold: after the freeze")

    def test_a_waiting_only_answer_passes_offered_or_not(self):
        self.written("Keep waiting", "Keep waiting")
        self.written("not yet.", "not yet.")

    def test_an_item_with_no_answers_takes_any(self):
        self.written("Go", "Go", answers=None, kind="act")

    def test_a_text_the_board_declares_no_answer_passes(self):
        readme = "# Board\n\nLedgerboard: 3\nPeople: robin\nNot answers: Not clear: say it again\n"
        self.written("Not clear: say it again", "Not clear: say it again", readme=readme)

    def test_a_refusal_leaves_the_ledger_too(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp, {f"{DECIDE_ID}.md": DECIDE_ITEM}, DECIDE_README)
            led = os.path.join(tmp, "ledger")
            os.makedirs(led)
            Path(led, "README.md").write_text("# Ledger\n\nLedgerboard: 2\n", encoding="utf-8")
            Path(led, "TD-001.md").write_text(DECIDE_ENTRY, encoding="utf-8")
            before = snapshot(tmp)
            with self.assertRaisesRegex(L.Refused, "--own-words"):
                B.plan_edit(board, "decide", DECIDE_ID, answer="Do it", ledger=led, today="2026-01-15")
            self.assertEqual(snapshot(tmp), before)
            plan = B.plan_edit(board, "decide", DECIDE_ID, answer="Do it", ledger=led, today="2026-01-15",
                               own_words=True)
            self.assertIn(os.path.join(led, "TD-001.md"), plan.changes)

    def test_the_option_is_a_decides(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            with self.assertRaisesRegex(L.Refused, "--own-words is a decide's"):
                B.plan_edit(board, "done", ID, own_words=True, today="2026-01-15")
            code, _, err = run("done", "--board", board, "--id", ID, "--own-words")
            self.assertEqual(code, 2)
            self.assertIn("done does not take --own-words", err)


class DecideLift(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.board = make_board(self.tmp.name, {f"{DECIDE_ID}.md": DECIDE_ITEM}, DECIDE_README)
        self.led = os.path.join(self.tmp.name, "ledger")
        os.makedirs(self.led)
        Path(self.led, "README.md").write_text("# Ledger\n\nLedgerboard: 2\n", encoding="utf-8")
        Path(self.led, "TD-001.md").write_text(DECIDE_ENTRY, encoding="utf-8")
        self.before = snapshot(self.board)

    def tearDown(self):
        self.tmp.cleanup()

    def decide(self, *more):
        return run("decide", "--board", self.board, "--id", DECIDE_ID, "--answer", "Go",
                   "--ledger", self.led, "--today", "2026-01-15", *more)

    def test_a_failed_write_keeps_the_board_and_the_ledger(self):
        real = os.replace

        def flaky(src, dst):
            if dst.endswith("TD-001.md"):
                raise OSError("read-only")
            real(src, dst)
        with mock.patch.object(B.os, "replace", flaky):
            code, _, err = self.decide()
        self.assertEqual(code, 4, err)
        self.assertEqual(snapshot(self.board), self.before)
        self.assertEqual(Path(self.led, "TD-001.md").read_text(encoding="utf-8"), DECIDE_ENTRY)

    def test_both_files_are_written_and_the_item_moves(self):
        code, out, err = self.decide()
        self.assertEqual(code, 0, err)
        self.assertFalse(os.path.exists(os.path.join(self.board, f"{DECIDE_ID}.md")))
        self.assertIn("**Closed:** 2026-01-15 — lifted", Path(self.board, DECIDE_ARCHIVED).read_text(encoding="utf-8"))
        self.assertIn('gate lifted: decision (robin) — by robin; answer "Go"', Path(self.led, "TD-001.md").read_text(encoding="utf-8"))

    def test_the_ledger_beside_a_board_named_from_inside_it(self):  # TD-284: decide's lift finds it from `.`
        here = os.getcwd()
        got = {}
        for given in (self.board, ".", "./", os.path.join("..", os.path.basename(self.board))):
            Path(self.led, "TD-001.md").write_text(DECIDE_ENTRY, encoding="utf-8")
            for p in Path(self.board).rglob("*.md"):
                if p.name != "README.md":
                    p.unlink()
            Path(self.board, f"{DECIDE_ID}.md").write_text(DECIDE_ITEM, encoding="utf-8")
            os.chdir(self.board)
            try:
                code, _, err = run("decide", "--board", given, "--id", DECIDE_ID, "--answer", "Go",
                                   "--today", "2026-01-15")
            finally:
                os.chdir(here)
            self.assertEqual(code, 0, f"{given}: {err}")
            got[given] = (snapshot(self.board), Path(self.led, "TD-001.md").read_text(encoding="utf-8"))
        self.assertIn('gate lifted: decision (robin)', got["."][1])
        self.assertEqual(len({repr(v) for v in got.values()}), 1, got)

    def test_a_ledger_it_cannot_use_exits_2_as_the_ledger_writer_does(self):
        v1 = os.path.join(self.tmp.name, "technical_debt.md")
        Path(v1).write_text("# Ledger\n\n" + DECIDE_ENTRY, encoding="utf-8")
        code, _, err = run("decide", "--board", self.board, "--id", DECIDE_ID, "--answer", "Go",
                           "--ledger", v1, "--today", "2026-01-15")
        self.assertEqual(code, 2, err)
        self.assertIn("v1 ledger", err)
        self.assertEqual(snapshot(self.board), self.before)

    def test_a_refusal_exits_1_never_3(self):
        code, _, err = self.decide("--by", "someone-else")
        self.assertEqual(code, 1, err)

    def test_ledger_and_board_only_are_a_decides(self):
        code, _, err = run("done", "--board", self.board, "--id", DECIDE_ID, "--board-only")
        self.assertEqual(code, 2)
        self.assertIn("done does not take --board-only", err)


SHARED_ID = "2026-01-12-a1000008"
SHARED_ITEM = L.item_file("Go on the parts?", "2026-01-20", "2026-01-12", None, None, "TD-8 decision (robin)",
                          kind="decide", answers=["Go", "Not yet"], default=0, parts=["TD-9", "TD-10"],
                          detail={"context": "It waits.", "question": "Go?", "recommended": "ready"})


def _part(n: int, carrying: bool, parent: bool = False) -> str:
    return (f"## TD-{n:03d}: Part {n}\n\n**Priority:** Medium\n**Added:** 2026-01-02\n**Status:** Open\n"
            + ("**Blocked by:** decision (robin)\n" if carrying else "") + ("" if parent else "**Part of:** TD-008\n")
            + "\n**Why:** it is wanted.\n")


class BoardOnlyLeftOpen(unittest.TestCase):  # v2.7: a --board-only lift that does not close writes nothing (TD-067 D1)
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.board = make_board(self.tmp.name, {f"{SHARED_ID}.md": SHARED_ITEM, f"{DECIDE_ID}.md": DECIDE_ITEM},
                                DECIDE_README)
        self.led = os.path.join(self.tmp.name, "ledger")
        os.makedirs(self.led)
        Path(self.led, "README.md").write_text("# Ledger\n\nLedgerboard: 2\n", encoding="utf-8")
        Path(self.led, "TD-008.md").write_text(_part(8, True, parent=True), encoding="utf-8")
        Path(self.led, "TD-009.md").write_text(_part(9, False), encoding="utf-8")
        Path(self.led, "TD-010.md").write_text(_part(10, True), encoding="utf-8")
        self.before = snapshot(self.board)

    def tearDown(self):
        self.tmp.cleanup()

    def test_the_plan_changes_nothing_and_names_the_entries_left(self):
        plan = B.plan_edit(self.board, "decide", SHARED_ID, answer="Go", by="robin", today="2026-01-15",
                           ledger=self.led, board_only=True)
        self.assertEqual((plan.changes, plan.subject, plan.info["left_open"]), ({}, None, ["TD-8", "TD-10"]))
        self.assertEqual(plan.info["id"], SHARED_ID)
        self.assertEqual(plan.warn, ["left open: TD-8, TD-10 still carry decision (robin)"])
        self.assertEqual(B.apply(plan), [])
        self.assertEqual(snapshot(self.board), self.before)

    def test_the_command_line_exits_0_and_says_so_on_stderr(self):
        code, out, err = run("decide", "--board", self.board, "--id", SHARED_ID, "--answer", "Go",
                             "--by", "robin", "--board-only", "--ledger", self.led, "--today", "2026-01-15")
        self.assertEqual((code, out), (0, ""))
        self.assertIn("left open: TD-8, TD-10 still carry decision (robin)", err)
        self.assertEqual(snapshot(self.board), self.before)

    def test_a_context_entry_nothing_has_lifted_is_left_open(self):
        Path(self.led, "TD-001.md").write_text(DECIDE_ENTRY, encoding="utf-8")
        plan = B.plan_edit(self.board, "decide", DECIDE_ID, answer="Go", by="robin", today="2026-01-15",
                           ledger=self.led, board_only=True)
        self.assertEqual((plan.changes, plan.info["left_open"]), ({}, ["TD-1"]))

    def test_an_answer_that_does_not_lift_is_written_and_leaves_nothing_open(self):
        plan = B.plan_edit(self.board, "decide", SHARED_ID, answer="Ask me on Monday", own_words=True, by="robin",
                           today="2026-01-15", ledger=self.led, board_only=True)
        self.assertNotIn("left_open", plan.info)
        item = os.path.join(self.board, f"{SHARED_ID}.md")
        self.assertIn("Ask me on Monday", plan.changes[item] or "")

    def test_a_waiting_only_answer_still_writes_and_moves(self):
        plan = B.plan_edit(self.board, "decide", SHARED_ID, answer="Not yet", by="robin", today="2026-01-15",
                           ledger=self.led, board_only=True)
        archived = os.path.join(self.board, "archive", "2026-01", f"{SHARED_ID}.md")
        self.assertEqual(list(plan.changes), [archived, os.path.join(self.board, f"{SHARED_ID}.md")])
        self.assertIn("**Closed:** 2026-01-15 — kept waiting", plan.changes[archived] or "")
        self.assertNotIn("left_open", plan.info)


class CrossRepoRefusalOrder(unittest.TestCase):
    """Another repo's item given ``--ledger`` or ``--board-only`` (SPEC *The board writer*, TD-258): who answered is
    checked first, then the option, then the gate's person and ``Answered by:``."""

    OPTIONS = (({"ledger": "ledger"}, "so no --ledger here"), ({"board_only": True}, "so no --board-only"))

    def refusal(self, gate: str, by: str, **option) -> str:
        item = L.item_file("Go there?", "2026-01-20", "2026-01-12", None, None, f"tools#TD-4 {gate}", kind="decide",
                           answers=["Go", "Not yet"], default=0,
                           detail={"context": "It waits.", "question": "Go?", "recommended": "ready"})
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp, {f"{ID}.md": item}, "# Board\n\nLedgerboard: 3\nPeople: robin, sam\n")
            before = snapshot(board)
            with self.assertRaises(L.Refused) as e:
                B.plan_edit(board, "decide", ID, answer="Go", by=by, today="2026-01-15", **option)
            self.assertEqual(snapshot(board), before)
        return str(e.exception)

    def test_a_by_off_people_is_refused_before_the_option(self):
        for option, _ in self.OPTIONS:
            with self.subTest(option=option):
                self.assertEqual(self.refusal("decision (robin)", "kim", **option),
                                 "--by kim is not on the board's People: (robin, sam)")

    def test_the_option_is_refused_before_the_gates_person_and_answered_by(self):
        for gate, without in (("decision (kim)", "the gate's person kim is not on"),
                              ("decision (robin)", "only robin answers for")):
            self.assertIn(without, self.refusal(gate, "sam"))  # the later check does refuse it
            for option, words in self.OPTIONS:
                with self.subTest(gate=gate, option=option):
                    self.assertIn(words, self.refusal(gate, "sam", **option))


class Review(unittest.TestCase):
    def test_a_new_file_takes_the_umask_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            rank = os.path.join(tmp, "rank.yml")
            old = os.umask(0o022)
            try:
                B.apply(B.plan_rank(rank, "rank", {"TD-1": "5"}))
            finally:
                os.umask(old)
            self.assertEqual(os.stat(rank).st_mode & 0o777, 0o644)

    def test_a_replaced_file_keeps_its_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            rank = os.path.join(tmp, "rank.yml")
            Path(rank).write_text("TD-1: 4\n", encoding="utf-8")
            os.chmod(rank, 0o640)
            old = os.umask(0o022)  # a new file would take 0644
            try:
                B.apply(B.plan_rank(rank, "rank", {"TD-1": "5"}))
            finally:
                os.umask(old)
            self.assertEqual(os.stat(rank).st_mode & 0o777, 0o640)

    def test_rank_actions_match_their_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            rank = os.path.join(tmp, "rank.yml")
            with self.assertRaisesRegex(B.Refused, "prune removes"):
                B.plan_rank(rank, "prune", {"TD-1": "5"})
            with self.assertRaisesRegex(B.Refused, "join sets a line"):
                B.plan_rank(rank, "join", {"TD-1": None})
            with self.assertRaisesRegex(B.Refused, "set twice"):
                B._pairs(["TD-1=5", "TD-1=6"], [])
            with self.assertRaisesRegex(B.Refused, "twice"):
                B._pairs(["TD-1=5"], ["TD-1"])


@contextlib.contextmanager
def zone(tz: str):
    """The process's local clock in the zone ``tz`` (a POSIX TZ), the caller's own put back after."""
    try:
        with mock.patch.dict(os.environ, {"TZ": tz}):
            time.tzset()
            yield
    finally:
        time.tzset()


class LocalClock(unittest.TestCase):
    """With no ``--today``, the board's date is the local clock's and the ledger's the UTC clock's (SPEC *The board
    writer*). Each write runs 24 hours ahead of UTC and 24 hours behind, so at any hour and whatever the machine's
    own zone, the local date is the day after the UTC one, then the day before."""

    ZONES = (("AHEAD-24", 1), ("BEHIND24", -1))  # a POSIX offset counts west; 24 hours is its most

    def each_zone(self, write):
        """``write(tmp)`` in each zone gives the dates it wrote, the board's alone or the board's and the ledger's.
        One that crosses midnight is made again."""
        for tz, days in self.ZONES:
            with self.subTest(tz=tz):
                utc = date.min  # the loop rebinds it; bound here so the checker sees a date after it
                for _ in range(2):
                    utc = datetime.now(timezone.utc).date()
                    with tempfile.TemporaryDirectory() as tmp, zone(tz):
                        got = write(tmp)
                    if datetime.now(timezone.utc).date() == utc:
                        break
                want = [(utc + timedelta(days=days)).isoformat(), utc.isoformat()]
                self.assertEqual(got, want[:len(got)])

    def ok(self, *argv):
        code, _, err = run(*argv)
        self.assertEqual(code, 0, err)

    def dates(self, text, pattern):
        """The one date ``pattern`` finds in ``text``."""
        found = re.findall(pattern.replace("DAY", r"(\d{4}-\d{2}-\d{2})"), text, re.M)
        self.assertEqual(len(found), 1, text)
        return found

    def archived(self, board, id):
        path, = Path(board, "archive").rglob(f"{id}.md")
        return path.read_text(encoding="utf-8")

    def test_an_add_is_dated_by_the_local_clock(self):
        def write(tmp):
            board = make_board(tmp, {})
            self.ok("add", "--board", board, "--text", "Merge it", "--kind", "fyi", "--context", "PR #12")
            path, = (p for p in Path(board).glob("*.md") if p.name != "README.md")
            added = self.dates(path.read_text(encoding="utf-8"), r"^\*\*Added:\*\* DAY$")
            self.assertEqual(path.name[:10], added[0])  # the id's day too
            return added
        self.each_zone(write)

    def test_a_reply_is_dated_by_the_local_clock(self):
        def write(tmp):
            board = make_board(tmp)
            self.ok("reply", "--board", board, "--id", ID, "--text", "Looking", "--by", "pat")
            return self.dates(Path(board, f"{ID}.md").read_text(encoding="utf-8"), r"^- DAY: pat: Looking$")
        self.each_zone(write)

    def test_a_done_is_dated_by_the_local_clock(self):
        def write(tmp):
            board = make_board(tmp)
            self.ok("done", "--board", board, "--id", ID)
            return self.dates(self.archived(board, ID), r"^\*\*Closed:\*\* DAY")
        self.each_zone(write)

    def test_a_decide_dates_the_board_by_the_local_clock_and_the_ledger_by_utc(self):
        def write(tmp):
            board = make_board(tmp, {f"{DECIDE_ID}.md": DECIDE_ITEM}, DECIDE_README)
            led = Path(tmp, "ledger")
            led.mkdir()
            (led / "README.md").write_text("# Ledger\n\nLedgerboard: 2\n", encoding="utf-8")
            (led / "TD-001.md").write_text(DECIDE_ENTRY, encoding="utf-8")
            self.ok("decide", "--board", board, "--id", DECIDE_ID, "--answer", "Go", "--ledger", str(led))
            return (self.dates(self.archived(board, DECIDE_ID), r"^\*\*Closed:\*\* DAY")
                    + self.dates((led / "TD-001.md").read_text(encoding="utf-8"), r"^- DAY: gate lifted"))
        self.each_zone(write)


class Usage(unittest.TestCase):
    def test_an_option_the_action_does_not_take(self):
        code, _, err = run("done", "--board", "b", "--id", ID, "--to", "2026-01-01")
        self.assertEqual(code, 2)
        self.assertIn("done does not take --to", err)

    def test_a_delegate_off_a_decide_is_the_clis_usage_error(self):
        for action, more in (("snooze", ["--to", "2026-01-29"]), ("due", ["--to", "2026-01-29"]), ("done", []),
                             ("reply", ["--text", "hi", "--by", "pat"])):
            code, _, err = run(action, "--board", "b", "--id", ID, *more, "--delegate", "director")
            self.assertEqual(code, 2, action)
            self.assertIn(f"{action} does not take --delegate", err)  # as SPEC quotes it, not plan_edit()'s words

    def test_the_usage_block_names_every_option(self):
        usage = (B.__doc__ or "").split("\n\n")[1]
        self.assertTrue(usage.lstrip().startswith("python3 -m ledgerboard.board list"))
        named = set(re.findall(r"--[a-z][a-z-]*", usage))
        for act in B.parser()._actions:
            for option in act.option_strings:
                if option not in ("-h", "--help"):
                    with self.subTest(option=option):
                        self.assertIn(option, named)

    def test_the_usage_block_shows_each_action_the_options_it_takes(self):
        writes = set(B.ACTIONS) - {"list", "show"}
        shown = {action: set() for action in B.ACTIONS}
        of = []  # the actions the line's options are for; a form's continuation line keeps its form's
        for line in (B.__doc__ or "").split("\n\n")[1].splitlines():
            form = re.match(r"    python3 -m ledgerboard\.board (\w+) ", line)
            shared = re.match(r"        (\S[^:\[]*): \[", line)
            if form:
                of = [form[1]]
            elif shared:
                of = {"every write (every action but list and show)": writes,
                      "every action but show": set(B.ACTIONS) - {"show"}}.get(shared[1]) or shared[1].split(", ")
            for action in of:
                shown[action] |= set(re.findall(r"--[a-z][a-z-]*", line))
        for action in B.ACTIONS:
            takes = {"--action" if o == "queue" else "--" + o.replace("_", "-") for o in B.TAKES[action]}
            takes |= {"--plan"} if action in writes else set()
            takes |= {"--json"} if action != "show" else set()
            with self.subTest(action=action):
                self.assertEqual(shown[action], takes)

    def test_a_missing_option(self):
        code, _, err = run("reply", "--board", "b", "--id", ID, "--text", "hi")
        self.assertEqual(code, 2)
        self.assertIn("reply needs --by", err)

    def test_every_edit_needs_its_id(self):
        for action, more in (("snooze", ["--to", "2026-01-29"]), ("due", ["--to", "2026-01-29"]), ("done", []),
                             ("decide", ["--answer", "Go"]), ("reply", ["--text", "hi", "--by", "pat"])):
            code, _, err = run(action, "--board", "b", *more)
            self.assertEqual(code, 2, action)
            self.assertIn(f"{action} needs --id", err)

    def test_the_line_options_are_gone(self):
        for gone in (["--line", "5"], ["--expect", "act"], ["--under", "Needs"]):
            code, _, err = run("done", "--board", "b", "--id", ID, *gone)
            self.assertEqual(code, 2, gone)
            self.assertIn("unrecognized arguments", err)
        code, _, err = run("done", "--board", "b", "--id", ID, "--archive", "a.md")  # v3.0: split's alone
        self.assertEqual(code, 2)
        self.assertIn("done does not take --archive", err)
        code, _, err = run("archive", "--board", "b")
        self.assertEqual(code, 2)
        self.assertIn("invalid choice: 'archive'", err)

    def test_show_prints_text_only(self):
        for flag in ("--json", "--plan"):
            code, out, err = run("show", "--board", "b", flag)
            self.assertEqual((code, out), (2, ""))
            self.assertIn("show prints the board as text: it takes no --json or --plan", err)
        code, _, err = run("list", "--board", "b", "--hidden")
        self.assertEqual(code, 2)
        self.assertIn("list does not take --hidden", err)

    def test_decide_takes_one_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            code, _, err = run("decide", "--board", board, "--id", ID, "--answer", "a", "--answer", "b")
            self.assertEqual(code, 1)
            self.assertIn("one --answer", err)

    def test_a_bad_today(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            code, _, err = run("done", "--board", board, "--id", ID, "--today", "2026-1-5")
            self.assertEqual(code, 2)
            self.assertIn("--today", err)

    def test_a_bad_to_is_refused_naming_to(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            for action in ("due", "snooze"):
                for to, said in (("soon", "--to is YYYY-MM-DD, not 'soon'"),
                                 ("2026-13-01", "--to 2026-13-01 is not a date")):
                    with self.subTest(action=action, to=to):
                        code, _, err = run(action, "--board", board, "--id", ID, "--to", to, "--today", "2026-01-15")
                        self.assertEqual(code, 2)
                        self.assertIn(said, err)
                        self.assertNotIn("--today", err)

    def test_plain_output_is_the_subject_then_the_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            code, out, _ = run("done", "--board", board, "--id", ID, "--today", "2026-01-15")
            self.assertEqual(code, 0)
            self.assertEqual(out.splitlines(), [f"ledgerboard: done {ID} Merge it (session n/a)",
                                                os.path.join(board, ARCHIVED), os.path.join(board, f"{ID}.md")])

    def test_list_plain_names_each_item_by_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            code, out, _ = run("list", "--board", board, "--today", "2026-01-15")
            self.assertEqual(code, 0)
            self.assertEqual(out, f"{ID}\tdue 2026-01-20\tMerge it\n")

    def test_list_plain_names_a_missing_due_date_in_words(self):
        undated = L.item_file("Merge it", None, "2026-01-10", None, None, "PR #12", kind="fyi")  # an fyi: no Due
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp, {f"{ID}.md": undated})
            code, out, _ = run("list", "--board", board, "--today", "2026-01-15")
            self.assertEqual(code, 0)
            self.assertEqual(out, f"{ID}\tno due date\tMerge it\n")  # SPEC's list: never `-`


class NoBoardAFixtureHolds(unittest.TestCase):
    """What a fixture's ``before/`` cannot hold (git keeps no empty directory, and every file it holds is
    readable): a write needs a v3 board (D7)."""

    def test_an_empty_directory_has_no_readme(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp, {}, readme=None)
            code, _, err = run("add", "--board", board, "--text", "Look at it", "--today", "2026-01-15")
            self.assertEqual(code, 1)
            self.assertIn(f"{board}: not a v3 board: no README.md", err)
            self.assertEqual(os.listdir(board), [])
            code, out, _ = run("list", "--board", board, "--json")  # a read takes it: a board with no item
            self.assertEqual((code, json.loads(out)["items"]), (0, []))

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root reads a file whatever its mode")
    def test_an_unreadable_readme(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            readme = os.path.join(board, "README.md")
            os.chmod(readme, 0)
            try:
                for argv in (["add", "--text", "Look at it", "--today", "2026-01-15"],
                             ["done", "--id", ID, "--today", "2026-01-15"]):
                    code, _, err = run(argv[0], "--board", board, *argv[1:])
                    self.assertEqual(code, 1, argv)
                    self.assertIn(f"{board}: not a v3 board: README.md unreadable", err)
            finally:
                os.chmod(readme, 0o644)
            self.assertEqual(sorted(os.listdir(board)), sorted(["README.md", f"{ID}.md"]))


class Draw(unittest.TestCase):
    """``add`` without ``--id`` draws the nonce (``secrets.token_hex(4)``) and draws again while the id is held,
    at most 8 times in all (D3)."""

    TODAY = "2026-01-15"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        held_open = L.item_file("Held open", None, self.TODAY, None, None, "none", kind="fyi")
        held_closed = held_open.rstrip("\n") + "\n**Closed:** 2026-01-15\n"
        self.board = make_board(self.tmp.name, {
            f"{ID}.md": ITEM,
            f"{self.TODAY}-11111111.md": held_open,  # an open item's
            f"archive/2026-01/{self.TODAY}-22222222.md": held_closed,  # an archived item's
            f"{self.TODAY}-33333333.md": "Notes kept by hand, not an item.\n",  # a file no item is read from
        })
        self.before = snapshot(self.board)

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, draws: list[str]) -> tuple[tuple[int, str, str], mock.Mock]:
        with mock.patch.object(B, "_draw", side_effect=draws) as drawn:
            got = run("add", "--board", self.board, "--kind", "act", "--text", "Rotate the key", "--context", "TD-3",
                      "--due", "2026-01-22", "--today", self.TODAY, "--json")
        return got, drawn

    def test_the_draw_is_four_random_bytes(self):
        with mock.patch.object(B.secrets, "token_hex", return_value="0000000a") as token:
            self.assertEqual(B._draw(), "0000000a")
        token.assert_called_once_with(4)

    def test_a_first_draw_is_taken(self):
        (code, out, err), drawn = self.add(["0000000a", "0000000b"])
        self.assertEqual(code, 0, err)
        self.assertEqual(drawn.call_count, 1)
        got = json.loads(out)
        self.assertEqual(got["id"], f"{self.TODAY}-0000000a")
        self.assertEqual(got["paths"], [os.path.join(self.board, f"{self.TODAY}-0000000a.md")])
        self.assertIn("## Rotate the key\n", Path(self.board, f"{self.TODAY}-0000000a.md").read_text(encoding="utf-8"))

    def test_a_held_name_is_drawn_again(self):
        (code, out, err), drawn = self.add(["11111111", "22222222", "33333333", "0000000c"])
        self.assertEqual(code, 0, err)
        self.assertEqual(drawn.call_count, 4)  # an open item's, an archived one's and an unread file's names held
        self.assertEqual(json.loads(out)["id"], f"{self.TODAY}-0000000c")
        self.assertEqual(Path(self.board, f"{self.TODAY}-33333333.md").read_text(encoding="utf-8"), "Notes kept by hand, not an item.\n")

    def test_eight_held_names_are_refused(self):
        (code, out, err), drawn = self.add(["11111111", "22222222", "33333333"] * 2 + ["11111111", "22222222",
                                                                                    "0000000d"])
        self.assertEqual(code, 1)
        self.assertEqual(drawn.call_count, 8)
        self.assertEqual(json.loads(out), {"action": "add", "refused": f"{self.board}: no free id after 8 draws"})
        self.assertEqual(snapshot(self.board), self.before)

    def test_a_given_id_draws_nothing(self):
        with mock.patch.object(B, "_draw", side_effect=AssertionError("drawn")):
            code, out, err = run("add", "--board", self.board, "--id", f"{self.TODAY}-0000000e", "--kind", "fyi",
                                 "--text", "The mirror moved", "--context", "none", "--today", self.TODAY, "--json")
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["id"], f"{self.TODAY}-0000000e")


class AddParts(unittest.TestCase):  # v2.6: add --parts, a decide's Parts: snapshot (ledgerboard TD-050 B2)
    PART = ("## {}: A build\n\n**Priority:** Medium\n**Status:** Open\n**Blocked by:** decision (pat)\n"
            "**Part of:** {}\n\n**Why:** w.\n\n**Ask:** go?\n")
    NEW = "2026-01-15-5eed0001"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.board = make_board(self.tmp.name, {})
        self.led = os.path.join(self.tmp.name, "ledger")  # ledger/ beside the board
        os.makedirs(self.led)
        Path(self.led, "README.md").write_text("# Ledger\n\nLedgerboard: 2\n", encoding="utf-8")
        Path(self.led, "TD-004.md").write_text("## TD-004: The parent\n\n**Priority:** Medium\n**Status:** Open\n\n**Why:** w.\n", encoding="utf-8")
        Path(self.led, "TD-009.md").write_text(self.PART.format("TD-009", "TD-004"), encoding="utf-8")
        Path(self.led, "TD-010.md").write_text(self.PART.format("TD-010", "TD-005"), encoding="utf-8")  # not Part of TD-4

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, *more, kind: str | None = "decide", context="TD-4 decision (pat)"):
        return run("add", "--board", self.board, "--id", self.NEW, *(["--kind", kind] if kind else []),
                   "--text", "Go on both?", "--context", context, "--due", "2026-01-20", "--answer", "Go",
                   "--answer", "Not yet",
                   *(["--detail", json.dumps({"context": "c", "question": "q", "recommended": "r"})]
                     if kind == "decide" else []),
                   "--today", "2026-01-15", *more)

    def test_takes_and_defaults(self):
        self.assertLessEqual({"parts", "ledger", "id"}, B.TAKES["add"])
        self.assertEqual(B.DEFAULTS["parts"], [])

    def test_ledger_without_parts_is_a_refusal_not_a_usage_error(self):
        code, _, err = self.add("--ledger", self.led)
        self.assertEqual(code, 1, err)
        self.assertIn("give --parts too", err)

    def test_no_parts_never_reads_a_ledger(self):
        os.rename(self.led, self.led + ".gone")
        code, _, err = self.add()
        self.assertEqual(code, 0, err)
        self.assertNotIn("**Parts:**", Path(self.board, f"{self.NEW}.md").read_text(encoding="utf-8"))

    def test_the_checks_run_in_order(self):
        before = snapshot(self.board)
        steps = [  # each refusal is the first failing step's; the board is never written
            ((self.add("--parts", "TD-9,", "--decided", "Go", kind=None)), 1, "a decided item takes none"),  # 1
            ((self.add("--parts", "TD-9,", kind=None)), 1, "empty piece"),  # 1: the options, then the pieces
            ((self.add("--parts", "TD-9", kind="act")), 1, "only a decide lists its parts"),  # 2: before the ledger
            ((self.add("--parts", "TD-9", "--ledger", os.path.join(self.tmp.name, "none"),
                       context="TD-4 decision (pat) — later")), 1, "context: not one entry"),  # 2: the helper
            ((self.add("--parts", "TD-9,TD-10", "--ledger", os.path.join(self.tmp.name, "none"))), 2, "no such ledger"),
            ((self.add("--parts", "TD-9,TD-10", context="TD-4 decision (kim)")), 1,  # 4: before the board's gate
             "the snapshot does not match the ledger: TD-9: does not carry decision (kim); TD-10: not Part of TD-4"),
        ]
        for (code, _, err), want_code, want in steps:
            self.assertEqual(code, want_code, err)
            self.assertIn(want, err)
            self.assertEqual(snapshot(self.board), before)

    def test_a_ledger_that_is_no_directory_spells_no_part(self):
        # with no directory there is no list of prefixes to hold a part to: the fault is the ledger's, not the id's
        code, _, err = self.add("--parts", "LB-9", "--ledger", os.path.join(self.tmp.name, "none"))
        self.assertEqual(code, 2, err)
        self.assertIn("no such ledger", err)

    def test_the_parts_are_spelled_from_the_ledger_given(self):
        Path(self.led, "TD-010.md").write_text(self.PART.format("TD-010", "TD-004"), encoding="utf-8")
        away = os.path.join(self.tmp.name, "elsewhere")  # none beside the board
        os.rename(self.led, away)
        code, _, err = self.add("--parts", "td-9,td-10", "--ledger", away)
        self.assertEqual(code, 0, err)
        self.assertIn("**Parts:** TD-009, TD-010\n",  # as the entry files are named
                      Path(self.board, f"{self.NEW}.md").read_text(encoding="utf-8"))

    def test_a_matching_snapshot_is_written(self):
        Path(self.led, "TD-010.md").write_text(self.PART.format("TD-010", "TD-004"), encoding="utf-8")
        code, _, err = self.add("--parts", "TD-10", "--parts", "TD-9")
        self.assertEqual(code, 0, err)
        text = Path(self.board, f"{self.NEW}.md").read_text(encoding="utf-8")
        self.assertIn("**Context:** TD-4 decision (pat)\n**Parts:** TD-9, TD-10\n**Due:**", text)

    def test_the_ledger_beside_a_board_named_from_inside_it(self):  # TD-284: `.` has a parent too
        Path(self.led, "TD-010.md").write_text(self.PART.format("TD-010", "TD-004"), encoding="utf-8")
        item = Path(self.board, f"{self.NEW}.md")
        here = os.getcwd()
        got = {}
        for given in (self.board, ".", "./", os.path.join("..", os.path.basename(self.board))):
            os.chdir(self.board)
            try:
                code, _, err = run("add", "--board", given, "--id", self.NEW, "--kind", "decide", "--text",
                                   "Go on both?", "--context", "TD-4 decision (pat)", "--due", "2026-01-20",
                                   "--answer", "Go", "--answer", "Not yet", "--detail",
                                   json.dumps({"context": "c", "question": "q", "recommended": "r"}),
                                   "--today", "2026-01-15", "--parts", "TD-9,TD-10")
            finally:
                os.chdir(here)
            self.assertEqual(code, 0, f"{given}: {err}")
            got[given] = item.read_text(encoding="utf-8")
            item.unlink()
        self.assertEqual(len(set(got.values())), 1, got)
        with mock.patch("os.path.isdir", return_value=True):
            self.assertEqual(B._ledger_beside("."), os.path.join("..", "ledger"))
            self.assertEqual(B._ledger_beside(".."), os.path.join("..", "..", "ledger"))
            self.assertEqual(B._ledger_beside("docs/user_attention/"), os.path.join("docs", "ledger"))


class HideNotes(unittest.TestCase):
    """``item_notes()`` (v2.4, SPEC *Notes on a hide*) and how the writer reports them."""

    LATE = "hide-late: Hide until: 2026-01-29 is after Due: 2026-01-20, so the item stays hidden past its deadline"

    def notes(self, line: str, today: str = "2026-01-15") -> list[str]:
        return L.item_notes(L.parse_board(line, warn=False)[0], date.fromisoformat(today))

    def test_the_rules(self):
        act = "- [ ] act 2026-01-10 (n/a) — Merge it. Context: PR #12. Due: 2026-01-20."
        self.assertEqual(self.notes(act), [])
        self.assertEqual(self.notes(act + " Hide until: 2026-01-18."), [])
        self.assertEqual(self.notes(act + " Hide until: 2026-01-20."), [])  # shows on its due date
        self.assertEqual(self.notes(act + " Hide until: 2026-01-29."), [self.LATE])
        # the day before D it is still hidden; on D the hide is spent
        self.assertEqual(self.notes(act + " Hide until: 2026-01-16.", "2026-01-15"), [])
        self.assertEqual(self.notes(act + " Hide until: 2026-01-16.", "2026-01-16"),
                         ["hide-spent: Hide until: 2026-01-16 has come, so it hides nothing; a snooze replaces it"])
        # spent, the late hide says only that it is spent: the rules exclude each other
        self.assertEqual(self.notes(act + " Hide until: 2026-01-29.", "2026-01-30"),
                         ["hide-spent: Hide until: 2026-01-29 has come, so it hides nothing; a snooze replaces it"])
        decided = ("- [ ] decide 2026-01-10 (n/a) — Pick one. Context: TD-7. Due: 2026-01-20. Hide until: 2026-01-29. "
                   "Answers: a | b. Decided: a (2026-01-12).")
        self.assertEqual(self.notes(decided),
                         ["hide-spent: a decided item is never hidden, so Hide until: 2026-01-29 hides nothing"])

    def test_a_note_is_no_fault(self):
        text = L.item_file("Merge it.", "2026-01-20", "2026-01-10", None, None, "PR #12", kind="act",
                           hide_until="2026-01-29")
        self.assertIsNone(L.item_file_problem(text))
        self.assertEqual(self.notes("- [ ] act 2026-01-10 (n/a) — Merge it. Context: PR #12. Due: 2026-01-20. "
                                    "Hide until: 2026-01-29."), [self.LATE])

    def test_text_mode_prints_each_note_on_stderr_and_exits_0(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            code, out, err = run("snooze", "--board", board, "--id", ID, "--to", "2026-01-29", "--today", "2026-01-15")
            self.assertEqual(code, 0)
            self.assertIn("**Hide until:** 2026-01-29\n", Path(board, f"{ID}.md").read_text(encoding="utf-8"))
            self.assertEqual(out.splitlines()[-1], os.path.join(board, f"{ID}.md"))
            self.assertEqual(err.splitlines(), [f"{ID}: ℹ " + self.LATE])

    def test_a_plan_carries_them_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            code, out, _ = run("snooze", "--board", board, "--id", ID, "--to", "2026-01-29", "--today", "2026-01-15",
                               "--plan")
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["item_notes"], [{"id": ID, "note": self.LATE}])
            self.assertEqual(Path(board, f"{ID}.md").read_text(encoding="utf-8"), ITEM)

    def test_which_writes_carry_the_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            _, out, _ = run("reply", "--board", board, "--id", ID, "--text", "ok", "--by", "pat",
                            "--today", "2026-01-15", "--plan")
            self.assertEqual(json.loads(out)["item_notes"], [])
            _, out, _ = run("done", "--board", board, "--id", ID, "--today", "2026-01-15", "--plan")
            got = json.loads(out)
            self.assertNotIn("item_notes", got)
            self.assertEqual(got["id"], ID)
            _, out, _ = run("add", "--board", board, "--id", "2026-01-15-0000000f", "--text", "Look at it",
                            "--due", "2026-01-20", "--today", "2026-01-15", "--json")
            got = json.loads(out)
            self.assertEqual(got["item_notes"], [])
            self.assertEqual(got["id"], "2026-01-15-0000000f")
            self.assertNotIn("line", got)


class Module(unittest.TestCase):
    def test_run_as_a_module(self):
        spec = importlib.util.find_spec("ledgerboard.board")
        self.assertIsNotNone(spec)


class SpecNamesTheLibrary(unittest.TestCase):  # TD-289: SPEC *The board writer*'s list of the library
    def test_the_spec_names_every_plan_function(self):
        spec = spec_text()
        listed = re.search(r"an\nimportable library \((.*?)\) and a command line", spec, re.S)
        assert listed is not None, "SPEC names no importable library"
        named = set(re.findall(r"`(plan_\w+)`", listed[1]))
        defined = {n for n, f in vars(B).items()
                   if n.startswith("plan_") and callable(f) and getattr(f, "__module__", None) == B.__name__}
        self.assertEqual(named, defined)
        self.assertIn("plan_respace", defined)


class WhatEachWriteReadsAndPrints(unittest.TestCase):  # TD-295: the module docstring against each action
    def test_rank_reads_no_board_and_prints_its_subject(self):
        with tempfile.TemporaryDirectory() as tmp:  # no board anywhere
            rank = os.path.join(tmp, "rank.yml")
            code, out, _ = run("rank", "--rank", rank, "--action", "rank", "--set", "TD-1=5")
            self.assertEqual(code, 0)
            self.assertEqual(out.splitlines(), ["queue: rank TD-1 (ledgerboard)", rank])
        self.assertNotIn("board", B.TAKES["rank"])

    def test_fmt_and_split_print_only_their_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = make_board(tmp, {f"{ID}.md": ITEM.replace("\n", "  \n", 1)})  # not in the writers' form
            code, out, _ = run("fmt", "--board", d)
            self.assertEqual((code, out.splitlines()), (0, [os.path.join(d, f"{ID}.md")]))
            v2 = Path(tmp, "b.md")
            v2.write_text(V2_BOARD, encoding="utf-8")
            code, out, _ = run("split", "--board", str(v2))
            self.assertEqual(code, 0)
            self.assertTrue(out.splitlines())
            self.assertTrue(all(os.path.isabs(p) and p.startswith(tmp) for p in out.splitlines()), out)

    def test_the_docstring_says_so(self):
        assert B.__doc__
        doc = " ".join(B.__doc__.split())
        self.assertNotIn("Every write reads the board", doc)
        self.assertNotIn("A write prints the commit subject", doc)
        self.assertIn("``rank`` reads no board and takes no ``--board``", doc)
        self.assertIn("``fmt`` and ``split`` have no subject of their own and print only the paths", doc)


if __name__ == "__main__":
    unittest.main()


class RefusedPieces(unittest.TestCase):  # LB-582: each option an add or an edit refuses for lack of another
    def refusal(self, *argv: str) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            before = snapshot(board)
            code, _, err = run(argv[0], "--board", board, *argv[1:], "--today", "2026-01-15")
            self.assertEqual(snapshot(board), before)
        return code, err

    def test_an_answer_with_no_answerer_is_refused_before_the_board_is_read(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(B.Refused, "needs both --said"):
            B.plan_add(os.path.join(tmp, "none"), "Go?", said="Go", today="2026-01-15")

    def test_a_blank_answerer_is_refused(self):
        code, err = self.refusal("add", "--text", "Tag it", "--due", "2026-01-20", "--said", "Go", "--by", "  ")
        self.assertEqual(code, 1, err)
        self.assertIn("needs both --said", err)

    def test_a_reply_with_a_blank_answerer(self):
        code, err = self.refusal("reply", "--id", ID, "--text", "Soon", "--by", "  ")
        self.assertEqual(code, 1, err)
        self.assertIn("a reply needs --by, who says it", err)

    def test_board_only_is_a_decides(self):
        code, err = self.refusal("reply", "--id", ID, "--text", "Soon", "--by", "pat", "--board-only")
        self.assertEqual(code, 2, err)
        with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(B.Refused, "are a decide's"):
            B.plan_edit(make_board(tmp), "done", ID, board_only=True, today="2026-01-15")

    def test_a_decide_with_no_answer_or_a_blank_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp, {f"{DECIDE_ID}.md": DECIDE_ITEM}, DECIDE_README)
            for answer in (None, "  "):
                with self.subTest(answer=answer), self.assertRaisesRegex(B.Refused, "the answer is empty"):
                    B.plan_edit(board, "decide", DECIDE_ID, answer=answer, by="robin", today="2026-01-15")


class Delegate(unittest.TestCase):
    """A delegated answer (v3.4) as ``plan_edit()`` takes it: ``--delegate`` on an action that is not a decide is
    refused by ``plan_edit()`` itself (the CLI meets it first as its usage error, a fixture), before the id's
    edit, as is a delegate with ``board_only``."""

    def test_a_delegate_on_an_edit_that_is_not_a_decide_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            edits: tuple[tuple[str, dict[str, Any]], ...] = (
                ("done", {}), ("reply", {"text": "seen", "by": "pat"}), ("snooze", {"to": "2026-01-16"}))
            for action, kw in edits:
                with self.subTest(action=action), self.assertRaises(L.Refused) as e:
                    B.plan_edit(board, action, ID, delegate="director", today="2026-01-15", **kw)
                self.assertEqual(str(e.exception), "--delegate is a decide's")

    def test_a_delegate_with_board_only_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = make_board(tmp)
            with self.assertRaises(L.Refused) as e:
                B.plan_edit(board, "decide", ID, answer="Go", by="pat", delegate="director", board_only=True,
                            today="2026-01-15")
            self.assertEqual(str(e.exception), "--delegate writes its own ledger half, never --board-only")
