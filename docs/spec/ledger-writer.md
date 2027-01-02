## The ledger writer (v2.4)

`ledger.py`, beside the module and `board.py` in the `ledgerboard/` package, is the ledger writer over files:
an importable library (`Ledger.open(path)`, then `plan_new`, `plan_edit`, `plan_archive`, `plan_reopen`,
`plan_renumber`, `plan_lift`, `plan_split`, `plan_relink`, `plan_fmt`, `plan_migrate_body` (v3.3), each returning a `Plan`, and
`apply(plan)`; from v4.0 `plan_prefix`, `plan_take_board` and `plan_put_back` (*Moving a repo*), the writers of *Asking, stepping and answering* and those of *Closing by
hand and sending back to design*, too) and a command line (`python3 -m ledgerboard.ledger …`, a consumer's wrapper being the
command people run). It reads the files it is given, applies the module's edit, and writes the files back; it
never runs git, the network or anything of a consumer's. A report reads a v1 file or a v2 directory (*The
ledger as a directory*); a write takes a v2 directory, and a v1 file is refused (*split first*). Run as a command, it
writes its stdout and stderr as UTF-8 whatever the locale, as the board writer does (v4.0), a printed path the
bytes of the file it names.
- **the reports**, read-only: `--pickable` (the pick order, the blocked entries and the flags), `--list` (every
  entry the filters keep: `--where FIELD=VALUE`, its aliases `--type`, `--owner`, `--kind`, and `--pickable
  yes|no`), `--counts FIELD[,FIELD]`, `--fields`, `--summary` (the table a v2 ledger does not store) and
  `--check`. `--check` prints `check()`'s flags, and exits 1 when an error stands; with `--base <ledger>` (the
  ledger where the change started) it counts only what changed since, as `check()`'s `old` does, and adds an
  error for an archived entry the base holds and the ledger has lost (`archive-loss`; one back in the ledger is
  `archive-reopened`, ℹ) and for each entry file that differs from the base's and is not in canonical form
  (`not-canonical`);
