"""Inloggen via het scherm van Home Assistant."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
import zipfile

import voluptuous as vol

from homeassistant.components.file_upload import process_uploaded_file
from homeassistant.config_entries import (
    SOURCE_REAUTH,
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    FileSelector,
    FileSelectorConfig,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import HaanApi, HaanAuthError, HaanError
from .const import CONF_REFRESH_TOKEN, DOMAIN
from .scherm import bestanden_map, pak_uit

SCHEMA = vol.Schema(
    {
        vol.Required(CONF_EMAIL): TextSelector(
            TextSelectorConfig(type=TextSelectorType.EMAIL, autocomplete="username")
        ),
        vol.Required(CONF_PASSWORD): TextSelector(
            TextSelectorConfig(
                type=TextSelectorType.PASSWORD, autocomplete="current-password"
            )
        ),
    }
)


class HaanConfigFlow(ConfigFlow, domain=DOMAIN):
    """Vraagt e-mailadres en wachtwoord van de app."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> HaanOptionsFlow:
        """Achter het tandwiel: eigen bestanden voor het dashboard."""
        return HaanOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Log in en bewaar alleen de sleutel, niet het wachtwoord."""
        errors: dict[str, str] = {}
        if user_input is not None:
            api = HaanApi(async_get_clientsession(self.hass))
            try:
                await api.login(user_input[CONF_EMAIL].strip(), user_input[CONF_PASSWORD])
                await api.members()
            except HaanAuthError:
                errors["base"] = "invalid_auth"
            except HaanError:
                errors["base"] = "cannot_connect"
            else:
                data = {CONF_REFRESH_TOKEN: api.refresh_token}
                await self.async_set_unique_id(api.uid)
                if self.source == SOURCE_REAUTH:
                    self._abort_if_unique_id_mismatch(reason="wrong_account")
                    return self.async_update_reload_and_abort(
                        self._get_reauth_entry(), data=data
                    )
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title="Huize de Haan", data=data)
        return self.async_show_form(step_id="user", data_schema=SCHEMA, errors=errors)

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """Opnieuw inloggen als de sleutel niet meer werkt."""
        return await self.async_step_user()


def _verwerk(hass: HomeAssistant, file_id: str) -> None:
    with process_uploaded_file(hass, file_id) as pad:
        pak_uit(pad, bestanden_map(hass))


class HaanOptionsFlow(OptionsFlow):
    """Voegt huisplaatjes, recepten en instellingen toe."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Vraag om het zipbestand en herstart daarna de koppeling."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                await self.hass.async_add_executor_job(
                    _verwerk, self.hass, user_input["bestand"]
                )
            except (ValueError, KeyError, OSError, zipfile.BadZipFile):
                errors["base"] = "invalid_file"
            else:
                self.hass.config_entries.async_schedule_reload(self.config_entry.entry_id)
                return self.async_create_entry(data=dict(self.config_entry.options))
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {vol.Required("bestand"): FileSelector(FileSelectorConfig(accept=".zip"))}
            ),
            errors=errors,
        )
