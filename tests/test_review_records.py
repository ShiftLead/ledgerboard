"""The findings tables under docs/reviews/ keep the columns of cadence.md §4.8's record (TD-371).

The review statistics read a row's cells by position and split on every pipe, escaped or not, so an
extra column or a pipe inside a cell hides the finding's class from them. A finding under no header
is not seen at all."""

import re
import unittest
from pathlib import Path

RECORDS = Path(__file__).resolve().parent.parent / "docs" / "reviews"
COLUMNS = ["id", "round", "by", "topic", "finding", "class", "status"]
CLASSES = {"build-changing", "minor", "unlabelled"}


def cells(line):
    return [c.strip() for c in line.strip()[1:-1].split("|")]


class FindingsTables(unittest.TestCase):
    def test_columns_and_classes(self):
        records = sorted(RECORDS.glob("TD-*.md"))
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
