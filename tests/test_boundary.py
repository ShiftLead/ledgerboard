"""The package's boundary (AGENTS.md *Boundaries*): the module reads no file and no clock, and none of the three
files runs a process or reaches the network. Held by reading each file's source, so a call on a path no test takes is
still seen: its imports, what it uses of each import, the builtins that need no import, and in the module the
methods that read through a path or an open file it is passed. A file in any folder of the package is held to the
same, and none imports the package by its name, so the same bytes load at top level and as a subpackage.

And no consumer is named in the package's code but where ``NAMED`` lists it (TD-500). Its names, its strings and
the release header's SYNCED FILE line are read; other comments, docstrings and a rule's citation are not. So a
consumer's words that hold no name, as ``MACHINE_LINE_RES`` and ``STAMP_LINES`` do, are not seen here.

``fixtures/run.py`` is held too, to running no process, so no git (TD-501): read the same way, its imports and what
it uses of each against a list of its own."""

import ast
import importlib
import json
import re
import sys
import tempfile
import types
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# What a file may use of each module it imports: the names listed, or with ANY every name that is not itself a
# module (``re.compile``, never ``json.codecs``). A module that can reach outside the text has its names listed.
ANY = None
TEXT = {"__future__": ANY, "collections": ANY, "collections.abc": ANY, "dataclasses": ANY, "datetime": ANY, "re": ANY}
CLI = {"argparse": ANY, "json": ANY, "os.path": ANY, "sys": {"argv", "exit", "stderr", "stdin", "stdout"}}
ALLOWED = {
    # hashlib (v3.0): key_id()'s SHA-256, a function of the text alone
    "__init__.py": {**TEXT, "hashlib": {"sha256"}, "logging": {"getLogger"}, "typing": ANY,
                    "contextlib": {"contextmanager"}, "contextvars": {"ContextVar"},  # TD-388: one_run()
                    "functools": {"lru_cache", "wraps"}},  # TD-389: the prefix scope's decorators
    "board.py": {**TEXT, **CLI, "secrets": ANY, "functools": {"wraps"}, "tempfile": {"mkstemp"}, "typing": {"Concatenate", "ParamSpec", "TypeVar"}, "ledgerboard": ANY, "ledgerboard.ledger": ANY,
                 "os": {"chmod", "fdopen", "listdir", "mkdir", "replace", "rmdir", "sep", "stat", "umask", "unlink"}},
    "ledger.py": {**TEXT, **CLI, "secrets": {"token_hex"}, "ledgerboard": ANY, "ledgerboard.board": ANY, "os": {"listdir", "sep"}},
}
# Builtins that run code the source does not show, or reach every other builtin by name; and the ones that read.
HIDDEN = {"__builtins__", "__import__", "__loader__", "__spec__", "breakpoint", "compile", "eval", "exec", "globals"}
READS = {"input", "open"}
# And the methods that read through a value passed in, a path or an open file, with no import to show it.
READ_METHODS = {"exists", "glob", "is_dir", "is_file", "iterdir", "lstat", "open", "read", "read_bytes", "read_text",
                "readinto", "readline", "readlines", "readlink", "rglob", "stat", "walk"}
# The methods that read the clock (`datetime` is allowed whole): the module is passed the date (TD-498).
CLOCK_METHODS = {"now", "today", "utcnow"}

# What the fixture runner may use (TD-501): it reads and writes files and loads the package under test, and runs no
# process, so the names of `os` and of each other module that can reach one are listed.
RUNNER = "fixtures/run.py"
RUNNER_ALLOWED = {
    "__future__": ANY, "argparse": ANY, "contextlib": ANY, "datetime": ANY, "hashlib": ANY, "io": ANY, "json": ANY,
    "pathlib": ANY, "re": ANY, "stat": ANY, "tempfile": ANY, "os.path": ANY,
    "importlib": {"import_module"}, "importlib.util": {"module_from_spec", "spec_from_file_location"},
    "collections.abc": {"Callable", "Iterator"}, "types": {"ModuleType"},  # names for type hints
    "typing": {"Any", "TypeVar"},  # type hints too
    "inspect": {"signature"}, "shutil": {"copytree", "rmtree"}, "sys": {"exit", "modules", "stderr", "stdin", "stdout"},
    "os": {"chdir", "chmod", "fdopen", "fsencode", "getcwd", "lstat", "replace", "sep", "umask", "unlink", "walk"},
}

