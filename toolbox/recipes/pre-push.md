<sub>[Toolbox](../README.md) › Recipes</sub>

# pre-push

**Before a push, scan the lines the branch adds for secrets, private words and invisible
characters. Read-only; exit 0 clean, 1 found, 2 usage or tool error. `--then-push REMOTE REF`
pushes only when the scan was clean. `--first-push` scans the whole history instead, before a
repository's first push or before a private one goes public.**

## Why it exists

An agent writing a public page pasted an example from its own working notes, with a local folder
path and a private project name still in it, and pushed. It was visible in the diff and needed no
model to find: a pattern scan of the added lines would have stopped the push. Invisible characters
are the same kind of problem, made worse: a review can't see them at all, so only a scan finds them. This recipe is that scan, run on what the branch adds and nothing else, so old lines on the
base branch don't drown the new ones.

## What it runs

1. [scan-for-secrets](../docs/scan-for-secrets.md) `--diff RANGE`: tokens, keys, private key
   blocks, passwords in URLs, secrets assigned in code, home-folder paths with a real user name, and
   the words of your own private list (`WORDS`).
2. [scan-control-chars](../docs/scan-control-chars.md) `--diff RANGE`: control characters,
   direction overrides, zero-width characters, a stray byte-order mark, the replacement character.

Both always run, so one push shows every finding. Findings name the file, the line and the kind of
match; never the matched text.

## Usage

```text
recipes/pre-push.sh                                  what HEAD adds over origin/main
recipes/pre-push.sh --base upstream/develop --fetch  fetch the base first, then scan
recipes/pre-push.sh origin/develop...HEAD            an explicit range
WORDS=private-words.txt recipes/pre-push.sh          your private words list too
recipes/pre-push.sh --then-push origin my-branch     scan, then push only if clean
recipes/pre-push.sh --first-push                     before the FIRST push, or going public: all history
```

| Setting | What it does |
|---|---|
| `--base REF` | The base (default `origin/main`). The range is `merge-base(REF, HEAD)..HEAD`: what the branch adds over the newest base commit it contains, so a branch that merged its base in is judged on its own lines only. The recipe prints the range. |
| `--fetch` | Fetch the base first. If HEAD merged in commits the base does not have, the recipe says so: a stale base would make the base's own lines look like the branch's. |
| `--first-push` | Scan every line any commit ever added, on every branch and tag, instead of a range ([scan-for-secrets](../docs/scan-for-secrets.md) `--history`). Use it once before a repository's first push to a new host, and before a private repository is made public: a secret a later commit deleted is still in every clone. Takes no range and no `--fetch`. |
| `RANGE` | A git range with `..` in it, instead of `--base`. Other arguments are ignored, so the recipe works as a git hook, where git passes the remote's name and URL. |
| `WORDS` | A file of words that must never be pushed. A missing file is a one-line error and exit 2, never "nothing found". A finding names the list's line number, not the word. |
| `--then-push REMOTE REF...` | After a clean scan, `git push REMOTE REF...`; nothing is pushed otherwise. Use this (or `pre-push.sh && git push`), never `pre-push.sh; git push`: with `;` a finding does not stop the push. |

As a git hook, so every push runs it:

```text
$ printf '#!/bin/sh\nexec /path/to/toolbox/recipes/pre-push.sh\n' > .git/hooks/pre-push
$ chmod +x .git/hooks/pre-push
```

## Walkthrough

On this toolbox's own branch, before its push (a real run):

```text
$ WORDS=private-words.txt recipes/pre-push.sh --then-push origin toolbox-batch4
pre-push: scanning <fork>..HEAD: what HEAD adds over origin/main (N commit(s))
nothing found (F file(s), L line(s) added scanned)
nothing found (F file(s), L line(s) added scanned)
pre-push: clean; git push origin toolbox-batch4
```

In a temporary repository, a branch adding a word with a zero-width space inside:

```text
$ recipes/pre-push.sh
pre-push: scanning 1a2b3c..HEAD: what HEAD adds over origin/main (1 commit(s))
nothing found (1 file(s), 1 line(s) added scanned)
b.txt:1:5: zero-width character U+200B
1 finding(s) (1 file(s), 1 line(s) added scanned)
pre-push: something was found in 1a2b3c..HEAD; nothing was pushed.
$ echo $?
1
```

The output says where to look, never what the secret is, so it is safe to paste into a log or a
report. Fix the lines, amend or add a commit, and run it again.

## What it touches

- Reads: `git diff -U0 RANGE` (only the added lines), and the `WORDS` file.
- Changes: nothing, unless `--then-push` (a push after a clean scan) or `--fetch` (the base's
  remote-tracking branch). Calls: `git`. Network only for `--fetch` and `--then-push`.

## Exit codes

`0` nothing found (and pushed, with `--then-push`); `1` something found, nothing pushed; `2` bad
command line or a tool error (a scanner or git failed, the `WORDS` file is missing, the push failed).

## Limits

- Patterns find known shapes. A secret with no recognisable shape (a plain random word used as a
  password) is not found; keep secrets out of the working tree in the first place.
- It reads added lines only. A secret already on the base branch is not reported; scan the whole
  tree once with `scan-for-secrets --git-files`, and the whole history once with `--first-push`.
- `--first-push` leaves merge commits out: a line written only while resolving a merge conflict is
  not seen. Scan such a merge with `RANGE` set to `<merge>^1..<merge>`.
- A finding in a line you must keep (a test's fake token) is still a finding. Change the fake so it
  doesn't have a real token's shape, rather than teaching the scanner exceptions.
