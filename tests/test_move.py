"""*Moving a repo* (SPEC): what one fixture command cannot show of ``take-board`` and ``migrate-body`` — a second run,
what ``person_needs()`` reads of the moved entries, and that what was filed is finished by the person's answer."""

import contextlib
import dataclasses
import io
import json
import os
import re
import tempfile
import unittest
from pathlib import Path

import ledgerboard as L
from ledgerboard import ledger
from tests.spec_text import spec_text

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

    def test_an_answer_that_would_read_as_a_note_is_refused_and_nothing_is_written(self):
        """A moved ledger quotes an item's answer, and its Log would end it at `"; note "`."""
        argv = self.lay("decision_waiting_only",
                        (self.ITEM, self.DECIDED, '**Decided:** 2026-01-06 by Pat — a"; note "b\n'))
        before = self.files()
        code, out = self.run_writer(*argv)
        self.assertNotEqual(code, 0, out)
        self.assertIn("start of a note", json.dumps(out))
        self.assertEqual(self.files(), before)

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

    def test_an_archived_entry_with_two_peoples_decisions_is_left_alone(self):
        case = CASES["migrate_parts_two_people"]
        entry = case["files"]["ledger/TD-001.md"].replace("**Status:** Open", "**Status:** Resolved 2026-01-04")
        Path("ledger/archive").mkdir(parents=True)
        Path("ledger/README.md").write_text(case["files"]["ledger/README.md"], "utf-8")
        Path("ledger/archive/TD-001.md").write_text(entry, "utf-8")
        before = self.files()
        code, got = self.run_writer("migrate-body", "--ledger", "ledger", "--today", "2026-01-15", "--json")
        self.assertEqual((code, got.get("entries"), got.get("migrated"), got.get("parted")), (0, 1, [], None), got)
        self.assertEqual(self.files(), before)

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

    def test_asks_again_is_not_written_over_the_field_or_where_an_answer_stands(self):
        field = ("ledger/TD-001.md", "**Blocked by:** decision (Pat)\n",
                 "**Blocked by:** decision (Pat)\n**Asks again:** 2026-01-20\n")
        nothing = ("ledger/README.md", "People: Pat, Robin\n", "People: Pat, Robin\nNot answers: Say again\n")

        def answered(words):
            line = "- 2026-01-05: kept waiting:"
            return ("ledger/TD-001.md", line,
                    f'- 2026-01-04: answered: decision (Pat) — by Pat; answer "{words}"\n{line}')

        for name, edits, days in (("the field", (field,), ["2026-01-20"]),
                                  ("an answer", (answered("Go"),), []),
                                  ("an answer that answers nothing", (nothing, answered("Say again")),
                                   ["2026-02-04"])):
            with self.subTest(name):
                self.assertEqual(self.run_writer(*self.lay("migrate_not_yet", *edits))[0], 0)
                got = Path("ledger/TD-001.md").read_text("utf-8")
                self.assertEqual(re.findall(r"^\*\*Asks again:\*\* (.*)$", got, re.M), days)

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

    def part_then_take(self, more="", answers="", parent="TD-001", gate=" decision (Robin)", log=""):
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
        if parent != "TD-001":
            code, got = self.run_writer("renumber", "TD-1", "--id", parent, "--ledger", "ledger", "--json")
            self.assertEqual(code, 0, got)
            self.assertIn(f"**Part of:** {parent}\n", self.files()["ledger/TD-011.md"])
        Path("user_attention").mkdir(exist_ok=True)
        Path("user_attention/README.md").write_text("# Board\n\nLedgerboard: 3\nPeople: Pat, Robin\n", "utf-8")
        Path("user_attention/2026-01-05-00000001.md").write_text(
            f"## {words}\n\n**Kind:** decide\n**Added:** 2026-01-05\n**Due:** 2026-01-20\n{more}"
            f"**Context:** {parent}{gate}\n{log}", "utf-8")
        code, got = self.run_writer("take-board", "--board", "user_attention", "--ledger", "ledger", "--id", "TD-012",
                                    "--today", "2026-01-15", "--json")
        head = {f"docs/{p}": t for p, t in self.files().items()}
        self.assertEqual((code, got["listed"]), (0, []), got)
        self.assertEqual([(r["row"], r["id"]) for r in got["rows"]], [("question", "TD-011")])
        self.assertNotIn("docs/ledger/TD-012.md", head)
        if parent == "TD-001":  # a renumber before the move is its own pull request, not one the check reads here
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

    def test_a_part_of_a_renumbered_parent_still_takes_its_board_question(self):
        # TD-475: the part's Why and Log keep the parent's old id, and take-board filed the question again
        self.part_then_take("**Answers:** File | Link\n", parent="TD-020")

    def test_someone_asked_on_a_renumbered_parents_part_is_named(self):
        with self.assertRaises(AssertionError) as raised:
            self.part_then_take("**Answers:** Go | Not yet\n", parent="TD-020", gate="",
                                log="\n**Log:**\n- 2026-01-06: Robin: which?\n")
        self.assertIn("Robin wrote on it", str(raised.exception))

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

