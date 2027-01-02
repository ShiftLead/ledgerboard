## Appendix: grammar

The grammars below are informative (v2.3: the open item line, a person's name and the rank file; v2.4: `Blocked by` and an Event section; v2.7: the entry header and the Log; v3.0: the item file; v3.3: the ledger lift's commit subject; later releases add the rest).
**The fixtures are the authority** (`fixtures/grammar/`): each production has at least one fixture the module
accepts and one it refuses, and a test checks every fixture against these productions, so the two cannot drift.
Where the prose under a block names a string the productions and the module judge differently, a fixture may hold it
as one that differs (`differ`), and the test checks that they still do: the module's verdict is the rule.
One grammar is the exception: the open item line's (`item-line`, a v2 board's) has no fixtures, because since
v3.0 no module function judges that line, so no fixture can hold the module's verdict on it. The productions only
`item-line` uses are a description no fixture checks, and can drift; one it shares with another grammar (`date`,
`entry-id`, `answer-sep`, …) is checked through that grammar's fixtures.
The notation is the W3C's EBNF (as in XML 1.0): `::=` defines, `|` separates choices, `?`, `*` and `+` follow
what they repeat, `"…"` is literal text, `[…]` a character class (`^` negates it, `#xN` is a code point), and
`(…)` groups. What a production cannot say is said in prose under its block.

### The open item line (v2.3; a v2 board's, read only from v3.0)

