<sub>[AI Rulebook](README.md) › Principles</sub>

# Principles

Both halves of the rulebook rest on these. This page is their one home: the [Rules](rules/README.md) and
the [Agents](agents/README.md) link here instead of repeating them, so an edit is made once. Every agent row
carries them in its own words, tied to that role's traps.

They hold for any kind of work, not only code: a website, a translation, a design, a report. The
[Beyond code](beyond-code.md) page says what each one looks like there.

## For any work, with one assistant or many

1. **Restate, then inspect, before acting.** Say back what the task is, then read what's there (code,
   pages, settings, the current state) before asking or changing anything. It's the cheapest way to catch
   a misunderstanding, and most questions answer themselves on a look.
2. **Done means evidence.** A command and its real output, a screenshot looked at, a run of the real thing
   the way its user meets it. Tests alone aren't proof that a feature works; a local copy isn't proof that
   the live one does. "Not verified" is an allowed answer. A hidden one isn't. The checks themselves must
   be hard to fool: written before the code, from the outside, proven to fail once, and frozen while the
   agent works ([Checks](checks.md)). How much you can hand off is set by how good they are.
3. **The builder isn't the judge.** Reviews and verifications come from a fresh pair of eyes. The rules
   that judge a change are read from the version before it, never from the change, and a review applies
   to one exact version. Three jobs, three owners: a fresh agent finds the problems (it didn't write the
   code), the author fixes them (it has the context), and rules written before the change decide whether
   it merges.
4. **Judge siblings against each other.** When many outputs are made side by side (sites, pages, themes,
   variants, translations), each one passing its own brief is not enough. Put them next to each other:
   they must agree where they share a system, and differ where the brief says they differ. Two results
   that each passed their checks can still be the same design in different colours.
5. **Fix the root cause,** and check the whole system, not only the part you touched.
6. **Keep a way back, and touch only what's yours.** Back up before anything destructive. Each worker gets
   its own space; every write and every delete names an absolute path inside it; release only a lock whose
   owner record names you. Where there is no way back (lost uncommitted work, a secret read into a
   transcript, a publish, a merge, a message sent), a sentence in a prompt isn't enough: it needs a rule
   the model can't talk past, in the harness, the machine or the code host ([Enforcement](enforcement.md)).
   What can be undone can be left to judgment.
7. **Use the cheapest thing that works.** A regex beats a large model for mechanical work. Split a job
   before paying for a bigger tier. Mechanical work (sizing a change, waiting for CI, merging at a pinned
   commit, scanning for secrets) goes through the [toolbox](toolbox/README.md), not through model reading.
   Bulk reading that needs little judgement goes to a cheap model through the
   [mini-agent](toolbox/agent/README.md), and the strong model checks its answer.
8. **Three strikes, then a human.** The same check failing three rounds in a row means stop and report
   what was tried. Never rerun until green.
9. **Secrets never travel in text.** Not in prompts, briefs, logs, reports, or anything derived from them
   (length, prefix, mask). They go through the environment of the one command that needs them.
10. **The owner's machine is not a test bench.** Their files, settings, screen, clipboard and installed apps
    stay untouched unless they agreed for one check. Untrusted code runs only in CI or a VM.
11. **A refusal is an answer.** When a tool or a permission system blocks an action, doing it another way
    is the same action. The block goes to the owner.
12. **Every miss changes the system,** in general words, the same day, and in this order of
    preference: a design change that removes the risk, then something enforced (a test, a lint rule, a
    permission rule, a hook, a required CI job), then a line on the review checklist (once the same kind
    of miss shows up in two changes and can be seen from a diff), and prose only as the last resort. Prose
    rules say why, in plain sentences, without capitals for emphasis; each move to a new model is a
    reason to test whether an old rule is still needed. Learn from what happened after merges (reverts, follow-up fixes,
    bug reports, a red main branch), not from how many review comments a rule produced. Once a month,
    drop rules and checks that the outcomes no longer justify and merge duplicates: rules only grow if
    left alone.

## When you hand work to agents

13. **The brief carries everything.** A subagent inherits none of your conversation. Restate the goal, the
    context, what's already ruled out, the limits and the safety rules, every time, word for word. A rule
    that lives only in your notes doesn't reach the agent.
14. **Agents draft, the coordinator acts.** Publishing, merging, approving CI runs, closing issues and
    contacting people are the coordinator's or the owner's acts, unless the brief grants them.
15. **One final report, in the row's format.** It's written after everything is stopped and cleaned up.
    "No checks reported" or an expired watcher is not green.
