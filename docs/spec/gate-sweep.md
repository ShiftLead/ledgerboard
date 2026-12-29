**The gate sweep** (v2.4) is what a host's periodic sweep of one repo's ledger does, decided here and nowhere else;
the host gathers the inputs (the boards it reads, its event checks' outcomes) and writes the outputs. It keeps no
state: the boards, their archives and the ledger's Log are its state, so running it again over its own writes files
and closes nothing. A board is `(origin_url, basename, board)`, `board` a `Board` read whole (*Reading a board*; v3.0, where v2.x took
the board's and its archive's texts), named by its origin's `origin_key`,
else by its basename; **this repo's own board** is the one whose `origin_path` is `repo` (else whose basename is).
On it a bare `TD-n` names this repo's entry; on any board, `<repo>#TD-n` with `repo` (compared case-insensitively).

`covers(entry_text, gate, boards, repo)` returns `[(board, item, state)]`: each `decide` item whose Context names
the entry and the gate, or the entry's parent (its `Part of`) with the gate and the entry among its `Parts:`, with
nothing after the gate (a Context that goes on past it, `TD-4 decision (pat) — design ready`, names no entry here), on a
board whose `People:` lists the gate's person (any board, for an event). Its state is `open`, `decided` (open, with
`Decided:`), `closed` or `closed-decided` (closed: on a v3 board, its file under `archive/` or carrying a `Closed:`
outside it, as *Reading a board* states; on a v2 board, closed on the board or in its archive). Only `open` and
`decided` cover.
From v4.0 (TD-345) a `Decided:` whose label the item's own board declares in its `Not answers:` (*The board*) is no
answer here: the item's state is `open`, or `closed`, as with no `Decided:`, and every rule of the sweep below reads
it so. Open, it covers its gate still, and closes once the gate is gone as an unanswered question does, being no work
order; closed, it opens no `reask_days` window and owes no lift; and it does not satisfy the `; board <repo>` audit.
Only an item `covers()` finds counts toward a lift by answer on this repo's board (a `gate lifted … answer`
line with no suffix, or with `; shared board item left open`; v3.6 says so, and no release did otherwise): an
`act`'s `done` records no answer, and an answer on a `decide` naming several entries, or the entry with no gate,
is not counted for any of them. A lift resting on such an item is an override (`lift_gate(…, override=)`),
which review reads.