An item line as the v2.x writers wrote it (v2.x's *The form the writers write*): a line `item_problem()` gives
None for (v2.x; v3.0 removes `item_problem()`).
Its line ending is not part of it. No fixture checks the productions only `item-line` uses (the appendix's opening
says why). The others this block defines are checked, through the fixtures of other grammars that use them: `date`,
`digit`, `head-name`, `entry-id`, `repo`, `repo-part`, `label-start`, `label-char`, `answer-sep` and `char`.

```ebnf
item-line      ::= "- [ ] " ( decide-item | look-item | fyi-item | act-item | other-item | decided-item )
decide-item    ::= "decide " date " " head " — " text context parts? due hide? reply* choices lifts?
look-item      ::= "look " date " " head " — " text context due hide? reply* look-answers
fyi-item       ::= "fyi " date " " head " — " text context hide? fyi-reply*
act-item       ::= "act " date " " head " — " text context doer? due hide? reply*
other-item     ::= ( "watch" " " )? date " " head " — " text context due hide? reply*
decided-item   ::= ( "decide " date " " any-head " — " text context parts? due hide? reply* ( answers lifts? )?
                   | "act " date " " any-head " — " text context doer? due hide? reply* answers?
                   | ( ( "look" | "watch" ) " " )? date " " any-head " — " text context due hide? reply* answers?
                   | "fyi " date " " any-head " — " text context hide? fyi-reply* answers? ) decided
head           ::= "(session `" head-name "`" ( " on " head-name )? ")" | "(n/a)"
any-head       ::= head | "(person)"
head-name      ::= [^#x20#x9#xA`,;()]+
date           ::= digit digit digit digit "-" digit digit "-" digit digit
digit          ::= [0-9]
text           ::= ( [^#x20#x9] words )? [.?!]
context        ::= " Context: " ( [^.#x20#x9] | "."+ [^.] ) words "."
parts          ::= " Parts: " entry-id ( ", " entry-id )* "."
entry-id       ::= ( repo "#" )? [A-Z] [A-Z] [A-Z]? [A-Z]? [A-Z]? [A-Z]? "-" digit+
repo           ::= repo-part ( "/" repo-part )*
repo-part      ::= [A-Za-z0-9_] [A-Za-z0-9_.-]* | "." [A-Za-z0-9_-] [A-Za-z0-9_.-]* | ".." [A-Za-z0-9_.-]+
doer           ::= " Doer: " ( doer-repo | "team " person ) "."
due            ::= " Due: " date "."
hide           ::= " Hide until: " date "."
reply          ::= " — " reply-name ", " date ": " char*
fyi-reply      ::= " — " reply-name ", " date ":" undated
undated        ::= char* - ( char* dated-due char* )
dated-due      ::= non-word due-name " "* date
reply-name     ::= [^#x20#x9,—] [^,—]*
choices        ::= " Answers: " answer ( answer-sep answer )+ "."
answers        ::= " Answers: " answer ( answer-sep answer )* "."
look-answers   ::= " Answers: Works" " (default)"? " | Not right: <what>."
answer         ::= label ( " (default)" )? ( " — " char* )?
label          ::= label-start label-chars
label-start    ::= "\|" | [^|#x20#x9#xA]
label-chars    ::= label-char* - ( label-char* field-at label-char* )
label-char     ::= "\|" | [^|#xA]
answer-sep     ::= [#x20#x9]* "|" [#x20#x9]*
lifts          ::= " Lifts: " label ( answer-sep label )* "."
decided        ::= " Decided:" char* "(" date ")" "."?
words          ::= char* - ( char* field-at char* )
field-at       ::= non-word field-name
non-word       ::= [^A-Za-z0-9_#x80-#x10FFFF#xA]
field-name     ::= "Context:" | "Parts:" | "Doer:" | due-name | "Hide until:" | "Answers:" | "Lifts:" | "Decided:" | "Closed:"
due-name       ::= [Dd] [Uu] [Ee] ":"
char           ::= [^#xA]
```

What the productions leave to prose: a `date` is a real day of the calendar, and the line ends in no
whitespace. Which labels are forms (*The board*, the `Answers:` bullet) is a reading of a `label`, as its
consequence split is: the productions accept every form as a label (a head that is a field's name makes no label:
v2.x's `item_line()` refused it), and a fill is a `Decided:` text, which they accept as any. A field name counts only at a word's start, after a character that is no letter, digit or `_`
(`field-at` names the ASCII ones; v2.x's word boundary also counted one after any other character that is
no letter, digit or `_`, such as an em dash or a no-break space, so the grammar accepts such a line, which v2.x's
`item_problem()` refused). A
field name that opens the text, the Context or a label is one the grammar accepts and v2.x's `item_problem()`
refused: no line the v2.x writers wrote opens one with it, and an fyi's Context held no `Due:` either. Since
v3.0 no function refuses a line for either: what `split_board()` still refuses, and what `item_file_problem()`
faults in a file it wrote, they judge by rules of their own (*Migration*, *The item file*). A `Due:` in an fyi's reply is one only with its
date, not run on into a further digit or letter. A `Decided:` text is the person's: the writers write
` Decided: <text> (<date>).`, and the module reads any spacing around the text, or none. A reply's words are the person's: any other field there is not counted, but they hold
nothing shaped like a reply and end where a trailing field (`Answers:`, `Lifts:`, `Decided:`) starts a sentence
and runs to the line's end, which ends them with `.`, `?` or `!`; nor does a Context hold a reply's shape. A `reply-name` is at most 40 characters, and a `label` holds no ` — ` and does not end in
` (default)`. A `decide`'s answers each have their own label, at most one marked ` (default)`; a decided line's
too, at most one marked. A `Parts:` names each id once. A `Lifts:` names each label once, each one of the item's
answers (compared case-insensitively), and never `Go` alone. A `decide` whose Context names a gate, or that
carries `Parts:` or `Lifts:`, names exactly one entry in its Context.

A `Doer:` (v2.8) names a team only after the word `team` and one space; `Doer: team.` names the repo `team`. A
doer's repo is a `repo` whose last component does not end in `.` (`doer-repo`, its last part `doer-part`, which is
`repo-part` without a final `.`; both defined under *The item file (v3.0)*), so the period that ends the field is never the name's.

### The item file (v3.0)

An item file as the writers write it (*The form the writers write*): a text `item_file_problem()` gives None for.

```ebnf
item-file      ::= "## " item-text #xA #xA item-header ( #xA #xA item-body )? ( #xA #xA item-log )? #xA
item-text      ::= nonspace ( char* nonspace )?
item-header    ::= ( kind-field #xA )? added-field ( #xA session-field )? #xA context-field ( #xA parts-field )?
                   ( #xA doer-field )? ( #xA scope-field )? ( #xA due-field )? ( #xA hide-field )? ( #xA answers-field )?
                   ( #xA lifts-field )? ( #xA decided-field )? ( #xA closed-field )?
kind-field     ::= "**Kind:** " ( "decide" | "act" | "look" | "watch" | "fyi" )
added-field    ::= "**Added:** " date
session-field  ::= "**Session:** " head-name ( " on " head-name )?
context-field  ::= "**Context:** " item-text
parts-field    ::= "**Parts:** " entry-id ( ", " entry-id )*
doer-field     ::= "**Doer:** " ( doer-repo | "team " person )
scope-field    ::= "**Scope:** " person
doer-repo      ::= ( repo-part "/" )* doer-part
doer-part      ::= [A-Za-z0-9_] ( [A-Za-z0-9_.-]* [A-Za-z0-9_-] )?
                 | "." [A-Za-z0-9_-] ( [A-Za-z0-9_.-]* [A-Za-z0-9_-] )?
                 | ".." [A-Za-z0-9_.-]* [A-Za-z0-9_-]
due-field      ::= "**Due:** " date
hide-field     ::= "**Hide until:** " date
answers-field  ::= "**Answers:** " item-answer ( answer-sep item-answer )*
lifts-field    ::= "**Lifts:** " item-label ( answer-sep item-label )*
decided-field  ::= "**Decided:** " date ( " by " person ( " for " person " (" person ")" )? )? " — " item-text
closed-field   ::= "**Closed:** " date ( " — " item-text )?
item-answer    ::= item-label " (default)"? ( " — " label-char* label-start )?
item-label     ::= label-start ( label-char* label-start )?
item-body      ::= body-line ( #xA body-line )*
body-line      ::= " "* "- " char*
item-log       ::= "**Log:**" ( #xA reply-line )+
reply-line     ::= "- " date ": " reply-by ": " item-text
reply-by       ::= [^#x20#x9:#xA] [^:#xA]*
```

`item-header` gives the fields' order, each at most once, with `added-field` and `context-field` always. What the
productions leave to prose: `parts-field` only on a `decide`, `doer-field` only on an `act`; a `scope-field` only on
a `decide` (v3.4); a delegated `decided-field` only on an item whose `scope-field` names its scope, its delegate not
its person, its Context naming no gate on another repo's entry and, if it names a gate, exactly one entry and one
gate; a
`due-field` on every kind but `fyi`; answers as *A new item* says a kind takes them, and a `lifts-field` only on
a `decide`, each label one of its answers once and never `Go` alone; a decided file has no `session-field` and may
carry any answers or none. Which labels are forms (*The board*, the `Answers:` bullet) is a reading of an
`item-label`, as its consequence split is: the productions accept every form as a label, and a fill is a
`Decided` text, which they accept as any (v2.8). An `item-label` holds no ` — ` and does not end in ` (default)`,
and it holds a character that is not whitespace (`nonspace`): the productions accept a no-break space alone between
two bars, which the module faults as an empty answer. No line of the file ends in a `\r`: the productions accept
one, at the end of a `session-field` say, and the module faults it. A `reply-by` is at most
40 characters and ends in no whitespace; a `date` is a day of the calendar. A `doer-field` names a team only after
the word `team` and one space, so `**Doer:** team` names the repo `team` (`doer_value()` also reads a run of
spaces or tabs there, a spelling `item_file_problem()` faults). A `doer-repo` is a `repo` whose last
part, `doer-part`, is a `repo-part` that does not end in `.`. Every other production is the one above it of the
same name (`date`, `digit`, `char`, `nonspace`, `head-name`, `entry-id`, `repo`, `repo-part`, `person`,
`person-part`, `answer-sep`, `label-start`, `label-char`).

### `Blocked by` (v2.4)

A `Blocked by` value the reader reads with no item left unread (*The ledger*): `parse_gates()` gives no `bad` and no
`retired` item for it.

```ebnf
blocked-by     ::= ( blocked-item ( [#x20#x9]* "," [#x20#x9]* blocked-item )* )?
blocked-item   ::= entry-id | gate
gate           ::= "decision (" person ")" | "until " date | "event (" event-name ")"
event-name     ::= [a-z0-9-]+
```

What the productions leave to prose: an `until`'s date is a real day of the calendar. `designer` is a person's
name by the grammar and a retired role in a decision, which the reader reads as retired. The reader also reads
the words `decision`, `until` and `event` in any case, with any spaces or tabs before a `(` and one or more after
`until`; it drops the value's leading and trailing spaces and tabs and skips an empty item between commas. An id's
digits are any the regular expression `\d` takes, where the grammar's `digit` is ASCII alone (an `until`'s date is
ASCII to both): `TD-١٢` is an id to the reader and none to the grammar. An empty value blocks nothing. The
writers write what the grammar says, with `, ` between items, the ids first and then the gates in the order of
`gate`'s choices; an entry names at most one decision per person, one `until` and differently named events.

**In a ledger at 4** (v4.0; *A moved ledger*) `step (<person>)` is a gate too, written after the decisions:

```ebnf
blocked-by-moved   ::= ( blocked-item-moved ( [#x20#x9]* "," [#x20#x9]* blocked-item-moved )* )?
blocked-item-moved ::= entry-id | gate-moved
gate-moved         ::= person-gate | "until " date | "event (" event-name ")"
person-gate        ::= ( "decision (" | "step (" ) person ")"
```

`parse_gates(value, moved=True)` reads it, `step` in any case as the other words are.

### An Event section (v2.4)

An Event section the reader reads with no problem (*Events*): `parse_event_section()` gives no `problem` for it.
Its line ending is `\n`; a writer ends the section there.

```ebnf
event-section  ::= "**Event (" event-name "):**" event-words #xA check-line
event-words    ::= char* nonspace char*
check-line     ::= "check: " check
check          ::= pr-merged | file-contains | ref-includes | host-log
host-log       ::= "host-log " source ( " kind " token )? ( " times " count )? " " quoted
source         ::= token
token          ::= [a-z0-9] [a-z0-9-]*
count          ::= [1-9] [0-9]? [0-9]?
pr-merged      ::= "pr-merged " repo "#" digit+
file-contains  ::= "file-contains " repo ( "@" ref )? " " path " " quoted
ref-includes   ::= "ref-includes " repo "@" ref " " commit
ref            ::= ref-char+
ref-char       ::= [^#x0-#x20#x7F-#x10FFFF~^:?*[#x5C#%&=+]
path           ::= path-char+
path-char      ::= [^#x0-#x20#x7F-#x10FFFF*?[#x5D#%"#x5C]
quoted         ::= '"' text-char+ '"'
text-char      ::= [^#x0-#x1F#x7F-#x9F]
commit         ::= hex hex hex hex hex hex hex hex*
hex            ::= [0-9a-f]
```

What the productions leave to prose: a `ref` follows git's `check-ref-format --allow-onelevel` rules and more —
it does not start with `-`, hold `..` or `@{`, or equal `@`; it does not end with `/` or `.`, hold `//`, or have a
component that starts with `.` or ends with `.lock`. A `path` is not absolute, has no empty, `.`, `..` or `.git`
segment and does not start with `-`. A `commit` is at most 40 digits, and a PR's number at most 18. A `token`
(v2.5) is at most 40 characters; arguments are separated by spaces and tabs, as for every check. The quoted text runs from its first `"` to the line's last, and
is not spaces alone. The `event-words` take in what stands between the lead and the first word: the module
accepts any whitespace there, or none, and a writer puts one space. The reader also reads any spaces or tabs
between the arguments and after `check:`, and drops those that end a line; no other whitespace separates arguments.

### A person's name (v2.3)

A person's name (*The board*, `People:`), as `is_person()` reads it: who answered, in a `Decided:` text's final
`(by <person>)` before its date (which is otherwise part of the text the `decided` production reads), each name
of a `People:` line, and the person of a `decision (<person>)` gate (whose fixtures, from v2.4, are
`blocked-by`'s). Names compare case-insensitively.

```ebnf
person         ::= person-part ( "." person-part )*
person-part    ::= [A-Za-z0-9_-]+
```

### `Delegates:` (v3.4)

A board's `Delegates:` line in its canonical spelling (*The board*, `Delegates:`): `board_delegates()` reads at
least one grant from it, none outside the form, and the grants re-rendered as `<delegate> for <person> (<scope>, …)`
joined by `; ` after `Delegates: ` are the line itself. The reader's tolerance (whitespace folded, a trailing `;`) is
the prose's; which grants are faults (`delegates_problems()`) is the board's, not the grammar's.

```ebnf
delegates-line ::= "Delegates: " grant ( "; " grant )*
grant          ::= person " for " person " (" person ( ", " person )* ")"
```

### The rank file (v2.3)

A rank file the reader reads without a flag (*The rank*): `rank()` gives no ⚠ and no ℹ for it.

```ebnf
rank-file      ::= comment-line* ( comment | rank-line* rank-entry? )
comment-line   ::= comment eol
comment        ::= "#" line-char*
rank-line      ::= rank-entry eol
rank-entry     ::= [A-Z] [A-Z] [A-Z]? [A-Z]? [A-Z]? [A-Z]? "-" [0-9]+ ":" [#x20#x9]+ key [#x20#x9]*
key            ::= [0-9A-Za-z] [0-9A-Za-z_|./-]*
eol            ::= #xD #xA | [#xA-#xD#x1C-#x1E#x85#x2028#x2029]
line-char      ::= [^#xA-#xD#x1C-#x1E#x85#x2028#x2029]
```

What the productions leave to prose: the lines are sorted by key (`key_order()`), no id stands twice, however it
is padded, and no key is longer than 64 characters (`KEY_NOTE_AT`; a respace keeps such a key only where it equals a
fixed point or no shorter keys of the form it writes fit between the two fixed points beside it, *A respace*). An id's digits are any the regular expression
`\d` takes, where `rank-entry` names the ASCII ones: `rank()` reads `TD-١٢: 0h`, which the grammar refuses. The last
line may end without its `eol`, as `comment` and `rank-entry` show.

### The entry header and the Log (v2.7)

What an entry's writers write, each start symbol with its own judge (*Ledger entries and their edits*, *The
closed Status set*, *The Log*):
- `status-open`, `status-resolved`, `status-superseded` and `status-dropped`: a Status value in the closed set,
  one form each, `status_problem()` giving None for an entry `## TD-1: x`, a blank line and `**Status:** <value>`
  (`archived` false for `status-open`, true for the other three);
- `log-line`: a Log line `log_line(line, moved=True)` reads as one of the writers' fixed shapes, never `malformed` nor
  None;
- `header-block`: an entry's header block, `canonical()` refusing nothing in `## TD-1: x`, a blank line and the
  block;
- `added`: an `Added` value that is a real date, whole.

```ebnf
status-open       ::= "Open"
status-resolved   ::= "Resolved " date
status-superseded ::= "Superseded " date " by " entry-id
status-dropped    ::= "Dropped " date
added             ::= date
header-block      ::= field-line ( #xA field-line )*
field-line        ::= "**" [A-Za-z] [^*:#xA]* ":**" char*
log-line          ::= "- " date ": " log-words
log-words         ::= log-filed | log-gate-added | log-lift-answer | log-lift-override | log-lift-check
                    | log-lift-date | log-lift-skipped | log-kept-waiting | log-reassigned | log-archived
                    | log-reopened | log-was | log-retitled
                    | log-answered | log-asked-again | log-applied | log-found-done | log-sent-back
                    | log-check-filed
log-filed         ::= "filed by " log-token ", session " log-token ( ", while " entry-id )? ': "' char* '"'
log-gate-added    ::= "gate added: " gate-moved
log-lift-answer   ::= "gate lifted: " ( person-gate | "event (" event-name ")" ) " — by " log-token ( " for " log-token " (" log-token ")" )? '; answer "'
                      answer-words '"' answer-note? lift-suffix?
answer-words      ::= char* - ( char* note-mark char* )
note-mark         ::= '"; note "'
answer-note       ::= '; note "' char* '"'
lift-gate         ::= "decision (" person ")" | "event (" event-name ")"
lift-suffix       ::= "; board " repo | "; no board item" | "; shared board item left open"
lift-subject      ::= log-token ": lift decision (" person ") on " [A-Z] [A-Z] [A-Z]? [A-Z]? [A-Z]? [A-Z]? "-" digit+ " (session " log-token ")"
ask-subject       ::= log-token ": ask " person " on " [A-Z] [A-Z] [A-Z]? [A-Z]? [A-Z]? [A-Z]? "-" digit+ " (session " log-token ")"
log-lift-override ::= "gate lifted: decision (" person ") — by " log-token "; override: " nonspace char*
log-lift-check    ::= "gate lifted: event (" event-name ") — by " log-token "; " [a-z0-9-]+ " passed; " nonspace+
log-lift-date     ::= "gate lifted: until " date " — by " log-token "; date reached"
log-lift-skipped  ::= "gate lift skipped: " entry-id " no longer carries " lift-gate
log-kept-waiting  ::= "kept waiting: " gate-moved " — by " log-token ( " for " log-token " (" log-token ")" )? '; answer "'
                      answer-words '"' answer-note? ( "; asks again " date )?
log-reassigned    ::= "gate reassigned: decision (" person ") → decision (" person ") — by " log-token "; "
                      nonspace char*
log-archived      ::= "archived: " [A-Za-z]+ " — " nonspace char*
log-reopened      ::= "reopened — " nonspace char*
log-was           ::= "was: " nonspace char*
log-retitled      ::= 'retitled: was "' char* '"'
log-answered      ::= "answered: " person-gate " — by " log-token ( " for " log-token " (" log-token ")" )? '; answer "'
                      answer-words '"' answer-note?
log-asked-again   ::= "asked again: " person-gate
log-applied       ::= "gate applied: " person-gate " — by " log-token "; " ( "covered by " entry-id "; " )? nonspace char*
log-found-done    ::= "gate found done: step (" person ") — by " log-token "; " nonspace char*
log-sent-back     ::= "sent back to design — by " who ( "; " nonspace char* )?
log-check-filed   ::= "check filed: " ( "until " date | "event (" event-name ")" ) " — by " log-token "; " [A-Z] [A-Z] [A-Z]? [A-Z]? [A-Z]? [A-Z]? "-" digit+
who               ::= who-end ( [^#x3B#xA#xD]* who-end )?
who-end           ::= [^#x3B#x9-#xD#x1C-#x20#x85#xA0#x1680#x2000-#x200A#x2028#x2029#x202F#x205F#x3000]
log-token         ::= [A-Za-z0-9_.@/-]+
nonspace          ::= [^#x9-#xD#x1C-#x20#x85#xA0#x1680#x2000-#x200A#x2028#x2029#x202F#x205F#x3000]
```

What the productions leave to prose: a Status's and an `Added` value's `date` is a real day of the calendar (a Log
line's date is read as written, and one that is no day is flagged, and skipped where a gate's age or a `kept
waiting` window is read, though not where `gate_added()` reads when a gate was added: *The Log*), and the module's digits are any the regular expression `\d` takes, where the
grammar's `digit` is ASCII alone (the writers write ASCII). The reader drops the spaces and tabs before and after
a field's value, and a `\r` that ends a line; a lone `\r` inside a header line ends that line, and an HTML
comment left open there is refused, so neither is a field line `canonical()` takes. A header block names each field once, and a Priority, Type, Blocked by or Part of line below
it is one `canonical()` refuses, since `entries()` would lift it (under a heading with no title, any field the reader takes from below it); the order of the fields is a rendering rule, not a
grammar one (*the canonical form*). Their cases are in `fixtures/status/`, `fixtures/grammar/` and `ledger_edit/check/status_*`. A
`log-line` fixture is a writer's shape only: any other words after the date are a note, which the judge accepts
and no production does, so the refusing side is a line `log_line()` reads as `malformed` (a writer's prefix out of
its shape) or does not read (no `- `, a bad date). A quoted label or words run to the line's last `"`.

`lift-subject` (v3.3) is a ledger lift's commit subject, judged by `lift_subject_parts()` not None. The reader
matches the whole line, nothing after its `)` (no trailing newline); it reads the gate's person as `person`
and the session as `log-token`; its digits are ASCII alone and at most 18 (`[0-9]{1,18}`, as a part's id reads,
never `\d` unless `re.ASCII`, so `TD-١٢` and a 19-digit id are refused, the cap being the reader's, which
`digit+` cannot say, and the id's number always fits the lookup by number); and `lift_subject()` writes the gate as
`_one_gate()` spells it, `decision (<p>)` with the keyword's case and the space before `(` normalised; a gate
`_one_gate()` refuses (`decision (Ann )`, say) is refused.

`ask-subject` (v3.6) is a tool's question's commit subject, judged by `ask_subject_parts()` not None. The reader
matches the whole line, with no trailing newline, and its digits are ASCII and at most 18, as `lift-subject`'s are.
