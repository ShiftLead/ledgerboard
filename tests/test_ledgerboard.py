"""Unit tests for the ledgerboard package: the properties the fixtures do not show on their own."""

import ast
import hashlib
import importlib
import importlib.util
import inspect
import itertools
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import ledgerboard as L  # noqa: E402
from tests.spec_text import spec_text  # noqa: E402 the path is set above

TODAY = date(2026, 1, 15)  # the UTC date pickable() and check() take (v2.4)


def v2board(text: str, archive: str = "") -> "L.Board":
    """A v2 board's text (and its archive's) read as the ``Board`` its readers take (v3.0 removed the text forms)."""
    files = {"board.md": text, "board_archive.md": archive}
    return L.load_board("board.md", lambda p: None, files.get)


def _doc(obj: object) -> str:
    """``obj``'s docstring. One that is missing fails, so that no ``assertNotIn`` passes on nothing."""
    assert obj.__doc__ is not None
    return obj.__doc__


def _docstring(tree: ast.Module) -> str:
    """The docstring of a parsed module, which it must have."""
    doc = ast.get_docstring(tree)
    assert doc is not None
    return doc


def _item(text: str, path: str = "") -> "L.BoardItem":
    """``text`` read as an item file, which it must be."""
    item = L.parse_item(text, path)
    assert item is not None
    return item


def _found(match: "re.Match[str] | None") -> "re.Match[str]":
    """The match of a pattern, which must have found one."""
    assert match is not None
    return match


def _log_line(line: str) -> dict:
    """``line`` read as a Log line, which it must be."""
    got = L.log_line(line)
    assert got is not None
    return got


LEDGER = """# Ledger

## TD-001: One

**Priority:** High
**Blocked by:** far#TD-009

## TD-002: Two

**Priority:** Low
"""


class Purity(unittest.TestCase):
    def test_stdlib_only_and_no_shebang(self):
        first = (ROOT / "ledgerboard" / "__init__.py").read_text(encoding="utf-8").splitlines()[:3]
        self.assertTrue(first[0].startswith("# ledgerboard "))
        self.assertIn("SYNCED FILE — canonical copy: ShiftLead/ledgerboard ledgerboard/__init__.py", first[1])
        self.assertFalse(first[0].startswith("#!"))
        self.assertNotIn("SYNCED FILE", _doc(L))


class Resolver(unittest.TestCase):
    def test_no_resolver_keeps_the_block(self):
        r = L.pickable(LEDGER, "", today=TODAY)
        self.assertEqual([e["id"] for e in r["blocked"]], ["TD-001"])
        self.assertIn("no resolver", r["entries"][0]["cross_repo"][0]["why"])

    def test_a_tuple_resolver(self):
        r = L.pickable(LEDGER, "", lambda item: ("archived", ""), today=TODAY)
        self.assertEqual([e["id"] for e in r["pickable"]], ["TD-001", "TD-002"])

    def test_a_mapping_resolver_keeps_its_extra_keys(self):
        r = L.pickable(LEDGER, "", lambda item: {"state": "open", "why": "", "root": "/x", "source": "origin/main"}, today=TODAY)
        x = r["entries"][0]["cross_repo"][0]
        self.assertEqual((x["item"], x["state"], x["root"], x["source"]), ("far#TD-009", "open", "/x", "origin/main"))

    def test_an_unknown_state_is_unresolved(self):
        r = L.pickable(LEDGER, "", lambda item: ("maybe", ""), today=TODAY)
        self.assertEqual(r["entries"][0]["cross_repo"][0]["state"], "unresolved")
        self.assertFalse(r["entries"][0]["pickable"])


class PickableDocNamesEveryHold(unittest.TestCase):  # TD-290: the docstring names every reason an entry is held
    def test_each_item_the_docstring_names_keeps_the_block(self):
        for item in ("hold", "soon", "decision (pat) pick one", "TD-099", "far#TD-009"):
            with self.subTest(item=item):
                ledger = f"# Ledger\n\n## TD-001: One\n\n**Priority:** High\n**Blocked by:** {item}\n"
                r = L.pickable(ledger, "", today=TODAY)
                self.assertEqual([e["id"] for e in r["blocked"]], ["TD-001"])

    def test_the_docstring_names_them(self):
        doc = " ".join(_doc(L.pickable).split())
        self.assertIn("An item that cannot be read, a retired item (``hold``, a role in ``decision (…)``), an entry "
                      "in neither the ledger nor the archive, or another repo's entry the reader cannot resolve keeps "
                      "the block.", doc)

    def test_a_step_gate_holds_in_a_ledger_at_4(self):
        ledger = ("# Ledger\n\nLedgerboard: 4\n\nPeople: pat\n\n"
                  "## TD-001: One\n\n**Priority:** High\n**Blocked by:** step (pat)\n")
        r = L.pickable(ledger, "", today=TODAY)
        self.assertEqual([(e["id"], e["blocked_by"]) for e in r["blocked"]], [("TD-001", ["step (pat)"])])

    def test_the_spec_and_the_docstring_name_the_step_gate(self):
        rule = "no ``until`` after ``today`` (v2.4) and, in a ledger at 4, no ``step`` (v4.0)"
        self.assertIn(rule, " ".join(_doc(L.pickable).split()))
        spec = " ".join(spec_text().split())
        self.assertIn("no `until` after today and, in a ledger at 4, no `step` (*A moved ledger*)", spec)


class QueueSubjectDocNamesEveryAction(unittest.TestCase):  # TD-296: the docstring names each queue action
    def test_each_action_is_named(self):
        doc = " ".join(_doc(L.queue_subject).split())
        self.assertIn("rank|join|prune|respace", doc)
        for action in L.QUEUE_ACTIONS:
            self.assertIn(f"a {action} ", doc)

    def test_a_respace_subject(self):
        self.assertEqual(L.queue_subject("t", "respace", ["TD-2", "TD-1"]), "queue: respace TD-1, TD-2 (t)")


class BoardProblemsDocListsEveryKind(unittest.TestCase):  # TD-294: the docstring names each step, in order
    def test_each_step_in_the_order_the_gate_gives_them(self):
        doc = " ".join(_doc(L.board_problems).split())
        steps = ["people_problems()", "answered_by_problems()", "delegates_problems(board, old)",
                 "not_answers_problems()", "with ``old`` None alone", "delegation_covers()",
                 "item_file_problem()"]
        at = [doc.find(s) for s in steps]
        self.assertNotIn(-1, at, dict(zip(steps, at, strict=True)))
        self.assertEqual(at, sorted(at))

    def test_the_gate_calls_them_in_that_order(self):
        import inspect
        src = inspect.getsource(L._board_gate)
        calls = ["people_problems(", "answered_by_problems(", "delegates_problems(", "not_answers_problems(",
                 "delegation_covers(", "item_file_problem("]
        at = [src.find(c) for c in calls]
        self.assertNotIn(-1, at)
        self.assertEqual(at, sorted(at))


class BoardItemCommentsDescribeBothForms(unittest.TestCase):  # TD-298: the field comments against both readers
    FILE = ("## Pick a colour\n\n**Kind:** decide\n**Added:** 2026-01-02\n**Session:** s1 on h1\n"
            "**Context:** TD-001\n**Answers:** Red | Blue\n\nFirst line.\n\n  - nested\n\n**Log:**\n"
            "- 2026-01-03: ann: why not green?\n")

    def test_an_item_file(self):
        it = _item(self.FILE, "2026-01-02-0123abcd.md")
        self.assertEqual(it.detail, ["First line.", "", "  - nested"])  # the body, blank ends dropped
        self.assertEqual((it.line, it.id, it.path, it.detail_source),
                         (0, "2026-01-02-0123abcd", "2026-01-02-0123abcd.md", []))
        self.assertEqual((it.words, it.replies, it.raw),
                         ("Pick a colour", [("ann", "2026-01-03", "why not green?")], self.FILE))

    def test_a_v2_item_has_the_item_file_fields_filled(self):
        line = "- [ ] 2026-01-02 (session s1 on h1) — Decide: pick a colour. Context: TD-001. Answers: Red | Blue"
        it, = L.parse_board(f"# Board\n\n{line}\n    First line.\n      - nested\n")
        self.assertEqual((it.line, it.detail), (3, ["First line.", "  - nested"]))
        self.assertEqual(it.detail_source, ["    First line.", "      - nested"])
        self.assertEqual((it.path, it.raw, it.added, it.session, it.host, it.context),
                         ("", line, date(2026, 1, 2), "s1", "h1", "TD-001"))
        self.assertEqual(it.id, f"2026-01-02-{L.key_id(L.item_key(line))}")
        self.assertIn(("Answers", "Red | Blue"), it.fields)
        self.assertTrue(it.words)
        undated, = L.parse_board("- [ ] Look: no date here\n")
        self.assertIsNone(undated.id)

    def test_the_comments_name_both_forms(self):
        import inspect
        src = " ".join(inspect.getsource(L.BoardItem).replace("#", " ").split())
        self.assertIn("An item file's is its body", src)
        self.assertIn("A v2 item's is the lines under it", src)
        self.assertIn("filled for either form", src)
        self.assertNotIn("head line", src)
        self.assertNotIn("until the reader fills them", src)


class FormatMajorDocMakesNoCallerClaim(unittest.TestCase):  # TD-292: the module does call format_major()
    def test_the_module_calls_it(self):
        import inspect
        src = inspect.getsource(L)
        self.assertGreater(src.count("format_major("), src.count("def format_major("))

    def test_the_docstring_says_nothing_calls_it_no_more(self):
        doc = " ".join(_doc(L.format_major).split())
        self.assertNotIn("Nothing here calls it", doc)
        self.assertIn("A reader calls ``version_problem`` before it trusts what it parsed.", doc)


class ClosesDocNamesWhatItTakes(unittest.TestCase):  # TD-293: closes() takes a BoardItem or an item file, no v2 line
    ITEM = ("## Go?\n\n**Kind:** decide\n**Added:** 2026-01-10\n**Context:** decision (pat)\n"
            "**Answers:** Go | Not yet\n")

    def test_it_takes_a_boarditem_or_an_item_file_and_refuses_a_v2_line(self):
        self.assertTrue(L.closes(self.ITEM, "Not yet", {}))
        self.assertTrue(L.closes(_item(self.ITEM), "Not yet", {}))
        with self.assertRaisesRegex(L.Refused, "not an item file"):
            L.closes("- [ ] Go? — **Context:** decision (pat)", "Not yet", {})

    def test_the_docstring_names_only_those(self):
        doc = " ".join(_doc(L.closes).split())
        self.assertNotIn("a line or a BoardItem", doc)
        self.assertIn("(a BoardItem or an item file's text)", doc)


class OddResolvers(unittest.TestCase):
    def test_odd_output_is_unresolved_never_an_error(self):
        for got in (None, ("open",), ("a", "b", "c"), {"state": "open"}, {"why": None}, {"state": "archived", "why": None}):
            x = L.pickable(LEDGER, "", lambda item, got=got: got, today=TODAY)["entries"][0]["cross_repo"][0]
            self.assertIn(x["state"], ("open", "archived", "unresolved"), got)
            self.assertIsInstance(x["why"], str, got)


class Check(unittest.TestCase):
    def test_a_standing_flag_is_information(self):
        bad = LEDGER.replace("**Priority:** Low", "**Priority:** Low\n**Type:** chore")
        recs = L.check(bad, "", old=bad, today=TODAY)
        self.assertTrue(all(r["level"] == "info" and r["standing"] for r in recs if r["kind"] == "type"))
        recs = L.check(bad, "", old=LEDGER, today=TODAY)
        self.assertTrue(any(r["level"] == "error" and r["kind"] == "type" for r in recs))


class RepaddedIdOfANumberSpelledTwice(unittest.TestCase):  # TD-333: the first old id of the number is its old self
    def test_the_first_spelling_is_the_old_self(self):
        def entry(tid, kind):
            return f"## {tid}: t\n\n**Priority:** Low\n**Type:** {kind}\n**Added:** 2026-01-01\n**Status:** Open\n\n"

        old = "# Ledger\n\n" + entry("TD-12", "chore") + entry("TD-0012", "debt")
        new = "# Ledger\n\n" + entry("TD-012", "chore")
        flags = [(r["id"], r["standing"]) for r in L.check(new, "", old=old, today=TODAY) if r["field"] == "type"]
        self.assertEqual(flags, [("TD-012", True)])  # unchanged from TD-12; against TD-0012 it would be an edit


class Edits(unittest.TestCase):
    ID = "2026-01-05-0a0b0c0d"

    def test_subjects_classify(self):
        for action in L.EDIT_ACTIONS:
            s = L.subject("tool", action, "X", id=self.ID, to="2026-01-20", answer="a")
            self.assertEqual(L.subject_kind(s), "edit", s)
        self.assertEqual(L.subject_kind(L.subject("tool", "append", "X", id=self.ID)), "append")
        with self.assertRaises(L.Refused):
            L.subject("tool", "erase", "x", id=self.ID)

    def test_a_subject_takes_an_id(self):  # v3.0 removed the form with no id
        with self.assertRaises(TypeError):
            L.subject("tool", "append", "X")  # type: ignore[call-arg]


RANKED = """# Ledger

## TD-001: First

**Priority:** High

## TD-002: Second

**Priority:** Low

## TD-003: Waits on the second

**Priority:** Medium
**Blocked by:** TD-002

## TD-004: Medium

**Priority:** Medium
"""


def _order(ledger, rank_text=None, **kw):
    return [e["id"] for e in L.pickable(ledger, "", rank_text=rank_text, **kw, today=TODAY)["entries"]]


class SummaryTable(unittest.TestCase):  # TD-548: a table of data in a directory ledger is no summary table
    BODIES = ("## TD-001: one\n\n**Status:** Open\n\n"
              "## TD-002: two\n\n**Priority:** Medium\n**Status:** Open\n\n")
    ROW = "| TD-001 | row | High |\n"

    def test_a_directory_ledger_takes_nothing_from_a_row(self):
        for major in (2, 4):
            with self.subTest(major=major):
                head = f"# Ledger\n\nLedgerboard: {major}\n\n"
                bare = L.pickable(head + self.BODIES, "", today=TODAY)
                tabled = L.pickable(head + self.BODIES + self.ROW, "", today=TODAY)
                self.assertEqual(tabled, bare)  # priority, pick order and flags
                self.assertEqual([e["id"] for e in tabled["pickable"]], ["TD-002", "TD-001"])
                self.assertEqual(L.rows(head + self.BODIES + self.ROW), [])

    def test_a_one_file_ledger_takes_the_rows_priority(self):
        led = self.BODIES + self.ROW
        self.assertEqual(_order(led), ["TD-001", "TD-002"])
        self.assertEqual(L.pickable(led, "", today=TODAY)["pickable"][0]["priority"], "High")
        self.assertEqual(L.rows(led), [{"id": "TD-001", "title": "row", "priority": "High"}])


class Rank(unittest.TestCase):
    def test_no_rank_file_is_priority_type_then_id(self):
        # TD-002 (Low) is TD-003's prerequisite: their card sits at TD-003's Medium key, ahead of TD-004
        self.assertEqual(_order(RANKED), ["TD-001", "TD-002", "TD-003", "TD-004"])

    def test_a_lined_card_keeps_its_place_through_a_priority_edit(self):
        rank_text = "TD-004: 0h\n"
        before = _order(RANKED, rank_text)
        self.assertEqual(before, ["TD-004", "TD-001", "TD-002", "TD-003"])
        edited = RANKED.replace("## TD-004: Medium\n\n**Priority:** Medium", "## TD-004: Medium\n\n**Priority:** Low")
        self.assertEqual(_order(edited, rank_text), before)
        # unlined, the same edit moves it
        self.assertEqual(_order(edited)[-1], "TD-004")

    def test_a_newcomer_takes_its_cards_key(self):
        led = RANKED + "\n## TD-005: New build\n\n**Priority:** High\n**Blocked by:** TD-004\n"
        r = L.pickable(led, "", rank_text="TD-004: 3z\n", today=TODAY)
        keys = {e["id"]: (e["key"], e["card_key"]) for e in r["entries"]}
        self.assertEqual(keys["TD-005"], ("1|0|000005", "3z"))
        self.assertEqual([e["id"] for e in r["entries"]][-2:], ["TD-004", "TD-005"])

    def test_the_repo_is_the_implicit_keys_last_component(self):
        r = L.pickable(RANKED, "", repo="far", today=TODAY)
        self.assertEqual(r["entries"][0]["key"], "1|0|000001|far")

    def test_rank_flags_reach_check(self):
        recs = L.check(RANKED, "", old=RANKED, rank_text="TD-1 0h\n", today=TODAY)
        self.assertEqual([(r["kind"], r["level"], r["standing"]) for r in recs if r["kind"] != "status"],
                         [("rank", "error", False)])
        # v2.7: RANKED is a v1 ledger whose entries have no Status, so each carries a status record, ℹ, never standing
        self.assertEqual({(r["level"], r["standing"]) for r in recs if r["kind"] == "status"}, {("info", False)})

    def test_set_rank_round_trips_and_keeps_other_lines(self):
        text = "# head\n# two\nTD-1: 0h\nTD-7: 1|0|000007\nTD-2: 3a\n"
        out = L.set_rank(text, {"TD-9": L.midpoint("0h", "1|0|000007"), "TD-2": None})
        self.assertEqual(out, "# head\n# two\nTD-1: 0h\nTD-9: 0r\nTD-7: 1|0|000007\n")
        self.assertEqual(L.rank(out), ({"TD-1": "0h", "TD-9": "0r", "TD-7": "1|0|000007"}, []))
        self.assertEqual(L.set_rank(out, {}), out)

    def test_midpoints_keep_room(self):
        lo, hi = "1|0|000001", "1|0|000002"
        for _ in range(200):
            m = L.midpoint(lo, hi)
            self.assertLess(L.key_order(lo), L.key_order(m))
            self.assertLess(L.key_order(m), L.key_order(hi))
            hi = m
        top = None
        for _ in range(50):
            m = L.midpoint(None, top)
            if top is not None:
                self.assertLess(L.key_order(m), L.key_order(top))
            top = m

    def test_a_midpoint_refuses_one_separator_more_and_not_two(self):  # TD-358: SPEC, The rank
        for a in ("a", "1", "a|"):
            with self.assertRaises(L.Refused):
                L.midpoint(a, a + "|")
            self.assertEqual(L.midpoint(a, a + "||"), a + "|")

    def test_a_midpoint_ends_in_zero_only_as_a_prefix_of_the_upper_key(self):  # TD-246
        self.assertEqual(L.midpoint("1", "10|"), "10")
        keys = ["".join(p) for n in (1, 2, 3) for p in itertools.product("01z|", repeat=n) if p[0] != "|"]
        for a, b in itertools.product([None, *keys], repeat=2):
            try:
                m = L.midpoint(a, b)
            except L.Refused:
                continue
            if m.endswith("0"):
                self.assertTrue(b is not None and b.startswith(m), (a, b, m))

    def test_one_number_written_two_ways_keeps_file_order_under_every_hash_seed(self):  # TD-335
        def entry(tid):
            return f"## {tid}: twin\n\n**Priority:** Low\n**Blocked by:** TD-009\n\n"
        code = ("import sys, ledgerboard as L; r = L.pickable(sys.stdin.read(), '', today='2026-01-15'); "
                "print(' '.join(e['id'] for e in r['entries']))")
        for first, second in (("TD-007", "TD-07"), ("TD-07", "TD-007")):
            led = "## TD-009: blocker\n\n**Priority:** High\n\n" + entry(first) + entry(second)
            got = {subprocess.run([sys.executable, "-c", code], input=led, capture_output=True, text=True, check=True,
                                  cwd=ROOT, env={"PYTHONHASHSEED": str(seed)}).stdout.strip() for seed in range(8)}
            self.assertEqual(got, {f"TD-009 {first} {second}"})

    def test_components_join_both_directions(self):
        led = RANKED + "\n## TD-005: Names the first\n\n**Priority:** Low\n**Blocked by:** TD-001, x#TD-9\n"
        comps = L.components(L.entries(led))
        self.assertEqual([c["ids"] for c in comps], [["TD-001", "TD-005"], ["TD-002", "TD-003"], ["TD-004"]])
        self.assertEqual(comps[0]["cross_repo"], ["x#TD-9"])

    def test_review_findings(self):  # ledgerboard#13's review: each a failing input before its fix
        with self.assertRaises(L.Refused):
            L.midpoint(None, "0")  # nothing sorts below 0; never the invalid "|i"
        self.assertEqual(L.midpoint("a", "a|0|"), "a|0")
        self.assertEqual(L.set_rank("# c\r\nTD-001: 1\r\n", {"TD-001": "2"}), "# c\r\nTD-001: 2\r\n")
        self.assertEqual(L.set_rank("# c\r\nTD-001: 1\r\n", {"TD-002": "2"}), "# c\r\nTD-001: 1\r\nTD-002: 2\r\n")
        with self.assertRaises(L.Refused):
            L.set_rank("", {"TD-002": "\u00e9"})
        led = "## TD-7: low\n\n**Priority:** Low\n\n## TD-008: high\n\n**Priority:** High\n**Blocked by:** TD-007\n"
        self.assertEqual(_order(led), ["TD-7", "TD-008"])
        self.assertEqual(L.pickable(led, "", rank_text="TD-0007: 0h\n", today=TODAY)["entries"][0]["key"], "0h")


def _stamped_runner(tmp: Path) -> Path:
    """A copy of fixtures/run.py alone in ``<tmp>/fixtures/``, its set stamped v1.0 (TD-040): the made-up
    modules below are v1.0, and --check-header checks the set's MANIFEST beside their headers."""
    run = tmp / "fixtures" / "run.py"
    run.parent.mkdir(parents=True)
    shutil.copy2(ROOT / "fixtures" / "run.py", run)
    subprocess.run([sys.executable, str(run), "--stamp", "1.0"], capture_output=True, check=True)
    return run


class Header(unittest.TestCase):
    def test_check_header(self):
        tmpdir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmpdir)
        run = [sys.executable, str(_stamped_runner(tmpdir)), "--check-header", "--module"]
        body = b"# SYNCED FILE\n\"\"\"doc\"\"\"\n"
        ok = f"# ledgerboard v1.0 sha256:{hashlib.sha256(body).hexdigest()}\n".encode() + body
        tmp = tmpdir / "_header_tmp.py"
        tmp.write_bytes(ok)
        self.assertEqual(subprocess.run([*run, str(tmp)], capture_output=True, check=False).returncode, 0)
        tmp.write_bytes(ok + b"# edited\n")
        self.assertEqual(subprocess.run([*run, str(tmp)], capture_output=True, check=False).returncode, 1)


def _stamped(body: bytes, version: str = "1.0") -> bytes:
    return f"# ledgerboard v{version} sha256:{hashlib.sha256(body).hexdigest()}\n".encode() + body


class Package(unittest.TestCase):
    """TD-015: the module is a package, ``ledgerboard/``, vendored whole. Its files import each other
    relatively, so the same bytes load as a top-level package and as a subpackage. A probe file stands in
    for the writers to come, importing the module the way they will."""

    PROBE = b"# probe\nfrom . import item_key\n\nKEY = item_key\n"

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def copy(self, into: Path) -> Path:
        pkg = into / "ledgerboard"
        shutil.copytree(ROOT / "ledgerboard", pkg, ignore=shutil.ignore_patterns("__pycache__"))
        (pkg / "probe.py").write_bytes(self.PROBE)
        return pkg

    def py(self, path: Path, code: str):
        return subprocess.run([sys.executable, "-I", "-c", f"import sys; sys.path.insert(0, {str(path)!r}); {code}"],
                              capture_output=True, text=True, encoding="utf-8", check=False)

    def test_no_module_file_beside_the_package(self):  # Python would prefer the package; a stale file confuses readers
        self.assertFalse((ROOT / "ledgerboard.py").exists())
        self.assertEqual(Path(L.__file__).resolve(), ROOT / "ledgerboard" / "__init__.py")

    def test_loads_as_a_top_level_package(self):
        self.copy(self.tmp)
        r = self.py(self.tmp, "import ledgerboard; from ledgerboard import probe; "
                              "assert probe.KEY is ledgerboard.item_key; print(ledgerboard.__name__)")
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "ledgerboard"), r.stderr)

    def test_loads_as_a_subpackage(self):
        (self.tmp / "outer").mkdir()
        (self.tmp / "outer" / "__init__.py").write_text("", encoding="utf-8")
        self.copy(self.tmp / "outer")
        r = self.py(self.tmp, "from outer import ledgerboard; from outer.ledgerboard import probe; "
                              "assert probe.KEY is ledgerboard.item_key; import sys; "
                              "assert 'ledgerboard' not in sys.modules; print(ledgerboard.__name__)")
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "outer.ledgerboard"), r.stderr)

    def test_the_fixtures_run_against_a_package_copy(self):  # --module takes the directory, its imports resolved
        pkg = self.copy(self.tmp)
        r = subprocess.run([sys.executable, str(ROOT / "fixtures" / "run.py"), "--module", str(pkg)],
                           capture_output=True, text=True, encoding="utf-8", check=False)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        before = set(sys.modules)
        self.addCleanup(lambda: [sys.modules.pop(m) for m in set(sys.modules) - before])
        spec = importlib.util.spec_from_file_location("_fixture_run", ROOT / "fixtures" / "run.py")
        assert spec is not None
        assert spec.loader is not None
        fixture_run = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fixture_run)
        mod = fixture_run.load(pkg)
        self.assertIs(importlib.import_module(mod.__name__ + ".probe").KEY, mod.item_key)
        text = self.tmp / "module.txt"  # no loader takes it, so the load says so
        text.write_text("", encoding="utf-8")
        with self.assertRaisesRegex(ImportError, "not a package directory or a Python file"):
            fixture_run.load(text)

    def test_check_header_reads_every_package_file(self):
        pkg = self.tmp / "ledgerboard"
        pkg.mkdir()
        run = [sys.executable, str(_stamped_runner(self.tmp)), "--check-header", "--module", str(pkg)]

        def check():
            return subprocess.run(run, capture_output=True, text=True, encoding="utf-8", check=False)
        (pkg / "__init__.py").write_bytes(_stamped(b'"""doc"""\n'))
        (pkg / "board.py").write_bytes(_stamped(b"from . import x\n"))
        r = check()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("fixtures: ok (v1.0, 1 files)", r.stdout)
        (pkg / "board.py").write_bytes(_stamped(b"from . import x\n") + b"# edited\n")
        r = check()
        self.assertEqual(r.returncode, 1)
        self.assertIn("board.py", r.stdout)
        (pkg / "board.py").write_bytes(_stamped(b"from . import x\n", "1.1"))
        r = check()
        self.assertEqual(r.returncode, 1)
        self.assertIn("different releases", r.stdout)
        (pkg / "board.py").write_bytes(b"from . import x\n")
        self.assertIn("not a release header", check().stdout)