`sweep(entries, boards, results, today_utc, today_local, reask_days=30, event_age_days=30, repo, *, resolve=None)` returns `{to_file:
{board: [item]}, to_close: {board: [item id]}, lifts: [{id, gate, kind, evidence}], near:
[{id, gate, board, items}]}`, `to_close` listing ids (v3.0) and `near` the near items (v3.6, below); an item
read from a v2 line with no readable date has no id and is never in `to_close`: the sweep leaves it for a person, as
a line it cannot name by id. `entries` are the ledger's
and the archive's texts; an entry is open unless its Status is an archived one, and only open entries file or lift.
`results` maps `(TD-n, event name)` to a check's outcome (`passed`, `not yet`, `impossible`, `error`), or to
`(outcome, evidence)`. Log ages and `until` dates are read against `today_utc`, `Decided:` dates against
`today_local`. Each item filed is `item_file()`'s arguments (the same names); the host adds today, its `Due:`, session and host. Below 4 it refuses boards holding no board of `repo`; at any version
a negative or non-whole window, and a `repo` outside the `<repo>` grammar. `resolve` is `pickable()`'s resolver for `<repo>#TD-n` items (v3.5), called only to tell whether a blocker of a
decision the sweep would otherwise ask is in flight (below); one that raises propagates. Per gate of an open entry:
- **`decision (<p>)`**, not covered and with no `kept waiting` Log line for it newer than `reask_days`, and no item
  `covers()` finds answered without a lift within `reask_days` (one closed `lifted` is not counted, v4.0: *One filing
  rule*), not held by an answer owing a lift (below), and not deferred (v3.5, below): a `decide` whose text is the entry's Ask (the first outside a comment, *The body's shape*; else its
  title; else, v4.0, where the title is empty too, `<ref> waits on decision (<p>)`, `<ref>` the entry as the item's
  Context spells it), its answers the entry's own (*An entry's own answers*: `entry_answers()`'s `answers`, `default` and `lifts`),
  else `Answers: Go | Not yet.` (v3.3: also when the entry's answers are refused, its detail context then saying
  so), on **the person's board**: this repo's own if its `People:` lists `<p>`, else the
  listing board with the lowest pick key (`origin_key`, bytewise; boards with no readable origin after, by lowercased
  basename). Its Context is `TD-n decision (<p>)`, written `<repo>#TD-n …` on another repo's board. From v3.3 its
  detail block's context is the entry's `**Context:**` section (*The entry*, *Data fields*; read with HTML comments
  dropped, so the first outside every comment, *The body's shape*), its whitespace collapsed
  to one line, where the entry has one; else it is the sentence earlier releases wrote, `TD-n (<title>) waits on
  decision (<p>), and no board item asked for it`, with no ` (<title>)` where the title is empty (v4.0). When no board
  lists `<p>`: an `act`, `decision (<p>) on TD-n has no board: …`, on this repo's own board.
  An **answer owing a lift** (v2.7) is an item `covers()` would find for an entry's `decision (<p>)`, closed, whose
  `Decided:` label lifts, dated `D` no later than `today_local`, given by `<p>` (or by no one named, or, under `Answered by: any`, by a name on
  `People:`). It owes the lift to each entry it covers (its Context entry, in the ledger or the
  archive, and each `Parts:` id `Part of` it) that is open and carries the gate, and whose Log has no `gate lifted:` line for the gate dated on
  or after `D − 1` and no `gate added:` line for it dated on or after `D + 2` (a board's date is local, a Log's UTC).
  The answers owing for one Context entry and gate, on any board read, file one `act` on the newest one's board
  (between boards whose newest answer shares that date, the first by pick key), when one of them is within
  `reask_days` and an entry they owe is not covered: Context the Context entry with the gate and ` lift`, its text
  `<gate> on TD-n was answered with a lift on <D> but still stands on <ids>: lift it.`, `<D>` the newest answer's
  date and `<gate>` as its Context spells it, `<ids>` every entry they owe that nothing covers, in number order; not while one of its identity
  is open, nor when one, open or closed, on any board read or its archive is dated on or after the newest answer's
  `D − 1`. An entry
  owed is held: it is not asked again while an answer owing it is within `reask_days`, or while an act
  for the Context entry and gate of an answer owing it is open on a board read or filed in the same sweep.
  Where any answer in the group is delegated (v3.4), the act follows the newest delegated answer `d` (ties broken
  by the pick key, as `last` is) instead of `last`, its delegate, person and scope as `d`'s `Decided` writes them:
  its `text` is today's with ` by <delegate> for <person> (<scope>)` after `answered with a lift` and `d`'s date in
  place of the newest, exactly
  `<gate> on <ref> was answered with a lift by <delegate> for <person> (<scope>) on <d's date> but still stands on <ids>: lift it.`,
  its `detail.context` likewise, exactly
  `<ref>'s <gate> was answered with a lift by <delegate> for <person> (<scope>) on <d's date>, and the item was closed as lifted, but the gate was never lifted on <ids>`,
  its `detail.question` today's, and its `detail.recommended` exactly
  `Lift it with ledger.py set --blocked-by … --by <person> --delegate <delegate> --scope <scope> --answer "<answer>"; that PR goes to review. Not an override, which would record the person's own lift; to ask again instead, close this and add the question`,
  `<answer>` being `d`'s label, and `set --blocked-by …` written as shown, with no entry id and a literal `…`
  (the act's ids name the entries, and the session fills the gates each keeps; today's act recommends an
  override, which has no such form). With no delegated answer in the group the act is today's, byte for byte. Its
  board and ids are today's (from `last` and the group). The longer `text` is the package's; a consumer's rules
  for text a person reads apply where it shows it. Elsewhere the sweep reads `decided_by`, the person: a delegated
  answer covers its gate and opens the `kept waiting` window as the person's would.
  A decision is **deferred** (v3.5) while its entry names a **blocker in flight**: an id of its `Blocked by` that,
  followed through Superseded entries as `pickable()` follows it (*Superseded and dropped*), ends at an open
  entry — one of `entries` the sweep reads as open (an entry of `entries`, wherever held, is open unless its
  Status's first word is Resolved, Superseded, Dropped, Done, Moved or OBE, so one with `Built`, `Open`, no Status
  or a word outside the vocabulary is open), or a `<repo>#TD-n` `resolve` answers `open` — and not at
  the entry itself, at one of its descendants (entries `Part of` it, or of one of them) or at one of its
  ancestors, which written directly `pickable()` flags (`cycle`, `legacy-part`). One that ends Resolved, Dropped, at no entry, in a loop, at a
  Superseded entry with no successor, or at a `<repo>#TD-n` no resolver answers is not in flight. A part's
  decision is also deferred while its `Part of` parent, one level up, is open, carries the same gate (its person
  compared case-insensitively) and names a blocker in flight, read on the parent (the parent's own id,
  descendants and ancestors excluded): a held build waits with its design. While deferred, the sweep files no
  `decide` for it, so the question is asked once the work it waits on has ended; the bullet's other conditions
  then decide as before. Nothing else defers it: not the entry's own open parts (a design's held builds wait on its
  decision), nor its other gates. A decide already open stays open (*The close rule*). The `has no board` act is
  filed as before. An entry of the ledger with an archived Status is not open here, though `pickable()`, which
  reads by place, still blocks on it;

  **Near items** (v3.6). Before filing the decide, the sweep reads the entry's near items for the gate. An item
  names the entry when one of its Context's refs, read as that board reads refs, is the entry, or is the entry's
  `Part of` parent while one of its `Parts:` ids, read the same way, is the entry. A near item is an open item
  (state `open` or `decided`) on any board read, of any kind but `fyi`, that names the entry and that `covers()`
  does not find for the gate; except an item whose Context names exactly one gate, not this one, and an item of
  the sweep's own for this entry and gate: its Context names exactly that one entry and exactly one gate, this one,
  and either goes
  on after the gate with `lift` or `board <repo>` (the words after the gate, trailing `.`s dropped, whitespace collapsed and
  compared case-blind: `lift` exactly, or beginning `board `), or its words hold any of the sweep's fixed words (those of *One
  filing rule*, then `was answered with a lift`, taken in that order) and the item is of the kind the sweep files
  with the first it holds. Gates compare by their keys, and a Context's gates are counted once per key in both exceptions, and in the sweep's own its refs once per spelling (a repo's case aside: `TD-n` and `<repo>#TD-n` are two); refs are
  read as the sweep reads an item's Context entry (a bare `TD-n` on this repo's own board, `<repo>#TD-n` naming
  this repo on any). Such an item asks about the entry in a form whose answer the merge gate does not count
  (above). With any that has an id, the decide is filed all the same, and its detail block's context, assembled as
  before (with any clause the sweep already adds), a single trailing `.` of it dropped, ends `; <named> also
  <verb> <ref>, but only an answer here is counted when <gate> is lifted`: `<named>` is `item <id>`, or `items
  <id>, <id>…` ordered by id, then board name (both bytewise), each followed by ` on <board>` when on a board other than
  the one filed on (named as the sweep names boards); `<verb>` is `names` for one item, `name` for several;
  `<ref>` is the entry as the filed item's Context spells it, `<gate>` as the entry spells it. An item with no id is
  not named. `near` holds one record per decide so filed, `{id, gate, board, items}`: the entry's `TD-n`, the gate
  as the entry spells it, the board filed on, and `items`, the named items as `[board, item id]` in the clause's
  order; in entry-number order, then the entry's gate order; `[]` when there are none. Nothing else about the
  decide changes, and no near item is read when no decide is filed.
