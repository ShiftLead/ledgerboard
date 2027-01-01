"""The writers' and the verdicts' refusals of bad input that no fixture or other test holds (TD-198, TD-227), and
beside an entry edit's refusals what it lets through (LB-578): each refusal's
case calls one function, or a command line, with the input one refusal names and checks that refusal's words, so
deleting the refusal fails a test. decided_file()'s
two read-back guards are reached by making the reader disagree: no input is known to reach either (a fuzz of the
two writers found one for item_file()'s guard alone), and SPEC states the rule they hold. respace()'s is reached
the same way (TD-222): the other read-back guards are held by fixtures."""

import contextlib
import io
import json
import os
import signal
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import ledgerboard as L  # noqa: E402
from ledgerboard import board as B  # noqa: E402
from ledgerboard import ledger as W  # noqa: E402

DUE, TODAY = "2026-01-20", "2026-01-10"
DETAIL = {"context": "The key is old.", "question": "Rotate it now?", "recommended": "it is due."}


def item(kind: str | None = "act", text: str = "Rotate the key", due: str | None = DUE, session=None, host=None,
         context: str | None = "TD-1", **kw) -> str:
    return L.item_file(text, due, TODAY, session, host, context, kind=kind, **kw)


ACT = item()
DECIDE = item("decide", "Go on the split?", context="TD-5 decision (pat)", answers=["Go", "Not yet"], default=0,
              detail=DETAIL)


class Case(unittest.TestCase):
    def refused(self, want: str, fn, *args, **kw):
        """``fn(*args, **kw)`` raises Refused (or the ledger writer's Unusable) whose message holds ``want``."""
        with self.assertRaises((L.Refused, W.Unusable)) as cm:
            fn(*args, **kw)
        self.assertIn(want, str(cm.exception))


class ItemFile(Case):
    def test_its_kind_parts_due_and_names(self):
        self.refused("a kind is one of", item, "chore")
        self.refused("parts is a list of ids, not str", item, "decide", parts="TD-2")
        self.refused("an act needs its Due date", item, due=None)
        self.refused("a session name holds no whitespace", item, session="w 9")
        self.refused("a host name holds no whitespace", item, session="w-9", host="host a")
        self.refused("none of ` , ; ( )", item, session="w(9")  # TD-277: the check's head-name excludes it
        self.refused("a host name holds no whitespace and none of ` , ; ( )", item, session="w-9", host="(a")

    def test_its_answers_and_default(self):
        self.refused("answers is a list of strings", item, "decide", answers="Go | Not yet", detail=DETAIL)
        self.refused("an answer may not carry ` (default)`", item, "decide", answers=["Go (default)", "No"],
                     detail=DETAIL)
        self.refused("two answers have the same label", item, "decide", answers=["Go", "Go — at once"], detail=DETAIL)
        self.refused("default is the index of one of the 2 answers, not 2", item, "decide", answers=["Go", "No"],
                     default=2, detail=DETAIL)
        self.refused("a decide needs its detail block's question, recommended", item, "decide",
                     answers=["Go", "No"], detail={"context": "c"})
        self.refused("a look's answers are the writer's", item, "look", answers=["Works", "No"])
        self.refused("a look's default is 0 (Works), or None", item, "look", default=1)
        self.refused("an act carries no answers", item, answers=["Go", "No"])
        self.refused("default marks one of a decide's or a look's answers", item, default=0)

    def test_its_lifts_and_parts(self):
        gated = {"context": "TD-5 decision (pat)", "answers": ["Go", "Db"], "detail": DETAIL}
        self.refused("only a decide names the answers that lift", item, lifts=["Go"])
        self.refused("'db' is named twice among the lifting answers", item, "decide", lifts=["Db", "db"], **gated)
        self.refused("lifts names one or more of the answers", item, "decide", lifts=[], **gated)
        self.refused("a decide that lifts a gate names exactly one entry", item, "decide", answers=["Go", "Db"],
                     detail=DETAIL, context="TD-5 decision (pat), see TD-6")
        self.refused("a decide with parts offers an answer that lifts", item, "decide", answers=["Files", "Db"],
                     detail=DETAIL, context="TD-5 decision (pat)", parts=["TD-6"])

    def test_its_detail_block(self):
        self.refused("detail is a mapping of the block's parts", item, detail="the key is old")
        self.refused("a detail block's parts are context, question, caveats, recommended, otherwise, not why",
                     item, detail={"why": "x"})
        self.refused("the detail block's otherwise is a string", item, detail={"recommended": "r", "otherwise": 3})
        self.refused("otherwise is written on the Recommended bullet: give recommended too", item,
                     detail={"otherwise": "o"})
        self.refused("the detail block's context is a string, or a list of strings", item, detail={"context": 3})
        self.refused("the detail block's context is empty", item, detail={"context": []})
        self.refused("the detail block's question is one line", item, detail={"question": "a\nb"})
        self.refused("the detail block's caveats is empty", item, detail={"caveats": "  "})

    def test_a_file_the_reader_would_not_read_back_is_refused(self):
        self.refused("the board's reader would not read this item back as meant", item, "decide",
                     answers=["Go —", "No"], default=0, detail=DETAIL)  # the mark goes after the dash


