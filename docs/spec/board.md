## The board

A board is a set of items for a person. **A v3 board is a directory** (by convention `docs/user_attention/`), one
file per item, named by its id (*The board as a directory*, v3.0). A v2 board is one Markdown file (by convention
`docs/user_attention.md`) with its archive beside it (`docs/user_attention_archive.md`); v3.x reads one and writes
none. What an item means is the same in both, and the paragraphs below say it once. Where they place a field on a
line (*right after the Context*, *ahead of the `Due:`*, *starting a sentence*), the place is a v2 line's; in an item
file each field is a header line, in the order *The item file* gives.

**From v3.0, everything this section says about a line** (its text, where a field stands on it, its key, its
replies' tails, its tick) **is v2's, read only**: v3.x reads a v2 line so, and writes none. The
functions that wrote or judged a line, `item_line()`, `decided_line()`, `edit_line()`, `item_problem()` and
`canonical_item()`, were removed in v3.0 (*Versions*); only the readers remain, `parse_closed_items()` among them.
A paragraph that says it once for both majors names the item file's form beside the line's.

**An item** on a v2 board is one line: `- [ ] [kind] YYYY-MM-DD (session <name> on <host>, or n/a) — text.
Context: … Due: YYYY-MM-DD.` A closed item is ticked: `- [x] … Closed: YYYY-MM-DD — why.` Items are never
deleted. On a v2 board, when an open item and a closed one have the same id (*Reading a board*), on the board or
in its archive, the item is closed: a merge kept both sides. A v3 board has no such rule: closing an item moves
its one file.

**The head** — `(session <name> on <host>…)`, either name optionally backticked; the session is the
first name, the host the first word after ` on ` inside the parentheses; `n/a` names nothing.

**Kind** — one optional word before the date: `decide`, `act`, `look`, `watch`, `fyi`. Only a word
followed by a date is a kind. `decide`, `act`, `look` and no word are the person's to-do; `watch` is
a re-check whose check-by date is its `Due:`; `fyi` is never due (a `Due:` on one is ignored, and
flagged).

**`Due:`** — `Due: YYYY-MM-DD`; an item's first `Due:` is its date. A date-shaped token the reader
cannot read (`Due: 2026-1-9`) is reported, never silently undated.

**`Hide until:`** (v2.3) — `Hide until: YYYY-MM-DD.`, starting a sentence, read right after the `Due:` field, or
after `Context:` on an item with no `Due:` (an `fyi`), and ahead of the replies (`parse_hide_until()`). Until that
date the item is **hidden**: left out of what needs the person, while it stays on the board and its `Due:`, the
real deadline, is untouched, so once the date comes it shows its true overdue count. A decided item is a
session's work order and is never hidden (`BoardItem.hidden(today)`). A `Hide until:` elsewhere in the text is
prose, never the field.

**Notes on a hide** (`item_notes(item, today)`, v2.4, of an open `BoardItem` of either major (`parse_item()` or `parse_board()`)) inform and
never refuse: no gate reads them. Each opens with its rule's tag, and D and E stand for the ISO dates of the fields.
- `hide-spent` is a `Hide until:` on an open item that is not hidden today. Either its date has come
  (`hide-spent: Hide until: D has come, so it hides nothing; a snooze replaces it`), or the item is decided
  (`hide-spent: a decided item is never hidden, so Hide until: D hides nothing`).
- `hide-late` is a hidden item whose `Hide until: D` is later than its `Due: E` (`hide-late: Hide until: D is after
  Due: E, so the item stays hidden past its deadline`). An `fyi`, or an item whose `Due:` cannot be read, has no
  deadline, so it never gets a `hide-late`.

An item carries at most one of them. `item_record()` carries them as `notes`.

**What needs the person** (`needs_you(board, today)`, v2.3; from v3.0 `board` is a `Board`, *Reading a board*) is
every open item not hidden, each with one class and a signed `days`, in one order: `decided` (`days` the
decision's age; oldest decision first); then the person's to-do — `overdue` (days past due; most first), `due` (0
on the due date, negative days until it; soonest first), `bad_due` (a `Due` the reader cannot read, an item
file's empty `Due` among them, v3.0) and `undated` (the board's order); then each
`watch` item, ordered the same way and keeping its own class and signed days; then each `fyi`, never due, in the
board's order. **The board's order** breaks every tie: a board read from one file (`form` `"file"`) in line order,
and one read from a directory (`"dir"`) in ids descending, newest first (by `Added` date; within one day the order
is random). So tied items can change order when a board
is split; which items need the person, and their classes and days, do not. Which of these a consumer shows, and
when it escalates, is the consumer's.

**`Context:`** — what the item refers to, read as refs in order: `TD-NNN` or `<repo>#TD-NNN`,
`PR #N` (`PRs #12/#13` and `PR #12, #13` give both), and best-effort `branch <name>`. A Context ends where the
next field begins: ` Parts:`, ` Doer:`, ` Due:`, ` Hide until:`, ` Answers:`, ` Lifts:`, ` Decided:` or ` Closed:`.
From v3.0 a v2 line's Context is read with its reply tails taken out, as the gate reads it (`_item_gate()`), so it
ends at a reply too, and a ref named only in a reply's words is no ref of the item: a line whose Context ran into
its replies (no ` Due:` before them, as on an `fyi`) reads fewer refs in `item_record()`'s `refs` than in v2.x. In
an item file the Context is its header value, which holds no reply. A `decide`
that lifts a gate names exactly one entry there: every `decide` whose Context names a gate, `decision (<person>)`
or `event (<name>)` (a person's name, an event's name a letter or digit then letters, digits, `_`, `.` and `-`),
since no `Lifts:` means `Go` lifts, and every `decide` that carries `Parts:` or `Lifts:`. The writer refuses,
and the gate faults, any other.

**`Parts:`** (v2.3) — `Parts: TD-15, TD-16.`, right after the Context, ahead of the `Due:`, and only on a
`decide`: the parts of the parent its Context names that its question asks about, a snapshot taken when it was
written (`parse_parts()`, `BoardItem.parts`, `item_record()`'s `parts`): every `TD-NNN` or `<repo>#TD-NNN` in it,
each once, and never one inside a reply's words. The writers write the ids in number order, separated by `, `. Its ids are not Context refs, and it is
part of the item key, since a changed snapshot is a different question (v2). What an answer does to the parts it
lists is *The decide lift*'s (v2.4). `item_file(parts=)` (v3.0; `item_line(parts=)` before it) and `board.py add --parts` write it, and `parts_problems()` checks it against the
ledger (v2.6, *Edits*).

**`Doer:`** (v2.8) — `Doer: <repo>.` or `Doer: team <team>.`, right after the Context (after a `Parts:`, where
one stands there), ahead of the `Due:`, and only on an `act`: who should do the item's step, a repo (*The ledger*'s
`<repo>`) or a team (a person's name, below, after the word `team`), each name kept as written (the
module compares no doers; a consumer that resolves one compares case-insensitively). A repo named `team` is
`Doer: team.`, and a doer's repo never ends in `.` (`parse_doer()`, `BoardItem.doer`, `item_record()`'s
`doer`: `{"kind": "repo" | "team", "name", "text"}`, `text` the value as it stands on the line without its ends'
whitespace and its final period, or None for none or a value that does not read). It is read only in that place,
on any kind, and never inside a reply's words. On any kind but `act`, no kind included, `item_file_problem()`
faults it in an item file (v3.0), as v2.x's `item_problem()` did on a line. The reader reads it as it reads
`Parts:`, any spacing and an absent period included, which `item_problem()` faulted (v2.x). On a v2 line it is
part of the item key, and no edit changes it: a step for another doer is another item.
What resolving it means, and what a press on it does, are the consumer's. `item_file(doer=)` (v3.0;
`item_line(doer=)` before it) and `board.py add --doer` write it. In an item file (v3.0) it is the header field `Doer` (*The item file*), a bare
value read by `doer_value()`; `parse_doer()` reads a v2 line's.