- **`prefix NAME`** (v4.0, `plan_prefix`) writes the `Prefix:` line with `NAME` first and the names it had after it,
  and nothing else, never the version: it refuses a ledger that does not declare `Ledgerboard: 4`, naming the move to
  it, since that move is a change of its own, and a name that is none (*An entry's id*) or a line it cannot read.
  Naming the current one changes nothing. A new line goes below the `Ledgerboard:` line;
- **`new`** — one entry (`entry_text()`) at `<ledger>/TD-NNN.md`, its id `--id`'s, taken by the caller and written
  at three digits or more (`TD-3` as `TD-003`), refused when the ledger or its archive holds it. A flag per field
  (`--priority`, required, `--type`, `--added` (default today), `--owner`, `--kind`, `--status` (default `Open`),
  `--blocked-by`, `--part-of`, `--location` (the `**Location:**` body section, v2.7), `--field NAME=VALUE` for a
  repo's own (not `--field Location=…`, from v2.7: `--location`)), `--take` (the counter take's
  nonce, written as `Id take`), and `--why` (required), `--ask` (v3.1), `--fix` and `--done-when`, each from a
  file or `-` for stdin, at most one of them `-`, written in that order; an empty `--ask` is refused, and in a
  ledger whose `Fields:` declares `Ask` so is any `--ask` (the Ask is then `--field 'Ask=…'`). From v3.3 it also
  takes `--context FILE|-`, only with an Ask, `--ask` or (v4.0, TD-353) a non-empty `--field 'Ask=…'`: written as
  the `**Context:**` section right after the Ask section, or beside a header Ask where `edit` adds a section
  (*Edits*), so before the `**Location:**`; the refusal names the Ask the ledger takes, as `set`'s does. With `--by`, `--session` and `--words` (and optionally `--while`), all three or none, it writes the
  Log's `filed by` line and a `gate added` line per gate it is filed with;
- **`new --unnumbered`** (v4.0, `plan_new(led, None, …)`, a ledger at 4 alone) — the same entry with no number, at
  `<ledger>/unnumbered/<today>-<8 hex>.md` (*An entry with no number yet*), in place of `--id`; `--take` is refused,
  and `--nonce` gives the eight hex digits where the caller will not have them drawn. It takes `--step`,
  `--last-step` and `--question` as `new` does, and prints the file as its `id`. A title that reads as an id's
  heading is refused;
- **`number --give FILE TD-n [NONCE]`** (v4.0, `plan_number`, a ledger at 4 alone), `--give` once per file — the
  numbers given, **one write for every file**. `FILE` is the name under `unnumbered/` or a path ending in it, `TD-n`
  the id the caller took and `NONCE` that take's, written as `Id take`. Each file moves to `<ledger>/TD-n.md` headed
  `## TD-n: <title>`, its relative links rewritten for there and every link to it, in the ledger's files and
  `--also`'s, pointed at it. An id the ledger or its archive holds, or given twice, refuses the whole write. **A file
  that is gone is passed over**, its id unused, so a second caller writes nothing and exits 0. A flag the file had
  with no number never refuses it (`gate(renamed=)`): a file whose header the writer cannot render (a field twice, a
  first paragraph that is none), or which holds an `Id take` of its own, gets the take's `Id take` line as the first
  of the paragraph below its heading, in place of any there, and is otherwise left as written; a replaced one is a
  note. It prints `numbered` (`{file, id}` each) and `gone`. Taking
  the ids, git and the pull request are the caller's;
- **`set`, `note`, `edit`** — one edit of an open entry, or for `note` (v2.8) of an archived one too
  (`edit_entry()`): `set TD-n` takes `new`'s field flags (an
  empty value removes the field, but a `set` that lifts or reassigns keeps the `Blocked by`'s comments, *Lifting
  a gate*; not a non-empty `--location` or `--field Location=…`, from v2.7: `edit
  --section Location`; an empty one still removes the header field) and (v2.8) `--title "<title>"`, the heading's
  title, where `--title ""` is a usage error. From v4.0 `--due <date>` sets the `Due` header field, a day or empty
  (*A moved ledger*). From v3.1 `set` also takes `--ask FILE|-` (`plan_edit(…, ask=)`):
  the words of the entry's `Ask` section, written (replacing it or adding it) after the fields, in the same
  write, so a decision and its Ask arrive together. An entry cannot take a decision before its Ask
  (`ask-missing`) nor an Ask before its decision (*Edits*, `decision-missing`), so for an entry with no Ask,
  `--ask` is the one-write way it comes to wait on a person (a ledger that declares `Ask` uses `--field 'Ask=…'`
  beside the gate instead). `--ask` is refused when the `Blocked by` the write leaves names no decision, when
  its words are empty, with nothing else to set, on an entry holding a header `Ask`, and in a ledger whose
  `Fields:` declares `Ask` (there the Ask is that field, set beside the gate). From v3.3 `set` also takes
  `--context FILE|-` (`plan_edit(…, context=)`), the entry's `**Context:**` section, written after the Ask in
  the same write, and refused when empty or when the entry has no Ask; `edit --section Context` adds a missing
  one right after the Ask, where the entry has one. An Ask is the body section or (v4.0, TD-286) a header `Ask`,
  as in a ledger whose `Fields:` declares it, the one the entry holds or one `--field 'Ask=…'` sets in the same
  write; a Context beside a header Ask goes where `edit` adds a section (*Edits*). The refusal names the Ask the
  ledger takes: `--field Ask=…` where `Fields:` declares `Ask`, else `--ask`. `note TD-n "<words>"` appends a dated Log
  line, and `edit TD-n --section NAME --from FILE|-` replaces one section (or, v2.8, with `--remove` in place of
  `--from`, removes a misplaced one, or (v3.1) the `Ask`, or (v3.6) the `Answers`, `Lifts` or `Context`, of an entry
  with no decision; the ledger's `Fields:` names are passed as `declared_fields`). `note` (v2.8) also takes an archived
  entry whose Status is in the closed set, writing its file where it is in `archive/`, and refuses one whose Status is
  not (*The closed Status set*'s cure); `set` and `edit` take an archived entry only once reopened. From v2.5 `set` and
  `edit` pass the day (`--today`, default the UTC date) to `edit_entry()`, which dates a gate `set` adds and an Event
  section `edit` makes a new `host-log` wait;
- **the `set` route's gates** — a `set` whose `--blocked-by` drops a `decision (<p>)` the entry carries lifts it
  (`lift_gate()`) and needs `--by <person>`: the gate's person, with `--answer` (default `Go`) and at most one of
  `--board <repo>`, `--no-board-item`, `--shared-item`; or anyone, with `--override "<why>"`. One that swaps one
  decision for another reassigns it (`reassign_gate()`), with `--by` and `--why`. Who may run either (a session a
  person started) is the caller's to check; the writer records `by`. These flags on a `set` that drops no
  decision are a usage error. With `--delegate <name> --scope <name>` (v3.4), the lift's Log line names the
  delegation (`lift_gate(delegate=, scope=)`); both or neither, only with an explicit `--answer` on a lift (not
  an override or a reassign), else a usage error (exit 2). A `set` that drops a decision without `--by`, whether a
  lift, an override or a reassign, delegated or not, is refused (exit 1): that comes before the checks an override
  or a reassign makes of its flags, `--delegate` among them, and after both-or-neither and the explicit
  `--answer`. The writer reads no board: such a `set` is reviewed. In a ledger at 4 (v4.0) an override and a reassign
  are refused (*A moved ledger*);
- **`lift TD-n --gate "<gate>" --by <who>`** — one gate lifted (`lift_gate()`, *Lifting a gate*), its inputs one
  shape exactly: a decision with `--answer` and at most one board flag (with `--people P,…` and `--answered-by
  any`, anyone listed may answer); an event with `--answer` and `--people`, or with a host's `--evidence`; `until`
  with neither. The override and the reassign are `set`'s;
- **`split`** — a v1 ledger file (`--ledger`, default `docs/technical_debt.md`, `--archive` beside it) split into its
  v2 directory (`split()`), `--to DIR` (default `ledger/` beside the file, which must not exist, under no file): every file
  written, the v1 file and its archive removed and the rank file moved to `rank.yml`, as one write. Each file's
  relative links are rewritten for where it now lives, and a link into the v1 files, in the new files and in
  `--also`'s, points at the entry's file (an entry heading's anchor, `#td-21-…`) or the directory (no anchor);
  any other anchor into them is left and listed (`warnings`). The module's refusals stand (an archive's
  `## Summary`, say: move it first);
- **`relink FILE…`** — the same rewrite of the given files' links into the v1 files, for a v2 ledger already split
  (`--was`, the v1 file, default `technical_debt.md` beside the directory, its parent read through `..` as the
  board writer reads a board's, v4.0), for files the split did not see;
- **`archive TD-n --why "<words>"`** — an open entry archived (`edit_entry()`'s archived form, `archive_plan()`
  first) and its file moved to `archive/`: Resolved (`--pr N`, `--pointer P`, `--as-is`), `--superseded-by ID`
  (`TD-n` or `<repo>#TD-n`, followed to the end of its chain; each entry Blocked by it rewired to the successor
  in the same write) or `--dropped` (refused while an entry is Blocked by it). Refused while an open entry is
  still Part of it, and (v4.0) in a moved ledger while the entry carries a person's gate with no answer standing;
  a moved ledger's live checks that waited on it are gated in the same write (*A moved ledger*);
- **`reopen TD-n --why "<words>"`** — an archived entry reopened (`edit_entry()`'s reopened form) and its file moved
  back into the ledger;
- **`renumber TD-n --id TD-m`** — an open entry given the id the caller took (`--take`, its nonce, written as `Id
  take`): its file and heading, every entry's Blocked by, Part of, `**Covers:**` and Log `while` naming it, and
  its rank line, so a covered part stays covered under its new id (v4.0).
  Refused for an archived entry, for `TD-0`, for an id the ledger or its archive holds, and when an entry names
  the old id in its `Blocked by`, its `Part of`, its `**Covers:**` or a `filed by` Log line's `while` but
  `edit_entry()` refuses it
  (a header field given twice, say), so none of those is left naming the old id (v4.0). The lines that still name the old
  id in prose, in the ledger and in `--also`'s files, are listed (`mentions`) for the caller to judge; prose is
  never rewritten.

  A move (`archive`, `reopen`, `renumber`) writes the entry's new file and removes its old one, as one write. The
  moved file's relative links (inline, `](path)` or `](<path>)` with any title, and reference definitions,
  `[ref]: path`) are rewritten to name the same paths from its new directory (`relink()`, the module's from
  v4.0, which the board writer's close uses too, *The board as a directory*), its links to itself
  included, and every link to the file, in the ledger's other files and in `--also <file>…` (the caller's other
  files, which it found), is pointed at its new path. A title may hold its own closing character escaped by a
  backslash, and a footnote (`[^1]: words`) is no reference definition, its first word left. A URL, an absolute
  path, a plain anchor and a link in a code span or a fenced block are left, and paths are compared as text: a
  link that named no file before names none after. `archive`'s and `reopen`'s `--why` is required and not empty;
  `renumber` takes none.

  The code a move leaves is read as *Text a person reads* reads it: a fenced block by the module's fence line, to
  its closing line or the text's end, and a code span by its run of backticks, between two fenced blocks and never
  across one. An indented code block is prose, and a fence line in it opens nothing, but for a list item's: there a
  fence line opens and closes a block at any indent, and may open one on the item's own line (`` - ``` ``);
- **`fmt [TD-n …]`** — each entry named, else every entry open and archived, in canonical form (`canonical()`);
  an entry it refuses is reported with why and left alone. `--check` lists what would change and writes nothing;
  `--plan` (v3.6) prints the plan as every write does, `refused` listing `{path, why}`.
- **`migrate-body`** (v3.3) — every entry of the ledger and its archive rewritten so `check()` flags no
  `lead-form`, `glued-lead` or an `Ask`'s `field-lines` (a `Step`'s is mended by hand), keeping each section's text and order as v3 read them (from v4.0 this writer alone still reads
  a `lead-form` paragraph as the section its writer meant, so a ledger that meets v4.0 unmigrated is still cured): a lead
  with no colon gains one inside the bold (`**Done when** x` → `**Done when:** x`), but not every bold opening is a
  label (below); a glued lead gains a blank line above it, and an `Ask` of more than one line keeps its first paragraph
  joined to one line and moves the rest, as written, under a `**Context:**` lead after it (an entry that already has a
  `Context` section is refused; v4.0: one whose lead lies inside a comment is not counted, *The body's shape*). A glued
  lead's and an Ask's rewrite each add one section boundary, on purpose; every other section reads back the same, or the
  entry is refused and kept, as is one with `fence-open` and an Ask whose first paragraph holds a list or a fence, an
  Ask whose lead's line is empty, or one `_entry_parts()` or `canonical()` refuses; the rest are written as one write.
  The guard compares (section key, text after the lead) with that reading under the declared rewrites alone, on the raw
  body as the writers read it, a lead inside an HTML comment left as it is (an old-form one there is prose, v4.0); a
  respelling that changes a lead's key to another section's key, a name this format reads or a header name is refused
  (an Ask's first paragraph ending only at a blank line outside comment spans; every refusal only on an entry with a
  fault or a declared transform, a clean entry being already migrated, except an entry `_entry_parts()` refuses, which
  is always refused), as is a comment inside a label's bold run, an Ask that must be joined and holds a comment, a code
  span or a line that is not plain text, and an entry with two Asks (v3.6: one whose lead lies inside a comment is not
  counted, nor rewritten); the Context lead is written alone on its line, a blank line, then the rest byte for byte;
  only an entry with a declared rewrite is written or counted, in `canonical()` form. A label's respelling trims leading
  and trailing whitespace and one trailing `.` or `:` from the bold text, adds `:` inside it, and drops one `:` after
  it; a label with no name is refused. A second run changes nothing. Optional ids limit it to those entries. Leads are
  respelled first, then glued leads split, then the Ask; an indented or quoted Ask is refused. `--plan` prints the plan
  as every write does; `refused` lists `{path, why}`; exit 1 when it refuses any, or with `--check` when it would change
  any, as `fmt`.

  **Which bold openings are respelled** (v4.0). Nothing in the text says for certain which bold run is a label, so
  `migrate-body` respells a `lead-form` opening only where it looks like one, and refuses the entry otherwise, the
  refusal saying the hand fix: write `**Name:**` if it is a section, else open the paragraph with words or drop the
  bold. In this order:

  1. Every refusal above stands (a name this format reads that the label was not, as `**Why.**` and
     `**Tracker.**`, among them).
  2. **Refused:** a bold run whose closing `**` in fact opens another bold run, as `**Step 2 (90%, **14**
     tests).**`: something but whitespace follows the `**`, another `**` comes later in the paragraph, and before
     it is whitespace or an opening bracket (`(`, `[`, `{`), or punctuation with a letter or digit after it.
  3. **Respelled:** a bold run that ends in `.` or `:` (`**Name.** x`) or has a `:` right after it
     (`**Name**: x`); one alone in its paragraph, comments aside; and one whose name this format reads, is a header
     name or is one the ledger's `Fields:` line declares (`**Done when** x`).
  4. **Refused:** any other, one with text after it in its paragraph, on its line or a later one: `**12 open
     orders** wait.`, `**Why?** because.`, and a repo's own label with no punctuation (`**Related work** …`).

  A whole bold sentence ending in `.` or `:` (`**We shipped it.** Then we waited.`) has a label's shape and is
  respelled, so a migration's diff is still read.

**A gated write is refused** when the ledger after it has a `check()` error the ledger before it does not, both checked
against one `old`: the ledger text of `--base`, else of the ledger as it stands. So a fault already there never
blocks an unrelated write. Every ℹ the write brings, and `cross-repo`, is a note it prints, never a refusal, whether
it is on an entry the write changed or on another (v4.0): an `archive` that ends an entry's last blocker prints that
entry's `blockers-archived`. A flag the ledger before the write had is not printed again.
What the consumer judges beside it (the id against its counter, a wait written in prose, a blocker in a repo it
read) it judges on the `--plan`. Every write but `fmt`, `migrate-body`, `split`, `relink` and `take-board --put-back`
is gated; those five run no `gate()`. The first four take no `--base` (a usage error, exit 2). `take-board --put-back`
takes it, since `take-board` without `--put-back` is gated: it reads the ledger given, refusing one it cannot use as any
write does, and checks nothing against it.

A ledger write prints the paths it changed, or one JSON object with `--json` (`subject` is null: a ledger edit has
no commit subject of its own, so the caller names its commit). `--plan` prints the changes as JSON (each path and
its new text, `null` for a file removed) and writes nothing; every write takes it. A write of several files is both or neither, as the board writer's is. The caller
passes what lies outside the files: the id, who filed the entry, the date (`--today`, else the UTC clock: every
ledger date is the UTC date) and the state of other repos' entries — in-process the `resolve` callback, on the
command line `--resolved <file>`, a JSON object from `<repo>#TD-n` to `{"state": "open" | "archived" |
"unresolved", "status", "successor", "why"}`. An id the run needs that the file does not hold stops it, whatever
else it would say: exit 3 with `needs: <ids>` (`--json`: `needs`), nothing written; the caller resolves them and
runs it again. A file that declares a newer major is refused unread. Exit: 0 written (or nothing to change;
`--check`: no error stands), 1 refused, nothing written (`--check`: an error stands), 2 usage, or the ledger or an id
cannot be used as asked, 3 `needs`, 4 a write failed (every file restored). The board writer exits by the same table
(*The board writer*), so a code means one thing whichever writer ran, but for the 1 of three writes, **which may have
written**: `take-board` exits 1 while an item is listed, having moved the others (*Moving a repo*), and `fmt` and
`migrate-body` while they refuse an entry, having written the others (under `--check`, which writes nothing, where one
is refused or would change). A wrapper tells them apart by `--json`: a run refused whole prints `refused` and no
`paths`, one that ran prints `paths`. Under `--plan` `take-board` exits 0, its `listed` items in the plan.

### Asking, stepping and answering (v4.0)

In a moved ledger (*A moved ledger*) a person's gate, what is written with it and the person's answer are each
written in **one write to one entry**, and with it, in the same write, the entry's covered parts (below). Every writer
here is refused on a ledger below 4 and on an archived entry. The module holds each edit as a pure function of one entry's text and
the ledger's preamble (`ask_entry()`, `step_entry()`, `answer_entry()`, `applied_gate()`, `found_gate()`), and `ledger.py` the files
(`plan_ask`, `plan_step`, `plan_answer`, `plan_applied`, `plan_found`, `plan_new(question=…)`, `plan_new(step=…)`,
`plan_left_answer`). Words a writer is given are one line each, but for a section's.

**The two gate writers.** `ask TD-n --file FILE|-` writes `decision (<person>)`, `step TD-n (--step S |
--last-step S)` writes `step (<person>)`. The person is `--person`, else the one name of a `People:` that lists one;
a person `People:` does not list is refused. Each **writes its gate whole**: the sections `Ask`, `Step`,
`Last step`, `Context`, `Recommended`, `Caveats`, `Lifts` and `Answers` the entry held are taken off and the new
one's written, in that order, where the first of the old stood (else where `edit` adds a section); `Due`, `Scope`
and `Doer` are as given, and gone where not given. `**Covers:**` is written after `Caveats` where the question gives
it, stands through an `ask` that does not, and goes with a `step` (*A covered part's gate goes with the question*).

- **The question file** holds sections as an entry does, `**Ask:**` (required, the sentence on its lead's line),
  and optionally `**Context:**`, `**Recommended:**`, `**Caveats:**`, `**Covers:**`, `**Lifts:**` and
  `**Answers:**`; any other
  section, a second of one, or text before the first lead is refused. `ask` takes `--scope` and `--due`; answers
  that `entry_answers()` refuses are refused. In a ledger whose `Fields:` declares `Ask`, or on an entry holding a
  header `Ask`, the Ask is written to that field.
- **A step** takes `--context FILE|-`, `--due` and `--doer`, and `--look`, which writes `**Answers:** Works | Not
  right: <what>` and `**Lifts:** Works`.
- **Over a gate already there.** The same gate again is rewritten and logged `asked again: <gate>`. A gate of the
  other kind or of another person is refused, naming it, unless an answer other than **Not clear** (nor a
  `Not answers:` text) stands on it, whatever its state, or its person is no longer in `People:`: then the new gate
  takes its place, logged `gate applied: <old> — by <session>; replaced by <new>` (so `--session` is required)
  and then `gate added: <new>`. A gate the entry did not carry is logged `gate added`.
- **`Asks again`** stays as it is when the same gate is rewritten, but where an answer stands on it: then it is taken
  off, what is asked then following from the person's own words. A gate that replaces another starts without it.
- **`step --last-step`** prints what waits on the entry: the open entries `Blocked by` it, the entry it is `Part of`,
  and the open entries `Blocked by` that one (`waiting_on`).

**A stage's mark** (v4.2). `ask` takes `--mark <nonce>`, and `plan_ask()` and `ask_entry()` a `mark`: what a
consumer asking for a stage of its own tells its question by. The nonce is held to the rules of `ask_gate()`'s
(*Ledger entries and their edits*): one or more characters, no whitespace, encodes as UTF-8. With it the write ends
with the Log note `asked by the stage record: <nonce>`, right after the question's own Log line (`gate added:
<gate>`, or `asked again: <gate>` where the gate stands) and with its date; the bytes are those a `note` adds to
the plain write, save that a note in the Status stays there. A text that already holds that note is refused.
The covered parts' writes (*A covered part's gate goes with the question*) and `--release` are the plain
question's: a part takes no mark.
Without a mark the write is as above. `step`, `new` and `left-answer` take none.

**The person's answer** (`plan_answer`): `answer TD-n "<words>" --by <name>` takes the entry, the gate (`--gate`,
which may be left out where the entry carries one), the words and who gave them. `--by` defaults to the one name of
a `People:` that lists one; it is the gate's person, or under the ledger's `Answered by: any` anyone on `People:`,
and always a name `People:` lists. The words decide what is written, the first that fits:

| The words | What is written | After it |
|---|---|---|
| waiting-only (`Not yet`, `Keep waiting`), with `--until <date>` after today or none | `Asks again: <date>` (30 days from today with none); `kept waiting: <gate> — by <who>; answer "<words>"; asks again <date>` | `waiting` until then |
| a lifting answer: on a decision, one `Lifts:` lists (`Go` with no `Lifts:`) or `Lift the hold`; on a look, `Works`; on a step with no look, `Done` | the gate comes off, with `Due`, `Asks again`, `Doer` and `Scope`; `gate lifted: <gate> — by <who>; answer "<words>"` | pickable, or archived by a last step |
| any other | `Asks again` comes off; `answered: <gate> — by <who>; answer "<words>"` | a session's move |

**A note** (v4.4; `--note "<words>"`, in-process `note`) is the person's own words beside the answer, on any of the
three rows: `; note "<words>"` right after the answer's closing quote, before `; asks again <date>`. It decides
nothing: the row is picked, and the entry written, by the answer's words alone. Refused: a note that is empty, longer
than 500 characters, of more than one line or holding an HTML comment, and a note with `--delegate`. Refused too are
answer's words that hold `"; note "`, here and in every other write of a quoted answer in a moved ledger (`done`,
`lift`, `set`'s lift and `take-board`). A covered part's `gate lifted` line copies the covering entry's, note and all.

`--until` with any other answer is refused. **A last step's lifting answer archives the entry** in the same write,
`Resolved` with its `Fix` kept and `archived: Resolved — last step done — by <who>`, unless an open entry is still
`Part of` it, or the entry still carries another person's gate: then the gate comes off alone.

**A delegate's answer** (`--delegate <name>`) is written `by <delegate> for <person> (<scope>)`, the scope the
entry's `Scope:`, the delegate as the grant spells it. It answers a decision in the state `now` or `early` alone, by
one of the entry's own answers word for word (whitespace collapsed, in any case), and the answer then goes by the
table. Refused, the first that holds: the gate is a step (`not a decision`); an answer stands (`you
answered`); `Asks again` is after today (`waiting until <date>: the person said not yet`); what `delegate_problem()` names (*Edits*);
a waiting-only answer, a form, or words that are none of the entry's answers.

**`applied TD-n --why "…" --session <name>`** takes off a gate on which an answer stands, with its header fields,
logged `gate applied: <gate> — by <session>; <why>`. It is refused where none stands, or the one that stands is
**Not clear** or a `Not answers:` text.

**A step found done** (v4.0): `found TD-n --why "…" --session <name>` is what a session that has verified a step
was done runs, whoever did it and wherever. It takes off a `step` gate (`--gate` where the entry carries two) as
**Done** does, with its header fields, logged `gate found done: step (<person>) — by <session>; <why>`, in any state
of the gate, `waiting` among them, whatever its sentence says, and whether or not `People:` still lists its person. A
**last step** archives the entry in the same write as an answer's does, `archived: Resolved — last step found done —
by <session>`, unless an open entry is still `Part of` it or another person's gate is on it. It is **refused** on a
`decision`, the question being the person's alone; on a look (a step with `Answers:` or `Lifts:`), since whether it
is right is the person's to say; and where an answer other than **Not clear** (or a `Not answers:` text) stands,
which `applied` ends; and on a covered part, naming the entry that covers it. Its pull request is the one that does the step, or one of its own, and takes ordinary review,
which reads the evidence the why names; the writer reads none.

**`check-build TD-n --gate G --wrong W --by <host> --id TD-m`** (`plan_check_build`, TD-417) files the gate sweep's
entry about a gate a session has to see to (*A moved ledger's sweep*) and appends `check filed: <gate> — by <host>;
TD-m` to TD-n, in **one write** of the two files. `G` is an `until` or an `event` TD-n carries, `W` one of `broken`,
`impossible`, `waited` and `unwritten` (*A lift that could not be written*), and `--evidence` what was read. TD-m is `Kind: build`, `Priority: Medium`,
`Type: debt`, blocked by nothing, with `--owner` or the `Owner` most build entries have; `--take` is its `Id take`.
Refused on a ledger below 4, on a gate TD-n does not carry, while TD-n carries a person's gate, and while an entry
filed about that gate is still open.

#### A covered part's gate goes with the question

A covered part's gate (*A moved ledger*) is written, kept and taken off by the writes on the entry that covers it,
each in the one write, so it never outlives the question it waits on. `ledger.py`'s `ask`, `step`, `answer` and
`applied` read the open entries `Part of` the entry and write them with it; `covered_writes(before, ledger, after,
parts)` is the same as a pure function of the covering entry's text before and after, and the parts' texts.

| The write on the covering entry | Each covered part |
|---|---|
| `ask` with a `Covers` | gains the gate if it has none, logged `gate added: <gate>` |
| an answer that lifts, `Lift the hold` among them | the gate comes off, logged `gate lifted: <gate> — by <who>; answer "<words>"` as the covering entry's is; a part that has lost it or is archived is passed over |
| `Not yet`, any other answer | nothing is written: it goes on waiting on the question |
| `ask` again | stays covered; `--release TD-b` takes its gate off, logged `gate applied` |
| `applied`, or a `step` in the answered question's place | the gate comes off, logged `gate applied` |

A part's `gate applied` line names whose answer it was: `gate applied: decision (<person>) — by <session>; covered by
TD-n; <why>`, the why `applied`'s own, `replaced by step (<person>)`, or `the question was asked again without it`.
The part's `Due`, `Asks again`, `Doer` and `Scope` go with its gate as any gate's do.

- **A `Covers` is refused** (`ask`), naming the id, for one that is no open part of the entry, and, for a part not
  already covered, one with a `step`, another person's gate, or an answer standing on it, or whose own question
  covers parts (a covered part asks nothing).
- **`ask` again** keeps every covered part. A question file that gives no `**Covers:**` leaves the list as it is,
  less the parts released and those no longer covered. One that gives it must name every covered part it does not
  release; one that names a released part, or a `--release` of a part that is not covered, is refused. A question of
  another person's that takes an answered question's place (or that of a person `People:` no longer lists) takes the
  parts over: each logs `gate applied: <old> — by <session>; covered by TD-n; replaced by <new>` and `gate added:
  <new>`, and `--session` is required as it is for the covering entry.
- **A release follows the person's words alone.** `--release`, a `step` in the question's place and `applied` are
  refused, a covered part among them, where no answer stands on the covering gate, or only **Not clear** (or a `Not
  answers:` text), whether or not `People:` still lists the person. A release names its session (`--session`), which
  the part's line records.
- **The parts let go are printed** (`released` in `--json`), since a session can take one at once if nothing else
  blocks it. Where the question is over and a part has one left, `ask TD-b` asks it on that part after the write that
  let it go.
- **A second gate on the covering entry**, another person's, moves no part, standing first or second: the parts follow
  the gate they carry. An answer or an `applied` on that one takes it off them; on the other one, they stay as they
  are. Which gate a write took off, and by what, is read from the Log lines the write added.
- **A covered part takes no write of its own on the gate**: `answer`, `ask`, `step`, `applied`, `found`, `done`,
  `design`, `lift` or `set` dropping the decision, and every way of archiving it are refused, naming the entry that
  covers it. A part the person's words drop is let go first, then archived. An answer whose asker is gone is not
  written on a covered part but as an entry of its own. A `set` that moves a covered part out from under the entry
  (its `Part of`) is refused as a gate write is.
- **Nor does a write of one entry alone leave a part behind**: on the covering entry, a `lift` or `set` that would
  take off the gate its parts carry, and an `edit` of `Covers` that would drop a covered part, are refused, naming
  the parts. A gate the parts do not carry is lifted as any is.
- **Only `ask` on the covering entry covers a part**, since an answer that already stands was not given for it: an
  `edit` of `Covers` that adds an id is refused, whatever it names, and so is an `edit` or `set`, on the covering entry
  or the part, or an `ask` on the part, after which a part is covered that was not before. Each refusal says to use
  `ask`.
- **An entry with an open covered part is not archived**, as none with an open part is (*The ledger writer*'s
  `archive`): its parts are let go and archived first, so no gate is left to wait on a question that is gone.
- A new entry has no parts, so `new --question` refuses a `**Covers:**`, and an answer whose asker is gone is written
  without one.

**A new entry** (`new`) takes each writer's twin, its Log's `gate added` after any `filed by`:
- `new --last-step "…"` (with `--look`) files an entry that is only a step: it needs no `--fix`, `--done-when`,
  `--location`, `--owner` or `--kind`; `--priority` is `Medium` and `--type` `debt` unless given.
- `new --step "…"` files an entry with work left after the step, and is refused without `--fix` and `--done-when`.
- `new --question FILE|-` files an entry asking the file's question, and is refused without `--fix` and
  `--done-when`.

Each takes `--person`, and `--due`, `--context`, `--doer` or `--scope` as its writer does. A question or a step
alone needs the entry's `Why` as every `new` does.

**An answer whose asker is gone** (`left-answer`; in-process `plan_left_answer`, the home's) takes the entry the question was
about (or none), the person, the question, the answer's words and, as `answer` does, a note (`--note`), and writes the question already answered:
- **on that entry**, where it is open and carries no person's gate, or carries that person's `decision` with that
  Ask: the question is asked (where it is not yet), and `answered:` logged, or for a waiting-only answer `kept
  waiting` with `Asks again`. A lifting answer is logged `answered` and lifts nothing: a session takes it up.
- **else as an entry of its own** (about none, about one the ledger holds no entry of, another repo's among them,
  about an archived one, or about one that asks something else already), under
  the id the caller took: `Kind: build`; the `Owner` the caller gives, else the one most of the ledger's `build`
  entries have; `Priority: Medium`, `Type: debt`; its Fix *Do what the person answered: the answer is in the Log,
  and what it means is in the Answers*; its Done when *What the answer asks for is done, or it asks for nothing*.

  Either way, a question with answers and no `Lifts` is written with a `Lifts` of every answer but a form and a
  waiting-only label, a bar in a label written `\|` as in `Answers`, so an entry is pickable once one of those is
  given; and answers that still cannot be offered are left out, never the person's words. A question left with none,
  having had none or none that can be offered, is written with `Go | Not yet` and `Lifts: Go`, as a moved question
  is (*Moving a repo*).

**The endings `; no board item`, `; board <repo>` and `; shared board item left open` are written no more** in a
moved ledger: `lift` and `set` refuse `--board`, `--no-board-item` and `--shared-item` there. Old lines are still
read. In a moved ledger `set` also refuses to drop a `step`: it comes off by `answer`, with the person's words; by
`applied`, once their answer was acted on; or, a plain step, by `found`, once a session has verified it done.

### Closing by hand and sending back to design (v4.0)

The two presses that answer nothing (ShiftLead's design §4.4b, **Done…** and **Back to design…**) each write the
entry, in **one write**, with no session between. Both are refused on a ledger below 4 and on an archived entry. The
module holds each edit as a pure function (`done_entry()`, `design_entry()`), and `ledger.py` the files
(`plan_done`, `plan_design`; `done TD-n` and `design TD-n`). Whether a stage of a team takes the entry, and telling
its sessions and its pull request's reader, are the caller's.

**Who pressed** is one of two, and exactly one is given: `--by <name>`, a person on the ledger's `People:`, written as
the ledger spells them; or `--session <name>`, a person's own session, written `the person's session <name>`. Whether a
session is a person's own is the caller's to check.

**The words** (`--words`) are one line and optional. With none, each line below is written without them and the
separator before them; `design`'s pull request part, where `--pr` gives one, is written all the same.

**Either is refused on a covered part** (*A moved ledger*), naming the entry that covers it. Each names its entry by its id, so neither
is made on an entry with no number yet.

**`done TD-n`** archives the entry, `Resolved`, its `Fix` kept (as `--as-is`), and moves its file as `archive` does
(`--also` for the caller's other files):
- `**Resolved:** <date> — closed by <who> — <words>`, and the Log line `archived: Resolved — closed by <who> —
  <words>`;
- a `decision` on it goes with it (under `Answered by: owner` only the person it names presses), with `Due`, `Asks again` and `Scope`, logged before that line as `gate lifted:
  decision (<person>) — by <who>; answer "done — <words>"` (`answer "done"` with no words). Its other blockers stay in
  the header.

It is refused, beside what `archive` refuses (an open part among them):
- on an entry with a `step`, whose own **Done** answers it;
- for `--by`, on an entry with a `decision` of another person's, unless the ledger's `Answered by:` is `any`: closing
  it lifts that decision, so who may press is who may answer it (*The person's answer*). With two people's decisions
  on one entry, only `any` lets either press;
- for a person's session, on an entry with any gate of the person's, a retired item standing for a decision among
  them: the question is theirs to answer;
- where the words hold `#<digits>`, which a reader of the `Resolved` line would take for its pull request.

**`design TD-n`** sends the entry back to its design: `Kind: design-first`, `Owner: designer` and the Log line `sent
back to design — by <who>; <words>; open pull request #<n>`, the last part where `--pr <n>` gives the entry's open
pull request, which stays open. Everything else stays, its `Part of` and its other blockers among it. The entry it is
`Part of` gains the Log line `TD-n sent back to design — by <who>; <words>`, in the same write, open or archived; a
`Part of` that names no entry of this ledger gains none.

It takes an entry that waits on an entry that is still open, whatever its `Kind`: one `Blocked by` it, this ledger's
or another repo's (which `--resolved` answers, as for `archive`), or one `Part of` this entry. Open parts keep naming
it and stay open. It takes, too, a live check (`Kind: live-check`), and a pickable entry of `Kind: build` or none. It
is refused on any other: one that waits on a date or an event alone, one already at its design (`Kind: design-first`)
that nothing open holds, any other `Kind` that nothing open holds, and one with a gate of a person's on it. A ledger whose
`Fields:` gives `Kind` or `Owner` a vocabulary must list `design-first` and `designer`, or the write is refused as any
gated write is.

