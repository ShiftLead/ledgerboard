"""The ledger writer (``ledgerboard/ledger.py``, SPEC *The ledger writer*): what its fixtures do not show —
the UTC clock, the in-process resolver, a failed write or move, the link rewriter, and running
as a module."""

import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import ledgerboard as L  # noqa: E402
from ledgerboard import Refused  # noqa: E402
from ledgerboard import board as B  # noqa: E402 the path is set above
from ledgerboard import ledger as W  # noqa: E402
from tests.spec_text import spec_text  # noqa: E402 the path is set above

README = "# Ledger\n\nLedgerboard: 2\n"
E1 = ("## TD-001: The parser drops a trailing comment\n\n**Priority:** Medium\n**Added:** 2026-01-02\n"
      "**Status:** Open\n\n**Why:** a comment at the end of a file is lost.\n")


def ledger(tmp: str, **extra: str) -> str:
    d = os.path.join(tmp, "ledger")
    os.makedirs(d)
    for name, text in {"README.md": README, "TD-001.md": E1, **extra}.items():
        Path(d, name).write_text(text, encoding="utf-8")
    return d


def run(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = W.main(list(argv))
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else int(e.code is not None)  # as the interpreter exits
    return code, out.getvalue(), err.getvalue()


def written(plan: W.Plan, path: str) -> str:
    text = plan.changes[path]
    assert text is not None, f"{path}: the plan removes it"
    return text


def docstring(module: object) -> str:
    assert module.__doc__ is not None
    return module.__doc__


class Boundary(unittest.TestCase):
    def test_the_header_and_no_shebang(self):
        first = (ROOT / "ledgerboard" / "ledger.py").read_text(encoding="utf-8").splitlines()[:2]
        self.assertTrue(first[0].startswith("# ledgerboard v"))
        self.assertIn("SYNCED FILE — canonical copy: ShiftLead/ledgerboard ledgerboard/ledger.py", first[1])


class CheckBuild(unittest.TestCase):
    """The gate sweep's entry about a stuck check (SPEC *A moved ledger's sweep*)."""
    WAITS = ("## TD-002: A weekly report\n\n**Priority:** Low\n**Added:** 2026-01-03\n**Status:** Open\n"
             "**Blocked by:** event (feed)\n\n**Why:** invented.\n\n**Event (feed):** The feed ships.\n"
             "check: pr-merged acme/other#1\n")
    MOVED = "# Ledger\n\nLedgerboard: 4\nPeople: pat\n"

    def file(self, d: str, tid: str, *extra: str) -> tuple[int, str, str]:
        return run("check-build", "TD-2", "--gate", "event (feed)", "--wrong", "broken", "--by", "host", "--id", tid,
                   "--ledger", d, "--today", "2026-02-01", *extra)

    def test_one_write_files_the_entry_and_logs_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, **{"README.md": self.MOVED, "TD-002.md": self.WAITS})
            code, _, err = self.file(d, "TD-3", "--evidence", "the repo is gone")
            self.assertEqual((code, err), (0, ""))
            filed = Path(d, "TD-003.md").read_text(encoding="utf-8")
            for words in ("**Kind:** build", "**Why:** TD-002 (\"A weekly report\") waits on `event (feed)`",
                          "What the sweep read: the repo is gone", "**Fix:** Repair the check"):
                self.assertIn(words, filed)
            self.assertNotIn("Blocked by", filed)
            self.assertIn("- 2026-02-01: check filed: event (feed) — by host; TD-003",
                          Path(d, "TD-002.md").read_text(encoding="utf-8"))

    def owned(self, tmp: str, *builds: str) -> str:
        """A ledger of the waiting entry, two archived ``build`` entries of ``grinder``'s, an open one of
        ``designer``'s, more entries of ``writer``'s that are not ``build``, and ``builds`` open with no Owner."""
        def entry(n: int, kind: str, owner: str) -> str:
            fields = (f"**Owner:** {owner}\n" if owner else "") + f"**Kind:** {kind}\n"
            return E1.replace("TD-001", f"TD-{n:03}").replace("**Status:**", fields + "**Status:**")

        others = {f"TD-{n:03}.md": entry(n, "evaluation", "writer") for n in (13, 14, 15)}
        others |= {f"TD-{n:03}.md": entry(n, "build", "") for n, _ in enumerate(builds, 16)}
        d = ledger(tmp, **{"README.md": self.MOVED, "TD-002.md": self.WAITS,
                           "TD-012.md": entry(12, "build", "designer"), **others})
        os.makedirs(os.path.join(d, "archive"))
        for n in (10, 11):
            Path(d, "archive", f"TD-{n:03}.md").write_text(
                entry(n, "build", "grinder").replace("Open", "Resolved 2026-01-05"), encoding="utf-8")
        return d

    def owners(self, d: str, tid: str) -> list[str]:
        filed = Path(d, f"{tid}.md").read_text(encoding="utf-8")
        return [line for line in filed.splitlines() if line.startswith("**Owner:**")]

    def test_its_owner_is_the_one_most_build_entries_have(self):
        with tempfile.TemporaryDirectory() as tmp:
            # three build entries with no Owner outnumber grinder's two: no Owner is not one to take
            d = self.owned(tmp, "", "", "")
            code, _, err = self.file(d, "TD-3")
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(self.owners(d, "TD-003"), ["**Owner:** grinder"])

    def test_an_owner_given_is_the_one_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = self.owned(tmp)
            code, _, err = self.file(d, "TD-3", "--owner", "designer")
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(self.owners(d, "TD-003"), ["**Owner:** designer"])

    def test_no_owner_where_none_is_given_and_no_build_entry_has_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, **{"README.md": self.MOVED, "TD-002.md": self.WAITS})
            code, _, err = self.file(d, "TD-3")
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(self.owners(d, "TD-003"), [])

    def test_no_second_while_the_first_is_open_and_one_after_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, **{"README.md": self.MOVED, "TD-002.md": self.WAITS})
            self.assertEqual(self.file(d, "TD-3")[0], 0)
            code, _, err = self.file(d, "TD-4")
            self.assertEqual(code, 1)
            self.assertIn("TD-003 was filed about event (feed) and is still open", err)
            W.apply(W.plan_archive(W.Ledger.open(d), "TD-3", why="done", today="2026-02-02"))
            self.assertEqual(self.file(d, "TD-4")[0], 0)

    def test_a_lift_that_could_not_be_written(self):
        passed = self.WAITS.replace("event (feed)\n", "until 2026-02-01, event (feed)\n")
        for gate in ("event (feed)", "until 2026-02-01"):
            with self.subTest(gate=gate), tempfile.TemporaryDirectory() as tmp:
                d = ledger(tmp, **{"README.md": self.MOVED, "TD-002.md": passed})
                code, _, err = self.file(d, "TD-3", "--gate", gate, "--wrong", "unwritten",
                                         "--evidence", "refused:\n  the entry has no Priority")
                self.assertEqual((code, err), (0, ""))
                filed = Path(d, "TD-003.md").read_text(encoding="utf-8")
                for words in ("A finished wait could not be lifted", f"waits on `{gate}`, and lifting it could not be "
                              "written. What the sweep read: refused: the entry has no Priority",
                              "**Fix:** Mend what refused the lift and lift the gate, or ask the person on TD-002.",
                              f"**Done when:** TD-002 no longer waits on `{gate}`, or waits on the person."):
                    self.assertIn(words, filed)
                self.assertIn(f"- 2026-02-01: check filed: {gate} — by host; TD-003\n",
                              Path(d, "TD-002.md").read_text(encoding="utf-8"))
                code, _, err = self.file(d, "TD-4", "--gate", gate, "--wrong", "unwritten")
                self.assertEqual(code, 1)
                self.assertIn("is still open", err)

    def test_nothing_is_filed_while_the_entry_waits_on_a_person(self):
        for person in ("step (pat)", "decision (pat)"):
            for wrong in ("broken", "impossible", "waited", "unwritten"):
                with self.subTest(person=person, wrong=wrong), tempfile.TemporaryDirectory() as tmp:
                    waits = self.WAITS.replace("event (feed)\n", f"{person}, event (feed)\n")
                    d = ledger(tmp, **{"README.md": self.MOVED, "TD-002.md": waits})
                    code, _, err = self.file(d, "TD-3", "--wrong", wrong)
                    self.assertEqual(code, 1)
                    self.assertIn("TD-2 waits on a person", err)
                    self.assertFalse(Path(d, "TD-003.md").exists())
                    self.assertEqual(Path(d, "TD-002.md").read_text(encoding="utf-8"), waits)

    def test_it_is_filed_about_an_entry_whose_old_fault_refused_the_lift(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, **{"README.md": self.MOVED, "TD-002.md": self.WAITS.replace("**Priority:** Low\n", "")})
            code, _, err = self.file(d, "TD-3", "--wrong", "unwritten")
            self.assertEqual(code, 0, err)
            self.assertTrue(Path(d, "TD-003.md").exists())

    def test_evidence_that_opens_an_html_comment_is_filed_and_shown(self):
        for evidence in ("<html><!-- error", "<!-- gone --> 502"):
            with self.subTest(evidence=evidence), tempfile.TemporaryDirectory() as tmp:
                d = ledger(tmp, **{"README.md": self.MOVED, "TD-002.md": self.WAITS})
                code, _, err = self.file(d, "TD-3", "--evidence", evidence)
                self.assertEqual((code, err), (0, ""))
                self.assertIn(evidence.replace("<!--", "<! --"),
                              Path(d, "TD-003.md").read_text(encoding="utf-8"))

    def test_a_renumber_rewrites_the_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, **{"README.md": self.MOVED, "TD-002.md": self.WAITS})
            self.assertEqual(self.file(d, "TD-3")[0], 0)
            W.apply(W.plan_renumber(W.Ledger.open(d), "TD-3", "TD-9", today="2026-02-02"))
            self.assertIn("by host; TD-009", Path(d, "TD-002.md").read_text(encoding="utf-8"))

    def test_refused(self):
        for readme, gate, said in ((README, "event (feed)", "does not declare Ledgerboard: 4"),
                                   (self.MOVED, "event (other)", "is not Blocked by")):
            with self.subTest(said=said), tempfile.TemporaryDirectory() as tmp:
                d = ledger(tmp, **{"README.md": readme, "TD-002.md": self.WAITS})
                code, _, err = run("check-build", "TD-2", "--gate", gate, "--wrong", "broken", "--by", "host",
                                   "--id", "TD-3", "--ledger", d)
                self.assertIn(said, err)
                self.assertNotEqual(code, 0)
                self.assertFalse(Path(d, "TD-003.md").exists())


