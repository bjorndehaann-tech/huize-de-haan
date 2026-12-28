"""Klusjes en boodschappen als lijsten."""

from __future__ import annotations

from collections.abc import Awaitable

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import HaanError
from .const import DOMAIN
from .coordinator import HaanConfigEntry, HaanCoordinator, _now

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HaanConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Maak de twee lijsten aan."""
    async_add_entities([Klusjes(entry.runtime_data), Boodschappen(entry.runtime_data)])


class HaanList(CoordinatorEntity[HaanCoordinator], TodoListEntity):
    """Gedeelde basis van de twee lijsten."""

    _attr_has_entity_name = True
    _key: str

    def __init__(self, coordinator: HaanCoordinator) -> None:
        """Koppel de lijst aan het apparaat Huize de Haan."""
        super().__init__(coordinator)
        entry_id = coordinator.config_entry.entry_id
        self._attr_translation_key = self._key
        self._attr_unique_id = f"{coordinator.config_entry.unique_id}_{self._key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Huize de Haan",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://bjorndehaann-tech.github.io/huize-de-haan/",
        )

    async def _do(self, action: Awaitable[None]) -> None:
        """Voer een wijziging uit en ververs daarna de lijst."""
        try:
            await action
        except HaanError as err:
            raise HomeAssistantError(f"Huize de Haan: {err}") from err
        finally:
            await self.coordinator.async_refresh()


class Klusjes(HaanList):
    """De extra klusjes."""

    _key = "klusjes"
    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
    )

    @property
    def todo_items(self) -> list[TodoItem]:
        """Alle open klusjes."""
        return [
            TodoItem(
                uid=t["id"],
                summary=t.get("title") or "Klusje",
                description=t.get("note") or None,
                status=TodoItemStatus.NEEDS_ACTION,
            )
            for t in self.coordinator.data.tasks
        ]

    @property
    def extra_state_attributes(self) -> dict[str, dict[str, str]]:
        """Wie welk klusje heeft opgepakt, voor op het dashboard."""
        names = self.coordinator.members
        return {
            "opgepakt_door": {
                t["id"]: names.get(t.get("claimedBy") or "") or "Iemand"
                for t in self.coordinator.data.tasks
                if t.get("status") == "claimed"
            },
            "voor": {
                t["id"]: names[t["forWho"]]
                for t in self.coordinator.data.tasks
                if t.get("forWho") in names
            },
            "leden": names,
        }

    async def async_create_todo_item(self, item: TodoItem) -> None:
        """Zet een nieuw klusje op de lijst."""
        api = self.coordinator.api
        await self._do(
            api.add(
                "tasks",
                {
                    "title": item.summary,
                    "note": item.description or "",
                    "forWho": "",
                    "kudos": [],
                    "status": "open",
                    "createdAt": _now(),
                    "createdBy": api.uid,
                },
            )
        )

    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Vink af of pas de tekst aan."""
        api = self.coordinator.api
        fields = {"title": item.summary, "note": item.description or ""}
        if item.status == TodoItemStatus.COMPLETED:
            wie = self.coordinator.lid(self._context.user_id if self._context else None)
            fields |= {"status": "done", "doneBy": wie or api.uid, "doneAt": _now()}
            await self._do(
                api.als_lid(lambda f: api.patch("tasks", item.uid, f), fields, "doneBy")
            )
            return
        await self._do(api.patch("tasks", item.uid, fields))


class Boodschappen(HaanList):
    """De boodschappen. Afvinken haalt ze van de lijst, net als in de app."""

    _key = "boodschappen"
    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
    )

    @property
    def todo_items(self) -> list[TodoItem]:
        """Alles wat nog gehaald moet worden."""
        return [
            TodoItem(
                uid=g["id"],
                summary=g.get("text") or "?",
                status=TodoItemStatus.NEEDS_ACTION,
            )
            for g in self.coordinator.data.groceries
        ]

    async def async_create_todo_item(self, item: TodoItem) -> None:
        """Zet iets op de boodschappenlijst."""
        api = self.coordinator.api
        await self._do(
            api.add(
                "groceries",
                {"text": item.summary, "by": api.uid, "createdAt": _now()},
            )
        )

    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Afvinken verwijdert, anders alleen de tekst aanpassen."""
        api = self.coordinator.api
        if item.status == TodoItemStatus.COMPLETED:
            await self._do(api.delete("groceries", item.uid))
        else:
            await self._do(api.patch("groceries", item.uid, {"text": item.summary}))

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        """Haal boodschappen van de lijst."""

        async def alles() -> None:
            for uid in uids:
                await self.coordinator.api.delete("groceries", uid)

        await self._do(alles())
