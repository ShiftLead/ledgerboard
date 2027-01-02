## Ledger entries and their edits (v2.2)

A v2 entry file is one entry, and the writers render it in one **canonical form**, so a tool can
tell an entry it would have written from one it would not. A reader reads either.

**The entry.**
- **The heading** is `## TD-n: title`.
- **The header block** is the lines after the heading's blank lines, up to the next blank line, as
  above. A writer needs every line there to be one `**Name:** value` field and each name to appear
  once, so an entry with a body has at least one field: its first paragraph is its header block.
- **The body** is everything after the header block. It is cut into **sections**. A section's **lead** is a bold
  run `**Name:**` (a name of one or more characters other than `*`, not starting with whitespace, its trailing
  whitespace trimmed, then the colon), opening a line at its first column that starts a paragraph; a
  paragraph opens the body or follows a blank line. The section runs through every following paragraph up to
  the next lead, so a Fix keeps its bullets. A paragraph inside a code fence opens no section: a fence opens on a
  line of three or more backticks or tildes (indented at most three spaces), and closes on a bare line of the
  same character at least as long. From v4.0 nothing else is a lead: a paragraph opening with a bold run with no
  colon, `**Done when**`, or with the colon after it, `**Done when**:`, opens no section, so it is prose of the
  section above it, and `check()` flags it (`lead-form`).
  - A lead's name is its bold text less the colon, matched by `field_key`: `Done when:` and `done when:` are one
    name.
  - A qualified lead (`**Fix (to design):**`, a dated `**Note (…):**`) is its own section, matched
    only by its whole text.
  - A body lead named like a field (`**Location:**` in the body) is a body section, never a field.
  - Text before the first lead is an unnamed section, kept as written.
