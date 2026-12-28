"""A repo's own short name in place of ``TD`` (v4.0, SPEC *An entry's id*): the ``Prefix:`` line, version 4, ids of
both forms through the writers, takes, subjects and the board, and each named fault."""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import ledgerboard as L  # noqa: E402
from ledgerboard import Refused  # noqa: E402
from ledgerboard import board as B  # noqa: E402
from ledgerboard import ledger as W  # noqa: E402

TODAY = "2026-01-15"
README = "# Ledger\n\nLedgerboard: 4\n\nPrefix: SL\n"
NONCE = "1a" * 16


def entry(tid: str, extra: str = "", status: str = "Open", title: str = "The totals are wrong") -> str:
    return (f"## {tid}: {title}\n\n**Priority:** Medium\n**Added:** 2026-01-02\n**Status:** {status}\n{extra}\n"
            "**Why:** they are added by hand.\n")


def ledger(tmp: str, files: dict, readme: str = README) -> str:
    d = os.path.join(tmp, "docs", "ledger")
    os.makedirs(os.path.join(d, "archive"))
    for name, text in {"README.md": readme, **files}.items():
        Path(d, name).write_text(text, encoding="utf-8")
    return d


def mixed(tmp: str, readme: str = README) -> str:
    return ledger(tmp, {"TD-001.md": entry("TD-001"), "SL-002.md": entry("SL-002", "**Blocked by:** TD-001\n"),
                        "archive/TD-003.md": entry("TD-003", status="Resolved 2026-01-03"),
                        "archive/SL-004.md": entry("SL-004", status="Resolved 2026-01-04")}, readme)


def read(*parts: str) -> str:
    return Path(*parts).read_text(encoding="utf-8")


def files(d: str) -> dict:
    return {p.relative_to(d).as_posix(): p.read_text(encoding="utf-8") for p in sorted(Path(d).rglob("*"))
            if p.is_file()}


def run(main, *argv: str) -> tuple:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(list(argv))
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()


def flags(d: str, old: str | None = None) -> list:
    led = W.Ledger.open(d)
    text, arch = led.texts()
    return L.check(text, arch, old, rank_text=led.rank(), today=TODAY)


def errors(d: str, old: str | None = None) -> dict:
    return {r["kind"]: r["text"] for r in flags(d, old) if r["level"] == "error"}


class Line(unittest.TestCase):
    def test_prefixes_current_first_and_td_last(self):
        self.assertEqual(L.prefixes("# L\n"), ("TD",))
        self.assertEqual(L.prefixes("# L\n\nLedgerboard: 4\n"), ("TD",))
        self.assertEqual(L.prefixes("# L\n\nLedgerboard: 4\nPrefix: SHL, SL\n"), ("SHL", "SL", "TD"))

    def test_a_line_in_a_comment_or_below_an_entry_is_none(self):
        self.assertEqual(L.prefixes("<!-- \nPrefix: SL\n-->\n\n## TD-001: x\n\nPrefix: LB\n"), ("TD",))

    def test_each_bad_line_is_named(self):
        for line, said in (("Prefix: sl", "capital letters"), ("Prefix: S", "capital letters"),
                           ("Prefix: ABCDEFG", "capital letters"), ("Prefix: S1", "capital letters"),
                           ("Prefix:", "capital letters"), ("Prefix: TD", "never written"),
                           ("Prefix: UTF", "refused"), ("Prefix: SHA", "refused"), ("Prefix: SL, SL", "twice"),
                           ("Prefix: SL\nPrefix: LB", "second")):
            with self.subTest(line=line), tempfile.TemporaryDirectory() as tmp:
                d = ledger(tmp, {}, f"# Ledger\n\nLedgerboard: 4\n{line}\n")
                self.assertIn(said, errors(d)["prefix-line"])

    def test_names_come_from_the_first_line_alone(self):
        self.assertEqual(L.prefixes("# L\n\nLedgerboard: 4\nPrefix: SL\nPrefix: LB\n"), ("SL", "TD"))
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, {}, "# Ledger\n\nLedgerboard: 4\nPrefix: SL\nPrefix: SL\n")
            self.assertNotIn("twice", errors(d)["prefix-line"])

    def test_the_refused_words(self):
        self.assertEqual(" ".join(sorted(L.REFUSED_PREFIXES)),
                         "AES BASE CP CVE CWE EC GMT GPT HTTP IEEE IPV ISO MD PEP PR RFC RSA SHA SSL TLS USB UTC UTF")

    def test_a_line_under_a_lower_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = mixed(tmp, "# Ledger\n\nLedgerboard: 2\nPrefix: SL\n")
            self.assertIn("Ledgerboard: 4", errors(d)["prefix-version"])

    def test_an_entry_with_a_prefix_not_listed_is_read_and_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = mixed(tmp, "# Ledger\n\nLedgerboard: 4\n")
            self.assertEqual([e["id"] for e in L.entries(W.Ledger.open(d).texts()[0])], ["TD-001", "SL-002"])
            self.assertIn("SL is no prefix of this ledger, which has TD", errors(d)["prefix-unlisted"])

    def test_a_name_dropped_while_in_use(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = mixed(tmp)
            old = W.Ledger.open(d).texts()[0]
            Path(d, "README.md").write_text("# Ledger\n\nLedgerboard: 4\nPrefix: LB\n", encoding="utf-8")
            self.assertIn("dropped SL", errors(d, old)["prefix-dropped"])

    def test_a_heading_unlike_its_file_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, {"SL-002.md": entry("TD-002")})
            self.assertEqual(L.v2_problems(d, B.fs_ls, B.fs_read),
                             [f"{d}/SL-002.md: must open with its one `## SL-2:` heading (found TD-002)"])

    def test_one_number_is_one_entry_whatever_its_prefix(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, {"TD-002.md": entry("TD-002"), "SL-002.md": entry("SL-002")})
            self.assertIn("has a file already", L.v2_problems(d, B.fs_ls, B.fs_read)[0])