class DecidedFile(Case):
    def decided(self, words="Go", by=None, ref="TD-5"):
        return L.decided_file("Go on the split?", ref, ["Go", "Not yet"], 0, words, TODAY, by=by)

    def test_its_words_and_who(self):
        self.refused("a decision needs its words", self.decided, "  ")
        self.refused("who answered, 'pat lee', is not a person's name", self.decided, by="pat lee")

    def test_a_file_the_reader_would_not_read_back_is_refused(self):
        real = L.parse_item
        with mock.patch.object(L, "parse_item", lambda t: real(t.replace("— Go", "— Stop"))):
            self.refused("the board's reader would not read back 'Decided: Go'", self.decided)
        with mock.patch.object(L, "parse_item", lambda t: real(t.replace("TD-5", "TD-6"))):
            self.refused("the board's reader would not read back 'Context: TD-5'", self.decided)


class EditItem(Case):
    def edit(self, text, action, **kw):
        return L.edit_item(text, action, today=date(2026, 1, 15), **kw)

    def test_its_refusals(self):
        self.refused("the text is not an item file", self.edit, "no item here\n", "done")
        self.refused("a snooze needs its date", self.edit, ACT, "snooze")
        self.refused("the answer is empty", self.edit, DECIDE, "decide", answer="  ")
        self.refused("who answered, 'pat lee', is not a person's name", self.edit, DECIDE, "decide", answer="Go",
                     by="pat lee")
        self.refused("a delegate, 'the director', is not a person's name", self.edit, DECIDE, "decide",
                     answer="Go", by="pat", delegate="the director")
        self.refused("a delegated answer names the person it is for (by)", self.edit, DECIDE, "decide",
                     answer="Go", delegate="director")
        self.refused("rule 1: the item has no Scope", self.edit, DECIDE, "decide", answer="Go", by="pat",
                     delegate="director")
        scoped_act = ACT + "**Scope:** merge-line\n"  # a hand-written Scope: the writers put none on an act
        item = L.parse_item(scoped_act)
        assert item
        self.assertEqual(item.scope, "merge-line")
        self.refused("rule 6: the item is not a decide", self.edit, scoped_act, "decide", answer="Done", by="pat",
                     delegate="director")  # TD-279: a grant covers questions only
        self.refused("unknown action close", self.edit, ACT, "close")


ENTRY = ("## TD-501: Build the parser\n\n**Priority:** Medium\n**Added:** 2026-01-02\n**Status:** Open\n"
         "**Blocked by:** {gate}\n\n**Why:** a reason.\n")


