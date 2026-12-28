"""release.sh --tag: it tags from any checkout whose HEAD is origin/main, and from nowhere else (TD-009).
Each refusal of release.sh, and the checks a release runs before it commits, in throwaway repos (TD-224).
And the fixture set's release, fixtures/MANIFEST (TD-040): fixtures/run.py's --stamp, --check-tracked and
--check-header over sets built in temporary directories, release.sh's stamp block run and pinned, and the tag.

Each ReleaseTag and ReleaseCommit test builds a throwaway origin from this tree's release.sh, ledgerboard/__init__.py
and fixtures/run.py, with a one-test suite of its own, clones it, and runs the clone's release.sh. git's identity comes from the environment, never config.
"""

import hashlib
import importlib.util
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
FILES = ("release.sh", "ledgerboard/__init__.py", "fixtures/run.py")
ENV = {
    **{k: v for k, v in os.environ.items() if not k.startswith("GIT_")},  # no stray GIT_DIR from a hook
    "GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
    "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid",
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
}
OTHER = "99.0"  # a release no header names
PROBE = "import unittest\n\n\nclass Probe(unittest.TestCase):\n    def test_probe(self):\n        self.assertTrue({ok})\n"


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, env=ENV, check=True, capture_output=True, text=True, encoding="utf-8").stdout.strip()


class Throwaway(unittest.TestCase):
    """The throwaway origin and its clone, `self.anchor`; holds no test of its own."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.version = (ROOT / "ledgerboard" / "__init__.py").read_text(encoding="utf-8").split()[2][1:]  # "# ledgerboard v2.2 …"
        seed = self.tmp / "seed"
        for f in FILES:
            (seed / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / f, seed / f)
        (seed / "tests").mkdir()
        (seed / "tests" / "test_probe.py").write_text(PROBE.format(ok=True), encoding="utf-8")
        self.prepare(seed)
        (seed / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
        # A PR that changes the module leaves its header stale until the release stamps it (release.sh),
        # so the seed is stamped here as the release would be: the tag checks a released module.
        first, rest = (seed / "ledgerboard" / "__init__.py").read_bytes().split(b"\n", 1)
        (seed / "ledgerboard" / "__init__.py").write_bytes(
            f"# ledgerboard v{self.version} sha256:{hashlib.sha256(rest).hexdigest()}\n".encode() + rest)
        # The set is stamped too, as the release would: --check-header checks its MANIFEST (TD-040).
        subprocess.run([sys.executable, "fixtures/run.py", "--stamp", self.version], cwd=seed, env=ENV, check=True,
                       capture_output=True)
        git(seed, "init", "-q", "-b", "main")
        git(seed, "add", ".")
        git(seed, "commit", "-qm", "seed")
        git(self.tmp, "clone", "-q", "--bare", str(seed), "origin.git")
        git(self.tmp, "clone", "-q", "origin.git", "anchor")
        self.anchor = self.tmp / "anchor"

    def prepare(self, seed: Path):
        """What a class adds to the seed before it is stamped."""

    def release(self, cwd, *args):
        return subprocess.run(["bash", "release.sh", *args], cwd=cwd, env=ENV, check=False,
                              capture_output=True, text=True, encoding="utf-8")

    def tag(self, cwd):
        return self.release(cwd, "--tag", self.version)

    def land(self, rel: str, text: str):
        """Commit `rel` as `text` and push it, from a second clone: the anchor's origin/main is then stale."""
        other = self.tmp / "other"
        if not other.exists():
            git(self.tmp, "clone", "-q", "origin.git", "other")
        (other / rel).parent.mkdir(parents=True, exist_ok=True)
        (other / rel).write_text(text, encoding="utf-8")
        git(other, "add", rel)
        git(other, "commit", "-qm", f"land {rel}")
        git(other, "push", "-q", "origin", "main")
        return git(other, "rev-parse", "HEAD")

    def assertRefused(self, r, why: str):
        """Refused by release.sh's own check (exit 2 and its words), not by a later command that failed."""
        self.assertEqual((r.returncode, r.stdout, r.stderr), (2, "", why + "\n"))


