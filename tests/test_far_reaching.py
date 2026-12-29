"""A design that changes the published format waits for the person: docs/cadence.toml names its files."""
import json
import re
import unittest
from fnmatch import fnmatchcase
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def far_reaching_globs() -> list[str]:
    # Read as text: the oldest supported Python has no tomllib.
    text = (ROOT / "docs" / "cadence.toml").read_text(encoding="utf-8")
    found = re.search(r'^\[far-reaching\]\npaths = (\[.*\])$', text, re.M)
    return json.loads(found[1]) if found else []


class FarReaching(unittest.TestCase):
    def test_every_file_of_the_format_is_named(self):
        globs = far_reaching_globs()
        files = ["SPEC.md"] + [
            path.relative_to(ROOT).as_posix()
            for top in ("docs/spec", "ledgerboard", "fixtures")
            for path in (ROOT / top).rglob("*")
            if path.is_file() and "__pycache__" not in path.parts
        ]
        unnamed = [f for f in files if not any(fnmatchcase(f, glob) for glob in globs)]
        self.assertEqual(unnamed, [])


if __name__ == "__main__":
    unittest.main()
