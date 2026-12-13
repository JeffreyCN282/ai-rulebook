<sub>[Toolbox](../README.md) › Safety</sub>

# scan-for-secrets

**Find likely secrets and private words before you push. It reports where and what kind, never the
matched text.**

## Why it exists

Two things went wrong on the way to this piece. First, a token pasted into a test fixture reached a
public branch; review missed it because the line looked like test data. Second, an agent asked to
"check the password variable is set" printed its length and first characters. That is information
about a secret, and it landed in a transcript that other tools kept. So this scan looks at every
line a push would publish, and its report is safe to paste anywhere: a path, a line number and a
kind. The value itself is never printed, shortened, masked or hashed.

## Usage

```text
python toolbox/components/scan-for-secrets.py --diff RANGE      [--words FILE] [--format jsonl|text]
python toolbox/components/scan-for-secrets.py --git-files       [--words FILE] [--format jsonl|text]
python toolbox/components/scan-for-secrets.py --history [REV...] [--words FILE] [--format jsonl|text]
python toolbox/components/scan-for-secrets.py PATH [PATH ...]   [--words FILE] [--format jsonl|text]
```

| Option | What it does |
|---|---|
| `--diff RANGE` | Only the lines a diff adds, numbered as in the new file. Before a push: `origin/main...HEAD`. |
| `--git-files` | Every file git tracks in the current folder. |
| `--history [REV ...]` | Every line any commit ever added, reachable from these revisions (all branches and tags when none are given), reported as `<commit>:<path>`. Before a repository's first push, or before making a private one public: a secret that a later commit deleted is still in the history. One `git log -p` stream: thousands of commits in seconds. |
| `PATH ...` | These files, and every file inside these folders (`.git` skipped). |
| `--words FILE` | Your private words list: one word or phrase per line, matched without regard to case. Blank lines and `#` lines are skipped. Keep it outside the repository and never commit it. |
| `--format` | `jsonl` (default): `{"path", "line", "kind"}` per finding. `text`: `path:line: kind`, plus a count on standard error. |

Give exactly one of `--diff`, `--git-files`, `--history` or paths.

## What it looks for

| Kind | Shape |
|---|---|
| GitHub token | The documented prefixes of GitHub's personal, OAuth, app and fine-grained tokens, followed by their length of random characters. |
| AWS access key id | The documented four-letter prefix and 16 capitals or digits. |
| private key block | The first line of a PEM private key (RSA, EC, OpenSSH, PGP and others). |
| Slack token | Slack's documented token prefixes. |
| Google API key | Google's documented key prefix and length. |
| Stripe live key | Stripe's live secret and restricted key prefixes. |
| AI provider API key | The `sk-` style keys several AI providers use, 32 characters or longer. |
| npm token | npm's documented prefix and length. |
| JSON web token | Three base64 parts, the first two starting like a JSON object. |
| password in a URL | A scheme, a user name, a colon, a password and an `@` before the host. |
| secret assigned in code | A word like password, secret, token or api key, assigned a quoted value of 8 or more characters without spaces. |
| path into a user folder | A Windows `Users` folder or a Unix `/home` or `/Users` folder with a real-looking name (placeholders such as `<user>`, `you`, `runner` or a test's `someone` are fine). |
| private word (list line N) | A word from your `--words` list. The report names the line of your list, not the word. |

A finding means "look at this line". It is not proof of a live secret, and a clean scan is not proof
of none: see Limits.

## Examples

Real output, on a demo file made for this page (its secrets are fake):

```text
$ python toolbox/components/scan-for-secrets.py demo/settings.txt --words demo/words.txt --format text
4 finding(s)
demo/settings.txt:2: password in a URL
demo/settings.txt:3: GitHub token
demo/settings.txt:4: path into a user folder
demo/settings.txt:5: private word (list line 2)
$ echo $?
1
```

```text
$ python toolbox/components/scan-for-secrets.py demo/settings.txt --words demo/words.txt
{"path": "demo/settings.txt", "line": 2, "kind": "password in a URL"}
{"path": "demo/settings.txt", "line": 3, "kind": "GitHub token"}
{"path": "demo/settings.txt", "line": 4, "kind": "path into a user folder"}
{"path": "demo/settings.txt", "line": 5, "kind": "private word (list line 2)"}
```

Before pushing this toolbox's own branch:

```text
$ python toolbox/components/scan-for-secrets.py --git-files --format text
nothing found (12 file(s), 2140 line(s) of text scanned)
```

## What it touches

- Reads: the files you name, or `git ls-files` and the files it lists, or `git diff`, or `git log -p`.
- Changes: nothing. Calls: `git` (only with `--git-files`, `--diff` or `--history`). No network.
- Never reads environment variables, and never prints any part of a match.

## Exit codes

`0` nothing found, `1` something found, `2` bad command line, `4` git failed or a file is unreadable.

## Limits

- It knows shapes, not secrets. A password with no telltale shape, in a variable with an unusual
  name, will pass. That is what the private words list is for: put the names, hosts and phrases you
  know must never appear.
- Binary files are skipped.
- With `--diff`, a secret that was already in the base is not reported (it is not new). Run
  `--git-files` once to clean up the present, and `--history` once for the past.
- `--history` leaves merge commits out: a line written only while resolving a merge conflict is not
  seen. Scan such a merge with `--diff <merge>^1..<merge>`.
- A secret split across two lines is not found.