class Gates(Case):
    def test_lift_gate(self):
        on = {"today": "2026-01-15"}
        self.refused("lift_gate takes one entry's text", L.lift_gate, "no entry\n", "decision (pat)", "pat",
                     answer="Go", **on)
        self.refused("who lifts, 'pat lee', is not a person's name", L.lift_gate,
                     ENTRY.format(gate="decision (pat)"), "decision (pat)", "pat lee", answer="Go", **on)
        self.refused("who lifts, 'host a', is a token", L.lift_gate, ENTRY.format(gate="until 2026-01-12"),
                     "until 2026-01-12", "host a", **on)
        self.refused("the host, 'host a', is a token", L.lift_gate, ENTRY.format(gate="event (deploy)"),
                     "event (deploy)", "host a", evidence="acme/widgets#4", **on)
        self.refused("the entry has no readable **Event (deploy):** section", L.lift_gate,
                     ENTRY.format(gate="event (deploy)"), "event (deploy)", "host-a", evidence="acme/widgets#4", **on)

    def test_reassign_gate(self):
        self.refused("'pat lee' is not a person's name", L.reassign_gate, ENTRY.format(gate="decision (pat)"),
                     "pat lee", "sam", by="pat", why="away", today="2026-01-15")

    def test_a_delegate_and_a_scope_are_one_name_each(self):
        for delegate, scope, words in (("the director", "design", "a delegate, 'the director', is not a person's name"),
                                       ("director", "the design", "a scope, 'the design', is one name")):
            with self.subTest(words=words):
                self.refused(words, L.lift_gate, ENTRY.format(gate="decision (pat)"), "decision (pat)", "pat",
                             answer="Go", delegate=delegate, scope=scope, today="2026-01-15")

    def test_ask_gate(self):
        self.refused("ask_gate takes one entry's text", L.ask_gate, None, "pat", "Go on it?", "It is built.",
                     ["Go", "No"], ["Go"], "n1", "2026-01-15")

    def test_decide_lift(self):
        self.refused("who answered, 'pat lee', is not a person's name", L.decide_lift, DECIDE,
                     {"TD-5": ENTRY.format(gate="decision (pat)").replace("TD-501", "TD-5")}, "Go", "pat lee",
                     "2026-01-15", ["pat"], None)

    def test_decide_lift_keeps_an_unlisted_answerer_off_a_waiting_line(self):
        """A waiting-only answer never reaches lift_gate(), so only decide_lift()'s own refusal keeps `lee` out."""
        for gate, answered_by in (("decision (pat)", "any"), ("event (deploy)", None)):
            with self.subTest(gate=gate):
                q = item("decide", "Go on the split?", context=f"TD-5 {gate}", answers=["Go", "Not yet"], default=0,
                         detail=DETAIL)
                entries = {"TD-5": ENTRY.format(gate=gate).replace("TD-501", "TD-5")}
                self.refused("lee is not on the board's People: (pat)", L.decide_lift, q, entries, "Not yet", "lee",
                             "2026-01-15", ["pat"], answered_by)


class EntryText(Case):
    FILED = {"today": TODAY, "who": "pat", "session": "w-1", "words": "found it"}

    def test_its_refusals(self):
        new = L.entry_text
        self.refused("'Kind: x': 'y' would not read back as one field", new, "TD-1", "T", {"Kind: x": "y"}, {"Why": "w"})
        self.refused("the section 'Why' is empty", new, "TD-1", "T", {"Priority": "Low"}, {"Why": " \n "})
        self.refused("a filed entry's Log is written from filed", new, "TD-1", "T", {"Priority": "Low"},
                     [("Why", "w"), ("Log", "- x")], filed=self.FILED)
        self.refused("filed: while names an entry", new, "TD-1", "T", {"Priority": "Low"}, {"Why": "w"},
                     filed={**self.FILED, "while": "PR #4"})
        self.refused("the Kind field is one line", new, "TD-1", "T", {"Kind": "a\rb"}, {"Why": "w"})
        self.refused("'a:** b': 'v' would not read back as one field", new, "TD-1", "T", {"a:** b": "v"}, {"Why": "w"})


