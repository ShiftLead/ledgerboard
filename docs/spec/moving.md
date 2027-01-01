### Moving a repo (v4.0)

A repo moves once, in one pull request of its own (ShiftLead's design §4.4b, *How a repo moves*). In order it runs
`ledger.py migrate-body --moved-from <commit>`; declares `Ledgerboard: 4` in the ledger's `README.md`, with
`Live ref:` where it has a live ref; runs `ledger.py migrate-body` again; then `ledger.py take-board --board <dir>`.
`migrate-body` and `take-board` take `--id TD-n [NONCE]`, repeated: an id
the caller took from the counter, with that take's nonce, used in order for each entry to file (an item that is then
refused uses none). Where ids are wanting
the command says how many and writes nothing.

**The move records where it was made from**: `Moved from: <commit>`, a line of the ledger's `README.md`, naming the
commit of the default branch its content was taken from (7 to 64 hex digits). `migrate-body --moved-from <commit>`,
the commit where the branch left the default branch, writes it where the ledger declares less than 4 and has none. A
line the ledger has stands, whatever is given; a ledger that declares 4 and has none is refused (exit 2). After that
only `--put-back` changes it; a rebase does not. Once the move has merged nothing acts on it. `moved_from()` reads it.

**`migrate-body` in a ledger that declares 4** also does two things to each open entry. `take-board`, which moves the
board's preamble lines, has not run yet, so `--board <dir>` has `migrate-body` read them: the ledger's `README.md` is
read as `move_preamble()` would leave it, and refused as it refuses, and neither file is written. A repo with no board,
or whose ledger has the lines, needs no `--board`.
- **Two people's gates** are parted (`part_gates()`): the first stays, and each other person's becomes an entry `Part
  of` it, `<title> (asked of <person>)`, with the entry's Ask, Context, Recommended, Caveats, Lifts and Answers (its
  title where it has no Ask; with no Lifts, those of a question's own entry, below; with no Answers, the plain
  answers below), `Kind: build` with the `Owner` most build entries have, the question's Fix and Done when (below), and
  the Log note `parted from TD-n, which carried two people's gates`, with a second, `offers the plain answers, none
  being written on the entry it was parted from`, where it was given them. The part's `gate added`
  is dated as the gate was last added or asked again (else the entry's `Added`), so what was said on it since is not
  older than it. A *Not yet* that stands on the gate goes with its `kept waiting` line, under the date it has, so a reply
  given before it leaves the part's `Asks again:` standing. The first entry loses that gate and logs `parted: <gate> is asked on TD-m`. Each is printed for the
  session to read.
- **A *Not yet* already given** on its decision is written `Asks again:`, 30 days after the day it was given, by the
  test `person_needs()` reads a ledger below 4 by (*What waits on a person*), one function for both. Not where the
  entry has the field or an answer stands on the gate.

**`take-board` refuses** where the ledger has no `Moved from:` line, and while `migrate-body` has anything to do (an
entry it would change or refuses), so no entry is left with two people's gates or a *Not yet* unread.

**`take-board` moves the preamble's lines first** (`move_preamble()`): `People:`, `Answered by:`, `Delegates:`,
`Not answers:` and the `Swept:` and `Swept-deep:` stamps leave the board's `README.md` for the ledger's, as they are
written. Where the ledger already has one of the first four that says something else (names, grants and texts compared
as sets, ignoring case; `Answered by:` by its value), it refuses, naming both. Of two stamps the later stays, by its
date, the board's where the dates are the same, one with no date that reads counting as the earlier; so a sweep that
stamped the board after the move was made is taken by running `take-board` again. Where neither file has `People:` it
refuses, as no gate could name anyone: the board gains the line first, in a pull request of its own, which the person
merges. A repo with no board writes it on its ledger.

**`take-board` then moves each open item** (`take_board()`, a pure function of the board's items and the ledger's
texts) of the v3 board, in the order they were added. It closes each it moves, as `board.py done` does, the `Closed:`
why naming where it went (*moved to TD-n*, *moved onto TD-n …*), and follows links to it; the lines, the entries and
the board are one write. An item's **entry** is the first its
`Context:` names, `<repo>#TD-n` being this ledger's where `--repo` gives that name. Where `migrate-body` parted a gate
from that entry, the entry is the part that took the gate the item names; for a question that names none, where the
entry carries no `decision` of its person, the part that took theirs. From v4.3 a **part** of an entry, here and in
`--put-back`, is one `Part of` it whose Why or a Log line opens *parted from TD-n, which carried two people's gates*,
whatever id those words name: a `renumber` of the entry rewrites `Part of` and leaves them. A bare id in an item is
read with the ledger's own prefixes (*An entry's id*), and a relative link in an item's text is rewritten from the
board's directory to the ledger's. Its **kind** is its `Kind`,
or with none `decide` where it has answers and `act` where it has none. A **look** is a `look`, or a `decide` or
`watch` whose answers are the fixed pair; a **question** is a `decide` that is no look. Its **person** is that of the
gate its Context names; else who decided it, the person of its entry's gate, the entry's `Owner`, the one name of the
ledger's `People:` or of the board's, else `--person`. A named person `People:` does not list leaves the item listed.

