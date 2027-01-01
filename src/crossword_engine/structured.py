"""Ask a model for JSON that matches a Pydantic schema, and retry with the errors."""

import logging
from collections.abc import Callable
from typing import TypeVar

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from pydantic import BaseModel, ValidationError

from crossword_engine.config import settings
from crossword_engine.logging_utils import log_call

T = TypeVar("T", bound=BaseModel)
logger = logging.getLogger(__name__)


class StructuredOutputError(RuntimeError):
    pass


def extract_json(text: str) -> str:
    # WHY first "{" to last "}": models often wrap JSON in fences or chatter.
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("the reply contains no JSON object")
    return text[start : end + 1]


def _reply_text(reply) -> str:
    content = getattr(reply, "content", reply)
    if isinstance(content, str):
        return content
    return "".join(
        p.get("text", "") if isinstance(p, dict) else str(p) for p in content
    )


def _describe(exc: Exception) -> str:
    if isinstance(exc, ValidationError):
        return "; ".join(
            f"{'.'.join(str(p) for p in e['loc']) or 'reply'}: {e['msg']}"
            for e in exc.errors()
        )[:800]
    return str(exc)[:800]


@log_call
def invoke_structured(
    model,
    system: str,
    user: str,
    schema: type[T],
    max_retries: int | None = None,
    check: Callable[[T], list[str]] | None = None,
) -> T:
    retries = settings.PARSE_RETRIES if max_retries is None else max_retries
    messages = [SystemMessage(content=system), HumanMessage(content=user)]
    last = ""
    for attempt in range(retries + 1):
        text = _reply_text(model.invoke(messages))
        try:
            obj = schema.model_validate_json(extract_json(text))
        except ValueError as exc:  # ValidationError is a ValueError too
            last = _describe(exc)
        else:
            problems = check(obj) if check else []  # rules a schema cannot express
            if not problems:
                return obj
            last = "; ".join(problems)[:1200]
        logger.warning("invalid reply (try %d): %s", attempt + 1, last)
        messages += [
            # WHY the placeholder: some APIs reject an empty assistant message.
            AIMessage(content=text or "(empty reply)"),
            HumanMessage(
                content=f"Your reply was not valid: {last}\nReturn only the corrected JSON object."
            ),
        ]
    raise StructuredOutputError(
        f"no valid {schema.__name__} after {retries + 1} attempts: {last}"
    )