class EditEntry(Case):
    TEXT = ENTRY.format(gate="TD-9")

    def edit(self, action, text=TEXT, **kw):
        return L.edit_entry(text, action, **kw)

    def test_set_and_edit(self):
        self.refused("set needs the fields to set", self.edit, "set")
        self.refused("'Kind: x': 'y' would not read back as one field", self.edit, "set", fields={"Kind: x": "y"})
        self.refused("edit needs the section's name", self.edit, "edit", section=":", words="x")
        self.refused("the section 'Fix' needs its words", self.edit, "edit", section="Fix", words=" \n ")
        self.refused("'a:** b': 'v' would not read back as one field", self.edit, "set", fields={"a:** b": "v"})
        self.refused("a title is one line", self.edit, "set", title="a\rb", today=TODAY)

    def test_set_removes_a_field_given_none_or_spaces(self):
        for value in (None, "  "):
            with self.subTest(value=value):
                self.assertNotIn("**Priority:**", self.edit("set", fields={"Priority": value}))

    def test_set_of_the_ask_already_there_needs_no_decision(self):
        text = self.TEXT.replace("**Why:**", "**Ask:** Go?\n\n**Why:**")
        header = text.replace("**Status:** Open\n", "**Status:** Open\n**Ask:** Go?\n")
        self.assertIn("**Ask:** Go?", self.edit("set", header, fields={"Ask": "Go?"}))

    def test_archive(self):
        on = {"why": "done", "today": TODAY}
        for successor in ("the other one", "TD-501", "TD-0501"):  # no id, and the entry itself
            with self.subTest(successor=successor):
                self.refused(f"superseded by another entry's TD-n or <repo>#TD-n, not {successor!r}", self.edit,
                             "archive", superseded_by=successor, **on)
        self.refused("the body has 2 sections named Fix", self.edit, "archive",
                     self.TEXT + "\n**Fix:** one way.\n\n**Fix:** another.\n", **on)
        for pr in (True, 0, -1, "4"):
            with self.subTest(pr=pr):
                self.refused(f"a PR is the forge's number, not {pr!r}", self.edit, "archive", pr=pr, **on)
        others = {"pointer": "the parser", "as_is": True}
        for name, value in {**others, "superseded_by": "TD-7"}.items():
            with self.subTest(dropped_with=name):
                self.refused("a dropped entry keeps its Why and Fix", self.edit, "archive", dropped=True,
                             **{name: value}, **on)
        for name, value in others.items():
            with self.subTest(superseded_with=name):
                self.refused("a superseded entry keeps its Why and Fix", self.edit, "archive", superseded_by="TD-7",
                             **{name: value}, **on)

    def test_a_pointer_beside_a_pr_may_hold_a_number(self):
        out = self.edit("archive", why="done", today=TODAY, pr=4, pointer="after #3")
        self.assertIn(f"**Resolved:** {TODAY} (PR #4) — after #3", out)

    def test_archive_plan(self):
        self.refused("superseded by another entry's TD-n or <repo>#TD-n, not 'the other one'", L.archive_plan,
                     self.TEXT, "", "TD-501", superseded_by="the other one")

    def test_rename_ref(self):
        for old, new, bad in (("nine", "TD-8", "nine"), ("TD-9", "eight", "eight")):
            with self.subTest(bad=bad):
                self.refused(f"rename_ref names entry ids (TD-n or <repo>#TD-n), not {bad!r}", self.edit,
                             "rename_ref", old=old, new=new)

    def rename(self, text, **kw):
        return self.edit("rename_ref", text, old="TD-9", new="TD-10", **kw)

    def test_a_rename_leaves_a_log_line_it_has_nothing_to_rewrite_in(self):
        lines = ('- 2026-01-02: filed by pat, session w-1: "after TD-9"', "TD-9 is no Log line",
                 "- 2026-01-02: check filed: until 2026-01-05 — by host-a; TD-8")
        out = self.rename(self.TEXT + "\n**Log:**\n" + "\n".join(lines) + "\n")
        self.assertIn("**Blocked by:** TD-10", out)
        self.assertTrue(out.endswith("\n".join(lines) + "\n"), out)

    def test_a_rename_of_the_same_entry_rewrites_no_section_but_covers(self):
        body = "Intro on TD-9.\n\n**Why:** TD-9\n\n\n**Covers:** TD-7\n"
        out = self.rename(self.TEXT.replace("**Why:** a reason.\n", body), same_entry=True)
        self.assertTrue(out.endswith(body), out)  # byte for byte: nothing in the body changed


class SuccessorLoop(Case):
    @staticmethod
    def ledger(**blockers):
        return "# L\n\n" + "\n".join(
            f"## {tid.replace('_', '-')}: T\n\n**Priority:** Low\n**Status:** Open\n**Blocked by:** {by}\n\n"
            "**Why:** w\n" for tid, by in blockers.items())

    def successor(self, ledger):
        return L.archive_plan(ledger, "", "TD-1", superseded_by="TD-3")["successor"]

    def test_a_loop_behind_the_successor_ends_the_walk(self):
        def hung(*_):
            raise AssertionError("the walk of the successor's blockers did not end")

        before = signal.signal(signal.SIGALRM, hung)
        self.addCleanup(signal.signal, signal.SIGALRM, before)
        self.addCleanup(signal.alarm, 0)
        signal.alarm(10)
        self.assertEqual(self.successor(self.ledger(TD_1="—", TD_2="TD-1", TD_3="TD-4", TD_4="TD-3")), "TD-3")

    def test_an_unlisted_id_names_nothing_to_the_walk(self):
        # XY is no prefix of this ledger, so XY-2 is not TD-2, which waits on TD-1: at the successor and past it
        for blockers in ({"TD_3": "XY-2"}, {"TD_3": "TD-4", "TD_4": "XY-2"}):
            with self.subTest(blockers=blockers):
                self.assertEqual(self.successor(self.ledger(TD_1="—", TD_2="TD-1", **blockers)), "TD-3")


