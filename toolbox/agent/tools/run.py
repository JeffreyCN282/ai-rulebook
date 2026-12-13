"""run: start one allowed program with a list of arguments. Never a shell.

The program must be named with --allow-cmd. It is looked up on PATH and must not be a file inside
the workspace (the model may have written it) or a Windows batch file (cmd.exe, a shell, runs
those). It runs in the workspace, with no input, for at most --cmd-seconds, and without the
environment variable that holds the API key.
"""
import os
import shutil
import subprocess

from safety import Refused


def run(folder, command, allowed, seconds, env):
    if not (isinstance(command, list) and command and all(isinstance(part, str) for part in command)):
        raise Refused("command must be a list of strings: the program's name, then its arguments")
    name = command[0]
    if name not in allowed:
        raise Refused(f"'{name}' is not an allowed program (allowed: {', '.join(sorted(allowed)) or 'none'})")
    program = shutil.which(name)
    if program is None:
        raise Refused(f"'{name}' was not found on PATH")
    program = os.path.realpath(program)
    if folder.inside(program):
        raise Refused(f"'{name}' resolves to a file inside the workspace")
    if program.lower().endswith((".bat", ".cmd")):
        raise Refused(f"'{name}' is a batch file, which Windows runs through a shell")
    try:
        done = subprocess.run([program] + command[1:], cwd=folder.root, env=env, stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=seconds, text=True, encoding="utf-8",
                              errors="replace", check=False)
    except subprocess.TimeoutExpired:
        raise Refused(f"'{name}' was stopped after {seconds} seconds")
    except OSError as error:
        raise Refused(f"'{name}' could not start: {error.strerror}")
    return f"exit code {done.returncode}\n{done.stdout}{done.stderr}"