class Fixtures(unittest.TestCase):
    def setUp(self):
        self.tree = ast.parse((ROOT / "fixtures" / "run.py").read_text(encoding="utf-8"))
        self.bullets = _docstring(self.tree).split("\n- ")[1:]

    def function(self, name):
        return next(n for n in self.tree.body if isinstance(n, ast.FunctionDef) and n.name == name)

    def test_the_list_of_fixtures_describes_every_group(self):  # TD-214
        read = {ast.literal_eval(n.right) for n in ast.walk(self.function("cases"))
                if isinstance(n, ast.BinOp) and isinstance(n.left, ast.Name) and n.left.id == "root"}
        self.assertIn("delegates", read)
        listed = {b.split("/", 1)[0].lstrip("`") for b in self.bullets}
        self.assertEqual(read - listed, set())

    def test_the_grammar_line_names_every_judge(self):  # TD-214
        judges = {n.func.attr for f in ("grammar_cases", "_delegates_canonical") for n in ast.walk(self.function(f))
                  if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                  and isinstance(n.func.value, ast.Name) and n.func.value.id == "L"} - {"Board"}  # Board: an input
        self.assertIn("ask_subject_parts", judges)
        line = next(b for b in self.bullets if b.startswith("``grammar/"))
        self.assertEqual({j for j in judges if f"``{j}()``" not in line}, set())

    def test_the_sweep_line_names_every_set_of_cases(self):  # TD-301
        spec = json.loads((ROOT / "fixtures" / "sweep" / "cases.json").read_text(encoding="utf-8"))
        sets = set(spec) - {"repo", "boards", "results"}  # what the sets are run over
        self.assertLessEqual({"answers", "entry_answers", "delegated", "near", "refused"}, sets)
        line = next(b for b in self.bullets if b.startswith("``sweep/"))
        self.assertEqual({s for s in sets if f"``{s}``" not in line and f"``{s}()``" not in line}, set())

    def test_write_recreates_every_expected_file(self):  # TD-313, TD-366: the runner compares parsed JSON, not bytes
        inputs = {"cases.json", "case.json", "cmd.json", "resolved.json"}  # written by hand, as *.resolve.json is
        skip = shutil.ignore_patterns("__pycache__")

        def files(root):
            return {p.relative_to(root).as_posix(): p.read_bytes()
                    for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts}

        with tempfile.TemporaryDirectory() as tmp:  # a copy: --write writes beside the runner that is run
            copy = Path(tmp) / "fixtures"
            shutil.copytree(ROOT / "fixtures", copy, ignore=skip)
            shutil.copytree(ROOT / "ledgerboard", Path(tmp) / "ledgerboard", ignore=skip)
            expected = [p for p in copy.rglob("*.json")
                        if p.name not in inputs and not p.name.endswith(".resolve.json")]
            self.assertIn(copy / "ledger_edit" / "expected.json", expected)
            for p in expected:  # so that each one compared below is one --write wrote
                p.unlink()
            r = subprocess.run([sys.executable, str(copy / "run.py"), "--write"],
                               capture_output=True, text=True, encoding="utf-8", check=False)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            want, got = files(ROOT / "fixtures"), files(copy)
        differ = sorted(n for n in want.keys() | got.keys() if want.get(n) != got.get(n))
        self.assertEqual(differ, [], "run fixtures/run.py --write")

    def test_fixtures_pass(self):
        r = subprocess.run([sys.executable, str(ROOT / "fixtures" / "run.py")], capture_output=True, text=True, encoding="utf-8", check=False)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)



class AnswerConsequences(unittest.TestCase):
    LINE = ("- [ ] decide 2026-01-05 (session s-1) — Pick. Context: TD-040. Due: 2026-01-20. "
            "Answers: On disk (default) — the next run reads it back | In memory — cold — every time | Not now.")

    def test_labels_consequences_and_the_default_are_read_apart(self):
        text = self.LINE[len("- [ ] "):]
        self.assertEqual(L.parse_answers(text), ["On disk", "In memory", "Not now"])
        self.assertEqual(L.parse_consequences(text), ["the next run reads it back", "cold — every time", ""])
        self.assertEqual(L.parse_default(text), "On disk")

    FILE = ("## Pick\n\n**Kind:** decide\n**Added:** 2026-01-05\n**Session:** s-1\n**Context:** TD-040\n"
            "**Due:** 2026-01-20\n**Answers:** On disk (default) — the next run reads it back | In memory — cold — every "
            "time | Not now\n\n**Context:** c.\n")

    def test_decided_file_reads_back_as_written(self):
        got = _item(L.decided_file("Pick", "TD-40", ["On disk — the next run reads it back", "Not now"], 0,
                                     "On disk", "2026-01-15"))
        self.assertEqual(got.answers, ["On disk", "Not now"])
        self.assertEqual(got.consequences, ["the next run reads it back", ""])
        self.assertEqual(got.default, "On disk")

    def test_a_decide_edit_records_the_label_and_keeps_the_consequences(self):
        got = _item(L.edit_item(self.FILE, "decide", answer="In memory", today=date(2026, 1, 15)))
        self.assertEqual(got.decided, ("In memory", date(2026, 1, 15)))
        self.assertEqual(got.consequences, ["the next run reads it back", "cold — every time", ""])

    def test_spacing_around_a_consequence_is_not_part_of_it(self):
        self.assertEqual(L.split_answer("A —   leads on  "), ("A", "leads on", False))
        self.assertEqual(L.split_answer("A (default) — x"), ("A", "x", True))
        self.assertEqual(L.split_answer("A — x (default)"), ("A", "x", True))  # marked whole, as before v1.3
        self.assertEqual(L.split_answer("B —"), ("B", "", False))

    def test_deciding_the_default_keeps_its_mark_and_consequence(self):
        got = _item(L.edit_item(self.FILE, "decide", answer="On disk", today=date(2026, 1, 15)))
        self.assertEqual(got.decided, ("On disk", date(2026, 1, 15)))
        self.assertEqual(got.default, "On disk")
        self.assertEqual(got.consequences[0], "the next run reads it back")

    def test_a_look_reads_its_labels_with_consequences_beside(self):
        text = "look 2026-01-05 (session s-1) — Renders? Due: 2026-01-20. Answers: Works — ship it | Not right: <what> — fix first."
        self.assertEqual(L.parse_answers(text), ["Works", "Not right: <what>"])
        self.assertTrue(L.is_not_right_form(L.parse_answers(text)[1]))

    def test_decided_file_writes_one_mark_and_no_empty_consequence(self):
        text = L.decided_file("Pick", "TD-40", ["A — x (default)", "B — ", "C"], 0, "A", "2026-01-15")
        self.assertIn("**Answers:** A (default) — x | B | C\n", text)



class Gates(unittest.TestCase):
    """v2.4: `Blocked by`'s gates, and the today pickable() and check() take (SPEC *The ledger*)."""

    UNTIL = "# Ledger\n\n## TD-001: Waits for a date\n\n**Priority:** Low\n**Blocked by:** until 2026-01-15\n"

    def picked(self, today):
        return [e["id"] for e in L.pickable(self.UNTIL, "", today=today)["pickable"]]

    def test_today_is_required(self):
        with self.assertRaises(TypeError):
            L.pickable(self.UNTIL, "")  # pyright: ignore[reportCallIssue] the call without today is what is tested
        with self.assertRaises(TypeError):
            L.check(self.UNTIL, "")  # pyright: ignore[reportCallIssue] the call without today is what is tested

    def test_an_until_holds_before_its_date_and_lifts_on_it(self):
        self.assertEqual(self.picked(date(2026, 1, 14)), [])
        self.assertEqual(self.picked("2026-01-15"), ["TD-001"])

    def test_today_is_the_utc_date(self):
        late = datetime(2026, 1, 14, 23, 30, tzinfo=timezone(timedelta(hours=-5)))  # 04:30 UTC on the 15th
        self.assertEqual(self.picked(late), ["TD-001"])
        for bad in (datetime(2026, 1, 15, 12, 0), "15 Jan", None):  # noqa: DTZ001 — a naive datetime is refused
            with self.subTest(today=bad), self.assertRaises(ValueError):
                L.pickable(self.UNTIL, "", today=bad)  # pyright: ignore[reportArgumentType] a today of the wrong type is what is tested

    def test_parse_blocked_keeps_every_block_for_its_callers(self):
        self.assertEqual(L.parse_blocked("TD-1, decision (pat), until 2026-02-01, event (x), hold, soon"),
                         (["TD-1"], ["pat"], ["until 2026-02-01", "event (x)", "hold", "soon"]))
        self.assertEqual(L.parse_blocked("decision (designer), decision (kim) — after it, TD-9"),  # v3.0: the old
                         (["TD-9"], ["designer"], ["decision (kim) — after it"]))  # form names no holder

    def test_an_ask_removed_is_an_error_on_the_edit(self):
        was = "# Ledger\n\n## TD-001: x\n\n**Priority:** Low\n**Blocked by:** decision (pat)\n\n**Ask:** go?\n"
        now = was.replace("**Ask:** go?", "**Why:** w")
        got = [(r["kind"], r["level"]) for r in L.check(now, "", old=was, today=TODAY) if r["kind"] == "ask-missing"]
        self.assertEqual(got, [("ask-missing", "error")])
        got = [(r["kind"], r["level"]) for r in L.check(now, "", old=now, today=TODAY) if r["kind"] == "ask-missing"]
        self.assertEqual(got, [("ask-missing", "info")])

    def test_a_crlf_entry_reads_its_event_gate_and_section(self):
        led = ("# Ledger\n\n## TD-001: x\n\n**Priority:** Low\n**Blocked by:** event (ships)\n\n"
               "**Ask:** none.\n\n**Event (ships):** it ships.\ncheck: pr-merged acme/tools#3\n").replace("\n", "\r\n")
        self.assertEqual([r["kind"] for r in L.check(led, "", today=TODAY) if r["kind"].startswith(("event", "blocked"))], [])
        self.assertEqual(L.pickable(led, "", today=TODAY)["entries"][0]["blocked_by"], ["event (ships)"])

    def test_a_giant_pr_number_is_refused_not_raised(self):
        self.assertIn("1 to 18", L.parse_check("pr-merged a#" + "9" * 5000)["problem"])

    def test_waits_is_never_a_gate(self):
        led = "# Ledger\n\n## TD-001: x\n\n**Priority:** Low\n**Waits:** until 2027-01-01\n"
        self.assertEqual([e["id"] for e in L.pickable(led, "", today=TODAY)["pickable"]], ["TD-001"])


class Lifts(unittest.TestCase):
    """v2.4: lifting a gate writes the UTC date, and the decide lift composes lift_gate (SPEC *Lifting a gate*)."""

    ENTRY = "## TD-001: x\n\n**Priority:** Low\n**Blocked by:** until 2026-01-15\n\n**Why:** w.\n"
    ITEM = ("## Go?\n\n**Kind:** decide\n**Added:** 2026-01-10\n**Context:** TD-002 decision (pat)\n"
            "**Due:** 2026-01-20\n**Answers:** Go | Not yet\n")
    GATED = "## TD-002: y\n\n**Priority:** Low\n**Blocked by:** decision (pat)\n\n**Ask:** go?\n"

    def test_a_lift_is_dated_by_the_utc_day(self):
        late = datetime(2026, 1, 14, 23, 30, tzinfo=timezone(timedelta(hours=-5)))  # 04:30 UTC on the 15th
        self.assertIn("- 2026-01-15: gate lifted: until 2026-01-15 — by box-1; date reached",
                      L.lift_gate(self.ENTRY, "until 2026-01-15", "box-1", today=late))
        with self.assertRaises(L.Refused):
            L.lift_gate(self.ENTRY, "until 2026-01-15", "box-1", today=datetime(2026, 1, 15, 12, 0))  # noqa: DTZ001

    def test_the_decide_lift_writes_what_lift_gate_writes(self):
        got = L.decide_lift(self.ITEM, {"TD-002": self.GATED}, "go", "pat", TODAY, ["pat"], None)
        self.assertEqual(got, {"TD-002": L.lift_gate(self.GATED, "decision (pat)", "pat", answer="go", today=TODAY)})
        self.assertTrue(L.closes(self.ITEM, "go", got))
        self.assertFalse(L.closes(self.ITEM, "go", {"TD-002": self.GATED}))

    def test_the_decide_lift_is_lift_gate_only_where_it_lifts(self):
        # TD-185: SPEC's byte-for-byte statement holds for each entry whose gate a lifting answer lifts, the
        # Context entry's apart from its `gate lift skipped` lines; an entry logged `kept waiting` is not lift_gate()'s.
        ctx = "## TD-4: p\n\n**Priority:** Low\n**Status:** Open\n**Blocked by:** decision (pat)\n\n**Why:** w.\n"
        part = "## {}: x\n\n**Priority:** Low\n**Status:** Open\n{}**Part of:** TD-4\n\n**Why:** w.\n"
        ents = {"TD-4": ctx, "TD-9": part.format("TD-9", "**Blocked by:** decision (pat)\n"),
                "TD-10": part.format("TD-10", "")}
        item = ("## Go?\n\n**Kind:** decide\n**Added:** 2026-01-10\n**Context:** TD-4 decision (pat)\n"
                "**Parts:** TD-9, TD-10\n**Due:** 2026-01-20\n**Answers:** Go | One more round | Not yet\n")
        lift = {k: L.lift_gate(v, "decision (pat)", "pat", answer="Go", today=TODAY, people=["pat"])
                for k, v in ents.items() if k != "TD-10"}
        got = L.decide_lift(item, ents, "Go", "pat", TODAY, ["pat"], None)
        self.assertEqual(set(got), {"TD-4", "TD-9"})
        self.assertEqual(got["TD-9"], lift["TD-9"])
        skip = "- 2026-01-15: gate lift skipped: TD-10 no longer carries decision (pat)\n"
        self.assertIn(skip, got["TD-4"])
        self.assertEqual(got["TD-4"].replace(skip, ""), lift["TD-4"])
        # a Context entry that no longer carries the gate gets the skipped lines alone
        bare = {**ents, "TD-4": ctx.replace("**Blocked by:** decision (pat)\n", "")}
        got = L.decide_lift(item, bare, "Go", "pat", TODAY, ["pat"], None)
        self.assertEqual(got["TD-9"], lift["TD-9"])
        self.assertEqual(got["TD-4"], L._logged(bare["TD-4"], "lift", None,
                                                [skip[len("- 2026-01-15: "):-1]], "2026-01-15"))
        # a waiting-only answer and a work order log kept waiting; lift_gate() refuses the one and lifts on the other
        for label in ("Not yet", "One more round"):
            got = L.decide_lift(item, ents, label, "pat", TODAY, ["pat"], None)
            self.assertEqual(set(got), {"TD-4", "TD-9"})
            for t in got.values():
                self.assertIn(f'kept waiting: decision (pat) — by pat; answer "{label}"', t)
                self.assertIn("**Blocked by:** decision (pat)", t)
        with self.assertRaises(L.Refused):
            L.lift_gate(ctx, "decision (pat)", "pat", answer="Not yet", today=TODAY)
        self.assertNotIn("**Blocked by:**", L.lift_gate(ctx, "decision (pat)", "pat", answer="One more round", today=TODAY))

    def test_another_repos_item_closes_only_on_a_waiting_only_answer(self):  # TD-187: one rule, SPEC's two places
        item = self.ITEM.replace("TD-002 decision", "other#TD-3 decision").replace("Go | Not yet", "Go | Not yet | Ask again")
        self.assertTrue(L.closes(item, "Not yet", {}))
        self.assertFalse(L.closes(item, "Go", {}))
        self.assertFalse(L.closes(item, "Ask again", {}))
        for ctx in ("other#TD-3", "other#TD-3 decision (robin) event (ships)"):  # no one gate: open on any answer
            with self.subTest(ctx=ctx):
                bare = item.replace("other#TD-3 decision (pat)", ctx)
                self.assertNotEqual(bare, item)
                self.assertFalse(L.closes(bare, "Not yet", {}))

    def test_an_answer_closes_only_an_item_naming_exactly_one_gate(self):  # TD-247
        for ctx, shut in (("TD-002 decision (pat)", True), ("TD-002 TD-003 decision (pat)", True), ("decision (pat)", True),
                          ("TD-002 decision (pat), decision (pat)", True),  # one gate, written twice
                          ("TD-002", False), ("TD-002 decision (pat), event (ships)", False),
                          ("TD-002 TD-003 decision (pat), event (ships)", False),
                          ("TD-002 decision (pat), decision (robin)", False)):
            with self.subTest(ctx=ctx):
                item = self.ITEM.replace("TD-002 decision (pat)", ctx)
                self.assertIn(f"**Context:** {ctx}\n", item)
                self.assertIs(L.closes(item, "Not yet", {}), shut)
                if shut:
                    self.assertIn("— kept waiting", L.edit_item(item, "decide", answer="Not yet", by="pat", today=TODAY, close=True))
                    continue
                self.assertFalse(L.closes(item, "Go", {}))
                with self.assertRaisesRegex(L.Refused, "names exactly one gate"):
                    L.edit_item(item, "decide", answer="Not yet", by="pat", today=TODAY, close=True)

    def test_a_lifted_entry_is_pickable(self):
        got = L.decide_lift(self.ITEM, {"TD-002": self.GATED}, "Go", "pat", TODAY, ["pat"], None)["TD-002"]
        self.assertEqual([e["id"] for e in L.pickable("# Ledger\n\n" + got, "", today=TODAY)["pickable"]], ["TD-002"])
        self.assertEqual([r for r in L.check("# Ledger\n\n" + got, "", today=TODAY) if r["level"] == "error"], [])


class DetailRecommended(unittest.TestCase):
    """TD-069: the writer opens a decide's Recommended with its default's label; words that already do are refused."""

    def line(self, recommended):
        return L.item_file("Go on?", "2026-01-20", "2026-01-15", "w-1", None, "TD-4", kind="decide",
                           answers=["Go — it ships", "Not yet"], default=0,
                           detail={"context": "c.", "question": "q?", "recommended": recommended})

    def test_a_recommended_opening_with_the_label_and_its_dash_is_refused(self):
        for words in ("Go — it is ready", "go  —  it is ready", "GO —"):
            with self.assertRaises(L.Refused) as r:
                self.line(words)
            self.assertIn("Go —", str(r.exception))

    def test_the_label_once_is_written(self):
        self.assertIn("**Recommended:** Go — it is ready.", self.line("it is ready"))
        self.assertIn("**Recommended:** Go — Going now is safe.", self.line("Going now is safe"))
        self.assertIn("**Recommended:** Go — Go, since it is ready.", self.line("Go, since it is ready"))


class Parts(unittest.TestCase):
    """v2.6: the writer of a decide's `Parts:` (ledgerboard TD-050 B1) — what the fixtures' JSON cannot carry."""

    DETAIL = {"context": "c.", "question": "q?", "recommended": "go."}
    PART = "## {}: x\n\n**Priority:** Low\n**Status:** Open\n**Blocked by:** decision (pat)\n**Part of:** TD-4\n\n**Why:** w.\n"
    ENTRIES = {"TD-4": "## TD-4: p\n\n**Priority:** Low\n**Status:** Open\n\n**Why:** w.\n",
               "TD-9": PART.format("TD-9"), "TD-10": PART.format("TD-10")}

    def line(self, context="TD-4 decision (pat)", parts=("TD-10", "TD-9")):
        return L.item_file("Go on the builds?", "2026-01-20", "2026-01-15", "w-1", None, context, kind="decide",
                           answers=["Go", "Not yet"], detail=self.DETAIL, parts=list(parts))

    def test_the_file_reads_back_with_its_parts_in_number_order(self):
        self.assertEqual(_item(self.line()).parts, ["TD-9", "TD-10"])
        self.assertEqual(L.parts_problems(self.line(), self.ENTRIES), [])

    def test_a_tuple_of_parts_is_a_list(self):
        self.assertIn("**Parts:** TD-9, TD-10\n", self.line(parts=("TD-9", "TD-10")))

    def test_item_file_and_parts_problems_share_their_faults(self):
        for context, parts in (("TD-4, TD-5 decision (pat)", ["TD-9"]), ("TD-4 event (go)", ["TD-9"]),
                               ("TD-4 decision (pat) — later", ["TD-9"]), ("TD-4 decision (pat)", ["TD-9", "TD-009"]),
                               ("TD-4 decision (pat)", ["TD-004"]), ("TD-4 decision (pat)", ["other#TD-9"])):
            with self.assertRaises(L.Refused) as r:
                self.line(context, parts)
            hand = (f"## Go?\n\n**Kind:** decide\n**Added:** 2026-01-15\n**Context:** {context}\n"
                    f"**Parts:** {', '.join(parts)}\n**Due:** 2026-01-20\n**Answers:** Go | Not yet\n")
            self.assertEqual(L.parts_problems(hand, self.ENTRIES), [f"item: {r.exception}"])

    def test_an_item_files_parts_are_read_by_parse_item(self):  # TD-252: never by parse_parts(), a v2 line's reader
        item = self.line(parts=["TD-9"])
        self.assertEqual((L.parse_parts(item), _item(item).parts), ([], ["TD-9"]))
        self.assertEqual(L.parts_problems(item, {}), ["TD-4: missing", "TD-9: missing"])
        for value in ("TD-9 TD-10", "TD-9, foo", "foo"):  # not in its form: no id, though parse_parts() finds one in a line
            hand = item.replace("**Parts:** TD-9\n", f"**Parts:** {value}\n")
            self.assertNotEqual(hand, item)
            self.assertEqual(_item(hand).parts, [])
            self.assertEqual(L.parts_problems(hand, {}), [])
        v2 = ("- [ ] decide 2026-01-15 (session `w-1`) — Go? Context: TD-4 decision (pat). Parts: TD-9. Due: 2026-01-20. "
              "Answers: Go | Not yet.")
        self.assertEqual(L.parse_parts(v2), ["TD-9"])
        (read,) = v2board(f"# Needs the user\n\n## Open\n\n{v2}\n").items
        self.assertEqual((read.kind, read.parts), ("decide", ["TD-9"]))
        self.assertEqual(L.parts_problems(read, {}), ["TD-4: missing", "TD-9: missing"])

    def test_inputs_json_cannot_carry(self):
        line = self.line()
        self.assertEqual(L.parts_problems(line.encode(), self.ENTRIES), [])  # pyright: ignore[reportArgumentType] wrong types on purpose: it never raises
        self.assertEqual(L.parts_problems(line, [("TD-9", "x")]), ["TD-4: missing", "TD-9: missing", "TD-10: missing"])  # pyright: ignore[reportArgumentType] wrong types on purpose: it never raises
        self.assertEqual(L.parts_problems(line, {**self.ENTRIES, 9: "x", b"TD-9": "x", None: 5}), [])  # pyright: ignore[reportArgumentType] wrong types on purpose: it never raises
        for archived in (None, 5, object(), [b"TD-9", 9, ("TD-9",)]):
            self.assertEqual(L.parts_problems(line, self.ENTRIES, archived), [])  # pyright: ignore[reportArgumentType] wrong types on purpose: it never raises
        self.assertEqual(L.parts_problems(line, self.ENTRIES, iter(["TD-009"])), ["TD-9: archived"])

        class Raising(dict):
            def items(self):
                raise RuntimeError("a hostile mapping")

        def raising():
            yield "TD-9"
            raise RuntimeError("a hostile iterable")
        self.assertEqual(L.parts_problems(line, Raising(self.ENTRIES)), ["TD-4: missing", "TD-9: missing", "TD-10: missing"])
        self.assertEqual(L.parts_problems(line, self.ENTRIES, raising()), ["TD-9: archived"])

    def test_parts_problems_never_raises(self):
        import random
        rnd = random.Random(2026)
        words = ["TD-4", "TD-9", "TD-009", "TD-10", "TD-١٢", "other#TD-9", "TD-" + "9" * 40, "decision (pat)",
                 "event (x)", "Context:", "Parts:", "Due: 2026-01-20.", "Answers: Go | Not yet.", "Decided: Go (by pat)",
                 "- [ ]", "- [x]", "\n", "  - **Context:** c.", ",", ".", "—", "foo", "(", ")", "#", ""]
        keys = ["TD-4", "TD-9", "TD-009", "TD-10", "x", 9, None, b"TD-9", "TD-" + "1" * 5000]
        values = [self.ENTRIES["TD-4"], self.ENTRIES["TD-9"], "words", None, 5, b"bytes", self.PART.format("TD-009")]
        for _ in range(1500):
            line = ("## Go?\n\n**Kind:** decide\n**Added:** 2026-01-15\n**Context:** "
                    + " ".join(rnd.choice(words) for _ in range(rnd.randint(0, 7))) + "\n**Parts:** "
                    + " ".join(rnd.choice(words) for _ in range(rnd.randint(0, 7))) + "\n")
            ents = {rnd.choice(keys): rnd.choice(values) for _ in range(rnd.randint(0, 5))}
            archived = rnd.choice([(), ["TD-9"], "TD-9", None, 5, [None, "TD-4", 5]])
            self.assertIsInstance(L.parts_problems(line, ents, archived), list)  # pyright: ignore[reportArgumentType] wrong types on purpose: it never raises
            self.assertIsInstance(L.parts_problems(line.replace("**Kind:** decide\n", ""), rnd.choice(  # pyright: ignore[reportArgumentType] wrong types on purpose
                [ents, None, 5, "x"]), archived), list)  # pyright: ignore[reportArgumentType] wrong types on purpose


