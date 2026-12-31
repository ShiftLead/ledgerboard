"""The rules for lifting and sweeping gates and for judging a lift that no fixture holds (LB-580): each test gives
the input one condition is there for, so switching the condition off fails it."""

import json
import sys
import unittest
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import ledgerboard as L  # noqa: E402 the root goes on sys.path first

TODAY = "2026-01-15"
VERDICT = ROOT / "fixtures" / "verdict"


def entry(gate: str, body: str = "") -> str:
    return (f"## TD-1: invented\n\n**Priority:** Low\n**Status:** Open\n**Blocked by:** {gate}\n\n"
            f"**Why:** invented.\n{body}")


DECISION = entry("decision (pat)")


class Lifting(unittest.TestCase):
    def lift(self, text: str = DECISION, gate: str = "decision (pat)", by: str = "pat", **kw) -> str:
        return L.lift_gate(text, gate, by, today=TODAY, **kw)

    def test_anyone_answers_needs_a_people_line_to_list_them(self):
        self.assertIn('by pat; answer "Go"', self.lift(answer="Go", answered_by="any"))

    def test_a_people_line_alone_lets_no_one_else_answer(self):
        for answered_by in (None, "owner"):
            with self.subTest(answered_by=answered_by), self.assertRaisesRegex(L.Refused, "only pat lifts"):
                self.lift(by="sam", answer="Go", people=["pat", "sam"], answered_by=answered_by)

    def test_a_check_section_with_a_fault_passes_nothing(self):
        text = entry("event (feed)", "\n**Event (feed):** the feed.\ncheck: ref-includes acme/widgets@main zzz\n")
        with self.assertRaisesRegex(L.Refused, "no readable"):
            self.lift(text, "event (feed)", "host", evidence="acme/widgets@0123abc")

    def test_a_lifter_who_is_no_persons_name_is_refused_though_listed(self):
        with self.assertRaisesRegex(L.Refused, "not on the board's People"):
            self.lift(entry("event (feed)"), "event (feed)", "the director", answer="Go", people=["the director"])

    def test_a_delegate_takes_a_suffix_that_names_no_other_board(self):
        for suffix in (None, "no board item", "shared board item left open"):
            with self.subTest(suffix=suffix):
                out = self.lift(answer="Go", suffix=suffix, delegate="director", scope="docs")
                self.assertIn("by director for pat (docs)", out)

    def test_a_closed_decide_lifts_nothing(self):
        item = L.item_file("Ship it?", "2026-01-20", "2026-01-06", "w-1", None, "TD-1 decision (pat)", kind="decide",
                           answers=["Go", "Not yet"],
                           detail={"context": "c", "question": "Ship it?", "recommended": "it is ready."})
        closed = item.replace("**Due:**", "**Closed:** 2026-01-10 — lifted\n**Due:**")
        with self.assertRaisesRegex(L.Refused, "takes one open decide item"):
            L.decide_lift(closed, {"TD-1": DECISION}, "Go", "pat", TODAY, None, None)


class Sweeping(unittest.TestCase):
    LEDGER = "# Ledger\n\nLedgerboard: 4\n\nPeople: pat\n\n"

    def test_a_window_is_a_whole_number_of_days(self):
        for what in ("reask_days", "event_age_days"):
            for n in (True, 1.5):
                with self.subTest(what=what, n=n), self.assertRaisesRegex(L.Refused, "is a whole number of days"):
                    L.sweep([self.LEDGER], [], {}, TODAY, TODAY, repo="acme/widgets",
                            **{what: n})  # pyright: ignore[reportArgumentType] a test passes what is no count

    def test_a_repo_is_a_string(self):
        for repo in (None, 5):
            with self.subTest(repo=repo), self.assertRaisesRegex(L.Refused, "repo is this repo's origin path"):
                L.sweep([self.LEDGER], [], {}, TODAY, TODAY, repo=repo)  # pyright: ignore[reportArgumentType] refused

    def test_an_event_with_no_dated_wait_is_not_yet_old(self):
        got = L.sweep([self.LEDGER + entry("event (feed)"), ""], [], {}, TODAY, TODAY, repo="acme/widgets")
        self.assertEqual((got["lifts"], got["builds"]), ([], []))

    def test_an_old_note_needs_a_date_and_an_id(self):
        note = "## A note\n\n**Kind:** fyi\n**Added:** 2025-11-01\n**Session:** w-1\n**Context:** TD-1\n"
        files = {"README.md": "# Board\n\nLedgerboard: 3\nPeople: pat\n", "2025-11-01-0000000a.md": note,
                 "2025-11-01-0000000b.md": note.replace("**Added:** 2025-11-01\n", "")}
        board = L.load_board("b", lambda p: sorted(files) if p == "b" else None,
                             {f"b/{k}": v for k, v in files.items()}.get)
        dated = next(it for it in board.items if it.added is not None)
        # no load gives an item a date and no id, but a Board is the caller's to build
        board = replace(board, items=[*board.items, replace(dated, id=None)])
        got = L.sweep([self.LEDGER, ""], [("git@example.com:acme/widgets.git", "widgets", board)], {}, TODAY, TODAY,
                      repo="acme/widgets")
        self.assertEqual(list(got["to_close"].values()), [["2025-11-01-0000000a"]])


