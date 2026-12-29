## The ledger

A ledger is a Markdown file (by convention `docs/technical_debt.md`) with an archive beside it
(`docs/technical_debt_archive.md`). HTML comments are not read: a seed's commented-out example
entry is not an entry.

**An entry's id** (v4.0, TD-389) is `<PREFIX>-<n>`: `TD-160`, or `SL-161` in a repo that has taken a short name of
its own. **Where this text writes `TD-n` or `TD-NNN`, an entry's id is meant, whatever its prefix.**

- **The line.** A preamble line in the ledger's `README.md`, `Prefix: SL`, or `Prefix: SHL, SL` with the current name
  first and every name the repo has had after it. A name is two to six capital letters, `[A-Z]{2,6}`. `TD` is never
  written on the line, since every ledger reads it. These are refused, being words that stand before a number in
  ordinary text (`REFUSED_PREFIXES`): `AES BASE CP CVE CWE EC GMT GPT HTTP IEEE IPV ISO MD PEP PR RFC RSA SHA SSL
  TLS USB UTC UTF`. `prefixes(ledger)` gives a ledger's, the current one first and `TD` last: `("TD",)` with no line.
- **The version.** A ledger with the line declares `Ledgerboard: 4` (*Versions*). One that declares 4 with no line is
  valid and is on `TD`. A ledger with no line reads and writes as before.
- **The faults**, each an error of `check()`, never standing and never a skip: `prefix-line` (a second line, or a name
  that is empty, not `[A-Z]{2,6}`, `TD`, refused or listed twice); `prefix-version` (a line under a major below 4);
  `prefix-unlisted` (an entry, open or archived, spelled with a prefix the line does not list: it is read all the
  same); `prefix-dropped`, in its place where the ledger before the edit (`old`) listed it, so a name leaves the line
  only where no entry is spelled with it. A file whose heading's prefix is not its name's is `v2_problems()`'s, as a
  number that is not its name's is.
- **The number alone tells two entries of a repo apart.** Ids match by number, as `TD-7` and `TD-007` do, so one
  ledger holds one entry per number whatever its prefix. The prefix is the entry's own spelling, the one its heading
  and its file name carry.
- **Where a field or a name can hold only an id** (a heading, a file name, `Blocked by`, `Part of`, `Parts:`, a rank
  line, a take's subject, a queue, lift or question subject, a Log line's ids) it is read by its shape. A listed
  prefix that is not its entry's finds that entry. `check()` flags it in `Blocked by`, `Part of` and a `Status`'s
  successor, `wrong-prefix` (ℹ, an error on an entry the edit changed, and on one the edit archived), and on a rank
  line (ℹ, kind `rank`). **A board's `Parts:`** is not `check()`'s to read: the board writer flags it as it decides
  the item (an item note, `ℹ`), and lifts the entry it finds.
- **A prefix the ledger never had finds nothing**, whatever its number, and is named with the prefixes there are: a
  `Blocked by` item keeps its block (`blocked-unknown`) and no archive rewrites it, a `Part of` names no parent
  (`part-of-item`), a successor is not followed (`wrong-prefix`, ⚠), a rank line is not read and hides no other line
  (`rank`; `rank(text, names)` given `prefixes()`, as `pickable()` and `respace()` read it), a `Parts:` id is a fault of `parts_problems()` that `decide_lift()` refuses, and the writers refuse one
  typed (`--parts`, `--while`, `rank --set` and `--drop`). It is no edge either: it joins no card, is on no waits-on
  cycle and holds back no parent's archive.
