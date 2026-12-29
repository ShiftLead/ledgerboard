## The next id (v2.4)

A ledger's ids are handed out by **a counter**: the branch `cadence/ledger-ids` on the repo's origin, never
merged and never checked out. Its tip's tree holds one file, `LAST`, the last id given as a number. **A take**
is one commit whose parent is the tip it read, pushed as a fast-forward, so the server takes it only if nobody
moved the tip. Its subject is the id, or the range it gives, then `[skip ci]`: `TD-125 [skip ci]`,
`TD-126..TD-127 [skip ci]`, spelled with the prefix that was current (v4.0: `SL-128 [skip ci]`; a range's two ends
carry one prefix). Its body is `name: value` lines: `by` (who took it: a name, or a hash of a session's
id — the counter is public with its repo, so never the id or an address itself), `branch` (the branch the ids
are for, left out when there is none), `host` (optional), and `take`, a 32-hex nonce, so no two takes are one
commit. An entry carries its take's nonce as `**Id take:**`. Probing, fetching, pushing and retrying a refused
push are the consumer's; what the text means is the module's:
- `ids_held(files)` is every id the files of a ledger and its archive hold, in either layout (`files` maps a path
  to its text): headings outside HTML comments, each entry file's name and, in a one-file ledger alone, its
  table rows. It is a directory ledger when any of the texts declares `Ledgerboard: 2` or higher (v4.3), so
  the ledger's text and the archive's are judged together, under whatever paths they are given. A directory
  stores no summary table, so there no table row is an id, whatever its prefix and wherever it stands. There
  too (v4.3) a heading counts only under one of the ledger's own prefixes: `TD`, those the `Prefix:` line of any
  of the texts lists, and those of a `prefixed()` scope; an archive's text carries no such line, so it is read
  with the others'. And a heading inside a code fence counts only where the next line after it that is not blank
  is a header line (`**Name:** value`), as an entry's is: the texts may come joined, so a fence an entry never
  closes must not hide the entries after it. An entry file's name counts whatever its prefix, so an entry under
  a prefix the ledger does not list (`prefix-unlisted`) is counted by its file's name alone: where a caller gives
  that file's text under another name, as when it joins several texts into one, the id is not held. It
  refuses a file that declares a newer major than the module reads, since its ids cannot be judged.
- `next_id(last, ids, floor)` is `(n, warnings)`: one above the highest of `LAST` (absent or not a number is
  ignored, with a warning, as is one of more than 18 digits), the ids (the default branch's, and any the caller adds, such as open PRs' on a first
  take) and the floor (a front end's own last-given id).
- `parse_take(subject, body)` reads one counter commit: `{ids, by, branch, host, take}`, the fields it has, and
  from v4.0 `prefix` where it is not `TD`, or
  None for a commit that is not a take (another subject, a range that runs backwards, or one wider than 100 ids —
  the writers take at most 10; an id of more than nine digits is not read). A field's name is read as written,
  lower-case, the first of a name wins, and a `take` that is not 32 lower-case hex digits is left out.
- `judge_takes(new_ids, takes, entries, branch, default)` is the merge gate's judgement
  of the ids a change adds, as `(fails, warns)` of `(kind, text)`. `takes` are every take the counter holds,
  each `parse_take()`'s record with its commit's `sha` and `date`, all kept, so an id given twice is judged
  against both. With no takes, nothing is judged.
  - `id-untaken` (fail): an id no take gave, at or above the counter's first; `id-before-counter` (warn): one
    below it, which is older than the counter.
  - An id's `Id take` is judged alone wherever it is present. The nonce of any take that gave the id passes: a
    range's for each of its ids, either take of an id given twice. `id-take` (fail): the nonce of another id's
    take, naming both ids, or of no take.
  - No `Id take` is `id-no-take` (fail). An entry's nonce is compared exactly.
  - An id whose entry is in none of `entries` is judged only as `id-untaken` or `id-before-counter`.
  - `id-spelling` (fail, v4.0): a new entry is spelled as its take is, so an id taken as `TD-9` before a repo took a
    name stays `TD-9`; one with no take carries the current prefix, read from whichever of `entries` holds a
    `Prefix:` line.
  - `id-branch` (warn): the take names a branch that is neither `default` nor `branch`. `id-by-unhashed` (warn):
    its `by` is a bare session id or an email address.
  - A text names a take by its `by`, date and short sha, never its nonce.

