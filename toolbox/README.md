# Toolbox

Small, plain scripts for the mechanical parts of agent work: sizing a change, waiting for CI,
merging at a pinned commit, scanning for secrets. A script does these the same way every time, in a
second, and costs no model reading. Each one is short enough to read before you run it. Read this
page once and you know everything the toolbox holds.

## Three kinds of pieces

They fit together like bricks: small ones make bigger ones.

- **Components** ([components/](components/)) do one job each, in one Python file: look up a pull
  request's head, wait for CI on one commit, merge at one commit. They are the bricks.
- **Recipes** ([recipes/](recipes/)) are short `sh` scripts that chain components for one job that
  takes seconds or minutes: "merge this pull request at the reviewed commit, once CI is green".
- **Flows** ([flows/](flows/)) are whole processes that wait, keep state in files and can run for
  hours: a merge queue, a merge train, a stack of pull requests, a watch on the main branch. They are
  built from recipes and components, log one JSON line per event, and can be paused or stopped
  without losing their place.

Two rules hold for all of them:

- **Dry run unless `--apply`.** Anything that changes state (merges, comments, cancels, approves,
  pushes, writes files, takes locks) prints exactly what it would do, and acts only with `--apply`.
- **JSON Lines between pieces.** One JSON object per line on standard output, read by the next piece
  on standard input. Add `--format text` to the last piece for a human summary.

```text
python toolbox/components/ci-runs-for-commit.py <sha> | python toolbox/components/ci-verdict.py --format text
python toolbox/components/pr-files.py 123 | python toolbox/components/files-by-kind.py --format text
```

Beside the three kinds sits one small **agent** ([agent/](agent/)): [mini-agent](agent/README.md)
hands a task to any model you give it (a free or cheap one through OpenRouter, or any
OpenAI-compatible endpoint), with tools that cannot leave one folder, and can take on any role of the
rulebook. **Saving tokens:** it takes the mechanical, repetitive or bulk work off an expensive main
agent. The two rules above do not fit it: running it is the action, and its output is the model's
answer in plain text. Its writes, programs and web reads are off unless you allow them, and it is the
one piece that talks to a network service other than `git` and `gh` (see the promise below).

## The promise

Every piece here keeps these rules. If one doesn't, that is a bug.

1. **Plain code.** One file per piece, plus a small shared [components/lib/](components/lib/) of
   helpers. Python 3.9 or newer, standard library only. No pip, no downloads, no minified or
   generated code, no `eval` or `exec`, no `shell=True`, no encoded blobs. Recipes are short POSIX
   `sh` files. The agent is the one program in several files (one job each, in
   [agent/](agent/)).
2. **Read-only by default.** See above. Each piece's `--help` and its doc say what `--apply` does.
3. **Network only through `git` and `gh`.** Never raw HTTP, never telemetry. Each doc says what the
   piece calls. One exception, by design: [mini-agent](agent/README.md) sends its requests to the
   one model API you name with `--base-url` and, only with `--allow-fetch`, reads the public pages
   its model asks for.
4. **No secrets out.** No piece reads, prints or logs secrets or environment variables. The secret
   scanner reports file, line and the kind of match, never the value. The agent reads one secret,
   its API key, only to put it in the request's Authorization header, and never prints it.
5. **Readable.** Each piece has a docstring (what, why, usage, examples, what it touches), comments
   on every step that isn't obvious, short functions, clear names and a working `--help`. The
   `--help` text is the canonical doc; the pages in [docs/](docs/) add real output.
6. **Tested.** Each piece has tests in [tests/](tests/): `unittest`, no network, `gh` faked, `git`
   only on temporary local repositories.

## Start here

- **`python -I toolbox/tb.py list`**: every component, recipe and flow with one line on what it
  does (`list merge --usage` adds their commands); `tb.py help NAME` shows a piece's whole help;
  `tb.py NAME ...` runs it.

- **[pr-shape](recipes/pr-shape.md)**: before reviewing, see how much of a change is code to read
  line by line. `toolbox/recipes/pr-shape.sh 123`
- **[merge-pinned](recipes/merge-pinned.md)**: merge one pull request at the reviewed commit, after
  CI is green on that commit, with its "Verified:" stamp. Dry run by default.
