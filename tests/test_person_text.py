"""Text a person reads (v3.2, SPEC *Text a person reads*): what the fixtures do not show on their own — the eight
names the module exports, and that no writer of the package calls the check (TD-111 D3)."""

import ast
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import ledgerboard as L  # noqa: E402

NAMES = ("person_text_problems", "title_problems", "sentence_problems", "code_tokens", "PersonTextProblem",
         "SENTENCE_WORDS", "CODE_EXTS", "ACTOR_WORDS")
CHECKS = {"person_text_problems", "title_problems", "sentence_problems", "code_tokens"}


class TheExports(unittest.TestCase):
    def test_the_eight_names(self):
        for name in NAMES:
            self.assertTrue(hasattr(L, name), name)

    def test_a_problem_unpacks_as_a_tuple(self):
        (problem,) = L.title_problems("Fix TD-5")
        rule, refuse, line = problem
        self.assertEqual((rule, refuse), (3, True))
        self.assertEqual((problem.rule, problem.refuse, problem.line), (rule, refuse, line))

    def test_the_constants(self):
        self.assertEqual(L.SENTENCE_WORDS, 25)
        self.assertIsInstance(L.CODE_EXTS, tuple)
        self.assertIsInstance(L.ACTOR_WORDS, tuple)
        for form in ("I", "I'll", "I'm", "I've", "I'd", "i"):
            self.assertNotIn(form, L.ACTOR_WORDS)

    def test_rule_four_never_refuses(self):
        (problem,) = L.person_text_problems(None, (), "see foo.py", question=True)
        self.assertEqual((problem.rule, problem.refuse), (4, False))

    def test_person_text_uses_the_sentence_words(self):
        text = " ".join(["word"] * L.SENTENCE_WORDS) + "?"
        self.assertEqual(L.person_text_problems(text, question=True), [])
        self.assertEqual(L.sentence_problems(text, question=True, max_words=L.SENTENCE_WORDS), [])
        self.assertEqual(len(L.sentence_problems(text, question=True, max_words=L.SENTENCE_WORDS - 1)), 1)

    def test_pure(self):
        # Reads only its arguments: the same call twice gives the same answer, and the lists passed are not changed.
        actors, people = ["session"], ["Dana"]
        args = ("Should I merge it?", ["Go — a session merges it", "Wait — Dana waits"], "see foo.py")
        first = L.person_text_problems(*args, question=True, actors=actors, people=people)
        self.assertEqual(first, L.person_text_problems(*args, question=True, actors=actors, people=people))
        self.assertEqual((actors, people), (["session"], ["Dana"]))


def uses_of_the_check(source: str) -> list[str]:
    """Each place `source` names one of the check's functions outside the check itself, as `<where>: <name>`. The
    check is its four functions and its private `_pt_` helpers. Any mention counts, not only a call, so an alias, a
    function passed on and an import are found; and since every function is read, so is a helper a writer calls."""
    def own(name):
        return name in CHECKS or name.startswith("_pt_")

    tree = ast.parse(source)
    functions = CHECKS | {n.name for n in tree.body if isinstance(n, ast.FunctionDef) and own(n.name)}
    found = []
    for top in tree.body:
        where = getattr(top, "name", "the top level")
        if own(where):
            continue
        for node in ast.walk(top):
            if isinstance(node, ast.Name):
                name = node.id
            elif isinstance(node, ast.Attribute):
                name = node.attr
            elif isinstance(node, ast.alias):
                name = node.name
            else:
                continue
            if name in functions:
                found.append(f"{where}: {name}")
    return found


class TheWritersDoNotCallIt(unittest.TestCase):
    """SPEC *Which writes a writer checks*: the module's edits and the writers never run the check themselves."""

    def test_nothing_in_the_package_uses_it(self):
        for name in ("__init__.py", "board.py", "ledger.py"):
            with self.subTest(name):
                source = (ROOT / "ledgerboard" / name).read_text(encoding="utf-8")
                self.assertEqual(uses_of_the_check(source), [])

    def test_a_use_is_found(self):
        check = "def _pt_read(t): return t\ndef title_problems(t): return _pt_read(t)\n"
        self.assertEqual(uses_of_the_check(check), [])
        for use, found in (
            ("def split(t): return title_problems(t)", "split: title_problems"),
            ("def split(t): return _pt_read(t)", "split: _pt_read"),
            ("def split(t): return L.code_tokens(t)", "split: code_tokens"),
            ("def split(t): return map(title_problems, t)", "split: title_problems"),
            ("class Board:\n    def split(self): return title_problems(self.t)", "Board: title_problems"),
            ("also = title_problems", "the top level: title_problems"),
            ("from . import sentence_problems as s", "the top level: sentence_problems"),
        ):
            with self.subTest(use):
                self.assertEqual(uses_of_the_check(check + use), [found])


if __name__ == "__main__":
    unittest.main()
