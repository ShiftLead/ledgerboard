"""The precheck runs the suite and the fixtures on the oldest Python ci.yml names (TD-226): tests/oldest_python.sh
is in it, names that version, and fails when either check fails or no interpreter is had. The type checker's
config names it too (pyrightconfig.json). The script runs here in
a throwaway tree, with a stand-in for uv in its cache that gives this Python: no network, no 3.10 needed."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tests" / "oldest_python.sh"
PROBE = "import unittest\n\n\nclass Probe(unittest.TestCase):\n    def test_probe(self):\n        self.assertTrue({ok})\n"


def found(pattern: str, path: Path) -> str:
    """The first group of `pattern`'s first match in `path`, a failure where it has none."""
    match = re.search(pattern, path.read_text(encoding="utf-8"), re.M)
    if match is None:
        raise AssertionError(f"{path.name}: nothing matches {pattern!r}")
    return match[1]


def named(name: str) -> str:
    """The value the script gives `name`."""
    return found(rf"^{name}=(\S+)", SCRIPT)


class Wiring(unittest.TestCase):
    def test_the_precheck_runs_it(self):
        line = found(r'^precheck = "(.*)"$', ROOT / "docs" / "cadence.toml")
        self.assertIn("tests/oldest_python.sh", line.split(" && "))
        self.assertTrue(os.access(SCRIPT, os.X_OK))

    def test_it_names_the_oldest_python_ci_runs(self):
        listed = found(r"^ *python: \[(.*)\]$", ROOT / ".github" / "workflows" / "ci.yml")
        versions = re.findall(r'"(\d+\.\d+)"', listed)
        self.assertEqual(named("oldest"), min(versions, key=lambda v: tuple(map(int, v.split(".")))))

    def test_the_type_checker_judges_by_it(self):
        config = json.loads((ROOT / "pyrightconfig.json").read_text(encoding="utf-8"))
        self.assertEqual(config["pythonVersion"], named("oldest"))


@unittest.skipUnless(shutil.which("bash"), "needs bash")
class Script(unittest.TestCase):
    def run_it(self, *, suite=True, fixtures=True, uv="exit 0", version="%d.%d" % sys.version_info[:2]):
        """The script's run over a one-test suite and a one-line fixtures/run.py, `uv` the stand-in's install step."""
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        (tmp / "tests").mkdir()
        (tmp / "fixtures").mkdir()
        text = SCRIPT.read_text(encoding="utf-8")
        (tmp / "tests" / SCRIPT.name).write_text(text.replace(f"oldest={named('oldest')}", f"oldest={version}"), encoding="utf-8")
        (tmp / "tests" / "test_probe.py").write_text(PROBE.format(ok=suite), encoding="utf-8")
        (tmp / "fixtures" / "run.py").write_text(f"print('fixtures ran')\nraise SystemExit({int(not fixtures)})\n", encoding="utf-8")
        (tmp / "bin").mkdir()
        (tmp / "bin" / "python3").symlink_to(sys.executable)
        stand_in = tmp / "cache" / "ledgerboard-precheck" / f"uv-{named('uv_version')}"
        stand_in.parent.mkdir(parents=True)
        stand_in.write_text(f'#!/bin/sh\n[ "$2" = find ] && echo "{tmp}/bin/python3" && exit 0\n{uv}\n', encoding="utf-8")
        stand_in.chmod(0o755)
        return subprocess.run(["bash", str(tmp / "tests" / SCRIPT.name)], env={**os.environ, "XDG_CACHE_HOME": str(tmp / "cache")},
                              check=False, capture_output=True, text=True, encoding="utf-8")

    def test_both_checks_passing_pass(self):
        r = self.run_it()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Ran 1 test", r.stderr)
        self.assertIn("fixtures ran", r.stdout)

    def test_either_check_failing_fails(self):
        for failing in ("suite", "fixtures"):
            with self.subTest(failing):
                r = self.run_it(suite=failing != "suite", fixtures=failing != "fixtures")
                self.assertEqual(r.returncode, 1, r.stderr)
                self.assertIn("fixtures ran", r.stdout)

    def test_no_interpreter_fails_and_runs_nothing(self):
        cases: tuple[tuple[str, dict[str, Any]], ...] = (("no download", {"uv": "exit 3"}),
                                                        ("another version", {"version": "3.1"}))
        for why, given in cases:
            with self.subTest(why):
                r = self.run_it(**given)
                self.assertNotEqual(r.returncode, 0)
                self.assertNotIn("Ran 1 test", r.stderr)
                self.assertNotIn("fixtures ran", r.stdout)


if __name__ == "__main__":
    unittest.main()
