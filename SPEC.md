# The ledger and board formats — versions 1 to 4

This is the formats' one definition in prose; the module, `ledgerboard/__init__.py`, is the one implementation and
`fixtures/` the cases any implementation must reproduce. Where this text and the module disagree,
the fixtures decide, and the disagreement is a bug here. From v2.5 the set names the release it belongs
to (*Versions*). *What to do* with a field — lanes,
routing, who may write what, when a sweep runs — is a consumer's, never the format's.

## Index

The text is one document cut into the files below, read in this order: *above*, *below* and a name in italics point
within the whole, not within one file. To find a name, search `SPEC.md docs/spec/`. A new file is listed here, and
each stays under 60,000 bytes, so that a session can read it whole.

- [`docs/spec/ledger.md`](docs/spec/ledger.md): **The ledger** (v1): a ledger and its archive, an entry's id and header fields, `Blocked by`, pickable, events and host-log checks, `Part of`, pick order, the archive, superseded and dropped, retired words.
- [`docs/spec/moved-ledger.md`](docs/spec/moved-ledger.md): **A moved ledger** (v4.0), one declaring `Ledgerboard: 4`: its gates, what a person's step and question say, the preamble and Log lines it adds, its flags, entries with no number.
- [`docs/spec/ledger-directory.md`](docs/spec/ledger-directory.md): **The ledger as a directory** (v2): one file per entry, the ledger's `README.md`, and how `load()` reads them.
- [`docs/spec/next-id.md`](docs/spec/next-id.md): **The next id** (v2.4): the counter on `cadence/ledger-ids`, a take, and what it judges.
- [`docs/spec/entries-and-edits.md`](docs/spec/entries-and-edits.md): **Ledger entries and their edits** (v2.2): canonical form, a new entry, the Log, the body's shape, the closed Status set, the edits, lifting a gate, header comments, the reassign.
- [`docs/spec/waits-on-a-person.md`](docs/spec/waits-on-a-person.md): **What waits on a person** (v4.0): `person_needs()`, the one reading of it from the entries.
- [`docs/spec/rank.md`](docs/spec/rank.md): **The rank**: cards, keys, the rank file, rank writes, a respace.
- [`docs/spec/board.md`](docs/spec/board.md): **The board**: an item, its fields, replies, the item key, the preamble lines (`People:`, `Delegates:`, `Not answers:`), a closed item, the decide lift, closing on the answer.
- [`docs/spec/gate-sweep.md`](docs/spec/gate-sweep.md): *The board*, continued: **the gate sweep**, a moved ledger's sweep, and **the merge gate's verdicts**.
- [`docs/spec/board-directory.md`](docs/spec/board-directory.md): **The board as a directory** (v3.0): the item id and file, reading a board (two reads compared), damage, migration.
- [`docs/spec/edits.md`](docs/spec/edits.md): **Edits** of a board item: each action, a new item, the gate, the commit subjects.
- [`docs/spec/board-writer.md`](docs/spec/board-writer.md): **The board writer** (v2.3): `board.py`, its plans, command line and refusals.
- [`docs/spec/ledger-writer.md`](docs/spec/ledger-writer.md): **The ledger writer** (v2.4): `ledger.py`, gated writes; asking, stepping and answering (v4.0), a covered part's gate, closing by hand and sending back to design.
- [`docs/spec/moving.md`](docs/spec/moving.md): *The ledger writer*, continued: **moving a repo** (v4.0), **a person's write, judged**, and **the merge check of a moved ledger**.
- [`docs/spec/person-text.md`](docs/spec/person-text.md): **Text a person reads** (v3.2): the four rules, the check, which writes a writer checks.
- [`docs/spec/versions.md`](docs/spec/versions.md): **Versions**, v1 to v3.6: what each release adds and what a consumer does when it takes it.
- [`docs/spec/versions-v4.md`](docs/spec/versions-v4.md): *Versions*, continued: v4.0 and later.
- [`docs/spec/grammar.md`](docs/spec/grammar.md): **Appendix: grammar**, informative (the fixtures are the authority).
- [`docs/spec/history.md`](docs/spec/history.md): **How rules came to be**: what earlier releases did and why a rule was chosen; no rule is stated there.
