"""Tests for tools/web.py: fetch_url is off by default, refuses private addresses, and returns text."""
import unittest

from agent_testkit import AgentCase

from safety import Refused  # noqa: E402
from tools import Toolset  # noqa: E402
from tools.web import PageText  # noqa: E402


class Fetch(AgentCase):
    def page(self, path="/page"):
        return self.base_url.replace("/v1", path)

    def test_fetch_is_off_by_default(self):
        with self.assertRaisesRegex(Refused, "fetch_url is off"):
            Toolset(self.workspace).call("fetch_url", {"url": self.page()})
        self.assertEqual(self.server.fetches, [])

    def test_a_private_address_and_other_schemes_are_refused(self):
        tools = Toolset(self.workspace, allow_fetch=True)
        with self.assertRaisesRegex(Refused, "'127.0.0.1' is a private or local address"):
            tools.call("fetch_url", {"url": self.page()})
        with self.assertRaisesRegex(Refused, "only http and https URLs"):
            tools.call("fetch_url", {"url": "file:///etc/hosts"})
        self.assertEqual(self.server.fetches, [])

    def test_an_allowed_host_gives_text_without_html_cookies_or_key(self):
        tools = Toolset(self.workspace, allow_fetch=True, allow_hosts=["127.0.0.1"])
        text = tools.call("fetch_url", {"url": self.page("/hop")})
        self.assertEqual(text.splitlines()[1:], ["Title", "First line.", "Second line."])
        self.assertEqual([f["path"] for f in self.server.fetches], ["/hop", "/page"])
        self.assertEqual({(f["authorization"], f["cookie"]) for f in self.server.fetches}, {(None, None)})

    def test_page_text_drops_scripts_and_styles(self):
        page = PageText()
        page.feed("<style>x{}</style><p>Kept</p><script>dropped()</script><div>Also kept</div>")
        self.assertEqual(page.text(), "Kept\nAlso kept")


if __name__ == "__main__":
    unittest.main()