@unittest.skipUnless(shutil.which("git") and shutil.which("bash"), "needs git and bash")
class ReleaseTag(Throwaway):

    def test_a_worktree_at_a_detached_origin_main_tags(self):
        wt = self.tmp / "wt"
        git(self.anchor, "worktree", "add", "-q", "--detach", str(wt), "origin/main")
        r = self.tag(wt)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(git(wt, "rev-parse", f"v{self.version}^{{commit}}"), git(wt, "rev-parse", "origin/main"))

    def test_main_in_the_anchor_still_tags(self):
        r = self.tag(self.anchor)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_a_head_that_is_not_origin_main_is_refused(self):
        git(self.anchor, "commit", "-q", "--allow-empty", "-m", "ahead")
        r = self.tag(self.anchor)
        self.assertEqual(r.returncode, 2)
        self.assertIn("HEAD is not origin/main", r.stderr)
        self.assertEqual(git(self.anchor, "tag"), "")

    def test_a_fixture_edited_after_its_release_is_refused(self):
        with open(self.anchor / "fixtures" / "run.py", "a", encoding="utf-8") as f:
            f.write("# edited\n")
        git(self.anchor, "commit", "-qam", "edit a fixture")
        git(self.anchor, "push", "-q", "origin", "main")
        r = self.tag(self.anchor)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("fixtures: run.py: its sha256 does not match MANIFEST — edited after its release", r.stdout + r.stderr)
        self.assertEqual(git(self.anchor, "tag"), "")

    def test_a_dirty_tree_is_refused(self):
        stray = self.anchor / "stray.txt"
        stray.write_text("x\n", encoding="utf-8")
        self.assertRefused(self.tag(self.anchor), "the tree is not clean")
        stray.unlink()
        with open(self.anchor / "release.sh", "a", encoding="utf-8") as f:
            f.write("# edited\n")
        self.assertRefused(self.tag(self.anchor), "the tree is not clean")
        self.assertEqual(git(self.anchor, "tag"), "")

    def test_a_tag_that_exists_is_refused(self):
        self.assertEqual(self.tag(self.anchor).returncode, 0)
        self.assertRefused(self.tag(self.anchor), f"v{self.version} exists")

    def test_a_header_naming_another_release_is_refused(self):
        r = self.release(self.anchor, "--tag", OTHER)
        self.assertRefused(r, f"ledgerboard/__init__.py: the header does not name v{OTHER}")
        self.assertEqual(git(self.anchor, "tag"), "")

    def test_a_stale_origin_main_is_fetched(self):
        self.land("note.md", "merged since the anchor last fetched\n")
        self.assertEqual(git(self.anchor, "rev-parse", "HEAD"), git(self.anchor, "rev-parse", "origin/main"))
        self.assertRefused(self.tag(self.anchor), "HEAD is not origin/main — pull, or: git checkout --detach origin/main")
        self.assertEqual(git(self.anchor, "tag"), "")

    def test_a_bad_version_is_refused(self):
        for args in ((), ("--tag",), ("--tag", "v" + self.version), ("--tag", "3"), ("3.6.1",)):
            with self.subTest(args=args):
                self.assertRefused(self.release(self.anchor, *args), "usage: release.sh [--tag] <major.minor>")


@unittest.skipUnless(shutil.which("git") and shutil.which("bash"), "needs git and bash")
class ReleaseCommit(Throwaway):
    """release.sh <x.y>, run whole: what it refuses, and that a failing check stops it before its commit.

    The seed's fixtures/run.py is this tree's with its cases cut to one, fixtures/probe.json, so a run is quick."""

    def prepare(self, seed):
        run = seed / "fixtures" / "run.py"
        text = run.read_text(encoding="utf-8")
        main = '\nif __name__ == "__main__":\n'
        self.assertEqual(text.count(main), 1)
        run.write_text(text.replace(main, '\ndef cases(L, root):\n    yield root / "probe.json", "good"\n\n' + main), encoding="utf-8")
        (seed / "fixtures" / "probe.json").write_text('"good"\n', encoding="utf-8")

    def assertNothingCommitted(self, main: str):
        self.assertEqual(git(self.anchor, "log", "--all", "--format=%s", "--grep=^Release v"), "")
        self.assertEqual(git(self.anchor, "rev-parse", "HEAD"), main)

    def test_it_commits_from_a_fresh_origin_main(self):
        main = self.land("note.md", "merged since the anchor last fetched\n")
        r = self.release(self.anchor, OTHER)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(git(self.anchor, "log", "-1", "--format=%s %D"), f"Release v{OTHER} HEAD -> release-v{OTHER}")
        self.assertEqual(git(self.anchor, "rev-parse", "HEAD^"), main)
        self.assertEqual(git(self.anchor, "status", "--porcelain"), "")
        self.assertIn(f"# ledgerboard v{OTHER} sha256:", git(self.anchor, "show", "HEAD:ledgerboard/__init__.py"))

    def test_a_dirty_tree_or_a_released_version_is_refused(self):
        main = git(self.anchor, "rev-parse", "HEAD")
        git(self.anchor, "tag", f"v{OTHER}")
        self.assertRefused(self.release(self.anchor, OTHER), f"v{OTHER} exists")
        (self.anchor / "stray.txt").write_text("x\n", encoding="utf-8")
        self.assertRefused(self.release(self.anchor, OTHER), "the tree is not clean")
        self.assertNothingCommitted(main)
        self.assertEqual(git(self.anchor, "branch", "--format=%(refname:short)"), "main")

    def test_a_failing_fixture_stops_it(self):
        main = self.land("fixtures/probe.json", '"bad"\n')
        r = self.release(self.anchor, OTHER)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("FAIL probe.json: ", r.stdout)
        self.assertNothingCommitted(main)

    def test_a_failing_suite_stops_it(self):
        main = self.land("tests/test_probe.py", PROBE.format(ok=False))
        r = self.release(self.anchor, OTHER)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("FAIL: test_probe", r.stderr)
        self.assertNothingCommitted(main)


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _load(run: Path):
    spec = importlib.util.spec_from_file_location(f"_run_{abs(hash(str(run)))}", run)
    assert spec and spec.loader, run
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run(run: Path, *args, stdin: bytes | None = None):
    return subprocess.run([sys.executable, str(run), *args], input=stdin, capture_output=True, check=False)


