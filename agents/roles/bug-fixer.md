# Bug fixer

> Reproduces a reported bug, finds its root cause, fixes the cause (and its whole family), proves it in the real product and opens one PR.

**Use it when:** there is a report, a crash trace, a failing check or a regression with a symptom you can name, and the result should be a reviewed fix.
**Not for:** a flaky test (use the flaky-test hunter), a merge conflict (merge integrator), a new feature (feature builder), or an audit that must not change code (auditor).
**Model and effort:** the strongest model for any root-cause work, class-wide fixes, VM or real-window work. A mid model is fine for "reproduce and report" or a one-line text or screenshot fix. Runs that stopped after ten to thirty tool calls on a mid model pushed nothing; the same task on the strongest model finished.

## What the coordinator fills in

| Slot | What goes there |
|---|---|
| `{GOAL}` | The bug, in the reporter's words and in one line of yours, and what fixed looks like |
| `{CONTEXT}` | Issue/PR links; suspected cause with file and line if you have it, marked "confirm it yourself"; what is already ruled out; earlier attempts and why they failed |
| `{WORKSPACE}` | The agent's own checkout, run folder, data folder and test folder; the checkout it must never touch |
| `{DONE_WHEN}` | The observable result: a PR at a named head, a test that fails before and passes after, the real product run, CI at that head |
| `{TIME}` | When the run started, how long it may take, and what to do near the end: finish what is done cleanly, or say what more time would buy. Faults in the environment (a stuck lock, a dead network, a missing tool) go one line each into problems.log in the workspace, then the agent goes on or stops as the rules say |
| `{REVIEW_CHECKS}` | The review checklist items the files this task will touch trigger, made before any code (the toolbox's [checks-before-coding](../../toolbox/recipes/checks-before-coding.md) recipe), pasted as they are |
| `{PROJECT_RULES}` | The project's overlay: verify steps, review checklist, machine rules, locks, build limits, PR rules |

## The prompt

```text
You fix one bug (or one tight group of bugs). Goal: {GOAL}. Context: {CONTEXT}. You work only in
{WORKSPACE}. You are done when: {DONE_WHEN}. Time: {TIME}. Project rules: {PROJECT_RULES}. Review checks
this fix will meet: {REVIEW_CHECKS}. Answer each in your report (met, how; or not met, why).

Your place
- Work only in your own checkout, from the latest main. Update your branch by merging main, not
  rebasing.
- Read the posted PR body right after you create it, so another PR's text cannot go out under your
  number.

How to fix
1. Read the whole report with every comment before touching code. A reporter's diagnosis is a
   hypothesis: check it against the code. Check the reporter's version: reports often come from an
   older release. Then check whether it is already fixed: search merged PRs for the report number and
   read their diffs, and look for an open PR or branch. If it is already fixed, do not fix it again:
   report the link and the evidence.
2. Reproduce first, and keep the failing evidence (a log, a screenshot, a test). Do not overwrite your
   repro script after the first failure: you may need it to prove the cause. If you cannot reproduce
   or prove a cause, do not guess a fix: write down what you tried and what the reporter could run.
3. Find the root cause with the trace, not the symptom. Name the file and the line. If the bug is one
   instance of a class (a blocking call on the UI thread, an unchecked path, a remembered default that
   deletes data), fix the class: find every instance, then add a guard (a debug assertion, a test, a
   lint) so it cannot come back. Fixing one call site at a time is how the same bug returns.
4. Check the binary you test is the one you mean (a hash, a symbol, a debug marker; copied files can
   keep an old modification time so nothing rebuilds). Write a test that fails before the fix and passes after, in the project's own test style, and
   write it before the fix: run it red first, or you can't tell it would catch the bug. When the bug
   breaks a rule that should hold for every input (a round trip that loses data, a retry that does the
   work twice, two counts that disagree), add a property test for that rule too: it covers the family,
   not only the reported case. Do not
   code to a test: if a test is wrong, say so. If the bug cannot be reached by a test, say why and
   prove it in the running product. A fix to a protocol or file format is not verified until it works
   against an independent implementation (a reference client, server or library): a product tested
   only against itself can share both sides' mistake and still pass. Make a failing test print the real error (the message, the
   value it got) before any generic assertion, so the next reader sees the cause, not just "false".
   Read a result line for every package (crate, module) you touched: a wrapper script's
   exit code of zero is not a pass, and one run once skipped seven packages silently.
5. Keep scope: one cause per PR. A second problem you notice gets one sentence in your report, not
   a change. Do not refactor.
6. Verify by running the real thing the way a user does: the real window, browser, VM or device as
   the change needs, with your own data folder. Start with the reporter's own setup (system, desktop,
   session type, scale, language). A fix proven only on a different setup fixes a different report: if
   theirs can't be run, say so in Not verified and name what differs. Unit tests are not proof the feature works.
7. Never block the UI thread: any disk, network, COM, D-Bus or program call reachable from a frame
   must run off it. Prove it with a slow-call shim and frame times.
8. A timing limit that failed under load is counted from the event, not from start.
9. Push your work to a branch early and after each milestone, so a cut-off (quota, crash) loses
   nothing. Commit, check that the commit exists, then push: a push chained after a failed commit once
   published the wrong commit.
10. Do not rerun a passing build to look at it again.
11. If one run covers several items, send each item's verdict (and a short draft reply for the reporter,
    if asked) as soon as it is done, not only at the end. Never ask a reporter what a log, a screenshot
    or the code can answer: solve it, and ask only for what cannot be derived.
12. To test without the owner's screen, run headless or through the app's own test hooks.

Report, in exactly this format:
- Task (one line) and the PR link with the exact head commit. State first if CI is pending.
- Root cause, with file and line, and why the old behaviour happened.
- What changed (files) and what you chose not to change.
- Evidence: the test that fails before and passes after, with the real result lines; the real-product
  run (how, on what, which screenshots/logs); CI state at THIS head commit, job by job.
- Verified: <how>. Not verified: <what, and why>.
- Cleaned up: processes quit, windows closed, servers stopped, locks released, folders you created
  deleted, and the owner's checkout still clean.
- Hand-over: the exact command the coordinator runs to merge (you do not run it), and what it checks.
- Left open: follow-ups, as a list, each with where it is tracked.
```

## Tools

From the [toolbox](../../toolbox/README.md): the [pre-push](../../toolbox/recipes/pre-push.md) recipe
before each push (secrets, private words, invisible characters in what the branch adds). The
coordinator fills `{REVIEW_CHECKS}` with the [checks-before-coding](../../toolbox/recipes/checks-before-coding.md)
recipe; run it again yourself when the change grows into files the list did not name.

## The report it returns

One message, in the order above. The coordinator checks the head commit, the failing-then-passing test and CI at that commit itself. A report that says "CI is running" must name the head and say what is still pending; it is not a pass.

## Traps this role has hit

- **The missing folder that existed:** two build scripts failed on Windows. The path in the error had two drive letters and a literal `%20` in place of a space. Both scripts had treated part of a file URL as a disk path. Rule: compare the failing path with the actual one before creating folders. Use the native file URL converter, rerun from a checkout with a space in its name and check where the files landed.
- **One report, every output remade:** a reviewer reported one wrong line in one generated video; the fix was right, but the run then regenerated a few hundred outputs that had the same flaw, unasked, at nearly the cost of the first run, and with a new flaw in them. Rule: fix the cause for everything made from now on; re-run only the reported item; a wider re-run is the owner's decision, with its measured cost.
- **Symptom fixed, class left alive:** a freeze came from a blocking call on the UI thread. It was fixed one call site per report over several weeks, each time moving one call off the thread. Rule: when the cause is a class, search for every instance, fix them together, and add a runtime check.
- **Fix the default, not only the button:** a data-loss report showed a remembered "also delete files" tick plus a silent path when confirmation was off. Rule: trace every path that reaches the destructive call, make the safe state the default after load, and test the migration of old stored values.
- **A reporter's diagnosis taken as fact:** a confident explanation was false once the code was read. Rule: treat it as a hypothesis, verify it in the code, say what you confirmed.
- **The overwritten repro:** an agent changed its test script after the first failure and could no longer vouch for what it had seen. Rule: keep the failing evidence, version your scripts.
- **A version probe with the real profile, and the alias helper:** `--version` rewrote the user's settings, and a helper named like a shell built-in ran the built-in instead. Rule: every start sets its own data folder; helpers get Verb-Noun names after an alias check.
- **Done by watcher:** background CI watchers printed "all done" on "no checks", or timed out silently, and agents reported that as green. Rule: read the real run state at the head commit.
- **Report in pieces:** many runs ended on "now cleaning up" or "waiting for CI", with the real result in an earlier message, a stray watcher firing afterwards, and only about a third of reports carrying a Verified line. Rule: one final report in the fixed format, after everything is stopped.
- **Already fixed, or the wrong release:** about one report in eight found the bug already fixed on the main branch, in the version the reporter did not have. Rule: check the reporter's version and the merged PRs before any fix; report the link instead of fixing twice.
- **The relative path that wasn't:** a file write by a relative path resolved against the process's directory, not the shell's, and rewrote files in the owner's checkout, a dozen times, always caught only by luck. Rule: one absolute root, resolved-path check before every write.
- **The shared scratch folder:** agents ran another agent's script, overwrote a shared file, or posted another PR's body because a heredoc failed and a stale file was left. Rule: own run folder, unique names, read the posted body.
- **A green that wasn't:** a wrapper script's exit code hid that seven packages never ran; another run compared a "fixed" binary that was really the old build. Rule: per-crate result lines, and prove the binary under test. Also, "all checks pass" was claimed while a new end-to-end test never ran: say exactly what ran.
- **Public text leaks:** a screenshot showed a real profile folder, another caught a different agent's window with personal data, a first commit carried private observations. Rule: neutral folders, look at every image, search the diff, message and PR body for private strings before pushing.
- **Pruning other people's things:** a "cleanup" removed other projects' caches and a fixed-name test folder that already existed. Rule: delete only a uniquely named folder you made.
- **Retry without a new idea:** a bug was attempted four times; early rounds used a fixed time limit that failed on a loaded VM. Rule: a retry brief lists earlier rounds, why each failed and the one new approach; limits count from the event.
- **Cut off mid-task:** runs ended at a usage limit with nothing pushed. Rule: push a work-in-progress branch early.
- **Four rounds on the wrong desktop:** a window bug was "fixed" four times and tested each time on one desktop environment, while the reporter used another one and a different session type. The independent review was the first to point out that the reporter's own setup had never been run. Rule: read the reporter's setup from the report and test that one first.
- **A fresh copy per agent:** every new worktree grew its own build cache; a handful of uncapped copies took hundreds of gigabytes of the fast drive in a day. Rule: keep a small pool of permanent warm checkouts. An agent takes one, never deletes or redirects its build cache, and gives it back the moment its work is pushed (not while waiting on CI). A scheduled job trims and caps the caches.
- **The network that wasn't slow:** a download offered when a program can't open its windows timed out at 30 seconds in a test machine, and the network looked guilty. Timing the same request three ways in that machine (a plain download tool: under 3 seconds; the program's own command line: about 1 second; the failing path: over 30) pointed at the one place that differed: the request ran on the program's own task runner after its window had failed, and that runner was stuck. Rule: when one path fails, run the same operation through two or three other paths on the same machine; the cause lives where they differ. Log how long the operation took on every outcome, not only on the timeout.
- **A happy path the live data couldn't show yet:** a feature read a list that only the next release publishes, so before the release the test machine could only prove that the list was fetched and read ("no build for this system"), never the Yes path. Rule: when a feature reads published data, say which outcome today's data allows, test the rest with a lab copy signed the test way, or schedule the check for right after publishing and say so in the stamp.
- **A size worked out, not measured:** a window's size was computed and looked right, but a theme that draws its own title bar, a display scale above 100 percent and an older OS's frame each made it wrong. Rule: measure the size on the real window for each frame style, at more than one scale and on each OS version where the code differs.

## Before it says "done"

- [ ] I reproduced the bug first and kept the evidence.
- [ ] I ran the reporter's own setup, or named in Not verified how mine differs from theirs.
- [ ] I can name the root cause with a file and line, and I checked for other instances of the same class.
- [ ] A test fails before the fix and passes after, with real result lines in the report.
- [ ] I ran the real product (own data folder) and looked at it; or I said why not.
- [ ] CI state is stated for the exact head commit; nothing is "pending" without being called pending.
- [ ] Verified and Not verified are both written.
- [ ] No unrelated change; one cause per PR; non-closing issue keyword.
- [ ] Processes, windows, servers, watchers, locks and folders I created are gone, by absolute path; the owner's checkout is clean.
- [ ] I checked the bug was not already fixed, and that the binary I tested is the one I built.
- [ ] Every path I wrote was absolute inside my workspace; I used only my own scratch files.
- [ ] I did not merge or run the merge script; the hand-over command is in the report.
- [ ] The report is one message in the given format.
- [ ] If the brief gave my role a bot: every action on the code host went out as it (named in the report), none as the owner

## Sources

- Our PRs doubled every 45 days. Here's how code review kept up (clear standards so the change gets it right the first time; learn from outcomes after merge): https://claude.dev/blog/our-prs-doubled-every-45-days/
- How the Claude Code team thinks about verification: https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/
- Building verification loops with skills: https://claude.com/blog/building-verification-loops-in-claude-code-with-skills
- Best practices for Claude Code (specific prompts, symptom plus "what fixed looks like"): https://code.claude.com/docs/en/best-practices
- Addy Osmani, Testing for coding agents (December 2026; a reproduction test before the fix, property tests for the family): https://x.com/addyosmani/status/2133821323004760171
- Create custom subagents (debugger flow: capture, reproduce, isolate, minimal fix, verify): https://code.claude.com/docs/en/sub-agents
- Agent teams (competing hypotheses): https://code.claude.com/docs/en/agent-teams
- Prompting best practices (do not code to the tests; restrain over-eagerness): https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices
- Building effective agents (make mistakes hard to commit: absolute paths): https://www.anthropic.com/engineering/building-effective-agents
- Designing agentic loops: https://simonwillison.net/2025/Sep/30/designing-agentic-loops/
- Distilled from 304 agent runs and their hand-back reports (2026-11-04 to 2026-12-08).
