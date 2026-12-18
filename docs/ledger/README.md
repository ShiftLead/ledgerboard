# Technical Debt

Ledgerboard: 2

Known issues, compromises, and deferred work. Add an entry any time a problem is identified but not immediately fixed — no exceptions, however small (see `cadence.md` §2, `agent-cadence path cadence.md`).

**One file per entry (ledgerboard v2):** an open entry is `TD-NNN.md` here; a closed one is in [`archive/`](archive/). Archive an entry with `agent-cadence run ledger.py archive TD-NNN --why "…"`, never by hand: it writes the archived form, moves the file, and rewrites the entry's relative links and the links to it from the ledger's other files. It names any link to the entry from outside the ledger, which you then fix yourself. SPEC.md has the archived forms (*The archived entry*, and the *archive* edit under *Ledger entries and their edits*): done, done with its Fix kept, superseded or dropped. An entry that is only *partly* resolved stays here, its **Status** still `Open`, and records what shipped and what remains as a dated line in its **Log** with `agent-cadence run ledger.py note TD-NNN "…"` (SPEC.md *The Log*, cadence.md §2.7). There is no stored summary table: `agent-cadence run ledger.py --summary` prints it.

This directory was split from `docs/technical_debt.md` and `docs/technical_debt_archive.md` on 2026-10-28 (`ledger.py --split`, dev-cadence TD-160); each entry's history before then is in those two files' logs.

IDs are `TD-` plus a zero-padded three-digit number, assigned in order and never reused. Priority is a field, never part of the ID.

An entry's fields are the `**Name:** value` lines right under its heading, up to the first blank line (cadence.md §2). To add this repo's own fields, declare their values on one line here, e.g. `Fields: Owner = grinder | designer; Kind = build | design-first` — `agent-cadence run ledger.py --list --owner grinder` and `--fields` then read them.

---
<!-- Entry template. File an entry with the writer, never by hand, in three steps (the commands at this repo's
agent-cadence pin):

1. `agent-cadence run ledger.py new --title "…" --priority Medium --why FILE` (and any of `--type`, `--blocked-by`,
   `--part-of`, `--location`, `--fix FILE`, `--done-when FILE`). It takes the id from the counter itself and writes
   `Added`, `Status` and `Id take`; `--id TD-NNN` is only for an id already taken from the counter. `new` writes no
   Ask or Event section, so it refuses a `decision (…)` or `event (…)` gate: leave those gates out here.
2. `agent-cadence run ledger.py edit TD-NNN --section Ask --from FILE`, and likewise `--section Context` and
   `--section "Event (<name>)"`, for each section the gates need.
3. `agent-cadence run ledger.py set TD-NNN --blocked-by "…"` with every gate, the decision and event ones now
   among them; `set` writes a Log line `gate added:` for each decision or event gate it adds.

Later edits use `set`, `edit` and `note`. Never type `Added`, `Status`, `Id take` or the Log's lines. An
illustration of an entry's shape, with every optional part shown (an entry filed by the steps above, its Log
written by step 3):

## TD-001: Short title of the problem

**Priority:** Medium
**Type:** feature
**Added:** 2026-01-02
**Status:** Open
**Id take:** 0123456789abcdef0123456789abcdef
**Blocked by:** TD-002, decision (pat), until 2026-02-01, event (vendor-ships)
**Part of:** TD-003

**Why:** what's wrong, how it was found, and the reasoning — future sessions need the why, not just the symptom.

**Location:** `path/to/file.py` (function/section)

**Ask:** the one question the person in `decision (…)` owes an answer to, on one line.

**Context:** what that person needs to answer it.

**Event (vendor-ships):** the vendor's repo carries the new release.
check: file-contains acme/vendor files/lib.py "v2.4"

**Fix:** concrete direction(s).

**Done when:** what would count as done.

**Log:**
- 2026-01-02: gate added: decision (pat)
- 2026-01-02: gate added: event (vendor-ships)

Notes:
- Header fields are one line each, with no blank line among them.
- Retired words are never written; SPEC.md *Retired words* has the rules and what replaces each:
  - Four header fields, each an error: `Waits` is replaced by an `until YYYY-MM-DD` or `event (<name>)` gate in
    `Blocked by` (a body `Waits` gates nothing, and the entry stays pickable); `Taken by` by the `Id take` field;
    `Location` and `Resolved` are body sections, never header fields.
  - In `Blocked by`, the gate `hold` and a role in `decision (…)`, today `designer`: each is a note, not an error,
    and still holds the entry. Write `decision (<person>)` with an Ask. The old form, `decision (<who>)` with text
    after it on the line, is an error: the text goes in the Ask.
  - In `Status`, `Designed`, `Built`, `Partly`, `Live`, `In`, `Done`, `Moved` and `OBE`, each an error: an open
    entry's Status is `Open`, and `archive` writes a closed one's.
- `Type` is debt (the default; omit it) or feature; within a Priority, debt is picked first (cadence.md §2).
- `Blocked by` holds only its items, comma-separated: ids (`TD-NNN` or `<repo>#TD-NNN`), then the gates
  `decision (<person>)`, `until YYYY-MM-DD` and `event (<name>)`; omit it when nothing blocks the entry, and pickable
  is derived. Nothing else goes on its line: a pointer or a reason is an unreadable item.
- A `decision (<person>)` needs the `**Ask:**` (and an Ask needs the decision); `**Context:**` is optional and
  follows it. An `event (<name>)` needs its `**Event (<name>):**` section with one typed `check:` line.
- Leave out every section and field the entry does not use.
-->
