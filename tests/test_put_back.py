"""TD-445: a move that has fallen behind, put back and taken again (SPEC *Moving a repo*). Each test runs the writer's
commands over a repo on disk, with a three-way merge by file standing in for the rebase."""
import contextlib
import io
import json
import ntpath
import os
import shutil
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ledgerboard
from ledgerboard import board, ledger, move_preamble, moved_since

OLD, NEW = "a" * 40, "b" * 40
README = "# Ledger\n\nFields: Owner = grinder | person; Kind = build | live-check\n"
BOARD = "# Board\n\nLedgerboard: 3\nPeople: Pat\n"


def either(call):
    """``call`` taking ``\\`` for a separator, as Windows' file system does."""
    return lambda path, *a, **k: call(path.replace("\\", "/"), *a, **k)


# ``os`` with Windows' sep and path functions, to stand in the writer: the files under them are this machine's
WINDOWS = types.SimpleNamespace(**{**vars(os), "sep": "\\", "listdir": either(os.listdir), "path": types.SimpleNamespace(
    **{**vars(os.path), **{n: getattr(ntpath, n) for n in ("join", "relpath", "normpath", "dirname", "basename")},
       **{n: either(getattr(os.path, n)) for n in ("abspath", "isdir", "isfile", "exists")}})})


@contextlib.contextmanager
def windows_paths():
    with mock.patch.object(ledger, "os", WINDOWS), mock.patch.object(board, "os", WINDOWS), \
            mock.patch.object(ledger, "_read_raw", either(ledger._read_raw)):
        yield


def entry(tid, *, owner="grinder", more="", gate=""):
    return (f"## {tid}: Entry {tid[3:]}\n\n**Priority:** Low\n**Added:** 2026-01-01\n**Owner:** {owner}\n**Kind:** build\n"
            f"{gate}**Status:** Open\n\n**Why:** It is needed.\n\n**Fix:** Do it.\n\n**Done when:** Done.\n{more}")


def item(words, *, context="", more="", added="2026-01-05"):
    ctx = f"**Context:** {context}\n" if context else ""
    return f"## {words}\n\n**Added:** {added}\n{ctx}{more}"


def under_docs(tree: dict[str, str]) -> dict[str, str]:
    """``tree`` with each path under ``docs/``, where a repo keeps them."""
    return {f"docs/{k}": v for k, v in tree.items()}


def files(root):
    return {str(p.relative_to(root)): p.read_text() for p in sorted([*root.rglob("*.md"), *root.rglob("*.yml")])}


def lay(root, held):
    shutil.rmtree(root, ignore_errors=True)
    for name, text in held.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)


def rebased(then, head, now):
    """The branch's files on the default branch's: what one side alone changed is that side's, and what both did is
    the default branch's."""
    out = {}
    for name in then.keys() | head.keys() | now.keys():
        a, b, c = then.get(name), head.get(name), now.get(name)
        got = b if c == a else c
        if got is not None:
            out[name] = got
    return out


