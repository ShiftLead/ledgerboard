# User Attention Board

Ledgerboard: 3
People: paul

**This board keeps notes alone** (`Kind: fyi`, no `Due:`): something a person may want to know, with nothing to do.
What a person has to do or decide is on a ledger entry, [the ledger](../ledger/), written with `ledger.py ask` or
`step` (cadence.md §3.3), and so is work a session parked, on the entry's Log or as an entry of its own.

This directory is the board (ledgerboard v3, split in TD-120): one file per item, `<id>.md`, and closed items under
`archive/<YYYY-MM>/`. The item file's form is `SPEC.md`'s *The item file*. Write and edit a note only through
`agent-cadence run board_edit.py` (`add --kind fyi`, then `done` by `--id`), never by hand. The conventions are
cadence.md §3, the pinned agent-cadence's (`agent-cadence path cadence.md`). The `People:` and `Not answers:` lines are in
[the ledger's `README.md`](../ledger/README.md), and the sweep stamps go there too.
