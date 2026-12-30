"""The findings tables under docs/reviews/ keep the columns of cadence.md §4.8's record (TD-371).

The review statistics read a row's cells by position and split on every pipe, escaped or not, so an
extra column or a pipe inside a cell hides the finding's class from them. They read a record's first
findings table only, so a finding under no header, or in a later table, is not seen at all (TD-376)."""

import re
import tempfile
import unittest
from pathlib import Path

from ledgerboard import COMMENT_RE

RECORDS = Path(__file__).resolve().parent.parent / "docs" / "reviews"
COLUMNS = ["id", "round", "by", "topic", "finding", "class", "status"]
CLASSES = {"build-changing", "minor", "unlabelled"}



def record_files(folder):
    """The review records, named for their entry in either spelling."""
    return sorted(path for prefix in ("LB", "TD") for path in folder.glob(f"{prefix}-*.md"))


def cells(line):
    return [c.strip() for c in line.strip()[1:-1].split("|")]


class FindingsTables(unittest.TestCase):
    def test_a_record_of_either_spelling_is_read(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("TD-001.md", "LB-002.md", "README.md"):
                Path(folder, name).write_text("", encoding="utf-8")
            self.assertEqual([path.name for path in record_files(Path(folder))], ["LB-002.md", "TD-001.md"])

    def test_one_findings_table_per_record(self):
        records = record_files(RECORDS)
        self.assertTrue(records)
        wrong = []
        for path in records:
            lines = path.read_text(encoding="utf-8").split("\n")
            headers = [n for n, line in enumerate(lines, 1) if line.startswith("|") and cells(line)[0] == "id"]
            if len(headers) > 1:
                wrong.append(f"{path.name}: findings tables at lines {headers} (add the rows to the first)")
        self.assertEqual(wrong, [])

    def test_no_comment_hides_a_row(self):
        wrong = []
        for path in record_files(RECORDS):
            text = path.read_text(encoding="utf-8")
            read = set(COMMENT_RE.sub("", text).split("\n"))
            wrong += [f"{path.name}:{n}: the statistics lose or cut this row (a cell spells a comment opener ＜!--)"
                      for n, line in enumerate(text.split("\n"), 1) if line.startswith("|") and line not in read]
            wrong += [f"{path.name}:{n}: a comment opener in a row (spelt ＜!--)"
                      for n, line in enumerate(text.split("\n"), 1) if line.startswith("|") and "<!--" in line]
        self.assertEqual(wrong, [])

    def test_each_finding_names_a_review_of_its_record(self):
        wrong = []
        for path in record_files(RECORDS):
            rows = [cells(line) for line in path.read_text(encoding="utf-8").split("\n") if line.startswith("|")]
            reviews = {row[0] for row in rows if re.fullmatch(r"R\d+", row[0])}
            wrong += [f"{path.name}: {row[0]} names review {row[2]!r}, which the Reviews table has not"
                      for row in rows if re.fullmatch(r"F\d+", row[0]) and row[2] not in reviews]
        self.assertEqual(wrong, [])

    def test_columns_and_classes(self):
        records = record_files(RECORDS)
        self.assertTrue(records)
        wrong = []
        for path in records:
            inside = False
            for number, line in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
                where = f"{path.name}:{number}"
                if not line.startswith("|"):
                    inside = False
                elif cells(line)[0] == "id":
                    inside = True
                    if cells(line) != COLUMNS:
                        wrong.append(f"{where}: columns {cells(line)}")
                elif not inside:
                    if re.match(r"\|\s*F\d+\s*\|", line):
                        wrong.append(f"{where}: a finding outside a table with an id header")
                elif not set(line) <= set("|-: "):
                    row = cells(line)
                    if len(row) != len(COLUMNS):
                        wrong.append(f"{where}: {len(row)} cells (a pipe inside a cell is written ｜)")
                    elif row[5].lower() not in CLASSES:
                        wrong.append(f"{where}: class {row[5]!r}")
        self.assertEqual(wrong, [])


if __name__ == "__main__":
    unittest.main()
