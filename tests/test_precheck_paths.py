"""A PR of ledger and board files alone takes the narrow check: docs/cadence.toml's [precheck-paths]."""
import re
import unittest
from fnmatch import fnmatchcase
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def narrow_check() -> tuple[list[str], str, str]:
    """(the table's globs, its command, the text above the file's first table)."""
    # Read as text: the oldest supported Python has no tomllib.
    text = (ROOT / "docs" / "cadence.toml").read_text(encoding="utf-8")
    found = re.search(r'^\[precheck-paths\]\n"([^"]+)" = "([^"]+)"$', text, re.M)
    top = re.split(r"^\[", text, maxsplit=1, flags=re.M)[0]
    return (found[1].split(), found[2], top) if found else ([], "", top)


def covered(path: str) -> bool:
    return any(fnmatchcase(path, glob) for glob in narrow_check()[0])


class NarrowCheck(unittest.TestCase):
    def test_ledger_and_board_files_are_covered(self):
        for path in ("docs/ledger/LB-001.md", "docs/ledger/archive/LB-002.md",
                     "docs/ledger/TD-001.md", "docs/ledger/archive/TD-002.md", "docs/ledger/rank.yml",
                     "docs/user_attention/2026-01-15-f4a90453.md",
                     "docs/user_attention/archive/2026-01/2026-01-15-f4a90453.md"):
            with self.subTest(path):
                self.assertTrue(covered(path))

    def test_every_other_file_takes_the_whole_precheck(self):
        # The suite reads the ledger's README.md, so the narrow command must not be its only check.
        for path in ("docs/ledger/README.md", "docs/user_attention/README.md", "docs/user_attention.md",
                     "docs/cadence.toml", "docs/plans/target-design.md", "docs/reviews/x.md", "SPEC.md",
                     "docs/spec/board.md",
                     "AGENTS.md", "tests/test_docs.py", "ledgerboard/ledger.py"):
            with self.subTest(path):
                self.assertFalse(covered(path))

    def test_the_command_runs_the_readers_of_those_files(self):
        self.assertEqual(narrow_check()[1],
                         "python3 -m unittest tests.test_docs && agent-cadence run ledger.py --check")

    def test_the_command_takes_a_suite_slot(self):
        self.assertIn('\nprecheck-paths-suite = "on"\n', narrow_check()[2])


if __name__ == "__main__":
    unittest.main()
