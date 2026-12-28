"""The writers read and write only the files they are given (AGENTS.md *Boundaries*). Every writer command of the
fixtures runs with an audit hook over the files it opens, lists, renames, makes and removes, and each path must be one
its command names, or one that follows from such a path (``allowed()``).

A path is seen where Python raises an audit event for it, so a ``stat`` (``os.path.exists``, ``isdir``) is not: it
reads no file's content. Only the paths the cases take are held, unlike ``tests/test_boundary.py``'s reading of the
source."""

import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from functools import partial
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

spec = importlib.util.spec_from_file_location("_writer_files_run", ROOT / "fixtures" / "run.py")
assert spec is not None and spec.loader is not None, "fixtures/run.py does not load"
RUN = importlib.util.module_from_spec(spec)
spec.loader.exec_module(RUN)

import ledgerboard  # noqa: E402
from ledgerboard import board, ledger  # noqa: E402

# Each audit event that names a file, with the positions of the paths in its arguments.
EVENTS = {"open": (0,), "os.listdir": (0,), "os.scandir": (0,), "os.mkdir": (0,), "os.rmdir": (0,), "os.remove": (0,),
          "os.rename": (0, 1), "os.chmod": (0,), "os.chown": (0,), "os.utime": (0,), "os.truncate": (0,),
          "os.link": (0, 1), "os.symlink": (0, 1)}
# Python's own files, which an import inside a command opens to read.
PYTHON = tuple({os.path.abspath(p) + os.sep for p in (sys.prefix, sys.base_prefix, ledgerboard.__path__[0])})

_seen: list[tuple[str, str]] | None = None  # (event, path), while a command is watched
_hooked = False


def _hook(event: str, args: tuple) -> None:
    if _seen is None or event not in EVENTS:
        return
    for n in EVENTS[event]:
        path = args[n]
        if isinstance(path, int):  # an open file's descriptor: its path was seen when it was opened
            continue
        path = os.path.abspath(os.fsdecode("." if path is None else path))
        reads = event != "open" or not set(args[1] or "") & set("wax+") and not args[2] & (os.O_WRONLY | os.O_RDWR)
        if reads and path.endswith((".py", ".pyc")) and path.startswith(PYTHON):
            continue
        _seen.append((event, path))


@contextlib.contextmanager
def watched():
    """The (event, path) of every file touched inside. An audit hook cannot be removed, so one is added once."""
    global _seen, _hooked
    if not _hooked:
        sys.addaudithook(_hook)
        _hooked = True
    _seen = got = []
    try:
        yield got
    finally:
        _seen = None


def beside(path: str, *suffixes: str) -> list[str]:
    """``<stem><suffix>`` for each, beside the file ``path``."""
    stem = path[:-3] if path.endswith(".md") else path
    return [stem + s for s in suffixes]


def allowed(writer: str, argv: list[str]) -> set[str]:
    """What ``argv`` names, and what follows from it by SPEC: each a file, or a directory with all it holds. Relative
    to the current directory."""
    words = [w for a in argv for w in ([a, a.split("=", 1)[1]] if "=" in a else [a]) if w not in ("", "-")]
    out = list(words)
    given = {a: argv[n + 1] for n, a in enumerate(argv[:-1]) if a.startswith("--")}
    given.update((k, v) for k, _, v in (a.partition("=") for a in argv if a.startswith("--") and "=" in a))
    if "--board" in given:  # the stub beside a v3 directory, a v2 file's archive, and ledger/ beside the board
        stub = os.path.normpath(given["--board"])
        out += beside(stub, "", "_archive.md")
        out.append(os.path.join(stub, "..", "ledger"))
    if "--rank" in given:  # a rank file's ledger is the directory it is in, or the v1 file beside it
        rank = given["--rank"]
        out.append(os.path.dirname(rank) or ".")
    v1 = given.get("--ledger")
    if writer == "ledger" and v1 is None:  # no --ledger: docs/ledger, else the v1 file (split: the file)
        out.append(ledger.LEDGER_DIR)
        v1 = ledger.LEDGER_FILE
        out.append(v1)
    for path in [v1, given.get("--base")]:  # a v1 file's archive and rank file
        if path and path.endswith(".md"):
            out += beside(path, "_archive.md", "_rank.yml")
    if writer == "ledger" and argv[:1] == ["split"] and "--to" not in given:  # ledger/ beside the v1 file
        out.append(os.path.join(os.path.dirname(v1 or "") or ".", "ledger"))
    return {os.path.abspath(p) for p in out}