class Notes(unittest.TestCase):
    """The notes a gated write prints (SPEC *The ledger writer*, a gated write), on entries it did not change (TD-255)."""
    WAITS = ("## TD-002: A weekly report\n\n**Priority:** Low\n**Added:** 2026-01-03\n**Status:** Open\n"
             "**Blocked by:** TD-001\n\n**Why:** the totals are added up by hand.\n")
    FREED = "ℹ TD-002: every blocker is archived (TD-001) — pickable; the Blocked by field can go"

    def archive(self, d: str, tid: str = "TD-001", **kw) -> W.Plan:
        return W.plan_archive(W.Ledger.open(d), tid, why="done", today="2026-01-15", **kw)

    def test_an_archive_names_the_entry_it_frees(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, **{"TD-002.md": self.WAITS})
            self.assertEqual(self.archive(d).info["notes"], [self.FREED])
            code, out, err = run("archive", "TD-1", "--why", "done", "--ledger", d, "--today", "2026-01-15")
            self.assertEqual((code, err), (0, f"note — {self.FREED}\n"))
            self.assertEqual(Path(d, "TD-002.md").read_text(encoding="utf-8"), self.WAITS)

    def test_a_blocker_left_open_frees_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, **{"TD-002.md": self.WAITS.replace("TD-001\n", "TD-001, TD-003\n"),
                               "TD-003.md": E1.replace("TD-001", "TD-003")})
            self.assertEqual(self.archive(d).info["notes"], [])

    def test_a_note_already_there_is_not_printed_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, **{"TD-002.md": self.WAITS, "TD-003.md": E1.replace("TD-001", "TD-003")})
            base = W.Ledger.open(d)  # where the change started, before TD-001's archive
            W.apply(self.archive(d))
            for kw in ({}, {"base": base}):
                with self.subTest(base=bool(kw)):
                    self.assertEqual(self.archive(d, "TD-003", **kw).info["notes"], [])


@contextlib.contextmanager
def local_zone(tz: str):
    """The process's local zone is ``tz`` (a POSIX string, which needs no zone files)."""
    try:
        with mock.patch.dict(os.environ, {"TZ": tz}):
            time.tzset()
            yield
    finally:
        time.tzset()  # the environment's own TZ is back by now


class PinnedClock(datetime):
    """A clock stopped at 2026-01-16 04:30 UTC; a naive ``now()`` is that instant in the process's local zone."""

    @classmethod
    def now(cls, tz=None):
        instant = datetime(2026, 1, 16, 4, 30, tzinfo=timezone.utc)
        return instant.astimezone(tz) if tz else instant.astimezone().replace(tzinfo=None)


class Clock(unittest.TestCase):
    # At the pinned 04:30 UTC, 23 hours ahead is the next date and 23 behind the one before (24 is past what a
    # datetime's offset takes, so a conversion there raises rather than giving the wrong date).
    ZONES = ("<+23>-23", "<-23>+23")

    def assert_utc_day(self, dated) -> None:
        """``dated()`` is the pinned clock's UTC date in each of ``ZONES``, so no midnight falls between two reads."""
        if not hasattr(time, "tzset"):
            self.skipTest("no tzset() here to set the local zone")
        for tz in self.ZONES:
            with self.subTest(tz=tz), local_zone(tz), mock.patch.object(W, "datetime", PinnedClock):
                self.assertNotEqual(PinnedClock.now().date().isoformat(), "2026-01-16")  # the zone took
                self.assertEqual(dated(), "2026-01-16")

    def test_the_default_date_is_the_utc_clock(self):
        self.assert_utc_day(lambda: W._today(None))

    def test_an_aware_datetime_is_its_utc_date(self):
        late = datetime(2026, 1, 15, 23, 30, tzinfo=timezone(timedelta(hours=-5)))
        self.assertEqual(W._today(late), "2026-01-16")

    def test_a_naive_datetime_is_refused(self):
        with self.assertRaises(W.Unusable):
            W._today(datetime(2026, 1, 15, 12, 0))  # noqa: DTZ001  # naive on purpose

    def test_a_note_is_dated_by_the_utc_clock(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp)

            def noted() -> str:
                plan = W.plan_edit(W.Ledger.open(d), "note", "TD-001", words="looked again")
                return written(plan, os.path.join(d, "TD-001.md")).split("**Log:**\n- ")[1].split(": looked again\n")[0]
            self.assert_utc_day(noted)


ARCHIVED = ("## TD-005: The old exporter wrote the wrong header\n\n**Priority:** Low\n**Added:** 2025-12-01\n"
            "**Status:** {status}\n\n**Why:** the header named the wrong column.\n")


class ArchivedNote(unittest.TestCase):
    """v2.8 (TD-078 D2): ``note`` takes an archived entry whose Status is in the closed set, in place; ``set`` and
    ``edit`` still take only open entries."""

    def archived(self, tmp: str, status: str) -> tuple[str, str]:
        d = ledger(tmp)
        os.makedirs(os.path.join(d, "archive"))
        path = os.path.join(d, "archive", "TD-005.md")
        Path(path).write_text(ARCHIVED.format(status=status), encoding="utf-8")
        return d, path

    def test_a_note_is_written_where_the_archived_entry_is(self):
        with tempfile.TemporaryDirectory() as tmp:
            d, path = self.archived(tmp, "Resolved 2025-12-20")
            plan = W.plan_edit(W.Ledger.open(d), "note", "TD-005", words="also fixed the importer", today="2026-01-15")
            self.assertEqual(list(plan.changes), [path])
            self.assertTrue(written(plan, path).endswith("**Log:**\n- 2026-01-15: also fixed the importer\n"))
            self.assertIn("**Status:** Resolved 2025-12-20\n", written(plan, path))

    def test_a_status_outside_the_closed_set_is_refused_whatever_its_notes(self):
        for status in ("Resolved 2026-01-10: the header now names the right column", "done", "Resolved"):
            with self.subTest(status=status), tempfile.TemporaryDirectory() as tmp:
                d, _ = self.archived(tmp, status)
                with self.assertRaises(Refused) as e:
                    W.plan_edit(W.Ledger.open(d), "note", "TD-005", words="x", today="2026-01-15")
                self.assertTrue(str(e.exception).endswith(  # v3.0: The closed Status set's cure
                    "on an open entry write Open with set, on an archived one by hand, then ledger.py fmt TD-n"))
                self.assertNotIsInstance(e.exception, W.Unusable)

    def test_set_and_edit_still_refuse_an_archived_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            d, _ = self.archived(tmp, "Resolved 2025-12-20")
            cases: list[tuple[str, dict[str, Any]]] = [("set", {"fields": {"Priority": "High"}}),
                                                       ("edit", {"section": "Why", "words": "y"})]
            for action, kw in cases:
                with self.subTest(action=action), self.assertRaises(W.Unusable):
                    W.plan_edit(W.Ledger.open(d), action, "TD-005", today="2026-01-15", **kw)

    def test_an_id_in_neither_directory_is_unusable(self):
        with tempfile.TemporaryDirectory() as tmp:
            d, _ = self.archived(tmp, "Resolved 2025-12-20")
            with self.assertRaises(W.Unusable):
                W.plan_edit(W.Ledger.open(d), "note", "TD-009", words="x", today="2026-01-15")