def open_entry(tid, more="", *, answers=None, owner="grinder", gate: str | None = "decision (Pat)", part_of=None):
    """An open entry of a moved ledger; with ``answers`` (their lines, "" for none) it asks the export's question."""
    head = [f"## {tid}: Ship the export", "", "**Priority:** High", "**Type:** feature", "**Added:** 2026-01-02",
            f"**Owner:** {owner}", "**Kind:** build", "**Status:** Open",
            *([f"**Blocked by:** {gate}"] if gate else []), *([f"**Part of:** {part_of}"] if part_of else [])]
    asks = "" if answers is None else f"**Ask:** Should the export ship now?\n\n{answers}"
    log = f"\n**Log:**\n- 2026-01-02: gate added: {gate}\n" if gate else ""
    return "\n".join(head) + f"\n\n**Why:** It is wanted.\n\n{asks}{more}**Fix:** Write it.\n{log}"


def board_item(words, *fields, detail=""):
    return (f"## {words}\n\n**Added:** 2026-01-05\n" + "".join(f"{f}\n" for f in fields)
            + (f"\n{detail}" if detail else ""))


OFFERED = "**Answers:** Go (default) — I ship it | Hold: <why> — I wait\n\n"


class Written(unittest.TestCase):
    """What a moved item writes onto an entry: what only the item has, and what differs (SPEC *Moving a repo*)."""

    setUp, run_writer = Moved.setUp, Moved.run_writer

    def take(self, item, *entries, ids=(), flags=(), people="Pat"):
        files = {"ledger/README.md": f"# Ledger\n\nLedgerboard: 4\nMoved from: 0123abc\nPeople: {people}\n"
                                     "Fields: Owner = grinder | person; Kind = build | live-check\n",
                 "user_attention/README.md": "# Board\n\nLedgerboard: 3\n",
                 "user_attention/2026-01-05-00000001.md": item}
        files.update({f"ledger/TD-{n:03}.md": t for n, t in enumerate(entries, 1)})
        for rel, text in files.items():
            Path(rel).parent.mkdir(parents=True, exist_ok=True)
            Path(rel).write_text(text, "utf-8")
        return self.run_writer("take-board", "--board", "user_attention", "--ledger", "ledger", "--today", "2026-01-15",
                               "--json", *(a for i in ids for a in ("--id", i)), *flags)

    def written(self, tid, item, *entries, ids=()):
        code, got = self.take(item, *entries, ids=ids)
        self.assertEqual((code, got["listed"]), (0, []), got)
        return Path(f"ledger/{tid}.md").read_text("utf-8")

    def test_a_question_of_its_own_keeps_what_has_no_other_place(self):
        text = self.written("TD-011", board_item(
            "Decide the export colour.", "**Kind:** decide", "**Answers:** Blue — it is painted blue",
            "**Parts:** TD-9, TD-10", "**Doer:** team core",
            detail="- **Question:** Which colour should the export be?\n"), ids=["TD-11"])
        self.assertIn("**Ask:** Which colour should the export be?\n", text)
        self.assertIn("**Context:** The board item's words: Decide the export colour.\n"
                      "The board offered: Blue — it is painted blue\n"
                      "The board item's Parts: TD-9, TD-10\n"
                      "The board item's Doer: team core\n"
                      "Moved from board item 2026-01-05-00000001\n", text)
        self.assertIn("**Answers:** Go | Not yet\n", text)

    def test_a_question_of_its_own_keeps_a_lifts_beside_answers_it_cannot_offer(self):
        # the plain answers' Lifts, but the item has answers of its own: its Lifts is not theirs to stand for
        text = self.written("TD-011", board_item(
            "Which colour should the export be?", "**Kind:** decide", "**Answers:** Go — blue | Go — green",
            "**Lifts:** Go"), ids=["TD-11"])
        self.assertIn("**Context:** The board offered: Go — blue | Go — green\n"
                      "The board item's Lifts: Go\n"
                      "Moved from board item 2026-01-05-00000001\n", text)
        self.assertIn("**Lifts:** Go\n\n**Answers:** Go | Not yet\n", text)

    def test_a_question_of_its_own_writes_the_lifts_of_offered_answers_once(self):
        text = self.written("TD-011", board_item(
            "Which colour should the export be?", "**Kind:** decide",
            "**Answers:** Blue — it is painted blue | Green — it is painted green", "**Lifts:** Blue"), ids=["TD-11"])
        self.assertIn("**Lifts:** Blue\n", text)
        self.assertIn("**Context:** Moved from board item 2026-01-05-00000001\n", text)

    def test_a_step_of_its_own_keeps_the_answers_and_question(self):
        text = self.written("TD-011", board_item(
            "Deploy the worker.", "**Kind:** act", "**Answers:** Done — it is up | Failed — it is not",
            detail="- **Question:** Did it come up?\n"), ids=["TD-11"])
        self.assertIn("**Last step:** Deploy the worker.\n", text)
        self.assertIn("**Context:** The board offered: Done — it is up | Failed — it is not\n"
                      "The board item asked: Did it come up?\n"
                      "Moved from board item 2026-01-05-00000001\n", text)

    def test_only_a_looks_plain_fixed_answers_go_unwritten(self):
        for name, kind, answers in (
                ("a step with the look's labels", "act", "Works | Not right: <what>"),
                ("a look with other answers", "look", "Fine | Broken"),
                ("a look with a consequence", "look", "Works — I close it | Not right: <what>")):
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                os.chdir(d)
                text = self.written("TD-011", board_item("Deploy the worker.", f"**Kind:** {kind}",
                                                         f"**Answers:** {answers}"), ids=["TD-11"])
                self.assertIn(f"**Context:** The board offered: {answers}\n", text)
                os.chdir("/")

    def test_a_step_keeps_a_lifts_of_works(self):
        text = self.written("TD-011", board_item("Deploy the worker.", "**Kind:** act", "**Lifts:** Works"),
                            ids=["TD-11"])
        self.assertIn("**Context:** The board item's Lifts: Works\n", text)

    def test_a_kept_lifts_reads_a_label_holding_a_bar_as_one_label(self):
        # each road that keeps a Lifts: an entry of its own, a step's or a question's, and a question it goes onto,
        # with no answers to write it with or beside the entry's own
        lifts = r"**Lifts:** keep \| drop"
        kept = "The board item's Lifts: keep \\| drop\n"
        answers = r"**Answers:** keep \| drop | Neither"
        ours = answers + "\n\n**Lifts:** Neither\n\n"
        for name, fields, entry, tid in (
                ("a step", ("**Kind:** act", lifts), None, "TD-011"),
                ("a question", ("**Kind:** decide", lifts), None, "TD-011"),
                ("a question with no answers", ("**Kind:** decide", "**Context:** TD-1", lifts),
                 open_entry("TD-001", "**Ask:** Should the export ship now?\n\n"), "TD-001"),
                ("a question with its own", ("**Kind:** decide", "**Context:** TD-1", answers, lifts),
                 open_entry("TD-001", "**Ask:** Should the export ship now?\n\n" + ours), "TD-001")):
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                os.chdir(d)
                item = board_item("Should the export ship now?", *fields)
                read = L.parse_item(item)
                assert read is not None
                self.assertEqual(read.lifts, ["keep | drop"])
                entries = [entry] if entry else []
                text = self.written(tid, item, *entries, ids=[] if entry else ["TD-11"])
                self.assertIn(kept, text)
                os.chdir("/")

    def test_a_step_on_an_entry_keeps_the_answers_and_question(self):
        text = self.written("TD-001", board_item(
            "Deploy the worker.", "**Kind:** act", "**Context:** TD-1",
            "**Answers:** Done — it is up | Failed — it is not", detail="- **Question:** Did it come up?\n"),
            open_entry("TD-001", "**Context:** The worker is built.\n\n", owner="person", gate=None))
        self.assertIn("**Step:** Deploy the worker.\n", text)
        self.assertIn("**Context:** The worker is built.\n"
                      "The board offered: Done — it is up | Failed — it is not\n"
                      "The board item asked: Did it come up?\n", text)

    def question(self, *fields, detail=""):
        return board_item("Should the export ship now?", "**Kind:** decide", "**Context:** TD-1", *fields,
                          detail=detail)

    ASKED = "**Answers:** Go — I ship it | Hold: <why> — I wait\n\n"

    def test_a_decision_with_no_name_is_the_gate_persons(self):
        text = self.written("TD-001", self.question("**Answers:** Go — I ship it | Hold: <why> — I wait",
                                                    "**Decided:** 2026-01-06 — Go"),
                            open_entry("TD-001", answers=self.ASKED))
        self.assertIn('- 2026-01-06: answered: decision (Pat) — by Pat; answer "Go"\n', text)

    def test_a_reply_with_no_name_is_nobodys(self):
        # no reader gives a reply an empty name: this one is built by hand, as a caller of take_board() could
        read = L.parse_item(self.question("**Answers:** Go — I ship it | Hold: <why> — I wait"),
                            "2026-01-05-00000001.md")
        assert read is not None
        item = dataclasses.replace(read, replies=[("", "2026-01-06", "Go")])
        ledger_text = ("# Ledger\n\nLedgerboard: 4\nMoved from: 0123abc\nPeople: Pat\n"
                       "Fields: Owner = grinder | person; Kind = build | live-check\n")
        got = L.take_board([item], [], {"TD-001": open_entry("TD-001", answers=self.ASKED)}, [], ledger_text,
                           today="2026-01-15")
        text = got["entries"]["TD-001"]
        self.assertIn("- 2026-01-15: reply on the board by no name, 2026-01-06: Go\n", text)
        self.assertNotIn("answered:", text)

    def test_the_items_default_mark_is_written_on_unmarked_answers(self):
        text = self.written("TD-001", self.question("**Answers:** Go (default) — I ship it | Hold: <why> — I wait"),
                            open_entry("TD-001", answers="**Answers:** Go — I ship it | Hold: <why> — I wait\n\n"))
        self.assertIn("**Answers:** Go (default) — I ship it | Hold: <why> — I wait\n", text)
        self.assertNotIn("The board item offered", text)

    def test_the_items_recommended_keeps_one_label_where_the_entry_marks_another_answer(self):
        item = self.question("**Answers:** Go (default) — I ship it | Hold — I wait",
                             detail="- **Recommended:** Go — it is tested\n")
        marks_hold = "**Answers:** Go — I ship it | Hold (default) — I wait\n\n"
        for name, own, line in (
                ("none of its own", "", "**Recommended:** Go — it is tested\n"),
                ("its own", "**Recommended:** wait for the audit\n\n",
                 "The board item recommended: Go — it is tested\n")):
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                os.chdir(d)
                text = self.written("TD-001", item, open_entry("TD-001", own, answers=marks_hold))
                self.assertIn(line, text)
                self.assertNotIn("Go — Go", text)
                os.chdir("/")

    def test_a_recommended_written_without_its_label_is_kept_with_it(self):
        item = self.question("**Answers:** Go (default) — I ship it | Hold — I wait",
                             detail="- **Recommended:** Good coverage — it is tested\n")
        text = self.written("TD-001", item, open_entry(
            "TD-001", "**Recommended:** wait for the audit\n\n",
            answers="**Answers:** Go — I ship it | Hold (default) — I wait\n\n"))
        self.assertIn("The board item recommended: Go — Good coverage — it is tested\n", text)

    def test_the_default_the_item_brings_to_an_entry_leads_its_recommended_too(self):
        text = self.written(
            "TD-001", self.question("**Answers:** Go (default) — I ship it | Hold — I wait",
                                    detail="- **Recommended:** Go — it is tested\n"),
            open_entry("TD-001", "**Recommended:** it is tested\n\n", answers=""))
        self.assertIn("**Answers:** Go (default) — I ship it | Hold — I wait\n", text)
        self.assertNotIn("The board item", text)

    def test_answers_an_entry_cannot_offer_leave_the_item_listed(self):
        entry = open_entry("TD-001", answers="")
        code, got = self.take(self.question("**Answers:** Go — I ship it"), entry)
        self.assertEqual((code, got["listed"]), (1, [{"item": "2026-01-05-00000001",
                                                      "why": "its answers cannot be offered on an entry"}]), got)
        self.assertEqual(Path("ledger/TD-001.md").read_text("utf-8"), entry)

    def test_a_consequence_that_differs_is_kept_in_the_context(self):
        text = self.written(
            "TD-001", self.question("**Answers:** Go (default) — it ships on Monday | Hold: <why> — I wait"),
            open_entry("TD-001", answers=OFFERED))
        self.assertIn(OFFERED, text)
        self.assertIn("**Context:** The board item offered: Go (default) — it ships on Monday | Hold: <why> — I wait\n",
                      text)

    def test_the_same_lifts_in_another_order_are_not_written(self):
        text = self.written(
            "TD-001", self.question("**Answers:** Go (default) — I ship it | Hold: <why> — I wait",
                                    "**Lifts:** Hold: <why> | Go"),
            open_entry("TD-001", answers=OFFERED + "**Lifts:** Go | Hold: <why>\n\n"))
        self.assertIn("**Lifts:** Go | Hold: <why>\n", text)
        self.assertNotIn("The board item", text)

    def stood_in(self, answers="**Answers:** Go | Not yet\n\n**Lifts:** Go\n\n"):
        """A part that was given the plain answers for none, now offering ``answers``."""
        return (open_entry("TD-001", answers=answers)
                + f"- 2026-01-02: {L.STAND_IN_NOTE}\n")

    def test_lifts_the_entry_takes_from_the_item_are_not_also_written_as_differing(self):
        text = self.written("TD-001", self.question("**Answers:** Ship — I ship it | Hold — I wait", "**Lifts:** Ship"),
                            self.stood_in())
        self.assertIn("**Lifts:** Ship\n", text)
        self.assertNotIn("The board item", text)

    def test_answers_that_take_no_place_of_the_plain_ones_are_kept_once(self):
        text = self.written("TD-001", self.question("**Answers:** Not yet — I wait"), self.stood_in())
        self.assertEqual(text.count("The board item offered: Not yet — I wait\n"), 1, text)

    def test_a_part_whose_plain_answers_were_since_written_keeps_its_own(self):
        item = self.question("**Answers:** Go — it ships today | Not yet — it waits", "**Lifts:** Go")
        for name, answers in (
                ("answers", "**Answers:** Go — I ship it | Not yet\n\n**Lifts:** Go\n\n"),
                ("default", "**Answers:** Go (default) | Not yet\n\n**Lifts:** Go\n\n"),
                ("lifts", "**Answers:** Go | Not yet\n\n")):  # the line was taken off
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                os.chdir(d)
                text = self.written("TD-001", item, self.stood_in(answers))
                if name != "lifts":  # the item's own Lifts is added where the entry has none
                    self.assertIn(answers, text)
                else:
                    self.assertIn("**Answers:** Go | Not yet\n", text)
                self.assertIn("The board item offered: Go — it ships today | Not yet — it waits\n", text)
                os.chdir("/")

    def test_a_part_whose_written_answers_cannot_be_offered_is_not_overwritten(self):
        part = self.stood_in("**Answers:** Go | Go\n\n")
        code, got = self.take(self.question("**Answers:** Go — I ship it | Not yet — I wait"), part)
        self.assertEqual((code, [r["item"] for r in got["listed"]]), (1, ["2026-01-05-00000001"]), got)
        self.assertEqual(Path("ledger/TD-001.md").read_text("utf-8"), part)

    def test_a_part_whose_plain_answers_were_taken_off_takes_the_items(self):
        text = self.written("TD-001", self.question("**Answers:** Ship — I ship it | Hold — I wait"), self.stood_in(""))
        self.assertIn("**Answers:** Ship — I ship it | Hold — I wait\n", text)

    def test_answers_with_no_consequences_differ_from_none(self):
        text = self.written("TD-001", self.question("**Answers:** Go (default) | Hold: <why>"),
                            open_entry("TD-001", answers=OFFERED))
        self.assertNotIn("The board item offered", text)

    # a label holding a bar, as `Answers` and `Lifts` write it, through each writer of a `Lifts` value a move uses
    BARRED = "**Answers:** Red \\| blue — I paint it | Hold — I wait"

    def assert_the_bar_is_read_back(self, text, labels, lifts):
        got = L.entry_answers(text) or {"answers": [], "lifts": None}
        self.assertEqual(([L.split_answer(a)[0] for a in got["answers"]], got["lifts"]), (labels, lifts), text)

    def test_a_bar_in_a_label_stays_in_it_on_the_answers_an_entry_takes_from_an_item(self):
        text = self.written("TD-001", self.question(self.BARRED), open_entry("TD-001", answers=""))
        self.assert_the_bar_is_read_back(text, ["Red | blue", "Hold"], ["Red | blue", "Hold"])

    def test_a_bar_in_a_label_stays_in_it_on_the_lifts_added_to_an_entrys_answers(self):
        answers = "**Answers:** Go — I ship it | Red \\| blue — I paint it"
        text = self.written("TD-001", self.question(answers, "**Lifts:** Red \\| blue"),
                            open_entry("TD-001", answers=answers + "\n\n"))
        self.assert_the_bar_is_read_back(text, ["Go", "Red | blue"], ["Red | blue"])

    def test_a_bar_in_a_label_stays_in_it_on_the_lifts_of_a_parted_entry(self):
        Path("ledger").mkdir()
        Path("ledger/README.md").write_text("# Ledger\n\nLedgerboard: 4\nPeople: Pat, Robin\n", "utf-8")
        Path("ledger/TD-001.md").write_text(
            open_entry("TD-001", answers=self.BARRED + "\n\n", gate="decision (Pat), decision (Robin)"), "utf-8")
        code, got = self.run_writer("migrate-body", "--ledger", "ledger", "--today", "2026-01-15", "--id", "TD-11",
                                    "--json")
        self.assertEqual(code, 0, got)
        self.assert_the_bar_is_read_back(Path("ledger/TD-011.md").read_text("utf-8"), ["Red | blue", "Hold"],
                                         ["Red | blue", "Hold"])

    def test_a_part_named_in_another_repo_is_not_covered(self):
        text = self.written(
            "TD-001", self.question("**Answers:** Go (default) — I ship it | Hold: <why> — I wait",
                                    "**Parts:** acme/other#TD-2"),
            open_entry("TD-001", answers=OFFERED),
            open_entry("TD-002", part_of="TD-001"))  # the same number here, a part the item does not list
        self.assertNotIn("**Covers:**", text)
        self.assertIn("**Context:** The board item's Parts: acme/other#TD-2\n", text)

    def test_only_open_parts_of_the_entry_that_carry_the_gate_are_covered(self):
        text = self.written(
            "TD-001", self.question("**Answers:** Go (default) — I ship it | Hold: <why> — I wait",
                                    "**Parts:** TD-2, TD-3, TD-4, TD-5, TD-9, acme/other#TD-2"),
            open_entry("TD-001", answers=OFFERED),
            open_entry("TD-002", part_of="TD-001"),
            open_entry("TD-003", part_of="TD-002"),  # a part of another entry
            open_entry("TD-004", part_of="TD-001", gate=None),  # carries no such gate
            open_entry("TD-005"))  # part of nothing; TD-9 is not open
        self.assertIn("**Covers:** TD-002\n", text)
        self.assertIn("**Context:** The board item's Parts: TD-3, TD-4, TD-5, TD-9, acme/other#TD-2\n", text)

    def parted(self, tid, parent, person):
        """An open entry ``migrate-body`` parted from ``parent``, asking ``person`` the export's question."""
        return (open_entry(tid, answers=OFFERED, gate=f"decision ({person})", part_of=parent)
                + f"- 2026-01-02: {L.PARTED_NOTE.format(tid=parent)}\n")

    def take_robins(self, *entries):
        item = board_item("Should the export ship now?", "**Kind:** decide", "**Context:** TD-1 decision (Robin)",
                          "**Answers:** Go (default) — I ship it | Hold: <why> — I wait")
        code, got = self.take(item, *entries, ids=["TD-11"], people="Pat, Robin")
        self.assertEqual((code, got["listed"]), (0, []), got)
        return [(r["row"], r["id"]) for r in got["rows"]]

    def test_another_entrys_part_does_not_take_the_item(self):
        other = self.parted("TD-003", "TD-002", "Robin")
        rows = self.take_robins(open_entry("TD-001", answers=OFFERED), open_entry("TD-002", answers=OFFERED), other)
        self.assertEqual(rows, [("filed", "TD-011")])
        self.assertEqual(Path("ledger/TD-003.md").read_text("utf-8"), other)

    def test_the_part_that_carries_the_named_gate_takes_the_item(self):
        first = self.parted("TD-002", "TD-001", "Sam")
        rows = self.take_robins(open_entry("TD-001", answers=OFFERED), first,
                                self.parted("TD-003", "TD-001", "Robin"))
        self.assertEqual(rows, [("question", "TD-003")])
        self.assertEqual(Path("ledger/TD-002.md").read_text("utf-8"), first)

    def rows(self, item, *entries, people="Pat, Robin", flags=()):
        code, got = self.take(item, *entries, ids=["TD-11"], people=people, flags=flags)
        self.assertEqual((code, got["listed"]), (0, []), got)
        return [(r["row"], r["id"]) for r in got["rows"]]

    def test_a_decide_item_with_the_looks_answers_is_a_look_and_no_question(self):
        text = self.written("TD-011", board_item("Deploy the worker.", "**Kind:** decide",
                                                 "**Answers:** Works | Not right: <what>"), ids=["TD-11"])
        self.assertIn("**Last step:** Deploy the worker.\n", text)
        self.assertNotIn("**Ask:**", text)
        self.assertNotIn("**Blocked by:** decision", text)

    def test_an_item_that_is_no_question_is_not_closed_by_its_gates_lift(self):
        entry = (open_entry("TD-001", gate=None) + "\n**Log:**\n- 2026-01-10: gate lifted: decision (Pat) — by Pat; "
                 'answer "Go"\n')
        item = board_item("Deploy the worker.", "**Kind:** act", "**Context:** TD-1 decision (Pat)")
        self.assertEqual(self.rows(item, entry), [("filed", "TD-011")])

    def two_asked(self):
        """TD-1 asking Pat and the part parted from it asking Robin, each the export's question."""
        return open_entry("TD-001", answers=OFFERED), self.parted("TD-002", "TD-001", "Robin")

    ROBIN_WROTE = "\n**Log:**\n- 2026-01-06: Robin: which export?\n"

    def test_an_item_that_names_its_gate_is_not_held_for_someone_else_asked_the_same(self):
        item = board_item("Should the export ship now?", "**Kind:** decide", "**Context:** TD-1 decision (Pat)",
                          "**Answers:** Go (default) — I ship it | Hold: <why> — I wait", detail=self.ROBIN_WROTE)
        self.assertEqual(self.rows(item, *self.two_asked()), [("question", "TD-001")])

    def test_an_item_that_is_no_question_is_not_held_for_someone_else_asked_the_same(self):
        item = board_item("Should the export ship now?", "**Kind:** act", "**Context:** TD-1",
                          "**Answers:** Go (default) — I ship it | Hold: <why> — I wait", detail=self.ROBIN_WROTE)
        self.assertEqual(self.rows(item, *self.two_asked(), flags=["--person", "Pat"]), [("filed", "TD-011")])

    def test_a_question_with_no_open_entry_that_someone_else_wrote_on_is_filed(self):
        item = board_item("Should the export ship now?", "**Kind:** decide", "**Context:** TD-9",
                          detail=self.ROBIN_WROTE)
        self.assertEqual(self.rows(item, flags=["--person", "Pat"]), [("filed", "TD-011")])

    def test_an_entry_that_still_carries_the_gate_takes_the_item_over_its_part(self):
        rows = self.take_robins(open_entry("TD-001", answers=OFFERED, gate="decision (Robin)"),
                                self.parted("TD-002", "TD-001", "Robin"))
        self.assertEqual(rows, [("question", "TD-001")])


