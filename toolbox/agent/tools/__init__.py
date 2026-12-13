"""tools: the table of tools the model may call, and the Toolset that runs them with this run's
permissions. A tool that is off is neither offered to the model nor run."""
import os

from safety import Folder, Refused

from . import files, run as programs, web


def spec(name, description, required, **params):
    """One tool in the OpenAI function-calling format. Each parameter is (JSON type, description)."""
    properties = {}
    for key, (kind, text) in params.items():
        properties[key] = {"type": kind, "description": text}
        if kind == "array":
            properties[key]["items"] = {"type": "string"}
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": properties, "required": required}}}


# The tool table: what the model is told about each tool, and the flag that turns it on (None: always on).
TOOLS = {
    "list_dir": (None, spec("list_dir", "List the files and folders in a folder of the workspace (folders end with /).",
                            [], path=("string", "a folder relative to the workspace; default '.'"))),
    "read_file": (None, spec("read_file", "Read a text file of the workspace as numbered lines 'N|text'.",
                             ["path"], path=("string", "a file relative to the workspace"),
                             offset=("integer", "the first line to read; default 1"),
                             limit=("integer", f"the most lines to read; default {files.READ_LINES}"))),
    "search": (None, spec("search", "Find the lines that match a regular expression in the text files under a folder.",
                          ["pattern"], pattern=("string", "a Python regular expression"),
                          path=("string", "a folder or file relative to the workspace; default '.'"))),
    "write_file": ("--allow-write", spec(
        "write_file", "Write a whole text file in the workspace (to change part of a file, use edit_file). "
                      "An existing file must be read with read_file first.",
        ["path", "content"], path=("string", "a file relative to the workspace"),
        content=("string", "the whole new content of the file"))),
    "edit_file": ("--allow-write", spec(
        "edit_file", "Replace one exact piece of a text file you have read with read_file. "
                     "'old' must match exactly once.",
        ["path", "old", "new"], path=("string", "a file relative to the workspace"),
        old=("string", "the exact text to replace, with enough lines around it to be unique"),
        new=("string", "the text to put in its place"))),
    "run": ("--allow-cmd", spec("run", "Run an allowed program in the workspace, without a shell.", ["command"],
                                command=("array", "the program's name, then its arguments, e.g. [\"git\", \"status\"]"))),
    "fetch_url": ("--allow-fetch", spec("fetch_url", "Read a public web page as plain text (GET only).",
                                        ["url"], url=("string", "an http or https URL"))),
}


class Toolset:
    """The tools of one run: the workspace, and which tools are on."""

    def __init__(self, root, allow_write=False, allow_cmds=(), cmd_seconds=60, hidden_env=None,
                 allow_fetch=False, allow_hosts=()):
        self.folder = Folder(root)
        self.flags = {"--allow-write": allow_write, "--allow-cmd": bool(allow_cmds), "--allow-fetch": allow_fetch}
        self.allow_cmds, self.cmd_seconds = set(allow_cmds), cmd_seconds
        self.allow_hosts = {host.lower() for host in allow_hosts}
        # Programs started by `run` get the environment without the key's variable.
        self.env = {name: value for name, value in os.environ.items() if name != hidden_env}

    def is_on(self, name):
        return name in TOOLS and (TOOLS[name][0] is None or self.flags[TOOLS[name][0]])

    def why_not(self, name):
        """Why a tool cannot be called: it is off, or there is none of that name."""
        if name in TOOLS:
            return f"{name} is off (start the agent with {TOOLS[name][0]})"
        return f"there is no tool named '{name}'"

    def offered(self):
        """The table's entries for the tools that are on, as the API wants them."""
        return [entry[1] for name, entry in TOOLS.items() if self.is_on(name)]

    def call(self, name, arguments):
        """Run one tool. Raises Refused (and TypeError for wrong arguments)."""
        if not self.is_on(name):
            raise Refused(self.why_not(name))
        if name == "run":
            return programs.run(self.folder, allowed=self.allow_cmds, seconds=self.cmd_seconds, env=self.env,
                                **arguments)
        if name == "fetch_url":
            return web.fetch_url(allowed_hosts=self.allow_hosts, **arguments)
        return getattr(files, name)(self.folder, **arguments)
