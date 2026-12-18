<sub>[AI Rulebook](README.md) › Enforcement</sub>

# Enforcement: where each rule has to live

**A rule written in a prompt is a request. The model follows it most of the time, and that isn't a
guarantee. This page says which rules can stay requests and which need something the model can't talk
past, and where that something lives.**

When you approved every step yourself, you were the safety net: you said no to the bad command and saw
every change. Once agents run for hours, several at once, you can't be at every step. Whatever you
stop doing has to be done by something else: the model, the tool that runs it (the harness), the
machine it runs on, or the code host's rules.

| What you used to do | What does it now |
|---|---|
| Steering | The model, from a short rules file and the task |
| Approving each command | A permission system or a classifier (a second model that judges each action) |
| Saying no to what can't be undone | Permission rules, and the machine the agent runs on |
| Checking the work | Tests, hooks, CI and a fresh reviewer ([Checks](checks.md)) |
| Starting the sessions | You, or a coordinating session ([Coordinator](agents/roles/coordinator.md)) |

## The one question: can you take it back?

Not every rule needs enforcing. Ask: if the agent gets this wrong once, can you undo it?

- **Yes** (wrong code, a bad edit, a branch that went the wrong way): leave it to the model and to the
  checks. Revert and move on.
- **No** (uncommitted work thrown away, a secret read into a transcript, a publish, a merge, a deploy, a
  message sent, data deleted): it needs a rule outside the model.

Use the same question for each "never" and "always" in your rules file. Each one is either a permission
rule, a hook, a CI check, or a judgment call that stays as one plain sentence saying why.

## The layers, weakest first

| Layer | Holds | Doesn't hold |
|---|---|---|
| **A sentence in the rules file** | Judgment calls. Every rule says why ("use the auth helper in API routes, because it refreshes expired tokens" also tells the model where it doesn't need it). | Anything that can't be broken. And a boundary said only in the conversation ("don't push until I've seen it") can be gone after a compaction. |
| **A classifier on actions** | Catches most clearly dangerous commands. In one published test it blocked 89 percent of planted dangerous commands; people clicking through prompts caught about 14 percent. | It's still a model. Broad allow rules saved from old "don't ask again" clicks can skip it entirely. |
| **Permission rules in the harness** | Checked before anything runs, and before the classifier: a denied action never runs. Put them in the project's settings, so they apply to everyone. | They match the text of a command. A rule against `git checkout -- *` doesn't stop `git checkout .` or the same command inside `sh -c`. A rule against reading a file stops the tools that name it, not a script or a test that opens it. |
| **A sandbox around commands** | What a command can actually reach once it runs: files, folders, hosts. This is where a test run that loads a compromised dependency gets stopped from reading keys or sending them out. | Only the commands and what they start. The agent's own file tools, hooks and tool servers run outside it. It catches mistakes; it isn't a security boundary against code built to escape. |
| **A separate machine** (a VM, a container, a cloud session) | Everything: your secrets, keys and tokens simply aren't there. Give it a fresh copy of the repository and the narrowest network access the task needs. | What leaves the machine: a push, a message, a published package. That's for the layers below. |
| **CI and the code host's rules** | The last gate, whatever happened in the session: the same checks on every pull request, required reviews, protected branches. | Only what you wrote a check for. The rest is the reviewer's ([Code reviewer](agents/roles/code-reviewer.md)). |

## Rules for each layer

**Rules file**
- Keep only what the agent can't see from the code: a service still used by something outside the
  repository, the exact command that runs the tests, why a strange choice was made. Drop folder tours
  and stack descriptions: the agent reads the code, and your description goes stale.
- Every rule says why. No capitals for emphasis (IMPORTANT, MUST, NEVER): a newer model applies a
  shouted rule too widely, and off its intended path. Write it as a normal sentence.
- Don't write step lists for things the agent can plan from the goal. A real procedure (a release, a
  migration) goes in its own file the agent loads when it needs it.
- Drop "think hard" and "be thorough": the effort setting does that now.
- A fix for a mistake an older model made may no longer be needed. Each time you move to a new model,
  test whether the mistake comes back without the rule, and delete the rule if it doesn't.
- Anything a tool can check (formatting, naming, imports) goes to the tool, not to the prose.

**Permission rules**
- Deny reading every ignored file that holds a secret, and the key folders in your home directory.
- Deny the commands that can't be undone: discarding uncommitted work (hard resets, cleans, restores,
  dropping stashes), merges, publishes, deploys, deletes of data.
- Check what saved allow rules you have, and remove the broad ones. A saved `git push *` also matches a
  force push.
- Rules are text matches: list the other ways to run the same thing, and expect some to get through.
  The sandbox and the code host's rules catch those.
- Rules in a repository apply only when the agent starts at its root. A cloned repository can bring
  its own settings that loosen yours or turn the sandbox off: read them before you start an agent there,
  and treat a pull request that changes them as one that needs the strict review.
- Shell variables that hold tokens are readable by every command unless you remove them from the
  command's environment. Remove them.

**Hooks** (scripts the harness runs at fixed points)
- A hook that checks the work when the agent tries to stop must exit with the code that sends the agent
  back (for Claude Code, 2), with the failure on the error stream. A failing test usually exits 1, and
  1 means "the hook broke": the agent just stops. Translate it.
- Cap the retries at three. Then let it stop and say the checks still fail.
- Keep it fast. It runs at every stop. Leave what's slow to CI.
- Hooks run outside any sandbox, with the agent's machine access. Run test suites in hooks only where
  the machine is disposable.

**CI and the code host**
- The same check script runs on every pull request. Never put the job behind a condition: a skipped job
  counts as passed.
- Require the job by name and by its source (the CI system), since anyone with write access can set a
  status with any name.
- List every file that decides what passes (tests, the check script, workflows, hooks, settings, the
  review checklist) and the risky paths in the code-owners file, and require the owner's review on them.
- Require a pull request, the CI job, resolved conversations and an up-to-date branch on the default
  branch, for admins too: an agent pushes as you.
- Deploy keys live in an environment only the default branch can use. CI runs as soon as an agent pushes,
  with the repository's secrets.
- If a comment can start a deploy, don't let an agent's auto-fix reply to comments there.

## When the agent hits a wall

Whatever layer stops it, the agent stops that item and says what blocked it. It doesn't work around it: a
denied command run another way is the same command ([Principles](principles.md), rule 11). A rule that
blocks the agent's own legitimate work is fixed by a person, in the rule.

## Sources

- Lydia Hallie, Rethinking Claude Code best practices (December 2026; the four parts steering, approving,
  checking and orchestrating; the "can you take it back" question; what permission rules and the
  sandbox do and don't match; hook exit codes; CI and branch rules): https://claude.dev/blog/rethinking-claude-code-best-practices/
- Addy Osmani, Testing for coding agents (December 2026; hooks only guard the editing tools, so CI and a
  review of the protected folder back them up): https://x.com/addyosmani/status/2133821323004760171
