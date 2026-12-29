## The board as a directory (v3.0)

A v2 board is one file that every new item is written into at one place, so two changes that each add an item
conflict, and an item's identity is its text (*The item key*). **A v3 board is a directory** (by convention
`docs/user_attention/`) with one file per item, named by the item's id:

```
docs/user_attention/
  README.md                  # the opening prose, then the preamble lines: Ledgerboard: 3, People:, …
  2026-11-11-3f9a2c1d.md     # one open item
  archive/
    2026-11/
      2026-10-30-0b7e41aa.md # a closed item, filed under the month of its Closed: date
```

- **`README.md`** holds what a v2 board holds before its first item, and declares `Ledgerboard: 3` on a preamble
  line. Every line of it is preamble.
- **An open item** is a file `<id>.md` directly in the directory; **a closed one** is `archive/<YYYY-MM>/<id>.md`,
  `<YYYY-MM>` its `Closed:` date's month (`item_path(id, closed=None)`, `closed` that date). Any other file is not
  an item. That is where a writer files each; a reader also reads a file left outside `archive/` with a `Closed:`
  in its form as closed (*Reading a board* states when an item is closed; rule 15 names it). Closing an item moves its file in the same write; nothing else moves one, and none is deleted.
- **A closed item's links** (v4.0) name the same paths from `archive/<YYYY-MM>/` as they did from the board's
  directory: the move rewrites the item's relative links as the ledger writer's move rewrites an entry's
  (`relink()`, *The ledger writer*: inline links and images, `](path)` or `](<path>)` with any title, and reference
  definitions; a URL, an absolute path, a plain anchor and a link in a code span or a fenced block left), a link to
  the item's own file following it (`relink_item(text, frm, to)`, `frm` and `to` the item's paths in the
  directory, `item_path()`'s).
- **A link to a closed item** (v4.0) from another file is pointed at its archived path by the writer's close, as the
  ledger writer's move points a link to a moved entry: in the board's other Markdown files (`README.md`, the open
  items and those under `archive/<YYYY-MM>/`) and in the files the caller passes as `--also`, each rewritten by
  `relink()` with that one move, its anchor and title kept, in the same write. A file whose links do not change is
  not written. No file the caller did not pass is read outside the board. A consumer that judges a board's changes
  accepts a file that is what `relink()` makes of its base with the closed items' moves.
- **No sections and no stored view.** What needs the person, and in what order, is `needs_you()`'s; a person reads
  the board through `board.py show`.

**The item id** is `YYYY-MM-DD-<8 hex>`: the item's `Added` date, a hyphen, and eight lower-case hex digits
(`item_id(added, nonce)`, `added` a `YYYY-MM-DD` string and `nonce` a string, which raises `ValueError` for
anything that is no id, a date that is no day of the calendar among it).
`is_item_id(s)` says whether a string is an id: the shape, matched whole, and its date a day of the calendar, so
`2026-02-30-abcd1234` is none. `item_path(id, closed=None)` gives an item's path, `closed` its `Closed:` date as
`YYYY-MM-DD`, or None when it is open, and raises `ValueError` for an `id` that is no id, or for a `closed` that
is no day of the calendar in that form. `key_id(key)` is the first 8 lower-case hex digits of the SHA-256 of the
key's UTF-8 bytes. A v2 item's id is its line's date and `key_id()` of its key (*Reading a board*). The writer
draws the nonce at random and draws again for a name the directory or its archive holds; the module draws nothing.
No writers coordinate: two items added on one day share an id about once in four billion pairs, and two changes
that add one id conflict as two files at one path. An id never changes.

**The item file** is a small entry, in the grammar of *Ledger entries and their edits*:
- **The heading** is `## <text>`, the item's words (`BoardItem.words`): one line, any words, no field. Its first
  bold run is the item's bold head (*The bold head*).