- **Prose** (a title, a body, a board's `Context`) reads a bare id only for `TD` and the ledger's own prefixes, in
  capitals, so `UTF-8` and `SHA-256` are words, and so is `LB-4` where the ledger does not list `LB`. A name other
  than `TD` is never read out of the tail of a longer capital word (`XSL-9`). `<repo>#<id>` is read by shape, the
  repo saying what it is. The resolver answers one whose prefix that repo does not have as `unresolved`, naming the
  ones it has; or its mapping gives that repo's `prefixes`, and the module does so for it.
- **A board and an archive read alone** carry no line. `prefixed(names)` is a scope inside which prose reads those
  names too: a caller passes what `prefixes()` gave. The functions that are given the ledger or its entries open one
  themselves (the merge gate's verdicts from their trees; `sweep()`, `covers()`, `closes()`, `decide_lift()` and
  `parts_problems()` from the entry texts' headings, so a listed name none of them is spelled with is the caller's
  to open: `covers()` given a part spelled `TD` of an `SL` parent reads `SL-1` in a Context only inside one), and the
  board writer opens one from `ledger/` beside the board, or
  `--ledger`. A consumer that calls `context_refs()`, `item_file()`, `edit_item()`, `board_problems()` or
  `title_problems()` itself opens it, and so does one of `edit_entry(…, "rename_ref")`, which rewrites `TD`, the old
  id's prefix, the new one's and the scope's.
- **Writing.** A writer spells an entry's id as its heading does. An id typed as an argument (`ledger.py`'s entry and
  its `--blocked-by`, `--part-of`, `--superseded-by` and `--while`; the board writer's `--parts` and `rank --set`)
  takes any case, and one typed with another of the ledger's prefixes is written with the entry's own. An id spelled
  with its heading's prefix is written as given, its padding too.

**Entries.** An entry starts at a `## TD-NNN: title` heading and runs to the next `## ` heading of
any kind. Its id is `<PREFIX>-<n>` (*An entry's id*), the number zero-padded to three digits by
convention, assigned in order, never reused. The title is the rest of the heading's own line: one that is
empty, or only an HTML comment, reads as an empty title, and the lines below it are the entry's as under any heading (v4.0). A title written on a line below its
heading is never read as the title, and *the header block* says what is read past it.

**An entry an edit changed** is judged against its old self: `check()`, given the ledger before the edit (`old`),
matches the two by their ids' number, so `## TD-12` made `## TD-012` is the same entry, and the padding of the id in
its heading is no change to its text (v4.0). Where one ledger spells a number two ways, the same spelling matches
first, and an entry `old` lacks beside one it has, still spelled as it was, is new. Padding an id anywhere else (a
`Blocked by`, a link) is a change to the entry that holds it. **Its fields changed** where the fields `check()` reads
for it differ from its old self's: each field's name and its value as written, a `Priority`, `Type`, `Blocked by` or
`Part of` read from below the header block among them (*The header block*). They are compared as read, not as text:
reordering the header's lines, respelling a name (`blocked-by`), adding a line that is no field, or moving a field
below the header where it is still read changes no field, and a line below the header that is not read (the header
already says that field) changes none either.

**A run** (TD-388) is one command, or in a long-running process one write. Inside one (`one_run()`) `entries()`
parses each different text once, handing every caller records of its own, and `check()` judges once each state it is
given: the same ledger, archive, `old`, rank text, day and resolver (the same object, not an equal one). Nothing kept
outlives the run, since a resolver's answers may change between runs while every text stays the same; within a run
they must not. `check()` and the ledger writer's `gate()` each open a run of their own, so a caller that judges a
write itself, beside the writer, opens one around both to judge each state once. It changes no flag, note, refusal or
written file.

**The header block** is the entry's fields: the lines after the heading's blank lines, up to the
next blank line. Each `**Name:** value` line there is one field, on one line. **A repeated field**
(v4.0: before, its first line won, blank or not): a line with an empty value is passed over for one that says
something; `Blocked by` is then every line's items together, a value written twice read once, so each line's blocker
holds the entry, and where one of those header lines is blank, the `Blocked by` lines below the header that say
something hold it too, flagged `below-header`: a blank line says the header may not be the whole of it. Any other
field is the first header line that says something, and a line below the header is then not read (an entry has one
`Priority`, one `Type` and one parent; under a heading with no title, a `Status` is read as below). `check()` flags each such name (ℹ `repeated-field`), and every edit refuses the entry until the
name stands on one line, put right by hand (*Canonical form*). Names compare case- and separator-insensitively (`Blocked by`, `blocked-by`,
`BLOCKED_BY`), in the header block and below it alike: two letters differ in case alone where lower-casing makes them
one, so the Kelvin sign is a `k`, and a dotless `ı`, a dotted `İ` or a long `ſ` is another letter. **A field's value is its first word**, lower-cased; the rest of the line is a free
comment. The format's own fields: `Priority` (High, Medium, Low), `Type` (debt — the default — or
feature), `Added`, `Status`, `Blocked by`, `Location` (a body section from v2.7: *Retired words*), `Part of` (v2.1), `Escaped from` and `Id take` (v2.2), `Tracker` (v4.0). A
`Priority`, `Type`, `Blocked by` or `Part of` written below the header block, its name in any spelling the header
takes (v4.0: before, only the exact one), is still read where the header lacks that field, and flagged
(ℹ `below-header`). Such a line is one field on one line, read as a header line is: its whole value, a `Priority`
by its first word as `first_word()` takes it. A `Status` is read there only under a heading with no title (below).
**A blank one of these four there, or a blank `Status` under such a heading**, one with an empty value, takes
nothing from the text after it and is never the field: where the header lacks the field and no other line below says
something, the entry has no such field, and the line is a misplaced section (ℹ `misplaced-name`), which no edit
refuses (v4.0: before, a blank `Type`, `Blocked by` or `Part of` there was the field, empty, flagged
`below-header`, and every edit refused the entry; a `Priority` there was only a leading run of word characters, which a blank line
took from the next paragraph). A header line with an empty value (`**Blocked by:**` left blank, or holding only a comment) lacks
its field wherever a line below says something (v4.0: before, the blank line won and hid it); where none does, the
blank line is the field and one below is a misplaced section. **For `Priority`, `Type`, `Part of` and `Status`** (v4.0), where one
line of the name is read, a value of whitespace alone, a no-break space among it, is empty: below the header such a
line is passed over for a later one that says something, a header line holding one lacks its field wherever a line
below says something, and it is otherwise read as a blank line is. That goes for both paragraphs of a header under a
heading with no title (below), and for two lines of one name in a titled entry's header block. `Blocked by` does not
follow: every line's items are read, so none hides another, and such a value is an item no tool can read, which holds
the entry. **Where several such lines name one field** (v4.0), one
with an empty value is passed over for one that says something. `Blocked by` is then every line's items together, a
value written twice read once, so each line's blocker holds the entry; `Priority`, `Type` and `Part of` are the first
line in the spelling above, else the first line. Such a line is the entry's field, not a misplaced section: `check()`
gives it no `misplaced-name`, and every edit, `edit`'s `remove` among them, refuses the entry until the line is moved
into the header by hand (*Canonical form*). Where the header's field says something, the header's is read and the line
below is a misplaced section (*edit*), but for a `Blocked by` the header also leaves blank (*A repeated field*, above). `check()` reads on past a field below the header: it never raises on an entry
`entries()` reads (TD-049).
**Under a heading with no title** (v4.0) more is read, so that a title written below its heading, or a blank line
after the first field, loses no field and no hold:
- Where the first paragraph has no field in it, it is passed over, and the header block is the paragraph after it (one
  paragraph is passed over, no more).
- Where the first paragraph is one field line alone, the fields of the paragraph after it are read too, each flagged
  `below-header`, if that paragraph names a field of the header: one of the format's own (but `Location`, a body
  section), `Owner` or `Kind`. Else that paragraph is the body's, as a `Why` is.
- A blank line in that second paragraph is read as a header line is, and flagged `below-header` as its other fields
  are: the rule for a blank line below the header starts after the header block, here that paragraph.
- A `Status` further down that says something is read where none is read above, or only a blank one, and flagged
  the same. A blank one there is never the field, as above.
- Of several lines of one name read so, `Blocked by` is the items of every such line in the entry; `Status` is the one
  that holds what waits on the entry, whatever its spelling (the first Dropped, else the first word the reader does
  not know, else the first Superseded, else the first that says something); any other field is the first that says
  something.