# A locale that is not UTF-8, with Python's own switch to UTF-8 off (PEP 538, PEP 540).
ASCII_ENV = {**ENV, "LC_ALL": "C", "PYTHONUTF8": "0", "PYTHONCOERCECLOCALE": "0"}
ASCII_ENV.pop("PYTHONIOENCODING", None)
E_ACUTE = "\u00e9.md".encode()  # é.md's UTF-8 bytes: a name made and passed by its bytes, whatever the locale


def _latin1_env(tmp: Path) -> dict | str:
    """ASCII_ENV under an ISO-8859-1 locale compiled into ``tmp`` (``LOCPATH``) (TD-266), or, where it cannot be
    made or Python does not take it as its file system encoding, what is missing: the test fails on it (TD-352)."""
    loc = tmp / "locales"
    loc.mkdir(exist_ok=True)
    no = "no ISO-8859-1 locale for this case: "
    try:
        made = subprocess.run(["localedef", "-i", "en_US", "-f", "ISO-8859-1", str(loc / "en_US.ISO-8859-1")],
                              capture_output=True, check=False, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"{no}localedef could not be run ({e})"
    said = made.stderr.decode(errors="replace").strip()
    if made.returncode not in (0, 1):  # 1: made, with warnings
        return f"{no}localedef -i en_US -f ISO-8859-1 exited {made.returncode}: {said}"
    env = {**ASCII_ENV, "LOCPATH": str(loc), "LC_ALL": "en_US.ISO-8859-1"}
    r = subprocess.run([sys.executable, "-c", "import sys; print(sys.getfilesystemencoding())"], env=env,
                       capture_output=True, check=False)
    got = r.stdout.decode(errors="replace").strip()
    if got not in ("iso8859-1", "latin-1"):
        return f"{no}Python's file system encoding under it is {got!r} (localedef exited {made.returncode}: {said})"
    return env


def _symlinks_work(d: Path) -> bool:
    try:
        os.symlink("x", d / ".probe")
    except (OSError, NotImplementedError):
        return False
    os.unlink(d / ".probe")
    return True


class Manifest(unittest.TestCase):
    """fixtures/MANIFEST (TD-040, docs/plans/TD-040-fixture-release.md *The cases* 1–6b)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.root = self.tmp / "fixtures"
        self.root.mkdir()
        self.run_py = self.root / "run.py"
        shutil.copy2(ROOT / "fixtures" / "run.py", self.run_py)
        self.m = _load(self.run_py)
        (self.root / "a.md").write_bytes(b"a\n")

    def write(self, rel: str, data: bytes = b"x\n"):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)

    def stamp(self, release: str = "2.4"):
        r = _run(self.run_py, "--stamp", release)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def package(self, release: str = "2.4") -> Path:
        pkg = self.tmp / "ledgerboard"
        pkg.mkdir(exist_ok=True)
        body = b'"""doc"""\n'
        (pkg / "__init__.py").write_bytes(f"# ledgerboard v{release} sha256:{_sha(body)}\n".encode() + body)
        return pkg

    def problems(self):
        return self.m.manifest_problems(self.root)

    def manifest(self, text: bytes):
        (self.root / "MANIFEST").write_bytes(text)

    def lines(self, *paths: str) -> bytes:
        return b"".join(f"{_sha((self.root / p).read_bytes())}  {p}\n".encode() for p in paths)

    # 1
    def test_stamp_then_check(self):
        r = self.stamp()
        self.assertEqual(r.stdout.decode(), "stamped fixtures v2.4 (2 files)\n")
        self.assertEqual(self.problems(), [])
        r = _run(self.run_py, "--check-header", "--module", str(self.package()))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn(b"fixtures: ok (v2.4, 2 files)\n", r.stdout)
        self.assertEqual(self.m.manifest_release(self.root), "2.4")

    # 2
    def test_the_text_byte_for_byte(self):
        root = self.tmp / "set"
        for rel, data in (("a/b.json", b"j\n"), ("a-b.md", b"m\n"), ("B.md", b"B\n"), ("crlf.md", b"x\r\n")):
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_bytes(data)
        want = ("# ledgerboard v2.4 fixtures\n"
                f"{_sha(b'B' + bytes([10]))}  B.md\n{_sha(b'm' + bytes([10]))}  a-b.md\n"
                f"{_sha(b'j' + bytes([10]))}  a/b.json\n{_sha(b'x' + bytes([13, 10]))}  crlf.md\n")
        self.assertEqual(self.m.manifest_text(root, "2.4"), want)

    # 3
    def test_pycache(self):
        self.write("__pycache__/run.cpython.pyc")
        self.write("d/__pycache__")  # a file so named is a member
        self.stamp()
        self.assertEqual([p for _, p in self.m.manifest_entries(self.root)], ["a.md", "d/__pycache__", "run.py"])
        self.write("__pycache__/other.pyc")
        self.assertEqual(self.problems(), [])
        if _symlinks_work(self.root):  # a link so named is a link: refused, never pruned
            (self.root / "e").mkdir()
            os.symlink("../a.md", self.root / "e" / "__pycache__")
            self.assertEqual(self.problems(), ["'e/__pycache__': not a regular file"])

    # 4
    def test_no_manifest(self):
        self.assertEqual(self.problems(), [self.m.NO_MANIFEST])
        self.assertEqual(self.m.manifest_release(self.root), None)
        self.assertEqual(self.m.manifest_entries(self.root), [])

    def test_a_bad_first_line(self):
        self.manifest(b"# ledgerboard v2 fixtures\n" + self.lines("a.md", "run.py"))
        self.assertEqual(self.problems(), ["MANIFEST's first line is not a release line: '# ledgerboard v2 fixtures'"])

    def test_a_non_ascii_digit_release_is_refused(self):
        self.manifest("# ledgerboard v2.\u0664 fixtures\n".encode() + self.lines("a.md", "run.py"))
        self.assertEqual(len(self.problems()), 1)
        self.assertIn("first line is not a release line", self.problems()[0])

    def test_a_malformed_line(self):
        self.manifest(b"# ledgerboard v2.4 fixtures\n" + self.lines("a.md") + b"zz  run.py\n")
        self.assertEqual(self.problems(), ["MANIFEST line 3 is not '<sha256>  <path>': 'zz  run.py'",
                                           "run.py: not in MANIFEST — added after its release"])

    def test_an_out_of_order_line(self):
        self.manifest(b"# ledgerboard v2.4 fixtures\n" + self.lines("run.py", "a.md"))
        self.assertEqual(self.problems(), ["MANIFEST line 3 is out of order"])

    def test_a_path_listed_twice(self):
        self.write("b.md")
        self.manifest(b"# ledgerboard v2.4 fixtures\n" + self.lines("a.md", "b.md", "a.md", "run.py"))
        self.assertEqual(self.problems(), ["MANIFEST lists a.md twice"])
        self.manifest(b"# ledgerboard v2.4 fixtures\n" + self.lines("a.md", "run.py", "run.py", "b.md"))
        self.assertEqual(self.problems(), ["MANIFEST lists run.py twice", "MANIFEST line 5 is out of order"])

    def test_not_lf_text(self):
        good = b"# ledgerboard v2.4 fixtures\n" + self.lines("a.md", "run.py")
        for bad in (good.replace(b"\n", b"\r\n"), good[:-1], b"", good + b"\n", b"\xff" + good):
            with self.subTest(bad=bad[:30]):
                self.manifest(bad)
                self.assertEqual(self.problems(), [self.m.NOT_LF_TEXT])

    def test_manifest_a_directory(self):
        (self.root / "MANIFEST").mkdir()
        (self.root / "MANIFEST" / "inside.md").write_bytes(b"x\n")
        self.assertEqual(self.problems(), [self.m.NOT_A_FILE])
        self.assertEqual(self.m._walk(self.root), ({"a.md": self.root / "a.md", "run.py": self.run_py}, {}))
        r = _run(self.run_py, "--stamp", "2.4")
        self.assertEqual((r.returncode, r.stderr.decode()), (1, "fixtures: MANIFEST is not a file\n"))

    def test_a_malformed_line_beside_an_edited_file(self):
        self.stamp()
        text = (self.root / "MANIFEST").read_bytes()
        self.manifest(text + b"nonsense\n")
        self.write("a.md", b"changed\n")
        self.assertEqual(self.problems(), ["MANIFEST line 4 is not '<sha256>  <path>': 'nonsense'",
                                           "a.md: its sha256 does not match MANIFEST — edited after its release"])

    def test_missing_added_and_edited(self):
        self.write("b.md")
        self.stamp()
        (self.root / "b.md").unlink()
        self.write("c.md")
        self.write("a.md", b"changed\n")
        self.assertEqual(self.problems(), ["a.md: its sha256 does not match MANIFEST — edited after its release",
                                           "b.md: in MANIFEST but missing", "c.md: not in MANIFEST — added after its release"])

    def test_links(self):
        if not _symlinks_work(self.root):
            self.skipTest("no symbolic links here")
        self.write("d/x.md")
        self.stamp()
        os.symlink("a.md", self.root / "link.md")
        os.symlink("d", self.root / "linkdir")
        self.assertEqual(self.problems(), ["'link.md': not a regular file", "'linkdir': not a regular file"])
        before = (self.root / "MANIFEST").read_bytes()
        r = _run(self.run_py, "--stamp", "2.5")
        self.assertEqual(r.returncode, 1)
        self.assertIn(b"fixtures: 'link.md': not a regular file", r.stderr)
        self.assertEqual((self.root / "MANIFEST").read_bytes(), before)

    def write_bytes_name(self, name: bytes, data: bytes = b"x\n"):
        with open(os.path.join(os.fsencode(self.root), name), "wb") as f:
            f.write(data)

    def test_a_non_ascii_name(self):
        self.write_bytes_name(E_ACUTE)
        self.stamp()
        self.assertIn("\u00e9.md", [p for _, p in self.m.manifest_entries(self.root)])
        self.write_bytes_name(E_ACUTE, b"changed\n")
        self.assertEqual(self.problems(), ["\u00e9.md: its sha256 does not match MANIFEST — edited after its release"])

    def test_an_unreadable_directory_is_not_left_out(self):
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            self.skipTest("root reads every directory")
        self.write("d/x.md")
        os.chmod(self.root / "d", 0)
        self.addCleanup(os.chmod, self.root / "d", 0o755)
        r = _run(self.run_py, "--stamp", "2.4")
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse((self.root / "MANIFEST").exists())

    def test_a_fifo(self):
        if not hasattr(os, "mkfifo"):
            self.skipTest("no os.mkfifo")
        self.stamp()
        os.mkfifo(self.root / "pipe")
        self.assertEqual(self.problems(), ["'pipe': not a regular file"])

    def test_odd_names(self):
        self.stamp()
        escaped = "a path holding a newline, a carriage return or a backslash"
        for name, want in ((b"bad\xff.md", "a name that is not UTF-8"), (b"a\nb.md", escaped),
                           (b"a\\b.md", escaped), (b"c\xff\\d.md", "a name that is not UTF-8")):
            with self.subTest(name=name):
                try:
                    with open(os.path.join(os.fsencode(self.root), name), "wb") as f:
                        f.write(b"x\n")
                except OSError:
                    self.skipTest("the file system refuses the name")
                got = self.problems()
                os.unlink(os.path.join(os.fsencode(self.root), name))
                self.assertEqual(got, [f"{name.decode('utf-8', 'surrogateescape')!r}: {want}"])

    def test_the_release_mismatch(self):
        self.stamp("2.4")
        r = _run(self.run_py, "--check-header", "--module", str(self.package("2.3")))
        self.assertEqual(r.returncode, 1)
        self.assertIn(b"fixtures: MANIFEST names v2.4, the package v2.3\n", r.stdout)

    # 5
    def test_no_mismatch_beside_another_problem(self):
        self.stamp("2.4")
        self.write("a.md", b"changed\n")
        r = _run(self.run_py, "--check-header", "--module", str(self.package("2.3")))
        self.assertEqual(r.returncode, 1)
        self.assertNotIn(b"MANIFEST names", r.stdout)
        self.write("a.md", b"a\n")
        pkg = self.package("2.3")
        with open(pkg / "__init__.py", "ab") as f:
            f.write(b"# edited\n")
        r = _run(self.run_py, "--check-header", "--module", str(pkg))
        self.assertEqual(r.returncode, 1)
        self.assertNotIn(b"MANIFEST names", r.stdout)
        self.assertIn(b"fixtures: ok (v2.4, 2 files)", r.stdout)

    # 6
    def test_the_command_line(self):
        for args, err in ((("--stamp", "2"), b"usage: --stamp <major.minor>\n"),
                          (("--stamp", "v2.4"), b"usage: --stamp <major.minor>\n"),
                          (("--stamp", "2.4", "--module", "x"), b"--module is not used with --stamp\n"),
                          (("--stamp", "2", "--module", "x"), b"--module is not used with --stamp\n"),
                          (("--check-tracked", "--module", "x"), b"--module is not used with --check-tracked\n")):
            with self.subTest(args=args):
                r = _run(self.run_py, *args)
                self.assertEqual((r.returncode, r.stderr), (2, err))
        for args in (("--check-header", "--write"), ("--stamp", "2.4", "--check-header"), ("--stamp", "2.4", "--write"),
                     ("--check-tracked", "--write")):
            with self.subTest(args=args):
                self.assertEqual(_run(self.run_py, *args).returncode, 2)
        self.assertFalse(os.path.lexists(self.root / "MANIFEST"))

    def test_a_stamp_leaves_no_temporary_file(self):
        self.stamp()
        mode = stat.S_IMODE(os.stat(self.root / "MANIFEST").st_mode)
        umask = os.umask(0)
        os.umask(umask)
        self.assertEqual(oct(mode), oct(0o666 & ~umask))  # the umask's mode, not mkstemp's 0600
        names = sorted(p.name for p in self.root.iterdir() if p.name != "__pycache__")  # the import's, not the stamp's
        self.assertEqual(names, ["MANIFEST", "a.md", "run.py"])

    # 6a
    def tracked(self, *paths: bytes):
        return _run(self.run_py, "--check-tracked", stdin=b"".join(p + b"\0" for p in paths))

    def test_check_tracked(self):
        self.write_bytes_name(E_ACUTE)
        self.stamp()
        files = (b"MANIFEST", b"a.md", b"run.py", E_ACUTE, b"__pycache__/x.pyc")
        r = self.tracked(*files)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, b"", b""))
        r = self.tracked(*files[:2], *files[3:])
        self.assertEqual((r.returncode, r.stderr), (1, b"fixtures/ differs from what git tracks: run.py\n"))
        r = self.tracked(*files, b"extra.md")
        self.assertEqual((r.returncode, r.stderr), (1, b"fixtures/ differs from what git tracks: extra.md\n"))
        r = self.tracked(*files, b"bad\xff.md", b"a\nb.md")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stderr.decode().splitlines(), ["fixtures/ differs from what git tracks: 'a\\nb.md'",
                                                          "fixtures/ differs from what git tracks: 'bad\\udcff.md'"])

    def test_check_tracked_with_no_manifest(self):
        r = self.tracked(b"a.md", b"run.py")
        self.assertEqual((r.returncode, r.stderr.decode()), (1, f"fixtures: {self.m.NO_MANIFEST}\n"))

    def test_the_messages_are_utf8_in_any_locale(self):  # TD-204
        def check(*args, stdin=None):
            return subprocess.run([sys.executable, str(self.run_py), *args], input=stdin, env=ASCII_ENV,
                                  capture_output=True, check=False)
        want = f"fixtures: {self.m.NO_MANIFEST}\n".encode()
        self.assertIn("\u2014".encode(), want)
        r = check("--check-tracked", stdin=b"")
        self.assertEqual((r.returncode, r.stderr), (1, want))
        r = check("--check-header", "--module", str(self.package()))
        self.assertEqual((r.returncode, r.stdout, r.stderr), (1, b"header: ok (v2.4)\n" + want, b""))

    def test_a_surrogate_is_written_as_its_escape(self):  # TD-204
        empty = os.path.join(os.fsencode(self.tmp), b"empty\xff")
        try:
            os.mkdir(empty)
        except OSError:
            self.skipTest("the file system refuses the name")
        utf8 = {**ASCII_ENV, "PYTHONUTF8": "1"}
        for env in (ASCII_ENV, utf8):
            with self.subTest(utf8=env is utf8):
                def run(*args, env=env):
                    return subprocess.run([sys.executable, str(self.run_py), *args], env=env, capture_output=True, check=False)
                r = run("--check-header", "--module", empty)
                self.assertEqual((r.returncode, r.stderr), (1, b""))
                self.assertEqual(r.stdout.split(b"\n")[0],
                                 f"header: {self.tmp}/empty\\udcff holds no *.py file".encode())
                r = run(b"extra\xff")
                self.assertEqual((r.returncode, r.stdout), (2, b""))
                self.assertIn(b"unrecognized arguments: extra\\udcff\n", r.stderr)

    def test_a_non_ascii_name_in_any_locale(self):  # TD-266
        self.write_bytes_name(E_ACUTE)
        pkg = str(self.package())
        envs = {"utf-8": {**ASCII_ENV, "PYTHONUTF8": "1"}, "C": ASCII_ENV, "iso-8859-1": _latin1_env(self.tmp)}
        want = None
        for name, env in envs.items():
            with self.subTest(locale=name):
                if isinstance(env, str):
                    self.fail(env)
                def run(*args, stdin=None, env=env):
                    return subprocess.run([sys.executable, str(self.run_py), *args], input=stdin, env=env,
                                          capture_output=True, check=False)
                if os.path.lexists(self.root / "MANIFEST"):
                    os.unlink(self.root / "MANIFEST")
                stamped = run("--stamp", "2.4")
                self.assertEqual((stamped.returncode, stamped.stderr), (0, b""))
                manifest = (self.root / "MANIFEST").read_bytes()
                self.assertIn(b"  " + E_ACUTE + b"\n", manifest)
                header = run("--check-header", "--module", pkg)
                tracked = run("--check-tracked", stdin=b"\0".join((b"MANIFEST", b"a.md", b"run.py", E_ACUTE)))
                self.assertEqual((header.returncode, header.stderr), (0, b""))
                self.assertEqual((tracked.returncode, tracked.stdout, tracked.stderr), (0, b"", b""))
                got = (stamped.stdout, manifest, header.stdout)
                self.assertEqual(got, want or got)
                want = got
        assert want is not None, "no locale ran"
        self.assertIn(b"fixtures: ok (v2.4, 3 files)\n", want[2])

    @unittest.skipUnless(os.name == "posix", "the stand-in localedef is a shell script")
    def test_no_latin1_locale_fails_naming_what_is_missing(self):  # TD-352
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        for stand_in, named in ((None, "localedef could not be run"),
                                ("echo no charmap >&2; exit 4", "exited 4: no charmap"),
                                ("exit 0", "file system encoding under it is")):
            with self.subTest(localedef=stand_in):
                if stand_in is not None:
                    (bin_dir / "localedef").write_text(f"#!/bin/sh\n{stand_in}\n", encoding="utf-8")
                    (bin_dir / "localedef").chmod(0o755)
                case = type(self)("test_a_non_ascii_name_in_any_locale")
                result = unittest.TestResult()
                with mock.patch.dict(os.environ, {"PATH": str(bin_dir)}):
                    case.run(result)
                self.assertEqual((result.errors, result.skipped, len(result.failures)), ([], [], 1))
                self.assertIn(named, result.failures[0][1])

    # 6b
    def test_paths_with_spaces(self):
        self.write("a b.md")
        self.write("a  b.md")
        self.stamp()
        self.assertEqual(self.problems(), [])
        self.assertIn("a  b.md", [p for _, p in self.m.manifest_entries(self.root)])
        self.manifest(b"# ledgerboard v2.4 fixtures\n" + f"{_sha(b'')}  \n".encode())
        self.assertIn("MANIFEST line 2 is not '<sha256>  <path>'", self.problems()[0])


class TheRealSet(unittest.TestCase):
    """Case 6c: the repo's own set stamps, and is what git tracks, in every precheck (writing nothing into it)."""

    def test_the_real_set(self):
        here = ROOT / "fixtures"
        m = _load(here / "run.py")
        m.manifest_text(here, "0.0")  # no file of the set is refused
        if not shutil.which("git"):
            self.skipTest("no git")
        inside = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=here, env=ENV, capture_output=True, check=False)
        listed = subprocess.run(["git", "ls-files", "-z"], cwd=here, env=ENV, capture_output=True, check=False)
        if inside.returncode != 0 or listed.returncode != 0:
            self.skipTest("not in a git work tree")
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        copy = tmp / "fixtures"
        shutil.copytree(here, copy, symlinks=True, ignore=shutil.ignore_patterns("__pycache__", "MANIFEST"))
        r = _run(copy / "run.py", "--stamp", "0.0")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = _run(copy / "run.py", "--check-tracked", stdin=listed.stdout)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, b"", b""), r.stderr.decode()[:2000])


