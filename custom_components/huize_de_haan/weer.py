"""Temperatuur en zonnestraling per dag, van Open-Meteo (gratis voor thuis, CC BY 4.0)."""

from __future__ import annotations

from datetime import date, timedelta
import logging
from typing import Any

from aiohttp import ClientError, ClientTimeout

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

_LOGGER = logging.getLogger(__name__)
RECENT_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIEF_URL = "https://archive-api.open-meteo.com/v1/archive"
RECENT = timedelta(days=85)


async def _haal(
    hass: HomeAssistant, begin: date, einde: date, vraag: dict[str, Any]
) -> dict[str, Any]:
    """Vraag het op. Leeg als het niet lukt, want het weer is hier altijd een extraatje."""
    vandaag = dt_util.now().date()
    einde = min(einde, vandaag)
    if begin > einde:
        return {}
    try:
        async with async_get_clientsession(hass).get(
            RECENT_URL if begin > vandaag - RECENT else ARCHIEF_URL,
            params={
                # Afgerond, dus ongeveer een kilometer nauwkeurig.
                "latitude": f"{hass.config.latitude:.2f}",
                "longitude": f"{hass.config.longitude:.2f}",
                "timezone": str(dt_util.get_default_time_zone()),
                "start_date": begin.isoformat(),
                "end_date": einde.isoformat(),
                **vraag,
            },
            timeout=ClientTimeout(total=20),
        ) as antwoord:
            antwoord.raise_for_status()
            return await antwoord.json()
    except (ClientError, TimeoutError, ValueError) as err:
        _LOGGER.debug("Weer van eerder ophalen lukt niet: %r", err)
        return {}


async def temperaturen(hass: HomeAssistant, begin: date, einde: date) -> dict[str, float]:
    """De gemiddelde buitentemperatuur per dag."""
    data = (await _haal(hass, begin, einde, {"daily": "temperature_2m_mean"})).get("daily") or {}
    return {
        dag: t
        for dag, t in zip(data.get("time", []), data.get("temperature_2m_mean", []), strict=False)
        if t is not None
    }


async def zonkracht(
    hass: HomeAssistant, begin: date, einde: date, richting: float, helling: float
) -> dict[str, float]:
    """Hoeveel zon er per dag op de panelen viel, in kWh per m2."""
    vraag = {"hourly": "global_tilted_irradiance", "azimuth": richting, "tilt": helling}
    data = (await _haal(hass, begin, einde, vraag)).get("hourly") or {}
    uit: dict[str, float] = {}
    for uur, w in zip(data.get("time", []), data.get("global_tilted_irradiance", []), strict=False):
        if w is not None:
            uit[uur[:10]] = uit.get(uur[:10], 0.0) + w / 1000
    return uit