class OwnerAndExit(unittest.TestCase):
    """The ``Owner`` of the entries the move writes, and the exit of a run that wrote (SPEC *Moving a repo*)."""

    setUp, run_writer, take = Moved.setUp, Moved.run_writer, Written.take

    def test_a_check_on_a_day_takes_the_owner_most_build_entries_have(self):
        self.assertEqual(self.take(board_item("Look at the export.", "**Kind:** watch", "**Due:** 2026-02-01"),
                                   open_entry("TD-001", gate=None), ids=["TD-11"])[0], 0)
        self.assertIn("**Owner:** grinder\n**Kind:** build\n", Path("ledger/TD-011.md").read_text("utf-8"))

    def test_a_parted_entry_takes_the_owner_most_build_entries_have(self):
        files = {"ledger/README.md": "# Ledger\n\nLedgerboard: 4\nPeople: Pat, Robin\n"
                                     "Fields: Owner = grinder | person; Kind = build | live-check\n",
                 "ledger/TD-001.md": open_entry("TD-001", gate="decision (Pat), decision (Robin)")}
        for rel, text in files.items():
            Path(rel).parent.mkdir(parents=True, exist_ok=True)
            Path(rel).write_text(text, "utf-8")
        code, got = self.run_writer("migrate-body", "--ledger", "ledger", "--today", "2026-01-15", "--id", "TD-11",
                                    "--json")
        self.assertEqual(code, 0, got)
        self.assertIn("**Owner:** grinder\n**Kind:** build\n", Path("ledger/TD-011.md").read_text("utf-8"))

    def one_to_move_and_one_listed(self, *flags):
        Path("user_attention").mkdir(exist_ok=True)
        Path("user_attention/2026-01-05-00000002.md").write_text(
            board_item("Should the export ship now?", "**Kind:** decide", "**Context:** TD-1",
                       "**Answers:** Go — I ship it"), "utf-8")
        return self.take(board_item("Deploy the worker.", "**Kind:** act"), open_entry("TD-001", answers=""),
                         ids=["TD-11"], flags=flags)

    def test_take_board_plan_exits_0_with_the_listed_item_in_the_plan(self):
        code, got = self.one_to_move_and_one_listed("--plan")
        self.assertEqual((code, [r["item"] for r in got["listed"]]), (0, ["2026-01-05-00000002"]), got)
        self.assertIn("ledger/TD-011.md", [c["path"] for c in got["changes"]])
        self.assertFalse(Path("ledger/TD-011.md").exists())

    def test_take_board_exits_1_having_written_while_an_item_is_listed(self):
        code, got = self.one_to_move_and_one_listed()
        self.assertEqual((code, [r["item"] for r in got["listed"]]), (1, ["2026-01-05-00000002"]), got)
        self.assertIn("ledger/TD-011.md", got["paths"])
        self.assertNotIn("refused", got)
        self.assertTrue(Path("ledger/TD-011.md").is_file())

    def test_the_spec_says_so(self):
        spec = " ".join(spec_text().split())
        for said in ("`take-board` exits 1 while an item is listed, having moved the others",
                     "`Kind: build` with the `Owner` most build entries have, the question's Fix",
                     "A **check on a day** is `Kind: build`, with the `Owner` most build entries have,"):
            with self.subTest(said):
                self.assertIn(said, spec)


