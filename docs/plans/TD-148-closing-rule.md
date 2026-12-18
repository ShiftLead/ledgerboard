# TD-148: an entry's closing rule is no section's text

**Status:** Not built: TD-148 was dropped as overtaken on 2026-12-17, on Paul's word (its Log says why); what follows
is the design as it stood. Draft 10, 2026-12-17. Class: **wide** (a change to the published, vendored format:
what `check()` flags, what three readers read and where the writers put what they add; cap 6 rounds, cadence.md
§4.8). The rounds ended at the cap (round 6); Paul's answer was **One more round** (2026-12-16), and the rounds ended
again after that bought round, round 7 (TD-312). Build-changing findings per design review, rounds 1 to 7: 3, 2, 3, 4,
3, 2, 3; the fact-checks' apart: round 6's closing 1, round 7's opening 1 and closing 2. The recurring topic, comments
around the rule, is settled since round 3. The author recommends One more round: *The tail check* (F62, F63, F66, F68)
is new since the design review, and no design review has read it. The record:
[docs/reviews/TD-148.md](../reviews/TD-148.md). In plain words: [docs/synopses/TD-148.md](../synopses/TD-148.md).

**Entry:** [TD-148](../ledger/archive/TD-148.md), `Part of` TD-124 (the body grammar, [its plan](TD-124-body-grammar.md)),
found by agent-cadence's grinder vendoring v3.3 (agent-cadence TD-283).

## The problem

A v1 ledger is one file, and many put a thematic break, `---`, between entries. Every reader cuts an entry from its
`## TD-NNN:` heading to the next `## ` heading (SPEC *The ledger*), so the break is the last line of the entry
above it, and so the last line of that entry's last section. Where that section is a data field (SPEC *The entry*,
*Data fields*), the break is read as part of it. On `main`, for an entry whose body ends
`**Ask:** Should it? Yes or no.`, a blank line, `---`:

- `check()` flags it `field-lines` (`_body_faults()` on that body returns `[('field-lines', 'ask', 'lines', 0)]`, the Ask's line): the break
  is text past the Ask's line. With the break above the Ask instead, nothing is flagged.
- An entry whose last section is its `**Context:**` gives the gate sweep a context ending in `---`
  (`_entry_context()`). (Through v3.5 the Ask a person reads ends in it too; from v4.0, TD-135, an Ask is its line.)
- With `**Answers:** Go | Not yet` as the last section instead, `entry_answers()` refuses it (*the **Answers:**
  field runs past its line*), so `check()` flags the gated entry `answers-unusable` and the sweep offers no answers.
- With the `**Log:**` as the last section instead, `check()` flags `log-line` (*Log line '---' is not …*), and
  a gate's answered test reads that unreadable Log as answering nothing.
- `migrate_body()` "cures" the Ask by moving the break under a new `**Context:**` lead: an empty-looking Context
  holding only `---`.

The break also survives the move to v2: `split()` writes each entry's text, heading to next heading, as its file,
so every entry of a split ledger that had a break below it ends in `---` (verified on `main`). There the writers
then bury it: `note` on such a file appends its `**Log:**` after the break, which leaves the break in the middle of
the body, the last line of whatever section came before. An entry that ended in its Ask then has the Ask's
`field-lines` for good, and no later rule about trailing lines can reach it.

## What is already settled

- A section runs from its lead to the next lead, trailing blank lines trimmed (SPEC *The entry*); text in a data
  field's section past its line is a fault (`field-lines`, v3.3), and `Answers` and `Lifts` are refused there
  (v3.3, *An entry's own answers*).
- Writes take a v2 directory; a v1 file is read by the reports and `check()` and refused for a write, *split
  first* (SPEC *The ledger writer*). So the v1 half of the problem is all reading; the writing half is the split
  files.
- Canonical form keeps the body byte for byte (SPEC *Canonical form*); changing what it writes is a release each
  consumer reformats its entries for once, which this design does not need: no entry's canonical bytes change.
- The release that carries this design is written **vN** here: the release SPEC's newest *Versions* paragraph names,
  while that release has no tag when B1's PR merges (v4.0 today, TD-135's), else the next minor above the highest
  tag. B1 joins that release beside whatever SPEC already gives it, and the builder writes its number wherever this
  plan's SPEC text says `vN`.
- The module reads one entry's text without knowing which layout it came from: `body_problems(text)`,
  `entry_answers(entry_text)` and `canonical(text)` take an entry, not a ledger.

## The design

### D1. The closing rule

An entry's **closing rule** is decided on its body with HTML comments dropped (`COMMENT_RE` removed, as
`check()`'s `_entry_texts()` and `entry_answers()` read it; a comment's newlines go with it, so the lines it spans
join). On that text, the body's last line with words is the closing rule when (a line is **blank** when Python's
`str.strip()` leaves nothing, as every reader here tests it, and has **words** otherwise):

