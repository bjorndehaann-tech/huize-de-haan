"""Het kaartje onder de rit: tegels van TomTom, met de eigen sleutel die op de server blijft."""

from __future__ import annotations

import asyncio
from collections import OrderedDict
from http import HTTPStatus
import logging
import math
from typing import Any

from aiohttp import ClientError, ClientTimeout, web

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

TEGEL_URL = "https://api.tomtom.com/map/1/tile/basic/{stijl}/{z}/{x}/{y}.png"
STIJLEN = {"licht": "main", "donker": "night"}
MAX_ZOOM = 15
BEWAAR = 80

Punt = tuple[float, float]


def _plat(p: Punt, schaal: float) -> Punt:
    return p[0], p[1] * schaal


def vereenvoudig(punten: list[Punt], marge: float = 0.0002) -> list[Punt]:
    """Laat punten weg die je op een klein kaartje toch niet ziet (Douglas-Peucker)."""
    if len(punten) < 3:
        return punten
    schaal = math.cos(math.radians(punten[0][0]))
    houd = {0, len(punten) - 1}
    werk = [(0, len(punten) - 1)]
    while werk:
        a, b = werk.pop()
        ax, ay = _plat(punten[a], schaal)
        bx, by = _plat(punten[b], schaal)
        dx, dy = bx - ax, by - ay
        lengte = dx * dx + dy * dy
        verst, waar = 0.0, 0
        for i in range(a + 1, b):
            px, py = _plat(punten[i], schaal)
            t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / lengte)) if lengte else 0.0
            afstand = math.hypot(px - ax - t * dx, py - ay - t * dy)
            if afstand > verst:
                verst, waar = afstand, i
        if verst > marge:
            houd.add(waar)
            werk += [(a, waar), (waar, b)]
    return [(round(punten[i][0], 5), round(punten[i][1], 5)) for i in sorted(houd)]


def rest(punten: list[Punt], hier: Punt) -> list[Punt]:
    """Het deel van de route dat nog komt, vanaf het punt dat het dichtst bij is."""
    if len(punten) < 2:
        return [hier, *punten]
    schaal = math.cos(math.radians(hier[0]))
    hx, hy = _plat(hier, schaal)
    beste, volgende = math.inf, 1
    for i in range(len(punten) - 1):
        (ax, ay), (bx, by) = _plat(punten[i], schaal), _plat(punten[i + 1], schaal)
        dx, dy = bx - ax, by - ay
        lengte = dx * dx + dy * dy
        t = max(0.0, min(1.0, ((hx - ax) * dx + (hy - ay) * dy) / lengte)) if lengte else 0.0
        afstand = math.hypot(hx - ax - t * dx, hy - ay - t * dy)
        if afstand < beste:
            beste, volgende = afstand, i + 1
    return [hier, *punten[volgende:]]


class KaartView(HomeAssistantView):
    """Geeft een tegel door, alleen aan wie is ingelogd."""

    url = f"/api/{DOMAIN}/kaart/{{stijl}}/{{z}}/{{x}}/{{y}}.png"
    name = f"api:{DOMAIN}:kaart"

    def __init__(self) -> None:
        """Nog geen tegels."""
        self._tegels: OrderedDict[tuple[str, int, int, int], bytes] = OrderedDict()
        self._tegelijk = asyncio.Semaphore(4)

    async def get(
        self, request: web.Request, stijl: str, z: str, x: str, y: str
    ) -> web.StreamResponse:
        """Uit het geheugen, of vers van TomTom."""
        hass: HomeAssistant = request.app["hass"]
        if stijl not in STIJLEN or not (z.isdecimal() and x.isdecimal() and y.isdecimal()):
            raise web.HTTPNotFound
        plek = (stijl, int(z), int(x), int(y))
        if plek[1] > MAX_ZOOM or max(plek[2], plek[3]) >= 2 ** plek[1]:
            raise web.HTTPNotFound
        entry: Any = next(iter(hass.config_entries.async_loaded_entries(DOMAIN)), None)
        sleutel = entry.runtime_data.reis.opties["sleutel"] if entry else ""
        if not sleutel:
            raise web.HTTPNotFound
        async with self._tegelijk:
            beeld = self._tegels.get(plek) or await self._haal(hass, sleutel, plek)
        if beeld is None:
            raise web.HTTPBadGateway
        self._tegels[plek] = beeld
        self._tegels.move_to_end(plek)
        while len(self._tegels) > BEWAAR:
            self._tegels.popitem(last=False)
        return web.Response(
            body=beeld,
            content_type="image/png",
            headers={"Cache-Control": "private, max-age=86400"},
        )

    async def _haal(
        self, hass: HomeAssistant, sleutel: str, plek: tuple[str, int, int, int]
    ) -> bytes | None:
        stijl, z, x, y = plek
        # De sleutel staat in het adres. Daarom komt een foutmelding nooit in zijn geheel in het logboek.
        try:
            async with async_get_clientsession(hass).get(
                TEGEL_URL.format(stijl=STIJLEN[stijl], z=z, x=x, y=y),
                params={"key": sleutel, "tileSize": "512", "language": "nl-NL"},
                timeout=ClientTimeout(total=15),
            ) as antwoord:
                if antwoord.status != HTTPStatus.OK or antwoord.content_type != "image/png":
                    _LOGGER.warning("Kaart ophalen lukt niet: code %s", antwoord.status)
                    return None
                return await antwoord.read()
        except (ClientError, TimeoutError) as err:
            _LOGGER.warning("Kaart ophalen lukt niet: %s", type(err).__name__)
            return None
