"""Tests for loop.py: the turn loop's caps, the tool-free wrap-up, the nudges and the repeat guard."""
import unittest

from agent_testkit import AgentCase, final, tool_calls

import prompt  # noqa: E402


class Caps(AgentCase):
    def test_the_wrap_up_offers_no_tools(self):
        self.script(tool_calls(("list_dir", {})), final("Listed once; the rest is unfinished."))
        code, reason, text, totals = self.run_in_process(max_steps=1)
        self.assertEqual((code, reason, text), (1, "the step cap (1) was hit", "Listed once; the rest is unfinished."))
        wrap_up = self.server.requests[1]["body"]
        self.assertNotIn("tools", wrap_up)
        self.assertEqual(wrap_up["messages"][-1], {"role": "user", "content": prompt.WRAP_UP})
        self.assertEqual(totals.usage["tokens_in"], 300)  # the wrap-up's tokens are counted too

    def test_a_failed_wrap_up_gives_the_fixed_text(self):
        self.script(tool_calls(("list_dir", {})), (500, {"error": {"message": "down"}}, {}))
        code, _, text, _ = self.run_in_process(max_steps=1)
        self.assertEqual(code, 1)
        self.assertEqual(text, prompt.FALLBACK.format("the step cap (1) was hit"))
        self.assertEqual(len(self.server.requests), 2)  # the wrap-up is one request, never retried

    def test_the_time_cap(self):
        self.script(tool_calls(("list_dir", {})))
        code, reason, text, _ = self.run_in_process(max_seconds=0.000001)
        self.assertEqual(code, 1)
        self.assertIn("the time cap", reason)
        self.assertEqual(self.server.requests, [])


class Nudges(AgentCase):
    def test_an_announced_action_gets_a_nudge_at_most_twice(self):
        self.script(final("I will read the file now."), final("Let me look."), final("I'll check it."))
        code, _, text, totals = self.run_in_process()
        self.assertEqual((code, text, totals.steps), (0, "I'll check it.", 3))
        sent = self.server.requests[2]["body"]["messages"]
        self.assertEqual([m["content"] for m in sent if m["role"] == "user"][1:], [prompt.NUDGE, prompt.NUDGE])

    def test_a_plain_answer_is_taken_at_once(self):
        self.script(final("The README says the toolbox holds small scripts."))
        self.assertEqual(self.run_in_process()[0:3], (0, "answered", "The README says the toolbox holds small scripts."))


class RepeatGuard(AgentCase):
    def test_a_note_at_the_third_call_and_a_refusal_at_the_fifth(self):
        self.script(tool_calls(("read_file", {"path": "missing.txt"})))
        self.run_in_process(max_steps=6)
        results = self.tool_results()  # the wrap-up request carries all six results
        self.assertEqual(len(results), 6)
        self.assertNotIn("note:", results[1])
        self.assertIn("note: this exact call was made 3 times", results[2])
        self.assertIn("refused: this exact call failed before and this is its 5th time", results[4])

    def test_the_same_call_twenty_times_stops(self):
        self.script(tool_calls(("list_dir", {"path": "."})))
        code, reason, text, _ = self.run_in_process(max_steps=30)
        self.assertEqual((code, reason, text), (1, "the same call was made 20 times", None))
        self.assertEqual(len(self.server.requests), 20)


if __name__ == "__main__":
    unittest.main()