- it is a thematic break: up to three spaces, then three or more of one of `-`, `*` or `_`, with any spaces or
  tabs between and after them and nothing else (CommonMark's thematic break), so `--` and `-*-` are not one;
- it stands outside a code fence (fences read on the same text); and
- it is the body's first line, or the line above it is blank.

So `---<!-- t -->`, `---` with a comment-only line after it, and a comment-only line between a blank line and
`---` all leave a rule; `**Ask:** x <!-- c`, a blank line, `-->`, `---` leaves none, since the drop leaves
`**Ask:** x ` directly above `---`, which is then glued (a setext underline).

It is the entry's, not its body's: no section holds it. The **tail** (the SPEC's *closing tail*), on any text of the
entry, raw or dropped, is everything after the newline that ends the last line with words above the rule, or the
whole body when no line above the rule has words (the rule is the dropped body's first line with words). The cut
maps from the dropped text to the raw by kept characters: the dropped newline is a character the drop kept, so it
has one raw offset, and the raw cut is one past it; a comment that opens right at the cut is the tail's, and the body without the tail ends before that newline. On
the raw body that newline is outside every comment, since a comment's newlines are dropped and
the rule was found on what is left, so the cut splits no comment, and the body without the tail holds whole
comments only. The tail is kept verbatim (blank and whitespace-only lines, comments, the rule's line and what
follows it), except that its trailing blank lines are trimmed, as `_entry_parts()` trims any body's, and that a
write may put one blank line before it (*Writers*, below).

- **Readers** read the body without the tail: every section's text (`_entry_sections()`, `_section_spans()`), the
  four body kinds (`check()`, through `body_problems()`), the Log (`log_lines()`, `log_problems()`), the Ask a
  person reads and its context (`_entry_context()`, the gate sweep's detail block; `_entry_ask()` and `_has_ask()`
  get the cut too and answer as before, an Ask being its line from v4.0),
  `entry_answers()`, and the Event sections (`event_sections()`), open and archived entries, v1 and v2 alike. An entry
`_entry_parts()` refuses is read as today: the fallbacks of `event_sections()` and `_has_ask()` read its raw text, rule and all. Its
  `---` is then read by nothing (bar those fallbacks, where it is the last section's text, as today), as in v1 it
  separated entries and meant nothing. A reader given an entry's text
  with comments already dropped finds the same rule as the raw readers, since the rule is decided on that text
  for both; the suite checks the two paths on the new `check` cases (*The fixtures*).
- **Writers** keep the tail, verbatim, as the entry's end, after everything they write: a Log made or a line
  appended (`note`, `set`, `lift`, `archive`, `reopen`), a section added or replaced (`edit --section`, the Fix's
  replacement on `archive`), a tool's question (`ask_gate()`, whose note is then the Log's last line, above the
  tail), `migrate-body`'s `**Context:**`, and `canonical()`, whose output is unchanged (the
  body byte for byte, the tail after it, as today). Where the tail's text with comments dropped does not open
  with a blank line (only a tail that was the whole body, e.g. `---`, or `<!-- a`, `-->---`; a whole-body
  `<!-- c -->`, `---` already opens blank once dropped, and gets none) and the body written above it is
  not empty, one blank line goes between them, so it stays a rule; the test reads the tail alone, so every writer
  decides it alike. Any other tail is written as found: a tail cut after a line with words opens, dropped, with
  the blank line that made it a rule (or the empty line a comment-only line leaves), and an unchanged entry whose
  body is only the tail has an empty body above it, so `canonical()` inserts nothing.
- **A fence line in a comment.** The raw readers pair fence lines inside comments (`fence-open`, *The body's
  shape*). A comment holding a fence line that the cut puts in the tail leaves its pair, above the cut, unclosed:
  `fence-open` then flags the body, where the reader before D1 paired the two. It is a flag on a hand-written shape (fences in
  comments on both sides of the rule), not a misreading; the person moves the comment. The dropped readers see
  neither fence. It is the one way D1 flags more.
- **Rendering aside.** A comment-only line between the last words and the rule, indented four spaces or more, is, to CommonMark, a lazy
  continuation of the paragraph above, so a renderer shows the `---` as that paragraph's setext underline; the
  readers still take it as the rule. The format reads text, not its rendering, and both paths agree on it.
- **The one line.** Only the last. A second break above it (`---`, blank, `---`) is text in the section above,
  and flagged where that section is a data field; a break with words after it is text; a `---` glued under a line
  with words (no blank above) is text and stays flagged under an Ask. That last is a choice: CommonMark reads
  such a `---` as the line's setext underline, a heading, so it is the line's, never a separator; the v1 seed
  agent-cadence ships (`files/docs/technical_debt.md`) sets its rules after a blank line, and the case agent-cadence
  TD-283 reports is that form.
- **Every version.** The rule is read in a v1 ledger and a v2 one alike: a split entry keeps its v1 separator, and a v2
  file written by hand may end with one; telling them apart would need the ledger's layout, which an entry's text
  does not carry.

**Where it travels.** One helper, `_closing_rule(body) -> (body, tail)`, cuts a body (raw, or with comments
dropped) into the body without the tail and the tail (`""` for none), deciding the rule on the body with comments
dropped and mapping the cut back to the text it was given. `_entry_parts()` keeps its three-tuple and
returns the body without the tail, so every reader built on it needs no change; `_entry_tail(text)`, new, returns
the tail of the body `_entry_parts()` cut. `_render()` gains a `tail` argument (default `""`), written after the
body: as the body, its leading blank lines dropped, when the body is empty; else on the line after it, with one blank line first where the tail's
comment-dropped text does not open with a blank line (*Writers*, above). Each writer that renders an entry passes `_entry_tail()` of the text it was given: `canonical()`,
`edit_entry()` (every action in `ENTRY_ACTIONS`: `set`, `note`, `edit`, `archive`, `reopen`, `renumber`,
`rename_ref`), `_logged()` (the lift's write, among others),
`status_notes_to_log()` and `migrate_body()` — every caller of `_render()` but `entry_text()`, whose new entry has
none; each then runs `canonical()`, which cuts the tail again
and keeps it. `_readback()` returns the tail as a fifth element, so `canonical()`'s own read-back covers it. The writers' checks
(`edit_entry()`'s and `_logged()`'s sections compared) do not see it, so each caller of `_render()` but `canonical()`
also makes **the tail check** (below). `_entry_tail(text)` normalises line ends as `_entry_parts()` does
and cuts the whole body, before any trim of the tail, itself. `_body_faults()` keeps its contract (a body in, faults out); `body_problems()` and
`migrate_body()` give it the body without the tail. `_raw_entry_texts()` and `_entry_texts()` cut at `## `
headings as today and need no change, nor does `ledger.py`'s read of `_entry_parts(out)[2]` after an edit, which
then reads the body without the tail, as meant.

**The tail check.** Before its other read-back, `edit_entry()`, `_logged()`, `status_notes_to_log()`,
`migrate_body()` and `entry_text()` each compare `_entry_tail()` of what they are about to return with the tail they
were given (`""` for `entry_text()`), leading blank lines dropped from both, and refuse any difference. So a writer
that forgets the tail is refused, not silent, and no write moves text into the tail or out of it. That comparison is
the rule; the writes accepted before that it refuses are these, as far as round 7's runs found:

- on an entry with no closing rule, words that end the body in a thematic break below a blank line (`edit --section
  Fix` with `Steps.`, a blank line, `---` where the Fix is last; a new entry whose last section ends so), and an
  `edit --remove` that leaves such a break last. Written, the break would leave its section and become the closing
  rule, which nobody asked for. The refusal says: *the entry would end in a thematic break, which is its closing rule
  and no section's text — leave the break out, or delete it by hand first*;
- on an entry with a closing rule, words put right above it that end in a comment-only line (the comment would join
  the tail), words there that open a code fence and never close it (the rule would be inside the fence, so no rule),
  and an `edit --remove` that leaves a comment-only line right above it. The refusal, for any difference where the tail
  given was not empty, says: *the entry's closing rule would not stay its end as written — leave no comment-only line
  and no open code fence right above it*.

The check runs first, so where a write would fail both it and the older read-back, its sentence is the one given.
Where the entry has a closing rule already, words ending in a break are accepted: the typed break is then text above
the rule, as *The one line* says.

**The question's verdict.** `ask_pr_verdict()` asks that the head entry file's last line be the note `ask_gate()`
ends on, and it reads that line from the raw file. With the tail kept below the Log, the file ends in the tail, and
every question a tool asks on an entry with a closing rule would fall to review (`ask-sections`). So the
line it tests is found this way: the file's text less its one final newline; then, where that text ends in the
non-empty tail `_entry_tail()` gives for the file, less that tail and less the one newline now at its end; then the
last line of what is left. A file `_entry_tail()` refuses is read as having no tail here, so every head without one,
a refused one among them, gets the same reason as today (and no `Refused` escapes). The test that follows, the head
being `ask_gate()`'s bytes, covers the tail. No other reader in
the package tests the end of an entry's raw text: the lift verdicts compare Log lines read through `log_lines()`
and whole files with the writers' bytes.

### D2. `migrate-body` leaves it

`migrate-body` reads the body without the tail (D1), so an Ask whose only text past its line is the tail is clean
and already migrated: neither written nor refused. One with more to move gets its `**Context:**` as today, and the
tail stays the entry's end, after the Context. Its guard compares sections, and no section holds the rule.

### D3. `split()` is unchanged

`split()` writes each entry's text as it stood, rule and all. Dropping the rule there would cure only ledgers split
after the release, and a v1 ledger, read in place by the reports and `check()`, still needs D1; with D1, the rule
in a v2 file is read by nothing, and costs one line. `split_notes()` names nothing new.

### What it changes for a reader

Before D1 a closing rule is the last line of the last section. Under D1 that section's text ends before the
tail. A ledger with no closing rule reads and flags exactly as before, and
writes as before but for the first two refusals of *The tail check*. `canonical()` writes no different
byte for any entry. `check()` flags less, but for one shape: the tail held only a break, blank lines and comments,
so taking it out of a section removes text a flag can name and adds none, on the raw and the comment-dropped paths
alike, except that a fence line in a comment in the tail no longer pairs one above it (D1, *A fence line in a
comment*), a new `fence-open`. No item key, canonical form or Log line
changes, so it asks for no major release of its own.

## Options weighed

- **The closing rule is the entry's (chosen, D1).** Narrow: one line, at one place, with one meaning; it needs no
  version or layout and keeps every byte.
- **A thematic break ends a data field's section anywhere** (the asker's first suggestion). A break mid-body would
  become a section boundary for the data fields only, and what follows it would belong to no section — a new piece
  of grammar inside the body, after the release line that made the body strict (TD-124). A break in a Fix's
  prose stays prose under D1, and a break between an Ask and a later paragraph is still that paragraph's
  `field-lines`, which is the fault it names.
- **Only in a v1 ledger.** The split carries the rule into v2 files, where the same flags and the same Ask text
  follow it; and `body_problems(text)` and `entry_answers(entry_text)` read an entry with no ledger to ask.
- **`split()` or `fmt` drops the rule.** `split()` dropping it cures no v1 ledger still in use, which is read in
  place, and makes a split written after the release differ from every split before it; `fmt` dropping it rewrites
  every entry file of every split ledger (a canonical-form change, which each consumer applies once, SPEC
  *Canonical form*) to remove a line D1 already makes inert. Either can follow D1 as its own design if the line is
  ever worth that churn.
- **`migrate-body` removes it.** `migrate-body` keeps every byte of text (its invariant, TD-124 D7), and a v1 file
  is refused for a write, so it reaches no v1 ledger.
- **`check()` notes a closing rule in a v2 file (ℹ).** Every entry of every split ledger would carry the note for a
  line that is read by nothing.

## The SPEC text

The build adds or changes these, word for word.

**The entry** (SPEC *The entry*), *The body* bullet's first sentence, from *is everything after the header block.* to:

> is everything after the header block, its closing tail (below, vN) aside.

and a new bullet after *The body* bullet and its sub-bullets, before *Data fields*:

> - **The closing rule** (vN). Read on the body with HTML comments dropped (each comment and its newlines
>   removed), the body's last line with words is the entry's **closing rule** when it is a thematic break — up to
>   three spaces, then three or more of one of `-`, `*` or `_`, with any spaces or tabs between and after them and
>   nothing else — outside a code fence, and it is the body's first line or the line above it is blank (a line is
>   blank when nothing is left once whitespace, as Python's `str.strip()` reads it, is removed). Everything after the newline that ends the last line with words above it
>   (on the raw body, a newline outside every comment), or the whole body when no line above it has words, is the
>   entry's **closing tail**, not the body's: no section holds the closing tail, so a data field before it ends at
>   its line and a Log before it reads its lines, and every reader reads the body without it, on the raw text and
>   with comments dropped alike. A v1 ledger's `---` between entries is the entry above's closing rule, and a
>   split keeps it in that entry's file. Every writer keeps the closing tail as written, as the entry's end, after what it
>   adds or replaces, with one blank line put between them where the closing tail, with comments dropped, does not
>   open with a blank line and the body above it is not empty. A write after which the closing
>   tail, its leading blank lines aside, would not be the one the entry had is refused: on an entry with none, a
>   section's words ending the body in such a line, or a section removed from below one; on an entry with one, a
>   write that leaves a comment-only line it did not have there, or an open code fence, right above it. A fence line inside a comment in the closing tail pairs with none above it (`fence-open`).
>   Only the last such line is one; a break with words after it, or with words on the line above it (a setext
>   underline), is text.

**Canonical form**, the body's line, changed from *the body byte for byte, with its leading and trailing blank lines
dropped and one trailing newline* to:

> - the body byte for byte, with its leading and trailing blank lines dropped (its closing tail, vN, kept as
>   written as its end), and one trailing newline.

**The body's shape** (v3.3), after its first sentence (*… cut at `## ` headings outside HTML comments:*), the
sentence before the list of kinds gains:

> … `check()` flags four kinds on each open entry's raw body, its closing tail aside (vN, *The entry*), cut at
> `## ` headings outside HTML comments: …

**The body's shape** (v3.3), its `fence-open` clause, *(fence lines inside a comment count, as the writers read
them)*, becomes:

> (fence lines inside a comment count, as the writers read them, but for a comment in the closing tail, vN,
> *The entry*)

**The ledger writer**, *`migrate-body`* (v3.3), at the end of its bullet:

> An entry's closing tail (vN, *The entry*) is no section's text: an Ask whose only text past its line is the
> closing tail is already migrated, and a rewritten entry keeps the closing tail as its end.

**The ledger as a directory**, *Migration*, after *… is its file with trailing blank lines trimmed to one newline.*:

> A `---` between two v1 entries is the first's closing rule (vN, *The entry*), kept in its file.

**The merge gate's verdicts**, `ask_pr_verdict()`'s `ask-sections` condition, its opening *the head file's text, less
its one final newline, ends in the line* becomes:

> the head file's text, less its one final newline, and less its closing tail (vN, *The entry*) and the newline
> before that where it has one, ends in the line

**Versions**, a new paragraph after the last one there:

> **vN reads an entry's closing rule as the entry's** (TD-148; *The entry*, *Canonical form*, *The body's shape*,
> *The ledger writer*, *The ledger as a directory*, *The merge gate's verdicts*): a thematic break that is the body's last line with words, read
> with comments dropped, below a blank line or with no line above it, is no section's text, nor is the rest of its
> closing tail. `check()` no longer flags a data field or a Log that is the last section before it (`field-lines`,
> `log-line`), `entry_answers()` reads an `Answers` or `Lifts` that is the last section before it, the context a person
> reads leaves it out, and `migrate-body` leaves it in place; a fence line in a comment in the
> closing tail no longer pairs one above it (`fence-open`). Writers put what they add before it, where they put it
> after until now, and `ask_pr_verdict()` reads the question's note above the closing tail. The last section of an entry with one reads without it; an entry without one reads and flags as before,
> and writes as before, but that a write which would end it in such a break is now refused, as is one
> that would change the closing tail of an entry with one. An earlier release reads
> a Log that a vN writer put above a closing rule as holding a line that is no Log line (`log-line`). No item key, canonical form or Log line changes.

**Elsewhere in SPEC.** *An entry's own answers* (a field that runs past its line), *Text a person reads* (an entry's
context) and the Log's line rule are not amended: each reads a section, and the new *The entry* bullet
takes the closing tail out of every section for every reader. Where the writers' bullets say *the end of the body*
(`set`, `note`, `edit`, `archive`), the new bullet's *Every writer keeps the closing tail … after what it adds* is the
rule for the tail.

## The fixtures

All invented, no real ledger's text. Each `check()` case calls `check()` (so `body_problems()`), never
`_body_faults()` alone, whose contract is unchanged.

- `fixtures/ledger_edit/` `check` cases (`cases.json`, `check/`). Each body is written line by line, ` / `
  between lines and *(blank)* for a blank line; `Ask` is `**Ask:** Should it? Yes or no.`. Clean: `Ask / (blank) /
  ---`, and the same with `***`, `___`, `- - -`, `* * *`, `_ _ _`, `   ---` and `---  ` in place of `---`; `Ask /
  (blank) / (blank) / (blank) / ---`; `Ask / (blank) / --- / (blank) / <!-- t -->`; `Ask / (blank) / ---<!-- t -->`;
  `Ask / <!-- c --> / ---` (the comment-only line drops to a blank one); `Ask /     <!-- c --> / ---` (*Rendering
  aside*); `**Ask:** x / (blank) / <!-- c / -->---` (the drop leaves the Ask, a blank line, `---`; the raw tail opens
  at the blank line); `Ask / (blank) / ---` with CRLF line ends; a line holding only a no-break space in place of
  the blank line above the `---`, and a following line holding only one (blank, both paths); `**Log:** / - 2026-01-02: x / (blank) / ---` and the same
  followed by `(blank) / <!-- t -->` (no `log-line`); `**Answers:** Go | Not yet / (blank) / **Lifts:** Go / (blank)
  / ---<!-- t -->` on a gated entry (no `answers-unusable`); a v1 ledger of three entries joined by `(blank) / --- /
  (blank)`, the middle ending in its Ask, the last ending `(blank) / ---` before the file ends. Flagged
  `field-lines`: `Ask /     ---` (four spaces, an indented code line); `Ask / ---` (glued, a setext underline);
  `Ask / (blank) / --- / (blank) / ---` (the upper one); `Ask / (blank) / --- / (blank) / More words.`; `Ask /
  (blank) / --` and `Ask / (blank) / -*-`; `Ask / (blank) / ``` / --- / ``` ` (in a fence, no rule); `**Ask:** x
  <!-- c / (blank) / --> / ---` (the drop glues the `---` to the Ask). Flagged `fence-open`: `<!-- / ``` / --> /
  Ask / (blank) / --- / (blank) / <!-- / ``` / -->` (the stated exception; the dropped path clean). The suite
  also reads each of these cases' entries with comments dropped first, and compares `body_problems()`,
  `log_problems()`, `entry_answers()` (its result or refusal), `_entry_ask()` and `_entry_context()` with the raw
  reading: equal for every one but the last. Older `check` fixtures are not compared: some hold leads and fences in
  comments, which the two paths read differently with or without this rule.
- `fixtures/ledger_edit/` `canonical` cases: an entry with a closing rule after one blank line and after three
  (each byte for byte); a body that is only `---` (byte for byte); `<!-- c -->`, a
  blank line, `---` as the whole body (byte for byte, the whole body its tail); a line of
  two spaces between the last words and the rule (byte for byte); `Fix / <!-- c --> / ---`, a comment-only line and
  no blank (byte for byte, no blank inserted); and a rule with trailing spaces (byte for byte); each run twice (idempotent).
- `fixtures/ledger_edit/` `edit_entry` cases, on an entry ending `**Fix:** …`, three blank lines and `---`: `note`
  (the Log made above the tail, the tail kept); a second `note` (the line appended above it); `edit --section Done
  when` adding a section, and replacing the Fix (each above the rule); `renumber` and `rename_ref` (the tail kept); `edit --section Ask --remove` on an ungated entry
  whose body is its Ask, a blank line and `---` (the body left is `---` alone); `archive` and `reopen` (the Resolved line
  and Log above it); `set --blocked-by` adding a gate, whose `gate added` Log line is made above it; and `note` and `edit --section` on an entry whose body is
  only `---`, and on one whose body is `<!-- a`, `-->---` (the new text, one blank line, then the tail); and
  `note` on one whose body is `<!-- c --> / ---`, and on one whose body is `Fix / <!-- c --> / ---` (the Log, then the
  tail, no blank inserted: both tails open blank only once dropped).
- *The tail check*: `edit --section Fix` with the words `Steps. / (blank) / ---` on an entry that ends in its Fix with
  no rule (refused, in the check's words), and on one with a closing rule (accepted, the typed break above the rule);
  `edit --section Ask --remove` on an ungated `Fix / (blank) / --- / (blank) / Ask` (refused, the same words); on
  an entry ending in its Fix and a closing rule, `edit --section Fix` with `x / (blank) / <!-- c -->` and with
  ``x / (blank) / ``` `` (each refused, in the second message's words), and `edit --section Ask --remove` on an ungated `Fix / (blank) /
  <!-- k --> / (blank) / Ask / (blank) / ---` (refused, the same); and an `entry_text` case whose last section ends `(blank) / ---` (refused, in the first message's words). In `fixtures/lift/`, a
  `lift_gate()` and a `reassign_gate()` on an entry with a closing rule (the Log line above it, the tail kept).
- `fixtures/ledger_writer/`: `migrate-body` on a ledger holding an entry whose Ask has a second paragraph and a
  closing rule (the Context made, the tail last, as written) and one whose only extra line is the rule (already
  migrated: not written, not refused); `fmt --check` on a split file ending in its rule (no change), and the
  report's `--check --base` over an edit of it (no `not-canonical`).
- `fixtures/sweep/`: the `decide` the sweep files for a gated entry ending `**Ask:** Should it? Yes or no. / (blank) /
  **Context:** Two costs. / (blank) / ---` (its text and its context without `---`); and a gated entry ending `**Answers:** Go | Not yet / (blank) / **Lifts:** Go / (blank) / ---`
  (its answers offered, no `answers-unusable`).
- `fixtures/verdict/` `ask` cases: a question asked on an entry whose base file ends `(blank) / ---` (`carve_out`
  true, the head's note above the rule), and the same head with its rule deleted (`ask-bytes`).
- `split()` (`fixtures/ledger/`'s split case): a v1 ledger with `---` between entries (each file ending in its
  rule, as today).

## Builds

One build, **B1**: the SPEC text above, the reading at `_entry_parts()` and `_render()` (D1), `migrate-body`'s
case (D2), `ask_pr_verdict()`'s last line (D1), and the fixtures, in one PR, for release vN (*What
is already settled*). Done when
that PR has merged with the SPEC text, the fixtures, and the suite, the fixtures and ruff green.

**Consumers.** None changes its code: each takes the release in its routine vendor PR, agent-cadence first, then
ShiftLead's sync PR (AGENTS.md). A repo whose checker is still on an earlier release sees one thing from a vN
writer: a Log written above a closing rule is a `log-line` error there, since that reader takes the `---` as a Log
line. It clears when the repo's own copy moves to vN, so a repo takes vN in its checker (its agent-cadence pin)
before a tool that writes its entries does; the vendor order above already has agent-cadence first. Until a consumer vendors it, a closing-rule `field-lines` on a standing ledger is
ℹ (counted against `old`, v3.3) and an error only on an entry an edit changed, and agent-cadence's v1 seed (`files/docs/technical_debt.md`) needs no change. No consumer entry is filed.

## Not done

- Removing the rule from split files (D3, *Options weighed*).
- A thematic break anywhere else in a body: it is prose, or text past a data field's line, as in v3.3.
- A v2 file that a writer before vN already wrote past its rule (a Log appended after a split entry's `---`):
  the `---` is mid-body text there, flagged under an Ask as before, and no rule about trailing lines reaches it.
  Its hand fix, in a PR of its own, is to delete the `---` line (or move it last); `check()` names the Ask's
  `field-lines`, so such a file is found.
- An entry whose `---` sits directly under its header block, no blank line between: the header block holds a line
  that is not a field, so `_entry_parts()` refuses it (*Ledger entries and their edits*) and the writers leave it to
  a person, as today.
- TD-135 (v4.0, the strict reader, merged) is unchanged: v4.0 reads a data field as its
  line, and D1 puts the rule outside the body it reads.
- An entry an earlier `migrate-body` already rewrote, its `---` alone under a `**Context:**` lead: the Context reads
  empty under D1 (`---` before), is flagged by nothing, and stays as written.
