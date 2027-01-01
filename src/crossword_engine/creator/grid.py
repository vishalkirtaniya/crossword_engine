"""Fit 8 candidate words into one connected 9x9 crossword.

Demo: uv run python -m crossword_engine.creator.grid

WHY beam search: trying every combination of 8 from about 40 words is too slow,
and placing one word at a time greedily often hits a dead end. A beam keeps the
best few hundred partial grids alive. It uses no randomness, so the same words
always give the same puzzle.
"""

from crossword_engine.creator.checks import answer_ok
from crossword_engine.logging_utils import log_call, setup_logging

SIZE, WORDS = 9, 8
BEAM_WIDTH = 200
# WHY reward crossings: shared letters help the player and make a tighter puzzle.
CROSSING_WEIGHT = 1.0
# WHY at most 3 per topic: with 8 words, every persona then gets at least 2 from
# its own topic. The learning loop can change these limits later.
TOPIC_LIMITS = {"sports": 3, "entertainment": 3, "current_affairs": 3, "other": 0}

STEP = {"across": (0, 1), "down": (1, 0)}


def cells_of(answer, row, col, direction):
    dr, dc = STEP[direction]
    return [((row + dr * i, col + dc * i), letter) for i, letter in enumerate(answer)]


def can_place(grid, answer, row, col, direction):
    """Return how many letters would be crossed, or None if the word is illegal.

    `grid` maps (row, col) to (letter, set of directions using that cell).
    """
    dr, dc = STEP[direction]
    end_r, end_c = row + dr * (len(answer) - 1), col + dc * (len(answer) - 1)
    # WHY no fixed origin: the grid can grow any way while it still fits in 9x9,
    # so we never have to guess where the first word belongs.
    rows = [r for r, _ in grid] + [row, end_r]
    cols = [c for _, c in grid] + [col, end_c]
    if max(rows) - min(rows) >= SIZE or max(cols) - min(cols) >= SIZE:
        return None
    # WHY: a letter just before or after the word would make it a longer word.
    if (row - dr, col - dc) in grid or (end_r + dr, end_c + dc) in grid:
        return None
    crossings = 0
    for (r, c), letter in cells_of(answer, row, col, direction):
        if (r, c) in grid:
            other, used = grid[(r, c)]
            if other != letter or direction in used:
                return None
            crossings += 1
        # WHY: touching a neighbour sideways creates an unlisted word.
        elif (r + dc, c + dr) in grid or (r - dc, c - dr) in grid:
            return None
    return crossings


def placements(grid, answer):
    """Every legal spot where `answer` crosses a word already on the grid."""
    seen = set()
    for (r, c), (letter, used) in grid.items():
        for i, mine in enumerate(answer):
            if mine != letter or len(used) == 2:
                continue
            direction = "down" if "across" in used else "across"
            dr, dc = STEP[direction]
            spot = (r - dr * i, c - dc * i, direction)
            if spot in seen:
                continue
            seen.add(spot)
            crossings = can_place(grid, answer, *spot)
            if crossings:
                yield spot, crossings


def put(grid, answer, row, col, direction):
    new = dict(grid)
    for cell, letter in cells_of(answer, row, col, direction):
        used = new[cell][1] if cell in new else frozenset()
        new[cell] = (letter, used | {direction})
    return new


def shape(grid):
    # WHY shift to the corner: the same layout in two places is one layout.
    top, left = min(r for r, _ in grid), min(c for _, c in grid)
    return frozenset((r - top, c - left, grid[(r, c)][0]) for r, c in grid)


def total_score(words):
    # WHY a plain sum for now: the learned difficulty model will replace this.
    return sum(w.get("score", 0) for w in words)


# WHY only build: can_place runs hundreds of thousands of times and would flood the log.
@log_call
def build(
    candidates,
    score=total_score,
    topic_limits=TOPIC_LIMITS,
    beam_width=BEAM_WIDTH,
    accept=lambda chosen, new: True,
):
    """Return {"grid": [...], "words": [...]} or None if no 8 words fit.

    Each candidate is a dict with "answer" and "topic"; other keys are kept.
    """
    pool = [c for c in candidates if answer_ok(c["answer"])]
    # WHY start across only: starting down would just give mirror-image grids.
    beam = [
        (put({}, c["answer"], 0, 0, "across"), [(c, 0, 0, "across")], 0)
        for c in pool
        if topic_limits.get(c["topic"], 0) and accept([], c)
    ]
    for _ in range(WORDS - 1):
        grown = {}
        for grid, placed, crossed in beam:
            used = [p[0]["answer"] for p in placed]
            topics = [p[0]["topic"] for p in placed]
            for c in pool:
                answer = c["answer"]
                if topics.count(c["topic"]) >= topic_limits.get(c["topic"], 0):
                    continue
                # WHY a hook: the strategy can limit mixes without changing the search.
                if not accept([p[0] for p in placed], c):
                    continue
                # WHY: WICKET and WICKETS in one puzzle is dull and gives one away.
                if any(answer in other or other in answer for other in used):
                    continue
                for spot, crossings in placements(grid, answer):
                    new_grid = put(grid, answer, *spot)
                    key = shape(new_grid)
                    if key not in grown:
                        grown[key] = (
                            new_grid,
                            placed + [(c, *spot)],
                            crossed + crossings,
                        )
        if not grown:
            return None
        beam = sorted(
            grown.values(),
            reverse=True,
            key=lambda s: score([p[0] for p in s[1]]) + CROSSING_WEIGHT * s[2],
        )[:beam_width]
    return to_puzzle(beam[0][1])


def to_puzzle(placed):
    """Centre the words in 9x9 and number them the way the checker does."""
    cells = {}
    for c, row, col, direction in placed:
        cells.update(dict(cells_of(c["answer"], row, col, direction)))
    top, left = min(r for r, _ in cells), min(c for _, c in cells)
    down_by = (SIZE - (max(r for r, _ in cells) - top + 1)) // 2 - top
    right_by = (SIZE - (max(c for _, c in cells) - left + 1)) // 2 - left
    grid = [
        "".join(cells.get((r - down_by, c - right_by), "#") for c in range(SIZE))
        for r in range(SIZE)
    ]
    # WHY reading order: crossword numbers go left to right, top to bottom.
    starts = sorted({(row + down_by, col + right_by) for _, row, col, _ in placed})
    number = {start: n for n, start in enumerate(starts, 1)}
    words = []
    for c, row, col, direction in placed:
        row, col = row + down_by, col + right_by
        entry = {k: v for k, v in c.items() if k != "score"}
        entry.update(
            id=f"{number[(row, col)]}{direction[0].upper()}",
            direction=direction,
            row=row + 1,
            col=col + 1,
        )
        words.append(entry)
    words.sort(key=lambda w: (number[(w["row"] - 1, w["col"] - 1)], w["direction"]))
    return {"grid": grid, "words": words}


if __name__ == "__main__":
    setup_logging()
    demo = {
        "sports": "WICKET MEDAL CRICKET STADIUM CAPTAIN TENNIS",
        "entertainment": "TRAILER ALBUM ACTOR SINGER CINEMA CONCERT",
        "current_affairs": "BUDGET MERGER TARIFF DROUGHT MARKET COURT",
    }
    result = build(
        [{"answer": a, "topic": t} for t, words in demo.items() for a in words.split()]
    )
    print("\n".join(result["grid"]) if result else "no grid found")
    for w in result["words"] if result else []:
        print(w["id"], w["answer"], w["topic"])
