<sub>[AI Rulebook](README.md) › Checks</sub>

# Checks an agent can't fool

**How much work you can safely hand to an agent depends on how good your checks are. This page says
which checks to have, in what order, and how to keep an agent from passing them without doing the work.**

An agent that works for hours makes hundreds of small decisions nobody sees. Give the same task twice
and you can get two results that both look right: one moves every user to the new system, the other
moves only new users, or logs everyone out. Reading every line at the end doesn't scale. What scales is
a set of checks that pass or fail along the way, so a wrong turn fails early and the agent has to find
another way.

A rule nobody wrote down as a check doesn't exist. "I would have tested that" is a check you still
haven't written.

## What makes a check useful to an agent

| Property | Why the agent needs it |
|---|---|
| **One step to run** | One command, written where the agent reads it (the rules file, the brief). If running it takes three manual steps, it gets skipped. |
| **A clear pass or fail** | An exit code and a result line. "Looks fine" output gives the agent nothing to act on. |
| **A useful failure** | "Expected total 40, got 45", not "assertion failed". The failure message is the agent's next prompt. |
| **The same answer every time** | A check that sometimes fails teaches the agent to rerun it. A flaky check is a bug ([flake hunter](agents/roles/flake-hunter.md)). |
| **Fast** | A check that runs at every step has to take seconds. Leave the slow ones to CI, and say which ones you left there. |
| **Proven to fail** | Break the code once on purpose and watch the check go red. A check that has never failed may not be able to. |

## The ladder, cheapest first

Turn the lower rungs on before you write the higher ones. Each catches a class of mistake the ones
below it can't.

| Rung | What it catches | The agent's trap at this rung |
|---|---|---|
| **Types, lint, build** | Whole classes of mistakes, in seconds, on every change | None: it's free and mechanical. Turn it on first, and run it on every edit. |
| **Unit tests** | One function's logic, edge cases | The agent can be wrong the same way in the code and in the test it writes afterwards. Both pass. Give exact inputs and outputs, write the test first, and watch it fail. |
| **Integration tests** | Parts that talk to each other, through real services (a real database in a container, a real file system) | A mock agrees with whatever the code expects. Mock only what you can't control (a paid API, a third party), and prefer that service's own test mode. |
| **End-to-end tests** | A real user's journey through the running product | Hardest to fool, so they carry the contract: "don't change the test, make it pass". Check the result at several points along the journey, not only at the end. |
| **Property tests** | Rules that hold for every input, tried on many generated ones | The agent can write them; a person chooses which properties matter. |
| **Differential tests** | A rewrite or migration that must behave as before: the same input goes to the old and the new code, and the outputs must match | Record the old code's answers before any change, then compare against them. |
| **Model checking** | Concurrency and distributed designs (locks, queues, retries, two writers) with too many orderings to test by hand | The agent can write the specification. Break the design on purpose once to see the checker complain, or a passing checker proves nothing. |

Unit tests can all pass while the feature is broken. For any change a user meets, at least one check
comes from the top half of the ladder: the running product, a real journey, or an independent
implementation (a reference client, server or library: a product tested only against itself can share
both sides' mistake).

### Property tests: four patterns that cover most cases

- **Round trip:** decode(encode(x)) equals x. Save and load, export and import, serialise and parse.
- **Boundaries:** empty, one, the largest allowed, one past it, non-ASCII, right-to-left text, odd names.
- **Idempotence:** doing it twice equals doing it once. Retries, resumes, syncs, migrations run again.
- **Consistency:** two ways of getting the same answer agree. A fast path and a slow one, a cache and its
  source, a count and the list it counts.

Pair them: a round trip alone passes when both sides drop the same field. Add a boundary set or a
consistency check beside it.

### End-to-end tests: which journeys

- Pick the journeys you'd want to be woken up for if they broke. Ask the agent to list them; read the
  list yourself before any test is written.
- Seed the data the journey needs. Never depend on what happens to be in a shared environment.
- Find elements by their label or role, the way a user does, not by layout position or generated names.
- Keep each run sealed off: its own data folder, its own server on the loopback address, nothing shared
  between tests, so they can run in parallel.
- Wait for a condition (the row appears, the file exists), never for a fixed time.

## Tests first, then frozen

The agent writing the code shouldn't also decide what "done" means after the fact.

1. **Before any code changes,** the agent writes the acceptance tests: what a user would check, from the
   outside, so any good solution passes. Point it at what worries you ("people must stay logged in").
   Where behaviour must stay the same, it records today's outputs for a differential test.
2. **It shows which ones fail today and why, then stops.** A person reads them. They are far shorter to
   review than the whole change at the end, and this is where a wrong understanding is cheapest to fix.
3. **They are committed, and then frozen.** From then on the agent works under "don't change the tests,
   make them pass". If a test looks wrong, it stops and says so. It never edits the test to get green.
4. **The freeze is enforced, not requested.** A rule in the prompt can be lost after a compaction or
   argued away. Use what the tools offer (a permission rule that denies edits to the test folder, a
   required review on those paths), and know its limit: an edit rule sees the editing tool, not a script
   or a shell command that writes the same file. So right before merge, diff the frozen folder against
   the commit that was reviewed. Any difference is a strict-review finding.

The same freeze covers every file that decides what passes: the check script, the CI workflows, the
hooks, the permission settings, the review checklist. See [Enforcement](enforcement.md).

## A check the agent must run before it stops

Checks only help if they run before the agent says it's done. Asking in the prompt is the weakest way:
in a long session the instruction can be lost. Stronger, in order:

1. **Say what done is, as a check, in the task:** "You're done when `<check command>` passes. Show me
   its output." An agent asked for the output can't skip the run without it showing.
2. **A hook that runs the checks when the agent tries to stop** and sends it back with the failures if
   they fail. Cap the retries (three), so a check that can never pass doesn't burn a night, and say so
   when the cap is hit: code can still get past it, so the checks run once more before the merge.
3. **The same checks in CI on every pull request,** required for the merge. This one doesn't depend on how
   the session was set up, what it remembered, or what it decided along the way.

## Every miss becomes a check

When a bug gets through, ask which check would have caught it, and write that check. Once the same kind of
miss shows up in two changes, it becomes a test or a lint rule, or a line in the review checklist if no
tool can catch it ([Principles](principles.md), rule 12). Go through recent reverts and review comments on
a schedule and look for repeats.

## Sources

- Addy Osmani, Testing for coding agents (December 2026; the ladder, the qualities of a check, tests the
  agent is wrong with in the same direction, end-to-end contracts, property patterns, model checking,
  "a rule that only exists in someone's head"): https://x.com/addyosmani/status/2133821323004760171
- Lydia Hallie, Rethinking Claude Code best practices (December 2026; acceptance tests before code,
  differential tests for migrations, a frozen test folder, a stop hook with a retry cap, the same CI on
  every pull request): https://claude.dev/blog/rethinking-claude-code-best-practices/
- How the Claude Code team thinks about verification: https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/
