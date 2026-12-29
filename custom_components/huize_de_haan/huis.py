"""Berichten over het huis: vorst, storm, vaatwasser, stroomstoring, storingen en onderhoud."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta
import logging
import re
from secrets import token_hex
from typing import TYPE_CHECKING, Any

from aiohttp.web import Request, Response

from homeassistant.components import webhook
from homeassistant.const import (
    EVENT_HOMEASSISTANT_STOP,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .energie import cijfers, opvallend
from .meer import DRINGEND, nl
from .thuis import opsomming
from .weer import temperaturen, zonkracht

if TYPE_CHECKING:
    from .coordinator import HaanCoordinator

_LOGGER = logging.getLogger(__name__)

STANDAARD_HUIS: dict[str, Any] = {
    "vorst_aan": True,
    "storm_aan": True,
    "vaatwasser_aan": True,
    "stroom_aan": True,
    "storing_aan": True,
    "onderhoud_aan": True,
    "container_aan": True,
    "container_voor": "",
    "uitruimen_aan": True,
    "verbruik_aan": True,
    "panelen_aan": True,
    "oudnieuw_aan": True,
    "opslag_aan": True,
    "warm_aan": True,
}
ONBEKEND = (STATE_UNAVAILABLE, STATE_UNKNOWN)
GEEN_WEER = "Het bericht werkt, maar de weersverwachting is nu niet te lezen."
KRAB_TOT = 1.0
STORM_KMH = 75
HARTSLAG = timedelta(minutes=5)
STORING_NA = timedelta(hours=1)
MAANDELIJKS = ("Rookmelders testen", "Droger goed schoonmaken")
CONTAINER = "Container buiten zetten"
UITRUIMEN = "Vaatwasser uitruimen"
WARM = 85
PANEEL_DAGEN = 21
PANEEL_MINDER = 0.8
# Kilowattuur per m2 in drie weken. In de donkere maanden is er te weinig zon om te vergelijken.
PANEEL_ZON = 35.0
SIGNAL_SERVER = f"{DOMAIN}_server"
OPDRACHT = """cat > /usr/local/bin/haan-warmte <<'EOF'
#!/bin/sh
# Stuurt elke 5 minuten de temperatuur van de processor naar Home Assistant.
t=0
for f in /sys/class/hwmon/hwmon*; do
  case "$(cat $f/name)" in coretemp|k10temp) ;; *) continue ;; esac
  for i in $f/temp*_input; do v=$(cat $i); [ "$v" -gt "$t" ] && t=$v; done