- **`until D`**, D reached: a lift, `kind: until`, evidence `date reached`. Nothing is filed;
- **`event (<name>)`**, by its outcome, on this repo's own board: `passed`, a lift (`kind: event`, the result's
  evidence); `error`, an `act` `Event check broken on TD-n: …`; `impossible`, a `decide` `… can no longer happen.`
  with `Answers: Drop the gate | Rewrite the check | Drop the entry. Lifts: Drop the gate.`; `not yet` with the gate's
  age (`gate_age`) over `event_age_days`, a `decide` `Still waiting on <gate> for TD-n?` with `Answers: Keep waiting
  (default) | Drop the gate | Rewrite the check. Lifts: Drop the gate.`; no outcome, nothing. At most one per gate;
- **a `gate lifted: … ; board <repo>` Log line** whose named board, open, closed or archived, holds no item with a
  `Decided:` whose Context names `<this repo>#TD-n` (a board not read holds none): an `act` on this repo's own board,
  `… holds no decided item …`, its Context `TD-n <gate> board <repo>`.

**One filing rule** holds for every item but the decision's own (whose rule is *covered*, above) and the `was answered with a lift`
`act` (whose rule is the same bullet's): an item's identity
is its Context's entry, gate and what follows the gate, its kind, and its fixed words (`has no board`, `Event check
broken`, `can no longer happen`, `Still waiting on`, `holds no decided item`) read in the item's words (v3.0: on a
v2 line, words a Context or a reply holds are none of them). It is filed only when no item of that
identity is open on any board read, none was answered within `reask_days` with a label that does not lift (dated by
its `Decided:`, not its `Closed:`), and the entry's Log has no `kept waiting` line for the gate within it
(here and for the decision's own item, a line whose date is no day of the calendar opens no window, v4.0). The
`; board <repo>` audit's `act` is the one exception to that last condition: it is filed whatever `kept waiting` lines
the Log holds, since such a line says the gate still waits, never that an answer stands behind a lift. An item
closed with the why `lifted`, whatever its answer, or closed with no answer, opens no window, here and for the
decision's own item: its question is settled, so a gate added again is asked at once (v4.0; until then an answer
that does not lift opened one even so). A lifting answer whose lift never happened owes it, and is the `decision
(<p>)` bullet's (above).
An item the sweep filed is never rewritten: an entry that gains answers keeps the item already open.

**The close rule.** Of the open items about this repo's entries on any board read, the sweep closes (by id):
- never one decided with a work order (an answer that neither lifts nor only waits); nor one whose Context entry is
  in neither the ledger nor the archive, which is left for a person;
- the gate is **gone** when neither the Context entry (open) nor any `Parts:` id carries it. Any `decide` keyed to
  the entry and gate, and the host's `lift was closed` item (Context `TD-n <gate> lift`, without `was answered with a lift`),
  close once it is gone;
- the `was answered with a lift` `act` once no answer on any board read for its Context entry and gate owes the lift
  (v2.7);
- `has no board` once it is gone or covered; `Event check broken` once it is gone or the check's outcome is not
  `error` (no outcome changes nothing); `Still waiting on` once it is gone or the check says `impossible`;
- the `; board <repo>` audit's `act` once that board holds the answer, or the Log line is gone.

**What a sweep reads** (v3.0): each board whole, every month of its archive. An answer owing a lift may be of any
age, and keeps the sweep's act open while it owes; the `; board <repo>` audit takes a decided item of any date. The
rules that judge a window reach back to `today_utc − reask_days − 2` (a `Decided:` date is read against
`today_local`, up to a day from UTC, and an item closes no earlier than it is decided), but those two reads need
every month, so a sweep reads no board with `since`.

**A moved ledger's sweep** (v4.0). Where an entry text declares `Ledgerboard: 4` (*A moved ledger*), `sweep()`
does none of the above that files, closes or looks for a copy of a question: what the person owes is on the entry
alone, so no decision is looked at, no item is filed, and no answer owing a lift or `; board <repo>` line is read.
No step or decision is deferred, asked again or audited. `boards` may hold no board of this repo, since a repo may
keep none; `reask_days` and `today_local` count for nothing but the notes' age. It returns `{to_file: {}, to_close,
lifts, near: [], builds, unnumbered}`:
- **`lifts`** is as above: an `until` whose day has come and an `event` whose check `passed`.
- **`to_close`** holds, under this repo's own board's name, the id of each open `fyi` item on it added 30 days
  (`NOTE_DAYS`) or more before `today_local`: a note that old moves to the board's archive. Every other item, and
  every other board, is left alone.
- **`builds`** holds one record for each `until` or `event` gate of an open entry that a session has to see to,
  `{id, gate, wrong, evidence, title, why, fix, done_when}`, `id` the waiting entry's, in entry-number order, then
  the gate order. `wrong` is the first that holds: `broken`, the outcome is `error`; `impossible`, it is
  `impossible`; `waited`, an event that did not pass (`not yet`, or no outcome at all, which nothing else would ever
  say) whose age (`gate_age`) is `event_age_days` or more, counted anew from the newest `check filed` line for the
  gate. `evidence` is what the caller gave with the outcome, or null; `check_build()` joins its runs of white space
  into one space and writes `<!--` as `<! --`, so free text from a failed run neither breaks the entry nor hides in
  it. The words are `check_build()`'s: a plain title, a Why naming the entry, the gate and what is wrong, the Fix
  *Repair the check, drop the gate, or ask the person on TD-n.* and the Done when *TD-n waits on a check that can
  pass, on the person, or on neither.*
  There is no record **while the entry carries a person's gate** (the question is asked already, and the Done when
  holds), nor **while an entry filed about that gate is still open**: one its Log's `check filed` lines name, a
  Superseded one followed to its successor in this ledger, unless that successor is the waiting entry itself.
- **`unnumbered`** names the files that wait for a number (`unnumbered/<name>.md`, in name order). The caller takes
  the ids and writes them with `number` (*The ledger writer*).

The caller takes an id for each record and files it with `check-build` (*The ledger writer*), the new entry and the
waiting entry's `check filed` line in one write; the line is what stops a second. A ledger below 4 is swept as
before.

**A lift that could not be written** (v4.0). The sweep reads entries and outcomes, never whether a caller's write of
a lift went through, so no record of `builds` says that one did not: a gate whose day has come or whose event passed
is under `lifts` on every pass until it is gone, and the caller tries it each time. Where `ledger.py lift` refused it,
or `--check` then gave a new error or could not run, the caller undoes its own write and files the entry with
`check-build --wrong unwritten`, `--evidence` the refusal or the error. Its title and Why say the lift could not be
written, its Fix is *Mend what refused the lift and lift the gate, or ask the person on TD-n.* and its Done when
*TD-n no longer waits on `<gate>`, or waits on the person.*, since here the check has passed already. The one-open
rule above holds for it too: `open_check_entry()` says whether an entry is open about the gate, and `check-build`
refuses a second. So does the person's-gate rule: while TD-n carries a `decision` or a `step` (`person_gate()`), the
Done when holds already, and `check-build` refuses every `--wrong` there. The caller files nothing, and a later pass,
with the person's gate gone, tries the lift again and files the entry if it still cannot be written. A caller reads no lift pull request's state for the sweep: one closed unmerged holds nothing, and
the gate is lifted by the next pass.

**Preamble lines** — `Name: value` lines before the items (`Kinds:`, `Format:`, a dated stamp
`Name: YYYY-MM-DD (…)`) are kept byte for byte by every edit. On a board read from a directory (`form` `"dir"`,
*Reading a board*) they are `README.md`'s lines, every one of which is preamble, a line shaped like an item among
them (v3.0). `README.md` is the one file a stamp rewrites, so two stamps written on two branches still conflict
there. Which stamps a consumer writes and
what they mean are the consumer's.

**The merge gate's verdicts** (v2.4) are pure functions over a PR's **trees**, each a map from path to text
read at the PR's base or head: the ledger at `docs/ledger/` (v2; a tree with no file under it holds a v1 ledger at
`docs/technical_debt.md`), and this repo's board at `docs/user_attention/` (v3.0, `BOARD_DIR`), or, in a tree with
no file under that directory, the v2 board at `docs/user_attention.md` and its archive at
`docs/user_attention_archive.md` (`BOARD_V2_PATH`, `BOARD_V2_ARCHIVE_PATH`, until v3.0 `BOARD_PATH` and
`BOARD_ARCHIVE_PATH`); the board is what `load_board()` over the tree reads at `BOARD_DIR` when the tree holds a
file under it, else at `BOARD_V2_PATH`, and a stub alone there is no board; the ledger's paths are
`LEDGER_DIR` and `LEDGER_V1_PATH`. A tree holds the same
board paths at the base and the head: every file directly in `BOARD_DIR`, and every file under its `archive/` at a
path the PR's file list names (a moved file's old and new paths both). A verdict judges a PR's board changes from
the two trees, as the paths added, removed and changed in text, never from how the forge reports a move. Each
verdict names what it finds as `(kind, text)` pairs; `repo` is as for the sweep. The consumer fetches the trees,
the file list, the commits and the dates from the forge, and acts on the verdict.

**A repointed file** (v4.0). A close points each link to the item at its archived path (*The board as a
directory*, *A link to a closed item*), so the two lift verdicts, `lift_pr_verdict()` and
`ledger_lift_verdict()`, accept that beside the change each judges. The diff's **moves** are each
`BOARD_DIR/<name>` in the base and not the head whose `BOARD_DIR/archive/<YYYY-MM>/<name>` the head adds, in one
month only. A file is **repointed** when both trees hold it, its text differs, and the head's is byte for byte
`relink(base text, d, d, moves)`, `d` the file's own directory: any file, on the board, in the ledger or outside
both. A repointed file is no part of the change a verdict judges: it is left out of the files, the board's changes
and the changed set, and its Log lines are not read as new. A file that carries anything more, or a link
repointed some other way, is not repointed, and is judged as before. For a file outside the board and the ledger
the consumer puts the path the file list names into both trees; one it leaves out sends the PR to review
(`lift-files`, `ledger-lift-files`). Nothing asks that every link be repointed: which files a writer rewrites
beyond the board's is its caller's choice (`--also`).

What follows judges a repo that has not moved; *The merge check of a moved ledger* says what `tripwire()` and
`uncovered_decisions()` ask of one that has.

`tripwire(base_tree, head_tree, subject, repo)` runs on every PR, the `set by=` route included, and returns its
flags: each `decision (<p>)` that an entry open at the base and at the head loses, unless the diff accounts for
it. It reads this repo's own board alone, at the base and at the head, never another repo's, so its verdict is
the same on every machine. The diff accounts for a removal by a new `gate reassigned` or `override:` Log line for
the gate, or by a new `gate lifted … answer` line whose suffix fits the board (`covers()`, states `open` and
`decided`, being what covers). Where the diff adds several such lines for one gate, the last is the one read, its
suffix and its `by` alike:
- **no suffix:** an item covering the gate at the base carries a new or changed `Decided:` at the head (open and
  decided, or closed; v4.0: an answer is new or changed only when it differs from the base answer both as written and
  as `relink()` would have left it, since a close may have rewritten a link in it or left it, a v3.x writer or a close
  by hand repointing none. One answer may hold links of both sorts, so the head's answer is also read from the head
  file relinked with every item the diff moves (`relink(head file, d, d, moves)`, `d` the file's own directory) and
  is unchanged when that equals the base answer as written or relinked. The relinked base answer is the base file relinked whole for the head file's path, with
  every item the diff moves, so a link to another item the diff closes is followed, the item moved or not; where the
  head moved the item itself, a close, the file is read with the head's `Closed:` added first (`edit_item(base file,
  "done", why, today)`, the head's `Closed:` date and why), since a code span runs across header lines, so a backtick
  in that line or in `Answers:` can keep a link in the `Decided:` as written, and is relinked both with the item's own
  move alone and with every move), or, decided already, is newly closed with the why `lifted` (`Closed: D — lifted`; on a v2
  line `— lifted.`) (the last part of a shared item an older
  writer decided; from v2.7 the last part's item is undecided at the base and gains its `Decided:` with its
  `Closed:`);
- **`; no board item`:** nothing covers the gate at the base, nor at the head, so closing a covering item with
  no answer and logging `no board item` is flagged (`tripwire-no-board-item`). A board with no `People:` covers
  nothing, so every lift there is written so;
- **`; shared board item left open`:** an item covering it at the base still covers it at the head, and another
  entry it lists (its Context entry or a `Parts:` id) still carries the gate; and (v2.7) no such item gains a new
  or changed `Decided:` at the head while it stays open, since that answer would speak for the entries left
  (`tripwire-shared-decided`; new or changed as under **no suffix** above, so a link a close repointed is no
  change);
- **`; board <repo>`:** `<repo>` names a repo other than this one; the sweep's audit is the backstop.

A lift line whose `by` is not the gate's person is flagged (`tripwire-by`) unless it has no suffix, the base board
says `Answered by: any` and lists `by`, and the covering item's head `Decided:` names `by`. The other flags are
`tripwire-unanswered` (no line accounts for it), `tripwire-no-decided`, `tripwire-no-board-item`, `tripwire-shared`,
`tripwire-shared-decided` (v2.7) and `tripwire-board`. Where the tripwire compares an item's answer (v3.4) it
compares `(decided, decided_by, decided_delegate, decided_scope)`, so a change of the delegate alone is a change of
the answer. From v4.0 (TD-341) a `Decided:` whose label the base board's `Not answers:` declares is no answer
there: an item that gains one, or whose answer becomes one, gains no `Decided:` for any rule above, and an item that
holds one at the base and gains a real answer gains a `Decided:`, as an unanswered item does.
Exempt are an entry the diff archives and the one-time migrate commit, known by its subject alone, `ledger:
migrate v<release> (<n> entries)` (written by v2.x's `migrate`; `subject_kind()` still names it `migrate`). The tripwire is
forgeable, and says so: a well-formed hand edit passes it, and review is the backstop.

From v3.6 (TD-152) two flags name their items: `tripwire-no-board-item`'s text ends ` (<ids>)`, and
`tripwire-no-decided`'s ` (asked by <ids>)`, `<ids>` the ids of the items covering the gate (states `open`,
`decided`) on this repo's board at the base or the head, each once, in id order (bytewise), joined by `, `;
`tripwire-no-decided`'s ends instead ` (no item on this repo's board covers it: log the lift with the suffix
"; no board item", or "; board <repo>" for an answer on another repo's board)` when none covers it at either. An item with no id is left
out, and when every covering item lacks one the text is as before v3.6.

From v4.0 (TD-391) `tripwire-no-board-item`'s words after `<id> lifts <gate> with no board item, but ` follow the
state of the covering items, so the flag asks for an answer only where an item is there to take one. Where it does,
the lift already logged is taken back first (TD-392): answering with the gate gone writes no new lift line, so the
last one would still end `; no board item`. The kind, when
it is flagged and the ids are unchanged. Where several items cover the gate, the first case that fits any of them is
used. An answer here is one the tripwire counts, and *gained* is as under **no suffix** above, a changed answer
among them:

| The covering item | The words | The cure |
|---|---|---|
| covers at the head unanswered, and covered at the base unanswered | `an open item on this repo's board asks it — …` | take back the lift, then decide that item, which logs the lift with no suffix |
| any other that covers at the head unanswered, such as one the diff adds, or one the base holds that covers the gate only with the diff | `an open item on this repo's board asks it, and no item the base holds unanswered still does — …` | take back the lift, and first merge what makes that item cover the gate (the item, or a change to it, to the entry, such as its `Part of`, or to `People:`); the pull request that then decides the item lifts the gate |
| covered at the base and gained its answer in this diff, closed or still open | `an item on this repo's board that asks it already holds an answer, and a later question on the same gate takes an item of its own — …` | take back the lift (remove its Log line and put the gate back in `Blocked by`), add an item for the new question, then decide it, which logs the lift with no suffix |
| covered at the base unanswered and was closed in this diff with no answer | `an item on this repo's board that asks it was closed in this diff with no answer — …` | undo the close, take back the lift, then decide that item |
| covered at the base with its answer | `an item on this repo's board that asks it already held its answer at the base — …` | take back the lift, and merge an item for the new question to the board first; the pull request that then decides that item lifts the gate, since an answer counts only on an item the base holds |
| any other that covered at the base, such as one the diff deleted or whose Context it changed | `an item on this repo's board asked it at the base` | none named |
| any other, such as an answered item the diff adds | `an item on this repo's board covers it` | none named |

`lift_pr_verdict(base_tree, head_tree, files, subject, commits, created_at, merged_at, repo)` returns `{carve_out,
flags, review}` for a PR whose one changed board item gains a `Decided:` and whose Context names a gate:
`carve_out` says the person's answer is its review; otherwise `review` names the first condition that sends it to
ordinary review; `flags` are `tripwire()`'s over the same trees. `files` are the PR's changed paths, `commits` its
commit count; `created_at` and `merged_at` (None while it is open) are the forge's dates, each a date or an aware
datetime, taken as its UTC date. The carve-out needs every one of:
- **(a0)** the base board declares `People:`;
- **(a)** the commit's subject is a board `decide` (`edit_action()`), and the PR is one commit (squash-merged);
- **(b)** the PR's changes to the board, repointed files aside (v4.0), are one item's: its open file changed in place, or removed with
  `archive/<YYYY-MM>/<id>.md` added, the same `<id>` and any month (the item closed), and no other board path
  changed. The base item is an open `decide` naming one entry and one
  gate, never answered, that gains `Decided: D by <p> — <label>` (else review: `lift-board-diff` when the changes
  are not one item's, the base file is no open item or the head file is no item file, open or closed, of that
  id; `lift-no-gate`, `lift-reanswer` or `lift-not-answered` for the base item's kind and gate, its earlier
  answer, or a missing `Decided:`). From v4.0 (TD-341) an item whose base `Decided:` label the base board's
  `Not answers:` declares was never answered, unless its head label is one of them too: a second such mark over
  the first is `lift-reanswer`, its text saying so, and the first on an unanswered item is judged as any work
  order is. Only the base `Decided:` is read, never an earlier one: an item answered, then marked with such a
  text (a re-answer, which took review), then answered again gains the carve-out, the mark having set the
  question back to unanswered. The head file is `edit_item(base file, "decide", label, by, D, close=closes(item, label,
  entries after))` byte for byte at `item_path(id, closed)`, its links rewritten by `relink_item()` from the base
  file's path to that one (v4.0; a no-op while the item stays open) (else `lift-board-line`), so a work
  order is never closed and a finished lift never left open; `<label>` is the answer as given (v4.0): the close
  rewrites the links in the `Decided:` line with the rest, each path normalised (`./x.md` written from the archive
  as `../../x.md`), while `decide_lift()` logs the answer as written, so on a close `<label>` is the first of the
  answers the PR's new Log lines quote, then the base item's `Answers:` labels and `Lifts:`, each as written, whose
  full recompute gives the head file byte for byte (the decide edit of the base file with it, closing, by and for
  whom the head's `Decided:` names, then `relink_item()` over the whole file, since a code span runs across header
  lines and can keep a link in the answer as written), else the head's `Decided:` answer with its links written
  back for the base file's path; every check below still runs on it, byte for byte; D lies from `created_at − 1` to the merge date (else
  `created_at`) `+ 1`, the board's local day running up to a day from UTC. A lift on a v2 board, a v2 base or head (a
  split PR included), takes review (`lift-board-v2`, v3.0): no v3 writer writes one;
