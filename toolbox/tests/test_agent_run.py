"""Tests for tools/run.py: only allowed programs, an argument list and never a shell."""
import os
import shutil
import unittest
from unittest import mock

from agent_testkit import FAKE_KEY, AgentCase

from safety import Refused  # noqa: E402
from tools import Toolset  # noqa: E402


class Run(AgentCase):
    def test_run_is_off_without_allow_cmd(self):
        with self.assertRaisesRegex(Refused, r"run is off \(start the agent with --allow-cmd\)"):
            Toolset(self.workspace).call("run", {"command": ["git", "--version"]})

    def test_a_program_not_allowed_is_refused(self):
        with self.assertRaisesRegex(Refused, r"'git' is not an allowed program \(allowed: python\)"):
            Toolset(self.workspace, allow_cmds=["python"]).call("run", {"command": ["git", "--version"]})

    def test_an_allowed_program_runs_in_the_workspace_without_a_shell(self):
        if shutil.which("git") is None:
            self.skipTest("git is not on PATH")
        tools = Toolset(self.workspace, allow_cmds=["git"])
        self.assertTrue(tools.call("run", {"command": ["git", "--version"]}).startswith("exit code 0\ngit version"))
        with self.assertRaisesRegex(Refused, "must be a list of strings"):
            tools.call("run", {"command": "git --version"})

    def test_programs_do_not_get_the_key_variable(self):
        with mock.patch.dict(os.environ, {"MINI_AGENT_TEST_KEY": FAKE_KEY}):
            tools = Toolset(self.workspace, hidden_env="MINI_AGENT_TEST_KEY")
        self.assertNotIn("MINI_AGENT_TEST_KEY", tools.env)


if __name__ == "__main__":
    unittest.main()
