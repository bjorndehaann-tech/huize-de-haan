"""Het dashboard Ons huis: scherm, eigen bestanden en kookwekkers."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import datetime, timedelta
import json
import logging
from pathlib import Path
import re
import shutil
from typing import Any
from uuid import uuid4
import zipfile

from aiohttp import web
import voluptuous as vol

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import HomeAssistantView, StaticPathConfig
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceNotFound
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .energie import cijfers, maand, per_maand
from .kaart import KaartView
from .vaat import Vaatwasser
from .weer import temperaturen

_LOGGER = logging.getLogger(__name__)

PANEL_URL = "ons-huis"
STATIC_URL = f"/{DOMAIN}_static"
SIGNAL_WEKKERS = f"{DOMAIN}_wekkers"
NAAM = re.compile(r"[a-z0-9-]{1,60}\.(jpg|json)")
MAX_BYTES = 30 * 1024 * 1024
NA_AFLOOP = timedelta(minutes=5)


def bestanden_map(hass: HomeAssistant) -> Path:
    """Map in de configuratie, zodat de back-up hem meeneemt."""
    return Path(hass.config.path(DOMAIN))


def pak_uit(zip_pad: Path, doel: Path) -> None:
    """Controleer het zipbestand en vervang daarna de eigen bestanden."""
    with zipfile.ZipFile(zip_pad) as zf:
        delen = zf.infolist()
        if not delen or any(not NAAM.fullmatch(d.filename) for d in delen):
            raise ValueError("Onverwachte bestanden in het zipbestand")
        if sum(d.file_size for d in delen) > MAX_BYTES:
            raise ValueError("Het zipbestand is te groot")
        inhoud = {d.filename: zf.read(d) for d in delen}
    if not isinstance(json.loads(inhoud["instellingen.json"]), dict):
        raise ValueError("instellingen.json klopt niet")
    nieuw = doel.with_name(f"{doel.name}_nieuw")
    shutil.rmtree(nieuw, ignore_errors=True)
    nieuw.mkdir(parents=True)
    for naam, data in inhoud.items():
        (nieuw / naam).write_bytes(data)
    shutil.rmtree(doel, ignore_errors=True)
    nieuw.rename(doel)


def lees_instellingen(doel: Path) -> dict[str, Any] | None:
    """Lees de instellingen, of niets als er nog niets is toegevoegd."""
    try:
        return json.loads((doel / "instellingen.json").read_text("utf-8"))
    except (OSError, ValueError):
        return None


class BestandView(HomeAssistantView):
    """Geeft de eigen bestanden, alleen aan wie is ingelogd."""

    url = f"/api/{DOMAIN}/bestand/{{naam}}"
    name = f"api:{DOMAIN}:bestand"

    async def get(self, request: web.Request, naam: str) -> web.StreamResponse:
        """Geef een bestand terug."""
        if not NAAM.fullmatch(naam):
            raise web.HTTPNotFound
        pad = bestanden_map(request.app["hass"]) / naam
        if not await request.app["hass"].async_add_executor_job(pad.is_file):
            raise web.HTTPNotFound
        return web.FileResponse(pad, headers={"Cache-Control": "private, max-age=86400"})


class Wekkers:
    """Kookwekkers die op de server lopen, dus ook met de telefoon op slot."""

    def __init__(self, hass: HomeAssistant, meldingen: list[str]) -> None:
        """Begin zonder wekkers."""
        self.hass = hass
        self.meldingen = meldingen
        self.lijst: dict[str, dict[str, Any]] = {}
        self._stop: dict[str, Callable[[], None]] = {}

    @callback
    def _bijgewerkt(self) -> None:
        async_dispatcher_send(self.hass, SIGNAL_WEKKERS)

    @callback
    def start(self, naam: str, minuten: float) -> None:
        """Start een wekker. Een wekker met dezelfde naam begint opnieuw."""
        for wid, w in list(self.lijst.items()):
            if w["naam"] == naam:
                self.stop(wid)
        wid = uuid4().hex[:8]
        eind = dt_util.utcnow() + timedelta(minutes=minuten)
        self.lijst[wid] = {"id": wid, "naam": naam, "eind": eind.isoformat(), "klaar": False}

        async def af(_: datetime) -> None:
            self.lijst[wid]["klaar"] = True

            @callback
            def opruimen(_: datetime) -> None:
                self.stop(wid)

            self._stop[wid] = async_call_later(self.hass, NA_AFLOOP, opruimen)
            self._bijgewerkt()
            for doel in self.meldingen:
                try:
                    await self.hass.services.async_call(
                        "notify",
                        doel,
                        {
                            "title": "⏰ Kookwekker",
                            "message": f"{naam} is klaar",
                            "data": {"push": {"interruption-level": "time-sensitive"}},
                        },
                    )
                except ServiceNotFound:
                    _LOGGER.warning("Melding naar %s bestaat niet", doel)

        self._stop[wid] = async_call_later(self.hass, minuten * 60, af)
        self._bijgewerkt()

    @callback
    def stop(self, wid: str) -> None:
        """Haal een wekker weg."""
        if (stop := self._stop.pop(wid, None)) is not None:
            stop()
        if self.lijst.pop(wid, None) is not None:
            self._bijgewerkt()

    @callback
    def alles_stoppen(self) -> None:
        """Haal alle wekkers weg."""
        for wid in list(self.lijst):
            self.stop(wid)


async def async_muziek(hass: HomeAssistant) -> dict[str, list[dict[str, Any]]]:
    """Afspeellijsten, albums en zenders uit de bibliotheek van Music Assistant."""
    uit: dict[str, list[dict[str, Any]]] = {"playlist": [], "album": [], "radio": []}
    entry = next(
        (
            e
            for e in hass.config_entries.async_entries("music_assistant")
            if e.state is ConfigEntryState.LOADED
        ),
        None,
    )
    if entry is None:
        return uit
    for soort in uit:
        try:
            antwoord = await hass.services.async_call(
                "music_assistant",
                "get_library",
                {"config_entry_id": entry.entry_id, "media_type": soort, "limit": 60},
                blocking=True,
                return_response=True,
            )
        except (HomeAssistantError, ServiceNotFound, vol.Invalid) as err:
            _LOGGER.warning("Muziekbibliotheek (%s) lezen lukt niet: %s", soort, err)
            continue
        uit[soort] = [
            {
                "naam": i["name"],
                "uri": i["uri"],
                "beeld": i.get("image"),
                "wie": ", ".join(a["name"] for a in i.get("artists") or []),
            }
            for i in (antwoord or {}).get("items", [])
        ]
    return uit


async def async_tablet_speler(hass: HomeAssistant, client_id: str) -> dict[str, Any]:
    """Zoek de speler die bij een tablet hoort en keur hem goed als dat nodig is."""
    entry = next(
        (
            e
            for e in hass.config_entries.async_entries("music_assistant")
            if e.state is ConfigEntryState.LOADED
        ),
        None,
    )
    if entry is None:
        return {"speler": None, "reden": "geen_music_assistant"}
    mass = entry.runtime_data.mass
    register = er.async_get(hass)
    reden = "niet_gevonden"
    goedgekeurd = False
    for _ in range(20):
        try:
            spelers = await mass.send_command("players/all", return_unavailable=True)
            speler = next(
                (
                    s
                    for s in spelers
                    if client_id == s.get("player_id")
                    or client_id in ((s.get("device_info") or {}).get("identifiers") or {}).values()
                    or any(p.get("protocol_id") == client_id for p in s.get("protocols") or [])
                ),
                None,
            )
            if speler is not None:
                if speler.get("needs_setup"):
                    reden = "niet_goedgekeurd"
                    if not goedgekeurd:
                        goedgekeurd = True
                        stap = await mass.send_command(
                            "config/players/setup", player_id=speler["player_id"]
                        )
                        if stap.get("step_id") == "approve_device":
                            await mass.send_command(
                                "config/flows/submit",
                                flow_id=stap["flow_id"],
                                values={"connect_method": "unpaired"},
                            )
                        else:
                            await mass.send_command(
                                "config/flows/abort", flow_id=stap["flow_id"]
                            )
                else:
                    reden = "niet_in_home_assistant"
                    entity_id = register.async_get_entity_id(
                        "media_player", "music_assistant", speler["player_id"]
                    )
                    staat = hass.states.get(entity_id) if entity_id else None
                    if staat is not None and staat.state != "unavailable":
                        return {"speler": entity_id, "reden": None}
        except Exception as err:  # noqa: BLE001 - de bibliotheek kent veel eigen fouten
            _LOGGER.warning("Tablet als speler koppelen lukt niet: %s", err)
            return {"speler": None, "reden": "fout"}
        await asyncio.sleep(0.5)
    return {"speler": None, "reden": reden}


async def async_start(hass: HomeAssistant) -> Wekkers:
    """Zet het scherm in het menu en maak de acties aan."""
    versie = (await async_get_integration(hass, DOMAIN)).version
    if not hass.data.get(f"{DOMAIN}_http"):
        hass.data[f"{DOMAIN}_http"] = True
        hass.http.register_view(BestandView())
        hass.http.register_view(KaartView())
        await hass.http.async_register_static_paths(
            [StaticPathConfig(STATIC_URL, str(Path(__file__).parent / "frontend"), True)]
        )
    doel = bestanden_map(hass)
    instellingen = await hass.async_add_executor_job(lees_instellingen, doel)
    stempel = 0
    if instellingen is not None:
        stempel = int((await hass.async_add_executor_job(doel.stat)).st_mtime)
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL,
        webcomponent_name="ons-huis-scherm",
        sidebar_title="Ons huis",
        sidebar_icon="mdi:home-heart",
        module_url=f"{STATIC_URL}/ons-huis.js?v={versie}",
        config={"instellingen": instellingen, "stempel": stempel, "versie": versie},
    )
    wekkers = Wekkers(hass, (instellingen or {}).get("meldingen", []))

    @callback
    def starten(call: ServiceCall) -> None:
        wekkers.start(call.data["naam"], call.data["minuten"])

    @callback
    def stoppen(call: ServiceCall) -> None:
        wekkers.stop(call.data["id"])

    hass.services.async_register(
        DOMAIN,
        "kookwekker_starten",
        starten,
        vol.Schema(
            {
                vol.Required("naam"): vol.All(cv.string, vol.Length(min=1, max=60)),
                vol.Required("minuten"): vol.All(
                    vol.Coerce(float), vol.Range(min=0.01, max=1440)
                ),
            }
        ),
    )
    hass.services.async_register(
        DOMAIN, "kookwekker_stoppen", stoppen, vol.Schema({vol.Required("id"): cv.string})
    )

    def koppeling() -> Any:
        entry = next(iter(hass.config_entries.async_loaded_entries(DOMAIN)), None)
        if entry is None:
            raise HomeAssistantError("Huize de Haan is nog niet gestart.")
        return entry

    async def zoek_telefoon(call: ServiceCall) -> None:
        await koppeling().runtime_data.meer.async_zoek(call.data["wie"])

    async def wifi(call: ServiceCall) -> ServiceResponse:
        return await koppeling().runtime_data.meer.async_wifi()

    async def aftellen_erbij(call: ServiceCall) -> None:
        await koppeling().runtime_data.meer.async_aftellen_erbij(
            call.data["naam"], call.data["datum"]
        )

    async def aftellen_weg(call: ServiceCall) -> None:
        await koppeling().runtime_data.meer.async_aftellen_weg(call.data["id"])

    hass.services.async_register(
        DOMAIN, "zoek_telefoon", zoek_telefoon, vol.Schema({vol.Required("wie"): cv.string})
    )
    hass.services.async_register(
        DOMAIN, "wifi", wifi, vol.Schema({}), supports_response=SupportsResponse.ONLY
    )
    hass.services.async_register(
        DOMAIN,
        "aftellen_erbij",
        aftellen_erbij,
        vol.Schema(
            {
                vol.Required("naam"): vol.All(cv.string, vol.Strip, vol.Length(min=1, max=40)),
                vol.Required("datum"): cv.date,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN, "aftellen_weg", aftellen_weg, vol.Schema({vol.Required("id"): cv.string})
    )

    async def energie(call: ServiceCall) -> ServiceResponse:
        data = koppeling().runtime_data
        keuze = call.data.get("maand")
        begin, einde = maand(keuze)
        uit = await cijfers(hass, data.meer.instellingen, begin, einde)
        if keuze and len(keuze) == 4:
            if uit:
                uit["dagen"] = per_maand(uit["dagen"])
            klusjes = await data.async_gedaan(begin.timestamp(), einde.timestamp())
            return {
                "maand": keuze,
                "cijfers": uit,
                "klusjes": klusjes,
                "standen": data.jaarwisseling.lijst(keuze),
            }
        if uit and uit["met_gas"]:
            temp = await temperaturen(hass, begin.date(), (einde - timedelta(seconds=1)).date())
            for d in uit["dagen"]:
                d["temp"] = temp.get(d["dag"])
        return {"maand": f"{begin:%Y-%m}", "cijfers": uit}

    hass.services.async_register(
        DOMAIN,
        "energie",
        energie,
        vol.Schema({vol.Optional("maand"): cv.matches_regex(r"^20\d\d(-(0[1-9]|1[0-2]))?$")}),
        supports_response=SupportsResponse.ONLY,
    )

    async def ik_kom_thuis(call: ServiceCall) -> None:
        entry = koppeling()
        await entry.runtime_data.thuis.async_kom_thuis(
            call.context.user_id, call.data["minuten"]
        )

    hass.services.async_register(
        DOMAIN,
        "ik_kom_thuis",
        ik_kom_thuis,
        vol.Schema(
            {vol.Required("minuten"): vol.All(vol.Coerce(int), vol.Range(min=0, max=240))}
        ),
    )

    async def antwoord(call: ServiceCall) -> None:
        entry = koppeling()
        await entry.runtime_data.thuis.async_antwoord(
            call.context.user_id, call.data["wie"], call.data["nummer"], call.data["tablet"]
        )

    hass.services.async_register(
        DOMAIN,
        "antwoord",
        antwoord,
        vol.Schema(
            {
                vol.Required("wie"): cv.string,
                vol.Required("nummer"): vol.All(vol.Coerce(int), vol.Range(min=0, max=9)),
                vol.Optional("tablet", default=False): cv.boolean,
            }
        ),
    )

    def vaatwasser() -> Vaatwasser:
        data = koppeling().runtime_data
        status = (data.meer.instellingen.get("vaatwasser") or {}).get("status")
        return Vaatwasser(hass, data.prijzen, status)

    async def knipperen(_: ServiceCall) -> None:
        koppeling().runtime_data.jaarwisseling.knipper(proef=True)

    hass.services.async_register(DOMAIN, "lampen_knipperen", knipperen, vol.Schema({}))

    async def muziek_zacht(_: ServiceCall) -> None:
        await koppeling().runtime_data.avond.async_muziek_zacht()

    hass.services.async_register(DOMAIN, "muziek_zacht", muziek_zacht, vol.Schema({}))

    async def auto_weg(_: ServiceCall) -> None:
        await koppeling().runtime_data.parkeren.async_weg()

    hass.services.async_register(DOMAIN, "auto_weg", auto_weg, vol.Schema({}))

    async def vaat_info(_: ServiceCall) -> ServiceResponse:
        return await vaatwasser().info()

    async def vaat_start(call: ServiceCall) -> None:
        begin = call.data.get("begin")
        await vaatwasser().start(call.data["programma"], begin and dt_util.as_utc(begin))

    async def vaat_stop(_: ServiceCall) -> None:
        await vaatwasser().stop()

    hass.services.async_register(
        DOMAIN, "vaatwasser", vaat_info, vol.Schema({}), supports_response=SupportsResponse.ONLY
    )
    hass.services.async_register(
        DOMAIN,
        "vaatwasser_starten",
        vaat_start,
        vol.Schema({vol.Required("programma"): cv.string, vol.Optional("begin"): cv.datetime}),
    )
    hass.services.async_register(DOMAIN, "vaatwasser_stoppen", vaat_stop, vol.Schema({}))

    async def klusje(call: ServiceCall) -> None:
        entry = koppeling()
        await entry.runtime_data.async_klusje(
            call.data["titel"], call.data["voor"], call.context.user_id, call.data["tablet"]
        )

    hass.services.async_register(
        DOMAIN,
        "klusje",
        klusje,
        vol.Schema(
            {
                vol.Required("titel"): vol.All(cv.string, vol.Strip, vol.Length(min=1, max=120)),
                vol.Optional("voor", default=""): cv.string,
                vol.Optional("tablet", default=False): cv.boolean,
            }
        ),
    )

    async def muziek(call: ServiceCall) -> ServiceResponse:
        return await async_muziek(hass)

    hass.services.async_register(
        DOMAIN, "muziek", muziek, vol.Schema({}), supports_response=SupportsResponse.ONLY
    )

    async def tablet_speler(call: ServiceCall) -> ServiceResponse:
        return await async_tablet_speler(hass, call.data["client_id"])

    hass.services.async_register(
        DOMAIN,
        "tablet_speler",
        tablet_speler,
        vol.Schema(
            {vol.Required("client_id"): vol.All(cv.string, vol.Length(min=8, max=128))}
        ),
        supports_response=SupportsResponse.ONLY,
    )
    return wekkers


@callback
def async_stop(hass: HomeAssistant, wekkers: Wekkers) -> None:
    """Haal scherm, wekkers en acties weer weg."""
    wekkers.alles_stoppen()
    frontend.async_remove_panel(hass, PANEL_URL)
    hass.services.async_remove(DOMAIN, "kookwekker_starten")
    hass.services.async_remove(DOMAIN, "kookwekker_stoppen")
    hass.services.async_remove(DOMAIN, "muziek")
    hass.services.async_remove(DOMAIN, "tablet_speler")
    hass.services.async_remove(DOMAIN, "ik_kom_thuis")
    hass.services.async_remove(DOMAIN, "antwoord")
    hass.services.async_remove(DOMAIN, "klusje")
    hass.services.async_remove(DOMAIN, "zoek_telefoon")
    hass.services.async_remove(DOMAIN, "wifi")
    hass.services.async_remove(DOMAIN, "aftellen_erbij")
    hass.services.async_remove(DOMAIN, "aftellen_weg")
    hass.services.async_remove(DOMAIN, "energie")
    hass.services.async_remove(DOMAIN, "vaatwasser")
    hass.services.async_remove(DOMAIN, "vaatwasser_starten")
    hass.services.async_remove(DOMAIN, "vaatwasser_stoppen")
    hass.services.async_remove(DOMAIN, "auto_weg")
    hass.services.async_remove(DOMAIN, "lampen_knipperen")
