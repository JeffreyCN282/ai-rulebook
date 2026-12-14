#!/usr/bin/env python3
"""mini-agent: a small agent that runs any model behind an OpenAI-compatible chat API, with tools
that cannot leave one folder. It can take on any role of the rulebook.

It sends your task to the model with its tools, runs the tool calls inside --workspace, sends the
results back, and repeats until the model answers without a tool call or a cap is hit. The answer
goes to standard output; one summary line (steps, tool calls, tokens and cost) to standard error.
It is NOT a sandbox: for untrusted work, run it in a container or a VM. The whole story, with when
to use it and when not: toolbox/agent/README.md.

Usage
  agent.py --model meta/muse-ember-1.1:free --key-file ~/.config/openrouter.key
           --workspace ./public-docs --task "List the files and sum up the README"
  agent.py --model MODEL --key-env API_KEY --workspace ./src --role code-reviewer --slots slots.json
  agent.py --model MODEL --key-file FILE --workspace ./src --task-file task.txt
           --allow-write --allow-cmd git --allow-cmd pytest --transcript run.jsonl --verbose
  agent.py --list-roles

Tools: list_dir, read_file, search always; write_file and edit_file with --allow-write; run with
--allow-cmd NAME (no shell); fetch_url with --allow-fetch. A role never turns a tool on.

Reads: the workspace (through the tools), --task-file, --system-file, --slots, the role's files, the key.
Changes: files in the workspace only with --allow-write, and only files the model read first; the
--transcript file (inside the workspace, hidden from the model's file tools).
Calls: POST <base-url>/chat/completions; with --allow-fetch, the pages the model asks for; the
programs named with --allow-cmd. The key goes only into the API request's Authorization header.
Exit codes: 0 answered (or --list-roles), 1 a cap was hit, 2 bad command line, no key or an
unfilled slot, 3 the API failed.
"""
import argparse
import os
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # its parts, from any folder, under -I

import loop  # noqa: E402
import prompt  # noqa: E402
import roles  # noqa: E402
from provider import ApiFailed  # noqa: E402
from safety import Refused, Usage  # noqa: E402
from tools import Toolset  # noqa: E402
from transcript import Totals, Transcript  # noqa: E402

USAGE, API_FAILED = 2, 3
DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"
RULEBOOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOOPBACK = {"127.0.0.1", "::1", "localhost"}


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add = parser.add_argument
    add("--model", help="the model's id at the API, e.g. meta/muse-ember-1.1:free")
    add("--base-url", default=DEFAULT_BASE_URL, help=f"the API's base URL (default {DEFAULT_BASE_URL})")
    key = parser.add_mutually_exclusive_group()
    key.add_argument("--key-file", metavar="PATH", help="a file holding the API key (outside --workspace)")
    key.add_argument("--key-env", metavar="NAME", help="an environment variable holding the API key")
    task = parser.add_mutually_exclusive_group()
    task.add_argument("--task", metavar="TEXT", help="the task, as text (optional with --role)")
    task.add_argument("--task-file", metavar="PATH", help="a file holding the task")
    add("--workspace", metavar="DIR", help="the only folder the tools may touch")
    add("--role", metavar="NAME", help="take on the rulebook's role NAME (agents/roles/NAME.md)")
    add("--rulebook", metavar="DIR", default=RULEBOOK, help="the rulebook's folder (default: this repository)")
    add("--slot", metavar="NAME=VALUE", action="append", default=[], help="fill the role's {NAME} slot")
    add("--slots", metavar="FILE", help="a JSON object of slot names and values")
    add("--list-roles", action="store_true", help="print every role and its purpose, then stop")
    add("--system-file", metavar="PATH", help="your own brief, added below the built-in one")
    add("--allow-write", action="store_true", help="offer write_file and edit_file")
    add("--allow-cmd", metavar="NAME", action="append", default=[], help="a program `run` may start (repeat for more)")
    add("--allow-fetch", action="store_true", help="offer fetch_url: GET public web pages")
    add("--allow-host", metavar="HOST", action="append", default=[], help="a private host fetch_url may still reach")
    add("--cmd-seconds", type=int, default=60, help="the longest a program may run (default 60)")
    add("--max-steps", type=int, default=30, help="the most answers to ask for (default 30)")
    add("--max-seconds", type=float, default=1800, help="the longest the whole run may take (default 1800)")
    add("--transcript", metavar="FILE", help="write every message as JSON Lines to FILE, in --workspace")
    add("--verbose", action="store_true", help="one line per tool call on standard error")
    add("--reasoning", action="store_true",
        help="ask the model to send its thinking (OpenRouter's `reasoning`); kept in --transcript only")
    args = parser.parse_args(argv)
    if args.list_roles:
        return args
    needed = {"--model": args.model, "--workspace": args.workspace, "--key-file or --key-env": args.key_file or args.key_env,
              "--task, --task-file or --role": args.task or args.task_file or args.role}
    missing = [option for option, value in needed.items() if not value]
    if missing:
        raise Usage("missing: " + "; ".join(missing) + " (see --help)")
    if args.max_steps < 1 or args.cmd_seconds < 1 or args.max_seconds <= 0:
        raise Usage("--max-steps, --cmd-seconds and --max-seconds must be positive")
    return args


