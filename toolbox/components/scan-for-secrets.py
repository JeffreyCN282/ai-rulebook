#!/usr/bin/env python3
"""scan-for-secrets: find likely secrets and private words before you push. Never prints them.

What it does
  Reads lines (from files, from every tracked file, only the lines a diff adds, or every line any
  commit ever added) and reports each
  line that looks like it holds a secret: an access token of a known shape, a private key block, a
  password inside a URL, a password or key assigned in code, a JSON web token, or a path into a
  person's own user folder. With --words, it also reports any word from your own private list (names,
  hostnames, client names) that must never be published.

Why
  A token pasted into a test, a home-folder path in a log, or a client's name in an example are easy
  to miss in review and impossible to take back once pushed. A mechanical scan right before each
  push is cheap.

What it prints
  Where and what kind, never the matched text: {"path": ..., "line": 12, "kind": "GitHub token"}.
  For a private word, the kind names the line of your list it came from, not the word.
  The report can go into logs, tickets and agent transcripts without leaking anything.
  Then always one summary line on standard error, also when clean:
  "nothing found (12 file(s), 340 line(s) added scanned)" or "2 finding(s) (...)".

Usage
  scan-for-secrets.py --diff origin/main...HEAD        the lines this branch adds (before a push)
  scan-for-secrets.py --git-files --words ~/private-words.txt
  scan-for-secrets.py --history --words ~/private-words.txt   before a repository's FIRST push: every
                                                              commit, also what later commits deleted
  scan-for-secrets.py docs/ notes.md --format text

The private words file: one word or phrase per line, matched without regard to case; blank lines
and lines starting with # are ignored. Keep it outside the repository, and never commit it.

Reads: the files you name, or `git ls-files` / `git diff` in the current folder. Changes nothing.
Calls: git (only with --git-files or --diff). No network.
Exit codes: 0 nothing found, 1 something found, 2 bad command line, 4 git failed or a file (the words
file too) is unreadable: then nothing was scanned.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # find lib/ even under `python -I`
from lib import common, textlines  # noqa: E402

# Each kind of secret, and the shape it has. The shapes are the public, documented formats of
# each provider's keys; a match means "look at this line", not proof of a live secret.
SECRET_SHAPES = [
    ("GitHub token", re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{40,})")),
    ("AWS access key id", re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("private key block", re.compile(r"-----BEGIN ([A-Z]+ )?PRIVATE KEY( BLOCK)?-----")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}")),
    ("Stripe live key", re.compile(r"\b[sr]k_live_[0-9A-Za-z]{20,}")),
    ("AI provider API key", re.compile(r"\bsk-(ant-|proj-)?[A-Za-z0-9_\-]{32,}")),
    ("npm token", re.compile(r"\bnpm_[A-Za-z0-9]{36}\b")),
    ("JSON web token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    # A scheme, "://", a user name, ":", a password, then "@" and the host. Neither part holds "/".
    ("password in a URL", re.compile(r"\b[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@]{3,}@")),
    # password = "longer than eight characters", in most languages and config formats.
    ("secret assigned in code", re.compile(
        r"(?i)\b(password|passwd|secret|token|api[_-]?key)\b[\"']?\s*[:=]\s*[\"'][^\"'\s]{8,}[\"']")),
]

# A path into one person's user folder: it names them and their machine layout.
USER_FOLDER = re.compile(r"(?i)\b[a-z]:[\\/]+users[\\/]+([^\\/\s\"'`]+)|(?:^|[\s\"'`(=])/(?:home|Users)/([^/\s\"'`]+)")
# Names that stand for "any user" in documentation and tests, so a path with them is not personal.
# "someone" and the like come from real tests ("C:\Users\someone\Downloads"); a real first name is
# never on this list, so a path with one is still reported.
PLACEHOLDER_USERS = {"name", "you", "user", "username", "me", "public", "default", "runner",
                     "someone", "somebody", "example", "test", "tester", "demo",
                     "<user>", "<name>", "$user", "%username%", "...", "*"}


def load_private_words(path):
    """The private words file as (list line number, lowercase word) pairs."""
    words = []
    try:
        with open(path, encoding="utf-8") as handle:
            for number, line in enumerate(handle, start=1):
                word = line.strip()
                if word and not word.startswith("#"):
                    words.append((number, word.lower()))
    except OSError as error:   # a missing list must stop the scan: "nothing found" would be a lie
        raise common.ToolError(f"the private words file {path} could not be read ({error.strerror})")
    return words


def kinds_in_line(text, private_words):
    """Every kind of secret found in one line of text (the text itself is never returned)."""
    kinds = [kind for kind, shape in SECRET_SHAPES if shape.search(text)]
    for match in USER_FOLDER.finditer(text):
        name = (match.group(1) or match.group(2) or "").lower()
        if name not in PLACEHOLDER_USERS:
            kinds.append("path into a user folder")
            break
    lowered = text.lower()
    kinds += [f"private word (list line {number})" for number, word in private_words if word in lowered]
    return kinds


def main():
    parser = common.new_parser(__doc__)
    textlines.add_input_options(parser)
    parser.add_argument("--words", metavar="FILE", help="your private words list (never commit it)")
    common.add_format_option(parser)
    args = parser.parse_args()
    private_words = load_private_words(args.words) if args.words else []
    found, tally = 0, textlines.Tally()
    for path, number, text in tally.count(textlines.chosen_lines(args)):
        for kind in kinds_in_line(text, private_words):
            found += 1
            report = {"path": path.replace(os.sep, "/"), "line": number, "kind": kind}
            if args.format == "text":
                print(f"{report['path']}:{number}: {kind}")
            else:
                common.write_record(report)
    # Always one summary line on standard error, in both formats: a clean scan that prints nothing
    # reads like a crash. Standard output stays the findings only, for pipes.
    print(tally.summary(found, "added" if args.diff or args.history is not None else "of text"), file=sys.stderr)
    return common.NO if found else common.OK


if __name__ == "__main__":
    common.main_wrapper(main)
