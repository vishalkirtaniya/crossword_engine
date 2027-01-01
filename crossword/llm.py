"""One small wrapper around any OpenAI-style chat API.

WHY no SDK: Gemini, Groq, OpenAI and others accept the same request, so changing
provider means editing .env, not code. Start commands with: uv run --env-file .env
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request

from crossword.logs import log, log_call

_last_call = 0.0
_requests = 0


def setting(name, default=None):
    value = os.environ.get(name, default)
    if not value:
        sys.exit(
            f"{name} is not set. Add it to .env and use: uv run --env-file .env ..."
        )
    return value


@log_call()
def chat(system, user, model):
    global _last_call, _requests
    url = setting("LLM_BASE_URL").rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        # WHY temperature 0: the player should behave the same way every round.
        "temperature": 0,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        # WHY set it: a provider's small default can cut a reply off before the answer.
        "max_tokens": 4000,
    }
    # WHY: Nemotron "thinks" by default, which is slow on long prompts. This field
    # is specific to some models, so it is only sent when asked for.
    if os.environ.get("LLM_THINKING", "").lower() == "off":
        payload["chat_template_kwargs"] = {"enable_thinking": False}
    body = json.dumps(payload).encode()
    headers = {
        "Authorization": f"Bearer {setting('LLM_API_KEY')}",
        "Content-Type": "application/json",
        # WHY: some providers block Python's default user agent.
        "User-Agent": "crossword-engine/0.1",
    }
    for attempt in range(5):
        # WHY pace calls: free tiers allow only a few requests per minute.
        gap = float(os.environ.get("LLM_MIN_SECONDS", "4.5"))
        time.sleep(max(0.0, gap - (time.time() - _last_call)))
        _last_call = time.time()
        # WHY count here: retries use up the provider's quota too.
        _requests += 1
        log.info("LLM request #%d this run", _requests)
        try:
            with urllib.request.urlopen(
                urllib.request.Request(url, body, headers), timeout=120
            ) as r:
                return json.loads(r.read())["choices"][0]["message"]["content"] or ""
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", "replace")[:500]
            # WHY retry only these: a bad key or model name will never fix itself.
            if error.code not in (429, 500, 502, 503) or attempt == 4:
                raise RuntimeError(f"LLM error {error.code}: {detail}") from None
            print(f"LLM busy ({error.code}), waiting", file=sys.stderr)
        except (urllib.error.URLError, TimeoutError) as error:
            # WHY log it: a silent retry looks like a frozen program.
            log.warning("LLM request failed (try %d of 5): %r", attempt + 1, error)
            if attempt == 4:
                raise RuntimeError(f"cannot reach the LLM: {error}") from None
        time.sleep(15 * (attempt + 1))
