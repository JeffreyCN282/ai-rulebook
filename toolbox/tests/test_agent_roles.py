"""Tests for roles.py, with a fake row in a temporary rulebook folder (and the real rulebook's list)."""
import json
import os
import subprocess
import sys
import unittest

from agent_testkit import AGENT, AgentCase, final

import prompt  # noqa: E402


class Roles(AgentCase):
    def setUp(self):
        super().setUp()
        self.rulebook = os.path.join(self.root, "rulebook")
        roles = os.path.join(self.rulebook, "agents", "roles")
        os.makedirs(roles)
        self.write(os.path.join(roles, "test-row.md"), "# Test row\n\n> A fake row for tests.\n\n"
                   "## What the coordinator fills in\n\n```text\nnot this {OTHER}\n```\n\n## The prompt\n\n"
                   "```text\nYou are a tester. Find {GOAL} in {WORKSPACE}.\n```\n\n## Tools\n\n```text\nnor this\n```\n")
        self.write(os.path.join(roles, "_TEMPLATE.md"), "# <Role name>\n\n> <One sentence>\n")
        self.write(os.path.join(self.rulebook, "agents", "voice.md"), "# Voice\n\n```text\nWrite terse.\n```\n")
        self.slots = os.path.join(self.root, "slots.json")
        self.write(self.slots, json.dumps({"WORKSPACE": "the workspace", "UNUSED": "fine"}))

    def role(self, *extra):
        return self.run_agent("--rulebook", self.rulebook, "--role", "test-row", *extra, task=None)

    def test_a_role_prompt_with_its_slots_filled(self):
        self.script(final("ok"))
        code, _, err = self.role("--slots", self.slots, "--slot", "GOAL=bugs {WORKSPACE}")
        self.assertEqual(code, 0, err)
        messages = self.server.requests[0]["body"]["messages"]
        # The safety prompt stays on top; common.md is absent and skipped; a value is never filled again.
        self.assertEqual(messages[0]["content"], prompt.SAFETY + "\n\nYour brief: the role you take on.\n"
                         "You are a tester. Find bugs {WORKSPACE} in the workspace.\n\nWrite terse.")
        self.assertEqual(messages[1]["content"], prompt.DEFAULT_TASK)

    def test_common_rules_go_between_the_row_and_the_voice(self):
        self.write(os.path.join(self.rulebook, "agents", "common.md"), "# Common\n\n```text\nShared rules.\n```\n")
        self.script(final("ok"))
        self.assertEqual(self.role("--slots", self.slots, "--slot", "GOAL=x")[0], 0)
        self.assertTrue(self.server.requests[0]["body"]["messages"][0]["content"].endswith(
            "in the workspace.\n\nShared rules.\n\nWrite terse."))

    def test_an_unfilled_slot_is_refused_before_any_request(self):
        self.script(final("never asked"))
        code, _, err = self.role("--slot", "GOAL=bugs")
        self.assertEqual(code, 2)
        self.assertIn("unfilled slots: {WORKSPACE}", err)
        self.assertEqual(self.server.requests, [])

    def test_a_slot_with_a_control_character_is_refused(self):
        for value in ("bugs\x1b[2J", "bugs\u202e"):
            with self.subTest(repr(value)):
                code, _, err = self.role("--slots", self.slots, "--slot", "GOAL=" + value)
                self.assertEqual(code, 2)
                self.assertIn("slot GOAL: the value holds a control or invisible character", err)

    def test_an_unknown_role_is_refused(self):
        code, _, err = self.run_agent("--rulebook", self.rulebook, "--role", "../roles/x")
        self.assertEqual(code, 2)
        self.assertIn("a role's name is lower case letters, digits and -", err)

    def test_list_roles(self):
        done = subprocess.run([sys.executable, "-I", AGENT, "--list-roles", "--rulebook", self.rulebook],
                              capture_output=True, text=True, encoding="utf-8", check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.split(), ["test-row", "A", "fake", "row", "for", "tests."])

    def test_the_real_rulebook_lists_its_roles(self):
        done = subprocess.run([sys.executable, "-I", AGENT, "--list-roles"], capture_output=True, text=True,
                              encoding="utf-8", check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("web-researcher", done.stdout)


if __name__ == "__main__":
    unittest.main()
