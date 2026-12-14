"""Tests for agent.py, the command line: run as its own process against the fake API on 127.0.0.1.
The key's value must never show in stdout, stderr or the transcript."""
import json
import os
import subprocess
import sys
import unittest

from agent_testkit import AGENT, DATA, FAKE_KEY, AgentCase, final, tool_calls

import prompt  # noqa: E402  (the agent's own part, on the path agent_testkit set)


class Run(AgentCase):
    def test_tool_calls_then_a_final_answer(self):
        self.script(tool_calls(("list_dir", {})), tool_calls(("read_file", {"path": "notes.txt"})), final("All done."))
        code, out, err = self.run_agent()
        self.assertEqual(code, 0, err)
        self.assertEqual(out, "All done.\n")
        self.assertIn("mini-agent: answered; 3 step(s), 2 tool call(s), 400 tokens in, 40 out, cost 0", err)
        self.assertEqual(self.tool_results(), [DATA + "notes.txt", DATA + "1|hello from the workspace"])
        first = self.server.requests[0]
        self.assertEqual(first["path"], "/v1/chat/completions")
        self.assertEqual(first["body"]["model"], "test-model")
        self.assertEqual([t["function"]["name"] for t in first["body"]["tools"]], ["list_dir", "read_file", "search"])
        self.assertTrue(first["body"]["messages"][0]["content"].startswith(prompt.SAFETY))

    def test_flags_turn_tools_on(self):
        self.script(final("ok"))
        self.assertEqual(self.run_agent("--allow-write", "--allow-cmd", "git", "--allow-fetch")[0], 0)
        self.assertEqual([t["function"]["name"] for t in self.server.requests[0]["body"]["tools"]],
                         ["list_dir", "read_file", "search", "write_file", "edit_file", "run", "fetch_url"])

    def test_the_edit_first_rule_comes_only_with_write_tools(self):
        self.script(final("ok"), final("ok"))
        self.assertEqual(self.run_agent("--allow-write")[0], 0)
        self.assertEqual(self.run_agent()[0], 0)
        with_write, without = (request["body"]["messages"][0]["content"] for request in self.server.requests)
        self.assertEqual(with_write, prompt.SAFETY + "\n\n" + prompt.WRITE_FIRST)
        self.assertIn("make the edit first, then check it", with_write)
        self.assertEqual(without, prompt.SAFETY)
        self.assertEqual(prompt.build("a role", write=True),
                         prompt.SAFETY + "\n\n" + prompt.WRITE_FIRST + "\n\nYour brief: the role you take on.\na role")

    def test_verbose_shows_each_call(self):
        self.script(tool_calls(("search", {"pattern": "hel+o"})), final("ok"))
        code, _, err = self.run_agent("--verbose")
        self.assertEqual(code, 0)
        self.assertIn('step 1: search {"pattern": "hel+o"} -> notes.txt:1: hello from the workspace', err)

    def test_system_file_goes_below_the_built_in_prompt(self):
        brief = os.path.join(self.root, "brief.md")
        self.write(brief, "Answer in French.")
        self.script(final("D'accord."))
        self.assertEqual(self.run_agent("--system-file", brief)[0], 0)
        self.assertEqual(self.server.requests[0]["body"]["messages"][0]["content"],
                         prompt.SAFETY + "\n\nThe user's own brief:\nAnswer in French.")

    def test_step_cap_gives_exit_1_and_a_wrap_up(self):
        self.script(tool_calls(("list_dir", {})), tool_calls(("list_dir", {})), final("Did two listings; nothing else."))
        code, out, err = self.run_agent("--max-steps", "2")
        self.assertEqual(code, 1)
        self.assertEqual(out, "Did two listings; nothing else.\n")
        self.assertIn("the step cap (2) was hit; 2 step(s), 2 tool call(s)", err)


class Secrets(AgentCase):
    def test_the_key_never_shows_in_output_or_transcript(self):
        self.script(tool_calls(("list_dir", {}), ("read_file", {"path": "missing.txt"})), final("ok"))
        code, out, err = self.run_agent("--transcript", "run.jsonl")
        self.assertEqual(code, 0, err)
        with open(os.path.join(self.workspace, "run.jsonl"), encoding="utf-8") as handle:
            transcript = handle.read()
        records = [json.loads(line) for line in transcript.splitlines()]
        self.assertEqual([r["role"] for r in records], ["system", "user", "assistant", "tool", "tool", "assistant"])
        self.assertEqual((records[3]["tool"], records[3]["arguments"]), ("list_dir", {}))
        self.assertEqual(records[3]["result_bytes"], len(records[3]["content"].encode("utf-8")))
        for text in (out, err, transcript):
            self.assertNotIn(FAKE_KEY, text)
        self.assertEqual({r["authorization"] for r in self.server.requests}, {"Bearer " + FAKE_KEY})

    def test_key_from_an_environment_variable(self):
        self.script(final("ok"))
        env = dict(os.environ, MINI_AGENT_TEST_KEY=FAKE_KEY)
        code, out, err = self.run_agent(key=("--key-env", "MINI_AGENT_TEST_KEY"), env=env)
        self.assertEqual(code, 0, err)
        self.assertNotIn(FAKE_KEY, out + err)
        self.assertEqual(self.server.requests[0]["authorization"], "Bearer " + FAKE_KEY)


class CommandLine(AgentCase):
    def test_setup_problems_give_exit_2_before_any_request(self):
        inside_key = os.path.join(self.workspace, "api.key")
        self.write(inside_key, FAKE_KEY)
        empty_key = os.path.join(self.root, "empty.key")
        self.write(empty_key, "\n")
        cases = {
            "missing key file": (("--key-file", os.path.join(self.root, "none.key")), []),
            "key file inside the workspace": (("--key-file", inside_key), []),
            "unset variable": (("--key-env", "MINI_AGENT_UNSET_VARIABLE"), []),
            "empty key": (("--key-file", empty_key), []),
            "plain http to another computer": (None, ["--base-url", "http://example.invalid/v1"]),
            "transcript outside": (None, ["--transcript", os.path.join(self.outside, "t.jsonl")]),
            "zero steps": (None, ["--max-steps", "0"]),
        }
        self.script(final("never asked"))
        for name, (key, extra) in cases.items():
            with self.subTest(name):
                code, out, err = self.run_agent(*extra, key=key)
                self.assertEqual(code, 2, err)
                self.assertNotIn(FAKE_KEY, out + err)
        self.assertEqual(self.server.requests, [])

    def test_no_task_and_no_role_is_a_usage_error(self):
        code, _, err = self.run_agent(task=None)
        self.assertEqual(code, 2)
        self.assertIn("missing: --task, --task-file or --role", err)

    def test_help_from_another_folder(self):
        done = subprocess.run([sys.executable, "-I", AGENT, "--help"], capture_output=True, text=True,
                              encoding="utf-8", cwd=self.root, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("Exit codes: 0 answered", done.stdout)


if __name__ == "__main__":
    unittest.main()
