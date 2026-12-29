# ledgerboard

The ledger and board formats, defined once.

A **ledger** (`docs/ledger/`, one file per entry) holds a repo's deferred work as `TD-NNN` entries (or under a short name
of the repo's own, `SL-NNN`); a **board** (`docs/user_attention/`, one file per item) holds notes. What is waiting on a
person is on the ledger's entries where the ledger declares `Ledgerboard: 4`, and on the board where it declares less.
This repo is their single definition:

- `SPEC.md` — the index of the formats in prose, one file for each section under `docs/spec/`.
- `ledgerboard/` — one stdlib-only Python package, vendored whole. `__init__.py` is the module that parses,
  checks and edits them: pure functions over text, no git, no network.
  Beside it, the file-level writers: `board.py` (v2.3, the board and rank writer) and `ledger.py` (v2.4, the ledger writer); they read and write the
  files they are given and nothing else — never git, the network, the roster, forges, trackers, delivery,
  sweeps or sessions. No logic in the package knows either consumer, but for the named exceptions that
  [AGENTS.md](AGENTS.md) (*Boundaries*) lists.
- `fixtures/` — language-neutral conformance cases, so a reader in any language can prove it reads the formats
  the same way. Each group is a directory, its input Markdown files, a JSON file of cases (`cases.json`), or
  both, beside the expected JSON; a writer's case holds a command, the files before and after it, and the
  expected result. The list at the top of `fixtures/run.py` describes every group: work from it, since a walk
  of the Markdown files alone misses the groups that have none. Each release stamps the set with its release in
  `fixtures/MANIFEST` (v2.5), so a copy of the set, like a copy of the package, proves which release it is.

It is consumed by [agent-cadence](https://github.com/ShiftLead/agent-cadence) (how a repo works, for any agent
or a person) and [ShiftLead](https://github.com/ShiftLead/shiftlead) (how many sessions are run). Neither
depends on the other; both depend on this. The rule that keeps them in step: **no second parser** — every
reader and writer of a ledger or board calls the `ledgerboard` package.

Releases are tagged; each consumer vendors the package, each file's first line naming its release and hash. Why it
is shaped this way: [ShiftLead ADR 2026-10-12](https://github.com/ShiftLead/shiftlead/blob/main/docs/decisions/2026-10-12-ledgerboard-dev-cadence-shiftlead.md).

**Status:** released. This page keeps no release list of its own, so it cannot fall behind: the repo's `v<x.y>` tags are the releases (`git tag --sort=-v:refname` puts the newest first), at a release's tag the first line of each file in `ledgerboard/` names that release (between releases, main may hold unreleased changes under the last release's header), and SPEC.md's *Versions* says how a ledger or board declares the major it is written in.
