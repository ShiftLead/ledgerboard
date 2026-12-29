## The ledger as a directory (v2)

A v1 ledger is one file that every filing edits in the same places — a summary row and a body, on
neighbouring lines for neighbouring ids — so concurrent filings conflict. **A v2 ledger is a
directory** (by convention `docs/ledger/`) with one file per entry, and no stored summary table:

```
docs/ledger/
  README.md        # the opening prose, then the preamble lines: Ledgerboard: 2 (or 4), Fields: …, Prefix: …
  TD-160.md        # one entry: its `## TD-160: title` heading to the end of its text
  rank.yml         # the rank file (rank_path() of the directory)
  archive/
    TD-121.md      # an archived entry: the same file, moved
  unnumbered/      # a moved ledger's entries with no number yet (v4.0, *An entry with no number yet*)
    2026-12-24-1a2b3c4d.md
```

- **An entry file** is named `TD-NNN.md`, the id spelled as its heading spells it (`TD-24.md`); the
  title lives only in the heading, so a retitle never renames a file. (From v4.0 the name may carry another prefix,
  `SL-161.md`: *An entry's id*.) An entry is a `<PREFIX>-<n>.md`
  file directly in the directory or in `archive/`; any other file there is not an entry.
- **`README.md`** holds what a v1 ledger holds before its first `## ` heading, and declares
  `Ledgerboard: 2`, or 4, on a preamble line (a `Prefix:` line needs 4).
- **Archiving** moves the file into `archive/` (with its Status edit). Open and archived stay two
  texts, so *every blocker is archived* is still a test of which text a heading is in.
- **The summary table is not stored**; a consumer prints one from the entries in pick order.
- **Reading** (`load(path, ls, read)`) gives the same two texts a v1 ledger and its archive give:
  `README.md`, then each entry file in id order (by number), joined by one blank line — the
  ledger's text without a table — and `archive/`'s entries the same way. Every parser reads those
  texts unchanged. Given a v1 file instead, `load()` reads it and its archive beside it
  (`<stem>_archive.md`, `archive_path()`), so one call reads either major.
- **The caller does the I/O.** `ls(path)` returns the names directly in the directory `path`: its
  files' names, and from v3.0 each subdirectory's name followed by `/`, which `load()` and `entry_path()` ignore
  (a v2.x caller's `ls` that lists files alone still reads a ledger); or None when `path` is not a directory; `read(path)` returns a file's
  text, or None when there is none, which reads as empty. Paths are joined with `/`. A file-system
  pair and a git pair (one `git ls-tree` and one `git cat-file --batch` at a revision) are the
  caller's; the module opens nothing, as everywhere else in it.
- **One entry** is `entry_path(path, tid, ls)`: the one file holding it, open before archived,
  matched by number (`TD-7` finds `TD-007.md`); None when there is none or `path` is a v1 file.
- **Damage a hand edit can do** is named by `v2_problems(path, ls, read)`, which a consumer calls
  beside `version_problem()`: an entry file that does not open with its one `## TD-NNN:` heading
  numbered as its name, one whose HTML comment is not closed in the file (it would hide the next
  entry once joined), and two files for one number across the ledger and its archive.
- **Migration** is `split(ledger, archive)`, for a v1 ledger only: the v2 files of a v1 pair. Each
  entry's text runs from its heading to the next `## ` heading outside an HTML comment, read as
  `entries()` reads comments, and is its file with trailing blank lines trimmed to one newline.
  `README.md` is the text before the ledger's first heading, with `Ledgerboard: 2` under its title,
  then the `## Summary` section's lines other than the table, as written (v2.4: blank lines kept, so a
  commented-out template there stays whole, a `|` line inside an HTML comment being no table row; of two
  blank lines around the table one kept, none leading or trailing), and a `---` that would follow the prose's own closing `---` with nothing between them, the
  pair that framed the table, is dropped. The archive's text before its first entry is dropped.
  `split()` refuses another `## ` section, an id twice, and a result that does not read back the same
  entries (compared by id), the same `Fields:` and version 2, or that `v2_problems()` flags.
  `split_notes(readme)` (v2.4) lists the lines of that `README.md` which may still describe the v1
  layout, as `(line number, line, why)`, for the caller to warn about and nothing rewritten: a line
  naming the summary table (`summary table`, `table below`, `the table`), and one holding a relative
  Markdown link or reference definition, which the move into the v2 directory breaks (a link to the v1
  archive file among them), and one naming a v1 file, `technical_debt.md` or `technical_debt_archive.md`,
  outside a link (in prose or a code span). It is best effort, for a warning: a line inside a fenced code block, a
  link inside a code span and an escaped one are skipped.