class Doer(unittest.TestCase):
    """`Doer:` (v2.8) is a field name in every set the module keeps, as `Parts:` is (TD-065's D4)."""

    def test_a_context_and_a_parts_end_before_it(self):
        self.assertEqual(_found(L.CONTEXT_RE.search("Context: TD-4. Doer: acme.")).group("ctx"), "TD-4.")
        self.assertEqual(_found(L.PARTS_RE.match(" Parts: TD-4. Doer: acme.")).group("ids"), "TD-4.")

    def test_the_gates_field_name_set_finds_it(self):
        m = _found(L.GATE_FIELD_RE.search("x Doer: y"))
        self.assertIn("Doer:", m.group(0))


class AnswerForms(unittest.TestCase):
    """Any offered `<head>:` or `<head>: <…>` answer is a form the person's words fill (v2.8, TD-075's D1–D5)."""
    LINE = ("- [ ] decide 2026-01-06 (session `w-1`) — Go on the build? Context: TD-12 decision (pat). "
            "Due: 2026-01-20. Answers: Go | Hold: <note> | Hold: later. Lifts: Hold: <note>.")

    def test_a_fill_of_a_listed_form_lifts_and_a_complete_answer_lifts_only_by_equality(self):
        offered = L.parse_answers(self.LINE)
        lifts = L.parse_lifts(self.LINE)
        self.assertTrue(L._lifting("hold: the vendor", lifts, offered))
        self.assertTrue(L._lifting("Hold: <note>", lifts, offered))  # an unfilled Decided: reads as before
        self.assertFalse(L._lifting("Hold: later", lifts, offered))
        self.assertFalse(L._lifting("Hold:", lifts, offered))  # a reader returns False, never refuses

    def test_a_label_is_read_as_a_form_in_one_place(self):  # TD-549
        self.assertEqual(len(re.findall(r"(?<!\w)FORM_RE\.", inspect.getsource(L))), 1)

    def test_lifting_takes_the_offered_answers_with_no_default(self):
        with self.assertRaises(TypeError):
            L._lifting("Go", None)  # type: ignore[call-arg]

    FILE = ("## Go on the build?\n\n**Kind:** decide\n**Added:** 2026-01-06\n**Session:** w-1\n"
            "**Context:** TD-12 decision (pat)\n**Due:** 2026-01-20\n**Answers:** Go | Hold: <note> | Hold: later\n"
            "**Lifts:** Hold: <note>\n")

    def test_decide_writes_the_fill_once(self):
        new = L.edit_item(self.FILE, "decide", answer="hold:  the vendor", by="pat", today=date(2026, 1, 15))
        decided = _item(new).decided
        assert decided is not None
        self.assertEqual(decided[0], "Hold: the vendor")
        again = L.edit_item(self.FILE, "decide", answer="Hold: the vendor", by="pat", today=date(2026, 1, 15))
        self.assertEqual(new, again)

    def test_an_edit_that_writes_a_date_is_refused_without_today(self):  # TD-498: the module reads no clock
        cases: tuple[tuple[str, dict[str, Any]], ...] = (
            ("done", {}), ("decide", {"answer": "Go"}), ("reply", {"reply": "soon", "by": "kim"}))
        for action, kw in cases:
            with self.subTest(action), self.assertRaisesRegex(L.Refused, "needs today"):
                L.edit_item(self.FILE, action, **kw)
        for action in ("snooze", "due"):
            self.assertIn("2026-01-25", L.edit_item(self.FILE, action, to=date(2026, 1, 25)))

    def test_each_edit_changes_only_what_the_spec_says(self):
        # TD-184: one header line set or one Log line appended, except a closing decide (two header lines) and a
        # reply that opens the Log (a blank line and its lead before its line).
        import difflib
        day = date(2026, 1, 15)
        cases = {
            "snooze": (dict(to=date(2026, 1, 18)), ["+**Hide until:** 2026-01-18"]),
            "due": (dict(to=date(2026, 1, 25)), ["-**Due:** 2026-01-20", "+**Due:** 2026-01-25"]),
            "done": (dict(why="moot"), ["+**Closed:** 2026-01-15 — moot"]),
            "decide": (dict(answer="Go", by="pat"), ["+**Decided:** 2026-01-15 by pat — Go"]),
            "close": (dict(answer="Hold: the vendor", by="pat", close=True),
                      ["+**Decided:** 2026-01-15 by pat — Hold: the vendor", "+**Closed:** 2026-01-15 — lifted"]),
            "reply": (dict(reply="soon", by="kim"), ["+", "+**Log:**", "+- 2026-01-15: kim: soon"]),
        }
        for name, (kw, want) in cases.items():
            with self.subTest(name):
                new = L.edit_item(self.FILE, "decide" if name == "close" else name, today=day, **kw)
                got = [d for d in difflib.ndiff(self.FILE.splitlines(), new.splitlines()) if d[0] in "+-"]
                self.assertEqual([d[0] + d[2:] for d in got], want)
        logged = L.edit_item(self.FILE, "reply", reply="soon", by="kim", today=day)
        again = L.edit_item(logged, "reply", reply="later", by="kim", today=day)
        self.assertEqual(again, logged + "- 2026-01-15: kim: later\n")  # once the Log is open: one line appended


if __name__ == "__main__":
    unittest.main()


class LedgerDirectory(unittest.TestCase):
    """v2.0: a ledger as a directory, read back as one text by ``load()`` with the caller's I/O."""

    FILES = {"README.md": "# Ledger\n\nLedgerboard: 2\n",
             "TD-10.md": "## TD-10: Ten\n\n**Priority:** Low\n",
             "TD-002.md": "## TD-002: Two\n\n**Priority:** High\n**Blocked by:** TD-001\n",
             "notes.txt": "not an entry",
             "archive/TD-001.md": "## TD-001: One\n\n**Priority:** High\n"}

    def io(self, files):
        return L._dict_ls(files), files.get

    def test_load_joins_the_readme_then_entries_in_id_order(self):
        led, arc = L.load("", *self.io(self.FILES))
        self.assertEqual([e["id"] for e in L.entries(led)], ["TD-002", "TD-10"])
        self.assertEqual([e["id"] for e in L.entries(arc)], ["TD-001"])
        self.assertTrue(led.startswith("# Ledger\n\nLedgerboard: 2\n\n## TD-002"))
        self.assertEqual(L.format_major(led), 2)
        self.assertIsNone(L.version_problem(led))
        self.assertEqual([e["id"] for e in L.pickable(led, arc, today=TODAY)["pickable"]], ["TD-002", "TD-10"])

    def test_load_reads_a_v1_file_and_its_archive_beside_it(self):
        files = {"docs/technical_debt.md": LEDGER, "docs/technical_debt_archive.md": "## TD-009: x\n"}
        ls = lambda p: None if p.endswith(".md") else sorted(files)  # noqa: E731
        self.assertEqual(L.load("docs/technical_debt.md", ls, files.get), (LEDGER, "## TD-009: x\n"))

    def test_a_missing_readme_or_archive_reads_as_empty(self):
        files = {"TD-001.md": "## TD-001: One\n"}
        self.assertEqual(L.load("", *self.io(files)), ("## TD-001: One\n", ""))

    def test_entry_path_finds_the_one_file_open_or_archived_by_number(self):
        ls, _ = self.io(self.FILES)
        self.assertEqual(L.entry_path("", "TD-2", ls), "TD-002.md")
        self.assertEqual(L.entry_path("", "TD-001", ls), "archive/TD-001.md")
        self.assertIsNone(L.entry_path("", "TD-003", ls))
        self.assertIsNone(L.entry_path("docs/technical_debt.md", "TD-001", lambda p: None))

    def test_split_and_load_round_trip(self):
        files = L.split(LEDGER, "# Archive\n\n## TD-009: Nine\n\nbody\n")
        self.assertEqual(sorted(files), ["README.md", "TD-001.md", "TD-002.md", "archive/TD-009.md"])
        self.assertIn("Ledgerboard: 2", files["README.md"])
        led, arc = L.load("", *self.io(files))
        self.assertEqual(L.entries(led), L.entries(LEDGER))
        self.assertEqual(files["archive/TD-009.md"], "## TD-009: Nine\n\nbody\n")

    def test_split_keeps_a_commented_heading_inside_its_entry(self):
        led = "# L\n\n## TD-001: One\n\nx\n<!--\n## TD-002: Not an entry\n-->\n"
        files = L.split(led, "")
        self.assertEqual(sorted(files), ["README.md", "TD-001.md"])
        self.assertIn("Not an entry", files["TD-001.md"])

    def test_split_refuses_what_it_would_lose(self):
        for led, why in (("# L\n\n## TD-001: One\n\n## Notes\n\nkept nowhere\n", "is not an entry"),
                         ("# L\n\n## TD-001: One\n\n## TD-1: Again\n", "appears twice")):
            with self.assertRaises(L.Refused) as cm:
                L.split(led, "")
            self.assertIn(why, str(cm.exception))

    def test_split_drops_only_the_summary_section(self):
        led = "# L\n\n## Summary\n\n| ID | T |\n|--|--|\n| TD-001 | One |\n\n## TD-001: One\n"
        files = L.split(led, "")
        self.assertNotIn("| TD-001 |", "".join(files.values()))

    def test_split_refuses_a_ledger_that_is_not_v1(self):
        with self.assertRaises(L.Refused):
            L.split("# L\n\nLedgerboard: 3\n\n## TD-001: One\n", "")

    def test_split_keeps_a_fields_line_from_the_summary_section(self):
        led = "# T\n\n## Summary\n\nFields: Area = a | b\n\n| ID |\n|--|\n\n## TD-001: One\n\n**Area:** a\n"
        files = L.split(led, "")
        new, _ = L.load("", *self.io(files))
        self.assertEqual(L.declared(new), L.declared(led))
        self.assertEqual(files["README.md"], "# T\n\nLedgerboard: 2\n\nFields: Area = a | b\n")

    def test_split_refuses_an_entry_with_a_comment_left_open(self):
        led = "# L\n\n## TD-001: One\n\n<!-- unclosed\n\n## TD-002: Two\n"
        with self.assertRaises(L.Refused) as cm:
            L.split(led, "")
        self.assertIn("not closed", str(cm.exception))

    def test_split_takes_entries_in_any_order(self):
        files = L.split("# L\n\n## TD-002: Two\n\n## TD-001: One\n", "")
        self.assertEqual(sorted(files), ["README.md", "TD-001.md", "TD-002.md"])

    def test_v2_problems_names_a_file_that_does_not_open_with_its_one_heading(self):
        for why, text, found in (("a second heading", "## TD-001: One\n\n## TD-002: Two\n", "TD-001, TD-002"),
                                 ("text above the heading", "Above.\n\n## TD-001: One\n", "TD-001")):
            with self.subTest(why):
                got = L.v2_problems("", *self.io({"README.md": "# L\n\nLedgerboard: 2\n", "TD-001.md": text}))
                self.assertEqual(got, [f"TD-001.md: must open with its one `## TD-1:` heading (found {found})"])

    def test_v2_problems_names_a_file_that_would_not_read_as_itself(self):
        bad = {"README.md": "# L\n\nLedgerboard: 2\n",
               "TD-001.md": "## TD-001: One\n\n<!-- never closed\n",
               "TD-002.md": "## TD-002: Two\n",
               "TD-007.md": "## TD-008: Wrong number\n",
               "TD-009.md": "no heading\n",
               "archive/TD-2.md": "## TD-2: Again\n"}
        got = L.v2_problems("", *self.io(bad))
        self.assertEqual(len(got), 4, got)
        for name, why in (("TD-001.md", "not closed"), ("TD-007.md", "TD-008"), ("TD-009.md", "none"),
                          ("archive/TD-2.md", "has a file already")):
            self.assertTrue(any(g.startswith(name) and why in g for g in got), (name, got))
        self.assertEqual(L.v2_problems("", *self.io(self.FILES)), [])
        self.assertEqual(L.v2_problems("x.md", lambda p: None, lambda p: None), [])


def _entry(n: int, prio: str = "Medium", *lines: str) -> str:
    return "\n".join([f"## TD-{n:03d}: entry {n}", "", f"**Priority:** {prio}", *lines, ""]) + "\n"


class PartOf(unittest.TestCase):  # v2.1: a part names its parent (ShiftLead ADR 2026-10-27, Part of)
    DESIGN = (_entry(1, "Medium") + _entry(2, "Low", "**Part of:** TD-001 (its build)")
              + _entry(3, "High", "**Part of:** TD-1", "**Blocked by:** TD-002"))
    ARCHIVE = _entry(4, "Medium", "**Part of:** TD-001")

    def kinds(self, led, arc="", old=None):
        return [(r["id"], r["kind"], r["level"]) for r in L.check(led, arc, old=old, today=TODAY)]

    def test_a_parent_with_open_parts_is_not_pickable_and_keeps_its_blockers_apart(self):
        r = L.pickable(self.DESIGN, self.ARCHIVE, today=TODAY)
        rec = {e["id"]: e for e in r["entries"]}
        self.assertFalse(rec["TD-001"]["pickable"])
        self.assertEqual(rec["TD-001"]["parts_open"], ["TD-002", "TD-003"])
        self.assertEqual(rec["TD-001"]["blocked_by"], [])  # parts are not blockers
        self.assertEqual(rec["TD-002"]["part_of"], "TD-001")
        self.assertEqual(rec["TD-003"]["part_of"], "TD-1")  # as written; matched by number
        self.assertEqual([e["id"] for e in r["pickable"]], ["TD-002"])

    def test_a_parent_whose_parts_are_all_archived_is_pickable(self):
        led = _entry(1, "Medium", "**Blocked by:** TD-009") + _entry(2, "Low", "**Part of:** TD-001")
        text = [f for f in L.pickable(led, _entry(9), today=TODAY)["flags"] if "every blocker is archived" in f]
        self.assertIn("still waits on its open parts", text[0])  # review of #22: not "pickable"
        r = L.pickable(_entry(1), self.ARCHIVE, today=TODAY)
        self.assertEqual([e["id"] for e in r["pickable"]], ["TD-001"])
        self.assertEqual(r["entries"][0]["parts_open"], [])

    def test_a_parent_is_ordered_after_its_parts_whatever_its_key(self):
        led = _entry(1, "High") + _entry(2, "Low", "**Part of:** TD-001") + _entry(3, "Medium", "**Part of:** TD-001")
        self.assertEqual(_order(led), ["TD-003", "TD-002", "TD-001"])
        self.assertEqual(_order(led, "TD-001: 0a\nTD-002: 0z\n"), ["TD-002", "TD-003", "TD-001"])  # the parent's line moves the card, not it
        self.assertEqual(_order(self.DESIGN), ["TD-002", "TD-003", "TD-001"])  # TD-003 waits on TD-002

    def test_parts_do_not_inherit_their_parents_blockers(self):
        led = _entry(1, "Medium", "**Blocked by:** TD-009") + _entry(2, "Low", "**Part of:** TD-001") + _entry(9)
        self.assertCountEqual([e["id"] for e in L.pickable(led, "", today=TODAY)["pickable"]], ["TD-002", "TD-009"])

    def test_cards_join_by_part_of(self):
        led = _entry(1) + _entry(2, "Low", "**Part of:** TD-001") + _entry(5, "Low", "**Part of:** TD-007")
        self.assertEqual([(c["ids"], c["others"]) for c in L.components(L.entries(led))],
                         [(["TD-001", "TD-002"], []), (["TD-005"], ["TD-007"])])
        self.assertEqual([c["ids"] for c in L.components(L.entries(self.ARCHIVE + _entry(1)))],
                         [["TD-004", "TD-001"]])

    def test_every_entry_on_a_cycle_carries_its_own_flag(self):
        led = (_entry(1) + _entry(2, "Medium", "**Part of:** TD-001")
               + _entry(3, "Medium", "**Part of:** TD-002", "**Blocked by:** TD-001"))
        self.assertEqual([t for t, k, _ in self.kinds(led) if k == "cycle"], ["TD-001", "TD-002", "TD-003"])
        self.assertTrue(all(lv == "info" for _, k, lv in self.kinds(led, old=led) if k == "cycle"))  # standing
        # an edit to either end fails: the flag on the changed entry is an error, the others standing
        before = led.replace("\n**Blocked by:** TD-001", "")
        self.assertEqual([(t, lv) for t, k, lv in self.kinds(led, old=before) if k == "cycle"],
                         [("TD-001", "info"), ("TD-002", "info"), ("TD-003", "error")])
        before = led.replace("**Part of:** TD-001", "**Status:** Open")
        self.assertIn(("TD-002", "cycle", "error"), self.kinds(led, old=before))
        # an edit that removes the bad id passes
        self.assertNotIn("cycle", [k for _, k, _ in self.kinds(before, old=led)])

    def test_a_part_blocked_by_its_parent_is_a_cycle(self):
        led = _entry(1) + _entry(2, "Medium", "**Part of:** TD-001", "**Blocked by:** TD-001")
        self.assertEqual([t for t, k, _ in self.kinds(led) if k == "cycle"], ["TD-001", "TD-002"])
        self.assertEqual(L.pickable(led, "", today=TODAY)["pickable"], [])

    def test_a_blocked_by_cycle_alone_is_flagged_too(self):
        led = _entry(1, "Medium", "**Blocked by:** TD-002") + _entry(2, "Medium", "**Blocked by:** TD-001")
        self.assertEqual([t for t, k, _ in self.kinds(led) if k == "cycle"], ["TD-001", "TD-002"])

    def test_the_legacy_edge_is_carried_by_the_parent(self):
        led = (_entry(1, "Medium", "**Blocked by:** TD-002, TD-003, TD-009") + _entry(2, "Medium", "**Part of:** TD-001")
               + _entry(3, "Medium", "**Part of:** TD-002") + _entry(9))
        legacy = [r for r in L.check(led, "", today=TODAY) if r["kind"] == "legacy-part"]
        self.assertEqual([(r["id"], r["level"]) for r in legacy], [("TD-001", "info")])
        self.assertIn("TD-002, TD-003", legacy[0]["text"])  # a part and a part's part; TD-009 is a real blocker
        self.assertNotIn("cycle", [k for _, k, _ in self.kinds(led)])  # a parallel edge, no cycle
        # standing: information; the parent changed, or the edit made an edge from the part's side: an error
        self.assertIn(("TD-001", "legacy-part", "info"), self.kinds(led, old=led))
        self.assertIn(("TD-001", "legacy-part", "error"),
                      self.kinds(led, old=led.replace(", TD-003, TD-009", ", TD-009")))
        for part in ("TD-001", "TD-002"):  # TD-002's line makes both edges, TD-003's the second (TD-343)
            line = f"**Part of:** {part}"
            self.assertIn(("TD-001", "legacy-part", "error"),
                          self.kinds(led, old=led.replace(line, "**Status:** Open")), part)
        # v4.0 (TD-343): an edit of the part that leaves the edges, or removes one, leaves the parent's flag standing
        self.assertIn(("TD-001", "legacy-part", "info"),
                      self.kinds(led.replace("**Part of:** TD-002", "**Status:** Open"), old=led))
        self.assertIn(("TD-001", "legacy-part", "info"),
                      self.kinds(led.replace("**Part of:** TD-002", "**Part of:** TD-001"), old=led))
        # a part old lacks makes the edge too, and a re-padded id alone makes none
        self.assertIn(("TD-001", "legacy-part", "error"),
                      self.kinds(led, old=led.replace(_entry(3, "Medium", "**Part of:** TD-002"), "")))
        self.assertIn(("TD-001", "legacy-part", "info"),
                      self.kinds(led.replace("## TD-002", "## TD-02"), old=led))

    def test_a_crlf_status_in_the_set_is_no_status_error(self):  # v2.7: the line end is not part of the value
        led = "# Ledger\n\nLedgerboard: 2\n\n" + _entry(1, "Low", "**Status:** Open")
        arc = _entry(2, "Low", "**Status:** Resolved 2026-01-01")
        crlf = lambda t: t.replace("\n", "\r\n")  # noqa: E731
        self.assertEqual([r for r in L.check(crlf(led), crlf(arc), today=TODAY) if r["kind"] == "status"], [])
        bad = [r["id"] for r in L.check(crlf(led.replace("Open", "Built")), crlf(arc), today=TODAY)
               if r["kind"] == "status"]
        self.assertEqual(bad, ["TD-001"])

    def test_what_a_part_of_line_cannot_name(self):
        led = (_entry(1, "Low", "**Part of:** far#TD-005") + _entry(2, "Low", "**Part of:** TD-099")
               + _entry(3, "Low", "**Part of:** TD-008") + _entry(4, "Low", "**Part of:** TD-005, TD-006")
               + _entry(5) + _entry(6) + _entry(7, "Low", "**Part of:** soon"))
        self.assertEqual([(t, k, lv) for t, k, lv in self.kinds(led, _entry(8)) if t != "TD-005" and k != "status"],
                         [("TD-001", "part-of-item", "error"), ("TD-002", "part-of-unknown", "error"),
                          ("TD-003", "part-of-archived", "info"), ("TD-004", "part-of-item", "error"),
                          ("TD-007", "part-of-item", "error")])
        # an unreadable or cross-repo line makes no parent: TD-005 stays pickable
        self.assertIn("TD-005", [e["id"] for e in L.pickable(led, _entry(8), today=TODAY)["pickable"]])

    def test_part_of_is_a_cadence_field(self):
        led = "Fields: Owner = a | b\n\n" + _entry(1) + _entry(2, "Low", "**Part of:** TD-001")
        self.assertNotIn("undeclared-field", [k for _, k, _ in self.kinds(led, old="")])
        self.assertIn("part of", L.CADENCE_FIELDS)

    def test_escaped_from_is_a_cadence_field(self):
        led = "Fields: Owner = a | b\n\n" + _entry(1) + _entry(2, "Low", "**Escaped from:** other#TD-009 — its review missed it")
        self.assertNotIn("undeclared-field", [k for _, k, _ in self.kinds(led, old="")])
        self.assertIn("escaped from", L.CADENCE_FIELDS)

    def test_tracker_is_a_cadence_field(self):  # TD-237: its value is free, so no Fields: line could declare it
        led = "Fields: Owner = a | b\n\n" + _entry(1) + _entry(2, "Low", "**Tracker:** ABC-123")
        self.assertNotIn("undeclared-field", [k for _, k, _ in self.kinds(led, old="")])
        declares = led.replace("a | b", "a | b; Tracker = abc-9")  # a part an older ledger may hold: ignored
        for old, level in ((declares, "info"), (led, "error")):
            with self.subTest(level=level):
                flags = L.check(declares, "", old=old, today=TODAY)
                self.assertEqual([r["level"] for r in flags if r["kind"] == "fields-decl"], [level])
                self.assertNotIn("undeclared-field", [r["kind"] for r in flags])

    def test_an_undeclared_field_is_an_error_only_where_the_edit_changed_the_header(self):  # TD-237
        led = "Fields: Owner = a | b\n\n" + _entry(1, "Low", "**Area:** parser")
        for old, level in ((None, "info"), (led, "info"), (led.replace("parser", "x"), "error"), ("", "error")):
            with self.subTest(old=old):
                self.assertEqual([r["level"] for r in L.check(led, "", old=old, today=TODAY)
                                  if r["kind"] == "undeclared-field"], [level])
        bare = _entry(1, "Low", "**Area:** parser")  # a ledger that declares no field flags none
        only_own = "Fields: Tracker = a | b\n\n" + bare  # nor does one whose line names only the format's own
        for text in (bare, only_own):
            with self.subTest(text=text):
                self.assertNotIn("undeclared-field", [r["kind"] for r in L.check(text, "", old="", today=TODAY)])

    def test_a_ledger_with_no_part_of_reads_as_before(self):
        r = L.pickable(RANKED, "", today=TODAY)
        self.assertTrue(all(e["part_of"] is None and e["parts_open"] == [] for e in r["entries"]))


