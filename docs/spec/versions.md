## Versions

A ledger or board may declare its major version on a preamble line, `Ledgerboard: 1`; none means 1 for a ledger,
and 2 for a board file (v3.0: a board's v1 and v2 are one format). A ledger's majors are 1, 2 and, from v4.0, 4
(`FORMAT_MAJOR`), and a board's newest is 3 (`BOARD_MAJOR`): **no ledger declares 3**, which `version_problem()` and
`ids_held()` refuse, as releases before v4.0 did for its being newer than they read.
A v2 ledger declares it in its `README.md`, which `load()` puts first.
A v3 board declares it in its `README.md`, on any line outside an HTML comment (`board_major()`); a README that
declares none reads as 3, and is named (*Reading a board*).
A reader that meets a newer major than it knows reads nothing and says so (`version_problem()`, which a consumer calls before it trusts what it parsed — no parser calls it for you). A release of the module
is `v<major>.<minor>`: a minor release reads every file the major's earlier releases wrote.
**v1.3 reads one thing differently:** an answer whose own text held ` — ` was one answer before
v1.3 and is now a label and a consequence — `Keep — nothing changes` was the answer `Keep — nothing
changes` and is now the label `Keep`, so a `Decided:` written from the old answer no longer
equals a label; an answer ending in a bare ` —` (`B —`) was the label `B —` and is now `B`; and a
mark written mid-answer (`A (default) — x | B (default)`) now counts as a second mark. The item
key is unchanged for every line. A board that wrote such answers re-reads them; one with
no ` — ` inside an answer reads exactly as before.
**v2.0 adds the ledger as a directory** (above): `load()`, `entry_path()`, `split()`, `v2_problems()` and
`archive_path()`, and `rank_path()` of a directory. A v1 ledger reads exactly as before, through
`load()` too; the board is unchanged, and `Ledgerboard: 2` on a board means nothing new. A v1.x
module meets a v2 repo as a missing `docs/technical_debt.md`, never a wrong reading, so a repo
moves to a v2 ledger only once every reader of it runs v2.0.
**v2.1 adds `Part of`** (*The ledger*, above): the field, a parent unpicked while a part is open and
ordered after its parts, cards joined through it, and the checks on it. An older reader ignores the
field, so it reads a parent whose parts are no longer in its `Blocked by` as pickable: a ledger
writes `Part of` only once every reader of it runs v2.1. A ledger with no `Part of` reads as
before, except that a `Blocked by` cycle, which no earlier release named, is now flagged (ℹ when
standing).
**v2.2 adds `Escaped from`** to the format's own fields: in a ledger with a `Fields:` line it is no
longer an `undeclared-field` (an older reader flags it as one there), and a `Fields:` line that
declares it is ignored and flagged, as for the other own fields. `Id take` joins them the same way.
v2.2 also gives ledger entries writers (*Ledger entries and their edits*): the canonical form,
`canonical()`, `entry_text()` and `edit_entry()`, with the archived entry's form; and `check()`
gains `archive-open-parts`. It reads every file v2.1 read, as v2.1 did, and v2.1 reads every
entry it writes.
**v2.3 gives the board writers** (*Edits*, *The board*): `item_line()` writes every kind with its answers and detail block, `item_problem()`, `canonical_item()` and `board_problems()` say what the writers write, and `archive_closed()` and `archive_subject()` move closed items. Apart from `Hide until:`, `(by …)`, `Parts:` and `Lifts:` (below), the writers change nothing that is read: v2.2 reads every line they write, and a line without a `Hide until:` keys as before. `item_line()` now refuses a call it used to answer with a wrong line (a field name in its text or context, a host with no session, a name holding whitespace or `` ` , ; ) ``, a `today` that is not a date). It writes no `None` host, adds no period after text ending in `?`, `!` or several periods, and drops a context's own final period, so the line it writes for those inputs, and that line's key, differ from v2.2's. A line already on a board keeps its text and its key. v2.3 also ships the board writer, `board.py` (*The board writer*): the package's first file-level writer. It also adds `Hide until:` (*The board*): `snooze` writes it and leaves `Due:` alone, the new `due` edit moves `Due:`, `item_line(hide_until=)` writes it on a new item, `item_record()` gains `hide_until` and `hidden`, and `needs_you()` and `edit_action()` are new. v2.3 also notes a rank key longer than 64 characters and gives the rank its fourth write, `respace` (*The rank*), whose subject `queue: respace …` older readers do not read as `queue`. v2.3 also starts SPEC's grammar appendix (*Appendix: grammar*): the open item line, a person's name and the rank file in EBNF, informative, beside fixtures that are the authority; it changes nothing that is read. v2.3 also names the board's people and who answered (*The board*, *The board writer*): the `People:` preamble line and `board_people()`, `board_problems()`'s `People:` checks (`people_problems()`), and `Decided: <label> (by <person>) (D).`, which `decide`, `decided_line(by=)` and the writer's `--by` write. That is the first of v2.3's three changes to what is read: a `Decided:` written before v2.3 whose text happens to end in `(by <name>)`, `<name>` a person's name, now reads that ending as who answered (`Decided: Go (by Friday) (D).` reads the label `Go`, by `Friday`, who is on no `People:` list, so it fails safe), and its key is unchanged. v2.2 reads a v2.3 `(by …)` as part of the answer's text. A consumer's v2.3 vendor PR shows that none of its boards holds such a line. The second: two fields are added for v2.4's lifts, read, ordered and keyed a release ahead (*The board*): `Parts:`, on a `decide` after its Context, and `Lifts:`, after its Answers. A `Context:` now ends at a ` Parts:` or ` Lifts:` as it does at ` Due:`, so a line that held that prose in its Context before v2.3 reads a shorter Context and fewer refs; and the answers end at a ` Lifts:` that starts a sentence, so a line whose last answer held one reads it apart. v2.2 reads a `Parts:`'s ids as Context refs and a `Lifts:` as part of the last answer, so a consumer writes them only once every reader of its board runs v2.3. The third is `Hide until:`: it is read as a field, a `Context:` ends at a ` Hide until:` as it does at ` Due:`, and the item key strips a `Hide until: D` (*The item key*). So a line that already held the prose `Hide until:` in its Context before v2.3 reads a shorter Context, and one that held `Hide until: D` is keyed without it; no other line's Context or key changes for it. v2.2 reads a `Hide until:` as text (on an item with no `Due:`, as part of its Context), so it shows a hidden item and leaves the field in the item key: a consumer writes the field only once every reader of its board runs v2.3.
**v2.4 adds the Log** (*Ledger entries and their edits*): an entry's dated history as its body's last
section, the writers' fixed line shapes and their reserved prefixes, `log_line()`, `log_lines()`,
`log_problems()` and `check()`'s `log-not-last` and `log-line`, `gate_age()`, `status_notes_to_log()`,
and `entry_text(filed=)`. `note`, `archive` and `reopen` now write the Log and leave the Status a word
and a date: they no longer append to it, and each first lifts the notes already there. Every ledger
date is the UTC date, and the entry writers refuse a naive datetime. Pickability and every field read as before:
v2.3 reads the Log as a body section like any other, and reads the shorter Status as before.
v2.4 also tightens `<repo>` (*The ledger*): an id or ref whose repo is non-ASCII, holds `.` or `..` as
a component, starts a component with `-`, or is a URL is no longer read as another repo's id (it is
an unreadable `Blocked by` item, which keeps the block, and no ref in a Context), while a repo of
three or more components now is. A `<repo>#TD-n` is read only after the characters *The ledger* lists
(a bare `TD-n` still is anywhere but after `#`). `origin_key()`, `origin_path()` and `ref_key()` are new, and a repo's case
no longer makes two refs of one.
v2.4 also gives `Blocked by` its gates (*The ledger*): `until YYYY-MM-DD` and `event (<name>)` beside
`decision (<person>)`, read by `parse_gates()`, and `pickable()` and `check()` now take `today`, the UTC
date, as a required keyword, so each consumer's vendor PR fixes its callers. What changes in what is
read: an `until` whose date today has reached and an `event` were unreadable items and are now gates,
the first lifted by its date; a `decision (<who>)` whose `<who>` is not a person's name (`decision (the
owner)`) is now an unreadable item, and a `decision (designer)` and `hold` are retired items — each still
keeps the block; a decision followed by a comma no longer makes what follows unreadable, but reads it
as the next item; a `decision (…)` that does not open its item (`TD-3 decision (pat)`) is no longer
found inside it, so the item is unreadable and names no holder; and a gate's words are separated by
spaces and tabs only (a no-break space before the `(` makes the item unreadable). Each still keeps the block. `parse_blocked()` keeps its three lists, the third now every item that is neither an
id nor a decision, gates included, so a caller that reads it as before keeps every block. `check()`
gains `priority`, `ask-missing`, `gate-repeated`, `until-past` and `retired`, and the record
`parts_gates`. `new` logs a `gate added` line for every gate, not only decisions, and `new` and `set`
write `Blocked by` in its order and refuse the old form. v2.3 reads every `Blocked by` v2.4 writes, and
an `until` or `event` there as an unreadable item that keeps the block.
v2.4 also adds Event sections (*Events*): `parse_check()`, `parse_event_section()`, `event_sections()`,
`event_problems()`, `CHECK_TYPES` and `CHECK_OUTCOMES`, and `check()`'s `event-section`, `event-check` and
`event-ungated`. Nothing they read was read before: v2.3 reads an Event section as a body section like any
other.
v2.4 also reads an archived blocker's Status (*Superseded and dropped*): a blocker archived `Superseded`
releases its dependents only when its chain ends in a Resolved entry, and one archived `Dropped` or with a
Status word v2.4 does not know keeps them blocked, where v2.3 released every one; `check()` gains
`blocker-superseded`, `blocker-dropped`, `blocker-unknown-status`, `cross-superseded`, `cross-dropped` and
`cross-unknown-status`, and a resolver's answer may carry `status` and `successor`. `archive_plan()` and
`dependents()` are new; `edit_entry`'s `archive` writes `Dropped` and a successor in another repo, and
`rename_ref` keeps one copy of an id. A v2.3 reader releases what v2.4 keeps blocked, so a consumer archives
an entry Superseded or Dropped only once every reader of its ledger runs v2.4. A later minor may add a Status
word, done or not, and v2.4 holds the dependents of an entry archived with it until it is read by a release
that knows the word. A consumer writes such a word only once every reader of its ledger runs v2.4 or later,
since v2.3 releases on any word. An archived Status that opens with prose holds its dependents under v2.4
where v2.3 released them, and `check()` names each. On an entry an edit changes, `blocker-unknown-status` is
an error.
v2.4 also defines the counter (*The next id*): `ids_held()`, `next_id()`, `parse_take()` and `judge_takes()` are
new; nothing a reader reads changes.
v2.4 also lifts gates (*Lifting a gate*, *The board*): `lift_gate()`, `reassign_gate()`, `reassigns()`,
`decide_lift()`, `closes()`, `waiting_only()`, `parse_closed_items()`, `answered_by()` and
`answered_by_problems()` are new, `edit_line`'s `decide` takes `close`, and `check()` gains
`gate-reassigned-often`. One verdict changes: `item_problem()` faults a `Lifts:` naming a waiting-only answer,
which v2.3 passed, and `item_line()` refuses one. A v2.3 reader reads an `Answered by:` line as a preamble line it
keeps, and a closed item as before.
v2.4 also decides the gate sweep (*The board*, *The gate sweep*): `covers()` and `sweep()` are new; nothing a reader
reads changes.
v2.4 also gives the merge gate its verdicts (*The merge gate's verdicts*): `tripwire()`, `lift_pr_verdict()`,
`uncovered_decisions()` and `migrate_subject()` are new, with the tree paths they read. `subject_kind()` names the
migrate commit's subject `migrate`, where v2.3 named it nothing; nothing else a reader reads changes.
v2.4's board writer writes the decide lift (*The board writer*): `decide` on an item naming one entry and one gate
writes the ledger too and closes the item per `closes()`, where v2.3's wrote the board alone and closed nothing;
`--board-only` keeps the board half alone. v2.4 also ships the ledger writer, `ledger.py` (*The ledger writer*): its reports, `new`, `set`, `note`, `edit`,
`fmt`, `archive`, `reopen`, `renumber`, `lift`, `split` and `relink`, and `set`'s gate routes; nothing a reader
reads changes. The board writer's write of several files
also removes files, both or neither, for the ledger writer's moves; no board action removes one.
v2.4's board writer exits by the ledger writer's table (*The board writer*): a refusal is 1 where v2.3 gave 3, a
failed write 4 where v2.3 gave 1, and a bad `--today`, and a `decide` whose ledger cannot be used as asked, exit 2;
it no longer exits 3. A consumer's wrapper
that read v2.3's codes checks them in its v2.4 vendor PR.
**v2.4 changes what `split()` writes** (*The ledger as a directory*): a `## Summary` section's blank lines are kept
and the `---` pair its table's removal leaves empty becomes one, so a v1 ledger split by v2.4 gets a different
`README.md` from one split by v2.3; a README already written is not touched, and every v2 file reads as before.
`split_notes()` is new.

**v2.4 adds notes on a hide** (*The board*, *The board writer*): `item_notes()` is new, `item_record()` gains
`notes`, and `board.py`'s writes that leave an open line report them. Nothing is read differently: every line reads
and keys as in v2.3, and a v2.3 reader of `item_record()` by key ignores the new one.

**v2.5 stamps the fixtures with their release:** `fixtures/MANIFEST` names the release and lists the sha256 of
every other file in the set, so a copy of the set proves which release it is, as each package file's first
line does, and an implementation of release `x.y` runs the set stamped `x.y`. Its first line is `# ledgerboard
v<x.y> fixtures`. Each later line is `<sha256>  <path>` (64 lower-case hex digits and two spaces, as
`sha256sum` writes), one per regular file under `fixtures/` but the manifest itself and any file under a
`__pycache__` directory, the path relative to `fixtures/` with `/` between its parts, the lines sorted by the
paths' UTF-8 bytes, every line ending in LF. The hash is of the file's bytes as stored. A case names no
release of its own: the set's release is the one whose module wrote every expected output in it. A release
stamps the manifest when it stamps the package; between releases it is left as it is, and only a release's is
checked (`fixtures/run.py --check-header`). A set from before v2.5 carries no manifest (v2.4 was tagged before the manifest landed); its release is its
tag's. Nothing a reader reads changes.

**v2.5 adds the `host-log` check** (*Events*) **and *Host-log checks***: `CHECK_TYPES` gains it, `parse_check()`
reads it, `gate_added()` is new, `check()` gains `event-undated`, and the module gains `first_instant` and
`count_host_log`; the reader, and its configuration, are agent-cadence's `hostlog.py`. `set` now takes `today` and
logs `gate added` for each gate it adds, and **refuses a `set` that adds a gate without `today`**, which v2.4
accepted; `edit` takes `today` too, dates a changed `host-log` check with a `gate added` line, and refuses that
case without it: a consumer's caller of `edit_entry(…, "set" | "edit", …)` that can add a gate or change a check
passes `today` in its vendor PR (`ledger.py set` and `edit` do). A `set` or `edit` that dates no gate is
unchanged, with no `today` or a valid one. The unknown-type message now lists `host-log`. An older reader reads
a `host-log` check as an unknown type (`event-check`, an error on an edit), and its gate still holds, so a
consumer writes one only once every reader and host of its ledger runs v2.5, and once a host that declares its
repo sweeps it: a gate no host answers waits silently. v2.4 reads the new Log lines as it reads `new`'s.

**v2.5 fixes v2.4's `check()` raising** (TD-049) `Refused` on an entry with a `decision` gate whose header block
the edits refuse (a field below it, a repeated field, a line that is not a field): `check()` reads on, as it
does for every entry `entries()` reads, and a field below the header block keeps its ℹ `below-header`.

**v2.6 answers a parent's item whose part was archived** (*The decide lift*): `decide_lift()` gains
`archived=()`, and `board.py decide` and `lift_pr_verdict()` pass the archive's ids in it, so such a part is
skipped and logged where v2.4 refused the answer (the writer) or judged the part by its Status (the verdict). A
caller that passes no `archived` gets v2.4's result.

**v2.6 gives `Parts:` its writer** (*Edits*, *The board writer*): `item_line(parts=)`, `parts_problems()` and
`board.py add --parts`. Nothing read changes:
v2.3, v2.4 and v2.5 read every line it writes, and no key moves.

**v2.7 makes a new `Waits` line an error** (*Retired words*): `check()` with the ledger before an edit grades
the retired field ⚠ on an entry whose `Waits` line the edit added or changed, where v2.4 to v2.6 noted it ℹ.
Nothing read changes, and a ledger whose `Waits` lines no edit touches checks as before.

**v2.7 stops the sweep re-asking a lifting answer closed with no lift** (*The gate sweep*): within `reask_days`,
once per answer, an `act` says the lift is owed, in place of `Go | Not yet`, and closes once nothing is owed. A
gate lifted and re-added (its Log says so) is asked at once, as before.

**v2.7 closes the Status set and ships `migrate`** (*The closed Status set*; *Migrating to v2.7*, removed in v3.0): a Status
outside `Open`, `Resolved D`, `Superseded D by <id>` and `Dropped D`, or in the wrong place, is an error on every
entry of a v2 ledger, where v2.4 to v2.6 noted a retired open word ℹ and read the rest; `migrate_entry()` and
`ledger.py migrate` map the old forms. The header order loses `Waits` and `Location`, a header `Location` is
retired, and `new` writes `Location` in the body. A v2.6 reader reads every entry v2.7 writes (the four forms
were already its own; a body `**Location:**` was already a section), though its `canonical()` would place a
`Waits` or a header `Location` back in its own order, so a consumer vendors v2.7 before it formats a ledger v2.7
wrote. A repo takes v2.7 in one PR that vendors it and runs `migrate`. `migrate` stays through v2.x and goes in
v3.0, whose precondition is that, with the last v2.x, `migrate --plan` shows no entry with changes or stops in every
ledger whose repo vendors v3.0 when it is cut (v2.8: its rules cover every old form, open and archived). A ledger whose
repo stays on an older v2.x is untouched by v3.0 until that repo vendors it.

**v2.7 leaves a shared item unanswered by a lift of one part** (*The board writer*, *The merge gate's
verdicts*): `board.py decide --board-only` writes nothing while a listed entry still carries the gate, where
v2.4 to v2.6 wrote a `Decided:` that spoke for entries the person had not answered, and `tripwire()` flags such
a `Decided:` (`tripwire-shared-decided`), a diff v2.4 to v2.6 passed. No parse changes: v2.3 to v2.6 read every
line it writes, and no key moves. An item an older writer decided reads as before, a `decided` work order; the
consumer closes it and asks again for the entries left.

**v2.7 refuses a doubled Recommended label and names a refused field** (*Edits*, *The board writer*): on a `decide` with a
default, a `recommended` whose words already open with that default's label and ` — ` (compared ignoring case) is refused, naming the
prefix, where v2.6 wrote the label twice (TD-069). The refusal of item text, a reply or an answer carrying a field's name now
names the field it matched (`… carries a field's name (Context:) …`), where v2.6 listed every field (TD-057); a
caller that matched the old message text reads the new one. No parse changes and no key moves.

**v2.8 gives the title its writer** (*Ledger entries and their edits*): `set` takes `title` and logs `retitled:
was "<old title>"`, `edit` refuses to add a section that belongs in the header and removes a misplaced one,
`set` and `new` refuse a `Title` or `Log` field, and `check()` notes `misplaced-name` (ℹ). It reads one thing
differently: `retitled:` joins the reserved prefixes, so a note an older `note` wrote with that prefix now reads
as a malformed line (`log-line`). No key moves, and an older reader reads the new line as a note.

**v2.8 adds `Doer:`** (*The board*, *Edits*, *The board writer*): an act's doer, `parse_doer()`, `BoardItem.doer`,
`item_record()`'s `doer`, `item_line(doer=)` and `board.py add --doer`. It reads one thing differently: a
`Context:`, and a `Parts:`, now end at a ` Doer:`, so a line that held those words in its Context before v2.8
reads a shorter Context and fewer refs, and where the words after it read as a doer, a `doer` no writer meant,
which `item_problem()` cannot tell from a v2.8 one: a consumer's v2.8 vendor PR shows that none of its boards holds
such a line. No key moves. `item_problem()` now faults a `Doer:` in an item's text, one whose value does not read,
and one on any kind but `act`; `board_problems()` judges only a line it adds, so no board has a
flag day. `item_line()` now refuses a text, context, answer, detail value or `--said` holding `Doer:`, and the
`reply` edit a reply's words holding it, which v2.7 wrote; `decided_line()` cuts the name from a title and from an
answer option, and refuses a decision's words that hold it. v2.7 reads a `Doer:` as part of the Context, so a
consumer writes one only once every reader of its board runs v2.8.

**v2.8 reads any `<head>:` or `<head>: <…>` answer as a form** (*The board*, the `Answers:` bullet): where only a
look's `Not right: <what>` was one, now every such label is, its head in any case, and an answer that fills a
form listed in `Lifts:` lifts. One thing is read differently on lines already written: a `Decided:` filling a
form its item's `Lifts:` lists now lifts, so `closes()` and the gate sweep may close the item or lift its gate,
where it read as a work order; and `not right: …` in lower case, or `Not right : …` with a space before its colon,
is the look's form; and `fill_not_right()` writes one space after the colon (`Not right:grey` is returned
`Not right: grey`), and a PR writing a `Decided:` that holds an unfilled form goes to review
(`lift_pr_verdict()`). No key moves and the canonical form is unchanged. Two new faults, on open `decide` items
with no `Decided:`: two forms with one head, and a form marked ` (default)`. The writers gain refusals: `decide`
refuses a form unfilled (`Not right: <what>` included, which it wrote before) and writes a fill with the head as
offered; `item_line()` refuses two forms with one head and `default` naming a form, and `fmt` (`canonical_item()`)
names the two faults on such a line. A board with no form in a `Lifts:` reads as before. A consumer writes a fill
only once every reader of its board runs v2.8: an older reader reads a fill as a work order and never lifts or
closes it.

**v2.8 gives an archived entry a note** (*The ledger writer*): `ledger.py note` writes an archived entry whose
Status is in the closed set in place, where v2.7 refused it, and refuses one whose Status is not (*run migrate
first*). Nothing read changes, and no key moves.

**v2.8 gives `migrate` the last old forms** (*Migrating to v2.7*, rules 5–8, removed in v3.0): it maps `Taken by`, `Waits`, a
header `Resolved` and the old decision form, which v2.7's left. Nothing read changes: every line it writes is one
v2.7 reads (a body section, a plain Log line, a `decision (<who>)`), and no key moves. One thing is read
differently once a repo runs it: an old-form decision becomes `decision (<who>)`, which the gate sweep and
`gate_age()` read as a gate, where they passed the old form over. `uncovered_decisions()` counts an old-form
holder in the base as a decision already carried, so the rewrite is not a gained decision. A repo that ran
v2.7's `migrate` runs v2.8's once more, as its own PR.

**v3.0 reads a board as a `Board`** (*Reading a board*): `load_board()` reads a v2 board file and its archive,
or a v3 directory, and the board's readers take what it gives. A board that declares `Ledgerboard: 3` is
readable: `BOARD_MAJOR` is 3, and `version_problem(board)` names only a newer major. A v2 board reads differently
from v2.x in six ways. An open line whose closed twin is in the archive is one closed item, where v2.x read the
two as two items, and twins match by id, so the indent no longer tells them apart. An item's `refs` are read
from its Context without its replies, so a ref named only in a reply's words is none of the item's. A record's
`text` is the item's words (`item_words()`: the line less its prefix, its fields and its replies), not the line
after its tick. The sweep reads its head phrase (`has no board` and the rest) in the item's words alone, so one
only in a Context or a reply no longer counts. A line with no readable date has no id (`null` in a record): it is
matched, for the twin rule, only with the other undated lines, by its key, and the sweep never closes it. A
closed line's `raw`, `closed`, `fields`, `words` and `context` are read from the `- [x]` line as written, its
`Closed:` among them.

**v3.0 makes the board a directory** (*The board as a directory*, *Edits*, *The board writer*, *The merge gate's
verdicts*): one file per item, named by its id, in `docs/user_attention/` with `README.md` and
`archive/<YYYY-MM>/`, closing an item moving its file. **It reads a v2 board**: `load_board()` gives the same
items for a v2 file and its archive as for its split, for any board the split accepts, each v2 item with the id
`split_board()` gives it, so a consumer vendors v3.0 in or before the change that splits its board, and reads other
repos' boards in either major. It reads a v2 board as the paragraph above says, and a board file that declares no
major reads as 2, the format a board's v1 and v2 share (*Versions*' "none means 1" stays the ledger's). **It
writes v3 only**: `board.py`'s writes refuse a v2 board (*split first*). **What goes:** the item key as what an
item is (`item_key()` remains, only to read a v2 line and as `key_id()`'s input); the open-and-closed twin as the
merge rule (a v3 item is one file; a v2 board's twins are still read as one item, above); `archive_closed()`,
`archive_subject()`, `ARCHIVE_AT` and `board.py archive` with its `--archive` (which only `split` takes now), and
`closed_items()` as a public name; the v2 line's writers, `item_line()`, `decided_line()`, `edit_line()`,
`item_problem()` and `canonical_item()`, and with them the refusal of a field's name in a text, context, answer,
detail value or reply and of an answer ending `(by …)`; the text forms of the board's readers; `subject()`'s form
with no id; `add --under`; and the edits' `--line` and `--expect`. **What a caller changes:** `BoardItem.text` is
gone (an item's words are `words`, its replies `replies`); `needs_you()`, `covers()`, `sweep()`,
`board_problems()`, `board_people()`, `answered_by()`, `people_problems()` and `answered_by_problems()` take a
`Board` and no text, the sweep's board and `uncovered_decisions()`'s are `(origin_url, basename, board)`, read
whole, and the sweep's `to_close` are ids; `board.py`'s edits name an item by `--id`, and a write's JSON and `list`
give its id where they gave its line; `item_record()` loses `line`, gains `id`, `path`, `added`, `context` and
`closed`, and its `text` is the item's words (its `doer`, v2.8's, is unchanged); `version_problem()` takes a
`Board`, or a ledger's text (above; the ledger's `FORMAT_MAJOR` is not changed here); `parts_problems()`,
`decide_lift()` and `closes()` take an item file's text, and `parts_problems()` prefixes a shared check's fault
`item:` where it wrote `line:`; `BOARD_PATH` and `BOARD_ARCHIVE_PATH` are `BOARD_V2_PATH` and
`BOARD_V2_ARCHIVE_PATH`, beside `BOARD_DIR`; a subject carries the id; an `ls` lists subdirectories, so a caller's
`ls` that lists files alone reads a v3 board's archive as empty; and `lift_pr_verdict()` sends a lift on a v2 board
to review. **The board's order** for ties is a v2 board's line order and a v3 board's ids descending, newest first
(by `Added` date, at random within one day), so tied items can change order when a board is split. **`Doer`** is a
header field of the item file on an `act`, naming who should do its step (*The item file*), which `add --doer`
writes. The split carries every field the v2 reader reads into the header field of the same name. v2.4's "no board
action removes one" no longer holds: `done`, a closing `decide` and `split` remove files. A v2.x module meets a v3
repo as the stub, which declares `Ledgerboard: 3`: a reader that calls `version_problem()` refuses it, a writer
refuses it unread, and a reader that checks nothing reads an empty board, so a repo splits its board in the change
that makes its own tooling v3.0, and the repos that read each other's boards move to v3.0 together: until another
such repo moves, its v2.x readers that check nothing read the split board as empty (a sweep there can file a
duplicate item, closed by hand). Within v3.x the same holds for a field: a later minor's field is faulted by an
older v3 gate, so **a consumer writes a new field only once every reader of the board runs that release**.
`Ledgerboard: 3` on a ledger means nothing new here; the ledger's v3.0 changes are its own paragraph (TD-078).

**v3.0's ledger** reads no old form (*Retired words*): `Waits`, `Taken by`, a header `Resolved` and a header
`Location` are retired errors on every entry, open or archived; the old decision form is an unreadable item;
`parse_gates()`'s record loses `old_form`, and `parse_blocked()` names no holder for it (its pieces are in the
third list); `judge_takes()` loses `accept_taken_by`; `canonical()` places no
`Taken by`; and `migrate`, `migrate_entry()` and `migrate_subject()` are gone, while `subject_kind()` still names a
migrate subject; and `uncovered_decisions()` counts no old-form holder in the base (`tripwire()` never read one),
so an old form rewritten `decision (<who>)` is a gained decision, owed a covering board item. A v2 ledger that met the precondition (*v2.8*, above) reads exactly as under v2.8, and declares
no new major. One that did not is not misread: each old form is an error that names it (a retired field ℹ on a
v1 ledger, *Retired words*; the old decision form an error there on an open entry, as an unreadable item, and ℹ on an
archived one).

**v3.1 was never tagged:** its change, `decision-missing` below, merged first but ships only in v3.2, which also
carries v3.2's own check; no consumer can take v3.1, and where this document marks a rule *v3.1* it is v3.2's.
A consumer moving from v3.0 takes both changes at once.

**v3.2 adds `decision-missing`** (*The ledger*, `Blocked by`): `check()` flags an open entry with an Ask and no
decision whose Log does not show it answered — an error on an entry the edit changed, ℹ on a standing ledger — so
the ledger writer refuses a write that makes one. With it, `edit` and `set` refuse to write an Ask on an entry with
no decision (*Edits*), `edit`'s `remove` takes such an entry's `Ask` section, and the ledger writer's `set` and
`new` take `--ask`, which writes a decision and its Ask in one write. It reads every file v3.0 wrote, as v3.0 did:
no field, Log line or key is new, and the canonical form is unchanged. **What it refuses that v3.0 wrote:** an Ask
written to an entry with no decision, so a caller that wrote an Ask and then its gate, as two writes, writes both
with `set --ask`; and `edit_entry()` raises `Refused` for such an Ask. A ledger v3.0 checked clean can show
`decision-missing` ℹ on entries it already held. A write over one is not refused, except a `renumber` or a
`reopen` of that entry, whose flag is then new; `check()` given a base names it an error once any write changes
the entry's text (a `note`, `fmt`, a relink). So a consumer gates each such entry or removes its Ask when it takes
v3.2.

**v3.2 adds the check of text a person reads** (*Text a person reads*): `person_text_problems()`,
`title_problems()`, `sentence_problems()`, `code_tokens()`, `PersonTextProblem`, `SENTENCE_WORDS`,
`CODE_EXTS` and `ACTOR_WORDS`. This check reads every file v3.0 wrote as v3.0 did and changes no existing
function's output; no writer of this package calls it. What v3.2 changes over v3.0 is `decision-missing`, above:
`check()` flags it, and `edit_entry()` and the ledger writer refuse an Ask written to an entry with no decision.

**v3.3 adds the ledger lift's verdict** (*The merge gate's verdicts*, *Edits*): `ledger_lift_verdict()`, the
carve-out for a PR that lifts one entry's decision on the ledger with no board answer, `lift_form()`, which
names the form such a lift takes, and the ledger lift's commit subject, written by `lift_subject()` and read
by `lift_subject_parts()`. No parse, field, Log line, item key or canonical form changes. One reading
changes: `subject_kind()` names that subject `lift`, where earlier releases read None. `split_board_notes()`
also lists each line a split carries to `README.md` from below the first item, which no item holds and which
earlier releases carried with no note, and names a host's run-on, the words a head ran on with past its
host's first word, as `host kept to its first word; not carried: <run-on>` apart from the rest of the head's
text, which earlier releases named whole as `head text not carried`; what `split_board()` writes is
unchanged.

