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


class SentenceEnds(unittest.TestCase):
    def inside(self, text):
        return any("sentence end inside" in p[2] for p in L.sentence_problems(text, question=False, max_words=40))

    def test_a_question_or_exclamation_mark_after_an_abbreviation_ends_a_sentence(self):
        for mark in "?!":
            with self.subTest(mark):
                self.assertTrue(self.inside(f"I read A vs{mark} You read B."))
        self.assertFalse(self.inside("I read A vs. B."))

    def test_a_text_that_opens_with_a_dot_counts_only_its_own_dots(self):
        # the dots the text ends in are not the run its first stop belongs to
        self.assertTrue(self.inside(". You read B.."))


def names_of_the_check(module: str) -> set[str]:
    """The check's own names, read from the module that defines it: its four functions, and each private `_pt_` function
    or class. A `_pt_` constant is not one: it is data the check reads, and runs nothing."""
    return CHECKS | {n.name for n in ast.parse(module).body
                     if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                     and n.name.startswith("_pt_")}


def uses_of_the_check(source: str, check: set[str], *, defines_it: bool = False) -> list[str]:
    """Each place `source` names one of `check`'s names, as `<where>: <name>`; in the module, which `defines_it`, the
    check's own definitions are not read. Any mention counts, not only a call, so an alias, a function passed on and an
    import are found; and since every function is read, so is a helper a writer calls. A lookup by string
    (`getattr(L, "title_problems")`) is not seen."""
    found = []
    for top in ast.parse(source).body:
        where = getattr(top, "name", "the top level")
        if defines_it and where in check:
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
            if name in check:
                found.append(f"{where}: {name}")
    return found


class TheWritersDoNotCallIt(unittest.TestCase):
    """SPEC *Which writes a writer checks*: the module's edits and the writers never run the check themselves."""

    def test_nothing_in_the_package_uses_it(self):
        module, *writers = ((ROOT / "ledgerboard" / name).read_text(encoding="utf-8")
                            for name in ("__init__.py", "board.py", "ledger.py"))
        check = names_of_the_check(module)
        self.assertEqual(uses_of_the_check(module, check, defines_it=True), [])
        for name, source in zip(("board.py", "ledger.py"), writers, strict=True):
            with self.subTest(name):
                self.assertEqual(uses_of_the_check(source, check), [])

    def test_a_use_is_found(self):
        module = ("_pt_STOPS = '.?!'\nclass _pt_Gate: pass\ndef _pt_read(t): return t\n"
                  "def title_problems(t): return _pt_read(t)\n")
        check = names_of_the_check(module)
        self.assertEqual(check, CHECKS | {"_pt_Gate", "_pt_read"})
        self.assertEqual(uses_of_the_check(module, check, defines_it=True), [])
        for use, found in (
            ("def split(t): return title_problems(t)", "split: title_problems"),
            ("def split(t): return _pt_read(t)", "split: _pt_read"),
            ("def split(t): return _pt_Gate(t)", "split: _pt_Gate"),
            ("def split(t): return L.code_tokens(t)", "split: code_tokens"),
            ("def split(t): return map(title_problems, t)", "split: title_problems"),
            ("class Board:\n    def split(self): return title_problems(self.t)", "Board: title_problems"),
            ("also = title_problems", "the top level: title_problems"),
            ("from . import sentence_problems as s", "the top level: sentence_problems"),
            ("from . import _pt_read", "the top level: _pt_read"),
        ):
            with self.subTest(use):
                self.assertEqual(uses_of_the_check(module + use, check, defines_it=True), [found])
                self.assertEqual(uses_of_the_check(use, check), [found])  # a writer, which defines none of the names
        # A writer's own function is read whatever its name, so a `_pt_` one hides nothing.
        self.assertEqual(uses_of_the_check("def _pt_mine(t): return title_problems(t)", check),
                         ["_pt_mine: title_problems"])


if __name__ == "__main__":
    unittest.main()