class EntryWriters(unittest.TestCase):  # v2.2: one entry's canonical form (ledgerboard TD-005)
    EDIT = ROOT / "fixtures" / "ledger_edit"

    def test_every_canonical_input_reads_back_as_it_was(self):
        for md in sorted(self.EDIT.glob("*.md")):
            text = md.read_text(encoding="utf-8")
            try:
                out = L.canonical(text)
            except L.Refused:
                continue
            with self.subTest(md.name):
                self.assertEqual(L.canonical(out), out)
                self.assertEqual(L.entries(out), L.entries(text))
                files = {"README.md": "Ledgerboard: 2\n", md.name.replace(md.stem, L.entries(out)[0]["id"]): out}
                self.assertEqual(L.v2_problems("", L._dict_ls(files), files.get), [])

    def test_a_section_runs_to_the_next_lead(self):
        body = ("words first\n\n**Why:** a\n\nb\n\n**Fix (to design):** c\n\n**Fix:** d\n- e\n\n- f\n\n"
                "```\n\n**Not:** a lead\n```\n\n**Done when:** g\n\n**Nor** this\n\n**Or**: this")
        got = [(lead, t.split("\n")[-1]) for lead, t in L._entry_sections(body)]
        self.assertEqual(got, [(None, "words first"), ("Why:", "b"), ("Fix (to design):", "**Fix (to design):** c"),
                               ("Fix:", "```"), ("Done when:", "**Or**: this")])  # v4.0: a non-strict lead is prose
        self.assertEqual([L._section_key(x) for x in ("Done when", "Done when:", "Fix (to design):")],
                         ["done when", "done when", "fix (to design)"])

    def test_a_fence_closes_only_on_its_own_kind(self):
        def leads(body):
            return [lead for lead, _ in L._entry_sections(body)]
        self.assertEqual(leads("**Why:** a\n\n~~~\n```\n\n**Z:** in\n~~~\n\n**Fix:** b"), ["Why:", "Fix:"])
        self.assertEqual(leads("**Why:** a\n\n````\n```\n\n**Z:** in\n````\n\n**Fix:** b"), ["Why:", "Fix:"])
        self.assertEqual(leads("**Why:** a\n\n```x``` inline\n\n**Fix:** b"), ["Why:", "Fix:"])
        self.assertEqual(leads("**Why:** a\n\n    ```\n\n**Fix:** b"), ["Why:", "Fix:"])
        self.assertEqual(L._entry_sections("**Why:** a\n   \n\n**Fix:** b")[0], ("Why:", "**Why:** a"))

    def test_a_bold_run_mid_paragraph_opens_no_section(self):
        self.assertEqual([lead for lead, _ in L._entry_sections("**Why:** a\n**Fix:** b")], ["Why:"])

    def test_the_order_is_spelled_as_spec_lists_it_and_others_as_written(self):
        out = L.canonical("## TD-1: x\n\n**ID_TAKE:** ab\n**part-of:** TD-2\n**Zed note:** z\n**priority:** Low\n")
        self.assertEqual(out, "## TD-1: x\n\n**Priority:** Low\n**Id take:** ab\n**Part of:** TD-2\n**Zed note:** z\n")

    def test_id_take_is_a_cadence_field(self):
        led = "Fields: Owner = a | b\n\n" + _entry(1, "Low", "**Id take:** 0123456789abcdef0123456789abcdef")
        self.assertNotIn("undeclared-field", [r["kind"] for r in L.check(led, "", old="", today=TODAY)])
        self.assertIn("id take", L.CADENCE_FIELDS)

    def test_a_new_entry_reads_back_its_fields(self):
        out = L.entry_text("TD-7", "t", {"Kind": "build", "Priority": "High", "Waits": ""}, {"Why": "w"})
        e = L.entries(out)[0]
        self.assertEqual((e["id"], e["fields"]), ("TD-7", {"priority": "High", "kind": "build"}))
        self.assertEqual(L.canonical(out), out)

    def test_the_spec_names_the_parameters_entry_text_takes(self):
        spec = spec_text()
        sig = _found(re.search(r"`entry_text\(([^`]*)\)`\) is that form", spec)).group(1)
        names = [p.split("=")[0].strip() for p in sig.split(",") if p.strip() != "*"]
        self.assertEqual(names, list(inspect.signature(L.entry_text).parameters))

    def test_the_spec_names_the_parameters_edit_item_takes(self):  # TD-359
        spec = spec_text()
        sig = _found(re.search(r"\(`edit_item\(([^`]*)\)`, v3\.0", spec)).group(1)
        names = [p.strip() for p in sig.split(",") if p.strip() != "*"]
        self.assertEqual(names, list(inspect.signature(L.edit_item).parameters))

    def test_the_spec_names_every_person_kind(self):  # TD-454
        spec = spec_text()
        source = (ROOT / "ledgerboard" / "ledger.py").read_text(encoding="utf-8")
        returned = set(re.findall(r'"(person-[a-z-]+)"', source))
        self.assertIn("person-scope", returned)
        self.assertEqual(sorted(k for k in returned if f"`{k}`" not in spec), [])

    def test_the_spec_names_every_kind_subject_kind_returns(self):  # TD-183
        spec = spec_text()
        sentence = _found(re.search(r"`subject_kind\(\)` names a subject (.*?)\.\n", spec, re.S)).group(1)
        named = set(re.findall(r"`(\w+)`", sentence))
        returned = set(re.findall(r'return "(\w+)"', inspect.getsource(L.subject_kind)))
        self.assertEqual(named, returned)
        self.assertEqual(returned, {"edit", "append", "archive", "queue", "lift", "migrate"})

    def test_every_edit_returns_canonical_form_and_one_entry_file(self):
        spec = json.loads((self.EDIT / "cases.json").read_text(encoding="utf-8"))
        want = json.loads((self.EDIT / "expected.json").read_text(encoding="utf-8"))["edit_entry"]
        for name, got in want.items():
            if "ok" not in got:
                continue
            with self.subTest(name):
                out = got["ok"]
                self.assertEqual(L.canonical(out), out)
                files = {"README.md": "Ledgerboard: 2\n", f"{L.entries(out)[0]['id']}.md": out}
                self.assertEqual(L.v2_problems("", L._dict_ls(files), files.get), [])
        self.assertEqual(sorted(c["name"] for c in spec["edit_entry"]), sorted(want))

    def test_each_action_names_its_arguments(self):
        self.assertEqual(set(L.ENTRY_ACTIONS), set(L._ENTRY_ARGS))

    def test_set_leaves_every_other_field_as_it_was(self):
        text = (self.EDIT / "reordered.md").read_text(encoding="utf-8")
        before = L.entries(text)[0]["fields"]
        after = L.entries(L.edit_entry(text, "set", fields={"Owner": "designer"}))[0]["fields"]
        self.assertEqual({k: v for k, v in after.items() if k != "owner"}, {k: v for k, v in before.items() if k != "owner"})
        self.assertEqual(after["owner"], "designer")

    def test_an_archived_entry_keeps_one_resolved_line_however_often_it_is_reopened(self):
        text = (self.EDIT / "archived.md").read_text(encoding="utf-8")
        for n in range(3):
            text = L.edit_entry(L.edit_entry(text, "reopen", today="2026-02-01", why=f"round {n}"),
                                "archive", today="2026-02-02", why="done", pr=20 + n)
        self.assertEqual(text.count("**Resolved:**"), 1)
        self.assertIn("**Resolved:** 2026-02-02 (PR #22)", text)
        self.assertTrue(L.entries(text)[0]["fields"]["status"].startswith("Resolved 2026-02-02"))

    def test_dates_are_the_callers(self):
        with self.assertRaises(L.Refused):
            L.edit_entry((self.EDIT / "archived.md").read_text(encoding="utf-8"), "reopen", why="x")
        out = L.edit_entry((self.EDIT / "archived.md").read_text(encoding="utf-8"), "reopen", why="x",
                           today=datetime(2026, 2, 1, 13, 5, tzinfo=timezone.utc))
        self.assertIn("**Status:** Open\n", out)
        self.assertIn("- 2026-02-01: reopened — x\n", out)
        self.assertNotIn("13:05", out)

    def test_a_ledger_date_is_the_utc_date_and_a_naive_datetime_is_refused(self):
        text = (self.EDIT / "reordered.md").read_text(encoding="utf-8")
        late = datetime(2026, 2, 1, 22, 30, tzinfo=timezone(timedelta(hours=-5)))  # 03:30 UTC the next day
        naive = datetime(2026, 2, 1, 12, 0)  # noqa: DTZ001 — the one refused
        self.assertIn("- 2026-02-02: late\n", L.edit_entry(text, "note", today=late, words="late"))
        with self.assertRaisesRegex(L.Refused, "naive"):
            L.edit_entry(text, "note", today=naive, words="x")
        with self.assertRaisesRegex(L.Refused, "naive"):
            L.entry_text("TD-1", "t", {"Priority": "Low"}, {},
                         filed={"today": naive, "who": "a", "session": "s", "words": "w"})


    def test_an_id_argument_holds_nothing_after_its_number(self):
        text = (self.EDIT / "reordered.md").read_text(encoding="utf-8")
        cases: tuple[tuple[str, dict[str, Any]], ...] = (
            ("renumber", {"new": "TD-10\n"}), ("rename_ref", {"old": "TD-12", "new": "TD-8\n"}),
            ("archive", {"why": "x", "superseded_by": "TD-9\n", "today": "2026-02-01"}))
        for action, args in cases:
            with self.subTest(action), self.assertRaises(L.Refused):
                L.edit_entry(text, action, **args)

    def test_a_parent_archived_ahead_of_its_parts_is_an_error_no_edit_demotes(self):
        led = _entry(1) + _entry(2, "Low", "**Part of:** TD-001") + _entry(3, "Low", "**Part of:** TD-001")
        after = _entry(2, "Low", "**Part of:** TD-001") + _entry(3, "Low", "**Part of:** TD-001")
        got = [r for r in L.check(after, _entry(1), old=led, today=TODAY) if r["kind"] == "archive-open-parts"]
        self.assertEqual([(r["id"], r["level"], r["standing"]) for r in got], [("TD-001", "error", False)])
        self.assertIn("TD-002, TD-003 are still Part of it", got[0]["text"])
        # parts archived with it, or re-parented in the same edit: nothing
        self.assertFalse([r for r in L.check("", _entry(1) + after, old=led, today=TODAY) if r["kind"] == "archive-open-parts"])
        moved = _entry(2, "Low", "**Part of:** TD-004") + _entry(3) + _entry(4)
        self.assertFalse([r for r in L.check(moved, _entry(1), old=led + _entry(4), today=TODAY) if r["kind"] == "archive-open-parts"])
        self.assertFalse([r for r in L.check(after, _entry(1), today=TODAY) if r["kind"] == "archive-open-parts"])
        # deleted outright, or renumbered with its parts left pointing at the old id: the same error
        for arc, extra in (("", ""), ("", _entry(9))):
            with self.subTest(renumbered=bool(extra)):
                got = [r["id"] for r in L.check(after + extra, arc, old=led, today=TODAY) if r["kind"] == "archive-open-parts"]
                self.assertEqual(got, ["TD-001"])


class TheLog(unittest.TestCase):
    """The Log (v2.4): its shapes, its place, the writers' lines, the lifted Status notes, a gate's age."""

    ENTRY = "## TD-5: x\n\n**Priority:** Low\n**Added:** 2026-01-01\n**Status:** Open\n\n**Why:** w\n"

    def test_each_writer_shape_is_read(self):
        lines = {
            '- 2026-01-02: filed by Pat, session led-tds, while other/x#TD-3: "say "it""': ("filed", {"while": "other/x#TD-3", "words": 'say "it"'}),
            "- 2026-01-02: gate added: until 2026-03-01": ("gate-added", {"gate": "until 2026-03-01"}),
            '- 2026-01-02: gate lifted: decision (Pat) — by Pat; answer "Go"; no board item': ("gate-lifted", {"via": "answer", "suffix": "; no board item"}),
            "- 2026-01-02: gate lifted: decision (Pat) — by Kim; override: away a month": ("gate-lifted", {"via": "override", "by": "Kim"}),
            "- 2026-01-02: gate lifted: event (ac-v2-4) — by host1; pr-merged passed; ac#12": ("gate-lifted", {"via": "check", "evidence": "ac#12"}),
            "- 2026-01-02: gate lifted: until 2026-01-02 — by host1; date reached": ("gate-lifted", {"via": "date"}),
            "- 2026-01-02: gate lift skipped: TD-4 no longer carries decision (Pat)": ("gate-lift-skipped", {"id": "TD-4"}),
            '- 2026-01-02: kept waiting: decision (Pat) — by Pat; answer "Not yet"': ("kept-waiting", {"label": "Not yet"}),
            "- 2026-01-02: gate reassigned: decision (Pat) → decision (Kim) — by Pat; away": ("gate-reassigned", {"to": "decision (Kim)"}),
            "- 2026-01-02: archived: Dropped — nothing needs it": ("archived", {"word": "Dropped"}),
            "- 2026-01-02: reopened — it broke": ("reopened", {"why": "it broke"}),
            "- 2026-01-02: was: Built 2026-01-01: half": ("was", {"status": "Built 2026-01-01: half"}),
            "- 2026-01-02: reopened the thread": ("note", {}),
            "- 2026-01-02: gate lifted: by hand": ("malformed", {}),
        }
        for line, (kind, parts) in lines.items():
            with self.subTest(line):
                got = _log_line(line)
                self.assertEqual(got["kind"], kind)
                self.assertEqual({k: got[k] for k in parts}, parts)
        self.assertIsNone(L.log_line("- 2026-1-2: x"))

    def test_a_note_never_imitates_a_writer_line(self):
        for words in ("gate added: decision (Pat)", "was: Open", "reopened — no"):
            with self.subTest(words), self.assertRaises(L.Refused):
                L.edit_entry(self.ENTRY, "note", today="2026-01-03", words=words)
        lifted = L.status_notes_to_log(self.ENTRY.replace("Open", "Open 2026-01-02: was: a slip"))
        self.assertIn("- 2026-01-02: note: was: a slip\n", lifted)

    def test_edit_adds_a_missing_section_where_the_spec_says(self):
        # TD-180: after the first Why, else before Done when/Related/Log, else at the end; a Context after the Ask.
        gated = self.ENTRY.replace("**Status:** Open\n", "**Status:** Open\n**Blocked by:** decision (pat)\n")
        asked = gated + "\n**Fix:** f\n\n**Ask:** go?\n"
        got = L.edit_entry(asked, "edit", section="Context", words="c")
        self.assertTrue(got.endswith("**Why:** w\n\n**Fix:** f\n\n**Ask:** go?\n\n**Context:** c\n"), got)
        got = L.edit_entry(gated + "\n**Fix:** f\n", "edit", section="Context", words="c")  # no Ask: after the Why
        self.assertTrue(got.endswith("**Why:** w\n\n**Context:** c\n\n**Fix:** f\n"), got)
        got = L.edit_entry(self.ENTRY, "edit", section="Fix", words="f")
        self.assertTrue(got.endswith("**Why:** w\n\n**Fix:** f\n"), got)

    def test_the_writers_refuse_a_log_that_is_not_last_and_insert_before_it(self):
        text = L.edit_entry(self.ENTRY, "note", today="2026-01-03", words="one")
        self.assertTrue(L.edit_entry(text, "edit", section="Done when", words="d").endswith("- 2026-01-03: one\n"))
        stray = text + "\n**After:** a section below the Log\n"
        self.assertEqual([k for k, _ in L.log_problems(stray)], ["log-not-last"])
        cases: tuple[tuple[str, dict[str, Any]], ...] = (
            ("note", {"words": "two"}), ("reopen", {"why": "w"}), ("archive", {"why": "w"}))
        for action, args in cases:
            with self.subTest(action), self.assertRaises(L.Refused):
                L.edit_entry(stray, action, today="2026-01-04", **args)
        with self.assertRaises(L.Refused):
            L.edit_entry(text, "edit", section="Log", words="- 2026-01-01: rewritten")

    def test_check_flags_a_log_out_of_place_or_shape_and_only_where_the_entry_changed(self):
        good = L.edit_entry(self.ENTRY, "note", today="2026-01-03", words="one")
        bad = good + "- 2026-01-04 no colon\n\n**After:** x\n"
        kinds = sorted(r["kind"] for r in L.check(bad, "", today=TODAY) if r["field"] == "log")
        self.assertEqual(kinds, ["log-line", "log-not-last"])
        self.assertTrue(all(r["standing"] for r in L.check(bad, "", old=bad, today=TODAY) if r["field"] == "log"))
        self.assertTrue(all(r["level"] == "error" for r in L.check(bad, "", old=good, today=TODAY) if r["field"] == "log"))
        self.assertFalse([r for r in L.check(good, "", today=TODAY) if r["field"] == "log"])

    def test_words_after_a_bare_period_are_a_tail(self):
        # TD-242: the period ends the word, as SPEC *The Log* reads it, and stays in the head.
        text = "## TD-6: x\n\n**Added:** 2026-01-02\n**Status:** Resolved. Shipped it\n\n**Why:** w\n"
        lifted = L.status_notes_to_log(text)
        self.assertIn("**Status:** Resolved.\n", lifted)
        self.assertTrue(lifted.endswith("**Log:**\n- 2026-01-02: Shipped it\n"), lifted)
        self.assertEqual(L.status_notes_to_log(lifted), lifted)
        archived = L.edit_entry(text, "archive", today="2026-02-01", why="done")
        self.assertIn("- 2026-01-02: Shipped it\n", archived)
        self.assertNotIn("was:", archived)

    def test_a_status_lifts_only_from_a_word_its_end_a_colon_or_its_date_follow(self):
        for status in ("In progress: x", "Open, held", "Open; held", "**Open** x", "Openly x", "Open x",
                       "Resolved 2026-01-05.", "Open 2026-01-01T10:00", "Open 2026-01-01 by TD-9. x",
                       "Open.held", "Open.. held", "Resolved. 2026-01-05, held", "Resolved.",
                       "Resolved by hand", "Resolved. by hand", "Resolved. 2026-01-05 by hand",
                       "Open. by TD-9, held"):
            with self.subTest(status):
                text = self.ENTRY.replace("**Status:** Open", f"**Status:** {status}")
                self.assertEqual(L.status_notes_to_log(text), text)
        text = "## TD-6: x\n\n**Status:** Resolved: built\n\n**Why:** w\n\n**Resolved:** 2026-01-07 (PR #3)\n"
        self.assertIn("- 2026-01-07: built\n", L.edit_entry(text, "reopen", today="2026-02-01", why="again"))
        held = "## TD-6: x\n\n**Status:** Resolved: built\n**Resolved:** 2026-01-07 (PR #3)\n\n**Why:** w\n"  # v3.0:
        self.assertIn("- 2026-02-01: was: Resolved: built\n",  # a header Resolved is not read for its date (D6)
                      L.edit_entry(held, "reopen", today="2026-02-01", why="again"))

    def test_a_bare_head_status_is_dropped_on_archive_and_reopen(self):  # TD-174: nothing to keep, no was: line
        done = "## TD-6: x\n\n**Status:** Resolved 2026-01-05\n\n**Why:** w\n\n**Resolved:** 2026-01-05 (PR #3)\n"
        out = L.edit_entry(done, "reopen", today="2026-02-01", why="again")
        self.assertNotIn("was:", out)
        self.assertIn("- 2026-02-01: reopened — again\n", out)
        held = self.ENTRY.replace("**Status:** Open", "**Status:** Open 2026-01-05 by TD-9")
        out = L.edit_entry(held, "archive", today="2026-02-01", why="done", pr=7)
        self.assertNotIn("was:", out)
        self.assertNotIn("by TD-9", out)

    def test_a_gates_age(self):
        text = self.ENTRY.replace("**Status:** Open", "**Status:** Open\n**Blocked by:** decision (Pat)")
        self.assertEqual(L.gate_age(text, "decision (Pat)"), date(2026, 1, 1))  # no Log: Added
        text = L.edit_entry(text, "note", today="2026-01-03", words="looked")
        self.assertEqual(L.gate_age(text, "decision (Pat)"), date(2026, 1, 3))  # the first Log line
        text = text.replace("- 2026-01-03: looked", "- 2026-01-03: looked\n- 2026-01-09: kept waiting: decision (pat) — by Pat; answer \"Later\"")
        self.assertEqual(L.gate_age(text, "decision (Pat)"), date(2026, 1, 9))
        self.assertEqual(L.gate_age(text, "until 2026-05-01"), date(2026, 1, 3))

    def test_a_log_date_that_is_no_day_is_flagged(self):  # v4.0 (TD-267): an error where the edit changed the entry
        old = L.edit_entry(self.ENTRY, "note", today="2026-01-03", words="looked")
        new = old.replace("- 2026-01-03: looked", "- 2026-02-30: looked")
        self.assertEqual(L.log_problems(old), [])

        def flags(was):
            return [(r["level"], r["standing"]) for r in L.check("# L\n\n" + new, "", old="# L\n\n" + was,
                                                                  today="2026-01-20") if r["kind"] == "log-line"]
        self.assertEqual(flags(old), [("error", False)])
        self.assertEqual(flags(new), [("info", True)])

    def test_gate_added_of_an_unreadable_log_is_none(self):  # v2.5: no day to count from, and check() goes on
        two = ("## TD-084: Two Logs\n\n**Priority:** Low\n**Blocked by:** event (x)\n\n**Why:** w\n\n"
               "**Event (x):** the next record.\ncheck: host-log s \"x\"\n\n**Log:**\n- 2026-01-02: gate added: event (x)"
               "\n\n**Log:**\n- 2026-01-03: a note\n")
        self.assertIsNone(L.gate_added(two, "event (x)"))
        kinds = [r["kind"] for r in L.check("# L\n\n" + two, "", today="2026-01-20")]
        self.assertIn("event-undated", kinds)
        self.assertIn("log-not-last", kinds)
        bad = two.replace("\n\n**Log:**\n- 2026-01-03: a note\n", "\n").replace("2026-01-02: gate", "2026-02-30: gate")
        self.assertIsNone(L.gate_added(bad, "event (x)"))  # no day, never a ValueError
        self.assertIn("event-undated", [r["kind"] for r in L.check("# L\n\n" + bad, "", old="", today="2026-01-20")])
        again = bad.replace("- 2026-02-30: gate", "- 2026-01-02: gate added: event (x)\n- 2026-02-30: gate")  # TD-325
        self.assertIsNone(L.gate_added(again, "event (x)"))  # never the earlier line's day, which gate_age() gives
        self.assertEqual(L.gate_age(again, "event (x)"), date(2026, 1, 2))
        self.assertIn("event-undated", [r["kind"] for r in L.check("# L\n\n" + again, "", old="", today="2026-03-20")])

    def test_a_commented_log_line_reads_as_check_reads_it(self):  # TD-274: comments dropped, as check() drops them
        text = ("## TD-085: A hidden later line\n\n**Priority:** Low\n**Added:** 2025-12-01\n**Status:** Open\n"
                "**Blocked by:** event (x)\n\n**Why:** w\n\n**Event (x):** the next record.\ncheck: host-log s \"x\"\n\n"
                "**Log:**\n- 2026-01-01: gate added: event (x)\n<!--\n- 2026-06-01: gate added: event (x)\n-->\n")
        bare = L.COMMENT_RE.sub("", text)
        for fn in (L.gate_added, L.gate_age):
            self.assertEqual(fn(text, "event (x)"), date(2026, 1, 1))
            self.assertEqual(fn(text, "event (x)"), fn(bare, "event (x)"))
        self.assertEqual(L.log_lines(text), L.log_lines(bare))
        self.assertEqual(L.log_problems(text), [])
        self.assertNotIn("log-line", [r["kind"] for r in L.check("# L\n\n" + text, "", old="", today="2026-01-20")])

    def test_every_writer_of_a_log_line_refuses_a_comment_in_its_words(self):  # TD-274, TD-344
        text = ("## TD-086: Words with a comment\n\n**Priority:** Low\n**Added:** 2026-01-01\n**Status:** Open\n"
                "**Blocked by:** decision (ann)\n\n**Why:** w\n\n**Log:**\n- 2026-01-01: gate added: decision (ann)\n")
        words, day = "moved <!-- hm --> on", "2026-01-20"
        for run in (lambda w: L.reassign_gate(text, "ann", "bob", by="ann", why=w, today=day),
                    lambda w: L.lift_gate(text, "decision (ann)", "ann", override=w, today=day)):
            with self.assertRaisesRegex(L.Refused, "hold an HTML comment"):
                run(words)
            self.assertIn("moved --> on", L.log_lines(run("moved --> on"))[-1]["text"])  # half a comment is words
        for action, key in (("note", "words"), ("archive", "why"), ("reopen", "why")):
            with self.assertRaisesRegex(L.Refused, "hold an HTML comment"):
                said: dict[str, Any] = {key: words}
                L.edit_entry(text, action, today=day, **said)
        with self.assertRaisesRegex(L.Refused, "hold an HTML comment"):
            L.entry_text("TD-087", "t", {"Status": "Open"}, [("Why", "w")],
                         filed={"today": day, "who": "ann", "session": "s", "words": words})
        # a comment the entry already holds is not the caller's words: its Status note is lifted as it is
        held = text.replace("**Status:** Open", "**Status:** Open 2026-01-02: " + words)
        self.assertIn(words, L.edit_entry(held, "note", words="seen", today=day))

    def test_a_changed_wait_is_dated_anew_only_as_the_spec_says(self):  # TD-304: event-undated's (a), (b) and (c)
        def undated(old_log, new_log):
            def ledger(words, log):
                lines = "".join(f"- {line}\n" for line in log)
                return ("# L\n\n## TD-5: x\n\n**Priority:** Low\n**Added:** 2026-01-01\n**Status:** Open\n"
                        "**Blocked by:** event (x), event (y)\n\n**Why:** w\n\n"
                        f"**Event (x):** the next record.\ncheck: host-log s \"{words}\"\n\n"
                        "**Event (y):** it merges.\ncheck: pr-merged acme/tools#1\n" + (f"\n**Log:**\n{lines}" if log else ""))
            return [(r["level"], r["standing"]) for r in L.check(ledger("after", new_log), "", today="2026-01-20",
                    old=ledger("before", old_log)) if r["kind"] == "event-undated"]

        def x(day):
            return f"{day}: gate added: event (x)"

        def y(day):
            return f"{day}: gate added: event (y)"
        first, later = x("2026-01-05"), "2026-02-10: a note dated after today"
        for what, old, new, dated in (
                ("(a) a line added after the old one", [first], [first, x("2026-01-20")], True),
                ("(a) no line added", [first], [first], False),
                ("(a) no line added, the old one dated today", [x("2026-01-20")], [x("2026-01-20")], False),
                ("(a) the old line rewritten, none added", [first], [x("2026-01-20")], False),
                ("(a) the old line rewritten, one added", [first], [x("2026-01-06"), x("2026-01-20")], False),
                ("(a) only another gate's line added", [first], [first, y("2026-01-20")], False),
                ("(a) another gate's line removed, one of its own added", [y("2026-01-04"), first], [first, x("2026-01-20")], True),
                ("(b) on the old Log's latest date", [first, "2026-01-10: n"], [first, "2026-01-10: n", x("2026-01-10")], True),
                ("(b) before the old Log's latest date", [first, "2026-01-10: n"], [first, "2026-01-10: n", x("2026-01-09")], False),
                ("(b) after today", [first], [first, x("2026-01-21")], False),
                ("(b) today, the old Log dated after it", [first, later], [first, later, x("2026-01-20")], True),
                ("(b) before today, the old Log dated after it", [first, later], [first, later, x("2026-01-19")], False),
                ("(b) no old Log: on the Added date", [], [x("2026-01-01")], True),
                ("(b) no old Log: before the Added date", [], [x("2025-12-31")], False),
                ("(c) after the old line, before today", [first], [first, x("2026-01-06")], True),
                ("(c) the old line's day, not today", [first], [first, first], False),
                ("(c) added and changed today", [x("2026-01-20")], [x("2026-01-20"), x("2026-01-20")], True)):
            with self.subTest(what):
                self.assertEqual(undated(old, new), [] if dated else [("error", False)])


