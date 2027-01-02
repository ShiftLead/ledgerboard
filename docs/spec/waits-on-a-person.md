## What waits on a person (v4.0)

`person_needs(entries, today, resolve)` is the one reading of what the ledger waits on a person for, from the entries
alone: no board is read. `entries` are the ledger's and the archive's texts, as `sweep()` takes them (*The gate
sweep*), and an entry is open as it is there. `today` is the UTC date. `resolve` is `pickable()`'s resolver for
`<repo>#TD-n` items, and may be left out; one that raises propagates. The ledger is **moved** (*A moved ledger*) when
one of the texts declares `Ledgerboard: 4`, so the ledger is passed with its preamble, as `load()` gives it; its
`Not answers:` line is read from the same text.

It returns one record for each gate of an open entry that names a person, in entry-number order, then the gate order
(an entry with no number yet, *A moved ledger*, after the numbered ones, in file-name order):
`decision (<person>)`, and in a moved ledger `step (<person>)` too. A gate written twice for one person is one, and a
retired item (`hold`, a role in `decision (…)`) or the old decision form names none. An entry with two persons' gates,
which `check()` flags, gives a record for each. **A covered part gives none** (*A moved ledger*): its question's
record is the entry's that covers it.

A record holds what a surface draws or a rule reads. Every key is there in every record; below 4, each after
`sentence` holds null, false or an empty list.

| Key | What it holds |
|---|---|
| `id` | the entry's id as its heading spells it, or for one with no number yet its file, `unnumbered/<name>.md` |
| `person` | the name as the gate writes it |
| `kind` | `decision` or `step` |
| `state` | whose move it is (below) |
| `sentence` | a decision's Ask, or the line of a step's `**Step:**` or `**Last step:**`, else the entry's title, so a gate with no sentence still gives a record; where the title is empty too, `<id> waits on <gate>` |
| `last` | whether it is a last step |
| `answers` | each `{label, consequence, lifts, recommended}`, in the order written, `recommended` on the one marked `(default)`; `lifts` as a board `decide`'s answers lift (`Go` with no `**Lifts:**`; a waiting-only answer never). `[]` with no `**Answers:**`, with answers `entry_answers()` refuses, and on a step that is no look |
| `recommended`, `caveats`, `context` | those sections' words, or null |
| `asks_again` | the day a `waiting` gate comes back; null in every other state, and in a `waiting` one below 4 |
| `answered` | `{date, words, by, delegate, scope}` where an answer stands on the gate (`answer_standing()`), in every state; `by` is the person and `delegate` who gave it for them, or null; `note` (v4.4), the person's words beside it, only where they wrote one |
| `due`, `overdue` | the `Due:` day or null, and whether it is before `today` |
| `doer` | a step's `[kind, name]`, as `doer_value()` reads it, or null |
| `scope` | a decision's `Scope:`, or null |
| `covers` | the parts the gate answers for: the open covered parts, as their headings spell them, in entry-number order |

`state` is the first that holds:

| `state` | When | Whose move |
|---|---|---|
| `answered` | an answer stands on the gate (*What stands on a gate*), its date under `ANSWERED_DAYS` (3) days old | a session's |
| `waiting` | `Asks again:` is after `today`; below 4, a *Not yet* already given stands on the gate (below) | nobody's until then, though the person may answer |
| `returned` | an answer stands on the gate, 3 days old or more, or dated on no day of the calendar | the person's again, a session's still |
| `early` | the gate is **deferred** (*The gate sweep*): the entry names a blocker in flight, or the entry it is `Part of` does and carries the same gate | the person's, not yet pressing |
| `now` | none of these | the person's |

`answered` and `returned` are read in a moved ledger alone, and there `waiting` is read from `Asks again:` alone,
never from a `kept waiting` line. `returned` stands above `early`: what the person said is never drawn as a question
still to come.

**A *Not yet* already given** (below 4) stands on a gate where, of the entry's Log's `gate added`, `gate reassigned`
(to the gate) and `kept waiting` lines for that gate, the last in file order is a `kept waiting` under 30 days old
whose answer is waiting-only, `Not yet` or `Keep waiting` (`waiting_only()`). A `kept waiting` line alone does not show
one: a work order's answer, `Hold: <words>`, logs it too, and so does `Later`, and after either the gate reads `early`
or `now`. A gate added again is asked afresh. A Log that cannot be read, or a last line dated on no day of the
calendar, holds nothing waiting. A board is not read, so below 4 an answer that is on a board item and waits for a
session is not told apart here.

