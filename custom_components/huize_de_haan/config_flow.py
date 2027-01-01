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
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.selector import (
    DateSelector,
    FileSelector,
    FileSelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
    TimeSelector,
)

from .api import HaanApi, HaanAuthError, HaanError
from .avond import STANDAARD_AVOND
from .const import CONF_REFRESH_TOKEN, DOMAIN
from .dag import DAGEN, STANDAARD_DAG
from .fotos import async_fotos, async_link
from .huis import STANDAARD_HUIS, netjes
from .meer import SIGNAL_MEER, STANDAARD_BERICHTEN, zones
from .nest import async_zoek
from .reis import STANDAARD_REIS
from .scherm import bestanden_map, pak_uit
from .seintjes import STANDAARD
from .thuis import STANDAARD_WEG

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
    """Voegt eigen bestanden toe of kiest het Nest-scherm."""

    def __init__(self) -> None:
        """Nog niet gezocht."""
        self._schermen: dict[str, dict[str, Any]] = {}

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Kies wat je wilt instellen."""
        return self.async_show_menu(step_id="init", menu_options=["berichten", "dag", "avond", "reis", "huis", "server", "wifi", "weg", "seintjes", "fotos", "scherm", "bestanden"])

    async def async_step_scherm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Kies op welk scherm het dashboard komt. Een IP-adres mag ook."""
        errors: dict[str, str] = {}
        if user_input is not None:
            keuze = user_input["scherm"].strip()
            scherm = self._schermen.get(keuze)
            if scherm is None and keuze != "geen":
                scherm = next(
                    (s for s in await async_zoek(self.hass, [keuze]) if s["host"] == keuze),
                    None,
                )
            if scherm is None and keuze != "geen":
                errors["base"] = "scherm_niet_gevonden"
            else:
                opties = {k: v for k, v in self.config_entry.options.items() if k != "scherm"}
                if scherm is not None:
                    opties["scherm"] = scherm
                self.hass.config_entries.async_schedule_reload(self.config_entry.entry_id)
                return self.async_create_entry(data=opties)
        nu = self.config_entry.options.get("scherm")
        gevonden = {s["uuid"]: s for s in ([nu] if nu else [])}
        gevonden |= {s["uuid"]: s for s in await async_zoek(self.hass)}
        self._schermen = gevonden
        op_volgorde = sorted(gevonden.values(), key=lambda s: ("Hub" not in s["model"], s["naam"]))
        standaard = nu["uuid"] if nu else op_volgorde[0]["uuid"] if op_volgorde else vol.UNDEFINED
        return self.async_show_form(
            step_id="scherm",
            data_schema=vol.Schema(
                {
                    vol.Required("scherm", default=standaard): SelectSelector(
                        SelectSelectorConfig(
                            options=[
                                *(
                                    SelectOptionDict(
                                        value=s["uuid"], label=f"{s['naam']} ({s['model']})"
                                    )
                                    for s in op_volgorde
                                ),
                                SelectOptionDict(value="geen", label="Geen scherm"),
                            ],
                            custom_value=True,
                            mode=SelectSelectorMode.DROPDOWN,
                        )
                    )
                }
            ),
            errors=errors,
        )

    async def async_step_seintjes(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Wanneer er een seintje over stroom komt."""
        errors: dict[str, str] = {}
        nu = STANDAARD | self.config_entry.options.get("seintjes", {}) | (user_input or {})
        if user_input is not None:
            if user_input.pop("proef", False):
                if not await self.config_entry.runtime_data.seintjes.async_proef():
                    errors["base"] = "bericht_mislukt"
            if user_input["goedkoop"] >= user_input["duur"]:
                errors["base"] = "grenzen"
            if not errors:
                # Meteen overnemen. Herladen zou het dashboard van de tablet halen.
                self.config_entry.runtime_data.seintjes.kies(user_input)
                return self.async_create_entry(
                    data={**self.config_entry.options, "seintjes": user_input}
                )

        def getal(laag: float, hoog: float, stap: float, eenheid: str) -> NumberSelector:
            return NumberSelector(
                NumberSelectorConfig(
                    min=laag,
                    max=hoog,
                    step=stap,
                    unit_of_measurement=eenheid,
                    mode=NumberSelectorMode.BOX,
                )
            )

        return self.async_show_form(
            step_id="seintjes",
            data_schema=vol.Schema(
                {
                    vol.Required("prijs_aan", default=nu["prijs_aan"]): bool,
                    vol.Required("goedkoop", default=nu["goedkoop"]): getal(-1, 1, 0.01, "€"),
                    vol.Required("duur", default=nu["duur"]): getal(0, 3, 0.01, "€"),
                    vol.Required("zon_aan", default=nu["zon_aan"]): bool,
                    vol.Required("zon", default=nu["zon"]): getal(200, 10000, 50, "W"),
                    vol.Required("allen", default=nu["allen"]): bool,
                    vol.Required("proef", default=False): bool,
                }
            ),
            errors=errors,
        )

    async def async_step_weg(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Lampen uit als iedereen weg is."""
        errors: dict[str, str] = {}
        thuis = self.config_entry.runtime_data.thuis
        nu = STANDAARD_WEG | self.config_entry.options.get("weg", {}) | (user_input or {})
        if user_input is not None:
            if user_input.pop("proef", False) and not await thuis.async_lampen_uit(proef=True):
                errors["base"] = "bericht_mislukt"
            else:
                thuis.kies(user_input)
                return self.async_create_entry(
                    data={**self.config_entry.options, "weg": user_input}
                )
        return self.async_show_form(
            step_id="weg",
            data_schema=vol.Schema(
                {
                    vol.Required("aan", default=nu["aan"]): bool,
                    vol.Required("minuten", default=nu["minuten"]): NumberSelector(
                        NumberSelectorConfig(
                            min=5,
                            max=240,
                            step=5,
                            unit_of_measurement="min",
                            mode=NumberSelectorMode.BOX,
                        )
                    ),
                    vol.Required("proef", default=False): bool,
                }
            ),
            description_placeholders={"overzicht": thuis.overzicht()},
            errors=errors,
        )

    async def async_step_berichten(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Gladheid, weekoverzicht, back-up en onderweg van het werk."""
        errors: dict[str, str] = {}
        meer = self.config_entry.runtime_data.meer
        opties = dict(self.config_entry.options)
        nu = STANDAARD_BERICHTEN | opties.get("berichten", {}) | (user_input or {})
        if user_input is not None:
            proef = user_input.pop("proef", "geen")
            opties["berichten"] = user_input
            meer.kies(opties)
            gelukt = True
            if proef == "glad":
                gelukt = await meer.async_glad(proef=True)
            elif proef == "week":
                gelukt = await meer.async_week(proef=True)
            if gelukt:
                return self.async_create_entry(data=opties)
            errors["base"] = "bericht_mislukt"

        def keuze(waarden: dict[str, str]) -> SelectSelector:
            return SelectSelector(
                SelectSelectorConfig(
                    options=[SelectOptionDict(value=k, label=v) for k, v in waarden.items()],
                    mode=SelectSelectorMode.DROPDOWN,
                )
            )

        personen = {"geen": "Niemand"} | {
            p.entity_id: p.name for p in self.hass.states.async_all("person")
        }
        plekken = {"geen": "Nog geen plek"} | zones(self.hass)
        for sleutel, lijst in (("onderweg_wie", personen), ("onderweg_zone", plekken)):
            if nu[sleutel] not in lijst:
                nu[sleutel] = "geen"
        return self.async_show_form(
            step_id="berichten",
            data_schema=vol.Schema(
                {
                    vol.Required("glad_aan", default=nu["glad_aan"]): bool,
                    vol.Required("glad_tijd", default=nu["glad_tijd"]): TimeSelector(),
                    vol.Required("glad_vast", default=nu["glad_vast"]): bool,
                    vol.Required("week_aan", default=nu["week_aan"]): bool,
                    vol.Required("week_tijd", default=nu["week_tijd"]): TimeSelector(),
                    vol.Required("auto_aan", default=nu["auto_aan"]): bool,
                    vol.Required("backup_aan", default=nu["backup_aan"]): bool,
                    vol.Required("onderweg_wie", default=nu["onderweg_wie"]): keuze(personen),
                    vol.Required("onderweg_zone", default=nu["onderweg_zone"]): keuze(plekken),
                    vol.Required("onderweg_vanaf", default=nu["onderweg_vanaf"]): TimeSelector(),
                    vol.Required(
                        "onderweg_minuten", default=nu["onderweg_minuten"]
                    ): NumberSelector(
                        NumberSelectorConfig(
                            min=5,
                            max=180,
                            step=5,
                            unit_of_measurement="min",
                            mode=NumberSelectorMode.BOX,
                        )
                    ),
                    vol.Required("proef", default="geen"): keuze(
                        {"geen": "Niets", "glad": "Gladheid", "week": "Weekoverzicht"}
                    ),
                }
            ),
            description_placeholders={
                "backup": meer.backup_stand(),
                "fiets": meer.fiets_stand(),
            },
            errors=errors,
        )

    async def async_step_dag(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Het vandaag-kaartje en wie er op welke dag werkt."""
        dag = self.config_entry.runtime_data.dag
        opties = dict(self.config_entry.options)
        nu = STANDAARD_DAG | opties.get("dag", {})
        # De naam staat in het veld zelf, want een vertaling kan geen namen kennen.
        velden = {f"{naam} werkt op": wie for wie, naam in dag.bewoners().items()}
        if user_input is not None:
            opties["dag"] = {
                "aan": user_input["aan"],
                "van": user_input["van"],
                "tot": user_input["tot"],
                "werk": nu["werk"]
                | {wie: user_input.get(veld, []) for veld, wie in velden.items()},
            }
            dag.kies(opties["dag"])
            return self.async_create_entry(data=opties)
        dagen = SelectSelector(
            SelectSelectorConfig(
                options=[SelectOptionDict(value=d, label=d.capitalize()) for d in DAGEN],
                multiple=True,
                mode=SelectSelectorMode.LIST,
            )
        )
        return self.async_show_form(
            step_id="dag",
            data_schema=vol.Schema(
                {
                    vol.Required("aan", default=nu["aan"]): bool,
                    vol.Required("van", default=nu["van"]): TimeSelector(),
                    vol.Required("tot", default=nu["tot"]): TimeSelector(),
                }
                | {
                    vol.Optional(veld, default=nu["werk"].get(wie, [])): dagen
                    for veld, wie in velden.items()
                }
            ),
        )

    async def async_step_avond(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """De woonkamerlamp 's avonds uit, maar niet tijdens een film."""
        avond = self.config_entry.runtime_data.avond
        opties = dict(self.config_entry.options)
        nu = STANDAARD_AVOND | opties.get("avond", {})
        if user_input is not None:
            opties["avond"] = user_input
            avond.kies(user_input)
            if user_input["aan"]:
                await avond.async_oude_uit()
            return self.async_create_entry(data=opties)
        return self.async_show_form(
            step_id="avond",
            data_schema=vol.Schema(
                {
                    vol.Required("helder_aan", default=nu["helder_aan"]): bool,
                    vol.Required("helder", default=nu["helder"]): NumberSelector(
                        NumberSelectorConfig(
                            min=5,
                            max=100,
                            step=5,
                            unit_of_measurement="%",
                            mode=NumberSelectorMode.SLIDER,
                        )
                    ),
                    vol.Required("zacht", default=nu["zacht"]): NumberSelector(
                        NumberSelectorConfig(
                            min=5,
                            max=100,
                            step=5,
                            unit_of_measurement="%",
                            mode=NumberSelectorMode.SLIDER,
                        )
                    ),
                    vol.Required("zacht_vanaf", default=nu["zacht_vanaf"]): TimeSelector(),
                    vol.Required("muziek", default=nu["muziek"]): NumberSelector(
                        NumberSelectorConfig(
                            min=5,
                            max=100,
                            step=5,
                            unit_of_measurement="%",
                            mode=NumberSelectorMode.SLIDER,
                        )
                    ),
                    vol.Required("aan", default=nu["aan"]): bool,
                    vol.Required("tijd", default=nu["tijd"]): TimeSelector(),
                    vol.Required("na", default=nu["na"]): NumberSelector(
                        NumberSelectorConfig(
                            min=10,
                            max=60,
                            step=5,
                            unit_of_measurement="min",
                            mode=NumberSelectorMode.BOX,
                        )
                    ),
                }
            ),
            description_placeholders={"overzicht": avond.overzicht()},
        )

    async def async_step_reis(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """De echte reistijd en een bericht bij drukte."""
        errors: dict[str, str] = {}
        reis = self.config_entry.runtime_data.reis
        opties = dict(self.config_entry.options)
        nu = STANDAARD_REIS | opties.get("reis", {}) | (user_input or {})
        if user_input is not None:
            proef = user_input.pop("proef", False)
            kaart = user_input.pop("kaart", False)
            opties["reis"] = {**user_input, "sleutel": user_input.get("sleutel", "").strip()}
            reis.kies(opties["reis"])
            fout = await reis.async_proef() if proef else None
            if fout is None and kaart:
                fout = await reis.async_proefrit()
            if fout is None:
                return self.async_create_entry(data=opties)
            errors["base"] = fout
        return self.async_show_form(
            step_id="reis",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        "sleutel", description={"suggested_value": nu["sleutel"]}
                    ): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
                    vol.Required("file_aan", default=nu["file_aan"]): bool,
                    vol.Required("klaar_om", default=nu["klaar_om"]): TimeSelector(),
                    vol.Required("proef", default=not nu["sleutel"]): bool,
                    vol.Required("kaart", default=False): bool,
                }
            ),
            description_placeholders={"link": "https://my.tomtom.com"},
            errors=errors,
        )

    async def async_step_huis(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Vorst, storm, vaatwasser, stroom, storingen en onderhoud."""
        errors: dict[str, str] = {}
        huis = self.config_entry.runtime_data.huis
        opties = dict(self.config_entry.options)
        nu = STANDAARD_HUIS | (user_input or opties.get("huis", {}))
        if user_input is not None:
            proef = user_input.pop("proef", "geen")
            opties["huis"] = netjes(user_input)
            huis.kies(opties["huis"])
            gelukt = True
            if proef == "vorst":
                gelukt = await huis.async_vorst(morgen=True, proef=True)
            elif proef == "storm":
                gelukt = await huis.async_storm(26, proef=True)
            elif proef == "meterstanden":
                gelukt = await self.config_entry.runtime_data.jaarwisseling.async_proef()
            if gelukt:
                return self.async_create_entry(data=opties)
            errors["base"] = "bericht_mislukt"
        velden: dict[Any, Any] = {
            vol.Required(sleutel, default=nu[sleutel]): bool
            for sleutel, waarde in STANDAARD_HUIS.items()
            if isinstance(waarde, bool)
        }
        leden = {"iedereen": "Iedereen"} | self.config_entry.runtime_data.members
        velden[
            vol.Required(
                "container_voor",
                default=nu["container_voor"] if nu["container_voor"] in leden else "iedereen",
            )
        ] = SelectSelector(
            SelectSelectorConfig(
                options=[SelectOptionDict(value=k, label=v) for k, v in leden.items()],
                mode=SelectSelectorMode.DROPDOWN,
            )
        )
        for sleutel in ("ketel", "apk"):
            velden[
                vol.Optional(sleutel, description={"suggested_value": nu.get(sleutel)})
            ] = DateSelector()
        velden[vol.Required("proef", default="geen")] = SelectSelector(
            SelectSelectorConfig(
                options=[
                    SelectOptionDict(value="geen", label="Niets"),
                    SelectOptionDict(value="vorst", label="Vorst"),
                    SelectOptionDict(value="storm", label="Storm"),
                    SelectOptionDict(value="meterstanden", label="Meterstanden van nu"),
                ],
                mode=SelectSelectorMode.DROPDOWN,
            )
        )
        return self.async_show_form(
            step_id="huis",
            data_schema=vol.Schema(velden),
            errors=errors,
            description_placeholders={
                "opslag": self.config_entry.runtime_data.jaarwisseling.opslag_tekst()
            },
        )

    async def async_step_server(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """De temperatuur van de server doorgeven."""
        if user_input is not None:
            return self.async_create_entry(data=dict(self.config_entry.options))
        huis = self.config_entry.runtime_data.huis
        return self.async_show_form(
            step_id="server",
            data_schema=vol.Schema({}),
            description_placeholders={
                "opdracht": f"```\n{huis.opdracht()}\n```",
                "stand": f"De server is nu {huis.warmte} °C."
                if huis.warmte
                else "Er is nog geen temperatuur binnengekomen.",
            },
        )

    async def async_step_wifi(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """De wifi voor gasten."""
        opties = dict(self.config_entry.options)
        nu = opties.get("wifi", {})
        if user_input is not None:
            opties["wifi"] = {
                "naam": user_input.get("naam", "").strip(),
                "wachtwoord": user_input.get("wachtwoord", ""),
            }
            self.config_entry.runtime_data.meer.kies(opties)
            async_dispatcher_send(self.hass, SIGNAL_MEER)
            return self.async_create_entry(data=opties)
        return self.async_show_form(
            step_id="wifi",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        "naam", description={"suggested_value": nu.get("naam", "")}
                    ): TextSelector(),
                    vol.Optional(
                        "wachtwoord", description={"suggested_value": nu.get("wachtwoord", "")}
                    ): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
                }
            ),
        )

    async def async_step_fotos(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Laat het adres zien dat in de app op de tv moet."""
        link = await async_link(self.hass, self.config_entry)
        if user_input is not None:
            return self.async_create_entry(data=dict(self.config_entry.options))
        return self.async_show_form(
            step_id="fotos",
            data_schema=vol.Schema(
                {vol.Optional("link", default=link): TextSelector(TextSelectorConfig())}
            ),
            description_placeholders={
                "aantal": str(len(await async_fotos(self.hass))),
                "link": link,
            },
        )

    async def async_step_bestanden(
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
            step_id="bestanden",
            data_schema=vol.Schema(
                {vol.Required("bestand"): FileSelector(FileSelectorConfig(accept=".zip"))}
            ),
            errors=errors,
        )
