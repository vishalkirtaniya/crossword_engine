"""One command for all 5 rounds:   uv run python -m crossword_engine.run

Safe to rerun: finished steps are skipped.
"""

from crossword_engine import harness
from crossword_engine.creator.agent import ROOT
from crossword_engine.logging_utils import setup_logging
from crossword_engine.models import get_chat_model
from crossword_engine.news.ingest import Store


def main():
    setup_logging()
    done = harness.run(
        ROOT,
        Store(),
        get_chat_model("creator", temperature=0.4),
        get_chat_model("player"),
    )
    if done < harness.ROUNDS:
        print(
            f"{done} of {harness.ROUNDS} rounds done. Ingest more days, then run this again."
        )
    else:
        print("All rounds done. See results/improvement_log.md")


if __name__ == "__main__":
    main()
