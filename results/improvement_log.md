# Improvement log

## Round 1: 2026-12-28, strategy v0

- Solved: {'sports_fan': 4, 'entertainment_fan': 5, 'current_affairs_fan': 2}; 1 of 3 on target
- Changed hard_clue_share: 0.5 -> 0.25
- Changed max_headline_answers: 4 -> 5
- Changed clue_rules: ['Keep each clue under 12 words.', 'Name the event or person so the clue makes sense on its own.'] -> ['Prefer answers that appear in the headline or are widely known general knowledge rather than niche article details.', 'Write clues using broad descriptors instead of proper names so any reader can infer the answer without outside trivia.', 'Keep each clue under 12 words.', 'Avoid answers that require knowing a specific person, team, or production house mentioned only in the story.', 'Test clues across reader types so at least five of eight answers are solved by each.', 'Replace vague or overly specific references with clear, standalone definitions.']
- Reason: Average solved 3.7. Current affairs fan solved only two answers, and several misses came from clues tied to niche article details or proper names rather than general knowledge.

## Round 2: 2026-12-29, strategy v1

- Solved: {'sports_fan': 4, 'entertainment_fan': 6, 'current_affairs_fan': 3}; 1 of 3 on target
- Changed hard_clue_share: 0.25 -> 0.0
- Changed max_headline_answers: 5 -> 6
- Changed clue_rules: ['Prefer answers that appear in the headline or are widely known general knowledge rather than niche article details.', 'Write clues using broad descriptors instead of proper names so any reader can infer the answer without outside trivia.', 'Keep each clue under 12 words.', 'Avoid answers that require knowing a specific person, team, or production house mentioned only in the story.', 'Test clues across reader types so at least five of eight answers are solved by each.', 'Replace vague or overly specific references with clear, standalone definitions.'] -> ['Prefer answers that appear in the headline or are widely known general knowledge rather than niche article details.', 'Write clues using broad descriptors instead of proper names so any reader can infer the answer without outside trivia.', 'Keep each clue under 12 words.', 'Avoid answers that require knowing a specific person, team, or production house mentioned only in the story.', 'Test clues across reader types so at least five of eight answers are solved by each.', 'Exclude answers that fewer than three readers can solve from pilot testing.']
- Reason: Average solved 4.3. Readers missed niche answers such as BAAWRI, VASANTHI, LANGER, and YORKER, while broad answers like BANK, MINING, PETITION, and TRAILER were solved by all three, so an additional rule filters out low-cross-reader answers before final selection.

## Round 3: 2026-12-31, strategy v2

- Solved: {'sports_fan': 1, 'entertainment_fan': 5, 'current_affairs_fan': 2}; 1 of 3 on target
- Changed max_headline_answers: 6 -> 7
- Reason: Average solved 2.7. Readers missed niche article details and proper-name clues, so answers must be limited to headline words or common knowledge.

## Round 4: 2026-12-23, strategy v3

- Solved: {'sports_fan': 7, 'entertainment_fan': 6, 'current_affairs_fan': 4}; 1 of 3 on target
- Changed clue_rules: ['Prefer answers that appear in the headline or are widely known general knowledge rather than niche article details.', 'Write clues using broad descriptors instead of proper names so any reader can infer the answer without outside trivia.', 'Keep each clue under 12 words.', 'Avoid answers that require knowing a specific person, team, or production house mentioned only in the story.', 'Test clues across reader types so at least five of eight answers are solved by each.', 'Exclude answers that fewer than three readers can solve from pilot testing.'] -> ['Prefer answers that appear in the headline or are widely known general knowledge rather than niche article details.', 'Write clues using broad descriptors instead of proper names so any reader can infer the answer without outside trivia.', 'Keep each clue under 12 words.', 'Avoid answers that require knowing a specific person, team, or production house mentioned only in the story.', 'Test clues across reader types so at least five of eight answers are solved by each.', 'Exclude answers that fewer than four readers can solve from pilot testing.']
- Reason: Average solved 5.7. The current affairs reader solved only four answers and all readers missed the obscure country clue, so raising the pilot minimum from three to four solvers will filter out niche answers before publication.

## Round 5: 2026-12-26, strategy v4

- Solved: {'sports_fan': 5, 'entertainment_fan': 3, 'current_affairs_fan': 3}; 1 of 3 on target
- Changed max_headline_answers: 7 -> 8
- Reason: Average solved 3.7. Readers missed niche proper nouns such as PATHIRANA and MOHALI, while broad general-knowledge entries like SCAR and HOGWARTS were solved by all three, confirming that headline or widely known answers and non-proper-name clues best meet the five-of-eight target.
