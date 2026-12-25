"""*Moving a repo* (SPEC): what one fixture command cannot show of ``take-board`` and ``migrate-body`` — a second run,
what ``person_needs()`` reads of the moved entries, and that what was filed is finished by the person's answer."""

import contextlib
import io
import json
import os
import re
import tempfile
import unittest
from pathlib import Path

import ledgerboard as L
from ledgerboard import ledger

ROOT = Path(__file__).resolve().parents[1]
CASES = {c["name"]: c for c in json.loads((ROOT / "fixtures" / "move" / "cases.json").read_text("utf-8"))["cases"]}


class Moved(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        here = os.getcwd()
        self.addCleanup(os.chdir, here)
        os.chdir(tmp.name)

    def run_case(self, name):
        case = CASES[name]
        for rel, text in case["files"].items():
            Path(rel).parent.mkdir(parents=True, exist_ok=True)
            Path(rel).write_text(text, "utf-8")
        return self.run_writer(*case["argv"])

    def run_writer(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = ledger.main(list(argv))
        return code, json.loads(out.getvalue() or "null")

    def lay(self, name, *edits, today=None):
        """A case's files with each ``(path, old, new)`` of ``edits`` made (``old`` None: ``new`` is a whole file
        added), and its command line, not yet run."""
        case = CASES[name]
        files = dict(case["files"])
        for path, old, new in edits:
            if old is not None:
                self.assertIn(old, files[path])
            files[path] = new if old is None else files[path].replace(old, new)
        for rel, text in files.items():
            Path(rel).parent.mkdir(parents=True, exist_ok=True)
            Path(rel).write_text(text, "utf-8")
        argv = list(case["argv"])
        if today:
            argv[argv.index("--today") + 1] = today
        return argv

    def refused(self, why, code, *argv):
        before = self.files()
        got, out = self.run_writer(*argv)
        self.assertEqual(got, code, out)
        self.assertIn(why, out["refused" if code == 1 else "unusable"])
        self.assertEqual(self.files(), before)

    ITEM = "user_attention/2026-01-05-00000001.md"
    DECIDED = "**Decided:** 2026-01-06 by Pat — Not yet\n"
    KEPT = 'kept waiting: decision (Pat) — by Pat; answer "Not yet"'

    def test_a_reply_in_waiting_only_words_is_a_reply(self):
        for words in ("Not yet", "Keep waiting"):
            with self.subTest(words):
                argv = self.lay("decision_waiting_only",
                                (self.ITEM, self.DECIDED, f"\n**Log:**\n- 2026-01-06: Pat: {words}\n"))
                self.assertEqual(self.run_writer(*argv)[0], 0)
                got = Path("ledger/TD-001.md").read_text("utf-8")
                self.assertIn(f'answered: decision (Pat) — by Pat; answer "{words}"', got)
                self.assertNotIn("kept waiting", got)
                self.assertNotIn("Asks again", got)
                Path("user_attention/archive/2026-01/2026-01-05-00000001.md").unlink()

    def test_a_not_yet_thirty_days_old_asks_again_no_longer(self):
        for today, again in (("2026-02-04", True), ("2026-02-05", False)):
            with self.subTest(today):
                self.assertEqual(self.run_writer(*self.lay("decision_waiting_only", today=today))[0], 0)
                got = Path("ledger/TD-001.md").read_text("utf-8")
                self.assertIn("2026-01-06: " + self.KEPT, got)
                self.assertEqual("**Asks again:** 2026-02-05" in got, again)
                self.assertEqual("asks again 2026-02-05" in got, again)
                Path(f"user_attention/archive/{today[:7]}/2026-01-05-00000001.md").unlink()

    def test_what_was_said_the_day_of_the_entrys_not_yet_is_not_older_than_it(self):
        earlier = ("ledger/TD-001.md", "**Blocked by:** decision (Pat)\n",
                   "**Blocked by:** decision (Pat)\n**Asks again:** 2026-01-20\n")
        log = ("ledger/TD-001.md", "gate added: decision (Pat)\n",
               f"gate added: decision (Pat)\n- 2026-01-06: {self.KEPT}; asks again 2026-01-20\n")
        for words, line in (("Not yet", "**Asks again:** 2026-02-05"), ("Go", None)):
            with self.subTest(words):
                argv = self.lay("decision_waiting_only", earlier, log, (self.ITEM, "— Not yet\n", f"— {words}\n"))
                self.assertEqual(self.run_writer(*argv)[0], 0)
                got = Path("ledger/TD-001.md").read_text("utf-8")
                self.assertEqual(re.findall(r"^\*\*Asks again:\*\*.*$", got, re.M), [line] if line else [])
                Path("user_attention/archive/2026-01/2026-01-05-00000001.md").unlink()

    def test_an_id_the_ledger_holds_or_one_given_twice_is_refused(self):
        archived = ("ledger/archive/TD-002.md", None,
                    "## TD-002: Old\n\n**Priority:** Low\n**Added:** 2026-01-01\n**Status:** Resolved 2026-01-02\n\n"
                    "**Why:** It was.\n")
        for name, code, why in (("migrate_parts_two_people", 2, "--id gives an id"),
                                ("watch_until", 1, "an id given is")):
            argv = self.lay(name, archived)
            argv = argv[:argv.index("--id")]
            for ids in (["TD-1"], ["TD-2"], ["TD-11", "TD-11"]):
                with self.subTest(name, ids=ids):
                    self.refused(why, code, *argv, *(x for i in ids for x in ("--id", i)))

    def test_an_id_of_three_words_is_refused(self):
        for name in ("migrate_parts_two_people", "watch_until"):
            with self.subTest(name):
                argv = self.lay(name)
                argv = argv[:argv.index("--id")]
                self.refused("--id takes TD-n [NONCE], not 'TD-11 0123abcd TD-12'", 2,
                             *argv, "--id", "TD-11", "0123abcd", "TD-12")

    def test_a_v1_ledger_is_not_moved(self):
        Path("technical_debt.md").write_text("# Technical debt\n", "utf-8")
        Path("user_attention").mkdir()
        Path("user_attention/README.md").write_text("# Board\n\nLedgerboard: 3\nPeople: Pat\n", "utf-8")
        for argv in (["migrate-body"], ["migrate-body", "--board", "user_attention"],
                     ["migrate-body", "--moved-from", "a" * 40], ["take-board", "--board", "user_attention"]):
            with self.subTest(argv=argv):
                self.refused("is a v1 ledger", 2, *argv, "--ledger", "technical_debt.md", "--json")

    def test_an_item_is_not_moved_over_a_file_at_its_archive_path(self):
        there = "user_attention/archive/2026-01/2026-01-05-00000001.md"
        argv = self.lay("decision_waiting_only", (there, None, "something else\n"))
        self.refused("archive/2026-01/2026-01-05-00000001.md exists", 1, *argv)

    def files(self):
        return {str(p): p.read_text("utf-8") for p in sorted(Path().rglob("*.md"))}

    def needs(self, today):
        return L.person_needs(L.load("ledger", ledger.Ledger.open("ledger").ls, ledger.Ledger.open("ledger").read),
                              today)

    def picked(self, tid, today="2026-01-16"):
        text, arch = ledger.Ledger.open("ledger").texts()
        got = L.pickable(text, arch, today=today)
        return next(r["pickable"] for r in got["entries"] if r["id"] == tid)

    def test_a_second_run_changes_nothing(self):
        for name in ("two_steps_one_entry", "own_question_decided", "watch_until", "lifted_question"):
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                os.chdir(d)
                self.assertEqual(self.run_case(name)[0], 0)
                before = self.files()
                argv = CASES[name]["argv"]
                code, got = self.run_writer(*(argv[: argv.index("--id")] if "--id" in argv else argv))
                self.assertEqual((code, got["rows"], got["listed"]), (0, [r for r in got["rows"] if r["row"] == "note"], []))
                self.assertEqual(self.files(), before)
                os.chdir("/")

    def test_a_listed_item_stays_and_the_rest_moves(self):
        case = CASES["other_words_listed"]
        files = dict(case["files"])
        files["user_attention/2026-01-05-00000009.md"] = (
            "## Deploy the worker.\n\n**Kind:** act\n**Added:** 2026-01-05\n**Due:** 2026-01-20\n"
            "**Context:** step (Pat)\n")
        for rel, text in files.items():
            Path(rel).parent.mkdir(parents=True, exist_ok=True)
            Path(rel).write_text(text, "utf-8")
        code, got = self.run_writer(*case["argv"])
        self.assertEqual(code, 1)
        self.assertEqual([x["item"] for x in got["listed"]], ["2026-01-05-00000001"])
        self.assertTrue(Path("user_attention/2026-01-05-00000001.md").exists())
        self.assertFalse(Path("user_attention/2026-01-05-00000009.md").exists())
        again = case["argv"][: case["argv"].index("--id")]
        code, got = self.run_writer(*again, "--own", "2026-01-05-00000001", "--id", "TD-20")
        self.assertEqual((code, got["listed"]), (0, []))
        self.assertEqual([p.name for p in Path("user_attention").glob("*.md")], ["README.md"])

    def test_a_work_order_is_returned_from_the_third_day_and_never_waiting(self):
        self.run_case("work_order_line")
        self.run_writer("migrate-body", "--ledger", "ledger", "--today", "2026-01-15", "--json")
        self.assertNotIn("Asks again", self.files()["ledger/TD-001.md"])
        states = [self.needs(day)[0]["state"] for day in ("2026-01-08", "2026-01-09", "2026-03-01")]
        self.assertEqual(states, ["answered", "returned", "returned"])

    def test_a_waiting_only_decision_waits_until_its_day(self):
        self.run_case("decision_waiting_only")
        self.assertNotIn("answered:", self.files()["ledger/TD-001.md"])
        self.assertEqual([self.needs(d)[0]["state"] for d in ("2026-02-04", "2026-02-05")], ["waiting", "now"])

    def test_a_hidden_step_is_not_waiting(self):
        self.run_case("step_hidden")
        text = self.files()["ledger/TD-011.md"]
        self.assertIn("the board hid this until 2026-03-01", text)
        self.assertNotIn("Asks again", text)
        self.assertEqual(self.needs("2026-01-15")[0]["state"], "now")

    def test_a_migrated_not_yet(self):
        for name, day in (("migrate_not_yet", "2026-02-04"), ("migrate_work_order", None), ("migrate_later", None),
                          ("migrate_work_order_after_not_yet", None), ("migrate_added_again", None),
                          ("migrate_not_yet_below_4", None)):
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                os.chdir(d)
                self.assertEqual(self.run_case(name)[0], 0)
                text = self.files()["ledger/TD-001.md"]
                if day:
                    self.assertIn(f"**Asks again:** {day}\n", text)
                else:
                    self.assertNotIn("Asks again", text)
                os.chdir("/")

    def test_a_not_yet_on_a_parted_gate_outlasts_an_earlier_reply(self):
        self.assertEqual(self.run_case("migrate_parts_not_yet")[0], 0)
        Path("user_attention").mkdir()
        Path("user_attention/README.md").write_text("# Board\n\nLedgerboard: 3\nPeople: Pat, Robin\n", "utf-8")
        Path("user_attention/2026-01-05-00000001.md").write_text(
            "## Should the export ship now?\n\n**Kind:** decide\n**Added:** 2026-01-05\n"
            "**Context:** TD-1 decision (Robin)\n**Answers:** Go | No\n\n"
            "**Log:**\n- 2026-01-06: Robin: what does it cost?\n", "utf-8")
        code, got = self.run_writer(*CASES["own_question_decided"]["argv"])
        self.assertEqual((code, got["rows"][0]["id"]), (0, "TD-011"))
        self.assertIn("**Asks again:** 2026-02-08\n", self.files()["ledger/TD-011.md"])

    def test_what_was_filed_is_finished_by_the_answer(self):
        # a step filed on its own carries a Last step, so Done (a look's Works) archives it
        for name, word in (("step_no_entry", "Done"), ("look_own", "Works")):
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                os.chdir(d)
                self.run_case(name)
                text = self.files()["ledger/TD-011.md"]
                self.assertIn("**Last step:**", text)
                self.assertNotIn("**Step:**", text)
                code, got = self.run_writer("answer", "TD-11", word, "--by", "Pat", "--ledger", "ledger", "--json")
                self.assertEqual((code, got["archived"]), (0, True), got)
                os.chdir("/")

    def test_a_question_filed_or_parted_is_pickable_once_lifted(self):
        for name, who, word in (("decide_own_undecided", "Pat", "Blue"), ("migrate_parts_two_people", "Robin", "Go")):
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                os.chdir(d)
                self.assertEqual(self.run_case(name)[0], 0)
                self.assertFalse(self.picked("TD-011"))
                code, got = self.run_writer("answer", "TD-11", word, "--by", who, "--ledger", "ledger",
                                            "--today", "2026-01-16", "--json")
                self.assertEqual((code, got["outcome"]), (0, "lifted"), got)
                self.assertTrue(self.picked("TD-011"))
                os.chdir("/")

    def test_a_question_filed_or_parted_as_go_or_no_is_pickable_once_answered_no(self):
        # an entry that is only a question has its work whatever the answer, so No lifts it too
        for name, who in (("other_words_own", "Pat"), ("migrate_parts_two_people", "Robin")):
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                os.chdir(d)
                self.assertEqual(self.run_case(name)[0], 0)
                text = self.files()["ledger/TD-011.md"]
                self.assertIn("**Lifts:** Go | No\n", text)
                code, got = self.run_writer("answer", "TD-11", "No", "--by", who, "--ledger", "ledger",
                                            "--today", "2026-01-16", "--json")
                self.assertEqual((code, got["outcome"]), (0, "lifted"), got)
                self.assertTrue(self.picked("TD-011"))
                os.chdir("/")

    def test_the_merge_check_passes_a_move_of_a_question_with_no_answers(self):
        # TD-446: each moved question with no answers an entry can offer gets one that lifts, so no hand-written one
        for name in ("decide_no_answers", "decide_one_answer", "migrate_parts_no_answers"):
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                os.chdir(d)
                base = dict(CASES[name]["files"])
                base["ledger/README.md"] = base["ledger/README.md"].replace("Ledgerboard: 4\n", "")
                self.assertEqual(self.run_case(name)[0], 0)
                head = self.files()
                head.setdefault("user_attention/README.md", "# Board\n\nLedgerboard: 3\n")  # its People: is moved
                base, head = ({f"docs/{p}": t for p, t in tree.items()} for tree in (base, head))
                self.assertEqual(L.uncovered_decisions(base, head, [], "acme/widgets"), ([], []))
                self.assertIn("**Answers:** Go | Not yet\n", head["docs/ledger/TD-011.md"])
                who = "Robin" if name == "migrate_parts_no_answers" else "Pat"
                code, got = self.run_writer("answer", "TD-11", "Go", "--by", who, "--ledger", "ledger",
                                            "--today", "2026-01-16", "--json")
                self.assertEqual((code, got["outcome"]), (0, "lifted"), got)
                os.chdir("/")

    def part_then_take(self, more="", answers=""):
        """``migrate-body`` parts Robin's gate, then ``take-board`` moves Robin's board question about the entry."""
        case = CASES["migrate_parts_no_answers"]
        for rel, text in case["files"].items():
            Path(rel).parent.mkdir(parents=True, exist_ok=True)
            if rel == "ledger/TD-001.md" and answers:
                text = text.replace("**Ask:**", f"**Answers:** {answers}\n\n**Ask:**")
            Path(rel).write_text(text, "utf-8")
        base = {f"docs/{p}": t for p, t in self.files().items()}
        base["docs/ledger/README.md"] = base["docs/ledger/README.md"].replace("Ledgerboard: 4\n", "")
        words = next(ln.removeprefix("**Ask:** ") for ln in case["files"]["ledger/TD-001.md"].splitlines()
                     if ln.startswith("**Ask:** "))
        self.assertEqual(self.run_writer(*case["argv"])[0], 0)
        Path("user_attention").mkdir(exist_ok=True)
        Path("user_attention/README.md").write_text("# Board\n\nLedgerboard: 3\nPeople: Pat, Robin\n", "utf-8")
        Path("user_attention/2026-01-05-00000001.md").write_text(
            f"## {words}\n\n**Kind:** decide\n**Added:** 2026-01-05\n**Due:** 2026-01-20\n{more}"
            "**Context:** TD-1 decision (Robin)\n", "utf-8")
        code, got = self.run_writer("take-board", "--board", "user_attention", "--ledger", "ledger", "--id", "TD-012",
                                    "--today", "2026-01-15", "--json")
        head = {f"docs/{p}": t for p, t in self.files().items()}
        self.assertEqual((code, got["listed"]), (0, []), got)
        self.assertEqual([(r["row"], r["id"]) for r in got["rows"]], [("question", "TD-011")])
        self.assertNotIn("docs/ledger/TD-012.md", head)
        self.assertEqual(L.uncovered_decisions(base, head, [], "acme/widgets"), ([], []))
        return head["docs/ledger/TD-011.md"]

    def test_a_parted_gate_takes_its_board_question_over_the_plain_answers(self):
        offers = "**Answers:** File | Link\n"
        for name, more, answers, lifts in (
                ("undecided", offers, "File | Link", "File | Link"),
                ("decided", offers + "**Decided:** 2026-01-10 by Robin — Link\n", "File | Link", "File | Link"),
                ("no answers", "", "Go | Not yet", "Go"),
                ("one answer", "**Answers:** File\n", "Go | Not yet", "Go")):
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                os.chdir(d)
                part = self.part_then_take(more)
                self.assertIn(f"**Answers:** {answers}\n", part)
                self.assertIn(f"**Lifts:** {lifts}\n", part)
                if name == "decided":
                    self.assertRegex(part, "answered.*Link")
                if name == "one answer":
                    self.assertIn("The board item offered: File", part)
                os.chdir("/")

    def test_a_pair_the_parted_entry_really_wrote_is_still_compared(self):
        with self.assertRaises(AssertionError) as raised:
            self.part_then_take("**Answers:** File | Link\n", answers="Go | Not yet")
        self.assertIn("in other words or other answers", str(raised.exception))

    def test_the_gate_of_a_left_answer_with_no_answers_has_one_that_lifts(self):
        asking = json.loads((ROOT / "fixtures" / "asking" / "cases.json").read_text("utf-8"))["cases"]
        case = next(c for c in asking if c["name"] == "left_answer_no_answers")
        for rel, text in case["files"].items():
            Path(rel).parent.mkdir(parents=True, exist_ok=True)
            Path(rel).write_text(text, "utf-8")
        base = {f"docs/{p}": t for p, t in self.files().items() if p.startswith("ledger/")}
        self.assertEqual(self.run_writer(*case["argv"])[0], 0)
        head = {f"docs/{p}": t for p, t in self.files().items() if p.startswith("ledger/")}
        self.assertIn("**Lifts:** Go\n", head["docs/ledger/TD-010.md"])
        self.assertEqual(L.uncovered_decisions(base, head, [], "acme/widgets"), ([], []))

    def test_a_file_the_board_skips_keeps_the_run_failing(self):
        code, got = self.run_case("skipped_item_files")
        self.assertEqual(code, 1)
        self.assertEqual([x["item"] for x in got["listed"]],
                         ["2026-01-05-00000001.md", "2026-01-05-00000002.md", "notes.md"])
        self.assertTrue(Path("user_attention/2026-01-05-00000001.md").exists())

    def test_a_part_migrate_body_made_takes_the_answer_given_before_the_move(self):
        case = CASES["migrate_parts_two_people"]
        files = dict(case["files"])
        files["user_attention/README.md"] = "# Board\n\nLedgerboard: 3\nPeople: Pat, Robin\n"
        files["user_attention/2026-01-05-00000001.md"] = (
            "## Should the export ship now?\n\n**Kind:** decide\n**Added:** 2026-01-05\n"
            "**Context:** TD-1 decision (Robin)\n**Answers:** Go | No\n**Decided:** 2026-01-07 by Robin — No\n")
        for rel, text in files.items():
            Path(rel).parent.mkdir(parents=True, exist_ok=True)
            Path(rel).write_text(text, "utf-8")
        self.assertEqual(self.run_writer(*case["argv"])[0], 0)
        code, got = self.run_writer("take-board", "--board", "user_attention", "--ledger", "ledger",
                                    "--today", "2026-01-15", "--json")
        self.assertEqual((code, [(r["row"], r["id"]) for r in got["rows"]]), (0, [("question", "TD-011")]), got)
        self.assertIn('answered: decision (Robin) — by Robin; answer "No"', self.files()["ledger/TD-011.md"])

    def test_the_moved_ledger_stands_without_an_error(self):
        for name, case in CASES.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                os.chdir(d)
                if self.run_case(name)[0] == 0 and case["argv"][0] == "take-board":
                    self.assertEqual(self.run_writer("--check", "--ledger", "ledger", "--json")[0], 0)
                os.chdir("/")


if __name__ == "__main__":
    unittest.main()
