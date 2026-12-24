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

    def test_the_command_prints_the_checks_it_lets_go(self) -> None:
        path, out, err = self.ledger("live_gate_no_live_ref"), io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = W.main(["archive", "TD-001", "--why", "built", "--today", "2026-01-15", "--ledger", path])
        self.assertEqual(0, code)
        for t in ("TD-002", "TD-003"):
            self.assertIn(f"let go: the live check {t} waited on TD-001", err.getvalue())


if __name__ == "__main__":
    unittest.main()
