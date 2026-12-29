## Edits

Every edit rewrites one open item file, by one header line set or one Log line appended, and nothing else, with
two exceptions the actions below name: a **decide** with `close` sets two header lines, `Decided:` then `Closed:`,
and a **reply** to an item with no Log opens the `**Log:**` section (a blank line and its lead) before its line.
An edit is refused unless the reader reads back exactly what was meant (`edit_item(text, action, *, to, answer, why, reply,
by, today, close, delegate)`, v3.0; `delegate` v3.4). A field it adds goes right after the last known field that precedes it in
the header order (any unknown field between them stays where it is), or first in the header block when none does; a field it
sets that is there is rewritten in place. A line it adds or rewrites ends as the file's first line does (`\r\n` or
`\n`); every other byte is kept. An edit of a closed item is refused.
`today` is the date an edit writes, and the caller's, since the module reads no clock: **done**, **decide** and
**reply** are refused without it, and **snooze** and **due** write none (v4.3).
- **snooze** hides the item: it sets its `Hide until:` and leaves its `Due:` alone;
- **due** sets the item's `Due:`, the real deadline;
- **done** sets `Closed: <today>`, or `Closed: <today> — <why>`;
- **decide** sets `Decided: <today> — <answer>`, or with `by` `Decided: <today> by <by> — <answer>`, replacing an
  earlier one. It refuses a `by` that is not a person's name. With `close`, on an item whose Context names exactly
  one gate, it also sets `Closed: <today> — kept waiting` for a waiting-only answer or `Closed: <today> — lifted` for a
  lifting one; it refuses any other answer, and an item whose Context names no gate or two or more (`closes()` says
  when to pass it). An answer that fills one of the
  item's forms is written as its fill, the head as offered (v2.8); one that is a form as offered, unfilled, is
  refused (*<head> needs its words*). `edit_item()` takes any other answer, offered or not (the merge gate's verdicts
  replay a decide through it, and must read an answer given in the person's own words); that an unoffered one is
  refused is the board writer's rule alone (v4.0, *The board writer*). With `delegate` (v3.4), it writes the delegated form, the delegate as the
  grant spells it, the person as `People:` does, the scope as the item's `Scope` does, and refuses an answer
  `delegation_covers()` does not allow, on an item with no `Scope`, by a person who may not answer the item, on a
  gate on another repo's entry, on an item whose Context names a gate but not exactly one entry and one gate, or on
  an item that is not a `decide` (v4.0); a Context that names no gate is not refused for the entries it names.
  The refusal is `delegate_problem()`'s message, one fixed text per rule: `rule 1: the item has no Scope`; `rule 2: no faultless Delegates: grant covers
  <delegate> for <person> (<scope>)`; `rule 3: <person> may not answer this item`; `rule 4: the Context names a gate
  on another repo's entry`; `rule 5: the gated Context is not one entry and one gate`; `rule 6: the item is not a
  decide` (v4.0), each `<…>` as the answer writes it, `<scope>` the item's `Scope`; the rules are judged in that
  order. `edit_item()` itself needs only the item's text, the scope read from its `Scope`, and refuses a delegate
  with no `Scope` (rule 1's message), on an item that is not a `decide` (rule 6's), with no `by`, outside the person
  grammar or equal to `by`; the grant and rules 2 to 5 are the caller's (`delegate_problem()`). Without `delegate`
  the decide edit is today's, on an item with a `Scope` as on any other;
- **reply** appends `- <today>: <by>: <words>` to the Log, opening a `**Log:**` section after the body when there is
  none. It refuses a `by` holding `:` or of more than 40 characters, and empty or blank words.

An edit that closes the item gives a file whose place is `item_path(id, closed)`; the writer moves it in the same
write.

**A new item** (`item_file(text, due, today, session, host, context, *, kind, answers, default, detail,
hide_until, lifts, parts, doer, scope)`, v3.0) is one file: `## <text>`, a blank line, the header block (`Kind` when
given, `Added: <today>`, `Session` when there is a session, `Context`, then `Parts`, `Doer`, `Scope`, `Due`, `Hide until`,
`Answers` and `Lifts` as given), and, after a blank line, the detail block. The text is trimmed and not empty, and
no period is added. An empty context is `none`. `Session` is `<session>` or `<session> on <host>`. `Lifts` is
written only when it names answers other than `Go` alone (each one of its answers, once, written as its answer
spells it). A `doer` is refused on any kind but `act`, and outside its form. A `scope` (v3.4) is refused on any kind
but `decide`, and when it is no name. A decide's `parts` (v2.6) are written
ordered by number, separated by `, `, each as given, and are refused on any kind but `decide`, for an empty list,
for an id that is not a prefix, `-` and 1 to 18 ASCII digits, for an id that shares its number with another
or with the Context's entry, unless the Context names exactly one entry, a bare `TD-n`, and one gate, a `decision (<person>)`,
with nothing after the gate, and unless one of its answers lifts. What a kind takes:
- a `decide` carries two or more distinct answers, at most one marked ` (default)` and never a form (v2.8), no two
  forms with one head (v2.8), and a detail block; `decided_file()` writes no mark on a form, its `default` naming
  one written unmarked;