class InProcess(unittest.TestCase):
    def test_the_resolver_is_a_callback(self):
        asked = []

        def resolve(item):
            asked.append(item)
            return {"state": "open", "status": "Open"}

        with tempfile.TemporaryDirectory() as tmp:
            led = W.Ledger.open(ledger(tmp))
            plan = W.plan_edit(led, "set", "TD-001", fields={"Blocked by": "other-repo#TD-9"}, resolve=resolve,
                               today="2026-01-15")
            self.assertIn("other-repo#TD-9", asked)
            self.assertIn("**Blocked by:** other-repo#TD-9\n", written(plan, next(iter(plan.changes))))

    def test_needs_comes_before_a_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp)
            code, out, _ = run("set", "TD-1", "--blocked-by", "other-repo#TD-9, TD-040", "--ledger", d,
                               "--today", "2026-01-15", "--json")
            self.assertEqual(code, 3)
            self.assertIn('"needs": ["other-repo#TD-9"]', out)
            self.assertEqual(Path(d, "TD-001.md").read_text(encoding="utf-8"), E1)

    def test_a_bad_resolved_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp)
            bad = os.path.join(tmp, "r.json")
            Path(bad).write_text('{"TD-9": {"state": "open"}}', encoding="utf-8")
            code, _, err = run("--pickable", "--ledger", d, "--resolved", bad, "--today", "2026-01-15")
            self.assertEqual(code, 2)
            self.assertIn("<repo>#TD-n", err)

    def test_a_refusal_is_raised_in_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            led = W.Ledger.open(ledger(tmp))
            with self.assertRaises(Refused):
                W.plan_edit(led, "set", "TD-001", fields={"Type": "chore"}, today="2026-01-15")


class Location(unittest.TestCase):  # v2.7 (TD-058 D4): the Location is a body section, a header one retired
    def test_plan_new_writes_the_body_section_after_the_why(self):
        with tempfile.TemporaryDirectory() as tmp:
            led = W.Ledger.open(ledger(tmp))
            plan = W.plan_new(led, "TD-2", "A title", [("Priority", "Low"), ("Location", "`src/x.py`")],
                              [("Why", "a reason."), ("Fix", "a fix.")], today="2026-01-15")
            text = written(plan, next(iter(plan.changes)))
            self.assertNotIn("**Location:** `src/x.py`\n\n**Why:**", text)
            self.assertIn("**Why:** a reason.\n\n**Location:** `src/x.py`\n\n**Fix:** a fix.\n", text)

    def test_a_non_empty_set_location_is_a_usage_error_and_an_empty_one_removes_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, **{"TD-001.md": E1.replace("**Status:** Open\n", "**Status:** Open\n**Location:** x\n")})
            for flags in (("--location", "y"), ("--field", "Location=y"), ("--field", "location= y")):
                code, _, err = run("set", "TD-1", *flags, "--ledger", d, "--today", "2026-01-15")
                self.assertEqual(code, 2, flags)
                self.assertIn("edit TD-1 --section Location", err)
            code, _, _ = run("set", "TD-1", "--location", "", "--ledger", d, "--today", "2026-01-15")
            self.assertEqual(code, 0)
            self.assertNotIn("Location", Path(d, "TD-001.md").read_text(encoding="utf-8"))

    def test_check_grades_a_header_location_an_error_whatever_the_edit(self):  # v3.0: a retired error
        old = "# Ledger\n\nLedgerboard: 2\n\n## TD-001: x\n\n**Priority:** Low\n**Location:** a\n\n**Why:** w.\n"
        new = old + "\n## TD-002: y\n\n**Priority:** Low\n**Location:** b\n\n**Why:** w.\n"
        for base in (old, None):
            recs = {r["id"]: r for r in L.check(new, "", old=base, today="2026-01-15") if r["kind"] == "retired"}
            self.assertEqual({t: (r["level"], r["standing"]) for t, r in recs.items()},
                             {"TD-001": ("error", False), "TD-002": ("error", False)})
            self.assertIn("move its value with edit --section Location, then remove it with set", recs["TD-001"]["text"])


class Retitle(unittest.TestCase):  # v2.8 (TD-068 B1): set --title and edit --remove at the command line
    def test_remove_with_from_and_neither_are_usage_errors_with_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp)
            src = Path(tmp, "s.md")
            src.write_text("x\n", encoding="utf-8")
            for extra in (["--remove", "--from", str(src)], []):
                code, out, _ = run("edit", "TD-001", "--section", "Status", *extra, "--ledger", d, "--json")
                self.assertEqual(code, 2, out)
                self.assertIn("unusable", json.loads(out))

    def test_title_alone_is_a_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp)
            code, out, _ = run("set", "TD-001", "--title", "A narrower scope", "--ledger", d, "--today", "2026-01-15")
            self.assertEqual(code, 0, out)
            text = Path(d, "TD-001.md").read_text(encoding="utf-8")
            self.assertTrue(text.startswith("## TD-001: A narrower scope\n"))
            self.assertIn('- 2026-01-15: retitled: was "The parser drops a trailing comment"\n', text)

    def test_a_lift_on_the_set_route_comes_before_the_retitle(self):
        gated = E1.replace("**Status:** Open\n", "**Status:** Open\n**Blocked by:** decision (kim)\n") + \
            "\n**Ask:** which way?\n"
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, **{"TD-001.md": gated})
            plan = W.plan_edit(W.Ledger.open(d), "set", "TD-001", fields={"Blocked by": ""}, by="kim",
                               title="A narrower scope", today="2026-01-15")
            log = written(plan, os.path.join(d, "TD-001.md")).split("**Log:**\n", 1)[1].splitlines()
            self.assertEqual([(L.log_line(x) or {}).get("kind") for x in log], ["gate-lifted", "retitled"])


class Write(unittest.TestCase):
    def test_a_failed_write_exits_4_and_keeps_the_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp)
            with mock.patch("ledgerboard.board.os.replace", side_effect=OSError("read-only")):
                code, _, err = run("set", "TD-1", "--priority", "High", "--ledger", d, "--today", "2026-01-15")
            self.assertEqual(code, 4)
            self.assertIn("every file restored", err)
            self.assertEqual(Path(d, "TD-001.md").read_text(encoding="utf-8"), E1)
            self.assertEqual(sorted(os.listdir(d)), ["README.md", "TD-001.md"])

    def test_a_failed_move_restores_the_file_and_makes_no_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp)
            real, old = os.unlink, os.path.join(d, "TD-001.md")

            def unlink(path):  # the old file's removal fails; every other unlink (the rollback's) is real
                if path == old:
                    raise OSError("busy")
                real(path)
            with mock.patch("ledgerboard.board.os.unlink", side_effect=unlink):
                code, _, err = run("archive", "TD-1", "--why", "fixed", "--ledger", d, "--today", "2026-01-15")
            self.assertEqual(code, 4, err)
            self.assertEqual(Path(d, "TD-001.md").read_text(encoding="utf-8"), E1)
            self.assertFalse(Path(d, "archive").exists())

    def test_a_failed_rename_takes_back_the_directory_it_made(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp)
            with mock.patch("ledgerboard.board.os.replace", side_effect=OSError("read-only")):
                code, _, _ = run("archive", "TD-1", "--why", "fixed", "--ledger", d, "--today", "2026-01-15")
            self.assertEqual(code, 4)
            self.assertEqual(sorted(os.listdir(d)), ["README.md", "TD-001.md"])

    def test_plain_output_is_the_path_and_its_notes(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp)
            code, out, _ = run("set", "TD-1", "--priority", "High", "--ledger", d, "--today", "2026-01-15")
            self.assertEqual((code, out.splitlines()), (0, [os.path.join(d, "TD-001.md")]))

    def test_a_newer_major_is_not_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, **{"README.md": "# Ledger\n\nLedgerboard: 9\n"})
            code, _, err = run("--pickable", "--ledger", d, "--today", "2026-01-15")
            self.assertEqual(code, 2)
            self.assertIn("not read", err)


class MoveWhy(unittest.TestCase):  # TD-288: SPEC asks --why of the moves that take it, and of no other
    def test_archive_and_reopen_require_why_and_renumber_takes_none(self):
        for cmd in ("archive", "reopen", "renumber"):
            acts = {f: act for act in W._write_parser(cmd)._actions for f in act.option_strings}
            with self.subTest(cmd=cmd):
                if cmd == "renumber":
                    self.assertNotIn("--why", acts)
                else:
                    self.assertTrue(acts["--why"].required)

    def test_the_spec_says_so(self):
        spec = " ".join(spec_text().split())
        self.assertIn("`archive`'s and `reopen`'s `--why` is required and not empty; `renumber` takes none.", spec)


