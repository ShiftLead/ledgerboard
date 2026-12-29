## How rules came to be

What earlier releases did, and why a rule was chosen, under the file and heading each was taken from (TD-571). Nothing
here is a rule: no reader or writer behaves on this file. What each release adds, and what a consumer does when it takes
it, is *Versions*.

### `ledger.md`

- *The ledger, **The header block***: Before v4.0, a repeated field's first line won, blank or not.
- *The ledger, **The header block***: Before v4.0, a `Priority`, `Type`, `Blocked by` or `Part of` below the header block was read only where its name was spelled exactly.
- *The ledger, **The header block***: Before v4.0, a blank `Type`, `Blocked by` or `Part of` below the header block was the field, empty, flagged `below-header`, and every edit refused the entry; a `Priority` there was only a leading run of word characters, which a blank line took from the next paragraph.
- *The ledger, **The header block***: Before v4.0, a blank header line won over a line below that said something, and hid it.
- *The ledger, **`Blocked by`***: Before v4.0, `ask-missing` took any line beginning exactly `**Ask:**` as an Ask.
- *The ledger, **The old form***: v2 read `decision (<who>) <text>` as a decision by `<who>`.
- *The ledger, **Retired words***: v2.x's `migrate` mapped each retired Status word.
- *The ledger, **`<repo>`***: Before v2.4 a repo was one or two components of `[\w.-]+`, non-ASCII and `..` among them.
- *The ledger, **Superseded and dropped***: v2.7's `migrate` mapped or stopped on the retired Status words on an archived entry.

### `ledger-directory.md`

- *The ledger as a directory (v2)*: A v1 ledger is one file that every filing edits in the same places (a summary row and a body, on neighbouring lines for neighbouring ids), so concurrent filings conflicted; v2 made the ledger a directory.

### `entries-and-edits.md`

- *Ledger entries and their edits / The body's shape*: Before v3.6, `field-lines` flagged an `Ask` in a commented-out template.
- *Ledger entries and their edits / The archived entry*: Before v2.4, an entry archived as done had the Status `Resolved YYYY-MM-DD: why`.
- *Ledger entries and their edits / The archived entry*: Before v2.4, an entry overtaken by another had the Status `Superseded YYYY-MM-DD by TD-n: why`.
- *Ledger entries and their edits / The closed Status set*: v2.7's `status` error replaced v2.4's ℹ `retired` on an open entry's Status word.
- *Ledger entries and their edits / Edits (note)*: Before v2.4, `note` appended ` YYYY-MM-DD: words` to the Status.
- *Ledger entries and their edits / Edits (reopen)*: Before v2.4, `reopen` made the Status `Open YYYY-MM-DD: why — was: <old Status>`.

### `board.md`

- *The board*: Until v3.0 the functions `item_line()`, `decided_line()`, `edit_line()`, `item_problem()` and `canonical_item()` wrote or judged a v2 board line; v3.0 removed them (*Versions*) and kept only the readers, `parse_closed_items()` among them.
- *The board*: In v2.x a v2 line whose Context ran into its replies (no ` Due:` before them, as on an `fyi`) gave more refs in `item_record()`'s `refs` than v3.0 reads.
- *The board*: Before v3.0 the writer of a `Parts:` snapshot was `item_line(parts=)`, and of a `Doer:` it was `item_line(doer=)`.
- *The board*: In v2.x `item_problem()` faulted a `Doer:` on a line of any kind but `act`, and faulted the spacings and absent period that the reader reads.
- *The board*: Before v3.0 `item_line()` refused, and `item_problem()` faulted, a waiting-only answer in `Lifts:`, and `item_problem()` faulted two forms with one head or a form marked ` (default)`.
- *The board*: A v2.2 reader reads no preamble line, so it ignores `People:` (v2.3).
- *The board*: Before v3.0 `decide_lift()` also took a v2 line as its `item`.

### `gate-sweep.md`

- *The gate sweep*: In v2.x `sweep()` took a board as the board's and its archive's texts, where v3.0 takes a `Board`.
- *The gate sweep*: v3.6 is the release that first stated that only an item `covers()` finds counts toward a lift by answer on this repo's board; no release did otherwise.
- *The gate sweep*: Releases before v3.3 always wrote the filed `decide`'s detail context as `TD-n (<title>) waits on decision (<p>), and no board item asked for it`, which is now written only where the entry has no `**Context:**` section.
- *One filing rule*: Until v4.0 an answer that does not lift opened a `reask_days` window even on an item closed with the why `lifted`.
- *The merge gate's verdicts*: Until v3.0 `BOARD_V2_PATH` and `BOARD_V2_ARCHIVE_PATH` were named `BOARD_PATH` and `BOARD_ARCHIVE_PATH`.

### `board-directory.md`

- *The board as a directory*: v3.0 split the board into one file per item because a v2 board wrote every new item into one file at one place, so two changes that each added an item conflicted.
- *The board as a directory*: before v3.0, v2.x matched an open line with its closed twin within one file only, by `item_key()` (v3.0 matches them across the board and its archive, by id).

### `edits.md`

- *Edits*: before v3.0, `parts_problems()` took a v2 line as its item.
- *Edits*: before v3.0, `parts_problems()` gave a fault of the check it shares with `item_file()` as `line: <that fault>`, since v3.0 `item: <that fault>`.

### `ledger-writer.md`

- *The ledger writer (set, note, edit)*: Before v4.0, a header `Ask` was no Ask to `--context`, and the refusal's advice of `--ask` was refused in turn.

### `person-text.md`

- *Text a person reads / Which writes a writer checks*: For a `decide` item, reading the lead and tail as one sentence was weighed and rejected (the check is v3.2's), since a person scanning headlines would meet *Merge the PR* with no question in it.
- *Text a person reads / Which writes a writer checks*: `look`, `watch`, `fyi` and kindless items are not checked because the source of the check (v3.2) checks a `decide` and an `act` alone.