- a `look` carries exactly `Answers: Works | Not right: <what>`, which the writer writes itself, `Works` marked
  ` (default)` only when the caller asks;
- an `fyi` carries no `Due`, and every other kind carries one;
- no kind but `decide` and `look` carries answers.

These are the writer's rules. The reader still reads whatever a file carries. An answer is written `<label>` or
`<label> — <consequence>`, with the mark on the label.

The **detail block** is composed from named parts, in the order `Context`, `Question`, `Caveats`, `Recommended`.
Each part is one bullet at column 0, ``- **<Part>:** <words>``, with any further lines as nested bullets under it,
indented two spaces. On a `decide` with a default, Recommended opens with that default's label and ` — `, which
the writer adds: a `recommended` whose words already open with that label and ` — ` (whitespace collapsed, the
label compared ignoring case) is refused, naming the prefix (TD-069). An `Otherwise` text follows the Recommended
words on the same bullet as ``**Otherwise:** <words>``. A `decide` needs Context, Question and Recommended. No
writer touches the block afterwards.

The writer refuses a text, a context, an answer, a detail value or a reply's words that is more than one line; a
date that is not `YYYY-MM-DD`; a host with no session; a session or host name that is empty or holds whitespace
or any of `` ` , ; ( ) ``, which no `head-name` holds (*Appendix: grammar*); and any result the reader would not read back as exactly the
item meant, its body included. From v3.0 it refuses no field's name in any of them, nor an answer ending in
`(by …)`: each value is a line of its own.

An answer given elsewhere (on a ledger entry) is written as an already decided `decide` item with no `Session`
(`decided_file(title, ref, answers, default, words, today, by=None)`): `## <title>`, its `Context` the ref, `Due`
today, its `Answers`, and `Decided: <today>[ by <by>] — <words>`, with **decide**'s refusals: words that fill one
of its forms are written as the fill, the head as offered, and words that are a form as offered, unfilled, or a
form's head and `:` alone, are refused (*<head> needs its words*), as *Edits* says of a decide.

**A snapshot against the ledger** (`parts_problems(item, entries, archived=())`, v2.6) lists, and never raises, why
a `decide` item's `Parts:` does not match the ledger. `item` is an item file's text or a `BoardItem` (from v3.0; a
v2 line before it), and its form is left to `item_file_problem()`. A text `parse_item()` reads as no open item, an
item that is no `decide` or is decided, or one whose `Parts:` holds no id its reader reads (`parse_item()`
for an item file; `parse_parts()` only for a v2 line, in its `BoardItem`) gives `[]`. One
whose Context or parts the check `item_file()` shares faults gives `item: <that fault>` alone (v3.0; `line: <that
fault>` before it), the fault one of `context: not one entry and one decision` (a Context naming two entries, or
going on past its gate, among them), `<id>: another repo's entry`, `<id>: not an id`, `<id>: the Context's entry`
and `<id>: twice`; the kind, an empty list and the lifting answer are `item_file()`'s alone. Otherwise it reads
`entries` (id to text, open and archived alike, by number, the first of a number winning; a key that is not a bare
prefix, `-` and 1 to 18 ASCII digits is ignored, and a value that is not a string, or holds no entry, is no
entry) and `archived` (the ids read from the ledger's archive, by number). An entry is archived when its number is in
`archived` (whether or not `entries` holds a text for it) or its Status is an archived one. It judges the Context
entry first, `<ref>: missing` or `<ref>: archived`, and then each part still, in the line's order, its first fault
of `<id>: missing`, `<id>: archived`, `<id>: not Part of <ref>`, `<id>: does not carry <gate>`. It is stricter than
*The decide lift*, which skips a part that no longer carries the gate (one archived by its Status, or named in
`archived` and not given, among them), still lifts an `event (<name>)` snapshot, with or without words after its gate, and, reading a text it is given ahead of `archived`, lifts a part and a Context entry named in `archived`
whose Status reads `Open`: the snapshot is checked when the question is asked, the lift when it is answered; the
ledger is not in the item, so `item_file()` does not check these, and a writer that reads the ledger calls it.

**The form the writers write** (v3.0) is a file `item_file()` or `decided_file()` composed, as it stands after any
snooze, due, decide or reply. `item_file_problem(text)` names why a file is not in that form, or gives None, in a
plain sentence opening with its rule's tag: a `## ` heading and one blank line; a header block of known fields,
each once, in their order, spelled `**Name:** value` with one space; each value in its form (*Appendix: grammar*,
*The item file*); a kind's rules (*A new item*; a decided file may carry any answers or none, and the form rules bind an open `decide`
with no `Decided` alone); a body of detail
bullets; a Log, when there is one, last and holding replies alone; one blank line between the parts and one
newline at the end. It never judges the detail block's words. `canonical_item_file(text)` rewrites a file into
that form: line endings normalised to `\n`, the known fields in their order and spelled so, any other field after
them in the file's order, one blank line between parts. It refuses a header block it would have to lose or repeat
a line of (a line that is no field, a repeated field), and its result reads back the same item. No key rests on a
file's spelling, so it rewrites any field.

