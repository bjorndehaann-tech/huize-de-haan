"""Het vandaag-kaartje: wie er werkt en of het glad kan zijn. De rest weet het dashboard zelf al."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from .meer import SIGNAL_MEER, Meer
from .thuis import Thuis, opsomming

STANDAARD_DAG: dict[str, Any] = {
    "aan": True,
    "van": "05:00:00",
    "tot": "10:00:00",
    "werk": {},
}
DAGEN = ("maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag")


def pasen(jaar: int) -> date:
    """Eerste Paasdag, met de rekenregel van Gauss en Butcher."""
    a, b, c = jaar % 19, jaar // 100, jaar % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    n = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * n) // 451
    maand, dag = divmod(h + n - 7 * m + 114, 31)
    return date(jaar, maand, dag + 1)


def feestdag(dag: date) -> str | None:
    """Een vrije dag waarop de vaste werkdagen niets zeggen."""
    p = pasen(dag.year)
    koning = date(dag.year, 4, 27)
    if koning.weekday() == 6:
        koning -= timedelta(days=1)
    return {
        date(dag.year, 1, 1): "Nieuwjaarsdag",
        p: "Eerste Paasdag",
        p + timedelta(days=1): "Tweede Paasdag",
        koning: "Koningsdag",
        p + timedelta(days=39): "Hemelvaartsdag",
        p + timedelta(days=49): "Eerste Pinksterdag",
        p + timedelta(days=50): "Tweede Pinksterdag",
        date(dag.year, 12, 25): "Eerste Kerstdag",
        date(dag.year, 12, 26): "Tweede Kerstdag",
    }.get(dag)


def wie_werkt(dag: date, werk: dict[str, list[str]]) -> str:
    """Eén regel, op volgorde van de namen. Leeg als er geen werkdagen zijn gekozen."""
    bekend = {naam: dagen for naam, dagen in werk.items() if dagen}
    if not bekend:
        return ""
    if feest := feestdag(dag):
        return feest
    vandaag = DAGEN[dag.weekday()]
    aan = [naam for naam, dagen in bekend.items() if vandaag in dagen]
    vrij = [naam for naam in bekend if naam not in aan]
    if not aan:
        return f"{opsomming(vrij)} {'zijn' if len(vrij) > 1 else 'is'} vrij"
    tekst = f"{opsomming(aan)} {'werken' if len(aan) > 1 else 'werkt'}"
    return f"{tekst}, {opsomming(vrij)} {'zijn' if len(vrij) > 1 else 'is'} vrij" if vrij else tekst


class Dag:
    """Houdt bij wat er vandaag op het kaartje moet."""

    def __init__(
        self, hass: HomeAssistant, thuis: Thuis, meer: Meer, opties: dict[str, Any]
    ) -> None:
        """Onthoud de keuzes."""
        self.hass = hass
        self.thuis = thuis
        self.meer = meer
        self.opties = STANDAARD_DAG | opties
        self._stop: Callable[[], None] | None = None
        self._laatst: dict[str, str] | None = None

    def start(self) -> None:
        """Kijk elke minuut of het een nieuwe dag is."""
        self._stop = async_track_time_interval(self.hass, self._tik, timedelta(minutes=1))

    def stop(self) -> None:
        """Stop met kijken."""
        if self._stop:
            self._stop()
            self._stop = None

    def kies(self, opties: dict[str, Any]) -> None:
        """Neem nieuwe keuzes over."""
        self.opties = STANDAARD_DAG | opties
        async_dispatcher_send(self.hass, SIGNAL_MEER)

    def bewoners(self) -> dict[str, str]:
        """Account en naam van wie een eigen telefoon heeft."""
        return {t["wie"]: t["naam"] for t in self.meer.telefoons()}

    def stand(self) -> dict[str, str] | None:
        """Voor het dashboard. Dat kijkt zelf of het al tijd is."""
        if not self.opties["aan"]:
            return None
        nu = dt_util.now()
        namen = self.bewoners()
        werk = {namen[u]: d for u, d in self.opties["werk"].items() if u in namen}
        return {
            "van": self.opties["van"][:5],
            "tot": self.opties["tot"][:5],
            "werk": wie_werkt(nu.date(), werk),
            "glad": self.meer.glad_reden(nu),
        }

    @callback
    def _tik(self, _: datetime) -> None:
        if (stand := self.stand()) != self._laatst:
            self._laatst = stand
            async_dispatcher_send(self.hass, SIGNAL_MEER)
