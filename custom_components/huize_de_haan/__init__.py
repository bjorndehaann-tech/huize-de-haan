"""Huize de Haan: klusjes, boodschappen en het dashboard Ons huis."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import HaanApi
from .const import CONF_REFRESH_TOKEN
from .coordinator import HaanConfigEntry, HaanCoordinator
from .avond import Avond
from .dag import Dag
from .fotos import async_start_fotos
from .huis import Huis
from .jaarwisseling import Jaarwisseling
from .meer import Meer
from .nest import SIGNAL_NEST, async_gebruiker, async_start_nest
from .parkeren import Parkeren
from .prijzen import PrijsCoordinator
from .scherm import async_start, async_stop
from .reis import Reis
from .seintjes import Seintjes
from .siri import Siri
from .thuis import Thuis

PLATFORMS = [Platform.BUTTON, Platform.SENSOR, Platform.SWITCH, Platform.TODO]


async def async_setup_entry(hass: HomeAssistant, entry: HaanConfigEntry) -> bool:
    """Start de koppeling."""
    api = HaanApi(async_get_clientsession(hass), entry.data[CONF_REFRESH_TOKEN])
    coordinator = HaanCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()
    coordinator.wekkers = await async_start(hass)
    coordinator.prijzen = PrijsCoordinator(hass, entry)
    await coordinator.prijzen.async_refresh()
    coordinator.nest = await async_start_nest(hass, entry.options.get("scherm"))
    async_start_fotos(hass)
    coordinator.seintjes = Seintjes(hass, coordinator.prijzen, entry.options.get("seintjes", {}))
    await coordinator.seintjes.async_start()
    coordinator.thuis = Thuis(hass, entry.options.get("weg", {}))
    await coordinator.thuis.async_start()
    coordinator.meer = Meer(hass, coordinator.thuis, dict(entry.options))
    coordinator.thuis.reis = Reis(
        hass, coordinator.thuis, coordinator.meer, entry.options.get("reis", {})
    )
    coordinator.reis = coordinator.thuis.reis
    await coordinator.meer.async_start()
    coordinator.reis.start()
    coordinator.parkeren = Parkeren(hass, coordinator.thuis, coordinator.meer)
    coordinator.meer.parkeren = coordinator.parkeren
    await coordinator.parkeren.async_start()
    coordinator.huis = Huis(hass, coordinator, entry.options.get("huis", {}))
    coordinator.jaarwisseling = Jaarwisseling(
        hass, coordinator.thuis, coordinator.meer, coordinator.huis
    )
    coordinator.meer.jaarwisseling = coordinator.jaarwisseling
    await coordinator.huis.async_start()
    await coordinator.jaarwisseling.async_start()
    coordinator.dag = Dag(
        hass, coordinator.thuis, coordinator.meer, entry.options.get("dag", {})
    )
    coordinator.meer.dag = coordinator.dag
    coordinator.dag.start()
    coordinator.siri = Siri(hass, coordinator.thuis, coordinator.meer)
    coordinator.siri.start()
    coordinator.avond = Avond(
        hass, coordinator.thuis, coordinator.meer, entry.options.get("avond", {})
    )
    coordinator.meer.avond = coordinator.avond
    coordinator.avond.start()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: HaanConfigEntry) -> bool:
    """Stop de koppeling."""
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        async_stop(hass, entry.runtime_data.wekkers)
        entry.runtime_data.seintjes.stop()
        entry.runtime_data.thuis.stop()
        entry.runtime_data.meer.stop()
        entry.runtime_data.reis.stop()
        entry.runtime_data.parkeren.stop()
        entry.runtime_data.jaarwisseling.stop()
        entry.runtime_data.dag.stop()
        entry.runtime_data.siri.stop()
        entry.runtime_data.avond.stop()
        await entry.runtime_data.huis.async_einde()
        if (nest := entry.runtime_data.nest) is not None:
            hass.data.pop(SIGNAL_NEST, None)
            await nest.async_einde()
    return ok


async def async_remove_entry(hass: HomeAssistant, entry: HaanConfigEntry) -> None:
    """Haal de gebruiker van het scherm weg."""
    if (user := await async_gebruiker(hass, maken=False)) is not None:
        await hass.auth.async_remove_user(user)