- **(c)** for this repo's entry, the ledger is v2 (a v1 ledger's lift takes review) and `decide_lift()` of the
  base item's file, the base texts of its Context and `Parts:` entries that the base ledger's directory holds, whatever
  their Status, and, in `archived`, the ids of those only its `archive/` holds (by which text holds the heading,
  not by Status; v2.6), with the base board's `People:` and `Answered by:`, accepts the answer, and `closes()`
  reads the open texts after it; the PR changes, repointed files aside, exactly the item's files and the open file of
  each entry it changes, each byte-equal to its result, or (v4.0) to its result repointed, as a close that
  rewrites a file the lift wrote leaves it; every new Log line (in a file that is not repointed; in a lifted
  entry's, one that neither the base file nor the base file repointed holds) carries one date T, which is `decide_lift()`'s today, within a day
  of `created_at` and not after the merge (else `created_at + 1`); more than one date, a date that is no day of the
  calendar (v4.0) or one outside that window is `lift-log-date`. An answer that changes no entry is windowed by D
  alone. A suffix, a host's lift, an override or a reassign cannot equal `decide_lift()`'s output, so takes
  review. **For another repo's entry** (`<repo>#TD-n`, never this repo's), the PR changes the item's files alone
  (repointed files aside), the
  gate's person and the answerer are on `People:`, and under `owner` the answerer is the gate's person.

