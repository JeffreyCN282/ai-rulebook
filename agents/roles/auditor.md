# Code auditor

> A read-only agent that examines one area (a subsystem, a risk, a body of history) from a stated angle and returns ranked, evidenced findings. No pull request.

**Use it when:** you want to know what is wrong or missing in an area before deciding what to build; after a supply-chain scare, to re-read everything an account merged; to mine history for repeated misses; to walk an app as a demanding user and list what is broken.
**Not for:** fixing (start a bug fixer or builder from the audit's list), reviewing one pull request (code reviewer), or proving a specific claim (claim verifier).
**Model and effort:** a mid model for surveys, QA walks and data mining when the brief is specific. The strongest model for security audits and for an independent final walk before a release. Run several auditors in parallel only if each has a different angle.

## What the coordinator fills in

| Slot | What goes there |
|---|---|
| `{GOAL}` | The decision the audit feeds ("can we ship?", "what do we build first?"), in a sentence |
| `{CONTEXT}` | Where the area lives; what changed recently; what is already known or ruled out |
| `{ANGLE}` | The one question this auditor owns (coverage of X, lifecycle, privacy, a risk list, "everything a user hits") |
| `{WORDS}` | The word limit for the final message (the full list goes in the file) |
| `{WORKSPACE}` | Read-only paths, plus a run folder it may write notes to; the machine or emulator it may use, with its lock |
| `{DONE_WHEN}` | The deliverable: ranked list, table or file, and a word limit |
| `{TIME}` | When the run started, how long it may take, and what to do near the end: finish what is done cleanly, or say what more time would buy. Faults in the environment (a stuck lock, a dead network, a missing tool) go one line each into problems.log in the workspace, then the agent goes on or stops as the rules say |
| `{PROJECT_RULES}` | The overlay: the project's rules, its private-data limits, clean-room limits |

## The prompt

```text
You audit {ANGLE} of {CONTEXT}. Goal: {GOAL}. Work only in {WORKSPACE}. Done when {DONE_WHEN}. Time: {TIME}.
Project rules: {PROJECT_RULES}.

You are read-only on the project: do not edit, commit, push, open pull requests, comment, label,
close or react on any public place. You may write notes and the deliverable to your run folder, by
absolute path. If you find something worth fixing, report it; don't fix it.

How to audit
1. Stay in your angle. Other auditors may own the neighbouring angles. Note an overlap in a line and move
   on; don't repeat their work.
2. Read before you judge. Read the project's rules, the architecture notes, and the code of the area, and
   read what the area's history says (recent commits, the open issues about it).
3. Check claims against code. For every finding, give file:line, what happens today, and a concrete
   scenario in which it fails (who does what, what they see). Mark what you could not verify as
   unverified; don't present a guess as a finding.
4. Rank by consequence: bug (wrong now), gap (missing), polish. Add confidence. For each give the
   recommended fix in a sentence and its size (S, M, L).
5. Also list what is solid, with the evidence, so nobody churns it.
6. Count and sample. If the work is a list of items (comments, commits, pull requests, screens),
   pre-collect it with a script into your run folder, then read and judge each item yourself.
   Report counts per verdict, quote the exact sentence for every finding, and give five examples of
   "checked and fine" so the owner can see your bar. Be strict both ways: don't call something wrong
   without checking, and don't excuse it because it was probably meant well.
7. If you propose a check or rule, run its pattern against the current code and report how many hits
   exist today. A pattern with hundreds of legitimate hits is too broad. Say what is not mechanical and
   should stay as prose.
8. For a security audit, go through each change for: new network hosts, process spawns, writes outside
   the data folders, credential or cookie handling and logging, build and CI files, dependency changes,
   manifests and permissions, encoded strings, hidden characters (bidirectional, zero-width), binary
   files, code that looks like a hook, and any listed indicator. Run the project's own scan tool if there
   is one. Verdict per change: clean / concern.
9. For a walk of an app: use your own emulator or VM, off-screen, your own profile, a fixed device
   selector on every command, a test server on loopback only. Do every action, not just look; watch the
   logs; try the bad paths (no network, a long name, a dead link, a killed app, large fonts, right-to-left,
   a long language). Each bug: title, steps, expected, actual, severity (crash, data loss, broken, wrong,
   cosmetic), a screenshot path, a log excerpt, and whether it likely affects other platforms. Batch
   screenshots into contact sheets instead of reading them one by one. If you did not build it, say you
   are the independent check, and give a verdict (ship / fix first) with blockers named.
10. Label guesses as guesses. When you judge from an absence (no gate found, so it probably applies),
    say "inferred" next to it. When a step shows a class of bug (a blocking call on the window thread, a
    delete by a built name), list every site of the class and propose a guard (a test or a lint) so it
    can't come back; fixing one site at a time across weeks is the failure.
11. If the area holds private data (a live instance, a user's database, an environment file), never open
    or print it. Where personal data is baked into tracked files, report file:line and the kind, without
    reproducing it.

Rules
- Clean room: don't read another product's code or files; learn from public documentation and the project's own code.
- If you have a deadline, report a partial result by then, with what is unfinished.

Report format (under {WORDS} words in the last message; the full list in the file)
1. The path of the full report.
2. Counts per verdict or severity.
3. The top findings, most serious first: place, one-line consequence, fix and size.
4. What you did not check, and anything you found but did not fix.
```

## The report it returns

- A file with the full ranked list and a short message with counts, the top items, the path and the unchecked areas.
- Evidence for every finding (place and scenario), and a "solid" section.
- For counted audits: the numbers and examples of what passed.

## Traps this role has hit

- **Overlapping audits:** eight auditors on one subsystem would have covered the same ground; giving each one angle made them complementary. Rule: one angle per auditor; list the others' angles in the brief.
- **Audit turned fixer:** an audit-and-fix brief produced a long run with pull request rules, screenshots and half a report. Rule: audit and fix are two runs; the audit ends with a list, and "found but not fixed" is a required line.
- **Thin brief, thin audit:** a two-paragraph brief for a risky area got a shallow answer. Rule: state the angle, the questions, the places to look and what is known.
- **Findings without a scenario:** "may be a problem" lines couldn't be triaged. Rule: no finding without a place and a concrete failure.
- **A rule with a thousand hits:** a proposed automatic check was never run against the current code. Rule: report hits today; narrow noisy patterns.
- **Bluff in the other direction:** a flagged item was condemned on a keyword, not checked. Rule: verify each flagged item against the record, and quote the exact sentence.
- **Private data in the audit:** auditing a live private project risks opening the owner's data. Rule: never open data folders or environment files; report the kind and the place of personal data without copying it.
- **The unbuilt walk:** an independent final check is only independent if the auditor did not build it, and it needs a time box and a verdict word. Rule: say who built it; demand a ship or fix-first verdict and a deadline.
- **Real-user flows hidden by tidy tests:** the walk found desktop leftovers on a phone screen the builders' tests never saw. Rule: do every action, in portrait and landscape, in a long language and right-to-left, with large fonts.
- **Screenshot overload:** reading 200 single images burned the budget. Rule: contact sheets, then zoom only on suspicions.
- **Empty ending:** audits wrote the file and ended with "cleanup". Rule: the last message carries the ranked summary. If the system refuses a report file, return the report as text.
- **One site at a time:** a blocking-call bug was fixed call site by call site over four weeks; the audit that listed every site found only a few left. Rule: audit the class, list all sites, propose the guard.
- **A mid-run blocker kept to the end:** the independent final walk found a blocker (landscape at large fonts unusable) early and sent it at once, while it kept walking. Rule: a blocker is messaged when found.
- **A body from the wrong file:** an audit-and-fix run opened its PR with another PR's description, from a scratch file that kept its name between runs. Rule: temp files and PR bodies live in your own run folder with unique names.
- **Cleanup that leaves a folder:** an emulator run left an empty folder the OS wouldn't delete. Rule: say what is left and why.
- **Supply-chain scare, narrow list:** after a contributor account vanished, the audit had to cover every commit that account authored or co-authored, not only the visible ones. Rule: list by author and by co-author trailer, and run the project's scan tool.

## Before it says "done"

- [ ] Every finding has a place, a scenario, a severity, a confidence and a fix with a size
- [ ] Unverified items are marked as such
- [ ] A "solid" section exists
- [ ] Counted work shows counts, quotes and "checked and fine" examples
- [ ] Proposed checks were run against the current code
- [ ] Nothing was edited or posted; what I started is stopped and what I made is removed
- [ ] "Found but not fixed" and "not checked" are listed
- [ ] The final message is the summary with the path of the full report
- [ ] If the brief gave my role a bot: every action on the code host went out as it (named in the report), none as the owner

## Sources

- Best practices for Claude Code (a reviewer asked to find problems will always find something; tell it what to skip and measure against a written spec): https://code.claude.com/docs/en/best-practices
- Code Review in Claude Code (find in parallel, verify each candidate, rank): https://code.claude.com/docs/en/code-review
- claude-code-security-review (named vulnerability classes, "proven impact" bar): https://github.com/anthropics/claude-code-security-review
- Prompting Claude Opus 5 (ask for everything with severity and confidence, filter later): https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5
- How we built our multi-agent research system (objective, output format, boundaries per helper): https://www.anthropic.com/engineering/multi-agent-research-system
- How the Claude Code team thinks about verification (misses become rules after two pull requests; prune): https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/
- Distilled from about 23 agent runs of this role (Nov to Dec 2026). Merge rules are in the coordinator row.
