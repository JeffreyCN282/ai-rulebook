#!/usr/bin/env python3
"""tb: one entry point for the toolbox. Lists every component, recipe, flow and agent with one line on
what it does and its commands, shows a piece's whole help, and runs a piece by its name.

Usage
  python -I toolbox/tb.py list                    every piece: kind, name, one line
  python -I toolbox/tb.py list merge              only the pieces whose name or line holds "merge"
  python -I toolbox/tb.py list --usage            with each piece's usage lines (its commands)
  python -I toolbox/tb.py help merge-line         the piece's whole help (its docstring or header)
  python -I toolbox/tb.py merge-line --config line.json plan
                                                  run it: the rest of the line goes to the piece

It is a thin dispatcher: it reads each piece's own doc (never imports or runs it to list it), and a
run is exactly `python toolbox/<kind>/<name>.py ...` or `sh toolbox/recipes/<name>.sh ...`, with the
piece's exit code. Nothing else happens. The pieces themselves are documented in README.md.

Exit codes: the piece's own when it runs one; 0 for list and help; 2 an unknown piece or command.
"""
import ast
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "components"))  # lib/ (for the shell finder), even under `python -I`
from lib.common import posix_shell  # noqa: E402
KINDS = (("component", "components", ".py"), ("recipe", "recipes", ".sh"), ("flow", "flows", ".py"))
AGENT = ("agent", "mini-agent", os.path.join(HERE, "agent", "agent.py"))  # one program in several files


def pieces():
    """[(kind, name, path)] of every piece, components first, each kind sorted by name; the agent last."""
    found = []
    for kind, folder, extension in KINDS:
        for name in sorted(os.listdir(os.path.join(HERE, folder))):
            if name.endswith(extension) and not name.startswith("_"):
                found.append((kind, name[:-len(extension)], os.path.join(HERE, folder, name)))
    return found + [AGENT]


def doc_of(path):
    """The piece's own documentation: a Python file's docstring, a recipe's leading comment block."""
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    if path.endswith(".py"):
        return ast.get_docstring(ast.parse(text)) or ""
    lines = []
    for line in text.splitlines()[1:]:          # after the #! line
        if not line.startswith("#"):
            break
        lines.append(line[2:] if line.startswith("# ") else line[1:])
    return "\n".join(lines)


def summary(name, doc):
    """The doc's first sentence, without the "name: " it starts with."""
    first = " ".join(doc.split("\n\n", 1)[0].split())
    if first.startswith(name + ":"):
        first = first[len(name) + 1:].strip()
    end = first.find(". ")
    return first if end < 0 else first[:end + 1]


def usage_lines(name, doc):
    """The lines of the doc's Usage section (a flow or component), or a recipe's example lines."""
    lines = doc.splitlines()
    if "Usage" in [line.strip() for line in lines]:
        start = [line.strip() for line in lines].index("Usage") + 1
        block = []
        for line in lines[start:]:
            if line and not line.startswith(" "):
                break
            if line.strip():
                block.append(line.strip())
        return block
    return [line.strip() for line in lines if f"{name}." in line and line.startswith("  ")]


def find(name):
    matches = [piece for piece in pieces() if piece[1] == name]
    return matches[0] if matches else None


def command_list(argv):
    show_usage = "--usage" in argv
    words = [word.lower() for word in argv if word != "--usage"]
    for kind, name, path in pieces():
        doc = doc_of(path)
        line = summary(name, doc)
        if words and not all(word in (name + " " + line).lower() for word in words):
            continue
        print(f"{kind:<9} {name:<30} {line}")
        if show_usage:
            for usage in usage_lines(name, doc):
                print(f"{'':<10}  {usage}")
    return 0


def command_help(argv):
    if len(argv) != 1 or find(argv[0]) is None:
        print("usage: tb.py help NAME (see tb.py list)", file=sys.stderr)
        return 2
    kind, name, path = find(argv[0])
    print(f"{kind} {name}: {os.path.relpath(path, os.path.dirname(HERE))}\n")
    print(doc_of(path))
    return 0


def run_piece(piece, argv):
    kind, _, path = piece
    if kind == "recipe":
        shell = posix_shell("sh")
        if shell is None:
            print("tb.py: recipes need a POSIX sh: on PATH, or Git for Windows' sh.exe next to git or in "
                  "C:/Program Files/Git", file=sys.stderr)
            return 2
        command = [shell, path]
    else:
        command = [sys.executable, path]
    return subprocess.run(command + list(argv), check=False).returncode


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 2
    command, rest = argv[0], argv[1:]
    if command == "list":
        return command_list(rest)
    if command == "help":
        return command_help(rest)
    piece = find(command)
    if piece is None:
        print(f"tb.py: no piece named '{command}' (see tb.py list)", file=sys.stderr)
        return 2
    return run_piece(piece, rest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