A question **asks the entry's own** where the entry carries a `decision` of its person, the item's question (its
detail block's **Question**, else its words) is the entry's Ask word for word (whitespace and a closing period aside),
and its answers have the labels of the entry's, in order, or the entry has none written. A part whose Log says it was
given the plain answers, and which still offers just those, has none written here: the item need not offer the same.
The first row that fits is the item's:

| The item | Where it goes | `rows` |
|---|---|---|
| An `fyi` | it stays | `note` |
| A line a home wrote about a seat or an audit that stopped | closed: the home's own record holds it | `machine` |
| A `watch` that is no look | a new entry `until` its `Due`, or with no gate where that day has come | `filed` |
| One whose entry is another repo's | listed | |
| A question that asks the entry's own, where no item has gone onto that gate and nothing said on it is dated before the gate was last added or asked again | onto the entry | `question` |
| Any other question whose entry carries a `decision` of its person, on which the person has said nothing | listed, or with `--own <item id>` an entry of its own | `filed` |
| A question naming a gate its entry no longer carries, the entry's Log lifting it on or after the day the item was added, on which the person has said nothing since the day of that lift | closed as answered | `lifted` |
| A step or a look whose entry the person owns (its `Owner` is `person` or their name), open and with no person's gate | that entry's `**Step:**`, a look with the fixed pair | `step` |
| Anything else | an entry of its own | `filed` |

The `Lifts` written with an item's answers onto an entry that has work of its own are the item's own or, with none,
every answer but a form and a waiting-only label where no `Go` is among them: a `Go` alone lifts.

The two home lines are recognised by their words: *The built-in seat for … stopped on …: … Close this line to have it
offered again.* and *The audit … of team … stopped in its run…: … Its next run comes on its clock.*

**Onto a question's entry** goes what only the item has: its answers and their `Lifts` where the entry has no Answers
(else its `(default)` mark, and its own `Lifts` where the entry has none; on a part that still offers the plain
answers, the item's answers take their place, with the `Lifts` of a question's own entry, and where the item has none
that an entry can offer with one that lifts, the plain ones stay and the item's are kept in its Context), **Recommended** and **Caveats** where the entry has none (a Recommended keeps the answer's label it
opens with where the entry marks another answer `(default)`), its context, `Due:` and `Scope:`, and of
its `Parts:` those that are open parts of the entry and carry the gate, as **Covers**. **Where the entry has its own
and the item's differs, the entry's stands** and the item's is written in the entry's Context, a line each that opens
*The board item*: its answers with their consequences (where a consequence or the `(default)` mark differs), its
Recommended with the label it backs, its Caveats, `Lifts`, `Due` and `Scope`, and the `Parts` that are not covered. A
Recommended differs where the words do, the label of the entry's default aside. **An entry's step** takes all
the item has.

**A header line that is not read is kept on the entry** (v4.2). Whichever entry an item goes to, its own or one it
goes onto, takes in its Context, a line each that opens *The board item's header line, not read:*, every line of the
item's header block that is no field, names a field the board does not know or gives one of a name a second time, and
each `Kind`, `Added`, `Parts`, `Doer`, `Scope`, `Due` or `Hide until` whose value is outside its form. An HTML comment
is no such line. An item closed as answered or as a home's own line goes onto no entry: its archived file alone holds
them.

**A header value that reads and has no place on the entry is kept the same way** (v4.2), for an item whose kind carries
a field the board's check says it should not. In the entry's Context: *The board offered:* and its `Answers`, with their
consequences and `(default)`; *The board item's Parts:*, *Doer:*, *Scope:* and *Lifts:*, each where the entry does not
get it as a field or a section, a bar inside a label of *Lifts:* written `\|` (v4.3). A step and a look
carry `Doer`; a look carries the fixed answers, so only other answers,
a consequence, or a `(default)` on `Not right: <what>` are written for one, and only a `Lifts` other than `Works`. A
question with no `Answers` is given plain ones, so a `Lifts` equal to theirs is not written.

**What was said** goes where the question or step goes, in the order given, each dated the day it was given. A reply or
a decision by one who may answer the gate it goes to (the gate's person, or any name of `People:` where the ledger's
`Answered by:` is `any`) is an `answered` line; a delegated decision keeps the delegated form. A decision with no `by`
is the gate's person's; a reply with no name is nobody's, and a note. The **person has said**
something on an item, in the rows above, where one of these has. A
waiting-only decision is never `answered`: it logs `kept waiting` and writes `Asks again:` 30 days after it was given,
or nothing where that day has come. An answer given on or after the entry's *Not yet* takes its `Asks again:` off, and
a *Not yet* of the item's writes the field only where it is not older than the entry's last. A reply or a decision by
anyone else, on `People:` or not, is a note. So is each line of an item's Log that is no reply (no name before its
words, or a second line of one), comments aside: *on the board's Log: <line>*. A `Hide until:` is not carried over: a note says *the board hid this until
<date>*. A gate the move writes is logged `gate added` on the day its item was added.

