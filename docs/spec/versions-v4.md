**v4.0 reads the body's strict form alone** (TD-135; *The ledger*, *The entry*, *The body's shape*, *Text a person
reads*, *The ledger writer*), the second of v3.3's two steps. A lead is `**Name:**`: a paragraph opening with a bold
run with no colon, or with the colon after it, opens no section and is prose of the section above it, still flagged
`lead-form`. A data field is its line: the gate sweep's question is the `Ask`'s line, where it joined the whole
section, and a `Context` is read under its strict lead alone. `ask-missing` reads the `Ask` section, so one glued
or in a fence no longer counts and one in lower case now does. `entry_answers()` refuses the old spellings of
`Answers` and `Lifts`, which it read, rather than leave them prose. `entry_text()` and `edit` refuse a section's
paragraph only where it opens with a strict lead; the ledger writer still refuses the rest, as a new `lead-form`.
`check()`'s four kinds and `migrate-body` stay. **A ledger is migrated before its reader runs v4.0**: `migrate-body
--check` exits 0 on it, open and archived entries alike. Such a ledger reads as before in its sections and fields,
but for an old-form lead on a line inside an HTML comment, a section before and prose now, hidden text either way.
Its `ask-missing` flags can still change, since `migrate-body` rewrites neither case: on a gated entry, an `**Ask:**`
line found only inside a code fence drew none and now draws one, and a lone lower-case `**ask:**` section drew one
and now draws none. One that is not migrated has its old-form sections joined to the one above, so an `archive`, or
an `edit` of that one, replaces them with it: run `migrate-body` first. The ledger declares no new major (`Ledgerboard: 2` names its directory form), and no
item key, canonical form or Log line changes; nor does any board.

**v4.0 adds `Tracker` to the format's own fields** (TD-237; *The ledger*, *Ledger entries and their edits*), as v2.2 added
`Escaped from`: in a ledger with a `Fields:` line it is no longer an `undeclared-field`, so `new` and `set` write it
there, where v3.5 refused them. A `Fields:` line that declares it has that part ignored and flagged (`fields-decl`:
ℹ while the line is unchanged), so its values are no longer checked: drop the part. A line that declares
only `Tracker` now declares no field, so the ledger's other undeclared fields are neither flagged nor refused by the
writer until it declares a field of its own. A body section named `Tracker` is a misplaced one (`misplaced-name`,
an ℹ), in any ledger, with a `Fields:` line or none: `edit` no longer adds it and its `remove` takes it,
`entry_text()`, and so `plan_new()`, refuses a section so named (*Tracker is a header field: use set*), and
`migrate-body` refuses to respell the old-form lead `**Tracker.** ABC-123` into one, leaving the entry for a hand fix;
v3.5 wrote such a section in all three. Every entry reads as before. SPEC also now says what `check()` and the writer
have done with an undeclared field all along (*The ledger*, `Fields:`).

**v4.0 matches an entry to its old self by number** (TD-236; *The ledger*): `check()` given `old` reads an entry whose
heading's id an edit only re-padded (`TD-12`, `TD-012`) as the entry it was, so a flag it had stays standing, where
v3.5 read it as new and made the flag an error. No parse changes, and a ledger whose ids keep their spelling is
judged as before.

**v4.0 reads a moved entry's code as the spec does** (TD-239; *The ledger writer*): a move, `split` and `relink` leave
a link in a span of two or more backticks or one running over lines, which they rewrote, and a footnote's first word;
they rewrite one after a line that opens with a triple-backtick span, one after a fence line in an indented code block,
and one whose title holds an escaped quote, which they left; and a reference definition after a link that changed
length is told from code at its own place. No parse, item key, canonical form or Log line changes.

**v4.0 asks again after a close as `lifted`** (TD-240; *The gate sweep*): an item closed with the why `lifted` opens
no re-ask window, whatever its answer, as SPEC already said. A work order (`Rewrite the check`, `One more round`)
closed so, as the ledger lift's `decided` form closes one (*The merge gate's verdicts*), kept the sweep from asking
about the gate, added again, until the answer was `reask_days` old. No parse changes, and an item closed with any
other why, or open, is read as before.

**v4.0 reads a field below the header however its name is spelled** (TD-268; *The ledger*, *Canonical form*): a
`Priority`, `Type`, `Blocked by` or `Part of` below the header block is read by the header's own rule for names, so
`**blocked by:** decision (<person>)` or `**Blocked-by:** TD-n` there holds its entry and is flagged `below-header`,
where v3.5 read only the exact spelling and left the entry pickable. Such an entry no longer gets `misplaced-name`
for that line, and `canonical()` and every edit refuse it, as they did for the exact spelling, until the line is
moved into the header by hand; `edit --remove`, after a `set` of the field, took it away before. Several such lines
of one field, where v3.5 read the first in the exact spelling alone: an empty one no longer hides one that says
something, and every `Blocked by` line's items hold the entry, so no line added or respelled below the header makes a
held entry pickable. A ledger with no field below its header, or one line of each in the exact spelling, reads as before, and no item key, canonical form or Log line changes.

**v4.0 reads past a blank header line** (TD-322; *The ledger*, *Canonical form*): a `Priority`, `Type`, `Blocked by` or
`Part of` left blank in the header no longer hides one below the header that says something. That line is read and
flagged `below-header`, so a `decision (<person>)` there holds its entry, where v3.5 left the entry pickable and gave the
line `misplaced-name`. `canonical()` and every edit refuse such an entry until the line's value is moved into the header
by hand. An entry with no such blank line, or with nothing said below it, reads as before, and no item key, canonical
form or Log line changes.

**v4.0 reads every line of a repeated header field** (TD-323; *The ledger*): a header line left blank no longer hides a
second line of its name in the header, and every `Blocked by` line there holds the entry, where v3.5 read the first
line alone: `**Blocked by:**` above `**Blocked by:** decision (<person>)` left the entry pickable, with no flag.
Where one of the header's `Blocked by` lines is blank, those below the header that say something hold the entry with
them, flagged `below-header`: a blocker added on the header's second line releases none that stands below.
`check()` gains `repeated-field` (ℹ, never an error), and `entries()` gives each entry's such names as `repeated`.
`canonical()` and every edit refuse such an entry, as before. An entry whose header names each field once reads as
before, and no item key, canonical form or Log line changes.

**v4.0 passes over a `Priority`, `Type` or `Part of` of whitespace alone** (TD-339; *The ledger*): a `**Priority:**`
below the header holding only a no-break space (or other whitespace past space, tab and CR) no longer hides a later
line of its name, and likewise `Type` and `Part of`, where v3.5 read the later line. A header line holding one lacks
its field wherever a line below says something, and a second header line of its name that says something is read in its
place. Where nothing else says anything, such a `Priority`, `Type` or `Part of` below a header that lacks the field is a
misplaced section, as a blank one is (below), and no edit refuses the entry. `Blocked by` reads as before. No item key,
canonical form or Log line changes.

**v4.0 lifts no blank `Type`, `Blocked by` or `Part of` from below the header** (TD-340; *The ledger*): such a line
under a header that lacks the field was read as the field, empty, flagged `below-header`, and `canonical()` and every
edit refused the entry. It is now read as a blank `Priority` there is: no field, a misplaced section, and the entry
stays editable. A `Type` or `Part of` of whitespace alone is blank here (TD-339, above); a `Blocked by` of a no-break
space is not: it is still the field, an item that holds the entry. What an entry is blocked by, its Type, its parent, its pick order and its item key read as before.

**v4.0 reads a `Priority` below the header on its own line** (TD-324; *The ledger*): a blank `**Priority:**` below
the header block, as `Type`, `Blocked by` and `Part of` already were, is read on its line alone. v3.5 read on past
the line's end, so with a paragraph `See the notes.` after it the entry read with the priority `See`, flagged
`below-header`, and every edit refused it though nothing was said. Such an entry now has no priority (ℹ `priority`),
whether the header lacks the field or leaves it blank, and the blank line below is never the field: it is a misplaced
section (ℹ `misplaced-name`), and `canonical()` and every edit accept the entry. Where a field line, a list item or the
entry's end followed it, v3.5 read the line so already, and nothing changes; where a word followed, the entry goes from
`below-header` and refused to `misplaced-name` and editable. A blank `Type`, `Blocked by` or `Part of` below a header
that lacks it reads the same way (TD-340, above). A `Priority` below the header that says something is now read as a header line
is: its whole value is the field (`pickable()`'s `fields`), and its priority is that value's first word by
`first_word()`. v3.5 read only a leading run of word characters, and a line whose value opened with none was no
`Priority` line at all. So `**Priority:** High/Medium` (or `High-ish`), which read High, reads `High/medium`, flagged
`priority` and sorted after Low; `**Priority:** (High)`, `— High` or `?`, which v3.5 passed over for a later
`**Priority:** Low`, is now the field (`(high)`, `—`, `?`) and the later line is not read; `**Priority:** **High**`
or `` `High` ``, which v3.5 could not read, reads High. A line whose value opens with a plain word, as the format writes
it, reads with the same priority as before, and no item key, canonical form or Log line changes.

**v4.0 skips a date that is no day** (TD-267; *The Log*, *The gate sweep*): a Log line or an `Added` dated
`2026-02-30` is skipped where a gate's age or a `kept waiting` window is read, and the next source is read; `gate_age()`
raised there, and one such date could stop the sweep for every entry. `gate_added()` skips none, as in v3.5: a gate
whose last `gate added` line has such a date has no day it was added. `check()` flags such a Log line `log-line`, an
error on an entry the edit changed and information on a standing one, so an Ask whose Log holds one is not read as
answered until the date is fixed (`decision-missing`). No parse, item key, canonical form or Log line changes.

**v4.0 sends a lift dated on no day to review** (TD-321; *The merge gate's verdicts*): `lift_pr_verdict()` gives
`lift-log-date` for a PR whose new Log lines are all dated `2026-02-30`, or any other date that is no day of the
calendar, where v3.5 raised. `ledger_lift_verdict()` already gave `ledger-lift-log` there.

**v4.0 reads a title from its heading's line alone** (TD-269; *The ledger*): under a heading with no title, or with
only an HTML comment for one, v3.5 took the next line that was not blank as the title. A header block's first field
was lost so, and a `Blocked by` there no longer held its entry; where the next line was another entry's heading, that
entry was not read. The title is now empty and every field is read. An edit of such an entry keeps its header, and
`set` gives it a title. The gate sweep now asks about such an entry: with no `Ask` to take its words from either, its
decide says `TD-n waits on decision (<p>)` (*The gate sweep*). A title written on a line below its heading, which v3.5
read as the title, now reads as no title: the entry's title is empty and that line is prose, and the fields in the
paragraph after it are read as before, so an archived entry of that shape with `Status` Dropped still holds what waits
on it. So are those after a first field that stands in a paragraph of its own, and where two lines give a `Status` or a
`Blocked by`, the one that holds is not lost to the other (*The header block*). Put such a title on the
heading's line, and such fields in one paragraph, by hand. An entry with a title on its heading's line reads as
before, and no item key, canonical form or Log line changes.

**v4.0 names an answer a split leaves behind** (TD-276; *The board as a directory*, *Migration*):
`split_board_notes()` gives `open twin's line not carried` for an open line whose `Decided` its closed twin lacks or
holds otherwise, where v3.5 said nothing. What `split_board()` writes is unchanged.

