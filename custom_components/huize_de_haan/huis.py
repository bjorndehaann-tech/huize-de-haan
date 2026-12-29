"""Berichten over het huis: vorst, storm, vaatwasser, stroomstoring, storingen en onderhoud."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.const import (
    EVENT_HOMEASSISTANT_STOP,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .meer import DRINGEND, nl
from .thuis import opsomming

if TYPE_CHECKING:
    from .coordinator import HaanCoordinator

_LOGGER = logging.getLogger(__name__)

STANDAARD_HUIS: dict[str, Any] = {
    "vorst_aan": True,
    "storm_aan": True,
    "vaatwasser_aan": True,
    "stroom_aan": True,
    "storing_aan": True,
    "onderhoud_aan": True,
}
ONBEKEND = (STATE_UNAVAILABLE, STATE_UNKNOWN)
GEEN_WEER = "Het bericht werkt, maar de weersverwachting is nu niet te lezen."
KRAB_TOT = 1.0
STORM_KMH = 75
HARTSLAG = timedelta(minutes=5)
STORING_NA = timedelta(hours=1)
MAANDELIJKS = ("Rookmelders testen", "Droger goed schoonmaken")
JAARLIJKS = {"ketel": "Ketelbeurt plannen", "apk": "APK van de auto plannen"}


def krabben(uren: list[dict[str, Any]], dag: date) -> dict[str, Any] | None:
    """Het koudste uur tussen vijf en negen, als de ruiten dan bevroren kunnen zijn."""
    ochtend = [
        u
        for u in uren
        if (moment := dt_util.as_local(dt_util.parse_datetime(u["datetime"]))).date() == dag
        and 5 <= moment.hour <= 8
    ]
    if not ochtend:
        return None
    koudst = min(ochtend, key=lambda u: u["temperature"])
    return koudst if koudst["temperature"] <= KRAB_TOT else None


def storm(uren: list[dict[str, Any]]) -> tuple[datetime, float] | None:
    """De zwaarste windstoot, als die zwaar genoeg is."""
    stoten = [
        (u.get("wind_gust_speed") or 0, dt_util.as_local(dt_util.parse_datetime(u["datetime"])))
        for u in uren
    ]
    if not stoten:
        return None
    hardst, moment = max(stoten, key=lambda s: s[0])
    return (moment, hardst) if hardst >= STORM_KMH else None


def duur(tijd: timedelta) -> str:
    """Ongeveer hoe lang."""
    minuten = max(1, round(tijd.total_seconds() / 60))
    if minuten < 90:
        return f"{minuten} minuten"
    return f"{nl(minuten / 60)} uur"


class Huis:
    """Let op het huis en vertelt het als er iets is."""

    def __init__(
        self, hass: HomeAssistant, coordinator: HaanCoordinator, opties: dict[str, Any]
    ) -> None:
        """Onthoud de keuzes."""
        self.hass = hass
        self.coordinator = coordinator
        self.meer = coordinator.meer
        self.thuis = coordinator.thuis
        self.opties = STANDAARD_HUIS | opties
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}_huis")
        self._data: dict[str, Any] = {}
        self._weg: dict[str, datetime] = {}
        self._gemeld: set[str] = set()
        self._stop: list[Callable[[], None]] = []

    def kies(self, opties: dict[str, Any]) -> None:
        """Neem nieuwe keuzes over."""
        self.opties = STANDAARD_HUIS | opties

    async def async_start(self) -> None:
        """Begin met kijken."""
        self._data = await self._store.async_load() or {}
        leefde = dt_util.parse_datetime(self._data.get("leeft") or "")
        if leefde is not None and not self._data.get("netjes", True):
            self._data["uitval"] = [leefde.isoformat(), dt_util.utcnow().isoformat()]
        await self._hartslag()
        self._stop = [
            async_track_time_interval(self.hass, self._tik, timedelta(minutes=1)),
            async_track_time_interval(self.hass, self._hartslag, HARTSLAG),
            self.hass.bus.async_listen(EVENT_HOMEASSISTANT_STOP, self._einde),
        ]
        vaatwasser = (self.meer.instellingen.get("vaatwasser") or {}).get("status")
        if vaatwasser:
            self._stop.append(
                async_track_state_change_event(self.hass, [vaatwasser], self._vaatwasser)
            )

    async def async_einde(self) -> None:
        """Stop met kijken. Dit was de bedoeling, dus geen stroomstoring."""
        while self._stop:
            self._stop.pop()()
        await self._einde()

    async def _einde(self, _: Event | None = None) -> None:
        self._data |= {"leeft": dt_util.utcnow().isoformat(), "netjes": True}
        await self._store.async_save(self._data)

    async def _hartslag(self, _: datetime | None = None) -> None:
        self._data |= {"leeft": dt_util.utcnow().isoformat(), "netjes": False}
        await self._store.async_save(self._data)

    async def _iedereen(self, titel: str, tekst: str, tag: str, **data: Any) -> bool:
        gelukt = False
        for telefoon in self.thuis.telefoons():
            gelukt |= await self.thuis.stuur(
                telefoon, titel, tekst, {"tag": f"{DOMAIN}_{tag}", "url": "/ons-huis", **data}
            )
        return gelukt

    async def _tik(self, _: datetime) -> None:
        nu = dt_util.now()
        o = self.opties
        await self._uitval(nu)
        if self._data.get("vaat_wacht") and 7 <= nu.hour < 22:
            self._data.pop("vaat_wacht")
            await self._hartslag()
            await self._vaat_klaar()
        if o["vorst_aan"]:
            if self.meer.moet("vorst_avond", "20:00", nu):
                await self.meer.klaar("vorst_avond", nu)
                await self.async_vorst(morgen=True)
            if self.meer.moet("vorst", "06:05", nu):
                await self.meer.klaar("vorst", nu)
                # Bij kans op gladheid is er net al een bericht geweest.
                if not self.meer.vandaag_glad(nu):
                    await self.async_vorst(morgen=False)
        if o["storm_aan"]:
            for soort, klok, uren in (("storm_ochtend", "07:30", 14), ("storm_avond", "18:30", 26)):
                if self.meer.moet(soort, klok, nu):
                    await self.meer.klaar(soort, nu)
                    await self.async_storm(uren)
        if o["storing_aan"]:
            await self._storing(nu)
        if o["onderhoud_aan"] and self.meer.moet("onderhoud", "10:00", nu, 10):
            await self.meer.klaar("onderhoud", nu)
            await self._onderhoud(nu.date())

    # ---- weer ----

    async def async_vorst(self, morgen: bool, proef: bool = False) -> bool:
        """Ruiten krabben, de avond ervoor of 's ochtends."""
        dag = dt_util.now().date() + timedelta(days=1 if morgen else 0)
        uren = await self.meer.verwachting(16 if morgen else 4)
        koud = krabben(uren, dag)
        if koud is None:
            if not proef:
                return False
            tekst = "Geen vorst verwacht. Zo ziet het bericht eruit." if uren else GEEN_WEER
        else:
            klok = f"{dt_util.as_local(dt_util.parse_datetime(koud['datetime'])):%H:%M}"
            graden = f"Rond {klok} is het {nl(koud['temperature'])} °C."
            tekst = f"{graden} " + (
                "Zet je wekker vijf minuten eerder."
                if morgen
                else "Trek er vijf minuten extra voor uit."
            )
        titel = "Morgen ruiten krabben" if morgen else "Ruiten krabben"
        return await self._iedereen(f"Proef: {titel.lower()}" if proef else titel, tekst, "vorst")

    async def async_storm(self, uren: int, proef: bool = False) -> bool:
        """Zware windstoten op komst. Niet twee keer over dezelfde storm."""
        verwacht = await self.meer.verwachting(uren)
        hard = storm(verwacht)
        nu = dt_util.utcnow()
        if hard is None:
            if not proef:
                return False
            tekst = "Geen storm verwacht. Zo ziet het bericht eruit." if verwacht else GEEN_WEER
        else:
            vorige = dt_util.parse_datetime(self._data.get("storm") or "")
            if not proef and vorige is not None and nu - vorige < timedelta(hours=20):
                return False
            moment, snelheid = hard
            dag = "vandaag" if moment.date() == dt_util.now().date() else "morgen"
            tekst = (
                f"Windstoten tot {nl(snelheid)} km/u, het hardst {dag} rond {moment:%H:%M}. "
                "Zet de tuinmeubels vast."
            )
            if not proef:
                self._data["storm"] = nu.isoformat()
                await self._hartslag()
        return await self._iedereen(
            "Proef: storm" if proef else "Storm op komst", tekst, "storm", **DRINGEND
        )

    # ---- vaatwasser ----

    async def _vaatwasser(self, event: Event) -> None:
        oud, nieuw = event.data["old_state"], event.data["new_state"]
        if (
            not self.opties["vaatwasser_aan"]
            or oud is None
            or nieuw is None
            or nieuw.state != "finished"
            or oud.state in ("finished", *ONBEKEND)
        ):
            return
        if 7 <= dt_util.now().hour < 22:
            await self._vaat_klaar()
        else:
            self._data["vaat_wacht"] = True
            await self._hartslag()

    async def _vaat_klaar(self) -> None:
        await self._iedereen("De vaatwasser is klaar", "Hij kan uitgeruimd worden.", "vaatwasser")

    # ---- stroom en storingen ----

    async def _uitval(self, nu: datetime) -> None:
        """Vertel over een stroomstoring, maar niet midden in de nacht."""
        if not (uitval := self._data.get("uitval")) or not 7 <= nu.hour < 23:
            return
        self._data.pop("uitval")
        await self._hartslag()
        if not self.opties["stroom_aan"]:
            return
        begin, einde = (dt_util.as_local(dt_util.parse_datetime(u)) for u in uitval)
        lang = einde - begin
        dag = "" if begin.date() == nu.date() else f" op {begin:%d-%m}"
        tekst = (
            f"De server viel{dag} rond {begin:%H:%M} onverwacht uit, ongeveer {duur(lang)}. "
            "Waarschijnlijk was de stroom weg."
        )
        if lang >= timedelta(hours=4):
            tekst += " Controleer de vriezer."
        await self._iedereen("De stroom was weg", tekst, "stroom")

    def _apparaten(self) -> dict[str, str]:
        bron = self.meer.instellingen
        uit = {}
        zon = self.hass.states.get("sun.sun")
        # 's Nachts geven de panelen niets door, dat hoort zo.
        if zon is not None and (zon.attributes.get("elevation") or 0) > 10:
            uit[(bron.get("zon") or {}).get("vermogen")] = "de zonnepanelen"
        uit[(bron.get("net") or {}).get("vermogen")] = "de P1-meter"
        for lamp in bron.get("lampen") or []:
            uit[lamp["id"]] = lamp["naam"]
        for regel in er.async_get(self.hass).entities.values():
            if (
                regel.domain == "light"
                and regel.platform == "hue"
                and regel.hidden_by is None
                and regel.entity_id not in uit
                and (staat := self.hass.states.get(regel.entity_id)) is not None
                and not staat.attributes.get("is_hue_group")
            ):
                uit[regel.entity_id] = staat.name
        return {i: naam for i, naam in uit.items() if i and self.hass.states.get(i)}

    async def _storing(self, nu: datetime) -> None:
        apparaten = self._apparaten()
        weg = {i for i in apparaten if self.hass.states.get(i).state in ONBEKEND}
        self._weg = {i: self._weg.get(i, nu) for i in weg}
        self._gemeld &= weg
        nieuw = [i for i in weg - self._gemeld if nu - self._weg[i] >= STORING_NA]
        if not nieuw or not 8 <= nu.hour < 22:
            return
        self._gemeld.update(nieuw)
        namen = opsomming(sorted(apparaten[i] for i in nieuw))
        werkwoord = "geven" if len(nieuw) > 1 or "panelen" in namen else "geeft"
        await self.meer.aan_eerste(
            "Geen verbinding",
            f"{namen[0].upper()}{namen[1:]} {werkwoord} al een uur niets door.",
            "storing",
        )

    # ---- onderhoud ----

    async def _onderhoud(self, vandaag: date) -> None:
        klussen = []
        if vandaag.weekday() == 5 and vandaag.day <= 7:
            klussen += MAANDELIJKS
        gehad = self._data.setdefault("onderhoud", {})
        for sleutel, titel in JAARLIJKS.items():
            datum = self.opties.get(sleutel)
            if not datum or gehad.get(sleutel) == datum:
                continue
            if vandaag >= date.fromisoformat(datum) - timedelta(days=30):
                gehad[sleutel] = datum
                klussen.append(titel)
        if not klussen:
            return
        await self._hartslag()
        open_ = {
            str(t.get("title", "")).lower()
            for t in self.coordinator.data.tasks
            if t.get("status") != "done"
        }
        nieuw = []
        for titel in klussen:
            if titel.lower() in open_:
                continue
            try:
                await self.coordinator.async_klusje(titel, "", None, True)
            except HomeAssistantError as err:
                _LOGGER.warning("Klusje %s toevoegen lukt niet: %s", titel, err)
                continue
            nieuw.append(titel)
        if nieuw:
            await self._iedereen(
                "Onderhoud in huis", f"Op de lijst gezet: {opsomming(nieuw)}.", "onderhoud"
            )


@callback
def netjes(invoer: dict[str, Any]) -> dict[str, Any]:
    """Laat lege datums weg."""
    return {k: v for k, v in invoer.items() if v not in (None, "")}
