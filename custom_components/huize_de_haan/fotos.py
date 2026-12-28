"""Familiefoto's voor de tv, uit het Immich-album met 'keuken' in de naam.

De tv kan niet inloggen. Daarom heeft de pagina een eigen, geheim adres. Met dat
adres zijn alleen de foto's uit dit album te zien en verder niets.
"""

from __future__ import annotations

import json
import logging
import secrets
import time
from typing import Any

from aiohttp import web

from homeassistant.components import network
from homeassistant.components.http import KEY_HASS, HomeAssistantView
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.loader import async_get_integration

from .const import DOMAIN
from .scherm import STATIC_URL, bestanden_map, lees_instellingen

_LOGGER = logging.getLogger(__name__)

FOTOS_CODE = "fotos_code"
IMMICH = "immich"
VERS = 120


async def _kinderen(hass: HomeAssistant, pad: str) -> list[Any]:
    from homeassistant.components.media_source import async_browse_media

    vraag = f"media-source://{IMMICH}" + (f"/{pad}" if pad else "")
    try:
        return list((await async_browse_media(hass, vraag)).children or [])
    except HomeAssistantError as err:
        _LOGGER.debug("Immich geeft niets voor %s: %s", pad, err)
        return []


async def async_fotos(hass: HomeAssistant) -> dict[str, str]:
    """De foto's met het account waar ze bij horen. Even onthouden scheelt werk."""
    sleutel = f"{DOMAIN}_fotos"
    tijd, fotos = hass.data.get(sleutel, (0.0, {}))
    if fotos and time.monotonic() - tijd < VERS:
        return fotos
    fotos = {}
    for entry in hass.config_entries.async_loaded_entries(IMMICH):
        account = entry.unique_id
        lijst: list[Any] = []
        for album in await _kinderen(hass, f"{account}|albums"):
            if "keuken" in (album.title or "").lower():
                lijst += await _kinderen(hass, album.identifier)
        if not lijst:
            lijst = await _kinderen(hass, f"{account}|favorites|favorites")
        for foto in lijst:
            delen = (foto.identifier or "").split("|")
            if len(delen) > 5 and delen[5].startswith("image/"):
                fotos[delen[3]] = account
    hass.data[sleutel] = (time.monotonic(), fotos)
    return fotos


async def async_link(hass: HomeAssistant, entry: ConfigEntry) -> str:
    """Het adres voor de tv. De eerste keer wordt het bedacht en bewaard."""
    code = entry.options.get(FOTOS_CODE)
    if not code:
        code = secrets.token_hex(8)
        hass.config_entries.async_update_entry(
            entry, options={**entry.options, FOTOS_CODE: code}
        )
    ip = await network.async_get_source_ip(hass)
    api = hass.config.api
    schema = "https" if api and api.use_ssl else "http"
    poort = api.port if api else 8123
    achter = "" if poort == (443 if schema == "https" else 80) else f":{poort}"
    return f"{schema}://{ip}{achter}/api/{DOMAIN}/fotos/{code}"


def _controleer(hass: HomeAssistant, code: str) -> None:
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        goed = entry.options.get(FOTOS_CODE)
        if goed and secrets.compare_digest(goed.encode(), code.encode()):
            return
    raise web.HTTPNotFound


class FotosView(HomeAssistantView):
    """De pagina voor de tv."""

    url = f"/api/{DOMAIN}/fotos/{{code}}"
    name = f"api:{DOMAIN}:fotos"
    requires_auth = False

    async def get(self, request: web.Request, code: str) -> web.Response:
        """Geef de pagina."""
        hass = request.app[KEY_HASS]
        _controleer(hass, code)
        versie = str((await async_get_integration(hass, DOMAIN)).version)
        basis = json.dumps(f"/api/{DOMAIN}/fotos/{code}").replace("<", "\\u003c")
        return web.Response(
            text=(
                '<!doctype html><html lang="nl"><head><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                "<title>Foto's</title></head><body>"
                f"<script>window.FOTOS={basis}</script>"
                f'<script src="{STATIC_URL}/fotos.js?v={versie}"></script></body></html>'
            ),
            content_type="text/html",
            headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"},
        )


class FotosLijstView(HomeAssistantView):
    """Welke foto's er zijn, en hoe warm het buiten is."""

    url = f"/api/{DOMAIN}/fotos/{{code}}/lijst"
    name = f"api:{DOMAIN}:fotos_lijst"
    requires_auth = False

    async def get(self, request: web.Request, code: str) -> web.Response:
        """Geef de lijst."""
        hass = request.app[KEY_HASS]
        _controleer(hass, code)
        instellingen = await hass.async_add_executor_job(
            lees_instellingen, bestanden_map(hass)
        )
        weer = hass.states.get((instellingen or {}).get("weer") or "sensor.geen")
        return self.json(
            {
                "fotos": list(await async_fotos(hass)),
                "immich": bool(hass.config_entries.async_loaded_entries(IMMICH)),
                "buiten": weer.attributes.get("temperature") if weer else None,
            }
        )


class FotoView(HomeAssistantView):
    """Eén foto, en alleen als hij in het album zit."""

    url = f"/api/{DOMAIN}/fotos/{{code}}/foto/{{foto}}"
    name = f"api:{DOMAIN}:foto"
    requires_auth = False

    async def get(self, request: web.Request, code: str, foto: str) -> web.Response:
        """Haal de foto op bij Immich."""
        hass = request.app[KEY_HASS]
        _controleer(hass, code)
        account = (await async_fotos(hass)).get(foto)
        entry = next(
            (
                e
                for e in hass.config_entries.async_loaded_entries(IMMICH)
                if account and e.unique_id == account
            ),
            None,
        )
        if entry is None:
            raise web.HTTPNotFound
        try:
            beeld = await entry.runtime_data.api.assets.async_view_asset(
                foto, "preview", edited=True
            )
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Foto ophalen lukt niet: %s", err)
            raise web.HTTPNotFound from err
        return web.Response(
            body=beeld,
            content_type="image/jpeg",
            headers={"Cache-Control": "private, max-age=3600"},
        )


def async_start_fotos(hass: HomeAssistant) -> None:
    """Maak de pagina's één keer klaar."""
    if hass.data.get(f"{DOMAIN}_fotos_http"):
        return
    hass.data[f"{DOMAIN}_fotos_http"] = True
    for view in (FotosView, FotosLijstView, FotoView):
        hass.http.register_view(view())