# The consumers' names: ShiftLead, its Python package and its `ao` command; agent-cadence and "the cadence".
CONSUMER = re.compile(r"shift[-_ ]?lead|sessionorc|cadence|(?<![A-Za-z])ao(?![A-Za-z])", re.IGNORECASE)
CITATION = re.compile(r"\bcadence\.md §\d+(?:\.\d+)*")  # a rule cited by number
# Each use of one that is there, by file: the text that holds the name, and how many strings (or header lines) hold
# it, or ANY for a name of the code, used as often as the code likes. A listed text that reads as a name is only the
# whole of a name or string, never a part of one. Each is an exception AGENTS.md names, or a break with its entry.
NAMED = {
    "__init__.py": {
        "canonical copy: ShiftLead/ledgerboard": 1,  # the release header: this repo, and who vendors it
        "(vendored by agent-cadence as": 1,
        "^shiftlead: (?:board|answer) ": 1,  # the insert subjects from before ledgerboard
        r"^shiftlead: board decide ": 1,
        "CADENCE_FIELDS": ANY,  # the cadence's header fields
        "the cadence's own field": 1,
        "cadence/ledger-ids": 1,  # the id counter's branch
    },
    "board.py": {"canonical copy: ShiftLead/ledgerboard": 1, "(vendored by agent-cadence as": 1},
    "ledger.py": {
        "canonical copy: ShiftLead/ledgerboard": 1,
        "(vendored by agent-cadence as": 1,
        "CADENCE_FIELDS": ANY,
        "cadence": 1,  # field_summary()'s `defined_by`
    },
}


def words_of(source: str) -> list[tuple[int, str, bool]]:
    """Each name and string of ``source``'s code, and its SYNCED FILE line: its line, its text and whether it is a
    name. Docstrings are left out."""
    words = [(n, line, False) for n, line in enumerate(source.splitlines(), 1) if line.startswith("# SYNCED FILE")]
    docstrings = set()
    for node in ast.walk(ast.parse(source)):  # a parent is walked before its children
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if ast.get_docstring(node) is not None:
                first = node.body[0]
                assert isinstance(first, ast.Expr)
                docstrings.add(first.value)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (str, bytes)) and node not in docstrings:
                words.append((node.lineno, str(node.value), False))
            continue
        # every other identifier a node holds: a name, an attribute, a definition, an argument, an import
        for _, value in ast.iter_fields(node):
            for item in value if isinstance(value, list) else [value]:
                if isinstance(item, str):
                    words.append((getattr(node, "lineno", 0), item, True))
    return words


def named(file: str, source: str, listed: dict) -> list[str]:
    """Where ``source``, as the package's ``file``, names a consumer beyond ``listed``, and each of ``listed`` that
    it no longer holds as often as listed."""
    found, held = [], Counter()
    for line, word, is_name in words_of(source):
        rest = word if is_name else CITATION.sub("", word)
        for text, count in listed.items():
            if is_name and count is not ANY:
                continue
            if (word == text) if text.isidentifier() else (text in rest):
                held[text] += 1
                rest = rest.replace(text, " ")
        if CONSUMER.search(rest):
            found.append(f"{file}:{line}: names a consumer: {' '.join(rest.split())[:100]}")
    for text, count in listed.items():
        if not held[text] if count is ANY else held[text] != count:
            found.append(f"{file}: {text!r} is listed {'' if count is ANY else f'{count} time(s) '}"
                         f"and found {held[text]}")
    return found


def files_of(package: Path) -> set[str]:
    """Every ``.py`` file of ``package``, in any folder of it, by its path within."""
    return {p.relative_to(package).as_posix() for p in package.rglob("*.py")}


def by_name(module: str) -> bool:
    """Whether ``module``, imported with no leading dot, is the package or a part of it."""
    return module.split(".")[0] == "ledgerboard"