- **The header block** is the `**Name:** value` lines from the first non-blank line after the heading (the
  writers leave one blank line there; a file with none still reads), up to the next blank line, read as an
  entry's are: a name compared by `field_key()`, which ignores case and reads `-`, `_` and any run of
  whitespace as one space; the spaces and tabs at a value's ends dropped; and the first of a name winning. A value
  is the whole line: it holds any words, a field's name among them. The fields, in the order the writers write
  them, each meaning what *The board* says:
  - `Kind` — `decide`, `act`, `look`, `watch` or `fyi`, read ignoring case; none is the kindless to-do;
  - `Added` — the date the item was added, its id's date;
  - `Session` — `<name>` or `<name> on <host>`, the v2 head; none for `n/a`, and none on a decided file
    (`decided_file()`, the v2 `(person)` head);
  - `Context` — what the item refers to, its refs read as a v2 Context's are; `none` for nothing;
  - `Parts` — a `decide`'s snapshot, `TD-15, TD-16`;
  - `Doer` — on an `act` only, who should do its step: `<repo>`, a repo whose last part does not end in `.`
    (*Appendix: grammar*, `doer-repo`), or `team <team>`, `<team>` a person's name; `Doer: team` alone names the
    repo `team`. `doer_value(value)` reads it as `("repo" | "team", name)`, or None outside that form,
    reading a run of spaces or tabs after `team` as one space (`item_file_problem()` faults that spelling);
  - `Scope` (v3.4) — on a `decide` only: one name, the kind of decision the item is, written by whoever raises it; a
    delegate may answer the item only under a grant naming it (*The board*, `Delegates:`);
  - `Due`, `Hide until` — a date each; a `Due` that is no day is reported as written (`bad_due`; an empty one as
    `""`, which a reader tests as present, `bad_due` not None), never silently undated; on an `fyi`, a `Due` is ignored, and flagged (`fyi_due`), as on a v2 line;
  - `Answers`, `Lifts` — as on a v2 line, without the final period;
  - `Decided` — `<date>[ by <person>] — <label>`: the date and who answered first, so the label runs to the line's
    end and holds any words; `<person>` is a name in the person grammar, as in a v2 `(by <person>)`, so a value
    whose text from `by ` to the first ` — ` is no person is outside the form. The label is never split on a
    trailing `(by …)`: the person is only the `by <person>` before ` — ` (`2026-11-12 — Go (by pat)` is decided
    `Go (by pat)`, by no one). `parse_decided_value(value)` reads it as `(label, date, by)`, or None outside that
    form, and `parse_item()` reads it into `decided` and `decided_by`, and a delegated value's delegate and scope
    into `decided_delegate` and `decided_scope`; the `Scope` field into `scope`; `parse_decided()` and
    `parse_decided_by()` read a v2 line's. Or, answered by a delegate, `<date> by <delegate> for <person> (<scope>) —
    <label>` (v3.4): `parse_decided_value()` returns the person as `by`, and `parse_decided_delegation(value)` the
    `(delegate, scope)`, None for an undelegated value. `item_file_problem()` faults a delegated value on an item
    with no `Scope`, with a scope other than the item's, whose delegate is its person, on a gate on another
    repo's entry, or on a gated Context that is not one entry and one gate. `item_record()` gains
    `scope`, `decided_delegate` and `decided_scope`;
  - `Closed` — `<date>` or `<date> — <why>`, read by `parse_closed_value(value)` as `(date, why)`, or None outside
    that form.

  `Answers` and `Lifts` values are read by `parse_answers_value(value)`: the answers split on each bar not after a
  `\`, `\|` read as a bar, each trimmed, an empty one dropped as on a v2 line (`Go | | No` offers `Go` and `No`)
  (`split_answer()` then reads an answer's label, mark and consequence).
  Each value reader reads the bare value the header line holds; the v2 readers (`parse_decided()`,
  `parse_answers()`, `parse_lifts()` and the rest) find a field on a v2 line and read nothing else.

  A line in the header block that is no field does not end it: it is in no field, every edit keeps it byte for
  byte, and `board_dir_problems()` names it. A value not in its form, for `Decided`, `Closed`, `Kind`, `Hide
  until`, `Parts`, `Doer` or `Scope`, is kept, and read as the field absent: no answer, no close, no kind (so a to-do,
  shown), not hidden, no parts, no doer, no scope; `board_dir_problems()` names it. A `Due` not in its form is
  reported, as *The board* says. A field on a kind that does not take it (`Parts` or `Lifts` off a `decide`, `Doer`
  off an `act`, `Scope` off a `decide`, `Answers` on a kind that takes none) is read as written, as a v2 line's is; `item_file_problem()` faults
  it and `board_dir_problems()` names it. A file is cut into lines at `\n` alone, a line's `\r` before it dropped,
  so no other line-break character ends a value. A field the reader does not
  know is kept: it is in `BoardItem.fields` (every header field as written, in its order), every edit keeps its
  line byte for byte, and `item_file_problem()` faults it. A later v3 minor that adds a field changes nothing an
  older v3 reader reads of the others; an older v3 gate faults an item carrying it.
- **The body** is the detail block (*The detail block*): the lines after the header block up to the Log, leading
  and trailing blank lines dropped (`BoardItem.detail`). No edit touches it.
- **The Log** is the body's last section, led `**Log:**`, one line per reply, `- YYYY-MM-DD: <name>: <words>`,
  oldest first. `<name>` holds no `:` and is at most 40 characters; `<words>` are not empty. A Log line in another
  shape is kept, and read as no reply.

`parse_item(text, path="")` reads one file as a `BoardItem`: its `id` from the path's name (`is_item_id()` of its
stem; None when it is not one), `path`, its `words` (the heading's text), its fields, each value through its reader above (`kind`,
`due`, `hide_until`, `parts`, `answers`, `default`, `consequences`, `lifts`, `decided` and `decided_by`),
`added` (a `datetime.date`, or None), `session` and `host`, `context`, `doer`, `closed` (`(date, why)`, the date a
`datetime.date` or None and the why a string or None, or None when open), `replies`, `detail`, `fields`, and `raw`,
the file's text as read; the dates are of `due`'s, `hide_until`'s and `decided`'s type, and a record writes each as
`YYYY-MM-DD`. `closed` is set from the path: under `archive/`, the `Closed:` value,
or `(None, None)` when there is none in its form; elsewhere, the `Closed:` value, or None. `item_record()` gives its
record (*Reading a board*).

**Reading a board** (`load_board(path, ls, read, *, since=None)`) gives a `Board`: `form`, `path`, `major`,
`preamble` (`README.md`'s text, or, for a board read from a file, the text before its first item), `items` (the
open items), `closed` (every closed item read, its archive's among them), each a `BoardItem` with its `id`, and
`problems`. `form` is `"dir"` for a board read from a directory (through a stub too), `"file"` for one read from a
file and its archive, and None for an empty `Board` read from nothing; how a board is read, ordered and judged
turns on its `form`, never its `major`. `path` is the path `load_board()` was given (the board file, the stub or
the directory; on an empty `Board`, the path that was missing).
- **A directory** is read as `README.md`, then each `<id>.md` directly in it, then each month under `archive/` and
  its files (*The board's order*, below, orders what it reads). A month is a directory directly under `archive/`
  named `YYYY-MM`, a real month; nothing else in the directory is read (rule 11). **An item is closed** when its file
  lies under `archive/`, or lies outside it and carries a `Closed:` in its form (rule 15); every other item is open.
  This is the one rule for a v3 board; every other statement of it points here. An
  archived file with no `Closed:` in its form is damaged (rule 9 below) and read as closed, with no date. An id
  held by two files is read once (rule 8): an archived copy wins over an open one, and of two archived copies the
  later month's.
- **The board's order:** `items` and `closed` are each in id order descending, newest first, on a `"dir"` board,
  and in line order on a `"file"` one (`closed` the board's closed lines, then its archive's), whatever `major`
  either declares. Every reader that lists items lists them so, and *What needs the person*'s ties fall back to it.
- **A board read from a file** is read with its archive beside it (`<stem>_archive.md`) by the v2 line reader as
  the last v2.x release has it (`parse_board()`), whatever fields it reads filling the `BoardItem` fields of the
  same name (its `context` read with its reply tails taken out, `reply_span()`, as the gate reads it), but for
  twins: an open line sharing its id with a closed line on the board or in its archive is closed, and the closed
  line is the item (v3.0; v2.x matched twins within one file, by `item_key()`). Two open lines of one id, or two
  closed ones, are both read, each an item with that id, and named in `problems` (rule 10); `to_close` names the id
  once, and a closer of the board closes every open line of it. An item read from a line has as its id the line's
  date, a hyphen, and `key_id()` of its key: `item_key()` of `- [ ] ` and the line's text after its tick (its
  indent, tick and the whitespace after the tick dropped), trimmed. So it reads with the id its split file gets, a
  closed line with its open twin's, and a consumer that persisted a hash of that key finds it in the id
  (`key_id()`, *The item id*). A line with no readable date has id None, which equals no id, None included: such a
  line is matched, for the twin rule and rule 10, by `item_key()` of its line (its indent kept, as v2.x matched
  twins) with the other undated lines, never with a dated line's id, and no by-id read or write names it
  (`to_close`, *The gate sweep*). Its `BoardItem` carries every field a v3 item does that the line holds, its words
  (`item_words()`: every piece of the line after its prefix outside the spans its fields and replies are read
  from, a field's span with the `.` ending it, joined by one space) as `words` and the line as `raw`; a closed
  line's `raw`, `closed`, `fields`, `words` and `context` are read from the `- [x]` line as written, its `Closed:`
  among them (*A closed item*), and a closed line with no readable `Closed:` date (one whose date is no day, one
  with no `Closed:`, or one whose `Closed:` holds no date, as `Closed: soon.`, which stays in its words) has
  `closed` `(None, None)`. The line's date, which gives its `added` and its id's date, is the date the line's text
  after its tick, trimmed, opens with, after at most one word of ASCII letters and whitespace
  (`^(?:[A-Za-z]+\s+)?(\d{4}-\d{2}-\d{2})\b`), when it is a day of the calendar; its kind is that word only when
  it is one of the five. The prefix is the tick, then an optional word of ASCII letters followed by a date, then an
  optional date, then an optional one head right after the date, of a form the format writes (`(n/a)`,
  `(person)`, or `(session` and whitespace up to the first `)`), then an optional ` — `
  (`^\s*-\s*\[[ xX]\]\s+(?:[A-Za-z]+\s+(?=\d{4}-\d{2}-\d{2}\b))?(?:\d{4}-\d{2}-\d{2}\b(?:\s*\((?:n/a|person|session\s[^)]*)\))?)?(?:\s*—\s)?`,
  case as written), so it ends where the date's head ends whether or not the word is a kind (`- [ ] Foo
  2026-11-11 (session x) — Ping.` has the words `Ping.`, the date 2026-11-11 and no kind); what a line's head does
  not match is words, from wherever the prefix stopped (`- [ ] 2026-11-11 (later) Ping sam.` has the words
  `(later) Ping sam.`). The prefix takes the whole head, to its first `)`; text in it after the session and host
  (`(session s-1 on host-a, branch x)`'s `, branch x`) is read into no field, the v2 reader giving a head's
  session and host only, so it is in neither `words` nor `fields`, and the split does not carry it. Every word of
  the line outside its head is in `words` or a field.
- **The stub**, a file that declares `Ledgerboard: 3`, or a newer major, and holds no item, is read as the
  directory beside it, its name without `.md`. Its own declaration is read too: the `Board`'s `major` is the
  greater of the stub's and `README.md`'s (on the empty `Board` of a stub whose directory is missing, the stub's),
  so a stub declaring a major newer than the module reads is refused as any newer major is (`version_problem()`),
  whatever `README.md` declares.
- **Which form**, in this order: `ls(path)` not None is a directory (`"dir"`); else `read(path)` a text is a stub
  (declaring 3 or newer and holding no items), a file declaring 3 or newer that holds items (rule 5, `"file"`), or
  a v2 file (`"file"`); else the path is missing (an empty `Board`). A missing `<stem>_archive.md` reads as an
  empty archive, as `load()` reads a missing archive; a stub whose directory's `README.md` declares 2 is read as
  rule 4 says, its `major` the stub's, the greater.
- **The caller does the I/O**, as for `load()`: `ls(path)` returns the names directly in the directory `path`,
  each subdirectory's name followed by `/` (v3.0; `load()` ignores those), or None when `path` is not a
  directory; `read(path)` returns a file's text, or None. Every path a `Board` names is relative to the board's
  directory.
- **`since`**, a `datetime.date` or None, leaves the archive's months before its month unlisted and unread, so
  `closed` holds only the months read; the month equal to `since`'s is read. It applies to a board read from a
  directory alone: a board read from a file ignores it, its archive being one file. It is for a reader of open
  items and recent closes; the sweep, `board_problems()`'s `old`, the verdicts and `split_board()` read a board
  whole. A read with `since` applies rule 8's archived-copy-wins only over the months it reads: an open item whose
  archived copy is in a month before `since`'s reads open, a limit of `since`, which is why it is for readers of
  open items and recent closes alone.
- **`major`** is what the preamble declares, else 2 for a file and 3 for a directory (through a stub, the greater
  of the stub's and `README.md`'s); a missing `path` gives an empty `Board` with `form` and `major` None and
  `path` the path given. A board read from a directory has its declaration read from every line of `README.md`
  outside HTML comments (`board_major(text)`), one read from a file from the lines above its first item
  (`board_major(text, file=True)`), 2 when the file declares none: a board's v1 and v2 are one format. The board's
  major is its own: `BOARD_MAJOR` (3) is the newest a module reads, and `version_problem(board)` names a `Board`
  whose `major` is newer; `version_problem(text)`, `format_major()` (whose "none means 1" stays the ledger's) and
  `FORMAT_MAJOR` stay the ledger's. `major` serves that check alone; what a reader does turns on `form`.
- **`problems`** and **`board_dir_problems(path, ls, read)`** never raise. Each rule below is marked `problems`
  (`Board.problems` lists it, as `(path, problem)`: what the read skipped or could not settle) or
  `board_dir_problems() only` (the read settled it, or never read the file). `board_dir_problems()`, which takes
  no `since` and reads the whole tree, names, as `(path, problem)`, every rule of both marks on a `"dir"` board,
  and gives `Board.problems` alone on a `"file"` one. Each rule names its finding once. Both lists are sorted by
  path (code-point order), then by the rule's number, then by line within the file. Only a board read from a
  directory raises rules 1–4, 7–9 and 11–16 (item files, `README.md`, archive months, header blocks); only one read
  from a file raises rules 5 and 10; only an empty `Board` raises rule 6. No rule is raised on both forms, so a v2
  line with no readable date raises nothing: it is read as v2 reads it, its `added` and `id` None.
  1. `problems`: a file `read()` gives None for: skipped, named under its path.
  2. `problems`: a file `parse_item()` reads as no item (its first non-blank line does not open `## `, or the next
     non-blank line is no header field, `**<Name>:** `): skipped, named under its path.
  3. `problems`: a `README.md` that is missing, or declares no major: `major` 3, named under `README.md`.
  4. `problems`: a `README.md` declaring 2: read as a directory, `form` `"dir"`, `major` 2 (through a stub,
     `major` the stub's, the greater: 3 for a stub declaring 3), named under `README.md`.
  5. `problems`: a file declaring `Ledgerboard: 3` or a newer major that holds items (it is no stub): read from
     the file, `form` `"file"`, `major` the file's (a newer one refused by `version_problem()`), named under its
     name.
  6. `problems`: a stub whose directory is missing: an empty `Board`, `form` None, `major` the stub's, named
     under the stub's name.
  7. `problems`: an item file with no `Added`, or one that is no day: read, its `added` None, named under its
     path.
  8. `problems`: one id in two files of a board read from a directory: read once, named once, under the path of
     the archived file that wins (the later month's of two archived copies).
  9. `problems`: a file under `archive/` with no `Closed:` in its form: read as closed, with no date, named under
     its path.
  10. `problems`: one id on two open lines, or on two closed lines, of a board read from a file: both lines read,
      the id named once, with both lines, under the board file's name when either line is on it, else the
      archive's; two undated lines are compared by their key, never by id.
  11. `board_dir_problems() only`: any entry the read does not take: a file directly in the directory, or in a
      month, whose name is not an id and `.md` (its stem failing `is_item_id()`; `README.md` aside); a
      subdirectory of the directory other than `archive/`; a file directly in `archive/`; a directory under
      `archive/` that is not a month; a directory in a month. Each is named once, under its own path (a
      directory's with its trailing `/`), and not read or descended into.
  12. `board_dir_problems() only`: a header-block line that is no field: kept, in no field.
  13. `board_dir_problems() only`: an `Added` that is a day but not the id's date.
  14. `board_dir_problems() only`: a `Decided` or `Closed` not in its form: read as no answer, or no close; a
      `Kind`, `Hide until`, `Parts`, `Doer` or `Scope` not in its form: read as the field absent, a `Kind` outside the five
      as a to-do, shown; a `Doer` that reads but is spelled with more than one space, or a tab, after `team`:
      read; a `Kind` in the wrong case: read as that kind; a `Due` on an `fyi`: read as `fyi_due`; a field its
      kind does not take (`Parts` or `Lifts` on any kind but `decide`, `Doer` on any kind but `act`, `Scope` on any
      kind but `decide`, `Answers` on a kind that takes none): read as written, as on a v2 line.
  15. `board_dir_problems() only`: a `Closed:` in its form on a file outside `archive/`: read as closed.
  16. `board_dir_problems() only`: an archived file in a month that is not its `Closed:` date's: read as closed.
- **The readers take the `Board`**: `needs_you()`, `covers()`, `sweep()`, `board_problems()` and the merge gate's
  verdicts; `board_people()`,
  `answered_by()`, `people_problems()`, `answered_by_problems()`, `board_delegates()` and `delegates_problems()`
  (v3.4) read its preamble, every line of `README.md`
  on a `"dir"` board and the lines above the first item on a `"file"` one, as `board.py`'s
  `who_answered(board, by)` does through `board_people()`; and a consumer calls
  `version_problem(board)` before it trusts the rest. `people_problems(board)` and
  `answered_by_problems(board)` of a `Board` give `(path, problem)` pairs, the path `README.md` for a board read
  from a directory and the basename of `Board.path` for one read from a file; a missing `People:` line is named
  under that path too. `board_problems()` raises `Refused` for a `board` read from a file (*The
  gate*). `item_record()` gives an item's record, of either major, with `text` the item's words and no `line`, and
  these keys (v3.0), every other key as before: `id`, a string
  `"YYYY-MM-DD-<8 hex>"`, or `null` for a v2 line with no readable date; `path`, a string, the file's path in the
  directory (`""` for a v2 item); `added`, `"YYYY-MM-DD"` or `null`; `context`, a string, a v2 line's Context without its
  final period, an item file's `Context` value as written (a final period kept: `item_file()` drops one from the
  context it is given and `item_file_problem()` faults none), or `null` for an item with none; `refs`, as before, the refs of `context` (*The board*,
  `Context:`), so a v2 item's never one read from a reply; `closed`, `{"date": "YYYY-MM-DD", "why": <string> |
  null}` (both `null` for an archived file with no `Closed:` in its form, and for a v2 closed line with no readable
  `Closed:` date: one whose date is no day, its `Closed` kept as written in its fields, or one with no `Closed:` at
  all, or one whose `Closed:` holds no date, that `Closed:` staying in its words), or `null` when the item is open;
  `decided`, as before, `{"text": <label>, "date": "YYYY-MM-DD"}` or `null`, `decided_by` beside it; and `doer`,
  `{"kind": "repo" | "team", "name": <string>, "text": <string>}` (`text` the value as written) or `null`.
- **Two reads of one board compared** (a v2 board and its split): records keyed by `id`, `path` and `line` left
  out; `covers()`, `to_close` and `lifts` as lists sorted by id; `needs_you()`'s rows by tie group (each run of
  one class and one `days`), each group as a set and the groups in order. So compared, a v2 board and its split
  read the same.

**Damage a hand edit or a merge can do** is what `board_dir_problems()` names (the rules under *Reading a
board*'s `problems`). The gate judges an item only when it is added, so a consumer calls `board_dir_problems()` on
the board it is about to merge, wherever it calls `v2_problems()` on the ledger.

**Migration** is `split_board(board, archive)`, for a v2 board only: the v3 files of a v2 board and its archive,
by their paths in the directory. **It refuses only where it cannot give an item an id or a month, or where the
read-back's records of the v2 item and its split file would differ** (data lost, or read differently). Every other
shape a v2 board holds and v2 reads is carried as v2 reads it and read alike by the v3 reader. A field not in its
form or on a kind that does not take it, a `Doer` spelled as the writer would not, a `Kind` in the wrong case and
a `Due` on an `fyi` are named by `board_dir_problems()` and listed by `split_board_notes()`, for the caller to fix
on the directory; any other shape (a `decide` with no `Answers`, a `look` whose answers are not the fixed pair, an
unreadable `Due`, reported as `due_error`) is carried silently, as a v2 board holds it, since the gate judges an
item only when it is added.
- Every line of one id across the board and the archive, with its detail block, is one item, closed when one of
  its lines is; it becomes `<id>.md`, or `archive/<YYYY-MM>/<id>.md` when closed, its id the v2 item's. Of twins,
  the closed line and its detail block give every field and the body. Its fields are what the v2 reader reads,
  each in the file's form: `Kind`, `Added` (the line's date), `Session` (none for `n/a` and `(person)`),
  `Context` (without its final period), `Parts`, `Doer` (as written; none for an empty value, whose words stay in
  the heading), `Due` (from the match v2 reads: `Due:` and a day when the first such is a day, else the first
  date-shaped `Due`, with or without its colon, an unreadable one as written), `Hide until`, `Answers`, `Lifts`,
  `Decided` (`<date>[ by <person>] — <label>`) and
  `Closed` (`<date>[ — <why>]`, the why the words after a ` — ` that follows the date, without its final period),
  from the closed line, and any other field the v2 reader reads, as the header field of the same name, whatever
  the item's kind. Its body is the detail block with its common
  indent removed; its replies are its Log. Its heading is `item_words()` of the line: every word the v2 reader
  reads as no field, no reply and no part of the prefix (the text, and any words a hand edit left outside the
  fields), in their order, verbatim but for runs of whitespace collapsed to one space, so no word of the line outside its head is lost (a
  head's text after its session and host, which no v2 reader reads, is not carried, and `split_board_notes()`
  names it, and a host's run-on as `host kept to its first word`) and no
  period is added or removed; a bold head stays in it as written.
- `README.md` is the board's text before its first item, with `Ledgerboard: 3` under its title (any
  `Ledgerboard:` line dropped) and without the `## ` heading nearest the first item (the one heading that opens the
  first item's section; any earlier `## ` heading stays), that heading's line going with the blank lines right
  after it. Its trailing blank lines go and it ends in one newline, so a board whose text before its first item is
  its title alone gives the title, a blank line and `Ledgerboard: 3`. With no `# ` title, `Ledgerboard: 3` is its first
  line, followed by one blank line when other text follows and alone with its newline when none does. Each relative link there gains `../`, since the file
  moves one directory down: the target of an inline link or image (`[t](target)`, `![t](target)`) and of a
  reference definition (`[label]: target`), when it starts with none of a scheme (`[A-Za-z][A-Za-z0-9+.-]*:`,
  `mailto:` among them), `#` and `/`, outside code spans and fenced code; inside `<…>` when the target is
  bracketed, a title after it kept, and a leading `./` becoming `../`. The archive's text before its first item
  is not carried, and `split_board_notes()` lists each of its non-blank lines but its `# ` title.
  Of twins, the open twin's detail block and line are not carried, and `split_board_notes()` names each that
  differs from the closed twin's.
- A line after the first item that is no item, no detail block's line and not blank (a `- (none)` placeholder, a
  note), on the board and then on the archive, is carried, in order, to the end of `README.md` after one blank line, with each `## ` heading after the
  first item that stands above a carried line; a heading with no carried line under it is dropped. A relative link
  in a carried line gains `../` by the rule above, the file having moved too. Nothing is
  lost, and `split_board_notes()` lists each carried line, since no item holds it (a paragraph a session set
  below an item after a blank line, which the v2 reader never read as that item's, among them), and what may
  describe the v2 board.
- It refuses a board that declares a major above 2 (`Ledgerboard: 3`, a stub's, among them); an item with no date, or a date that is no day of the
  calendar; a closed line with no readable
  `Closed:` date (no month to file it under: date it first); two open lines, or two closed lines, of one id; two
  items given one id; a carried line that is a `People:`, `Answered by:`, `Delegates:` (v3.4) or `Ledgerboard:`
  line, which a v2
  reader never read below the first item and `README.md` would read (move or delete it first); a `Due` v2 reads
  as unreadable that v3 would read otherwise: on any kind but `fyi`, a colonless `Due <day>.`, and on any kind
  the `Due` v2 reads lying inside another field's words or a reply's (fix it first; a date-shaped `Due` there that
  v2 does not read stays in those words); and a result that `load_board()`
  does not read back as the same items (open and closed, at one date, compared as *Reading a board* compares two
  reads) with the same `People:`, `Answered by:`, `Delegates:` and (v4.0) `Not answers:` (a relative link in one of those lines, moved one
  directory up, reads differently), or that `board_dir_problems()` flags under any rule but the one that names a field not in its form or
  on the wrong kind. A field on a kind that does not take it, a `Doer` spelled as the writer would not and a
  `Due` on an `fyi` are carried and named; an unreadable `Due` on any other kind is carried and reported as
  `due_error`, as on a v2 line, and named by no rule.
- `board_stub(title, name)` is what `board.py split` leaves at the v2 path: `# <title>`, a blank line,
  `Ledgerboard: 3`, a blank line, and `This board is the directory [<name>/](<name>/), one file per item
  (ledgerboard v3.0).` A v2.x reader that checks the version refuses it, a v2.x writer refuses it unread, and
  `load_board()` reads the directory through it.
- `split_board_notes(files, board, archive="")`, over `split_board()`'s files and the v2 texts they were split
  from, lists as `(path, line number, line, why)`, for the caller to warn about, nothing rewritten: the lines of
  that `README.md` which may still describe the v2 board (a line naming `user_attention.md`,
  `user_attention_archive.md`, `Needs the user` or `In-flight`, and a `Format:` line), then each non-blank line
  carried to that `README.md` from below the first item (a `## ` heading carried with it among them), at its line
  there, `why` `carried from the board's line <n>, below an item: no item holds it` (`the archive's` for one
  carried from the archive, `<n>` its line in that text), then each shape the split
  carried that `board_dir_problems()` names, at its field's line (the first header line of that field's name),
  then each item whose v2 line's head group held more than its session and host, at its `Session` line (with
  none, its heading): where the host's match is followed, after one closing backtick, by a space and words before
  the group's first `,` or `;` (its end, with none), `why` `host kept to its first word; not carried: <run-on>`,
  those words collapsed (v3.3); then, where text remains beyond the run-on, `why` `head text not carried:
  <text>`: the group's text less the session, the host's match with its closing backtick, and its run-on,
  collapsed and trimmed of `,`, `;` and spaces, which no file holds; text before the host stays in it.
  A line of the archive's own text is named at the path `(archive)` and its line in the archive, which `board.py split` gives as the archive's path; an open twin's note is at its file's heading,
  `open twin's detail not carried` or `open twin's line not carried` (a reply, a `Due`, a `Hide until` or a
  `Decided`, its answer, person or date, the closed line lacks or holds otherwise; a `Decided` with a date that is
  no day, or before or after a `Closed:` on the open line, among them).

