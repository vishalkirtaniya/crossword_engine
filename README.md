# Crossword Engine That Learns

Two agents built on daily news. The **creator** makes a 9×9 crossword with 8 connected words, and the **player** solves it as three personas. The creator improves over 5 rounds using only the play logs.

**Target:** each persona solves 5 or 6 of the 8 words.

> **Status:** design approved, implementation not started.

## System design

```mermaid
flowchart TD
    RUN["One command: python run.py"] --> ING

    subgraph ING["1. News ingest (owned by harness)"]
        F["Section RSS feeds<br/>GDELT as backfill"] --> E["Extract full text"]
        E --> N[("Daily snapshot<br/>title, text, url, date, topic label")]
    end

    subgraph CR["2. Creator agent (learns)"]
        C1["LLM: about 40 candidate answers<br/>evidence line + easy and hard clue"]
        C2["Code: verify evidence, date,<br/>length, clue leak"]
        C3["Code: search 8 words + 9x9 grid<br/>scored by predicted solves"]
        C4{"Passes checker?"}
        C1 --> C2 --> C3 --> C4
        C4 -- no --> C3
    end

    subgraph PL["3. Player agent (frozen)"]
        P1["Context per persona:<br/>own topics full, rest headlines"]
        P2["LLM: choose a clue and guess"]
        P3["Code: score, reveal letters,<br/>count miss streak"]
        P4{"Gave up or<br/>all tried?"}
        P1 --> P2 --> P3 --> P4
        P4 -- no --> P2
    end

    N --> C1
    N --> P1
    S[("strategy_vN.json")] --> C1
    S --> C3
    C4 -- yes --> P1
    P4 -- yes --> LOG[("Puzzle JSON + play logs")]
    LOG --> L["4. Learning loop"]
    L --> S
```

## Learning loop

```mermaid
flowchart TD
    LOG["Play logs from round N<br/>3 personas"] --> A["Code: label each word<br/>solved, missed or not reached"]
    LOG --> R["LLM reflector: read wrong guesses<br/>and confusing clues"]

    A --> M["Update difficulty model<br/>solve rate by persona, topic,<br/>headline or body, clue level, crossings"]
    R --> P["Add or remove<br/>at most 2 clue-writing rules"]

    M --> V[("strategy_vN+1.json")]
    P --> V
    V --> I["improvement_log.md<br/>scores + what changed and why"]
    I --> Q{"5 rounds done?"}
    Q -- no --> NEXT["Creator builds puzzle<br/>from the next day's news"]
    NEXT --> LOG
    Q -- yes --> FZ["Freeze strategy"]

    FZ --> FINAL["3 unseen days<br/>including day before submission"]
    FINAL --> OUT["final-1, 2, 3 .json<br/>check_puzzle.py"]

    FZ -.-> EV["Separate evaluation: v0 vs final<br/>same days, repeated plays<br/>never feeds back"]
```

## Key choices

- The LLM picks candidate words and writes clues; code builds and validates the grid.
- The creator learns by updating a versioned `strategy_vN.json`, never its own code.
- The player is frozen and never sees the answers.
- The creator cannot test-run the player, so improvement comes only from real rounds.
- The first and final strategies are compared on the same days with repeated plays.

## Run (planned)

```bash
python run.py                        # all 5 rounds, no manual edits
python check_puzzle.py final-1.json  # validate a puzzle file
```