class Retitle(unittest.TestCase):  # v2.8 (TD-068 B1): what the fixtures do not show on their own
    ENTRY = "## TD-7: Old\n\n**Priority:** Low\n**Status:** Open\n**Blocked by:** until 2026-03-01\n\n**Why:** w\n"

    def test_retitled_is_not_a_line_a_gate_ages_from(self):
        self.assertNotIn("retitled", L.LOG_AGE_KINDS)
        out = L.edit_entry(self.ENTRY, "set", title="New", today="2026-01-20")
        self.assertEqual(_log_line(out.splitlines()[-1])["kind"], "retitled")
        self.assertEqual(L.gate_added(out, "until 2026-03-01"), None)

    def test_the_docs_of_today_name_the_retitle(self):  # TD-291: a retitle needs today as a new gate does
        with self.assertRaisesRegex(L.Refused, "set retitles the entry, which the Log dates — pass today"):
            L.edit_entry(self.ENTRY, "set", title="New")
        doc = " ".join(_doc(L.edit_entry).split())
        self.assertIn("which require it only to date a gate or a retitle:", doc)
        self.assertIn("set changing the title", doc)
        source = (ROOT / "ledgerboard" / "__init__.py").read_text(encoding="utf-8")
        line = next(t for t in source.splitlines() if t.startswith("_TODAY_ACTIONS ="))
        self.assertIn("only to date a gate or a retitle", line)

    def test_each_refusal_names_the_verb_to_use(self):
        stray = self.ENTRY + "\n**Status:** a stray\n"
        nohdr = self.ENTRY.replace("**Status:** Open\n", "") + "\n**Status:** Open\n"
        for call, verb in ((lambda: L.edit_entry(self.ENTRY, "edit", section="Title", words="x"), "set --title"),
                           (lambda: L.edit_entry(self.ENTRY, "edit", section="Type", words="x"), "use set"),
                           (lambda: L.edit_entry(self.ENTRY, "set", fields={"Title": "x"}), "set --title"),
                           (lambda: L.edit_entry(nohdr, "edit", section="Status", remove=True), "set Status first"),
                           (lambda: L.entry_text("TD-8", "t", {"Priority": "Low"}, [("Why", "w"), ("Title", "x")]),
                            "set --title")):
            with self.assertRaises(L.Refused) as e:
                call()
            self.assertIn(verb, str(e.exception))
        self.assertNotIn("**Status:** a stray", L.edit_entry(stray, "edit", section="Status", remove=True))

    def test_a_name_below_the_header_reads_as_the_header_reads_it(self):
        # TD-268: whatever spelling the header takes for one of the four names, the body takes too, and no other
        for key in ("priority", "type", "blocked by", "part of"):
            words = key.split()
            names = {sep.join(f(w) for w in words) + end for sep in (" ", "  ", "-", "_", " - ", "\t", "", ".")
                     for f in (str.lower, str.upper, str.title) for end in ("", " ", "-", "s")}
            for name in sorted(names):
                line = f"**{name}:** High"
                head = L.entries(f"## TD-9: t\n\n{line}\n\n**Why:** w\n")[0]
                body = L.entries(f"## TD-9: t\n\n**Status:** Open\n\n**Why:** w\n\n{line}\n")[0]
                with self.subTest(name=name):
                    self.assertEqual(body["fields"].get(key), head["fields"].get(key))
                    self.assertEqual(body["below"], [key] if key in head["fields"] else [])

    def test_no_line_below_the_header_lets_go_of_a_blocker(self):
        # TD-268: whatever a second Blocked by line below the header says, and however each is spelled, the decision holds
        names = ("Blocked by", "blocked by", "Blocked-by", "BLOCKED_BY")
        for first in names:
            for second in names:
                for other in ("", "TD-2", "decision (Pat)", "decision (Sam)", "TD-2,"):
                    for a, b in ((other, "decision (Pat)"), ("decision (Pat)", other)):
                        for nl in ("\n", "\r\n"):
                            text = (f"## TD-9: t\n\n**Priority:** High\n\n**Why:** w\n\n**{first}:** {a}\n\n"
                                    f"**{second}:** {b}\n").replace("\n", nl)
                            with self.subTest(first=first, second=second, a=a, b=b, nl=nl):
                                got = L.parse_gates(L.entries(text)[0]["blocked_raw"])
                                self.assertIn("Pat", got["decisions"])
                                self.assertEqual(got["bad"], [])

    def test_a_blank_header_line_hides_nothing_below_it(self):
        # TD-322: an entry whose header leaves one of the four names blank reads as one whose header lacks it
        four = (("Priority", "High"), ("Type", "feature"), ("Blocked by", "decision (Pat)"), ("Part of", "TD-2"))
        for (key, value), title, blank, nl in itertools.product(four, (" t", ""), ("", "  ", " <!-- fill in -->"), ("\n", "\r\n")):
            for name in (key, key.lower(), key.upper().replace(" ", "_")):
                text = (f"## TD-9:{title}\n\n**Status:** Open\n**Added:** 2026-01-01\n**{name}:**{blank}\n\n**Why:** w\n\n"
                        f"**{key}:** {value}\n").replace("\n", nl)
                lacks = text.replace(f"**{name}:**{blank}{nl}", "", 1)
                with self.subTest(name=name, title=title, blank=blank, nl=nl):
                    got = L.entries(text)[0]
                    self.assertEqual(got, L.entries(lacks)[0])
                    self.assertEqual(got["below"], [key.lower()])
                    with self.assertRaises(L.Refused):
                        L.canonical(text)

    def test_a_blank_line_below_a_header_that_lacks_the_field_is_not_the_field(self):
        # TD-340: each of the four is a misplaced section, and the entry stays editable
        names = ("Priority", "Type", "Blocked by", "Part of")
        for key, title, blank, nl in itertools.product(names, (" t", ""), ("", "  ", " <!-- fill in -->"), ("\n", "\r\n")):
            for name in (key, key.upper().replace(" ", "_")):
                lacks = f"## TD-9:{title}\n\n**Status:** Open\n**Added:** 2026-01-01\n\n**Why:** w\n".replace("\n", nl)
                text = lacks + f"\n**{name}:**{blank}\n\nwords after it\n".replace("\n", nl)
                with self.subTest(name=name, title=title, blank=blank, nl=nl):
                    got = L.entries(text)[0]
                    self.assertEqual(got, L.entries(lacks)[0])
                    L.canonical(text)
                    kinds = [(r["kind"], r["field"]) for r in L.check(text, "", old="", today=TODAY)]
                    self.assertIn(("misplaced-name", key.lower()), kinds)
                    self.assertNotIn(("below-header", key.lower()), kinds)

    def test_a_repeated_header_field_loses_no_line_that_says_something(self):
        # TD-323: a blank line of a name, above or below in the header, hides no other, and the repeat is flagged
        values = (("Priority", "High"), ("Type", "feature"), ("Blocked by", "decision (Pat)"), ("Part of", "TD-2"),
                  ("Status", "Open"), ("Owner", "pat"))
        for (key, value), title, blank, nl in itertools.product(values, (" t", ""), ("", "  ", " <!-- fill in -->"),
                                                                ("\n", "\r\n")):
            for first, second in ((blank, " " + value), (" " + value, blank)):
                text = (f"## TD-9:{title}\n\n**Added:** 2026-01-01\n**{key}:**{first}\n"
                        f"**{key.upper().replace(' ', '_')}:**{second}\n\n**Why:** w\n").replace("\n", nl)
                with self.subTest(key=key, title=title, first=first, second=second, nl=nl):
                    got = L.entries(text)[0]
                    self.assertEqual(got["fields"][key.lower()].strip(), value)
                    self.assertEqual((got["repeated"], got["below"]), ([key.lower()], []))
                    flags = [r for r in L.check(text, "", old="", today=TODAY) if r["kind"] == "repeated-field"]
                    self.assertEqual([(r["level"], r["id"], r["field"]) for r in flags], [("info", "TD-9", key.lower())])
                    with self.assertRaises(L.Refused):
                        L.canonical(text)

    def test_prose_under_a_title_is_not_passed_over_for_repeats(self):
        # TD-331: only a heading with no title passes over its first paragraph, so these lines are in no header
        for nl in ("\n", "\r\n"):
            text = "## TD-9: t\n\nProse.\n\n**Priority:** High\n**Priority:** Low\n".replace("\n", nl)
            with self.subTest(nl=nl):
                self.assertEqual(L.entries(text)[0]["repeated"], [])
                self.assertNotIn("repeated-field", {r["kind"] for r in L.check(text, "", old="", today=TODAY)})

    def test_joined_blocked_by_lines_carry_no_line_ending(self):
        # TD-331: the header's Blocked by lines join into one value, a CRLF file's as an LF file's
        for title, nl in itertools.product((" t", ""), ("\n", "\r\n")):
            text = f"## TD-9:{title}\n\n**Blocked by:** TD-2\n**Blocked by:** TD-3\n\n**Why:** w\n".replace("\n", nl)
            with self.subTest(title=title, nl=nl):
                got = L.entries(text)[0]
                self.assertEqual((got["fields"]["blocked by"], got["blocked_raw"]), ("TD-2, TD-3", "TD-2, TD-3"))

    def test_a_blocker_in_the_header_lets_go_of_none_below_a_blank_line(self):
        # TD-323, PR #580's review: the header's other line, an archived blocker, once hid the decision below it
        arc = "## TD-1: a\n\n**Status:** Resolved 2026-01-02\n"
        blanks = ("", "  ", " <!-- fill in -->")
        for title, blank, name, nl in itertools.product((" t", ""), blanks, ("Blocked by", "blocked-by"), ("\n", "\r\n")):
            for lines in itertools.permutations((blank, " TD-1", " until 2026-01-03")):
                head = "".join(f"**Blocked by:**{v}\n" for v in lines)
                text = (f"## TD-9:{title}\n\n**Priority:** High\n**Status:** Open\n{head}\n**Why:** w\n\n"
                        f"**{name}:** decision (Pat)\n\n**Blocked by:** TD-1\n\n**Ask:** a?\n").replace("\n", nl)
                with self.subTest(title=title, lines=lines, name=name, nl=nl):
                    got = L.entries(text)[0]
                    gates = L.parse_gates(got["blocked_raw"])
                    self.assertEqual((gates["ids"], gates["decisions"], gates["until"], gates["bad"]),
                                     (["TD-1"], ["Pat"], ["2026-01-03"], []))
                    self.assertEqual((got["below"], got["repeated"]), (["blocked by"], ["blocked by"]))
                    self.assertEqual(L.pickable(text, arc, today=TODAY)["pickable"], [])
                    kinds = {r["kind"] for r in L.check(text, arc, today=TODAY) if r["field"] == "blocked by"}
                    self.assertLessEqual({"below-header", "repeated-field"}, kinds)
                    self.assertNotIn("misplaced-name", kinds)
                    with self.assertRaises(L.Refused):
                        L.canonical(text)

    def test_which_of_two_status_lines_holds_under_a_heading_with_no_title(self):
        # TD-330: each adjacent pair of SPEC's order, the winner written first and second, in the header block and
        # below it; a blank line says nothing, so it beats no line that says something
        order = ("Dropped 2026-01-02", "Xyzzy 2026-01-02", "Superseded 2026-01-02 by TD-2", "Resolved 2026-01-01", "")
        shapes = {"header": "**Status:** {a}\n**Status:** {b}\n\n**Why:** w\n",
                  "below": "**Priority:** Low\n\n**Why:** w\n\n**Status:** {a}\n\n**Status:** {b}\n"}
        pairs = [*zip(order, order[1:], strict=False), (order[-2], "\u00a0")]  # TD-369: a no-break space alone says nothing either
        for (winner, loser), (where, shape), nl in itertools.product(pairs, shapes.items(), ("\n", "\r\n")):
            for a, b in ((winner, loser), (loser, winner)):
                text = ("## TD-9:\n\n" + shape.format(a=a, b=b)).replace("\n", nl)
                with self.subTest(where=where, a=a, b=b, nl=nl):
                    self.assertEqual(L.entries(text)[0]["fields"]["status"].strip(), winner)

    def test_a_header_title_on_a_fields_ledger_is_misplaced_not_undeclared(self):
        led = "# Ledger\n\nFields: Owner = a | b\n\n" + self.ENTRY.replace("**Status:** Open\n", "**Status:** Open\n**Title:** x\n")
        kinds = [(r["kind"], r["field"]) for r in L.check(led, "", today=TODAY)]
        self.assertIn(("misplaced-name", "title"), kinds)
        self.assertNotIn(("undeclared-field", "title"), kinds)

    def test_declared_fields_is_edits_alone(self):
        cases: tuple[tuple[str, dict[str, Any]], ...] = (
            ("set", {"fields": {"Priority": "High"}}), ("note", {"words": "w", "today": "2026-01-20"}))
        for action, kw in cases:
            with self.assertRaises(L.Refused):
                L.edit_entry(self.ENTRY, action, declared_fields=["area"], **kw)


class NextId(unittest.TestCase):
    """v2.4: the counter's takes judged (SPEC *The next id*)."""

    def test_no_failure_or_warning_prints_a_nonce(self):
        spec = json.loads((ROOT / "fixtures" / "ids" / "cases.json").read_text(encoding="utf-8"))
        nonces = {t["take"] for c in spec["judge_takes"] for t in c["takes"]}
        for c in spec["judge_takes"]:
            for kind, text in sum(L.judge_takes(c["new"], c["takes"], c["entries"], c["branch"], "main"), []):
                with self.subTest(case=c["name"], kind=kind):
                    self.assertFalse([n for n in nonces if n in text], text)

    def test_a_take_read_back_from_the_writers_shape(self):
        got = L.parse_take("TD-007..TD-009 [skip ci]", "by: kim\nbranch: td7\ntake: " + "ab" * 16 + "\n")
        self.assertEqual(got, {"ids": [7, 8, 9], "by": "kim", "branch": "td7", "take": "ab" * 16})


class GateSweep(unittest.TestCase):  # v2.4: odd inputs the fixtures do not carry (ledgerboard TD-031)
    LEDGER = ("# Ledger\n\nLedgerboard: 2\n\n## TD-301: An event\n\n**Priority:** Low\n**Added:** 2026-08-01\n"
              "**Status:** Open\n**Blocked by:** event (x-ready), decision (pat)\n\n**Ask:** Go ahead?\n")
    BOARDS = [("git@example.com:Acme/Own.git", "own", v2board("People: kim\n\n")),
              ("git@example.com:acme/other.git", "other", v2board("People: pat\n\n"))]

    def run_sweep(self, results: dict, today_local: "date | str" = "2026-11-03") -> dict:
        return L.sweep([self.LEDGER], self.BOARDS, results, "2026-11-03", today_local, repo="acme/own")

    def test_an_empty_result_is_no_outcome(self):
        got = self.run_sweep({("TD-301", "x-ready"): ()})
        self.assertNotIn("example.com/acme/own", got["to_file"])
        self.assertEqual(got["lifts"], [])

    def test_today_local_may_be_a_datetime(self):
        a = self.run_sweep({}, datetime(2026, 11, 3, 23, 30, tzinfo=timezone(timedelta(hours=-7))))
        self.assertEqual(a, self.run_sweep({}))

    def test_a_ref_on_another_board_writes_the_repo_lowercased(self):
        got = L.sweep([self.LEDGER], self.BOARDS, {}, "2026-11-03", "2026-11-03", repo="Acme/Own")
        self.assertEqual([i["context"] for i in got["to_file"]["example.com/acme/other"]],
                         ["acme/own#TD-301 decision (pat)"])


class CoversClosedOnADirBoard(unittest.TestCase):  # TD-281: SPEC *Reading a board*'s one rule for a closed v3 item
    ENTRY = ("## TD-301: An entry\n\n**Priority:** Low\n**Added:** 2026-08-01\n**Status:** Open\n"
             "**Blocked by:** decision (pat)\n\n**Ask:** Go ahead?\n")
    README = "# Needs the user\n\nLedgerboard: 3\nPeople: pat\n"

    def states(self, path_of):
        item = L.item_file("Go ahead?", "2026-11-10", "2026-11-01", None, None, "TD-301 decision (pat)",
                           kind="decide", answers=["Go", "Not yet"],
                           detail={"context": "c.", "question": "q?", "recommended": "Go"})
        iid = L.item_id("2026-11-01", "abcd1234")
        out = {}
        for closed in (False, True):
            text = L.edit_item(item, "done", why="moot", today=date(2026, 11, 2)) if closed else item
            files = {"b/README.md": self.README, f"b/{path_of(iid, closed)}": text}
            board = L.load_board("b", L._tree_ls(files), files.get)
            out[closed] = [s for _, _, s in L.covers(self.ENTRY, "decision (pat)",
                                                     [("git@example.com:acme/own.git", "own", board)], "acme/own")]
        return out

    def test_a_closed_file_under_archive_is_closed(self):
        self.assertEqual(self.states(lambda i, c: L.item_path(i, "2026-11-02" if c else None)),
                         {False: ["open"], True: ["closed"]})

    def test_a_closed_file_outside_archive_is_closed(self):
        self.assertEqual(self.states(lambda i, c: L.item_path(i)), {False: ["open"], True: ["closed"]})

    def test_every_statement_of_the_rule_names_both(self):
        spec = spec_text()
        for words in ("On a v3 board a closed item\nis a file under `archive/`, or a file outside it that carries a "
                      "`Closed:`",
                      "on a v3 board, its file under `archive/` or carrying a `Closed:`\noutside it",
                      "lies under `archive/`, or lies outside it and carries a `Closed:` in its form"):
            with self.subTest(words=words):
                self.assertIn(words, spec)
        self.assertIn("`archive/` or carrying a ``Closed:`` outside it", _doc(L.covers))


class VersionsNameTheMove(unittest.TestCase):  # TD-455: what a consumer acts on when a repo moves
    def test_versions_names_the_move_putting_it_back_and_its_merge_check(self):
        spec = spec_text()
        versions = spec[spec.index("\n## Versions\n"):spec.index("\n## Appendix: grammar\n")]
        kinds = ["tripwire-applied", "tripwire-found", "tripwire-road", "tripwire-covered", "tripwire-move",
                 "tripwire-unanswered", "gate-no-sentence", "gate-no-lift", "gate-person-unknown", "gate-second",
                 "move-back", "move-from", "move-board", "move-board-line", "move-log", "move-behind"]
        names = ["take-board", "move_preamble()", "Moved from:", "Asks again:", "--put-back", "moved_since()",
                 "moved_behind()", "tripwire()", "uncovered_decisions()", *kinds]
        self.assertEqual([n for n in names if f"`{n}" not in versions and f" {n}`" not in versions], [])


class VersionsNameOnlyTakeableReleases(unittest.TestCase):  # TD-285: v3.1 was never tagged; v3.2 carries it
    NEVER_TAGGED = {"3.1"}

    def versions(self):
        spec = spec_text()
        return spec[spec.index("\n## Versions\n"):spec.index("\n## Appendix: grammar\n")]

    def test_a_release_never_tagged_leads_no_paragraph_but_the_one_saying_so(self):
        leads = re.findall(r"^\*\*v(\d+\.\d+)('s)? ([^*]*)\*\*", self.versions(), re.M)
        for v, _, words in leads:
            if v in self.NEVER_TAGGED:
                with self.subTest(v=v):
                    self.assertEqual(words, "was never tagged:")
        self.assertIn("3.1", [v for v, _, _ in leads])
        self.assertNotIn("when it takes\nv3.1", self.versions())

    def test_v3_2_says_what_it_changes_over_v3_0(self):
        text = self.versions()
        self.assertIn("**v3.2 adds `decision-missing`**", text)
        self.assertIn("What v3.2 changes over v3.0 is `decision-missing`", text)
        self.assertNotIn("and no existing function's output\nchanges", text)


