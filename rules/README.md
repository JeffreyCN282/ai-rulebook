<sub>[AI Rulebook](../README.md) › Rules</sub>

# Rules: you and one assistant

I've spent the last few years working with AI coding assistants on real projects, and most of what I learned about prompting them came from things going wrong. A patch script corrupts a file, the agent runs a checkout to "fix" it and wipes an hour of uncommitted work. Or it ships a whole feature in one go and three other things quietly break. Or I look at an API bill and realize half of it was for parsing that a small script could have done.

Every time something like that happened I wrote a rule for it. The rules turned into prompts. This is where I keep them.

Nothing here depends on a language or framework. I use these with Claude Code, Cursor and Copilot, and they should work with any assistant that reads a rules file or takes a system prompt.

## What's in here

Standing rules (paste once, stays active all session):

- [Work Rules](work-rules.md). The main one. Makes the assistant inspect, ask, plan and get approval before writing any code, and adds permanent rules about fixing root causes, keeping costs down, not running destructive commands without a backup, and keeping docs current.

[Session controls](session-controls.md) (short prompts I type mid-session):

- [Autonomous Run](session-controls.md#autonomous-run). Skip the approval step for one task and let it run to the end.
- [Standing autonomy](session-controls.md#standing-autonomy). The same as a standing mode, for repeatable high-volume work, with approval kept for what deserves it.
- [Progress Check](session-controls.md#progress-check). Get a status update and todo list without it stopping.
- [Self-Audit](session-controls.md#self-audit). Make it check everything it claims against the actual code.
- [Tests first](session-controls.md#tests-first). Before a change, it writes the tests that say when it's done, shows which fail today, and stops for you to read them.
- [Hand over a big task](session-controls.md#hand-over-a-big-task). A task prompt for a long run without you: what done looks like as a check, what's out of scope, what to do when blocked.
- [Hard-rule audit](session-controls.md#hard-rule-audit). Sorts every "never" and "always" in your rules into what must be enforced and what can stay a sentence.

I add prompts when they've held up across a few projects, not before.

## How to use them

Standing rules go wherever your tool keeps persistent instructions:

- Claude Code: `CLAUDE.md` in the project root
- Cursor: `.cursor/rules/` or `.cursorrules`
- Copilot: `.github/copilot-instructions.md`
- Windsurf: `.windsurfrules`
- Anything else: the system prompt, or just the first message of the session

Session controls you type into the chat when you need them.

## Which rules fit which work

The Work Rules were written for one assistant on a codebase. Most of them hold for any work; a few are
about code, or about a pace where every task deserves a stop for approval.

| Rule | Code | Any other work (sites, content, design, translation, ops) |
|---|---|---|
| 0. Restate, inspect read-only, ask only what you can't check | Yes | Yes |
| 0. Present a plan and wait for approval on every task | Yes | When tasks are few, new or risky. For repeatable high-volume work, use [Standing autonomy](session-controls.md#standing-autonomy) and keep approval for changes to the process itself. |
| 0. Small chunks, one file at a time | Yes | Read "file" as one coherent unit (a page, a template, a theme's colour set), checked before the next. A whole theme rewrite is several units, not one edit. |
| 1. Docs and decisions written down | Yes | Yes: the change record of each delivery ([Beyond code](../beyond-code.md)) |
| 2. Fix the root cause | Yes | Yes: fix the template or the process, not the one page |
| 3. Cheapest service that works | Yes | Yes |
| 4. Verify the whole system end to end | Yes | Yes: on the real host, not the local copy |
| 5. Data contracts aligned | Yes | Where data moves between tools (imports, feeds, forms, APIs) |
| 6. Don't reinvent the wheel | Yes | Yes |
| 7. A way back before anything destructive | Yes | Yes: a backup or export before a bulk edit, a migration or a theme switch |

## Writing your own rules file

The Work Rules are a starting point. Whatever you add to your rules file, these keep it working as
models change (more in [Enforcement](../enforcement.md#rules-for-each-layer)):

- **Only what the assistant can't see from the code.** The exact test command, a service used from
  outside the repository, why a strange choice was made. No folder tours or stack descriptions: it reads
  the code, and your description goes stale.
- **Every rule says why.** "Use the auth helper in API routes, because it refreshes expired tokens" also
  tells it where the helper isn't needed. A bare "always use the auth helper" gets applied everywhere.
- **No capitals for emphasis.** IMPORTANT and MUST in capitals make a newer model apply the rule too
  widely. Write a normal sentence.
- **A "never" or "always" in prose is still the model's call.** If it truly can't be broken, make it a
  permission rule, a hook or a CI check, and keep one plain sentence in the file so the assistant knows
  why it's blocked. Decide with one question: if it goes wrong once, can you take it back?
- **Anything a tool can check goes to the tool:** formatting, naming, imports.
- **Re-read it at every model change.** Fixes for an older model's mistakes may now push a newer one off
  track. Remove a rule and see whether the mistake comes back.

The [Hard-rule audit](session-controls.md#hard-rule-audit) control does the sorting for you.

## The thinking behind them

The principles both halves share live in one place: [Principles](../principles.md). Two are mine for
working with one assistant:

I approve the plan. If I want to skip that, I say so explicitly, for one task or as a standing mode.

Small chunks. One-shotting a feature is how you end up with a component that works alone and a system that
doesn't.

When one assistant turns into several working side by side, the same lessons apply, plus a few that only
show up at that scale. Those are in [Agents](../agents/README.md).
