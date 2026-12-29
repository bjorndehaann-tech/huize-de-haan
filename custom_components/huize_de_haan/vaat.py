"""De vaatwasser starten: nu, later of op het goedkoopste moment. Via Home Connect."""

from __future__ import annotations

from datetime import datetime, time, timedelta
import logging
from statistics import mean
from typing import Any

from homeassistant.const import STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util

from .prijzen import PrijsCoordinator, alles_in

_LOGGER = logging.getLogger(__name__)
KOPPELING = "home_connect"
GEKOZEN = "BSH.Common.Root.SelectedProgram"
OP_AFSTAND = "BSH.Common.Status.RemoteControlStartAllowed"
STOPPEN = "StopProgram"
WACHT = "BSH.Common.Option.StartInRelative"
UITSTEL = "b_s_h_common_option_start_in_relative"
VRIJ = ("inactive", "ready", "finished")
DUUR = 4
MAX_UITSTEL = timedelta(hours=23, minutes=30)


def goedkoopst(
    stroom: dict[datetime, float], nu: datetime
) -> tuple[datetime, float, float] | None:
    """Het beste begin, de prijs dan en de prijs bij nu starten.

    Vanaf vijf uur 's middags is hij voor zeven uur de volgende ochtend klaar.
    """
    uur = dt_util.as_utc(nu).replace(minute=0, second=0, microsecond=0)
    lokaal = dt_util.as_local(nu)
    if lokaal.hour >= 17 or lokaal.hour < 3:
        dag = lokaal.date() + timedelta(days=1 if lokaal.hour >= 17 else 0)
        klaar = dt_util.as_utc(datetime.combine(dag, time(7), lokaal.tzinfo))
    else:
        klaar = uur + timedelta(hours=12)

    def prijs(begin: datetime) -> float | None:
        uren = [begin + timedelta(hours=i) for i in range(DUUR)]
        if any(u not in stroom for u in uren):
            return None
        return mean(alles_in(u, stroom[u]) for u in uren)

    if (direct := prijs(uur)) is None:
        return None
    beste, laagst = uur, direct
    begin = uur + timedelta(hours=1)
    while begin + timedelta(hours=DUUR) <= klaar:
        p = prijs(begin)
        # Alleen wachten als het echt iets scheelt.
        if p is not None and p < laagst - 0.002:
            beste, laagst = begin, p
        begin += timedelta(hours=1)
    return beste, laagst, direct


class Vaatwasser:
    """Vindt de vaatwasser bij Home Connect en stuurt hem aan."""

    def __init__(
        self, hass: HomeAssistant, prijzen: PrijsCoordinator, status: str | None
    ) -> None:
        """Onthoud welke sensor bij de vaatwasser hoort."""
        self.hass = hass
        self.prijzen = prijzen
        self.status = status

    def _deel(self, sleutel: str) -> er.RegistryEntry | None:
        reg = er.async_get(self.hass)
        eigen = reg.async_get(self.status) if self.status else None
        if eigen is None or eigen.device_id is None or eigen.platform != KOPPELING:
            return None
        return next(
            (
                e
                for e in er.async_entries_for_device(reg, eigen.device_id)
                if e.platform == KOPPELING and e.unique_id.endswith(f"-{sleutel}")
            ),
            None,
        )

    def _staat(self, sleutel: str) -> Any:
        deel = self._deel(sleutel)
        return self.hass.states.get(deel.entity_id) if deel else None

    async def info(self) -> dict[str, Any]:
        """Alles wat het scherm nodig heeft."""
        gekozen = self._staat(GEKOZEN)
        afstand = self._staat(OP_AFSTAND)
        status = self.hass.states.get(self.status) if self.status else None
        namen = await async_get_translations(
            self.hass, self.hass.config.language, "entity", [KOPPELING]
        )
        basis = f"component.{KOPPELING}.entity.select.selected_program.state."
        nu = dt_util.utcnow()
        start = None
        if status and status.state == "delayedstart" and (wacht := self._staat(WACHT)):
            try:
                start = wacht.last_updated + timedelta(seconds=float(wacht.state))
            except ValueError:
                start = None
        beste = goedkoopst(self.prijzen.data.stroom, nu)
        return {
            "status": status.state if status else None,
            "start": start.isoformat() if start else None,
            "programmas": [
                {"id": p, "naam": namen.get(basis + p, p).replace("ºC", " °C")}
                for p in (gekozen.attributes.get("options") or [] if gekozen else [])
            ],
            "gekozen": gekozen.state if gekozen else None,
            # Zonder deze sensor weten we het niet. Dan zegt de vaatwasser het zelf wel.
            "op_afstand": None if afstand is None else afstand.state == STATE_ON,
            "goedkoop": beste
            and {
                "begin": beste[0].isoformat() if beste[0] > nu else None,
                "prijs": beste[1],
                "nu": beste[2],
            },
        }

    async def start(self, programma: str, begin: datetime | None) -> None:
        """Start het programma, eventueel later."""
        deel = self._deel(GEKOZEN)
        if deel is None:
            raise HomeAssistantError("De vaatwasser is niet gevonden bij Home Connect.")
        status = self.hass.states.get(self.status)
        if status is None or status.state not in VRIJ:
            raise HomeAssistantError("De vaatwasser is al bezig of niet bereikbaar.")
        gekozen = self._staat(GEKOZEN)
        if gekozen is None or programma not in (gekozen.attributes.get("options") or []):
            raise HomeAssistantError("Dit programma kent de vaatwasser niet.")
        data: dict[str, Any] = {"device_id": deel.device_id}
        if begin is not None:
            wacht = begin - dt_util.utcnow()
            if wacht > MAX_UITSTEL:
                raise HomeAssistantError("Zo lang van tevoren kan niet.")
            if (minuten := round(wacht.total_seconds() / 60)) > 0:
                data[UITSTEL] = minuten * 60
        if gekozen.state == programma:
            # Zo blijven extra's zoals halve lading staan die op de vaatwasser zelf zijn gekozen.
            try:
                await self.hass.services.async_call(
                    KOPPELING, "start_selected_program", data, blocking=True
                )
                return
            except HomeAssistantError as err:
                _LOGGER.debug("Gekozen programma starten lukt niet: %s", err)
        try:
            await self.hass.services.async_call(
                KOPPELING,
                "set_program_and_options",
                {**data, "affects_to": "active_program", "program": programma},
                blocking=True,
            )
        except HomeAssistantError as err:
            _LOGGER.warning("De vaatwasser start niet: %s", err)
            raise HomeAssistantError(
                "De vaatwasser start niet. Staat hij aan, is de deur dicht "
                "en staat Start op afstand aan?"
            ) from err

    async def stop(self) -> None:
        """Stop het programma, of haal de uitgestelde start weg."""
        if (knop := self._deel(STOPPEN)) is None:
            raise HomeAssistantError("Stoppen kan alleen op de vaatwasser zelf.")
        await self.hass.services.async_call(
            "button", "press", {"entity_id": knop.entity_id}, blocking=True
        )
