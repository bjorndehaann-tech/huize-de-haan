"""De lopende kookwekkers, zodat elk scherm ze toont."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import HaanConfigEntry
from .scherm import SIGNAL_WEKKERS, Wekkers


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HaanConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Maak de sensor aan."""
    async_add_entities([Kookwekkers(entry, entry.runtime_data.wekkers)])


class Kookwekkers(SensorEntity):
    """Aantal wekkers, met namen en eindtijden."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "kookwekkers"

    def __init__(self, entry: HaanConfigEntry, wekkers: Wekkers) -> None:
        """Koppel aan het apparaat Huize de Haan."""
        self._wekkers = wekkers
        self._attr_unique_id = f"{entry.unique_id}_kookwekkers"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Huize de Haan",
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_added_to_hass(self) -> None:
        """Luister naar wijzigingen."""
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_WEKKERS, self.async_write_ha_state)
        )

    @property
    def native_value(self) -> int:
        """Hoeveel wekkers er zijn."""
        return len(self._wekkers.lijst)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """De wekkers zelf."""
        return {"wekkers": [dict(w) for w in self._wekkers.lijst.values()]}
