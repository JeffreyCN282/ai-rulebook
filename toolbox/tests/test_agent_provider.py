"""Tests for provider.py: the API request, its retries, and error texts without links, ids or the key."""
import email.utils
import time
import unittest

from agent_testkit import FAKE_KEY, AgentCase, final

import provider  # noqa: E402


class Errors(AgentCase):
    def test_an_api_error_is_printed_without_links_ids_or_the_key(self):
        body = {"error": {"code": 404, "message": "No endpoints match your data policy. Configure: "
                          "https://example.invalid/settings/privacy?account=ab12cd34ef56gh78 (echo " + FAKE_KEY + ")"}}
        self.script((404, body, {}))
        code, out, err = self.run_agent()
        self.assertEqual(code, 3)
        self.assertEqual(out, "")
        self.assertIn("HTTP 404: No endpoints match your data policy. Configure: [link removed]", err)
        for leaked in ("://", "example.invalid", "ab12cd34", FAKE_KEY):
            self.assertNotIn(leaked, err)
        self.assertEqual(len(self.server.requests), 1)  # a 404 is not tried again

    def test_a_redirect_is_never_followed(self):
        self.script((307, "", {"Location": self.base_url + "/elsewhere"}))
        code, _, err = self.run_agent()
        self.assertEqual(code, 3)
        self.assertIn("redirect, which is never followed", err)
        self.assertEqual([r["path"] for r in self.server.requests], ["/v1/chat/completions"])

    def test_a_full_context_says_so(self):
        self.script((400, {"error": {"message": "This model's maximum context length is 8192 tokens"}}, {}))
        code, _, err = self.run_agent()
        self.assertEqual(code, 3)
        self.assertIn("the conversation no longer fits the model's context", err)
        self.assertEqual(len(self.server.requests), 1)

    def test_clean_error_keeps_words_and_drops_ids(self):
        self.assertEqual(provider.clean_error("internationalization failed for req_0123456789abcdefgh at www.example.invalid/x"),
                         "internationalization failed for [id removed] at [link removed]")


class Retries(AgentCase):
    def test_429_and_503_are_tried_again_after_retry_after(self):
        self.script((429, {"error": {"message": "rate limited"}}, {"Retry-After": "0"}),
                    (503, {"error": {"message": "busy"}}, {"Retry-After": "0"}), final("ok"))
        code, out, err = self.run_agent()
        self.assertEqual(code, 0, err)
        self.assertEqual(out, "ok\n")
        self.assertEqual(len(self.server.requests), 3)
        self.assertIn("mini-agent: HTTP 429: rate limited; trying again in 0 s", err)

    def test_after_five_attempts_it_gives_up(self):
        self.script((500, {"error": {"message": "down"}}, {"Retry-After": "0"}))
        code, _, err = self.run_agent()
        self.assertEqual(code, 3)
        self.assertIn("HTTP 500: down (after 5 attempt(s))", err)
        self.assertEqual(len(self.server.requests), 5)

    def test_401_is_not_tried_again(self):
        self.script((401, {"error": {"message": "no auth"}}, {}))
        self.assertEqual(self.run_agent()[0], 3)
        self.assertEqual(len(self.server.requests), 1)

    def test_retry_after_reads_seconds_and_dates(self):
        self.assertEqual(provider.retry_after("7"), 7.0)
        self.assertEqual(provider.retry_after("99999"), provider.RETRY_WAIT_CAP)
        self.assertIsNone(provider.retry_after("soon"))
        in_ten = email.utils.formatdate(time.time() + 10, usegmt=True)
        self.assertTrue(8 <= provider.retry_after(in_ten) <= 10)


if __name__ == "__main__":
    unittest.main()
