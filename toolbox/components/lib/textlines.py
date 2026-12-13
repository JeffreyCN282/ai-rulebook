"""textlines: the lines a scanner should look at, from files, from tracked files, or from a diff.

The two scanners (scan-for-secrets and scan-control-chars) share this, so they always agree on
what "the branch" or "these files" means. Each function yields (path, line_number, text) tuples.

- lines_of_paths: every line of the given files, and of every file inside the given folders
  (the .git folder is skipped).
- lines_of_tracked_files: every line of every file git tracks in the current folder.
- lines_of_diff: only the lines a diff adds, with their line numbers in the new file. That is what
  a push would publish that was not public before.
- lines_of_history: every line any commit ever added, reachable from the given revisions (all
  branches and tags by default), reported as "<commit>:<path>". That is what pushing a repository's
  whole history publishes, including what later commits deleted.

Binary files (a zero byte in the first 8 KB) are skipped: they have no lines to report.
Files that are not valid UTF-8 are read with replacement characters, so scanning never stops.
"""
import os
import re

from lib import common

BINARY_PROBE_BYTES = 8192


def is_binary(path):
    """A file with a zero byte near its start is treated as binary (git uses the same rule)."""
    with open(path, "rb") as handle:
        return b"\0" in handle.read(BINARY_PROBE_BYTES)


def lines_of_file(path):
    """Every line of one text file, numbered from 1, without its line ending."""
    if not os.path.isfile(path) or is_binary(path):
        return
    with open(path, encoding="utf-8", errors="replace", newline="") as handle:
        for number, line in enumerate(handle, start=1):
            yield path, number, line.rstrip("\r\n")


def files_under(folder):
    """Every file inside a folder, in a stable order, skipping .git."""
    for root, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if d != ".git")
        for name in sorted(files):
            yield os.path.join(root, name)


def lines_of_paths(paths):
    for path in paths:
        targets = files_under(path) if os.path.isdir(path) else [path]
        for target in targets:
            yield from lines_of_file(target)


def lines_of_tracked_files():
    # -z separates names with a zero byte, so names with spaces or quotes come through intact.
    names = common.run(["git", "ls-files", "-z"]).split("\0")
    for name in names:
        if name:
            yield from lines_of_file(name)


# A hunk header in a zero-context diff: "@@ -12,0 +13,2 @@" means new lines start at 13.
HUNK_HEADER = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def lines_of_diff(diff_range):
    """Only the added lines of `git diff <range>`, numbered as in the new version of the file."""
    out = common.run(["git", "diff", "--no-color", "--no-ext-diff", "-U0", diff_range])
    path, number = None, 0
    for line in out.splitlines():
        if line.startswith("+++ "):
            # "+++ b/path" for a changed file, "+++ /dev/null" for a deleted one.
            path = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("@@"):
            match = HUNK_HEADER.match(line)
            number = int(match.group(1)) if match else 0
        elif line.startswith("+") and path is not None:
            yield path, number, line[1:]
            number += 1


def lines_of_history(revisions):
    """Every line each commit added (merges left out), from one `git log -p` stream, path "<commit>:<path>".

    One stream instead of one `git diff` per commit: a history of thousands of commits scans in
    seconds. A merge commit is left out because what it brings was added by the commits it merges;
    lines written only while resolving a merge conflict are the one thing this does not see (scan
    such a merge with --diff <merge>^1..<merge>).
    """
    out = common.run(["git", "log", "-p", "-U0", "--no-color", "--no-ext-diff", "--no-merges",
                      "--format=commit %H", *revisions])
    commit, path, number = None, None, 0
    for line in out.splitlines():
        if line.startswith("commit ") and len(line) == 47:
            commit, path = line[7:19], None
        elif line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("@@"):
            match = HUNK_HEADER.match(line)
            number = int(match.group(1)) if match else 0
        elif line.startswith("+") and path is not None and commit:
            yield f"{commit}:{path}", number, line[1:]
            number += 1


def add_input_options(parser):
    """The input options both scanners offer, with the same names and help."""
    parser.add_argument("paths", nargs="*", help="files or folders to scan")
    parser.add_argument("--git-files", action="store_true",
                        help="scan every file git tracks in the current folder")
    parser.add_argument("--diff", metavar="RANGE",
                        help="scan only the lines a diff adds, e.g. origin/main...HEAD")
    parser.add_argument("--history", nargs="*", metavar="REV",
                        help="scan every line any commit ever added, reachable from these revisions "
                             "(default: all branches and tags); paths are reported as <commit>:<path>")


class Tally:
    """Counts the files and lines a scanner looked at, so a clean scan can say how much it read:
    "nothing found" alone reads like a crash or an empty input."""

    def __init__(self):
        self.paths, self.lines = set(), 0

    def count(self, lines):
        for path, number, text in lines:
            self.paths.add(path)
            self.lines += 1
            yield path, number, text

    def summary(self, found, what):
        """One line for standard error: "nothing found (3 files, 120 lines scanned)" or "2 finding(s) ..."."""
        head = f"{found} finding(s)" if found else "nothing found"
        return f"{head} ({len(self.paths)} file(s), {self.lines} line(s) {what} scanned)"


def chosen_lines(args):
    """The lines the command line asked for (exactly one input kind must be given)."""
    history = getattr(args, "history", None)
    given = [bool(args.paths), args.git_files, bool(args.diff), history is not None]
    if sum(given) != 1:
        raise common.ToolError("give exactly one input: paths, --git-files, --diff RANGE, or --history [REV ...]")
    if history is not None:
        # A revision never starts with "-": that would be an option for git log, not a place in history.
        if any(rev.startswith("-") for rev in history):
            raise common.ToolError("--history takes revisions (branches, tags, commits), not options")
        return lines_of_history(history or ["--all"])
    if args.git_files:
        return lines_of_tracked_files()
    if args.diff:
        return lines_of_diff(args.diff)
    return lines_of_paths(args.paths)
