"""roles: take on a role of the rulebook (agents/roles/NAME.md) and fill its slots.

The brief is the first text block under "## The prompt" in the role's file, then the first text
block of agents/common.md (skipped when that file is absent) and of agents/voice.md. Its {NAME}
slots are filled from --slots FILE.json and --slot NAME=VALUE (the later wins), once: a value is
never read as a slot. It refuses to start while any slot is unfilled. A role never grants a
permission: the tools come only from the --allow-* flags.
"""
import json
import os
import re

from safety import Usage, hidden_character

SLOT = re.compile(r"\{([A-Z][A-Z0-9_]*)\}")  # a row's slot: {GOAL}, {DONE_WHEN}


def read_text(path, option):
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except OSError as error:
        raise Usage(f"{option} {path} could not be read ({error.strerror})")


def first_text_block(path, under=None):
    """The first ```text block of a Markdown file (after the line `under`, when given), or None."""
    text = read_text(path, "the rulebook file")
    if under is not None:
        text = text.split("\n" + under + "\n", 1)[1] if "\n" + under + "\n" in text else ""
    match = re.search(r"^```text\n(.*?)^```", text, re.S | re.M)
    return match.group(1).rstrip() if match else None


def list_roles(rulebook):
    """Print each role's name and its one-line purpose (the "> " line under its title)."""
    folder = os.path.join(rulebook, "agents", "roles")
    if not os.path.isdir(folder):
        raise Usage(f"no agents/roles folder in {rulebook}")
    for name in sorted(os.listdir(folder)):
        if name.endswith(".md") and not name.startswith("_"):
            with open(os.path.join(folder, name), encoding="utf-8") as handle:
                purpose = next((line[2:].strip() for line in handle if line.startswith("> ")), "")
            print(f"{name[:-3]:<22} {purpose}")


def load_slots(slots_file, pairs):
    """The slot values from the JSON file and then the NAME=VALUE pairs, each checked."""
    slots = {}
    if slots_file:
        try:
            slots = json.loads(read_text(slots_file, "--slots"))
        except ValueError:
            raise Usage("--slots is not valid JSON")
        if not isinstance(slots, dict):
            raise Usage("--slots must hold one JSON object of names and values")
    for pair in pairs:
        name, equals, value = pair.partition("=")
        if not equals:
            raise Usage(f"--slot {name}: write it as NAME=VALUE")
        slots[name] = value
    for name, value in slots.items():
        if not SLOT.fullmatch("{" + str(name) + "}") or not isinstance(value, str):
            raise Usage(f"slot {name}: names are capitals, digits and _, values are text")
        bad = hidden_character(value, allowed="\n\t")  # any other one could hide text from a reader
        if bad:
            raise Usage(f"slot {name}: the value holds a control or invisible character (U+{ord(bad):04X})")
    return slots


def role_brief(rulebook, role, slots_file=None, pairs=()):
    """The role's prompt, then common.md's and voice.md's when present, with every slot filled."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", role):
        raise Usage(f"--role {role}: a role's name is lower case letters, digits and -")
    agents = os.path.join(rulebook, "agents")
    row = os.path.join(agents, "roles", role + ".md")
    if not os.path.isfile(row):
        raise Usage(f"there is no role named {role} in {rulebook} (see --list-roles)")
    blocks = [first_text_block(row, "## The prompt")]
    if blocks[0] is None:
        raise Usage(f"{role}.md has no text block under '## The prompt'")
    for extra in ("common.md", "voice.md"):
        if os.path.isfile(os.path.join(agents, extra)):
            blocks.append(first_text_block(os.path.join(agents, extra)))
    text = "\n\n".join(block for block in blocks if block)
    slots = load_slots(slots_file, pairs)
    unfilled = sorted(set(SLOT.findall(text)) - set(slots))
    if unfilled:
        raise Usage("unfilled slots: " + ", ".join("{" + name + "}" for name in unfilled)
                    + " (fill them with --slot NAME=VALUE or --slots FILE)")
    return SLOT.sub(lambda match: slots[match.group(1)], text)