In (b), a delegated `Decided` (v3.4) is `D by <delegate> for <person> (<scope>) — <label>`, and the head file is
`edit_item(…, by=<person>, delegate=<delegate>)`, the scope read from the item's `Scope`; in (c), for a delegated
head, `decide_lift()` is called with the head's `delegate` and the item's `scope`. A `Decided` written in the PR by
a delegate passes `lift_pr_verdict()` only when `delegate_problem()` finds no fault over the **base** board and item
(a grant covering the item's `Scope`, a person who may answer it as an undelegated answer is judged, a gate on this
repo's entry), tested right after the answerer and date checks; else `lift-delegate-uncovered`, its text
`delegate_problem()`'s message. For the recompute it resolves a delegated answer's delegate to the base grant's
spelling and its person to `People:`'s; an undelegated answer's person is passed as written, as before. An
undelegated `Decided` is judged exactly as before, on an item with a `Scope` as on any other: the test is not run
and the recompute takes no delegate and no scope. A gated Context that is not one entry and one gate never reaches
that test: it is `lift-no-gate`, as for any answer, so rule 5 is the writer's and `item_file_problem()`'s; a lone
`#` ref naming this repo is `lift-delegate-uncovered` (rule 4), the test running before `lift-own-ref`. A PR that
also rescopes the item and answers in the new scope is `lift-ledger` (the recompute takes the scope from the base
item, and the ledger is recomputed first), one whose `Decided` alone carries another scope, or that changes only
the item's `Scope`, is `lift-board-line`, and one that also changes `README.md` is `lift-board-diff`, as for any
lift PR. A delegated answer is written only with its ledger half, in the same PR (the decide lift).

**The order** (v3.0): `review` names the first condition that fails, the board's presence and form first, then
the files, then the diff, each before (a0): a base or head with no board (`load_board()`'s `form` None, read from
`BOARD_DIR` when the tree holds a file under it, else from `BOARD_V2_PATH`, so a stub with no directory is no
board) takes review (`lift-no-board`, naming `BOARD_DIR` and `BOARD_V2_PATH`); then a v2 base or
head (`lift-board-v2`); then a path in the file list, not a repointed file's, outside `BOARD_DIR/`, `LEDGER_DIR/`, `LEDGER_V1_PATH` and the v1 archive, or under `BOARD_DIR/`
but neither directly in it nor under `archive/<YYYY-MM>/` (`lift-files`); then board changes that are not one
item's, then one item's change whose base file is no open item or whose head file is no item file (open or
closed) of that id (both `lift-board-diff`); then the checks from `lift-not-answered` to the ledger and changed-set checks in today's order ((a0) and
(a) before the `Decided:` by and date), and last the head file's path and
bytes (`lift-board-line`).

