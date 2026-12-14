"""Client voor de (onofficiële) SofaScore-API."""
from __future__ import annotations

import asyncio
import logging

import aiohttp

from .const import (
    API_BASES,
    HEADERS,
    MAX_PAGES,
    UNIQUE_TOURNAMENT_ID,
    WIKI_TITLE,
    WIKI_TITLE_WK,
    WIKI_URL,
    WIKI_USER_AGENT,
)
from .model import Match, parse_event
from .wiki import parse_wikitext
from .wk import parse_wk_schedule

_LOGGER = logging.getLogger(__name__)


class DartsApiError(Exception):
    """De bron gaf een fout of was niet bereikbaar."""


class DartsApi:
    """Haalt seizoenen en wedstrijden op."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session
        self._base = API_BASES[0]

    async def _get_from(self, base: str, path: str) -> tuple[int, dict | None]:
        url = f"{base}{path}"
        try:
            async with asyncio.timeout(20):
                resp = await self._session.get(url, headers=HEADERS)
                if resp.status != 200:
                    return resp.status, None
                return 200, await resp.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise DartsApiError(f"{url} niet bereikbaar: {err}") from err

    async def _get(self, path: str) -> dict | None:
        """Probeer het werkende adres eerst, daarna het andere."""
        tried: list[str] = []
        for base in (self._base, *(b for b in API_BASES if b != self._base)):
            status, data = await self._get_from(base, path)
            if status == 200:
                self._base = base
                return data
            if status == 404:
                return None  # bv. nog geen komende wedstrijden
            tried.append(f"{base} gaf HTTP {status}")
        raise DartsApiError("; ".join(tried))

    async def seasons(self) -> dict[int, int]:
        """Geef {jaar: seizoen_id}."""
        data = await self._get(f"/unique-tournament/{UNIQUE_TOURNAMENT_ID}/seasons")
        result: dict[int, int] = {}
        for s in (data or {}).get("seasons", []):
            year = str(s.get("year", ""))
            if year.isdigit():
                result[int(year)] = int(s["id"])
        return result

    async def _events(self, season_id: int, direction: str) -> list[Match]:
        matches: list[Match] = []
        for page in range(MAX_PAGES):
            data = await self._get(
                f"/unique-tournament/{UNIQUE_TOURNAMENT_ID}/season/{season_id}"
                f"/events/{direction}/{page}"
            )
            if not data:
                break
            for raw in data.get("events", []):
                match = parse_event(raw)
                if match:
                    matches.append(match)
            if not data.get("hasNextPage"):
                break
        return matches

    async def season_matches(self, season_id: int) -> list[Match]:
        """Alle gespeelde en komende wedstrijden van een seizoen."""
        played = await self._events(season_id, "last")
        upcoming = await self._events(season_id, "next")
        unique = {m.id: m for m in played + upcoming}
        return sorted(unique.values(), key=lambda m: m.start)


class WikipediaApi:
    """Reservebron: indeling en uitslagen uit de Wikipedia-pagina."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def _raw(self, title: str) -> str | None:
        params = {"title": title, "action": "raw"}
        try:
            async with asyncio.timeout(20):
                resp = await self._session.get(
                    WIKI_URL, params=params, headers={"User-Agent": WIKI_USER_AGENT}
                )
                if resp.status == 404:
                    return None  # pagina bestaat (nog) niet
                if resp.status != 200:
                    raise DartsApiError(f"Wikipedia gaf HTTP {resp.status}")
                return await resp.text()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise DartsApiError(f"Wikipedia niet bereikbaar: {err}") from err

    async def season_matches(self, year: int) -> list[Match]:
        """Premier League van een seizoen."""
        text = await self._raw(WIKI_TITLE.format(year=year))
        return parse_wikitext(text, year) if text else []

    async def wk_matches(self, year: int) -> list[Match]:
        """WK met de finale in dit jaar (dus december ervoor + januari).

        Een nieuw WK-artikel staat vaak lang als concept ("Draft:") op
        Wikipedia. Bestaat het gewone artikel nog niet, dan wordt het
        concept gebruikt; zodra het artikel verhuist, pakt dit vanzelf het
        gewone artikel weer.
        """
        title = WIKI_TITLE_WK.format(year=year)
        text = await self._raw(title)
        if text is None:
            text = await self._raw(f"Draft:{title}")
        return parse_wk_schedule(text, year) if text else []
