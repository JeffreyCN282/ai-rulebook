"""The index (toolbox/README.md) lists exactly what is in the three folders, and its links work.

An agent reads the index once and trusts it. A component that is not listed is invisible; a row for
a piece that was moved or deleted sends people to nothing. This test fails in both cases.
"""
import os
import re
import unittest

from helpers import TOOLBOX

README = os.path.join(TOOLBOX, "README.md")
ROW = re.compile(r"^\| \[([a-z0-9-]+)\]\(([^)]+)\) \|")
LINK = re.compile(r"\]\(([^)]+)\)")


def read_index():
    with open(README, encoding="utf-8") as handle:
        return handle.read()


def table_rows(text, heading):
    """{name: link} for the rows of the table under '## heading' (up to the next '## ')."""
    section = text.split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]
    rows = {}
    for line in section.splitlines():
        match = ROW.match(line)
        if match:
            rows[match.group(1)] = match.group(2)
    return rows


def names_in(folder, extension):
    path = os.path.join(TOOLBOX, folder)
    return {name[:-len(extension)] for name in os.listdir(path) if name.endswith(extension)}


class Index(unittest.TestCase):
    def setUp(self):
        self.text = read_index()

    def check(self, heading, folder, extension):
        listed = set(table_rows(self.text, heading))
        present = names_in(folder, extension)
        self.assertEqual(sorted(present - listed), [], f"in {folder}/ but not in the {heading} table")
        self.assertEqual(sorted(listed - present), [], f"in the {heading} table but not in {folder}/")

    def test_components_table_matches_the_folder(self):
        self.check("Components", "components", ".py")

    def test_recipes_table_matches_the_folder(self):
        self.check("Recipes", "recipes", ".sh")

    def test_flows_table_matches_the_folder(self):
        self.check("Flows", "flows", ".py")

    def test_agent_table_lists_the_agent_and_its_page(self):
        self.assertEqual(table_rows(self.text, "Agent"), {"mini-agent": "agent/README.md"})
        self.assertTrue(os.path.exists(os.path.join(TOOLBOX, "agent", "agent.py")))

    def test_every_recipe_and_flow_has_its_page(self):
        for folder, extension in (("recipes", ".sh"), ("flows", ".py")):
            for name in names_in(folder, extension):
                with self.subTest(piece=f"{folder}/{name}"):
                    self.assertTrue(os.path.exists(os.path.join(TOOLBOX, folder, name + ".md")))

    def test_every_relative_link_in_the_index_exists(self):
        for target in LINK.findall(self.text):
            if "://" in target:
                continue
            with self.subTest(link=target):
                path = os.path.join(TOOLBOX, target.split("#", 1)[0])
                self.assertTrue(os.path.exists(path), f"{target} does not exist")


if __name__ == "__main__":
    unittest.main()