**v3.3 makes the body's edges strict, in two steps** (*The entry*, *The ledger*, *Text a person reads*, *The
ledger writer*): a lead is `**Name:**`; `Ask` is a data field, one line; `check()` flags `lead-form`, `glued-lead`, `fence-open` and `field-lines`, and the writer
refuses an edit that makes one; `migrate-body` rewrites a ledger so it flags none. The reading does not change:
a colon-less lead is still a lead and an Ask's later paragraphs are still read, until v4.0, which reads the
strict form alone once every consumer's ledger is migrated. `migrate-body` changes what is read only where it
adds a boundary: a glued lead becomes its own section, and an Ask of several paragraphs is read as its first. An Ask's context moves to a `**Context:**`
section. No item key, canonical form or Log line changes.

**v3.3's sweep carries an entry's Context** (*The gate sweep*): the `decide` it files for a `decision (<p>)` takes
the entry's `**Context:**` section, on one line, as its detail block's context, where the entry has one; an entry
with none gives the item the context earlier releases wrote.

**v3.3 gives an entry its own answers** (*The ledger*, *The gate sweep*): `**Answers:**` and `**Lifts:**`
one-line fields, `entry_answers()` that reads them, and `check()`'s `answers-unusable`, which the ledger writer
refuses on an edit. The gate sweep's item for an uncovered decision offers the entry's answers where it has
usable ones, and `Go | Not yet` otherwise. No parse, field, Log line, item key or canonical form changes; an
entry that already holds an `**Answers:**` section is offered its own answers, and one whose section cannot be
offered is flagged ℹ when it waits on a person; an edit is refused only where it makes the flag, a `reopen` or a
`renumber` of such an entry among them. *Text a person reads*' allowance of a repo's own
`**Answers:**` section is narrowed: on an entry with a decision gate, it is now the format's one-line field.

