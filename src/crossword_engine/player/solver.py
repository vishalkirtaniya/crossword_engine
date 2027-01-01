"""Play one puzzle as each persona.

Try it: uv run --env-file .env python -m crossword_engine.player.solver sample_puzzle.json --date 2026-12-30
Add --dry-run to see prompt sizes without calling the LLM.

WHY code runs the game and the LLM only guesses: scoring, revealing letters and
giving up are rules, so the model must not be able to bend them.
"""

import argparse
import hashlib
import json
import logging

from crossword_engine.logging_utils import log_call, setup_logging
from crossword_engine.models import get_chat_model, model_name_for
from crossword_engine.news.ingest import Store, load_pool
from crossword_engine.player.personas import PERSONAS, SYSTEM_PROMPT
from crossword_engine.schemas import Attempt, MoveDraft, Play
from crossword_engine.structured import invoke_structured

logger = logging.getLogger("crossword_engine.player")


def reading_material(pool, topic):
    # WHY the whole pool: seeing only the 8 source articles would give the puzzle away.
    full = [f"## {a['title']}\n{a['text']}" for a in pool if a["topic"] == topic]
    headlines = [f"- {a['title']}" for a in pool if a["topic"] != topic]
    return (
        "ARTICLES YOU READ IN FULL\n\n"
        + "\n\n".join(full)
        + "\n\nOTHER HEADLINES YOU SAW\n"
        + "\n".join(headlines)
    )


def cells(word):
    dr, dc = (0, 1) if word["direction"] == "across" else (1, 0)
    return [
        (word["row"] + dr * i, word["col"] + dc * i) for i in range(len(word["answer"]))
    ]


def clue_line(word, revealed):
    # WHY only id, clue, length and pattern: the answer, topic and source article
    # must never reach the player.
    pattern = " ".join(revealed.get(cell, "_") for cell in cells(word))
    return f"{word['id']} ({len(word['answer'])} letters) [{pattern}] {word['clue']}"


@log_call
def play(puzzle: dict, pool: list[dict], persona: tuple, model) -> dict:
    """`model` is any LangChain chat model. Tests pass a fake one."""
    name, topic, limit = persona
    # WHY material first: it never changes during a game, so providers can cache it.
    material = reading_material(pool, topic)
    # WHY all state is local: the player has no memory between puzzles.
    revealed, attempts, history, streak, solved = {}, [], [], 0, 0
    open_words = {w["id"]: w for w in puzzle["words"]}

    while open_words and streak < limit:
        user = (
            material
            + "\n\nOPEN CLUES\n"
            + "\n".join(clue_line(w, revealed) for w in open_words.values())
            + "\n\nYOUR EARLIER ATTEMPTS\n"
            + ("\n".join(history) or "none")
        )
        # WHY no fallback: if no valid reply comes, the run stops. Counting a
        # formatting fault as a miss would mislead the learning loop.
        move = invoke_structured(
            model,
            SYSTEM_PROMPT,
            user,
            MoveDraft,
            check=lambda m: (
                []
                if m.word in open_words
                else [f"word must be one of: {', '.join(open_words)}"]
            ),
        )
        word = open_words.pop(move.word)  # WHY: one attempt per word.
        attempts.append(Attempt(word=move.word, guess=move.guess))
        if move.guess == word["answer"]:
            solved, streak = solved + 1, 0
            revealed.update(zip(cells(word), move.guess))
            history.append(f"{move.word}: {move.guess} (correct)")
        else:
            streak += 1
            history.append(f"{move.word}: {move.guess or 'no answer'} (wrong)")
        logger.info("%s: %s | miss streak %d/%d", name, history[-1], streak, limit)

    return Play(
        persona=name, attempts=attempts, gave_up=streak >= limit, words_solved=solved
    ).model_dump(mode="json")


def play_all(puzzle, pool, model):
    return [play(puzzle, pool, persona, model) for persona in PERSONAS]


def fingerprint(model):
    # WHY log this each round: it proves the player's prompt and model never changed.
    return hashlib.sha256(f"{model}\n{SYSTEM_PROMPT}".encode()).hexdigest()[:12]


def main():
    setup_logging()
    parser = argparse.ArgumentParser()
    parser.add_argument("puzzle")
    parser.add_argument("--date", help="news day to read (default: the puzzle's)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    with open(args.puzzle, encoding="utf-8") as handle:
        puzzle = json.load(handle)
    pool = load_pool(Store(), args.date or puzzle["news_date"])

    if args.dry_run:
        for name, topic, _ in PERSONAS:
            size = len(SYSTEM_PROMPT) + len(reading_material(pool, topic))
            # WHY 4: a rough characters-per-token figure for English.
            print(
                f"{name}: about {size // 4:,} tokens per call, at most {len(puzzle['words'])} calls"
            )
        return

    plays = play_all(puzzle, pool, get_chat_model("player"))
    print(json.dumps(plays, indent=2))
    print("player fingerprint:", fingerprint(model_name_for("player")))


if __name__ == "__main__":
    main()
