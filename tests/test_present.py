"""``_present()``: what the code has made sure of is returned as it is, and a broken assumption is raised."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ledgerboard as L  # noqa: E402


class Present(unittest.TestCase):
    def test_a_value_that_is_there_is_returned_even_when_it_is_empty(self) -> None:
        for value in ("", 0, [], "x"):
            self.assertIs(L._present(value), value)

    def test_none_is_raised_and_never_read_as_empty(self) -> None:
        with self.assertRaises(AssertionError):
            L._present(None)


if __name__ == "__main__":
    unittest.main()