- **[pre-push](recipes/pre-push.md)**: before pushing, scan what the branch adds for secrets,
  private words and invisible characters, and push only when clean.
  `toolbox/recipes/pre-push.sh --then-push origin my-branch`

- **Learning from outcomes**: [outcome-log](docs/outcome-log.md) records what became of every merge
  (reverted, fixed again, reported, main red); [daily-numbers](docs/daily-numbers.md) turns it into a
  ten-line table for a daily look; the [risk-replay](recipes/risk-replay.md) recipe shows how a risk
  policy ([risk-tier](docs/risk-tier.md)) would have split the same merges before it is switched on.

`--repo OWNER/NAME` picks the GitHub repository; without it, `gh` uses the one the current folder
belongs to. Every piece has `--help`.

## Components

In [components/](components/); each links to its page in [docs/](docs/). "Changes" is what a piece
does with `--apply`; "read-only" pieces change nothing at all.

| Component | What it does | Inputs | Outputs | Changes |
|---|---|---|---|---|
| [pr-files](docs/pr-files.md) | The files a pull request (or a git range) changes, with lines added and deleted. | a PR number, or `--git RANGE` | one record per file | read-only |
| [files-by-kind](docs/files-by-kind.md) | Sorts changed files by kind (code, tests, CI, translations, generated, ...) and the check each needs. | file records (stdin) | records with a kind; text: a summary | read-only |
| [pr-head](docs/pr-head.md) | The facts a merge depends on: state, draft, head, base, mergeable. | PR numbers, or records | one record per PR | read-only |
| [pr-retarget](docs/pr-retarget.md) | Points a pull request at another base branch, optionally only if it is still on the one you expect. | a PR number, `--base` | one record | `--apply`: changes the base |
| [heads-moved](docs/heads-moved.md) | Which pull requests are no longer at the commit that was reviewed? | pins: `NUMBER SHA` lines | one record per pin, `moved` | read-only |
| [pr-wait-state](docs/pr-wait-state.md) | Waits until a pull request is merged, closed, or no longer open. | a PR number, `--until` | one record with the final state (nothing when it times out) | read-only |
| [issues-since](docs/issues-since.md) | Every issue and pull request opened after a number, oldest first, never a search. | `--after N` | one record per item | read-only |
| [ci-runs-for-commit](docs/ci-runs-for-commit.md) | The GitHub Actions runs of one commit, the latest of each workflow. | a commit SHA | run records | read-only |
| [ci-verdict](docs/ci-verdict.md) | Green, red, pending or none, with allowed failures and their reasons. | run records (stdin) | one verdict record | read-only |
| [ci-wait](docs/ci-wait.md) | Waits until a commit's CI is decided; green only when seen twice. | a commit SHA | the verdict | read-only |
| [ci-first-red](docs/ci-first-red.md) | Is a branch's CI red, since which run, and which pull request merged just before it? | `--branch` | one record per workflow | read-only |
| [workflow-health](docs/workflow-health.md) | The latest finished run of each workflow on the default branch: red, too old, or green without a job it exists for (a release run that skipped its signing). | `--events`, `--max-age`, `--expect-jobs` | one record per workflow (its problems); text: a line each | read-only |
| [ci-failed-jobs](docs/ci-failed-jobs.md) | The jobs that failed, and the steps they failed in. | run records, or `--run ID` | job records | read-only |
| [ci-log-errors](docs/ci-log-errors.md) | The error lines of a job's log, without the rest. | job records, or `--job ID` | jobs with their error lines, each with its location (`path:line:col`) and the lines under it (`-->`, `|` excerpt, trimmed) | read-only |
| [ci-is-infra](docs/ci-is-infra.md) | Does a failure look like a broken runner or network, or like a real failure? | jobs with error lines (stdin) | jobs with a verdict | read-only |
| [ci-rerun-once](docs/ci-rerun-once.md) | Reruns a run's failed jobs, only if it was never rerun before. | `--run ID`, or records | a text line per run: `refused, why` / `would rerun` / `failed jobs rerun` | `--apply`: reruns |
| [ci-job-times](docs/ci-job-times.md) | Where a run's time goes, job by job and step by step. | `--run ID` or `--workflow NAME` | job and step times | read-only |
| [ci-queue](docs/ci-queue.md) | Every run of a repository that has not finished. | the repository | run records | read-only |
| [ci-stale-runs](docs/ci-stale-runs.md) | Picks the unfinished pull request runs nobody needs any more. | run records (stdin) | the stale ones | read-only |
| [ci-cancel](docs/ci-cancel.md) | Cancels the runs it is given. | run records, or `--run ID` | a text line per run (`cancelled` / `would cancel` / `skipped`), then a count or `nothing to cancel` | `--apply`: cancels |
| [ci-approve-for-commit](docs/ci-approve-for-commit.md) | Approves the runs waiting for approval on exactly one commit. | a commit SHA | a text line per run: `approved` / `would approve` (that commit), `left alone` (another commit); or `nothing waits for approval` | `--apply`: approves |
| [merge-at-commit](docs/merge-at-commit.md) | Merges a pull request only at the exact commit that was reviewed. | a PR number, `--sha` | one record (refused / dry run / merged), and a line for people on standard error | `--apply`: merges |
| [comment-stamp](docs/comment-stamp.md) | Posts a "Verified: / Not verified:" stamp, after scanning it. | a PR number, `--stamp FILE` | the stamp text it would post (dry run), `stamp posted`, or `stamp refused: why` | `--apply`: comments |
| [stamp-from-pr-body](docs/stamp-from-pr-body.md) | Drafts a stamp from a pull request's own "Verified:" lines. | a PR number | stamp text | read-only |
| [train-build](docs/train-build.md) | Builds one branch from several pull requests' heads; leaves out conflicts. | `NUMBER[@SHA]...`, `--branch` | one record per PR, then the train | `--apply`: pushes the train branch |
| [train-holds](docs/train-holds.md) | From a train's record, the pull requests that may be merged on its strength. | the train record | one record per mergeable PR | read-only |
| [queue-next](docs/queue-next.md) | The next entry of a merge queue file not yet marked done (or all of them). | queue and done files | `{number, head}` | read-only |
| [close-superseded](docs/close-superseded.md) | Closes a pull request once the one that replaced it is merged. | `NEW:OLD` pairs | a text line per pair: closed, would close, or left open and why | `--apply`: closes, comments |
| [merge-commit-is-clean](docs/merge-commit-is-clean.md) | Is a merge commit exactly git's own merge of its parents? | a commit | one record | read-only |
| [pr-sync](docs/pr-sync.md) | Merges the main branch into a pull request's branch in a worktree; keeps both sides only in append-only files, refuses other conflicts. | `--worktree DIR`, `--base` | one record (`action`: up-to-date, would-merge, merged, refused with a reason) | `--apply`: a merge commit in the worktree |
| [regenerate-after-merge](docs/regenerate-after-merge.md) | Runs a project's own generators after a merge, only when they are the base branch's copy, and stages what they wrote. | `--worktree DIR`, a config | one record per generator | `--apply`: runs them, stages files |
| [keep-both-sides](docs/keep-both-sides.md) | Resolves conflicts in append-only files (changelogs, roadmaps) by keeping both sides. | files with conflict markers | a line per file: resolved (counts), no conflict, or refused and why (not append-only, or its format changed on one side) | `--apply`: writes the files |
| [check-in-tree](docs/check-in-tree.md) | Runs a project's own check on a commit, in a temporary worktree, with the base branch's copy of the check. | a commit, a command or config | one record | a temporary worktree (removed) |
| [lockfile-changes](docs/lockfile-changes.md) | What moved in the lock files between two commits, package by package; a changelog line. | two commits | one record per package, or a line | read-only |
| [scan-for-secrets](docs/scan-for-secrets.md) | Finds likely secrets and private words; never prints them. | files, `--git-files` or `--diff RANGE` | one record per finding; always a summary line on standard error (`nothing found (N file(s), M line(s) ... scanned)`) | read-only |
| [scan-control-chars](docs/scan-control-chars.md) | Finds invisible characters that change what text means or how it shows. | files, `--git-files` or `--diff RANGE` | one record per finding; always a summary line on standard error (`nothing found (N file(s), M line(s) ... scanned)`) | read-only |
| [comment-lure-scan](docs/comment-lure-scan.md) | Flags comments that ask readers to paste and run a download-and-run command; reports only. | `--issue N`, `--since TIME` or `--file` | one record per flagged comment | read-only |
| [lock-take](docs/lock-take.md) | Takes a named lock that agents and scripts on one machine share. | a lock name | the lock's id (`--format text`) or one record | `--apply`: the lock folder |
| [lock-release](docs/lock-take.md#lock-release) | Gives a lock back; needs the holder's id. | a lock name, `--id` | a text line: released, would release, or refused and why | `--apply`: the lock folder |
| [lock-status](docs/lock-take.md#lock-status) | Who holds which lock, since when, and why. | a lock name (optional) | one record per lock | read-only |
| [review-checks](docs/review-checks.md) | The review checks a change triggers, from a REVIEW.md-style file as the default branch has it, as a checklist. | file records (stdin), a path-to-section map | one record per section; text: a checklist | read-only |
| [pr-description-gate](docs/pr-description-gate.md) | Does a description hold the required lines, an image when listed paths change, allowed issue keywords only? | a PR number or `--body-file`, a config | one record with the problems | read-only |
| [claims-list](docs/claims-list.md) | A description's claims as a numbered checklist with PASS / FAIL / NOT CHECKED slots. | a PR number or `--body-file` | one record per claim; text: the checklist | read-only |
| [claims-check](docs/claims-check.md) | Is a filled claims checklist complete (each FAIL or NOT CHECKED with a reason)? Then the stamp. | the checklist file | one record; `--format stamp`: a stamp | read-only |
| [comment-post](docs/comment-post.md) | Posts a comment from a file, after scanning it. | a PR or issue number, `--body FILE` | the comment text it would post (dry run), `comment posted`, or `comment refused: why` | `--apply`: comments |
| [pr-push-fixes](docs/pr-push-fixes.md) | Pushes a maintainer's fix commits onto a contributor's branch, only when they allow edits, never forced. | a PR number, `--worktree DIR` | one record | `--apply`: pushes |
| [append-only-format-migration](docs/append-only-format-migration.md) | Moves a pull request's own entries of an old shared file (a changelog) into one file each; keeps the base's old file. | `--worktree DIR`, `--number`, a config | one record per entry, a summary | `--apply`: writes and stages files |
| [carry-over](docs/carry-over.md) | Is a pull request's own change the same after a sync with main? Then its verification carries over to the new head; any difference: re-check. | two heads, `--base` | one record (`same`, `verdict`, what differs) | read-only |
| [risk-tier](docs/risk-tier.md) | How much checking a change needs: high or low risk from a project's own list (in words and path/content rules); an outside author is high; an optional model call for what rules can't decide, else "undecided". | PR numbers, `--git RANGE` or records, a config | one record per change (tier, reasons, rule hit); `--format summary`: the split | read-only |
| [outcome-log](docs/outcome-log.md) | What became of each merged pull request: reverted, a follow-up fix, a bug linked, main turned red, or clean; the row or brief that made it. Backfill and keep up. | `--since`, `--until` | one record per merged PR, or `--update FILE` | `--update`: the log file |
| [daily-numbers](docs/daily-numbers.md) | From the outcome log: merges, reverts per 100, follow-up fixes, open-to-merge median and p90, main red time, per row, each urgent merge: a ten-line table. | the outcome log, optional line log | one record; text: a table | read-only |
| [catalog-diff](docs/catalog-diff.md) | New untranslated texts per language, and changed protected rows, between a commit and the worktree. | `--worktree DIR`, a config | one record per catalog | read-only |

## Recipes

In [recipes/](recipes/), each with a walkthrough. Run them with `sh`; they take their options as
arguments and `REPO=owner/name`-style settings.

| Recipe | What it does | Inputs | Outputs | Changes |
|---|---|---|---|---|
| [pr-shape](recipes/pr-shape.md) | Sizes a change by kind of file, before anyone reads it. | a PR number or `--git RANGE` | a text summary | read-only |
| [pr-intake-check](recipes/pr-intake-check.md) | For one pull request: its shape, whether its head moved, CI runs waiting for approval (dry run), the CI verdict. | a PR number and the reviewed SHA | text, step by step | read-only |
| [merge-pinned](recipes/merge-pinned.md) | Merges one pull request at the reviewed commit, after CI is green on it, and posts its stamp. | a PR number, a SHA, a stamp file | text, step by step | `--apply`: merges, comments |
| [cancel-stale](recipes/cancel-stale.md) | Cancels the unfinished CI runs nobody needs any more. | the repository | the runs, then what was cancelled | `--apply`: cancels |
| [ci-triage](recipes/ci-triage.md) | Why is CI red: the verdict, each failed job's error lines with where they point (`--> path:line:col` and the code under it), infrastructure or real. | a commit SHA | text | read-only |
| [ci-clog-clear](recipes/ci-clog-clear.md) | How clogged the runners are (queued, running), the runs of merged or closed pull requests and of replaced heads, cancelled with `--apply`; never the main branch. | the repository | counts, then what it cancels | `--apply`: cancels |
| [dependency-bump-intake](recipes/dependency-bump-intake.md) | For a dependency bump: everything that moved in its lock files, your platform check on its head, a changelog line. | a PR number, a check config | text, step by step | a temporary worktree (removed) |
| [pre-push](recipes/pre-push.md) | Scans what a branch adds over its base for secrets, private words and invisible characters; with `--then-push`, pushes only when clean. | `--base REF` (default `origin/main`), `--fetch`, or a git range; `--then-push REMOTE REF` | the range it scanned, findings, one summary line per scanner; exit 0 clean, 1 found, 2 usage or tool error | read-only; `--then-push`: pushes when clean |
| [checks-before-coding](recipes/checks-before-coding.md) | The review checks a task will trigger, from the paths or globs it will touch, before any code: the brief's `{REVIEW_CHECKS}`. | paths or globs, a review-checks map | a Markdown checklist | read-only |
| [risk-replay](recipes/risk-replay.md) | Risk tiers over the pull requests merged lately: the split, each high one with its reasons, bad outcomes per tier. | an outcome log or `--since`, a risk config | a text summary | read-only |
| [fix-and-merge](recipes/fix-and-merge.md) | Pushes a maintainer's fixes onto a contributor's branch (if allowed), comments what changed and why, queues it for the merge line. | a PR number, a worktree, a comment file, the queue file | text, step by step | `--apply`: pushes, comments, the queue file |

## Flows

In [flows/](flows/), each a Python driver with its page beside it. They log one JSON line per event
(`--log FILE` keeps a copy) and keep their state in files you can read and edit.

| Flow | What it does | Inputs | Outputs | Changes |
|---|---|---|---|---|
| [merge-line](flows/merge-line.md) | A merge queue: one merge at a time through merge-pinned, a hold file that ends it and frees its lock, an exit when idle; with `--sync`, brings each pull request up to date with main first. With `--config`, a whole project's line from one config: stacks wait for the one below, sync hooks, a merged-tree check before any push, code conflicts left for a human, a verification carried over a sync only when the pull request's own change is unchanged, no sync or merge while main is red, an urgent lane with logged exceptions, each entry's risk tier, a head that moved while CI ran logged as `superseded` (never `FAIL`) and checked again by carry-over, and commands (`plan`, `run`, `rehearse`, `list`, `add`, `remove`, `top`, `move`, `pin`, `status`, `pause`, `resume`, `stop`). | queue, done and stamp files and a sync config, or one line config | one event per line; with `--config`, also a log of words (`MERGED`, `CONFLICT`, `RED`, ...) | `--apply` / `run --apply`: merges, comments, the lock, the queue or done file; sync commits pushed |
| [merge-train](flows/merge-train.md) | Holds the merge line, builds a train, runs an optional pre-check in the train's tree, one CI run, merges each car at its head; a car GitHub then refuses only for append-only conflicts is synced, proved unchanged and merged at its new head; keeps the hold for a person when a step fails. | PR numbers or the line's queue, stamps | one event per line, the train record | `--apply`: the hold and lock, the train branch, merges, comments |
| [nightly-sweep](flows/nightly-sweep.md) | Everything new since the last handled number, lure comments, reviewed pull requests whose heads moved, and (`--workflow-health`) the default branch's workflows that need a look, in a dated report. | a state file, pins (optional) | events; a Markdown report | `--apply`: writes the report and the state |
| [outside-pr-intake](flows/outside-pr-intake.md) | A contributor's pull request: its shape, the review checks it triggers (from the default branch), the pinned head; after the review, CI approved for that commit only, the verdict, a stamp draft. Never merges. | a PR number, a checks map; later `--approve-reviewed SHA` | events; a checklist, the pinned head, a stamp draft | `--apply`: those files; approves CI runs of the reviewed commit |
| [translation-catalog-sync](flows/translation-catalog-sync.md) | After a merge: regenerates the catalogs with the base's own generator, lists new untranslated texts per language, puts back catalogs whose protected rows changed. | a worktree, a config | one event per line | `--apply`: runs generators, stages catalogs, restores protected ones |
| [stacked-merge](flows/stacked-merge.md) | Merges a stack of pull requests bottom first at their pinned heads; each next one gets a merge commit of main plus its own change, never a force-push. | `NUMBER@SHA ...`, stamps | one event per line | `--apply`: the lock, merges, retargets, pushes, comments |
| [main-red](flows/main-red.md) | When the main branch's CI is red: the first red run, the pull request before it, the failing jobs and their errors; holds the merge line. | the merge line's hold file | events | `--apply`: the hold file only |
| [infra-rerun](flows/infra-rerun.md) | Reruns a failed run once, only when every failed job looks like infrastructure, and writes it down; a real failure is never rerun. | `--run ID` or `--sha` | events; the rerun log | `--apply`: reruns, the log |
| [flaky-test-hunt](flows/flaky-test-hunt.md) | Runs one test command many times and measures its failure rate, keeping each failing run's output. | a command, `--runs` or `--time-limit` | events; a JSON Lines file | `--apply`: runs it, the file |

## Agent

In [agent/](agent/): the program (`agent.py` and one small file per part, no `lib/`, so the folder
can be copied as it is) and its page, [agent/README.md](agent/README.md): what it is, when to use it
and when not. It has its own exit codes, listed there.

| Agent | What it does | Inputs | Outputs | Changes |
|---|---|---|---|---|
| [mini-agent](agent/README.md) | Runs a task or a rulebook role with any model behind an OpenAI-compatible chat API (OpenRouter by default), with tools confined to one folder: list, read and search; only when allowed, write and edit files, run named programs without a shell, read public web pages. Its swarm mode (`swarm.py`, off by default) runs a few such agents on one task, on one shared board, with evidence-checked posts and a coordinator who can write in. | `--model`, a key file or variable, a task or `--role`, `--workspace` | the model's answer; a summary line on standard error | only with `--allow-write`: files in the workspace; the `--transcript` file |

## Exit codes

The same everywhere:

| Code | Meaning |
|---|---|
| `0` | Done; yes; green; nothing found. |
| `1` | No: a check failed, something was found, a refusal. |
| `2` | Bad command line. |
| `3` | Not yet: still pending, or the time ran out. |
| `4` | Failed: `gh` or `git` returned an error, or the input was bad. |

## Running the tests

From the repository's root, with any Python 3.9 or newer:

```text
python -I -m unittest discover -s toolbox/tests -v
```

The tests need no network and no GitHub account: `gh` is replaced by recorded answers, and `git`
runs only on temporary repositories the tests create and delete. `test_index.py` checks that the
three tables above list exactly what is in the three folders, and that every link here works.

## Adding a piece

Copy the shape of a small component ([pr-head](components/pr-head.py) is a good start): a docstring
with what, why, usage, reads, changes, calls and exit codes; `lib/common.py` for `gh` calls and
records; a doc in [docs/](docs/) with real output; tests in [tests/](tests/); and a row in the table
above. Keep it to one job. If two jobs share a pipe, they are two components and a recipe; if the
job waits for hours and keeps state, it is a flow (see `lib/flow.py` for the event log, the hold
file and the clock the flows share).
