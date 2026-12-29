## The board writer (v2.3)

`board.py`, beside the module in the `ledgerboard/` package, is the board and rank writer over files: an
importable library (`plan_add`, `plan_edit`, `plan_fmt`, `plan_split`, `plan_rank`, `plan_respace`, each returning a
`Plan`, `show`, and `apply(plan)`) and a command line (`python3 -m ledgerboard.board <action>`, a consumer's wrapper
being the command people run). It reads the files it is given, applies the module's edit, and writes the files
back; it never runs git, the network or anything of a consumer's. Run as a command, it writes its stdout and stderr
as UTF-8 whatever the locale (v4.0): a byte of an argument or a path that is not UTF-8 in the locale (Python holds it
as a surrogate) goes out on stdout as the byte it was, so a printed path names the file written, and on stderr as its
backslash escape; a closed stream is left closed. `main()` called in a process writes to that process's streams as
they are. Its actions:
- **`list`** — every open item's record (`item_record()`), read-only; its plain line `<id>`, a tab, the due tag
  (`due_tag()`'s words, `no due date` for an item with none), a tab and the item's words, `-` for `<id>` on a v2 item with no id; the board a directory, the
  stub, or a v2 file;
- **`show`** (v3.0) — the board for a person (`show_board(board, today, hidden=False)`): for each item
  `needs_you()` gives, in its order, the line `*<id> · <class>*`, then the item's file as read, its trailing `\r`
  and `\n` run cut to one `\n` (a v2 item's line and its detail block at the indent its file gives it), items
  separated by one blank line; with `--hidden`, the hidden open items after them, in the board's order (*Reading a
  board*), each `*<id> · hidden until <date>*` (`no id` for a v2 line with no readable date). Read-only; no file
  holds it;
- **`add`** — a new item (`item_file()`, any kind, its answers and detail block, `--hide-until`, `--doer`) at
  `<board>/<id>.md`, the id drawn at random (redrawn while the id is held — an item's in the board, or `<id>.md` or
  `archive/<YYYY-MM>/<id>.md` listed — at most 8 draws in all, the 8th held name refused, `<board>: no free id
  after 8 draws`, exit 1), or `--id`'s, refused when it is no id, its date is not the item's `Added`, or it is
  held (`<board>: <id> is held`). From v4.0, where the ledger beside the board (`--ledger`, else `ledger/`) is a
  moved one (*A moved ledger*), the board holds notes alone: `add` refuses any kind but `fyi`, and an `fyi` with
  `--due`, `--said` or `--decided`, before anything else of the item. With `--parts TD-a,TD-b` (v2.6), a decide's snapshot (`item_file(parts=)`): the
  option may be repeated, each value is split on `,` and each piece trimmed, and an empty piece is refused;
  `--parts` with `--decided` is refused, and so is `--ledger` without `--parts`. With `--doer <value>` (v2.8), an
  act's doer (`item_file(doer=)`); `--doer` with `--decided` is refused. With `--scope <name>` (v3.4), a
  decide's scope (`item_file(scope=)`); `--scope` with `--decided` is refused. Then the ledger is read (`--ledger <v2
  directory>`, default `ledger/` beside the board when it is a directory, its open and archived entries), and the
  write is refused, with every problem, when `parts_problems()` names any, or when no ledger is found. With
  `--said` and `--by`, a question already answered: its answer is the item's first reply, the Log line `-
  <today>: <by>: <said>`, refused as `reply` refuses (a `--by` holding `:` or of more than 40 characters, empty
  or blank words); `--said` is refused when it holds a character `str.splitlines()` splits on, checked before
  any collapse, and the rest of its whitespace, and `--by`'s, is collapsed as today. With `--decided`, an item
  the person decided elsewhere (`decided_file()`). The write is refused when `board_problems()` faults the item
  it adds. **The order** (v3.0): a usage error (exit 2); `--parts`, `--doer` or `--scope` with `--decided`, an empty
  `--parts` piece, a `--detail` that is no JSON object (exit 1); a bad `--today` (exit 2); `--ledger` without
  `--parts`, a `--decided` item given `--due`, `--kind`, `--detail`, `--session`, `--host`, `--said`,
  `--hide-until` or `--lift`, and on an item not `--decided` `--said` without `--by` or the reverse (exit 1); a
  board declaring a newer major; a write to no v3 board; `--id`'s, or the draw's; the item's own and `--said`'s;
  the ledger's; then `board_problems()`;
- **`snooze`, `due`, `done`, `decide`, `reply`** — the five edits (`edit_item()`) of the open item `--id` names,
  refused when no open item has it; a `snooze`'s or `due`'s `--to` that is not a YYYY-MM-DD date is refused naming
  `--to` (exit 2); `done --why` strips the why's trailing `.`, `?` and `!` before the edit
  (`edit_item()` collapses it); `done`, and a `decide` that closes the item, write its archived file, its
  relative links rewritten for there (`relink_item()`, v4.0, *The board as a directory*), and remove its open one
  as one write, and point each link to the item in the board's other files and in `--also <file>…`'s at the
  archived file (v4.0, *The board as a directory*). `--also` is a `done`'s or a `decide`'s; a file of the board
  given to it, or one that cannot be read, is a usage fault (exit 2), and a file the decide lift writes takes both
  changes, however `--also` spells its path; `reply` takes its `--by` from the caller;
- **an offered answer** (v4.0) — `decide`, on an item that has `Answers:`, refuses an answer that is neither one of
  its offered labels, compared as `Lifts:` are (whitespace collapsed, in any case), nor a fill of an offered form
  (*Edits*): `'<answer>' is none of the item's answers (<label> | …): give one of them, or pass --own-words when
  these are the answerer's own words`, exit 1, nothing written on the board or the ledger. **`--own-words`**
  (`plan_edit(own_words=True)`) says the answer is the answerer's own, the person's or a delegate's, a work order in
  their words, and writes it as any other. Accepted without it: `Keep waiting` and `Not yet`, offered or not; any
  answer on an item with no `Answers:`; and a text the board's `Not answers:` line declares. The refusal comes after
  the item edit's own and before the ledger half. `--own-words` is a `decide`'s alone; `add --decided` takes none,
  its words written as given;
- **who answered** (v2.3) — `decide`, and `add --decided`, write who gave the answer (`who_answered(board, by)`):
  on a board whose `People:` lists one name, `--by` defaults to it; on one that lists several, `--by` is
  required. A `--by` the list does not hold is refused, and one it holds is written as the list spells it. On a
  board with no `People:` line, `--by` is required and checked as a person's name only. A `People:` line the gate
  faults refuses every answer. The caller supplies the name of the person who answered; a commit's author is
  never one, since an agent commits under the person's name. With `--delegate <name>` (v3.4), a delegated answer:
  refused, before `who_answered()`, with `--board-only` (`--delegate writes its own ledger half, never
  --board-only`) and on any action but `decide` (`plan_edit()`'s `--delegate is a decide's`; the CLI refuses it
  first, a usage error, exit 2, `<action> does not take --delegate`); after it,
  `delegate_problem()`'s message for the first rule that fails, before the item edit and the ledger half. The
  answer is then written in the delegated form, the delegate as the grant spells it, its ledger half by the
  decide lift in the delegated Log form. `add --decided` takes no `--delegate`;
- **the decide lift** (v2.4) — a `decide` on an item whose Context names one bare `TD-n` and one gate writes the
  board and the ledger (`--ledger <v2 directory>`, default `ledger/` beside the board when it is a directory) as one write, both
  or neither: the entries `decide_lift()` changes, from their texts as they stand, each listed id the ledger's
  `archive/` holds passed in `archived` (as its heading spells it), never as a text (v2.6) (its `People:` and
  `Answered by:` checks, and the ledger writer's refusal, *The ledger writer*), and the item file `edit_item(…, "decide", label,
  by, today, close=closes(item, label, entries after))`, moved when it closes — so a lifting answer closes the item when nothing listed
  still carries the gate, a waiting-only one closes it and logs `kept waiting`, and a work order leaves it open.
  The board's date is the local clock's and the ledger's the UTC clock's, unless `--today` gives both. Without a
  ledger it is refused. **`--board-only`** writes the board half alone, `closes()` reading the ledger as it
  stands: the `set by=` route, whose `set` has lifted the gate already, so nothing is lifted twice. A lifting
  answer writes the item only when it closes it; while a listed entry still carries the gate (a part of a
  shared item, or a Context entry nothing has lifted) it writes nothing, exit 0, and reports `left_open`, those ids
  as the item spells them, in its order (v2.7). The item stays open and unanswered, still asking the person for the
  entries left, and the person's answer is the Log's `; shared board item left open` line. In every mode, `--json`
  and `--plan` among them, it prints `left open: <ids> still carry <gate>` on stderr, and `--plan`'s JSON carries
  `left_open` beside its empty `changes`. Any other answer writes as without it.
  An item whose Context names another repo's entry (`<repo>#TD-n`) is answered on the board alone, after the same
  `People:` and `Answered by:` checks, and closed per `closes()`. Where the Context names that entry and one gate, a
  lifting answer or a work order leaves it decided but open, the lift being a tool PR in that repo, and a
  waiting-only one closes it (`kept waiting`); with no one gate, it stays decided but open on any answer.
  `--ledger` and `--board-only` are refused there, since it has no ledger half here (TD-188): after `who_answered()`,
  which every `decide` runs before its ledger half, so a `--by` it refuses is refused as that, and before the checks
  of the gate's person against `People:` and of who answers under `Answered by:`.
  Any other item whose Context names a gate, but not exactly one entry and one gate, is answered on the board alone,
  closed per `closes()`: with exactly one gate, a waiting-only answer closes it and any other leaves it decided but
  open; with two or more, it stays decided but open on any answer. `--ledger` and `--board-only` on any item but a lift's
  are a refusal;
- **`fmt`** — `canonical_item_file()` of every open item file (each `*.md` file directly in the board's directory
  but `README.md`; archived files, other names and subdirectories untouched, and an `*.md` file whose name is no
  id reported as refused, its `id` the name less `.md`, why `not an item file name`): the files it rewrites, and
  each file it cannot, with why, reported and kept; exit 0 as today, a refused file included;
- **`split`** (v3.0) — a v2 board (`--board`, its archive `--archive`, default the board's name with
  `_archive.md` beside it, none if absent) split by `split_board()` into the directory beside it named the board's
  name without `.md`, which must not exist, the directory the stub then reads as: every file written, the v2 file
  replaced by `board_stub()` and its archive removed, as one write. It refuses, exit 1 and writing nothing, a
  board that does not exist, one of a major newer than 3, one already v3 (`already a v3 board`), a `--board` not
  ending `.md`, an `--archive` given that does not exist, what `split_board()` refuses, and an existing directory
  (`<dir>/ exists`). `split_board_notes()`'s lines are printed as warnings, `<path>:<line>: ⚠ <why>`, and, when
  `--archive` names another file and one of the default archive's name is beside the board, `<path>: ⚠ default
  archive left in place` (`warnings` in `--json`, each `{"path", "line", "text", "why"}`, the last with `line`
  null and `text` `""`, beside `files` and `removed`). It prints no subject;
- **`rank`** — `set_rank()` of the rank file (created when missing), `--set TD-n=<key>` and `--drop TD-n`,
  under `--action rank|join|prune`: a `prune` only drops; a `rank` or `join` sets at least one line and (v4.0)
  may drop others in the same write, which its subject does not name. `plan_rank()` works out no cards: that a
  dropped line's card is wholly archived is the caller's to check, as for a `prune`. A write whose sets change
  nothing writes nothing, its drops included, and one that only drops under `rank` or `join` is refused; or (v2.3) `--action respace --ledger <ledger> [--fixed <key>]… [--repo
  <name>]`, `respace()` of the rank file against that ledger (a file or a v2 directory), which sets and drops
  nothing itself.

A write to a v2 board is refused (*split first*); `list` and `show` read one (v3.0). A write needs a v3 board: a
missing board, a directory with no `README.md`, one whose `README.md` declares another major or none, and a v2
board are refused before anything is written, `<board>: not a v3 board: <why>`, the README's own `Ledgerboard:`
line read, never the stub's; a v2 board's reads `not a v3 board: a v2 board (split first: board.py split)`; `list` and `show` refuse only a missing board; `board.py` creates no board, and a
close whose archived file exists is refused (v3.0). `--id` is required by the five edits; `--hidden` is `show`'s;
`show` prints text only, so `--json` and `--plan` with it are usage errors (v3.0). Every action resolves a stub
as `load_board()` does: given the stub's path as `--board`, `add` and the five edits write into the directory
beside it (v3.0). `--board` is read as a normalised path, so a trailing `/` names the same board, and `ledger/`
beside it is the same directory (v3.0); the board's parent is read through `..`, so `--board .` from inside the
board's directory finds the same `ledger/` its full path does (v4.0).

Each write prints the commit subject the module gives (`subject()` with `append` for an add, the edit's,
`queue_subject()`; a board write's names the item's `id`) and the paths it changed, or one JSON object with
`--json`. `fmt` has no subject of its own, and a write that changes nothing (a rank line already so, a
`--board-only` answer left open, or (v4.0) any edit that leaves its item file unchanged byte for byte and has no
ledger half, such as a `due` or `snooze` to the date the item already carries) prints none, writing nothing; with `--json` its `subject` is null and its `paths`
empty, and an edit's `id` and `item_notes` are reported as for a write. `--plan` prints the changes as JSON (each path and its new text, null for a file removed) and writes
nothing. Every write that names an item reports its `id`. A decide lift also reports `entries` (the ids whose
files it changed) and `notes`. A write of several files, and of the files it removes, is both or neither (v3.0:
`done` and a closing `decide` remove the item's open file as they write its archived one, and `split` removes the v2 archive): each is written to a
temporary file beside it and renamed into place only when all are built, then each removal made, and a failed
step puts back the files already replaced or removed. `fmt`'s JSON is `{"fixed": [<id>…], "refused": [{"id",
"why"}]}`, and without `--json` it prints `<id>: kept: <why>` on stderr for each file it keeps. A refused write's
gate faults read `<board>: <path>: <problem>`, `<path>` relative to the board's directory. The caller passes what
lies outside the files: the date (`--today`, else the local clock), who replies or answered (`--by`), and the
tool and session the subject names (`--tool`, `--session`). A file that declares a newer major is refused
unread. Exit (v2.4), the ledger writer's table: 0 written (or nothing to change), 1 refused, 2 usage (a bad
`--today` or `--to` among it) or, for `decide` and `add --parts`, a ledger that cannot be used as asked,
4 a write failed (every file restored); it never exits 3, which is the ledger writer's `needs`.

From v2.4, a write that leaves an open item also reports that item's notes, as the write leaves it
(`item_notes()` at `--today`). The writes that do are `add`, `snooze`, `due`, `decide` and `reply`. With `--json`
or `--plan`, the notes are `item_notes`, `[{"id", "note"}]` (each names its item's id, where `item_record()`'s
`notes` is the record's own list of strings), always present and `[]` when there are none; a decide lift's
`notes` (above) is a different key and unchanged. Without either, each is printed on stderr as `<id>: ℹ <note>`.
A note never changes the exit code.