- **Data fields** (v3.3; from v4.0 read so). A section the tools read a value from is a **data field**: its lead's line alone,
  `**Name:** value`, the value the line after the lead's bold run, whitespace trimmed. The format's are
  `Ask` (in a moved ledger `Step` and `Last step` too, *A moved ledger*); where *An entry's own answers* is in this SPEC, `Answers` and `Lifts` too, as that section reads them
  (on a gated entry, flagged there, never `field-lines`). Anything after the lead's line in a data field's section (a line glued below it,
  or a later paragraph before the next lead), or an empty value, is a fault, `field-lines`, and never read
  (a `Step` or a `Last step` differs where its line is empty: *The body's shape*). So an `Ask`, a
  `Step` or a `Last step` whose line holds nothing has no value to any reader, whatever stands below it, and in the
  body the words after a comment opened on that line and closed on a later one are no part of it (v4.4). `Context` is a
  reserved prose name, read as the Ask's context (*Text a person reads*). An Event section (*Events*) keeps its own two-line grammar. Every other section is prose, read only
  as text.

**Canonical form** (`canonical(text)`): line endings normalised to `\n` first, then
- the heading (its title stripped);
- one blank line;
- the header block in this order: `Priority, Type, Added, Owner, Kind, Status, Id take, Blocked by,
  Part of`, each spelled so. Then any other field, spelled as the file spells it, in the file's order — a
  `Waits` or a header `Location` among them (v2.7). A place in the order is a rendering rule, not a declaration:
  `Owner` and `Kind` are not the format's own fields; a retired field (*Retired words*) is kept where the other
  fields put it;
- one blank line;
- the body byte for byte, with its leading and trailing blank lines dropped and one trailing
  newline.

`canonical()` is idempotent. It refuses text that is not one entry: it must open with its one
`## TD-n:` heading outside HTML comments and close every comment, which is what `v2_problems()` asks
of a file. A v1 ledger is refused with *split first*. It also refuses a header block it would have
to lose or duplicate a line of, leaving that for a person to fix:
- a line that is not a field (a wrapped `Location`);
- a repeated field;
- a field written below the header block that the reader still lifts (a `Priority`, `Type`,
  `Blocked by` or `Part of`, in any spelling the header takes, and under a heading with no title any field *the header
  block* reads there);
- under a heading with no title, a first paragraph with no field in it, which the reader passes over.

Its rule: the result reads back the same id, title, fields and body, or nothing is written.

**A new entry** (`entry_text(tid, title, fields, sections, *, filed=None, declared_fields=())`) is that form. Its fields are one line
each, and an empty value is left out. Each section is written `**<name>:** <text>`, or with its text under its lead
(below); a first section with no name is the unnamed one, written as given. It is refused for an id that is not `TD-n`, a
title that is empty or more than one line, a field that would not read back as one line or is named
twice, and sections that would not read back as given (a section's paragraph that opens with a lead,
`**Name:**`, would start a section of its own; from v4.0 one that opens with any other bold run is written as prose,
which `check()` flags, `lead-form`). From v2.8 it also refuses a field named `Title` or `Log`, and a section named
`Title` or a header name (*edit*, below), the ledger's `Fields:` names given as `declared_fields`. A `Blocked by` is written as the writers write it (*The ledger*):
its ids, then its gates in their order. With `filed` (v2.4: `today`, `who`, `session`, `words`, and
optionally `while`), it writes the entry's Log: the `filed by` line, then one `gate added: <gate>` line
for each gate its `Blocked by` is filed with, in their order, so a gate ages from the day it was filed. A filed entry's `Added` is the date
alone and its Status, if given, is `Open`, since their words go in the Log; either otherwise is
refused, as is a section named Log.

**A section that opens with a list, a table or a code block** is written with its lead alone on its line and the
text from the next, since Markdown opens none of the three in the middle of a line. A list item is a bullet (`-`,
`*`, `+`) or a number with `.` or `)`; a table is a first line with its delimiter row, which holds a `|`, under it; a
code block opens with its fence. A list item that cannot interrupt a paragraph, one numbered other than 1 or an
empty one, has a blank line after the lead. Every writer of a section's text does so: a new entry, `edit`, and
*Asking, stepping and answering*'s. A section a tool reads from its lead's line (`Ask`, `Step`, `Last step`,
`Covers`, `Lifts`, `Answers`) and an `Event` section keep their text on that line, as does text that opens any
other way. A section already written keeps its shape until it is written again: `canonical()` does not move it.

**The Log (v2.4)** is an entry's dated history, a body section led `**Log:**` whose lines follow
the lead, one per line, each `- YYYY-MM-DD: words`, oldest first. It is always the body's **last**
section. Its lines are read with HTML comments dropped, as the rest of the ledger is (v4.0, TD-274): a line inside a
comment, or a comment's own `<!--` and `-->` lines, is no Log line to `log_lines()`, `log_problems()`, a gate's age or
when a gate was added (below), so an entry's own text reads as `check()` and the sweep read it. A writer still keeps
the comments it is given. Every writer of a Log line refuses the caller's words that hold a whole comment
(`<!--` … `-->`), since the line would not read back as written (v4.0): `note`, a new entry's `filed` words, the why of
`archive` and `reopen`, a lift, a reassign and a board answer's lines. A comment the entry already holds, as in a
Status note lifted into the Log, is kept as it is. `check()` flags a section after it, or a second Log
(`log-not-last`), and a line that is not
`- YYYY-MM-DD: words`, that opens with a writer's prefix but not in its shape, or (v4.0) whose date is no day of
the calendar, as `2026-02-30` is not (`log-line`). Both
are errors on an entry this edit changed (its whole text, not only its header) and information on a
standing one. `check()` notes (ℹ, `misplaced-name`, v2.8) each misplaced section (*edit*, below) and each **misplaced
field**: a header field named `Title` or `Log`. It is never an error: `edit`'s `remove` and `set`'s empty value clean
them. An entry `canonical()` refuses is not read for it. `check()` reads the Logs of the open entries, not the archive's. A writer that appends to the Log refuses one that is not last, and `edit` and
`archive` put a section they add before it.
- **Every ledger date is the UTC date.** The entry writers take a date, `YYYY-MM-DD`, or an aware
  datetime, which they turn into its UTC date; a naive datetime is refused, since its zone is unknown.
  A fixture carries no datetime, so this rule is held by the unit tests.
- **The writers' lines have fixed shapes**, which `log_line(line)` reads (`log_lines(text)` reads an
  entry's Log). Each line's words after the date are one of these. `who`, a session and a host are
  tokens of `[A-Za-z0-9_.@/-]+`. A gate is `decision (<person>)`, `until YYYY-MM-DD` or `event
  (<name>)`, with `<name>` of `[a-z0-9-]+`. An id is `TD-n` or `<repo>#TD-n`. A quoted label or words
  run from the opening `"` to the line's **last** `"`, so they may hold quotes.
  - (v4.4) **A note** is the person's own words beside an answer: `; note "<words>"` right after the answer's closing
    quote, on a `gate lifted` answer line, a `kept waiting` line (before `; asks again <date>`) or an `answered` line.
    An answer with a note ends at the line's first `"; note "`, and the note runs on to the last quote, so it may hold
    anything one line holds. `log_line()` gives it as `note`, apart from `label`, and gives no `note` for a line with
    none. No writer of a quoted answer in a moved ledger takes words that hold `"; note "`.
  - `filed by <who>, session <s>[, while <id>]: "<words>"`. `while` names the entry being worked on
    when this one was found; it never affects pickability.
  - `gate added: <gate>`.
  - `gate lifted: decision (<person>) — by <who>; answer "<label>"`, or the same with `event
    (<name>)`. Either may end with one of `; board <repo>`, `; no board item` or `; shared board item
    left open`.
  - `gate lifted: decision (<person>) — by <who>; override: <why>`.
  - `gate lifted: event (<name>) — by <host>; <check-type> passed; <evidence>`.
  - `gate lifted: until YYYY-MM-DD — by <host>; date reached`.
  - `gate lift skipped: <id> no longer carries <gate>`, the gate a `decision (<person>)` or an `event (<name>)`.
  - `kept waiting: <gate> — by <who>; answer "<label>"`.
  - (v3.4) The `gate-lifted` answer shape and the `kept-waiting` shape read `by <name>[ for <name> (<name>)]`: with
    ` for`, the first name is the delegate, the second the person, the third the scope (`gate lifted: decision
    (pat) — by director for pat (merge-line); answer "Merge"`). `log_line()` returns `by` as the person, with
    `delegate` and `scope` on every record of those two shapes (`null` on an undelegated line) and on no other
    record.
  - `gate reassigned: decision (<a>) → decision (<b>) — by <who>; <why>`.
  - `archived: <Status word> — <why>`, `reopened — <why>`, and `was: <Status>`.
  - `retitled: was "<title>"` (v2.8), the title the heading held before `set` changed it.
  - Any other words are a note, kept byte for byte, an unknown tool's line among them.
- **The writer prefixes are reserved:** `filed by `, `gate added:`, `gate lifted:`, `gate
  reassigned:`, `kept waiting:`, `gate lift skipped:`, `was:`, `archived:`, `reopened —`, `retitled:` (v2.8), and
  (v4.0), in any ledger, the moved ledger's `answered:`, `asked again:`, `gate applied:`, `gate found done:`,
  `sent back to design` and `check filed:` (*A moved ledger*). `note` refuses words that begin with one ("reopened
  the thread" is still a note), and a lifted Status note that would is written `note: <text>`.
- **A gate's age** (`gate_age(text, gate)`) is the date of the latest `gate added`, `kept waiting` or
  `gate reassigned` (to it) line for that gate, a person's name compared in any case. With none, it
  is the first Log line's date, then the `Added` date. A date that is no day of the calendar is skipped in each
  (v4.0): the latest of the gate's lines, and the first Log line, are taken among those whose date is a day, and
  an `Added` that is none gives no age, so the sweep asks nothing about that gate's age.
- **When a gate was added** (`gate_added(text, gate)`, v2.5) is the date of the last `gate added` line for
  that gate in the Log's order (never by date), compared as for its age, or none: none too when a `gate
  lifted` line for the gate follows that line in the Log, or when the Log cannot be read. Unlike its age, it
  never falls back: none too when that last line's date is no day of the calendar, even after an earlier `gate
  added` line whose date is one, since a count from the earlier day would take in what came before the gate was
  added again. A `gate lifted` line counts whatever its date.
- **Status notes become Log lines** through `status_notes_to_log(text)`, which `note`, `archive` and
  `reopen` run before they write:
  - It reads the Status as `<Word>[.] [YYYY-MM-DD] [by <id>] [[:] <tail>] [ — was: <Status>]…`,
    where `<Word>` is a known one: `Open`, `Resolved`, `Superseded`, `Dropped`, or one v2.7's
    `migrate` maps (`Designed`, `Built`, `Partly`, `Live`, `In`, `Done`, `Moved`, `OBE`), in any case,
    not in bold, and followed by its end, a `:`, its date or `by`, or by a `.` and then any of those or
    whitespace. A date or `by <id>` in the head is followed by the end, whitespace or a `:`. A lowercase
    `by` and whitespace straight after the word, its `.` or its date always begins a `by <id>`, so with
    no id there the Status is prose. So the words of `Resolved. Shipped it` are a tail, lifted, and the
    Status is left `Resolved.` (v4.0); `In progress`, `Open, held`, `Open.held`, `**Open** x`,
    `Resolved 2026-10-03.`, `Open 2026-01-01T10:00`, `Resolved by hand` and `Resolved. by hand` are prose,
    and nothing is lifted from them.
  - The tail becomes **one** Log line, verbatim (a date inside it stays prose), dated by the Status's
    date, else the `**Resolved:**` line's, else `Added`'s. Each `— was:` segment becomes its own `was:
    <Status>` line, dated by its own date or the same fallbacks.
  - The lines go in among the Log's by date, after any line of an equal date, and the Status is left
    as `<Word>[.] [YYYY-MM-DD] [by <id>]`.
  - A Status with nothing after its head (`Resolved 2026-01-05`): nothing is lifted, and there is
    nothing to keep. `note` leaves it as it is; `archive` and `reopen`, which replace it, drop it and
    copy nothing into the Log.
  - An unknown word (a bold or prose Status), or text with no date to give it: nothing is lifted.
    `note` leaves such a Status as it is; `archive` and `reopen`, which replace it, first copy it whole
    into one `was: <value>` line, dated by the fallbacks, else today.

**The body's shape** (v3.3). `check()` flags four kinds on each open entry's raw body, cut at `## ` headings
outside HTML comments: `lead-form`, a paragraph that opens with a bold run that is not a lead (no colon, the
colon after the bold, no name, or a name opening with whitespace; it opens no section), its message naming
the strict spelling and rewording; `glued-lead`, a line at its first column, outside a fence and the header
block, that opens with `**Name:**` but starts no paragraph (a comment-only line above it is text), and an `Ask`
lead after up to three spaces or after a `>` prefix (up to three spaces before each `>`, any spaces or tabs after
it, nested or not; a tab-indented Ask is not flagged); `fence-open`, a fence the body never closes (fence lines inside a
comment count, as the writers read them); and `field-lines`, an `Ask` with text past its line (comment-only and
in-comment lines aside) or with no value once comments are dropped; and in a moved ledger (v4.4) a `Step` or a `Last
step` with text past its line, whether or not its line holds a value (one with no words anywhere is not `field-lines`:
`gate-no-sentence` names it on a gated entry). A lead on a line inside a comment is never
flagged, by any of the four (v3.6: an `Ask` in a commented-out template). An `Ask` whose lead's line starts inside a
comment is not the entry's Ask to the gate sweep or to `migrate-body` (v3.6): the sweep reads the first `Ask` whose lead
is outside every comment, or the title where there is none (where that is empty too, *The gate sweep* gives the words),
and `migrate-body` counts and rewrites only such Asks. It stays a section to the writers. So with a `Context` (v4.0,
TD-262): the sweep reads an entry's `Context` with HTML comments dropped, so one whose lead lies inside a comment is
none and the first outside every comment is the entry's, and `migrate-body` counts only a `Context` whose lead's line
starts outside every comment when it refuses one beside an Ask with more to move. A bold run anywhere else is prose.
Faults are counted per key (entry, kind, and the lead's `field_key`; entry and kind for `fence-open`), each flag's text
carrying its ordinal (*the 1st*) and no line: with no `old` all are ℹ; with `old`, the count `old` has of a key is ℹ and
the rest errors, an entry absent from `old` counting from 0, one `old` cannot read all ℹ, and where `old` has
`fence-open`, its other three kinds ℹ. The archive is not read. The ledger writer refuses an edit that makes one new;
`migrate-body` cures or refuses each, but for a `Step`'s
and a `Last step`'s `field-lines`, which it leaves: mend those by hand.

**The archived entry.** An entry archived as done has the Status `Resolved YYYY-MM-DD` (its why in
the Log's `archived:` line, v2.4), and its Fix replaced by one line, `**Resolved:** YYYY-MM-DD (PR #n) — <pointer>`,
which is its body's only `**Resolved:**` section. The pointer names the doc, test or code that now carries what lasts,
and is optional, as is the PR (with no PR, the parenthesis is left out). An entry archived with nothing lasting to move
keeps its Fix and has the line after it. An entry overtaken by another has the Status `Superseded YYYY-MM-DD by TD-n`,
and its Why and Fix stay as written; it has no `**Resolved:**` section, nor has a Dropped entry (v4.0). A `Resolved`
header field, the older form of the line, is a retired error (v3.0).

**The closed Status set** (v2.7). An entry's Status is `Open` in the ledger, and in the archive `Resolved
YYYY-MM-DD`, `Superseded YYYY-MM-DD by <id>` (`TD-n` or `<repo>#TD-n`) or `Dropped YYYY-MM-DD`, exactly as the
writers write them: nothing before or after, one space between parts, a real date. Any other value, or none, is
an error on every entry, open or archived, of a ledger that declares major 2 (`status`, `status_problem()`), never
standing, with or without `old`; on a v1 ledger it is ℹ. Its text names the form the entry's place takes and
the value's first word when it has one, with what replaces a retired or misplaced word, never the whole value, and
ends *v3.0 reads no other form: on an open entry write `Open` with `set`, on an archived one by hand, then
`ledger.py fmt TD-n`*. What a reader reads of an archived blocker's Status (*Superseded and dropped*) is unchanged, so
another repo that has not migrated still reads as before. `status_problem(text, *, archived)` gives the problem of one
entry's Status against the four forms (*The closed Status set*), or None.

**Edits** (`edit_entry(text, action, *, today, …)`, one of `ENTRY_ACTIONS`) take one entry's text
and return it in canonical form. Each is refused for an entry `canonical()` refuses (a v1 ledger:
*split first*). It is also refused unless the result reads back exactly the change meant, and
nothing else: the same id, title, fields and sections but for the change. A header field the edit leaves
as written is compared as the reader reads it, comments dropped, so an HTML comment closed on its line
refuses no edit (v4.0, TD-370, TD-375); an edit that keeps a field whose comment is closed further down is
refused. A `rename_ref` keeps the comments of the `Blocked by` and `Part of` it rewrites (v4.0, TD-377): an id
inside a comment is no reference and is left as written, the values are compared with their comments dropped, and
a `Blocked by` that loses a second copy of an id is written with its comments after its items. A `rename_ref` of
a `Blocked by` that holds a comment not closed on its line is refused, naming the field. An edit that rewrites
the body joins its sections with one blank line, and is refused when an HTML comment there spans
paragraphs. The date is the caller's (`today`, a date, `YYYY-MM-DD` or an aware datetime, written as its UTC date; a time is never written, and a naive datetime is refused), and
an argument the action does not take is refused (`today` is taken by `note`, `archive` and `reopen`, which
require it, and from v2.5 by `set` and `edit`, which require it only to date a gate or (v2.8) a retitle). What a field's value means (a
vocabulary, a `Blocked by` item, a cycle) is `check()`'s, which the caller runs on the result.
- **set** (`fields`): sets each field, in its place, or adds it where the order puts it; an empty value removes
  it. A value is one line. A `Blocked by` (v2.4) is written with its ids, then its gates in their order. A value
  holding an item the grammar does not read is written as given, for `check()`.
  From v2.5, `set` takes an optional `today`, and a `Blocked by` that adds a gate the entry did not carry
  needs it: it also appends `gate added: <gate>` to the Log for each, in the order the gates are written,
  dated `today`, making the Log at the end of the body if there is none (a Log that is not last is
  refused, as for `note`; the Status's notes are not lifted). A gate it keeps is not logged again, and a gate the value names twice is
  logged once, as first written. **The
  gates the entry carried** are the `gate_items()` of its `Blocked by` as read, HTML comments dropped (a comment
  beside a gate hides none, and a gate inside a comment is not carried), compared by `_gate_key` (a person's name in any case), so
  `Decision (kim)` rewritten `decision (Kim)` is kept.
  From v2.8 `set` takes `title`, which replaces the heading's title, and `fields` may then be empty. The new title
  is stripped and refused when empty, more than one line, or holding `\r` or `<!--`. One equal to the entry's title
  as read changes nothing. Any other is written `## TD-n: <title>` and logs `retitled:
  was "<old title>"`, dated `today`, which it then requires, ahead of any `gate added` line; the Log is made and
  refused as above. The file keeps its name. `set` refuses a non-empty value for a field named `Title` or `Log`.
  From v3.1 it refuses a non-empty `Ask` field it adds or changes when the `Blocked by` it leaves names no decision
  (*The ledger*, `decision-missing`): an Ask is what a decision waits on, so the gate comes first. Every check `set`
  or `edit` makes of the entry's `Blocked by` (the Ask's refusals and removals, and the `host-log` new wait below)
  reads it with its HTML comments dropped, as *The gates the entry carried* does (v4.0, TD-387): a comment beside a
  gate hides none, and a gate inside a comment is none.
- **note** (`words`): lifts the Status's notes (above), then appends `- YYYY-MM-DD: words` to the
  Log, making it at the end of the body if there is none. It is refused if the words begin with a
  writer's prefix or are more than one line.
- **edit** (`section`, `words`; v2.8 `remove`, `declared_fields`): replaces the named section's paragraphs, keeping its lead as
  written, the new text on the lead's line or under it as *A new entry* says. A section the body lacks is added after the first Why, else before the first Done when,
  Related or Log, else at the end; from v3.3 a missing `Context` is added right after the first Ask instead,
  where the body has one (the Ask's context follows it). It is refused when two sections have the name, and for the Log,
  which only its writers write. From v2.8 it refuses to add a section named `Title` (the heading's: `set` retitles),
  a **header name** (`Priority`, `Type`, `Added`, `Status`, `Blocked by`, `Part of`, `Escaped from`, `Id take`, (v4.0) `Tracker`, and
  each name the ledger's `Fields:` line declares, given as `declared_fields`). A section the body has is
  replaced whatever its name. From v3.1 it refuses to write an `Ask` section, replacing it or adding it, on an
  entry whose `Blocked by` names no decision (as `decision-missing` counts one): the writer's `set --ask` writes
  the gate and the Ask together (*The ledger writer*), and an entry that already has an Ask may take its gate
  first. An answered entry's Ask (*The ledger*) is therefore never rewritten while ungated. With `remove` (v2.8)
  it removes a **misplaced section**, one named `Title` or a header name, and (v3.1) the `Ask` section, or (v3.6) the
  `Answers`, `Lifts` or `Context` section, of an entry
  whose `Blocked by` names no decision (as `decision-missing` counts one, *The ledger*); it is refused for any
  other section, for one of those four that is not misplaced while a decision holds or that the entry lacks, for a header name the entry's header
  lacks (`set` it first), and with words. Names compare as leads do, so a qualified lead is never one. From v2.5, `edit` takes an optional `today`. Replacing or adding an
  `**Event (<name>):**` section for a gate the entry carries, when its check becomes `host-log` or its
  `host-log` source, kind, count or text changes (read by `parse_check()`, so spacing alone is no change),
  appends `gate added: event (<name>)` to the Log, dated `today`, which that case requires: a changed question
  is a new wait. The Log is made and refused as for `set`.
- **archive** (`why`, and `pr`, `pointer`, `as_is`, or else `superseded_by`, or else `dropped`) lifts the Status's
  notes, then writes the archived entry, above, with the Status `Resolved YYYY-MM-DD` and the Log
  line `archived: Resolved — <why>` (or `Superseded YYYY-MM-DD by TD-n` or, v2.4, `by <repo>#TD-n`, and
  `archived: Superseded — <why>`; or, v2.4, `Dropped YYYY-MM-DD` and `archived: Dropped — <why>`, with no
  `**Resolved:**` line, since nothing replaces it). A superseded or dropped entry keeps its Why and Fix.
  The caller asks `archive_plan()` first, and rewires the dependents it names in the same change. `pr` is the forge's number or None; with None, a pointer holding `#<digits>` is refused,
  since a reader would take that for the PR.
  - An earlier `**Resolved:**` section, one a reopened entry kept from its first archive, is removed on every path
    (v4.0): a Resolved entry's line replaces it, never doubled, and a superseded or dropped entry is left with none,
    so no archived entry says it was resolved unless its Status does. The Log's `archived: Resolved` and `reopened`
    lines keep that history. An entry holding a `Resolved` header field is refused (*move it with `edit --section
    Resolved`, then remove it with `set`*).
  - With no section named exactly Fix, the line goes at the end of the body, before the Log, and a
    qualified Fix lead is left alone.
  - A missing Status is added.
  - It is refused if two sections are named Fix.
- **reopen** (`why`): lifts the Status's notes, then sets Status to `Open` and logs `reopened —
  <why>`. The `**Resolved:**` section stays as history while the entry is open, and the caller writes a new Fix
  with `edit`; the next archive removes it, whatever the path.
- **renumber** (`new`) rewrites the heading's id to another number; Log lines are history, and keep
  theirs. **rename_ref** (`old`, `new`) rewrites that id in `Blocked by`, `Part of` and a `filed by`
  line's `while`, never other Log prose. With `same_entry` (v4.0: the two ids are one entry's, as a renumber's
  are) it rewrites it in `**Covers:**` too, reading the list as covering does: comments dropped, then the first
  line with words after the lead, split at its commas. Each item there with `old`'s number, under any prefix, is
  written `new`; comments and other words are left as written. It is refused where the list would still read the old
  number (a comment inside the id, say). An archive as Superseded passes no `same_entry`: a successor is another entry, which a
  question covers only once `ask` names it. A local id matches by number; another repo's id matches as
  `<repo>#TD-n`. A `Blocked by` that then names an id twice keeps its first copy (v2.4).

**Lifting a gate** (v2.4) is one text edit, `lift_gate(text, gate, by, *, answer, evidence, suffix, override,
today, people, answered_by)`, which every route writes: a person's answer through the `set` route, a host's
event and `until` lifts, the cross-repo decision lift, and the decide lift (*The board*), which composes it.
It removes the gate from the open entry's `Blocked by` (an emptied field is removed unless it holds an HTML
comment, *Comments in the header*; the other items keep their order, canonical when all are readable) and appends the matching `gate lifted` line, dated `today` (the UTC
date), with the gate as the entry writes it (its person's spelling) and `by` as given. Its inputs match one
shape exactly, and anything else is refused:
- **a decision:** `answer`, and at most one `suffix`: `board <repo>` (the item is on another repo's board),
  `no board item` or `shared board item left open`. `by` is the gate's person, compared case-insensitively,
  unless the caller passes the board's `People:` as `people` and `Answered by: any`, when it is anyone listed.
  Or `override`, its why required, when `by` may be any person: `gate lifted: decision (<p>) — by <who>;
  override: <why>`.
- **an event lifted by a person** (from a sweep's item): `answer`, with `by` on `people`, which is then
  required. No suffix.
- **an event lifted by a host:** `evidence`, `<repo>#<n>` for a `pr-merged` check (its own repo and PR),
  `<repo>@<sha>` for `file-contains` and `ref-includes` (its own repo, and the commit the file or ref was read
  at), or, for `host-log` (v2.5), its own source then `/` and the record's id (holding no empty, `.` or `..`
  segment), or `@` and the record's UTC time as `YYYYMMDDTHHMMSSZ`, a token of `[A-Za-z0-9_.@/-]+`; the check type is
  read from the entry's `**Event (<name>):**` section, never passed in. `by` is the host's token.
- **`until D`:** none of them; `today` must have reached D.

`lift_gate()` and `decide_lift()` (v3.4) also take `delegate` and `scope`, which only change the Log line they
write to the delegated form (*The ledger*'s Log shapes): `gate lifted: <gate> — by <delegate> for <by> (<scope>);
answer "<label>"`; every comparison they make is of `by`, the person. `lift_gate()` refuses a delegate on the
override, check and date shapes and with the `board <repo>` suffix, a delegate outside the person grammar or equal
to `by`, and a delegate without a scope or a scope without a delegate; `decide_lift()` refuses the same on the
`kept waiting` line it writes.

**Comments in the header** (v4.0, TD-377). A lift and a reassign compare the header fields they do not rewrite
as *Edits* does, comments dropped, and keep them as written. A `Blocked by` they rewrite keeps its HTML comments,
after its items in the order written (a comment alone when the last item goes), and one that holds a comment not
closed on its line is refused, naming the field. The `set` route keeps them the same way (v4.0, TD-385): a `set`
that lifts or reassigns writes the value it was given and then those of the old field's comments that the value
does not already hold, so a comment the caller repeats is written once; where the value is empty they stay alone.
A `set` that drops no decision replaces the field, its comments included, as it does any
field. A line that only logs (`kept waiting`, `gate lift skipped`)
leaves `Blocked by` as written.

**A lift in a moved ledger takes the gate's fields** (v4.0, TD-419; *A moved ledger*). In a ledger at 4, a `set` or a
`lift` of the ledger writer that leaves an entry, which carried a person's gate, with none takes `Due`, `Asks again`,
`Doer` and `Scope` off it, in the same write, one the `set` itself gives among them. While a person's gate remains
they stay, and a ledger below 4 keeps them. The writer does this: `lift_gate()` reads no ledger's version and leaves
them.

A waiting-only answer (*The board*) is refused, as is a gate the entry does not carry and an archived entry.
**The reassign** (`reassign_gate(text, frm, to, *, by,
why, today)`) replaces `decision (<frm>)` by `decision (<to>)` and logs `gate reassigned: decision (<frm>) →
decision (<to>) — by <by>; <why>`, which resets the gate's age. It is refused for the same person in another
case, an entry that does not carry `frm`'s decision or already carries `to`'s, and an empty why. A lift's or a
reassign's words (`answer`, `override`, `why`) that hold a whole HTML comment are refused (v4.0, *The Log*). Who may run a
lift, a reassign or an override (a session a person started), and whether `to` has a board, are the
consumer's to check.

Moving a file into `archive/` or back, and the relative links that move with it, are the ledger writer's (*The ledger writer*).

**A change to the canonical form is a minor release**: each consumer reformats its entries once,
when it takes that release.

`ask_gate(text, person, ask, context, answers, lifts, nonce, today, declared_fields=())` (v3.6) is one entry after a
tool asks a person about it: `decision (<person>)` added to its Blocked by with every earlier item kept, its Ask,
Context, Lifts and Answers written (replacing earlier ones), and the Log note `asked by the stage record: <nonce>`.
The Blocked by keeps its HTML comments, after its items in the order written, as a lift keeps them (v4.0, TD-383,
*Comments in the header*).
It refuses an archived entry, an `ask` or `context` that is not a string, `answers` or `lifts` that is not a list of
strings, `declared_fields` that is not a tuple, list, set or dict of strings (a dict's keys), an entry whose Blocked by holds any decision (`decision (<p>)`, a retired item, or an unreadable item
matching `decision\b` at its start in any case), one whose text already contains that note, a person that is not a
`PERSON` or is a retired role, a nonce that is not a string of one or more characters, none of them Unicode whitespace, that encodes as UTF-8, a nonce the Log note writer refuses (such as an unclosed `<!--`), a text that is not one entry, and one whose Ask is a header field or a declared field.