**Trailing fields**, after the `Due:` when there is one, each starting a sentence and anchored to the
line's end, in this order:
- `Answers: a | b (default).` — the proposed answers, `\|` for a literal bar; at most one marked
  ` (default)`, the asker's recommendation. An answer may say what it leads to after its first
  ` — ` (space, em dash, space): `<label> (default) — <consequence>`. The **label** is the answer —
  what a press sends and `Decided:` records — and the mark ends it; the **consequence** is the
  rest, a later ` — ` included, read beside the labels (`parse_consequences()`, `""` for an answer
  that says none; `B —` is the label `B`). A dashless answer is all label, and a mark at the very
  end of an answer with a consequence (`a — b (default)`) still marks its label. A consequence
  shaped like a reply (` — <name>, <date>: `) reads as a reply, so no writer writes one.
  A `look` carries exactly `Answers: Works | Not right: <what>.`
  An offered answer whose label is a **form** (v2.8) takes the person's words: the label, whitespace collapsed, is
  a **head** (one or more characters, none of them `:`, `<` or `>`, not starting with whitespace), then any
  spaces, `:`, and nothing or one `<…>` placeholder (`is_form()`): `Hold: <note>`, `Other:` and the look's
  `Not right: <what>` are forms; `Not right: wrong repo` and `Hold: <a> <b>` are complete answers like any other.
  Heads compare in any case, whitespace collapsed (`form_head()`). An answer given to the item **fills** a form
  when it is none of the item's complete answers and its text before its first `:` is that form's head; the fill
  is the head as offered, `: `, and the words after the colon (`fill_form()`; the look's case
  `fill_not_right()`, and `is_not_right_form()` for its form). Words that are empty or only a placeholder are
  refused (*<head> needs its words*). Where two forms share a head, the first fills. A `decide` offers no two forms
  with one head and marks no form ` (default)` (*Edits*).
