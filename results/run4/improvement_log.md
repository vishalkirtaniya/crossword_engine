# Improvement log

## Round 1: 2026-12-01, strategy v0

- Solved: {'sports_fan': 6, 'entertainment_fan': 5, 'current_affairs_fan': 4}; 2 of 3 on target
- Changed clue_rules: ['Keep each clue under 12 words.', 'Name the event or person so the clue makes sense on its own.'] -> ['Prefer answers that appear in headlines or are widely known general knowledge rather than article-specific details.', 'Write clues using broad categories and common facts so readers outside the topic can solve them.', 'Avoid proper nouns, names, and places that require niche domain knowledge unless they are universally recognizable.', 'Ensure each clue points to exactly one answer by including a distinctive, non-ambiguous descriptor.', 'Keep clues under 12 words and independent of the full article context.', 'Test that at least five of eight answers are solvable by each reader profile before publishing.']
- Reason: Average solved 5.0. Readers missed hard, article-specific clues like venue, department, and omission details, while headline-based general knowledge answers were solved by all three, showing the need to favor broadly recognizable answers and self-contained clues.

## Round 2: 2026-12-02, strategy v1

- Solved: {'sports_fan': 7, 'entertainment_fan': 5, 'current_affairs_fan': 4}; 1 of 3 on target
- Changed clue_rules: ['Prefer answers that appear in headlines or are widely known general knowledge rather than article-specific details.', 'Write clues using broad categories and common facts so readers outside the topic can solve them.', 'Avoid proper nouns, names, and places that require niche domain knowledge unless they are universally recognizable.', 'Ensure each clue points to exactly one answer by including a distinctive, non-ambiguous descriptor.', 'Keep clues under 12 words and independent of the full article context.', 'Test that at least five of eight answers are solvable by each reader profile before publishing.'] -> ['Prefer answers that appear in headlines or are widely known general knowledge rather than article-specific details.', 'Write clues using broad categories and common facts so readers outside the topic can solve them.', 'Avoid proper nouns, names, and places that require niche domain knowledge unless they are universally recognizable.', 'Ensure each clue points to exactly one answer by including a distinctive, non-ambiguous descriptor.', 'Keep clues under 12 words and independent of the full article context.', 'Test that at least six of eight answers are solvable by each reader profile before publishing.']
- Reason: Average solved 5.3. The current affairs fan solved only four answers, missing article-specific proper nouns and niche places such as SMRITI, SIKKIM, and VENICE, while general knowledge items like INCEPTION and INDIA were solved by all profiles.

## Round 3: 2026-12-03, strategy v2

- Solved: {'sports_fan': 3, 'entertainment_fan': 5, 'current_affairs_fan': 3}; 1 of 3 on target
- Changed hard_clue_share: 0.5 -> 0.25
- Changed max_headline_answers: 4 -> 5
- Changed clue_rules: ['Prefer answers that appear in headlines or are widely known general knowledge rather than article-specific details.', 'Write clues using broad categories and common facts so readers outside the topic can solve them.', 'Avoid proper nouns, names, and places that require niche domain knowledge unless they are universally recognizable.', 'Ensure each clue points to exactly one answer by including a distinctive, non-ambiguous descriptor.', 'Keep clues under 12 words and independent of the full article context.', 'Test that at least six of eight answers are solvable by each reader profile before publishing.'] -> ['Prefer answers that appear in headlines or are widely known general knowledge rather than article-specific details.', 'Write clues using broad categories and common facts so readers outside the topic can solve them.', 'Avoid proper nouns, names, and places that require niche domain knowledge unless they are universally recognizable.', 'Ensure each clue points to exactly one answer by including a distinctive, non-ambiguous descriptor.', 'Keep clues under 12 words and independent of the full article context.', 'Balance clue difficulty across all reader profiles so no single profile misses more than two answers.']
- Reason: Average solved 3.7. Sports and current affairs fans each solved only three answers, revealing that clues were too niche for those profiles.

## Round 4: 2026-12-04, strategy v3

- Solved: {'sports_fan': 0, 'entertainment_fan': 4, 'current_affairs_fan': 2}; 0 of 3 on target
- Changed hard_clue_share: 0.25 -> 0.0
- Changed max_headline_answers: 5 -> 6
- Reason: Average solved 2.0. Readers missed article-specific answers like PANT and ANDHRA despite easy labels, while universally recognizable answers like RBI were solved by multiple profiles, confirming the need to keep the first rule unchanged and prioritize headline or general-knowledge answers.

## Round 5: 2026-12-07, strategy v4

- Solved: {'sports_fan': 6, 'entertainment_fan': 3, 'current_affairs_fan': 5}; 2 of 3 on target
- Changed max_headline_answers: 6 -> 7
- Changed clue_rules: ['Prefer answers that appear in headlines or are widely known general knowledge rather than article-specific details.', 'Write clues using broad categories and common facts so readers outside the topic can solve them.', 'Avoid proper nouns, names, and places that require niche domain knowledge unless they are universally recognizable.', 'Ensure each clue points to exactly one answer by including a distinctive, non-ambiguous descriptor.', 'Keep clues under 12 words and independent of the full article context.', 'Balance clue difficulty across all reader profiles so no single profile misses more than two answers.'] -> ['Prefer answers that appear in headlines or are widely known general knowledge rather than article-specific details.', 'Write clues using broad categories and common facts so readers outside the topic can solve them.', 'Avoid proper nouns, names, and places that require niche domain knowledge unless they are universally recognizable.', 'Ensure each clue points to exactly one answer by including a distinctive, non-ambiguous descriptor.', 'Keep clues under 12 words and independent of the full article context.', 'Balance clue difficulty across all reader profiles so no single profile misses more than one answer.']
- Reason: Average solved 4.7. Entertainment fan missed five answers while others missed at most one, so the balance rule must tighten the allowed miss count.