BLOCK_START = 'python3 fixtures/run.py --stamp "$v"'


def _block() -> list[str]:
    """Rule 2's nine-line block, as release.sh holds it (stripped, comment lines left out)."""
    lines = [ln.strip() for ln in (ROOT / "release.sh").read_text(encoding="utf-8").splitlines()
             if not ln.lstrip().startswith("#")]
    i = lines.index(BLOCK_START)
    return lines[i:lines.index("fi", lines.index("fi", i) + 1) + 1]


class StampStep(unittest.TestCase):
    """Cases 7a and 8: release.sh's stamp block, run in a throwaway repo, and pinned by text."""

    WANT = [BLOCK_START,
            "if ! (cd fixtures && git ls-files -z) | python3 fixtures/run.py --check-tracked; then",
            "if git ls-files --error-unmatch fixtures/MANIFEST >/dev/null 2>&1; then",
            "git checkout -q -- fixtures/MANIFEST", "else", "rm -f fixtures/MANIFEST", "fi", "exit 2", "fi"]

    def test_the_block_is_pinned(self):  # 8
        lines = [ln.strip() for ln in (ROOT / "release.sh").read_text(encoding="utf-8").splitlines()
                 if not ln.lstrip().startswith("#")]
        i = lines.index(BLOCK_START)
        self.assertEqual(lines[i:i + 9], self.WANT)
        stamp = next(n for n, ln in enumerate(lines) if "sha256:" in ln and "write_bytes" in ln)
        self.assertLess(stamp, i)
        check = lines.index("python3 fixtures/run.py --check-header", i)
        self.assertEqual(check, i + 9)
        commit = ['git add fixtures/MANIFEST', 'git commit -qm "Release v$v" -- ledgerboard fixtures/MANIFEST']
        j = lines.index(commit[0], check)
        self.assertEqual(lines[j:j + 2], commit)
        cut = lines.index('git checkout -q -b "release-v$v" origin/main')
        self.assertEqual([ln for ln in lines[cut:] if ln.startswith("git commit")], [commit[1]])

    @unittest.skipUnless(shutil.which("git") and shutil.which("bash"), "needs git and bash")
    def test_the_block_runs(self):  # 7a
        block = "\n".join(_block())

        def repo(tracked_exit: int, committed: bool) -> Path:
            d = Path(tempfile.mkdtemp())
            self.addCleanup(shutil.rmtree, d)
            (d / "fixtures").mkdir()
            (d / "fixtures" / "run.py").write_text(
                "import sys\n"
                "if sys.argv[1] == '--stamp':\n    open('fixtures/MANIFEST', 'w').write('new\\n')\n"
                f"else:\n    sys.stdin.buffer.read(); print('stub: differs', file=sys.stderr); sys.exit({tracked_exit})\n", encoding="utf-8")
            if committed:
                (d / "fixtures" / "MANIFEST").write_text("old\n", encoding="utf-8")
            git(d, "init", "-q", "-b", "main")
            git(d, "add", ".")
            git(d, "commit", "-qm", "seed")
            return d

        def run(d: Path):
            return subprocess.run(["bash", "-c", f"set -euo pipefail; v=9.9; {block}"], cwd=d, env=ENV,
                                  capture_output=True, text=True, encoding="utf-8", check=False)
        d = repo(1, committed=False)
        r = run(d)
        self.assertEqual((r.returncode, r.stderr), (2, "stub: differs\n"))
        self.assertFalse((d / "fixtures" / "MANIFEST").exists())
        d = repo(1, committed=True)
        r = run(d)
        self.assertEqual(r.returncode, 2)
        self.assertEqual((d / "fixtures" / "MANIFEST").read_text(encoding="utf-8"), "old\n")
        d = repo(0, committed=False)
        r = run(d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((d / "fixtures" / "MANIFEST").read_text(encoding="utf-8"), "new\n")


if __name__ == "__main__":
    unittest.main()
