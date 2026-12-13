"""Tests for the pre-push recipe and the scanners' summary line, on temporary git repositories.

The recipe is a POSIX sh script; these tests run it with the `sh` on PATH (skipped when there is
none). Their contracts: exit codes 0 clean, 1 found, 2 usage or tool error; the range it scanned is
printed; a branch that merged its base in is judged on what it adds over the base only; nothing is
pushed unless the scan was clean.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from helpers import TOOLBOX, GitRepos, load_piece, run_main

SH = shutil.which("sh")
RECIPE = os.path.join(TOOLBOX, "recipes", "pre-push.sh")
ZERO_WIDTH = chr(0x200B)  # built at run time: this file holds no invisible character


def run_recipe(folder, *args, words=None):
    env = dict(os.environ, PYTHON=sys.executable)
    env.pop("WORDS", None)
    if words is not None:
        env["WORDS"] = words
    done = subprocess.run([SH, RECIPE] + list(args), cwd=folder, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", check=False)
    return done.returncode, done.stdout, done.stderr


@unittest.skipIf(SH is None, "no POSIX sh on PATH")
class PrePush(unittest.TestCase):
    def setUp(self):
        self.repos = GitRepos()
        self.addCleanup(self.repos.cleanup)
        self.repos.commit({"a.txt": "base\n"}, "base")
        self.repos.git(self.repos.checkout, "push", "--quiet", "origin", "main")

    def branch(self, files):
        return self.repos.commit(files, "topic", branch="topic", start="main")

    def test_clean_branch_exits_0_and_says_what_it_scanned(self):
        self.branch({"b.txt": "plain text\n"})
        code, _, err = run_recipe(self.repos.checkout)
        self.assertEqual(code, 0, err)
        self.assertIn("what HEAD adds over origin/main (1 commit(s))", err)
        self.assertIn("nothing found (1 file(s), 1 line(s) added scanned)", err)

    def test_finding_exits_1(self):
        self.branch({"b.txt": f"zero{ZERO_WIDTH}width\n"})
        code, out, err = run_recipe(self.repos.checkout)
        self.assertEqual(code, 1, err)
        self.assertIn("b.txt:1:5: zero-width character U+200B", out)
        self.assertIn("nothing was pushed", err)

    def test_missing_words_file_is_one_line_and_exit_2(self):
        self.branch({"b.txt": "plain\n"})
        code, out, err = run_recipe(self.repos.checkout, words=os.path.join(self.repos.root, "nope.txt"))
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", err)
        self.assertNotIn("nothing found", err + out)
        self.assertIn("does not exist", err)

    def test_first_push_finds_what_a_later_commit_deleted(self):
        # Today's tree and the branch's diff are clean; the history is not.
        self.branch({"b.txt": f"zero{ZERO_WIDTH}width\n"})
        self.repos.commit({"b.txt": "plain\n"}, "clean it", branch="topic")
        code, _, err = run_recipe(self.repos.checkout)
        self.assertEqual(code, 0, err)
        code, out, err = run_recipe(self.repos.checkout, "--first-push")
        self.assertEqual(code, 1, err)
        self.assertIn(":b.txt:1:5: zero-width character U+200B", out)
        self.assertIn("first push: scanning every line any commit added", err)
        self.assertIn("something was found in the history", err)

    def test_first_push_takes_no_range(self):
        code, _, err = run_recipe(self.repos.checkout, "--first-push", "origin/main..HEAD")
        self.assertEqual(code, 2)
        self.assertIn("takes no range", err)

    def test_unknown_option_exits_2(self):
        code, _, err = run_recipe(self.repos.checkout, "--bogus")
        self.assertEqual(code, 2)
        self.assertIn("unknown option", err)

    def test_a_merged_in_base_is_not_reported(self):
        # The base gets a line with a finding after the branch started; the branch merges it in.
        # Scanning what the branch adds over the base must not report the base's own line.
        self.branch({"b.txt": "plain\n"})
        self.repos.commit({"c.txt": f"base{ZERO_WIDTH}line\n"}, "base adds", branch="main")
        self.repos.git(self.repos.checkout, "push", "--quiet", "origin", "main")
        self.repos.git(self.repos.checkout, "checkout", "--quiet", "topic")
        self.repos.git(self.repos.checkout, "merge", "--quiet", "--no-edit", "main")
        self.repos.git(self.repos.checkout, "fetch", "--quiet", "origin")
        code, _, err = run_recipe(self.repos.checkout)
        self.assertEqual(code, 0, err)

    def test_a_stale_base_is_named(self):
        self.branch({"b.txt": "plain\n"})
        self.repos.commit({"c.txt": "newer base\n"}, "base adds", branch="main")
        self.repos.git(self.repos.checkout, "checkout", "--quiet", "topic")
        self.repos.git(self.repos.checkout, "merge", "--quiet", "--no-edit", "main")
        # origin/main was never updated: the merge brings in a commit it does not have.
        code, _, err = run_recipe(self.repos.checkout)
        self.assertEqual(code, 0, err)
        self.assertIn("is stale: run with --fetch", err)
        self.repos.git(self.repos.checkout, "push", "--quiet", "origin", "main")
        code, _, err = run_recipe(self.repos.checkout, "--fetch")
        self.assertNotIn("is stale", err)

    def test_then_push_pushes_only_when_clean(self):
        self.branch({"b.txt": f"bad{ZERO_WIDTH}\n"})
        code, _, _ = run_recipe(self.repos.checkout, "--then-push", "origin", "topic")
        self.assertEqual(code, 1)
        remote_branches = self.repos.git(self.repos.origin, "branch", "--list", "topic")
        self.assertEqual(remote_branches, "")
        self.repos.commit({"b.txt": "good\n"}, "fix", branch="topic")
        code, _, err = run_recipe(self.repos.checkout, "--then-push", "origin", "topic")
        self.assertEqual(code, 0, err)
        self.assertIn("topic", self.repos.git(self.repos.origin, "branch", "--list", "topic"))


class ScannerSummary(unittest.TestCase):
    """Each scanner always prints one summary line on standard error, also when clean."""

    def test_both_scanners_count_files_and_lines(self):
        folder = tempfile.mkdtemp(prefix="toolbox-test-")
        self.addCleanup(shutil.rmtree, folder)
        with open(os.path.join(folder, "a.txt"), "w", encoding="utf-8") as handle:
            handle.write("one\ntwo\n")
        for name in ("scan-for-secrets", "scan-control-chars"):
            with self.subTest(scanner=name):
                code, out, err = run_main(load_piece(name), [folder])
                self.assertEqual((code, out), (0, ""))
                self.assertIn("nothing found (1 file(s), 2 line(s) of text scanned)", err)

    def test_missing_words_file_is_a_tool_error(self):
        code, _, err = run_main(load_piece("scan-for-secrets"), [TOOLBOX + "/README.md", "--words",
                                                                 os.path.join(TOOLBOX, "no-such-words.txt")])
        self.assertEqual(code, 4)
        self.assertIn("could not be read", err)
        self.assertNotIn("nothing found", err)


if __name__ == "__main__":
    unittest.main()