class PlanAndBase(unittest.TestCase):  # v3.6 (TD-192): every write takes --plan; a gated one alone takes --base
    UNGATED = ("fmt", "migrate-body", "split", "relink")

    def test_every_write_takes_plan_and_only_a_gated_one_takes_base(self):
        for cmd in W.WRITES:
            flags = {f for act in W._write_parser(cmd)._actions for f in act.option_strings}
            with self.subTest(cmd=cmd):
                self.assertIn("--plan", flags)
                self.assertEqual("--base" in flags, cmd not in self.UNGATED)

    def test_the_usage_text_lists_every_write_and_new_unnumbered(self):  # TD-439
        lines = [ln.split() for ln in docstring(W).splitlines() if ln.startswith("    python3 -m ledgerboard.ledger ")]
        self.assertEqual(set(W.WRITES) - {words[3] for words in lines}, set())
        self.assertIn(["new", "--unnumbered"], [words[3:5] for words in lines])

    def test_the_usage_text_names_every_option_of_left_answer(self):  # TD-483
        found = re.search(r"^    python3 -m ledgerboard\.ledger left-answer .*\n(?:        .*\n)*", docstring(W), re.M)
        assert found is not None, "the usage text has no left-answer form"
        form = found[0]
        flags = {f for act in W._write_parser("left-answer")._actions for f in act.option_strings}
        common = {"-h", "--help", "--ledger", "--resolved", "--today", "--json", "--plan", "--base"}  # named once, below
        self.assertEqual(flags - common - set(re.findall(r"--[a-z][a-z-]*", form)), set())

    def test_the_usage_text_names_the_ungated_writes(self):
        self.assertIn("every write: [--plan]", docstring(W))
        self.assertIn("a gated write (every write but fmt, migrate-body, split, relink and take-board --put-back): "
                      "[--base PATH]", docstring(W))

    def test_both_exit_tables_name_the_writes_that_exit_1_having_written(self):  # TD-509
        for name, doc, said in (
                ("ledger.py", W.__doc__, "1 refused, nothing written (--check: an error stands), but for three writes, "
                                         "which may have written: take-board exits 1 while an item is listed, having "
                                         "moved the others, and fmt and migrate-body while they refuse an entry"),
                ("board.py", B.__doc__, "Three of ledger.py's writes may exit 1 having written: take-board, fmt and "
                                        "migrate-body")):
            with self.subTest(name):
                self.assertIn(said, " ".join((doc or "").replace("`", "").split()))

    def test_both_texts_name_every_write_that_runs_no_gate(self):  # TD-452
        spec = spec_text()
        for name, text, said in (
                ("SPEC.md", spec, "Every write but fmt, migrate-body, split, relink and take-board --put-back is gated"),
                ("docstring", docstring(W), "fmt, migrate-body, split, relink and take-board --put-back run no gate()")):
            flat = " ".join(text.replace("`", "").split())
            with self.subTest(name):
                self.assertIn(said, flat)
                self.assertIn("The first four take no --base", flat)
                self.assertIn("checks nothing against it", flat)

    def test_fmt_plan_prints_the_changes_and_writes_nothing(self):
        loose = E1 + "\n\n"
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, **{"TD-001.md": loose})
            code, out, err = run("fmt", "--plan", "--ledger", d)
            self.assertEqual(code, 0, err)
            got = json.loads(out)
            self.assertEqual(got["action"], "fmt")
            self.assertEqual({c["path"]: c["text"] for c in got["changes"]}, {os.path.join(d, "TD-001.md"): E1})
            self.assertEqual(got["refused"], [])
            self.assertEqual(Path(d, "TD-001.md").read_text(encoding="utf-8"), loose)

    def test_fmt_plan_exits_1_on_a_refused_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp)
            Path(d, "TD-001.md").write_bytes(E1.encode() + b"\xff\n")
            code, out, _ = run("fmt", "--plan", "--ledger", d)
            self.assertEqual(code, 1)
            self.assertEqual([r["path"] for r in json.loads(out)["refused"]], [os.path.join(d, "TD-001.md")])

    def test_an_ungated_write_refuses_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp)
            code, _, err = run("fmt", "--base", d, "--ledger", d)
            self.assertEqual(code, 2)
            self.assertIn("unrecognized arguments: --base", err)


class Relink(unittest.TestCase):
    def test_a_moved_file_keeps_its_targets(self):
        got = W.relink("[a](../plans/x.md#y) [b](TD-002.md \"t\") [c](dir/)", "docs/ledger", "docs/ledger/archive")
        self.assertEqual(got, "[a](../../plans/x.md#y) [b](../TD-002.md \"t\") [c](../dir/)")

    def test_what_is_left(self):
        text = ("[u](https://example.com/x.md) [m](mailto:a@example.com) [abs](/x.md) [h](#why) `[c](x.md)`\n"
                "```\n[f](x.md)\n```\n")
        self.assertEqual(W.relink(text, "docs/ledger", "docs/ledger/archive"), text)

    def test_every_link_form_moves(self):
        got = W.relink("[a](../n.md 'q') [b](<../my n.md>) [c](../n.md (p))\n[ref]: ../n.md#x\n",
                       "docs/ledger", "docs/ledger/archive")
        self.assertEqual(got, "[a](../../n.md 'q') [b](<../../my n.md>) [c](../../n.md (p))\n[ref]: ../../n.md#x\n")

    def test_a_fence_in_a_list_item_is_code(self):
        text = "- a step:\n\n      ```\n      [f](../n.md)\n      ```\n"
        self.assertEqual(W.relink(text, "docs/ledger", "docs/ledger/archive"), text)

    def moves(self, text: str) -> None:
        """``text`` moved into the archive: a link to ``../go.md`` is rewritten, one to ``../stay.md`` left."""
        self.assertEqual(W.relink(text, "docs/ledger", "docs/ledger/archive"), text.replace("../go.md", "../../go.md"))

    def test_where_a_fenced_block_ends(self):
        for text in ("```\n[a](../stay.md)\n```\n[b](../go.md)\n",
                     "````\n```\n[a](../stay.md)\n````\n[b](../go.md)\n",  # a shorter run closes nothing
                     "```\n~~~\n[a](../stay.md)\n```\n[b](../go.md)\n",  # nor does the other character
                     "~~~\n~~~ x\n[a](../stay.md)\n~~~\n[b](../go.md)\n",  # nor a run with words after it
                     "```\n    ```\n[a](../stay.md)\n```\n[b](../go.md)\n",  # nor one indented four spaces
                     "[b](../go.md)\n```\n\n[a](../stay.md)\n",  # unclosed, to the end
                     "```\r\n[a](../stay.md)\r\n```\r\n[b](../go.md)\r\n"):
            with self.subTest(text):
                self.moves(text)

    def test_a_fence_is_a_list_items_only_while_the_item_is_open(self):
        for text in ("- ```\n  [a](../stay.md)\n\n  [a](../stay.md)\n  ```\n\n[b](../go.md)\n",  # on the item's own line
                     "1. - x\n\n     ~~~\n     [a](../stay.md)\n     ~~~\n\n[b](../go.md)\n",
                     "- x\nruns on\n\n      ~~~\n      [a](../stay.md)\n      ~~~\n\n[b](../go.md)\n",
                     "- x\n\nProse.\n\n    ~~~\n\n[b](../go.md)\n",  # the item is over
                     "- x\n# Head\n\n    ~~~\n\n[b](../go.md)\n",
                     "* * *\n\n    ~~~\n\n[b](../go.md)\n",  # a break, no item
                     "100. x\n    ~~~\n\n[b](../go.md)\n",  # the item's paragraph running on
                     "    - x\n\n    ~~~\n\n[b](../go.md)\n",  # an indented block, no item
                     "  1.\n   ~~~\n~~~\n\n     ~~~\n\n[b](../go.md)\n",  # a fence the text runs on to ends the item
                     "- x\n  ~~~\n  ~~~\ny\n\n    ~~~\n\n[b](../go.md)\n",  # nothing runs on from a fence line
                     "- x\n  # Head\ny\n\n    ~~~\n\n[b](../go.md)\n"):  # nor from a heading
            with self.subTest(text):
                self.moves(text)

    def test_what_makes_and_ends_a_list_item(self):  # each fence unclosed: its backticks pair into no code span
        fenced = "\n\n      ```\n[a](../stay.md)\n"
        for text in ("* x" + fenced,
                     "1) x" + fenced,
                     "-      x\n\n    ```\n[a](../stay.md)\n",  # past four spaces the text starts one after the marker
                     "-     x\n\n    ```\n[a](../stay.md)\n",  # five is past four
                     "-    x\n\n    ```\n\n[b](../go.md)\n",  # four is not: the item is over
                     "- - -\n\n    ```\n\n[b](../go.md)\n",  # a break, no item
                     "- x\n___\n\n    ```\n\n[b](../go.md)\n",  # a break ends the item
                     "- x\n> q\n\n    ```\n\n[b](../go.md)\n",  # as a quote does
                     "    - x\n\n      ```\n\n[b](../go.md)\n",  # an indented block, no item
                     "+ x" + fenced,
                     "10. x" + fenced,  # a number of two or more digits
                     "1234567890. x\n\n              ```\n\n[b](../go.md)\n",  # ten digits make no item
                     "-\n    ```\n[a](../stay.md)\n",  # a marker alone on its line
                     "- - - x\n\n    ```\n[a](../stay.md)\n",  # words after it: items, not a break
                     "   -\n    ```\n\n[b](../go.md)\n",  # no text: the column is one after the marker's space
                     "   - x" + fenced,  # a marker indented three
                     " - - x\n\n    ```\n[a](../stay.md)\n"):  # a nested marker keeps the outer item's column
            with self.subTest(text):
                self.moves(text)

    def test_what_a_code_span_is(self):
        for text in ("`` [a](../stay.md) ` `` [b](../go.md)", "`a\n[a](../stay.md)` [b](../go.md)",
                     "a ` b [b](../go.md)\n\nc ` d", "a `` b [b](../go.md) ` c",
                     "a ` b\n```\n[a](../stay.md)\n```\n[b](../go.md) ` c",  # no span runs across a fenced block
                     "```a``` b [b](../go.md)\n\n[b](../go.md)\n",
                     "`[a](../stay.md)` [b](../go.md) `[a](../stay.md)`",  # a run that closed a span opens none
                     "a ` b [b](../go.md) `` c",  # a longer run closes nothing
                     "a ` b\r\n\r\n[b](../go.md) ` c",  # a blank line of a CRLF file ends it too
                     "a ` b\n   \n[b](../go.md) ` c",  # as does a line of spaces
                     "a ` b\n\t\n[b](../go.md) ` c"):  # or of tabs
            with self.subTest(text):
                self.moves(text)

    def test_a_definition_after_a_rewritten_link_is_told_from_code_at_its_own_place(self):
        self.moves("[b](../go.md) " * 9 + "\n\n```\n[a]: ../stay.md\n```\n")
        self.moves("[b](../go.md) " * 9 + "\n\n```\nx\n```\n[b]: ../go.md\n\n```\n" + "x\n" * 9 + "```\n")

    def test_a_title_and_a_footnote(self):
        self.moves('[b](../go.md "a \\" b") [b](../go.md \'a \\\' b\') [b](../go.md (a \\) b))')
        self.moves("[^1]: words [b](../go.md)\n[^note]: ../stay.md\n[b]: ../go.md 'a title'\n")

    def test_a_link_to_a_moved_file_follows_it(self):
        got = W.relink("[x](ledger/TD-001.md#why) [y](ledger/TD-002.md)", "docs", "docs",
                       {"docs/ledger/TD-001.md": "docs/ledger/archive/TD-001.md"})
        self.assertEqual(got, "[x](ledger/archive/TD-001.md#why) [y](ledger/TD-002.md)")

    def test_the_module_reads_paths_as_text(self):  # v4.0 (TD-337): no working directory, so a path text cannot say is left
        self.assertEqual(L.relink("[a](../x.md)", "a/./b//", "a/b/c/../d"), "[a](../../x.md)")
        self.assertEqual(L.relink("[a](../../../x.md) [b](./)", "d", "d/e"), "[a](../../../../x.md) [b](../)")
        self.assertEqual(L.relink("[a](x.md)", "/r/d", "/r/d/e"), "[a](../x.md)")
        self.assertEqual(L.relink("[a](../../../x.md)", "/r", "/r/e"), "[a](../../x.md)")  # no .. above the root
        text = "[a](x.md) [b](../y.md)"
        self.assertEqual(L.relink(text, "d", "/r/d"), text)  # one path rooted, the other not
        self.assertEqual(L.relink(text, "../d", "../e"), "[a](../d/x.md) [b](../y.md)")
        self.assertEqual(L.relink("[a](x.md)", "d", "../e"), "[a](x.md)")  # dst climbs past the target: left

    def test_the_writer_reads_paths_from_where_it_runs(self):
        here = os.getcwd().replace(os.sep, "/")
        self.assertEqual(W.relink("[a](x.md)", "d", here + "/d/e"), "[a](../x.md)")
        self.assertEqual(W.relink("[a](x.md)", "d", "../e"), f"[a](../{os.path.basename(here)}/d/x.md)")

    def test_a_closed_item_keeps_its_targets(self):
        got = L.relink_item("[p](../p.md) [i](2026-01-02-a1000002.md) [me](2026-01-01-a1000001.md#x)\n[r]: ../r.md\n",
                            "2026-01-01-a1000001.md", "archive/2026-01/2026-01-01-a1000001.md")
        self.assertEqual(got, "[p](../../../p.md) [i](../../2026-01-02-a1000002.md) [me](2026-01-01-a1000001.md#x)\n"
                              "[r]: ../../../r.md\n")


