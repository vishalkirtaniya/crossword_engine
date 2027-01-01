"""Settings for the news ingest.

WHY a separate file: sources and limits change more often than logic. Keeping them
here means adding a feed never risks breaking the code. (Python rather than JSON
so that each choice can carry a comment.)
"""

from datetime import timedelta, timezone

# WHY IST: "one day's news" needs one definition of a day. The publisher is Indian,
# and a UTC day would push early-morning Indian stories into the previous date.
# WHY a fixed offset: India has no daylight saving, so no timezone database is needed.
IST = timezone(timedelta(hours=5, minutes=30))

# WHY topic labels come from the feed, not an LLM: they decide which articles each
# persona reads in full. If the creator could set them, it could make puzzles look
# better by relabelling instead of by learning.
# WHY politics, business and tech are all "current_affairs": one persona reads all three.
# WHY one publisher: one page layout and one timezone to handle. Add more lines if
# some days turn out too thin.
FEEDS = [
    # (topic, section, feed url)
    ("sports", "sport", "https://www.thehindu.com/sport/feeder/default.rss"),
    (
        "entertainment",
        "entertainment",
        "https://www.thehindu.com/entertainment/feeder/default.rss",
    ),
    (
        "current_affairs",
        "national",
        "https://www.thehindu.com/news/national/feeder/default.rss",
    ),
    (
        "current_affairs",
        "business",
        "https://www.thehindu.com/business/feeder/default.rss",
    ),
    (
        "current_affairs",
        "technology",
        "https://www.thehindu.com/sci-tech/technology/feeder/default.rss",
    ),
]

SITE = "thehindu.com"  # used by the backfill search

# WHY a minimum length: paywall stubs and video pages give a few lines of text,
# too little to support a clue or to count as "reading the full article".
MIN_TEXT_CHARS = 600

# WHY skip these: live blogs keep changing after we save them, and gallery or video
# pages have almost no text.
SKIP_URL_PARTS = (
    "live-updates",
    "-live/",
    "/video/",
    "/videos/",
    "/gallery/",
    "/podcast",
    "quiz",
    "year-ender",
    "year-in-review",
)
SKIP_TITLE_PARTS = ("live updates", "live score", "watch:")

# WHY 12 per topic: about 36 articles is enough to hide which 8 the puzzle used,
# while keeping the player's prompt affordable.
POOL_PER_TOPIC = 12
# WHY a floor: with almost nothing on a topic, that persona has no home articles
# and the round would measure bad data instead of the creator.
MIN_PER_TOPIC = 6

# WHY identify ourselves and pause between requests: it is polite to the publisher
# and makes it much less likely that we get blocked halfway through.
USER_AGENT = "crossword-assignment-ingest/1.0"
REQUEST_DELAY_SECONDS = 1.0