**v4.0 orders an entry after the cycle that blocks it** (TD-241; *The rank*): a cycle in a card is broken by key among
its own members, where v3.5 took the best key among every member left, so an entry blocked by one of them could come
ahead of it. Only the order within a card that holds a cycle changes; no parse, card key, pickable or flag does.

**v4.0 matches the rank file's ids by number** (TD-243; *The rank*): `rank()` flags a line for `TD-7` after one for
`TD-007` as a repeated id and gives the first alone, where v3.5 gave both with no flag, so `check()` gives an error for
such a file and `respace()` refuses it until one line is removed. `set_rank()` sets or removes an entry's line however
the line pads its id, where v3.5 left it beside the new one or in place, and a `renumber` moves such a line too. A
rank file that spells each entry's id one way reads as before, and is written as before by a caller that spells it so.

**v4.0 lifts the words after a Status's bare period** (TD-242; *The Log*): `note`, `archive` and `reopen` move the
words of `Resolved. Shipped it` into the Log as a note, and a `— was:` after the period as its own line. v3.5 read
such a Status as prose: `note` left it, and `archive` and `reopen` copied it whole into one `was:` line, as they
still do `Resolved. by hand`, whose `by` names no id. Only these writers change; every field, flag, item key and
existing Log line reads as before.

