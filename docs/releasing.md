# Cutting a release

A format change reaches the two consumers only through a release (AGENTS.md: a PR here, then a release,
then each consumer's vendor PR — agent-cadence first, then ShiftLead's sync). This page gives the steps
from a merged change to a pushed tag.

## Who cuts one

The person, or a watch session running on the person's standing go. A watch session watches this repo's
PRs, board and inbox and merges within the person's own merge line (their cadence layer's §4.11). A build
session that has been handed one entry (a grinder) does not cut a release. A board item that says a
release can only be cut by the person is wrong when a watch session holds that standing go.

## The steps

1. **What goes out.** List what changed since the last tag:
   `git fetch origin && git log v<prev>..origin/main -- ledgerboard SPEC.md fixtures`
   (`git tag --sort=-creatordate | head -1` gives `<prev>`).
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
