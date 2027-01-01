"""Logging for every stage.

Normal:  uv run python -m crossword.news.ingest
Detail:  LOG_LEVEL=DEBUG uv run python -m crossword.news.ingest

WHY a decorator: one line above a function shows when it starts, how long it took
and how it failed, without logging code cluttering the function itself.
"""

import functools
import logging
import os
import time

log = logging.getLogger("crossword")


def setup():
    # WHY only entry points call this: tests then stay quiet.
    # WHY logs go to stderr (the default): JSON printed to stdout stays clean.
    logging.basicConfig(
        format="%(asctime)s %(levelname)-5s %(message)s", datefmt="%H:%M:%S"
    )
    log.setLevel(os.environ.get("LOG_LEVEL", "INFO").upper())


def short(value):
    # WHY shorten: prompts and articles are thousands of lines long.
    if isinstance(value, (str, bytes)):
        return repr(value[:60]) + (
            f"...({len(value):,} chars)" if len(value) > 60 else ""
        )
    if isinstance(value, (list, tuple, dict, set)):
        return f"{type(value).__name__}[{len(value)}]"
    if value is None or isinstance(value, (int, float)):
        return repr(value)
    return f"<{type(value).__name__}>"


def log_call(level=logging.INFO):
    def decorate(func):
        @functools.wraps(func)  # WHY: keeps the function's own name and docstring.
        def wrapper(*args, **kwargs):
            shown = [short(a) for a in args] + [
                f"{k}={short(v)}" for k, v in kwargs.items()
            ]
            log.log(level, "-> %s(%s)", func.__qualname__, ", ".join(shown))
            start = time.perf_counter()
            try:
                result = func(*args, **kwargs)
            except Exception as error:
                # WHY same level as the start line: every "->" then has a visible ending.
                log.log(
                    level,
                    "x  %s failed after %.1fs: %r",
                    func.__qualname__,
                    time.perf_counter() - start,
                    error,
                )
                raise  # WHY: logging must never change what the program does.
            log.log(
                level,
                "<- %s %.1fs: %s",
                func.__qualname__,
                time.perf_counter() - start,
                short(result),
            )
            return result

        return wrapper

    return decorate