(d), a PR only, is the consumer's: a direct commit that answers a gate's item is refused by its own audit.

`lift_form(tree, tid, gate, repo)` (v3.3) returns `(case, items)` for open entry `tid` (found by number, and
open as the tripwire reads the ledger: its file directly in `LEDGER_DIR`, its Status open) carrying `gate`, a
`decision (<p>)`, read against the tree's own board: the form a lift of it takes. An item *lists another gated
entry* when its Context entry or one of its `Parts:` ids is a bare `TD-n`, open in the tree's ledger (as the
tripwire reads its open entries), not `tid`'s number, and carrying the same gate. Of the items `covers()` names covering the gate (states `open` and
`decided`), the first case that holds is the form: `asked`, an undecided item that lists no other gated entry
(the lift is the item's answer, the decide lift; from v4.0, TD-345, an item whose `Decided:` label the tree's board
declares in its `Not answers:` is undecided here, its state being `open`); `decided`, a decided item that lists no other gated entry
(the lift has no suffix, and closes every such item `— lifted`); `shared`, an item that lists another gated
entry (`; shared board item left open`); `none`, no item (`; no board item`). `items` are the items that
decided the case, every one to close for `decided`, in the board's item order. It refuses an entry the ledger does not hold open or that
does not carry `gate`, a gate that is no decision, a v1 ledger, and a `repo`
`_check_repo()` refuses; a tree with no board, or a board whose `People:` does not list the gate's person, is
`none`.

