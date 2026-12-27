"""Prijzen van ANWB Energie: marktprijs van EnergyZero plus opslag en belasting."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
import logging

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
BTW = 1.21


@dataclass(frozen=True)
class Tarief:
    """Bedragen inclusief btw, per kWh en per m3."""

    vanaf: date
    stroom_opslag: float
    stroom_belasting: float
    gas_opslag: float
    gas_belasting: float
    salderen: bool


# Bronnen, bekeken op 27-12-2026: anwb.nl/energie/hoe-werkt-anwb-energie (opslag, met
# teruglevering) en de energiebelasting uit het Belastingplan 2027 (aangenomen 15-12-2026).
TARIEVEN = (
    Tarief(date(2027, 1, 1), 0.017, 0.1065, 0.0768, 0.7457, False),
    Tarief(date(2026, 1, 1), 0.018, 0.1108, 0.0768, 0.7268, True),
)


def tarief(moment: datetime) -> Tarief:
    """Het tarief dat op dit moment geldt."""
    dag = dt_util.as_local(moment).date()
    return next((t for t in TARIEVEN if dag >= t.vanaf), TARIEVEN[-1])


@dataclass
class Prijzen:
    """Marktprijzen inclusief btw, met het begin van elke periode."""

    stroom: dict[datetime, float] = field(default_factory=dict)
    gas: dict[datetime, float] = field(default_factory=dict)

    def markt(self, reeks: dict[datetime, float]) -> float | None:
        """De marktprijs van nu."""
        nu = dt_util.utcnow()
        begin = max((s for s in reeks if s <= nu), default=None)
        return None if begin is None or nu - begin >= timedelta(hours=24) else reeks[begin]

    def stroom_nu(self) -> float | None:
        """Wat een kWh nu kost."""
        uur = dt_util.utcnow().replace(minute=0, second=0, microsecond=0)
        return None if uur not in self.stroom else alles_in(uur, self.stroom[uur])

    def terug_nu(self) -> float | None:
        """Wat een teruggeleverde kWh nu waard is."""
        uur = dt_util.utcnow().replace(minute=0, second=0, microsecond=0)
        if uur not in self.stroom:
            return None
        if tarief(uur).salderen:
            return alles_in(uur, self.stroom[uur])
        # Vanaf 2027 de kale marktprijs. Voorzichtig gerekend, dus zonder btw.
        return self.stroom[uur] / BTW

    def gas_nu(self) -> float | None:
        """Wat een m3 gas nu kost."""
        if (markt := self.markt(self.gas)) is None:
            return None
        t = tarief(dt_util.utcnow())
        return markt + t.gas_opslag + t.gas_belasting


def alles_in(uur: datetime, markt: float) -> float:
    """Marktprijs plus opslag en energiebelasting."""
    t = tarief(uur)
    return markt + t.stroom_opslag + t.stroom_belasting


class PrijsCoordinator(DataUpdateCoordinator[Prijzen]):
    """Haalt de prijzen op via de EnergyZero-koppeling van Home Assistant."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Kijk elke vijf minuten; ophalen gebeurt alleen als er iets ontbreekt."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_prijzen",
            update_interval=timedelta(minutes=5),
        )
        self.data = Prijzen()

    async def _dag(self, soort: str, bron: str, dag: date) -> dict[datetime, float]:
        data = {"config_entry": bron, "incl_vat": True}
        data |= {"start": dag.isoformat(), "end": dag.isoformat()}
        try:
            antwoord = await self.hass.services.async_call(
                "energyzero", soort, data, blocking=True, return_response=True
            )
        except HomeAssistantError as err:
            _LOGGER.debug("Nog geen prijzen voor %s: %s", dag, err)
            return {}
        return {
            dt_util.as_utc(datetime.fromisoformat(p["start"])): float(p["price"])
            for p in antwoord["prices"]
            if p["price"] is not None
        }

    async def _async_update_data(self) -> Prijzen:
        begin = dt_util.start_of_local_day()
        oud = self.data
        nieuw = Prijzen(
            {s: p for s, p in oud.stroom.items() if s >= begin},
            {s: p for s, p in oud.gas.items() if s >= begin - timedelta(days=1)},
        )
        bron = next(
            (
                e.entry_id
                for e in self.hass.config_entries.async_entries("energyzero")
                if e.state is ConfigEntryState.LOADED
            ),
            None,
        )
        if bron is None:
            return nieuw
        nu = dt_util.now()
        for plus in (0, 1):
            dag = nu.date() + timedelta(days=plus)
            if any(dt_util.as_local(s).date() == dag for s in nieuw.stroom):
                continue
            # De prijzen van morgen komen 's middags; niet eerder vragen.
            if plus == 0 or nu.hour >= 13:
                nieuw.stroom |= await self._dag("get_energy_prices", bron, dag)
        if not any(s <= dt_util.utcnow() < s + timedelta(hours=1) for s in nieuw.gas):
            nieuw.gas |= await self._dag("get_gas_prices", bron, nu.date())
        return nieuw