The writers refuse an entry of any of these shapes until its lines are put right by hand (*Canonical form*).
A `Priority` other than High, Medium or Low (v2.4) is read after Low and flagged (`priority`): an error on
an entry the edit changed, ℹ on a standing ledger.

**`Escaped from`** (v2.2) — `**Escaped from:** TD-n` or `<repo>#TD-n`, on a defect: the design entry
whose review should first have caught it. Its value is free, so no `Fields:` line declares it; the
format only parses it, and what it resolves to is the consumer's.

**`Id take`** (v2.2) — `**Id take:** <nonce>`: the 32-hex `take:` nonce of the counter take that
handed the entry its id. It is provenance, never an assignment, and nothing routes on it. It is
judged only where its id is new; after the merge it is inert, and no tool strips it. From v2.4 the
format defines the counter and the judgement (*The next id*); reading and writing the counter are the
consumer's.

**`Fields:`** — a ledger may declare its own fields' vocabularies once, on one preamble line before
the first entry: `Fields: Owner = builder | designer; Kind = build | design-first`. A declared
field's value outside its vocabulary is an error, `Ask` excepted: declaring it says that the ledger holds its
Ask in the header field, and a question is free words, so no value of it is checked. The line still lists a
value for it, as for any field (`Ask = text`), which no reader reads. The format's own fields are never
redeclared: a part naming one is flagged and ignored. **An undeclared field**, neither the format's own nor on the line, is always
read, and its value is never validated. In a ledger that declares no field it is not flagged. In one that
declares any, `check()` flags it (`undeclared-field`): an error on a new entry or one whose fields the edit
changed (*An entry an edit changed*), ℹ on a standing one. The ledger writer refuses a write that makes the flag (*The ledger writer*, a
gated write): a `new`, or a `set`, that brings such a field, and a `reopen` or a `renumber` of an entry that
carries one, since under its new place or number the entry is new to the ledger. Declare the field first, or take it
off a standing entry with `set`. No other write to a standing entry that carries one is refused for it. A field
whose values are free cannot be declared (`Ask`, above, apart), since the line takes only a list of values; in
such a ledger, what it would say goes in the entry's body.

**`Blocked by`** — comma-separated items: ids, each `TD-NNN` or `<repo>#TD-NNN` (another repo's
entry; `<repo>` as below), then **gates** (v2.4), each one of
- `decision (<person>)` — a person owes an answer, a go included; `<person>` is a person's name (*Appendix:
  grammar*), compared case-insensitively. The entry carries an `**Ask:**` section saying what the
  person owes: without one, `check()` flags it (`ask-missing`; an error on an entry the edit changed —
  its whole text, as for the Log — ℹ on a standing ledger). From v4.0 it reads the body's sections (*The entry*),
  HTML comments dropped first, so an `**Ask:**` line in a code fence or glued to the line above it is no Ask; before,
  it took any line beginning exactly `**Ask:**`. A header `Ask` field counts as one, and an entry whose header
  block cannot be read has its sections read from the heading down. The converse is flagged too (v3.1): an open entry with
  an Ask — a body section led `**Ask:**`, or a header `Ask` field — whose `Blocked by` names no decision, and
  which is not answered, waits on a person that no reader shows (`decision-missing`; an error on an entry the edit
  changed — its whole text — ℹ on a standing ledger). Here a retired item (`hold`, a role in `decision (…)`) and
  an item in the old decision form count as a decision, since each has its own flag whose cure writes one; an
  `until` or an `event` does not. An entry is **answered** when the last of its Log's `gate added: decision (…)`,
  `gate reassigned:`, `kept waiting: decision (…)` and `gate lifted: decision (…)` lines is a `gate lifted:
  decision (…)`: the Ask stays as the record of the question, as *Lifting is text* keeps an event's section.
  "Last" is in file order. A Log that cannot be read (one `log_problems()` faults, or two Logs) answers nothing,
  and the Log alone decides, on an edit as on a standing ledger. An `**Ask (…):**` lead is its own section,
  never an Ask. The cure is the gate (`set`), or, where nothing waits on a person, the Ask removed: `edit
  --section Ask --remove` (v3.6: its `Answers`, `Lifts` and `Context` go the same way, each by its own write, so
  a later decision offers none of them), or a header `Ask` emptied with `set`. Which `Owner` values name a person is a
  ledger's own, so an Owner is never read as a wait here. A decision reassigned more than twice to
  reach the person it names now is noted (ℹ, `gate-reassigned-often`, v2.4; `reassigns()` counts the run of
  `gate reassigned` Log lines that led to it), scoped by the entry's whole text.
- `until YYYY-MM-DD` — not before that UTC date. Once today reaches it the gate no longer holds, and
  `check()` notes it (ℹ, `until-past`) until it is dropped.
- `event (<name>)` — something outside the ledger; `<name>` is `[a-z0-9-]+`. The entry carries its
  `**Event (<name>):**` section, which names a typed check (*Events*, below). It blocks until the text
  says otherwise.

- `step (<person>)` — in a ledger that declares `Ledgerboard: 4` alone: a person has something to do (*A moved
  ledger*). Below 4 it is an item that cannot be read, which keeps the block.

The writers write the ids in the order given, then the gates in that order (decisions, `until`,
events), and the words lower-case; the reader reads the gates' words in any case. An entry names at most one decision per person,
one `until`, and differently named events; more is flagged (`gate-repeated`; an error on an entry the
edit changed, ℹ on a standing ledger). A `Waits` field is never read as a gate.

