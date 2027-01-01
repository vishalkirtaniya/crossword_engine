"""Logging setup and a @log_call decorator. LOG_LEVEL=DEBUG shows tracebacks."""

import functools
import logging
import os
import time

ROOT = "crossword_engine"


def setup_logging() -> None:
    logger = logging.getLogger(ROOT)
    logger.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
    if logger.handlers:  # already set up
        return
    handler = logging.StreamHandler()  # stderr, so JSON on stdout stays clean
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s %(levelname)-7s %(name)s: %(message)s", "%H:%M:%S"
        )
    )
    logger.addHandler(handler)


def log_call(func):
    """Log when a function starts, how long it takes and whether it fails.

    Arguments and return values are not logged: prompts are huge and hold answers.
    """
    # WHY: under "python -m" the module is "__main__", outside our logger tree.
    module = f"{ROOT}.main" if func.__module__ == "__main__" else func.__module__
    logger = logging.getLogger(module)
    name = func.__qualname__

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        logger.info("start  %s", name)
        start = time.perf_counter()
        try:
            result = func(*args, **kwargs)
        except Exception as exc:
            logger.error(
                "failed %s (%.2fs): %s: %s",
                name,
                time.perf_counter() - start,
                type(exc).__name__,
                str(exc)[:300],
            )
            logger.debug("traceback for %s", name, exc_info=True)
            raise
        logger.info("done   %s (%.2fs)", name, time.perf_counter() - start)
        return result

    return wrapper