`ledger_lift_verdict(base_tree, head_tree, files, subject, commits, created_at, merged_at, repo)` (v3.3)
returns `{carve_out, flags, review}` for a PR that lifts one entry's decision on the ledger, its arguments
and its `flags` as `lift_pr_verdict()`'s. `carve_out` says the diff is exactly the writers' lift of one gate by its
person, the shape the person's press writes; otherwise `review` names the first condition that fails, in this order:
- a v3 board at the base and the head (`ledger-lift-no-board`, `ledger-lift-board-v2`), whose base declares
  `People:` (`ledger-lift-no-people`);
- the subject is a lift (`lift_subject_parts()`), and the PR is one commit (`ledger-lift-subject`);
- the base ledger is v2 and holds the subject's entry open (by number; its file directly in `LEDGER_DIR` and
  its Status open) carrying the subject's gate (the person in any case), and the head holds it open
  (`ledger-lift-entry`);
- every path in `files` is that entry's open file, a repointed file's (v4.0, *A repointed file*) or a board path
  `lift-files` admits (a file directly in `BOARD_DIR`, or under its `archive/<YYYY-MM>/`), and every path the trees
  change is that file, a repointed file or under `BOARD_DIR/` (`ledger-lift-files`);
- the entry's Log gains exactly one line (as the tripwire reads new lines), a `gate lifted:` line for the gate with an `answer`
  (`ledger-lift-log`), whose `label`, `by` and date `T` the checks below read; a line that the base file
  repointed holds is not gained (v4.0);
- the subject's person, the gate's person and that line's `by` are one name in any case, which the base
  board lists on `People:`; `Answered by: any` admits no other (`ledger-lift-by`);
- `lift_form()` of the base is not `asked` (`ledger-lift-asked`);
- (v3.4) the Log line is not delegated (judged once the one new `gate lifted … answer` line is found, before its
  date is read and `ledger-lift-by` is judged), and no item `covers()` names over the base entry and board in the
  `decided` state carries a delegated `Decided` (so, from v4.0, not one the board declares no answer; judged right after `ledger-lift-asked`, whichever form
  `lift_form()` chose) (`ledger-lift-delegated`): a delegated ledger lift goes to review;
- the head entry is `lift_gate(base text, gate, by, answer=label, suffix=S, today=T)` byte for byte, or (v4.0) that
  repointed, `S` the
  form's suffix, any refusal from `lift_gate()` failing too (`ledger-lift-bytes`); the board is unchanged for
  `shared` and `none`, and for `decided` changes exactly each item the form names, its open file removed and
  `item_path(id, C)` added as `edit_item(base file, "done", why="lifted", today=C)` with its links rewritten by
  `relink_item()` (v4.0) and then, where the form names more than one item, by `relink()` with the other
  moves, since each close repoints the items closed before it; `C` the head file's
  readable `Closed:` date and one head file for each id, the board's changes being every changed tree path
  under `BOARD_DIR/` that is no repointed file, each such item's base `Decided:` naming the gate's person in any case
  (`ledger-lift-board`); the entry's bytes are judged before the board's;
- `T` lies within a day of `created_at` and not after the merge (else `created_at + 1`), and each `C` from
  `created_at − 1` to the merge date (else `created_at`) `+ 1`, the board's local day running up to a day
  from UTC (`ledger-lift-date`);
- `flags` is empty (`ledger-lift-flagged`).

The carve-out trusts what `lift_pr_verdict()`'s does: a diff that is one writer's output from the base, for
one answer by the gate's person on `People:`. Unlike a decide lift it needs no question on the board, in
`shared` it takes one entry out of an open shared question, and in `decided` it ends a work order the person
answered. Its suffix is read from this repo's board alone, so a `; board <repo>` lift takes review
(`ledger-lift-bytes`). As for `lift_pr_verdict()`, a `Refused` from `tripwire()`, which runs first, or
from the dates and `commits` escapes; past them a text the verdict cannot read is a reason: an item file the
board reader skips, or a `Refused` or `ValueError` from `edit_item()` or `item_path()`, is `ledger-lift-board`, and any refusal
from `lift_gate()` is `ledger-lift-bytes`. The Log line stays forgeable, and nothing in the format
re-reads the lift once it merges (the sweep's audit reads `; board <repo>` lifts alone): the consumer's own
audit is its backstop, and a direct commit of this shape is the consumer's to refuse, as for the decide lift.

`sweep_lifts_verdict(base_tree, head_tree, files, subject, commits, created_at, merged_at, repo)` (v4.0) returns
`{carve_out, flags, review, events}` for a PR that lifts finished `until` and `event` gates on any number of
entries, its arguments and `flags` as `ledger_lift_verdict()`'s. `carve_out` says the diff is exactly the writers'
lifts that a sweep's own checks decide; otherwise `review` names the first condition that fails, in this order
(entries in id order, each one's new Log lines in the head's order):
- the subject is a gate sweep's (`sweep_subject_parts()`), and the PR is one commit (`sweep-subject`,
  `sweep-commits`);
- the base ledger is v2 (`sweep-v1`);
- every path in `files`, and every path the trees change, is the file, directly in `LEDGER_DIR`, of an entry open
  at the base and the head, and `files` names just what the trees change, at least one (`sweep-files`): a board,
  rank or archive file, an entry archived or added, and any file outside the ledger take review. Nothing is
  exempt as repointed, a sweep closing no item;