class Repo(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.addCleanup(os.chdir, os.getcwd())
        self.work = self.tmp / "work"
        self.work.mkdir()

    def run_(self, *argv, code=0):
        os.chdir(self.work)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            got = ledger.main([*argv, "--today", "2026-01-15", "--json"])
        self.assertEqual(got, code, out.getvalue() + err.getvalue())
        return json.loads(out.getvalue())

    def migrate(self, *more, code=0):
        return self.run_("migrate-body", "--ledger", "ledger", *more, code=code)

    def take(self, *ids, board=True, code=0):
        given = [x for i in ids for x in ("--id", i)]
        return self.run_("take-board", "--ledger", "ledger", "--board", "user_attention", *given, code=code)

    def move(self, then, *ids):
        """The move made on a branch of ``then``; the branch's files."""
        lay(self.work, then)
        self.migrate("--moved-from", OLD)
        readme = self.work / "ledger/README.md"
        readme.write_text(readme.read_text().replace("# Ledger\n", "# Ledger\n\nLedgerboard: 4\n"))
        self.migrate()
        self.take(*ids)
        return files(self.work)

    def put_back(self, then, head, now, *, board=True, settled=(), also=(), links=()):
        """``settled`` names the files whose conflict was settled by hand, which stay as ``head`` has them, one it
        does not hold staying gone. ``links`` are (symlink, target) made in the repo."""
        held = {**rebased(then, head, now), **{name: head.get(name) for name in settled}}
        lay(self.work, {name: text for name, text in held.items() if text is not None})
        for name, target in links:
            link = self.work / name
            if link.is_file():  # what is laid at the link's path is what it leads to
                link.rename(link.parent / target)
            link.symlink_to(target)
        lay(self.tmp / "then", then)
        lay(self.tmp / "now", now)
        argv = ["take-board", "--put-back", "--ledger", "ledger", "--then", str(self.tmp / "then"),
                "--now", str(self.tmp / "now"), "--moved-from", NEW]
        argv += [x for name in also for x in ("--also", name)]
        return self.run_(*argv, *(["--board", "user_attention"] if board else []))

    def read(self, name):
        return (self.work / name).read_text()


class PutBack(Repo):
    THEN = {
        "ledger/README.md": README,
        "ledger/TD-001.md": entry("TD-001", owner="person"),
        "ledger/TD-002.md": entry("TD-002"),
        "user_attention/README.md": BOARD,
        "user_attention/2026-01-05-00000001.md": item("Turn the export on.", context="TD-001"),
        "user_attention/2026-01-06-00000002.md": item("Check the export ran.", context="TD-001", added="2026-01-06"),
    }

    def test_the_lines_move_and_every_entry_written_names_its_item(self):
        head = self.move(self.THEN, "TD-011")
        self.assertIn("People: Pat", head["ledger/README.md"])
        self.assertIn(f"Moved from: {OLD}", head["ledger/README.md"])
        self.assertNotIn("People", head["user_attention/README.md"])
        self.assertIn("moved from board item 2026-01-05-00000001", head["ledger/TD-001.md"])
        self.assertIn("moved from board item 2026-01-06-00000002", head["ledger/TD-011.md"])

    def test_a_reply_that_came_since_is_taken_again_with_its_whole_group(self):
        head = self.move(self.THEN, "TD-011")
        name = "user_attention/2026-01-06-00000002.md"
        now = {**self.THEN, name: self.THEN[name] + "\n**Log:**\n- 2026-01-10: Pat: It ran.\n"}
        got = self.put_back(self.THEN, head, now)
        self.assertEqual([(d["what"], d["id"], d["change"]) for d in got["differs"]],
                         [("item", "2026-01-06-00000002", "changed")])
        self.assertEqual(sorted(got["items"]), ["2026-01-05-00000001", "2026-01-06-00000002"])
        after = files(self.work)
        self.assertNotIn("ledger/TD-011.md", after)
        self.assertEqual(after["ledger/TD-001.md"], self.THEN["ledger/TD-001.md"])
        self.assertEqual(after[name], now[name])
        self.assertEqual([p for p in after if p.startswith("user_attention/archive/")], [])
        self.assertIn(f"Moved from: {NEW}", after["ledger/README.md"])
        self.migrate()
        self.take("TD-012")
        self.assertIn("Turn the export on.", self.read("ledger/TD-001.md"))
        self.assertIn('answer "It ran."', self.read("ledger/TD-012.md"))

    def test_an_entry_an_item_goes_by_is_compared_by_its_owner_and_whether_it_is_there(self):
        name = "ledger/TD-001.md"
        without = {k: v for k, v in self.THEN.items() if k != name}
        archived = entry("TD-001", owner="person").replace("**Status:** Open", "**Status:** Resolved 2026-01-10")
        closed = {**without, "ledger/archive/TD-001.md": archived}
        for change, then, now in (
                ("changed", self.THEN, {**self.THEN, name: entry("TD-001", owner="grinder")}),
                ("changed", closed, {**closed, "ledger/archive/TD-001.md": archived.replace("person", "grinder")}),
                ("added", without, self.THEN),
                ("gone", self.THEN, without)):
            with self.subTest(change=change, open_=then is self.THEN):
                got = moved_since(under_docs(then), under_docs(now))
                self.assertEqual(got, [{"what": "entry", "id": "TD-001", "change": change}])

    def test_an_item_on_one_side_alone_still_has_its_entry_compared(self):
        iid, name = "2026-01-05-00000003", "user_attention/2026-01-05-00000003.md"
        other = {**self.THEN, "ledger/TD-002.md": entry("TD-002", owner="person")}
        asked = {name: item("Check the import ran.", context="TD-002")}
        for change, then, now in (("added", self.THEN, {**other, **asked}), ("gone", {**self.THEN, **asked}, other)):
            with self.subTest(item=change):
                got = moved_since(under_docs(then), under_docs(now))
                self.assertEqual(got, [{"what": "item", "id": iid, "change": change},
                                       {"what": "entry", "id": "TD-002", "change": "changed"}])

    def test_a_renumbered_entry_nothing_puts_back_keeps_its_new_number_where_it_is_named(self):
        then = {**self.THEN, "ledger/TD-003.md": entry("TD-003", gate="**Blocked by:** TD-002\n")}
        self.move(then, "TD-011")
        self.run_("renumber", "TD-2", "--id", "TD-020", "--ledger", "ledger")
        head = files(self.work)
        name = "user_attention/2026-01-06-00000002.md"
        got = self.put_back(then, head, {**then, name: then[name].replace("ran", "has run")})
        self.assertIn("TD-001", got["entries"])
        self.assertNotIn("TD-020", got["entries"])
        self.assertEqual(self.read("ledger/TD-020.md"), head["ledger/TD-020.md"])
        self.assertEqual(self.read("ledger/TD-003.md"), head["ledger/TD-003.md"])

    def test_items_closed_onto_a_renumbered_entry_are_not_taken_as_lost(self):
        self.move(self.THEN, "TD-011")
        self.run_("renumber", "TD-1", "--id", "TD-020", "--ledger", "ledger")
        head = files(self.work)
        got = self.put_back(self.THEN, head, self.THEN)
        self.assertEqual((got["differs"], got["entries"], got["items"]), ([], [], []))
        self.assertEqual(self.read("ledger/TD-020.md"), head["ledger/TD-020.md"])

    def test_a_link_from_another_file_to_a_renumbered_entry_is_followed_back(self):
        then = {**self.THEN, "notes.md": "See [the export](ledger/TD-001.md).\n"}
        self.move(then, "TD-011")
        self.run_("renumber", "TD-1", "--id", "TD-020", "--ledger", "ledger", "--also", "notes.md")
        head = files(self.work)
        self.assertEqual(head["notes.md"], "See [the export](ledger/TD-020.md).\n")
        name = "user_attention/2026-01-06-00000002.md"
        self.put_back(then, head, {**then, name: then[name].replace("ran", "has run")}, also=["notes.md"])
        self.assertEqual(self.read("notes.md"), then["notes.md"])

    def test_a_repos_own_prefix_gets_the_old_number_back(self):  # TD-558
        then = {
            **self.THEN,
            "ledger/README.md": README + "\nPrefix: SL\n",
            "ledger/SL-001.md": entry("SL-001", owner="person"),
            "ledger/SL-002.md": entry("SL-002"),
            "user_attention/2026-01-05-00000001.md": item("Turn the export on.", context="SL-001"),
            "user_attention/2026-01-06-00000002.md": item("Check the export ran.", context="SL-001",
                                                          added="2026-01-06"),
        }
        del then["ledger/TD-001.md"], then["ledger/TD-002.md"]
        self.move(then, "SL-011")
        waiting = "ledger/unnumbered/2026-01-10-0000abcd.md"
        text = entry("SL-009", gate="**Blocked by:** SL-001\n").replace("## SL-009: Entry 009", "## Waits on the export")
        (self.work / waiting).parent.mkdir()
        (self.work / waiting).write_text(text)
        (self.work / "ledger/SL-002.md").write_text(entry("SL-002", gate="**Blocked by:** SL-001\n"))
        self.run_("renumber", "SL-1", "--id", "SL-020", "--ledger", "ledger")
        head = files(self.work)
        name = "user_attention/2026-01-06-00000002.md"
        self.put_back(then, head, {**then, name: then[name].replace("ran", "has run")})
        for path in (waiting, "ledger/SL-002.md"):
            self.assertIn("**Blocked by:** SL-020", head[path], path)
            self.assertEqual(self.read(path), head[path].replace("SL-020", "SL-001"), path)

    def test_a_file_named_as_one_with_no_number_outside_unnumbered_is_not_rewritten(self):  # TD-558
        self.move(self.THEN, "TD-011")
        self.run_("renumber", "TD-1", "--id", "TD-020", "--ledger", "ledger")
        stray = "ledger/archive/2026-01-10-0000abcd.md"
        text = "## Notes on the export\n\n**Blocked by:** TD-020\n"
        (self.work / stray).parent.mkdir(exist_ok=True)
        (self.work / stray).write_text(text)
        name = "user_attention/2026-01-06-00000002.md"
        self.put_back(self.THEN, files(self.work), {**self.THEN, name: self.THEN[name].replace("ran", "has run")})
        self.assertEqual(self.read(stray), text)

    def test_a_file_with_no_number_gets_a_renumbered_entrys_old_number_back(self):  # TD-514
        self.move(self.THEN, "TD-011")
        waiting = "ledger/unnumbered/2026-01-10-0000abcd.md"
        text = entry("TD-009", gate="**Blocked by:** TD-001\n").replace("## TD-009: Entry 009", "## Waits on the export")
        (self.work / waiting).parent.mkdir()
        (self.work / waiting).write_text(text)
        self.run_("renumber", "TD-1", "--id", "TD-020", "--ledger", "ledger")
        head = files(self.work)
        self.assertIn("**Blocked by:** TD-020", head[waiting])
        name = "user_attention/2026-01-06-00000002.md"
        self.put_back(self.THEN, head, {**self.THEN, name: self.THEN[name].replace("ran", "has run")})
        self.assertEqual(self.read(waiting), head[waiting].replace("TD-020", "TD-001"))

    def test_a_file_rewritten_for_a_renumbered_entry_follows_a_reopened_items_link_too(self):  # TD-514
        self.move(self.THEN, "TD-011")
        waiting = "ledger/unnumbered/2026-01-10-0000abcd.md"
        name = "user_attention/2026-01-06-00000002.md"
        closed = "user_attention/archive/2026-01/2026-01-06-00000002.md"
        self.assertTrue((self.work / closed).is_file())
        text = entry("TD-009", gate="**Blocked by:** TD-001\n", more=f"See [the item](../../{closed}).\n")
        (self.work / waiting).parent.mkdir()
        (self.work / waiting).write_text(text.replace("## TD-009: Entry 009", "## Waits on the export"))
        numbered = self.work / "ledger/TD-002.md"
        numbered.write_text(entry("TD-002", gate="**Blocked by:** TD-001\n", more=f"See [the item](../{closed}).\n"))
        self.run_("renumber", "TD-1", "--id", "TD-020", "--ledger", "ledger")
        head = files(self.work)
        self.put_back(self.THEN, head, {**self.THEN, name: self.THEN[name].replace("ran", "has run")})
        for path in (waiting, "ledger/TD-002.md"):
            back = head[path].replace("TD-020", "TD-001").replace(closed, name)
            self.assertEqual(self.read(path), back, path)

    def test_an_id_spelled_by_hand_gets_the_old_number_back_as_the_renumber_matches_it(self):  # TD-514
        then = {**self.THEN, "ledger/TD-002.md": entry("TD-002", gate="**Blocked by:** TD-001\n")}
        self.move(then, "TD-011")
        self.run_("renumber", "TD-1", "--id", "TD-020", "--ledger", "ledger")
        head = files(self.work)
        by_hand = head["ledger/TD-002.md"].replace("**Blocked by:** TD-020", "**Blocked by:** TD-20")
        self.assertNotEqual(by_hand, head["ledger/TD-002.md"])
        head["ledger/TD-002.md"] = by_hand
        name = "user_attention/2026-01-06-00000002.md"
        self.put_back(then, head, {**then, name: then[name].replace("ran", "has run")})
        self.assertIn("**Blocked by:** TD-001", self.read("ledger/TD-002.md"))

    def test_an_owner_that_changed_since_takes_the_group_back(self):
        head = self.move(self.THEN, "TD-011")
        now = {**self.THEN, "ledger/TD-001.md": entry("TD-001", owner="grinder")}
        # a real rebase keeps both sides here: what the move wrote on the entry, and the new owner
        head["ledger/TD-001.md"] = head["ledger/TD-001.md"].replace("**Owner:** person", "**Owner:** grinder")
        got = self.put_back(self.THEN, head, now, settled=["ledger/TD-001.md"])
        self.assertEqual(got["entries"], ["TD-001", "TD-011"])
        self.assertEqual(sorted(got["items"]), ["2026-01-05-00000001", "2026-01-06-00000002"])
        self.assertEqual(self.read("ledger/TD-001.md"), now["ledger/TD-001.md"])
        after = files(self.work)
        self.assertNotIn("ledger/TD-011.md", after)
        for name in ("user_attention/2026-01-05-00000001.md", "user_attention/2026-01-06-00000002.md"):
            self.assertEqual(after[name], now[name])

    def test_an_entry_that_named_the_item_or_the_made_entry_before_the_move_stays_out_of_the_group(self):
        name = "user_attention/2026-01-06-00000002.md"
        for said, more in (("the item, in its Log", "\n**Log:**\n- 2026-01-04: see 2026-01-06-00000002\n"),
                           ("the made entry, in its text", "\n**Context:** TD-011 is the next id.\n")):
            with self.subTest(said):
                then = {**self.THEN, "ledger/TD-002.md": entry("TD-002", more=more)}
                head = self.move(then, "TD-011")
                head["ledger/TD-002.md"] += "\n**Note:** The branch's own.\n"
                got = self.put_back(then, head, {**then, name: then[name].replace("ran", "has run")})
                self.assertEqual(got["entries"], ["TD-001", "TD-011"])
                self.assertEqual(self.read("ledger/TD-002.md"), head["ledger/TD-002.md"])

    def test_an_entry_only_a_closed_copy_goes_by_is_in_the_items_group(self):
        iid = "2026-01-05-00000001"
        name, shut = f"user_attention/{iid}.md", f"user_attention/archive/2026-01/{iid}.md"
        other = item("Turn the export on.", context="TD-002", more="**Closed:** 2026-01-10 — handled\n")
        for side in ("the branch", "the default branch"):
            with self.subTest(closed_on=side):
                head = self.move(self.THEN, "TD-011")
                head["ledger/TD-002.md"] = entry("TD-002", more="\n**Context:** Written by the move.\n")
                if side == "the branch":
                    head[shut] = other
                    now = {**self.THEN, name: self.THEN[name].replace("on", "off")}
                else:
                    now = {**{k: v for k, v in self.THEN.items() if k != name}, shut: other}
                # both closed the item at one path: that conflict is settled with the branch's copy
                got = self.put_back(self.THEN, head, now, settled=[shut])
                self.assertIn("TD-002", got["entries"])
                self.assertEqual(self.read("ledger/TD-002.md"), self.THEN["ledger/TD-002.md"])

    def test_a_log_line_the_move_wrote_that_names_an_item_puts_its_entry_in_the_group(self):
        # neither entry is one the item's `Context:` or `Closed:` names: the Log line alone ties it
        line = "- 2026-01-12: see board item 2026-01-05-00000001\n"
        name = "user_attention/2026-01-05-00000001.md"
        now = {**self.THEN, name: self.THEN[name].replace("on", "off")}
        for tid, more in (("TD-013", "an entry the move made"), ("TD-002", "an entry that was there")):
            with self.subTest(more):
                head = self.move(self.THEN, "TD-011")
                head[f"ledger/{tid}.md"] = entry(tid, more=f"\n**Log:**\n{line}")
                got = self.put_back(self.THEN, head, now)
                self.assertIn(tid, got["entries"])
                self.assertEqual(files(self.work).get(f"ledger/{tid}.md"), now.get(f"ledger/{tid}.md"))

    def test_nothing_to_put_back_writes_the_commit_and_nothing_else(self):
        head = self.move(self.THEN, "TD-011")
        now = {**self.THEN, "ledger/TD-002.md": entry("TD-002", more="\n**Context:** Changed since.\n")}
        got = self.put_back(self.THEN, head, now)
        self.assertEqual((got["differs"], got["entries"], got["items"]), ([], [], []))
        self.assertEqual(got["paths"], ["ledger/README.md"])
        self.assertEqual(self.read("ledger/README.md"), head["ledger/README.md"].replace(OLD, NEW))

    def test_base_is_read_and_nothing_is_checked_against_it(self):  # TD-452
        head = self.move(self.THEN, "TD-011")
        lay(self.work, head)
        lay(self.tmp / "then", self.THEN)
        lay(self.tmp / "now", self.THEN)
        argv = ["take-board", "--put-back", "--ledger", "ledger", "--board", "user_attention", "--then",
                str(self.tmp / "then"), "--now", str(self.tmp / "now"), "--moved-from", NEW, "--plan"]
        plain = self.run_(*argv)
        # a base holding none of the ledger's entries: a gated write would judge against it
        lay(self.tmp / "base", {"ledger/README.md": README})
        self.assertEqual(self.run_(*argv, "--base", str(self.tmp / "base/ledger")), plain)
        self.assertIn("unusable", self.run_(*argv, "--base", str(self.tmp / "none"), code=2))

    def test_an_entry_archived_on_the_default_branch_goes_back_archived(self):
        head = self.move(self.THEN, "TD-011")
        gone = entry("TD-001", owner="person").replace("**Status:** Open", "**Status:** Resolved 2026-01-10")
        now = {k: v for k, v in self.THEN.items() if k != "ledger/TD-001.md"}
        now["ledger/archive/TD-001.md"] = gone
        got = self.put_back(self.THEN, head, now)
        self.assertEqual([(d["what"], d["id"]) for d in got["differs"]], [("entry", "TD-001")])
        after = files(self.work)
        self.assertNotIn("ledger/TD-001.md", after)
        self.assertEqual(after["ledger/archive/TD-001.md"], gone)
        self.assertNotIn("ledger/TD-011.md", after)

    def test_a_changed_people_line_puts_everything_back(self):
        head = self.move(self.THEN, "TD-011")
        head["ledger/TD-002.md"] += "\n**Context:** Written by the move.\n"  # an entry no item names
        now = {**self.THEN, "user_attention/README.md": BOARD.replace("Pat", "Pat, Sam")}
        got = self.put_back(self.THEN, head, now)
        self.assertEqual([(d["what"], d["id"]) for d in got["differs"]], [("line", "People")])
        self.assertIn("TD-002", got["entries"])
        after = files(self.work)
        self.assertNotIn("People", after["ledger/README.md"])
        self.assertIn("People: Pat, Sam", after["user_attention/README.md"])
        for name in ("ledger/TD-001.md", "ledger/TD-002.md", "user_attention/2026-01-05-00000001.md"):
            self.assertEqual(after[name], now[name])
        self.assertNotIn("ledger/TD-011.md", after)

    def test_an_entry_resolved_to_the_default_branchs_copy_takes_its_group_back(self):
        head = self.move(self.THEN, "TD-011")
        head["ledger/TD-001.md"] = self.THEN["ledger/TD-001.md"]
        got = self.put_back(self.THEN, head, self.THEN)
        self.assertEqual(got["differs"], [])
        self.assertEqual(sorted(got["items"]), ["2026-01-05-00000001", "2026-01-06-00000002"])
        self.assertNotIn("ledger/TD-011.md", files(self.work))

    def test_a_log_that_named_the_item_before_the_move_does_not_hide_what_was_lost(self):
        iid = "2026-01-05-00000001"
        name = f"user_attention/{iid}.md"
        for said, kept in (("**Log:**\n- 2026-01-10: Pat: Not before Friday.\n", "Not before Friday."),
                           ("", "Turn the export on.")):  # a reply, then a step
            with self.subTest(kept=kept):
                asked = f"\n**Log:**\n- 2026-01-05: asked Pat on the board: {iid}\n"
                gate = "**Blocked by:** decision (Pat)\n" if said else ""
                ask = "\n**Ask:** Turn the export on.\n" if said else ""
                kind = "**Kind:** decide\n\n" if said else ""
                then = {**self.THEN, "ledger/TD-001.md": entry("TD-001", owner="person", gate=gate, more=ask + asked),
                        name: self.THEN[name] + kind + said}
                head = self.move(then, "TD-011", "TD-012")
                self.assertIn(kept, head["ledger/TD-001.md"])
                now = {**then, "ledger/TD-001.md": then["ledger/TD-001.md"] + "- 2026-01-11: looked again\n"}
                head["ledger/TD-001.md"] = now["ledger/TD-001.md"]
                got = self.put_back(then, head, now)
                self.assertIn(iid, got["items"])
                self.assertEqual(self.read(name), now[name])
                self.migrate()
                self.take("TD-013", "TD-014")
                self.assertIn(kept, self.read("ledger/TD-001.md"))

    def test_a_question_changed_in_the_header_takes_its_group_back(self):
        iid = "2026-01-05-00000001"
        name = f"user_attention/{iid}.md"
        then = {**self.THEN,
                "ledger/TD-001.md": entry("TD-001", owner="person",
                                          gate="**Ask:** Ship the export?\n**Blocked by:** decision (Pat)\n"),
                name: item("Ship the export?", context="TD-001",
                           more="**Kind:** decide\n\n**Log:**\n- 2026-01-10: Pat: Yes, do it.\n")}
        head = self.move(then, "TD-011")
        self.assertIn('answer "Yes, do it."', head["ledger/TD-001.md"])
        lay(self.work, then)  # the default branch asks another question, with the ledger's writer, which logs no line
        self.run_("set", "TD-001", "--ledger", "ledger", "--field", "Ask=Delete all old exports?")
        now = files(self.work)
        self.assertIn("**Ask:** Delete all old exports?", now["ledger/TD-001.md"])
        got = self.put_back(then, head, now)
        self.assertEqual([(d["what"], d["id"], d["change"]) for d in got["differs"]], [("gate", "TD-001", "changed")])
        self.assertIn(iid, got["items"])
        self.assertEqual(self.read("ledger/TD-001.md"), now["ledger/TD-001.md"])
        self.assertEqual(self.read(name), now[name])
        self.migrate()
        self.take("TD-012", "TD-013")
        self.assertNotIn("Yes, do it.", self.read("ledger/TD-001.md"))
        self.assertIn("Ship the export?", self.read("ledger/TD-012.md"))
        self.assertIn('answer "Yes, do it."', self.read("ledger/TD-012.md"))

    def test_an_entry_made_to_wait_on_one_the_move_made_goes_back(self):
        head = self.move(self.THEN, "TD-011")
        head["ledger/TD-002.md"] = entry("TD-002", gate="**Blocked by:** TD-011\n")
        name = "user_attention/2026-01-06-00000002.md"
        now = {**self.THEN, name: self.THEN[name].replace("ran", "has run")}
        got = self.put_back(self.THEN, head, now)
        self.assertIn("TD-002", got["entries"])
        self.assertEqual(self.read("ledger/TD-002.md"), self.THEN["ledger/TD-002.md"])

    def test_an_entry_archived_since_is_taken_back_where_paths_are_windows_ones(self):  # TD-561
        head = self.move(self.THEN, "TD-011")
        now = {**self.THEN, "ledger/archive/TD-001.md": self.THEN["ledger/TD-001.md"].replace(
            "Status:** Open", "Status:** Resolved")}
        del now["ledger/TD-001.md"]
        with windows_paths():
            got = self.put_back(self.THEN, head, now)
        self.assertIn(("entry", "TD-001", "changed"), [(d["what"], d["id"], d["change"]) for d in got["differs"]])
        self.assertEqual(self.read("ledger/archive/TD-001.md"), now["ledger/archive/TD-001.md"])
        self.assertFalse((self.work / "ledger/TD-001.md").exists())

    def test_a_put_back_through_a_symlink_writes_the_files_it_read(self):  # LB-590
        head = self.move(self.THEN, "TD-011")
        name = "user_attention/2026-01-06-00000002.md"
        now = {**self.THEN, name: self.THEN[name] + "\n**Log:**\n- 2026-01-10: Pat: It ran.\n"}
        repo = self.tmp / "repo"
        lay(repo, rebased(self.THEN, head, now))
        # repo/sub/.. is elsewhere/, where the repo's ledger and board are moved to
        inner = self.tmp / "elsewhere/inner"
        inner.mkdir(parents=True)
        (repo / "sub").symlink_to(inner)
        for d in ("ledger", "user_attention"):
            shutil.move(repo / d, inner.parent / d)
        for side, tree in (("then", self.THEN), ("now", now)):
            lay(self.tmp / side, tree)
            (self.tmp / side / "sub").mkdir()
        os.chdir(repo)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = ledger.main(["take-board", "--put-back", "--ledger", "sub/../ledger", "--board",
                                "sub/../user_attention", "--then", str(self.tmp / "then"), "--now",
                                str(self.tmp / "now"), "--moved-from", NEW, "--today", "2026-01-15"])
        self.assertEqual(code, 0, out.getvalue())
        after = files(inner.parent)
        self.assertNotIn("ledger/TD-011.md", after)
        self.assertEqual(after["ledger/TD-001.md"], self.THEN["ledger/TD-001.md"])
        self.assertIn(f"Moved from: {NEW}", after["ledger/README.md"])
        self.assertEqual(after[name], now[name])
        self.assertEqual([p for p in after if p.startswith("user_attention/archive/")], [])
        self.assertEqual(sorted(p.name for p in repo.iterdir()), ["sub"])  # nothing written beside the link

    def test_a_put_back_without_the_board_finds_it_through_a_symlink_and_dot_dot(self):  # LB-590
        tree = {"docs/ledger/README.md": README + f"\nMoved from: {OLD}\n", "docs/user_attention/README.md": BOARD}
        tree["docs/ledger/README.md"] = tree["docs/ledger/README.md"].replace("# Ledger\n", "# Ledger\n\nLedgerboard: 4\n")
        for root in (self.work, self.tmp / "then", self.tmp / "now"):
            lay(root, tree)
            (root / "docs/inner").mkdir()
            (root / "sub").symlink_to("docs/inner")  # sub/.. is docs/
        got = self.run_("take-board", "--put-back", "--ledger", "sub/../ledger", "--then", str(self.tmp / "then"),
                        "--now", str(self.tmp / "now"), "--moved-from", NEW, code=2)
        self.assertIn("the repo has a board: give --board DIR", got["unusable"])

    def test_a_put_back_reads_a_symlink_that_then_and_now_keep(self):  # LB-590: `git archive` keeps a tracked link
        head = self.move(self.THEN, "TD-011")
        name = "user_attention/2026-01-06-00000002.md"
        now = {**self.THEN, name: self.THEN[name].replace("ran", "has run")}
        trees = {self.tmp / "repo": rebased(self.THEN, head, now), self.tmp / "then": self.THEN, self.tmp / "now": now}
        for root, tree in trees.items():
            lay(root, {f"docs/{k}": v for k, v in tree.items()})
            (root / "docs/inner").mkdir()
            (root / "sub").symlink_to("docs/inner")  # sub/.. is docs/
        os.chdir(self.tmp / "repo")
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = ledger.main(["take-board", "--put-back", "--ledger", "sub/../ledger", "--board",
                                "sub/../user_attention", "--then", str(self.tmp / "then"), "--now",
                                str(self.tmp / "now"), "--moved-from", NEW, "--today", "2026-01-15"])
        self.assertEqual(code, 0, out.getvalue())
        after = files(self.tmp / "repo/docs")
        self.assertEqual(after[name], now[name])
        self.assertNotIn("ledger/TD-011.md", after)
        self.assertEqual([p for p in after if p.startswith("user_attention/archive/")], [])

    def test_a_rewritten_file_that_is_a_symlink_is_written_where_it_leads(self):  # LB-590
        head = self.move(self.THEN, "TD-011")
        name = "user_attention/2026-01-06-00000002.md"
        now = {**self.THEN, name: self.THEN[name].replace("ran", "has run")}
        self.put_back(self.THEN, head, now, links=[("ledger/README.md", "../R.md")])
        self.assertTrue((self.work / "ledger/README.md").is_symlink())
        self.assertIn(f"Moved from: {NEW}", self.read("R.md"))

    def test_an_also_file_that_is_the_boards_by_another_path_is_written_once(self):  # LB-590
        readme = "user_attention/README.md"
        linked = "\nSee [the item](2026-01-06-00000002.md).\n"
        then = {**self.THEN, readme: self.THEN[readme] + linked, "x/notes.md": "x is a folder, no link\n"}
        head = self.move(then, "TD-011")
        now = {**then, readme: then[readme].replace("People: Pat", "People: Pat, Sam")}
        self.assertNotEqual(now[readme], then[readme])
        # the conflict in the README settled as the branch has it, so the put-back writes the board's People: line there
        self.put_back(then, head, now, settled=[readme], also=[f"x/../{readme}"])
        self.assertIn("People: Pat, Sam", self.read(readme))
        self.assertIn("(2026-01-06-00000002.md)", self.read(readme))

    def test_an_also_file_and_a_symlink_to_it_are_written_once_through_either(self):  # LB-590
        linked = "See [it](user_attention/2026-01-05-00000001.md).\n"
        then = {**self.THEN, "AGENTS.md": linked}
        head = self.move(then, "TD-011")
        archived = "user_attention/archive/2026-01/2026-01-05-00000001.md"
        head["AGENTS.md"] = linked.replace("user_attention/2026-01-05-00000001.md", archived)
        name = "user_attention/2026-01-05-00000001.md"
        now = {**then, name: then[name].replace("on", "off")}
        for also in (["CLAUDE.md", "AGENTS.md"], ["AGENTS.md", "CLAUDE.md"], ["CLAUDE.md"]):
            with self.subTest(also=also):
                self.put_back(then, head, now, also=also, links=[("CLAUDE.md", "AGENTS.md")])
                self.assertEqual(self.read("AGENTS.md"), linked)
                self.assertTrue((self.work / "CLAUDE.md").is_symlink())

    def test_a_link_in_an_also_file_is_followed_through_a_symlink_and_dot_dot(self):  # LB-590
        note = "See [it](user_attention/2026-01-05-00000001.md).\n"
        head = self.move(self.THEN, "TD-011")
        name = "user_attention/2026-01-05-00000001.md"
        now = {**self.THEN, name: self.THEN[name].replace("on", "off")}
        repo = self.tmp / "repo"
        archived = "user_attention/archive/2026-01/2026-01-05-00000001.md"
        lay(repo / "docs", {**rebased(self.THEN, head, now), "n.md": note.replace(name, archived)})
        (repo / "docs/inner").mkdir()
        (repo / "sub").symlink_to(repo / "docs/inner")  # repo/sub/.. is docs/
        for side, tree in (("then", self.THEN), ("now", now)):
            lay(self.tmp / side, tree)
            (self.tmp / side / "sub").mkdir()
        os.chdir(repo)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = ledger.main(["take-board", "--put-back", "--ledger", "sub/../ledger", "--board",
                                "sub/../user_attention", "--also", "docs/n.md", "--then", str(self.tmp / "then"),
                                "--now", str(self.tmp / "now"), "--moved-from", NEW, "--today", "2026-01-15"])
        self.assertEqual(code, 0, out.getvalue())
        self.assertEqual((repo / "docs/n.md").read_text(), note)

    def test_a_network_path_keeps_the_two_slashes_that_open_it(self):  # LB-590
        with windows_paths():
            self.assertEqual(ledger._keyed_path("\\\\srv\\share\\.\\docs\\n.md"), "//srv/share/docs/n.md")

    def test_no_file_is_planned_twice_where_paths_are_windows_ones(self):  # TD-565
        then = {**self.THEN, "docs/notes.md": "See [the export](../ledger/TD-001.md).\n"}
        self.move(then, "TD-011")
        name = "user_attention/2026-01-06-00000002.md"
        closed = "user_attention/archive/2026-01/2026-01-06-00000002.md"
        (self.work / "ledger/TD-002.md").write_text(
            entry("TD-002", gate="**Blocked by:** TD-001\n", more=f"See [the item](../{closed}).\n"))
        (self.work / "user_attention/2026-01-09-00000009.md").write_text(item("See [it](archive/2026-01/2026-01-06-00000002.md)."))
        self.run_("renumber", "TD-1", "--id", "TD-020", "--ledger", "ledger", "--also", "docs/notes.md")
        head = files(self.work)
        plans = []
        with windows_paths(), mock.patch.object(ledger, "apply", lambda plan: plans.append(plan) or []):
            # --also as Windows' shell completes it
            self.put_back(then, head, {**then, name: then[name].replace("ran", "has run")},
                          also=["docs\\notes.md"])
        planned = [path.replace("\\", "/") for path in plans[0].changes]
        self.assertEqual(sorted(planned), sorted(set(planned)))
        self.assertEqual(sorted(plans[0].changes), sorted(planned))
        for path in ("ledger/TD-002.md", "docs/notes.md", "user_attention/2026-01-09-00000009.md", closed):
            self.assertIn(path, planned)

    def test_an_archived_item_is_keyed_with_slashes_where_paths_are_windows_ones(self):  # TD-561
        name = "user_attention/archive/2026-01/2026-01-04-00000003.md"
        lay(self.work, {**self.THEN, name: item("It was done.")})
        os.chdir(self.work)
        with windows_paths():
            self.assertIn(f"docs/{name}", ledger._tree_at(".", "ledger", "user_attention"))

    def test_a_repo_with_no_board_runs_it_for_its_entries(self):
        moved = README.replace("# Ledger\n", f"# Ledger\n\nLedgerboard: 4\nMoved from: {OLD}\nPeople: Pat\n")
        then = {"ledger/README.md": README, "ledger/TD-002.md": entry("TD-002")}
        head = {**then, "ledger/README.md": moved}
        now = {**then, "ledger/TD-002.md": entry("TD-002", gate="**Blocked by:** decision (Pat)\n")}
        got = self.put_back(then, head, now, board=False)
        self.assertEqual([(d["what"], d["id"], d["change"]) for d in got["differs"]], [("gate", "TD-002", "added")])
        self.assertIn(f"Moved from: {NEW}", self.read("ledger/README.md"))

    def test_prose_that_holds_the_log_lines_words_does_not_ask_for_a_board(self):  # TD-525
        moved = README.replace("# Ledger\n", f"# Ledger\n\nLedgerboard: 4\nMoved from: {OLD}\nPeople: Pat\n")
        line = "moved from board item 2026-01-05-00000001"
        then = {"ledger/README.md": README, "ledger/TD-002.md": entry(
            "TD-002", more=f"\n**Context:** A Log line reads `- 2026-01-05: {line}`, so {line} is one.\n")}
        self.put_back(then, {**then, "ledger/README.md": moved}, then, board=False)
        self.assertIn(f"Moved from: {NEW}", self.read("ledger/README.md"))

    def test_a_link_to_a_reopened_item_is_followed_back(self):
        then = {**self.THEN, "ledger/TD-002.md": entry(
            "TD-002", more="\n**Context:** See [it](../user_attention/2026-01-05-00000001.md).\n")}
        head = self.move(then, "TD-011")
        self.assertIn("../user_attention/archive/2026-01/", head["ledger/TD-002.md"])
        name = "user_attention/2026-01-05-00000001.md"
        self.put_back(then, head, {**then, name: then[name].replace("on", "off")})
        self.assertEqual(self.read("ledger/TD-002.md"), then["ledger/TD-002.md"])

    def test_refused_without_a_move_to_put_back(self):
        lay(self.work, self.THEN)
        lay(self.tmp / "then", self.THEN)
        got = self.run_("take-board", "--put-back", "--ledger", "ledger", "--board", "user_attention", "--then",
                        str(self.tmp / "then"), "--now", str(self.tmp / "then"), "--moved-from", NEW, code=1)
        self.assertIn("no `Moved from:` line", got["refused"])


class Lines(Repo):
    def moved(self, board_more, ledger_more):
        lay(self.work, {"ledger/README.md": f"# Ledger\n\nLedgerboard: 4\nMoved from: {OLD}\n{ledger_more}",
                        "user_attention/README.md": BOARD + board_more})

    def test_of_two_stamps_the_later_stays(self):
        for said, held, kept in (("2026-01-09 (new)", "2026-01-08 (old)", "new"),
                                 ("2026-01-07 (old)", "2026-01-08 (new)", "new"),
                                 ("2026-01-08 (new)", "2026-01-08 (old)", "new"),
                                 ("long ago", "2026-01-08 (new)", "new"),
                                 ("2026-01-08 (new)", "long ago", "new")):
            with self.subTest(board=said, ledger=held):
                self.moved(f"Swept: {said}\n", f"Swept: {held}\n")
                self.take()
                got = self.read("ledger/README.md")
                self.assertEqual(got.count("Swept:"), 1)
                self.assertIn(f"({kept})", got)
                self.assertNotIn("Swept", self.read("user_attention/README.md"))

    def test_each_line_leaves_the_board_as_written_and_a_second_run_moves_nothing(self):
        lines = ("Answered by: any\nDelegates: helper for Pat (rank)\nNot answers: what\n"
                 "Swept: 2026-01-08 (s)\nSwept-deep: 2026-01-02 (s)\n")
        self.moved(lines, "")
        self.take()
        got = self.read("ledger/README.md")
        for line in ["People: Pat", *lines.splitlines()]:
            self.assertIn(f"\n{line}\n", got)
        self.assertEqual(self.read("user_attention/README.md"), "# Board\n\nLedgerboard: 3\n")
        self.assertEqual(self.take()["paths"], [])

    def test_a_line_taken_from_between_two_blank_lines_takes_one_with_it(self):
        board = "# Board\n\nLedgerboard: 3\n\nPeople: Pat\n\nSwept: 2026-01-08 (s)\n\nWhat waits.\n"
        ledger_ = "# Ledger\n\nLedgerboard: 4\n"
        self.assertEqual(move_preamble(board, ledger_)[0], "# Board\n\nLedgerboard: 3\n\nWhat waits.\n")

    def test_a_crlf_ledger_gains_crlf_lines(self):
        board = "# Board\n\nPeople: Pat\nSwept: 2026-01-08 (new)\n"
        for name, held, want in (
                ("after its preamble lines", "# Ledger\n\nLedgerboard: 4\n\nText.\n",
                 "# Ledger\n\nLedgerboard: 4\nPeople: Pat\nSwept: 2026-01-08 (new)\n\nText.\n"),
                ("at its end", "# Ledger\n", "# Ledger\n\nPeople: Pat\nSwept: 2026-01-08 (new)\n"),
                ("in a stamp's place", "# Ledger\n\nSwept: 2026-01-01 (old)\n",
                 "# Ledger\n\nSwept: 2026-01-08 (new)\nPeople: Pat\n")):
            for source in (board, board.replace("\n", "\r\n")):
                with self.subTest(name, crlf_board="\r" in source):
                    got = move_preamble(source, held.replace("\n", "\r\n"))[1]
                    self.assertEqual(got, want.replace("\n", "\r\n"))

    def test_a_line_that_says_something_else_is_refused(self):
        self.moved("Answered by: any\n", "Answered by: owner\n")
        self.assertIn("say different things", self.take(code=1)["refused"])

    def test_a_line_that_says_the_same_is_taken_off_the_board(self):
        self.moved("", "People:  pat\n")
        self.take()
        self.assertNotIn("People", self.read("user_attention/README.md"))

    def test_the_same_names_and_grants_in_another_order_say_the_same(self):
        lay(self.work, {"ledger/README.md": f"# Ledger\n\nLedgerboard: 4\nMoved from: {OLD}\nPeople: robin, pat\n"
                                            "Delegates: aide for Robin (rank); helper for Pat (build, rank)\n",
                        "user_attention/README.md": BOARD.replace("Pat", "Pat, Robin")
                                                    + "Delegates: helper for Pat (rank, build); aide for Robin (rank)\n"})
        self.take()
        self.assertEqual(self.read("user_attention/README.md"), "# Board\n\nLedgerboard: 3\n")

    def test_differing_grants_are_refused_and_nothing_is_written(self):
        for held in ("helper for Pat (build)", "aide for Pat (rank)", "helper for Robin (rank)"):
            with self.subTest(ledger=held):
                self.moved("Delegates: helper for Pat (rank)\n", f"Delegates: {held}\n")
                before = files(self.work)
                self.assertIn("say different things", self.take(code=1)["refused"])
                self.assertEqual(files(self.work), before)

    def test_a_board_with_no_people_line_is_refused(self):
        lay(self.work, {"ledger/README.md": f"# Ledger\n\nLedgerboard: 4\nMoved from: {OLD}\n",
                        "user_attention/README.md": "# Board\n\nLedgerboard: 3\n"})
        self.assertIn("no `People:` line", self.take(code=1)["refused"])


class TwoPeople(Repo):
    """Two people's gates on one entry, moved in the documented order: ``People:`` is on the board alone."""
    GATE = "**Blocked by:** decision (Pat), decision (Robin)\n"
    THEN = {"ledger/README.md": README, "ledger/TD-001.md": entry("TD-001", gate=GATE),
            "user_attention/README.md": BOARD.replace("Pat", "Pat, Robin")}

    def declare(self, then):
        lay(self.work, then)
        self.migrate("--moved-from", OLD)
        readme = self.work / "ledger/README.md"
        readme.write_text(readme.read_text().replace("# Ledger\n", "# Ledger\n\nLedgerboard: 4\n"))

    def parted(self, tid):
        board = self.read("user_attention/README.md")
        self.migrate("--board", "user_attention", "--id", tid)
        self.assertEqual(self.read("user_attention/README.md"), board)
        self.assertNotIn("People", self.read("ledger/README.md"))
        self.assertIn("decision (Robin)", self.read(f"ledger/{tid}.md"))
        self.take()
        self.assertIn("People: Pat, Robin", self.read("ledger/README.md"))

    def test_the_boards_people_line_is_read_and_not_written(self):
        self.declare(self.THEN)
        got = self.migrate("--id", "TD-011", code=1)
        self.assertIn("give --board DIR", got["refused"][0]["why"])
        self.parted("TD-011")

    def test_after_a_changed_people_line_is_put_back(self):
        self.declare(self.THEN)
        self.parted("TD-011")
        head = files(self.work)
        now = {**self.THEN, "user_attention/README.md": BOARD.replace("Pat", "Pat, Robin, Sam")}
        self.put_back(self.THEN, head, now)
        self.assertNotIn("People", self.read("ledger/README.md"))
        self.migrate("--board", "user_attention", "--id", "TD-012")
        self.take()
        self.assertIn("People: Pat, Robin, Sam", self.read("ledger/README.md"))
        self.assertIn("decision (Robin)", self.read("ledger/TD-012.md"))

    def renumbered_parent(self, **more):
        """TD-001, which carries two people's gates, moved and then renumbered on the branch: (then, head)."""
        then = {**self.THEN, "ledger/TD-001.md": entry("TD-001", gate=self.GATE, more="\n**Ask:** Which day?\n"),
                "ledger/TD-002.md": entry("TD-002", gate="**Blocked by:** TD-001\n"), **more}
        self.declare(then)
        self.parted("TD-011")
        self.run_("renumber", "TD-1", "--id", "TD-020", "--ledger", "ledger")
        return then, files(self.work)

    def assert_gone_back(self, got, now):
        # TD-475: the part's Why names the parent's old id, and only its Part of says which entry it left
        self.assertLessEqual({"TD-011", "TD-020"}, set(got["entries"]))
        after = files(self.work)
        self.assertNotIn("ledger/TD-011.md", after)
        self.assertNotIn("ledger/TD-020.md", after)
        self.assertEqual(after["ledger/TD-001.md"], now["ledger/TD-001.md"])
        # outside the group, what the renumber rewrote names the old id again
        self.assertIn("**Blocked by:** TD-001\n", after["ledger/TD-002.md"])

    def test_a_renumbered_entry_and_its_part_go_back_under_its_old_number(self):
        then, head = self.renumbered_parent()
        self.assertIn("**Blocked by:** TD-020\n", head["ledger/TD-002.md"])
        now = {**then, "user_attention/README.md": BOARD.replace("Pat", "Pat, Robin, Sam")}
        self.assert_gone_back(self.put_back(then, head, now), now)

    def test_a_renumbered_entry_whose_gate_changed_since_goes_back_with_its_part(self):
        then, head = self.renumbered_parent()
        name = "ledger/TD-001.md"
        now = {**then, name: then[name].replace("Which day?", "Which week?")}
        # the rebase meets the change at the old path, or follows the rename and merges it into the new one
        renamed = {**head, "ledger/TD-020.md": head["ledger/TD-020.md"].replace("Which day?", "Which week?")}
        for side, settled in ((head, ()), (renamed, (name,))):
            with self.subTest(merged_into_the_new_path=side is renamed):
                got = self.put_back(then, side, now, settled=settled)
                self.assertEqual({(d["what"], d["id"]) for d in got["differs"]}, {("gate", "TD-001")})
                self.assert_gone_back(got, now)

    def test_a_renumbered_entry_whose_why_changed_since_goes_back_with_its_part(self):  # TD-523
        then, head = self.renumbered_parent()
        name = "ledger/TD-001.md"

        def changed(text):
            return text.replace("Which day?", "Which week?").replace("It is needed.", "It is still needed.")

        now = {**then, name: changed(then[name])}
        # the rebase follows the rename, so the branch's renumbered copy carries the new Why too
        got = self.put_back(then, {**head, "ledger/TD-020.md": changed(head["ledger/TD-020.md"])}, now, settled=[name])
        self.assert_gone_back(got, now)

    def test_a_copy_the_default_branch_added_is_not_read_as_that_entry_renumbered(self):  # TD-523
        then = {**self.THEN, "ledger/TD-001.md": entry("TD-001", gate=self.GATE)}
        self.declare(then)
        self.parted("TD-011")
        head = files(self.work)
        copy = then["ledger/TD-001.md"].replace("## TD-001:", "## TD-030:")
        added = {"ledger/TD-030.md": copy, "ledger/TD-031.md": entry("TD-031", gate="**Blocked by:** TD-030\n")}
        # a changed People line puts every group back, so a copy taken for TD-001 would have its name rewritten
        now = {**then, **added, "user_attention/README.md": BOARD.replace("Pat", "Pat, Robin, Sam")}
        self.put_back(then, head, now)
        for name, text in added.items():
            self.assertEqual(self.read(name), text)

    def test_a_rank_line_follows_its_renumbered_entry_back(self):
        then, head = self.renumbered_parent(**{"ledger/rank.yml": "TD-001: 100\n"})
        self.assertNotIn("TD-001", head["ledger/rank.yml"])
        name = "ledger/TD-001.md"
        self.put_back(then, head, {**then, name: then[name].replace("Which day?", "Which week?")})
        self.assertEqual(self.read("ledger/rank.yml"), then["ledger/rank.yml"])

    def test_a_renumbered_entry_the_default_branch_no_longer_has_goes_under_both_numbers(self):
        then, head = self.renumbered_parent()
        now = {k: v for k, v in then.items() if k != "ledger/TD-001.md"}
        now["user_attention/README.md"] = BOARD.replace("Pat", "Pat, Robin, Sam")
        self.put_back(then, head, now)
        after = files(self.work)
        for tid in ("TD-001", "TD-011", "TD-020"):
            self.assertNotIn(f"ledger/{tid}.md", after)

    def test_a_parent_that_cannot_be_told_for_a_renumbered_entry_is_never_removed(self):
        then, head = self.renumbered_parent()
        head["ledger/TD-020.md"] = head["ledger/TD-020.md"].replace("It is needed.", "Written again by hand.")
        now = {**then, "user_attention/README.md": BOARD.replace("Pat", "Pat, Robin, Sam")}
        lay(self.tmp / "then", then)
        lay(self.tmp / "now", now)
        lay(self.work, head)
        got = self.run_("take-board", "--put-back", "--ledger", "ledger", "--board", "user_attention", "--then",
                        str(self.tmp / "then"), "--now", str(self.tmp / "now"), "--moved-from", NEW, code=1)
        self.assertIn("TD-020 is in what goes back", got["refused"])
        self.assertEqual(files(self.work), head)

    def test_a_part_goes_back_where_the_entry_it_left_was_resolved_to_the_default_branchs_copy(self):
        self.declare(self.THEN)
        self.parted("TD-011")
        head = {**files(self.work), "ledger/TD-001.md": self.THEN["ledger/TD-001.md"]}
        got = self.put_back(self.THEN, head, self.THEN)
        self.assertEqual((got["differs"], got["entries"]), ([], ["TD-011"]))
        self.assertNotIn("ledger/TD-011.md", files(self.work))

    def test_a_part_stays_where_the_entry_it_left_is_as_the_move_wrote_it(self):
        self.declare(self.THEN)
        self.parted("TD-011")
        head = files(self.work)
        got = self.put_back(self.THEN, head, self.THEN)
        self.assertEqual((got["differs"], got["entries"], got["items"]), ([], [], []))
        self.assertEqual(self.read("ledger/TD-011.md"), head["ledger/TD-011.md"])

    def test_a_part_goes_back_with_the_entry_it_left_though_that_entry_no_longer_names_it(self):
        self.declare(self.THEN)
        self.parted("TD-011")
        gate = "**Ask:** Which day?\n" + self.GATE
        now = {**self.THEN, "ledger/TD-001.md": entry("TD-001", gate=gate)}
        # a conflict settled by hand: not the default branch's copy, and no line of the move's left
        head = {**files(self.work), "ledger/TD-001.md": entry("TD-001", gate=gate, more="\n**Context:** Kept.\n")}
        got = self.put_back(self.THEN, head, now, settled=["ledger/TD-001.md"])
        self.assertEqual(sorted(got["entries"]), ["TD-001", "TD-011"])
        self.assertNotIn("ledger/TD-011.md", files(self.work))

    def test_a_board_with_no_readme_is_unusable(self):
        self.declare(self.THEN)
        self.migrate("--board", "nowhere", "--id", "TD-011", code=2)


class Unreadable(Repo):
    def test_a_gate_the_old_commit_holds_that_is_read_as_none_is_compared_as_written(self):
        for item_ in ("decision (Pat) about the export", "decision Pat", "decision"):
            with self.subTest(item=item_):
                then = {**PutBack.THEN, "ledger/TD-002.md": entry("TD-002", gate=f"**Blocked by:** {item_}\n")}
                mended = {**PutBack.THEN, "ledger/TD-002.md": entry("TD-002", gate="**Blocked by:** decision (Pat)\n")}
                lay(self.work, mended)
                self.migrate("--moved-from", OLD)
                head = files(self.work)
                self.assertEqual(self.put_back(then, head, then)["differs"], [])
                got = self.put_back(then, head, mended)
                self.assertEqual(sorted((d["change"], d["what"]) for d in got["differs"]),
                                 [("added", "gate"), ("gone", "gate")])


class NoBoardThere(Repo):
    def test_a_board_missing_under_now_or_not_given_is_refused_and_nothing_is_written(self):
        head = self.move(PutBack.THEN, "TD-011")
        now = {k: v for k, v in PutBack.THEN.items() if k.startswith("ledger/")}
        lay(self.work, head)
        lay(self.tmp / "then", PutBack.THEN)
        lay(self.tmp / "now", now)
        argv = ["take-board", "--put-back", "--ledger", "ledger", "--then", str(self.tmp / "then"),
                "--now", str(self.tmp / "now"), "--moved-from", NEW]
        self.assertIn("no board directory", self.run_(*argv, "--board", "user_attention", code=2)["unusable"])
        self.assertIn("give --board", self.run_(*argv, code=2)["unusable"])
        self.assertEqual(files(self.work), head)

    def test_a_board_that_held_no_open_item_is_refused_when_not_given(self):
        then = {"ledger/README.md": README, "user_attention/README.md": BOARD}
        head = self.move(then)
        for held_then, held_now in ((then, then), ({"ledger/README.md": README}, then),
                                    (then, {"ledger/README.md": README})):
            lay(self.work, head)
            lay(self.tmp / "then", held_then)
            lay(self.tmp / "now", held_now)
            got = self.run_("take-board", "--put-back", "--ledger", "ledger", "--then", str(self.tmp / "then"),
                            "--now", str(self.tmp / "now"), "--moved-from", NEW, code=2)
            self.assertIn("the repo has a board", got["unusable"])
            self.assertEqual(files(self.work), head)

    def test_the_log_alone_says_the_move_took_items_from_a_board(self):  # TD-476
        head = self.move(PutBack.THEN, "TD-011")
        bare = {k: v for k, v in PutBack.THEN.items() if k.startswith("ledger/")}
        lay(self.tmp / "then", bare)
        lay(self.tmp / "now", bare)
        got = self.run_("take-board", "--put-back", "--ledger", "ledger", "--then", str(self.tmp / "then"),
                        "--now", str(self.tmp / "now"), "--moved-from", NEW, code=2)
        self.assertIn("the move took items from a board", got["unusable"])
        self.assertEqual(files(self.work), head)


class WrittenOnce(unittest.TestCase):
    """TD-476: what the move writes and what reads it back share one copy."""

    def count(self, words):
        package = Path(ledgerboard.__file__).parent
        return sum(p.read_text().count(words) for p in package.glob("*.py"))

    def test_the_log_lines_words(self):
        self.assertEqual(self.count("moved from board item " + '"'), 1)
        self.assertEqual(self.count(": moved from board item "), 0)

    def test_the_reading_of_the_entry_an_item_goes_by(self):
        self.assertEqual(self.count("for r in context_refs(item.context"), 1)


class Arguments(Repo):
    """What ``take-board`` and its ``--put-back`` refuse of their arguments and directories: exit 2, nothing written."""

    def setUp(self):
        super().setUp()
        self.head = self.move(PutBack.THEN, "TD-011")
        lay(self.tmp / "then", PutBack.THEN)
        lay(self.tmp / "now", PutBack.THEN)

    def unusable(self, *argv):
        why = self.run_("take-board", *argv, code=2)["unusable"]
        self.assertEqual(files(self.work), self.head)
        return why

    def back(self, *more, ledger_="ledger", board="user_attention"):
        return ("--put-back", "--ledger", ledger_, "--board", board, "--then", str(self.tmp / "then"),
                "--now", str(self.tmp / "now"), "--moved-from", NEW, *more)

    def test_then_and_now_each_hold_a_ledger_directory(self):
        for side in ("then", "now"):
            with self.subTest(side=side):
                lay(self.tmp / side, {"user_attention/README.md": BOARD})
                self.assertIn(f"{self.tmp / side / 'ledger'}: no ledger directory", self.unusable(*self.back()))
                lay(self.tmp / side, PutBack.THEN)

    def test_put_back_takes_the_ledger_and_board_as_relative_paths(self):
        for given in ({"ledger_": str(self.work / "ledger")}, {"board": str(self.work / "user_attention")}):
            with self.subTest(**given):
                self.assertIn("as a relative path", self.unusable(*self.back(**given)))

    def test_put_back_takes_neither_id_nor_own(self):
        for more in (("--id", "TD-012"), ("--own", "2026-01-05-00000001")):
            with self.subTest(given=more[0]):
                self.assertIn("neither --id nor --own", self.unusable(*self.back(*more)))

    def test_put_back_takes_then_now_and_moved_from_together(self):
        for left_out in ("--then", "--now", "--moved-from"):
            with self.subTest(left_out=left_out):
                argv = list(self.back())
                del argv[argv.index(left_out):argv.index(left_out) + 2]
                self.assertIn("--put-back takes", self.unusable(*argv))

    def test_a_plain_take_board_takes_none_of_put_backs(self):
        for more in (("--then", str(self.tmp / "then")), ("--now", str(self.tmp / "now")), ("--moved-from", NEW)):
            with self.subTest(given=more[0]):
                self.assertIn("go with --put-back",
                              self.unusable("--ledger", "ledger", "--board", "user_attention", *more))


class Before(Repo):
    def lay_(self, readme):
        lay(self.work, {"ledger/README.md": readme, "user_attention/README.md": BOARD,
                        "ledger/TD-001.md": entry("TD-001", gate="**Blocked by:** decision (Pat), decision (Robin)\n")})

    def test_take_board_refuses_with_no_moved_from_line(self):
        self.lay_("# Ledger\n\nLedgerboard: 4\n")
        self.assertIn("Moved from", self.take(code=1)["refused"])

    def test_take_board_refuses_while_migrate_body_has_something_to_do(self):
        self.lay_(f"# Ledger\n\nLedgerboard: 4\nMoved from: {OLD}\n")
        self.assertIn("migrate-body still has TD-001.md", self.take(code=1)["refused"])

    def test_take_board_refuses_while_a_not_yet_is_unwritten(self):
        said = ('\n**Log:**\n- 2026-01-02: gate added: decision (Pat)\n'
                '- 2026-01-05: kept waiting: decision (Pat) — by Pat; answer "Not yet"\n')
        ask = "\n**Ask:** Should it ship?\n\n**Answers:** Go (default) — I ship it | Hold: <why> — I wait\n"
        self.lay_(f"# Ledger\n\nLedgerboard: 4\nMoved from: {OLD}\n")
        (self.work / "ledger/TD-001.md").write_text(entry("TD-001", gate="**Blocked by:** decision (Pat)\n",
                                                          more=ask + said))
        before = files(self.work)
        self.assertIn("migrate-body still has TD-001.md", self.take(code=1)["refused"])
        self.assertEqual(files(self.work), before)

    def test_take_board_refuses_over_an_entry_migrate_body_refuses(self):
        self.lay_(f"# Ledger\n\nLedgerboard: 4\nMoved from: {OLD}\n")
        (self.work / "ledger/TD-001.md").write_text(entry("TD-001", more="\n```\nnever closed\n"))
        self.assertIn("fence-open", self.migrate(code=1)["refused"][0]["why"])
        before = files(self.work)
        self.assertIn("migrate-body still has TD-001.md", self.take(code=1)["refused"])
        self.assertEqual(files(self.work), before)

    def test_moved_from_takes_7_to_64_lower_case_hex_digits(self):
        for commit in ("0123abc", "f" * 64):
            self.assertIn(f"Moved from: {commit}\n", ledgerboard.write_moved_from("# Ledger\n", commit))
        for commit in ("0123ab", "f" * 65, "0123ABC", "0123abg", "0123abc ", "", None):
            with self.subTest(commit=commit), self.assertRaisesRegex(ledgerboard.Refused, "7 to 64 hex digits"):
                ledgerboard.write_moved_from("# Ledger\n", commit)

    def test_moved_from_is_written_below_4_and_left_alone_after(self):
        self.lay_("# Ledger\n\nLedgerboard: 2\n")
        self.assertEqual(self.migrate("--moved-from", OLD)["moved_from"], OLD)
        self.assertEqual(self.read("ledger/README.md"), f"# Ledger\n\nLedgerboard: 2\nMoved from: {OLD}\n")
        self.assertNotIn("moved_from", self.migrate("--moved-from", NEW))
        self.assertIn(OLD, self.read("ledger/README.md"))

    def test_moved_from_is_refused_once_the_ledger_declares_4(self):
        self.lay_("# Ledger\n\nLedgerboard: 4\n")
        self.run_("migrate-body", "--ledger", "ledger", "--moved-from", OLD, "--id", "TD-011", code=2)


if __name__ == "__main__":
    unittest.main()
