"""provider: one OpenAI-compatible chat-completions request, with retries.

The API key is read inside ask_model and only there, and goes only into the Authorization header.
It is never printed, logged or written: an error text the API sends back has the key's value
replaced, then links and long ids removed (a provider's dashboard link can carry an id tied to the
account or the key). Redirects are never followed: they would carry the key elsewhere.
429, 5xx answers and timeouts are tried again, up to 5 attempts, after the API's Retry-After or a
jittered backoff; other errors are not.
"""
import email.utils
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request

from safety import OPENER, Usage

REQUEST_SECONDS, RETRIES, RETRY_WAIT_CAP = 300, 5, 120
LINK = re.compile(r"(?i)\b(?:[a-z][a-z0-9+.-]*://|www\.)\S+")
TOKEN = re.compile(r"[A-Za-z0-9_\-]{16,}")  # removed when it holds a digit: an id, not a word
CONTEXT_FULL = re.compile(r"(?i)context.{0,30}(length|window|limit|too long|exceed)|too many tokens|maximum.{0,20}tokens")


class ApiFailed(Exception):
    """The API failed or sent something unusable: exit code 3."""


class Retry(ApiFailed):
    """A failure worth another attempt, after `wait` seconds when the API said how long."""

    def __init__(self, message, wait=None):
        super().__init__(message)
        self.wait = wait


def clean_error(text):
    """An API error made safe to print: its message only, no links, no long ids, one short line."""
    try:
        data = json.loads(text)
    except ValueError:
        data = None
    if isinstance(data, dict) and "error" in data:
        error = data["error"]
        if isinstance(error, dict):
            metadata = error.get("metadata")  # OpenRouter puts the provider's own words in metadata.raw
            raw = metadata.get("raw") if isinstance(metadata, dict) else None
            text = " ".join(str(part) for part in (error.get("message"), raw) if part)
        else:
            text = str(error)
    text = LINK.sub("[link removed]", text)
    text = TOKEN.sub(lambda m: "[id removed]" if re.search(r"\d", m.group()) else m.group(), text)
    return " ".join(text.split())[:300] or "no details"


def retry_after(value):
    """Seconds to wait from a Retry-After header (seconds or an HTTP date), or None."""
    if not value:
        return None
    try:
        seconds = float(value)
    except ValueError:
        try:
            seconds = email.utils.parsedate_to_datetime(value).timestamp() - time.time()
        except (TypeError, ValueError):
            return None
    return min(RETRY_WAIT_CAP, max(0.0, seconds))


def ask_model(args, messages, tools, timeout):
    """POST one chat completion and return the decoded answer. tools=None offers no tools."""
    if args.key_file:
        try:
            with open(args.key_file, encoding="utf-8") as handle:
                key = handle.read().strip()
        except OSError as error:
            raise Usage(f"the key file could not be read ({error.strerror})")
    else:
        key = os.environ.get(args.key_env, "").strip()
    if not key:
        raise Usage("the key is empty")
    body = {"model": args.model, "messages": messages}
    if tools:
        body["tools"] = tools
    if getattr(args, "reasoning", False):
        body["reasoning"] = {"enabled": True}  # models without thinking ignore it at OpenRouter
    request = urllib.request.Request(args.base_url.rstrip("/") + "/chat/completions", method="POST",
                                     data=json.dumps(body).encode("utf-8"),
                                     headers={"Content-Type": "application/json", "Authorization": "Bearer " + key})
    try:
        with OPENER.open(request, timeout=timeout) as response:
            text = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as error:
        if 300 <= error.code < 400:
            raise ApiFailed(f"HTTP {error.code}: the API sent a redirect, which is never followed")
        detail = clean_error(error.read().decode("utf-8", errors="replace").replace(key, "[key]"))
        if error.code == 429 or error.code >= 500:
            raise Retry(f"HTTP {error.code}: {detail}", retry_after(error.headers.get("Retry-After")))
        if CONTEXT_FULL.search(detail):
            raise ApiFailed(f"the conversation no longer fits the model's context; give it a smaller task "
                            f"(HTTP {error.code}: {detail})")
        raise ApiFailed(f"HTTP {error.code}: {detail}")
    except OSError as error:  # no connection, a timeout, a TLS failure (URLError is an OSError)
        raise Retry(f"no answer: {clean_error(str(getattr(error, 'reason', error)).replace(key, '[key]'))}")
    try:
        answer = json.loads(text)
    except ValueError:
        raise ApiFailed("the answer is not JSON")
    if not isinstance(answer, dict) or not answer.get("choices"):
        raise ApiFailed(clean_error(text.replace(key, "[key]")))
    return answer


def ask_with_retries(args, messages, tools, deadline):
    """ask_model, tried again after a Retry failure while attempts and time are left."""
    for attempt in range(1, RETRIES + 1):
        try:
            return ask_model(args, messages, tools, max(1.0, min(REQUEST_SECONDS, deadline - time.monotonic())))
        except Retry as problem:
            wait = problem.wait if problem.wait is not None else min(60, 2 ** attempt) * random.uniform(0.5, 1.5)
            if attempt == RETRIES or time.monotonic() + wait >= deadline:
                raise ApiFailed(f"{problem} (after {attempt} attempt(s))")
            print(f"mini-agent: {problem}; trying again in {wait:.0f} s", file=sys.stderr)
            time.sleep(wait)


def first_message(answer):
    """The message of the answer's first choice, or ApiFailed."""
    choice = answer["choices"][0] if isinstance(answer["choices"], list) else None
    message = choice.get("message") if isinstance(choice, dict) else None
    if not isinstance(message, dict):
        raise ApiFailed("the answer holds no message")
    return message
