"""Haalt de lijsten op een vast ritme op."""

from __future__ import annotations

from dataclasses import dataclass
import logging
import time
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import HaanApi, HaanAuthError, HaanError
from .const import DOMAIN, SCAN_INTERVAL
from .huis import Huis
from .meer import Meer
from .nest import NestScherm
from .prijzen import PrijsCoordinator
from .reis import Reis
from .scherm import Wekkers
from .seintjes import Seintjes
from .thuis import Thuis

_LOGGER = logging.getLogger(__name__)

type HaanConfigEntry = ConfigEntry[HaanCoordinator]


def _now() -> int:
    return int(time.time() * 1000)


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
    meer: Meer
    huis: Huis
    reis: Reis

    def __init__(self, hass: HomeAssistant, entry: HaanConfigEntry, api: HaanApi) -> None:
        """Stel het ritme in."""
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=SCAN_INTERVAL
        )
        self.api = api
        self.members: dict[str, str] = {}

    def lid(self, user_id: str | None) -> str | None:
        """Het gezinslid dat bij dit account van Home Assistant hoort, op naam."""
        naam = (self.thuis.naam(user_id) or "").strip().lower()
        return next((u for u, n in self.members.items() if naam and n.strip().lower() == naam), None)

    async def async_klusje(
        self, titel: str, voor: str, user_id: str | None, tablet: bool, stil: bool = False
    ) -> None:
        """Nieuw klusje vanaf het dashboard, met een bericht zoals in de app."""
        voor = voor if voor in self.members else ""
        # Bij een tablet is niet bekend wie er typt.
        wie = None if tablet else self.lid(user_id)
        try:
            await self.api.als_lid(
                lambda f: self.api.add("tasks", f),
                {
                    "title": titel,
                    "note": "",
                    "forWho": voor,
                    "kudos": [],
                    "status": "open",
                    "createdAt": _now(),
                    "createdBy": wie or self.api.uid,
                },
                "createdBy",
            )
        except HaanError as err:
            raise HomeAssistantError(f"Huize de Haan: {err}") from err
        finally:
            await self.async_refresh()
        if stil:
            return
        if voor and voor != wie:
            await self.thuis.async_klusje(f"Klusje voor jou: {titel}", self.members[voor], None)
        elif not voor and wie:
            await self.thuis.async_klusje(f"Nieuw klusje: {titel}", None, user_id)

    async def _async_update_data(self) -> HaanData:
        try:
            if not self.members:
                self.members = await self.api.members()
            return HaanData(await self.api.open_tasks(), await self.api.groceries())
        except HaanAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except HaanError as err:
            raise UpdateFailed(str(err)) from err
