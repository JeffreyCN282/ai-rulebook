"""transcript: what a run keeps about itself. The JSON Lines log, the token and cost totals, and the
clearing of old tool output once the history grows large.

Nothing here ever sees the API key: the log holds the messages, and for each tool call the tool,
its arguments (a program's argument list included) and the size of its result.
"""
import json

HISTORY_CHARS, KEEP_RESULTS = 200_000, 6  # past this size, all but the last 6 tool outputs are cleared


class Transcript:
    """One JSON line per message, in a file inside the workspace (or nowhere)."""

    def __init__(self, path):
        self.path = path
        if path:
            open(path, "w", encoding="utf-8").close()

    def write(self, step, message, **extra):
        if self.path:
            with open(self.path, "a", encoding="utf-8") as handle:
                handle.write(json.dumps({"step": step, **message, **extra}, ensure_ascii=False) + "\n")


class Totals:
    """Steps, tool calls, and tokens and cost when the API reports them."""

    def __init__(self):
        self.steps, self.tool_calls, self.usage = 0, 0, {}

    def add_usage(self, usage):
        if not isinstance(usage, dict):
            return
        for ours, theirs in (("tokens_in", "prompt_tokens"), ("tokens_out", "completion_tokens"), ("cost", "cost")):
            if isinstance(usage.get(theirs), (int, float)):
                self.usage[ours] = self.usage.get(ours, 0) + usage[theirs]

    def summary(self, verdict):
        """The one line printed on standard error at the end."""
        parts = [f"{self.steps} step(s)", f"{self.tool_calls} tool call(s)"]
        if "tokens_in" in self.usage or "tokens_out" in self.usage:
            parts.append(f"{self.usage.get('tokens_in', 0)} tokens in, {self.usage.get('tokens_out', 0)} out")
        if "cost" in self.usage:
            parts.append(f"cost {self.usage['cost']:g}")
        return f"mini-agent: {verdict}; " + ", ".join(parts)


def clear_old_results(messages):
    """Once the history is large, every tool output but the last few becomes a short note.

    The model keeps seeing that each call happened; only old outputs go. The transcript keeps them.
    """
    if sum(len(str(message.get("content") or "")) for message in messages) > HISTORY_CHARS:
        for message in [m for m in messages if m["role"] == "tool"][:-KEEP_RESULTS]:
            message["content"] = "[old tool output cleared]"