def outside(writer: str, argv: list[str], seen: list[tuple[str, str]]) -> list[str]:
    """Each touch in ``seen`` that ``argv`` does not allow. Beside those, a write makes its temporary file
    (``.ledgerboard-…``) next to a file it may write, and makes or removes a directory on the way to one."""
    may = allowed(writer, argv)

    def within(path: str) -> bool:
        return any(path == a or path.startswith(a.rstrip(os.sep) + os.sep) for a in may)

    def on_the_way(path: str) -> bool:
        return within(path) or any(a.startswith(path + os.sep) for a in may)

    def ok(event: str, path: str) -> bool:
        if within(path):
            return True
        if os.path.basename(path).startswith(".ledgerboard-"):
            return on_the_way(os.path.dirname(path))
        return event in ("os.mkdir", "os.rmdir") and on_the_way(path)

    return sorted({f"{event}: {path}" for event, path in seen if not ok(event, path)})


# A command no writer case of the fixtures runs (``check-build``), as a case of ``fixtures/asking``'s shape.
CHECK_BUILD = {
    "name": "check_build", "writer": "ledger",
    "argv": ["check-build", "TD-1", "--gate", "event (shipped)", "--wrong", "broken", "--by", "shipyard", "--id",
             "TD-2", "--today", "2026-01-15", "--json"],
    "files": {"docs/ledger/README.md": "# Ledger\n\nLedgerboard: 4\nPeople: Pat\nFields: Kind = build\n",
              "docs/ledger/TD-001.md": "## TD-1: The export is slow\n\n**Priority:** Low\n**Added:** 2026-01-01\n"
                                       "**Status:** Open\n**Blocked by:** event (shipped)\n\n**Why:** It is.\n"},
}


def inline_cases():
    """Every writer command of the fixtures' two ``cases.json`` groups, and ``CHECK_BUILD``."""
    for group in ("asking", "move"):
        for case in json.loads((ROOT / "fixtures" / group / "cases.json").read_text("utf-8"))["cases"]:
            yield f"{group}/{case['name']}", case
    yield "check_build", CHECK_BUILD


def writer_cases():
    """Every writer command of the fixtures: (name, writer, a ``before/``'s files or directory, argv)."""
    for group, writer in (("board_writer", "board"), ("ledger_writer", "ledger")):
        for case in sorted(p for p in (ROOT / "fixtures" / group).glob("*") if p.is_dir()):
            yield f"{group}/{case.name}", writer, case, json.loads((case / "cmd.json").read_text("utf-8"))["argv"]


class WriterFiles(unittest.TestCase):
    def run_case(self, writer: str, argv: list[str], run) -> list[str]:
        """What ``run()``, which calls the writer's ``main()`` of ``argv``, touched outside what ``argv`` allows."""
        module = {"board": board, "ledger": ledger}[writer]
        main, problems = module.main, []

        def watching(given):
            with watched() as seen:
                try:
                    return main(given)
                finally:  # in the case's directory, where the command's relative paths are read
                    problems.extend(outside(writer, given, seen))

        with mock.patch.object(module, "main", watching), contextlib.redirect_stderr(io.StringIO()):
            run()
        return problems

    def test_each_writer_case_stays_in_what_its_command_names(self):
        ran = set()
        for name, writer, case, argv in writer_cases():
            with self.subTest(case=name):
                self.assertEqual(self.run_case(writer, argv, partial(RUN.writer_case, ledgerboard, case, writer)), [])
            ran.add((writer, argv[0]))
        for name, case in inline_cases():
            writer, argv = case["writer"], case["argv"]
            run = partial(RUN.asking_cases, ledgerboard, {"cases": [case]})
            with self.subTest(case=name):
                self.assertEqual(self.run_case(writer, argv, run), [])
            ran.add((writer, argv[0]))
        # every command a writer has is among them
        self.assertEqual(set(board.ACTIONS) - {a for w, a in ran if w == "board"}, set())
        self.assertEqual(set(ledger.WRITES) - {a for w, a in ran if w == "ledger"}, set())

    def test_a_touch_outside_is_refused(self):
        argv = ["done", "--board", "docs/user_attention", "--id", "x"]
        with tempfile.TemporaryDirectory() as tmp:
            other = os.path.join(tmp, "elsewhere")
            touches = {"read": lambda: open(other).close(), "write": lambda: open(other, "w").close(),
                       "list": lambda: os.listdir(tmp), "rename": lambda: os.replace(other, other + "2"),
                       "remove": lambda: os.unlink(other + "2"), "mkdir": lambda: os.mkdir(other)}
            for name, touch in touches.items():
                with self.subTest(name):
                    with watched() as seen, contextlib.suppress(OSError):
                        touch()
                    self.assertTrue(outside("board", argv, seen))

    def test_a_writer_that_writes_a_file_it_was_not_given_is_seen(self):
        case = ROOT / "fixtures" / "board_writer" / "add_v3"
        argv = json.loads((case / "cmd.json").read_text("utf-8"))["argv"]
        write = board.write

        def writes_more(changes):
            return write({**changes, "../elsewhere.txt": "x"})

        with mock.patch.object(board, "write", writes_more):
            got = self.run_case("board", argv, lambda: RUN.writer_case(ledgerboard, case, "board"))
        self.assertTrue(any(p.endswith("elsewhere.txt") for p in got), got)


if __name__ == "__main__":
    unittest.main()
