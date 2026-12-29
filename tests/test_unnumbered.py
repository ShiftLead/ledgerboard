"""Which files of ``unnumbered/`` are read, what is wrong with a faulty one (TD-421) and how its entry is shown
(TD-423; SPEC *An entry with no number yet*)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ledgerboard as L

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


class Flagged(unittest.TestCase):
    TODAY = "2026-01-03"

    def test_pickables_flags_give_the_file(self):
        files = {"README.md": readme(), NAME: GOOD + "**Blocked by:** TD-99\n"}
        got = L.pickable(L.load("", *tree(files))[0], "", today=self.TODAY)
        rec, = [r for r in got["flag_recs"] if r["field"] == "blocked by"]
        self.assertEqual(rec["id"], NAME)
        self.assertTrue(rec["text"].startswith(f"⚠ {NAME}: "), rec["text"])
        self.assertIn(rec["text"], got["flags"])
        self.assertEqual(got["flags"], [r["text"] for r in got["flag_recs"]])


class NamesUnnumbered(unittest.TestCase):
    NAMES = "## TD-1: Sort the orders\n\nSee 2026-01-02-0a0a0a0a for the export.\n"
    OTHER = "## TD-2: Count the orders\n\nBy day.\n"

    def ledger(self, *entries: str) -> str:
        files = {"README.md": readme(), NAME: GOOD}
        return L.load("", *tree(files))[0].replace(readme(), readme() + "\n" + "\n".join(entries))

    def flag(self, new: str, old: str | None) -> tuple[str, str, bool]:
        rec, = [r for r in L.check(new, "", old, today="2026-01-03") if r["kind"] == "names-unnumbered"]
        self.assertEqual(rec["id"].replace("TD-001", "TD-1"), "TD-1")
        self.assertIn(f"names {NAME}, which has no number yet", rec["text"])
        self.assertTrue(rec["text"].startswith({"error": "⚠ ", "info": "ℹ "}[rec["level"]]), rec["text"])
        return rec["level"], rec["field"], rec["standing"]

    def test_an_error_where_there_is_no_edit_to_judge(self):
        self.assertEqual(self.flag(self.ledger(self.NAMES), None), ("error", "blocked by", False))

    def test_information_on_an_entry_the_edit_left_alone(self):
        old = self.ledger(self.NAMES, self.OTHER)
        for what, new in (
                ("nothing edited", old),
                ("another entry edited", old.replace("By day.", "By week.")),
                ("the id re-padded", old.replace("TD-1:", "TD-001:")),
                ("blank lines after it", self.ledger(self.NAMES + "\n\n", self.OTHER))):
            with self.subTest(what):
                self.assertEqual(self.flag(new, old), ("info", "blocked by", True))

    def test_an_error_on_an_entry_the_edit_changed_or_added(self):
        for what, old in (
                ("changed", self.ledger(self.NAMES.replace("for the export", "about it"))),
                ("added", self.ledger(self.OTHER))):
            with self.subTest(what):
                self.assertEqual(self.flag(self.ledger(self.NAMES), old), ("error", "blocked by", False))

    def test_the_file_may_write_its_own_name(self):
        files = {"README.md": readme(), NAME: GOOD + "\nThis is 2026-01-02-0a0a0a0a.\n"}
        got = L.check(L.load("", *tree(files))[0], "", today="2026-01-03")
        self.assertEqual([r for r in got if r["kind"] == "names-unnumbered"], [])


class Paths(unittest.TestCase):  # TD-558
    FILE = "2026-01-02-0a0a0a0a.md"

    def test_a_backslash_path_is_read_as_a_slash_one(self):
        self.assertEqual(L._file_name(f"ledger\\unnumbered\\{self.FILE}"), self.FILE)
        for path in (f"ledger\\unnumbered\\{self.FILE}", "ledger\\archive\\TD-001.md"):
            self.assertTrue(L._can_name_entry(path), path)

    def test_a_file_with_no_number_outside_unnumbered_names_no_entry(self):
        for path in (self.FILE, f"ledger/{self.FILE}", f"ledger/archive/{self.FILE}"):
            self.assertFalse(L._can_name_entry(path), path)


if __name__ == "__main__":
    unittest.main()