**v4.0 writes the command lines' output as UTF-8 in any locale** (TD-261; *The board writer*, *The ledger
writer*): `python3 -m ledgerboard.board` and `python3 -m ledgerboard.ledger` write stdout and stderr as UTF-8, where v3.5
took the locale's encoding and, in one that is not UTF-8, stopped part-way with `UnicodeEncodeError` at the first
character of the commands' own text the locale could not hold (a dash, in `--help` and `--pickable`), a write's
files by then already changed. A byte the locale does not decode (Python's surrogate) still goes out on stdout as
the byte it was, as in v3.5, so a printed path is the one written, and on stderr as its backslash escape. `main()` called in a process, and every library function, are
unchanged.

**v4.0 prints a write's notes on the entries it left alone** (TD-255; *The ledger writer*): a gated write's `notes`
hold each new flag on an entry the write did not change, where v3.5 left them out, so an `archive` that ends an
entry's last blocker says so (`blockers-archived`). `gate()` returns them too, and so does each write's `notes` with
`--json` or `--plan`. No write is refused that was not, and no parse, item key, canonical form or Log line changes.

**v4.0 ends a bare URL at a code span** (TD-260; *Text a person reads*): a bare URL runs to whitespace or a
stand-in, where it ran to whitespace, so a code span joined to an address (*https://x.io/`a_b`*) is still a
code token rather than dropped with it. Text with no span against an address reads as before.

**v4.0 ends a code span's search at a fenced block** (TD-287; *Text a person reads*): a span's text holds no fenced
block, where a lone backtick before a block and one after it were one span holding the block, so the block is
`a code block` again and no stand-in's characters reach a token or a warning. Text with no such pair reads as
before.

**v4.0 keeps a closed item's links** (TD-337; *The board as a directory*, *The board writer*, *The merge gate's
verdicts*): closing an item (`done`, a `decide` that closes it, a lift's close as `lifted`) rewrites its relative
links for `archive/<YYYY-MM>/`, where v3.x left them as written, each `../` then two levels short. `relink()` moves
from the ledger writer into the module, beside the new `relink_item()`; it reads its paths as `/`-separated text,
and `ledger.relink()` keeps its v3.x behaviour, passing it absolute paths. `lift_pr_verdict()` and
`ledger_lift_verdict()` expect a closed item's links rewritten, so a v3.x writer's close of an item holding a
relative link takes review (`lift-board-line`, `ledger-lift-board`), as a v4.0 writer's does under a v3.x verdict;
an item with none closes byte for byte as before. A decide that closes rewrites the links in its own `Decided:`
answer too, while the entry's Log keeps the answer as given; `lift_pr_verdict()` takes the answer as given from
the new Log lines or the item's fixed answers, the one whose decide edit of the base file, relinked whole, gives
the closed file, so a lift whose answer holds a relative link, however it spells the path (`./x.md`, `a//b.md`), and
even where a backtick elsewhere in the header keeps it as code, keeps its carve-out. `tripwire()` compares a moved
item's head answer with its base answer both as written and as the close would have rewritten it, the base file with the head's
`Closed:` added and relinked whole, so closing an item
already decided, with a why other than `lifted`, is no new answer however its links were rewritten: a lift with no
suffix that only closes it is still flagged (`tripwire-no-decided`).

**v4.0 points links at a closed item** (TD-338; *The board as a directory*, *The board writer*, *The merge gate's
verdicts*): a close rewrites, beside the item's own links, each link to the item in the board's other files and in
`--also`'s (`done` and `decide` take it), where v3.x left them naming a file that was gone. A close that nothing
links to writes what it wrote before. A lift whose close rewrote another file keeps its carve-out (TD-357; *A repointed
file*, *The merge gate's verdicts*): each verdict accepts a file that is exactly `relink()` of its base with the
diff's moves, so a `--also` file outside the board and the ledger needs to be in the consumer's trees. A consumer
whose trees hold the board and the ledger alone sees such a PR take review (`lift-files`, `ledger-lift-files`), and
a v3.x verdict sends one whose close rewrote a file to review. `tripwire()` relinks a base
answer with every move the diff makes.

**v4.0 moves an Ask's rest beside a commented-out Context** (TD-262; *The body's shape*, *The ledger writer*):
`migrate-body` no longer counts a `Context` whose lead lies inside an HTML comment (a commented-out template) when it
refuses an entry with a `Context` beside an Ask of several paragraphs, so such an entry is migrated, its rest moved
under a new `**Context:**` after the Ask, where v3.5 refused it. SPEC now also says what the sweep has always done:
it reads the `Context` with comments dropped, so one inside a comment was never the detail's context. No parse
changes, and an entry with no `Context` lead inside a comment is migrated as before.

**v4.0 drops HTML comments from the Log** (TD-274; *The Log*): `log_lines()` and `log_problems()` read an entry's
text with HTML comments dropped, as `check()` and `sweep()` already read it, so `gate_age()` and `gate_added()` on an
entry's own text no longer take a date from a Log line inside a comment, and no longer give the sweep's answer only
when the caller strips comments first. A comment's `<!--` and `-->` lines are no longer read as Log lines that are not
`- YYYY-MM-DD: words`. `check()`, the sweep and every item key are unchanged. Every writer of a Log line now refuses
the caller's words that hold a whole comment, which v3.5 wrote and read back whole: `lift_gate()`,
`reassign_gate()`, `decide_lift()`'s `kept waiting` and `gate lift skipped` lines, and (TD-344) `edit_entry()`'s
`note`, the why of its `archive` and `reopen`, and `entry_text()`'s `filed` words. No other output of a writer
changes for it.

**v4.0 orders a full tie by the file** (TD-335; *The rank*): two entries of one card with equal keys and one id
number written two ways (`TD-07`, `TD-007`) come in the order the file holds them, where v3.5 took whichever came
first in a set, so the two could swap places from run to run. Such a ledger is still malformed; no other order,
card key, pickable or flag changes.

**v4.0 says which edit fails on a cycle** (TD-271; *The ledger*): a `cycle` or `legacy-part` flag is an error on a new
entry or one whose fields the edit changed (a `legacy-part` flag also where the edit made an edge it names, the next
note), the fields `check()` reads compared by name and value, those read from below the header block among them, as
`check()` has always graded it, where v3.5's text said any edit to an entry on
a cycle. An edit that changes no field read (a `Why`, a Log, the header's lines reordered) leaves its flag standing; a
`Blocked by` added below an entry's header, where the header has none, is a field read and an error on a cycle. *An
entry an edit changed* now says what a changed field is, and `undeclared-field` is worded by it. No parse, flag or
level changes.

**v4.0 refuses an edit that makes a legacy edge from the part's side** (TD-343; *The ledger*): a `legacy-part` flag
is an error where the edit made an edge it names, though the parent's fields are unchanged, where v3.5 left it standing
information: a `Part of` given to a part its parent already names in `Blocked by`. So the ledger writer now refuses a
`set`, a `new` or a `reopen` that makes one. No parse or flag changes; an edge already there stays information.

**v4.0 refuses a C1 control in a check's quoted text** (TD-275; *Events*): `parse_check()` refuses quoted text
holding U+0080 to U+009F (`NEL`, `CSI` and the rest of C1), as it refused C0 and `DEL`, so a `file-contains` or
`host-log` check whose text holds one is an `event-check` flag, where v3.5 read it. The `text-char` production says
so. No other argument, check or flag changes.

**v4.0 shortens a long key among later entries' keys** (TD-273; *The rank*): `respace()` rewrites a line whose
key lies inside a band's range of implicit keys for ids past every id read, between the implicit keys of the two
consecutive ids it lies between, where v3.5 kept every such key as it was, so `1|0|000005|` and seventy `i`s,
noted as over 64, stayed long until TD-005 was filed. It rewrites a gap only where that shortens its longest key,
where v3.5 rewrote every gap and could lengthen a short key (`2` became `1i`), and it writes the shortest keys of
its form that fit, evenly spaced, where v3.5 halved each gap with `midpoint()`, which could write a key of 73
characters where `a0` fits. The reader's note on a long key says a respace keeps one equal to a fixed point or in a
gap between two fixed points with no room for shorter keys of that form. A second respace still changes nothing; no read, order or flag
level changes.

**v4.0 reads a person's "could not follow it" as no answer** (TD-341; *The board*, *The merge gate's verdicts*): a
board may declare a `Not answers:` preamble line, read by `board_not_answers()` and judged by `not_answers_problems()`
(in the gate, after `delegates_problems()`), with `not_an_answer()` comparing a label. `lift_pr_verdict()` reads a
base `Decided:` whose label the base board declares as never answered, so the person's later answer gains the
carve-out (in v3.5 it was `lift-reanswer`), and a second such mark over the first is `lift-reanswer`, with its own
text; `tripwire()` reads such a `Decided:` as no answer on both sides. `split_board()` also compares the line on its
read-back, its refusal naming `Not answers:`. A board with no line reads every verdict as v3.5 did.

**v4.0's lift form and gate sweep read it so too** (TD-345; *The gate sweep*, *The merge gate's verdicts*): `covers()`
gives an item whose `Decided:` its own board declares no answer the state `open`, or `closed`, where it gave
`decided`, or `closed-decided`. So `lift_form()` reads it as `asked`, where it named the `decided` form, a lift that
closes the item with no real answer on it, and `ledger_lift_verdict()` sends such a lift to review as
`ledger-lift-asked` and no longer as `ledger-lift-delegated` for a delegate's such mark on a shared item. In `sweep()`
such an item still covers its gate while open, and closes once the gate is gone, where it stayed as a work order;
closed, it no longer holds the question back for `reask_days`, owes no lift, and does not satisfy the
`; board <repo>` audit. A board with no line reads as before.

**v4.0 archives a reopened entry with no stale Resolved line** (TD-270; *Ledger entries and their edits*): `archive`
with `superseded_by` or `dropped` removes an earlier `**Resolved:**` section, one a reopened entry kept from its first
archive, as the Resolved path always did; v3.5 kept it, so a Dropped or Superseded entry read as resolved. The Log is
unchanged. No other edit, parse or flag changes.

**v4.0 refuses a `(` in an item's session or host name** (TD-277; *A new item*): `item_file()` refuses a session or
host name holding `(`, as it refused `)`. v3.5 wrote such a name, and `item_file_problem()` faulted the file it
wrote, since no `head-name` holds `(`. Every name it now writes passes the check; nothing that is read changes.

**v4.0 refuses a delegated answer on an item that is not a `decide`** (TD-279; *The board*, *Edits*): a
`Delegates:` grant covers questions only, so `delegate_problem()` gains rule 6, `rule 6: the item is not a decide`,
judged after rules 1 to 5, and `edit_item()` refuses a delegate on such an item with that message.
v3.5 checked only the item's `Scope`, so the board writer wrote a delegated answer on an `act` or other item carrying
a hand-written `Scope` (which `item_file_problem()` faults). `lift_pr_verdict()` is unchanged: it already gives
`lift-no-gate` on such an item before it asks `delegate_problem()`. Rules 1 to 5 and their messages are unchanged;
an undelegated answer is judged as before.

**v4.0 refuses a renumber that would leave a Log `while` on the old id** (TD-282; *The ledger writer*): an entry
that `edit_entry()` refuses, and whose `filed by` Log line names the renumbered id in its `while`, now refuses the
`renumber`, as one naming it in `Blocked by` or `Part of` always did. v3.5 skipped such an entry as naming the id
in prose only and wrote the renumber, its `while` left on the old id and listed under `mentions`. An entry that
names the id only in other prose is still skipped and listed; nothing that is read changes.

**v4.0 renumbers a covered part** (TD-437; *The ledger writer*, *Edits*): `renumber` rewrites the old id in every
`**Covers:**` that lists it, by `rename_ref`'s `same_entry`, and refuses where an entry listing it cannot be
rewritten. Before, a covered part with no `**Ask:**` was refused a new id, and one with its own was renumbered and
covered no more. Nothing that is read changes.

**v4.0 writes nothing for an edit that changes nothing** (TD-283; *The board writer*): `plan_edit()` compares the
item's new text with its file, so a `due` or `snooze` to the date the item already carries returns a plan with no
subject and no changes, as a rank line already so does, and `board.py` prints no subject and writes nothing. v3.5
printed the edit's subject and listed the item's path for text equal to the file, so a caller that commits what
the writer reports tried an empty commit. The rule is any edit whose item text is unchanged and that has no ledger
half: a `decide` repeated with the same answer on the same day, on an item it leaves open, is one too. Such an edit
is not refused for a board README the gate faults (a `People:` line the writers do not read, say), as a rank line
already so is not: v3.5 refused it, exit 1. An edit that changes the file, even only its form, writes as before,
and is refused for the README as before.

**v4.0 finds what is beside a directory named `.`** (TD-284; *The board writer*, *The ledger writer*): the
`ledger/` beside a board and `relink`'s default `--was` beside a ledger are found through the directory's parent read
as `..`, so `--board .` and `--ledger .`, given from inside the directory, name what its full path does. v3.5 took
the parent of the path as written, which for `.` is the working directory itself: a lifting `decide --board .`
asked for `--ledger`, and `relink <file> --ledger .` looked for `technical_debt.md` inside the ledger and changed
nothing. `relink --json`'s `was` is now the normalised path (`--ledger ./docs/ledger` reports
`docs/technical_debt.md`, not `./docs/technical_debt.md`); the file it names is the same. No other path, flag or output
changes.