class Subjects(Case):
    def test_a_board_writes_subject(self):
        for action in ("snooze", "due"):
            self.refused(f"a {action} needs its date", L.subject, "tool", action, "Rotate the key", id=ID)
        self.refused("the item's words are empty", L.subject, "tool", "done", " ** ", id=ID)

    def test_a_lifts_subject(self):
        self.refused("a lift's subject names a decision (<person>) gate, not 'until 2026-01-12'", L.lift_subject,
                     "TD-5", "until 2026-01-12", "tool")
        self.refused("the tool, 'my tool', is a token", L.lift_subject, "TD-5", "decision (pat)", "my tool")


class Verdicts(Case):
    REPO = "acme/widgets"
    TREE = {"docs/ledger/README.md": "# Ledger\n\nLedgerboard: 2\n",
            "docs/ledger/TD-501.md": ENTRY.format(gate="until 2026-01-12")}

    def test_lift_form(self):
        self.refused("a lift's form is read for a decision (<person>) gate, not 'until 2026-01-12'", L.lift_form,
                     self.TREE, "TD-501", "until 2026-01-12", self.REPO)
        self.refused("an entry is a bare TD-n, not 'acme/other#TD-501'", L.lift_form, self.TREE, "acme/other#TD-501",
                     "decision (pat)", self.REPO)
        self.refused("the ledger holds no open TD-502", L.lift_form, self.TREE, "TD-502", "decision (pat)", self.REPO)

    def test_ask_pr_verdicts_dates_and_commits(self):
        def verdict(commits, created, merged):
            return L.ask_pr_verdict(self.TREE, self.TREE, [], "tool: ask pat on TD-501 (session n/a)", commits,
                                    created, merged, self.REPO)
        self.refused("merged_at 2026-01-14 is before created_at 2026-01-15", verdict, 1, "2026-01-15", "2026-01-14")
        for commits in (-1, "1", True):
            with self.subTest(commits=commits):
                self.refused(f"commits is the PR's commit count, not {commits!r}", verdict, commits, "2026-01-15", None)

    def test_covers(self):
        self.refused("covers() reads one entry's text", L.covers, "no entry\n", "decision (pat)", [], self.REPO)
        self.refused("a sweep board is (origin_url, basename, board)", L.covers, ENTRY.format(gate="decision (pat)"),
                     "decision (pat)", [(None, "widgets", "a board's text", "its archive's")], self.REPO)


class Respace(Case):
    RANK = "TD-001: 2|0|000000zzzzzzzzzz1\nTD-002: 2|0|000000zzzzzzzzzz2\n"

    def test_keys_that_would_not_keep_the_files_order_are_refused(self):
        self.assertEqual(L.respace(self.RANK, "")[1], ["TD-001", "TD-002"])  # as it stands, both are shortened
        real = L._spread
        with mock.patch.object(L, "_spread", lambda *a: real(*a)[::-1]):
            self.refused("the respaced keys would not keep the file's order", L.respace, self.RANK, "")

    def test_a_fixed_key_is_a_key(self):
        self.refused("not a key: '|x'", L.respace, self.RANK, "", fixed=["|x"])

    def test_fixed_keys_given_one_at_a_time_are_held(self):
        key = "2|0|000000zzzzzzzzzz1"  # TD-001's
        listed = L.respace(self.RANK, "", fixed=[key])
        self.assertEqual(listed[1], ["TD-002"])  # TD-001's line is on a fixed key, so it stays
        self.assertEqual(L.respace(self.RANK, "", fixed=(k for k in [key])), listed)


README = "# Board\n\nLedgerboard: 3\nPeople: pat\n"
ID = "2026-01-10-a1000001"


def run_board(*argv: str) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = B.main(list(argv))
    return code, out.getvalue()


