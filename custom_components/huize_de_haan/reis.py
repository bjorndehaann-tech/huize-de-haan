"""De echte reistijd naar huis, met het verkeer van nu. Van TomTom, met een eigen gratis sleutel."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, time, timedelta
import logging
from typing import Any

from aiohttp import ClientError, ClientTimeout

from homeassistant.const import STATE_HOME
from homeassistant.core import HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util
from homeassistant.util.location import distance

from .const import DOMAIN
from .kaart import Punt, rest, vereenvoudig
from .meer import Meer
from .thuis import SIGNAL_THUIS, Thuis

_LOGGER = logging.getLogger(__name__)

STANDAARD_REIS: dict[str, Any] = {"sleutel": "", "file_aan": True, "klaar_om": "17:00:00"}
ROUTE_URL = "https://api.tomtom.com/routing/1/calculateRoute/{van}:{naar}/json"
VOORAF = timedelta(minutes=10)
DRUK = 5
ELKE = timedelta(minutes=3)
VERPLAATST = 500
BIJ_WERK = 3000
STAPJE = 100
PROEF_STAPPEN = 40
PROEF_WACHT = 3


@dataclass
class Route:
    """Wat TomTom over de weg naar huis zegt."""

    nu: int
    gewoon: int
    km: float
    punten: list[Punt]


class SleutelFout(HomeAssistantError):
    """TomTom kent de sleutel niet."""


def plek(staat: State | None) -> tuple[float, float] | None:
    """Waar iemand of iets is."""
    if staat is None:
        return None
    lat, lon = staat.attributes.get("latitude"), staat.attributes.get("longitude")
    return None if lat is None or lon is None else (float(lat), float(lon))


def _verdeel(punten: list[Punt], stappen: int) -> list[Punt]:
    """Punten op gelijke afstand langs de lijn."""
    delen = [distance(*a, *b) or 0 for a, b in zip(punten, punten[1:], strict=False)]
    totaal = sum(delen) or 1
    uit = [punten[0]]
    af, i = 0.0, 0
    for stap in range(1, stappen):
        doel = totaal * stap / stappen
        while i < len(delen) - 1 and af + delen[i] < doel:
            af += delen[i]
            i += 1
        t = min(1.0, (doel - af) / delen[i]) if delen[i] else 0.0
        (a, b), (c, d) = punten[i], punten[i + 1]
        uit.append((round(a + (c - a) * t, 5), round(b + (d - b) * t, 5)))
    return [*uit, punten[-1]]


class Reis:
    """Rekent uit hoe lang het nog duurt."""

    def __init__(
        self, hass: HomeAssistant, thuis: Thuis, meer: Meer, opties: dict[str, Any]
    ) -> None:
        """Onthoud de keuzes."""
        self.hass = hass
        self.thuis = thuis
        self.meer = meer
        self.opties = STANDAARD_REIS | opties
        self._stop: Callable[[], None] | None = None
        # Per persoon de plek en het moment van de laatste berekening.
        self._laatst: dict[str, tuple[tuple[float, float], datetime]] = {}
        # Het kaartje op het dashboard, alleen bij een rit van het werk naar huis.
        self._rit: dict[str, Any] | None = None
        self._proef: asyncio.Task[None] | None = None

    def start(self) -> None:
        """Begin met kijken."""
        self._stop = async_track_time_interval(self.hass, self._tik, timedelta(minutes=1))

    def stop(self) -> None:
        """Stop met kijken."""
        if self._stop:
            self._stop()
            self._stop = None
        self._stop_proef()

    def kies(self, opties: dict[str, Any]) -> None:
        """Neem nieuwe keuzes over."""
        self.opties = STANDAARD_REIS | opties

    async def naar_huis(self, van: tuple[float, float] | None) -> tuple[int, int] | None:
        """Minuten naar huis: nu, en zoals gewoonlijk op dit moment. Niets als het niet lukt."""
        route = await self.route(van, False)
        return None if route is None else (route.nu, route.gewoon)

    async def route(self, van: tuple[float, float] | None, met_lijn: bool) -> Route | None:
        """Vraag de route naar huis op, met of zonder de lijn voor op de kaart."""
        huis = plek(self.hass.states.get("zone.home"))
        if not self.opties["sleutel"] or van is None or huis is None:
            return None
        adres = ROUTE_URL.format(van=f"{van[0]},{van[1]}", naar=f"{huis[0]},{huis[1]}")
        # De sleutel staat in het adres. Daarom komt een foutmelding nooit in zijn geheel in het logboek.
        try:
            async with async_get_clientsession(self.hass).get(
                adres,
                params={
                    "key": self.opties["sleutel"],
                    "traffic": "true",
                    "travelMode": "car",
                    "computeTravelTimeFor": "all",
                    "routeRepresentation": "polyline" if met_lijn else "summaryOnly",
                },
                timeout=ClientTimeout(total=15),
            ) as antwoord:
                if antwoord.status in (401, 403):
                    raise SleutelFout("TomTom kent deze sleutel niet.")
                if antwoord.status != 200:
                    _LOGGER.warning("Reistijd opvragen lukt niet: code %s", antwoord.status)
                    return None
                deel = (await antwoord.json())["routes"][0]
                som = deel["summary"]
                lijn = [
                    (float(p["latitude"]), float(p["longitude"]))
                    for been in (deel["legs"] if met_lijn else [])
                    for p in been["points"]
                ]
                nu = som["travelTimeInSeconds"]
                gewoon = som.get("historicTrafficTravelTimeInSeconds", nu)
                meter = som.get("lengthInMeters", 0)
        except (ClientError, TimeoutError, ValueError, LookupError, TypeError) as err:
            _LOGGER.warning("Reistijd opvragen lukt niet: %s", type(err).__name__)
            return None
        return Route(
            max(1, round(nu / 60)), max(1, round(gewoon / 60)), meter / 1000, vereenvoudig(lijn)
        )

    async def _vanaf_hier(self, user_id: str | None, met_lijn: bool) -> Route | None:
        """De route van iemand vanaf waar die nu is."""
        persoon = self.thuis.persoon(user_id)
        van = plek(persoon)
        if persoon is None or persoon.state == STATE_HOME:
            return None
        try:
            route = await self.route(van, met_lijn)
        except SleutelFout as err:
            _LOGGER.warning("%s", err)
            return None
        if route is not None:
            self._laatst[user_id] = (van, dt_util.utcnow())
        return route

    async def async_vertrek(self, user_id: str | None, vanzelf: bool = False) -> None:
        """Iemand rijdt nu weg. Zonder echte reistijd geldt de vaste."""
        persoon = self.thuis.persoon(user_id)
        van = plek(persoon)
        werk = plek(self.hass.states.get(self.meer.opties["onderweg_zone"]))
        van_werk = (
            persoon is not None
            and persoon.entity_id == self.meer.opties["onderweg_wie"]
            and van is not None
            and werk is not None
            and (vanzelf or (distance(*van, *werk) or 0) < BIJ_WERK)
        )
        route = await self._vanaf_hier(user_id, van_werk)
        await self.thuis.async_kom_thuis(
            user_id, route.nu if route else int(self.meer.opties["onderweg_minuten"]), vanzelf
        )
        if van_werk and route is not None and len(route.punten) > 1:
            self._stop_proef()
            self._zet_rit(user_id, persoon.name, van, route)

    # ---- het kaartje ----

    def kaartje(self) -> dict[str, Any] | None:
        """De rit voor op het dashboard, of niets als er niemand van het werk komt."""
        if self._rit is None:
            return None
        if self._rit["proef"]:
            return self._rit
        if (o := self.thuis.onderweg.get(self._rit["wie"])) is None:
            return None
        return self._rit | {"aankomst": o["aankomst"].isoformat()}

    def _zet_rit(
        self, user_id: str, naam: str, hier: Punt, route: Route, proef: bool = False
    ) -> None:
        self._rit = {
            "wie": user_id,
            "naam": naam,
            "proef": proef,
            "aankomst": (dt_util.utcnow() + timedelta(minutes=route.nu)).isoformat(),
            "hier": hier,
            "gereden": [hier],
            "punten": rest(route.punten, hier),
            "km": round(route.km, 1),
            "totaal": round(route.km, 1),
        }
        async_dispatcher_send(self.hass, SIGNAL_THUIS)

    def _verplaats(self, hier: Punt, route: Route | None = None) -> None:
        """De telefoon gaf een nieuwe plek door. Een nieuwe route vervangt de oude."""
        rit = self._rit
        if rit is None:
            return
        meter = distance(*rit["hier"], *hier) or 0
        if route is None and meter < STAPJE:
            return
        km = route.km if route else max(0.1, rit["km"] - meter / 1000)
        punten = route.punten if route and len(route.punten) > 1 else rit["punten"]
        self._rit = rit | {
            "hier": hier,
            "gereden": rit["gereden"]
            if tuple(rit["gereden"][-1]) == tuple(hier)
            else [*rit["gereden"], hier],
            "punten": rest(punten, hier),
            "km": round(km, 1),
            "totaal": max(rit["totaal"], round(km, 1)),
        }
        async_dispatcher_send(self.hass, SIGNAL_THUIS)

    def _stop_proef(self) -> None:
        if self._proef:
            self._proef.cancel()
            self._proef = None
        if self._rit and self._rit["proef"]:
            self._rit = None
            async_dispatcher_send(self.hass, SIGNAL_THUIS)

    async def async_proefrit(self) -> str | None:
        """Laat de rit van het werk naar huis in twee minuten zien. Geeft de fout terug, of niets."""
        persoon = self.hass.states.get(self.meer.opties["onderweg_wie"])
        werk = plek(self.hass.states.get(self.meer.opties["onderweg_zone"]))
        if persoon is None or werk is None:
            return "geen_werk"
        if self.kaartje() and not self._rit["proef"]:
            return "al_onderweg"
        try:
            route = await self.route(werk, True)
        except SleutelFout:
            return "sleutel_fout"
        if route is None or len(route.punten) < 2:
            return "geen_route"
        self._stop_proef()
        self._zet_rit(persoon.attributes.get("user_id") or "", persoon.name, werk, route, True)

        async def rijden() -> None:
            langs = _verdeel(route.punten, PROEF_STAPPEN)
            try:
                for i, hier in enumerate(langs[1:], 1):
                    await asyncio.sleep(PROEF_WACHT)
                    over = 1 - i / PROEF_STAPPEN
                    self._rit = self._rit | {
                        "hier": hier,
                        "gereden": langs[: i + 1],
                        "punten": rest(route.punten, hier),
                        "km": round(route.km * over, 1),
                        "aankomst": (
                            dt_util.utcnow() + timedelta(minutes=route.nu * over)
                        ).isoformat(),
                    }
                    async_dispatcher_send(self.hass, SIGNAL_THUIS)
                await asyncio.sleep(PROEF_WACHT)
            finally:
                if self._proef is asyncio.current_task():
                    self._proef = self._rit = None
                    async_dispatcher_send(self.hass, SIGNAL_THUIS)

        self._proef = self.hass.async_create_background_task(rijden(), f"{DOMAIN}_proefrit")
        return None

    async def _tik(self, _: datetime) -> None:
        try:
            await self._onderweg()
            await self._file()
        except SleutelFout as err:
            _LOGGER.warning("%s", err)

    async def _onderweg(self) -> None:
        """Stel de aankomst bij zodra de telefoon een nieuwe plek doorgeeft."""
        nu = dt_util.utcnow()
        for user_id in [u for u in self._laatst if u not in self.thuis.onderweg]:
            del self._laatst[user_id]
        if self._rit and not self._rit["proef"] and self._rit["wie"] not in self.thuis.onderweg:
            self._rit = None
        for user_id in list(self.thuis.onderweg):
            persoon = self.thuis.persoon(user_id)
            hier = plek(persoon)
            if hier is None or persoon.state == STATE_HOME:
                continue
            if user_id not in self._laatst:
                # Net gemeld, misschien nog niet vertrokken. Pas rekenen als die echt rijdt.
                self._laatst[user_id] = (hier, nu)
                continue
            rijdt = bool(self._rit and not self._rit["proef"] and self._rit["wie"] == user_id)
            if rijdt:
                self._verplaats(hier)
            daar, wanneer = self._laatst[user_id]
            if nu - wanneer < ELKE or (distance(*daar, *hier) or 0) < VERPLAATST:
                continue
            self._laatst[user_id] = (hier, nu)
            if (route := await self.route(hier, rijdt)) is not None:
                if rijdt:
                    self._verplaats(hier, route)
                aankomst = persoon.last_updated + timedelta(minutes=route.nu)
                await self.thuis.async_bijstellen(user_id, max(aankomst, nu))

    async def _file(self) -> None:
        """Vlak voor het einde van de werkdag: is het drukker dan anders?"""
        nu = dt_util.now()
        klaar = datetime.combine(nu, time.fromisoformat(self.opties["klaar_om"]), nu.tzinfo)
        if (
            not self.opties["file_aan"]
            or not self.opties["sleutel"]
            or not self.meer.moet("file", f"{klaar - VOORAF:%H:%M}", nu, 1)
            or (persoon := self._op_werk()) is None
        ):
            return
        await self.meer.klaar("file", nu)
        await self._meld_file(persoon, klaar, False)

    def _op_werk(self) -> State | None:
        o = self.meer.opties
        persoon = self.hass.states.get(o["onderweg_wie"])
        zone = self.hass.states.get(o["onderweg_zone"])
        if persoon is None or zone is None or persoon.state.lower() != zone.name.lower():
            return None
        return persoon

    async def _meld_file(self, persoon: State, klaar: datetime, proef: bool) -> bool:
        zone = self.hass.states.get(self.meer.opties["onderweg_zone"])
        tijd = await self.naar_huis(plek(zone))
        if tijd is None:
            return False
        nu, gewoon = tijd
        if nu - gewoon < DRUK and not proef:
            return True
        klaar = max(klaar, dt_util.now())
        thuis = klaar + timedelta(minutes=nu)
        titel = "Drukker dan normaal" if nu - gewoon >= DRUK else "Rustig onderweg"
        tekst = (
            f"Naar huis duurt nu {nu} minuten, normaal {gewoon}. "
            f"Vertrek je om {klaar:%H:%M}, dan ben je rond {thuis:%H:%M} thuis."
        )
        gelukt = False
        for telefoon, user_id in self.thuis.telefoons().items():
            if user_id and user_id == persoon.attributes.get("user_id"):
                gelukt |= await self.thuis.stuur(
                    telefoon,
                    f"Proef: {titel.lower()}" if proef else titel,
                    tekst,
                    {"tag": f"{DOMAIN}_file", "push": {"interruption-level": "time-sensitive"}},
                )
        return gelukt

    async def async_proef(self) -> str | None:
        """Vraag de reistijd echt op en stuur hem. Geeft de fout terug, of niets."""
        persoon = self.hass.states.get(self.meer.opties["onderweg_wie"])
        if persoon is None or plek(self.hass.states.get(self.meer.opties["onderweg_zone"])) is None:
            return "geen_werk"
        nu = dt_util.now()
        klaar = datetime.combine(nu, time.fromisoformat(self.opties["klaar_om"]), nu.tzinfo)
        try:
            if await self.naar_huis(plek(self.hass.states.get(self.meer.opties["onderweg_zone"]))) is None:
                return "geen_route"
            return None if await self._meld_file(persoon, klaar, True) else "bericht_mislukt"
        except SleutelFout:
            return "sleutel_fout"