class UnliftedAnswer(unittest.TestCase):  # v2.7 (TD-056): a lifting answer closed with no lift; odd inputs
    BOARD = "People: pat\n\n"
    ANSWER = ("- [x] decide 2026-10-02 (n/a) — Go? Context: TD-{n} {gate}. Due: 2026-11-10. Answers: Go | Not yet. "
              "Decided: Go (by pat) (2026-10-25). Closed: 2026-10-25 — lifted.\n")

    def entry(self, n, gate="decision (pat)", log=""):
        return (f"## TD-{n}: An entry\n\n**Priority:** Low\n**Added:** 2026-09-01\n**Status:** Open\n"
                f"**Blocked by:** {gate}\n" + (f"\n**Log:**\n{log}" if log else ""))

    def run_sweep(self, ledger, board):
        got = L.sweep(["# Ledger\n\nLedgerboard: 2\n\n" + ledger], [("git@example.com:acme/own.git", "own", v2board(board))],
                      {}, "2026-11-03", "2026-11-03", repo="acme/own")
        return [(i["kind"], i["context"]) for i in got["to_file"].get("example.com/acme/own", [])], got["to_close"]

    def test_a_log_date_that_is_no_day_is_not_counted(self):
        log = "- 2026-02-30: gate lifted: decision (pat) — by pat; answer \"Go\"\n"
        filed, _ = self.run_sweep(self.entry(1, log=log), self.BOARD + self.ANSWER.format(n=1, gate="decision (pat)"))
        self.assertEqual(filed, [("act", "TD-1 decision (pat) lift")])

    def test_the_gate_in_another_case_is_one_question(self):
        filed, _ = self.run_sweep(self.entry(1, gate="decision (PAT)"),
                                  self.BOARD + self.ANSWER.format(n=1, gate="decision (pat)"))
        self.assertEqual(filed, [("act", "TD-1 decision (pat) lift")])

    def test_an_act_whose_head_has_no_date_never_blocks_a_filing(self):
        act = ("- [x] act (n/a) — decision (pat) on TD-1 was answered with a lift on 2026-10-25 but still stands on "
               "TD-1: lift it. Context: TD-1 decision (pat) lift. Due: 2026-11-10. Closed: 2026-10-27 — left.\n")
        filed, _ = self.run_sweep(self.entry(1), self.BOARD + self.ANSWER.format(n=1, gate="decision (pat)") + act)
        self.assertEqual(filed, [("act", "TD-1 decision (pat) lift")])

    def test_an_answer_for_an_unknown_entry_owes_nothing(self):
        filed, _ = self.run_sweep(self.entry(1), self.BOARD + self.ANSWER.format(n=9, gate="decision (pat)"))
        self.assertEqual(filed, [("decide", "TD-1 decision (pat)")])

    def test_the_act_carries_its_detail(self):
        got = L.sweep(["# Ledger\n\nLedgerboard: 2\n\n" + self.entry(1)],
                      [("git@example.com:acme/own.git", "own",
                        v2board(self.BOARD + self.ANSWER.format(n=1, gate="decision (pat)")))],
                      {}, "2026-11-03", "2026-11-03", repo="acme/own")
        act = got["to_file"]["example.com/acme/own"][0]
        self.assertEqual(act["text"], "decision (pat) on TD-1 was answered with a lift on 2026-10-25 but still stands "
                                      "on TD-1: lift it.")
        self.assertEqual(act["detail"]["question"], "Lift the gate by hand, or ask the question again?")
        text = L.item_file(act["text"], "2026-11-10", "2026-11-03", "sweep", None, act["context"], kind="act",
                           detail=act["detail"])
        item = L.parse_item(text)
        assert item is not None
        self.assertEqual(L._sweep_head(item.words), "unlifted")


class SweepNearItems(unittest.TestCase):  # v3.6 (TD-152 D1): what the sweep's near fixtures do not carry
    LEDGER = ("# Ledger\n\nLedgerboard: 2\n\n## TD-5: The widget waits\n\n**Priority:** Medium\n"
              "**Added:** 2026-10-01\n**Status:** Open\n**Blocked by:** decision (pat)\n\n**Ask:** Ship it?\n\n"
              "## TD-6: The gadget waits\n\n**Priority:** Medium\n**Added:** 2026-10-01\n**Status:** Open\n"
              "**Blocked by:** decision (pat)\n\n**Ask:** Ship that?\n")
    HEAD = "# Needs the user\n\nKinds: decide | act | look | watch | fyi\nPeople: pat\n\n"
    OWN = "git@example.com:acme/own.git"

    def swept(self, board, *more):
        return L.sweep([self.LEDGER], [(self.OWN, "own", v2board(self.HEAD + board)), *more], {}, "2026-11-03",
                       "2026-11-03", repo="acme/own")

    @staticmethod
    def read(item_id, board):
        return {"item": type("I", (), {"id": item_id})(), "board": board}

    def test_the_clause_for_one_item_and_for_several_on_mixed_boards(self):
        one = L._near_clause([self.read("2026-01-02-bbbbbbbb", "here")], "here", "TD-5", "decision (pat)")
        self.assertEqual(one, ("; item 2026-01-02-bbbbbbbb also names TD-5, but only an answer here is counted when "
                               "decision (pat) is lifted", [["here", "2026-01-02-bbbbbbbb"]]))
        got = L._near_clause([self.read("b", "here"), self.read("a", "there"), self.read("a", "here")], "here",
                             "acme/own#TD-5", "decision (Pat)")
        self.assertEqual(got[0], "; items a, a on there, b also name acme/own#TD-5, but only an answer here is counted "
                                 "when decision (Pat) is lifted")
        self.assertEqual(got[1], [["here", "a"], ["there", "a"], ["here", "b"]])

    def test_near_is_one_record_per_decide_in_entry_order(self):
        act = "- [ ] act 2026-10-01 (session `w-1`) — Check them. Context: TD-6, TD-5. Due: 2026-11-20.\n"
        got = self.swept(act)
        name = "example.com/acme/own"
        item = v2board(self.HEAD + act).items[0].id
        self.assertEqual(got["near"], [{"id": f"TD-{n}", "gate": "decision (pat)", "board": name,
                                        "items": [[name, item]]} for n in (5, 6)])

    def test_a_v2_line_with_no_readable_date_is_not_named(self):
        dated = "- [ ] act 2026-10-01 (session `w-1`) — Check it. Context: TD-5. Due: 2026-11-20.\n"
        undated = "- [ ] act (session `w-1`) — Check it too. Context: TD-5. Due: 2026-11-20.\n"
        both = v2board(self.HEAD + dated + undated).items
        self.assertEqual([it.id is None for it in both], [False, True])
        got = self.swept(dated + undated)
        self.assertEqual(got["near"][0]["items"], [["example.com/acme/own", both[0].id]])
        alone = self.swept(undated)
        self.assertEqual([r["id"] for r in alone["near"]], [])
        ctx = alone["to_file"]["example.com/acme/own"][0]["detail"]["context"]
        self.assertEqual(ctx, "TD-5 (The widget waits) waits on decision (pat), and no board item asked for it")


class MergeGateVerdicts(unittest.TestCase):  # v2.4: what the fixtures do not carry (ledgerboard TD-032)
    D = Path(__file__).resolve().parent.parent / "fixtures" / "verdict"

    def trees(self, name):
        read = lambda d: {str(p.relative_to(d)): p.read_bytes().decode("utf-8")  # noqa: E731
                          for p in sorted(d.rglob("*")) if p.is_file()} if d.is_dir() else {}
        spec = json.loads((self.D / "cases.json").read_text(encoding="utf-8"))
        case = next(c for k in ("verdict", "tripwire", "uncovered", "ledger_lift", "lift_form", "ask")  # v3.3: lift; v3.6: ask
                    for c in spec.get(k, []) if c["name"] == name)

        def drop(t, paths):  # v3.0: a path ending in `/` takes every path under it
            return {k: v for k, v in t.items() if not any(k == p or (p.endswith("/") and k.startswith(p))
                                                          for p in paths)}
        base = drop({**read(self.D / "base"), **read(self.D / "cases" / name / "base")}, case.get("delete_base", []))
        return base, drop({**base, **read(self.D / "cases" / name / "head")}, case.get("delete", []))

    @staticmethod
    def board_of(tree):  # v3.0: the paths of the board's directory
        return {k: v for k, v in tree.items() if k.startswith(L.BOARD_DIR + "/")}

    def test_the_tripwire_reads_the_base_as_well_as_the_head(self):
        base, head = self.trees("no board item, but the base had one (read the head alone and it passes)")
        self.assertEqual([k for k, _ in L.tripwire(base, head, "ledger: set TD-150 (session w-1)", "acme/widgets")],
                         ["tripwire-no-board-item"])
        # the same diff with the base's board read as the head's: nothing covers at either, so it passes
        alone = {**{k: v for k, v in base.items() if k not in self.board_of(base)}, **self.board_of(head)}
        self.assertEqual(L.tripwire(alone, head, "ledger: set TD-150 (session w-1)", "acme/widgets"), [])

    def test_the_tripwire_names_its_items_on_a_v2_board_as_on_a_v3_one(self):  # v3.6 (TD-152 D2)
        subj = "ledger: set TD-150 (session w-1)"
        base, head = self.trees("no board item, but the base had one (read the head alone and it passes)")
        v3 = L.tripwire(base, head, subj, "acme/widgets")
        self.assertEqual([k for k, _ in v3], ["tripwire-no-board-item"])
        self.assertTrue(v3[0][1].endswith(" (2026-01-06-54236abb)"), v3[0][1])
        line = ("- [ ] decide 2026-01-06 (session `w-1`) — Make the search fuzzy? Context: TD-150 decision (pat). "
                "Due: 2026-01-20. Answers: Go | Not yet.\n")
        board = "# Needs the user\n\nKinds: decide | act | look | watch | fyi\nPeople: pat, sam\n\n" + line

        def as_v2(tree):
            rest = {k: v for k, v in tree.items() if not k.startswith(L.BOARD_DIR + "/")}
            return {**rest, L.BOARD_V2_PATH: board}
        v2 = L.tripwire(as_v2(base), as_v2(head), subj, "acme/widgets")
        self.assertEqual([k for k, _ in v2], ["tripwire-no-board-item"])
        item_id = L._tree_load(as_v2(base)).items[0].id  # a dated v2 line's id is derived from the line
        self.assertIsNotNone(item_id)
        self.assertTrue(v2[0][1].endswith(f"logs the lift with no suffix ({item_id})"), v2[0][1])

    def test_the_tripwire_reads_the_repo_it_is_given_in_any_case(self):  # TD-217
        base, head = self.trees("an answer said to be on this repo's own board")
        got = L.tripwire(base, head, "ledger: set TD-150 (session w-1)", "Acme/Widgets")
        self.assertEqual([k for k, _ in got], ["tripwire-board"])

    def test_the_tripwire_names_no_item_when_the_one_covering_has_no_id(self):  # v3.6, TD-217
        base, head = self.trees("the item closed with no Decided")
        board = "# Needs the user\n\nKinds: decide | act | look | watch | fyi\nPeople: pat, sam\n\n"
        # a v2 line's id is derived from its date, and this one's is no day
        line = ("- [ ] decide 2026-02-30 (session `w-1`) — Make the search fuzzy? Context: TD-150 decision (pat). "
                "Due: 2026-01-20. Answers: Go | Not yet.\n")

        def v2(tree, text):
            return {**{k: v for k, v in tree.items() if not k.startswith(L.BOARD_DIR + "/")}, L.BOARD_V2_PATH: text}
        self.assertEqual([i.id for i in L._tree_load(v2(base, board + line)).items], [None])
        for b, h in ((line, ""), ("", line), (line, line)):  # covering at the base, at the head, at both
            got = L.tripwire(v2(base, board + b), v2(head, board + h), "ledger: set TD-150 (session w-1)", "acme/widgets")
            self.assertEqual([k for k, _ in got], ["tripwire-no-decided"])
            self.assertTrue(got[0][1].endswith("gains a Decided: in the same diff"), got[0][1])

    def test_a_shared_lift_whose_item_gains_a_decided_is_flagged(self):  # v2.7 (TD-067 D3)
        subj = "ledger: set TD-111 (session w-1)"
        base, head = self.trees("set by= on one part of a shared item, decided")
        self.assertEqual([k for k, _ in L.tripwire(base, head, subj, "acme/widgets")], ["tripwire-shared-decided"])
        base, head = self.trees("set by= on one part of a shared item, left open")
        self.assertEqual(L.tripwire(base, head, subj, "acme/widgets"), [])

    def test_aware_datetimes_are_their_utc_dates(self):
        base, head = self.trees("a lift, closed in the same write")
        files = sorted(set(head) - set(base) | {p for p in head if base.get(p) != head[p]})
        subject = "board: decide Warm the cache nightly?: Go (session w-1)"  # a v2.x subject, as written
        late = datetime(2026, 1, 15, 23, 30, tzinfo=timezone(timedelta(hours=-7)))  # 2026-01-16 in UTC
        got = L.lift_pr_verdict(base, head, files, subject, 1, late, late, "acme/widgets")
        self.assertTrue(got["carve_out"], got)
        with self.assertRaises(L.Refused):
            L.lift_pr_verdict(base, head, files, subject, 1, datetime(2026, 1, 15, 12), None, "acme/widgets")  # noqa: DTZ001
        with self.assertRaises(L.Refused):
            L.lift_pr_verdict(base, head, files, subject, 1, "2026-01-15", "2026-01-14", "acme/widgets")
        with self.assertRaises(L.Refused):
            L.lift_pr_verdict(base, head, files, subject, True, "2026-01-15", None, "acme/widgets")

    def lift_as_written(self, name, answer):  # the decide writer's plan over a case's base tree, as a head tree
        from ledgerboard import board as B
        base, _ = self.trees(name)
        with tempfile.TemporaryDirectory() as tmp:
            for p, t in base.items():
                (Path(tmp) / p).parent.mkdir(parents=True, exist_ok=True)
                (Path(tmp) / p).write_text(t, encoding="utf-8")
            plan = B.plan_edit(f"{tmp}/{L.BOARD_DIR}", "decide", "2026-01-06-85a7b461", answer=answer, by="pat",
                               today="2026-01-15", ledger=f"{tmp}/docs/ledger")
            head = dict(base)
            for p, t in plan.changes.items():
                rel = str(Path(p).relative_to(tmp))
                if t is None:
                    del head[rel]
                else:
                    head[rel] = t
        files = sorted({*base, *head} - {p for p in base if base[p] == head.get(p)})
        assert plan.subject is not None
        return L.lift_pr_verdict(base, head, files, plan.subject, 1, "2026-01-15", "2026-01-15", "acme/widgets")

    def test_a_lift_keeps_its_carve_out_however_its_answer_spells_a_link(self):  # v4.0, TD-337: no round trip
        ok = {"carve_out": True, "flags": [], "review": []}
        written = "a lift whose written answer holds a relative link, closed and its links rewritten"
        for link in ("../plans/cache.md", "./2026-01-07-aaaaaaaa.md", "../plans/./cache.md", "../plans//cache.md",
                     "../plans/x/../cache.md", "archive/2026-01/2026-01-06-85a7b461.md", "2026-01-06-85a7b461.md",
                     "<./x y.md>", "./x.md#top \"t\""):
            with self.subTest(link=link):
                self.assertEqual(self.lift_as_written(written, f"Go: as [plan]({link})"), ok)
        fixed = "a lift whose fixed answer holds a dot-slash link, closed and its links rewritten"
        self.assertEqual(self.lift_as_written(fixed, "Go as [plan](./cache-plan.md)"), ok)

    def test_a_lift_whose_answer_holds_a_link_keeps_its_carve_out_as_the_writer_writes_it(self):  # v4.0, TD-337
        from ledgerboard import board as B
        name = "a lift whose written answer holds a relative link, closed and its links rewritten"
        base, _ = self.trees(name)
        answer = "Go: as [plan](../plans/cache.md)"
        with tempfile.TemporaryDirectory() as tmp:
            for p, t in base.items():
                (Path(tmp) / p).parent.mkdir(parents=True, exist_ok=True)
                (Path(tmp) / p).write_text(t, encoding="utf-8")
            plan = B.plan_edit(f"{tmp}/{L.BOARD_DIR}", "decide", "2026-01-06-85a7b461", answer=answer, by="pat",
                               today="2026-01-15", ledger=f"{tmp}/docs/ledger")
            head = dict(base)
            for p, t in plan.changes.items():
                rel = str(Path(p).relative_to(tmp))
                if t is None:
                    del head[rel]
                else:
                    head[rel] = t
        closed = f"{L.BOARD_DIR}/archive/2026-01/2026-01-06-85a7b461.md"
        self.assertIn(f'answer "{answer}"', head["docs/ledger/TD-100.md"])  # the Log keeps the answer as given
        self.assertIn("Go: as [plan](../../../plans/cache.md)\n", head[closed])  # the closed file's link still resolves
        files = sorted({*base, *head} - {p for p in base if base[p] == head.get(p)})
        assert plan.subject is not None
        got = L.lift_pr_verdict(base, head, files, plan.subject, 1, "2026-01-15", "2026-01-15", "acme/widgets")
        self.assertEqual(got, {"carve_out": True, "flags": [], "review": []})

    def test_a_move_reported_as_one_path_or_two_gives_one_verdict(self):  # v3.0 (TD-095 D10, F153)
        base, head = self.trees("v3_lift_closes")
        subject = "board: decide Warm the cache nightly?: Go (session w-1)"
        moved = f"{L.BOARD_DIR}/archive/2026-01/2026-01-06-85a7b461.md"
        for files in (["docs/ledger/TD-100.md", f"{L.BOARD_DIR}/2026-01-06-85a7b461.md", moved],
                      ["docs/ledger/TD-100.md", moved],  # a forge that reports the move as a rename
                      [moved, "docs/ledger/TD-100.md", moved]):  # a path listed twice
            with self.subTest(files=files):
                got = L.lift_pr_verdict(base, head, files, subject, 1, "2026-01-15", "2026-01-15", "acme/widgets")
                self.assertEqual(got, {"carve_out": True, "flags": [], "review": []})
        # what changed is read from the trees: a list that leaves the ledger file out changes no verdict
        got = L.lift_pr_verdict(base, head, [moved], subject, 1, "2026-01-15", "2026-01-15", "acme/widgets")
        self.assertTrue(got["carve_out"], got)

    def test_a_tree_lists_its_subdirectories(self):  # v3.0 (TD-092 D6): _tree_ls() as a file system's ls
        ls = L._tree_ls({"docs/user_attention/README.md": "", "docs/user_attention/archive/2026-01/x.md": "",
                         "docs/user_attention/archive/2026-02/y.md": "", "docs/ledger/TD-1.md": ""})
        self.assertEqual(ls("docs/user_attention"), ["README.md", "archive/"])
        self.assertEqual(ls("docs/user_attention/archive"), ["2026-01/", "2026-02/"])
        self.assertIsNone(ls("docs/user_attention.md"))
        self.assertEqual(L._tree_board_path({"docs/user_attention.md": "x"}), L.BOARD_V2_PATH)
        self.assertEqual(L._tree_board_path({"docs/user_attention/README.md": "x"}), L.BOARD_DIR)

    def test_the_v2_paths_are_renamed_with_no_alias(self):  # v3.0 (TD-095 D10, F311)
        self.assertEqual((L.BOARD_DIR, L.BOARD_V2_PATH, L.BOARD_V2_ARCHIVE_PATH),
                         ("docs/user_attention", "docs/user_attention.md", "docs/user_attention_archive.md"))
        self.assertFalse(hasattr(L, "BOARD_PATH") or hasattr(L, "BOARD_ARCHIVE_PATH"))

    def test_a_repo_outside_the_grammar_is_refused(self):
        base, head = self.trees("a decide lift")
        for call in (lambda: L.tripwire(base, head, "", "acme widgets"),
                     lambda: L.uncovered_decisions(base, head, [], "acme widgets")):
            with self.assertRaises(L.Refused):
                call()

    def test_a_migrate_subject_is_still_named(self):  # v3.0: migrate_subject() is gone; v2.x's subjects stay read
        s = "ledger: migrate v2.4 (12 entries)"
        self.assertEqual(L.subject_kind(s), "migrate")
        self.assertIsNone(L.edit_action(s))
        self.assertFalse(hasattr(L, "migrate_subject") or hasattr(L, "migrate_entry"))

    def test_a_line_break_that_split_misses_numbers_as_parse_board_does(self):
        base, head = self.trees("v2_lift")  # a v2 board, at L.BOARD_V2_PATH
        P = L.BOARD_V2_PATH  # noqa: N806
        for b in ("\x0c", " "):  # str.splitlines() breaks on these, as parse_board() numbers lines
            with self.subTest(brk=repr(b)):

                def odd(t, b=b):
                    return t.replace("\n\n", "\n" + b + "\n", 1)

                bt, ht = {**base, P: odd(base[P])}, {**head, P: odd(head[P])}
                self.assertEqual(L.tripwire(bt, ht, "", "acme/widgets"), [])
                new = ht[P] + "- [ ] decide 2026-01-06 (n/a) — Which store? Context: TD-100 decision (pat). " \
                    "Due: 2026-01-20. Answers: Files | Db.\n"
                got = L.uncovered_decisions(bt, {**ht, P: new}, [], "acme/widgets")[0]
                self.assertEqual([k for k, _ in got], ["decision-no-lift"])

    def test_a_new_decide_item_naming_two_decisions_is_refused(self):  # TD-182: no answer lifts two gates
        base, head = self.trees("a new decision item with no lifting answer")
        P = f"{L.BOARD_DIR}/2026-01-06-e1f76e2e.md"  # noqa: N806
        def no_lift(ctx, answers):
            t = head[P].replace("**Context:** TD-160 decision (pat)", f"**Context:** {ctx}")
            t = t.replace("**Answers:** Files | Db", f"**Answers:** {answers}")
            return [x for k, x in L.uncovered_decisions(base, {**head, P: t}, [], "acme/widgets")[0]
                    if k == "decision-no-lift"]
        self.assertEqual(len(no_lift("TD-160 decision (pat)", "A | B")), 1)  # one gate, no lifting answer
        self.assertEqual(no_lift("TD-160 decision (pat)", "Go | Hold"), [])
        for ctx in ("TD-160 decision (pat) decision (sam)", "TD-160 decision (pat), decision (sam)",
                    "TD-160 event (deploy) decision (pat)"):
            for answers in ("A | B", "Go | Hold"):
                with self.subTest(ctx=ctx, answers=answers):
                    got = no_lift(ctx, answers)
                    self.assertEqual(len(got), 1, got)
                    self.assertIn("and an answer lifts only a Context naming one gate", got[0])
        self.assertIn("asks decision (pat), decision (sam), and",
                      no_lift("TD-160 decision (pat), decision (sam) decision (pat)", "Go | Hold")[0])
        self.assertEqual(no_lift("TD-160 decision (pat) decision (pat)", "Go | Hold"), [])  # one gate, twice
        self.assertEqual(no_lift("TD-160 event (deploy) event (ship)", "A | B"), [])  # no decision among them


class DeferredAgreement(unittest.TestCase):  # v3.5 (TD-150): the sweep and the verdict defer the same decisions
    D = Path(__file__).resolve().parent.parent / "fixtures" / "sweep"
    CASES = ("01 ", "02 ", "03a ", "03b ", "03c ", "04a ", "05 ", "08 ", "09a ", "09b ", "09c ", "09d ", "11 ", "12 ",
             "13 ")
    BOARD = "# Needs the user\n\nLedgerboard: 3\nPeople: pat\n"

    def test_sweep_and_verdict_agree(self):
        spec = json.loads((self.D / "cases.json").read_text(encoding="utf-8"))
        top = spec["boards"][0]
        chosen = [c for c in spec["in_flight"] if c["name"].startswith(self.CASES)]
        self.assertEqual(len(chosen), len(self.CASES))
        for c in chosen:
            d = self.D / c["dir"]
            led = (d / "ledger.md").read_text(encoding="utf-8")
            arch = (d / "archive.md").read_text(encoding="utf-8") if (d / "archive.md").exists() else ""
            files = {f"board/{p.relative_to(d / 'board')}": p.read_text(encoding="utf-8")
                     for p in sorted((d / "board").rglob("*")) if p.is_file()}
            board = L.load_board("board", L._tree_ls(files), files.get)
            got = L.sweep([led, arch], [(top["url"], top["basename"], board)], {}, c["today_utc"], c["today_local"],
                          repo=spec["repo"])
            asked = {it["context"].split()[0] for x in got["to_file"].values() for it in x if it["kind"] == "decide"}
            base = {"docs/ledger/README.md": "# Ledger\n\nLedgerboard: 2\n",
                    "docs/user_attention/README.md": self.BOARD}
            head = dict(base)
            for tid, body in L._entry_texts(led).items():
                head[f"docs/ledger/{tid}.md"] = body
            for tid, body in L._entry_texts(arch).items():
                head[f"docs/ledger/archive/{tid}.md"] = body
            refusals, flags = L.uncovered_decisions(base, head, [], spec["repo"])
            for tid, body in L._entry_texts(led).items():
                if not L._decisions(body):
                    continue
                with self.subTest(case=c["name"], entry=tid):
                    deferred = any(k == "decision-deferred" and t.startswith(f"{tid} ") for k, t in flags)
                    refused = any(t.startswith(f"{tid} ") for _, t in refusals)
                    self.assertEqual(tid not in asked, deferred and not refused)


