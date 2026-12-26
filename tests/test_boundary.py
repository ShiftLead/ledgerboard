"""The package's boundary (AGENTS.md *Boundaries*): the module reads no file and no clock, and none of the three
files runs a process or reaches the network. Held by reading each file's source, so a call on a path no test takes is
still seen: its imports, what it uses of each import, the builtins that need no import, and in the module the
methods that read through a path or an open file it is passed. A file in any folder of the package is held to the
same, and none imports the package by its name, so the same bytes load at top level and as a subpackage."""

import ast
import importlib
import sys
import tempfile
import types
import unittest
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
    "board.py": {**TEXT, **CLI, "secrets": ANY, "functools": {"wraps"}, "tempfile": {"mkstemp"}, "ledgerboard": ANY, "ledgerboard.ledger": ANY,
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


def files_of(package: Path) -> set[str]:
    """Every ``.py`` file of ``package``, in any folder of it, by its path within."""
    return {p.relative_to(package).as_posix() for p in package.rglob("*.py")}


def by_name(module: str) -> bool:
    """Whether ``module``, imported with no leading dot, is the package or a part of it."""
    return module.split(".")[0] == "ledgerboard"


def outside(file: str, source: str) -> list[str]:
    """What ``source``, as the package's ``file``, uses beyond ``ALLOWED`` and the builtins and methods it may call."""
    tree, allowed, found = ast.parse(source), ALLOWED[file], []
    refused = HIDDEN | READS if file == "__init__.py" else HIDDEN
    parent = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
    bound: dict[str, str] = {}  # each name an import gives a module anywhere in the file, to that module

    def use(node: ast.AST, module: str, name: str) -> str | None:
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
        source, spans = self.source(file), {}
        for n, code in enumerate(added):
            first = source.count("\n") + 1
            source += f"def added_{n}(path):\n" + "".join(f"    {line}\n" for line in code.split("; "))
            spans[code] = range(first, source.count("\n") + 1)
        at = {int(problem.split(":")[1]) for problem in outside(file, source)}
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


if __name__ == "__main__":
    unittest.main()
