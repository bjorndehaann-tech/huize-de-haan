"""Huize de Haan: klusjes, boodschappen en het dashboard Ons huis."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import HaanApi
from .const import CONF_REFRESH_TOKEN
from .coordinator import HaanConfigEntry, HaanCoordinator
from .prijzen import PrijsCoordinator
from .scherm import async_start, async_stop

PLATFORMS = [Platform.SENSOR, Platform.TODO]


async def async_setup_entry(hass: HomeAssistant, entry: HaanConfigEntry) -> bool:
    """Start de koppeling."""
    api = HaanApi(async_get_clientsession(hass), entry.data[CONF_REFRESH_TOKEN])
    coordinator = HaanCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()
    coordinator.wekkers = await async_start(hass)
    coordinator.prijzen = PrijsCoordinator(hass, entry)
    await coordinator.prijzen.async_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: HaanConfigEntry) -> bool:
    """Stop de koppeling."""
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        async_stop(hass, entry.runtime_data.wekkers)
    return ok