class BoardWriter(Case):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.board = self.make("board", README, {ID: ACT})

    def make(self, name: str, readme: str, items: dict[str, str]) -> str:
        d = os.path.join(self.tmp.name, name)
        os.makedirs(d)
        Path(d, "README.md").write_text(readme, encoding="utf-8")
        for i, text in items.items():
            Path(d, f"{i}.md").write_text(text, encoding="utf-8")
        return d

    def test_plan_add(self):
        add = B.plan_add
        decided = {"decided": "Go", "by": "pat", "today": TODAY}
        self.refused("--parts is a decide's snapshot", add, self.board, "Go?", parts=["TD-2"], **decided)
        self.refused(B.DOER_DECIDED, add, self.board, "Go?", doer="acme/widgets", **decided)
        self.refused(B.SCOPE_DECIDED, add, self.board, "Go?", scope="design", **decided)
        self.refused("a decided item takes its title, context, answers", add, self.board, "Go?", due=DUE, **decided)
        self.refused("an answered item needs both --said", add, self.board, "Go?", due=DUE, by="pat", today=TODAY)
        self.refused("--id 'nope' is no item id", add, self.board, "Go?", due=DUE, kind="act", id="nope",
                     today=TODAY)

    def test_the_command_line_refuses_a_decided_items_fields_before_it_reads_the_others(self):
        """SPEC's refusal order: plan_add() makes the same two refusals, but only after --parts and --detail are
        read, so each bad value alongside shows that build()'s own come first."""
        decided = ("add", "--board", self.board, "--text", "Go?", "--decided", "Go", "--by", "pat", "--json")
        for flag, value, words in (("--doer", "acme/widgets", B.DOER_DECIDED), ("--scope", "design", B.SCOPE_DECIDED)):
            with self.subTest(flag=flag):
                code, out = run_board(*decided, flag, value, "--detail", "{")
                self.assertEqual(code, 1)
                self.assertEqual(json.loads(out)["refused"], words)

    def test_plan_edit(self):
        edit = B.plan_edit
        self.refused("an edit is one of", edit, self.board, "close", ID, today="2026-01-15")
        self.refused("a snooze needs --to", edit, self.board, "snooze", ID, today="2026-01-15")
        self.refused("a reply needs --by", edit, self.board, "reply", ID, text="ok", today="2026-01-15")
        self.refused("--ledger and --board-only are a decide's", edit, self.board, "done", ID, ledger="ledger",
                     today="2026-01-15")

    def test_who_answered_on_a_board_with_no_people(self):
        board = self.make("nobody", "# Board\n\nLedgerboard: 3\n", {ID: DECIDE})
        self.refused("--by 'pat lee' is not a person's name", B.plan_edit, board, "decide", ID, answer="Go",
                     by="pat lee", today="2026-01-15")

    def test_ledger_on_a_decide_naming_no_gate(self):
        plain = item("decide", "Go on the report?", context="PR #12", answers=["Go", "No"], detail=DETAIL)
        board = self.make("plain", README, {ID: plain})
        self.refused("--ledger and --board-only are for a decide item whose Context names one entry and one gate",
                     B.plan_edit, board, "decide", ID, answer="Go", ledger="ledger", today="2026-01-15")

    def test_plan_rank(self):
        rank = os.path.join(self.tmp.name, "rank.yml")
        self.refused("a respace sets no lines of its own", B.plan_rank, rank, "respace", {"TD-1": "5"})
        self.refused("a rank write is one of", B.plan_rank, rank, "sort", {"TD-1": "5"})
        self.refused("a rank write sets or drops at least one id", B.plan_rank, rank, "rank", {})

    def test_the_command_lines_own_refusals(self):
        rank = os.path.join(self.tmp.name, "rank.yml")
        for argv, words in (
                (["add", "--board", self.board, "--text", "x", "--detail", "{"], "--detail is a JSON object: "),
                (["add", "--board", self.board, "--text", "x", "--detail", "[]"], "--detail is a JSON object"),
                (["rank", "--rank", rank, "--action", "respace"], "a respace needs --ledger"),
                (["rank", "--rank", rank, "--action", "rank", "--set", "TD-1=5", "--repo", "acme"],
                 "--ledger, --fixed and --repo are a respace's"),
                (["rank", "--rank", rank, "--action", "rank", "--set", "TD-1"], "--set is TD-n=KEY, not 'TD-1'")):
            with self.subTest(argv=argv):
                code, out = run_board(*argv, "--json")
                self.assertEqual(code, 1)
                self.assertIn(words, out)

    def test_a_file_of_a_newer_major_is_refused_unread(self):
        rank = Path(self.tmp.name, "rank.yml")
        rank.write_text("Ledgerboard: 9\nTD-001: 5\n", encoding="utf-8")
        self.refused("declares Ledgerboard: 9, newer than", B.plan_rank, str(rank), "rank", {"TD-1": "5"})


