"""Een seintje bij heel goedkope of dure stroom, en bij veel zon over.

Hoogstens één keer per dag per soort, en alleen tussen 8 en 21 uur.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from datetime import date, datetime, timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .prijzen import PrijsCoordinator, alles_in
from .scherm import bestanden_map, lees_instellingen

_LOGGER = logging.getLogger(__name__)

STANDAARD: dict[str, Any] = {
    "prijs_aan": True,
    "goedkoop": 0.10,
    "duur": 0.60,
    "zon_aan": True,
    "zon": 1000,
    "zon_allen": False,
}
VAN, TOT = 8, 21
MORGEN_VANAF = 14
KWARTIER = 15


def euro(bedrag: float) -> str:
    """Bedrag zoals wij het schrijven."""
    return ("-" if bedrag < -0.004 else "") + f"€ {abs(bedrag):.2f}".replace(".", ",")


def blokken(
    uren: list[tuple[datetime, float]], past: Callable[[float], bool]
) -> list[tuple[datetime, datetime, float]]:
    """Aaneengesloten uren die passen, met begin, einde en gemiddelde prijs."""
    uit: list[list[tuple[datetime, float]]] = []
    for uur, prijs in uren:
        if not past(prijs):
            continue
        if uit and uit[-1][-1][0] + timedelta(hours=1) == uur:
            uit[-1].append((uur, prijs))
        else:
            uit.append([(uur, prijs)])
    return [
        (b[0][0], b[-1][0] + timedelta(hours=1), sum(p for _, p in b) / len(b)) for b in uit
    ]


def _tijden(lijst: list[tuple[datetime, datetime, float]]) -> str:
    def klok(t: datetime) -> str:
        return dt_util.as_local(t).strftime("%H:%M")

    delen = [f"van {klok(a)} tot {klok(b)} ({euro(p)} per kWh)" for a, b, p in lijst[:3]]
    return delen[0] if len(delen) == 1 else ", ".join(delen[:-1]) + " en " + delen[-1]


def prijs_bericht(
    stroom: dict[datetime, float], dag: date, nu: datetime, goedkoop: float, duur: float
) -> tuple[str, str] | None:
    """Titel en tekst voor deze dag, of niets als het een gewone dag is."""
    uren = [
        (s, alles_in(s, stroom[s]))
        for s in sorted(stroom)
        if dt_util.as_local(s).date() == dag and s > nu
    ]
    laag = blokken(uren, lambda p: p <= goedkoop)
    hoog = blokken(uren, lambda p: p >= duur)
    if not laag and not hoog:
        return None
    wanneer = "morgen" if dag > dt_util.as_local(nu).date() else "vandaag"
    zinnen = []
    if laag:
        zinnen.append(f"Heel goedkoop {_tijden(laag)}. Mooi voor de vaatwasser en de was.")
    if hoog:
        zinnen.append(f"Heel duur {_tijden(hoog)}. Zet grote apparaten dan liever niet aan.")
    soort = "goedkoop en duur" if laag and hoog else "heel goedkoop" if laag else "heel duur"
    return f"Stroom is {wanneer} {soort}", " ".join(zinnen)


class Seintjes:
    """Kijkt elke minuut of er iets te melden is."""

    def __init__(
        self, hass: HomeAssistant, prijzen: PrijsCoordinator, opties: dict[str, Any]
    ) -> None:
        """Onthoud de keuzes."""
        self.hass = hass
        self.prijzen = prijzen
        self.opties = STANDAARD | opties
        self._store: Store[dict[str, str]] = Store(hass, 1, f"{DOMAIN}_seintjes")
        self._gedaan: dict[str, str] = {}
        self._over: deque[tuple[datetime, float]] = deque()
        self._instellingen: dict[str, Any] = {}
        self._stop: Callable[[], None] | None = None

    async def async_start(self) -> None:
        """Begin met kijken."""
        self._gedaan = await self._store.async_load() or {}
        self._instellingen = (
            await self.hass.async_add_executor_job(
                lees_instellingen, bestanden_map(self.hass)
            )
            or {}
        )
        self._stop = async_track_time_interval(self.hass, self._tik, timedelta(minutes=1))

    def stop(self) -> None:
        """Stop met kijken."""
        if self._stop is not None:
            self._stop()
            self._stop = None

    async def _tik(self, _: datetime) -> None:
        nu = dt_util.utcnow()
        self._meet(nu)
        if not VAN <= dt_util.as_local(nu).hour < TOT:
            return
        if self.opties["prijs_aan"]:
            await self._prijs(nu)
        if self.opties["zon_aan"]:
            await self._zon(nu)

    async def _prijs(self, nu: datetime) -> None:
        lokaal = dt_util.as_local(nu)
        for plus in (0, 1):
            dag = lokaal.date() + timedelta(days=plus)
            if plus and lokaal.hour < MORGEN_VANAF:
                continue
            if self._gedaan.get("prijs", "") >= dag.isoformat():
                continue
            bericht = prijs_bericht(
                self.prijzen.data.stroom,
                dag,
                nu,
                float(self.opties["goedkoop"]),
                float(self.opties["duur"]),
            )
            if bericht and await self._stuur(*bericht, "prijs", allen=False):
                await self._klaar("prijs", dag)

    def _meet(self, nu: datetime) -> None:
        """Bewaar hoeveel er het laatste kwartier naar het net ging."""
        sensor = (self._instellingen.get("net") or {}).get("vermogen")
        stand = self.hass.states.get(sensor) if sensor else None
        try:
            watt = float(stand.state) if stand else None
        except ValueError:
            watt = None
        if watt is not None:
            if stand.attributes.get("unit_of_measurement") == "kW":
                watt *= 1000
            self._over.append((nu, -watt))
        while self._over and nu - self._over[0][0] > timedelta(minutes=KWARTIER):
            self._over.popleft()

    def _vaatwasser_draait(self) -> bool:
        sensor = (self._instellingen.get("vaatwasser") or {}).get("status")
        stand = self.hass.states.get(sensor) if sensor else None
        return stand is not None and stand.state in ("run", "delayed_start")

    async def _zon(self, nu: datetime) -> None:
        dag = dt_util.as_local(nu).date()
        if self._gedaan.get("zon") == dag.isoformat() or len(self._over) < 12:
            return
        if nu - self._over[0][0] < timedelta(minutes=KWARTIER - 2):
            return
        grens = float(self.opties["zon"])
        gemiddeld = sum(w for _, w in self._over) / len(self._over)
        if gemiddeld < grens or self._over[-1][1] < grens * 0.7 or self._vaatwasser_draait():
            return
        watt = f"{round(gemiddeld / 50) * 50:,}".replace(",", ".")
        if await self._stuur(
            "Veel zon over",
            f"Er gaat al een kwartier ongeveer {watt} watt naar het net. "
            "Mooi moment voor de vaatwasser of de was.",
            "zon",
            allen=bool(self.opties["zon_allen"]),
        ):
            await self._klaar("zon", dag)

    async def _klaar(self, soort: str, dag: date) -> None:
        self._gedaan[soort] = dag.isoformat()
        await self._store.async_save(self._gedaan)

    async def _stuur(self, titel: str, tekst: str, soort: str, *, allen: bool) -> bool:
        """Naar de eerste telefoon uit de instellingen, of naar allemaal."""
        telefoons = list(self._instellingen.get("meldingen") or [])
        gelukt = False
        for telefoon in telefoons if allen else telefoons[:1]:
            try:
                await self.hass.services.async_call(
                    "notify",
                    telefoon,
                    {
                        "title": titel,
                        "message": tekst,
                        "data": {"url": "/ons-huis", "tag": f"{DOMAIN}_{soort}"},
                    },
                    blocking=True,
                )
                gelukt = True
            except Exception as err:  # noqa: BLE001 - een telefoon mag de rest niet stoppen
                _LOGGER.warning("Seintje naar %s lukt niet: %s", telefoon, err)
        return gelukt

    async def async_proef(self) -> bool:
        """Een proefbericht met de prijzen die nu bekend zijn."""
        stroom = self.prijzen.data.stroom
        nu = dt_util.utcnow()
        uren = [(s, alles_in(s, stroom[s])) for s in sorted(stroom) if s > nu]
        if not uren:
            return await self._stuur("Proefbericht", "Er zijn nog geen prijzen.", "proef", allen=False)

        def punt(t: datetime, p: float) -> str:
            dag = "morgen" if dt_util.as_local(t).date() > dt_util.as_local(nu).date() else "vandaag"
            return f"{dag} om {dt_util.as_local(t):%H:%M} ({euro(p)})"

        laag = min(uren, key=lambda u: u[1])
        hoog = max(uren, key=lambda u: u[1])
        return await self._stuur(
            "Proefbericht stroom",
            f"Het goedkoopst is {punt(*laag)}, het duurst {punt(*hoog)}.",
            "proef",
            allen=False,
        )
