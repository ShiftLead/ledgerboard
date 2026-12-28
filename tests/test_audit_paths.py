"""`.shiftlead.yml`'s `flows:` sets which merges the docs and tests audits count (TD-539)."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# The built-in `design-wise` flow's list: a repo's `touching:` replaces it whole, so each must be written again.
BUILT_IN = ["!docs/ledger/**", "!docs/user_attention/**", "!docs/user_attention.md", "!docs/claude-memory/**",
            "!docs/reviews/**"]


class AuditPaths(unittest.TestCase):
    def test_docs_and_tests_audits_leave_out_tests_and_fixtures_and_no_other_audit_is_set(self) -> None:
        text = (ROOT / ".shiftlead.yml").read_text(encoding="utf-8")
        block = re.search(r"^flows:\n((?: .*\n|\n)+)", text, re.M)
        assert block is not None, "no flows: block in .shiftlead.yml"
        audits = re.findall(r"^      ([\w-]+):\n        touching: (\[.*\])\n", block[1], re.M)
        self.assertEqual({name: json.loads(paths) for name, paths in audits},
                         {name: BUILT_IN + ["!tests/**", "!fixtures/**"] for name in ("docs-audit", "tests-audit")})
        self.assertNotIn("code-audit", block[1])


if __name__ == "__main__":
    unittest.main()
