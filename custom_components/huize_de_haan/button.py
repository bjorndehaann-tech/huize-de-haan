"""Knoppen Ik kom thuis, handig voor een widget of de actieknop."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import HaanConfigEntry


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HaanConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Voor elke tijd een knop."""
    async_add_entities([IkBenOnderweg(entry), AutoStaatHier(entry), KnipperTest(entry), *(IkKomThuis(entry, m) for m in (15, 30, 45))])


class IkKomThuis(ButtonEntity):
    """Wie drukt, komt thuis."""

    _attr_has_entity_name = True

    def __init__(self, entry: HaanConfigEntry, minuten: int) -> None:
        """Koppel aan het apparaat Huize de Haan."""
        self._thuis = entry.runtime_data.thuis
        self._minuten = minuten
        self._attr_translation_key = f"ik_kom_thuis_{minuten}"
        self._attr_unique_id = f"{entry.unique_id}_ik_kom_thuis_{minuten}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    async def async_press(self) -> None:
        """Stuur het bericht namens wie er drukt."""
        await self._thuis.async_kom_thuis(
            self._context.user_id if self._context else None, self._minuten
        )


class IkBenOnderweg(ButtonEntity):
    """Wie drukt, rijdt nu naar huis. De reistijd wordt opgezocht."""

    _attr_has_entity_name = True
    _attr_translation_key = "ik_ben_onderweg"

    def __init__(self, entry: HaanConfigEntry) -> None:
        """Koppel aan het apparaat Huize de Haan."""
        self._thuis = entry.runtime_data.thuis
        self._attr_unique_id = f"{entry.unique_id}_ik_ben_onderweg"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    async def async_press(self) -> None:
        """Stuur het bericht namens wie er drukt."""
        await self._thuis.reis.async_vertrek(self._context.user_id if self._context else None)


class AutoStaatHier(ButtonEntity):
    """Bewaart waar de telefoon nu is, als plek van de auto."""

    _attr_has_entity_name = True
    _attr_translation_key = "auto_staat_hier"

    def __init__(self, entry: HaanConfigEntry) -> None:
        """Koppel aan het apparaat Huize de Haan."""
        self._parkeren = entry.runtime_data.parkeren
        self._attr_unique_id = f"{entry.unique_id}_auto_staat_hier"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    async def async_press(self) -> None:
        """Bewaar de plek van wie er drukt."""
        await self._parkeren.async_hier(self._context.user_id if self._context else None)


class KnipperTest(ButtonEntity):
    """Laat de lampen kort knipperen, zoals met oud en nieuw."""

    _attr_has_entity_name = True
    _attr_translation_key = "knipper_test"

    def __init__(self, entry: HaanConfigEntry) -> None:
        """Koppel aan het apparaat Huize de Haan."""
        self._jaarwisseling = entry.runtime_data.jaarwisseling
        self._attr_unique_id = f"{entry.unique_id}_knipper_test"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    async def async_press(self) -> None:
        """Vier keer aan en uit."""
        self._jaarwisseling.knipper(proef=True)