class PersonVerdict(Case):
    """``person_pr_verdict()``'s refusals (TD-457): each breaks one thing of a passing case of
    ``fixtures/person_verdict``."""
    CASES = {c["name"]: c for c in json.loads(
        (ROOT / "fixtures" / "person_verdict" / "cases.json").read_text(encoding="utf-8"))["cases"]}
    OPEN, DONE = "docs/ledger/TD-001.md", "docs/ledger/archive/TD-001.md"

    def trees(self, name: str) -> tuple[dict, dict, str]:
        """(base, head, subject) of a case, checked to pass as it stands."""
        c = self.CASES[name]
        base = c["base"]
        head = {p: t for p, t in {**base, **c["head"]}.items() if t is not None}
        self.assertTrue(self.verdict(base, head, c["subject"])["carve_out"], name)
        return base, head, c["subject"]

    def verdict(self, base: dict, head: dict, subject: str) -> dict:
        return W.person_pr_verdict(base, head, subject, "2026-01-15")

    def sent(self, name: str, path: str, old: str, new: str, kind: str, why: str):
        """The case with ``old`` in its head's ``path`` written ``new`` takes review for exactly that."""
        base, head, subject = self.trees(name)
        self.assertEqual(head[path].count(old), 1, old)
        got = self.verdict(base, {**head, path: head[path].replace(old, new)}, subject)
        self.assertEqual((got["carve_out"], got["review"]), (False, [(kind, why)]))

    def test_a_merge_before_the_pull_request_opened_is_refused(self):
        base, head, subject = self.trees("an answer that lifts")
        self.refused("merged_at 2026-01-14 is before created_at 2026-01-15", W.person_pr_verdict, base, head,
                     subject, "2026-01-15", "2026-01-14")

    def test_new_log_lines_of_two_dates_or_of_no_day(self):
        line = '- 2026-01-15: gate lifted: decision (pat) — by pat; answer "Go"\n'
        self.sent("an answer that lifts", self.OPEN, line, line + "- 2026-01-14: seen\n", "person-date",
                  "the new Log lines carry more than one date: 2026-01-14, 2026-01-15")
        self.sent("an answer that lifts", self.OPEN, line, line.replace("2026-01-15", "2026-01-32"), "person-date",
                  "the Log date 2026-01-32 is outside 2026-01-14 .. 2026-01-16")

    def test_a_head_file_that_holds_no_entry_where_one_is_named(self):
        base, head, subject = self.trees("a number given")
        got = self.verdict(base, {**head, "docs/ledger/TD-002.md": "no entry\n"}, subject)
        self.assertEqual((got["carve_out"], got["review"]), (False, [
            ("person-unread", "a file the write names cannot be read: IndexError('list index out of range')")]))

    def test_an_answer_whose_log_gains_no_answer(self):
        line = 'gate lifted: decision (pat) — by pat; answer "Go"'
        self.sent("an answer that lifts", self.OPEN, line, "gate added: decision (pat)", "person-log",
                  "TD-001's Log gains no answered or kept-waiting or gate-lifted line")
        over = "gate lifted: decision (pat) — by pat; override: no need"
        self.sent("an answer that lifts", self.OPEN, line, over, "person-log",
                  f"TD-001's Log line is no answer: {over}")

    def test_a_question_or_a_step_whose_log_gains_no_gate_of_its_kind(self):
        for name, kind, other in (("a question", "decision", "step"), ("a step", "step", "decision")):
            with self.subTest(name=name):
                line = f"gate added: {kind} (pat)"
                self.sent(name, self.OPEN, line, f"gate added: {other} (pat)", "person-log",
                          f"TD-001's Log gains {other} (pat), no {kind} gate")
                self.sent(name, self.OPEN, line, "reopened — once more", "person-log",
                          "TD-001's Log gains no gate-added or asked-again line")

    def test_an_archive_whose_head_entry_is_not_archived(self):
        base, head, subject = self.trees("the archive for an answer that stands, Dropped")
        head = dict(head)
        head[self.OPEN] = head.pop(self.DONE)
        got = self.verdict(base, head, subject)
        self.assertEqual(got["review"], [("person-log", "TD-001 is not archived at the head")])

    def test_an_archive_that_is_neither_resolved_nor_dropped(self):
        why = "TD-001 is not archived Resolved or Dropped"
        self.sent("the archive for an answer that stands, Dropped", self.DONE, "archived: Dropped",
                  "archived: Superseded", "person-log", why)
        self.sent("the archive for an answer that lifted", self.DONE, "**Resolved:** 2026-01-15\n\n", "",
                  "person-log", why)
        self.sent("the archive for an answer that lifted", self.DONE, "archived: Resolved", "archived: Superseded",
                  "person-log", why)

    def test_a_number_given_to_a_file_the_base_does_not_hold(self):
        base, head, subject = self.trees("a number given")
        got = self.verdict(base, head, subject.replace("0123abcd", "0123abce"))
        self.assertEqual(got["review"], [("person-files", "the base holds no unnumbered/2026-01-14-0123abce.md")])


