"""The live checks an archive gates (TD-411): what the fixtures do not show."""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ledgerboard import ledger as W  # noqa: E402

CASES = ROOT / "fixtures" / "ledger_writer"


class LiveGate(unittest.TestCase):
    def ledger(self, case: str, old: str = "", new: str = "") -> str:
        """A copy of ``case``'s ledger, ``old`` replaced by ``new`` in its README."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for src in sorted((CASES / case / "before" / "ledger").rglob("*.md")):
            dst = Path(tmp.name) / src.relative_to(CASES / case / "before" / "ledger")
            dst.parent.mkdir(parents=True, exist_ok=True)
            text = src.read_text(encoding="utf-8")
            dst.write_text(text.replace(old, new) if old and src.name == "README.md" else text, encoding="utf-8")
        return tmp.name

    def check(self, path: str, tid: str, blocked: str) -> None:
        """A live check ``tid`` with ``blocked`` as its ``Blocked by``, and no sections of its gates."""
        Path(path, f"{tid}.md").write_text(
            f"## {tid}: The export is seen once more\n\n**Priority:** Medium\n**Type:** debt\n**Added:** 2026-01-02\n"
            f"**Kind:** live-check #7\n**Status:** Open\n**Blocked by:** {blocked}\n\n**Why:** Invented.\n\n"
            "**Fix:** Invented.\n", encoding="utf-8")

    def gated_entry(self, plan: W.Plan, tid: str) -> str:
        return next(t for p, t in plan.changes.items() if p.endswith(f"/{tid}.md") and t)

    def archive(self, path: str) -> W.Plan:
        return W.plan_archive(W.Ledger.open(path), "TD-001", "built", today="2026-01-15")

    def test_a_ledger_below_4_is_left_as_it_was(self) -> None:
        plan = self.archive(self.ledger("live_gate_archive", "Ledgerboard: 4", "Ledgerboard: 2"))
        self.assertNotIn("gated", plan.info)
        self.assertNotIn("let_go", plan.info)
        self.assertEqual(2, len(plan.changes))  # the archived entry's two paths alone

    def test_a_live_ref_that_makes_no_check_refuses_the_archive(self) -> None:
        with self.assertRaisesRegex(W.Refused, "TD-002"):
            self.archive(self.ledger("live_gate_archive", "acme/app@promote/live", "not a ref"))

    def test_a_live_check_that_does_not_wait_is_not_gated(self) -> None:
        path = self.ledger("live_gate_archive")
        self.check(path, "TD-007", "TD-005")
        plan = self.archive(path)
        self.assertEqual(["TD-002", "TD-003", "TD-004", "TD-006"], plan.info["gated"])
        self.assertFalse([p for p in plan.changes if p.endswith("/TD-007.md")])

    def test_only_the_archived_entry_leaves_blocked_by(self) -> None:
        path = self.ledger("live_gate_archive")
        self.check(path, "TD-007", "TD-001, TD-005, other#TD-001")
        got = self.gated_entry(self.archive(path), "TD-007")
        self.assertIn("**Blocked by:** TD-005, other#TD-001, event (live-td001)\n", got)

    def test_a_new_gate_does_not_take_the_name_of_one_with_no_section(self) -> None:
        path = self.ledger("live_gate_archive")
        self.check(path, "TD-007", "TD-001, event (live-td001)")
        got = self.gated_entry(self.archive(path), "TD-007")
        self.assertIn("**Blocked by:** event (live-td001), event (live-2)\n", got)
        self.assertIn("**Event (live-2):** the build is live\n", got)

    def test_the_command_prints_the_checks_it_lets_go(self) -> None:
        path, out, err = self.ledger("live_gate_no_live_ref"), io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = W.main(["archive", "TD-001", "--why", "built", "--today", "2026-01-15", "--ledger", path])
        self.assertEqual(0, code)
        for t in ("TD-002", "TD-003"):
            self.assertIn(f"let go: the live check {t} waited on TD-001", err.getvalue())


if __name__ == "__main__":
    unittest.main()