class RelinkFromInside(unittest.TestCase):  # TD-284: --ledger . finds technical_debt.md beside the directory
    BEFORE = Path(__file__).resolve().parent.parent / "fixtures" / "ledger_writer" / "relink" / "before"

    def relinked(self, given) -> tuple[str, str]:
        """notes.md after ``relink`` run from inside the ledger's directory, ``given(full path)`` as --ledger, and
        the ``was`` it reports."""
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(self.BEFORE, tmp, dirs_exist_ok=True)
            d = os.path.join(tmp, "docs", "ledger")
            here = os.getcwd()
            os.chdir(d)
            try:
                code, out, err = run("relink", "../../notes.md", "--ledger", given(d), "--json")
            finally:
                os.chdir(here)
            self.assertEqual(code, 0, err)
            was = json.loads(out)["was"]
            return Path(tmp, "notes.md").read_text(encoding="utf-8"), os.path.relpath(os.path.join(d, was), tmp)

    def test_dot_and_the_full_path_rewrite_alike(self):
        before = (self.BEFORE / "notes.md").read_text(encoding="utf-8")
        full, dot, slash = (self.relinked(f) for f in (lambda d: d, lambda d: ".", lambda d: "./"))
        self.assertNotEqual(full[0], before)
        self.assertEqual(dot, full)
        self.assertEqual(slash, full)
        self.assertEqual(full[1], os.path.join("docs", "technical_debt.md"))


class RelinkThroughALink(unittest.TestCase):  # LB-590: no --was, the ledger named through a symlink and `..`
    def test_the_v1_file_beside_the_ledger_is_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(RelinkFromInside.BEFORE, tmp, dirs_exist_ok=True)
            notes = Path(tmp, "notes.md")
            before = notes.read_text(encoding="utf-8")
            Path(tmp, "docs", "inner").mkdir()
            Path(tmp, "sub").symlink_to(os.path.join("docs", "inner"))  # sub/.. is docs/
            code, _, err = run("relink", str(notes), "--ledger", os.path.join(tmp, "sub", "..", "ledger"))
            self.assertEqual(code, 0, err)
            self.assertNotEqual(notes.read_text(encoding="utf-8"), before)


class Moves(unittest.TestCase):
    def test_a_successor_in_another_repo_is_resolved_in_process(self):
        e2 = E1.replace("TD-001: The parser", "TD-002: After the parser").replace(
            "**Status:** Open\n", "**Status:** Open\n**Blocked by:** TD-001\n")
        with tempfile.TemporaryDirectory() as tmp:
            led = W.Ledger.open(ledger(tmp, **{"TD-002.md": e2}))
            asked = []

            def resolve(item):
                asked.append(item)
                return {"state": "open", "status": "Open"}
            plan = W.plan_archive(led, "TD-1", "the tool repo covers it", superseded_by="tools#TD-4",
                                  resolve=resolve, today="2026-01-15")
            self.assertIn("tools#TD-4", asked)
            self.assertEqual(plan.info["rewired"], ["TD-002"])
            self.assertIn("**Blocked by:** tools#TD-4", written(plan, os.path.join(led.path, "TD-002.md")))
            self.assertIsNone(plan.changes[os.path.join(led.path, "TD-001.md")])


