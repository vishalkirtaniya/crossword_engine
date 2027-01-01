# Crossword Engine That Learns

Two agents built on daily news. The **creator** makes a 9×9 crossword with 8 connected words. The **player** solves it as three personas. The creator changes its strategy over 5 rounds using only the play logs.

**Target:** each persona solves 5 or 6 of the 8 words. **Result:** better than the starting creator on unseen days, but most plays still miss the target (see [Results](#results) and [WRITEUP.md](WRITEUP.md)).

## Setup

```bash
uv sync
cp .env.example .env      # add LLM_API_KEY
uv run pytest -q
```

## Run

```bash
# 1. Collect news (article text stays in data/news, which is not committed)
uv run python -m crossword_engine.news.ingest                        # today's feeds
uv run python -m crossword_engine.news.backfill 2026-12-08 2026-12-09   # past days

# 2. All 5 rounds, unattended. A rerun resumes from saved steps.
uv run python run.py

# 3. Three final puzzles on unused days, then the comparison
uv run python -m crossword_engine.final
uv run python -m crossword_engine.evaluate

# Validate puzzle files
uv run python check_puzzle.py final-*.json results/rounds/round-*.json
```

News is collected separately from `run.py`. A day is usable when it is over and has at least 6 articles in each topic.

The repository already holds finished results, so `run.py` will report that all rounds are done. To start again, delete `results/plan.json`, `results/rounds/`, `results/final/`, `results/comparison/`, `results/final_days.json` and `strategy/strategy_v1.json` to `v5.json`, then collect at least 8 usable days. Results will differ, because the article text is not in the repository and the creator is not deterministic.

## How it works

```mermaid
flowchart TD
    N[("Daily news<br/>The Hindu")] --> C1["Creator LLM: candidate answers,<br/>evidence, easy and hard clue"]
    C1 --> C2["Code checks + second LLM check"]
    C2 --> G["Code: beam search for 8 words in 9x9"]
    S[("strategy_vN.json")] --> C1
    S --> G
    G --> P["Frozen player, 3 personas"]
    N --> P
    P --> LOG[("Play logs")]
    LOG --> A["Code: solve counts,<br/>difficulty settings"]
    LOG --> R["LLM reflector: clue rules"]
    A --> S
    R --> S
```

**Creator.** The model proposes answers and clues. Code rejects an answer that is not in its article, an evidence sentence that is not copied from it, and a clue that contains the answer. A second model pass drops vague clues and claims that the headline, the evidence or common knowledge do not support. Horse-racing reports and year-end roundups are skipped. Code then builds the grid, and asks for more words once if none fits.

**Player.** Reads its own topic in full and only headlines for the others. It picks one open clue at a time and gets one attempt per word, with one warning if the guess does not fit. It gives up after 3 (sports), 4 (entertainment) or 6 (current affairs) misses in a row. It never sees answers, topics or sources. Its code, model and endpoint are fingerprinted at round 1, and a run stops if they change.

**Learning.** After each round:

- Code records solve rates by own or other topic, easy or hard clue, and headline or body answer. The grid builder uses them to choose words.
- Code makes the next puzzle easier if the average is below 5 solved, and harder if above 6.
- The reflector reads the wrong guesses and rewrites up to 6 clue rules. A rule may not name an answer.

## Models

| Role | Model | Settings |
|---|---|---|
| Creator | `nvidia/nemotron-3.5-super-vl-120b-a12b` | thinking off, temperature 0.4 |
| Player | `nvidia/nemotron-3.5-lightning-30b-a3b` | thinking off, temperature 0 |

Set `MODEL_CREATOR` in `.env` to use the same creator.

## Results

Three unseen days (8, 9 and 11 December), the starting creator (v0) against the final one (v5), 3 plays of each puzzle:

| Creator | Sports | Entertainment | Current affairs | Plays with 5–6 |
|---|---|---|---|---|
| v0 | 2.3 | 4.0 | 3.8 | 6 of 27 |
| v5 | 4.0 | 4.0 | 4.3 | 11 of 27 |

## Where things are

| Path | Contents |
|---|---|
| `final-1.json` to `final-3.json` | Final puzzles with play logs |
| `results/rounds/` | The 5 rounds |
| `results/improvement_log.md` | What changed after each round, and why |
| `results/evaluation.md` | The comparison above |
| `results/run1/` | First run, in which the strategy never changed |
| `results/run2/` | Second run, before the clue prompt was rewritten |
| `strategy/` | `strategy_v0.json` to `v5.json` |