def outside(file: str, source: str, allowed: dict | None = None) -> list[str]:
    """What ``source``, as ``file``, uses beyond ``allowed`` (``ALLOWED``'s for that file of the package, when none is
    given) and the builtins and methods it may call."""
    tree, found = ast.parse(source), []
    allowed = ALLOWED[file] if allowed is None else allowed
    refused = HIDDEN | READS if file == "__init__.py" else HIDDEN
    parent = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
    bound: dict[str, str] = {}  # each name an import gives a module anywhere in the file, to that module

    def use(node: ast.stmt | ast.expr, module: str, name: str) -> str | None:
        """Record ``module.name`` if the file may not use it; the module it is, when it is one the file may use."""
        full = f"{module}.{name}"
        if full in allowed:
            return full
        names = allowed[module]
        if names is ANY:
            got = getattr(importlib.import_module(module), name, None)
            ok = got is not None and not isinstance(got, types.ModuleType)
        else:
            ok = name in names
        if not ok:
            found.append(f"{file}:{node.lineno}: {full}")
        return None

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name not in allowed or by_name(a.name):
                    found.append(f"{file}:{node.lineno}: import {a.name}")
                else:
                    bound[a.asname or a.name.split(".")[0]] = a.name if a.asname else a.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom):
            module = ".".join(filter(None, ("ledgerboard" if node.level else "", node.module)))
            if module not in allowed or node.level > 1 or (not node.level and by_name(module)):
                found.append(f"{file}:{node.lineno}: from {'.' * node.level}{node.module or ''} import")
                continue
            for a in node.names:
                if sub := use(node, module, a.name):
                    bound[a.asname or a.name] = sub
    for node in ast.walk(tree):
        if file == "__init__.py" and isinstance(node, ast.Attribute) and node.attr in READ_METHODS:
            found.append(f"{file}:{node.end_lineno}: .{node.attr}")
        if file == "__init__.py" and isinstance(node, ast.Attribute) and node.attr in CLOCK_METHODS:
            found.append(f"{file}:{node.end_lineno}: .{node.attr} reads the clock: the module is passed the date")
        if not isinstance(node, ast.Name):
            continue
        if node.id in refused:
            found.append(f"{file}:{node.lineno}: {node.id}")
        module = bound.get(node.id)
        while module:  # os, then os.path, then the name used of it
            up = parent[node]
            if not isinstance(up, ast.Attribute):  # passed on or renamed, where what is used of it is not seen
                found.append(f"{file}:{node.lineno}: {module} itself, not a name of it")
                break
            module, node = use(up, module, up.attr), up
    return found


def runner_outside(source: str) -> list[str]:
    """What ``source``, as the fixture runner, uses that could start a process: all ``outside()`` finds by
    ``RUNNER_ALLOWED``, and the ways round it that the runner's own loading of the package opens."""
    found = outside(RUNNER, source, RUNNER_ALLOWED)
    tree = ast.parse(source)
    parent = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):  # bound bare, either would pass the checks by attribute below
            found += [f"{RUNNER}:{node.lineno}: from {node.module} import {a.name}" for a in node.names
                      if (node.module, a.name) in {("importlib", "import_module"), ("sys", "modules")}]
        if not isinstance(node, ast.Attribute):
            continue
        used, up = ast.unparse(node), parent[node]
        # These are matched by the attribute's name, so under an alias or through a loaded module too.
        if node.attr in {"os", "_os", "subprocess"}:  # a loaded module's own import of it
            found.append(f"{RUNNER}:{node.end_lineno}: {used}")
        # sys.modules only to put the loaded package in, never to take a module out
        if node.attr == "modules" and not (isinstance(up, ast.Subscript) and isinstance(up.ctx, ast.Store)):
            found.append(f"{RUNNER}:{node.end_lineno}: {used} read")
        # import_module only for a part of the package under test
        if node.attr == "import_module" and not (
                isinstance(up, ast.Call) and up.args and ast.unparse(up.args[0]).startswith("f'{L.__name__}.")):
            found.append(f"{RUNNER}:{node.end_lineno}: {used} of another module")
    return found


