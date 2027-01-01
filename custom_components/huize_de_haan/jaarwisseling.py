"""Oud en nieuw, de meterstanden van 1 januari en de ruimte op de fotoserver."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_time_change, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .meer import Meer, nl
from .thuis import Thuis

if TYPE_CHECKING:
    from .huis import Huis

_LOGGER = logging.getLogger(__name__)

# Eén seconde aan en één seconde uit: rustig genoeg, ook voor wie slecht tegen flitsen kan.
TEL = 1.0
KEER = 12
KEER_PROEF = 4
NIET = "overloop"
STANDEN = {
    "af": "Stroom afgenomen",
    "af1": "Afgenomen tarief 1 (laag)",
    "af2": "Afgenomen tarief 2 (normaal)",
    "te": "Stroom teruggeleverd",
    "te1": "Teruggeleverd tarief 1 (laag)",
    "te2": "Teruggeleverd tarief 2 (normaal)",
    "gas": "Gas",
    "zon": "Zonnepanelen, totaal opgewekt",
}
PER_TARIEF = {
    "af1": "total_power_import_t1_kwh",
    "af2": "total_power_import_t2_kwh",
    "te1": "total_power_export_t1_kwh",
    "te2": "total_power_export_t2_kwh",
}
# Tot en met deze dag in januari wordt een gemiste stand nog uit de geschiedenis gehaald.
INHALEN_TOT = 7
VOL = (85, 95)
WEER_RUIMTE = 80


def getal(staat: State | None) -> float | None:
    """De waarde van een meter, als die er is."""
    if staat is None or staat.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
        return None
    try:
        return float(staat.state)
    except ValueError:
        return None


def weer_zoals(staat: State) -> tuple[str, dict[str, Any]]:
    """De opdracht waarmee een lamp weer wordt zoals hij was."""
    if staat.state != STATE_ON:
        return "turn_off", {}
    a = staat.attributes
    data: dict[str, Any] = {}
    if a.get("brightness") is not None:
        data["brightness"] = a["brightness"]
    soort = a.get("color_mode")
    if soort == "color_temp" and a.get("color_temp_kelvin"):
        data["color_temp_kelvin"] = a["color_temp_kelvin"]
    elif soort in ("xy", "hs", "rgb") and a.get("xy_color"):
        data["xy_color"] = list(a["xy_color"])
    return "turn_on", data


class Jaarwisseling:
    """Doet om middernacht wat er moet gebeuren."""

    def __init__(self, hass: HomeAssistant, thuis: Thuis, meer: Meer, huis: Huis) -> None:
        """Nog niets vastgelegd."""
        self.hass = hass
        self.thuis = thuis
        self.meer = meer
        self.huis = huis
        self.standen: dict[str, dict[str, float]] = {}
        self._gemeld = 0
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}_jaarwisseling")
        self._stop: list[Callable[[], None]] = []
        self._knipperen: asyncio.Task[None] | None = None
        self._ingehaald: datetime | None = None

    @property
    def aan(self) -> bool:
        """Of er met oud en nieuw wordt afgeteld en geknipperd."""
        return bool(self.huis.opties["oudnieuw_aan"])

    async def async_start(self) -> None:
        """Lees wat er al is en zet de klok."""
        oud = await self._store.async_load() or {}
        self.standen = dict(oud.get("standen") or {})
        self._gemeld = int(oud.get("gemeld") or 0)
        self._stop = [
            async_track_time_change(self.hass, self._middernacht, hour=0, minute=0, second=0),
            async_track_time_interval(self.hass, self._tik, timedelta(minutes=1)),
        ]

    def stop(self) -> None:
        """Stop met kijken. De lampen gaan eerst terug zoals ze waren."""
        while self._stop:
            self._stop.pop()()
        if self._knipperen:
            self._knipperen.cancel()

    async def _bewaar(self) -> None:
        await self._store.async_save({"standen": self.standen, "gemeld": self._gemeld})

    async def _middernacht(self, moment: datetime) -> None:
        nu = dt_util.as_local(moment)
        if (nu.month, nu.day) != (1, 1):
            return
        # Eerst de standen, want die moeten precies van dit moment zijn.
        nieuw = self.nu()
        if self.aan and (self.thuis.iedereen_weg() is not True or self.thuis.oppas):
            try:
                self.knipper()
            except HomeAssistantError as err:
                _LOGGER.warning("Knipperen met oud en nieuw lukt niet: %s", err)
        self.standen.setdefault(str(nu.year), nieuw)
        await self._bewaar()

    async def _tik(self, _: datetime) -> None:
        nu = dt_util.now()
        if nu.month == 1 and nu.day <= INHALEN_TOT:
            await self._inhalen(nu)
            if nu.day == 1 and self.meer.moet("meterstanden", "09:00", nu, 12):
                await self.meer.klaar("meterstanden", nu)
                await self.meer.aan_eerste(
                    "Meterstanden van 1 januari 00:00",
                    self.tekst(self.standen.get(str(nu.year)) or {}),
                    "meterstanden",
                )
        if self.huis.opties["opslag_aan"] and self.meer.moet("opslag", "10:15", nu, 10):
            await self._ruimte(nu)

    # ---- lampen ----

    def lampen(self) -> list[str]:
        """De lampen van het dashboard die er nu zijn, zonder de overloop."""
        uit = []
        for lamp in self.meer.instellingen.get("lampen") or []:
            staat = self.hass.states.get(lamp["id"])
            if staat is None or staat.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                continue
            if NIET in f"{lamp['id']} {lamp.get('naam', '')} {staat.name}".lower():
                continue
            uit.append(lamp["id"])
        return uit

    @property
    def bezig(self) -> bool:
        """Of de lampen nu knipperen."""
        return self._knipperen is not None and not self._knipperen.done()

    def knipper(self, proef: bool = False) -> None:
        """Begin met knipperen."""
        if self._knipperen and not self._knipperen.done():
            raise HomeAssistantError("De lampen knipperen al.")
        if not (lampen := self.lampen()):
            raise HomeAssistantError("Er is nu geen lamp bereikbaar.")
        self._knipperen = self.hass.async_create_background_task(
            self._knipper(lampen, KEER_PROEF if proef else KEER), f"{DOMAIN}_knipperen"
        )

    async def _knipper(self, lampen: list[str], keer: int) -> None:
        voor = [s for i in lampen if (s := self.hass.states.get(i)) is not None]
        klok = self.hass.loop.time()
        try:
            for i in range(keer * 2):
                aan = i % 2 == 0
                data: dict[str, Any] = {"entity_id": lampen, "transition": 0}
                if aan:
                    data["brightness_pct"] = 100
                await self.hass.services.async_call(
                    "light", "turn_on" if aan else "turn_off", data
                )
                klok += TEL
                await asyncio.sleep(max(0.0, klok - self.hass.loop.time()))
        finally:
            for staat in voor:
                dienst, data = weer_zoals(staat)
                await self.hass.services.async_call(
                    "light", dienst, {"entity_id": staat.entity_id, **data}
                )

    # ---- meterstanden ----

    def _bronnen(self) -> dict[str, str]:
        """Welke sensor bij welke stand hoort."""
        i = self.meer.instellingen
        net = i.get("net") or {}
        uit = {
            "af": net.get("afname"),
            "te": net.get("terug"),
            "gas": i.get("gas"),
            "zon": (i.get("zon") or {}).get("totaal"),
        }
        reg = er.async_get(self.hass)
        meter = reg.async_get(net["afname"]) if net.get("afname") else None
        if meter is not None and meter.device_id:
            for e in er.async_entries_for_device(reg, meter.device_id):
                for k, sleutel in PER_TARIEF.items():
                    if e.unique_id.endswith(sleutel):
                        uit[k] = e.entity_id
        return {k: uit[k] for k in STANDEN if uit.get(k)}

    def nu(self) -> dict[str, float]:
        """De standen van dit moment."""
        return {
            k: w
            for k, i in self._bronnen().items()
            if (w := getal(self.hass.states.get(i))) is not None
        }

    async def _inhalen(self, nu: datetime) -> None:
        """Vul een gemiste stand aan met de laatste van het oude jaar uit de geschiedenis."""
        heb = self.standen.get(str(nu.year)) or {}
        mist = {k: i for k, i in self._bronnen().items() if k not in heb}
        if not mist or (nu.day == 1 and nu.hour == 0 and nu.minute < 20):
            return
        if self._ingehaald and nu - self._ingehaald < timedelta(minutes=30):
            return
        self._ingehaald = nu
        einde = dt_util.as_utc(dt_util.start_of_local_day(nu.replace(day=1).date()))
        reeks = await get_instance(self.hass).async_add_executor_job(
            statistics_during_period,
            self.hass,
            einde - timedelta(hours=1),
            einde,
            set(mist.values()),
            "hour",
            None,
            {"state"},
        )
        gevonden = {
            k: rijen[-1]["state"]
            for k, i in mist.items()
            if (rijen := reeks.get(i)) and rijen[-1].get("state") is not None
        }
        if gevonden:
            self.standen[str(nu.year)] = heb | gevonden
            await self._bewaar()

    def tekst(self, standen: dict[str, float]) -> str:
        """De standen onder elkaar."""
        if not standen:
            return "De standen konden niet gelezen worden. Kijk op de meter zelf."
        return "\n".join(
            f"{naam}: {nl(standen[k], 3)} {'m³' if k == 'gas' else 'kWh'}"
            for k, naam in STANDEN.items()
            if k in standen
        )

    def lijst(self, jaar: str) -> dict[str, Any] | None:
        """Voor het jaaroverzicht: de eindstand, en anders de beginstand."""
        for j in (str(int(jaar) + 1), jaar):
            if j in self.standen:
                s = self.standen[j]
                return {
                    "jaar": j,
                    "rijen": [
                        {"naam": n, "waarde": s[k], "eenheid": "m³" if k == "gas" else "kWh"}
                        for k, n in STANDEN.items()
                        if k in s
                    ],
                }
        return None

    async def async_proef(self) -> bool:
        """Stuur de standen van nu, om te zien of ze allemaal gevonden worden."""
        return await self.meer.aan_eerste(
            "Proef: meterstanden van nu", self.tekst(self.nu()), "meterstanden"
        )

    # ---- fotoserver ----

    def opslag(self) -> tuple[float, float, float] | None:
        """Hoe vol de fotoserver is: procent, vrij en totaal in GB."""
        for entry in self.hass.config_entries.async_entries("immich"):
            if entry.state is not ConfigEntryState.LOADED:
                continue
            try:
                s = entry.runtime_data.data.server_storage
                totaal, vrij = float(s.disk_size_raw), float(s.disk_available_raw)
            except (AttributeError, TypeError, ValueError) as err:
                _LOGGER.debug("Ruimte van Immich lezen lukt niet: %r", err)
                continue
            if totaal > 0:
                return (1 - vrij / totaal) * 100, vrij / 1e9, totaal / 1e9
        return None

    def opslag_tekst(self) -> str:
        """Eén zin voor bij de instellingen."""
        if (o := self.opslag()) is None:
            return "Hoe vol de fotoserver is, is nu niet te lezen."
        return f"De fotoserver is {o[0]:.0f}% vol, er is nog {o[1]:.0f} van de {o[2]:.0f} GB vrij."

    async def _ruimte(self, nu: datetime) -> None:
        if (o := self.opslag()) is None:
            # Later op de dag nog een keer proberen.
            return
        await self.meer.klaar("opslag", nu)
        grens = max((g for g in VOL if o[0] >= g), default=0)
        if o[0] < WEER_RUIMTE and self._gemeld:
            self._gemeld = 0
            await self._bewaar()
        if grens > self._gemeld:
            self._gemeld = grens
            await self._bewaar()
            await self.meer.aan_eerste(
                "De fotoserver is bijna vol" if grens == VOL[-1] else "De fotoserver raakt vol",
                self.opslag_tekst(),
                "opslag",
            )
