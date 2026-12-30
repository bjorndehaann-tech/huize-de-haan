"""Onthoudt waar de auto staat: de plek waar CarPlay de verbinding verbrak."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.const import EVENT_STATE_CHANGED, STATE_HOME, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, HomeAssistant, State, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.location import distance

from .const import DOMAIN
from .meer import SIGNAL_MEER, Meer
from .reis import plek
from .thuis import Thuis

_LOGGER = logging.getLogger(__name__)
GELUID = "_iphone-audio-output"
ADRES = "_geocoded_location"
WACHT = 25
KIJK = 1
NAUWKEURIG = 50
# Zo lang gaat een plek van de opdracht op de iPhone voor op wat de geluidsensor later nog meldt.
EXACT = timedelta(hours=12)
THUIS_METER = 150


class Parkeren:
    """Eén auto, dus ook één plek."""

    def __init__(self, hass: HomeAssistant, thuis: Thuis, meer: Meer) -> None:
        """Nog geen plek."""
        self.hass = hass
        self.thuis = thuis
        self.meer = meer
        self.plek: dict[str, Any] | None = None
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}_parkeren")
        self._stop: Callable[[], None] | None = None
        self._taak: asyncio.Task[None] | None = None
        self._exact: datetime | None = None

    async def async_start(self) -> None:
        """Lees de laatste plek en luister naar de telefoons."""
        self.plek = (await self._store.async_load() or {}).get("plek")
        self._stop = self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._geluid, self._is_geluid)

    def stop(self) -> None:
        """Stop met luisteren."""
        if self._stop:
            self._stop()
            self._stop = None
        if self._taak:
            self._taak.cancel()

    def _eigenaar(self, entity_id: str) -> str | None:
        regel = er.async_get(self.hass).async_get(entity_id)
        entry = (
            self.hass.config_entries.async_get_entry(regel.config_entry_id)
            if regel and regel.platform == "mobile_app" and regel.config_entry_id
            else None
        )
        user_id = entry.data.get("user_id") if entry else None
        return user_id if user_id in self.thuis.telefoons().values() else None

    @callback
    def _is_geluid(self, data: dict[str, Any]) -> bool:
        if not data["entity_id"].startswith("sensor."):
            return False
        regel = er.async_get(self.hass).async_get(data["entity_id"])
        return (
            regel is not None
            and regel.platform == "mobile_app"
            and regel.unique_id.endswith(GELUID)
        )

    async def _geluid(self, event: Event) -> None:
        oud, nieuw = event.data["old_state"], event.data["new_state"]
        if oud is None or nieuw is None or nieuw.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return
        was, is_ = "CarPlay" in oud.state, "CarPlay" in nieuw.state
        if was == is_ or (user_id := self._eigenaar(nieuw.entity_id)) is None:
            return
        if is_:
            await self._zet(None)
        elif self._exact is None or dt_util.utcnow() - self._exact > EXACT:
            # De app slaapt vaak en meldt dit soms pas later. Daarom is deze plek bij benadering.
            self._begin(user_id)

    def _begin(self, user_id: str) -> None:
        if self._taak:
            self._taak.cancel()
        self._taak = self.hass.async_create_task(self._bewaar(user_id))

    async def async_hier(self, user_id: str | None) -> None:
        """Met de knop of met een opdracht op de iPhone."""
        if self.thuis.persoon(user_id) is None:
            raise HomeAssistantError("Dit werkt alleen vanaf je eigen telefoon.")
        self._begin(user_id)

    async def async_exact(self, user_id: str | None, hier: tuple[float, float]) -> bool:
        """De plek die de iPhone zelf mat toen CarPlay stopte. Geeft terug of de auto thuis staat."""
        if self.thuis.persoon(user_id) is None:
            raise HomeAssistantError("Dit werkt alleen vanaf je eigen telefoon.")
        if self._taak:
            self._taak.cancel()
        self._exact = dt_util.utcnow()
        thuis = self._bij_huis(hier)
        await self._zet(None if thuis else self._als_plek(user_id, hier, "", False))
        return thuis

    def _bij_huis(self, hier: tuple[float, float]) -> bool:
        thuis = plek(self.hass.states.get("zone.home"))
        return thuis is not None and (distance(*hier, *thuis) or 0) < THUIS_METER

    def _als_plek(
        self, user_id: str | None, hier: tuple[float, float], adres: str, ongeveer: bool
    ) -> dict[str, Any]:
        return {
            "lat": hier[0],
            "lon": hier[1],
            "sinds": dt_util.utcnow().isoformat(),
            "adres": adres,
            "wie": self.thuis.naam(user_id) or "",
            "ongeveer": ongeveer,
        }

    def _telefoon(self, user_id: str) -> State | None:
        """De telefoon zelf, want een persoon kan ook een andere bron volgen."""
        return next(
            (
                staat
                for regel in er.async_get(self.hass).entities.values()
                if regel.platform == "mobile_app"
                and regel.domain == "device_tracker"
                and self._eigenaar(regel.entity_id) == user_id
                and (staat := self.hass.states.get(regel.entity_id)) is not None
            ),
            None,
        )

    async def _verse_plek(self, user_id: str) -> tuple[float, float] | None:
        """Vraag de plek op en wacht tot de telefoon echt antwoordt. Liever geen plek dan een oude."""
        beste: tuple[float, tuple[float, float]] | None = None
        for _ in range(2):
            begin = dt_util.utcnow()
            for telefoon, van in self.thuis.telefoons().items():
                if van == user_id:
                    await self.thuis.stuur(telefoon, "", "request_location_update", {})
            while dt_util.utcnow() - begin < timedelta(seconds=WACHT):
                await asyncio.sleep(KIJK)
                staat = self._telefoon(user_id)
                hier = plek(staat)
                if staat is None or hier is None or staat.last_reported <= begin:
                    continue
                marge = float(staat.attributes.get("gps_accuracy") or 0)
                if beste is None or marge <= beste[0]:
                    beste = (marge, hier)
                break
            if beste and beste[0] <= NAUWKEURIG:
                break
        return beste[1] if beste else None

    async def _bewaar(self, user_id: str) -> None:
        """Vraag de telefoon om een verse plek en bewaar die."""
        hier = await self._verse_plek(user_id)
        if hier is None:
            _LOGGER.warning("De telefoon gaf geen verse plek door, dus de auto is niet bewaard")
            return
        persoon = self.thuis.persoon(user_id)
        if self._bij_huis(hier) or (persoon is not None and persoon.state == STATE_HOME):
            await self._zet(None)
            return
        await self._zet(self._als_plek(user_id, hier, self._adres(user_id), True))

    def _adres(self, user_id: str) -> str:
        """De straat, als de telefoon die net ook heeft doorgegeven."""
        for regel in er.async_get(self.hass).entities.values():
            if (
                regel.platform == "mobile_app"
                and regel.unique_id.endswith(ADRES)
                and self._eigenaar(regel.entity_id) == user_id
                and (staat := self.hass.states.get(regel.entity_id)) is not None
                and staat.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN)
                and dt_util.utcnow() - staat.last_reported < timedelta(minutes=2)
            ):
                return staat.state.split("\n")[0].strip()
        return ""

    async def _zet(self, nieuw: dict[str, Any] | None) -> None:
        if nieuw == self.plek:
            return
        self.plek = nieuw
        async_dispatcher_send(self.hass, SIGNAL_MEER)
        await self._store.async_save({"plek": nieuw})

    async def async_weg(self) -> None:
        """Vergeet de plek."""
        await self._zet(None)
