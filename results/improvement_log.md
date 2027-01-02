# Improvement log

## Round 1: 2026-12-01, strategy v0

- Solved: {'sports_fan': 6, 'entertainment_fan': 6, 'current_affairs_fan': 3}; 2 of 3 on target
- Changed hard_clue_share: 0.5 -> 0.25
- Changed max_headline_answers: 4 -> 5
- Changed clue_rules: ['Keep each clue under 12 words.', 'Name the event or person so the clue makes sense on its own.'] -> ['Keep each clue under 12 words.', 'Name the event or person so the clue makes sense on its own.', 'Write clues solvable using only information in the clue itself.']
- Reason: Solved {'sports_fan': 6, 'entertainment_fan': 6, 'current_affairs_fan': 3}. 1 below target, 0 above; overall difficulty made easier. Rule changed because: Readers missed words requiring outside domain knowledge they lacked, while all solved clues where the answer was directly inferable from the clue text.

## Round 2: 2026-12-02, strategy v1

- Solved: {'sports_fan': 5, 'entertainment_fan': 5, 'current_affairs_fan': 5}; 3 of 3 on target
- Changed clue_rules: ['Keep each clue under 12 words.', 'Name the event or person so the clue makes sense on its own.', 'Write clues solvable using only information in the clue itself.'] -> ['Keep each clue under 12 words.', 'Name the event or person so the clue makes sense on its own.', 'Write clues solvable using only information in the clue itself.', 'Avoid clues that require outside knowledge beyond the clue itself.']
- Reason: Solved {'sports_fan': 5, 'entertainment_fan': 5, 'current_affairs_fan': 5}. 0 below target, 0 above; overall difficulty kept the same. Rule changed because: Readers missed words tied to specific domains they did not follow, showing clues relied on external context rather than self-contained information.

## Round 3: 2026-12-03, strategy v2

- Solved: {'sports_fan': 2, 'entertainment_fan': 2, 'current_affairs_fan': 2}; 0 of 3 on target
- Changed hard_clue_share: 0.25 -> 0.0
- Changed max_headline_answers: 5 -> 6
- Changed clue_rules: ['Keep each clue under 12 words.', 'Name the event or person so the clue makes sense on its own.', 'Write clues solvable using only information in the clue itself.', 'Avoid clues that require outside knowledge beyond the clue itself.'] -> ['Keep each clue under 12 words.', 'Name the event or person so the clue makes sense on its own.', 'Write clues solvable using only information in the clue itself.', 'Avoid clues that require outside knowledge beyond the clue itself.', 'Use answer words that are directly named or strongly implied in the clue itself.']
- Reason: Solved {'sports_fan': 2, 'entertainment_fan': 2, 'current_affairs_fan': 2}. 3 below target, 0 above; overall difficulty made easier. Rule changed because: Readers repeatedly guessed proper names or entities mentioned in the clue rather than the intended answer, showing the clue wording points to the wrong word.

## Round 4: 2026-12-04, strategy v3

- Solved: {'sports_fan': 4, 'entertainment_fan': 5, 'current_affairs_fan': 5}; 2 of 3 on target
- Changed max_headline_answers: 6 -> 7
- Reason: Solved {'sports_fan': 4, 'entertainment_fan': 5, 'current_affairs_fan': 5}. 1 below target, 0 above; overall difficulty made easier.

## Round 5: 2026-12-07, strategy v4

- Solved: {'sports_fan': 4, 'entertainment_fan': 6, 'current_affairs_fan': 3}; 1 of 3 on target
- Changed max_headline_answers: 7 -> 8
- Changed clue_rules: ['Keep each clue under 12 words.', 'Name the event or person so the clue makes sense on its own.', 'Write clues solvable using only information in the clue itself.', 'Avoid clues that require outside knowledge beyond the clue itself.', 'Use answer words that are directly named or strongly implied in the clue itself.'] -> ['Keep each clue under 12 words.', 'Name the event or person so the clue makes sense on its own.', 'Write clues solvable using only information in the clue itself.', 'Avoid clues that require outside knowledge beyond the clue itself.', 'Use answer words that are directly named or strongly implied in the clue itself.', 'Use full, widely recognized names rather than abbreviations in answers.']
- Reason: Solved {'sports_fan': 4, 'entertainment_fan': 6, 'current_affairs_fan': 3}. 2 below target, 0 above; overall difficulty made easier. Rule changed because: Readers missed or misguessed short abbreviated answers while longer full-name answers were solved consistently.
