"""Kookwekkers en de prijzen van ANWB Energie."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import HaanConfigEntry
from .huis import SIGNAL_SERVER, Huis
from .meer import SIGNAL_MEER, Meer
from .prijzen import PrijsCoordinator, Prijzen, alles_in
from .scherm import SIGNAL_WEKKERS, Wekkers
from .seintjes import SIGNAL_SEINTJE, Seintjes
from .thuis import ANTWOORDEN, SIGNAL_THUIS, Thuis


@dataclass(frozen=True, kw_only=True)
class PrijsSoort(SensorEntityDescription):
    """Een prijs en hoe je hem berekent."""

    waarde: Callable[[Prijzen], float | None]


PRIJZEN = (
    PrijsSoort(
        key="stroomprijs",
        native_unit_of_measurement="€/kWh",
        waarde=lambda p: p.stroom_nu(),
    ),
    PrijsSoort(
        key="terugleverprijs",
        native_unit_of_measurement="€/kWh",
        waarde=lambda p: p.terug_nu(),
    ),
    PrijsSoort(
        key="gasprijs",
        native_unit_of_measurement="€/m³",
        waarde=lambda p: p.gas_nu(),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HaanConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Maak de sensoren aan."""
    data = entry.runtime_data
    async_add_entities(
        [
            Kookwekkers(entry, data.wekkers),
            Seintje(entry, data.seintjes),
            Onderweg(entry, data.thuis),
            Aftellen(entry, data.meer),
            Server(entry, data.huis),
            *(Prijs(entry, data.prijzen, soort) for soort in PRIJZEN),
        ]
    )

    async def heel_uur(_: Any) -> None:
        await data.prijzen.async_refresh()

    entry.async_on_unload(async_track_time_change(hass, heel_uur, minute=0, second=1))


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


class Seintje(SensorEntity):
    """Wat er nu over stroom te melden is, voor het dashboard."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "seintje"
    _unrecorded_attributes = frozenset({"tekst"})

    def __init__(self, entry: HaanConfigEntry, seintjes: Seintjes) -> None:
        """Koppel aan het apparaat Huize de Haan."""
        self._seintjes = seintjes
        self._attr_unique_id = f"{entry.unique_id}_seintje"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    async def async_added_to_hass(self) -> None:
        """Luister naar wijzigingen."""
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_SEINTJE, self.async_write_ha_state)
        )

    @property
    def native_value(self) -> str:
        """De titel, of niets te melden."""
        return (self._seintjes.scherm or {}).get("titel", "Niets te melden")

    @property
    def extra_state_attributes(self) -> dict[str, str]:
        """De soort en de tekst."""
        nu = self._seintjes.scherm or {}
        return {"soort": nu.get("soort", ""), "tekst": nu.get("tekst", "")}


class Onderweg(SensorEntity):
    """Wie er onderweg naar huis is, voor het dashboard."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "onderweg"
    _unrecorded_attributes = frozenset({"rit"})

    def __init__(self, entry: HaanConfigEntry, thuis: Thuis) -> None:
        """Koppel aan het apparaat Huize de Haan."""
        self._thuis = thuis
        self._attr_unique_id = f"{entry.unique_id}_onderweg"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    async def async_added_to_hass(self) -> None:
        """Luister naar wijzigingen."""
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_THUIS, self.async_write_ha_state)
        )

    @property
    def native_value(self) -> str:
        """De namen, of niemand."""
        return ", ".join(o["naam"] for o in self._thuis.onderweg.values()) or "Niemand"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Met de aankomsttijd."""
        return {
            "onderweg": [
                {"wie": u, "naam": o["naam"], "aankomst": o["aankomst"].isoformat()}
                for u, o in self._thuis.onderweg.items()
            ],
            "antwoorden": list(ANTWOORDEN),
            "rit": self._thuis.reis.kaartje(),
        }


class Aftellen(SensorEntity):
    """Waar jullie naar uitkijken, en wat het tabblad Meer verder nodig heeft."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "aftellen"

    def __init__(self, entry: HaanConfigEntry, meer: Meer) -> None:
        """Koppel aan het apparaat Huize de Haan."""
        self._meer = meer
        self._attr_unique_id = f"{entry.unique_id}_aftellen"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    async def async_added_to_hass(self) -> None:
        """Luister naar wijzigingen."""
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_MEER, self.async_write_ha_state)
        )

    @property
    def native_value(self) -> str:
        """Het eerste waar jullie naar uitkijken."""
        return self._meer.aftellen[0]["naam"] if self._meer.aftellen else "Niets"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Voor het dashboard. Het wachtwoord van de wifi staat hier niet bij."""
        return {
            "aftellen": list(self._meer.aftellen),
            "telefoons": self._meer.telefoons(),
            "zoekt": self._meer.zoekt,
            "wifi": bool(self._meer.wifi.get("naam")),
            "regen": self._meer.regen,
            "regen_bekend": self._meer.regen_bekend,
            "oudnieuw": bool(self._meer.jaarwisseling and self._meer.jaarwisseling.aan),
            "auto": self._meer.parkeren.plek if self._meer.parkeren else None,
            "licht": self._meer.avond.licht() if self._meer.avond else {},
            "muziek": self._meer.avond.opties["muziek"] if self._meer.avond else 10,
            "vandaag": self._meer.dag.stand() if self._meer.dag else None,
        }


class Server(SensorEntity):
    """Hoe warm de processor van de server is."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "server"
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS

    def __init__(self, entry: HaanConfigEntry, huis: Huis) -> None:
        """Koppel aan het apparaat Huize de Haan."""
        self._huis = huis
        self._attr_unique_id = f"{entry.unique_id}_server"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    async def async_added_to_hass(self) -> None:
        """Luister naar metingen."""
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_SERVER, self.async_write_ha_state)
        )

    @property
    def native_value(self) -> int | None:
        """De laatste meting."""
        return self._huis.warmte


class Prijs(CoordinatorEntity[PrijsCoordinator], SensorEntity):
    """Prijs inclusief opslag, energiebelasting en btw."""

    entity_description: PrijsSoort
    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 3
    _unrecorded_attributes = frozenset({"uren"})

    def __init__(
        self, entry: HaanConfigEntry, coordinator: PrijsCoordinator, soort: PrijsSoort
    ) -> None:
        """Koppel aan het apparaat Huize de Haan."""
        super().__init__(coordinator)
        self.entity_description = soort
        self._attr_translation_key = soort.key
        self._attr_unique_id = f"{entry.unique_id}_{soort.key}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    @property
    def available(self) -> bool:
        """Beschikbaar als er een prijs voor nu is."""
        return self.native_value is not None

    @property
    def native_value(self) -> float | None:
        """De prijs van nu."""
        prijs = self.entity_description.waarde(self.coordinator.data)
        return None if prijs is None else round(prijs, 5)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Alle bekende uren van vandaag en morgen, voor de grafiek."""
        if self.entity_description.key != "stroomprijs":
            return None
        stroom = self.coordinator.data.stroom
        return {
            "uren": [[s.isoformat(), round(alles_in(s, stroom[s]), 4)] for s in sorted(stroom)]
        }
