"""Tests for tb.py, the toolbox's one entry point: it lists every piece, shows a piece's help, and
runs a piece by its name with the piece's own exit code."""
import contextlib
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import shutil
import unittest

from helpers import TOOLBOX
from test_index import names_in

TB = os.path.join(TOOLBOX, "tb.py")
spec = importlib.util.spec_from_file_location("tb", TB)
tb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tb)


def call(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = tb.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class Tb(unittest.TestCase):
    def test_list_names_every_piece_once_with_a_line(self):
        code, out, _ = call("list")
        self.assertEqual(code, 0)
        listed = {line.split()[1] for line in out.splitlines()}
        everything = names_in("components", ".py") | names_in("recipes", ".sh") | names_in("flows", ".py")
        everything |= {"mini-agent"}
        self.assertEqual(listed, everything)
        for line in out.splitlines():
            self.assertGreater(len(line.split(None, 2)), 2, f"no description: {line}")

    def test_list_filters_and_shows_usage(self):
        _, out, _ = call("list", "queue-next", "--usage")
        self.assertIn("component queue-next", out)
        self.assertIn("queue-next.py queue.txt --done queue.done", out)
        self.assertNotIn("pr-head ", out.split("\n")[0])

    def test_help_prints_the_whole_doc(self):
        code, out, _ = call("help", "pre-push")
        self.assertEqual(code, 0)
        self.assertIn("recipe pre-push", out)
        self.assertIn("--then-push", out)

    def test_unknown_piece_is_a_usage_error(self):
        self.assertEqual(call("no-such-piece")[0], 2)
        self.assertEqual(call("help", "no-such-piece")[0], 2)

    def test_runs_a_piece_and_passes_its_exit_code(self):
        folder = tempfile.mkdtemp(prefix="toolbox-test-")
        self.addCleanup(shutil.rmtree, folder)
        queue = os.path.join(folder, "queue.txt")
        with open(queue, "w", encoding="utf-8") as handle:
            handle.write("12 " + "a" * 40 + "\n")
        done = subprocess.run([sys.executable, "-I", TB, "queue-next", queue, "--done", queue + ".done"],
                              capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('"number": 12', done.stdout)
        with open(queue + ".done", "w", encoding="utf-8") as handle:
            handle.write("12 " + "a" * 40 + "\n")
        done = subprocess.run([sys.executable, "-I", TB, "queue-next", queue, "--done", queue + ".done"],
                              capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 1)


if __name__ == "__main__":
    unittest.main()
