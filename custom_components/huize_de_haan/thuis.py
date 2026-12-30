"""Ik kom thuis, en vergeten lampen uit als iedereen weg is."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.const import STATE_HOME, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, HomeAssistant, State, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util, slugify

from .const import DOMAIN
from .scherm import bestanden_map, lees_instellingen

if TYPE_CHECKING:
    from .reis import Reis

_LOGGER = logging.getLogger(__name__)

STANDAARD_WEG: dict[str, Any] = {"aan": True, "minuten": 30}
SIGNAL_THUIS = f"{DOMAIN}_thuis"
ANTWOORDEN = ("Tot zo!", "Rij voorzichtig ❤️", "Jo Jo Jo")
ANTWOORD = "HDH_ANTWOORD_"
WEER_AAN = "HDH_LAMPEN_AAN"
NA_AANKOMST = timedelta(minutes=30)
ANDERS = timedelta(minutes=10)
ONBEKEND = (STATE_UNKNOWN, STATE_UNAVAILABLE)


def opsomming(namen: list[str]) -> str:
    """Namen zoals je ze uitspreekt."""
    return namen[0] if len(namen) == 1 else ", ".join(namen[:-1]) + " en " + namen[-1]


class Thuis:
    """Weet wie er weg is en wie er onderweg is."""

    reis: Reis

    def __init__(self, hass: HomeAssistant, opties: dict[str, Any]) -> None:
        """Onthoud de keuzes."""
        self.hass = hass
        self.opties = STANDAARD_WEG | opties
        self.onderweg: dict[str, dict[str, Any]] = {}
        self.oppas = False
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}_thuis")
        self._weg_sinds: datetime | None = None
        self._gedaan = False
        self._uitgezet: list[str] = []
        self._instellingen: dict[str, Any] = {}
        self._stop: list[Callable[[], None]] = []

    async def async_start(self) -> None:
        """Begin met kijken."""
        oud = await self._store.async_load() or {}
        self._weg_sinds = dt_util.parse_datetime(oud.get("weg_sinds") or "")
        self._gedaan = bool(oud.get("gedaan"))
        self._uitgezet = list(oud.get("uitgezet") or [])
        self.oppas = bool(oud.get("oppas"))
        self._instellingen = (
            await self.hass.async_add_executor_job(
                lees_instellingen, bestanden_map(self.hass)
            )
            or {}
        )
        self._stop = [
            async_track_time_interval(self.hass, self._tik, timedelta(minutes=1)),
            self.hass.bus.async_listen("mobile_app_notification_action", self._knop),
            self.hass.bus.async_listen("state_changed", self._persoon, self.is_persoon),
        ]

    def stop(self) -> None:
        """Stop met kijken."""
        while self._stop:
            self._stop.pop()()

    def kies(self, opties: dict[str, Any]) -> None:
        """Neem nieuwe keuzes over."""
        self.opties = STANDAARD_WEG | opties

    # ---- wie is wie ----

    def _personen(self) -> list[State]:
        return self.hass.states.async_all("person")

    def naam(self, user_id: str | None) -> str | None:
        return next(
            (p.name for p in self._personen() if user_id and p.attributes.get("user_id") == user_id),
            None,
        )

    def telefoons(self) -> dict[str, str | None]:
        """De telefoons uit de instellingen, met de gebruiker die erop is ingelogd."""
        van = {
            f"mobile_app_{slugify(e.data.get('device_name', ''))}": e.data.get("user_id")
            for e in self.hass.config_entries.async_entries("mobile_app")
        }
        return {t: van.get(t) for t in self._instellingen.get("meldingen") or []}

    def _bewoners(self) -> list[State]:
        """Personen met een eigen telefoon. Een kind of een beheerder zonder telefoon telt niet."""
        gebruikers = {u for u in self.telefoons().values() if u}
        return [p for p in self._personen() if p.attributes.get("user_id") in gebruikers]

    def iedereen_weg(self) -> bool | None:
        """Ja, nee, of niets als het niet zeker is."""
        bewoners = self._bewoners()
        gebruikers = set(self.telefoons().values())
        if any(p.state == STATE_HOME for p in bewoners):
            return False
        # Alleen zeker als elke telefoon een eigen persoon heeft met een bekende plek.
        if (
            None in gebruikers
            or len(bewoners) < 2
            or len(bewoners) != len(self.telefoons())
            or any(p.state in ONBEKEND for p in bewoners)
        ):
            return None
        return True

    def anderen_thuis(self, persoon: State) -> bool | None:
        """Of er behalve deze persoon iemand thuis is. Niets als het niet zeker is."""
        anderen = [p for p in self._bewoners() if p.entity_id != persoon.entity_id]
        if any(p.state == STATE_HOME for p in anderen):
            return True
        if not anderen or any(p.state in ONBEKEND for p in anderen):
            return None
        return False

    def overzicht(self) -> str:
        """Voor het instelscherm: of alles herkend is."""
        regels = []
        for telefoon, user_id in self.telefoons().items():
            naam = telefoon.removeprefix("mobile_app_").replace("_", " ")
            persoon = next(
                (p for p in self._personen() if user_id and p.attributes.get("user_id") == user_id),
                None,
            )
            if persoon is None:
                regels.append(f"- {naam}: nog geen persoon gekoppeld")
                continue
            plek = {STATE_HOME: "thuis", "not_home": "weg"}.get(persoon.state, persoon.state)
            if persoon.state in ONBEKEND:
                plek = "plek onbekend"
            regels.append(f"- {naam}: {persoon.name}, {plek}")
        gebruikers = [u for u in self.telefoons().values() if u]
        if len(gebruikers) != len(set(gebruikers)):
            regels.append("- Let op: deze telefoons zijn met hetzelfde account ingelogd.")
        return "\n".join(regels) or "- Geen telefoons gevonden"

    async def stuur(self, telefoon: str, titel: str, tekst: str, data: dict[str, Any]) -> bool:
        try:
            await self.hass.services.async_call(
                "notify",
                telefoon,
                {"title": titel, "message": tekst, "data": data},
                blocking=True,
            )
        except Exception as err:  # noqa: BLE001 - een telefoon mag de rest niet stoppen
            _LOGGER.warning("Bericht naar %s lukt niet: %s", telefoon, err)
            return False
        return True

    async def async_klusje(self, titel: str, naam: str | None, niet: str | None) -> None:
        """Vertel over een nieuw klusje, aan een naam of aan iedereen behalve wie het maakte."""
        for telefoon, user_id in self.telefoons().items():
            van = (self.naam(user_id) or "").strip().lower()
            if user_id and (van == naam.strip().lower() if naam else user_id != niet):
                await self.stuur(
                    telefoon,
                    titel,
                    "Het staat op de lijst met klusjes.",
                    {"url": "/ons-huis", "group": "klusjes"},
                )

    # ---- ik kom thuis ----

    async def async_kom_thuis(
        self, user_id: str | None, minuten: int, vanzelf: bool = False
    ) -> None:
        """Vertel de ander hoe laat je er bent. Nul minuten haalt het weer weg."""
        naam = self.naam(user_id)
        if user_id is None or naam is None:
            raise HomeAssistantError(
                "Ik weet niet wie dit is. Koppel je account aan een persoon in Home Assistant."
            )
        anderen = [t for t, u in self.telefoons().items() if u and u != user_id]
        tag = f"{DOMAIN}_onderweg_{user_id[:8]}"
        if minuten <= 0:
            if self.onderweg.pop(user_id, None) is not None:
                self._bijgewerkt()
                for telefoon in anderen:
                    await self.stuur(
                        telefoon, naam, "Ik kom toch later. Je hoort het nog.", {"tag": tag}
                    )
            return
        if not anderen:
            raise HomeAssistantError(
                "Er is geen telefoon van iemand anders gevonden. "
                "Heeft iedereen een eigen account in de app?"
            )
        aankomst = dt_util.utcnow() + timedelta(minutes=minuten)
        persoon = self.persoon(user_id)
        gelukt = await self._meld(
            user_id,
            f"{naam} is onderweg naar huis" if vanzelf else f"{naam} komt thuis",
            f"Over ongeveer {minuten} minuten, rond {dt_util.as_local(aankomst):%H:%M}.",
        )
        if not gelukt:
            raise HomeAssistantError("Het bericht kwam niet aan.")
        self.onderweg[user_id] = {
            "naam": naam,
            "aankomst": aankomst,
            "gemeld": aankomst,
            "tot": aankomst if persoon.state == STATE_HOME else aankomst + NA_AANKOMST,
        }
        self._bijgewerkt()

    async def _meld(self, user_id: str, titel: str, tekst: str) -> bool:
        """Naar iedereen behalve wie onderweg is. Een nieuw bericht vervangt het vorige."""
        gelukt = False
        for telefoon, van in self.telefoons().items():
            if van and van != user_id:
                gelukt |= await self.stuur(
                    telefoon,
                    titel,
                    tekst,
                    {
                        "url": "/ons-huis",
                        "tag": f"{DOMAIN}_onderweg_{user_id[:8]}",
                        "push": {"interruption-level": "time-sensitive"},
                        "actions": [
                            {"action": f"{ANTWOORD}{i}_{user_id}", "title": a}
                            for i, a in enumerate(ANTWOORDEN)
                        ],
                    },
                )
        return gelukt

    async def async_bijstellen(self, user_id: str, aankomst: datetime) -> None:
        """Een nieuwe aankomsttijd. Alleen een bericht als het flink scheelt."""
        if (o := self.onderweg.get(user_id)) is None:
            return
        o["aankomst"], o["tot"] = aankomst, aankomst + NA_AANKOMST
        self._bijgewerkt()
        if abs(aankomst - o["gemeld"]) >= ANDERS:
            later = aankomst > o["gemeld"]
            o["gemeld"] = aankomst
            await self._meld(
                user_id,
                f"{o['naam']} is {'later' if later else 'eerder'} thuis",
                f"Nu rond {dt_util.as_local(aankomst):%H:%M}.",
            )

    def persoon(self, user_id: str | None) -> State | None:
        """De persoon die bij een account hoort."""
        return next(
            (p for p in self._personen() if user_id and p.attributes.get("user_id") == user_id),
            None,
        )

    @callback
    def _bijgewerkt(self) -> None:
        async_dispatcher_send(self.hass, SIGNAL_THUIS)

    @callback
    def is_persoon(self, data: dict[str, Any]) -> bool:
        return data["entity_id"].startswith("person.")

    @callback
    def _persoon(self, event: Event) -> None:
        """Wie binnenkomt is niet meer onderweg."""
        oud, nieuw = event.data["old_state"], event.data["new_state"]
        if nieuw is None or nieuw.state != STATE_HOME or oud is None:
            return
        if oud.state in (STATE_HOME, *ONBEKEND):
            return
        if self.onderweg.pop(nieuw.attributes.get("user_id"), None) is not None:
            self._bijgewerkt()

    async def _knop(self, event: Event) -> None:
        """Een antwoord, of de lampen toch weer aan."""
        actie = str(event.data.get("action") or "")
        if actie == WEER_AAN:
            if self._uitgezet:
                await self.hass.services.async_call(
                    "light", "turn_on", {"entity_id": self._uitgezet}
                )
            return
        if not actie.startswith(ANTWOORD):
            return
        nummer, _, naar = actie.removeprefix(ANTWOORD).partition("_")
        if not nummer.isdigit() or int(nummer) >= len(ANTWOORDEN):
            return
        await self._antwoord(naar, int(nummer), self.naam(event.context.user_id) or "Antwoord")

    async def _antwoord(self, naar: str, nummer: int, van: str) -> bool:
        gelukt = False
        for telefoon, user_id in self.telefoons().items():
            if user_id == naar:
                gelukt |= await self.stuur(
                    telefoon,
                    van,
                    ANTWOORDEN[nummer],
                    {"tag": f"{DOMAIN}_antwoord", "push": {"interruption-level": "time-sensitive"}},
                )
        return gelukt

    async def async_antwoord(
        self, user_id: str | None, naar: str, nummer: int, tablet: bool
    ) -> None:
        """Een antwoord vanaf het dashboard. Bij een tablet is niet bekend wie er tikt."""
        if naar not in self.onderweg or nummer >= len(ANTWOORDEN):
            raise HomeAssistantError("Diegene is niet meer onderweg.")
        van = "Van thuis" if tablet else self.naam(user_id) or "Antwoord"
        if not await self._antwoord(naar, nummer, van):
            raise HomeAssistantError("Het antwoord kwam niet aan.")

    # ---- lampen uit ----

    def lampen_aan(self) -> list[State]:
        """Lampen van het dashboard en van de Hue Bridge die nu branden."""
        register = er.async_get(self.hass)
        eigen = {lamp["id"] for lamp in self._instellingen.get("lampen") or []}
        uit = []
        for lamp in self.hass.states.async_all("light"):
            if lamp.state != STATE_ON or lamp.attributes.get("is_hue_group"):
                continue
            regel = register.async_get(lamp.entity_id)
            if lamp.entity_id in eigen or (
                regel is not None and regel.platform == "hue" and regel.hidden_by is None
            ):
                uit.append(lamp)
        return uit

    async def async_alles_uit(self) -> list[str]:
        """Zet nu alles uit wat brandt. Geeft de namen terug."""
        lampen = self.lampen_aan()
        if lampen:
            await self.hass.services.async_call(
                "light",
                "turn_off",
                {"entity_id": [lamp.entity_id for lamp in lampen]},
                blocking=True,
            )
        return self.lampnamen(lampen)

    def lampnamen(self, lampen: list[State]) -> list[str]:
        """De namen zoals ze op het dashboard staan."""
        eigen = {lamp["id"]: lamp.get("naam") for lamp in self._instellingen.get("lampen") or []}
        return [eigen.get(lamp.entity_id) or lamp.name for lamp in lampen]

    async def zet_oppas(self, aan: bool) -> None:
        """Met oppas blijven de lampen aan."""
        self.oppas = aan
        self._bijgewerkt()
        await self._bewaar()

    async def _bewaar(self) -> None:
        await self._store.async_save(
            {
                "weg_sinds": self._weg_sinds.isoformat() if self._weg_sinds else None,
                "gedaan": self._gedaan,
                "uitgezet": self._uitgezet,
                "oppas": self.oppas,
            }
        )

    async def _tik(self, _: datetime) -> None:
        nu = dt_util.utcnow()
        verlopen = [u for u, o in self.onderweg.items() if o["tot"] <= nu]
        for user_id in verlopen:
            del self.onderweg[user_id]
        if verlopen:
            self._bijgewerkt()
        weg = self.iedereen_weg()
        if weg is None:
            return
        if not weg:
            if self._weg_sinds is not None:
                self._weg_sinds, self._gedaan = None, False
                if self.oppas:
                    # Er is weer iemand van ons thuis, de oppas gaat naar huis.
                    self.oppas = False
                    self._bijgewerkt()
                await self._bewaar()
            return
        if self._weg_sinds is None:
            self._weg_sinds = nu
            await self._bewaar()
        if (
            self._gedaan
            or self.oppas
            or not self.opties["aan"]
            or nu - self._weg_sinds < timedelta(minutes=float(self.opties["minuten"]))
        ):
            return
        # Eén keer per keer dat jullie weg zijn. Een lamp op schema mag daarna gewoon aan.
        self._gedaan = True
        await self._bewaar()
        await self.async_lampen_uit()

    async def async_lampen_uit(self, proef: bool = False) -> bool:
        """Zet uit wat er brandt en vertel het."""
        lampen = self.lampen_aan()
        if not lampen and not proef:
            return True
        if lampen:
            await self.hass.services.async_call(
                "light", "turn_off", {"entity_id": [lamp.entity_id for lamp in lampen]}
            )
            self._uitgezet = [lamp.entity_id for lamp in lampen]
            await self._bewaar()
        tekst = (
            f"Uitgezet: {opsomming([lamp.name for lamp in lampen])}."
            if lampen
            else "Er brandde geen lamp."
        )
        data: dict[str, Any] = {"url": "/ons-huis", "tag": f"{DOMAIN}_lampen"}
        if lampen:
            data["actions"] = [{"action": WEER_AAN, "title": "Toch weer aan"}]
        gelukt = False
        for telefoon in self.telefoons():
            gelukt |= await self.stuur(
                telefoon, "Proef: lampen uit" if proef else "Niemand thuis, lampen uit", tekst, data
            )
        return gelukt