**Every entry an item is closed onto logs `moved from board item <id>`**, one filed for it among them, even where
the entry already had all the item had and nothing else on it changes. An item closed as answered (`lifted`) or as a
home's own line (`machine`) is closed onto none.

**An entry of its own** is `Priority: Medium`, `Type: debt`, `Part of` nothing and blocking nothing, and its Context
holds the item's context, anything of the item that has no other place, and the item's id and `Context:`.
- A **step or look** is a `**Last step:**`, so its **Done** or *Works* archives it.
- A **question** is `Kind: build`, with the `Owner` most build entries have, its Fix *Do what the person answered: the
  answer is in the Log, and what it means is in the Answers* and its Done when *What the answer asks for is done, or it
  asks for nothing*; its `Lifts` are the item's own or, with none, every answer but a form and a waiting-only label,
  `Go` among them or not. Answers an entry cannot offer are kept in its Context. A question left with no answers,
  having had none or none an entry can offer, offers the **plain answers**: the gate sweep's `Go | Not yet`, with
  `Lifts: Go`, since a `decision` a pull request adds needs an answer that lifts it (*A gate a pull request adds*).
  The person may still answer it in their own words.
- A **check on a day** is `Kind: build`, with the `Owner` most build entries have, its Fix *Make this check: <the
  item's words>*, its Done when *The check is made, and what it found is in the Log or in an entry of its own*; a reply
  on it is a note.

`take-board` can be run again, each run taking what is left. It exits 1 while an item is **listed** (printed with why):
another repo's, for the session to file in that repo's ledger, or ask that repo to, and then close naming the entry or the ask; an item whose `Decided` does not read as an answer, for the session
to write it in its form or take it off (nothing else of the item is moved before that); from v4.2 an item whose
`Closed` does not read as a close, which closing it would write over, for the session in the same way (an `fyi` or a
home's line is not: an `fyi` stays and the home's record holds the line); a question whose Context names no gate, on which someone else who
wrote is asked the same on its entry or on a part parted from it, for the session to name the gate; a question in other words, which the session either writes once
with `ledger.py ask` and closes with `board.py done`, or files with `--own`; one it cannot write, for the session to
mend; or a `.md` file in the board's directory that the read skipped (no header fields, no `## ` line, unreadable, or
not named `<id>.md`), listed by its file name. So it exits 0 only when the board holds notes alone and none of the six lines. A listed item the session settles by
hand is closed with a why that opens `moved to TD-n`, and the entry's Log names it by its id.

