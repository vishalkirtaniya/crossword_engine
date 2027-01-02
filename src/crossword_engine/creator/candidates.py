"""Turn one day's articles into checked candidate answers.

WHY the split: the model suggests and writes, code decides what is allowed in.
"""

import logging
import re

from crossword_engine.creator.checks import answer_ok, clue_leaks, grounded
from crossword_engine.logging_utils import log_call
from crossword_engine.schemas import CandidateList, Strategy, VerdictList
from crossword_engine.structured import invoke_structured, StructuredOutputError

logger = logging.getLogger(__name__)

MAX_ARTICLE_CHARS = 3000  # WHY: news leads with the key facts, and prompts stay small
MAX_CLUE_CHARS = 90
TARGET_PER_TOPIC = 10  # enough choice for the grid builder
PROPOSE_ROUNDS = 2
# WHY: these are in every article and make dull answers.
DULL = {
    # WHY: correct but no fun to solve.
    "INDIA",
    "INDIAN",
    "FILM",
    "FILMS",
    "MOVIE",
    "CITY",
    "STATE",
    "TEAM",
    "MATCH",
    "PLAYER",
    "PEOPLE",
    "SPORT",
    "SPORTS",
    "WORLD",
    "GOVT",
    "THE",
    "AND",
    "FOR",
    "SAID",
    "ALSO",
    "TODAY",
    "YEAR",
    "NEWS",
    "WEDNESDAY",
    "THURSDAY",
}
# WHY: year-end roundups are dated today but retell old events.
ROUNDUP = re.compile(r"\bin 20\d\d\b|year[- ]end|look(ing)? back|rewind", re.IGNORECASE)

PROPOSE_PROMPT = """You set crossword clues from today's news for casual readers. Most of them
have NOT read the article: they saw only its headline, and they know everyday facts.
From the numbered articles, suggest 14 answers. Each answer is ONE word of 3 to 9 letters that
appears in its article: a well-known name, place or concrete noun that a reader would enjoy
guessing. Skip obscure people, local names, horse names, and words that are only part of a
longer name (such as NEW from New Delhi).
For each give: the article number, a sentence copied word for word from that article that
contains the answer, an easy clue and a hard clue.
Every clue must:
- say what kind of thing the answer is (a city, a company, a sport term);
- add a well-known fact or the headline's topic, so a reader can work the answer out;
- point to one answer only, and stand alone without "the film", "the team" or "the report";
- be true according to the article or to very common knowledge, and not contain the answer.
Too vague: "A city in Asia." Needs the article: "Venue named in the third paragraph."
Good: "Japanese capital that hosted the 2020 Olympics."
The hard clue is less direct than the easy one, but still solvable without the article.
Never use card-game columns, or stories about death, violence or abuse.
{rules}
Reply with JSON only:
{{"candidates": [{{"article": 1, "answer": "...", "evidence": "...",
"easy_clue": "...", "hard_clue": "..."}}]}}"""

VERIFY_PROMPT = """You check crossword clues. Each item gives an answer, its article's headline,
a sentence of evidence and two clues. A clue may use the headline, the evidence and well-known
general facts (such as a country's capital or what a company makes). Say false only if a clue
states something that none of these support, if another name or thing fits it just as well, or
if it is so vague that many unrelated words would fit it.
Reply with JSON only: {"verdicts": [{"id": 0, "supported": true}]}"""


def _words(text: str) -> str:
    return " " + " ".join(re.findall(r"\w+", text.casefold())) + " "


def problem(draft, articles: list[dict], used: set[str]) -> str | None:
    """Why a candidate is rejected, or None if it is usable."""
    if not 1 <= draft.article <= len(articles):
        return "unknown article"
    article = articles[draft.article - 1]
    source = f"{article['title']}. {article['text']}"
    if not answer_ok(draft.answer) or draft.answer in DULL:
        return "answer unusable"
    if draft.answer in used:
        return "duplicate"
    if not grounded(draft.answer, source):
        return "answer not in article"
    # WHY: a made-up "quote" is the clearest sign of a made-up clue.
    if _words(draft.evidence) not in _words(source) or not grounded(
        draft.answer, draft.evidence
    ):
        return "evidence not in article"
    for clue in (draft.easy_clue, draft.hard_clue):
        if not clue or len(clue) > MAX_CLUE_CHARS or clue_leaks(clue, draft.answer):
            return "bad clue"
    return None


def _candidate(draft, article: dict, headlines: str) -> dict:
    return {
        "answer": draft.answer,
        "topic": article["topic"],  # WHY from the article: the creator cannot relabel
        "easy_clue": draft.easy_clue,
        "hard_clue": draft.hard_clue,
        "evidence": draft.evidence,
        # WHY every headline: the player sees them all, not only the source's.
        "in_headline": grounded(draft.answer, headlines),
        "source": {
            "title": article["title"],
            "url": article["url"],
            "published_date": article["published_date"],
        },
    }


def verify(candidates: list[dict], model) -> list[dict]:
    """A second pass that drops clues the evidence does not support."""
    if not candidates:
        return []
    user = "\n\n".join(
        f"id {i}\nanswer: {c['answer']}\nheadline: {c['source']['title']}\n"
        f"evidence: {c['evidence']}\n"
        f"easy: {c['easy_clue']}\nhard: {c['hard_clue']}"
        for i, c in enumerate(candidates)
    )
    reply = invoke_structured(model, VERIFY_PROMPT, user, VerdictList)
    # WHY keep only explicit yes: a skipped item has not been checked.
    approved = {v.id for v in reply.verdicts if v.supported}
    return [c for i, c in enumerate(candidates) if i in approved]


@log_call
def propose(pool: list[dict], strategy: Strategy, model) -> list[dict]:
    rules = "\n".join(f"- {rule}" for rule in strategy.clue_rules)
    system = PROPOSE_PROMPT.format(rules=rules)
    found, used = [], set()
    headlines = "\n".join(a["title"] for a in pool)
    # WHY one topic at a time: smaller prompts, and no topic gets crowded out.
    for topic in sorted({a["topic"] for a in pool}):
        articles = [
            a
            for a in pool
            if a["topic"] == topic and not ROUNDUP.search(a["title"])
            # WHY: racing reports are lists of horse names nobody can guess.
            and "/sport/races/" not in a["url"]
        ]
        if not articles:
            continue
        listing = "\n\n".join(
            f"ARTICLE {n}: {a['title']}\n{a['text'][:MAX_ARTICLE_CHARS]}"
            for n, a in enumerate(articles, 1)
        )
        good = []
        for _ in range(PROPOSE_ROUNDS):
            taken = f"\n\nDo not repeat: {', '.join(sorted(used))}" if used else ""
            try:
                reply = invoke_structured(model, system, listing + taken, CandidateList)
            except StructuredOutputError as error:
                logger.warning("%s: unreadable reply, skipping: %s", topic, error)
                continue
            fresh, rejected = [], {}
            for draft in reply.candidates:
                why = problem(draft, articles, used)
                if why:
                    rejected[why] = rejected.get(why, 0) + 1
                    continue
                used.add(draft.answer)
                fresh.append(_candidate(draft, articles[draft.article - 1], headlines))
            checked = verify(fresh, model)
            good += checked
            logger.info(
                "%s: %d usable, %d unsupported, rejected %s",
                topic,
                len(checked),
                len(fresh) - len(checked),
                rejected,
            )
            if len(good) >= TARGET_PER_TOPIC:
                break
        found += good
    return found
