"""Zet het dashboard op een Nest-scherm en houdt het daar.

Het scherm opent via DashCast een eigen, kleine pagina. Die pagina krijgt een
toegangssleutel die een half uur geldig is en vraagt daarna steeds een nieuwe.
De sleutel hoort bij een eigen gebruiker zonder beheerrechten.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import datetime, timedelta
import json
import logging
import secrets
import time
from typing import Any
from uuid import UUID

from aiohttp import web

from homeassistant.auth.const import GROUP_ID_USER
from homeassistant.auth.models import User
from homeassistant.components import network, zeroconf
from homeassistant.components.http import KEY_HASS, KEY_HASS_USER, HomeAssistantView
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.loader import async_get_integration

from .const import DOMAIN
from .scherm import STATIC_URL, bestanden_map, lees_instellingen

_LOGGER = logging.getLogger(__name__)

SIGNAL_NEST = f"{DOMAIN}_nest"
GEBRUIKER = "Huize de Haan scherm"
DASHCAST = "84912283"
RUST_APPS = (None, "E8C28D3C")
RITME = timedelta(seconds=30)
CODE_GELDIG = 180
GEEN_TEKEN = 200
START_TIJD = 100
MAX_WACHTEN = 900


def zoek_schermen(zc: Any, hosts: list[str] | None = None, tijd: float = 5) -> list[dict]:
    """Zoek Google Cast-apparaten in huis."""
    from pychromecast.discovery import CastBrowser, SimpleCastListener

    browser = CastBrowser(SimpleCastListener(), zc, hosts)
    browser.start_discovery()
    try:
        time.sleep(tijd)
        gevonden = list(browser.devices.values())
    finally:
        browser.stop_discovery()
    return [
        {
            "uuid": str(i.uuid),
            "naam": i.friendly_name or i.host,
            "model": i.model_name or "",
            "host": i.host,
            "poort": i.port,
        }
        for i in gevonden
        if i.cast_type == "cast"
    ]


async def async_zoek(hass: HomeAssistant, hosts: list[str] | None = None) -> list[dict]:
    """Zoek zonder Home Assistant op te houden."""
    zc = await zeroconf.async_get_instance(hass)
    return await hass.async_add_executor_job(zoek_schermen, zc, hosts)


async def async_gebruiker(hass: HomeAssistant, maken: bool = True) -> User | None:
    """De eigen gebruiker van het scherm, zonder beheerrechten."""
    for user in await hass.auth.async_get_users():
        if user.system_generated and user.name == GEBRUIKER:
            return user
    if not maken:
        return None
    return await hass.auth.async_create_system_user(GEBRUIKER, group_ids=[GROUP_ID_USER])


class NestScherm:
    """Houdt het dashboard op het gekozen scherm."""

    def __init__(self, hass: HomeAssistant, scherm: dict[str, Any], versie: str) -> None:
        """Begin met alles uit."""
        self.hass = hass
        self.scherm = dict(scherm)
        self.versie = versie
        self.aan = False
        self.stand = "Uit"
        self.browser: str | None = None
        self.fout: str | None = None
        self.keuze = ""
        self._cast: Any = None
        self._codes: dict[str, float] = {}
        self._gezien = 0.0
        self._geladen = 0.0
        self._pogingen = 0
        self._rust = 0
        self._slot = asyncio.Lock()
        self._stop: Callable[[], None] | None = None

    # ---- aan en uit ----
    async def async_aan(self, direct: bool) -> None:
        """Toon het dashboard. Na een herstart eerst kijken of het er nog staat."""
        self.aan = True
        self._pogingen = 0
        self._gezien = 0.0 if direct else time.monotonic()
        self._geladen = 0.0
        self._rust = 1 if direct else 0
        self._zet("Wordt gestart")
        if self._stop is None:
            self._stop = async_track_time_interval(self.hass, self._tik, RITME)
        self.hass.async_create_background_task(self._tik(), f"{DOMAIN} scherm")

    async def async_uit(self) -> None:
        """Haal het dashboard weg, dan komt de fotolijst terug."""
        self.aan = False
        self._zet("Uit")
        self._klaar()
        async with self._slot:
            await self.hass.async_add_executor_job(self._sluit, True)

    async def async_einde(self) -> None:
        """Stop met kijken, maar laat het scherm staan."""
        self.aan = False
        self._klaar()
        async with self._slot:
            await self.hass.async_add_executor_job(self._sluit, False)

    @callback
    def _klaar(self) -> None:
        if self._stop is not None:
            self._stop()
            self._stop = None

    @callback
    def _zet(self, stand: str) -> None:
        if stand != self.stand:
            self.stand = stand
            async_dispatcher_send(self.hass, SIGNAL_NEST)

    # ---- bijhouden ----
    async def _tik(self, _: datetime | None = None) -> None:
        if self._slot.locked():
            return
        async with self._slot:
            if not self.aan:
                return
            try:
                app = await self.hass.async_add_executor_job(self._app)
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug("Scherm niet bereikbaar: %s", err)
                self._zet("Niet bereikbaar")
                await self._zoek_opnieuw()
                return
            nu = time.monotonic()
            self._rust = self._rust + 1 if app in RUST_APPS else 0
            leeft = nu - self._gezien < GEEN_TEKEN and self._gezien > 0
            if app == DASHCAST and leeft:
                self._zet("Op het scherm")
                return
            if app not in (*RUST_APPS, DASHCAST):
                self._zet("Scherm is met iets anders bezig")
                return
            if app in RUST_APPS and self._rust < 2:
                return
            wacht = min(MAX_WACHTEN, START_TIJD * 2 ** max(0, self._pogingen - 1))
            if self._geladen and nu - self._geladen < wacht and self._pogingen:
                return
            if self._pogingen >= 2:
                self._zet("Pagina laadt niet")
            await self._laad()

    async def _zoek_opnieuw(self) -> None:
        """Het adres van het scherm kan veranderd zijn."""
        await self.hass.async_add_executor_job(self._sluit, False)
        for s in await async_zoek(self.hass, [self.scherm["host"]]):
            if s["uuid"] == self.scherm["uuid"]:
                self.scherm = s

    async def _laad(self) -> None:
        ip = await network.async_get_source_ip(self.hass, self.scherm["host"])
        api = self.hass.config.api
        schema = "https" if api and api.use_ssl else "http"
        poort = api.port if api else 8123
        nu = time.monotonic()
        self._codes = {c: t for c, t in self._codes.items() if t > nu}
        code = secrets.token_urlsafe(24)
        self._codes[code] = nu + CODE_GELDIG
        self._geladen = nu
        self._pogingen += 1
        try:
            await self.hass.async_add_executor_job(
                self._toon, f"{schema}://{ip}:{poort}/api/{DOMAIN}/nest/{code}"
            )
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Dashboard op het scherm zetten lukt niet: %s", err)
            self._zet("Starten lukt niet")

    # ---- praten met het scherm, buiten de hoofdlus ----
    def _verbind(self) -> Any:
        import pychromecast

        if self._cast is not None and not self._cast.socket_client.is_connected:
            self._sluit(False)
        if self._cast is None:
            s = self.scherm
            self._cast = pychromecast.get_chromecast_from_host(
                (s["host"], s["poort"], UUID(s["uuid"]), s["model"], s["naam"]), timeout=10
            )
            self._cast.wait(timeout=12)
        return self._cast

    def _app(self) -> str | None:
        return self._verbind().app_id

    def _toon(self, url: str) -> None:
        from pychromecast.controllers.dashcast import DashCastController

        cast = self._verbind()
        if cast.app_id == DASHCAST:
            # DashCast houdt anders de oude pagina vast.
            cast.quit_app()
            time.sleep(3)
        cast.start_app(DASHCAST)
        time.sleep(4)
        dash = DashCastController()
        cast.register_handler(dash)
        try:
            dash.load_url(url, force=True)
            time.sleep(2)
        finally:
            cast.unregister_handler(dash)

    def _sluit(self, leeg: bool) -> None:
        try:
            if leeg:
                cast = self._verbind()
                if cast.app_id == DASHCAST:
                    cast.quit_app()
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Scherm leegmaken lukt niet: %s", err)
        cast, self._cast = self._cast, None
        if cast is not None:
            try:
                cast.disconnect(timeout=5)
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug("Verbinding sluiten lukt niet: %s", err)

    # ---- de pagina ----
    async def async_sleutel(self) -> str:
        """Een sleutel die een half uur geldig is."""
        user = await async_gebruiker(self.hass)
        tokens = list(user.refresh_tokens.values())
        ververs = tokens[0] if tokens else await self.hass.auth.async_create_refresh_token(user)
        return self.hass.auth.async_create_access_token(ververs)

    def code_klopt(self, code: str) -> bool:
        """Een code werkt drie minuten en alleen terwijl het scherm aan staat."""
        return self.aan and self._codes.get(code, 0) > time.monotonic()

    @callback
    def teken(self, versie: str, browser: str, fout: str) -> None:
        """De pagina laat weten dat hij er nog is."""
        if browser and browser != self.browser:
            self.browser = browser
        self.fout = fout or None
        if versie == self.pagina_versie and not fout:
            self._gezien = time.monotonic()
            self._pogingen = 0
            if self.aan:
                self._zet("Op het scherm")
        elif fout:
            self._zet("Pagina laadt niet")

    pagina_versie = ""


class PaginaView(HomeAssistantView):
    """De pagina voor het scherm, alleen met een geldige code."""

    url = f"/api/{DOMAIN}/nest/{{code}}"
    name = f"api:{DOMAIN}:nest"
    requires_auth = False

    async def get(self, request: web.Request, code: str) -> web.Response:
        """Geef de pagina met een tijdelijke sleutel."""
        hass = request.app[KEY_HASS]
        nest: NestScherm | None = hass.data.get(SIGNAL_NEST)
        if nest is None or not nest.code_klopt(code):
            raise web.HTTPNotFound
        doel = bestanden_map(hass)
        instellingen = await hass.async_add_executor_job(lees_instellingen, doel)
        gegevens = {
            "sleutel": await nest.async_sleutel(),
            "versie": nest.pagina_versie,
            "config": {"instellingen": instellingen, "stempel": nest.pagina_versie},
            "scherm": nest.keuze,
            "script": f"{STATIC_URL}/ons-huis.js?v={nest.versie}",
        }
        tekst = json.dumps(gegevens).replace("<", "\\u003c")
        return web.Response(
            text=(
                '<!doctype html><html lang="nl"><head><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                "<title>Ons huis</title><style>html,body{margin:0;background:#081b30;"
                "color:#eaf2fb;font:20px sans-serif}#w{padding:40px}</style></head><body>"
                f'<p id="w">Ons huis wordt geladen…</p><script>window.NEST={tekst}</script>'
                f'<script src="{STATIC_URL}/nest.js?v={nest.versie}"></script></body></html>'
            ),
            content_type="text/html",
            headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"},
        )


class TekenView(HomeAssistantView):
    """De pagina meldt zich elke minuut en krijgt een nieuwe sleutel."""

    url = f"/api/{DOMAIN}/nest_teken"
    name = f"api:{DOMAIN}:nest_teken"

    async def post(self, request: web.Request) -> web.Response:
        """Alleen voor de gebruiker van het scherm."""
        hass = request.app[KEY_HASS]
        user: User = request[KEY_HASS_USER]
        nest: NestScherm | None = hass.data.get(SIGNAL_NEST)
        if nest is None or not user.system_generated or user.name != GEBRUIKER:
            raise web.HTTPNotFound
        try:
            data = await request.json()
            velden = [str(data.get(k) or "")[:200] for k in ("versie", "browser", "fout")]
        except (ValueError, AttributeError) as err:
            raise web.HTTPBadRequest from err
        nest.teken(*velden)
        if (keuze := str(data.get("scherm") or "")) in ("huis", "glas", "paars"):
            nest.keuze = keuze
        return self.json({"sleutel": await nest.async_sleutel()})


async def async_start_nest(
    hass: HomeAssistant, scherm: dict[str, Any] | None
) -> NestScherm | None:
    """Maak het scherm klaar als er een gekozen is."""
    if not hass.data.get(f"{DOMAIN}_nest_http"):
        hass.data[f"{DOMAIN}_nest_http"] = True
        hass.http.register_view(PaginaView())
        hass.http.register_view(TekenView())
    if not scherm:
        return None
    versie = str((await async_get_integration(hass, DOMAIN)).version)
    nest = NestScherm(hass, scherm, versie)
    doel = bestanden_map(hass)

    def stempel() -> int:
        try:
            return int(doel.stat().st_mtime)
        except OSError:
            return 0

    nest.pagina_versie = f"{versie}-{await hass.async_add_executor_job(stempel)}"
    hass.data[SIGNAL_NEST] = nest
    return nest