class Answering(unittest.TestCase):
    LEDGER = "# Ledger\n\nLedgerboard: 4\n\nPeople: Pat\nDelegates: helper for Pat (docs)\n"
    ENTRY = "## TD-001: x\n\n**Priority:** Low\n**Status:** Open\n\n**Why:** Invented.\n"

    def asked(self) -> str:
        return L.ask_entry(self.ENTRY, self.LEDGER, "Pat", {"ask": "Ship?", "answers": "Ship | Wait", "lifts": "Ship"},
                           today=TODAY, scope="docs")

    def test_a_delegate_answers_no_step_beside_a_question(self):
        both = self.asked().replace("decision (Pat)", "decision (Pat), step (Pat)") + "\n**Step:** Turn it on.\n"
        with self.assertRaisesRegex(L.Refused, "not a decision"):
            L.answer_entry(both, self.LEDGER, "Ship", "Pat", today=TODAY, gate="step (Pat)", delegate="helper")

    def test_a_not_yets_day_is_a_date(self):
        for until in ("soon", "2026-02-30"):
            with self.subTest(until=until), self.assertRaisesRegex(L.Refused, "a date after today"):
                L.answer_entry(self.asked(), self.LEDGER, "Not yet", "Pat", today=TODAY, until=until)


class Judging(unittest.TestCase):
    """What ``lift_pr_verdict()`` and ``ledger_lift_verdict()`` judge, over the ``verdict/`` fixtures' trees."""

    @staticmethod
    def read(root: Path) -> dict[str, str]:
        return {p.relative_to(root).as_posix(): p.read_bytes().decode("utf-8")
                for p in sorted(root.rglob("*")) if p.is_file()} if root.is_dir() else {}

    def trees(self, name: str) -> tuple[dict, dict, dict]:
        """``(the case, its base tree, its head tree)``."""
        spec = json.loads((VERDICT / "cases.json").read_text(encoding="utf-8"))
        case = next(c for k in ("verdict", "ledger_lift") for c in spec[k] if c["name"] == name)

        def drop(tree, paths):
            return {k: v for k, v in tree.items() if not any(k == p or (p.endswith("/") and k.startswith(p))
                                                             for p in paths)}
        base = drop({**self.read(VERDICT / "base"), **self.read(VERDICT / "cases" / name / "base")},
                    case.get("delete_base", []))
        return case, base, drop({**base, **self.read(VERDICT / "cases" / name / "head")}, case.get("delete", []))

    def test_a_delegated_lift_takes_the_spelling_of_the_grant_that_covers_it(self):
        case, base, head = self.trees("delegated: covered at base")
        readme, line = "docs/user_attention/README.md", "Delegates: director for pat (merge-line)\n"
        for other in ("helper for pat (merge-line)", "Director for sam (merge-line)"):
            with self.subTest(other=other):
                two_grants = line.replace("Delegates: ", f"Delegates: {other}; ")
                two = [{**t, readme: t[readme].replace(line, two_grants)} for t in (base, head)]
                self.assertIn(two_grants, two[0][readme])
                got = L.lift_pr_verdict(two[0], two[1], case["files"], case["subject"], case["commits"],
                                        case["created_at"], case["merged_at"], "acme/widgets")
                self.assertEqual(got["review"], [])

    def test_another_repos_gate(self):
        def judged(gate: str, by: str, answered: str | None) -> None:
            L._lift_other_repo("acme/gears#TD-5", gate, "acme/widgets", set(), set(), ["pat", "sam"], answered, by)

        judged("event (feed)", "sam", None)  # an event names no person
        judged("event (feed)", "sam", "owner")
        judged("decision (pat)", "sam", "any")
        for answered in (None, "owner"):
            with self.subTest(answered=answered), self.assertRaisesRegex(L._Review, "only pat answers"):
                judged("decision (pat)", "sam", answered)

    def test_a_board_file_in_no_place_the_verdicts_read_is_not_a_lifts(self):
        _, base, head = self.trees("lift-none")
        for path in ("docs/user_attention/drafts/x.md", "docs/user_attention/archive/x.md",
                     "docs/user_attention/archive/soon/x.md"):
            with self.subTest(path=path):
                more = {**head, path: "x\n"}
                files = sorted(p for p in {*base, *more} if base.get(p) != more.get(p))
                got = L.ledger_lift_verdict(base, more, files, "shiftlead: lift decision (pat) on TD-160 (session n/a)",
                                            1, TODAY, TODAY, "acme/widgets")
                self.assertEqual([k for k, _ in got["review"]], ["ledger-lift-files"])


if __name__ == "__main__":
    unittest.main()
