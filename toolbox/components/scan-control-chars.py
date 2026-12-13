#!/usr/bin/env python3
"""scan-control-chars: find invisible characters that change what text means or how it shows.

What it does
  Reports every line holding a character you cannot see but that matters:
  - control characters (an escape, a bell, a backspace...), which can rewrite a terminal's output or
    come from a mangled path such as "C:\\new" turning "\\n" into a line break;
  - bidirectional overrides and isolates, which can make code read differently from how it runs
    (the "Trojan Source" trick);
  - zero-width spaces and word joiners, and a byte-order mark anywhere but at the very start;
  - bytes that are not valid UTF-8.
  Tab, line feed and carriage return are normal and are not reported. The zero-width joiner and
  non-joiner are not reported either: emoji and several scripts (Persian, Hindi) need them.

Why
  Prompts, briefs and scripts are read by people and run by machines. An invisible character can
  hide an instruction from the person while the machine still sees it, or break a path silently.

What it prints
  {"path": ..., "line": 3, "column": 17, "kind": "bidirectional control", "code": "U+202E"}
  The code point is printed, never the surrounding text.

Usage
  scan-control-chars.py --diff origin/main...HEAD     the lines this branch adds
  scan-control-chars.py --git-files                    every tracked file
  scan-control-chars.py brief.md --format text

Reads: the files you name, or `git ls-files` / `git diff` in the current folder. Changes nothing.
Calls: git (only with --git-files or --diff). No network.
Exit codes: 0 nothing found, 1 something found, 2 bad command line, 4 git failed or a file is unreadable.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # find lib/ even under `python -I`
from lib import common, textlines  # noqa: E402

ALLOWED_CONTROLS = {"\t", "\n", "\r"}
BIDI_CONTROLS = set(range(0x202A, 0x202F)) | set(range(0x2066, 0x206A))  # embeddings, overrides, isolates
ZERO_WIDTH = {0x200B, 0x2060, 0x180E}  # zero-width space, word joiner, Mongolian vowel separator
BYTE_ORDER_MARK = 0xFEFF
REPLACEMENT_CHARACTER = 0xFFFD  # what a byte that is not valid UTF-8 turns into when read


def kind_of_character(char, line_number, column):
    """The kind of an invisible character, or None for an ordinary one."""
    code = ord(char)
    if (code < 0x20 and char not in ALLOWED_CONTROLS) or 0x7F <= code <= 0x9F:
        return "control character"
    if code in BIDI_CONTROLS:
        return "bidirectional control"
    if code in ZERO_WIDTH:
        return "zero-width character"
    if code == BYTE_ORDER_MARK and not (line_number == 1 and column == 1):
        return "byte-order mark inside the text"
    if code == REPLACEMENT_CHARACTER:
        return "bytes that are not UTF-8"
    return None


def findings_in_line(path, line_number, text):
    for column, char in enumerate(text, start=1):
        kind = kind_of_character(char, line_number, column)
        if kind:
            yield {"path": path.replace(os.sep, "/"), "line": line_number, "column": column,
                   "kind": kind, "code": f"U+{ord(char):04X}"}


def main():
    parser = common.new_parser(__doc__)
    textlines.add_input_options(parser)
    common.add_format_option(parser)
    args = parser.parse_args()
    found, tally = 0, textlines.Tally()
    for path, number, text in tally.count(textlines.chosen_lines(args)):
        for report in findings_in_line(path, number, text):
            found += 1
            if args.format == "text":
                print(f"{report['path']}:{number}:{report['column']}: {report['kind']} {report['code']}")
            else:
                common.write_record(report)
    # Always one summary line on standard error, in both formats: a clean scan that prints nothing
    # reads like a crash. Standard output stays the findings only, for pipes.
    print(tally.summary(found, "added" if args.diff or args.history is not None else "of text"), file=sys.stderr)
    return common.NO if found else common.OK


if __name__ == "__main__":
    common.main_wrapper(main)
