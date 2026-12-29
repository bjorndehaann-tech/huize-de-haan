"""De echte reistijd naar huis, met het verkeer van nu. Van TomTom, met een eigen gratis sleutel."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, time, timedelta
import logging
from typing import Any

from aiohttp import ClientError, ClientTimeout

from homeassistant.const import STATE_HOME
from homeassistant.core import HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util
from homeassistant.util.location import distance

from .const import DOMAIN
from .meer import Meer
from .thuis import Thuis

_LOGGER = logging.getLogger(__name__)

STANDAARD_REIS: dict[str, Any] = {"sleutel": "", "file_aan": True, "klaar_om": "17:00:00"}
ROUTE_URL = "https://api.tomtom.com/routing/1/calculateRoute/{van}:{naar}/json"
VOORAF = timedelta(minutes=10)
DRUK = 5
ELKE = timedelta(minutes=3)
VERPLAATST = 500


class SleutelFout(HomeAssistantError):
    """TomTom kent de sleutel niet."""


def plek(staat: State | None) -> tuple[float, float] | None:
    """Waar iemand of iets is."""
    if staat is None:
        return None
    lat, lon = staat.attributes.get("latitude"), staat.attributes.get("longitude")
    return None if lat is None or lon is None else (float(lat), float(lon))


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

    def start(self) -> None:
        """Begin met kijken."""
        self._stop = async_track_time_interval(self.hass, self._tik, timedelta(minutes=1))

    def stop(self) -> None:
        """Stop met kijken."""
        if self._stop:
            self._stop()
            self._stop = None

    def kies(self, opties: dict[str, Any]) -> None:
        """Neem nieuwe keuzes over."""
        self.opties = STANDAARD_REIS | opties

    async def naar_huis(self, van: tuple[float, float] | None) -> tuple[int, int] | None:
        """Minuten naar huis: nu, en zoals gewoonlijk op dit moment. Niets als het niet lukt."""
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
                    "routeRepresentation": "summaryOnly",
                },
                timeout=ClientTimeout(total=15),
            ) as antwoord:
                if antwoord.status in (401, 403):
                    raise SleutelFout("TomTom kent deze sleutel niet.")
                if antwoord.status != 200:
                    _LOGGER.warning("Reistijd opvragen lukt niet: code %s", antwoord.status)
                    return None
                som = (await antwoord.json())["routes"][0]["summary"]
        except (ClientError, TimeoutError, ValueError, LookupError, TypeError) as err:
            _LOGGER.warning("Reistijd opvragen lukt niet: %s", type(err).__name__)
            return None
        nu = som["travelTimeInSeconds"]
        gewoon = som.get("historicTrafficTravelTimeInSeconds", nu)
        return max(1, round(nu / 60)), max(1, round(gewoon / 60))

    async def minuten(self, user_id: str | None) -> int | None:
        """Hoe lang iemand nog onderweg is vanaf waar die nu is."""
        persoon = self.thuis.persoon(user_id)
        van = plek(persoon)
        if persoon is None or persoon.state == STATE_HOME:
            return None
        try:
            tijd = await self.naar_huis(van)
        except SleutelFout as err:
            _LOGGER.warning("%s", err)
            return None
        if tijd is None:
            return None
        self._laatst[user_id] = (van, dt_util.utcnow())
        return tijd[0]

    async def async_vertrek(self, user_id: str | None, vanzelf: bool = False) -> None:
        """Iemand rijdt nu weg. Zonder echte reistijd geldt de vaste."""
        minuten = await self.minuten(user_id)
        await self.thuis.async_kom_thuis(
            user_id, minuten or int(self.meer.opties["onderweg_minuten"]), vanzelf
        )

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
        for user_id in list(self.thuis.onderweg):
            persoon = self.thuis.persoon(user_id)
            hier = plek(persoon)
            if hier is None or persoon.state == STATE_HOME:
                continue
            if user_id not in self._laatst:
                # Net gemeld, misschien nog niet vertrokken. Pas rekenen als die echt rijdt.
                self._laatst[user_id] = (hier, nu)
                continue
            daar, wanneer = self._laatst[user_id]
            if nu - wanneer < ELKE or (distance(*daar, *hier) or 0) < VERPLAATST:
                continue
            self._laatst[user_id] = (hier, nu)
            if (tijd := await self.naar_huis(hier)) is not None:
                aankomst = persoon.last_updated + timedelta(minutes=tijd[0])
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
