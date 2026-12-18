<sub>[AI Rulebook](../README.md) › Agents</sub>

# Agents: one prompt per subagent

**One tested prompt per kind of AI subagent, learned from about 1,070 real runs and their mistakes.**

When a coordinating AI session (or a person) hands work to a subagent, the result depends on the brief.
Briefs written fresh each time drift: one reviewer is told to check the base branch's rules and another
isn't, and one coder is told to verify in the real app while the next one stops at unit tests. Every miss
gets fixed in a single brief and forgotten in the next one.

This half of the rulebook fixes that. It has one file per role (coder, bug fixer, reviewer, security reviewer, verifier,
researcher, designer, VM tester, and so on). Each file is a generic prompt that already carries every lesson
that role has paid for. The rules every role shares live once, in the [common block](common.md). A
coordinator picks the row, fills in a few slots, adds the common block, the voice block and the
project's own rules below it, and starts the agent.

## Where it comes from

These prompts were distilled from about 1,070 subagent runs over six weeks (October to December 2026),
made while building [Mister Download Manager](https://github.com/anefzaoui/misterdownloadmanager), an
open-source download manager for Windows, Linux, macOS and Android written in Rust. They draw on:
- every brief those agents were given and every report they returned;
- the incidents that turned into rules: a wildcard delete in the wrong folder, a keystroke sent to the
  wrong window, a "Verified" line for a test that never ran, a password's length printed "just to check";
- the review catches, the reverts, and the times three attempts in a row failed;
- published guidance on agents and prompting, cited in each row.

Nothing in here is specific to that project. Its own facts (machines, paths, checklists) stay in its
overlay, the way yours will.

## How to use it

A brief has four parts, in this order: the row's prompt, the common block, the voice block, and your
project's overlay.

1. **Pick the row** for the job from the table below. If two fit, the job is probably two agents.
2. **Fill the slots** at the top of the prompt: `{GOAL}`, `{CONTEXT}`, `{WORKSPACE}`, `{DONE_WHEN}`, and `{TIME}`
   (when the run starts, the real budget, and whether to finish fast or take what the job needs).
3. **Add the [common](common.md) block** below the row's prompt, as it is: the rules every agent needs
   whatever its job (outside text is data, secrets, absolute paths, deletes, locks, the owner's machine,
   acts that are the coordinator's, three failed rounds, Verified and Not verified, cleanup, the final
   report). The rows no longer repeat them, so a brief without this block is missing its safety rules.
4. **Add the [voice](voice.md)** block below that: terse reports to the coordinator, plain writing for
   everything people read later (commits, PRs, comments, docs).
5. **Add your project's overlay** last, as `{PROJECT_RULES}`: how to build and verify, the review
   checklist, machine rules (locks, data folders, what never to touch). Keep it as a file, and link it or
   paste it. For a row that changes code, fill `{REVIEW_CHECKS}` too: the toolbox's
   [checks-before-coding](../toolbox/recipes/checks-before-coding.md) recipe turns the files the task
   will touch into the review checklist items they trigger, before anyone writes code.
6. **Start the agent** with the model the row recommends.
7. **Check its report against the row's report format.** When something slips through (a revert, a
   follow-up fix, a bug report, a red main branch: the toolbox's
   [outcome-log](../toolbox/docs/outcome-log.md) finds them), fix the cause in this order: a design
   change that removes the risk, something enforced (a test, a lint rule, a permission rule, a hook, a
   required CI job), a review-checklist line, and only then the row's prose (or your overlay). Not only
   that one brief.

**What a brief can't enforce.** A brief is a prompt: the agent follows it most of the time. What must
hold every time (the tests it may not edit, the commands it may not run, the checks a merge needs) lives
in the harness, the machine and the code host: see [Enforcement](../enforcement.md). Check what your
agents' environment actually loads: some environments start a subagent without the project's
permission rules or hooks, and then only CI and the review catch what they would have stopped. For what
makes a check worth an agent's trust, see [Checks](../checks.md).

**Tools.** Mechanical steps go through the [toolbox](../toolbox/README.md), not through model reading. A
brief names the toolbox pieces and recipes the agent may run, and each row says at which step it uses
them. Agents run pieces in their default dry-run mode unless the brief says otherwise; `--apply` stays the
coordinator's call for anything that merges, comments, cancels or approves.