- `Lifts: a | b.` (v2.3) — which of a `decide`'s answers lift the gate its Context names, each one of its
  answers' labels (compared case-insensitively), `\|` for a literal bar (`parse_lifts()`, `BoardItem.lifts`,
  `item_record()`'s `lifts`). It is read only after the item's `Answers:` and ahead of its `Decided:`, starting a
  sentence, so a reply's or a `Decided:` text's words are never it, and the answers end where it begins. It is written only when it is not `Go` alone: no `Lifts:` means `Go`. On a v2 line
  it is part of the item key. An answer **lifts** when it is one of `Lifts:` (or `Go` when the item has none), compared
  case-insensitively (v2.4), or when it fills a form listed there (v2.8; *The `Answers:` bullet*), so a `Decided:`
  holding a fill of a listed form lifts and closes as its form would. The two **waiting-only** answers, `Keep waiting` and `Not yet` (any case; a final
  period dropped; `waiting_only(label)`), never lift: `item_file(lifts=)` refuses one and `item_file_problem()` faults
  one (v3.0; `item_line()` and `item_problem()` before it). `item_file_problem()` (v3.0; `item_problem()` before
  it) also faults, on an open `decide` with no `Decided:`, two forms with one head and a form
  marked ` (default)` (v2.8; *The `Answers:` bullet*).
