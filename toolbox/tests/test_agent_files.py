"""Tests for tools/files.py through the Toolset: reading with offset and limit, search, write, edit."""
import os
import unittest

from agent_testkit import AgentCase

from safety import Refused  # noqa: E402
from tools import Toolset  # noqa: E402


class Reading(AgentCase):
    def setUp(self):
        super().setUp()
        self.write(os.path.join(self.workspace, "long.txt"), "".join(f"line {n}\n" for n in range(1, 11)))
        self.tools = Toolset(self.workspace)

    def test_read_file_pages_with_next_offset(self):
        self.assertEqual(self.tools.call("read_file", {"path": "long.txt", "limit": 3}),
                         "1|line 1\n2|line 2\n3|line 3\n[next_offset: 4; the file has 10 lines]")
        self.assertEqual(self.tools.call("read_file", {"path": "long.txt", "offset": 9}), "9|line 9\n10|line 10")
        self.assertIn("no lines from 20", self.tools.call("read_file", {"path": "long.txt", "offset": 20}))

    def test_binary_files_and_bad_offsets_are_refused(self):
        with open(os.path.join(self.workspace, "blob.bin"), "wb") as handle:
            handle.write(b"\x00\x01")
        with self.assertRaisesRegex(Refused, "not a text file"):
            self.tools.call("read_file", {"path": "blob.bin"})
        with self.assertRaisesRegex(Refused, "whole numbers from 1"):
            self.tools.call("read_file", {"path": "long.txt", "offset": 0})

    def test_search_and_list(self):
        self.assertEqual(self.tools.call("search", {"pattern": "line 1\\d"}), "long.txt:10: line 10")
        self.assertEqual(self.tools.call("list_dir", {}), "long.txt\nnotes.txt")


class Writing(AgentCase):
    def setUp(self):
        super().setUp()
        self.tools = Toolset(self.workspace, allow_write=True)
        self.code = os.path.join(self.workspace, "code.py")
        self.write(self.code, "def one():\n    return 1\n\ndef two():\n    return 1\n")

    def test_write_is_off_without_allow_write(self):
        with self.assertRaisesRegex(Refused, "write_file is off"):
            Toolset(self.workspace).call("write_file", {"path": "new.txt", "content": "x"})
        self.assertFalse(os.path.exists(os.path.join(self.workspace, "new.txt")))

    def test_write_stays_inside(self):
        self.assertEqual(self.tools.call("write_file", {"path": "sub/new.txt", "content": "written"}),
                         "wrote 7 characters to sub/new.txt")
        with self.assertRaisesRegex(Refused, "'..' is not allowed"):
            self.tools.call("write_file", {"path": "../outside/new.txt", "content": "no"})

    def test_edit_needs_one_exact_match(self):
        self.assertEqual(self.tools.call("edit_file", {"path": "code.py", "old": "def two():\n    return 1",
                                                       "new": "def two():\n    return 2"}), "replaced 1 match in code.py")
        with open(self.code, encoding="utf-8") as handle:
            self.assertTrue(handle.read().endswith("return 2\n"))

    def test_edit_with_several_matches_says_where(self):
        with self.assertRaisesRegex(Refused, r"matches 2 times \(at lines 2, 5\)"):
            self.tools.call("edit_file", {"path": "code.py", "old": "return 1", "new": "return 3"})

    def test_edit_with_no_match_shows_the_closest_lines(self):
        with self.assertRaises(Refused) as caught:
            self.tools.call("edit_file", {"path": "code.py", "old": "def too():\n    return 1", "new": "x"})
        self.assertIn("was not found. The closest part of the file now:\n2|    return 1\n3|\n4|def two():", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
