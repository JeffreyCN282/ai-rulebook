"""calls: check each tool call a model makes, repair what can be repaired, run it, count strikes.

The repair ladder, in order: a unique id for every call; the tool's name as given, else its lower
case form or a known alias; arguments as a JSON object (none at all counts as {}). What cannot be
repaired is refused with a reason the model can act on, and never run: an unknown or switched-off
tool (the reply lists the tools it has), arguments cut off mid-way, or arguments that are not JSON.
A turn whose calls are all refused this way is a strike; three in a row stop the run.
"""
import json

from safety import Refused, error_text, fence
from tools import TOOLS

STRIKES = 3
# Names models often give these tools, repaired instead of refused.
ALIASES = {"ls": "list_dir", "list_files": "list_dir", "list_directory": "list_dir", "cat": "read_file",
           "open_file": "read_file", "view_file": "read_file", "grep": "search", "search_files": "search",
           "create_file": "write_file", "str_replace": "edit_file", "replace_in_file": "edit_file",
           "run_command": "run", "execute": "run", "fetch": "fetch_url", "web_fetch": "fetch_url"}


def normalized_calls(message, step, seen):
    """The message's tool calls, each with a unique id, a type, and its arguments as a string."""
    calls = [call for call in message.get("tool_calls") or [] if isinstance(call, dict)]
    for number, call in enumerate(calls):
        if not isinstance(call.get("id"), str) or not call["id"] or call["id"] in seen:
            call["id"] = f"call_{step}_{number}"
        seen.add(call["id"])
        call["type"] = "function"
        if not isinstance(call.get("function"), dict):
            call["function"] = {}
        if isinstance(call["function"].get("arguments"), dict):
            call["function"]["arguments"] = json.dumps(call["function"]["arguments"])
    return calls


def check_call(toolset, call):
    """(tool name, arguments) of a well-formed call to a tool that is on, or Refused saying why."""
    asked = str(call["function"].get("name") or "")
    name = asked if toolset.is_on(asked) else ALIASES.get(asked.lower().replace("-", "_"), asked.lower())
    if not toolset.is_on(name):
        tools = ", ".join(spec["function"]["name"] for spec in toolset.offered())
        raise Refused(f"{toolset.why_not(name if name in TOOLS else asked)}. Your tools: {tools}")
    raw = (call["function"].get("arguments") or "").strip()
    if not raw:  # no arguments at all, as some models send for list_dir
        return name, {}
    if raw[-1] not in "}]":
        raise Refused("the arguments were cut off (they do not end with } or ]); the call was not run")
    try:
        arguments = json.loads(raw)
    except ValueError:
        raise Refused("the arguments are not valid JSON; the call was not run")
    if not isinstance(arguments, dict):
        raise Refused("the arguments must be a JSON object; the call was not run")
    return name, arguments


def run_call(toolset, name, arguments):
    """Run one checked call: its fenced output, or an error the model can read."""
    try:
        return fence(toolset.call(name, dict(arguments)))
    except Refused as refusal:
        return error_text(refusal)
    except TypeError:
        spec = next(spec for spec in toolset.offered() if spec["function"]["name"] == name)
        return error_text(f"wrong arguments for {name}; its parameters: {', '.join(spec['function']['parameters']['properties'])}")
    except OSError as error:
        return error_text(error.strerror or "the file could not be used")


class Strikes:
    """Turns in a row in which no call could be run at all."""

    def __init__(self):
        self.count = 0

    def turn(self, valid_calls):
        """Record one turn; True when the run must stop."""
        self.count = 0 if valid_calls else self.count + 1
        return self.count >= STRIKES
