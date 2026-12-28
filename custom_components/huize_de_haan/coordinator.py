"""Haalt de lijsten op een vast ritme op."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import HaanApi, HaanAuthError, HaanError
from .const import DOMAIN, SCAN_INTERVAL
from .nest import NestScherm
from .prijzen import PrijsCoordinator
from .scherm import Wekkers
from .seintjes import Seintjes
from .thuis import Thuis

_LOGGER = logging.getLogger(__name__)

type HaanConfigEntry = ConfigEntry[HaanCoordinator]


@dataclass
class HaanData:
    """De laatste stand."""

    tasks: list[dict[str, Any]]
    groceries: list[dict[str, Any]]


class HaanCoordinator(DataUpdateCoordinator[HaanData]):
    """Houdt klusjes en boodschappen bij."""

    config_entry: HaanConfigEntry
    wekkers: Wekkers
    prijzen: PrijsCoordinator
    nest: NestScherm | None
    seintjes: Seintjes
    thuis: Thuis

    def __init__(self, hass: HomeAssistant, entry: HaanConfigEntry, api: HaanApi) -> None:
        """Stel het ritme in."""
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=SCAN_INTERVAL
        )
        self.api = api
        self.members: dict[str, str] = {}

    async def _async_update_data(self) -> HaanData:
        try:
            if not self.members:
                self.members = await self.api.members()
            return HaanData(await self.api.open_tasks(), await self.api.groceries())
        except HaanAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except HaanError as err:
            raise UpdateFailed(str(err)) from err
