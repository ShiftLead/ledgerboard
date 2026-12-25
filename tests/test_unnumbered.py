"""Which files of ``unnumbered/`` are read, and what is wrong with a faulty one (TD-421; SPEC *An entry with no
number yet*)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ledgerboard as L  # noqa: E402

GOOD = "## Export the orders\n\n**Priority:** Medium\n**Added:** 2026-01-02\n**Status:** Open\n"
NAME = "unnumbered/2026-01-02-0a0a0a0a.md"
NO_HEADING = "it must open with a `## <title>` heading"
UNCLOSED = "an HTML comment is not closed in the file"


def readme(major: int = 4) -> str:
    return f"# Ledger\n\nLedgerboard: {major}\n"


def tree(files: dict[str, str]):
    return L._dict_ls(files), files.get


def problems(files: dict[str, str]) -> list[str]:
    return L.v2_problems("", *tree(files))


class Faults(unittest.TestCase):
    def test_a_well_formed_file_has_none(self):
        for text in (GOOD, GOOD + "\n<!-- a note\n## not a heading\n-->\n", GOOD.replace("\n", "\r\n")):
            self.assertIsNone(L.unnumbered_problem(text), text)

    def test_each_fault_is_named(self):
        for text, why in (
                ("", NO_HEADING),
                ("Export the orders\n", NO_HEADING),
                ("\n" + GOOD, NO_HEADING),
                ("### Export the orders\n", NO_HEADING),
                ("## \n\nbody\n", NO_HEADING),
                ("##    \n\nbody\n", NO_HEADING),
                ("## Export <!-- the --> orders\n", NO_HEADING),
                ("## TD-7: Export the orders\n", "its heading is its title alone, with no id"),
                (GOOD + "\n<!-- left open\n", UNCLOSED),
                (GOOD + "\n## Another\n", "it holds a second `## ` heading — a file is one entry")):
            with self.subTest(text=text):
                self.assertEqual(L.unnumbered_problem(text), why)
                self.assertEqual(problems({"README.md": readme(), NAME: text}), [f"{NAME}: {why}"])
                self.assertEqual(L.load("", *tree({"README.md": readme(), NAME: text}))[0], readme())


class WhichFiles(unittest.TestCase):
    # each holds a well-formed entry, so that its name alone keeps it out
    MISNAMED = ("README.md", "notes.md", "2026-01-02-0A0A0A0A.md", "2026-01-02-0a0a0a0.md",
                "2026-01-02-0a0a0a0a0.md", "x2026-01-02-0a0a0a0a.md", "2026-01-02-0a0a0a0a.md.md")
    NOT_MARKDOWN = (".gitkeep", "2026-01-02-0a0a0a0a.txt", "2026-01-02-0a0a0a0a.md.bak")

    def files(self, major: int) -> dict[str, str]:
        out = {"README.md": readme(major), NAME: GOOD}
        for i, n in enumerate(self.MISNAMED + self.NOT_MARKDOWN):
            out[f"unnumbered/{n}"] = f"## Stray {i}\n"
        return out

    def test_only_a_file_named_as_one_is_loaded(self):
        text = L.load("", *tree(self.files(4)))[0]
        self.assertEqual(text, readme() + "\n" + GOOD.replace("\n", f"\n<!-- ledgerboard: {NAME} -->\n", 1))

    def test_a_markdown_file_under_another_name_is_named(self):
        named = sorted(f"unnumbered/{n}" for n in self.MISNAMED if n != "README.md")
        self.assertEqual(problems(self.files(4)),
                         [f"{n}: its name must be <YYYY-MM-DD>-<8 hex>.md" for n in named])

    def test_below_4_none_is_read_or_judged(self):
        for major in (2, 3):
            files = {**self.files(major), "unnumbered/2026-01-03-0b0b0b0b.md": "no heading\n"}
            self.assertEqual(L.load("", *tree(files))[0], readme(major))
            self.assertEqual(problems(files), [])


class NoPreamble(unittest.TestCase):
    # no numbered entry, so that nothing but the file's own comment ends the preamble
    def test_a_fields_line_in_the_file_declares_nothing(self):
        files = {"README.md": readme() + "Fields: Owner = grinder\n",
                 NAME: GOOD + "\nFields: Kind = build\nFields: unreadable\n"}
        text = L.load("", *tree(files))[0]
        self.assertIn("Fields: unreadable", text)
        self.assertEqual(L.declared(text), ({"owner": ("grinder",)}, []))
        self.assertEqual(L.declarations(text), L.declarations(files["README.md"]))
        self.assertEqual(len(L.declarations(text)), 1)


if __name__ == "__main__":
    unittest.main()
