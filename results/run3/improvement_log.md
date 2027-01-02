# Improvement log

## Round 1: 2026-12-28, strategy v0

- Solved: {'sports_fan': 3, 'entertainment_fan': 3, 'current_affairs_fan': 3}; 0 of 3 on target
- Changed hard_clue_share: 0.5 -> 0.25
- Changed max_headline_answers: 4 -> 5
- Changed clue_rules: ['Keep each clue under 12 words.', 'Name the event or person so the clue makes sense on its own.'] -> ['Prefer widely known answers over niche names, regional terms, or article-only trivia.', 'Write clues using general knowledge rather than details found only in the article.', 'Keep each clue under 12 words.', 'Name the event or person so the clue makes sense on its own.', 'Avoid clues that require domain-specific expertise unless the answer is universally familiar.', 'Ensure at least five of eight answers are solvable by each reader profile.']
- Reason: Average solved 3.0. Readers missed obscure or article-specific answers such as HOMBALE, ARABHI, AKKA, and DELL, while general knowledge entries like ARSENAL, AXIS, and GEMINI were solved across profiles.

## Round 2: 2026-12-29, strategy v1

- Solved: {'sports_fan': 3, 'entertainment_fan': 4, 'current_affairs_fan': 4}; 0 of 3 on target
- Changed hard_clue_share: 0.25 -> 0.0
- Changed max_headline_answers: 5 -> 6
- Changed clue_rules: ['Prefer widely known answers over niche names, regional terms, or article-only trivia.', 'Write clues using general knowledge rather than details found only in the article.', 'Keep each clue under 12 words.', 'Name the event or person so the clue makes sense on its own.', 'Avoid clues that require domain-specific expertise unless the answer is universally familiar.', 'Ensure at least five of eight answers are solvable by each reader profile.'] -> ['Prefer widely known answers over niche names, regional terms, or article-only trivia.', 'Write clues using general knowledge rather than details found only in the article.', 'Keep each clue under 12 words.', 'Name the event or person so the clue makes sense on its own.', 'Avoid clues that require domain-specific expertise unless the answer is universally familiar.', 'Ensure at least six of eight answers are solvable by each reader profile.']
- Reason: Average solved 3.7. Readers solved only 3 to 4 of 8 words, missing article-specific answers such as niche titles and regional terms, so the minimum solvable threshold must rise from five to six.

## Round 3: 2026-12-31, strategy v2

- Solved: {'sports_fan': 3, 'entertainment_fan': 4, 'current_affairs_fan': 4}; 0 of 3 on target
- Changed max_headline_answers: 6 -> 7
- Changed clue_rules: ['Prefer widely known answers over niche names, regional terms, or article-only trivia.', 'Write clues using general knowledge rather than details found only in the article.', 'Keep each clue under 12 words.', 'Name the event or person so the clue makes sense on its own.', 'Avoid clues that require domain-specific expertise unless the answer is universally familiar.', 'Ensure at least six of eight answers are solvable by each reader profile.'] -> ['Prefer widely known answers over niche names, regional terms, or article-only trivia.', 'Write clues using general knowledge rather than details found only in the article.', 'Keep each clue under 12 words.', 'Name the event or person so the clue makes sense on its own.', 'Avoid clues that require domain-specific expertise unless the answer is universally familiar.', 'Ensure at least six of eight answers are solvable by each reader profile, and never use proper names that only one profile would know.']
- Reason: Average solved 3.7. Readers solved only 3 to 4 of 8 words, missing article-specific cricket and state clues while guessing wrong regional alternatives, so the rules must stay focused on general knowledge and broad solvability.

## Round 4: 2026-12-23, strategy v3

- Solved: {'sports_fan': 4, 'entertainment_fan': 5, 'current_affairs_fan': 3}; 1 of 3 on target
- Changed max_headline_answers: 7 -> 8
- Changed clue_rules: ['Prefer widely known answers over niche names, regional terms, or article-only trivia.', 'Write clues using general knowledge rather than details found only in the article.', 'Keep each clue under 12 words.', 'Name the event or person so the clue makes sense on its own.', 'Avoid clues that require domain-specific expertise unless the answer is universally familiar.', 'Ensure at least six of eight answers are solvable by each reader profile, and never use proper names that only one profile would know.'] -> ['Prefer widely known answers over niche names, regional terms, or article-only trivia.', 'Write clues using general knowledge rather than details found only in the article.', 'Keep each clue under 12 words.', 'Name the event or person so the clue makes sense on its own.', 'Avoid clues that require domain-specific expertise unless the answer is universally familiar.', 'Ensure at least six of eight answers are solvable by each reader profile, and never use answers known by only one profile.']
- Reason: Average solved 4.0. Sports and entertainment readers missed several article-specific answers, so answers must be solvable across all profiles rather than relying on niche or single-profile knowledge.

## Round 5: 2026-12-26, strategy v4

- Solved: {'sports_fan': 5, 'entertainment_fan': 6, 'current_affairs_fan': 4}; 2 of 3 on target
- Reason: Average solved 5.0. The current affairs fan missed four answers tied to article-only trivia, while general-knowledge answers were solved by all profiles.
