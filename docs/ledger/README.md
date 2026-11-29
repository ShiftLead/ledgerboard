# Technical Debt

Ledgerboard: 2

Known issues, compromises, and deferred work. Add an entry any time a problem is identified but not immediately fixed — no exceptions, however small (see `cadence.md` §2, `agent-cadence path cadence.md`).

**One file per entry (ledgerboard v2):** an open entry is `TD-NNN.md` here; a fully resolved one moves, by `git mv`, to [`archive/`](archive/), with **Fix** replaced by the resolution date plus a pointer to whichever doc/code now carries the lasting content (its relative links get one more `../`). An entry that is only *partly* resolved stays here, with what shipped and what remains spelled out in its **Status**. There is no stored summary table: `agent-cadence run ledger.py --summary` prints it.

This directory was split from `docs/technical_debt.md` and `docs/technical_debt_archive.md` on 2026-10-28 (`ledger.py --split`, dev-cadence TD-160); each entry's history before then is in those two files' logs.

IDs are `TD-` plus a zero-padded three-digit number, assigned in order and never reused. Priority is a field, never part of the ID.

An entry's fields are the `**Name:** value` lines right under its heading, up to the first blank line (cadence.md §2). To add this repo's own fields, declare their values on one line here, e.g. `Fields: Owner = grinder | designer; Kind = build | design-first` — `scripts/ledger.py --list --owner grinder` and `--fields` then read them.

---
<!-- Entry template. File an entry with the writer, never by hand: `agent-cadence run ledger.py new --id TD-NNN
--title "…" --priority Medium --why FILE …` (`--take` from the counter, `--blocked-by`, `--part-of`, `--location`,
`--ask`, `--context`, `--fix`, `--done-when`), and edit it with `set`, `edit` and `note`. The writer writes `Added`,
`Status` and `Id take`, and the Log's lines; never type them. What it writes, with every optional part shown:

## TD-001: Short title of the problem

**Priority:** Medium
**Type:** debt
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

Notes:
- Header fields are one line each, with no blank line among them; `Location` is a body section, never a header
  field (SPEC.md *Retired words*), as are `Waits`, `Taken by` and a header `Resolved`.
- `Type` is debt (the default; omit it) or feature; within a Priority, debt is picked first (cadence.md §2).
- `Blocked by` holds only its items, comma-separated: ids (`TD-NNN` or `<repo>#TD-NNN`), then the gates
  `decision (<person>)`, `until YYYY-MM-DD` and `event (<name>)`; omit it when nothing blocks the entry, and pickable
  is derived. Nothing else goes on its line: a pointer or a reason is an unreadable item.
- A `decision (<person>)` needs the `**Ask:**` (and an Ask needs the decision); `**Context:**` is optional and
  follows it. An `event (<name>)` needs its `**Event (<name>):**` section with one typed `check:` line.
- Leave out every section and field the entry does not use.
-->
