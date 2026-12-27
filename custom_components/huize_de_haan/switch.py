"""Schakelaar om het dashboard op het Nest-scherm te zetten."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import STATE_OFF
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import DOMAIN
from .coordinator import HaanConfigEntry
from .nest import SIGNAL_NEST, NestScherm


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HaanConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Alleen als er een scherm gekozen is."""
    if entry.runtime_data.nest is not None:
        async_add_entities([Keukenscherm(entry, entry.runtime_data.nest)])


class Keukenscherm(SwitchEntity, RestoreEntity):
    """Aan is het dashboard, uit is de fotolijst."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "keukenscherm"

    def __init__(self, entry: HaanConfigEntry, nest: NestScherm) -> None:
        """Koppel aan het apparaat Huize de Haan."""
        self._nest = nest
        self._attr_unique_id = f"{entry.unique_id}_keukenscherm"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    async def async_added_to_hass(self) -> None:
        """Ga verder waar we waren. De eerste keer meteen aan."""
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_NEST, self.async_write_ha_state)
        )
        oud = await self.async_get_last_state()
        if oud is None or oud.state != STATE_OFF:
            await self._nest.async_aan(direct=oud is None)

    @property
    def is_on(self) -> bool:
        """Of het dashboard op het scherm hoort te staan."""
        return self._nest.aan

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Hoe het gaat, handig als het niet lukt."""
        n = self._nest
        return {
            "stand": n.stand,
            "scherm": n.scherm["naam"],
            "model": n.scherm["model"],
            "browser": n.browser,
            "fout": n.fout,
        }

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Zet het dashboard erop."""
        await self._nest.async_aan(direct=True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Terug naar de foto's."""
        await self._nest.async_uit()
