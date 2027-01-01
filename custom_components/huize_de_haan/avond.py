"""De woonkamerlamp gaat 's avonds uit, maar niet midden in een film."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, time, timedelta
import logging
from typing import Any

from homeassistant.components.automation import DATA_COMPONENT
from homeassistant.const import STATE_ON
from homeassistant.core import HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from .jaarwisseling import NIET
from .meer import Meer
from .thuis import Thuis

_LOGGER = logging.getLogger(__name__)

STANDAARD_AVOND: dict[str, Any] = {"aan": True, "tijd": "23:00:00", "na": 10}
SPEELT = ("playing", "paused", "buffering")
# De afstandsbediening-koppeling weet alleen welke app open is. Dit is geen kijken.
GEEN_FILM = ("launcher", "backdrop", "dream", "screensaver", "immich", "settings", "tvsettings")
# Blijft de Chromecast op een app staan, dan brandt de lamp toch niet de hele nacht.
LAATST = timedelta(hours=3)
EINDE = timedelta(hours=7)


class Avond:
    """Zet de lampen voor in huis op tijd uit."""

    def __init__(
        self, hass: HomeAssistant, thuis: Thuis, meer: Meer, opties: dict[str, Any]
    ) -> None:
        """Onthoud de keuzes."""
        self.hass = hass
        self.thuis = thuis
        self.meer = meer
        self.opties = STANDAARD_AVOND | opties
        self._gekeken: datetime | None = None
        self._begin: datetime | None = None
        self._vorige = dt_util.now()
        self._stop: Callable[[], None] | None = None

    def start(self) -> None:
        """Kijk elke minuut."""
        self._stop = async_track_time_interval(self.hass, self._tik, timedelta(minutes=1))

    def stop(self) -> None:
        """Stop met kijken."""
        if self._stop:
            self._stop()
            self._stop = None

    def kies(self, opties: dict[str, Any]) -> None:
        """Neem nieuwe keuzes over."""
        self.opties = STANDAARD_AVOND | opties
        if not self.opties["aan"]:
            self._begin = None

    def lampen(self) -> list[str]:
        """De lampen voor in huis, zonder de overloop."""
        return [
            lamp["id"]
            for lamp in self.meer.instellingen.get("lampen") or []
            if lamp.get("kant") != "achter"
            and NIET not in f"{lamp['id']} {lamp.get('naam', '')}".lower()
        ]

    def _spelers(self) -> list[tuple[str, State]]:
        return [
            (regel.platform, staat)
            for regel in er.async_get(self.hass).entities.values()
            if regel.domain == "media_player"
            and regel.platform in ("cast", "androidtv_remote")
            and (staat := self.hass.states.get(regel.entity_id)) is not None
        ]

    def kijkt(self, nu: datetime | None = None) -> str | None:
        """Waarop er nu gekeken wordt, of niets."""
        laat = self._begin is not None and nu is not None and nu - self._begin > LAATST
        for platform, staat in self._spelers():
            if platform == "cast":
                if staat.state in SPEELT:
                    return staat.name
                continue
            app = str(staat.attributes.get("app_id") or "").lower()
            if (
                staat.state in ("on", *SPEELT)
                and app
                and not laat
                and not any(woord in app for woord in GEEN_FILM)
            ):
                return staat.name
        return None

    async def _tik(self, _: datetime) -> None:
        nu = dt_util.now()
        vorige, self._vorige = self._vorige, nu
        if self.kijkt(nu):
            self._gekeken = nu
        if not self.opties["aan"] or self.meer.vakantie:
            self._begin = None
            return
        klok = time.fromisoformat(self.opties["tijd"])
        moment = datetime.combine(nu.date(), klok, nu.tzinfo)
        if vorige < moment <= nu:
            self._begin = nu
        if self._begin is None:
            return
        aan = [i for i in self.lampen() if self.hass.states.is_state(i, STATE_ON)]
        if not aan or nu - self._begin > EINDE:
            # Uitgezet met de hand, of het is al ochtend.
            self._begin = None
            return
        if self.thuis.oppas or (
            self._gekeken and nu - self._gekeken < timedelta(minutes=float(self.opties["na"]))
        ):
            return
        self._begin = None
        try:
            await self.hass.services.async_call("light", "turn_off", {"entity_id": aan})
        except HomeAssistantError as err:
            _LOGGER.warning("De lamp uitzetten lukt niet: %s", err)

    # ---- de oude automatisering ----

    def oude(self) -> tuple[dict[str, str], dict[str, str]]:
        """Automatiseringen die 's avonds dezelfde lamp uitzetten: alleen uit, en ook nog iets anders."""
        lampen = set(self.lampen())
        ereg, dreg = er.async_get(self.hass), dr.async_get(self.hass)
        apparaten, gebieden = set(), set()
        for i in lampen:
            if (regel := ereg.async_get(i)) is None:
                continue
            gebieden.add(regel.area_id)
            if regel.device_id and (apparaat := dreg.async_get(regel.device_id)):
                apparaten.add(regel.device_id)
                gebieden.add(apparaat.area_id)
        gebieden.discard(None)
        alleen, meer = {}, {}
        onderdeel = self.hass.data.get(DATA_COMPONENT)
        for a in onderdeel.entities if onderdeel else []:
            staat = self.hass.states.get(a.entity_id)
            if staat is None or staat.state != STATE_ON or not a.raw_config:
                continue
            if not (
                lampen & set(a.referenced_entities)
                or apparaten & set(a.referenced_devices)
                or gebieden & set(a.referenced_areas)
            ):
                continue
            c = a.raw_config
            if not _laat(c.get("triggers") or c.get("trigger")):
                continue
            doet = str(c.get("actions") or c.get("action"))
            if "turn_off" not in doet:
                continue
            (meer if "turn_on" in doet or "toggle" in doet else alleen)[a.entity_id] = staat.name
        return alleen, meer

    async def async_oude_uit(self) -> None:
        """Zet de oude automatisering uit. Hij blijft bestaan en kan weer aan."""
        if alleen := list(self.oude()[0]):
            await self.hass.services.async_call(
                "automation", "turn_off", {"entity_id": alleen}, blocking=True
            )

    def overzicht(self) -> str:
        """Voor het instelscherm."""
        spelers = self._spelers()
        if not spelers:
            tekst = "Er is geen Chromecast gevonden, dus ik kan niet zien of jullie kijken."
        elif naam := self.kijkt():
            tekst = f"Nu: jullie kijken, volgens {naam}."
        else:
            tekst = "Nu: er wordt niet gekeken."
        alleen, meer = self.oude()
        if alleen:
            tekst += (
                "\n\nDeze oude automatisering zet de lamp ook uit en gaat bij Verzend uit: "
                + ", ".join(alleen.values())
                + "."
            )
        if meer:
            tekst += (
                "\n\nDeze automatisering zet de lamp aan én uit. Haal daar zelf het uitzetten weg: "
                + ", ".join(meer.values())
                + "."
            )
        return tekst


def _laat(triggers: Any) -> bool:
    """Of er een vaste tijd in de avond bij zit."""
    for t in triggers if isinstance(triggers, list) else [triggers]:
        if not isinstance(t, dict) or "time" not in (t.get("trigger"), t.get("platform")):
            continue
        tijden = t.get("at")
        for at in tijden if isinstance(tijden, list) else [tijden]:
            # YAML kan 23:00:00 zonder aanhalingstekens als seconden lezen.
            uur = int(at) // 3600 if isinstance(at, int) else str(at).split(":")[0]
            if str(uur).isdigit() and int(uur) >= 20:
                return True
    return False