class Version(unittest.TestCase):
    def test_the_ledger_reads_4_and_no_ledger_declares_3(self):
        self.assertIsNone(L.version_problem("Ledgerboard: 4\n"))
        self.assertIn("a board's version", L.version_problem("Ledgerboard: 3\n") or "")
        self.assertIn("newer than", L.version_problem("Ledgerboard: 5\n") or "")
        with self.assertRaises(Refused):
            L.ids_held({"docs/ledger/README.md": "Ledgerboard: 3\n"})

    def test_a_ledger_at_4_with_no_line_is_on_td(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, {"TD-001.md": entry("TD-001")}, "# Ledger\n\nLedgerboard: 4\n")
            self.assertEqual(errors(d), {})


class Ids(unittest.TestCase):
    def test_a_mixed_ledger_reads_clean_open_and_archived(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = mixed(tmp)
            self.assertEqual(errors(d), {})
            text, arch = W.Ledger.open(d).texts()
            got = L.pickable(text, arch, today=TODAY)
            self.assertEqual({e["id"]: e["blocked_by"] for e in got["entries"]}, {"TD-001": [], "SL-002": ["TD-001"]})
            self.assertEqual(L.ids_held(files(d)), {1, 2, 3, 4})

    def test_a_directory_counts_a_heading_under_a_scope_s_name(self):
        files = {"archive": "## SL-700: archived\n", "ledger": "Ledgerboard: 4\n"}
        self.assertEqual(L.ids_held(files), set())
        with L.prefixed(["SL"]):
            self.assertEqual(L.ids_held(files), {700})

    def test_a_wrong_prefix_finds_the_entry_and_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = mixed(tmp)
            old = W.Ledger.open(d).texts()[0]
            Path(d, "TD-001.md").write_text(entry("TD-001", "**Blocked by:** TD-002\n**Part of:** TD-002\n"),
                                            encoding="utf-8")
            Path(d, "SL-002.md").write_text(entry("SL-002"), encoding="utf-8")
            text, arch = W.Ledger.open(d).texts()
            got = L.pickable(text, arch, today=TODAY)
            rec = next(e for e in got["entries"] if e["id"] == "TD-001")
            self.assertEqual((rec["blocked_by"], rec["part_of"]), (["TD-002"], "TD-002"))
            wrong = [r for r in flags(d, old) if r["kind"] == "wrong-prefix"]
            self.assertEqual([(r["field"], r["level"]) for r in wrong], [("part of", "error"), ("blocked by", "error")])
            self.assertIn("the entry is SL-002", wrong[0]["text"])
            self.assertEqual({r["level"] for r in flags(d) if r["kind"] == "wrong-prefix"}, {"info"})

    def test_a_wrong_prefix_on_a_successor_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = mixed(tmp)
            Path(d, "archive", "SL-004.md").write_text(entry("SL-004", status="Superseded 2026-01-04 by TD-2"),
                                                       encoding="utf-8")
            self.assertEqual([r["id"] for r in flags(d) if r["kind"] == "wrong-prefix"], ["SL-004"])

    def test_a_prefix_the_ledger_never_had_finds_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, {"SL-001.md": entry("SL-001"), "SL-002.md": entry("SL-002", "**Blocked by:** XY-1\n")})
            text, arch = W.Ledger.open(d).texts()
            got = L.pickable(text, arch, rank_text="XY-1: 1\n", today=TODAY)
            self.assertIn("SL-002", [e["id"] for e in got["blocked"]])
            self.assertIn("XY is no prefix", errors(d)["blocked-unknown"])
            self.assertTrue(any("rank line XY-1" in f for f in got["flags"]))

    def test_a_wrong_prefix_on_a_successor_is_an_error_where_the_edit_archived_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = mixed(tmp)
            Path(d, "SL-005.md").write_text(entry("SL-005"), encoding="utf-8")
            old = W.Ledger.open(d).texts()[0]
            os.remove(os.path.join(d, "SL-005.md"))
            for to, said in (("TD-2", "the entry is SL-002"), ("XY-2", "XY is no prefix")):
                Path(d, "archive", "SL-005.md").write_text(entry("SL-005", status=f"Superseded 2026-01-04 by {to}"),
                                                           encoding="utf-8")
                self.assertIn(said, errors(d, old)["wrong-prefix"])

    def test_an_unlisted_rank_line_hides_no_other(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = mixed(tmp)
            text, arch = W.Ledger.open(d).texts()
            got = L.pickable(text, arch, rank_text="XY-2: 1\nSL-002: 2\n", today=TODAY)
            self.assertEqual(next(e for e in got["blocked"] if e["id"] == "SL-002")["key"], "2")
            with self.assertRaises(Refused):
                L.respace("XY-2: 1\nSL-002: 2\n", text)

    def test_another_repos_prefix_it_lacks_is_unresolved(self):
        text = entry("TD-001", "**Blocked by:** acme/tools#SL-12\n")
        got = L.pickable(text, "", lambda item: {"state": "open", "prefixes": ("LB",)}, today=TODAY)
        self.assertIn("SL is no prefix of that repo, which has LB, TD", " ".join(got["flags"]))
        self.assertEqual(got["blocked"][0]["cross_repo"][0]["state"], "unresolved")

    def test_another_repos_prefix_it_has_keeps_the_resolvers_answer(self):
        text = entry("TD-001", "**Blocked by:** acme/tools#SL-12\n")
        got = L.pickable(text, "", lambda item: {"state": "open", "prefixes": ("SL",)}, today=TODAY)
        self.assertEqual(got["blocked"][0]["cross_repo"][0]["state"], "open")

    def test_only_another_repos_id_is_compared_without_the_repos_case(self):
        self.assertEqual(L.ref_key("Acme/Tools#SL-12"), "acme/tools#SL-12")
        for ref in ("PR#12", "Not A Repo#TD-1", "TD-1"):
            with self.subTest(ref=ref):
                self.assertEqual(L.ref_key(ref), ref)

    def test_a_blocker_with_an_unlisted_prefix_makes_no_dependent(self):
        text = README + entry("SL-001") + entry("SL-002", "**Blocked by:** XY-1\n") + entry("SL-003", "**Blocked by:** SL-1\n")
        self.assertEqual(L.dependents(text, "SL-001"), ["SL-003"])

    def test_an_archives_successor_with_an_unlisted_prefix_is_not_followed(self):
        archive = entry("SL-002", status="Superseded 2026-01-04 by XY-3")
        text = README + entry("SL-001") + entry("SL-003")
        with self.assertRaisesRegex(Refused, "cannot be resolved"):
            L.archive_plan(text, archive, "SL-001", superseded_by="SL-002")

    def test_prose_reads_td_and_the_ledgers_own_prefixes_alone(self):
        ctx = "UTF-8 and SHA-256 say LB-4 of XSL-9, TD-2 and SL-3"
        self.assertEqual(L.context_refs(ctx), ["TD-2"])
        with L.prefixed(L.prefixes("Prefix: SL\n")):
            self.assertEqual(L.context_refs(ctx), ["TD-2", "SL-3"])
            self.assertEqual(L.context_refs("acme/tools#LB-4"), ["acme/tools#LB-4"])
        self.assertEqual(L.title_problems("Hash it with SHA-256 as LB-4 says"), [])
        self.assertEqual(len(L.title_problems("Do what acme/tools#LB-4 says")), 1)  # by shape, no scope
        with L.prefixed(("SL",)):
            self.assertEqual(len(L.title_problems("Do what SL-3 says")), 1)


class Writers(unittest.TestCase):
    """Each id as its entry's heading spells it, typed in any case and with any prefix the ledger lists."""

    def test_new_set_note_edit_archive_and_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = mixed(tmp)
            why = os.path.join(tmp, "why")
            Path(why).write_text("A reason.\n", encoding="utf-8")
            at = ("--ledger", d, "--today", TODAY)
            code, _, err = run(W.main, "new", "--id", "sl-5", "--title", "A new one", "--priority", "Low",
                               "--why", why, "--blocked-by", "sl-1", "--part-of", "td-2", *at)
            self.assertEqual(code, 0, err)
            self.assertIn("**Blocked by:** TD-001\n**Part of:** SL-002\n", read(d, "SL-005.md"))
            code, _, err = run(W.main, "set", "td-5", "--blocked-by", "td-1", *at)
            self.assertEqual(code, 0, err)
            self.assertIn("## SL-005:", read(d, "SL-005.md"))
            self.assertIn("**Blocked by:** TD-001\n", read(d, "SL-005.md"))
            self.assertEqual(run(W.main, "note", "sl-1", "words", *at)[0], 0)
            code, _, err = run(W.main, "archive", "SL-1", "--why", "done", *at)
            self.assertEqual(code, 0, err)
            self.assertIn("## TD-001:", read(d, "archive", "TD-001.md"))
            self.assertEqual(run(W.main, "reopen", "td-1", "--why", "not done", *at)[0], 0)
            self.assertIn("## TD-001:", read(d, "TD-001.md"))
            self.assertEqual(errors(d), {})

    def test_superseded_by_is_spelled_and_followed(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = mixed(tmp)
            code, _, err = run(W.main, "archive", "td-1", "--why", "moved", "--superseded-by", "td-2", "--ledger", d,
                               "--today", TODAY)
            self.assertEqual(code, 1, err)  # its successor waits on it
            Path(d, "SL-002.md").write_text(entry("SL-002"), encoding="utf-8")
            code, _, err = run(W.main, "archive", "td-1", "--why", "moved", "--superseded-by", "td-2", "--ledger", d,
                               "--today", TODAY)
            self.assertEqual(code, 0, err)
            self.assertIn("**Status:** Superseded 2026-01-15 by SL-002", read(d, "archive", "TD-001.md"))

    def test_renumber_to_the_take(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = mixed(tmp)
            Path(d, "TD-006.md").write_text(entry("TD-006", "**Blocked by:** TD-2\n", title="Waits"), encoding="utf-8")
            Path(d, "rank.yml").write_text("SL-002: 1\n", encoding="utf-8")
            code, out, err = run(W.main, "renumber", "sl-2", "--id", "sl-9", "--ledger", d, "--today", TODAY,
                                 "--json")
            self.assertEqual(code, 0, err)
            self.assertIn("## SL-009:", read(d, "SL-009.md"))
            self.assertIn("**Blocked by:** SL-009\n", read(d, "TD-006.md"))
            self.assertEqual(read(d, "rank.yml"), "SL-009: 1\n")
            self.assertEqual(json.loads(out)["was"], "SL-002")

    def test_an_unlisted_prefix_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = mixed(tmp)
            code, _, err = run(W.main, "note", "XY-2", "words", "--ledger", d)
            self.assertEqual(code, 2)
            self.assertIn("XY is no prefix of this ledger, which has SL, TD", err)

    def test_a_typed_blocker_or_parent_that_is_not_to_be_respelled(self):
        # (flag, typed, the exit, what is said of the id): none becomes one of this ledger's entries
        another = "its Part of names {}, another repo's entry"
        cases = (("--blocked-by", "lb-1", 1, "cannot read Blocked by item 'lb-1'"),  # never had: as typed
                 ("--part-of", "lb-1", 1, "its Part of cannot read 'lb-1'"),
                 ("--blocked-by", "o/x#lb-1", 3, "needs: o/x#LB-1"),  # another repo's: its capitals, its repo kept
                 ("--part-of", "o/x#lb-1", 1, another.format("o/x#LB-1")),
                 ("--blocked-by", "o/x#td-1", 3, "needs: o/x#TD-1"),  # though this ledger has that number
                 ("--part-of", "o/x#td-1", 1, another.format("o/x#TD-1")))
        for flag, typed, exit_code, said in cases:
            with self.subTest(flag=flag, typed=typed), tempfile.TemporaryDirectory() as tmp:
                d = ledger(tmp, {"TD-001.md": entry("TD-001"), "SL-002.md": entry("SL-002")})
                before = files(d)
                code, _, err = run(W.main, "set", "sl-2", flag, typed, "--ledger", d, "--today", TODAY)
                self.assertEqual(code, exit_code, err)
                self.assertIn(said, err)
                self.assertEqual(files(d), before)

    def test_an_id_spelled_as_its_heading_keeps_its_padding(self):
        for flag, field in (("--blocked-by", "Blocked by"), ("--part-of", "Part of")):
            with self.subTest(flag=flag), tempfile.TemporaryDirectory() as tmp:
                d = ledger(tmp, {"TD-001.md": entry("TD-001"), "SL-002.md": entry("SL-002")})
                code, _, err = run(W.main, "set", "sl-2", flag, "TD-0001", "--ledger", d, "--today", TODAY)
                self.assertEqual(code, 0, err)
                self.assertIn(f"**{field}:** TD-0001\n", read(d, "SL-002.md"))

    def test_an_unlisted_successor_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = mixed(tmp)
            before = files(d)
            code, _, err = run(W.main, "archive", "sl-2", "--why", "moved", "--superseded-by", "LB-1", "--ledger", d,
                               "--today", TODAY)
            self.assertEqual(code, 2, err)
            self.assertIn("LB is no prefix of this ledger, which has SL, TD", err)
            self.assertEqual(files(d), before)

    def test_what_is_no_id_is_refused(self):
        for typed in ("nonsense", "\u017fl-1"):  # the long s is SL's S in capitals
            with self.subTest(typed=typed), tempfile.TemporaryDirectory() as tmp:
                d = mixed(tmp)
                before = files(d)
                code, _, err = run(W.main, "note", typed, "words", "--ledger", d)
                self.assertEqual(code, 2, err)
                self.assertIn(f"an entry's id is TD-n, n from 1, not {typed!r}", err)
                self.assertEqual(files(d), before)

    def test_an_archive_leaves_a_blocker_with_an_unlisted_prefix(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, {"SL-001.md": entry("SL-001"), "SL-002.md": entry("SL-002"),
                             "SL-003.md": entry("SL-003", "**Blocked by:** XY-1\n")})
            code, _, err = run(W.main, "archive", "SL-1", "--why", "moved", "--superseded-by", "SL-2", "--ledger", d,
                               "--today", TODAY)
            self.assertEqual(code, 0, err)
            self.assertIn("**Blocked by:** XY-1\n", read(d, "SL-003.md"))

    def test_rank_refuses_an_unlisted_prefix(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = mixed(tmp)
            rank = os.path.join(d, "rank.yml")
            Path(rank).write_text("SL-002: 1\n", encoding="utf-8")
            for how in (("--action", "rank", "--set", "XY-2=1"), ("--action", "rank", "--set", "XY-77=3"),
                        ("--action", "prune", "--drop", "XY-2")):
                with self.subTest(how=how):
                    code, _, err = run(B.main, "rank", "--rank", rank, *how, "--tool", "t")
                    self.assertEqual(code, 1, err)
                    self.assertIn("XY is no prefix of this ledger, which has SL, TD", err)
                    self.assertEqual(read(rank), "SL-002: 1\n")

    def test_rank_lines_and_the_queue_subject(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = mixed(tmp)
            rank = os.path.join(d, "rank.yml")
            code, out, err = run(B.main, "rank", "--rank", rank, "--action", "rank", "--set", "td-2=1",
                                 "--set", "sl-1=2", "--tool", "t", "--json")
            self.assertEqual(code, 0, err)
            self.assertEqual([ln for ln in read(rank).splitlines() if not ln.startswith("#")],
                             ["SL-002: 1", "TD-001: 2"])
            said = json.loads(out)["subject"]
            self.assertEqual(said, "queue: rank TD-001, SL-002 (t)")
            self.assertEqual(L.subject_kind(said), "queue")
            self.assertEqual(L.rank(read(rank))[0], {"SL-002": "1", "TD-001": "2"})

    def test_a_rank_file_named_from_inside_the_ledger_takes_the_entrys_spelling(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = mixed(tmp)
            here = os.getcwd()
            os.chdir(d)
            try:
                code, _, err = run(B.main, "rank", "--rank", "rank.yml", "--action", "rank", "--set", "td-2=1",
                                   "--tool", "t")
            finally:
                os.chdir(here)
            self.assertEqual(code, 0, err)
            self.assertEqual(L.rank(read(d, "rank.yml"))[0], {"SL-002": "1"})

    def test_a_one_file_ledgers_rank_file_reads_that_ledgers_prefixes(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "technical_debt.md").write_text(README + "\n" + entry("SL-001"), encoding="utf-8")
            rank = os.path.join(tmp, "technical_debt_rank.yml")
            code, _, err = run(B.main, "rank", "--rank", rank, "--action", "rank", "--set", "sl-1=2", "--tool", "t")
            self.assertEqual(code, 0, err)
            self.assertEqual(L.rank(read(rank))[0], {"SL-1": "2"})

    def test_the_lift_subject(self):
        said = L.lift_subject("SL-002", "decision (pat)", "t")
        self.assertEqual(said, "t: lift decision (pat) on SL-002 (session n/a)")
        parts = L.lift_subject_parts(said)
        assert parts, said
        self.assertEqual(parts["id"], "SL-002")
        self.assertEqual(L.subject_kind(said), "lift")


class Answers(unittest.TestCase):
    OWN = "\n**Answers:** Go — a session builds it | Not yet — it waits\n"

    def test_an_entrys_own_answers_are_offered_under_its_prefix(self):
        for tid in ("TD-001", "SL-001"):
            with self.subTest(tid=tid), tempfile.TemporaryDirectory() as tmp:
                d = ledger(tmp, {f"{tid}.md": entry(tid) + self.OWN}, README + "People: pat\n")
                offered = L.entry_answers(entry(tid) + self.OWN)
                assert offered, tid
                self.assertEqual(len(offered["answers"]), 2)
                ask = os.path.join(tmp, "ask.md")
                Path(ask).write_text("Build it now?\n", encoding="utf-8")
                code, _, err = run(W.main, "set", tid, "--blocked-by", "decision (pat)", "--ask", ask, "--ledger", d,
                                   "--today", TODAY)
                self.assertEqual(code, 0, err)
                self.assertNotIn("answers-unusable", [r["kind"] for r in flags(d)])


class NoEdge(unittest.TestCase):
    def test_an_unlisted_part_holds_back_no_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, {"SL-002.md": entry("SL-002"), "SL-003.md": entry("SL-003", "**Part of:** XY-2\n")})
            code, _, err = run(W.main, "archive", "SL-2", "--why", "done", "--ledger", d, "--today", TODAY)
            self.assertEqual(code, 0, err)

    def test_an_unlisted_blocker_is_on_no_cycle_and_joins_no_card(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, {"SL-002.md": entry("SL-002", "**Blocked by:** XY-3\n"),
                             "TD-003.md": entry("TD-003", "**Blocked by:** SL-2\n")})
            text, arch = W.Ledger.open(d).texts()
            got = L.pickable(text, arch, today=TODAY)
            self.assertEqual([r for r in got["flag_recs"] if r["kind"] == "cycle"], [])
            self.assertEqual([e["id"] for e in got["entries"]], ["SL-002", "TD-003"])
            d2 = L.components(L.entries(text)[:1] + L.entries(entry("TD-003")), L.prefixes(text))
            self.assertEqual([g["ids"] for g in d2], [["SL-002"], ["TD-003"]])

    def test_an_unlisted_blocker_is_no_legacy_part(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, {"SL-001.md": entry("SL-001", "**Blocked by:** XY-2\n"),
                             "SL-002.md": entry("SL-002", "**Part of:** SL-1\n")})
            self.assertNotIn("legacy-part", [r["kind"] for r in flags(d)])

    def test_an_unlisted_part_of_holds_back_no_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, {"SL-001.md": entry("SL-001"), "SL-002.md": entry("SL-002", "**Part of:** XY-1\n")})
            text, arch = W.Ledger.open(d).texts()
            got = L.pickable(text, arch, today=TODAY)
            self.assertEqual([(e["id"], e["pickable"], e["parts_open"], e["part_of"]) for e in got["entries"]],
                             [("SL-001", True, [], None), ("SL-002", True, [], None)])
            self.assertIn("XY is no prefix of this ledger, which has SL, TD", errors(d)["part-of-item"])

    def test_an_unlisted_blocker_orders_nothing_inside_a_card(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, {"SL-001.md": entry("SL-001", "**Blocked by:** SL-2\n"),
                             "SL-002.md": entry("SL-002", "**Blocked by:** XY-1\n")})
            text, arch = W.Ledger.open(d).texts()
            got = L.pickable(text, arch, today=TODAY)
            self.assertEqual([e["id"] for e in got["entries"]], ["SL-002", "SL-001"])

    def test_components_keeps_another_repos_blocker(self):
        text = entry("SL-001", "**Blocked by:** acme/tools#TD-5, XY-1\n")
        got = L.components(L.entries(text), ("SL", "TD"))
        self.assertEqual([(g["cross_repo"], g["others"]) for g in got], [(["acme/tools#TD-5"], [])])

    def test_an_untouched_archived_successor_stays_information(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = mixed(tmp)
            Path(d, "archive", "SL-004.md").write_text(entry("SL-004", status="Superseded 2026-01-04 by TD-2"),
                                                       encoding="utf-8")
            old = W.Ledger.open(d).texts()[0]
            wrong = [r for r in flags(d, old) if r["kind"] == "wrong-prefix"]
            self.assertEqual([(r["id"], r["level"], r["standing"]) for r in wrong], [("SL-004", "info", True)])

    def test_new_filed_while_on_nothing_another_repos_entry_or_a_typed_id(self):
        base = ["--title", "The sum is wrong", "--priority", "Low", "--take", NONCE, "--by", "t", "--session", "s",
                "--words", "w"]
        for extra, line in (([], 'filed by t, session s: "w"'),
                            (["--while", "acme/t#TD-1"], 'filed by t, session s, while acme/t#TD-1: "w"'),
                            (["--while", "sl-1"], 'filed by t, session s, while TD-001: "w"')):
            with self.subTest(extra=extra), tempfile.TemporaryDirectory() as tmp:
                d = mixed(tmp)
                why = os.path.join(tmp, "why.md")
                Path(why).write_text("because.\n", encoding="utf-8")
                code, _, err = run(W.main, "new", "--id", "SL-009", "--why", why, *base, *extra,
                                   "--ledger", d, "--today", TODAY)
                self.assertEqual(code, 0, err)
                self.assertIn(f"- {TODAY}: {line}\n", read(d, "SL-009.md"))

    def test_new_refuses_an_unlisted_while(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = mixed(tmp)
            why = os.path.join(tmp, "why.md")
            Path(why).write_text("because.\n", encoding="utf-8")
            before = files(d)
            code, _, err = run(W.main, "new", "--id", "SL-009", "--take", NONCE, "--title", "The sum is wrong",
                               "--priority", "Low", "--why", why, "--by", "t", "--session", "s", "--words", "w",
                               "--while", "XY-2", "--ledger", d, "--today", TODAY)
            self.assertEqual(code, 2, err)
            self.assertIn("XY is no prefix of this ledger, which has SL, TD", err)
            self.assertEqual(files(d), before)


class Takes(unittest.TestCase):
    def take(self, subject: str) -> dict:
        take = L.parse_take(subject, f"take: {NONCE}\n")
        assert take, subject
        return dict(take, sha="abc1234", date=TODAY)

    def judge(self, takes: list, head: str, new: int = 7, readme: str = README) -> list:
        text = f"{readme}\n{entry(head, f'**Id take:** {NONCE}' + chr(10))}"
        return [kind for kind, _ in L.judge_takes([new], takes, [text], None, "main")[0]]

    def test_both_forms(self):
        self.assertNotIn("prefix", self.take("TD-7 [skip ci]"))
        self.assertEqual(self.take("SL-7 [skip ci]")["prefix"], "SL")
        self.assertEqual(self.take("SL-7..SL-8 [skip ci]")["ids"], [7, 8])
        self.assertIsNone(L.parse_take("SL-7..TD-8 [skip ci]", ""))

    def test_an_entry_is_spelled_as_its_take(self):
        self.assertEqual(self.judge([self.take("SL-7 [skip ci]")], "SL-007"), [])
        self.assertEqual(self.judge([self.take("TD-7 [skip ci]")], "TD-007"), [])  # taken before the change
        self.assertEqual(self.judge([self.take("SL-7 [skip ci]")], "TD-007"), ["id-spelling"])
        self.assertEqual(self.judge([self.take("TD-7 [skip ci]")], "SL-007"), ["id-spelling"])

    def test_a_failure_names_the_entry_and_never_another_spelling(self):
        for new, said in ((7, "no **Id take:** on SL-007"), (9, "SL-009 handed out by nobody")):
            texts = [README + "\n" + entry("SL-007"), entry("SL-009")]
            fails = L.judge_takes([new], [self.take("SL-7 [skip ci]")], texts, None, "main")[0]
            self.assertTrue(any(said in why for _, why in fails), fails)

    def test_the_first_take_is_named_with_its_own_prefix(self):
        takes = [self.take("TD-7 [skip ci]")]
        warns = L.judge_takes([3], takes, [README + "\n" + entry("SL-003")], None, "main")[1]
        self.assertEqual(warns, [("id-before-counter", "SL-003 below the counter's first take (TD-007): older than "
                                  "the counter, not judged against it")])

    def test_with_no_take_the_current_prefix(self):
        later = [self.take("SL-9 [skip ci]")]
        self.assertEqual(self.judge(later, "SL-007"), [])
        self.assertEqual(self.judge(later, "TD-007"), ["id-spelling"])


class Command(unittest.TestCase):
    def test_writes_the_line_alone_then_changes_the_name_keeping_the_old(self):
        with tempfile.TemporaryDirectory() as tmp:
            readme = "# Ledger\r\n\r\nLedgerboard: 4\r\nFields: Kind = a | b\r\n"
            d = ledger(tmp, {"TD-001.md": entry("TD-001")})
            Path(d, "README.md").write_bytes(readme.encode())
            code, out, err = run(W.main, "prefix", "SL", "--ledger", d)
            self.assertEqual(code, 0, err)
            self.assertEqual(out, f"{d}/README.md\n")
            self.assertEqual(Path(d, "README.md").read_bytes().decode(),
                             "# Ledger\r\n\r\nLedgerboard: 4\r\n\r\nPrefix: SL\r\nFields: Kind = a | b\r\n")
            Path(d, "SL-002.md").write_text(entry("SL-002"), encoding="utf-8")
            code, _, err = run(W.main, "prefix", "SHL", "--ledger", d)
            self.assertEqual(code, 0, err)
            self.assertIn(b"\r\nPrefix: SHL, SL\r\n", Path(d, "README.md").read_bytes())
            self.assertEqual(errors(d), {})
            self.assertEqual(run(W.main, "prefix", "SHL", "--ledger", d)[:2], (0, ""))

    def test_refuses_below_4_and_leaves_the_files(self):
        for readme in ("# Ledger\n\nLedgerboard: 2\n", "# Ledger\n"):
            with self.subTest(readme=readme), tempfile.TemporaryDirectory() as tmp:
                d = ledger(tmp, {"TD-001.md": entry("TD-001")}, readme)
                before = files(d)
                code, _, err = run(W.main, "prefix", "SL", "--ledger", d)
                self.assertEqual(code, 1)
                self.assertIn("move the ledger to 4 first", err)
                self.assertEqual(files(d), before)

    def test_refuses_a_name_that_is_none(self):
        for name in ("TD", "UTF", "sl", "S", "ABCDEFG"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                d = ledger(tmp, {}, "# Ledger\n\nLedgerboard: 4\n")
                code, _, err = run(W.main, "prefix", name, "--ledger", d)
                self.assertEqual(code, 1)
                self.assertIn("a prefix is two to six capital letters, not `TD`", err)
                self.assertIn(f"not {name!r}", err)
                self.assertEqual(read(d, "README.md"), "# Ledger\n\nLedgerboard: 4\n")

    def test_refuses_a_line_it_cannot_read_and_leaves_it(self):
        for line in ("Prefix: sl", "Prefix: SL, TD", "Prefix: SL\nPrefix: LB"):
            with self.subTest(line=line), tempfile.TemporaryDirectory() as tmp:
                d = ledger(tmp, {}, f"# Ledger\n\nLedgerboard: 4\n\n{line}\n")
                before = files(d)
                code, _, err = run(W.main, "prefix", "SL", "--ledger", d)
                self.assertEqual(code, 1)
                self.assertIn("its `Prefix:` line cannot be read", err)
                self.assertEqual(files(d), before)


@contextlib.contextmanager
def before_the_move(d: str):
    """A moved ledger's board takes no new `decide`, so an item asked there was added before the move."""
    readme = Path(d, "README.md")
    was = readme.read_text(encoding="utf-8")
    assert "Ledgerboard: 4" in was, was
    readme.write_text(was.replace("Ledgerboard: 4", "Ledgerboard: 2"), encoding="utf-8")
    try:
        yield
    finally:
        readme.write_text(was, encoding="utf-8")


class Board(unittest.TestCase):
    ID = "2026-01-15-0a1b2c3d"
    DETAIL = ("--detail", json.dumps({"context": ["A test."], "question": "Go?", "recommended": "it is small."}))

    def make(self, tmp: str) -> tuple:
        d = ledger(tmp, {"SL-001.md": entry("SL-001", "**Blocked by:** decision (pat)\n\n**Ask:** Go?\n"),
                         "SL-002.md": entry("SL-002", "**Blocked by:** decision (pat)\n**Part of:** SL-001\n\n"
                                                      "**Ask:** Go?\n")})
        board = os.path.join(tmp, "docs", "user_attention")
        os.makedirs(board)
        Path(board, "README.md").write_text("# Board\n\nLedgerboard: 3\nPeople: pat\n", encoding="utf-8")
        return d, board

    def test_a_snapshot_decided_with_a_lift(self):
        with tempfile.TemporaryDirectory() as tmp:
            d, board = self.make(tmp)
            with before_the_move(d):
                code, _, err = run(B.main, "add", "--board", board, "--id", self.ID, "--kind", "decide", "--text",
                                   "Go?", "--context", "SL-1 decision (pat)", "--parts", "td-2", "--due", "2026-02-01",
                                   "--answer", "Go", "--answer", "Hold", *self.DETAIL, "--today", TODAY)
            self.assertEqual(code, 0, err)
            self.assertIn("Parts:** SL-002", read(board, f"{self.ID}.md"))
            code, out, err = run(B.main, "decide", "--board", board, "--id", self.ID, "--answer", "Go", "--by", "pat",
                                 "--today", TODAY, "--json")
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(out)["entries"], ["SL-001", "SL-002"])
            for tid in ("SL-001", "SL-002"):
                self.assertNotIn("**Blocked by:**", read(d, f"{tid}.md"))
            self.assertEqual(errors(d), {})

    def add(self, board: str, *extra: str) -> tuple:
        return run(B.main, "add", "--board", board, "--id", self.ID, "--kind", "decide", "--text", "Go?",
                   "--context", "SL-1 decision (pat)", "--due", "2026-02-01", "--answer", "Go", "--answer", "Hold",
                   *self.DETAIL, "--today", TODAY, *extra)

    def test_an_unlisted_part_is_refused_on_add_and_on_decide(self):
        with tempfile.TemporaryDirectory() as tmp:
            d, board = self.make(tmp)
            with before_the_move(d):
                code, _, err = self.add(board, "--parts", "XY-2")
                self.assertEqual(code, 1, err)
                self.assertIn("XY is no prefix of this ledger, which has SL, TD", err)
                self.assertEqual(self.add(board, "--parts", "SL-002")[0], 0)
            item = Path(board, f"{self.ID}.md")
            item.write_text(item.read_text(encoding="utf-8").replace("SL-002", "XY-002"), encoding="utf-8")
            entries = {t: read(d, f"{t}.md") for t in ("SL-001", "SL-002")}
            self.assertEqual(L.parts_problems(item.read_text(encoding="utf-8"), entries),
                             ["XY-002: XY is no prefix of this ledger, which has SL, TD"])
            board_read = L.load_board("docs/user_attention", L._tree_ls(tree := {
                f"docs/{k}": v for k, v in files(os.path.join(tmp, "docs")).items()}), tree.get)
            self.assertEqual(L.covers(entries["SL-002"], "decision (pat)", [("", "acme/tools", board_read)],
                                      "acme/tools"), [])
            before = files(tmp)
            for how in ((), ("--board-only",)):
                code, _, err = run(B.main, "decide", "--board", board, "--id", self.ID, "--answer", "Go", "--by",
                                   "pat", "--today", TODAY, *how)
                self.assertEqual(code, 1, err)
                self.assertIn("XY is no prefix", err)
                self.assertEqual(files(tmp), before)

    def test_a_part_with_another_of_the_ledgers_prefixes_lifts_and_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            d, board = self.make(tmp)
            with before_the_move(d):
                self.assertEqual(self.add(board, "--parts", "SL-002")[0], 0)
            item = Path(board, f"{self.ID}.md")
            item.write_text(item.read_text(encoding="utf-8").replace("SL-002", "TD-002"), encoding="utf-8")
            code, _, err = run(B.main, "decide", "--board", board, "--id", self.ID, "--answer", "Go", "--by", "pat",
                               "--today", TODAY)
            self.assertEqual(code, 0, err)
            self.assertIn("Parts: TD-002, but the entry is SL-002", err)
            self.assertNotIn("**Blocked by:**", read(d, "SL-002.md"))

    def test_the_tree_verdicts_read_the_ledgers_prefixes(self):
        with tempfile.TemporaryDirectory() as tmp:
            d, board = self.make(tmp)
            with before_the_move(d):
                code, _, err = run(B.main, "add", "--board", board, "--id", self.ID, "--kind", "decide", "--text",
                                   "Go?", "--context", "SL-1 decision (pat)", "--due", "2026-02-01", "--answer", "Go",
                                   "--answer", "Hold", *self.DETAIL, "--today", TODAY)
            self.assertEqual(code, 0, err)
            tree = {f"docs/{k}": v for k, v in files(os.path.join(tmp, "docs")).items()}
            form, items = L.lift_form(tree, "SL-001", "decision (pat)", "acme/tools")
            self.assertEqual((form, [i.id for i in items]), ("asked", [self.ID]))
            text = entry("SL-001", "**Blocked by:** decision (pat)\n\n**Ask:** Go?\n")
            found = L.covers(text, "decision (pat)", [("", "acme/tools", L.load_board(
                "docs/user_attention", L._tree_ls(tree), tree.get))], "acme/tools")
            self.assertEqual([state for _, _, state in found], ["open"])


class BeforeAnyEntryHasThePrefix(unittest.TestCase):
    """The ledger lists ``SL`` and its entries are still ``TD-``: what names ``SL-1`` is read from the ``Prefix:``
    line, or from the key a caller files an entry under (TD-393)."""
    ID, DETAIL = Board.ID, Board.DETAIL
    GATE = "**Blocked by:** decision (pat)\n"
    ASKS = GATE + "\n**Ask:** Go?\n"
    PART = "**Blocked by:** decision (pat)\n**Part of:** TD-001\n\n**Ask:** Go?\n"

    def asked(self, tmp: str, *extra: str, at: str = "") -> tuple:
        """(the ledger, the board, what ``add`` returned) for an item naming ``SL-1``, the ledger under ``at``:
        beside the board when it is empty."""
        d = ledger(os.path.join(tmp, at),
                   {"TD-001.md": entry("TD-001", self.ASKS), "TD-002.md": entry("TD-002", self.PART)})
        board = os.path.join(tmp, "docs", "user_attention")
        os.makedirs(board)
        Path(board, "README.md").write_text("# Board\n\nLedgerboard: 3\nPeople: pat\n", encoding="utf-8")
        where = ("--ledger", d) if at else ()
        with before_the_move(d):
            got = run(B.main, "add", "--board", board, "--id", self.ID, "--kind", "decide", "--text", "Go?",
                      "--context", "SL-1 decision (pat)", "--due", "2026-02-01", "--answer", "Go", "--answer", "Hold",
                      *self.DETAIL, "--today", TODAY, *where, *extra)
        return d, board, got

    def item(self, tmp: str, part: str | None = None) -> str:
        """The item's text, its ``Parts:`` naming ``part`` where one is given, as a hand edit would write it."""
        _, board, (code, _, err) = self.asked(tmp, *(("--parts", "TD-002") if part else ()))
        self.assertEqual(code, 0, err)
        text = read(board, f"{self.ID}.md")
        return text.replace("TD-002", part) if part else text

    def trees(self, tmp: str, head_entry: str, base_entry: str) -> tuple:
        readme = "# Ledger\n\nLedgerboard: 2\n\nPrefix: SL\n"
        board = {"docs/user_attention/README.md": "# Board\n\nLedgerboard: 3\nPeople: pat\n",
                 f"docs/user_attention/{self.ID}.md": self.item(tmp)}
        return tuple({"docs/ledger/README.md": readme, "docs/ledger/TD-001.md": text, **board}
                     for text in (base_entry, head_entry))

    def test_an_item_covers_a_gate_the_diff_adds(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, head = self.trees(tmp, entry("TD-001", self.ASKS), entry("TD-001"))
            self.assertEqual(L.uncovered_decisions(base, head, [], "acme/tools"), ([], []))

    def test_the_tripwire_sees_the_item_a_lift_says_is_not_there(self):
        with tempfile.TemporaryDirectory() as tmp:
            asks = entry("TD-001", self.ASKS)
            lifted = L.lift_gate(asks, "decision (pat)", "pat", answer="Go", suffix="no board item", today=TODAY)
            base, head = self.trees(tmp, lifted, asks)
            self.assertEqual([kind for kind, _ in L.tripwire(base, head, "TD-001: go", "acme/tools")],
                             ["tripwire-no-board-item"])

    def test_a_prefix_is_read_from_the_key_of_an_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            got = L.decide_lift(self.item(tmp), {"SL-001": entry("TD-001", self.ASKS)}, "Go", "pat", TODAY,
                                ["pat"], None)
            self.assertEqual(list(got), ["SL-001"])
            self.assertNotIn("**Blocked by:**", got["SL-001"])

    def test_the_lift_refuses_a_part_with_a_prefix_the_ledger_never_had(self):
        with tempfile.TemporaryDirectory() as tmp:
            entries = {"SL-001": entry("TD-001", self.ASKS), "SL-002": entry("TD-002", self.PART)}
            with self.assertRaisesRegex(Refused, "XY-002, a part the item lists: XY is no prefix"):
                L.decide_lift(self.item(tmp, "XY-002"), entries, "Go", "pat", TODAY, ["pat"], None)

    def test_such_a_part_is_named_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(L.parts_problems(self.item(tmp, "XY-009"), {"SL-001": entry("TD-001", self.ASKS)}),
                             ["XY-009: XY is no prefix of this ledger, which has SL, TD"])

    def test_the_board_writer_reads_the_prefixes_of_the_ledger_it_is_given(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, board, (code, _, err) = self.asked(tmp, "--parts", "TD-002", at="elsewhere")
            self.assertEqual(code, 0, err)
            self.assertIn("Parts:** TD-002", read(board, f"{self.ID}.md"))


if __name__ == "__main__":
    unittest.main()
