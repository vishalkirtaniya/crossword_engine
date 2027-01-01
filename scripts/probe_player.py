"""Can the player answer obvious clues?   uv run python -m scripts.probe_player

WHY: a low score can come from bad clues or a weak player. These clues are fixed
and easy, so a miss here is the player's. Costs 32 LLM calls. Development only.
"""

from crossword_engine.models import get_chat_model
from crossword_engine.news.ingest import Store, load_pool
from crossword_engine.player.personas import SYSTEM_PROMPT
from crossword_engine.player.solver import clue_line, reading_material
from crossword_engine.schemas import MoveDraft
from crossword_engine.structured import _reply_text, extract_json

CLUES = {
    "PARIS": "Capital of France",
    "INDIA": "Country whose capital is New Delhi",
    "NVIDIA": "US chipmaker led by Jensen Huang",
    "BUMRAH": "Surname of Jasprit, India's fast bowler",
    "RBI": "Short name of India's central bank",
    "SACHIN": "First name of cricket great Tendulkar",
    "SENSEX": "The BSE's 30-share index",
    "VEENA": "Stringed instrument held by the goddess Saraswati",
}


def ask(model, material: str, answer: str, clue: str) -> str:
    """Return the guess for one clue, or a short note on why there is none."""
    word = {
        "id": "1A",
        "answer": answer,
        "clue": clue,
        "direction": "across",
        "row": 1,
        "col": 1,
    }
    user = f"{material}\n\nOPEN CLUES\n{clue_line(word, {})}\n\nYOUR EARLIER ATTEMPTS\nnone"
    try:
        text = _reply_text(model.invoke([("system", SYSTEM_PROMPT), ("human", user)]))
        return MoveDraft.model_validate_json(extract_json(text)).guess or "(blank)"
    except Exception as error:  # WHY broad: one bad call must not end the comparison
        return f"(failed: {type(error).__name__})"


def main():
    off = get_chat_model("player")
    # WHY 12000: thinking text counts against the limit, and 4000 may run out.
    on = off.model_copy(update={"extra_body": {"max_tokens": 12000}})
    articles = reading_material(load_pool(Store(), "2026-12-30"), "sports")
    totals = {}
    for thinking, model in (("off", off), ("on", on)):
        for reading, material in (("none", ""), ("articles", articles)):
            name = f"thinking {thinking}, reading {reading}"
            totals[name] = 0
            for answer, clue in CLUES.items():
                guess = ask(model, material, answer, clue)
                totals[name] += guess == answer
                print(f"{name:<32} {answer:<7} -> {guess}", flush=True)
    print()
    for name, right in totals.items():
        print(f"{name:<32} {right}/{len(CLUES)}")


if __name__ == "__main__":
    main()
