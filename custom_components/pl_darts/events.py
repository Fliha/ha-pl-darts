"""Bijhouden welke uitslagen en partijen nieuw zijn (los van Home Assistant)."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Protocol

from .model import Match

EVENT_RESULT = "uitslag"
EVENT_START = "partij_begint"
EVENT_TYPES = [EVENT_RESULT, EVENT_START]

# Na de (geschatte) eindtijd nog zo lang een partij als "bezig" tonen,
# omdat Wikipedia de uitslag vaak pas wat later invult.
_GRACE = timedelta(minutes=90)
_MAX_LENGTH = timedelta(hours=6)


class _Block(Protocol):
    start: datetime
    end: datetime
    matches: list[Match]


def current_match(blocks: list[_Block], now: datetime) -> Match | None:
    """De partij die nu (waarschijnlijk) gespeeld wordt.

    Werkt voor speelavonden en WK-sessies: in een begonnen avond/sessie is dat
    de eerste partij die nog geen uitslag heeft.
    """
    for block in blocks:
        if not block.matches or now < block.start:
            continue
        if now > min(block.end + _GRACE, block.start + _MAX_LENGTH):
            continue
        for m in block.matches:
            if m.status == "inprogress":
                return m
        for m in block.matches:
            if m.status not in ("finished", "canceled", "postponed"):
                return m
    return None


def match_key(m: Match) -> tuple:
    """Herkenbaar over bronnen heen (SofaScore en Wikipedia hebben andere id's)."""
    return (m.competition, m.season, m.round_name, m.home.lower(), m.away.lower())


class ResultTracker:
    """Geeft per verversing alleen de nieuwe uitslagen en net begonnen partijen."""

    def __init__(self) -> None:
        self._finished: set[tuple] | None = None
        self._started: set[tuple] = set()

    def update(
        self, matches: list[Match], live: list[Match | None]
    ) -> list[tuple[str, Match]]:
        finished = {match_key(m): m for m in matches if m.status == "finished" and m.winner}
        live_now = {match_key(m): m for m in live if m is not None}
        if self._finished is None:
            # Eerste keer (bijv. na een herstart): niets melden, alleen onthouden.
            self._finished = set(finished)
            self._started = set(live_now) | set(finished)
            return []
        events: list[tuple[str, Match]] = []
        for key, m in live_now.items():
            if key not in self._started and key not in self._finished:
                events.append((EVENT_START, m))
                self._started.add(key)
        for key, m in sorted(finished.items(), key=lambda kv: (kv[1].start, kv[1].id)):
            if key not in self._finished:
                events.append((EVENT_RESULT, m))
                self._finished.add(key)
                self._started.add(key)
        return events