- each changed entry's Log gains at least one line, and only `gate lifted` lines (`sweep-log`); none lifts a
  decision (`sweep-decision`) and none is an answer's, so an `event` a person lifted, which has no evidence, takes
  review (`sweep-answer`);
- each new line's date `T` is a day, within a day of `created_at` and not after the merge (else
  `created_at + 1`), the ledger lift's bound (`sweep-log-date`);
- an `until`'s own day is not after `created_at`'s day, whatever its line is dated (`sweep-until`);
- the head file is, byte for byte, `lift_gate()` of the base file applied once for each new line in turn, with
  that line's gate, `by`, evidence and date, any refusal from `lift_gate()` failing too (`sweep-bytes`);
- the subject's `<n>` is the number of new lines over all the entries (`sweep-count`). The subject's date is not
  compared with the Log's.
`events` is, on a pass, each `event` gate lifted as `{id, gate, evidence}`, the evidence as the Log line writes
it, and `[]` otherwise. The verdict runs no check, so a line's evidence is only well formed (`lift_gate()`):
that the gate passes on it is the caller's to run again while the PR is open. It reads no board but through
`tripwire()`, and the diff, being forgeable, is one the caller's own checks must stand behind. A `Refused` from
`tripwire()`, which runs first, or from the dates and `commits` escapes.

`ask_pr_verdict(base_tree, head_tree, files, subject, commits, created_at, merged_at, repo)` (v3.6) returns
`{carve_out, flags, review}` for a PR that asks a person about one entry, its arguments and `flags` as
`ledger_lift_verdict()`'s. `carve_out` says the diff is exactly one `ask_gate()` write and the one `decide` the sweep
files for it; no person's press stands behind it, so the trees are the whole proof. Otherwise `review` names the
first condition that fails, in this order:
- a v3 board at the base and the head (`ask-no-board`, `ask-board-v2`), whose base declares `People:`
  (`ask-no-people`);
- the subject is an ask (`ask_subject_parts()`), and the PR is one commit (`ask-subject`);
- the base ledger is v2 and holds the subject's entry open, its file directly in `LEDGER_DIR`, and the head holds
  that file open (`ask-entry`);
- the paths the trees change are exactly `files`, that file and one added item file directly in `BOARD_DIR`
  (`ask-files`);
- the head file's text, less its one final newline, ends in the line `- T: asked by the stage record: <nonce>`, `T` a
  real day and `<nonce>` one or more characters none of them Unicode whitespace (`str.isspace()`), that line holding no `\r`, and the head holds one each of Ask, Context, Answers and Lifts, whose words are read exactly, less the
  one space after the lead and one final newline (`ask-sections`);
- the head entry is `ask_gate()` of the base file with those words, `nonce`, `T` and the base ledger's declared
  fields, byte for byte, any refusal failing too (`ask-bytes`);
- `check()` of the head ledger at `T`, with each tree's rank file, against the base adds no error, `cross-repo` and standing flags aside (`ask-check`);
- the base board's `People:` lists the person, in any case (`ask-people`);
- the item's id carries its `Added` day `D`, and the item is `item_file()` of the one `decide` that
  `sweep([head entry], [base board], {}, T, D, reask_days=0, repo=repo)` files, `D` its Due and Added, with no session
  or host, a sweep filing no `decide` or several or a refusal being this too (`ask-item`);
- `T` lies within a day of `created_at` and not after the merge (else `created_at + 1`), and `D` from `created_at − 1`
  to the merge date (else `created_at`) `+ 1` (`ask-date`);
- `flags` is empty (`ask-flagged`).

The sweep is given the one entry, as the write gives it, so a blocker open elsewhere in the ledger does not defer the
question. The verdict recomputes with its own release: a writer on an earlier release whose item differs, as a v3.5
writer's does when the board holds a near item (*The gate sweep*), takes review. As for the lift verdicts, a `Refused` from
`tripwire()`, the dates or `commits` escapes, and a direct commit of this shape is the consumer's to refuse.

`uncovered_decisions(base_tree, head_tree, boards, repo)` returns `(refusals, flags)`. `boards` are other repos'
boards read, as the sweep takes them; this repo's own is read from `head_tree`, in place of any in `boards` that
names it. A `decision (<p>)` an open entry gains in the diff is refused (`decision-uncovered`) when this repo's
board lists `<p>` on `People:` and no item on it covers the gate, and flagged (`decision-elsewhere`) when the board
does not list `<p>`, since its coverage then rests on another repo's board, which not every machine reads.
An uncovered decision that is deferred (*The gate sweep*; v3.5) is neither: it is flagged `decision-deferred`
alone, exactly `<TD-n> gains <gate>, deferred behind <ids> — the sweep asks it once none is in flight`, `<ids>`
joined with `, `, the entry's own as written, in the order its `Blocked by` writes them, each once at its first
place, then its parent's likewise, each `<id> (blocks <parent>)` with `<parent>` as its heading writes it; an id
in both lists is written in each, and two ids are the same when their verbatim text is. The verdict reads it on the head tree's ledger, where an entry of the archive is
closed whatever its Status, with no resolver, and counts as in flight, besides an id ending at an open entry,
any id whose chain ends at a `<repo>#TD-n`, which it cannot resolve; the sweep asks the decision once nothing it
waits on is in flight. A new `decide` item on this repo's board (its id on no base item: open, or closed in an archive file the tree holds) whose Context names a
decision and none of whose answers lifts (*Closing on the answer*) is refused (`decision-no-lift`), and so is one
whose Context names a decision among two or more gates, whatever its answers, since an answer lifts only a Context
naming one entry and one gate (*The decide lift*): exactly `the new decide item <id> asks <gates>, and an answer
lifts only a Context naming one gate — file one item per gate`, `<gates>` each gate once as written, its spaces collapsed, in the Context's
order, joined with `, ` (TD-182). Refusals rest on
this repo's own board alone, so they are the same on every machine.

