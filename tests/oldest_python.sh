#!/usr/bin/env bash
# tests/oldest_python.sh — the suite and the fixtures on the oldest Python this project supports, whatever
# python3 the machine has (TD-226). The precheck (docs/cadence.toml) runs it after the same checks on the
# machine's own python3, so a call newer than that release fails a PR, not the release tag's CI run.
#
# The interpreter is a managed one: uv, pinned here, is fetched from PyPI once and fetches it. Both stay in
# ${XDG_CACHE_HOME:-~/.cache}/ledgerboard-precheck, so only a machine's first run (or one after either version
# below changes) needs the network. No interpreter is a failure, never a skip. Nothing else is installed.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
oldest=3.10      # the oldest in .github/workflows/ci.yml's matrix: tests/test_oldest_python.py holds them equal
uv_version=0.13.17

cache="${XDG_CACHE_HOME:-$HOME/.cache}/ledgerboard-precheck"
uv="$cache/uv-$uv_version"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
if [ ! -x "$uv" ]; then
    mkdir -p "$cache"
    python3 -m venv "$tmp/venv"
    "$tmp/venv/bin/pip" install -q --disable-pip-version-check "uv==$uv_version"
    cp "$tmp/venv/bin/uv" "$uv.$$"
    mv "$uv.$$" "$uv"  # whole or absent, for a second precheck running beside this one
fi
export UV_PYTHON_INSTALL_DIR="$cache/python" UV_CACHE_DIR="$cache/uv-cache" UV_PYTHON_PREFERENCE=only-managed UV_NO_CONFIG=1
"$uv" python install -q --no-bin "$oldest"
python="$("$uv" python find --no-project "$oldest")"
PATH="$(dirname "$python"):$PATH"  # python3 is the oldest in what the tests run too (release.sh)
export PATH
python3 -c 'import sys; v = "%d.%d" % sys.version_info[:2]; sys.exit(v != sys.argv[1] and f"python3 is {v}, not {sys.argv[1]}")' "$oldest"
echo "on $(python3 --version):"

# Side by side, since neither writes in the tree; each one's output whole, the suite's first.
python3 fixtures/run.py >"$tmp/fixtures.log" 2>&1 &
fixtures=$!
failed=0
python3 -m unittest discover -s tests || failed=1
wait "$fixtures" || failed=1
cat "$tmp/fixtures.log"
exit "$failed"