**An entry's own answers** (v3.3). An entry that waits on a person may name the answers it offers in a
one-line body field `**Answers:**`, in the form of a board `decide`'s `Answers:` value (*The board*: each
`<label>` or `<label> — <consequence>`, one marked ` (default)` at most, forms among them), and which of them
lift its gate in a one-line body field `**Lifts:**`, each an answer's whole label (a form by its offered label,
`Hold: <note>`); with no `**Lifts:**`, `Go` lifts. Each is a body section that is its lead's line alone, HTML
comments dropped first, its lead's name matched as every lead's is (case aside, whitespace folded); its value
is the line after its lead's bold run, trimmed.
A header field of either name, and a qualified lead (`**Answers (…):**`), are not these.
`entry_answers(entry_text)` reads them: None when the entry has neither; `{"answers", "default", "lifts"}` when
they can be offered (each answer with its ` (default)` mark removed and a literal `|`, the marked one's index or
None, the `**Lifts:**` labels or None); and it raises `Refused`, naming why, for an `Answers` or `Lifts` lead in
the body, outside a code fence that closes, that starts no section (glued to the line before it, indented, or, from
v4.0, in an old spelling, `**Answers** …` or `**Answers**: …`, so it is refused and never read as prose),
a bold run named `Answers` or `Lifts` inside either field's line (a run tried at every `**`), two answers whose
labels are equal with case and whitespace folded, an entry with
either field that `_entry_parts()` refuses, two of one name, a field whose section runs past its line (a line
glued below it, or a later paragraph before the next lead), a `**Lifts:**` with no `**Answers:**`, an empty
`**Answers:**` or `**Lifts:**`, two answers marked, answers `item_file()` refuses as a `decide`'s `answers`,
`default` and `lifts` (fewer than two among them), and answers of which none lifts (its reason naming the labels
read). It names the first fault found. `check()` flags an open entry
whose `Blocked by` names a decision and which it refuses (`answers-unusable`, its text ending *(the first fault
found)*; an error on an entry the edit
changed — its whole text — ℹ on a standing ledger). The gate sweep offers them (*The gate sweep*).

**Pickable is derived, never written:** `pickable(…, *, today)` takes `today`, the UTC date, always.
An entry is pickable when it has no `Blocked by`, or every entry it names is archived in a way that
releases it (*Superseded and dropped*, below: not Dropped, not a Status word this reader does not know, and
not superseded by a chain that does not end Resolved) and it has no `decision`, no `event`, no `until`
after today and, in a ledger at 4, no `step` (*A moved ledger*) — and no open entry is `Part of` it (below).
An item that cannot be read, a retired item (below), an entry in neither the ledger nor the
archive, or another repo's entry the reader cannot resolve keeps the block. Each record's
`blocked_by` lists what holds it: its open ids, then its gates that hold, then each item that keeps the
block unread. A written `**Pickable:**` line is only a field.

**The old form** `decision (<who>) <text>` — a decision followed by anything but a comma or the end of the
line — was read by v2 as a decision by `<who>`. v3.0 does not read it: it is an unreadable item, which keeps the
block, names no holder, and is an error. Its replacement is `decision (<person>)` with the text in `**Ask:**`.

**Retired words** (v2.4). A retired word is never reused for a new meaning; the list grows only. v3.0 reads no
retired field, and no `Blocked by` item in the old decision form, for its old meaning; a retired item in `Blocked
by` is read as before. `check()` names each it meets *retired*, with what replaces it, rather than unknown: a
retired field — `Waits`, `Taken by`, a header `Resolved` or a header `Location` — is an error (`retired`) on every
entry, open or archived, of a ledger that declares major 2 or more, whether or not the edit changed the entry
(never `standing`), and ℹ on a v1 ledger; so is a `Blocked by` item in the old decision form (*The old form*,
above), which is also an unreadable item, and so an error on an open entry of a v1 ledger too (standing ℹ, as any
unreadable item is, on an untouched open entry when `check()` is given a base), and ℹ on an archived one there,
whose unreadable item no reader flags; another retired item in `Blocked by` is ℹ and keeps the block; and a Status
outside the closed set is an error (*The closed Status set*). A retired error's text ends *v3.0 reads no such
form: on an open entry* followed by its field's cure — *remove it with `set` (an empty value)* for `Waits` and
`Taken by`; *move its value with `edit --section Location`, then remove it with `set`* for a header `Location`;
the same with `--section Resolved` for a header `Resolved`; *write its text with `edit --section Ask`, then rewrite
it `decision (<person>)` with `set`* for the old decision form — then *; on an archived one by hand, then
`ledger.py fmt TD-n`*. That `set` adds a decision v3.0 did not read before, so it logs `gate added`, the gate's age
starts that day, and the merge gate wants a board item for it, as for any decision gained. The retired words, with
what replaces each:
- the fields `Waits` (a gate: `until` or `event`), `Taken by` (`Id take`), `Resolved` as a header field
  (the `**Resolved:**` body line of an archived entry) and, from v2.7, `Location` as a header field (the
  `**Location:**` body section);
- in `Blocked by`, the gate `hold` (`decision (<person>)` with an Ask) and a role in
  `decision (…)`, reserved by name — today `designer`. A retired gate keeps the block, and a retired
  decision is still a decision by its holder;
- the Status words `Designed`, `Built`, `Partly`, `Live` and `In` (`Open`, the stage in `Kind`), and `Done`,
  `Moved` and `OBE` (`Resolved`, `Superseded` or `Dropped`; on an open entry, archive it or `Open`). From v2.7 a
  Status outside the closed set is an error (*The closed Status set*), whose text still names a retired word with
  what replaces it; v2.x's `migrate` mapped each.

**Events** (v2.4). An `event (<name>)` gate pairs with an **Event section** in the entry's body, which
says what is waited for and how a host tells it happened:

```
**Event (vendor-ships):** the vendor's repo carries the new release.
check: file-contains acme/vendor files/lib.py "v2.4"
```

- It is two lines: the lead `**Event (<name>):**` and the event in plain words, then exactly one
  `check: <type> <args>`, a **typed check** (`parse_check()`). `parse_event_section()` reads one section,
  `event_sections()` an entry's. The section is a body section like any other, so it may sit anywhere
  before the Log.
- The arguments are separated by spaces, except the quoted text: it runs from its opening `"` to the
  line's **last** `"`, so it may itself hold quotes, and nothing follows it. The host matches it
  literally, never as a pattern.
