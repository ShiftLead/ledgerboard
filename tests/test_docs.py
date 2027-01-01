"""This repo's own documents. The design plans' links to the ledger open a tracked file: archiving an entry
moves its file, and `ledger.py archive` names each link to it from outside the ledger and leaves it to the
author (TD-206). And `People:` is written once, in the ledger's README (TD-544). The front page
sends a reader to the boundary's exceptions (TD-508). *The next id* names no function the package lacks (TD-564)."""

import os.path
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import ledgerboard  # noqa: E402 the checkout's package, put on the path above

PLANS = ROOT / "docs" / "plans"
LEDGER = ROOT / "docs" / "ledger"
LINK = re.compile(r"\]\(\s*<?([^)\s>#]+)|^ {0,3}\[[^\]\n]+\]:\s*<?([^\s>#]+)", re.M)  # inline, and by reference


def ledger_links(text, folder):
    """Each relative link of a page in `folder` that lands in docs/ledger/, as (link, the path it opens).
    The path is worked out as text: a page may hold a link the file system encoding cannot name."""
    found = []
    for m in LINK.finditer(text):
        link = m[1] or m[2]
        path = Path(os.path.normpath(folder / link))
        if "://" not in link and path.is_relative_to(LEDGER):
            found.append((link, path))
    return found


class PlanLinks(unittest.TestCase):
    def test_links_are_read(self):
        text = "[a](../ledger/TD-001.md#why) [b](x.md) [c](https://e.invalid/ledger/TD-002.md)\n[d]: ../ledger/archive/TD-003.md\n"
        self.assertEqual([link for link, _ in ledger_links(text, PLANS)],
                         ["../ledger/TD-001.md", "../ledger/archive/TD-003.md"])

    def test_a_link_no_file_system_can_name_is_read_past(self):
        text = "[a](\ud800) [b](../ledger/TD-001.md)"  # a lone surrogate, which UTF-8 cannot encode either
        self.assertEqual([link for link, _ in ledger_links(text, PLANS)], ["../ledger/TD-001.md"])

    def test_each_ledger_link_opens_a_file(self):
        plans = sorted(PLANS.rglob("*.md"))
        self.assertTrue(plans)
        read, broken = 0, []
        for plan in plans:
            for link, path in ledger_links(plan.read_text(encoding="utf-8"), plan.parent):
                read += 1
                if not path.exists():
                    broken.append(f"{plan.relative_to(ROOT)}: {link}")
        self.assertTrue(read)
        self.assertEqual(broken, [], "a plan's link to a ledger entry opens nothing (archived since?)")


class PeopleLine(unittest.TestCase):
    def test_the_ledger_names_the_people_and_the_board_does_not(self):
        ledger = (LEDGER / "README.md").read_text(encoding="utf-8")
        board = (ROOT / "docs" / "user_attention" / "README.md").read_text(encoding="utf-8")
        self.assertTrue(ledgerboard.ledger_people(ledger))
        self.assertIsNone(ledgerboard.ledger_people(board))  # reads a README's preamble, the board's too


class NextIdPage(unittest.TestCase):
    def test_each_function_it_names_is_the_packages(self):
        page = (ROOT / "docs" / "spec" / "next-id.md").read_text(encoding="utf-8")
        named = set(re.findall(r"`([a-z_]\w*)\([^`]*\)`", page))
        self.assertIn("ids_held", named)
        self.assertEqual({n for n in named if not hasattr(ledgerboard, n)}, set())


class LogPrefixes(unittest.TestCase):
    def test_the_reserved_bullet_names_each_prefix_note_refuses(self):
        page = (ROOT / "docs" / "spec" / "entries-and-edits.md").read_text(encoding="utf-8")
        bullet = " ".join(page.split("**The writer prefixes are reserved:**")[1].split("\n- ")[0].split())
        prefixes = ledgerboard.LOG_PREFIXES + ledgerboard.LOG_MOVED_PREFIXES
        self.assertEqual([x for x in prefixes if f"`{x}`" not in bullet], [])


class FrontPage(unittest.TestCase):
    def test_the_boundary_is_stated_with_its_exceptions(self):
        readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
        self.assertIn("No logic in the package knows either consumer, but for the named exceptions that "
                      "[AGENTS.md](AGENTS.md) (*Boundaries*) lists.", readme)
        self.assertNotIn("no knowledge of any repo", readme)
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        boundaries = agents.split("\n### Boundaries\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("named exceptions to knowing no consumer", boundaries)


if __name__ == "__main__":
    unittest.main()