class AskGate(unittest.TestCase):  # v3.6 (TD-161, TD-165): what the ask fixtures do not carry
    ENTRY = ("## TD-7: A report waits\n\n**Priority:** Medium\n**Type:** debt\n**Added:** 2026-01-02\n"
             "**Status:** Open\n\n**Why:** invented.\n\n**Log:**\n- 2026-01-02: filed by pat, session w-1: \"file\"\n")
    ARGS = {"person": "pat", "ask": "Ship it?", "context": "It is built.",
            "answers": ["Ship — a session ships it", "No — nobody ships it"], "lifts": ["Ship"], "nonce": "n1",
            "today": "2026-01-15"}

    def ask(self, text=None, **over):
        return L.ask_gate(self.ENTRY if text is None else text, **{**self.ARGS, **over})

    def blocked(self, raw):
        return self.ENTRY.replace("**Status:** Open\n", f"**Status:** Open\n**Blocked by:** {raw}\n")

    def test_a_commented_blocked_by_keeps_its_comments(self):  # TD-383
        for raw, written in (("TD-3 <!-- x -->", "TD-3, decision (pat) <!-- x -->"),
                             ("<!-- x -->", "decision (pat) <!-- x -->"),
                             ("<!-- a --> TD-3, <!-- b --> until 2026-02-01",
                              "TD-3, decision (pat), until 2026-02-01 <!-- a --> <!-- b -->")):
            with self.subTest(raw=raw):
                out = self.ask(self.blocked(raw))
                self.assertIn(f"\n**Blocked by:** {written}\n", out)
                added = [ln for ln in out.splitlines() if "gate added:" in ln]
                self.assertEqual(added, ["- 2026-01-15: gate added: decision (pat)"])  # none for a gate it carried

    def test_it_is_the_sequence_of_edits_it_replaces(self):
        for raw in (None, "until 2026-02-01", "TD-3, until 2026-02-01", "acme/other#TD-9"):
            text = self.ENTRY if raw is None else self.blocked(raw)
            with self.subTest(blocked=raw):
                out = L.edit_entry(text, "set", fields={"Blocked by": f"{raw}, decision (pat)" if raw else "decision (pat)"},
                                   today="2026-01-15")
                for name, words in (("Ask", "Ship it?"), ("Context", "It is built."), ("Lifts", "Ship"),
                                    ("Answers", "Ship — a session ships it | No — nobody ships it")):
                    out = L.edit_entry(out, "edit", section=name, words=words, today="2026-01-15", declared_fields=())
                out = L.edit_entry(out, "note", words="asked by the stage record: n1", today="2026-01-15")
                self.assertEqual(self.ask(text), out)

    def test_an_ask_subject_has_no_kind(self):
        line = "shiftlead: ask pat on TD-7 (session n/a)"
        self.assertIsNone(L.subject_kind(line))
        self.assertEqual(L.ask_subject_parts(line), {"tool": "shiftlead", "person": "pat", "id": "TD-7", "session": "n/a"})
        self.assertIsNone(L.ask_subject_parts(None))

    def test_each_refusal_is_refused(self):
        for over in ({"person": "designer"}, {"person": "Designer"}, {"person": "a b"}, {"person": None},
                     {"nonce": ""}, {"nonce": "a b"}, {"nonce": "a\xa0b"}, {"nonce": 7}, {"nonce": "a\ud800"},
                     {"nonce": "<!--x"}, {"ask": None}, {"ask": 1}, {"context": None}, {"context": 1},
                     {"answers": "Ship"}, {"answers": ["Ship", 1]}, {"lifts": "Ship"}, {"lifts": ["Ship", 1]},
                     {"declared_fields": "Ask"}, {"declared_fields": None}, {"declared_fields": ("Ask",)},
                     {"declared_fields": {"ask": ("a",)}}, {"today": "soon"}):
            with self.subTest(over=over), self.assertRaises(L.Refused):
                self.ask(**over)

    def test_it_refuses_the_entries_the_design_names(self):
        for text in (self.ENTRY.replace("**Status:** Open", "**Status:** Resolved 2026-01-03"),
                     self.ENTRY + "\n" + self.ENTRY.replace("TD-7", "TD-8"), "no entry",
                     self.blocked("x").replace("**Blocked by:** x\n", "**Ask:** Ship?\n"),
                     self.ENTRY + "- 2026-01-03: asked by the stage record: n1\n",
                     *(self.blocked(b) for b in ("decision (sam)", "decision (sam) — words", "decision (designer)", "hold"))):
            with self.subTest(text=text[:60]), self.assertRaises(L.Refused):
                self.ask(text)

    def test_a_word_that_only_starts_like_decision_does_not_refuse(self):
        self.assertIn("decision (pat)", self.ask(self.blocked("decisions (bob)")))


class LedgerLiftVerdict(unittest.TestCase):  # v3.3 (TD-115, TD-123): what the ledger_lift fixtures do not carry
    D = MergeGateVerdicts.D
    trees = MergeGateVerdicts.trees
    REPO = "acme/widgets"
    SUBJECT = "shiftlead: lift decision (pat) on TD-160 (session n/a)"

    def verdict(self, base, head, *, subject=None, commits=1, created: date | str = "2026-01-15",
                merged: date | str | None = "2026-01-15", repo=REPO):
        files = sorted(p for p in {*base, *head} if base.get(p) != head.get(p))
        return L.ledger_lift_verdict(base, head, files, subject or self.SUBJECT, commits, created, merged, repo)

    def test_the_none_form_passes(self):
        self.assertEqual(self.verdict(*self.trees("lift-none")), {"carve_out": True, "flags": [], "review": []})

    def test_a_bad_repo_raises(self):
        base, head = self.trees("lift-none")
        for repo in ("acme widgets", "", None):
            with self.subTest(repo=repo), self.assertRaises(L.Refused):
                self.verdict(base, head, repo=repo)  # pyright: ignore[reportArgumentType] None must be refused

    def test_aware_datetimes_are_their_utc_dates(self):
        base, head = self.trees("lift-none")
        late = datetime(2026, 1, 14, 23, 30, tzinfo=timezone(timedelta(hours=-7)))  # 2026-01-15 in UTC
        self.assertTrue(self.verdict(base, head, created=late, merged=late)["carve_out"])
        with self.assertRaises(L.Refused):  # a naive datetime names no day
            self.verdict(base, head, created=datetime(2026, 1, 15, 12), merged=None)  # noqa: DTZ001
        with self.assertRaises(L.Refused):  # merged before it was opened
            self.verdict(base, head, created="2026-01-15", merged="2026-01-14")

    def test_commits_that_is_no_count_raises(self):
        base, head = self.trees("lift-none")
        for commits in (True, -1, "1", 1.0):
            with self.subTest(commits=commits), self.assertRaises(L.Refused):
                self.verdict(base, head, commits=commits)  # pyright: ignore[reportArgumentType] no count: must be refused

    def test_a_head_entry_with_two_log_sections_raises(self):
        base, head = self.trees("lift-none")
        path = "docs/ledger/TD-160.md"
        two = {**head, path: head[path] + "\n**Log:**\n- 2026-01-15: a second Log\n"}
        with self.assertRaises(L.Refused):
            self.verdict(base, two)

    def test_a_flag_the_conditions_miss_is_a_reason(self):  # ledger-lift-flagged: unreachable by construction
        base, head = self.trees("lift-none")
        real = L.tripwire
        try:
            L.tripwire = lambda *a, **k: [("tripwire-future", "a rule a later release adds")]
            got = self.verdict(base, head)
        finally:
            L.tripwire = real
        self.assertEqual(got["review"][0][0], "ledger-lift-flagged")
        self.assertFalse(got["carve_out"])

    def test_lift_form_refuses(self):
        base, _ = self.trees("lift-none")
        v1 = {k: v for k, v in base.items() if not k.startswith("docs/ledger/")}
        v1["docs/technical_debt.md"] = "# Technical debt\n\n" + base["docs/ledger/TD-160.md"]
        for tree, tid, gate, repo in ((base, "TD-160", "decision (pat)", "acme widgets"),  # a bad repo
                                      (base, "TD-999", "decision (pat)", self.REPO),  # no such entry
                                      (base, "TD-120", "decision (pat)", self.REPO),  # not carrying it
                                      (base, "TD-140", "event (vendor-ships)", self.REPO),  # no decision
                                      (base, "TD-160", "decision (Ann )", self.REPO),  # no gate at all
                                      (base, "acme/other#TD-5", "decision (pat)", self.REPO),  # not a bare TD-n
                                      (v1, "TD-160", "decision (pat)", self.REPO)):  # a v1 ledger
            with self.subTest(tid=tid, gate=gate, repo=repo), self.assertRaises(L.Refused):
                L.lift_form(tree, tid, gate, repo)
        archived = {**base, "docs/ledger/TD-160.md": base["docs/ledger/TD-160.md"].replace(
            "**Status:** Open", "**Status:** Resolved 2026-01-10")}
        with self.assertRaises(L.Refused):  # an archived Status in the directory is not open
            L.lift_form(archived, "TD-160", "decision (pat)", self.REPO)

    def test_lift_form_with_no_board_is_none(self):
        base, _ = self.trees("lift-none")
        bare = {k: v for k, v in base.items() if not k.startswith(L.BOARD_DIR + "/")}
        self.assertEqual(L.lift_form(bare, "TD-100", "decision (pat)", self.REPO), ("none", []))

    def test_the_subject_writer_normalises_and_refuses(self):
        self.assertEqual(L.lift_subject("TD-12", "Decision(Ann)", "shiftlead"),
                         "shiftlead: lift decision (Ann) on TD-12 (session n/a)")
        with self.assertRaises(L.Refused):
            L.lift_subject("TD-12", "decision (Ann )", "shiftlead")
        for line in (L.lift_subject("TD-12", "decision (pat)", "shiftlead", "w-1"),):
            self.assertEqual(L.subject_kind(line), "lift")
            self.assertIsNone(L.edit_action(line))
            self.assertIsNone(L.subject_id(line))
        self.assertIsNone(L.lift_subject_parts(None))  # pyright: ignore[reportArgumentType] no line reads as none

    def test_an_entry_kept_in_the_ledgers_readme_takes_review(self):  # TD-195: its own file, at the base
        base, head = self.trees("lift-none")
        path, readme = "docs/ledger/TD-160.md", "docs/ledger/README.md"
        moved = {k: v for k, v in base.items() if k != path}
        moved[readme] = base[readme] + "\n" + base[path]
        got = self.verdict(moved, {**head, readme: moved[readme]})
        self.assertEqual(got["review"], [("ledger-lift-entry", "TD-160 is not one open file directly in docs/ledger/ "
                                                               "at the base")])


class AskVerdictConditions(unittest.TestCase):  # TD-195: each condition of ask_pr_verdict() off one passing PR
    """Each test changes the `ask-plain` fixture's PR in one way and expects the one review its guard names, so a
    guard dropped or loosened fails here. No person's press stands behind the carve-out, so these are its proof.

    Operands no tree reaches, each held by an earlier one or by what feeds it:

    - ask-subject: ask_subject_parts() reads None as no ask, as it reads "".
    - ask-entry: entry_path() names only a path its tree holds, so neither `tree.get(path) is None` can hold.
    - ask-files: `len(added) != 1` leaves `rel` empty, which `.md` refuses; a changed path the head lacks the base
      holds, so `added[0] not in head_tree` is inside `added[0] in base_tree`; `"/" in rel` is inside is_item_id().
    - ask-sections: a section's text always opens with its lead's bold run (LEAD_RE), so that check is its count's.
      The writers drop a section's trailing newline, so the one left off its words changes no bytes they write; a text
      canonical() refuses past _entry_parts() is ask_gate()'s to refuse or not to write, so its reason alone moves.
    - ask-check: check() makes every standing flag ℹ, so `not r.get("standing")` is inside the level's test; and
      ask-files has held the rank file unchanged, and its flags read that file alone, so every one the head's check
      gives is in the base's: the head's rank file adds nothing. The base against itself only sets levels and
      standing, which `before` does not read. Every flag's text names its entry and no two
      kinds share one, so same()'s text alone tells flags apart: its kind and its id add nothing.
    - ask-item: is_item_id() holds a real day, and parse_item() takes its id from the path, so `_real_day(day)` and
      `item.id != rel[:-3]` add nothing. The sweep files one decide at most: the entry has one decision (ask_gate()
      refuses one that has any) and no results, so several are held by patching the sweep. Nor does the sweep itself
      refuse: tripwire() has refused a bad repo, the dates are read, and the rest it is given is the verdict's own;
      that is held by patching it too. Its item can be refused: the person's name is in its context, and a name that
      holds an id makes that context name two entries.

    The trees of hiding() reach the rest of ask-check and ask-flagged: the base's TD-170.md closes an HTML comment
    another file opens, so the question, which rewrites the section that closes it, uncovers what lay between."""
    D = MergeGateVerdicts.D
    trees = MergeGateVerdicts.trees
    SUBJECT = "shiftlead: ask pat on TD-170 (session n/a)"
    ENTRY = "docs/ledger/TD-170.md"
    ITEM = "docs/user_attention/2026-01-15-f4a90453.md"
    README = "docs/ledger/README.md"

    def verdict(self, base, head, files=None, created="2026-01-15", merged: str | None = "2026-01-15", person="pat",
                commits=1, repo="acme/widgets"):
        if files is None:
            files = sorted(p for p in {*base, *head} if base.get(p) != head.get(p))
        return L.ask_pr_verdict(base, head, files, self.SUBJECT.replace("pat", person), commits, created, merged, repo)

    def review(self, base, head, files=None):
        got = self.verdict(base, head, files)
        self.assertFalse(got["carve_out"])
        return got["review"]

    def plain(self):
        return self.trees("ask-plain")

    def files_review(self, changed):
        return [("ask-files", f"the PR changes {sorted(changed)}, and a question changes {self.ENTRY} and adds one "
                              f"item file directly in {L.BOARD_DIR}/")]

    def moved_item(self, base, head, to):
        head = {k: v for k, v in head.items() if k != self.ITEM}
        head[(L.BOARD_DIR + "/" + to).replace("user_attention/../", "")] = self.plain()[1][self.ITEM]
        return base, head

    def asked(self, base, t="2026-01-15", d="2026-01-15", person="pat"):
        """The head a writer makes of ``base``, asking as ask-plain does, its Log dated ``t`` and its item ``d``."""
        text = L.ask_gate(base[self.ENTRY], person, "Should the widget report ship this week?",
                          "The report is built and nobody has read it.",
                          ["Ship — a session ships it", "Not yet — nobody ships it until you say"], ["Ship"],
                          "n-ask-plain", t)
        item = self.plain()[1][self.ITEM].replace("2026-01-15", d).replace("decision (pat)", f"decision ({person})")
        item = item.replace("Only pat", f"Only {person}")
        return {**base, self.ENTRY: text, f"{L.BOARD_DIR}/{d}-f4a90453.md": item}

    @staticmethod
    def filed(n, extra="", body=""):
        return (f"## TD-{n}: Entry {n}\n\n**Priority:** Medium\n**Type:** debt\n**Added:** 2026-01-10\n"
                f"**Status:** Open\n{extra}\n**Why:** invented work number {n}.\n{body}")

    def with_fields(self, extra):
        """ask-plain's base with header lines added to the entry."""
        base, _ = self.plain()
        return {**base, self.ENTRY: base[self.ENTRY].replace("**Status:** Open\n", f"**Status:** Open\n{extra}")}

    def hiding(self, hidden, more=None):
        """A base whose ledger hides ``hidden`` (a file's text) in an HTML comment that the entry's own Context
        closes. The entry is read from a first copy above the comment."""
        base, _ = self.plain()
        why = "**Why:** invented work number 170.\n"
        return {**base, "docs/ledger/TD-160.md": base[self.ENTRY] + "\n## Notes\n\nopens <!-- here\n",
                "docs/ledger/TD-167.md": hidden, **(more or {}),
                self.ENTRY: base[self.ENTRY].replace(why, why + "\n**Context:** it ends --> here\n")}

    CARVES = {"carve_out": True, "flags": [], "review": []}

    def test_the_plain_case_carves_out(self):
        base, head = self.plain()
        self.assertEqual(self.verdict(base, head), self.CARVES)
        self.assertEqual(self.asked(base), head)

    def test_dates_or_a_count_it_cannot_read_are_refused(self):
        base, head = self.plain()
        overs: tuple[dict[str, Any], ...] = (
            {"created": "2026-01-16"}, {"commits": True}, {"commits": -1}, {"commits": "1"}, {"commits": 1.0},
            {"commits": None}, {"created": "soon"}, {"merged": "soon"}, {"repo": "not a repo"})
        for over in overs:
            with self.subTest(over=over), self.assertRaises(L.Refused):
                self.verdict(base, head, **over)

    def test_a_pr_of_no_commits(self):
        self.assertEqual(self.verdict(*self.plain(), commits=0)["review"],
                         [("ask-subject", "a question's PR is one commit, squash-merged; this has 0")])

    def test_a_head_with_no_board_or_a_v2_one(self):
        base, head = self.plain()
        none = {k: v for k, v in head.items() if not k.startswith(L.BOARD_DIR + "/")}
        v2 = {**none, L.BOARD_V2_PATH: "# Needs the user\n\nKinds: decide | act | look | watch | fyi\nPeople: pat, sam\n"}
        self.assertEqual(self.review(base, none), [("ask-no-board", f"the PR has no board at {L.BOARD_DIR}/ or "
                                                    f"{L.BOARD_V2_PATH} at its base or head")])
        self.assertEqual(self.review(base, v2), [("ask-board-v2", "the PR's board is a v2 board at its base or head: "
                                                  "a v3 writer writes none")])

    def test_an_entry_in_the_readme_beside_an_archived_file(self):  # its file is not directly in the ledger
        base, _ = self.plain()
        moved = {k: v for k, v in base.items() if k != self.ENTRY}
        moved[self.README] = base[self.README] + "\n" + base[self.ENTRY]
        moved["docs/ledger/archive/TD-170.md"] = base[self.ENTRY].replace("**Status:** Open", "**Status:** Resolved 2026-01-11")
        self.assertEqual(self.review(moved, moved),
                         [("ask-entry", f"TD-170 is not one open file directly in {L.LEDGER_DIR}/ at the base")])

    def test_an_entry_the_head_holds_in_two_files(self):
        base, head = self.plain()
        self.assertEqual(self.review(base, {**head, "docs/ledger/TD-0170.md": head[self.ENTRY]}),
                         [("ask-entry", f"the head does not hold {self.ENTRY} open")])

    def test_an_entry_the_head_resolves_in_its_own_file(self):
        base, head = self.plain()
        text = head[self.ENTRY].replace("**Status:** Open", "**Status:** Resolved 2026-01-15")
        self.assertNotEqual(text, head[self.ENTRY])
        self.assertEqual(self.review(base, {**head, self.ENTRY: text}),
                         [("ask-entry", f"the head does not hold {self.ENTRY} open")])

    def test_a_head_file_that_is_not_one_entry(self):
        base, head = self.plain()
        got = self.review(base, {**head, self.ENTRY: self.filed(171) + "\n" + head[self.ENTRY]})
        self.assertEqual([k for k, _ in got], ["ask-sections"])
        self.assertTrue(got[0][1].startswith(f"{self.ENTRY} does not read as one entry: "), got)

    def test_the_base_ledgers_declared_fields(self):  # an Ask it declares is a header field
        base, head = self.plain()
        declares = {self.README: base[self.README].replace("Ledgerboard: 2\n", "Ledgerboard: 2\nFields: Ask = yes | no\n")}
        self.assertEqual(self.review({**base, **declares}, {**head, **declares}),
                         [("ask-bytes", "ask_gate refuses the question: TD-170's Ask is a header field here, so a "
                                        "question's Ask section is not written")])

    def test_a_flag_the_base_has_already_is_not_added(self):
        base = self.with_fields("**Blocked by:** TD-999\n")  # ℹ standing in the base's check, ⚠ in the head's
        self.assertEqual(self.verdict(base, self.asked(base)), self.CARVES)

    def test_an_error_the_question_adds(self):
        base = self.with_fields("**Pickable:** yes\n")
        said = ("the head ledger adds: ⚠ TD-170: its Pickable line says yes, the derived pickable is no — the line is "
                "only a field (cadence.md §2.12)")
        self.assertEqual(self.review(base, self.asked(base)), [("ask-check", said)])

    def test_the_check_is_at_the_log_date(self):
        # at T the until still holds, so each tree's Pickable line is as wrong as the other's
        base = self.with_fields("**Blocked by:** until 2026-01-15\n**Pickable:** yes\n")
        self.assertEqual(self.verdict(base, self.asked(base, t="2026-01-14")), self.CARVES)
        self.assertEqual([k for k, _ in self.review(base, self.asked(base))], ["ask-check"])
        # and so is the head's check: an entry it uncovers is as wrong at T, and right a day later
        base = self.hiding(self.filed(167, "**Blocked by:** until 2026-01-15\n**Pickable:** yes\n"))
        self.assertEqual([k for k, _ in self.review(base, self.asked(base, t="2026-01-14"))], ["ask-check"])
        self.assertEqual(self.verdict(base, self.asked(base)), self.CARVES)

    def test_the_base_archive(self):  # a gate on an archived id is in each tree's check, or in neither
        base = self.with_fields("**Blocked by:** TD-151\n")
        base["docs/ledger/archive/TD-151.md"] = self.filed(151).replace("**Status:** Open",
                                                                        "**Status:** Dropped 2026-01-11")
        self.assertEqual(self.verdict(base, self.asked(base)), self.CARVES)

    def test_the_base_rank_file(self):  # a line neither tree's rank can read is no error the question adds
        for extra in ("", "**Blocked by:** beta#TD-3\n"):  # nor is the rank file what resolves another repo's id
            base = self.with_fields(extra)
            base[L.rank_path(L.LEDGER_DIR)] = "not a rank line\n"
            with self.subTest(extra=extra):
                self.assertEqual(self.verdict(base, self.asked(base)), self.CARVES)

    def test_an_event_beside_the_question(self):  # the sweep is given no results, so it files nothing for one
        base = self.with_fields("**Blocked by:** event (ship)\n")
        self.assertEqual(self.verdict(base, self.asked(base)), self.CARVES)

    def test_what_an_uncovered_entry_adds_to_the_check(self):
        for extra, kinds in (("", []), ("**Blocked by:** TD-999\n", ["ask-check"]),
                             ("**Blocked by:** until 2026-01-12\n", []),  # until-past: new, not standing, no error
                             ("**Blocked by:** beta#TD-3\n", [])):  # cross-repo: an error, aside
            base = self.hiding(self.filed(167, extra))
            got = self.verdict(base, self.asked(base))
            with self.subTest(extra=extra):
                self.assertEqual([k for k, _ in got["review"]], kinds)
                self.assertEqual(got["carve_out"], not kinds)

    def test_an_error_of_a_kind_and_entry_the_base_has_another_of(self):  # its words are what makes it new
        base = self.hiding(self.filed(181, "**Blocked by:** TD-999\n"),
                           {"docs/ledger/TD-181.md": self.filed(181, "**Blocked by:** TD-998\n")})
        got = self.review(base, self.asked(base))
        self.assertEqual([k for k, _ in got], ["ask-check"])
        self.assertIn("TD-181: Blocked by TD-999, which names no entry", got[0][1])

    def test_a_flag_on_an_entry_the_question_leaves_as_it_was(self):  # ℹ against the base ledger, as its edit's is ⚠
        base = self.hiding(self.filed(167, "**Part of:** TD-181\n"),  # so TD-181 is no longer pickable
                           {"docs/ledger/TD-181.md": self.filed(181, "**Pickable:** yes\n")})
        self.assertEqual(self.verdict(base, self.asked(base)), self.CARVES)

    def test_people_the_head_alone_declares(self):
        base, head = self.plain()
        board = L.BOARD_DIR + "/README.md"
        self.assertEqual(self.review({**base, board: base[board].replace("People: pat, sam\n", "")}, head),
                         [("ask-no-people", "the base board declares no People: line, so who may be asked is "
                                            "unchecked")])

    def test_people_in_any_case(self):
        base, _ = self.plain()
        board = L.BOARD_DIR + "/README.md"
        for listed, person in (("Pat, sam", "pat"), ("pat, sam", "Pat")):
            cased = {**base, board: base[board].replace("People: pat, sam", f"People: {listed}")}
            with self.subTest(listed=listed, person=person):
                self.assertEqual(self.verdict(cased, self.asked(cased, person=person), person=person), self.CARVES)

    def test_each_bound_of_the_dates(self):
        base, _ = self.plain()
        day = "2026-01-{}".format
        for created, merged, t, d, why in (
                (15, 15, 14, 14, None), (15, 15, 13, 14, "Log 14 15"), (15, 15, 14, 13, "Added 14 16"),
                (17, 17, 15, 16, "Log 16 17"), (14, 15, 15, 15, None), (14, 14, 15, 15, "Log 13 14"),
                (14, 20, 15, 15, None), (14, 20, 16, 15, "Log 13 15"), (14, None, 15, 15, None),
                (14, None, 16, 15, "Log 13 15"), (15, None, 16, 14, None), (15, None, 13, 14, "Log 14 16"),
                (15, None, 14, 13, "Added 14 16"), (14, None, 15, 16, "Added 13 15"), (15, 17, 15, 18, None),
                (15, 17, 15, 19, "Added 14 18"), (15, 15, 15, 16, None), (15, 15, 15, 17, "Added 14 16")):
            got = self.verdict(base, self.asked(base, day(t), day(d)), created=day(created),
                               merged=None if merged is None else day(merged))
            with self.subTest(created=created, merged=merged, t=t, d=d):
                if why is None:
                    self.assertEqual(got, self.CARVES)
                    continue
                which, lo, hi = why.split()
                said = f"the {which} date {day(t if which == 'Log' else d)} is outside {day(lo)} .. {day(hi)}"
                self.assertEqual(got["review"], [("ask-date", said)])

    def test_an_entry_kept_in_the_ledgers_readme_at_the_base(self):
        base, head = self.plain()
        moved = {k: v for k, v in base.items() if k != self.ENTRY}
        moved[self.README] = base[self.README] + "\n" + base[self.ENTRY]
        self.assertEqual(self.review(moved, {**head, self.README: moved[self.README]}),
                         [("ask-entry", f"TD-170 is not one open file directly in {L.LEDGER_DIR}/ at the base")])

    def test_an_entry_the_head_moves_out_of_its_file(self):
        base, head = self.plain()
        for name, to in (("into the README", self.README), ("into the archive", "docs/ledger/archive/TD-170.md"),
                         ("to another name", "docs/ledger/TD-0170.md")):
            moved = {k: v for k, v in head.items() if k != self.ENTRY}
            moved[to] = (moved.get(to, "") + "\n" if to == self.README else "") + head[self.ENTRY]
            with self.subTest(name):
                self.assertEqual(self.review(base, moved),
                                 [("ask-entry", f"the head does not hold {self.ENTRY} open")])

    def test_files_that_are_not_what_the_trees_change(self):
        base, head = self.plain()
        changed = [self.ENTRY, self.ITEM]
        for files in ([*changed, "README.md"], [self.ENTRY]):
            with self.subTest(files=files):
                self.assertEqual(self.review(base, head, files),
                                 [("ask-files", f"the PR's files {sorted(files)} are not what its trees change "
                                                f"{changed}")])

    def test_an_entry_the_pr_leaves_as_it_was(self):
        base, head = self.plain()
        self.assertEqual(self.review(base, {**head, self.ENTRY: base[self.ENTRY]}), self.files_review([self.ITEM]))

    def test_an_added_file_that_is_no_item_file_directly_in_the_board(self):
        for to in ("2026-01-15-f4a90453xmd", "notes.md", "archive/2026-01/2026-01-15-f4a90453.md",
                   "2026-02-30-f4a90453.md", "../user_attentiom/2026-01-15-f4a90453.md"):
            base, head = self.moved_item(*self.plain(), to)
            with self.subTest(to=to):
                self.assertEqual(self.review(base, head), self.files_review(sorted({*head} - {*base}) + [self.ENTRY]))

    def test_a_question_that_adds_no_item(self):
        base, head = self.plain()
        self.assertEqual(self.review(base, {**base, self.ENTRY: head[self.ENTRY]}), self.files_review([self.ENTRY]))

    def test_an_item_file_the_base_holds_already(self):
        base, head = self.plain()
        old = "## An older note\n\n**Kind:** fyi\n**Added:** 2026-01-15\n"
        self.assertEqual(self.review({**base, self.ITEM: old}, head), self.files_review([self.ENTRY, self.ITEM]))

    def test_an_item_file_the_head_removes(self):
        base, head = self.plain()
        gone = {k: v for k, v in head.items() if k != self.ITEM}
        self.assertEqual(self.review({**base, self.ITEM: head[self.ITEM]}, gone),
                         self.files_review([self.ENTRY, self.ITEM]))

    def test_a_head_that_does_not_end_in_the_note(self):
        base, head = self.plain()
        for bad in ("- 2026-02-30: asked by the stage record: n-ask-plain",
                    "- 2026-01-15: asked by the stage record: n-ask-plain\r",
                    "- 2026-01-15: asked by the stage record: n-ask-plain\n",  # one final newline is left off
                    "- 2026-01-15: asked by the stage record: n-ask-plain\n\n",
                    "- 2026-W03-4: asked by the stage record: n-ask-plain",  # an ISO day, not written as one
                    "2026-01-15: asked by the stage record: n-ask-plain",
                    "- 2026-01-15: kim: asked by the stage record: n-ask-plain",
                    "- 2026-01-15: asked by the stage record: ",  # a nonce is one or more characters
                    *(f"- 2026-01-15: asked by the stage record: n-ask{ws}plain"  # none of them Unicode whitespace
                      for ws in " \t\v\f\x1c\x85\xa0\u2003\u2028\u3000")):
            text = head[self.ENTRY].replace("- 2026-01-15: asked by the stage record: n-ask-plain", bad)
            with self.subTest(bad=bad):
                self.assertNotEqual(text, head[self.ENTRY])
                self.assertEqual(self.review(base, {**head, self.ENTRY: text}),
                                 [("ask-sections", f"{self.ENTRY} does not end in the line - <day>: "
                                                   f"{L.ASK_NOTE}<nonce>")])

    def test_not_one_each_of_the_four_sections(self):
        base, head = self.plain()
        text = head[self.ENTRY]
        for name, lead in (("Ask", "**Ask:** Should"), ("Context", "**Context:** The"),
                           ("Answers", "**Answers:** Ship"), ("Lifts", "**Lifts:** Ship")):
            for how, new in (("twice", f"**{name}:** again\n\n{lead}"), ("none", lead.replace(f"**{name}:** ", ""))):
                with self.subTest(name=name, how=how):
                    self.assertEqual(self.review(base, {**head, self.ENTRY: text.replace(lead, new, 1)}),
                                     [("ask-sections", f"{self.ENTRY} does not hold exactly one {name} section")])

    def test_an_item_file_that_reads_as_no_item(self):
        base, head = self.plain()
        for text in ("", "hello\n"):
            with self.subTest(text=text):
                self.assertEqual(self.review(base, {**head, self.ITEM: text}),
                                 [("ask-item", f"{self.ITEM} does not read as an item whose id carries its Added "
                                               "day")])

    def test_an_item_whose_added_day_is_not_its_ids(self):
        base, head = self.plain()
        for day in ("2026-01-14", "2026-01-16"):
            text = head[self.ITEM].replace("**Added:** 2026-01-15", f"**Added:** {day}")
            with self.subTest(day=day):
                self.assertEqual(self.review(base, {**head, self.ITEM: text}),
                                 [("ask-item", f"{self.ITEM} does not read as an item whose id carries its Added "
                                               "day")])

    def test_text_more_or_less_than_the_writers(self):  # an item that says more sorts after it, one cut short is in it
        base, head = self.plain()
        item = head[self.ITEM]
        for text in (item + "\nmore\n", item + "\n", item.removesuffix("\n"), item.rpartition("**")[0]):
            with self.subTest(item=text):
                self.assertEqual(self.review(base, {**head, self.ITEM: text}),
                                 [("ask-item", f"{self.ITEM} is not the decide the sweep files, byte for byte")])
        self.assertEqual(self.review(base, {**head, self.ENTRY: head[self.ENTRY].removesuffix("\n")}),
                         [("ask-bytes", f"{self.ENTRY} is not what ask_gate writes, byte for byte")])

    def test_a_sweep_that_files_no_decide(self):  # a stale decide on the base board covers the gate already
        base, head = self.plain()
        stale = {L.BOARD_DIR + "/2026-01-12-0a0b0c0d.md":
                 "## An older question about the widget report\n\n**Kind:** decide\n**Added:** 2026-01-12\n"
                 "**Context:** TD-170 decision (pat)\n**Due:** 2026-02-01\n"
                 "**Answers:** Go — a session goes | Not yet — nobody goes\n"}
        self.assertEqual(self.review({**base, **stale}, {**head, **stale}),
                         [("ask-item", "the sweep files 0 decide items for TD-170, not one")])

    def test_the_sweeps_days_and_repo(self):
        item = ("## An older question about the widget report\n\n**Kind:** decide\n**Added:** 2026-01-12\n"
                "**Context:** {}\n**Due:** 2026-02-01\n**Answers:** Go — a session goes | Not yet — nobody goes\n{}")
        at = L.BOARD_DIR + "/2026-01-12-0a0b0c0d.md"
        none = [("ask-item", "the sweep files 0 decide items for TD-170, not one")]
        base, _ = self.plain()
        # D is the board's day: an answer dated after it is within the re-ask window of 0 days, one on it is not
        for day, t, d, want in (("16", "16", "15", none), ("16", "15", "16", []), ("15", "15", "15", [])):
            answered = {**base, at.replace("user_attention/", "user_attention/archive/2026-01/"): item.format(
                "TD-170 decision (pat)", f"**Decided:** 2026-01-{day} by pat — Not yet\n"
                                         f"**Closed:** 2026-01-{day} — kept waiting\n")}
            got = self.verdict(answered, self.asked(answered, f"2026-01-{t}", f"2026-01-{d}"), merged="2026-01-16")
            with self.subTest(answered=day, t=t, d=d):
                self.assertEqual(got["review"], want)
        # T is the Log's day: a kept-waiting line dated after it, likewise
        waited = {**base, self.ENTRY: base[self.ENTRY].rstrip("\n") + "\n- 2026-01-16: kept waiting: decision (pat) — "
                                                                      'by pat; answer "Not yet"\n'}
        for t, d, want in (("15", "16", none), ("16", "15", [])):
            got = self.verdict(waited, self.asked(waited, f"2026-01-{t}", f"2026-01-{d}"), merged="2026-01-16")
            with self.subTest(waited=t, d=d):
                self.assertEqual(got["review"], want)
        # repo: an item of this repo's board may name the entry by it
        named = {**base, at: item.format("acme/widgets#TD-170 decision (pat)", "")}
        self.assertEqual(self.review(named, self.asked(named)), none)

    def test_an_act_the_sweep_files_beside_the_decide(self):  # an earlier lift on a board no one reads: its audit
        base, _ = self.plain()
        base[self.ENTRY] = base[self.ENTRY].rstrip("\n") + ('\n- 2026-01-11: gate lifted: decision (pat) — by pat; '
                                                            'answer "Go"; board gadgets\n')
        head = self.asked(base)
        got = L.sweep([head[self.ENTRY]], [L._tree_board(base, "acme/widgets")], {}, "2026-01-15", "2026-01-15",
                      reask_days=0, repo="acme/widgets")
        self.assertEqual(sorted(x["kind"] for its in got["to_file"].values() for x in its), ["act", "decide"])
        self.assertEqual(self.verdict(base, head), self.CARVES)

    def test_a_sweep_that_files_several_decides(self):  # no tree reaches it: the entry carries one gate
        base, head = self.plain()
        real = L.sweep

        def twice(*a, **k):
            got = real(*a, **k)
            return {**got, "to_file": {u: its + its for u, its in got["to_file"].items()}}
        try:
            L.sweep = twice
            got = self.review(base, head)
        finally:
            L.sweep = real
        self.assertEqual(got, [("ask-item", "the sweep files 2 decide items for TD-170, not one")])

    def test_an_item_that_is_refused(self):  # each name is a person's, and holds an id beside the entry's own
        base, _ = self.plain()
        board = L.BOARD_DIR + "/README.md"
        for person in ("TD-5", "x.TD-5", "pat-TD-5"):
            asks = {**base, board: base[board].replace("People: pat, sam", f"People: pat, sam, {person}")}
            with self.subTest(person=person):
                got = self.verdict(asks, self.asked(asks, person=person), person=person)
                self.assertEqual(got, {"carve_out": False, "flags": [], "review": [
                    ("ask-item", "the sweep's item is refused: a decide that lifts a gate names exactly one entry in "
                                 "its context")]})

    def test_a_sweep_that_is_refused(self):  # no tree reaches it (see the class)
        base, head = self.plain()
        real = L.sweep

        def refuse(*a, **k):
            raise L.Refused("no such sweep")
        try:
            L.sweep = refuse
            got = self.review(base, head)
        finally:
            L.sweep = real
        self.assertEqual(got, [("ask-item", "the sweep's item is refused: no such sweep")])

    def test_a_flag_is_a_reason(self):  # the question uncovers an earlier TD-180, which carries another decision
        gated = self.filed(180, "**Blocked by:** decision (sam)\n", "\n**Ask:** Go?\n")
        base = self.hiding(gated.replace("(sam)", "(kim)"), {"docs/ledger/TD-180.md": gated})
        got = self.verdict(base, self.asked(base))
        self.assertEqual([k for k, _ in got["flags"]], ["tripwire-unanswered"])
        self.assertEqual((got["carve_out"], got["review"]), (False, [("ask-flagged", "the tripwire flags the PR")]))
        head = self.asked(base)  # the flags are the tripwire's for the PR's own subject: it exempts a migration's
        got = L.ask_pr_verdict(base, head, [self.ENTRY, self.ITEM], "ledger: migrate v3.0 (3 entries)", 1, "2026-01-15",
                               "2026-01-15", "acme/widgets")
        self.assertEqual((got["flags"], [k for k, _ in got["review"]]), ([], ["ask-subject"]))


