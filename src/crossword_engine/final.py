"""Three puzzles on unseen days with the frozen strategy_v5.

uv run python -m crossword_engine.final
"""

import shutil

from crossword_engine import harness
from crossword_engine.creator.agent import ROOT, load_strategy
from crossword_engine.logging_utils import setup_logging
from crossword_engine.models import get_chat_model
from crossword_engine.news.ingest import Store

PUZZLES = 3


def final_days(root, store) -> list[str]:
    """Days never used for training, fixed on the first run."""
    plan = harness.read_json(root / "results" / "plan.json")
    if plan["player"] != harness.player_fingerprint():
        raise RuntimeError("the player changed since round 1")
    path = root / "results" / "final_days.json"
    days = harness.read_json(path) if path.exists() else []
    used = set(plan["days"]) | set(days)
    days += [d for d in harness.usable_days(store) if d not in used][
        : PUZZLES - len(days)
    ]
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
