"""One run (SPEC *A run*, TD-388): each different text is parsed once and each state judged once inside it, what it
keeps is each caller's own to change, and nothing outlives it."""

import sys
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import ledgerboard as L  # noqa: E402
from ledgerboard import ledger as writer  # noqa: E402

DAY = "2026-01-15"
LEDGER = "docs/ledger"


def entry(n: int, status: str = "Open", extra: str = "") -> str:
    return (f"## TD-{n:03d}: Entry {n}\n\n**Priority:** Low\n**Type:** debt\n**Added:** 2026-01-01\n"
            f"**Status:** {status}\n{extra}\n**Why:** because.\n")


def a_ledger(open_: int = 6, archived: int = 6) -> writer.Ledger:
    files = {f"{LEDGER}/README.md": "# Ledger\n\nLedgerboard: 3\n"}
    for n in range(1, open_ + 1):
        files[f"{LEDGER}/TD-{n:03d}.md"] = entry(n)
    for n in range(open_ + 1, open_ + archived + 1):
        files[f"{LEDGER}/{L.LEDGER_ARCHIVE}/TD-{n:03d}.md"] = entry(n, "Resolved")
    return writer.Ledger(LEDGER, files, True, None)


def one_change() -> dict[str, str]:
    return {f"{LEDGER}/TD-001.md": entry(1).replace("because.", "another reason.")}


def parses():
    """A patch over the parser that counts each text it is given."""
    seen: Counter = Counter()
    parse = L._parse_entries

    def counted(text):
        seen[text] += 1
        return parse(text)

    return seen, mock.patch.object(L, "_parse_entries", counted)


def judgements():
    return mock.patch.object(L, "_judge", wraps=L._judge)


class Parsing(unittest.TestCase):
    def test_one_gate_parses_each_different_text_once(self):
        led, (seen, patch) = a_ledger(), parses()
        with patch:
            writer.gate(led, one_change(), today=DAY)
        self.assertGreater(len(seen), 12)
        self.assertEqual(set(seen.values()), {1})

    def test_no_number_of_texts_is_too_many(self):
        texts, (seen, patch) = [entry(n) for n in range(1, 20_001)], parses()
        with patch, L.one_run():
            for text in texts + texts:
                L.entries(text)
        self.assertEqual((len(seen), set(seen.values())), (20_000, {1}))

    def test_nothing_is_kept_past_the_run(self):
        seen, patch = parses()
        with patch:
            for _ in range(2):
                with L.one_run():
                    L.entries(entry(1))
            L.entries(entry(1))
        self.assertEqual(seen[entry(1)], 3)
        self.assertIsNone(L._RUN.get())

    def test_an_error_ends_the_run(self):
        with self.assertRaises(KeyError), L.one_run():
            raise KeyError
        self.assertIsNone(L._RUN.get())

    def test_a_changed_record_changes_no_later_call(self):
        text = ("## TD-001: One\n\n**Priority:** Low\n**Status:** Open\n**Status:** Open\n\n"
                "**Blocked by:** TD-002\n")
        clean = L.entries(text)
        self.assertEqual((clean[0]["below"], clean[0]["repeated"]), (["blocked by"], ["status"]))
        with L.one_run():
            for _ in range(2):  # the first call parses, the second reads what was kept
                got = L.entries(text)
                self.assertEqual(got, clean)
                got[0]["id"] = "TD-999"
                got[0]["fields"]["priority"] = "High"
                got[0]["below"].append("type")
                got[0]["repeated"].clear()
                got.clear()
            self.assertEqual(L.entries(text), clean)


class Judging(unittest.TestCase):
    def setUp(self):
        self.asked: list[str] = []
        self.state = "open"
        self.ledger = entry(1, extra="**Blocked by:** other#TD-001\n")

    def resolve(self, item):
        self.asked.append(item)
        return {"state": "unresolved", "why": self.state}

    def check(self, resolve, ledger=None, archive="", old=None, rank=None, today=DAY):
        return L.check(ledger or self.ledger, archive, old, resolve, rank, today=today)

    def test_the_same_state_is_judged_once_in_a_run(self):
        resolve = self.resolve
        with judgements() as judge, L.one_run():
            first = self.check(resolve)
            self.assertTrue(first)
            want = [dict(r) for r in first]
            first[0]["text"] = "changed"
            first.clear()
            self.assertEqual(self.check(resolve), want)
        self.assertEqual((judge.call_count, len(self.asked)), (1, 1))

    def test_any_other_state_is_judged(self):
        resolve = self.resolve
        other = {"ledger": entry(2), "archive": entry(3, "Resolved"), "old": "", "rank": "", "today": "2026-01-16"}
        with judgements() as judge, L.one_run():
            self.check(resolve)
            for name, value in other.items():
                self.check(resolve, **{name: value})
            self.check(lambda item: self.resolve(item))
            self.check(None)
        self.assertEqual(judge.call_count, len(other) + 3)

    def test_the_next_run_asks_the_resolver_again(self):
        resolve = self.resolve
        texts = []
        for self.state in ("first answer", "second answer"):
            with L.one_run():
                texts.append(" ".join(r["text"] for r in self.check(resolve)))
        texts.append(" ".join(r["text"] for r in self.check(resolve)))  # no run opened: one of its own
        self.assertEqual(len(self.asked), 3)
        self.assertIn("first answer", texts[0])
        self.assertIn("second answer", texts[1])

    def test_a_caller_judging_the_gate_s_states_does_no_new_work(self):
        led, changes = a_ledger(), one_change()
        text, arch = led.texts()
        after = led.overlay(changes).texts()[0]
        with judgements() as judge, L.one_run():
            writer.gate(led, changes, today=DAY)
            for state in (text, after):
                L.check(state, arch, text, None, led.rank(), today=DAY)
        self.assertEqual(judge.call_count, 2)


if __name__ == "__main__":
    unittest.main()