**A move that has fallen behind is made again only where something changed.** The session rebases, then runs
`take-board --put-back --then <dir> --now <dir> --moved-from <commit> [--board <dir>]`, `migrate-body` and
`take-board`. `--then` is a directory holding the files of the commit that `Moved from:` names, `--now` those of the
commit the rebased branch now leaves the default branch at, whose id `--moved-from` gives; each holds the ledger and
the board at the relative paths `--ledger` and `--board` give (`git archive <commit> docs | tar -x -C <dir>`). The
writer reads no git. From v4.4 a `..` in a path it is given is read as the file system reads it, after any symlink
before it, and each file is written once, however many spellings lead to it: one named through a symlink is written
where the symlink leads, and the symlink stays.

**What has come since** is `moved_since(then_tree, now_tree, repo=None)`, `[{what, id, change}]`, `change` `added`,
`changed` or `gone`:

| `what` | Compared |
|---|---|
| `item` | an open board item that is no note: its whole file |
| `gate` | a person's gate on an open entry: its header `Ask:`, its gate sections and the Log lines that name it |
| `entry` | of an entry an open item goes by, whether it is open, and its `Owner:` |
| `line` | the board's `People:`, `Answered by:`, `Delegates:` and `Not answers:`, by the values read, a missing line being its default |

A note, a stamp and any other change to an entry are not named. A comparison refuses nothing: a `Blocked by` item that
opens as a person's gate and is read as none (`decision (Pat) about the export`, `decision Pat`) is a `gate` too,
compared as written, since the commit `Moved from:` names cannot be mended.

**What goes back** (`put_back()`) is everything that names, **each with its whole group**: an entry; every item that
goes by it or has it in its `Parts:`; every entry the move made from any of these (one the branch alone has whose Log
names an item, or that was parted from an entry); and any entry on which the move wrote the name of one it made. An
item or an entry in two groups makes them one, and an item that goes by no entry is a group with what was made from
it. Every item and entry of a group is written as `--now` has it, an item's closed copy goes from the board's archive,
the entries the move made go, and links to an item reopened are followed back. From v4.3 an entry **renumbered** since
the move goes back under its old number: it is one under a number neither `--then` nor `--now` holds, with the title,
every gate and answer Log line, and the Why of an entry `--then` holds (the Why as `--then` or `--now` has it). It is in
one group with that number, and what named its new id in the other entries and the rank file names the old one again:
every file `renumber` rewrites is rewritten back, a file with no number yet among them, and an id counts by its number,
however it is spelled, as `renumber` counts it.
An entry that would go, and is neither one the move made nor one `--then` holds under that number or renumbered,
refuses the whole put-back. So are the group of an entry that has
lost what the move wrote for an item closed onto it, and of each the move parted that now stands as `--now` has it: a
conflict resolved to the default branch's copy drops what the move had written. An entry has lost it where **no Log
line that `--now`'s copy of the entry lacks** names the item (every line counts where `--now` has no such entry): an
entry may name an item before the move, and such a line says nothing of what the move wrote. **Where one of the four lines changed,
everything goes back**, those lines in both `README.md` files too; the stamps stay as they stand. The same write sets
`Moved from:` to `--moved-from`, so the line never passes a change that was not put back; with nothing to put back it
is all the write does. It runs no `gate()`, takes neither `--id` nor `--own`, and is refused where the ledger has no
`Moved from:` line. A repo with no board runs it, without `--board`, for its entries alone. It is refused (exit 2), nothing
written, where `--board` is given and `--now` holds no such directory, and where none is given and an entry's Log says
it took an item from a board, or `--then` or `--now` holds a `user_attention` directory beside the ledger's: a board
read as empty would take back what the move made of it, or miss a line of its `README.md` that changed.

### A person's write, judged (v4.0)

