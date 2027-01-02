## A moved ledger (v4.0)

A ledger that declares `Ledgerboard: 4` or later is a **moved** repo's: what a person has to do or decide is
written on one entry and nowhere else (ShiftLead's design §4.4b). **A ledger that does not declare 4 reads as
before**, and everything in this section is read in a moved one alone, the Log's new shapes apart (below).

**The gates.** Beside `decision (<person>)` stands `step (<person>)`: a person has something to do. It holds the
entry as every gate does, so no reader finds the entry pickable, and it is written after the decisions, before
`until` and `event`. `parse_gates(value, moved=True)` gives its people under `steps`. An entry carries one person's
gate at a time, one `decision` or one `step`; an `until`, an event and other entries' ids stand beside it. Everything
below that belongs to "the gate" is that one's. When the gate goes, its header fields go with it and its sections
stay, as the record of what was asked, read by nothing until the next gate's writer replaces them.

**What a step says.** Exactly one of `**Step:**` and `**Last step:**`, each a data field: the lead's line alone, the
step in one sentence (v4.4: text past that line is `field-lines`, *The body's shape*). After a **Step** the entry goes on; after a **Last step** nothing is left of it. A step is done,
or it is a **look**: the entry's `**Answers:**` are `Works | Not right: <what>` (consequences aside) and its
`**Lifts:**` is `Works`. A step has no other answers: `check()` names one that does, `answers-unusable`.

**Header fields**, each optional and read only beside a person's gate: `Due: <date>`, the day the answer or the step
is wanted by; `Asks again: <date>`, the day a question the person said *Not yet* to is theirs again; `Doer: <repo>`
or `Doer: team <team>`, beside a `step` alone, read as a board's `Doer:` is; and `Scope: <word>`, beside a
`decision` alone, the scope a delegate may answer it under. A moved ledger's `Fields:` line need not declare them
(no `undeclared-field`). A date that is no day of the calendar is read as none. An entry has no `Hide until`.

**Sections** beside the Ask, `**Answers:**`, `**Lifts:**` and `**Context:**`: `**Recommended:**`, why the answer
marked `(default)` is the one to take; `**Caveats:**`, what each costs; and `**Covers:** TD-a, TD-b`, beside a
`decision` alone, the open parts of this entry that carry the same `decision (<person>)` and wait on this one
question. Its ids are comma-separated on one line, and only the entry's first `**Covers:**` is read. A **covered part**
— one `Part of` the entry, carrying that gate, and listed — needs no Ask, and one it has
is read by nothing while it is covered. Its gate is written, kept and taken off by the writes on the entry that covers
it (*A covered part's gate goes with the question*), and it takes no write of its own on the gate.
`covered_parts(entry_text, ledger, parts)` gives an entry's, `parts` the texts of the open entries `Part of` it.

`person_gate(entry_text)` reads all of the above for one entry.

**The preamble's lines** are the ledger's `README.md`'s, above the first entry: `People:`, `Answered by:`,
`Delegates:` and `Not answers:`, each read as the board's line of its name is (`ledger_people()`,
`ledger_answered_by()`, `ledger_delegates()`, `ledger_not_answers()`) and its faults flagged the same
(`preamble-line`; a missing line is no fault); and `Live ref: <repo>@<ref>`, which `live_ref()` gives as written; an archive copies it into the gate it writes (below),
and the package otherwise does not read it. The sweeps' `Swept:` and `Swept-deep:` stamps stand there too: the package
reads none and flags none; a move carries them over by name (*Moving a repo*), with `Moved from:`.

**The Log's lines**, beside those of *The Log*, the gate a `decision` or a `step` of a person:
- `answered: <gate> — by <who>; answer "<words>"`, with the delegated form of `by` as a lift's, and with the
  person's `; note "<words>"` where they wrote one (*The Log*);
- `asked again: <gate>`;
- `gate applied: <gate> — by <session>; [covered by TD-n; ]<why>`;
- `gate found done: step (<person>) — by <session>; <why>`;
- `sent back to design — by <who>[; <words>][; open pull request #<n>]`, `<who>` any words but a `;`; the last part
  is the entry's open pull request (*Closing by hand and sending back to design*), and `log_line()` gives it as part
  of the words;
- `check filed: <gate> — by <who>; TD-m`, the gate an `until` or an `event`: the entry the gate sweep filed about
  it (*A moved ledger's sweep*). A renumber of TD-m rewrites it;
- `gate added`, `gate lifted`'s answer shape and `kept waiting` take a `step` as they take a `decision`, and a
  `kept waiting` line may end `; asks again <date>` (`asks_again`).

`log_line()` reads each in any ledger. Their prefixes (`answered:`, `asked again:`, `gate applied:`, `gate found
done:`, `sent back to design`, `check filed:`) are reserved: `note` refuses words that begin with one in any ledger, and a line that
begins with one and is out of shape is `malformed` (`log-line`) in a moved ledger alone (`log_line(line,
moved=True)`), a note below it.

**What stands on a gate.** An answer **stands** on a gate where, of its `gate added`, `asked again` and `answered`
lines, the newest in the Log's order is `answered`. A `kept waiting` line after it leaves it standing, but for one
after **Not clear** — that answer, or a `Not answers:` text — which it settles, since it asked for other words and
answered nothing. `answer_standing(entry_text, gate, not_answers)` gives it, its `note` apart from its `words` where it has one, read on a gate the entry carries. The
states a gate reads are *What waits on a person*'s.

**The flags** of a moved ledger, each on an open entry, ℹ on a standing one and, but the last, an error on one the
edit changed:
- `two-person-gates`: more than one person's gate;
- `gate-person-unknown`: a gate naming someone the ledger's `People:` does not list, or a ledger with no such line —
  so a repo's name in the brackets is caught;
- `gate-no-sentence`: a person's gate with no sentence — a `decision` with no Ask (in this ledger in the place of
  `ask-missing`) that no `**Covers:**` names, or a `step` with no `**Step:**` and no `**Last step:**`, or more than
  one. An edit to the parent's text counts as an edit to the part's flag, since a `Covers` may be what it dropped.
  The sentence is what stands on the lead's line (v4.4): one that holds nothing is none, whatever stands below
  it. Where words do stand below, `field-lines` names the entry too (*The body's shape*), and both are kept: one
  says the person has nothing to be shown, the other what to move;
- `owner-no-step` (ℹ alone): an entry whose `Owner` is `person` or a name of `People:` and which carries no gate,
  since an owner holds nothing: say what the step is.

**An entry with no number yet.** A writer that cannot take an id from the counter (a cloud session, a contributor's
fork, a bot, a script) writes the entry whole and leaves the number out: a file
`unnumbered/<YYYY-MM-DD>-<8 hex>.md` in the ledger directory, the day it was written and eight lower-case hex digits
drawn for it.

- **The file** holds one entry, headed `## <title>` with no id; its header fields, sections, gates and Log are any
  entry's. It has no `Id take`. `unnumbered_problem(text)` says why a text is not one: it does not open with that
  heading, the heading reads as an id's, an HTML comment is not closed, or there is a second `## ` heading.
  `v2_problems()` names such a file, and a `.md` file there under another name (`README.md` aside).
- **Reading.** `load()` of a ledger that declares 4 ends the ledger text with these files, in name order, each with a
  comment below its heading, `<!-- ledgerboard: unnumbered/<name>.md -->`, which the module alone writes; no line of
  them is read as the preamble's, and no version is read from such a file: a `Ledgerboard:` line in one is its
  text. A file `unnumbered_problem()` faults is left out. Below 4 none is read.
- **Who reads it.** `person_needs()` and `check()`, each giving `unnumbered/<name>.md` where an entry's id
  stands: it has its records, and it is judged as an open entry is (so a parent it is `Part of` is not archived from
  under it). `pickable()` gives it no record, so it is never pickable or offered; it is an open part all the same, so
  the entry it is `Part of` is not picked, and that one's `parts_open` names the file. It has no place in the card
  order either: it sets no `card_key` and joins no card. `archive_plan()` reads it too (below), and so do the
  writer's `answer`, for whether a last step's entry has an open part, and `step --last-step`, for what waits on
  the entry. Every other reader reads headings with ids and passes it by: it is not ranked, and the gate sweep
  lifts none of its gates, naming its file alone (*A moved ledger's sweep*).
- **What it names follows.** `renumber` and an archive as Superseded rewrite its `Blocked by`, `Part of` and Log
  `while` as they rewrite a numbered entry's (`renumber` its `**Covers:**` too), and an archive as Dropped is refused while it is `Blocked by` the
  entry. `archive_plan()` names it, in `rewire` and in a refusal, by its file, and so does `step --last-step`
  where it says what waits.
- **Nothing may name it**, since its name goes when its number is given: `check()` flags an open entry that writes
  the name (`names-unnumbered`, an error on an entry the edit changed, ℹ and standing on one it left alone).
- **It takes no press.** Every writer of a gate, an answer or an edit names an entry by its id, so a question or a
  step on it is drawn and answered once it has one.
- **Giving the number** is *The ledger writer*'s `number`.

**An entry is not archived from under the person** (v4.0). Every way of archiving an entry, `dropped` and
`superseded_by` among them, is refused by `archive_plan()` while the entry carries a person's gate on which no answer
stands, or only **Not clear** (or a `Not answers:` text). A step a session has found done is taken off first by
`found` (*Asking, stepping and answering*); a gate with an answer on it may be archived, the answer having been acted
on; and the person's own road lifts the gate before it archives.

**An archive gates the live checks that waited** (v4.0; ShiftLead's design §4.4b). A live check is an entry whose
`Kind`'s first word is `live-check`, settled only on the running system. One `Blocked by` TD-m is not to be offered
at TD-m's archive, while the live copy still runs the code from before. So the write that archives TD-m, by whichever
road (**Done…**, a last step's `answer` or `found`, `archive`), gates each such open entry of this ledger
(`live_checks()`, `live_gate_entry()`):
- its `Blocked by` holds `event (live-td<m>)` in TD-m's place, its other blockers kept, written as `set` writes them;
  its Log gains `gate added: event (live-td<m>)`, and its `Kind` line is left as it is;
- it gains the gate's **Event section** (*Events*), added where `edit` adds one:

  ```
  **Event (live-td007):** the build is live
  check: file-contains acme/app@promote/live docs/ledger/TD-001.md "**Event (live-td007):**"
  ```

  The ref is the ledger's `Live ref:` line as written, and the path is the live check's own file, always under
  `docs/ledger/`, so the check passes once the write that added the section is in what runs.
- `<name>` is `live-` and TD-m's id in lower case with no hyphen, its digits as written (`live-td007`). Where the
  file already has a section of that name, or the entry carries its gate, the name is the next free `live-<digits>`,
  from `live-2`: a section stays after its lift, so its text would pass at once.

It prints them as `gated`. **With no `Live ref:` line** no gate is written: the id stays in `Blocked by`, where an
archived entry holds nothing, and the command prints the checks it lets go (`let_go`). An entry of another `Kind` is
left as it is. A `dropped` entry has none waiting (`archive_plan()` refuses it while one does), and one
`superseded_by` an open entry, or another repo's, is rewired to it and not gated; superseded by an archived one, the
checks are gated as for any archive. A check with no number yet is gated too, its check reading its file under
`unnumbered/`, and `number` rewrites that path with the file's new name. An archive that leaves the check unable to
be written (a `Live ref:` that makes no valid check, say) is refused whole. Nothing is archived, and nothing gated, by a
step's `answer` or `found` that leaves the entry open: a **Step**'s, or a **Last step**'s on an entry with an open part.

**3.x's two other roads end** (v4.0). `ledger.py set` refuses `--override` and the reassign of a decision to another
person: the person answers or lifts the hold, or says in their own words who should be asked, and the session that
takes those words asks that person in the question's place. A gate that names someone `People:` no longer lists is
asked of one it does list, by `ask` or `step`. Old override and `gate reassigned` lines are still read. The pure
`lift_gate()` and `reassign_gate()` read one entry's text and no ledger's version, so the refusal is the writer's.

**No sentence is left behind.** An Ask with no decision is no `decision-missing` where a `step` holds the entry, or
where the last of the Log's lines about a person's gate takes one off (`gate lifted`, `gate applied`, `gate found
done`): it is the record of what was asked.