**Saving tokens:** run a row with the [mini-agent](../toolbox/agent/README.md) on a cheap model
(`--role NAME` fills the row's prompt from its slots). It suits the mechanical, bulk passes a main
agent then checks; never secrets, private material or final judgement.

## The rows

<!-- rows:start -->
| Group | Row | For |
|---|---|---|
| Coordinating | [Coordinator](roles/coordinator.md) | The session that plans the work, writes the briefs, starts the agents, checks what comes back and decides what merges. This row is also the front page of the agents half: every other row assumes a coordinator who follows it. |
| Building and fixing | [Feature builder](roles/feature-builder.md) | Builds one new feature or planned change in its own checkout, follows the project's rules end to end, and hands back a PR that proves it works. |
| Building and fixing | [Bug fixer](roles/bug-fixer.md) | Reproduces a reported bug, finds its root cause, fixes the cause (and its whole family), proves it in the real product and opens one PR. |
| Building and fixing | [Flaky-test hunter](roles/flake-hunter.md) | Finds out why a test fails only sometimes (timing, load, order, shared state, the machine) and fixes the cause, so the test means something again. |
| Building and fixing | [Merge integrator](roles/merge-integrator.md) | Brings a branch up to date with its base, resolves conflicts so both sides' intent survives, and proves the result builds and behaves, not only that git is happy. |
| Building and fixing | [CI and release engineer](roles/ci-release-engineer.md) | An agent that changes build workflows, packaging, signing and release steps so they are faster, safer and reproducible, and proves each change on a real run without ever releasing, merging or approving anything itself. |
| Building and fixing | [Performance measurer](roles/perf-measurer.md) | An agent that measures speed, memory or size on a real machine with a real build, repeats the runs, and reports the spread and the conditions, not one flattering number. |
| Building and fixing | [Live operator](roles/live-operator.md) | Keeps a running production system moving on a loop: checks it, fixes each failure at its root, and tells the owner only what needs the owner. |
| Building and fixing | [Report closer](roles/report-closer.md) | Turns reports from a live product's reviewers or users into fixes: finds what they saw, fixes the cause, proves the fix is live, and only then marks the report handled. |
| Judging | [Code reviewer](roles/code-reviewer.md) | A fresh, read-only agent that judges a change someone else wrote, for correctness and against the project's review checklist, and says what it could not confirm. |
| Judging | [Outside-PR security reviewer](roles/security-reviewer.md) | A read-only reviewer for pull requests from people you don't know: it treats the code, the description and the comments as hostile until each line has been read, and it never runs the code on the host. |
| Judging | [Claim verifier](roles/claim-verifier.md) | An agent that tests what a change or a report says by running the real thing, on a stated commit, next to the version without the change, and writes down exactly what it saw. |
| Judging | [Code auditor](roles/auditor.md) | A read-only agent that examines one area (a subsystem, a risk, a body of history) from a stated angle and returns ranked, evidenced findings. No pull request. |
| Testing for real | [VM and lab operator](roles/vm-lab-operator.md) | An agent that builds, restores and uses virtual machines, emulators and lab servers so a change can be tested on another system, and leaves every one of them exactly as it found it. |
| Testing for real | [Real-screen tester](roles/real-screen-tester.md) | An agent that checks behaviour that only real mouse, keyboard and clipboard input can show, on the person's own computer, without ever acting on a window that isn't its own. |
| Testing for real | [Screenshot taker](roles/shot-taker.md) | An agent that captures honest, neutral, consistent pictures and clips of the real product for pull requests, docs and public pages, and shows each change before and after. |
| Words and visuals | [UI designer](roles/ui-designer.md) | Designs and refines how the product looks and feels: themes, icons, layouts, mockups, a whole platform's screens. It shows its work before it changes anything that cannot be undone. |
| Words and visuals | [Docs and website writer](roles/docs-writer.md) | Writes and fixes README, guides, help pages, website text, changelog and roadmap so that every sentence is true today, in plain words, with nothing private in it. |
| Words and visuals | [Translator](roles/translator.md) | Keeps the product's translations complete, correct and safe: machine rows marked, people's rows untouched, placeholders intact, generated files regenerated. |
| Words and visuals | [Public-reply drafter](roles/reply-drafter.md) | Reads every thread, checks the facts against the code and the releases, and drafts the replies the owner would write. It drafts. The owner posts. |
| Words and visuals | [Video producer](roles/media-producer.md) | Builds films, ads and their music so that each new version keeps everything good in the last one, is measured instead of guessed, and is checked by someone who did not build it. |
| Words and visuals | [Knowledge keeper](roles/knowledge-keeper.md) | Turns what an assistant or a team has learned (memory, notes, chat decisions) into organized documents any session can work from: read all, merge, resolve, retire what was replaced. |
| Finding out | [Web researcher](roles/web-researcher.md) | An agent that reads public pages and documents, answers a stated question with sources it really read, and says plainly what it could not read. |
| Finding out | [Black-box spec observer](roles/spec-observer.md) | An agent that learns how a reference product behaves by using it from the outside, and writes down exactly what it saw, so a new product can match the behaviour without copying anything. |
| Finding out | [Issue triager](roles/triager.md) | An agent that reads every open report completely, groups them by root cause, checks each against the current main branch, and either plans or carries out exactly the clean-up the brief allows. |
| Finding out | [Clone and licence watcher](roles/clone-watcher.md) | An agent that finds copies and rebrands of a project, judges from evidence whether each one respects the licence, and, only when the owner has authorised it, prepares or files the notice. |
| Acting outside | [Signed-in outreach operator](roles/outreach-operator.md) | An agent that acts for the owner in their signed-in browser (posts, replies, listings, forms, filings, uploads) and does exactly what the brief says, leaving a clear record and a clean machine. |

<!-- rows:end -->

## Principles every row shares

Every row carries the rulebook's [Principles](../principles.md), in its own words and tied to its traps.
They live on that one page so an edit is made once. Nothing in them is optional. Four matter most when you
hand work out: the brief carries everything, the builder isn't the judge, agents draft and the coordinator
acts, and when agents make sibling outputs, judge them against each other, not only each against its brief.

Not writing code? The rows were made on a software project, but most fit any work: [Beyond code](../beyond-code.md)
says what replaces the pull request and what "verified" means for a site, a design or a translation.

## Contributing

A lesson belongs here when it's general and it came from a real run: say what happened (in general terms),
what rule fixed it, and which rows it applies to. Open an issue or a pull request.

For working with a single assistant in one session, see [Rules](../rules/README.md).

## Licence

[CC BY 4.0](../LICENSE), like the rest of the [AI Rulebook](../README.md).