class RenumberCovered(unittest.TestCase):  # TD-437: a covered part stays covered under its new id
    CASES = ROOT / "fixtures" / "ledger_writer"

    def test_the_part_is_covered_under_its_new_id(self):
        for case in ("renumber_covered", "renumber_covered_ask"):
            led = W.Ledger.open(str(self.CASES / case / "before" / "ledger"))
            plan = W.plan_renumber(led, "TD-2", "TD-12", today="2026-01-15")
            after = {os.path.basename(p): t for p, t in plan.changes.items() if t is not None}
            parts = [after["TD-012.md"], led.files[os.path.join(led.path, "TD-003.md")]]
            self.assertEqual(L.covered_parts(after["TD-001.md"], led.texts()[0], parts), ["TD-003", "TD-012"], case)

    def test_a_covering_entry_that_cannot_be_rewritten_refuses_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = shutil.copytree(self.CASES / "renumber_covered" / "before" / "ledger", Path(tmp, "ledger"))
            top = Path(d, "TD-001.md")
            top.write_text(top.read_text(encoding="utf-8").replace("**Type:** debt\n", "**Type:** debt\n" * 2),
                           encoding="utf-8")
            with self.assertRaisesRegex(Refused, "TD-001.md names TD-002"):
                W.plan_renumber(W.Ledger.open(str(d)), "TD-2", "TD-12", today="2026-01-15")

    LAYOUTS = (  # (as written, as renumbered): each a list the reader counts TD-002 in
        ("**Covers:** TD-003, TD-002 <!-- the colour part\ncame later -->",
         "**Covers:** TD-003, TD-012 <!-- the colour part\ncame later -->"),
        ("**Covers:** TD-003, <!-- a\nb --> TD-002", "**Covers:** TD-003, <!-- a\nb --> TD-012"),
        ("**Covers:** TD-003 <!-- was TD-004, TD-002,\nold -->, TD-002",
         "**Covers:** TD-003 <!-- was TD-004, TD-002,\nold -->, TD-012"),
        ("**Covers:**\nTD-003, TD-002", "**Covers:**\nTD-003, TD-012"),
        ("**Covers:**\n\nTD-003, TD-002", "**Covers:**\n\nTD-003, TD-012"),
        ("**Covers:** TD-003, XX-002", "**Covers:** TD-003, TD-012"),
        ("**Covers:** TD-003, the rest, TD-002", "**Covers:** TD-003, the rest, TD-012"),  # TD-469: no id
    )

    def renumbered(self, case, written):
        with tempfile.TemporaryDirectory() as tmp:
            d = shutil.copytree(self.CASES / case / "before" / "ledger", Path(tmp, "ledger"))
            top = Path(d, "TD-001.md")
            text = top.read_text(encoding="utf-8")
            line = next(ln for ln in text.split("\n") if ln.startswith("**Covers:**"))
            top.write_text(text.replace(line, written), encoding="utf-8")
            led = W.Ledger.open(str(d))
            plan = W.plan_renumber(led, "TD-2", "TD-12", today="2026-01-15")
            after = {os.path.basename(p): t for p, t in plan.changes.items() if t is not None}
            parts = [after["TD-012.md"], led.files[os.path.join(led.path, "TD-003.md")]]
            return after["TD-001.md"], L.covered_parts(after["TD-001.md"], led.texts()[0], parts)

    def test_the_list_is_rewritten_as_the_reader_reads_it(self):
        for case in ("renumber_covered", "renumber_covered_ask"):
            for written, want in self.LAYOUTS:
                with self.subTest(case=case, written=written):
                    top, covered = self.renumbered(case, written)
                    self.assertIn(want, top)
                    self.assertEqual(covered, ["TD-003", "TD-012"])

    def test_a_list_that_would_still_read_the_old_id_refuses_it(self):
        with self.assertRaisesRegex(Refused, "TD-001.md names TD-002.*would still list TD-002"):
            self.renumbered("renumber_covered_ask", "**Covers:** TD-003, TD-0<!-- x -->02")

    def test_a_rename_to_another_entry_leaves_covers(self):
        text = E1 + "\n**Covers:** TD-002, TD-003 <!-- TD-002, first -->\nTD-002 came first.\n"
        self.assertEqual(L.edit_entry(text, "rename_ref", old="TD-2", new="TD-12"), L.canonical(text))
        self.assertIn("**Covers:** TD-12, TD-003 <!-- TD-002, first -->\nTD-002 came first.\n",
                      L.edit_entry(text, "rename_ref", old="TD-2", new="TD-12", same_entry=True))


class MoveInputs(unittest.TestCase):
    def test_a_moved_entry_keeps_its_links_to_itself(self):
        e1 = E1.replace("is lost.", "is lost; [the fix](TD-001.md#fix).")
        with tempfile.TemporaryDirectory() as tmp:
            led = W.Ledger.open(ledger(tmp, **{"TD-001.md": e1}))
            arch = W.plan_archive(led, "TD-1", "fixed", today="2026-01-15")
            self.assertIn("[the fix](TD-001.md#fix)", written(arch, os.path.join(led.path, "archive", "TD-001.md")))
            ren = W.plan_renumber(led, "TD-1", "TD-9", today="2026-01-15")
            self.assertIn("[the fix](TD-009.md#fix)", written(ren, os.path.join(led.path, "TD-009.md")))

    def test_id_zero_and_an_empty_why_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp)
            for argv in (["renumber", "TD-1", "--id", "TD-0"], ["archive", "TD-1", "--why", " "]):
                code, _, _ = run(*argv, "--ledger", d, "--today", "2026-01-15")
                self.assertEqual(code, 2, argv)
            self.assertEqual(sorted(os.listdir(d)), ["README.md", "TD-001.md"])


def tree(d: str) -> dict[str, bytes]:
    """Every file under ``d``, its path there and its bytes."""
    return {str(p.relative_to(d)): p.read_bytes() for p in sorted(Path(d).rglob("*")) if p.is_file()}


class KeepsTheFiles(unittest.TestCase):  # TD-221: each refusal that stops a write damaging a file, the files compared
    def refused(self, d: str, want: str, *argv: str, code: int) -> None:
        """The command exits ``code`` saying ``want``, and every file under ``d`` is as it was."""
        before = tree(d)
        got, out, err = run(*argv, "--ledger", d)
        self.assertEqual(got, code, (argv, out, err))
        self.assertIn(want, out + err, argv)
        self.assertEqual(tree(d), before, argv)

    def test_a_ledger_whose_files_do_not_read_as_themselves(self):
        named = E1.replace("TD-001", "TD-007")
        for want, extra in (("TD-002.md: must open with its one `## TD-2:` heading (found TD-007)", {"TD-002.md": named}),
                            ("TD-002.md: an HTML comment is not closed in the file",
                             {"TD-002.md": E1.replace("TD-001", "TD-002") + "\n<!-- a draft\n"}),
                            ("TD-1 has a file already", {"TD-1.md": E1})):
            with self.subTest(want=want), tempfile.TemporaryDirectory() as tmp:
                d = ledger(tmp, **extra)
                for argv in (["--list"], ["fmt"], ["migrate-body"], ["note", "TD-1", "x"],
                             ["archive", "TD-1", "--why", "fixed"], ["renumber", "TD-1", "--id", "TD-9"]):
                    self.refused(d, want, *argv, code=2)

    def test_an_id_open_and_archived_at_once_is_never_moved_over_the_other(self):
        # Ledger.open() refuses the two files, so only a ledger changed in memory (overlay()) holds both.
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp)
            led = W.Ledger.open(d).overlay({os.path.join(d, "archive", "TD-001.md"): ARCHIVED.replace(
                "TD-005", "TD-001").format(status="Resolved 2025-12-20")})
            with self.assertRaisesRegex(W.Unusable, "archive/TD-001.md exists already"):
                W.plan_archive(led, "TD-1", "fixed", today="2026-01-15")
            with self.assertRaisesRegex(W.Unusable, "only an archived entry is reopened"):
                W.plan_reopen(led, "TD-1", "it came back", today="2026-01-15")

    def test_a_file_that_is_not_utf_8(self):
        # Each entry is one the command would rewrite, were it UTF-8: the first out of order, the second glued.
        for action, e2 in (("fmt", E1.replace("**Priority:** Medium\n**Added:** 2026-01-02\n",
                                              "**Added:** 2026-01-02\n**Priority:** Medium\n")),
                           ("migrate-body", E1 + "**Fix:** keep it.\n")):
            e2 = e2.replace("TD-001", "TD-002")
            with self.subTest(action=action), tempfile.TemporaryDirectory() as tmp:
                d = ledger(tmp, **{"TD-002.md": e2})
                path = Path(d, "TD-002.md")
                self.assertEqual(run(action, "--check", "--ledger", d)[0], 1)  # it would change
                path.write_bytes(e2.encode().replace(b"is lost", b"is lost\xff"))
                self.refused(d, "not UTF-8: fix it by hand", action, code=1)

    def test_an_entry_naming_the_old_id_that_renumber_cannot_rewrite(self):
        bad = E1.replace("TD-001", "TD-002").replace("**Status:** Open\n", "**Status:** Open\n{}not a field\n")
        for field in ("**Blocked by:** TD-001\n", "**Part of:** TD-001\n"):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as tmp:
                d = ledger(tmp, **{"TD-002.md": bad.format(field)})
                self.refused(d, "TD-002.md names TD-001, and", "renumber", "TD-1", "--id", "TD-9", code=1)
        with tempfile.TemporaryDirectory() as tmp:  # one naming it in prose alone is listed, and left as it is
            d = ledger(tmp, **{"TD-002.md": bad.format("") + "\nSee TD-001.\n"})
            plan = W.plan_renumber(W.Ledger.open(d), "TD-1", "TD-9", today="2026-01-15")
            self.assertNotIn(os.path.join(d, "TD-002.md"), plan.changes)
            self.assertEqual([m.rsplit(": ", 1)[1] for m in plan.info["mentions"]], ["See TD-001."])