class UnreadClosed(unittest.TestCase):
    """Items with nothing to move are not listed for a ``Closed`` that does not read (SPEC *Moving a repo*)."""

    setUp, run_writer, take = Moved.setUp, Moved.run_writer, Written.take

    ITEM = Path("user_attention/2026-01-05-00000001.md")

    def test_a_note_stays_on_the_board_unlisted(self):
        item = board_item("The export is on since today.", "**Kind:** fyi", "**Closed:** yesterday")
        code, got = self.take(item)
        self.assertEqual((code, got["listed"], [r["row"] for r in got["rows"]]), (0, [], ["note"]), got)
        self.assertEqual(self.ITEM.read_text("utf-8"), item)

    def test_a_homes_own_line_is_closed_unlisted(self):
        code, got = self.take(board_item("The audit docs of team core stopped in its run: no model. "
                                         "Its next run comes on its clock.", "**Closed:** yesterday"))
        self.assertEqual((code, got["listed"], [r["row"] for r in got["rows"]]), (0, [], ["machine"]), got)
        self.assertFalse(self.ITEM.exists())
        (there,) = Path("user_attention/archive").rglob(self.ITEM.name)
        self.assertIn("**Closed:** 2026-01-15 — closed: the home's own record holds it\n", there.read_text("utf-8"))