- **The check types** and their arguments, each with its four outcomes (`CHECK_OUTCOMES`): **passed** —
  the host lifts the gate; **not yet** — nothing happens; **impossible** — it can never pass as written,
  and goes to the board at once; **error** — the check could not run (a run past the host's time limit
  among them), and goes to the board as broken, never read as not yet. When in doubt a result is an
  error, never impossible.

  | Check | Passed when | Not yet when | Impossible when | Error when |
  |---|---|---|---|---|
  | `pr-merged <repo>#<n>` | the forge says the PR is merged | it is open | it is closed unmerged | it is not found (a forge answers 404 for missing and for unauthorised alike), or the forge cannot be read |
  | `file-contains <repo>[@<ref>] <path> "<text>"` | the file at the ref (none: the default branch; a tag is a ref) contains the text | the file, the ref or the text is not there yet | never | the repo is not found, or cannot be read |
  | `ref-includes <repo>@<ref> <commit>` | the commit is an ancestor of the ref (a pin at or past it) | the commit or the ref is not there yet | never | the repo is not found, or cannot be read |
  | `host-log <source> [kind <kind>] [times <N>] "<text>"` (v2.5) | at least N (none: 1) counted records were read: records of the source, as resolved for the ledger's repo on this host (*Host-log checks*), of the kind if named, tied to the ledger's repo when the source maps `repo`, public when the ledger is, dated at or after 00:00 UTC of the day after the gate's `gate added` line (`gate_added()`), whose text contains the text; this wins over any error met while reading | fewer were read, and no error below applies, including when an existing source has no file or no record, or no longer reaches back to that day | never | before reading: `gate_added()` gives none; the host's configuration (the reader's) cannot be read or is refused, or names a path that does not exist; the source is private for a public ledger, or its root does not serve this repo or requires a `repo` mapping the source lacks; a kind is named against a source with none. While fewer than N were read: a file outside the host's allowed roots, not a regular file, or not the file its path resolved to; a file that cannot be read, an unsupported format, or a corrupt settled file; a read that would go past the reader's file, byte or time limit |

  A new type comes in a format PR and states all four outcomes. Every check is also an error when the
  host's own rule refuses it: a check reaches a repo only on the host's roster and at least as visible as
  the ledger's own repo, with read-only tokens.

  `host-log` (v2.5) reads logs on the host (*Host-log checks*), not a repo, so the roster and visibility rule
  above does not apply to it; *Host-log checks*' allowed roots and visibility take its place. Its source names
  and kinds are configuration, never the package's. A host with no host file, or whose host file has no table
  for the ledger's repo, or that declares no source of the check's name for it (once its configuration can be
  read; otherwise it is an error), gives no outcome for it, so it neither files nor closes an item about it, and
  a gate no host answers waits silently, past the sweep's age limit too. The count is one host's, never summed
  across hosts. The day after the gate was added is the first counted, so the event that prompted the gate
  never passes it, and an event later that day is not counted either. A gate lifted and added again counts from
  its new `gate added` line. Records are only appended, so a passed check stays passed while its check is
  unchanged (an edit that changes it dates the wait anew, *Edits*), and a source that no longer reaches back to
  the first instant counted reads not yet, never error. An error's reason stays on the host: the board's item
  has fixed words. Its evidence names a record on the host, and is the host's word: a reviewer cannot re-run it
  from the ledger.
- **Arguments are confined**, since anyone with PR rights can edit the ledger and a check runs with the
  host's credentials. `parse_check()` gives a `problem`, and `check()` refuses the section, for:
  - a `<repo>` outside the `<repo>` grammar (below);
  - an `n` that is not 1 to 18 of `[0-9]`;
  - a `commit` that is not 7 to 40 of `[0-9a-f]`;
  - a `host-log` `<source>` or `kind` token that is not 1 to 40 of `[a-z0-9-]` or starts with `-` (v2.5);
  - a `host-log` count that is not 1 to 3 of `[0-9]` with no leading zero; or arguments before the text other
    than the source, then optionally `kind` and its token, then optionally `times` and its count, in that order;
  - a `ref` that fails git's `check-ref-format --allow-onelevel` rules (a component starting with `.` or
    ending `.lock`, a control character, a space, any of `~^:?*[\`, `//`, a trailing `/` or `.`, `@{`, or
    `@` alone), or that starts with `-` or holds `..` or `:` — no option injection (`--output=x`), no
    revision syntax (`a..b`, `@{u}`, `ref:path`) — or holds URL or query syntax (`#%&=+`), whitespace,
    or anything outside printable ASCII, since a ref goes into a forge's API path or query;
  - a `path` that is absolute, has an empty, `.`, `..` or `.git` segment, starts with `-`, or holds a
    glob character (`*?[]`), URL syntax in a forge's API path (`#`, `%`), a quote, a backslash,
    whitespace, a control character or anything outside printable ASCII (`&`, `=` and `+` are literal in a
    URL's path, so `c++/x.h` is a path);
  - quoted text that is empty or spaces alone, holds a control character (U+0000 to U+001F, or U+007F to U+009F:
    C1's too, v4.0), or has anything after it.

  Arguments are separated by spaces and tabs only, so no other whitespace hides a second argument, and a
  ref or path read is the one shown: ASCII alone, as `<repo>` is.
- What `check()` says of an open entry's events (`event_problems()`), each scoped by the entry's whole
  text, as the Log's flags are (an error on an entry the edit changed, ℹ on a standing ledger):
  - `event-section` (⚠): an `event (<name>)` gate with no section of its name, or two sections of one name;
  - `event-check` (⚠): a section `parse_event_section()` refuses — a name outside `[a-z0-9-]+`, no words,
    no `check:` line, two, a line after it, words past the first line, an unknown type or a confined
    argument;
  - `event-ungated` (ℹ): a section with no gate of its name, unless a `gate lifted: event (<name>)` Log line
    says why;
  - `event-undated` (⚠, v2.5; one per gate): an `event (<name>)` gate whose one readable section's check is
    `host-log` and for which `gate_added()` gives none (no `gate added` Log line for it, or a `gate lifted`
    after the latest, or the latest dated on no day of the calendar, or a Log that cannot be read), so the host
    has no day to count from; and, on an edit (`check()` given `old`), one newly carried, or whose `host-log` check changed, or whose check became
    `host-log` or whose `host-log` section is new (judged on `parse_check()`'s record: source, kind, count and
    text), and was not **dated anew**, since a changed question counts from when it was asked. Dated anew means
    all three: (a) the gate's `gate added` lines in the new Log, in Log order and compared as (date, gate)
    pairs over this gate's lines only, are its old ones followed by at least one more; (b) the last, dated L,
    has floor ≤ L ≤ `today`, the floor being the old Log's latest readable date, else the entry's `Added`
    date, else none, and lowered to `today` if after it; (c) when the old Log had a `gate added` line for the
    gate (the last, dated P), L is `today` or after P. An entry absent from the old ledger has an empty old
    Log; an old Log that cannot be read is never dated anew.
- **Lifting is text.** When a check passes, the host's tool PR removes the gate and logs `gate lifted:
  event (<name>) — by <host>; <type> passed; <evidence>` (*The Log*). **The section stays**, as an Ask stays
  after its decision lifts, so the entry still says what was waited for and how it was checked. A gate
  re-added with the same name reuses its section (or edits it); it never adds a second. A lifted gate
  never re-arms: a later regression is a new entry, or a new gate on a reopened one.
- What is not an event: anything whose telling needs judgment ("the page looks right") is work, an
  entry of its own that the waiting entry is blocked by.

**Host-log checks** (v2.5). A `host-log` check is answered by a host from logs on that host, through a
**reader** (agent-cadence's `hostlog.py` is the reference). **Which files of a source are read, and that each is
read once, are the reader's**, pinned by its tests; any reader follows the host rules below and passes those
tests. This section defines the count over the records a reader yields, and the host rules every reader keeps.

- **A record** is `{at, kind, text, id, public}`: `at` a UTC time; `kind`, `text` and `id` a string or none;
  `public` whether a ledger that is not private may count it. When a source names each record's repo, a reader
  yields only records whose repo equals the ledger's (compared without case; a record naming none is not
  yielded); otherwise it yields every record of the source.
- **Functions.** `first_instant(since)` takes the `date` of `gate_added()` and gives an aware UTC `datetime`;
  `count_host_log(records, chk, since, *, public_only)` gives `{"outcome": "passed" | "not yet", "count": <every
  counted record>, "evidence": <token> | None}`. Fixtures write `at` as ISO 8601 with `Z`. `chk` is
  `parse_check()`'s record, refused (`Refused`) when it has a problem or is not `host-log`; `since` is a `date`
  or a `YYYY-MM-DD` string, as other module dates (`utc_day`); a record whose `at` is not an aware `datetime` is
  refused; one whose `text` is not a string never counts; an aware `at` in another zone is ordered as given and
  written in the token after conversion to UTC. `fixtures/run.py` reads `at` with
  `strptime("%Y-%m-%dT%H:%M:%SZ")`, never `fromisoformat` (which refuses `Z` on 3.10).
- **What counts.** The first instant counted is 00:00 UTC of the day after `gate_added()` (`first_instant()`). A
  record counts when it is dated at or after that instant, its `kind` equals the check's (exactly, when one is
  named), its `text` contains the check's text (literally, case-sensitively), and, unless the ledger is
  private, it is public (an `internal` ledger, or one of unknown visibility, counts only public records).
- **The evidence** is the N-th counted record, ordered by `at`, then `id` (none first, then by code point):
  `<source>/<id>` when the record has an id of at most 80 characters that makes a valid token with no empty,
  `.` or `..` segment, else `<source>@<YYYYMMDDTHHMMSSZ>`.
- **The outcome, tested in this order:** (0) the host's own configuration exists but cannot be read or is
  refused: **error**; (1) the host has no configuration for the ledger's repo: **no outcome**; (2) the repo's
  configuration cannot be read or is refused, or names a selection the repo does not define: **error**; (3) the
  check's source is not declared for the repo on this host: **no outcome**; (4) the gate has no `gate added`
  line, or the source is misconfigured (its effective table refused, a path that does not exist, a private
  source for a ledger that is not private, an allowed folder that does not serve the repo or requires a repo
  mapping the source lacks, a kind named against a source whose records carry none): **error**; (5) reading:
  **passed** when at least N records count, whatever else the read met; else **error** when the read met an
  error (a file it may not or cannot read, an unsupported or corrupt file, a limit), else **not yet**. A
  reader that cannot run on a host answers no outcome itself. `count_host_log()` gives passed or not yet; the
  reader applies the rest.
- **Host rules.** A reader reads only under folders the host allows, resolving links, and never a file that is
  not a regular file; it treats a folder's visibility as the host sets it, the most private of every allowed
  folder that covers a file, and only the host may declare a private log's kinds public; an allowed folder may
  name the repos it serves and require that a source name each record's repo; the repo's configuration is the
  file `docs/ledger/log-sources.toml` (its contents the reader's; an absent file reads as empty, so every source
  is undeclared and the host gives no outcome), read from the same tree as the ledger, and each consumer treats
  that file as person-only; a read that runs past the reader's file, byte or time limit stops there, and is
  error unless N already counted; and a reason for an error stays on the host, never on the board.

**`<repo>`** (v2.4) — the repo in another repo's id, wherever one is written (`Blocked by`, `Part of`,
`Escaped from`, a Context or `Parts:` ref, a Log line): a name, or `/`-separated components
(`owner/name`, or deeper for a nested group). Each component is ASCII `[A-Za-z0-9_.-]+`, is not `.`
or `..`, and does not start with `-`; a leading `.` is allowed (`owner/.github`). So an id holds no
URL, no host and no path traversal. Before v2.4 a repo was one or two components of `[\w.-]+`,
non-ASCII and `..` among them. In prose (a Context or `Parts:`), a `<repo>#TD-n` is read only at the
start, or after whitespace, an ASCII punctuation mark other than `/ . - @ : # _ \ %`, or a dash or
quote (`— – “ ” ‘ ’ « » …`), and not when its repo's first component is a `TD-n`. After anything else
(a letter, a digit, a combining mark, a zero-width character) it would be the tail of a longer word,
path or URL. A bare `TD-n` is read anywhere but after `#`. So an id whose repo is not the grammar is no ref at all, never a shorter one:
`a/../b#TD-1` and `git@host:o/r#TD-1` name neither `…#TD-1` nor `TD-1`. Refs are written apart:
`TD-5/o/r#TD-6` reads `TD-5` alone, where `TD-5, o/r#TD-6` reads both.
- **A repo is compared case-insensitively** where ids are looked up (`rename_ref`, a resolver) and
  where a Context's refs are de-duplicated (`item_refs()`, `parse_parts()`, a `decide`'s one entry;
  `ref_key()` is the comparison). The text keeps it as written, and an item's key stays byte-exact,
  so two lines differing only in a repo's case have different keys.
- **A repo's origin** (`origin_key(url)`, `origin_path(url)`): a readable origin is an ssh
  (`git@host:path`, `ssh://user@host:port/path`) or https (`https://user:token@host:port/path`) URL
  whose path is the `<repo>` grammar. Its key is `<host>/<path>`, lowercased, every component kept,
  a trailing `/` and `.git` stripped, userinfo and port dropped, so a key never holds a credential:
  `git@forge.example:Acme/Tools.git` is `forge.example/acme/tools`. `origin_path()` is its path part,
  `acme/tools`, which is what a writer puts in another repo's id. Anything else (`file://`, a plain
  local path, another scheme, a path that fails the grammar) gives none: that repo has no origin,
  and a writer names it by its bare name. A consumer's resolver prefers an exact path match to a
  suffix match, so `acme/tools#TD-1` finds `acme/tools` before `group/acme/tools`.

