"""Three puzzles on unseen days with the frozen strategy_v5.

uv run python -m crossword_engine.final
"""

import logging
import shutil
from datetime import datetime, timedelta, timezone

from crossword_engine import harness
from crossword_engine.creator.agent import ROOT, load_strategy
from crossword_engine.logging_utils import setup_logging
from crossword_engine.models import get_chat_model
from crossword_engine.news.ingest import Store

PUZZLES = 3
logger = logging.getLogger("crossword_engine.final")


def yesterday() -> str:
    ist = timezone(timedelta(hours=5, minutes=30))
    return (datetime.now(ist).date() - timedelta(days=1)).isoformat()


def final_days(root, store) -> list[str]:
    """Days never used for training, fixed on the first run.

    One of them is yesterday: the assignment requires the day before submission.
    """
    plan = harness.read_json(root / "results" / "plan.json")
    if plan["player"] != harness.player_fingerprint():
        raise RuntimeError("the player changed since round 1")
    path = root / "results" / "final_days.json"
    if path.exists():
        days = harness.read_json(path)
        if yesterday() not in days:
            logger.warning(
                "%s is not a final day; to submit today, delete results/final and "
                "results/final_days.json and run again",
                yesterday(),
            )
        return days

    unused = sorted(d for d in harness.usable_days(store) if d not in plan["days"])
    required = yesterday()
    if required not in unused:
        raise RuntimeError(
            f"no usable unseen news for {required}; run ingest, then try again"
        )
    others = [d for d in unused if d != required]
    # WHY stop before saving: a partial list would never be completed later.
    if len(others) < PUZZLES - 1:
        raise RuntimeError(f"need {PUZZLES} unseen days, have {len(others) + 1}")
    days = sorted(others[-(PUZZLES - 1) :] + [required])
    harness.write_json(path, days)
    return days


def run(root, store, creator, player) -> int:
    strategy = load_strategy(root / "strategy" / f"strategy_v{harness.ROUNDS}.json")
    days = final_days(root, store)
    for n, day in enumerate(days, 1):
        # WHY no reflect call: the creator is frozen for the final puzzles.
        folder = root / "results" / "final"
        harness.make_and_play(
            f"final-{n}",
            day,
            folder / f"final-{n}",
            store,
            strategy,
            creator,
            player,
            folder / f"final-{n}.json",
        )
    return len(days)


def main():
    setup_logging()
    done = run(
        ROOT,
        Store(),
        get_chat_model("creator", temperature=0.4),
        get_chat_model("player"),
    )
    for path in sorted((ROOT / "results" / "final").glob("final-*.json")):
        shutil.copy(
            path, ROOT / path.name
        )  # WHY: easy to find and check from the repo root
    print(f"{done} of {PUZZLES} final puzzles done")


if __name__ == "__main__":
    main()