class MergeCheck(unittest.TestCase):
    """What ``uncovered_decisions()`` excuses or passes over (SPEC *The merge check of a moved ledger*)."""

    def test_a_covered_part_needs_a_sentence_for_a_step_that_replaces_its_decision(self):
        readme = {"docs/ledger/README.md": "# Ledger\n\nLedgerboard: 4\nPeople: Pat\n"}
        top = open_entry("TD-001", "**Covers:** TD-002\n\n", answers=OFFERED)
        base = {**readme, "docs/ledger/TD-001.md": top}
        covered = {**base, "docs/ledger/TD-002.md": open_entry("TD-002", part_of="TD-001")}
        self.assertEqual(L.uncovered_decisions(base, covered, [], "acme/widgets"), ([], []))
        stepped = {**base, "docs/ledger/TD-002.md": open_entry("TD-002", part_of="TD-001", gate="step (Pat)")}
        refused, _ = L.uncovered_decisions(covered, stepped, [], "acme/widgets")
        self.assertEqual([kind for kind, _ in refused], ["gate-no-sentence"], refused)

    def test_the_pull_request_that_moves_a_repo_may_close_an_item_as_handled(self):
        base = {"docs/ledger/README.md": "# Ledger\n\nPeople: Pat\n"}
        head = {"docs/ledger/README.md": "# Ledger\n\nLedgerboard: 4\nMoved from: 0123abc\nPeople: Pat\n",
                "docs/user_attention/README.md": "# Board\n\nLedgerboard: 3\n",
                "docs/user_attention/archive/2026-01/2026-01-05-00000001.md": board_item(
                    "Deploy the worker.", "**Kind:** act", "**Closed:** 2026-01-10 — handled")}
        self.assertEqual(L.uncovered_decisions(base, head, [], "acme/widgets"), ([], []))