class UnknownStatus(unittest.TestCase):
    """v2.4, TD-039: an archived blocker's Status word this reader does not know keeps the block."""
    LEDGER = "# Ledger\n\nLedgerboard: 2\n\n## TD-001: Waits\n\n**Priority:** Medium\n**Blocked by:** {b}\n"

    def _picked(self, status, *, cross=False):
        if cross:
            got = L.pickable(self.LEDGER.format(b="acme/tools#TD-9"), "",
                             lambda item: {"state": "archived", "why": "", "status": status}, today=TODAY)
        else:
            arc = f"# Archive\n\n## TD-002: Archived\n\n**Status:** {status}\n"
            got = L.pickable(self.LEDGER.format(b="TD-002"), arc, today=TODAY)
        return [e["id"] for e in got["pickable"]] == ["TD-001"]

    def test_status_words_are_the_reader_s_known_words(self):
        # A word added to STATUS_WORDS is a word pickable() reads: as closed and done unless it joins
        # Superseded's or Dropped's rules. One outside it holds the block.
        for word in L.STATUS_WORDS:
            for cross in (False, True):
                with self.subTest(word=word, cross=cross):
                    self.assertEqual(self._picked(f"{word.capitalize()} 2026-01-05", cross=cross),
                                     word not in ("superseded", "dropped"))
        for cross in (False, True):
            with self.subTest(word="xyzzy", cross=cross):
                self.assertFalse(self._picked("Xyzzy 2026-01-05", cross=cross))

    def test_status_word_as_written(self):
        for status, want in (("**Withdrawn** 2026-01-05", "Withdrawn"), ("** Xyzzy", "**"), ("**Resolved**.", "Resolved**"),
                             ("Resolved) see", "Resolved)"), ("Done.", "Done"), (", ;", ""), ("", ""), (None, "")):
            with self.subTest(status=status):
                self.assertEqual(L._status_word(status), want)

    def test_unknown_word_is_an_error_on_an_edited_entry(self):
        arc = "# Archive\n\n## TD-002: Archived\n\n**Status:** Xyzzy 2026-01-05\n"
        led = self.LEDGER.format(b="TD-002")
        for old, level in (("", "error"), (led, "info")):  # a new entry; a standing one
            with self.subTest(level=level):
                recs = [r for r in L.check(led, arc, old, today=TODAY) if r["kind"] == "blocker-unknown-status"]
                self.assertEqual([(r["id"], r["level"]) for r in recs], [("TD-001", level)])
                self.assertIn("(Xyzzy)", recs[0]["text"])


class MissingPreambleLines(unittest.TestCase):  # TD-248: only a missing `People:` is named, under its file's path
    def test_a_board_with_neither_line(self):
        files = {"board/README.md": "# Needs the user\n\nLedgerboard: 3\n"}
        for board, path in ((L.load_board("board", L._tree_ls(files), files.get), "README.md"),
                            (v2board("# Needs the user\n"), "board.md")):
            with self.subTest(path=path):
                (named, problem), = L.people_problems(board)
                self.assertEqual(named, path)
                self.assertTrue(problem.startswith("ℹ people: no `People:` line"), problem)
                self.assertEqual(L.answered_by_problems(board), [])


class SplitBoard(unittest.TestCase):  # v3.0 (TD-108, TD-098's B5): split_board() then load_board() gives the items back
    @staticmethod
    def boards():
        """(name, board, archive) of every fixture board that splits: each fixtures/board/ case with a `.v3/`, and
        each accepted fixtures/board_split/ case."""
        fx = ROOT / "fixtures"
        for md in sorted((fx / "board").iterdir()):
            if md.name.endswith(".v3") or not (md.with_name((md.stem if md.is_file() else md.name) + ".v3")).is_dir():
                continue
            path = md / "board.md" if md.is_dir() else md
            arch = Path(str(path)[:-3] + "_archive.md")
            yield md.name, path.read_text(encoding="utf-8"), arch.read_text(encoding="utf-8") if arch.exists() else ""
        for case in sorted((fx / "board_split").iterdir()):
            if "refused" in json.loads((case / "expected.json").read_text(encoding="utf-8")):
                continue
            arch = case / "archive.md"
            yield (case.name, (case / "board.md").read_text(encoding="utf-8"),
                   arch.read_text(encoding="utf-8") if arch.exists() else "")

    def test_a_split_reads_back_the_items(self):
        day = date(2026, 1, 15)
        n = 0
        for name, board, archive in self.boards():
            n += 1
            files = L.split_board(board, archive)
            old = L._read_board_file("board.md", board, archive, 2)
            new = L.load_board("", L._dict_ls(files), files.get)

            def recs(items):
                return {it.id: {k: v for k, v in L.item_record(it, day).items() if k not in ("path",)}
                        for it in items}
            self.assertEqual(recs(old.items), recs(new.items), name)
            self.assertEqual(recs(old.closed), recs(new.closed), name)
            self.assertTrue(all(t.endswith("\n") and "\r" not in t for t in files.values()), name)
        self.assertGreater(n, 20)

    def test_a_crlf_board_splits_to_lf(self):
        board = "# B\r\n\r\n- [ ] act 2026-01-05 (n/a) — Ship it. Context: TD-1. Due: 2026-01-20.\r\n  - a note\r\n"
        files = L.split_board(board)
        self.assertEqual(files, L.split_board(board.replace("\r\n", "\n")))
        self.assertFalse(any("\r" in t for t in files.values()))

    def test_a_field_name_in_a_lines_words_splits_without_a_fault(self):  # TD-257: v2.x's item_problem() refused each
        line = "- [ ] decide 2026-01-05 (n/a) — {} Context: {}. Due: 2026-01-20. Answers: {} | No.\n"
        for text, context, label in (("Say —Parts: x.", "TD-1", "Go"), ("Say\u00a0Parts: x.", "TD-1", "Go"),
                                     ("Say go.", "TD-1 —Doer: x", "Go"), ("Say go.", "TD-1", "Go\u00a0Parts: x"),
                                     ("Parts: x.", "TD-1", "Go"), ("Say go.", "Doer: x", "Go"),
                                     ("Say go.", "TD-1", "Parts: x")):
            with self.subTest(text=text, context=context, label=label):
                files = L.split_board("# B\n\n" + line.format(text, context, label))
                (item,) = [t for p, t in files.items() if p != L.BOARD_README]
                self.assertIsNone(L.item_file_problem(item))
                for words in (f"## {text}\n".replace("\u00a0", " "),  # the split folds a title's whitespace
                              f"**Context:** {context}\n", f"**Answers:** {label} | No\n"):
                    self.assertIn(words, item)

    def test_a_host_run_on_needs_a_space(self):  # v3.3 (TD-131): words glued to a backticked host are the rest
        board = "# B\n\n- [ ] act 2026-01-05 (session s-1 on `host-a`x, y) — Ship it. Context: TD-1. Due: 2026-01-20.\n"
        whys = [n[3] for n in L.split_board_notes(L.split_board(board), board)]
        self.assertIn("head text not carried: x, y", whys)
        self.assertFalse(any(w.startswith("host kept") for w in whys))
        self.assertEqual(L._head_extra("- [ ] act 2026-01-05 (session s-1 on `h` a  b; c) — T."), ("a b", "c"))

    def test_the_stub(self):
        self.assertEqual(L.board_stub("Needs the user", "user_attention"),
                         "# Needs the user\n\nLedgerboard: 3\n\nThis board is the directory "
                         "[user_attention/](user_attention/), one file per item (ledgerboard v3.0).\n")



class LedgerReadmeTemplate(unittest.TestCase):  # TD-171: the template docs/ledger/README.md teaches passes check()
    def test_an_entry_written_from_the_template_has_no_flag(self):
        text = (ROOT / "docs" / "ledger" / "README.md").read_text(encoding="utf-8")
        start = text.index("<!-- Entry template")
        entry = text[text.index("## LB-001:", start):text.index("\nNotes:", start)].strip() + "\n"
        stubs = "".join(f"## TD-00{n}: stub\n\n**Priority:** Low\n**Status:** Open\n\n**Why:** w.\n\n" for n in (2, 3))
        old = "# Ledger\n\nLedgerboard: 2\n\nPrefix: LB\n\n" + stubs
        recs = L.check(old + entry, "", old=old, today="2026-01-15")
        self.assertEqual([r["text"] for r in recs if r["id"] == "LB-001"], [])
        self.assertEqual(L.canonical(entry), entry)

    def test_the_notes_name_every_retired_word_and_grade_it_as_check_does(self):  # TD-300
        text = (ROOT / "docs" / "ledger" / "README.md").read_text(encoding="utf-8")
        notes = text[text.index("- Retired words are never written"):text.index("- `Type` is debt")]
        fields, gates, status = (" ".join(part.split()) for part in notes.split("\n  - ")[1:])
        today = (*L.STAGE_WORDS, "done", "moved", "obe")
        self.assertEqual(set(L.STATUS_WORDS) - {"open", "resolved", "superseded", "dropped"}, set(today))
        for part, words in ((fields, L.RETIRED_FIELDS), (gates, (*L.RETIRED_GATES, *L.RETIRED_ROLES)), (status, today)):
            for word in words:
                self.assertIn(f"`{word}`", part.lower())

        def errors(header):
            head = {"Priority": "Low", "Status": "Open", **header}
            entry = "## TD-001: T\n\n" + "".join(f"**{k}:** {v}\n" for k, v in head.items()) + "\n**Why:** w.\n"
            ledger = "# Ledger\n\nLedgerboard: 2\n\n" + entry
            recs = L.check(ledger, "", today="2026-01-15")
            return {r["level"] == "error" for r in recs if "retired" in r["text"].lower()}
        self.assertIn("Four header fields, each an error", fields)
        self.assertEqual(len(L.RETIRED_FIELDS), 4)
        for field in L.RETIRED_FIELDS:
            self.assertEqual(errors({field.capitalize(): "x"}), {True}, field)
        self.assertIn("each is a note, not an error", gates)
        for item in (*L.RETIRED_GATES, *(f"decision ({r})" for r in L.RETIRED_ROLES)):
            self.assertEqual(errors({"Blocked by": item}), {False}, item)
        self.assertIn("after it on the line, is an error", gates)
        self.assertEqual(errors({"Blocked by": "decision (pat) which one"}), {True})
        self.assertIn("each an error", status)
        for word in today:
            self.assertEqual(errors({"Status": word.capitalize()}), {True}, word)


class ItemFileContextPeriod(unittest.TestCase):  # TD-186: an item file's Context is recorded as written
    FILE = "## Do it\n\n**Kind:** act\n**Added:** 2026-11-01\n**Context:** TD-001.\n**Due:** 2026-11-05\n"

    def test_a_final_period_typed_by_hand_is_kept_and_passes_the_file_check(self):
        self.assertIsNone(L.item_file_problem(self.FILE))
        item = L.parse_item(self.FILE, "2026-11-01-0123abcd.md")
        assert item is not None
        rec = L.item_record(item, date(2026, 11, 2))
        self.assertEqual((rec["context"], rec["refs"]), ("TD-001.", ["TD-001"]))

    def test_the_writer_drops_one_final_period_so_it_can_write_one(self):
        self.assertEqual(L.item_file("Do it", "2026-11-05", "2026-11-01", None, None, "TD-001..", kind="act"),
                         self.FILE)
        item = L.parse_item(L.item_file("Do it", "2026-11-05", "2026-11-01", None, None, "TD-001.", kind="act"))
        assert item is not None
        self.assertEqual(item.context, "TD-001")


class OpenTwinNotes(unittest.TestCase):
    """What ``split_board_notes()`` says an open twin holds that its closed twin does not (SPEC *Migration*)."""

    LINE = "act 2026-01-05 (n/a) — Ship the widget. Context: TD-1."

    def notes(self, open_tail="", closed_tail="", open_detail="", closed_detail=""):
        board = (f"# Board\n\n- [ ] {self.LINE}{open_tail}\n{open_detail}"
                 f"- [x] {self.LINE}{closed_tail} Closed: 2026-01-12 — shipped.\n{closed_detail}")
        files = L.split_board(board)
        return [why for *_, why in L.split_board_notes(files, board) if why.startswith("open twin's")]

    def test_a_due_date_the_closed_twin_lacks_or_differs_in_is_noted(self):
        for closed in ("", " Due: 2026-01-21."):
            with self.subTest(closed):
                self.assertEqual(self.notes(" Due: 2026-01-20.", closed), ["open twin's line not carried"])
        self.assertEqual(self.notes(" Due: 2026-01-20.", " Due: 2026-01-20."), [])
        self.assertEqual(self.notes("", " Due: 2026-01-20."), [])

    def test_a_hide_until_date_the_closed_twin_lacks_or_differs_in_is_noted(self):
        due = " Due: 2026-01-20."
        hide = due + " Hide until: 2026-01-15."
        for closed in (due, due + " Hide until: 2026-01-16."):
            with self.subTest(closed):
                self.assertEqual(self.notes(hide, closed), ["open twin's line not carried"])
        self.assertEqual(self.notes(hide, hide), [])

    def test_a_detail_is_noted_only_where_the_open_one_holds_another(self):
        one, other = "  - **Context:** one note.\n", "  - **Context:** another note.\n"
        self.assertEqual(self.notes(open_detail=other, closed_detail=one), ["open twin's detail not carried"])
        self.assertEqual(self.notes(open_detail=one, closed_detail=one), [])
        self.assertEqual(self.notes(closed_detail=one), [])

