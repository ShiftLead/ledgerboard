"""The front instructions and the settings file cite another repo's entries as `<repo>#TD-NNN` (TD-299): a bare id is
this repo's, and both files come from agent-cadence's seeds, whose own ids are bare."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# The entries of this repo each file cites. Every repo numbers from TD-001, so an id that exists here may still be
# another repo's: read the entry before adding its id.
OWN = {"AGENTS.md": {"TD-003", "TD-497", "TD-498", "TD-499", "TD-500", "TD-501"}, "docs/cadence.toml": {"TD-003", "TD-226"}}


class BareIdsAreThisRepos(unittest.TestCase):
    def test_every_bare_id_is_one_of_this_repos(self):
        for name, own in OWN.items():
            with self.subTest(name):
                text = (ROOT / name).read_text(encoding="utf-8")
                self.assertEqual(set(re.findall(r"(?<![\w#-])TD-\d+", text)) - own, set(),
                                 "write another repo's entry as <repo>#TD-NNN, or add this repo's own to OWN")


if __name__ == "__main__":
    unittest.main()
