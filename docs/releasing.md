# Cutting a release

A format change reaches the two consumers only through a release (AGENTS.md: a PR here, then a release,
then each consumer's vendor PR — agent-cadence first, then ShiftLead's sync). This page gives the steps
from a merged change to a pushed tag.

## Who cuts one

A release (the stamp and the tag) is the person's. The person cuts it, or a session the person has told to
cut that release. Each go covers one release: a session that cut the last one needs a new go for the next,
and no session, a watch session among them, cuts one on a standing go.

## The steps

1. **What goes out.** List what changed since the last tag:
   `git fetch origin && git log <prev>..origin/main -- ledgerboard SPEC.md fixtures`
   (`git tag --sort=-creatordate | head -1` gives `<prev>`, the tag with its `v`, such as `v3.5`).
2. **Stamp it.** From a clean tree:
   `git checkout --detach origin/main && ./release.sh <x.y>`.
   This cuts branch `release-v<x.y>`, stamps every `ledgerboard/*.py` header and `fixtures/MANIFEST`,
   runs the checks and the suite, and commits `Release v<x.y>`. It pushes nothing. If your tool adds an
   attribution trailer to its commits, add it with `git commit --amend`.
3. **Open the PR.** Push the branch and open its PR, titled `Release v<x.y>`. The body says that it stamps
   v<x.y> and lists, one bullet each, what merged since the last tag (each entry and its PR), which
   consumers wait on the tag, and the steps left once it merges (below).
4. **Review, gate and merge it** like any PR (`cadence.md` §4, which `agent-cadence path cadence.md` prints):
   an independent review posting its `cadence-review: …` comment, then `agent-cadence run precheck.py --pr <n>`
   for the `cadence/precheck` status, then the cadence check, which merges it: `/cadence`, or the procedure
   `agent-cadence path procedures/cadence.md` prints, merging only through its step 5 line, run whole
   (`check_cadence.py --pr <n> --trailers …`, then `forge.py squash-message`, then `gh pr merge` with the
   `--subject` and `--body-file` that wrote). That line is the merge; this page gives no merge command of its
   own, since a bare `gh pr merge` writes none of the squash's trailers (`Review:`, `Precheck:`,
   `Agent-Model:`, `Merged-by:`; `cadence.md` §1.4, §4.2). Confirm it merged
   (`gh pr view <n> --json state,mergeCommit`).
5. **Tag it.** Once it has merged:
   `git fetch origin && git checkout --detach origin/main && ./release.sh --tag <x.y> && git push origin v<x.y>`.
   `--tag` checks that HEAD is `origin/main`, the tree is clean and every header names v<x.y>.
6. **Tell the consumers.** Mail both techleads that v<x.y> is tagged: agent-cadence's, whose vendor PR goes
   first, and ShiftLead's, whose sync PR follows it. Each mail names the tag and that order, so neither
   learns of the release only from the other.
7. **Close the board item** that asked for the release, if there is one. `board_edit.py` commits on the
   current HEAD and never pushes, and after step 5 the HEAD is detached at `origin/main`, so the close is
   landed by a PR of its own (`cadence.md` §4.5):
   `git fetch origin && git checkout -b close-v<x.y> origin/main`, then
   `agent-cadence run board_edit.py done --board docs/user_attention --id <id> --why "v<x.y> tagged"`,
   then push the branch and open its PR (`gh pr create --base main`) titled with the commit's fixed subject.
   Its review row passes with no comment because the title is `board_edit.py`'s fixed message (§4.6), but
   its ci row still needs the precheck: run `agent-cadence run precheck.py --pr <n>` for its
   `cadence/precheck` status, then merge it through the same step 5 line as step 4. The item is closed only
   once that PR has merged.

Past releases' PRs show the shape: v3.3 (#414), v3.4 (#438), v3.5 (#449).

## How a repo moves to 4.0

Each repo moves once, after agent-cadence's release that carries 4.0 and the home's builds that read both kinds of
repo, in a pull request of its own made by a session of that repo (ShiftLead's design §4.4b; `SPEC.md`, *Moving a
repo*). In it:

1. Bump the agent-cadence pin.
2. `agent-cadence run ledger.py migrate-body --moved-from <commit>`, the commit where the branch left the default
   branch.
3. In the ledger's `README.md`, declare `Ledgerboard: 4`, and a `Live ref: <repo>@promote/live` line where the repo
   has a `promote:` block. The board's `People:` and other lines are not copied by hand: step 5 moves them. A board
   with no `People:` line gains one first, in a pull request of its own that the person merges.
4. `agent-cadence run ledger.py migrate-body --board docs/user_attention`, which reads the board's `People:` and
   other lines without moving them (a repo with no board gives no `--board`). Where it says ids are wanting, take them and give each as
   `--id TD-n NONCE`. Read each entry it parted.
5. `agent-cadence run ledger.py take-board --board docs/user_attention`, with `--id` the same way and `--repo <name>`.
   Settle each item it lists (`SPEC.md` says how), closing one by hand with `--why "moved to TD-n"`, and run it again
   until it exits 0.
6. Read the diff: every item closed is on the entry its `Closed:` names, with nothing the person said lost.

Where the default branch has since changed what the move carries over, rebase, put the changed part back with
`take-board --put-back` (`SPEC.md`, *Moving a repo*), and run steps 4 and 5 again.

The pull request takes ordinary review, and its merge check refuses what `SPEC.md`, *The merge check of a moved
ledger*, names: among them a gate taken off, a board line or item left behind, and, by `moved_behind()`, a default
branch that has changed since the `Moved from:` commit.