**The gate** is `board_problems(board, old)` (v3.0, both `Board`s, `old` read whole): first `README.md`'s
`People:` and `Answered by:` problems (`people_problems()`, `answered_by_problems()` of the board, the `(path,
problem)` pairs as they come, each `("README.md", problem)`), then (v3.4) `delegates_problems(board, old)`'s
pairs, each `("README.md", problem)`, right after `answered_by_problems()`'s, then (v4.0) `not_answers_problems()`'s,
and on a standing board (no `old`)
the ℹ of each open item whose delegated answer the line no longer covers, then `item_file_problem()`'s fault of each open item
whose id no item of `old` (open or closed) has, as `(path, problem)`, and, on a new `decide` whose Context names a
gate, `decision (<person>)`, a `People:` line that does not list that person. `old` may be a v2 board (a split's
base) or None (every open item judged). An edit keeps an item's id, so an item is judged once, when it is added;
damage a hand edit does to a file already there is `board_dir_problems()`'s to name. It refuses a `board` read
from a file (`form` `"file"`, whatever its `major`), raising `Refused`.

**The commit subject of a board write** is one line: `<tool>: <action> <id> <head>[ to <date> | : <answer>]
(session <name>)` for the five edits, and `<tool>: append <id> <head> (session <name>)` for a new item (v3.0). The
head is the item's words (its heading), every `*` dropped and whitespace collapsed, at most 60 characters, never
cut at a ` — ` or a field's name; `<name>` is the caller's session, else the item's `Session` name, else `n/a`; a
reply's words never appear. `subject_id(line)` reads the id back, or None. `edit_action()`
reads the action back (v2.3). Subjects written before v3.0 still read: a v2 edit's and append's, with no id; those
written before v1 by one consumer (`shiftlead: board|answer <head> (from <ref>)`, `shiftlead: board decide <ref>
(person)`), as appends; and `<tool>: archive <n> closed items (session <name>)`, which no v3 writer writes.
`subject_kind()` names a subject `edit`, `append`, `archive`, (a rank write) `queue`, (a ledger lift, v3.3) `lift` or (v2.x's
one-time migrate commit, *The merge gate's verdicts*) `migrate`.

**The commit subject of a ledger lift** (v3.3) is one line, `<tool>: lift decision (<p>) on TD-n (session
<name>)`, for a commit that lifts one entry's decision and writes nothing else but the closes the lift owes
(*The merge gate's verdicts*, `lift_form()`): `<p>` the gate's person as the entry spells it, `<name>` the
caller's session, else `n/a`. `lift_subject(tid, gate, tool, session=None)` writes it, refusing a `tid` that is
not a bare `TD-n`, a gate that is no decision, and a tool or session that is not a token of
`[A-Za-z0-9_.@/-]+`; `lift_subject_parts(line)` reads it back as `{tool, gate, id, session}`, each part as
written (`n/a` too), or None.
`edit_action()` and `subject_id()` read board writes alone, and are None for it.

**The commit subject of a gate sweep's lifts** (v4.0) is one line, `ledger: gate sweep <date> — <n> gates
lifted`, `1 gate lifted` for one: `<date>` the pass's UTC date, `<n>` the number of gates lifted (not of
entries). `sweep_subject(day, n)` writes it, refusing a count that is not 1 to 999999999; `sweep_subject_parts(line)`
reads it back as `{day, n}`, `n` a number, or None, a date that is no calendar day or a count in another form
(`1 gates`, `2 gate`, `02 gates`) included. `subject_kind()` does not name it, so a consumer that passes a named
kind does not pass this one: only `sweep_lifts_verdict()` does.

**The commit subject of a tool's question** (v3.6) is one line, `<tool>: ask <p> on TD-n (session <name>)`.
`ask_subject_parts(line)` reads it back as `{tool, person, id, session}`, each part as written, or None.
`subject_kind()` does not name it, so a consumer that passes a named kind does not pass this one.