**v4.0 writes a Context beside a header Ask** (TD-286; *The ledger writer*): `set TD-n --context FILE` now counts
a header `Ask` as the entry's Ask, whether the entry holds one or `--field 'Ask=…'` sets it in the same write, and
writes the `**Context:**` section where `edit --section Context` adds a section, with the same bytes. v3.5 looked
only for an `Ask` section, so in a ledger whose `Fields:` declares `Ask` it refused the write, `give --ask too`,
and `--ask` was refused there in turn. Clearing the header Ask in the same write (`--field Ask=`) leaves no Ask and
is still refused. The refusal now names the Ask the ledger takes: `… — give --field Ask=… too` where `Fields:`
declares `Ask`, else `… — give --ask too` as before. An entry with an `Ask` section, and a ledger that does not
declare `Ask`, write and refuse as before; nothing that is read changes.

**v4.0 refuses an answer a question never offered** (TD-374; *The board writer*, *Edits*): a `decide` on an item
with `Answers:` refuses an answer that is none of them unless `--own-words` (`plan_edit(own_words=True)`) says it is
the answerer's own words; `Keep waiting`, `Not yet` and a `Not answers:` text pass without it. v3.5 wrote any
answer, so a mistyped one was recorded as the person's choice to leave the gate waiting. A caller that passes on a
person's or a delegate's own words, or a fixed text of its own that the item does not offer, must now pass the
option. `edit_item()`, `add --decided`, every read and every merge-gate verdict are unchanged.

