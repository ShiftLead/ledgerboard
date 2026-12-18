---
name: waits-free-text-needs-a-revisit-date
description: "When migrating an old ledger, an open entry's free-text Waits (world-triggered, e.g. 'a user asks') gets a revisit date, Paul's rule of 2026-11-15"
metadata:
  type: feedback
---

When a ledger migration meets an open entry whose free-text `Waits:` is world-triggered (a user asks, a vendor replies), give it a revisit date: `until <date>` about a month out, with the condition kept in its Log. A checkable wait gets the exact hold instead (`<repo>#TD-n`, a known date).

**Why:** Paul, 2026-11-15, during the move of the four pre-ledgerboard-pin repos to v3 (all done 2026-11-16; the lessons are in `docs/lessons/v3-migration.md`).

**How to apply:** use it for any later migration of a consumer repo's ledger. Related: [[design-for-the-long-term-not-current-usage]].