class Boundary(unittest.TestCase):
    def source(self, file: str) -> str:
        return (ROOT / "ledgerboard" / file).read_text(encoding="utf-8")

    def test_every_file_of_the_package_is_held(self):
        self.assertEqual(files_of(ROOT / "ledgerboard"), set(ALLOWED))

    def test_a_file_in_a_folder_of_the_package_is_seen(self):
        with tempfile.TemporaryDirectory() as tmp:
            package = Path(tmp)
            (package / "a" / "b").mkdir(parents=True)
            (package / "a" / "b" / "extra.py").touch()
            self.assertEqual(files_of(package), {"a/b/extra.py"})

    def test_the_package_stays_inside(self):
        for file in ALLOWED:
            with self.subTest(file=file):
                self.assertEqual(outside(file, self.source(file)), [],
                                 "outside the boundary (AGENTS.md), or a harmless name to add to ALLOWED")

    def assert_refused(self, file: str, *added: str) -> None:
        """Each of ``added``, as a function of its own at the end of ``file``, is refused at its own lines, and
        nothing else is. One parse reads them all."""
        self.assert_lines_refused(self.source(file), lambda source: outside(file, source), file, added)

    def assert_lines_refused(self, source: str, check, file: str, added: tuple[str, ...]) -> None:
        spans = {}
        for n, code in enumerate(added):
            first = source.count("\n") + 1
            source += f"def added_{n}(path):\n" + "".join(f"    {line}\n" for line in code.split("; "))
            spans[code] = range(first, source.count("\n") + 1)
        at = {int(problem.split(":")[1]) for problem in check(source)}
        for code, span in spans.items():
            with self.subTest(file=file, code=code):
                self.assertTrue(at & set(span))
        self.assertLessEqual(at, {line for span in spans.values() for line in span})

    def test_a_file_read_in_the_module_is_refused(self):
        self.assert_refused(
            "__init__.py", "open(path).read()", "read = open; read(path)", "input()", "path.read_text()",
            "path.read_bytes()", "path.open()", "read = path.read_text; read()", "list(path.iterdir())",
            "path.parent.glob('*')", "path.exists()", "path.read()", "path.readlines()", "import os", "import io",
            "from pathlib import Path", "from . import board", "from .board import fs_read", "import logging.config",
            "logging.FileHandler(path)", "from logging import FileHandler", "logging.os.listdir(path)",
            "eval('open')(path)", "__import__('os')", "__builtins__['open'](path)", "globals()['__builtins__']")

    def test_a_clock_read_in_the_module_is_refused(self):
        self.assert_refused(
            "__init__.py", "date.today()", "datetime.now()", "datetime.utcnow()", "read = date.today; read()",
            "import datetime as clock; clock.date.today()", "from datetime import datetime as at; at.today()")

    def test_an_import_of_the_package_by_name_is_refused(self):
        for file in ALLOWED:
            self.assert_refused(
                file, "import ledgerboard", "import ledgerboard.ledger", "import ledgerboard.board as B",
                "from ledgerboard import ledger", "from ledgerboard import board", "from ledgerboard import parse",
                "from ledgerboard.ledger import main", "from ledgerboard.board import main")

    def test_a_process_call_in_any_file_is_refused(self):
        for file in ALLOWED:
            self.assert_refused(
                file, "import os; os.system('true')", "import os; os.popen('true')", "from os import system",
                "import os as system_calls; system_calls.execv(path, [path])", "import os; run = os; run.fork()",
                "import os; getattr(os, 'system')('true')", "import os; os.path.os.system('true')",
                "import subprocess", "import socket", "import sys; sys.modules['os'].system('true')",
                "from re import functools", "exec('import os')")
        self.assert_refused("board.py", "tempfile._os.system('true')", "from . import ledger as L; L.os.system('true')")
        self.assert_refused("ledger.py", "from .board import os", "from . import board as B; B.os.system('true')")

    def test_the_fixture_runner_starts_no_process(self):
        self.assertEqual(runner_outside((ROOT / RUNNER).read_text(encoding="utf-8")), [],
                         "fixtures/run.py runs no process, so no git (AGENTS.md), or a harmless name to add to "
                         "RUNNER_ALLOWED")

    def test_a_process_call_in_the_fixture_runner_is_refused(self):
        self.assert_lines_refused((ROOT / RUNNER).read_text(encoding="utf-8"), runner_outside, RUNNER, (
            "import subprocess", "from subprocess import run", "import os; os.system('git ls-files')",
            "import os; os.popen('git ls-files')", "from os import posix_spawn", "import os; run = os; run.fork()",
            "import os; os.execvp('git', ['git'])", "import os; os.spawnlp(0, 'git', 'git')", "import pty",
            "import asyncio", "import multiprocessing", "exec('import subprocess')", "__import__('subprocess')",
            "import importlib; importlib.import_module('subprocess')",
            "import importlib; load = importlib.import_module; load(path)", "import sys; sys.modules['os']",
            "path.os.system('git ls-files')", "path.subprocess.run(['git'])",
            "from importlib import import_module; import_module('subprocess').run(['git'])",
            "from importlib import import_module as load; load('subprocess').run(['git'])",
            "from sys import modules; modules['os'].system('git ls-files')",
            "from sys import modules as loaded; loaded['os'].system('git ls-files')",
            "import importlib as il; il.import_module('subprocess').run(['git'])",
            "import sys as system; system.modules['os'].system('git ls-files')",
            "path.sys.modules['os'].system('git ls-files')", "path._os.system('git ls-files')"))

    def test_the_package_names_no_consumer_but_where_listed(self):
        self.assertLessEqual(set(NAMED), set(ALLOWED))
        for file in ALLOWED:
            with self.subTest(file=file):
                self.assertEqual(named(file, self.source(file), NAMED.get(file, {})), [],
                                 "a consumer's name in the package (AGENTS.md): take it out, or list it in NAMED "
                                 "with the exception AGENTS.md names or the entry that files it")

    def test_a_new_use_of_a_consumer_name_is_refused(self):
        for file, listed in NAMED.items():
            for code in ('x = "ShiftLead"', 'x = "run `ao msg`"', 'x = f"{x} agent-cadence"', 'x = b"sessionorc"',
                         'x = "cadence.md §2.1 of the cadence"', "shiftlead_home = 1", "x.cadence_dir = 1",
                         "def ao_send(): pass", "def f(shift_lead): pass", "f(cadence=1)", "import shiftlead",
                         "CADENCE_FIELDS_OF_SHIFTLEAD = 1", "# SYNCED FILE: vendored by ShiftLead"):
                with self.subTest(file=file, code=code):
                    self.assertTrue(any("names a consumer" in p for p in named(file, code, listed)))

    def test_a_second_use_of_a_listed_string_is_refused(self):
        for file, listed in NAMED.items():
            source = self.source(file)
            for text, count in listed.items():
                if count is not ANY and not text.startswith(("canonical", "(vendored", "^")):
                    with self.subTest(file=file, text=text):
                        self.assertTrue(any(repr(text) in p for p in named(file, f"{source}x = {text!r}\n", listed)))

    def test_a_comment_a_docstring_and_a_citation_are_left_out(self):
        source = ('# ShiftLead\n"""ShiftLead"""\ndef f():\n    """agent-cadence"""\n'
                  'x = "see cadence.md §2.12"  # ao\n')
        self.assertEqual(named("x.py", source, {}), [])

    def test_a_listed_use_that_is_gone_is_refused(self):
        for file, listed in NAMED.items():
            for text in listed:
                with self.subTest(file=file, text=text):
                    self.assertTrue(any(repr(text) in p for p in named(file, "", listed)))


