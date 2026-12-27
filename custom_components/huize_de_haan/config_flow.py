"""Inloggen via het scherm van Home Assistant."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import SOURCE_REAUTH, ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import HaanApi, HaanAuthError, HaanError
from .const import CONF_REFRESH_TOKEN, DOMAIN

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