**v3.4 adds delegated answers** (TD-132; *The board*, *The board as a directory*, *Edits*, *Lifting a gate*, *The
board writer*, *The ledger writer*, *The merge gate's verdicts*, *The gate sweep*): the `Delegates:` preamble line,
the `decide` item's `Scope` field, the delegated `Decided` form and Log `by` form, `board_delegates()`,
`delegates_problems()`, `delegation_covers()`, `delegates_changed()`, `parse_decided_delegation()`, the writer's
`delegate` and `scope`, `delegate_problem()`, `ledger.py set`'s `--delegate` and `--scope`, and the verdicts'
`lift-delegate-uncovered` and `ledger-lift-delegated`. `BoardItem` and `item_record()` gain `scope`,
`decided_delegate` and `decided_scope`, and `log_line()`'s records of a `gate lifted … answer` line and a `kept
waiting` line gain `delegate` and `scope`. Every file an earlier v3 wrote reads the same; an earlier reader reads a
delegated `Decided` as outside the form (the item reads as undecided), an earlier `log_problems()` faults the new Log
form and an earlier `item_file_problem()` an item's `Scope`, so no delegate writes one, and no item carries a
`Scope`, until every repo that reads the board has this release.

**v3.5 defers a decision behind its work** (TD-150; *The gate sweep*, *The merge gate's verdicts*): the sweep
files no `decide` for a `decision (<p>)` while a blocker of its entry, or of a part's parent carrying the same
gate, is in flight, and takes `resolve` to tell for another repo's ids; `uncovered_decisions()` flags such a
gained decision `decision-deferred`, a new flag kind, rather than refusing or flagging it as before. The sweep
files less and the verdict refuses less; no parse, field, Log line, item key or canonical form changes, and a
caller passing no `resolve` sees another repo's ids as before.

**v3.6 names what a duplicate question needs** (TD-152; *The gate sweep*, *The merge gate's verdicts*): the
sweep's decide for an uncovered decision names, in its detail context, the open items that already name the
entry but whose answer is not counted for its gate, and `sweep()` returns them as `near`; `tripwire-no-board-item`
and `tripwire-no-decided` end naming the covering items' ids; and SPEC says which answers the merge gate counts.
No parse changes, and nothing the sweep files or closes changes but that clause; a consumer reading `sweep()`'s
three keys, or the two flags by kind, reads as before.

**v3.6 refuses a lift the merge gate could not count** (TD-159; *The decide lift*): `decide_lift()` refuses a
lifting answer on a `decision (<p>)` gate when the item's Context goes on past the gate or the board has no
`People:`, so the board writer's decide does too. Nothing a reader reads changes, and a board holding such an
item reads as before.

**v3.6 clears the rest of a question** (TD-162; *Edits*, *The ledger writer*): `edit`'s `remove` takes an entry's
`Answers`, `Lifts` and `Context` sections as v3.1's takes its `Ask`: only while its Blocked by names no decision (a
retired item standing for one counts as one), each by its own write, in any order, and refused for a section the
entry lacks. Once `Answers` and `Lifts` are gone `entry_answers()` reads None, so a decision added later does not
offer the old question's answers. Nothing a reader reads changes; the refusal's words for a section `remove` does
not take now name the four.

**v3.6 adds the verdict for a tool's question** (TD-161; *The merge gate's verdicts*, *Ledger entries and their
edits*, *Edits*): `ask_gate()`, `ask_subject_parts()` and `ask_pr_verdict()`. No parse, field, Log line, item key or
canonical form changes, and `subject_kind()` reads every subject as before.

**v3.6 no longer says a sweep rewires another repo's superseded blocker** (TD-175; *Superseded and dropped*): no
sweep does, so `cross-superseded` now ends `name <id> instead`, as `blocker-superseded` does, where it said the
gate sweep rewires it. Its kind, level and standing are unchanged; only the text a person reads changes.

**v3.6 passes a question in a comment** (TD-176; *The body's shape*, *The ledger writer*): `field-lines` no longer
flags an `Ask` whose lead is on a line inside an HTML comment (a commented-out template), so a check or a ledger write
whose entry gains one, empty or running past its line, passes where v3.5 refused it, and `migrate-body` leaves an
entry whose only fault it was as it is, where v3.5 refused it. Such an `Ask` is not counted in the base either, so
it no longer offsets a fault of an `Ask` outside a comment. No parse changes.

**v3.6 fills a form in an answer recorded after the fact** (TD-181; *Edits*): `decided_file()`, so the board writer's
`add --decided` too, writes words that fill one of the item's forms as a decide does, the head as offered (`hold: x`
was kept as typed), and refuses a form unfilled, as offered or its head and `:` alone (*<head> needs its words*),
which v3.5 wrote as the answer. An item already written so reads as before.

**v3.6 refuses a new question on two gates** (TD-182; *The merge gate's verdicts*): `uncovered_decisions()` refuses,
as `decision-no-lift`, a new `decide` item on this repo's board whose Context names a decision among two or more
gates, whatever its answers, which v3.5 did not refuse for that. The kind is v3.5's with new words; an item already
on the base board is not refused, and no parse changes.

**v3.6 refuses `--board-only` on another repo's item** (TD-188; *The board writer*): a `decide` on an item whose
Context names one entry, another repo's, and one gate refuses `--board-only`, as it already refused `--ledger`; v3.5 took it
and wrote the same answer it writes with neither flag, so a caller leaves the flag out.

**v3.6 previews a format pass** (TD-192; *The ledger writer*): `ledger.py fmt` takes `--plan`, a usage error in v3.5.
SPEC now says only a gated write takes `--base`, which is no change: `fmt`, `migrate-body`, `split` and `relink`
never took it.

**v3.6 reads no Ask inside a comment** (TD-207; *The body's shape*, *The gate sweep*, *The ledger writer*): the
sweep's `decide` takes the first `Ask` whose lead lies outside every HTML comment, where it took the first of any, so
a commented-out template no longer hides an entry's question; and `migrate-body` counts only such Asks, so a template
beside a real Ask is no longer refused as two. An entry with no Ask lead inside a comment reads as before.

