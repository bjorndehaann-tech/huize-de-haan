"""De woonkamerlamp: hoe fel hij begint en wanneer hij uitgaat. En hoe hard de muziek begint."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, time, timedelta
import logging
from typing import Any

from homeassistant.components.automation import DATA_COMPONENT
from homeassistant.const import EVENT_CALL_SERVICE, STATE_OFF, STATE_ON
from homeassistant.core import Event, HomeAssistant, State, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.util import dt as dt_util

from .jaarwisseling import NIET
from .meer import SIGNAL_MEER, Meer
from .thuis import Thuis

_LOGGER = logging.getLogger(__name__)

STANDAARD_AVOND: dict[str, Any] = {
    "aan": True,
    "tijd": "23:00:00",
    "na": 10,
    "helder_aan": True,
    "helder": 65,
    "zacht": 30,
    "zacht_vanaf": "19:00:00",
    "muziek": 10,
}
OCHTEND = time(6)
# Wie zelf een stand kiest, houdt die. Zo lang telt een opdracht met een stand nog mee.
ZELF = timedelta(seconds=6)
STIL = 10
STIL_PAUZE = 600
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
        self._stop: list[Callable[[], None]] = []
        self._zelf: dict[str, datetime] = {}
        self._deel: bool | None = None
        # Het volume van de soundbar van voor de muziek, zodat een film daarna niet te zacht is.
        self._volume: float | None = None
        self._straks: Callable[[], None] | None = None

    def start(self) -> None:
        """Kijk elke minuut."""
        self._deel = self.is_zacht()
        self._stop = [
            async_track_time_interval(self.hass, self._tik, timedelta(minutes=1)),
            self.hass.bus.async_listen(EVENT_CALL_SERVICE, self._opdracht),
            self.hass.bus.async_listen("state_changed", self._veranderd, self._is_van_ons),
        ]

    def stop(self) -> None:
        """Stop met kijken."""
        while self._stop:
            self._stop.pop()()
        if self._straks:
            self._straks()
            self._straks = None

    def kies(self, opties: dict[str, Any]) -> None:
        """Neem nieuwe keuzes over."""
        self.opties = STANDAARD_AVOND | opties
        if not self.opties["aan"]:
            self._begin = None
        self._deel = self.is_zacht()
        async_dispatcher_send(self.hass, SIGNAL_MEER)

    # ---- hoe fel ----

    def is_zacht(self) -> bool:
        """Of het avond is. Dat duurt tot zes uur 's ochtends."""
        nu = dt_util.now().time()
        return nu >= time.fromisoformat(self.opties["zacht_vanaf"]) or nu < OCHTEND

    def stand(self) -> int:
        """Hoe fel de lamp nu begint."""
        return int(self.opties["zacht" if self.is_zacht() else "helder"])

    def licht(self) -> dict[str, int]:
        """Voor het dashboard."""
        return dict.fromkeys(self.lampen(), self.stand()) if self.opties["helder_aan"] else {}

    @callback
    def _opdracht(self, event: Event) -> None:
        """Iemand koos zelf een stand, of de lampen knipperen."""
        if event.data.get("domain") != "light" or event.data.get("service") != "turn_on":
            return
        data = event.data.get("service_data") or {}
        if not any(k.startswith("brightness") for k in data):
            return
        knippert = self.meer.jaarwisseling is not None and self.meer.jaarwisseling.bezig
        if event.context.user_id is None and not knippert:
            return
        ids = data.get("entity_id") or []
        for i in [ids] if isinstance(ids, str) else ids:
            self._zelf[i] = dt_util.utcnow()

    @callback
    def _is_van_ons(self, data: dict[str, Any]) -> bool:
        i = data["entity_id"]
        return i in self.lampen() or (self._volume is not None and i == self._speler())

    async def _veranderd(self, event: Event) -> None:
        oud, nieuw = event.data["old_state"], event.data["new_state"]
        if oud is None or nieuw is None:
            return
        if nieuw.domain == "media_player":
            self._muziek(nieuw)
            return
        if oud.state != STATE_OFF or nieuw.state != STATE_ON or not self.opties["helder_aan"]:
            return
        zelf = self._zelf.get(nieuw.entity_id)
        if zelf is None or dt_util.utcnow() - zelf > ZELF:
            await self._zet(nieuw, self.stand())

    async def _zet(self, lamp: State, stand: int) -> None:
        nu = lamp.attributes.get("brightness")
        if nu is not None and abs(nu / 2.55 - stand) < 1.5:
            return
        try:
            await self.hass.services.async_call(
                "light",
                "turn_on",
                {"entity_id": lamp.entity_id, "brightness_pct": stand, "transition": 1},
            )
        except HomeAssistantError as err:
            _LOGGER.warning("De lamp dimmen lukt niet: %s", err)

    async def _wissel(self) -> None:
        """Het is avond geworden: wat feller brandt, gaat omlaag. Of het is weer ochtend."""
        if (zacht := self.is_zacht()) == self._deel:
            return
        self._deel = zacht
        async_dispatcher_send(self.hass, SIGNAL_MEER)
        if not zacht or not self.opties["helder_aan"]:
            return
        for i in self.lampen():
            lamp = self.hass.states.get(i)
            if (
                lamp is not None
                and lamp.state == STATE_ON
                and (lamp.attributes.get("brightness") or 255) / 2.55 > self.stand()
            ):
                await self._zet(lamp, self.stand())

    # ---- hoe hard ----

    def _speler(self) -> str | None:
        return (self.meer.instellingen.get("muziek") or {}).get("speler")

    async def async_muziek_zacht(self) -> None:
        """De soundbar begint zacht. Het oude volume komt terug als de muziek stopt."""
        speler = self._speler()
        staat = self.hass.states.get(speler or "")
        if staat is None:
            return
        if self._straks:
            self._straks()
            self._straks = None
        if self._volume is None:
            self._volume = staat.attributes.get("volume_level")
        # Begint er niets te spelen, dan komt het oude volume ook terug. Eerst de klok zetten,
        # want het zachter zetten geeft zelf ook een wijziging door.
        self._muziek(staat, 60)
        await self._hard(speler, self.opties["muziek"] / 100)

    async def _hard(self, speler: str | None, volume: float) -> None:
        await self.hass.services.async_call(
            "media_player", "volume_set", {"entity_id": speler, "volume_level": volume}, blocking=True
        )

    @callback
    def _muziek(self, staat: State, na: int | None = None) -> None:
        if staat.state in ("playing", "buffering"):
            if self._straks:
                self._straks()
                self._straks = None
            return
        if self._straks:
            return

        async def terug(_: datetime) -> None:
            self._straks = None
            volume, self._volume = self._volume, None
            film = any(
                p == "cast" and s.state in ("playing", "buffering") for p, s in self._spelers()
            )
            # Nooit ineens harder terwijl er alweer iets speelt.
            if volume is None or film:
                return
            try:
                await self._hard(self._speler(), volume)
            except HomeAssistantError as err:
                _LOGGER.warning("Het volume terugzetten lukt niet: %s", err)

        wacht = na or (STIL_PAUZE if staat.state == "paused" else STIL)
        self._straks = async_call_later(self.hass, wacht, terug)

    # ---- uit ----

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
        await self._wissel()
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
