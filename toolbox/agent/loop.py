"""loop: the one turn loop. Ask the model, run its tool calls, send back the results, repeat.

It stops when the model answers without a tool call, or at a cap:
- --max-steps: then one last request with no tools offered, asking for a final answer (what was
  done, what is unfinished, next steps); a fixed text if that request fails too;
- --max-seconds, checked before each step;
- three turns in a row in which no call could be run (calls.Strikes);
- the same call (tool and arguments) 20 times (RepeatGuard).
A reply that announces an action without taking it ("I will read...") gets a short nudge, at most
twice; after that the reply is taken as the answer.

With a `finish` (swarm mode, swarm.py), a turn ends with a call to the finish tool instead (a
member's `post`): finish.take() checks each such call and sets finish.over once the turn is over.
A reply without a tool call is reminded to make that call, a turn with two steps left gets
finish.warning once, and the step cap's last request offers only the finish tool.
"""
import json
import sys
import time

import calls
import prompt
import provider
from safety import Refused, error_text
from transcript import clear_old_results

ANSWERED, CAP_HIT = 0, 1
NUDGES = 2


class RepeatGuard:
    """Counts identical calls: a note at the 3rd, a failing one refused from the 5th, a stop at the 20th."""
    NOTE, REFUSE, STOP = 3, 5, 20

    def __init__(self):
        self.counts, self.failing = {}, set()

    def run(self, toolset, name, arguments):
        key = name + json.dumps(arguments, sort_keys=True)  # the same call, however its JSON was spaced
        count = self.counts[key] = self.counts.get(key, 0) + 1
        if count >= self.REFUSE and key in self.failing:
            return error_text(f"refused: this exact call failed before and this is its {count}th time; "
                              "change it or give your final answer")
        result = calls.run_call(toolset, name, arguments)
        (self.failing.add if result.startswith("error:") else self.failing.discard)(key)
        if count >= self.NOTE:
            result += (f"\n[note: this exact call was made {count} times; its result will not change. "
                       "Try something else, or give your final answer.]")
        return result

    def must_stop(self):
        return any(count >= self.STOP for count in self.counts.values())


def run_loop(args, toolset, messages, transcript, totals, finish=None):
    """Run until an answer or a cap. Returns (exit code, why it stopped, the text to print or None)."""
    deadline = time.monotonic() + args.max_seconds
    seen_ids, guard, strikes, nudges = set(), RepeatGuard(), calls.Strikes(), 0
    offered = toolset.offered() + (finish.specs if finish else [])
    for step in range(1, args.max_steps + 1):
        if time.monotonic() >= deadline:
            reason = f"the time cap ({args.max_seconds:g} s) was hit"
            return CAP_HIT, reason, None if finish else prompt.FALLBACK.format(reason)
        if finish and step > 1 and step == args.max_steps - 1:
            # Two steps left, this one included: a member that read until the cap never posted.
            messages.append({"role": "user", "content": finish.warning})
            transcript.write(step, messages[-1])
        clear_old_results(messages)
        answer = provider.ask_with_retries(args, messages, offered, deadline)
        totals.steps = step
        totals.add_usage(answer.get("usage"))
        message = provider.first_message(answer)
        tool_calls = calls.normalized_calls(message, step, seen_ids)
        kept = {"role": "assistant", "content": message.get("content")}
        if tool_calls:
            kept["tool_calls"] = tool_calls
        messages.append(kept)
        # The record also keeps what the model thought before answering (OpenRouter's `reasoning`,
        # when the model sends it) and this step's token use; neither goes back to the model.
        extra = {"usage": answer.get("usage")} if isinstance(answer.get("usage"), dict) else {}
        if isinstance(message.get("reasoning"), str) and message["reasoning"].strip():
            extra["reasoning"] = message["reasoning"]
        transcript.write(step, kept, **extra)
        if not tool_calls:
            text = message.get("content") or ""
            if nudges < NUDGES and (finish or prompt.ANNOUNCES.search(text)):
                nudges += 1
                messages.append({"role": "user", "content": finish.nudge if finish else prompt.NUDGE})
                transcript.write(step, messages[-1])
                continue
            return (CAP_HIT, f"no {finish.name} after {NUDGES} reminders", None) if finish else (ANSWERED, "answered", text)
        valid = 0
        for call in tool_calls:  # every call gets exactly one tool result, errors included
            if finish and (finish.over or call["function"].get("name") == finish.name):
                valid += 1
                messages.append({"role": "tool", "tool_call_id": call["id"], "content": finish.take(call, message)})
                transcript.write(step, messages[-1], tool=finish.name, arguments=call["function"].get("arguments"))
                continue
            try:
                name, arguments = calls.check_call(toolset, call)
            except Refused as refusal:
                name, arguments, result = None, None, error_text(refusal)
            else:
                valid += 1
                result = guard.run(toolset, name, arguments)
            totals.tool_calls += 1
            if args.verbose:
                show(step, call, result)
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})
            transcript.write(step, messages[-1], tool=name, arguments=arguments, result_bytes=len(result.encode("utf-8")))
        if finish and finish.over:
            return ANSWERED, "posted", None
        if strikes.turn(valid):
            return CAP_HIT, f"{calls.STRIKES} turns in a row without a valid tool call", None
        if guard.must_stop():
            return CAP_HIT, f"the same call was made {RepeatGuard.STOP} times", None
    reason = f"the step cap ({args.max_steps}) was hit"
    text = wrap_up(args, messages, transcript, totals, deadline, finish)
    if finish:
        return (ANSWERED, "posted at the step cap", None) if finish.over else (CAP_HIT, reason, None)
    return CAP_HIT, reason, text or prompt.FALLBACK.format(reason)


def wrap_up(args, messages, transcript, totals, deadline, finish=None):
    """One last request: no tools offered (or only the finish tool), for a final answer; None if it fails.

    With a finish tool, a refused call gets the one more request its refusal promised."""
    step = args.max_steps + 1
    messages.append({"role": "user", "content": finish.wrap_up if finish else prompt.WRAP_UP})
    transcript.write(step, messages[-1])
    text = None
    for _ in range(2 if finish else 1):
        if deadline - time.monotonic() < 1:
            return text
        try:
            answer = provider.ask_model(args, messages, finish.specs if finish else None,
                                        min(provider.REQUEST_SECONDS, deadline - time.monotonic()))
            totals.add_usage(answer.get("usage"))
            message = provider.first_message(answer)
        except provider.ApiFailed:
            return text
        kept = {"role": "assistant", "content": message.get("content")}
        posts = calls.normalized_calls(message, step, set()) if finish else []
        if posts:
            kept["tool_calls"] = posts
        messages.append(kept)
        transcript.write(step, kept)
        text = kept["content"]
        for call in posts:  # only the finish tool was offered: any call is taken as one
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": finish.take(call, message)})
            transcript.write(step, messages[-1], tool=finish.name, arguments=call["function"].get("arguments"))
        if not posts or finish.over:
            break
    return text


def show(step, call, result):
    """--verbose: what the model asked for, and the first line it got back, on standard error."""
    asked = f"{call['function'].get('name')} {call['function'].get('arguments')}"[:200]
    lines = [line for line in result.splitlines() if not line.startswith("[tool output")] or [""]
    print(f"step {step}: {asked} -> {lines[0][:120]}", file=sys.stderr)
