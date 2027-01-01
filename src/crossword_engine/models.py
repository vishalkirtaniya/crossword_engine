"""Create chat models. One place, so provider quirks stay out of the agents."""

import logging
import os

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.rate_limiters import InMemoryRateLimiter

from crossword_engine.config import settings

logger = logging.getLogger(__name__)

# WHY no "thinking" for these: it is slow and can use up the whole reply allowance.
FAST_ROLES = {"player", "creator"}

# WHY shared: the provider's limit covers the whole account, not one model object.
_limiter = InMemoryRateLimiter(
    requests_per_second=1 / settings.LLM_MIN_SECONDS,
    check_every_n_seconds=0.1,
    max_bucket_size=1,
)


class CallLogger(BaseCallbackHandler):
    """Numbers each request and shows why it ended."""

    count = 0

    def on_chat_model_start(self, serialized, messages, **kwargs) -> None:
        CallLogger.count += 1
        logger.info("LLM request #%d", CallLogger.count)

    def on_llm_end(self, response, **kwargs) -> None:
        info = response.generations[0][0].generation_info or {}
        # WHY: "length" means the reply was cut off, which explains empty answers.
        logger.info("finish_reason=%s", info.get("finish_reason"))


def model_name_for(role: str) -> str:
    # WHY MODEL_<ROLE>: for example MODEL_CREATOR, as written in .env.
    return os.getenv(f"MODEL_{role.upper()}") or settings.DEFAULT_MODEL


def _extra_body(role: str) -> dict:
    body: dict = {"max_tokens": settings.MAX_OUTPUT_TOKENS}
    if role in FAST_ROLES:  # each provider switches thinking off its own way
        if "nvidia" in settings.LLM_BASE_URL:
            body["chat_template_kwargs"] = {"enable_thinking": False}
        elif "openrouter" in settings.LLM_BASE_URL:
            body["reasoning"] = {"enabled": False}
    return body


def get_chat_model(role: str, temperature: float = 0.0) -> BaseChatModel:
    from langchain_openai import ChatOpenAI

    # WHY log it: a misspelt setting silently falls back to the default model.
    logger.info("%s model: %s", role, model_name_for(role))
    return ChatOpenAI(
        model=model_name_for(role),
        base_url=settings.LLM_BASE_URL,
        api_key=settings.require_api_key(),
        temperature=temperature,  # 0 so the player behaves the same every round
        timeout=settings.CHAT_TIMEOUT_SECONDS,
        max_retries=2,
        rate_limiter=_limiter,
        callbacks=[CallLogger()],
        extra_body=_extra_body(role),
    )
