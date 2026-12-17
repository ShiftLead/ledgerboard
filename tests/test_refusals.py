"""The writers' refusals of bad input that no fixture or other test holds (TD-198): each case calls one writer
function, or a command line, with the input one refusal names and checks that refusal's words, so deleting the
refusal fails a test. decided_file()'s
two read-back guards are reached by making the reader disagree: no input is known to reach either (a fuzz of the
two writers found one for item_file()'s guard alone), and SPEC states the rule they hold. respace()'s is reached
the same way (TD-222): the other read-back guards are held by fixtures."""

import contextlib
import io
import json
import os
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


class Respace(Case):
    RANK = "TD-001: 2|0|000000zzzzzzzzzz1\nTD-002: 2|0|000000zzzzzzzzzz2\n"

    def test_keys_that_would_not_keep_the_files_order_are_refused(self):
        self.assertEqual(L.respace(self.RANK, "")[1], ["TD-001", "TD-002"])  # as it stands, both are shortened
        real = L._spread
        with mock.patch.object(L, "_spread", lambda lo, hi, n: real(lo, hi, n)[::-1]):
            self.refused("the respaced keys would not keep the file's order", L.respace, self.RANK, "")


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
                 "--ledger, --fixed and --repo are a respace's")):
            with self.subTest(argv=argv):
                code, out = run_board(*argv, "--json")
                self.assertEqual(code, 1)
                self.assertIn(words, out)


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
