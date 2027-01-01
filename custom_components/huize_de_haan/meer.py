"""Alles op het tabblad Meer, en de vaste berichten."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import date, datetime, time, timedelta
import logging
import random
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from aiohttp import ClientError, ClientTimeout
import segno
import segno.helpers

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_HOME, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.helpers.sun import get_astral_event_date
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .energie import cijfers
from .scherm import bestanden_map, lees_instellingen
from .thuis import Thuis

if TYPE_CHECKING:
    from .avond import Avond
    from .dag import Dag
    from .jaarwisseling import Jaarwisseling
    from .parkeren import Parkeren

_LOGGER = logging.getLogger(__name__)

STANDAARD_BERICHTEN: dict[str, Any] = {
    "glad_aan": True,
    "glad_tijd": "06:00:00",
    "glad_vast": True,
    "auto_aan": True,
    "week_aan": True,
    "week_tijd": "20:00:00",
    "backup_aan": True,
    "onderweg_wie": "geen",
    "onderweg_zone": "geen",
    "onderweg_vanaf": "15:00:00",
    "onderweg_minuten": 30,
}
SIGNAL_MEER = f"{DOMAIN}_meer"
GEVONDEN = "HDH_GEVONDEN"
WAS_BINNEN = "HDH_WAS_BINNEN"
# Eén keer in de iPhone-app gezet bij Geluiden. Het standaardgeluid bleef in de praktijk stil.
ZOEKGELUID = "haan.wav"
REGEN_URL = "https://gps.buienradar.nl/getrr.php"
NAT = {"rainy", "pouring", "snowy", "snowy-rainy", "hail", "lightning-rainy", "fog"}
SNEEUW = {"snowy", "snowy-rainy", "hail"}
BACKUP_UUR = 9
FIETS_GELDIG = timedelta(minutes=10)
# De telefoon stuurt eerst de plek en dan pas of je fietste of reed.
AANKOMST_WACHT = 5
TUIN_MINUTEN = 10
DRINGEND = {"push": {"interruption-level": "time-sensitive"}}


def nl(getal: float, cijfers: int = 0) -> str:
    """Getal met een komma."""
    return f"{getal:.{cijfers}f}".replace(".", ",").replace("-", "−")


def regen_om(tekst: str, nu: datetime, minuten: int = 60) -> datetime | None:
    """Eerste moment met regen in de buienradar. Regels zien eruit als 087|14:35."""
    vorige = False
    lokaal = dt_util.as_local(nu)
    eerste: datetime | None = None
    for regel in tekst.split():
        waarde, _, klok = regel.partition("|")
        if not waarde.isdigit() or ":" not in klok:
            continue
        uur, minuut = klok.split(":")[:2]
        moment = lokaal.replace(hour=int(uur), minute=int(minuut), second=0, microsecond=0)
        if moment < lokaal - timedelta(hours=12):
            moment += timedelta(days=1)
        if moment > lokaal + timedelta(minutes=minuten):
            break
        # 77 is 0,1 mm per uur. Twee keer achter elkaar, anders is het maar een spatje.
        if int(waarde) >= 77:
            if vorige:
                return eerste
            eerste, vorige = moment, True
        else:
            vorige = False
    return None


def glad(uren: list[dict[str, Any]], was_nat: bool) -> str | None:
    """Waarom het glad kan zijn, of niets. Een schatting uit de verwachting."""
    if not uren:
        return None
    koudst = min(uren, key=lambda u: u["temperature"])
    temp = koudst["temperature"]
    sneeuw = any(u.get("condition") in SNEEUW for u in uren)
    nat = any(u.get("condition") in NAT or (u.get("precipitation") or 0) > 0 for u in uren)
    klok = f"{dt_util.as_local(dt_util.parse_datetime(koudst['datetime'])):%H:%M}"
    graden = f"rond {klok} is het {nl(temp)} °C"
    if sneeuw and temp <= 2:
        return f"Er kan sneeuw of hagel vallen, {graden}."
    if nat and temp <= 1:
        return f"Het is nat of mistig en {graden}."
    if was_nat and temp <= 0.5:
        return f"De wegen kunnen nog nat zijn van vannacht en {graden}."
    if temp <= -1 and (koudst.get("humidity") or 0) >= 95:
        return f"Het is vochtig en {graden}, dus er kan rijp op de weg liggen."
    return None


def vakantieplan(
    dag: date, onder: datetime, lampen: list[str], zaad: str
) -> list[tuple[datetime, datetime, str]]:
    """Wanneer welke lamp brandt. Elke dag anders, maar vast binnen een dag."""
    if not lampen:
        return []
    kans = random.Random(f"{zaad}{dag}")
    begin = onder + timedelta(minutes=kans.randint(5, 30))
    middernacht = dt_util.start_of_local_day(dag)
    einde = middernacht + timedelta(hours=22, minutes=kans.randint(10, 50))
    if begin >= einde:
        return []
    midden = begin + (einde - begin) * kans.uniform(0.3, 0.7)
    uit = [
        (begin, midden, lampen[0]),
        (midden + timedelta(minutes=kans.randint(8, 25)), einde, lampen[0]),
    ]
    for lamp in lampen[1:]:
        for _ in range(kans.randint(2, 4)):
            start = begin + (einde - begin) * kans.random()
            uit.append((start, start + timedelta(minutes=kans.randint(5, 20)), lamp))
        uit.append((einde, einde + timedelta(minutes=kans.randint(5, 15)), lamp))
    return uit


class Meer:
    """Houdt de extra's bij en stuurt de vaste berichten."""

    parkeren: Parkeren | None = None
    jaarwisseling: Jaarwisseling | None = None
    dag: Dag | None = None
    avond: Avond | None = None

    def __init__(self, hass: HomeAssistant, thuis: Thuis, opties: dict[str, Any]) -> None:
        """Onthoud de keuzes."""
        self.hass = hass
        self.thuis = thuis
        self.wifi: dict[str, str] = {}
        self.opties: dict[str, Any] = {}
        self.kies(opties)
        self.was = False
        self.vakantie = False
        self.aftellen: list[dict[str, str]] = []
        self.zoekt: str | None = None
        self.regen: str | None = None
        self.regen_bekend = False
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}_meer")
        self._gedaan: dict[str, str] = {}
        self._gewaarschuwd = False
        self._nat_op: datetime | None = None
        self._fiets: dict[str, datetime] = {}
        self._auto: dict[str, datetime] = {}
        self._plan: dict[str, bool] = {}
        self._vakantie_bezig = False
        self.instellingen: dict[str, Any] = {}
        self._stop: list[Callable[[], None]] = []
        self._taken: set[asyncio.Task[Any]] = set()

    def kies(self, opties: dict[str, Any]) -> None:
        """Neem nieuwe keuzes over."""
        self.opties = STANDAARD_BERICHTEN | opties.get("berichten", {})
        self.wifi = dict(opties.get("wifi", {}))

    async def async_start(self) -> None:
        """Begin met kijken."""
        oud = await self._store.async_load() or {}
        self.was = bool(oud.get("was"))
        self.vakantie = bool(oud.get("vakantie"))
        self.aftellen = list(oud.get("aftellen") or [])
        self._gedaan = dict(oud.get("gedaan") or {})
        self.instellingen = (
            await self.hass.async_add_executor_job(
                lees_instellingen, bestanden_map(self.hass)
            )
            or {}
        )
        self._stop = [
            async_track_time_interval(self.hass, self._tik, timedelta(minutes=1)),
            async_track_time_interval(self.hass, self._kijk_regen, timedelta(minutes=5)),
            self.hass.bus.async_listen("mobile_app_notification_action", self._knop),
            self.hass.bus.async_listen("state_changed", self._persoon, self.thuis.is_persoon),
        ]

    def stop(self) -> None:
        """Stop met kijken."""
        while self._stop:
            self._stop.pop()()
        for taak in self._taken:
            taak.cancel()

    def _taak(self, werk: Any) -> None:
        taak = self.hass.async_create_background_task(werk, f"{DOMAIN}_meer")
        self._taken.add(taak)
        taak.add_done_callback(self._taken.discard)

    async def _bewaar(self) -> None:
        async_dispatcher_send(self.hass, SIGNAL_MEER)
        await self._store.async_save(
            {
                "was": self.was,
                "vakantie": self.vakantie,
                "aftellen": self.aftellen,
                "gedaan": self._gedaan,
            }
        )

    def telefoons(self) -> list[dict[str, str]]:
        """Voor de knoppen op het dashboard."""
        return [
            {"wie": u, "naam": naam}
            for u in self.thuis.telefoons().values()
            if u and (naam := self.thuis.naam(u))
        ]

    # ---- knoppen op het dashboard ----

    async def async_zoek(self, wie: str) -> None:
        """Laat een telefoon hard afgaan, ook op stil. Nog een keer tikken stopt."""
        if self.zoekt:
            self.zoekt = None
            async_dispatcher_send(self.hass, SIGNAL_MEER)
            return
        telefoon = next((t for t, u in self.thuis.telefoons().items() if u and u == wie), None)
        if telefoon is None:
            raise HomeAssistantError("Deze telefoon is niet gevonden.")

        async def bellen() -> None:
            tag = f"{DOMAIN}_zoek"
            try:
                for _ in range(10):
                    if self.zoekt != wie:
                        break
                    await self.thuis.stuur(
                        telefoon,
                        "Hier ben ik!",
                        "Iemand zoekt deze telefoon.",
                        {
                            "tag": tag,
                            "push": {
                                "interruption-level": "critical",
                                "sound": {"name": ZOEKGELUID, "critical": 1, "volume": 1.0},
                            },
                            "actions": [{"action": GEVONDEN, "title": "Gevonden"}],
                        },
                    )
                    await asyncio.sleep(5)
            finally:
                self.zoekt = None
                async_dispatcher_send(self.hass, SIGNAL_MEER)
            await self.thuis.stuur(telefoon, "", "clear_notification", {"tag": tag})

        self.zoekt = wie
        async_dispatcher_send(self.hass, SIGNAL_MEER)
        self._taak(bellen())

    async def async_wifi(self) -> dict[str, Any]:
        """De code om te scannen, alleen op verzoek."""
        if not self.wifi.get("naam"):
            raise HomeAssistantError("Vul eerst de wifi in bij de instellingen.")
        code = segno.helpers.make_wifi(
            ssid=self.wifi["naam"],
            password=self.wifi.get("wachtwoord") or None,
            security="WPA" if self.wifi.get("wachtwoord") else None,
        )
        return {
            "naam": self.wifi["naam"],
            "wachtwoord": self.wifi.get("wachtwoord", ""),
            "beeld": code.svg_data_uri(scale=8, border=2, dark="#000", light="#fff"),
        }

    async def async_aftellen_erbij(self, naam: str, dag: date) -> None:
        """Nog iets om naar uit te kijken."""
        if dag < dt_util.now().date():
            raise HomeAssistantError("Die dag is al geweest.")
        self.aftellen.append({"id": uuid4().hex[:8], "naam": naam, "datum": dag.isoformat()})
        self.aftellen.sort(key=lambda a: a["datum"])
        await self._bewaar()

    async def async_aftellen_weg(self, ident: str) -> None:
        """Haal weg."""
        self.aftellen = [a for a in self.aftellen if a["id"] != ident]
        await self._bewaar()

    async def zet_was(self, aan: bool) -> None:
        """De was hangt buiten, of is weer binnen."""
        self.was, self._gewaarschuwd = aan, False
        self.regen, self.regen_bekend = None, False
        await self._bewaar()
        if aan:
            self._taak(self._kijk_regen())

    async def zet_vakantie(self, aan: bool) -> None:
        """Doe alsof er iemand thuis is."""
        if not aan and self._vakantie_bezig:
            await self._lampen(list(self._plan), False)
        self.vakantie, self._vakantie_bezig, self._plan = aan, False, {}
        await self._bewaar()

    async def _knop(self, event: Event) -> None:
        actie = event.data.get("action")
        if actie == GEVONDEN and self.zoekt:
            self.zoekt = None
        elif actie == WAS_BINNEN:
            await self.zet_was(False)

    # ---- weer ----

    async def verwachting(self, uren: int) -> list[dict[str, Any]]:
        weer = self.instellingen.get("weer")
        try:
            antwoord = await self.hass.services.async_call(
                "weather",
                "get_forecasts",
                {"entity_id": weer, "type": "hourly"},
                blocking=True,
                return_response=True,
            )
        except Exception as err:  # noqa: BLE001 - zonder weer gaat de rest gewoon door
            _LOGGER.warning("Weersverwachting lezen lukt niet: %s", err)
            return []
        nu = dt_util.utcnow()
        return [
            u
            for u in (antwoord or {}).get(weer, {}).get("forecast", [])
            if u.get("temperature") is not None
            and nu - timedelta(hours=1)
            < dt_util.parse_datetime(u["datetime"])
            <= nu + timedelta(hours=uren)
        ]

    async def _regen(self, nu: datetime) -> tuple[bool, datetime | None]:
        """Of het bekend is, en regen binnen een uur. Eerst de buienradar, anders per uur."""
        try:
            async with async_get_clientsession(self.hass).get(
                REGEN_URL,
                params={
                    "lat": f"{self.hass.config.latitude:.2f}",
                    "lon": f"{self.hass.config.longitude:.2f}",
                },
                timeout=ClientTimeout(total=15),
            ) as antwoord:
                antwoord.raise_for_status()
                tekst = await antwoord.text()
            if "|" in tekst:
                return True, regen_om(tekst, nu)
        except (ClientError, TimeoutError) as err:
            _LOGGER.debug("Buienradar lezen lukt niet: %r", err)
        uren = await self.verwachting(1)
        for uur in uren:
            if (uur.get("precipitation") or 0) >= 0.1:
                return True, max(dt_util.parse_datetime(uur["datetime"]), nu)
        return bool(uren), None

    async def _kijk_regen(self, _: datetime | None = None) -> None:
        if not self.was:
            return
        nu = dt_util.utcnow()
        bekend, om = await self._regen(nu)
        regen = f"{dt_util.as_local(om):%H:%M}" if om else None
        if (regen, bekend) != (self.regen, self.regen_bekend):
            self.regen, self.regen_bekend = regen, bekend
            async_dispatcher_send(self.hass, SIGNAL_MEER)
        if om is None:
            self._gewaarschuwd = False
            return
        if self._gewaarschuwd or not self.was or not 7 <= dt_util.as_local(nu).hour < 23:
            return
        self._gewaarschuwd = True
        for telefoon in self.thuis.telefoons():
            await self.thuis.stuur(
                telefoon,
                "De was hangt nog buiten",
                f"Rond {regen} gaat het regenen.",
                {
                    "tag": f"{DOMAIN}_was",
                    "url": "/ons-huis",
                    **DRINGEND,
                    "actions": [{"action": WAS_BINNEN, "title": "De was is binnen"}],
                },
            )

    # ---- vaste berichten ----

    def moet(self, soort: str, klok: str, nu: datetime, uren: int = 2) -> bool:
        """Eén keer per dag, op tijd of hoogstens een paar uur later."""
        begin = datetime.combine(nu.date(), time.fromisoformat(klok), nu.tzinfo)
        return (
            begin <= nu < begin + timedelta(hours=uren)
            and self._gedaan.get(soort) != nu.date().isoformat()
        )

    async def klaar(self, soort: str, nu: datetime) -> None:
        self._gedaan[soort] = nu.date().isoformat()
        await self._bewaar()

    async def _tik(self, _: datetime) -> None:
        nu = dt_util.now()
        weer = self.hass.states.get(self.instellingen.get("weer") or "")
        if weer is not None and weer.state in NAT:
            self._nat_op = dt_util.utcnow()
        self._kijk_fiets()
        over = [a for a in self.aftellen if a["datum"] >= nu.date().isoformat()]
        if len(over) != len(self.aftellen):
            self.aftellen = over
            await self._bewaar()
        if self.vakantie:
            await self._vakantie_tik(nu)
        o = self.opties
        if o["glad_aan"] and self.moet("glad", o["glad_tijd"], nu):
            await self.klaar("glad", nu)
            await self.async_glad()
        if o["week_aan"] and nu.weekday() == 6 and self.moet("week", o["week_tijd"], nu, 3):
            await self.klaar("week", nu)
            await self.async_week()
        if o["backup_aan"] and self.moet("backup", f"{BACKUP_UUR:02}:00", nu, 10):
            if (fout := self.backup_fout()) is not None:
                await self.klaar("backup", nu)
                if fout:
                    await self.aan_eerste("De back-up is niet gelukt", fout, "backup")

    async def aan_eerste(self, titel: str, tekst: str, tag: str) -> bool:
        telefoon = next(iter(self.thuis.telefoons()), None)
        return telefoon is not None and await self.thuis.stuur(
            telefoon, titel, tekst, {"tag": f"{DOMAIN}_{tag}"}
        )

    async def async_glad(self, proef: bool = False) -> bool:
        """Kans op gladheid. Als vast blokje blijft het op het vergrendelscherm staan."""
        was_nat = self._nat_op is not None and dt_util.utcnow() - self._nat_op < timedelta(hours=8)
        reden = glad(await self.verwachting(4), was_nat)
        if reden is None and not proef:
            return False
        if not proef:
            self._gedaan["glad_gemeld"] = dt_util.now().date().isoformat()
            self._gedaan["glad_reden"] = reden
            await self._bewaar()
        titel = "Pas op, het kan glad zijn"
        if proef:
            titel = "Proef: gladheid"
            reden = reden or "Nu geen kans op gladheid. Zo ziet het bericht eruit."
        data: dict[str, Any] = {"tag": f"{DOMAIN}_glad", "url": "/ons-huis", **DRINGEND}
        if self.opties["glad_vast"]:
            data |= {
                "live_update": True,
                "critical_text": "Glad",
                "notification_icon": "mdi:snowflake-alert",
                "notification_icon_color": "#7FD1FF",
            }
        gelukt = False
        for telefoon in self.thuis.telefoons():
            gelukt |= await self.thuis.stuur(telefoon, titel, reden, data)
        return gelukt

    def vandaag_glad(self, nu: datetime) -> bool:
        """Of er vandaag al voor gladheid is gewaarschuwd."""
        return self._gedaan.get("glad_gemeld") == nu.date().isoformat()

    def glad_reden(self, nu: datetime) -> str:
        """Waarom het vandaag glad kan zijn, of leeg."""
        return self._gedaan.get("glad_reden", "") if self.vandaag_glad(nu) else ""

    def backup_fout(self) -> str | None:
        """Leeg als het goed is, een tekst als het fout ging, niets als het onbekend is."""
        for entry in self.hass.config_entries.async_entries("proxmoxve"):
            if entry.state is not ConfigEntryState.LOADED:
                continue
            try:
                for knoop in entry.runtime_data.data.values():
                    if not knoop.backups:
                        return "Er is nog geen back-up gevonden op de server."
                    taak = knoop.backups[0]
                    if taak.endtime is None:
                        return ""
                    klaar = dt_util.as_local(dt_util.utc_from_timestamp(taak.endtime))
                    status = str(taak.status)
                    if status != "OK" and not status.startswith("WARNINGS"):
                        return f"De kopie van {klaar:%d-%m om %H:%M} gaf een fout: {status[:120]}"
                    if dt_util.now() - klaar > timedelta(hours=36):
                        return (
                            f"De laatste kopie is van {klaar:%d-%m om %H:%M}. "
                            "Zit de harde schijf er nog aan?"
                        )
                    return ""
            except (AttributeError, KeyError, TypeError) as err:
                _LOGGER.warning("Back-up lezen lukt niet: %r", err)
        return None

    def backup_stand(self) -> str:
        """Voor het instelscherm."""
        fout = self.backup_fout()
        if fout is None:
            return "Proxmox is nog niet gekoppeld, dus de back-up wordt nog niet bekeken."
        return fout or "De laatste back-up is goed."

    async def async_week(self, proef: bool = False) -> bool:
        """Zon, verbruik en kosten van deze week."""
        nu = dt_util.now()
        begin = dt_util.start_of_local_day(nu.date() - timedelta(days=nu.weekday()))
        tekst = await self._week(begin, nu)
        if tekst is None:
            if not proef:
                return False
            tekst = "Er zijn nog geen cijfers van deze week."
        gelukt = False
        for telefoon in self.thuis.telefoons():
            gelukt |= await self.thuis.stuur(
                telefoon,
                "Proef: jullie week in energie" if proef else "Jullie week in energie",
                tekst,
                {"tag": f"{DOMAIN}_week", "url": "/energy"},
            )
        return gelukt

    async def _week(self, begin: datetime, nu: datetime) -> str | None:
        c = await cijfers(self.hass, self.instellingen, begin, nu)
        if c is None:
            return None
        zinnen = [f"Zon: {nl(c['zon'], 1)} kWh. Verbruik: {nl(c['verbruik'], 1)} kWh stroom"]
        zinnen[0] += f" en {nl(c['gas'], 1)} m³ gas." if c["met_gas"] else "."
        if c["eigen"] is not None:
            zinnen.append(f"Van de zon gebruikten jullie {round(c['eigen'] * 100)}% zelf.")
        if c["kosten"] is not None:
            zinnen.append(f"Kosten ongeveer €\u00a0{nl(c['kosten'], 2)}, zonder vaste kosten.")
            if not c["volledig"]:
                zinnen.append("Niet van alle uren was de prijs al bekend.")
        return " ".join(zinnen)

    # ---- lampen ----

    async def _lampen(self, lampen: list[str], aan: bool) -> None:
        if lampen:
            await self.hass.services.async_call(
                "light", "turn_on" if aan else "turn_off", {"entity_id": lampen}
            )

    def _binnen(self) -> list[str]:
        """Lampen binnen: niet aan de achterkant van het huis, en de rest van de Hue Bridge."""
        eigen = {lamp["id"]: lamp.get("kant") for lamp in self.instellingen.get("lampen") or []}
        uit = [i for i, kant in eigen.items() if kant != "achter" and self.hass.states.get(i)]
        for regel in er.async_get(self.hass).entities.values():
            staat = self.hass.states.get(regel.entity_id)
            if (
                regel.domain == "light"
                and regel.platform == "hue"
                and regel.hidden_by is None
                and regel.entity_id not in eigen
                and staat is not None
                and not staat.attributes.get("is_hue_group")
            ):
                uit.append(regel.entity_id)
        return uit

    async def _vakantie_tik(self, nu: datetime) -> None:
        if self.thuis.iedereen_weg() is not True:
            return
        lampen = self._binnen()
        onder = get_astral_event_date(self.hass, "sunset", nu.date())
        if onder is None:
            return
        plan = vakantieplan(nu.date(), dt_util.as_local(onder), lampen, self.hass.config.location_name)
        self._vakantie_bezig = True
        for lamp in lampen:
            aan = any(a <= nu < b for a, b, i in plan if i == lamp)
            if self._plan.get(lamp, False) != aan:
                self._plan[lamp] = aan
                await self._lampen([lamp], aan)

    def _kijk_fiets(self) -> None:
        """Onthoud wie er net nog fietste, volgens de telefoon."""
        for user_id, staat in self._activiteiten().items():
            if staat.lower() in ("cycling", "on_bicycle", "fietsen"):
                self._fiets[user_id] = dt_util.utcnow()
            elif staat.lower() in ("automotive", "in_vehicle"):
                self._auto[user_id] = dt_util.utcnow()

    def _net(self, lijst: dict[str, datetime], user_id: str) -> bool:
        return user_id in lijst and dt_util.utcnow() - lijst[user_id] <= FIETS_GELDIG

    def _met_auto(self, user_id: str) -> bool:
        """Of iemand net nog reed. Wie daarna nog fietste, kwam op de fiets."""
        if not self._net(self._auto, user_id):
            return False
        return not (
            self._net(self._fiets, user_id) and self._fiets[user_id] > self._auto[user_id]
        )

    async def _aankomst(self, persoon: Any) -> None:
        """Iemand is thuis: kijk welke lampen daarbij horen en onthoud waarom."""
        await asyncio.sleep(AANKOMST_WACHT)
        user_id = persoon.attributes.get("user_id") or ""
        self._kijk_fiets()
        telefoon = self._activiteiten().get(user_id, "niets")
        zon = self.hass.states.get("sun.sun")
        if zon is None or zon.state != "below_horizon":
            uitkomst = "het was nog licht"
        elif self._met_auto(user_id):
            await self._voor(persoon)
            uitkomst = "met de auto, dus buiten bleef het licht uit"
        elif await self._tuin():
            uitkomst = "buitenlampen aangezet"
        else:
            uitkomst = "buitenlampen waren al aan of niet bereikbaar"
        self._gedaan[f"aankomst_{user_id}"] = (
            f"{persoon.name} kwam {dt_util.now():%d-%m om %H:%M} thuis: {uitkomst} "
            f"(telefoon meldde: {telefoon})."
        )
        await self._bewaar()

    def _activiteiten(self) -> dict[str, str]:
        van = {
            e.entry_id: e.data.get("user_id")
            for e in self.hass.config_entries.async_entries("mobile_app")
        }
        gebruikers = set(self.thuis.telefoons().values())
        uit = {}
        for regel in er.async_get(self.hass).entities.values():
            if regel.platform != "mobile_app" or not regel.unique_id.endswith("_activity"):
                continue
            staat = self.hass.states.get(regel.entity_id)
            user_id = van.get(regel.config_entry_id)
            if user_id in gebruikers and staat is not None:
                if staat.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                    uit[user_id] = staat.state
        return uit

    def fiets_stand(self) -> str:
        """Voor het instelscherm."""
        bekend = self._activiteiten()
        zonder = [
            self.thuis.naam(u) or "?" for u in self.thuis.telefoons().values() if u not in bekend
        ]
        laatst = "".join(
            f"\n\n{self._gedaan[k]}"
            for u in self.thuis.telefoons().values()
            if (k := f"aankomst_{u}") in self._gedaan
        )
        if zonder:
            return (
                "Of iemand met de auto of de fiets komt, is nog niet te zien bij " + " en ".join(zonder) + ". "
                "Zet in de app bij Sensoren de sensor Activity aan." + laatst
            )
        return "Fiets en auto herkennen werkt bij jullie allebei." + laatst

    async def _persoon(self, event: Event) -> None:
        """Iemand komt thuis, of gaat weg van het werk."""
        oud, nieuw = event.data["old_state"], event.data["new_state"]
        if oud is None or nieuw is None or oud.state == nieuw.state:
            return
        onzeker = (STATE_UNKNOWN, STATE_UNAVAILABLE)
        if oud.state in onzeker or nieuw.state in onzeker:
            return
        if nieuw.state == STATE_HOME:
            if self.vakantie and self._vakantie_bezig:
                await self.zet_vakantie(False)
                await self.aan_eerste(
                    "Welkom thuis", "De vakantiestand is weer uitgezet.", "vakantie"
                )
            self._taak(self._aankomst(nieuw))
            return
        await self._van_werk(oud.state, nieuw)

    async def _tuin(self) -> bool:
        """In het donker thuis, niet met de auto: even licht achter het huis."""
        lampen = [
            lamp["id"]
            for lamp in self.instellingen.get("lampen") or []
            if lamp.get("kant") == "achter"
            and (staat := self.hass.states.get(lamp["id"])) is not None
            and staat.state == "off"
        ]
        if not lampen:
            return False
        await self._lampen(lampen, True)

        async def weer_uit() -> None:
            await asyncio.sleep(TUIN_MINUTEN * 60)
            aan = [i for i in lampen if self.hass.states.is_state(i, STATE_ON)]
            await self._lampen(aan, False)

        self._taak(weer_uit())
        return True

    async def _voor(self, persoon: Any) -> None:
        """In het donker met de auto in een leeg huis: licht in de woonkamer."""
        if not self.opties["auto_aan"] or self.thuis.anderen_thuis(persoon) is not False:
            return
        lampen = [
            lamp["id"]
            for lamp in self.instellingen.get("lampen") or []
            if lamp.get("kant") != "achter" and self.hass.states.is_state(lamp["id"], "off")
        ]
        await self._lampen(lampen, True)

    async def _van_werk(self, was: str, persoon: Any) -> None:
        o = self.opties
        zone = self.hass.states.get(o["onderweg_zone"])
        nu = dt_util.now()
        if (
            persoon.entity_id != o["onderweg_wie"]
            or zone is None
            or was.lower() != zone.name.lower()
            or nu.time() < time.fromisoformat(o["onderweg_vanaf"])
            or self._gedaan.get("onderweg") == nu.date().isoformat()
        ):
            return
        await self.klaar("onderweg", nu)
        try:
            await self.thuis.reis.async_vertrek(persoon.attributes.get("user_id"), vanzelf=True)
        except HomeAssistantError as err:
            _LOGGER.warning("Onderweg melden lukt niet: %s", err)


@callback
def zones(hass: HomeAssistant) -> dict[str, str]:
    """Plekken op de kaart, behalve thuis."""
    return {
        z.entity_id: z.name for z in hass.states.async_all("zone") if z.entity_id != "zone.home"
    }