**v4.0 writes a new entry's Context beside a header Ask** (TD-353; *The ledger writer*): `new --context FILE` now
counts a non-empty `--field 'Ask=…'` as its Ask, and writes the `**Context:**` section where `edit --section
Context` adds a section, after the Why and before any `**Location:**`. v3.5 took `--context` only with `--ask`,
which a ledger whose `Fields:` declares `Ask` refuses, so the entry could not be filed with its Context in one
write. With no Ask the refusal, still a usage error, now says `give it with --field Ask=…` where `Fields:` declares
`Ask`, else `give it with --ask` as before. Nothing that is read changes.

**v4.0 edits an entry whose Status holds a comment** (TD-370; *Edits*): an edit that leaves such a Status as written
compares it as `entries()` reads it, comments dropped, so `note` on `Open <!-- x -->`, or on a Status it cannot lift
(`Open — moved <!-- x --> on`), appends its Log line and keeps the Status byte for byte, where v3.5 refused it as not
reading back as meant; `set` of another field, `edit`, `renumber` and `rename_ref` likewise. No parse changes.

**v4.0 edits an entry whose other header fields hold a comment** (TD-375; *Edits*): TD-370's comparison holds for
every header field the edit leaves as written, the format's own and a repo's, so `note` on `**Priority:** Low
<!-- x -->` appends its Log line and keeps the field byte for byte. A new or changed value that holds a comment is
still refused. A comment opened on a header line and closed further down is now refused on a Status too, where
TD-370's comparison accepted it and `edit` could write a section inside the comment. No parse changes.

**v4.0 lifts a gate on an entry whose header holds a comment** (TD-377; *Edits*, *Lifting a gate*): TD-375's
comparison holds for the lift, the reassign and the answer lines, where each was refused as not reading back as
meant. A rewrite of `Blocked by` keeps its comments, where a lift dropped them and `rename_ref` was refused; one
that runs past its line is refused, where a lift removed its opening and so showed the text it hid. No parse
changes.

**v4.0 keeps a Blocked by's comments on the `set` route** (TD-385; *Lifting a gate*): a `set` that lifts or reassigns
keeps the old field's comments, after the value it was given unless that already holds them, where v3.6 and TD-377
wrote the value over them.
No parse changes.

**v4.0 asks about an entry whose Blocked by holds a comment** (TD-383; *Edits*): `ask_gate()` writes the comment
after the items, the new decision among them, where v3.6 deleted it. `ask_pr_verdict()` compares with that write, so
a question's PR that drops the comment is no longer carved out. No parse changes.