- `Decided: <label> (by <person>) (YYYY-MM-DD).` — the person's answer, and (v2.3) who gave it. A decided item
  stays open and due; it now waits on whoever acts on it, not on the person. Only a final `(by <person>)` before
  the date, `<person>` a person's name (below), is split off (`parse_decided_by()`, `BoardItem.decided_by`,
  `item_record()`'s `decided_by`); the rest, never empty, is the label (`parse_decided()` keeps its shape,
  `(label, date)`). A `Decided:` with no `(by …)` stays valid, as every one written before v2.3 is: it names
  nobody. The item key strips the whole field, so a `(by …)` moves no key. In an item file it is `Decided:
  <date>[ by <person>[ for <person> (<scope>)]] — <label>` (*The item file*; the delegated form v3.4's).

**The bold head** — an item's first `**…**` run, whitespace collapsed, read outside its replies'
words (its fields' are read: a bold answer with no bold before it is the head), is its title where it
has one. A blank run (`** **`) is none. A line with none has no bold head; what stands in for it is the
consumer's. In an item file (v3.0) it is read from the heading, as from a line; a heading with no bold run has none.

**Replies** — ` — <name>, YYYY-MM-DD: <words>` after the `Due:` (and its `Hide until:`) and ahead of the trailing fields,
any number in a row. A reply's words never carry `Context:`, `Hide until:`, `Answers:`, `Decided:` or `Closed:`,
nor a `Due:` on an item that has none. In an item file (v3.0) a reply is a Log line (*The item file*), and none of
this paragraph's limits on its words holds: they hold for a v2 line.

**The detail block** — the lines right under an item indented deeper than its `-`, up to a blank
line, a line no deeper, or another item. No edit touches it. In an item file (v3.0) it is the body (*The item
file*).

**The item key** (v2) — the line with the tick, `Closed:`, `Decided:`, `Due:`, `Hide until:` and the reply tails
taken out, indentation kept (`item_key()`). On a v2 board it is what makes an open and a closed copy of one item,
or a snoozed or replied-to one, equal; v2.3 strips a date-shaped `Hide until: D` wherever it stands, as it strips
`Due:`, so hiding an item never re-keys it. **From v3.0 an item is its id, not its key:** no v3 reader or writer
keys an item. `item_key()` remains to read a v2 board and to give a v2 item its id (`key_id()`, *The board as a
directory*), so what the key is for a given v2 line does not change through v3.x: consumers map the keys they
persisted to ids through it.

**`People:`** (v2.3) — `People: a, b, c`, a preamble line naming the board's people: whose board it is, one
person's or a team's, and so who may answer it. It lists one or more people's names, comma-separated, each
**a person's name**: runs of letters, digits, `_` and `-`, joined by single dots (`pat`, `sam.lee`), compared
case-insensitively. It is read only above the first item of a board read from a file, and anywhere in the
`README.md` of a board read from a directory, and only the first such line
(`board_people(content)`: the names as written, in order, or None for a board with none). A v2.2 reader reads
no preamble line, so it ignores it.

**`Answered by: owner | any`** (v2.4) — a preamble line saying who may give a lifting answer on the board:
`owner` (the default, when the line is absent), only the gate's named person; `any`, anyone on its `People:`.
It is read as `People:` is (`answered_by(content)`: the value as written, or None). A one-person board reads
the same either way.

**`Delegates:`** (v3.4) — `Delegates: <delegate> for <person> (<scope>, …); …`, a preamble line read as
`People:` is, granting a delegate the authority to answer for a person on the board's `People:`, on `decide`
items whose `Scope` the grant names. The value splits at `;`, each grant's whitespace dropped at its ends and
folded to one space inside, its scopes split at `,`; an empty piece is skipped. Each name is a person's name in
grammar, compared case-insensitively. `board_delegates(content)` returns the grants as written,
`(delegate, person, scopes)` each, a piece outside the form as `(piece, None, None)`, `[]` for a line that holds
no grant, or None with no line.
`delegates_problems(board, old=None)` names a grant outside the form, a person not on `People:`, a delegate on
`People:`, a delegate granted for itself (neither `People:` fault is added for that grant; the others are), two
grants of one delegate for one person, a scope named twice in a grant, a line that lists no grant, and a second
line. A fault is an error when the edit introduces it (its `Delegates:` lines, a second one among them, differ from
`old`'s, or `old` is None) and ℹ otherwise, so a standing bad
grant never blocks the board's other writes. On a standing board (`board_problems()` with no `old`) an open item
whose delegated answer the current line no longer covers is ℹ. A line with any such fault grants nothing:
`delegation_covers(board, delegate, person, scope)` is true only on a faultless line holding that grant. No
wildcard: a board with no line accepts no delegated answer.
`delegates_changed(base, head)` says whether two boards' grants differ. A delegated answer counts as its
person's for every purpose: it lifts the gate or keeps it waiting, closes the item and covers the gate as the
person's answer would. A delegate may not answer an item whose Context names a gate on another repo's entry, nor
an item that is not a `decide`, whatever `Scope` it carries (v4.0).
`delegate_problem(board, item, delegate, person)` gives the first of the six rules a delegated answer fails, as
its fixed message (*Edits*), or None.
From v4.0 it judges **an entry** in the item's place, in a moved ledger: `delegate_problem(ledger, entry, delegate,
person)`, the ledger's preamble and the entry's text, the grant read from the ledger's `Delegates:` line with its
`People:` and `Answered by:`. It gives the first of: `not a decision` (the entry carries no `decision` of a person);
`no Scope`; `rule 2: …` where no faultless grant covers the delegate for that person and the entry's `Scope`; `rule
3: …` where the person may not answer the entry's gate. Rules 4 and 5 have nothing to test there.

**`Not answers:`** (v4.0, TD-341) — `Not answers: <text> | <text> …`, a preamble line read as `People:` is,
declaring the texts a consumer writes as an item's `Decided:` label that answer nothing: a person's mark that they
could not follow the question, written so its writer rewrites it. The value splits as an `Answers` value does
(`\|` a bar, each piece trimmed, an empty one dropped). `board_not_answers(content)` returns the texts as written, in
order, `[]` for a line that holds none, or None with no line; `not_an_answer(label, not_answers)` says whether a
label is one of them, compared as a waiting-only answer is (whitespace folded, a final period dropped, any case).
The board declares them so that no consumer's wording lives here. Such a `Decided:` is written as any work order is
(the item stays open, and a decision's age is reset), and the board reads it as written; the merge gate's
verdicts, `lift_form()` among them (*The merge gate's verdicts*), and `covers()` and `sweep()` (*The gate sweep*)
read it as no answer. `not_answers_problems(board)` names a line that
declares no text and a second line. A text declared twice is read once, and no problem. A declared text is
compared with every item's label, its `Answers:` offered ones included: an item that offers one as an answer has
that answer read as none, so a board declares texts no item offers; the line is a README change, which takes
review. With no line, every `Decided:` is an answer, as before v4.0.

**A closed item** is read as an open one is, once its trailing `Closed:` field is cut (`parse_closed_items(content)`,
v2.4, of a board or its archive: each a `BoardItem` with its line and detail block). On a v3 board a closed item
is a file under `archive/`, or a file outside it that carries a `Closed:` in its form (*Reading a board* states the
rule). Its `raw`, `closed`, `fields`, `words` and
`context` (v3.0) are read from the `- [x]` line as written.

**The decide lift** (v2.4) is what a lifting answer on a `decide` item whose Context names one entry and one gate
does to the ledger: `decide_lift(item, entries, label, by, today, board_people, answered_by, archived=(),
delegate=None, scope=None)` (`delegate` and `scope` v3.4),
`item` an item file's text or a `BoardItem` (v3.0; a v2 line before it),
returns `{id: new text}` for each entry it changes, from the base item, the base texts of the Context entry
and each `Parts:` id that the ledger's directory holds, whatever its Status (`entries`), the ids of those only its
`archive/` holds (*The ledger as a directory*; `archived`, v2.6: each `TD-n` read as `entries`' keys are, by
number, any other member ignored; an id among `entries` is read from its text even when `archived` holds its
number, open before archived as `entry_path()`), and the base board's `People:` (None: none, and the board checks
below are skipped) and `Answered by:`. It covers a `decision (<p>)` and an `event (<name>)` alike:
- a lifting answer lifts the gate through `lift_gate()` on the Context entry, if it carries it, and on each
  listed part that does; each listed part that no longer carries it, an archived one among them (whatever its
  Status reads; its `Part of` is not read), is logged on the Context entry as `gate lift skipped: <id> no longer
  carries <gate>`, in the `Parts:` line's order, an archived part spelled as the first member of its number in
  `archived` spells it;
- a waiting-only answer logs `kept waiting: <gate> — by <by>[ for <person> (<scope>)]; answer "<label>"` (the
  delegated form, v3.4, with `delegate` and `scope`: `by <delegate> for <by> (<scope>)`) on each of those that still
  carries it, which resets the gate's age; for a decision, so does every other answer (a work order such as
  `One more round`); for an event, any other answer (`Rewrite the check`, `Drop the entry`) writes nothing;
- `<p>` is compared case-insensitively, and the Log writes the entry's own spelling.

It refuses an item that is not a `decide` naming one entry and one gate; another repo's entry (its lift is a
tool PR in that repo); a Context entry missing or archived (in `archived`, or its Status an archived one); a
`Parts:` id in neither `entries` nor `archived`, of another repo, or, given as a text, not `Part of` the Context
entry (the snapshot does not match); a gate's person not on `People:`; an answerer not on
`People:`, or, for a decision under `owner`, not the gate's person. An event has no gate person, so anyone on
`People:` may answer it. On a lifting answer, each entry whose gate it lifts is byte for byte `lift_gate()`'s
output for the same answer, the Context entry's apart from the `gate lift skipped` lines logged after it (a Context
entry that no longer carries the gate gets those lines alone). An entry logged `kept waiting` is not `lift_gate()`'s
output: `lift_gate()` refuses a waiting-only answer, and lifts the gate on a work order.

**A lift the merge gate could not count** (v3.6). On a `decision (<p>)` gate, `decide_lift()` refuses a lifting
answer that would lift the gate from an entry when the item's Context goes on past the gate, or, that failing, when
`board_people` is None: `covers()` finds neither item, so the merge gate's tripwire would flag the lift
(`tripwire-no-decided`). The skip of the board checks for a None `board_people` does not let a decision lift
through. What follows the gate is read as the sweep reads its qualifier: trailing dots are no words, and any other
text is. Each refusal names its cure. An answer with nothing left to lift, a waiting-only answer and a work order on
such an item write as above, and an `event (<name>)` gate is not affected.

**Closing on the answer** (v2.4): `closes(item, label, entries_after)` says whether answering closes the item in
the same write. On an item whose Context names exactly one gate (a `decision` or an `event`, one written twice alike
counting once), a waiting-only answer closes it, and a lifting one does when the Context also names exactly one
entry, this repo's (a bare `TD-n`), and nothing listed still carries the gate after the write
— neither that entry nor any `Parts:` id (an id `entries_after` lacks carries nothing). Its callers give it the
open entries' texts alone, so an archived part, left out, carries nothing (v2.6). On an item whose Context names no
gate, or two or more, no answer closes it, a waiting-only one included. Every other answer is a
work order, and the item stays open until whoever acts on it closes it; a lifting answer on another repo's entry
stays open until that repo's lift merges. A lifting answer that does not close the item is never written on it by
the `set by=` route's board half (*The board writer*, v2.7): the item stays unanswered until the person answers it
for the entries left.

