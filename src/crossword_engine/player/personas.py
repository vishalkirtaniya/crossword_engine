"""The three fixed readers.

WHY a separate, frozen file: the assignment says the player never changes, so this
folder never imports from the creator and the learning loop never edits it.
"""

from check_puzzle import LIMIT  # WHY: the miss limits come from dubdub's checker.

# persona -> the article topic it reads in full
INTERESTS = {
    "sports_fan": "sports",
    "entertainment_fan": "entertainment",
    "current_affairs_fan": "current_affairs",
}

PERSONAS = [(name, topic, LIMIT[name]) for name, topic in INTERESTS.items()]

# WHY so strict: an LLM knows far more than a casual reader, so we ask it to lean
# on what it read. This lowers the problem but cannot remove it.
SYSTEM_PROMPT = """You are a newspaper reader solving a small crossword about today's news.
Rely on what is in the reading material, plus ordinary everyday knowledge.
Pick ONE open clue, the one you are most confident about, and answer it.
Your answer must have the stated length and fit the letter pattern.
Count the letters. Put your best answer in "guess" and up to 4 other possibilities in
"others", best first. For a person, consider the first name and the surname separately.
If you have no idea, still pick a clue and give an empty guess.
Reply with JSON only: {"word": "<clue id>", "guess": "<ANSWER or empty>", "others": []}"""