**v4.0 lets a repo give its entries a short name of its own** (TD-389; *An entry's id*): a `Prefix:` line in the
ledger's preamble, ids of either form, `prefixes()` and `prefixed()`, the faults `prefix-line`, `prefix-version`,
`prefix-unlisted`, `prefix-dropped`, `wrong-prefix` and `id-spelling`, and `ledger.py prefix`. A ledger with the line
declares `Ledgerboard: 4`, which an older release refuses whole; an older release skips a file not named `TD-*.md`
with nothing said, so the declaration is what keeps it from dropping entries. A ledger with no line reads and writes
as before. What is read differently: a `## XY-4:` heading or an `XY-4.md` file, two to six capitals, is now an entry
(and a fault where `XY` is not listed), and such an item in `Blocked by` is named as another prefix rather than as an
item that cannot be read.

**v4.0 no longer asks for an answer an item already has** (TD-391; *The merge gate's verdicts*):
`tripwire-no-board-item`'s text says to answer an item only where one covers the gate unanswered at the head, and
otherwise says what became of the item and, where there is one, the way out, where v3.6 always said to answer it.
No kind, pass or fail, id or other flag changes; a consumer that reads the flag by kind reads as before.

**v4.0 takes the lift back before an open item is answered** (TD-392; *The merge gate's verdicts*): the same flag's
text for an unanswered item no longer says only to answer it, which left the flag standing. No kind, pass or fail,
id or other flag changes.

**v4.0 passes a gate sweep's lifts together** (TD-401; *The merge gate's verdicts*, *Edits*): `sweep_lifts_verdict()`,
`sweep_subject()` and `sweep_subject_parts()`. `subject_kind()` does not name the subject, so an older or
unchanged consumer passes nothing new.

**v4.0 lets a move or a join take out done cards' rank lines** (TD-401; *The rank*, *The board writer*): no reader
changes, and `prune` subjects read as before. `plan_rank()` (and `board.py rank`) under `rank` or `join` now takes
removals beside at least one line set, where it refused any, and names the set ids alone in the subject.

**v4.0 keeps what needs a person on its entry** (TD-407; *A moved ledger*): in a ledger at 4, the gate `step
(<person>)`, `parse_gates(moved=True)`, the header fields `Due`, `Asks again`, `Doer` and `Scope`, the sections
`Step`, `Last step`, `Recommended`, `Caveats` and `Covers`, the preamble lines, `person_gate()`,
`answer_standing()` and the flags named there. **A ledger at 4 with a `decision` gate now needs a `People:` line
listing its person**, or `gate-person-unknown` refuses a write that adds one; its `ask-missing` is
`gate-no-sentence`. A ledger below 4 is read as before; on one, only what was already malformed differs — a Log
line in one of the new shapes is read as that shape where it was a note or `malformed`. `migrate-body` also refuses
to make a label into `Step`, `Last step`, `Recommended`, `Caveats` or `Covers`.

**v4.0 reads what waits on a person from the entries alone** (TD-406, TD-413; *What waits on a person*):
`person_needs()` is new, one record for each gate of an open entry that names a person, with whose move it is and, in
a ledger at 4, all that is written with the gate; nothing a reader reads changes.

**v4.0 writes a person's question, step and answer on the entry** (TD-408; *Asking, stepping and answering*):
`ledger.py ask`, `step`, `answer`, `applied` and `new --last-step`, `--step` and `--question`, and the writer for an
answer whose asker is gone, each on a ledger at 4 alone; `delegate_problem()` judges an entry as it does an item; at
4 the board's `add` refuses any kind but `fyi`, `lift` and `set` refuse the board flags, and `set` refuses to drop a
`step`; `set --due` writes the `Due` header field. No reader reads anything new, and a ledger below 4 is written as before.

**v4.0 writes Done… and Back to design…** (TD-410; *Closing by hand and sending back to design*): `done_entry()`,
`design_entry()`, `ledger.py`'s `plan_done()` and `plan_design()`, and `ledger.py done` and `design` are new. Each
writes one of the two presses with no session between: `done` closes and archives the entry, lifting a `decision` on
it, and `design` sends it back to its design and logs that on the entry it is `Part of`. A ledger below 4 refuses
both and is written as before.

**v4.0 writes a covered part's gate with its question** (TD-412; *A covered part's gate goes with the question*): in a
ledger at 4, `ask`, `step`, `answer` and `applied` on the covering entry write its covered parts in the same write
(`covered_writes()`; `covered_parts()` lists them), so a caller commits every file the `Plan` changes; a question file
takes `**Covers:**`, `ask` takes `--release`, and `released` names the parts let go. A covered part takes no write of
its own on the gate: `answer`, `ask`, `step`, `applied`, `found`, `done`, `design`, a `lift` or `set` dropping the
decision, every way of archiving it, and a `set` that moves it out from under the entry are refused. So is a write that
would leave a part behind, a `lift` or `set` on the covering entry that takes off the gate its parts carry or an `edit`
of `Covers` that drops one, and any write but `ask` on the covering entry that would cover a part anew. A ledger below 4
is written as before.

**v4.0 gives a question with no answers one that lifts** (TD-446; *Moving a repo*, *Asking, stepping and
answering*): `take-board`'s entry of its own for a question, the part `migrate-body` parts and the writer for an
answer whose asker is gone write `**Answers:** Go | Not yet` and `**Lifts:** Go` where the question has no answers
an entry can offer, so the merge check no longer refuses the entry `gate-no-lift`. An entry already written
without them is not changed: write its question again with `ledger.py ask`. A part given them for having none still
takes the board's question for the same person, whose answers replace them.

**v4.0 takes a lifted gate's fields off** (TD-419; *Lifting a gate*): in a ledger at 4, a `set` or a `lift` that
leaves an entry with no person's gate takes `Due`, `Asks again`, `Doer` and `Scope` off it, where it left them. A
ledger below 4 is written as before.

**v4.0 closes a step found done, and holds what still waits on the person** (TD-414; *Asking, stepping and
answering*, *A moved ledger*): `found_gate()` and `ledger.py found`; in a ledger at 4, `archive_plan()` refuses an
entry carrying a person's gate with no answer standing, and `set` refuses `--override` and a reassign. No reader
reads anything new, and a ledger below 4 is written as before.

**v4.0 gates the live checks that waited on an archived entry** (TD-411; *A moved ledger*): in a ledger at 4 the
write that archives an entry puts `event (live-td<m>)`, with its section, in the entry's place on each open live check
`Blocked by` it, its check built from the `Live ref:` line. `live_checks()` and `live_gate_entry()` are new, and
`plan_archive()`, `plan_done()` and the last step's archive report `gated` or `let_go`. A ledger below 4 archives as
before.

**v4.0 leaves a bold opening that is no label** (TD-404; *The ledger writer*): `migrate-body` refuses an entry
whose bold opening runs on into its paragraph or whose closing `**` opens another bold run, where v3.5 respelled
it, putting a colon into the sentence and making the paragraph a section (`**12 open orders:** wait`). So
`**Why?** because.`, respelled before, is refused. No reading changes. A ledger migrated by an earlier copy keeps
what that copy wrote, which nothing flags: read its diff.

**v4.0 sweeps a moved ledger** (TD-417; *A moved ledger's sweep*): `sweep()` on a ledger at 4 files no item, returns
`builds` and `unnumbered` beside its lifts, closes a note 30 days old; `check_build()`,
`check_filed()`, `log_check_filed()`, `open_check_entry()`, `ledger.py check-build`, and the Log line `check filed:`,
a reserved prefix like the other moved ones. A ledger below 4 is swept as before.

**v4.0 files an entry about a lift that could not be written** (TD-420; *A moved ledger's sweep*): `check-build
--wrong unwritten`, with its own Fix and Done when. The `closed_lifts` argument of `sweep()`, the word `closed` and
the Log line's `, lift closed`, built for TD-417 and in no release, are gone.

**v4.0 files an entry with no number** (TD-409; *A moved ledger*): `unnumbered/` in a ledger at 4, which `load()`,
`person_needs()`, `check()`, `pickable()` and `v2_problems()` read; `ledger.py new --unnumbered` and `number`; the flag
`names-unnumbered`. A ledger below 4 is read and written as before: its `unnumbered/` is not read.

**v4.0 judges a person's write** (TD-415; *A person's write, judged*): `person_pr_verdict()` in `ledger.py`,
`person_subject()` and `person_subject_parts()`. The other verdicts are unchanged. Its actions `new` and
`left-answer` (TD-438) pass an entry filed with a step or a question, and the answer whose asker is gone.

**v4.0 moves a repo** (TD-416, TD-445; *Moving a repo*): `ledger.py take-board` and `take_board()` are new, and carry
a board's open items onto the ledger's entries, leaving its notes; it exits 1 while an item is listed for the session.
In a ledger that declares 4, `migrate-body` now parts two people's gates on one entry (`part_gates()`) and writes a
*Not yet* already given as `Asks again:`, reading the board's `People:` through its new `--board`. `migrate-body
--moved-from <commit>` writes the ledger's new `Moved from:` line, which `moved_from()` reads and without which
`take-board` refuses. `take-board` takes `People:`, `Answered by:`, `Delegates:`, `Not answers:` and the two sweep
stamps from the board's `README.md` to the ledger's (`move_preamble()`), so a consumer reads them there once the repo
has moved. Every entry an item is closed onto logs `moved from board item <id>`. A repo that has not moved is read and
written as before.

**v4.0 puts a move back** (TD-445; *Moving a repo*): `ledger.py take-board --put-back` and `put_back()` are new, and
write back, as the default branch now has it, each part of a move that the default branch has changed since it was
made, for `migrate-body` and `take-board` to carry over again; `moved_since()` names those changes. None of them reads
git: the caller hands in the files of the two commits. A repo that has not moved has no move to put back.

**v4.0 judges a moved ledger, and the move, by other rules** (TD-418, TD-447; *The merge check of a moved ledger*):
where the base declares 4, `tripwire()` and `uncovered_decisions()` read the ledger alone and ask for no board item,
and on the pull request that moves a repo (the head alone declares 4) a move takes no gate off and the migrate subject
exempts nothing. Their calls are unchanged; their kinds are not. `tripwire()` flags `tripwire-applied`,
`tripwire-found`, `tripwire-road`, `tripwire-covered` and, on a move, `tripwire-move`, beside `tripwire-unanswered`.
`uncovered_decisions()` returns refusals and no flags: `gate-no-sentence`, `gate-no-lift`, `gate-person-unknown`,
`gate-second`, `move-back` and, on a move, `move-from`, `move-board`, `move-board-line` and `move-log`. `moved_behind()`
is new and refuses `move-behind`; `uncovered_decisions()` does not call it, so a consumer's merge check reads the two
trees and calls it itself. A repo that has not moved, its head below 4 too, is judged as before.

**v4.1 judges a copied gate and a renumbered parent on a move** (TD-449; *The merge check of a moved ledger*): on the
pull request that moves a repo, a gate on a parted entry that the entry it was parted from still carries at the head is
a copy, and `uncovered_decisions()` judges it as a gate the pull request adds, where it passed as one already held. A
parted entry may also name a renumbered parent by its new number, in `Part of` and in its note, as well as by its old
one: by the new number, `tripwire()` and `uncovered_decisions()` did not count it as parted from that entry. Their calls
are unchanged, and no reading changes.

**v4.2 keeps a moved item's unread header lines** (TD-444; *Moving a repo*): `take-board` writes each line of an
item's header block that the reader takes nothing from into the Context of the entry the item goes to, where only the
archived item file held it, and lists an open item whose `Closed` does not read, where it wrote over the line. No
reading changes. An item already moved is not changed.

**v4.2 keeps a moved item's header values** (TD-481; *Moving a repo*): `take-board` writes in the entry's Context each
`Answers`, `Parts`, `Doer`, `Scope` and `Lifts` that reads and that the entry the item goes to has no place for, where
only the archived item file held it. No reading changes. An item already moved is not changed.

**v4.2 counts a parted gate once** (TD-450; *The merge check of a moved ledger*): on the pull request that moves a
repo, a gate that two or more parts of one entry hold is taken by one of them, and each other copy is judged as a gate
the pull request adds. It passed before, on as many parts as it was written on.

**v4.2 checks no value of a declared `Ask`** (TD-448; *The ledger*, `Fields:`): a ledger that declares `Ask` can
hold any question in the header field, so `set`, `new`, `ask` and `ask_entry()` write one that `check()` passes,
where it flagged, and a writer refused, a question whose first word the line did not list. The line is written and
read as before.

**v4.2 lets a renumbered entry gain a gate line** (TD-451; *The merge check of a moved ledger*):
`uncovered_decisions()` refused, as if added, each gate of an entry given another number in a pull request that also
logged a line of its gate. Such a gate is now one the entry held. No reading changes.

**v4.2 writes and judges a stage's mark** (TD-491; *Asking, stepping and answering*, *A person's write, judged*):
`ask --mark`, and the `mark` of `plan_ask()` and `ask_entry()`, end a question with the Log note `asked by the stage
record: <nonce>`, and `person_pr_verdict()` passes such a question, which took review. No reading changes.

**v4.3 takes an item edit's date from its caller** (TD-498; *Edits*): `edit_item()` refuses a `done`, `decide` or
`reply` with no `today`, where v4.2 wrote the local clock's date. `snooze` and `due` still need none, `board.py`
passes its own date as before, and nothing that is read changes.
**v4.3 names no consumer's command in a move's listing** (TD-502; *Moving a repo*): the why `take-board` lists an item
of another repo's entry with said to hand it there with `ao td add --repo`, a command only ShiftLead has. It now says
to file it in that repo's ledger, or ask that repo to. Which items are listed is unchanged, and no reading changes.

**v4.3 knows a renumbered entry's part** (TD-475; *Moving a repo*): after a `renumber` of the entry a gate was parted
from, `take-board` filed an item about that gate as a new entry, asking its person twice; `--put-back` left the part
standing; and an item that named no gate did not count who is asked on the part. Each knows the part by its `Part of`
now, whatever id the parted note names. `--put-back` also gives an entry renumbered since the move its old number back,
and refuses where it would remove an entry the move did not make and no commit holds. No reading changes.

**v4.3 keeps a left answer's offered answers where a label holds a bar** (TD-477; *Asking, stepping and answering*):
on a question with answers and no `Lifts`, `left-answer` in v4.2 wrote a bar in a lifting label bare into the `Lifts`
it made, and so offered `Go | Not yet` in place of the answers asked. v4.3 writes it `\|`. No reading changes. An entry
already written is not changed.

**v4.3 judges a renumbered entry that lost a gate line as new** (TD-507; *The merge check of a moved ledger*):
`uncovered_decisions()` took an entry under a new number, lacking a Log line of its gate that the base's entry had,
as holding that gate, where `tripwire()` took the gate as gone. It now judges the gate as one the pull request adds.
No reading changes.

**v4.3 counts no table row in a directory ledger** (TD-541; *The next id*): `ids_held()` took the first cell of a
table row as an id in either layout, so a table of data in an entry's body, holding a number shaped like an id,
raised the repo's next id for good. A counter that has already jumped stays where it is.

**v4.3 reads no table row as a summary row in a directory ledger** (TD-548; *The summary table*): `pickable()` gave an
entry with no `Priority` the one a table of data in another entry's body named beside its id, which moved it in the
pick order and dropped its `priority` flag, and `rows()` gave that table's rows. One-file ledgers read as before.

**v4.3 counts no heading of another's in a directory ledger** (TD-555; *The next id*): `ids_held()` took every
`## ABC-n: …` line outside an HTML comment as an id, so a body naming another system's record, or quoting a
heading in a code fence, raised the repo's next id for good. A counter that has already jumped stays where it is.

**v4.3 gives a renumbered entry's old number back wherever the renumber wrote the new one** (TD-514; *Moving a
repo*): `--put-back` rewrote back the numbered entry files alone, and only an id spelled exactly, so a file with no
number yet, or a hand-written `TD-20`, was left waiting on an id the put-back had removed. No reading changes.

**v4.3 escapes a bar in a moved item's kept `Lifts`** (TD-515; *Moving a repo*): the labels were joined as read, so
the one label `keep \| drop` was written in a Context as two answers. No reading changes.


**v4.3 writes a list, a table or a code block from the line under its section's lead** (TD-572; *A new entry*):
`new`, `edit` and the writers of a question's and a step's sections wrote the text's first line beside the label,
where Markdown opens none of the three, and a code block there was refused or left an entry that took no `note`.
No reading changes, and an entry already written keeps its shape until that section is written again.

**v4.3 says why a superseded blocker's chain could not be read** (TD-566; *Superseded and dropped*): where the chain
ends at another repo's entry and the resolver says why it cannot answer for it, the flag gives that cause and asks for
the dependent to be decided only if it cannot be cured, where v4.2 asked for a decision and gave no cause, and
`archive_plan()`'s refusal of such a successor gives the cause too. The flag's kind, level and block are unchanged.

**v4.3 holds `respace()`'s fixed keys given one at a time** (TD-568; *The rank*): `fixed` passed as a generator was
used up by the check of its keys, so v4.2 could rewrite a line's key across one it was told to hold. No reading
changes. A rank file already respaced is not changed.

**v4.3 reads an archived file in a put-back on Windows** (TD-561; *Moving a repo*): `take-board --put-back` keyed the
files of the two commits it is given with `\`, so it read an entry archived since the move as gone, and missed
archived board items. No reading changes.

**v4.3 plans one write of each file in a put-back on Windows** (TD-565; *Moving a repo*): `take-board --put-back`
named a file it wrote with `\` and the same file it read with `/`, so where it rewrote links it could plan a second
write of a restored file, from the text the file had before. No reading changes.

**v4.4 walks no unlisted id for a supersede's loop** (LB-586; *Archiving rewires*): `archive_plan()` read every id of
a `Blocked by` by its number, one with a prefix the ledger does not list among them, so it could refuse a successor
for a loop that does not exist. It now walks the listed prefixes alone, as `dependents()` reads them.

**v4.4 flags a step that runs past its line** (LB-589; *The body's shape*): in a moved ledger a `Step` or a `Last step`
with text past its lead's line is `field-lines`, as an `Ask` is, where `check()` passed it and the person was shown
its first line alone. Counted as the other body flags are, so one the ledger has stands and the writer refuses a new
one. `migrate-body` does not rewrite it. No reading changes. `body_problems()` takes `moved` for such an entry. A
ledger below `Ledgerboard: 4` reads as before, its Step being prose.

**v4.4 reads no sentence from below an empty line** (LB-592; *A moved ledger*): a data field's value is what stands
on its lead's line, and `person_gate()`, `person_needs()` and `gate-no-sentence` took the first words below a line
that held nothing, so the person was shown part of a line as their whole step, and no flag said the gate had no
sentence. An `Ask`, a `Step` and a `Last step` with an empty line now have no value, one whose line
opens a comment that closes further down among them, and `gate-no-sentence` names a gated entry with no sentence
beside its `field-lines`. A writer that gives a gate to such an entry is refused. An entry already written so is
now flagged: write the words on the lead's line.

**v4.4 keeps the person's note beside an answer** (LB-595; *The Log*, *Asking, stepping and answering*): `answer` and
`left-answer` take `--note`, `plan_answer()`, `plan_left_answer()` and `answer_entry()` take `note`, and it is written
`; note "<words>"` after the answer's closing quote. `log_line()` and `answer_standing()` give it apart from the
answer, and `person_needs()`' `answered` carries it. Nothing that decides reads it, and the merge check's
`person_pr_verdict()` and `tripwire()` make the write again with it. A line with no note is written and read as
before, with one exception: **an old answer line whose words hold `"; note "` now reads as an answer that ends there,
with a note.** For the same reason a moved ledger's writers of a quoted answer refuse such words. A consumer on an
earlier release reads a line with a note as one whose answer runs to the last quote, so vendor this release before
writing one.
