"""``SPEC.md`` is the index of ``docs/spec/`` (TD-570): every file is listed, each is short enough to read whole,
and a name the repo cites in the spec is there."""
import re
import subprocess
import unittest

from tests.spec_text import ROOT, parts, spec_text

BOUND = 60_000  # bytes: about what a session reads in one call, with room to spare
CITED = re.compile(r"(?:\bSPEC|`SPEC\.md`),? \*([^*\n]+)\*")


class Index(unittest.TestCase):
    def test_every_file_is_listed_once(self) -> None:
        files = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "docs" / "spec").rglob("*") if p.is_file())
        self.assertTrue(files)
        self.assertEqual(sorted(parts()), files)

    def test_each_file_is_short_enough_to_read_whole(self) -> None:
        sizes = {part: (ROOT / part).stat().st_size for part in ["SPEC.md", *parts()]}
        self.assertEqual({part: size for part, size in sizes.items() if size > BOUND}, {})

    def test_each_name_cited_is_in_the_spec(self) -> None:
        spec = spec_text()
        # A heading, without its release, or the bold words that open a paragraph.
        there = {re.sub(r" \(v[\d.]+[^)]*\)$", "", name)
                 for name in re.findall(r"^#{2,4} (.+)$", spec, re.M) + re.findall(r"^\*\*([^*]+?)\.?\*\*", spec, re.M)}
        # The dated records keep the names of their day.
        cited = subprocess.run(["git", "grep", "-hIE", r"SPEC(\.md`)?,? \*", "--", ".", ":!docs/ledger",
                                ":!docs/reviews", ":!docs/plans"],
                               cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout
        names = set(CITED.findall(cited))
        self.assertTrue(names)
        self.assertEqual(sorted(names - there), [])


if __name__ == "__main__":
    unittest.main()
