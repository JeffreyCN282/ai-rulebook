"""Tests for calls.py: the repair ladder, refusals that are never run, and the three strikes."""
import unittest

from agent_testkit import DATA, AgentCase, final, tool_calls

import calls  # noqa: E402
from tools import Toolset  # noqa: E402


class Repairs(AgentCase):
    def test_ids_are_made_unique(self):
        message = tool_calls(("list_dir", {}), ("list_dir", {}), ("list_dir", {}), ids=["a", "a", ""])
        found = calls.normalized_calls(message["choices"][0]["message"], 4, {"seen"})
        self.assertEqual([call["id"] for call in found], ["a", "call_4_1", "call_4_2"])

    def test_a_name_in_other_case_or_an_alias_is_repaired(self):
        toolset = Toolset(self.workspace)
        for asked in ("LIST_DIR", "ls", "list-files"):
            call = {"function": {"name": asked, "arguments": "{}"}}
            self.assertEqual(calls.check_call(toolset, call), ("list_dir", {}), asked)

    def test_no_arguments_count_as_an_empty_object(self):
        self.assertEqual(calls.check_call(Toolset(self.workspace), {"function": {"name": "list_dir", "arguments": ""}}),
                         ("list_dir", {}))


class Refusals(AgentCase):
    def test_unknown_off_cut_and_bad_calls_are_refused_and_valid_ones_still_run(self):
        self.script(tool_calls(("delete_everything", {}), ("write_file", {"path": "x", "content": "y"}),
                               ("read_file", '{"path": "notes.txt"'), ("read_file", "{'path': 'notes.txt'}"),
                               ("read_file", {"wrong": 1}), ("list_dir", {})), final("ok"))
        code, _, text, _ = self.run_in_process()
        self.assertEqual((code, text), (0, "ok"))
        tools = "Your tools: list_dir, read_file, search"
        self.assertEqual(self.tool_results(), [
            f"error: there is no tool named 'delete_everything'. {tools}",
            f"error: write_file is off (start the agent with --allow-write). {tools}",
            "error: the arguments were cut off (they do not end with } or ]); the call was not run",
            "error: the arguments are not valid JSON; the call was not run",
            "error: wrong arguments for read_file; its parameters: path, offset, limit",
            DATA + "notes.txt",
        ])

    def test_three_turns_without_a_valid_call_stop_the_run(self):
        self.script(tool_calls(("nope", {})), tool_calls(("nope", {})), tool_calls(("list_dir", {})),
                    tool_calls(("nope", {})))
        code, reason, text, totals = self.run_in_process()
        self.assertEqual((code, reason, text), (1, "3 turns in a row without a valid tool call", None))
        self.assertEqual(totals.steps, 6)  # the valid turn in between started the count again


if __name__ == "__main__":
    unittest.main()
