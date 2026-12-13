"""files: the tools that read and change files in the workspace.

Every path goes through safety.Folder.resolve first. Whether writing is allowed at all is decided
by the Toolset (tools/__init__.py) before any of these runs.
"""
import difflib
import os
import re

from safety import OUT_BYTES, OUT_LINE, Refused

FILE_CAP, SEARCH_FILE_CAP = 10_000_000, 1_000_000  # the biggest file read_file / search will open
LIST_CAP, MATCH_CAP, READ_LINES = 500, 100, 1_000


def text_of(data):
    """Bytes as text, or None if they look binary (a NUL byte)."""
    return None if b"\0" in data else data.decode("utf-8", errors="replace")


def text_file(folder, path):
    """(real path, text) of a text file in the workspace; its newlines are kept as they are."""
    full = folder.resolve(path)
    if not os.path.isfile(full):
        raise Refused(f"'{path}' is not a file")
    if os.path.getsize(full) > FILE_CAP:
        raise Refused(f"'{path}' is over {FILE_CAP // 1_000_000} MB")
    with open(full, "rb") as handle:
        text = text_of(handle.read())
    if text is None:
        raise Refused(f"'{path}' is not a text file")
    return full, text


def list_dir(folder, path="."):
    full = folder.resolve(path)
    if not os.path.isdir(full):
        raise Refused(f"'{path}' is not a folder")
    names = sorted(name for name in os.listdir(full)
                   if not folder.is_hidden(os.path.realpath(os.path.join(full, name))))
    lines = [name + ("/" if os.path.isdir(os.path.join(full, name)) else "") for name in names[:LIST_CAP]]
    if len(names) > LIST_CAP:
        lines.append(f"[{len(names) - LIST_CAP} more entries not shown]")
    return "\n".join(lines) or "(empty folder)"


def read_file(folder, path, offset=1, limit=READ_LINES):
    """Numbered lines 'N|text' from `offset`; a last line with next_offset when there is more."""
    if not (isinstance(offset, int) and isinstance(limit, int) and offset >= 1 and limit >= 1):
        raise Refused("offset and limit must be whole numbers from 1")
    full, text = text_file(folder, path)
    folder.remember(full)
    lines = text.splitlines()
    shown, size = [], 0
    for number in range(offset, min(len(lines), offset + limit - 1) + 1):
        line = f"{number}|{long_line(lines[number - 1])}"
        size += len(line.encode("utf-8")) + 1
        if size > OUT_BYTES - 200 and shown:  # stop before the output limit would cut it
            break
        shown.append(line)
    following = offset + len(shown)
    if following <= len(lines):
        shown.append(f"[next_offset: {following}; the file has {len(lines)} lines]")
    return "\n".join(shown) or f"(no lines from {offset}: the file has {len(lines)} lines)"


def long_line(line):
    """A line within OUT_LINE: a longer one keeps its start and its end, and says how much is cut
    between (a one-line JSON file's last field is often the one asked for)."""
    keep = OUT_LINE - 200  # room for the marker and the line number: fence() cuts at OUT_LINE
    if len(line) <= keep:
        return line
    head = keep * 2 // 5
    return (line[:head] + f" [... {len(line) - keep} of this line's {len(line)} characters cut; "
            "search for a word to see that part ...] " + line[head - keep:])


def files_under(folder, top):
    """Every file under `top` whose real path is inside the workspace (.git folders skipped)."""
    if os.path.isfile(top):
        yield top
        return
    for parent, folders, files in os.walk(top):
        folders[:] = sorted(name for name in folders if name != ".git"
                            and folder.inside(os.path.realpath(os.path.join(parent, name)))
                            and not folder.is_hidden(os.path.realpath(os.path.join(parent, name))))
        for name in sorted(files):
            full = os.path.realpath(os.path.join(parent, name))
            if (folder.inside(full) and not folder.is_hidden(full) and os.path.isfile(full)
                    and os.path.getsize(full) <= SEARCH_FILE_CAP):
                yield full


def search(folder, pattern, path="."):
    try:
        regex = re.compile(pattern)
    except (re.error, TypeError) as error:
        raise Refused(f"bad regular expression: {error}")
    found = []
    for full in files_under(folder, folder.resolve(path)):
        with open(full, "rb") as handle:
            text = text_of(handle.read())
        for number, line in enumerate((text or "").splitlines(), start=1):
            if regex.search(line):
                found.append(f"{folder.show(full)}:{number}: {line.strip()[:200]}")
                if len(found) == MATCH_CAP:
                    return "\n".join(found) + f"\n[stopped at {MATCH_CAP} matches]"
    return "\n".join(found) or "no match"


def write_file(folder, path, content):
    if not isinstance(content, str):
        raise Refused("content must be text")
    full = folder.resolve(path)
    if os.path.isdir(full):
        raise Refused(f"'{path}' is a folder")
    folder.check_known(full, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="") as handle:
        handle.write(content)
    folder.remember(full)
    return f"wrote {len(content)} characters to {folder.show(full)}"


def edit_file(folder, path, old, new):
    """Replace `old` by `new` when `old` matches exactly once; else say where, or what is closest."""
    if not (isinstance(old, str) and isinstance(new, str) and old):
        raise Refused("old and new must be text, and old must not be empty")
    full, text = text_file(folder, path)
    folder.check_known(full, path)
    starts = [match.start() for match in re.finditer(re.escape(old), text)]
    if len(starts) > 1:
        lines = ", ".join(str(text.count("\n", 0, start) + 1) for start in starts[:10])
        raise Refused(f"'old' matches {len(starts)} times (at lines {lines}); add lines around it so it matches once")
    if not starts:
        raise Refused("'old' was not found. The closest part of the file now:\n" + closest(text, old))
    with open(full, "w", encoding="utf-8", newline="") as handle:
        handle.write(text.replace(old, new, 1))
    folder.remember(full)
    return f"replaced 1 match in {folder.show(full)}"


def closest(text, old):
    """The lines of `text` most like the start of `old`, numbered, so the model can retry the edit."""
    lines = text.splitlines()
    first = next((line.strip() for line in old.splitlines() if line.strip()), old.strip())
    best = max(range(len(lines)), key=lambda n: difflib.SequenceMatcher(None, first, lines[n].strip()).ratio(),
               default=0)
    start, end = max(0, best - 2), min(len(lines), best + len(old.splitlines()) + 2)
    return "\n".join(f"{n + 1}|{lines[n]}" for n in range(start, end)) or "(the file is empty)"