def check_api(args, folder):
    """The base URL and the key's place, checked without reading the key (swarm.py uses it too)."""
    url = urllib.parse.urlsplit(args.base_url)
    if url.scheme not in ("https", "http") or not url.hostname:
        raise Usage("--base-url must be an http or https URL")
    if url.scheme == "http" and url.hostname not in LOOPBACK:
        raise Usage("--base-url over plain http is allowed only to this computer (127.0.0.1): the key would travel unencrypted")
    if args.key_file:
        if not os.path.isfile(args.key_file):
            raise Usage("--key-file is not a file")
        if folder.inside(os.path.realpath(args.key_file)):
            raise Usage("--key-file is inside --workspace, where the model could read it")
    elif args.key_env not in os.environ:
        raise Usage(f"the environment variable {args.key_env} is not set")


def check_setup(args):
    """Every check that needs no network and no key value; returns the run's tools."""
    if not os.path.isdir(args.workspace):
        raise Usage(f"--workspace {args.workspace} is not a folder")
    toolset = Toolset(args.workspace, args.allow_write, args.allow_cmd, args.cmd_seconds, args.key_env,
                      args.allow_fetch, args.allow_host)
    check_api(args, toolset.folder)
    if args.transcript:
        try:
            args.transcript = toolset.folder.resolve(args.transcript)
        except Refused as refusal:
            raise Usage(f"--transcript: {refusal}")
        toolset.folder.hide(args.transcript)  # the model's tools act as if the record did not exist
    return toolset


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):  # a model's answer may hold any character
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    totals = Totals()
    try:
        args = parse_args(argv)
        if args.list_roles:
            roles.list_roles(args.rulebook)
            return loop.ANSWERED
        toolset = check_setup(args)
        brief = roles.role_brief(args.rulebook, args.role, args.slots, args.slot) if args.role else None
        own = roles.read_text(args.system_file, "--system-file") if args.system_file else None
        task = args.task if args.task is not None else (
            roles.read_text(args.task_file, "--task-file") if args.task_file else prompt.DEFAULT_TASK)
        messages = [{"role": "system", "content": prompt.build(brief, own, args.allow_write)}, {"role": "user", "content": task}]
        transcript = Transcript(args.transcript)
        for message in messages:
            transcript.write(0, message)
        code, reason, text = loop.run_loop(args, toolset, messages, transcript, totals)
    except Usage as problem:
        print(f"mini-agent: {problem}", file=sys.stderr)
        return USAGE
    except ApiFailed as problem:
        print(totals.summary(f"the API failed: {problem}"), file=sys.stderr)
        return API_FAILED
    if text is not None:
        print(text)
    print(totals.summary(reason), file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