class Numbering(unittest.TestCase):  # TD-422: what filing with no number, and giving one, refuse
    MOVED = "# Ledger\n\nLedgerboard: 4\nPeople: pat\n"
    NAME = "2026-01-02-0a0a0a0a.md"
    FILE = f"unnumbered/{NAME}"
    BARE = "## A file with no number\n\n**Added:** 2026-01-02\n**Status:** Open\n\n**Why:** invented.\n"

    def moved(self, tmp: str, readme: str = MOVED, name: str = NAME) -> str:
        d = ledger(tmp, **{"README.md": readme})
        Path(d, "unnumbered").mkdir()
        Path(d, "unnumbered", name).write_text(self.BARE, encoding="utf-8")
        return d

    def refused(self, d: str, words: str, *argv: str) -> None:
        before = tree(d)
        code, _, err = run(*argv, "--ledger", d, "--today", "2026-01-02")
        self.assertEqual(code, 2, err)
        self.assertIn(words, err)
        self.assertEqual(tree(d), before)

    def new(self, d: str, *extra: str) -> tuple[int, str, str]:
        why = Path(d).parent / "why.md"
        why.write_text("invented.\n", encoding="utf-8")
        return run("new", "--title", "Another file", "--why", str(why), "--priority", "Low",
                   "--type", "debt", "--fix", str(why), "--done-when", str(why), "--ledger", d, "--today", "2026-01-02", "--json", *extra)

    def test_number_refuses_a_ledger_below_4(self):
        with tempfile.TemporaryDirectory() as tmp:  # without the refusal the file is passed over as gone
            d = self.moved(tmp, "# Ledger\n\nLedgerboard: 2\n")
            self.refused(d, "does not declare Ledgerboard: 4", "number", "--give", self.FILE, "TD-2")

    def test_number_refuses_a_file_not_named_as_one_with_no_number(self):
        # no such file is on disk (the reader refuses one): without the refusal the name is passed over as gone
        for name in ("notes.md", "2026-01-02-0A0A0A0A.md", "2026-01-02-0a0a.md", "TD-001.md"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                d = self.moved(tmp)
                self.refused(d, "not a file of unnumbered/", "number", "--give", name, "TD-2")

    def test_number_refuses_one_file_given_twice(self):
        for again in (self.FILE, self.NAME):
            with self.subTest(again=again), tempfile.TemporaryDirectory() as tmp:
                d = self.moved(tmp)
                self.refused(d, f"{self.FILE} is given twice",
                             "number", "--give", self.FILE, "TD-2", "--give", again, "TD-3")

    def test_give_takes_two_words_or_three(self):
        for words in ((self.FILE,), (self.FILE, "TD-2", "n1", "more")):
            with self.subTest(words=len(words)), tempfile.TemporaryDirectory() as tmp:
                d = self.moved(tmp)
                self.refused(d, "--give takes FILE TD-n [NONCE]", "number", "--give", *words)

    def test_new_refuses_a_nonce_without_unnumbered(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = self.moved(tmp)
            why = Path(tmp, "why.md")
            why.write_text("invented.\n", encoding="utf-8")
            self.refused(d, "--nonce names an --unnumbered file", "new", "--id", "TD-2", "--nonce", "0b0b0b0b",
                         "--title", "Another file", "--why", str(why))

    def test_new_does_not_write_over_a_name_already_held(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = self.moved(tmp)
            before = tree(d)
            code, out, _ = self.new(d, "--unnumbered", "--nonce", "0a0a0a0a")
            self.assertEqual(code, 2, out)
            self.assertIn(f"{self.FILE} exists already", json.loads(out)["unusable"])
            self.assertEqual(tree(d), before)

    def test_a_drawn_name_already_held_is_drawn_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = self.moved(tmp)
            with mock.patch.object(W.secrets, "token_hex", side_effect=["0a0a0a0a", "0a0a0a0a", "0b0b0b0b"]) as draw:
                code, out, err = self.new(d, "--unnumbered")
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(out)["id"], "unnumbered/2026-01-02-0b0b0b0b.md")
            self.assertEqual(draw.call_args_list, [mock.call(4)] * 3)
            self.assertEqual(Path(d, self.FILE).read_text(encoding="utf-8"), self.BARE)


class Split(unittest.TestCase):
    def test_a_split_ledger_reads_as_the_file_did(self):
        from ledgerboard import pickable
        v1 = ("# Technical Debt\n\nLedgerboard: 1\n\n" + E1 + "\n"
              + E1.replace("TD-001: The parser", "TD-002: After the parser").replace(
                  "**Status:** Open\n", "**Status:** Open\n**Blocked by:** TD-001\n"))
        with tempfile.TemporaryDirectory() as tmp:
            f = os.path.join(tmp, "technical_debt.md")
            Path(f).write_text(v1, encoding="utf-8")
            before = W.Ledger.open(f)
            plan = W.plan_split(before)
            W.apply(plan)
            after = W.Ledger.open(os.path.join(tmp, "ledger"))
            self.assertFalse(os.path.exists(f))
            got = [pickable(*x.texts(), today="2026-01-15")["entries"] for x in (before, after)]
            self.assertEqual([(r["id"], r["pickable"]) for r in got[0]], [(r["id"], r["pickable"]) for r in got[1]])


class NoArchiveGiven(unittest.TestCase):  # TD-552: a v1 Ledger built with no archive has the one beside it
    def test_its_texts_and_its_split_read_the_archive_beside_it(self) -> None:
        files = {"technical_debt.md": "# Ledger\n\n" + E1,
                 "technical_debt_archive.md": "# Archive\n\n" + E1.replace("TD-001", "TD-002")}
        led = W.Ledger("technical_debt.md", files, False)
        self.assertIn("TD-002", led.texts()[1])
        changes = W.plan_split(led).changes
        self.assertIn("ledger/archive/TD-002.md", changes)
        self.assertIsNone(changes["technical_debt_archive.md"])


class NoDocstrings(unittest.TestCase):  # TD-552: python -OO strips the docstring the description is read from
    def test_the_report_parser_is_built(self) -> None:
        with mock.patch.object(W, "__doc__", None):
            self.assertEqual(W.report_parser().description, "")


class ReportUsage(unittest.TestCase):  # TD-199: a fixture holds the exit 2 alone, its words are on stderr
    def test_each_usage_error_exits_2_and_says_why(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp)
            for argv, why in (
                    ([], "give exactly one of --pickable, --list, --counts, --fields, --check, --summary"),
                    (["--list", "--check"], "give exactly one of"),
                    (["--pickable", "yes"], "--pickable yes|no filters --list or --counts"),
                    (["--list", "--base", d], "--base applies to --check only"),
                    (["--list", "--pickable", "maybe"], "--pickable takes yes or no, not 'maybe'"),
                    (["--list", "--where", "owner"], "--where takes FIELD=VALUE, not 'owner'"),
                    (["--check", "--type", "debt"], "filters apply to --list and --counts only"),
                    (["--counts", "type,owner,kind"], "--counts takes one or two fields")):
                with self.subTest(argv=argv):
                    code, out, err = run(*argv, "--ledger", d, "--today", "2026-01-15")
                    self.assertEqual((code, out), (2, ""))
                    self.assertIn(f"error: {why}", err)


class Module(unittest.TestCase):
    def test_run_as_a_module(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp)
            r = subprocess.run([sys.executable, "-m", "ledgerboard.ledger", "--summary", "--ledger", d,
                                "--today", "2026-01-15"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("| TD-001 | The parser drops a trailing comment |", r.stdout)


class DecisionMissing(unittest.TestCase):  # v3.1 (TD-112, TD-109 B1): an Ask with no decision, and set --ask
    ASKED = ("## TD-002: An Ask with its decision\n\n**Priority:** Low\n**Added:** 2026-01-02\n**Status:** Open\n"
             "**Blocked by:** decision (pat)\n\n**Why:** w\n\n**Ask:** pat says which way.\n")

    def test_answered_reads_the_last_decision_line_in_file_order(self):
        head = "## TD-001: t\n\n**Priority:** Low\n**Status:** Open\n\n**Why:** w\n\n**Ask:** a\n\n**Log:**\n"
        added, lifted = "- 2026-01-03: gate added: decision (pat)\n", \
            '- 2026-01-05: gate lifted: decision (pat) — by pat; answer "Go"\n'
        override = "- 2026-01-05: gate lifted: decision (pat) — by kim; override: away\n"
        kept = '- 2026-01-04: kept waiting: decision (pat) — by pat; answer "One more round"\n'
        reassigned = "- 2026-01-06: gate reassigned: decision (pat) → decision (kim) — by pat; kim owns it\n"
        for log, want in ((added + lifted, True), (added + override, True), (lifted + added, False),
                          (added + lifted + kept, False), (added + lifted + reassigned, False),
                          (added + kept + lifted, True), (added, False), ("- 2026-01-02: a note\n", False),
                          (added + lifted + "- not a dated line\n", False)):
            with self.subTest(log=log):
                self.assertIs(L._ask_answered(head + log), want)
        self.assertIs(L._ask_answered(head + added + lifted + "\n**Fix:** after the Log\n"), False)  # log-not-last

    def test_ask_is_set_s_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            led = W.Ledger.open(ledger(tmp, **{"TD-002.md": self.ASKED}))
            cases: list[tuple[str, dict[str, Any]]] = [("note", {"words": "x"}), ("edit", {"section": "Fix", "words": "x"})]
            for action, kw in cases:
                with self.subTest(action=action), self.assertRaises(W.Unusable):
                    W.plan_edit(led, action, "TD-002", ask="pat says go.", today="2026-01-15", **kw)

    def test_set_ask_writes_the_gate_and_its_ask_in_one_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp)
            plan = W.plan_edit(W.Ledger.open(d), "set", "TD-001", fields={"Blocked by": "decision (pat)"},
                               ask="pat says which way.", today="2026-01-15")
            out = written(plan, os.path.join(d, "TD-001.md"))
            self.assertIn("**Blocked by:** decision (pat)\n", out)
            self.assertIn("**Ask:** pat says which way.\n", out)
            self.assertEqual(plan.info["notes"], [])

    def test_set_ask_refused_beside_a_header_ask_field(self):  # one Ask (review nit)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(Refused, "two Asks"):
                W.plan_edit(W.Ledger.open(ledger(tmp)), "set", "TD-001",
                            fields={"Blocked by": "decision (pat)", "Ask": "in the header"}, ask="in the body",
                            today="2026-01-15")

    def test_an_empty_ask_field_is_no_second_ask(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp)
            plan = W.plan_edit(W.Ledger.open(d), "set", "TD-001", fields={"Blocked by": "decision (pat)", "Ask": ""},
                               ask="pat says which way.", today="2026-01-15")
            self.assertIn("**Ask:** pat says which way.\n", written(plan, os.path.join(d, "TD-001.md")))

    def test_a_note_takes_no_removal(self):
        with tempfile.TemporaryDirectory() as tmp:
            led = W.Ledger.open(ledger(tmp))
            with self.assertRaisesRegex(W.Unusable, "note takes no title or remove"):
                W.plan_edit(led, "note", "TD-001", words="seen", remove=True, today="2026-01-15")

    def test_an_entry_is_filed_with_a_step_or_a_question_not_both(self):
        with tempfile.TemporaryDirectory() as tmp:
            led = W.Ledger.open(ledger(tmp))
            with self.assertRaisesRegex(W.Unusable, "a step or a question, one of them"):
                W.plan_new(led, "TD-002", "Two", [], [("Why", "w")], step={"sentence": "pat restarts it."},
                           question={"sections": {}}, today="2026-01-15")

    def test_a_decide_lift_leaves_its_entry_clean(self):  # the plan's board_writer case: D2's decide lift end state
        case = Path(__file__).resolve().parent.parent / "fixtures" / "board_writer" / "decide_lift_default_ledger"
        argv = json.loads((case / "cmd.json").read_text(encoding="utf-8"))["argv"]
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(case / "before", tmp, dirs_exist_ok=True)
            cwd = os.getcwd()
            os.chdir(tmp)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(B.main(argv), 0)
                led = W.Ledger.open("docs/ledger")
                self.assertIn("gate lifted: decision (Robin)", Path("docs/ledger/TD-001.md").read_text(encoding="utf-8"))
                flags = L.check(*led.texts(), today="2026-01-15")
            finally:
                os.chdir(cwd)
        self.assertEqual([r for r in flags if r["kind"] == "decision-missing"], [])

    def test_set_ask_refused_in_a_ledger_declaring_ask_even_over_a_body_ask(self):  # F48
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, **{"TD-002.md": self.ASKED})
            Path(d, "README.md").write_text(README + "\nFields: Ask = pat | kim\n", encoding="utf-8")
            with self.assertRaisesRegex(Refused, "declares Ask"):
                W.plan_edit(W.Ledger.open(d), "set", "TD-002", fields={"Priority": "High"}, ask="pat says go.",
                            today="2026-01-15")


# A locale that is not UTF-8, with Python's own switch to UTF-8 off (PEP 538, PEP 540).
ASCII_ENV = {**os.environ, "LC_ALL": "C", "PYTHONUTF8": "0", "PYTHONCOERCECLOCALE": "0", "PYTHONPATH": str(ROOT)}
ASCII_ENV.pop("PYTHONIOENCODING", None)
BLOCKED = E1.replace("TD-001", "TD-002").replace("**Status:** Open\n", "**Status:** Open\n**Blocked by:** TD-001\n")


class Utf8Output(unittest.TestCase):  # TD-261: each command line writes UTF-8 whatever the locale
    def cmd(self, module: str, *argv: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-m", f"ledgerboard.{module}", *argv], env=ASCII_ENV,
                              capture_output=True, check=False, cwd=ROOT)

    def test_the_locale_is_not_utf8(self):
        r = subprocess.run([sys.executable, "-c", "import sys; print(sys.stdout.encoding)"], env=ASCII_ENV,
                           capture_output=True, check=True)
        self.assertNotIn(b"utf", r.stdout.lower().replace(b"-", b""))

    def test_board_help(self):
        r = self.cmd("board", "--help")
        self.assertEqual((r.returncode, r.stderr), (0, b""))
        self.assertIn("\u2014", r.stdout.decode("utf-8"))

    def help_text(self, module: str, *argv: str) -> str:  # one line: argparse wraps at the width, and at hyphens
        r = subprocess.run([sys.executable, "-m", f"ledgerboard.{module}", *argv, "--help"],
                           env={**ASCII_ENV, "COLUMNS": "10000"}, capture_output=True, check=False, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stderr)
        return " ".join(r.stdout.decode("utf-8").split())

    def test_edit_help_says_the_log_is_refused_and_how_to_correct_a_note(self):  # TD-405
        out = self.help_text("ledger", "edit")
        for said in ("The Log is not one: edit refuses it, with or without --remove",
                     "put the entry's file back to a copy from just before the note", "not main's copy",
                     "make again any later change to the entry that this undid, then run note again",
                     "an entry never committed before the note has no copy to go back to"):
            self.assertIn(said, out)

    def test_board_help_gives_the_form_of_an_added_id(self):  # TD-405
        self.assertIn("add: the new item's id, YYYY-MM-DD-<8 hex>, its date the item's Added",
                      self.help_text("board"))

    def test_ledger_pickable_with_a_blocked_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, **{"TD-002.md": BLOCKED})
            r = self.cmd("ledger", "--pickable", "--ledger", d, "--today", "2026-01-15")
        self.assertEqual((r.returncode, r.stderr), (0, b""))
        out = r.stdout.decode("utf-8")
        self.assertIn("Blocked (1):", out)
        self.assertIn("\u2014 by TD-001", out)

    def test_a_write_prints_its_note_after_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp, **{"TD-002.md": BLOCKED})
            r = self.cmd("ledger", "archive", "TD-1", "--why", "fixed", "--ledger", d, "--today", "2026-01-15")
            self.assertEqual(r.returncode, 0)
            self.assertEqual(r.stdout.decode("utf-8").splitlines(),
                             [os.path.join(d, "TD-001.md"), os.path.join(d, "archive", "TD-001.md")])
            self.assertIn("note \u2014 \u2139 TD-002: every blocker is archived", r.stderr.decode("utf-8"))
            self.assertTrue(Path(d, "archive", "TD-001.md").is_file())

    def test_in_process_main_leaves_the_streams(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            with self.assertRaises(SystemExit):
                W.main(["--help"])
        self.assertIs(type(out), io.StringIO)
        self.assertIn("usage:", out.getvalue())

    def test_a_write_prints_a_non_ascii_path_as_its_bytes(self):  # a surrogate goes out on stdout as its byte
        with tempfile.TemporaryDirectory() as tmp:
            os.mkdir(os.path.join(tmp, "\u00e9"))
            d = ledger(os.path.join(tmp, "\u00e9"))
            r = self.cmd("ledger", "note", "TD-1", "x", "--ledger", d, "--today", "2026-01-15")
            self.assertEqual(r.returncode, 0, r.stderr)
            printed = r.stdout.decode("utf-8").splitlines()
            self.assertEqual(printed, [os.path.join(d, "TD-001.md")])
            self.assertTrue(Path(printed[0]).is_file())

    def test_an_error_prints_a_path_that_is_not_utf8_as_its_escape(self):  # a surrogate on stderr
        for module, flag in (("board", "--board"), ("ledger", "--ledger")):
            with self.subTest(module=module), tempfile.TemporaryDirectory() as tmp:
                missing = os.path.join(tmp, "no\udcff")
                r = self.cmd(module, *(["list"] if module == "board" else ["--summary"]), flag, missing)
                self.assertIn(os.fsencode(tmp) + b"/no\\udcff: no such " + module.encode(), r.stderr)
                self.assertNotIn(b"Traceback", r.stderr)

    def test_a_board_write_prints_a_path_that_is_not_utf8_as_its_bytes(self):  # a surrogate on stdout
        with tempfile.TemporaryDirectory() as tmp:
            board = os.path.join(tmp, "b\udcff")
            os.mkdir(board)
            Path(board, "README.md").write_text("# Board\n\nLedgerboard: 3\nPeople: pat\n", encoding="utf-8")
            r = self.cmd("board", "add", "--board", board, "--kind", "act", "--text", "Look at it", "--due",
                         "2026-02-01", "--today", "2026-01-15")
            self.assertEqual(r.returncode, 0, r.stderr)
            printed = r.stdout.splitlines()[-1]
            self.assertTrue(printed.startswith(os.fsencode(board) + b"/"), printed)
            self.assertTrue(os.path.isfile(printed))

    def closed(self, redirect: str, module: str, *argv: str) -> subprocess.CompletedProcess:
        return subprocess.run(["sh", "-c", f'"$0" -m ledgerboard.{module} "$@" {redirect}', sys.executable, *argv],
                              env=ASCII_ENV, capture_output=True, check=False, cwd=ROOT)

    def test_a_closed_stream_is_left_alone(self):  # Python sets a closed stream to None
        for redirect in (">&-", "2>&-"):
            for module in ("board", "ledger"):
                with self.subTest(redirect=redirect, module=module):
                    self.assertEqual(self.closed(redirect, module, "--help").returncode, 0)
        with tempfile.TemporaryDirectory() as tmp:
            d = ledger(tmp)
            r = self.closed(">&-", "ledger", "note", "TD-1", "a closed stdout", "--ledger", d, "--today", "2026-01-15")
            self.assertEqual((r.returncode, r.stderr), (0, b""))
            self.assertIn("a closed stdout", Path(d, "TD-001.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
