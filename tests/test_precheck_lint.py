"""The merge check lints and type-checks (TD-543): `precheck` in docs/cadence.toml runs lint.py and ruff, and its
[lint] table keeps the set, the tiers taken and the type checker on. The file is read as text, since Python 3.10 has
no tomllib; neither tool runs."""

import re
import unittest
from pathlib import Path

CONFIG = Path(__file__).resolve().parent.parent / "docs" / "cadence.toml"
TIERS = {"bug", "dead", "types", "complexity"}


def found(pattern: str, text: str) -> str:
    """The first group of `pattern`'s first match in `text`, a failure where it has none."""
    match = re.search(pattern, text, re.M)
    if match is None:
        raise AssertionError(f"{CONFIG.name}: nothing matches {pattern!r}")
    return match[1]


def lint_value(key: str) -> str:
    """The string [lint] gives `key`."""
    table = found(r"^\[lint\]\n((?:(?!\[).*\n)*)", CONFIG.read_text(encoding="utf-8"))
    return found(rf'^{key} *= *"([^"]*)"', table)


class Precheck(unittest.TestCase):
    def test_it_runs_lint_and_ruff(self):
        steps = found(r'^precheck = "(.*)"$', CONFIG.read_text(encoding="utf-8")).split(" && ")
        self.assertIn("agent-cadence run lint.py", steps)
        self.assertIn("ruff check .", steps)

    def test_the_lint_set_is_on(self):
        self.assertNotEqual(lint_value("set"), "none")

    def test_no_tier_taken_is_off(self):
        tiers = {name.strip() for name in lint_value("tiers").split(",")}
        if tiers != {"all"}:
            self.assertLessEqual(TIERS, tiers)

    def test_the_type_checker_is_on(self):
        self.assertEqual(lint_value("type-checker"), "on")


if __name__ == "__main__":
    unittest.main()