E1 = ("## TD-001: The parser drops a trailing comment\n\n**Priority:** Medium\n**Added:** 2026-01-02\n"
      "**Status:** Open\n{blocked}\n**Why:** a comment at the end of a file is lost.\n")


class LedgerWriter(Case):
    def led(self, blocked: str = "") -> W.Ledger:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = os.path.join(tmp.name, "ledger")
        os.makedirs(d)
        Path(d, "README.md").write_text("# Ledger\n\nLedgerboard: 2\n", encoding="utf-8")
        Path(d, "TD-001.md").write_text(E1.format(blocked=f"**Blocked by:** {blocked}\n" if blocked else ""), encoding="utf-8")
        return W.Ledger.open(d)

    def test_plan_new(self):
        why = [("Why", "a reason.")]
        self.refused("a field is given twice: location", W.plan_new, self.led(), "TD-2", "T",
                     [("Location", "a"), ("Location", "b")], why, today=TODAY)
        self.refused("the take's nonce is given twice", W.plan_new, self.led(), "TD-2", "T",
                     [("Id take", "ab")], why, take="cd", today=TODAY)
        self.refused("a field is given twice: priority", W.plan_new, self.led(), "TD-2", "T",
                     [("Priority", "Low"), ("Priority", "High")], why, today=TODAY)
        self.refused("an entry needs its Why", W.plan_new, self.led(), "TD-2", "T", [("Priority", "Low")],
                     [("Fix", "x")], today=TODAY)

    def test_plan_edit(self):
        self.refused("an entry edit is set, note or edit, not 'archive'", W.plan_edit, self.led(), "archive",
                     "TD-001")
        self.refused("note takes no gate route", W.plan_edit, self.led(), "note", "TD-001", words="x", by="pat")
        self.refused("note takes no title or remove", W.plan_edit, self.led(), "note", "TD-001", words="x",
                     title="T")
        self.refused("--context is empty", W.plan_edit, self.led(), "set", "TD-001",
                     fields={"Blocked by": "decision (pat)"}, ask="Go on it?", context="  ", today=TODAY)

    def test_open_takes_no_archive_for_a_directory(self):
        path = self.led().path
        self.refused("--archive is a v1 ledger's", W.Ledger.open, path, path + "/archive.md")

    def test_plan_relink(self):
        self.refused("relink takes the files to rewrite", W.plan_relink, self.led(), {})

    def test_a_field_flag_is_a_name_and_a_value(self):
        for given in ("Owner", " =pat"):  # no `=`, and no name before it
            with self.subTest(given=given):
                out = io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                    code = W.main(["set", "TD-001", "--ledger", self.led().path, "--field", given, "--json"])
                self.assertEqual(code, 2)
                self.assertIn(f"--field takes NAME=VALUE, not {given!r}", out.getvalue())

    def test_the_set_routes_refusals(self):
        gated = self.led("decision (pat)")
        self.refused("--by: this Blocked by drops no decision", W.plan_edit, gated, "set", "TD-001",
                     fields={"Blocked by": "decision (pat)"}, by="pat", today=TODAY)
        self.refused("a reassign replaces one decision by one other", W.plan_edit, self.led("decision (pat), "
                     "decision (sam)"), "set", "TD-001", fields={"Blocked by": "decision (kim)"}, by="pat",
                     why="away", today=TODAY)
        self.refused("--why is a reassign's", W.plan_edit, gated, "set", "TD-001", fields={"Blocked by": ""},
                     by="pat", why="away", today=TODAY)


if __name__ == "__main__":
    unittest.main()