**`Part of`** (v2.1) — `**Part of:** TD-n`, on a part, names its **one** parent in the **same
ledger**; free comment may follow the id (a second id after a comma is a second parent, an error;
anything after the first id with no comma is comment).
A parent is any entry: a design and its builds or live checks, a fix or feature and its subtasks.
It keeps `Blocked by` apart from the parts: a parent's `Blocked by` names only what must really
land first, and its parts keep it unpicked while any is open — what listing them in `Blocked by`
did before. A parent's record carries `parts_open` (its open parts, never in `blocked_by`) and a
part's carries `part_of` (the id as written; ids match by number, `TD-7` is `TD-007`).
- A part's own pickable comes from its own `Blocked by` alone: **a part never inherits its parent's
  ids or gates**. A part that also waits on its parent's blocker, decision or event names it in its own
  `Blocked by`.
- A gate is written on the entry whose work it stops, usually a part; a parent carries one only for
  its own work. A parent's record carries `parts_gates` (v2.4), derived and never written, as
  `parts_open` is: each gate that holds on one of its open **direct** parts (an `until` only while it is
  after today; a retired decision as `decision (<holder>)`), keyed in its canonical form — a person's name as the lowest-numbered part carrying
  it writes it — with the parts carrying it in id order:
  `{"decision (Pat)": ["TD-111", "TD-112"], "event (x)": ["TD-112"]}`. It does not change the parent's
  pickable, which its open parts already decide.
