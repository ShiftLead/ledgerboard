---
name: old-one-file-formats-have-no-users
description: No repo still uses the one-file ledger (v1) or one-file board (v2); work that only reads or converts them is not worth building
metadata:
  type: project
---

Since 2026-12-17 none of Paul's repos (all eight he works in) holds a one-file ledger (`docs/technical_debt.md`, v1) or a one-file board with items in it (`docs/user_attention.md`, v2). Each has `docs/ledger/` and `docs/user_attention/`, the old board path a stub. Paul is the only user, so no one will need to convert from the old forms later.

**Why:** Paul, 2026-12-17: "I am still the only user so future users will not need to convert", after the last repo was converted; the eight conversion-only entries (TD-245, 249, 251, 254, 278, 280, 297, 320) were dropped on that word.

**How to apply:** when judging an entry, a fault reached only by reading or converting a v1 ledger or a v2 board file is not worth building: propose dropping it, citing this. The readers and the split stay in the code, and their fixtures still test them, so do not remove them without asking. If a new user or repo ever starts from the old forms, this no longer holds. Related: [[design-for-the-long-term-not-current-usage]].
