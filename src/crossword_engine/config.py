"""All settings in one frozen object, checked at startup."""

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()  # load .env before any setting below reads the environment


@dataclass(
    frozen=True
)  # WHY frozen: the player's settings must not drift between rounds
class Settings:
    LLM_BASE_URL: str = field(
        default_factory=lambda: os.getenv(
            "LLM_BASE_URL", "https://integrate.api.nvidia.com/v1"
        )
    )
    LLM_API_KEY: str = field(default_factory=lambda: os.getenv("LLM_API_KEY", ""))
    DEFAULT_MODEL: str = field(
        default_factory=lambda: os.getenv(
            "DEFAULT_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b"
        )
    )
    LLM_MIN_SECONDS: float = field(
        default_factory=lambda: float(os.getenv("LLM_MIN_SECONDS", "2"))
    )  # gap between calls, to stay under the per-minute limit
    CHAT_TIMEOUT_SECONDS: int = 180  # large prompts on a free endpoint can be slow
    MAX_OUTPUT_TOKENS: int = 4000
    PARSE_RETRIES: int = 2  # extra tries when a reply fails validation

    def __post_init__(self) -> None:  # bad settings fail at startup, not mid-run
        if self.LLM_MIN_SECONDS <= 0:
            raise ValueError("LLM_MIN_SECONDS must be above 0")
        if self.PARSE_RETRIES < 0:
            raise ValueError("PARSE_RETRIES must not be negative")

    def require_api_key(self) -> str:  # called when a model is created, not at import
        if not self.LLM_API_KEY:
            raise RuntimeError("LLM_API_KEY is not set; add it to your .env file")
        return self.LLM_API_KEY


settings = Settings()