- **A part is never blocked by its parent or any ancestor**: the parent waits on the part's archive
  and the part on the parent's, so neither moves.
- What `ledger --check` says, ids normalised as a blocker's are, on the entry as the edit leaves it
  (so an edit that removes the bad id passes):
  - a `Part of` naming another repo's entry (`<repo>#TD-n`), a value that is not an id, or a second
    parent is an unreadable item (⚠, `part-of-item`), and makes no parent; one naming no entry in the
    ledger or the archive is ⚠ (`part-of-unknown`); one naming an archived parent is ℹ
    (`part-of-archived`): an open part of a finished parent;
  - over the **waits-on graph** — X → Y when X is `Blocked by` Y, P → C when C is `Part of` P (a parent
    waits on its part) — **(a) no cycle**: every entry on a cycle (a part blocked by an ancestor, a
    `Blocked by` loop, an entry part of itself) carries its own flag (`cycle`); **(b) no legacy
    edge**: a parent's `Blocked by` naming its own part or a part's part, the old way of keeping it
    unpicked, is flagged on the parent (`legacy-part`). Both are information on a standing ledger
    and errors on a new entry or one whose fields the edit changed (*An entry an edit changed*;
    `check()`'s `EDIT_ERRORS`). (v4.0) A `legacy-part` flag is also an error where the edit made an
    edge it names, the parent's own fields unchanged: the ledger before the edit did not have that
    parent, by number, naming that blocker, by number, as an open part or a part's part. So giving a
    part a `Part of` a parent that already names it in `Blocked by` fails, as does a `Part of` that
    joins a chain between the two, or a part `old` lacks. An edit that leaves every edge the flag
    names as it was, or removes one, leaves the parent's flag standing unless it changed the
    parent's fields. So an edit that changes a field of any entry on a cycle fails whichever
    end it touched, wherever the field is written: a `Blocked by` or `Part of` added below the header
    block of an entry that lacks one is read, an edge of the graph, so a body edit can close a loop and
    fail. An edit that changes no field `check()` reads (an entry's `Why`, its Log, the order of its
    header's lines) leaves both flags standing, even on the entry it touched.
  - (v2.2) Given the ledger before the edit, an entry that has **left the ledger while an open entry
    is still `Part of` it** is an error on the parent, naming its parts (`archive-open-parts`). This
    covers a parent archived, or renumbered, ahead of its parts. The parts' own `part-of-archived`
    stays ℹ. The error is never standing, since only the edit made it.

**Pick order** is the rank (below): by card, then within a card by dependency (an entry after what
it is blocked by and after its parts), then by key. With
no rank file it is Priority (High, Medium, Low, then anything else), then Type (debt before feature),
then id order — except that a card moves as one, at its best member's key, so a prerequisite is
picked before the entries that wait on it.

**The summary table:** one `| TD-NNN | title | priority | status |` row per entry with a body in
the ledger, in pick order by intent. An entry with no `Priority` of its own takes its row's. It is a
one-file ledger's alone: a directory ledger stores none (*The ledger as a directory*), so where the
ledger's text declares `Ledgerboard: 2` or higher (v4.3) no table row is a summary row, wherever it
stands. `pickable()` takes no priority from one, `rows()` gives none and `ids_held()` counts no id in
one (*The next id*). `pickable()` and `rows()` judge the text they are given, and an archive's text
carries no such line.

**The archive** holds resolved entries, bodies whole, in the same shape.

**Superseded and dropped** (v2.4). `pickable()` and `check()` read an archived blocker's Status by its first
word. That is its first run up to whitespace, `,` or `;`, less any run of `*`, `_` and backtick at either end
and then any run of `.` and `:` at its end, compared without case. A Status with no first run (absent, or only
whitespace, `,` and `;`) reads as one with no Status. A first run that strips to nothing is a word this reader
does not know. Known here means a first word in the reader's Status words, a looser test than the head *The
Log* lifts notes from, so a bold-led `**Live check held**` is a known word here though *The Log* leaves it
alone. `Superseded … by <id>` and `Dropped` apply the rules below, and so does a word this reader does not
know. Every other Status reads as closed and done, which releases the dependents, as before. That covers the
reader's other Status words, dated or not: `Resolved`, and on an archived entry also `Open` and *Retired
words*' list (`Designed`, `Built`, `Partly`, `Live`, `In`, `Done`, `Moved`, `OBE`), which v2.7's `migrate`
maps or stops on. It also covers a Status with no word. A duplicate is `Superseded D by` the original; there
is no separate word.
- **A blocker that was superseded** has moved its requirement to its successor. The reader follows the chain
  (A superseded by B, B by C) to its end. The dependent stays blocked while the end is open, or while the
  chain ends in Dropped, in no entry, in a loop, in a `Superseded` with no successor, at another repo's entry
  the resolver cannot answer for, or in a Status word this
  reader does not know. It is released only when the end is Resolved. Either way `check()` flags it
  (`blocker-superseded`; an error on an entry the edit changed, ℹ on a standing ledger), naming the end it
  should name instead. Where the resolver says why it cannot answer for the end, the flag gives that cause and
  asks for the dependent to be decided only if it cannot be cured: a newer format is cured by a newer reader,
  while a repo with no such entry needs the dependent edited, and the reader does not sort causes by their words.
- **A blocker that was dropped** keeps the block, and `check()` flags it (`blocker-dropped`, likewise):
  someone decides the dependent, dropping the blocker or blocking it on what replaces it.
- **A blocker whose Status word this reader does not know** keeps the block. Its first word is not one of the
  Status words this release reads: `Open`, `Resolved`, `Superseded`, `Dropped`, and the retired `Designed`,
  `Built`, `Partly`, `Live`, `In`, `Done`, `Moved` and `OBE`. It may be a later minor's word for an entry that
  is closed but not done, so the reader never reads it as lifted. An archived Status that opens with prose
  ("Steps 1 and 2 shipped") reads the same way. `check()` flags it (`blocker-unknown-status`, likewise;
  `cross-unknown-status`, ℹ, through the resolver), naming the word, and someone decides the dependent. A
  Superseded chain that ends in such an entry keeps the block too (`blocker-superseded`), and `archive_plan()`
  refuses it as a successor.
- **Another repo's blocker** reads the same way through the resolver, whose answer for an archived entry may
  carry its `status` and its `successor` (bare when in that repo). Another repo's archive cannot rewrite this
  repo's text, so `check()` reports such a dependent as ℹ (`cross-superseded`, `cross-dropped`,
  `cross-unknown-status`), and nothing rewrites it for them: no sweep rewires or asks about it. Someone edits
  the dependent by hand, naming the end of a superseded blocker's chain in its `Blocked by`, and deciding a
  dropped one as above. A resolver that gives no `status` reads every archived entry as closed and done,
  as before.
- **Archiving rewires.** `archive_plan(ledger, archive, tid, *, superseded_by=None, dropped=False,
  resolve=None)` says what archiving open entry `tid` leaves its dependents (`dependents(ledger, tid)`:
  the open entries whose `Blocked by` names it), or refuses:
  - superseded (`superseded_by` a `TD-m` or `<repo>#TD-m`): the successor is followed through each Superseded
    entry to the end of its chain, which the plan's `successor` names and the archive writes. The successor
    exists (in the ledger, the archive or through the resolver) and is open or Resolved: the plan is refused
    when it names no entry, cannot be resolved, ends in Dropped or in a Status word this reader does not know,
    loops (back to `tid` among others), or is one of `tid`'s dependents, which would block on itself. It is
    refused too when a successor in this repo waits on one of those dependents, directly or through the open
    entries of this ledger that its `Blocked by` names in turn (not through `tid`, and not through another repo's
    id): rewired, the two would block on each other. Every
    dependent in `rewire` gets `rename_ref` from `tid` to the successor in the same change, so every dependent
    always names a live or Resolved entry, and a chain's later supersede rewires them again. A dependent that
    already names the successor keeps one copy. Their cards change with them, so a rewired dependent may need
    a rank `join`.
  - dropped: refused while any open entry is `Blocked by` `tid`, naming every one, so each is decided
    first.

**`Tracker`** — an entry mapped from an outside tracker carries its id as `**Tracker:** ABC-123`.
Every edit keeps it byte for byte; what it links to is the importer's. From v4.0 it is one of the format's own
fields: its value is free, so no `Fields:` line declares it, and an entry carries it in any ledger.

