## The rank

The rank is the order a ledger's people set for its entries; it is the pick order.

**Cards.** A ledger's entries fall into **cards**: the connected components of its entries over
their `Blocked by` ids (each id wherever it stands in the field, after a gate as before one) and their `Part of` parent (v2.1), joined in both directions
(`components()`); ids match by number, as a blocker does (`TD-7` is `TD-007`). An id an entry names that is not among the entries read — an archived or unknown
one — is listed with the card but is not a member and joins nothing; a `<repo>#TD-NNN` id is listed
for a caller to join cards across repos. The same rule reads an archive.

**Keys.** Every open entry has a key, a string compared character by character in code point order,
except that `|`, the separator, sorts below every other character (`key_order()`); a shorter key that
is a prefix of a longer one sorts first. A key starts with a letter or digit and holds letters,
digits, `|`, `_`, `.`, `/` and `-` (ASCII only). An entry's key is its line in the rank file when it has one,
else its **implicit key**: its Priority's band (`1` High, `2` Medium, `3` Low, `4` anything else), its
Type's index in pick order (`0` debt, `1` feature), its id number zero-padded to six digits, and, where
a caller orders entries of several repos together, the repo's name — joined by `|`
(`2|0|000642|shiftlead`; `implicit_key()`). Two undragged neighbours always have room between them.
`midpoint(a, b)` returns a key strictly between two keys, either end open (None); it writes digits
and lower-case letters after a shared prefix (a `|` only where nothing else fits), and a key it
writes past the prefix never ends in `0`, so there is room again (one that only follows `b`'s own
characters may). It refuses keys out of order and a pair with no key between
them — `a` against `a|`, one separator more (against `a||` it returns `a|`), or nothing against `0`
(a key starts with a letter or digit, so none sorts below `0`).

**A card's key** is the best (lowest) key among its members that have a line, when any has one,
else the best implicit key among them. So a card the person placed keeps its place: a Priority edit
on a lined card moves nothing, and a member added later takes the card's key. Cards sort by key,
ties by their lowest id; within a card an entry comes after every member it is blocked by and every
member that is `Part of` it, then by its own key, then its id's number, then its place in the file — so two
entries of one card whose ids are one number written two ways (`TD-07`, `TD-007`), and whose keys are equal, come
in the order the file holds them, on every read. A cycle is broken by key among its own members: where every
member left waits on another, the next is the best key among the members of the cycles that wait on nothing left
outside themselves, so an entry downstream of a cycle, however good its key, still comes after what blocks it.

**The rank file** is named from the ledger's path: `<ledger stem>_rank.yml` beside it
(`docs/technical_debt_rank.yml`; `rank_path()`), or `rank.yml` inside a v2 directory
(`docs/ledger/rank.yml`), with no setting of its own. Its grammar: `#`
comment lines first, then one line per entry, `TD-NNN: <key>`, sorted by key; nothing else. It is
YAML-shaped but read only through `rank()`, which takes every key as a string (`09` is a key, not a
number). Its ids match by number, as everywhere in the rank, so a line for `TD-7` and one for `TD-007` are one
entry's (v4.0). The reader flags a line it cannot read and a repeated id (⚠, the first line holds), and a
blank line, a comment below the first entry, a line out of key order, or (v2.3) a key longer than 64
characters (`KEY_NOTE_AT`), which a respace shortens unless the key equals one of its fixed points or its gap
between two fixed points has no room for shorter keys of the form a respace writes (ℹ; *A respace* below). The writer
(`set_rank()`) sets or removes the given ids' lines, however a line pads its id, writes a line it sets with the id
as given (v4.0), places a new line at its key's place, and keeps
every other line byte for byte (a new line takes the file's own line ending); it refuses one entry set under two
spellings of its id (v4.0), and a result that does not read back with those ids so set or removed. A line for an archived entry is ignored — only open members carry a
card's key — and harmless, whether or not its card is wholly archived: an entry reopened while its line stands
takes its old place back.

**Rank writes** are made by a tool, each in a commit (and PR) that changes the rank file alone,
under a subject `queue: <action> TD-a, TD-b (<tool>)` (`queue_subject()`, ids in id order):
`rank` sets a moved card's members' lines, `join` gives a card's newcomer the card's key, `prune`
removes the lines of a card whose members are all archived (and, v4.0, a `rank` or `join` may take such lines out
in its own commit, its subject naming the moved or joined entries alone, so that no commit need be made only to
tidy the file), and (v2.3) `respace` rewrites the keys it
shortens (and a short key beside them, below). `subject_kind()` reads every one as `queue`.

**A respace** (`respace(text, ledger, *, fixed, repo)`, v2.3) shortens the file's keys without moving any
line relative to a key it does not own. `ledger` is the ledger's text (its open entries: an archived entry
has no implicit key, and the archive is not read). Its **fixed points** are the keys of the ledger's open
entries that have no line (their implicit keys, `repo` their last component), each key in `fixed` (another
repo's, which a caller sorts beside this file's), the two ends of each band's range of implicit keys for ids
past every id read (`<band>|<type>|<next id>` and `<band>|<type>|999999`, `<next id>` one past the highest id
in the ledger or the rank file), any line's key equal to one of them or to the implicit key of an id in such a
range, and (v4.0) for a line's key inside such a range, the implicit keys of the two consecutive ids it lies
between. An entry filed later has an id past every id ever filed, the archive's too, so its implicit key lies
inside its band's range, and no rewritten key crosses one, so a respace never moves a line across where an entry
filed later (up to TD-999999) sorts. The other lines' keys between two consecutive fixed points are rewritten to
short keys inside that same gap, in the same order, equal keys staying equal. (v4.0) A key a respace writes is a
prefix of one of the gap's two fixed points (perhaps empty), then characters from `|`, `0`–`9` and `a`–`z`; it never
ends in `|`, nor in `0` past that prefix, and is never `0` itself, so there is always room below it for a later
move. In a gap holding `n` different keys it takes the shortest length at which `n` keys of that form fit, and `n`
keys evenly spaced among those of that length or shorter (`_spread()`); it rewrites the gap only where that length
is below the gap's longest key, so a gap whose keys are already as short is left as it is, and a short key that
shares a gap with a longer one may change, though never to a key longer than the gap's longest. So a key a respace
leaves longer than 64 characters either equals a fixed point (an open entry's implicit key, a later entry's, long
only for a long repo name, or a key in `fixed`) or lies in a gap where fewer than `n` shorter keys of that form fit:
two fixed points that share a long prefix, where every key between them extends the lower one. A key moved again
and again between the same two neighbours grows that way, and where both neighbours are fixed (another repo's keys
passed in `fixed`, say) a respace leaves it, and the reader still notes it. A run of a fixed point's own characters
counts as a prefix: between `a` and `a` with seventy `0`s and a `1` it writes `a0`. A shorter key with a character
outside that form (an upper-case letter, `.`) may fit where none of that form does, and a respace does not write it.
It returns the file and the ids whose keys changed, and keeps every other line byte for byte; it
refuses a file the reader flags ⚠, and any result that would not keep every order it read. A second respace
of its output changes nothing.

