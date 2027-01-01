# Write-up

## What I built

A creator that turns one day's news into a 9×9 crossword, a frozen player with three personas, and a loop that updates the creator's strategy from the play logs. The model writes words and clues. Code verifies the words against the articles, builds the grid, scores the play and adjusts the difficulty.

## Results

During training, average words solved over rounds 1–5 was 3.0, 3.7, 3.7, 4.0 and 5.0. By round 5, two of three personas were in the 5–6 target. Each round used different news, so day-to-day difficulty is mixed in with learning.

The fairer test compares the first creator (v0) and the final one (v5) on three days neither had used:

| Creator | Sports | Entertainment | Current affairs | Plays with 5–6 |
|---|---|---|---|---|
| v0 | 2.3 | 4.0 | 3.8 | 6 of 27 |
| v5 | 4.0 | 4.0 | 4.3 | 11 of 27 |

Average solved rose from about 3.4 to 4.1. Most of the gain came from the sports persona, entertainment did not change, and most plays still miss the target. The evidence is limited: each creator made only 3 puzzles, and the player runs at temperature 0, so repeated plays of one puzzle are often nearly identical.

## What I changed along the way

1. **The reviewer never acted.** In the first run it kept the settings unchanged all five times. I moved the difficulty settings into code and left the model to rewrite clue rules (`results/run1/`).
2. **Clues needed the article.** After seeing the second run's results, I rewrote the fixed prompt so that clues work for someone who saw only the headline, and skipped horse-racing reports. That run scored 3.0 (v0) and 3.7 (v5) on 15, 17 and 21 December (`results/run2/`).
3. **My checker then rejected too much.** It refused the background facts the new prompt asked for, so some batches lost every word. I fixed it, added one retry, and restarted from round 1.

Change 2 was my improvement, not the system's. It applies to v0 as well as v5, and I tested it on new days (8, 9 and 11 December). The two runs used different test days, so their scores are not directly comparable. Before the first rounds I also tuned the creator on 30 December, which is excluded from rounds and testing.

## Limitations

- Some clues still depend on the article. One comparison puzzle asked for a "band named in the first paragraph of the anime trailer article".
- The player often guesses words that do not fit the boxes.
- Words never attempted after a player gives up are not counted, so the learned solve rates are biased.
- All news comes from one publisher. Past days were collected from its daily archive, not its feeds, and all test days are older than the training days.

## Next steps

Reject clues that mention the article, run more rounds, and compare creators on many more puzzles.