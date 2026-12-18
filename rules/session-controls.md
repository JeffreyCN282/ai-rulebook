<sub>[AI Rulebook](../README.md) › [Rules](README.md)</sub>

# Session controls

Short prompts I send mid-session to change what the assistant is doing. They assume the [Work Rules](work-rules.md) are active.

## Autonomous Run

Removes the approval gate from the Work Rules for one task. The assistant goes through every phase without stopping to show me the plan, but still has to ask if it hits something it can't verify on its own. I use it when the task is small and clear, or when I'm leaving the desk and want it done when I'm back.

```
Run through all phases without stopping for plan approval, and report back when everything is done. If at any point you hit a question you can't answer by inspecting the code, ask me using the VS Code question tool, wait for the answer, then continue.
```

## Standing autonomy

The same as Autonomous Run, but standing: for work that repeats at volume (many sites, pages or
translations a day), where a stop for approval on every task would stall everything. Approval stays for
what deserves it. Paste it below the Work Rules, or send it once at the start of the session.

Approving every step isn't the safety it looks like. In one published test, people clicking through
permission prompts caught about one planted dangerous command in seven. Keep your approval for the few
things that deserve a real look, and put the rest behind checks ([Checks](../checks.md)) and rules the
assistant can't talk past ([Enforcement](../enforcement.md)).

```
Standing mode for this session: run every task through all phases without stopping for plan approval, and report when each is done, with its evidence. Stop and ask me, using the question tool, only before: changing the process, rules or tooling themselves; anything irreversible or destructive; spending money; anything public or sent to a person; or when you hit a question you can't answer by inspecting. When several outputs are made side by side, compare them with each other before reporting, not only each against its task.
```

## Away mode

For when I'm asleep or travelling and the work should keep moving without me. Nothing waits on a
question; what only I can decide goes on a list for when I'm back.

```
While I'm away, don't ask me anything. Decide what is reversible and write down why; put everything irreversible, public, paid or about people on a list for my return, each with your recommendation, and keep working on what is left. Keep a background heartbeat so nothing waits for a notification.
```

## Progress Check

Status report without breaking the flow. Comes back with a current todo list: done, in progress, remaining. Useful during long autonomous runs when I want to know where it's at but don't want it to stop.

```
Without stopping your work, give me a detailed status update: a current todo list showing what's done, what's in progress, and what's left. Then keep going.
```

## Self-Audit

Makes the assistant verify its own report against the actual code instead of its memory of what it did. Catches the usual problem where it says something is done, wired up or tested when it isn't. I send this at the end of every task, and always after an autonomous run.

```
Now audit your own work. Take every claim you made about what was done, changed, fixed or tested, and verify each one against the actual code, not against your memory of doing it. Report any claim that doesn't hold up, then fix it.
```

## Tests first

Before a change whose result matters more than its code (a migration, a rewrite, a fix for a bug that
came back), have the assistant write down what "done" means as tests, and read them before any code
changes. They are much shorter to review than the whole change, and they are where a misunderstanding is
cheapest to catch. More in [Checks](../checks.md#tests-first-then-frozen).

```
Before we change any code: we're going to [the change, and why]. Write the tests that tell us when it's done, and put them in [folder]. Focus on what could look fine and still be wrong, like [what worries me]. Test real flows from the outside, so any good solution passes. Where the behaviour has to stay the same, run generated inputs through today's code and save the results to compare against later. Keep the set small: I'll read every test. Show me which ones fail today and why, then stop so I can review them. After I approve them, don't edit them: if one looks wrong, stop and tell me.
```

Once you've approved them, protect the folder: a permission rule that denies edits to it if your tool
has one, and a diff of that folder against the approved commit right before you merge.

## Hand over a big task

For a long run you won't watch. It says what done is as a check rather than as a feeling, and what the
assistant should do when it hits a wall instead of working around it.

```
[What needs to happen, why, and what's out of scope.]

You're done when [check command] passes, including the tests in [folder]. Those tests check the work, so solve the real problem, not only the cases they cover, and don't change them or the check script.

I won't be around, so make the small decisions yourself, write each one down with its reason, and commit as you go. If you can't reach something you need, or a test looks wrong, push what you have and tell me what's blocking you instead of working around it.

When you're done, open a pull request with: how you tested it and the real output, the decisions you made, the risk, and how to revert it. Leave the merge to me.
```

## Hard-rule audit

Sorts your rules into what the model can judge and what has to be enforced, because a "never" in a
rules file is still up to the model. It only lists; nothing changes until you say so.

```
Go through my rules files, skills and agent prompts, and list every hard rule: the lines that say never, always, must or don't. For each one, ask: if it goes wrong once, can it be taken back? Then say whether it should become a permission rule, a hook, a CI check, or stay as judgment, and whether it applies everywhere or only to one skill or agent. For each one that stays, check it says why, in a plain sentence without capitals for emphasis. Also list rules that describe what the code already shows, and rules that look like fixes for an old model's mistake. Don't change anything; give me the list.
```
