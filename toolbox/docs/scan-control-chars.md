<sub>[Toolbox](../README.md) › Safety</sub>

# scan-control-chars

**Find invisible characters that change what text means or how it shows: control characters,
bidirectional overrides, zero-width spaces, stray byte-order marks and broken UTF-8.**

## Why it exists

A brief for an agent was built by a script from a JSON file. One path in it, written with single
backslashes, turned `\f` into a form-feed character: the agent got a path that did not exist and
lost its run looking for it. Separately, the "Trojan Source" research showed that bidirectional
override characters can make code or a prompt read one way to a person and another way to a
machine. Prompts, briefs and scripts are exactly the files where both matter, so they get scanned
before they are used or pushed.

## Usage

```text
python toolbox/components/scan-control-chars.py --diff RANGE    [--format jsonl|text]
python toolbox/components/scan-control-chars.py --git-files     [--format jsonl|text]
python toolbox/components/scan-control-chars.py --history [REV...] [--format jsonl|text]
python toolbox/components/scan-control-chars.py PATH [PATH ...] [--format jsonl|text]
```

| Option | What it does |
|---|---|
| `--diff RANGE` | Only the lines a diff adds. Before a push: `origin/main...HEAD`. |
| `--git-files` | Every file git tracks in the current folder. |
| `--history [REV ...]` | Every line any commit ever added (all branches and tags by default), as `<commit>:<path>`. |
| `PATH ...` | These files, and every file inside these folders (`.git` skipped). |
| `--format` | `jsonl` (default): `{"path", "line", "column", "kind", "code"}`. `text`: `path:line:column: kind U+XXXX`. |

## What it reports

| Kind | Characters |
|---|---|
| control character | Every C0 control except tab, line feed and carriage return; DEL; every C1 control. |
| bidirectional control | U+202A to U+202E (embeddings and overrides), U+2066 to U+2069 (isolates). |
| zero-width character | U+200B zero-width space, U+2060 word joiner, U+180E. |
| byte-order mark inside the text | U+FEFF anywhere except the very start of a file. |
| bytes that are not UTF-8 | Bytes that could not be read as UTF-8. |

Not reported, on purpose: tab, line feed, carriage return, and the zero-width joiner and non-joiner
(emoji and scripts such as Persian and Hindi need them), and the left-to-right and right-to-left
marks (normal in Arabic and Hebrew text).

## Examples

Real output, on a demo brief made for this page, holding a right-to-left override and a form feed:

```text
$ python toolbox/components/scan-control-chars.py demo/brief.md --format text
3 finding(s)
demo/brief.md:2:5: bidirectional control U+202E
demo/brief.md:2:11: bidirectional control U+202C
demo/brief.md:3:9: control character U+000C
```

The whole branch of this toolbox, before its push:

```text
$ python toolbox/components/scan-control-chars.py --git-files --format text
nothing found (12 file(s), 2140 line(s) of text scanned)
```

## What it touches

- Reads: the files you name, or `git ls-files` and the files it lists, or `git diff`.
- Changes: nothing. Calls: `git` (only with `--git-files`, `--diff` or `--history`). No network.
- It prints the code point, never the surrounding text.

## Exit codes

`0` nothing found, `1` something found, `2` bad command line, `4` git failed or a file is unreadable.

## Limits

- Binary files are skipped.
- Look-alike letters (a Cyrillic "а" in place of a Latin "a") are visible characters and are not
  reported.