class Held(unittest.TestCase):
    """.shiftlead.yml's `held:` keeps the second reading on what holds a boundary (TD-536)."""

    def setUp(self):
        text = (ROOT / ".shiftlead.yml").read_text(encoding="utf-8")
        line = re.search(r"^held: (\[.*\])$", text, re.MULTILINE)
        assert line is not None, "held: is not one inline list in .shiftlead.yml"
        self.held = json.loads(line.group(1))

    def test_every_test_a_boundary_names_is_held(self):
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        section = agents.split("\n### Boundaries\n", 1)[1].split("\n## ", 1)[0]
        named_tests = set(re.findall(r"tests/\w+\.(?:py|sh)", section))
        self.assertIn("tests/test_boundary.py", named_tests)
        self.assertEqual(named_tests - set(self.held), set())

    def test_the_held_paths_are_these_and_no_others(self):
        self.assertEqual(
            sorted(self.held),
            [
                "AGENTS.md",
                "README.md",
                "SPEC.md",
                "docs/spec/**",
                "fixtures/**",
                "ledgerboard/**",
                "release.sh",
                "tests/oldest_python.sh",
                "tests/test_boundary.py",
                "tests/test_ledgerboard.py",
                "tests/test_person_text.py",
                "tests/test_writer_files.py",
            ],
        )

if __name__ == "__main__":
    unittest.main()