A tool that presses for a person, or sweeps, lands its write as a pull request it merges at once. In a moved ledger
`person_pr_verdict(base_tree, head_tree, subject, created_at=None, merged_at=None, *, resolve=None)`, in
`ledger.py` beside the planners it runs, proves that the diff is exactly what the writers make of that write: it
reads the parameters from the head, **makes the write again from the base, and compares every file byte for byte**.
It returns `{carve_out, flags, review, events}` as the other verdicts do, `flags` always empty. It takes the place,
in a moved repo, of the board edit, decide lift, ledger lift and question verdicts (*The merge gate's verdicts*),
which judge a repo that has not moved as before; `tripwire()` and `uncovered_decisions()` judge a moved one too
(*The merge check of a moved ledger*). It proves the shape of a write, never who pressed: whose pull
request it is, is the consumer's to check.

The trees map paths to texts and hold **the whole ledger**, `archive/` and `unnumbered/` included, **and every other
path the pull request changes**. A file they leave out is not judged, and to the writers is not there: with a waiting
live check missing from both, an archive that leaves it ungated passes. `created_at` is the pull request's opening day,
the UTC clock's when not given, and `merged_at` its merge's. The new Log lines carry one date, and it and a note's
`Closed:` are no more than a day before the first and a day after it, and no later than the second. A line an entry
already had is not new, under the file name a number takes from it or with its relative links rewritten by a move.
`resolve` is `pickable()`'s.

**The commit subject of a person's write** is written by `person_subject(tool, action, args, session=None)` and
read by `person_subject_parts()`: `<tool>: person <action> <args> (session <name>)`, `session` else `n/a`. One
subject is one write. A gate sweep's lifts keep their own subject (`sweep_subject()`).

| `action` | `args` | The write made again |
|---|---|---|
| `answer` | the entry's id | `answer` (*Asking, stepping and answering*): a lifting answer, *Done*, *Works*, **Lift the hold**, a *Not yet* with its day, any other words, a delegate's answer |
| `ask`, `step` | the entry's id | `ask`, `step` |
| `new` | the new entry's id | `new` with a step (a last step or not, a look or not) or a question: an entry filed for the person, as their *Make it an entry* files one |
| `left-answer` | the id of the entry written | `left-answer`, on the entry the question was about or on a new one |
| `done`, `design` | the entry's id | **Done…** and **Back to design…** (*Closing by hand and sending back to design*) |
| `archive` | the entry's id | `archive`, Resolved or Dropped, as the tool makes it for a person's answer or a design's last part |
| `number` | `TD-n=<file name without .md>`, one each | `number` |
| `check-build` | the waiting entry's id, the new entry's | the sweep's `check-build` |
| `notes` | the items' ids | each a `Kind: fyi` item added 30 days (`NOTE_DAYS`) or more before the day it is closed, closed by the board's `done` edit, its why any words, and moved under `archive/` |

**An `ask` with a stage's mark** (v4.2; *Asking, stepping and answering*) is made again with its mark: the nonce is
read from the head entry's last Log line, where that line is new, is `asked by the stage record: <nonce>`, and comes
right after a new `gate added` or `asked again` line. A line in any other form or place is read as no mark, so the
bytes differ and it takes review; a mark the base's entry already holds is the writer's refusal. No other write
takes a mark.

**What a `new` or a `left-answer` reads from the head** is what the writer was given. Of a `new` entry: its title; its
`Why`, `Fix`, `Done when` and `Location`; its header fields but those the writers write; what its `Blocked by` waits on
besides the person; its step or question and that gate's person; its `filed by` line; its number and take. Of a
`left-answer`: the question, the person's words and who gave them, and of an entry of its own its title, number, take,
`Owner` and the entry its `Why` says the question was about. So a byte changed in any of these words is still the
write, and a byte of what a writer writes is not. Any other section or line is in no write made again: it takes review.

Each passes with the other files the same write changes and no more: the covered parts', the files a move repoints,
and at an archive the live checks that waited, gated by the base's `Live ref:` line.

**What takes ordinary review**, though a writer could make it:
- **a delegate's answer** no grant of the base ledger covers, over the base entry's `Scope:`;
- **a question that stands under a `Scope:`** at the head, a new entry's too: only a reviewed pull request gives an
  entry one (`person-scope`; an answer whose asker is gone is written on an entry that has one, which keeps it);
- **a release**: an `ask` or a `step` that lets a covered part go is a session's work
  (`person-release`);
- **an `archive` with no ground**: the base entry holds no answer of the person's to a question (one standing on
  each `decision` it carries, with no `step` beside; or, with no gate left, a `decision` lifted by an answer as the
  newest of its gates' Log lines), and is no `Kind: design-first` entry whose parts, one at least, are all archived
  (`person-archive`);
- **a `new` with no step and no question**, and `new --unnumbered`;
- **a board note added, replied to, snoozed or closed by a press**: a moved repo's board takes only the sweep's
  closing (`notes`);
- a step found done, `applied`, and every write the table does not name.

**An `archive`'s ground is coarser than the answer.** Which answer asks for an archive is in the home's record, not in
the ledger, so any lifting answer to a `decision` that is still the newest of its gates' Log lines is ground, whatever
it said and however old: after a *Go* that sent the work to be built, an archive as Resolved passes with nothing built.
Whether to archive is the caller's to have right.

`review` names the first of these that holds, or `person-not-moved` (the base ledger declares less than 4),
`person-subject`, `person-date`, `person-log` (the head's Log or files hold no such write), `person-refused` (a
writer refuses it) or `person-bytes`, which names the files that differ; `person-files`, `person-note` and
`person-unread` say a file the write names is missing or cannot be read; a sweep's lifts give their own kinds.

### The merge check of a moved ledger (v4.0)

Where the **base** declares 4, `tripwire()` and `uncovered_decisions()` read the ledger alone: no board item is
asked for, and nothing says the sweep files one. `tripwire()` returns a flag for each person's gate, a `decision`
or a `step`, that an entry open at the base no longer holds at the head; an entry archived, or gone, holds none,
whatever its `Blocked by` says. `uncovered_decisions()` returns the refusals on what the diff adds, and `move-back`
below, its `flags` empty. Both are called as before, and `subject` and `boards` are read by nothing.

**A gate that goes away** is accounted for by one of these, read from the entry's new Log lines, the last one for
the gate among `gate applied`, `gate found done` and `gate lifted`:

| What accounts for it | It passes where | Flagged otherwise |
|---|---|---|
| `gate applied` | an answer of the person's stood on the gate at the base, and not **Not clear** or a `Not answers:` text; or the base's `People:` did not list the gate's person and the head's entry carries a gate, one the base's did not hold, of a person its `People:` lists | `tripwire-applied` |
| `gate found done`, with its why | the base's gate is a `step`, and no look | `tripwire-found` |
| `gate lifted … answer` | it is the person's own write (below) | `tripwire-road` |
| the entry archived | an answer of the person's stood on the gate at the base, not **Not clear**: the archive ends it | — |
| none of them | — | `tripwire-unanswered` |

An entry that left its number (a number given, a renumber) is read at the new one, with its title and every Log
line of its gates. A gate line it gained with its new number is no bar, to a gate that goes away or to one the pull
request adds: a gate the entry held under its old number is not added. One that lacks a gate line the old entry had
is not that entry: the old one's gate is gone, and the new one's is judged as added. Where more than one old entry
could be it, a pull request's added gates are read against the one that held the most of this entry's gates, the
lowest-numbered of equals. A flag or a refusal names an entry with no number yet by its file.

**The person's own road** is a press (**Done…** among them), `ledger.py answer`, or a delegate's answer under the
base's grant. The write is **made again from the base entry by the writer of that act** (`answer_entry()`, or
`done_entry()` where the head archives the entry `closed by …` on a `done` answer; with `covered_writes()` and, for
a last step, the archive), from the words, the person, the delegate and the date of the head's Log line, so a
refusal of the writer's refuses it. These are the writers *A person's write, judged* runs. Unlike that verdict,
which compares whole files, this compares **what the act writes**: each Log line it adds, each header field and
section it writes or takes off (`Blocked by` aside, the gate's removal being what is judged), and where it
archives the entry, that the entry is archived; and the same of each covered part it writes. The rest of the entry,
and every other file, is left to the pull request's review, so an answer may be followed in one pull request by the
work and the archive. A gate field or section the head writes anew for a gate it adds is that gate's. A link of a
Log line or a section may be written as an archive's move rewrites it.

**A covered part** (the base's covering entry names it in **Covers:**) is read through that entry:

- `gate applied` passes where an answer other than **Not clear** stood on the covering entry's gate at the base,
  and at the head that gate is gone, or the covering entry logs it `asked again` or `gate applied` (another question
  asked after it) and names the part no longer;
- `gate applied` also passes where the base's `People:` did not list the gate's person and the part, at the head,
  carries a gate, one it did not hold at the base, of a person the head's `People:` lists, as in the table above;
- `gate lifted` passes where the covering entry, at the head, takes an answer that lifts, and that answer, written
  again from the covering entry at the base, takes the part's gate off, whether or not the head then asks a new
  question on the covering entry;
- anything else is flagged (`tripwire-covered`). A part whose cover the same pull request added is not covered at
  the base, so it goes by the table above, with no answer of its own.

**A gate a pull request adds** is each person's gate an entry holds at the head and did not at the base. Unless the
entry is covered at the head (its parent carries the same `decision` and names it in **Covers:**, the sentence, the
answers and the person then being the parent's), it is refused:

| Kind | Where |
|---|---|
| `gate-no-sentence` | it has no **Ask:**, or for a step not exactly one of **Step:** and **Last step:** |
| `gate-no-lift` | a `decision` with no answer that lifts it |
| `gate-person-unknown` | the head's `People:` does not list its person |

and `gate-second` refuses an entry that gains a gate and would hold two, of one person or of two. Two that stood at
the base are `check()`'s to flag.

**A moved ledger stays moved.** Where the base declares 4 and the head less, `uncovered_decisions()` refuses the pull
request (`move-back`) and judges nothing else: the old rules would find no board item behind any question, so going
back is a person's to merge.

**The pull request that moves a repo** has a base ledger below 4 and a head at 4. A ledger new at the head (the base
holds neither `docs/ledger/` nor `docs/technical_debt.md`) is no move: it has no gate to keep, none of the refusals of
a move applies, and what it adds is judged as above. No commit subject exempts it, the migrate
commit's included. Whether each board item was carried over rightly is the review's to compare.

**A move takes no gate off.** Each `decision` an open entry had at the base is still on that entry, under its number or
the one it was given, or on an entry `migrate-body` parted from it: new at the head, `Part of` it, its Why opening
*parted from TD-n, which carried two people's gates*. Where the move also gives that entry another number, `Part of`
and the note may each name it by either. The one exception is a gate of a person the head's `People:` does
not list: it passes where the new Log lines of that entry, or of one parted from it, have its `gate applied` line and
that entry, or one parted from it, carries a gate of a listed person that the base's entry did not hold. A gate that
already stood beside it takes no question's place. Anything else is flagged by `tripwire()` (`tripwire-move`), an archive
of an entry that had a gate among it; no lift of the old rules passes, so an answered gate is lifted before the move or
after it. A gate the pull request adds is judged as above; one an entry parted from another takes with it was there
and is not, unless the entry it was parted from still carries it at the head: that is a copy, and is judged as added.
A gate is taken by one part only: of the parts of one entry that hold it, the one with the lowest number. Each further
one holds a copy, judged as added.

**What it may not leave** is refused by `uncovered_decisions()`:

| Kind | Where |
|---|---|
| `move-from` | the head's ledger has no `Moved from:` line, or an empty one |
| `move-board` | the head's board holds an open item that is no `fyi`, or a `.md` file that does not read as an item |
| `move-board-line` | the head's board `README.md` has `People:`, `Answered by:`, `Delegates:`, `Not answers:`, `Swept:` or `Swept-deep:`, one refusal each |
| `move-log` | an item closed at the head and not at the base, its `Closed:` why opening `moved to TD-n` or `moved onto TD-n`, and `TD-n`'s Log at the head has no line, among those the base's copy of the entry lacks, that names the item (every line counts where the base has no such entry) |

A line the base already had may name the item, and would hide a write that a resolved conflict dropped. The cure of
`move-log` is `take-board --put-back`, or, where a session closed the item by hand and the entry has what it had,
writing the line.

**What has come since** is `moved_behind(then_tree, now_tree, repo=None)`, `[("move-behind", text)]`, one for each thing
`moved_since()` names (*Moving a repo*): `then_tree` the commit `Moved from:` names (`moved_from()` of the head's
ledger), `now_tree` the default branch as it stands. Reading those trees, and saying where the named commit stands, is
the caller's. It is that commit and not the base: after a rebase the base is the default branch, whether or not
anything was carried over again.

