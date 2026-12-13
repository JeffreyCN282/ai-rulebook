# <Role name>

> <One sentence: what this agent is for.>

**Use it when:** <the situations this role fits>.
**Not for:** <near misses, and which role to use instead>.
**Model and effort:** <the default, and when to go up or down>.

## What the coordinator fills in

| Slot | What goes there |
|---|---|
| `{GOAL}` | The outcome, in one or two sentences, and why it matters |
| `{CONTEXT}` | Links to the issue/PR/files; what is already known or ruled out |
| `{WORKSPACE}` | Where the agent works (its own checkout/folder), and what it must never touch |
| `{DONE_WHEN}` | The observable result that ends the task |
| `{TIME}` | When the run started, how long it may take, and what to do near the end: finish what is done cleanly, or say what more time would buy. Faults in the environment (a stuck lock, a dead network, a missing tool) go one line each into problems.log in the workspace, then the agent goes on or stops as the rules say |
| `{PROJECT_RULES}` | The project's overlay: its verify steps, review checklist, machine rules |
| `{REVIEW_CHECKS}` | (Rows that change code.) The review checklist items the files the task will touch trigger, made before any code with the toolbox's checks-before-coding recipe |

## The prompt

```text
<The generic prompt, written to the agent in the second person. It starts with the role and the goal
slots, then the working rules, then the traps as rules, then the report format. Leave out what the
common block (agents/common.md) already says; add only how a shared rule applies to this role.>
```

## Tools

<Which [toolbox](../../toolbox/README.md) pieces or recipes this role runs, and at which step of the
prompt: "step 2: `pr-shape <N>` before reading the diff". Name only pieces that exist. Leave this part
out if the role does no mechanical work.>

## The report it returns

<The exact shape: what was done, the evidence (commands and their real output), Verified / Not verified,
what was left, what it cleaned up.>

## Traps this role has hit

Each one is a short story in general terms and the rule it became. These are why the prompt says what it says.

- **<Trap>:** <what went wrong, generically>. Rule: <the rule>.

## Before it says "done"

- [ ] <checks the agent runs on itself before reporting>

## Sources

<Public sources this row draws on (links), and "distilled from N agent runs" for our own history.>