done
[ "$t" -gt 0 ] && wget -q -T 10 -O /dev/null --post-data="$((t/1000))" ADRES
EOF
chmod 755 /usr/local/bin/haan-warmte
echo '*/5 * * * * root /usr/local/bin/haan-warmte' > /etc/cron.d/haan-warmte
/usr/local/bin/haan-warmte && echo Gelukt"""
JAARLIJKS = {"ketel": "Ketelbeurt plannen", "apk": "APK van de auto plannen"}


def krabben(uren: list[dict[str, Any]], dag: date) -> dict[str, Any] | None:
    """Het koudste uur tussen vijf en negen, als de ruiten dan bevroren kunnen zijn."""
    ochtend = [
        u
        for u in uren
        if (moment := dt_util.as_local(dt_util.parse_datetime(u["datetime"]))).date() == dag
        and 5 <= moment.hour <= 8
    ]
    if not ochtend:
        return None
    koudst = min(ochtend, key=lambda u: u["temperature"])
    return koudst if koudst["temperature"] <= KRAB_TOT else None


def storm(uren: list[dict[str, Any]]) -> tuple[datetime, float] | None:
    """De zwaarste windstoot, als die zwaar genoeg is."""
    stoten = [
        (u.get("wind_gust_speed") or 0, dt_util.as_local(dt_util.parse_datetime(u["datetime"])))
        for u in uren
    ]
    if not stoten:
        return None
    hardst, moment = max(stoten, key=lambda s: s[0])
    return (moment, hardst) if hardst >= STORM_KMH else None


def rendement(dagen: list[dict[str, Any]], kracht: dict[str, float]) -> float | None:
    """Opbrengst per kWh zon op het dak, over dagen waarvan beide bekend zijn."""
    samen = [(d["zon"], kracht[d["dag"]]) for d in dagen if d["dag"] in kracht and d["zon"] > 0]
    zon = sum(k for _, k in samen)
    if len(samen) < PANEEL_DAGEN - 3 or zon < PANEEL_ZON:
        return None
    return sum(z for z, _ in samen) / zon


def container(tekst: str, morgen: date) -> str | None:
    """Welke container er morgen langs komt. De sensor zegt: Morgen, 30-12-2026: Gft."""
    datum = re.search(r"(\d{2})-(\d{2})-(\d{4})", tekst or "")
    if datum is None or f"{datum[3]}-{datum[2]}-{datum[1]}" != morgen.isoformat():
        return None
    return tekst.rpartition(":")[2].strip() or None


def duur(tijd: timedelta) -> str:
    """Ongeveer hoe lang."""
    minuten = max(1, round(tijd.total_seconds() / 60))
    if minuten < 90:
        return f"{minuten} minuten"
    return f"{nl(minuten / 60)} uur"


class Huis:
    """Let op het huis en vertelt het als er iets is."""

    def __init__(
        self, hass: HomeAssistant, coordinator: HaanCoordinator, opties: dict[str, Any]
    ) -> None:
        """Onthoud de keuzes."""
        self.hass = hass
        self.coordinator = coordinator
        self.meer = coordinator.meer
        self.thuis = coordinator.thuis
        self.opties = STANDAARD_HUIS | opties
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}_huis")
        self._data: dict[str, Any] = {}
        self._weg: dict[str, datetime] = {}
        self._gemeld: set[str] = set()
        self.warmte: int | None = None
        self._warm = 0
        self._stop: list[Callable[[], None]] = []

    def kies(self, opties: dict[str, Any]) -> None:
        """Neem nieuwe keuzes over."""
        self.opties = STANDAARD_HUIS | opties

    async def async_start(self) -> None:
        """Begin met kijken."""
        self._data = await self._store.async_load() or {}
        leefde = dt_util.parse_datetime(self._data.get("leeft") or "")
        if leefde is not None and not self._data.get("netjes", True):
            self._data["uitval"] = [leefde.isoformat(), dt_util.utcnow().isoformat()]
        self._data.setdefault("webhook", token_hex(24))
        await self._hartslag()
        webhook.async_register(
            self.hass,
            DOMAIN,
            "Temperatuur van de server",
            self._data["webhook"],
            self._warmte,
            local_only=True,
            allowed_methods=["POST"],
        )
        self._stop = [
            lambda: webhook.async_unregister(self.hass, self._data["webhook"]),
            async_track_time_interval(self.hass, self._tik, timedelta(minutes=1)),
            async_track_time_interval(self.hass, self._hartslag, HARTSLAG),
            self.hass.bus.async_listen(EVENT_HOMEASSISTANT_STOP, self._einde),
        ]
        vaatwasser = (self.meer.instellingen.get("vaatwasser") or {}).get("status")
        if vaatwasser:
            self._stop.append(
                async_track_state_change_event(self.hass, [vaatwasser], self._vaatwasser)
            )

    async def async_einde(self) -> None:
        """Stop met kijken. Dit was de bedoeling, dus geen stroomstoring."""
        while self._stop:
            self._stop.pop()()
        await self._einde()

    async def _einde(self, _: Event | None = None) -> None:
        self._data |= {"leeft": dt_util.utcnow().isoformat(), "netjes": True}
        await self._store.async_save(self._data)

    async def _hartslag(self, _: datetime | None = None) -> None:
        self._data |= {"leeft": dt_util.utcnow().isoformat(), "netjes": False}
        await self._store.async_save(self._data)

    async def _iedereen(self, titel: str, tekst: str, tag: str, **data: Any) -> bool:
        gelukt = False
        for telefoon in self.thuis.telefoons():
            gelukt |= await self.thuis.stuur(
                telefoon, titel, tekst, {"tag": f"{DOMAIN}_{tag}", "url": "/ons-huis", **data}
            )
        return gelukt

    async def _tik(self, _: datetime) -> None:
        nu = dt_util.now()
        o = self.opties
        await self._uitval(nu)
        if self._data.get("vaat_wacht") and 7 <= nu.hour < 22:
            self._data.pop("vaat_wacht")
            await self._hartslag()
            await self._vaat_klaar()
        if o["vorst_aan"]:
            if self.meer.moet("vorst_avond", "20:00", nu):
                await self.meer.klaar("vorst_avond", nu)
                await self.async_vorst(morgen=True)
            if self.meer.moet("vorst", "06:05", nu):
                await self.meer.klaar("vorst", nu)
                # Bij kans op gladheid is er net al een bericht geweest.
                if not self.meer.vandaag_glad(nu):
                    await self.async_vorst(morgen=False)
        if o["storm_aan"]:
            for soort, klok, uren in (("storm_ochtend", "07:30", 14), ("storm_avond", "18:30", 26)):
                if self.meer.moet(soort, klok, nu):
                    await self.meer.klaar(soort, nu)
                    await self.async_storm(uren)
        if o["storing_aan"]:
            await self._storing(nu)
        if o["onderhoud_aan"] and self.meer.moet("onderhoud", "10:00", nu, 10):
            await self.meer.klaar("onderhoud", nu)
            await self._onderhoud(nu.date())

        if o["container_aan"] and self.meer.moet("container", "16:00", nu, 6):
            # Zolang de sensor niets weet, komt er over een minuut een nieuwe poging.
            if await self._container(nu.date() + timedelta(days=1)):
                await self.meer.klaar("container", nu)
        if o["verbruik_aan"] and self.meer.moet("verbruik", "08:15", nu, 4):
            await self.meer.klaar("verbruik", nu)
            await self._verbruik(nu.date() - timedelta(days=1))
        if o["panelen_aan"] and self.meer.moet("panelen", "09:10", nu, 6):
            await self.meer.klaar("panelen", nu)
            await self._panelen(nu.date() - timedelta(days=1))

    # ---- klusjes ----

    async def _klus(self, titel: str, voor: str = "") -> bool:
        """Zet een klusje stil op de lijst, als het er nog niet op staat."""
        if any(
            str(t.get("title", "")).lower() == titel.lower() and t.get("status") != "done"
            for t in self.coordinator.data.tasks
        ):
            return False
        try:
            await self.coordinator.async_klusje(titel, voor, None, True, stil=True)
        except HomeAssistantError as err:
            _LOGGER.warning("Klusje %s toevoegen lukt niet: %s", titel, err)
            return False
        return True

    async def _container(self, morgen: date) -> bool:
        sensor = (self.meer.instellingen.get("afval") or {}).get("eerst")
        staat = self.hass.states.get(sensor) if sensor else None
        if staat is None or staat.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return False
        if soort := container(staat.state, morgen):
            await self._klus(f"{CONTAINER}: {soort}", self.opties["container_voor"])
        return True

    # ---- verbruik ----

    async def _verbruik(self, gisteren: date) -> None:
        begin = dt_util.start_of_local_day(gisteren - timedelta(days=15))
        einde = dt_util.start_of_local_day(gisteren + timedelta(days=1))
        c = await cijfers(self.hass, self.meer.instellingen, begin, einde)
        temp = await temperaturen(self.hass, begin.date(), gisteren) if c else {}
        if c is None or not (meer := opvallend(c["dagen"], gisteren, temp)):
            return
        zinnen = []
        if "verbruik" in meer:
            was, gewoon = meer["verbruik"]
            zinnen.append(f"Gisteren {nl(was, 1)} kWh stroom, normaal is dat {nl(gewoon, 1)} kWh.")
        if "gas" in meer:
            was, gewoon = meer["gas"]
            zinnen.append(
                f"Gisteren {nl(was, 1)} m³ gas, terwijl {nl(gewoon, 1)} m³ "
                + ("bij die temperatuur hoort." if temp else "normaal is.")
            )
        await self.meer.aan_eerste("Opvallend veel verbruikt", " ".join(zinnen), "verbruik")

    # ---- zonnepanelen ----

    async def _panelen(self, gisteren: date) -> None:
        """Leveren ze drie weken lang duidelijk minder dan eerder bij evenveel zon?"""
        begin = gisteren - timedelta(days=PANEEL_DAGEN - 1)
        zon = self.meer.instellingen.get("zon") or {}
        c = await cijfers(
            self.hass,
            self.meer.instellingen,
            dt_util.start_of_local_day(begin),
            dt_util.start_of_local_day(gisteren + timedelta(days=1)),
        )
        if c is None:
            return
        kracht = await zonkracht(
            self.hass, begin, gisteren, zon.get("richting", -90), zon.get("helling", 35)
        )
        deel = rendement(c["dagen"], kracht)
        if deel is None:
            return
        beste = max(deel, self._data.get("panelen_beste", 0.0))
        self._data["panelen_beste"] = beste
        laatst = self._data.get("panelen_gemeld")
        if deel < beste * PANEEL_MINDER and (
            laatst is None or gisteren - date.fromisoformat(laatst) > timedelta(days=60)
        ):
            self._data["panelen_gemeld"] = gisteren.isoformat()
            await self._klus("Zonnepanelen schoonmaken")
            await self.meer.aan_eerste(
                "Zonnepanelen vies?",
                f"Ze leveren al drie weken ongeveer {round((1 - deel / beste) * 100)}% minder "
                "dan eerder bij evenveel zon. Schoonmaken staat op de lijst.",
                "panelen",
            )
        await self._hartslag()

    # ---- server ----

    def opdracht(self) -> str:
        """Wat er in Proxmox geplakt moet worden."""
        api = self.hass.config.api
        adres = f"http://{api.local_ip}:{api.port}/api/webhook/{self._data['webhook']}"
        return OPDRACHT.replace("ADRES", adres)

    async def _warmte(self, _: HomeAssistant, __: str, request: Request) -> Response:
        tekst = (await request.text()).strip()
        if not tekst.isdigit() or not 0 < int(tekst) < 130:
            return Response(status=400)
        self.warmte = int(tekst)
        async_dispatcher_send(self.hass, SIGNAL_SERVER)
        # Twee metingen achter elkaar, want een piek van een paar seconden is gewoon.
        if self.warmte < WARM - 10:
            self._warm = 0
        elif self.warmte >= WARM:
            self._warm += 1
            if self._warm == 2 and self.opties["warm_aan"]:
                await self.meer.aan_eerste(
                    "De server wordt te warm",
                    f"De ThinkCentre is {self.warmte} °C. Geef hem meer lucht of zet hem op een koelere plek.",
                    "warm",
                )
        return Response(text="ok")

    # ---- weer ----

    async def async_vorst(self, morgen: bool, proef: bool = False) -> bool:
        """Ruiten krabben, de avond ervoor of 's ochtends."""
        dag = dt_util.now().date() + timedelta(days=1 if morgen else 0)
        uren = await self.meer.verwachting(16 if morgen else 4)
        koud = krabben(uren, dag)
        if koud is None:
            if not proef:
                return False
            tekst = "Geen vorst verwacht. Zo ziet het bericht eruit." if uren else GEEN_WEER
        else:
            klok = f"{dt_util.as_local(dt_util.parse_datetime(koud['datetime'])):%H:%M}"
            graden = f"Rond {klok} is het {nl(koud['temperature'])} °C."
            tekst = f"{graden} " + (
                "Zet je wekker vijf minuten eerder."
                if morgen
                else "Trek er vijf minuten extra voor uit."
            )
        titel = "Morgen ruiten krabben" if morgen else "Ruiten krabben"
        return await self._iedereen(f"Proef: {titel.lower()}" if proef else titel, tekst, "vorst")

    async def async_storm(self, uren: int, proef: bool = False) -> bool:
        """Zware windstoten op komst. Niet twee keer over dezelfde storm."""
        verwacht = await self.meer.verwachting(uren)
        hard = storm(verwacht)
        nu = dt_util.utcnow()
        if hard is None:
            if not proef:
                return False
            tekst = "Geen storm verwacht. Zo ziet het bericht eruit." if verwacht else GEEN_WEER
        else:
            vorige = dt_util.parse_datetime(self._data.get("storm") or "")
            if not proef and vorige is not None and nu - vorige < timedelta(hours=20):
                return False
            moment, snelheid = hard
            dag = "vandaag" if moment.date() == dt_util.now().date() else "morgen"
            tekst = (
                f"Windstoten tot {nl(snelheid)} km/u, het hardst {dag} rond {moment:%H:%M}. "
                "Zet de tuinmeubels vast."
            )
            if not proef:
                self._data["storm"] = nu.isoformat()
                await self._hartslag()
        return await self._iedereen(
            "Proef: storm" if proef else "Storm op komst", tekst, "storm", **DRINGEND
        )

    # ---- vaatwasser ----

    async def _vaatwasser(self, event: Event) -> None:
        oud, nieuw = event.data["old_state"], event.data["new_state"]
        if (
            not self.opties["vaatwasser_aan"]
            or oud is None
            or nieuw is None
            or nieuw.state != "finished"
            or oud.state in ("finished", *ONBEKEND)
        ):
            return
        if 7 <= dt_util.now().hour < 22:
            await self._vaat_klaar()
        else:
            self._data["vaat_wacht"] = True
            await self._hartslag()
        if self.opties["uitruimen_aan"]:
            await self._klus(UITRUIMEN)

    async def _vaat_klaar(self) -> None:
        await self._iedereen("De vaatwasser is klaar", "Hij kan uitgeruimd worden.", "vaatwasser")

    # ---- stroom en storingen ----

    async def _uitval(self, nu: datetime) -> None:
        """Vertel over een stroomstoring, maar niet midden in de nacht."""
        if not (uitval := self._data.get("uitval")) or not 7 <= nu.hour < 23:
            return
        self._data.pop("uitval")
        await self._hartslag()
        if not self.opties["stroom_aan"]:
            return
        begin, einde = (dt_util.as_local(dt_util.parse_datetime(u)) for u in uitval)
        lang = einde - begin
        dag = "" if begin.date() == nu.date() else f" op {begin:%d-%m}"
        tekst = (
            f"De server viel{dag} rond {begin:%H:%M} onverwacht uit, ongeveer {duur(lang)}. "
            "Waarschijnlijk was de stroom weg."
        )
        if lang >= timedelta(hours=4):
            tekst += " Controleer de vriezer."
        await self._iedereen("De stroom was weg", tekst, "stroom")

    def _apparaten(self) -> dict[str, str]:
        bron = self.meer.instellingen
        uit = {}
        zon = self.hass.states.get("sun.sun")
        # 's Nachts geven de panelen niets door, dat hoort zo.
        if zon is not None and (zon.attributes.get("elevation") or 0) > 10:
            uit[(bron.get("zon") or {}).get("vermogen")] = "de zonnepanelen"
        uit[(bron.get("net") or {}).get("vermogen")] = "de P1-meter"
        for lamp in bron.get("lampen") or []:
            uit[lamp["id"]] = lamp["naam"]
        for regel in er.async_get(self.hass).entities.values():
            if (
                regel.domain == "light"
                and regel.platform == "hue"
                and regel.hidden_by is None
                and regel.entity_id not in uit
                and (staat := self.hass.states.get(regel.entity_id)) is not None
                and not staat.attributes.get("is_hue_group")
            ):
                uit[regel.entity_id] = staat.name
        return {i: naam for i, naam in uit.items() if i and self.hass.states.get(i)}

    async def _storing(self, nu: datetime) -> None:
        apparaten = self._apparaten()
        weg = {i for i in apparaten if self.hass.states.get(i).state in ONBEKEND}
        self._weg = {i: self._weg.get(i, nu) for i in weg}
        self._gemeld &= weg
        nieuw = [i for i in weg - self._gemeld if nu - self._weg[i] >= STORING_NA]
        if not nieuw or not 8 <= nu.hour < 22:
            return
        self._gemeld.update(nieuw)
        namen = opsomming(sorted(apparaten[i] for i in nieuw))
        werkwoord = "geven" if len(nieuw) > 1 or "panelen" in namen else "geeft"
        await self.meer.aan_eerste(
            "Geen verbinding",
            f"{namen[0].upper()}{namen[1:]} {werkwoord} al een uur niets door.",
            "storing",
        )

    # ---- onderhoud ----

    async def _onderhoud(self, vandaag: date) -> None:
        klussen = []
        if vandaag.weekday() == 5 and vandaag.day <= 7:
            klussen += MAANDELIJKS
        gehad = self._data.setdefault("onderhoud", {})
        for sleutel, titel in JAARLIJKS.items():
            datum = self.opties.get(sleutel)
            if not datum or gehad.get(sleutel) == datum:
                continue
            if vandaag >= date.fromisoformat(datum) - timedelta(days=30):
                gehad[sleutel] = datum
                klussen.append(titel)
        if not klussen:
            return
        await self._hartslag()
        nieuw = [titel for titel in klussen if await self._klus(titel)]
        if nieuw:
            await self._iedereen(
                "Onderhoud in huis", f"Op de lijst gezet: {opsomming(nieuw)}.", "onderhoud"
            )


@callback
def netjes(invoer: dict[str, Any]) -> dict[str, Any]:
    """Laat lege datums weg."""
    return {k: v for k, v in invoer.items() if v not in (None, "")}
