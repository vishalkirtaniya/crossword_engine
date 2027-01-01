"""Play one puzzle as each persona.

Try it: uv run --env-file .env python -m crossword.player.solver sample_puzzle.json --date 2026-12-30
Add --dry-run to see prompt sizes without calling the LLM.

WHY code runs the game and the LLM only guesses: scoring, revealing letters and
giving up are rules, so the model must not be able to bend them.
"""

import argparse
import hashlib
import json
import logging
import re

from crossword import llm
from crossword.logs import log, log_call, setup
from crossword.news.ingest import Store, load_pool
from crossword.player.personas import PERSONAS, SYSTEM_PROMPT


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


@log_call(logging.DEBUG)
def parse_reply(reply, open_ids):
    match = re.search(r"\{.*?\}", reply, re.DOTALL)
    try:
        data = json.loads(match.group(0))
        word = str(data["word"]).upper().strip()
        guess = re.sub(r"[^A-Z]", "", str(data.get("guess") or "").upper())
    except (AttributeError, ValueError, KeyError, TypeError):
        return None
    return (word, guess) if word in open_ids else None


@log_call()
def play(puzzle, pool, persona, ask):
    """`ask(system, user)` returns the model's reply. Tests pass a fake one."""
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
        for _ in range(3):
            move = parse_reply(ask(SYSTEM_PROMPT, user), open_words)
            if move:
                break
            log.warning("%s: unusable reply, asking again", name)
        else:
            # WHY stop instead of counting a miss: a formatting fault is our bug,
            # and logging it as a miss would mislead the learning loop.
            raise RuntimeError(f"{name}: no usable reply after 3 tries")

        word_id, guess = move
        word = open_words.pop(word_id)  # WHY: one attempt per word.
        attempts.append({"word": word_id, "guess": guess})
        if guess == word["answer"]:
            solved, streak = solved + 1, 0
            revealed.update(zip(cells(word), guess))
            history.append(f"{word_id}: {guess} (correct)")
        else:
            streak += 1
            history.append(f"{word_id}: {guess or 'no answer'} (wrong)")
        # WHY log each move: this is where you see how a persona actually plays.
        log.info("%s: %s | miss streak %d/%d", name, history[-1], streak, limit)

    return {
        "persona": name,
        "attempts": attempts,
        "gave_up": streak >= limit,
        "words_solved": solved,
    }


def play_all(puzzle, pool, ask):
    return [play(puzzle, pool, persona, ask) for persona in PERSONAS]


def fingerprint(model):
    # WHY log this each round: it proves the player's prompt and model never changed.
    return hashlib.sha256(f"{model}\n{SYSTEM_PROMPT}".encode()).hexdigest()[:12]


def main():
    setup()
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

    model = llm.setting("PLAYER_MODEL")
    plays = play_all(puzzle, pool, lambda system, user: llm.chat(system, user, model))
    print(json.dumps(plays, indent=2))
    print("player fingerprint:", fingerprint(model))


if __name__ == "__main__":
    main()
