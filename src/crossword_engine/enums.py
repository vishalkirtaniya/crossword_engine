"""Fixed sets of names. WHY enums: a typo in a string would pass silently."""

from enum import StrEnum


class Topic(StrEnum):
    SPORTS = "sports"
    ENTERTAINMENT = "entertainment"
    CURRENT_AFFAIRS = "current_affairs"
    OTHER = "other"


class PersonaName(StrEnum):
    SPORTS_FAN = "sports_fan"
    ENTERTAINMENT_FAN = "entertainment_fan"
    CURRENT_AFFAIRS_FAN = "current_affairs_fan"