class Refusals(unittest.TestCase):
    """``take-board`` is gated as any other write is, and follows a moved item's links (SPEC *Moving a repo*)."""

    setUp, run_writer, take, files = Moved.setUp, Moved.run_writer, Written.take, Moved.files

    def test_a_written_entry_the_check_would_fail_refuses_the_whole_run(self):
        unnumbered = Path("ledger/unnumbered/2026-01-10-deadbeef.md")
        unnumbered.parent.mkdir(parents=True)
        unnumbered.write_text(open_entry("TD-001", gate=None).replace("## TD-001: ", "## "), "utf-8")
        item = board_item("Deploy the worker.", "**Kind:** act", detail="It waits on 2026-01-10-deadbeef.\n")
        code, got = self.take(item, ids=["TD-11"])
        self.assertEqual(code, 1, got)
        self.assertIn("which has no number yet", got["refused"])
        self.assertFalse(Path("ledger/TD-011.md").exists())
        self.assertTrue(Path("user_attention/2026-01-05-00000001.md").exists())

    def test_links_to_a_moved_item_follow_it_from_the_board_and_an_also_file(self):
        moved = "2026-01-05-00000001.md"
        note = Path("user_attention/2026-01-05-00000002.md")
        also = Path("notes.md")
        note.parent.mkdir()
        note.write_text(board_item("The worker is new.", "**Kind:** fyi", detail=f"See [the deploy]({moved}).\n"),
                        "utf-8")
        also.write_text(f"See [the deploy](user_attention/{moved}).\n", "utf-8")
        code, got = self.take(board_item("Deploy the worker.", "**Kind:** act"), ids=["TD-11"],
                              flags=("--also", str(also)))
        self.assertEqual((code, got["listed"]), (0, []), got)
        (there,) = Path("user_attention").rglob(f"*/{moved}")
        to = there.relative_to("user_attention").as_posix()
        self.assertIn(f"See [the deploy]({to}).", note.read_text("utf-8"))
        self.assertEqual(also.read_text("utf-8"), f"See [the deploy]({there.as_posix()}).\n")


if __name__ == "__main__":
    unittest.main()
