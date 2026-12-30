"""Vragen aan Assist, zoals met Siri op de iPhone: hoe is het thuis, en lampen thuis uit."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
import logging
import re
from typing import TYPE_CHECKING, Any

from homeassistant.components.conversation import get_agent_manager
from homeassistant.const import STATE_HOME, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .thuis import Thuis, opsomming

if TYPE_CHECKING:
    from .meer import Meer

_LOGGER = logging.getLogger(__name__)

HOE = ["hoe (is|gaat) het thuis", "hoe (is|gaat) het in huis"]
UIT = [
    "[doe|zet] [alle|de] lampen thuis uit",
    "[doe|zet] thuis [alle|de] lampen uit",
]
AUTO = ["[de] auto staat op {plek}"]
GETAL = re.compile(r"-?\d{1,3}[.,]\d+")
ONBEKEND = (STATE_UNKNOWN, STATE_UNAVAILABLE)


def duur(minuten: int) -> str:
    """Zoals je het zegt."""
    uren, rest = divmod(minuten, 60)
    minuut = "1 minuut" if rest == 1 else f"{rest} minuten"
    if not uren:
        return minuut
    return f"{uren} uur en {minuut}" if rest else f"{uren} uur"


class Siri:
    """Geeft antwoord in gewone zinnen."""

    def __init__(self, hass: HomeAssistant, thuis: Thuis, meer: Meer) -> None:
        """Nog niets aangemeld."""
        self.hass = hass
        self.thuis = thuis
        self.meer = meer
        self._stop: list[Callable[[], None]] = []

    def start(self) -> None:
        """Meld de zinnen aan bij Assist."""
        beheer = get_agent_manager(self.hass)

        async def hoe(vraag: Any, _: Any) -> str:
            return self.hoe(vraag.context.user_id)

        async def uit(_: Any, __: Any) -> str:
            return await self.uit()

        async def auto(vraag: Any, _: Any) -> str:
            return await self.auto(vraag.text, vraag.context.user_id)

        self._stop = [
            beheer.register_trigger(HOE, hoe),
            beheer.register_trigger(UIT, uit),
            beheer.register_trigger(AUTO, auto),
        ]

    def stop(self) -> None:
        """Meld de zinnen weer af."""
        while self._stop:
            self._stop.pop()()

    def hoe(self, user_id: str | None) -> str:
        """Wie er thuis is, welke lampen aan zijn en wat de vaatwasser doet."""
        return " ".join(z for z in (self._wie(user_id), self._lampen(), self._vaat()) if z)

    def _wie(self, user_id: str | None) -> str:
        thuis, onbekend, zinnen, zelf = [], [], [], False
        for t in self.meer.telefoons():
            persoon = self.thuis.persoon(t["wie"])
            if persoon is None or persoon.state in ONBEKEND:
                onbekend.append(t["naam"])
            elif persoon.state == STATE_HOME:
                if t["wie"] == user_id:
                    zelf = True
                else:
                    thuis.append(t["naam"])
            elif (o := self.thuis.onderweg.get(t["wie"])) and t["wie"] != user_id:
                zinnen.append(
                    f"{t['naam']} is onderweg en rond {dt_util.as_local(o['aankomst']):%H:%M} thuis."
                )
        if zelf:
            eerste = f"Jij en {opsomming(thuis)} zijn thuis." if thuis else "Alleen jij bent thuis."
        elif thuis:
            eerste = f"{opsomming(thuis)} {'zijn' if len(thuis) > 1 else 'is'} thuis."
        else:
            eerste = "" if onbekend else "Er is niemand thuis."
        if onbekend:
            zinnen.append(f"Waar {opsomming(onbekend)} is, weet ik niet.")
        return " ".join(z for z in (eerste, *zinnen) if z)

    def _lampen(self) -> str:
        namen = self.thuis.lampnamen(self.thuis.lampen_aan())
        if not namen:
            return "Alle lampen zijn uit."
        if len(namen) == 1:
            return f"Eén lamp is aan: {namen[0]}."
        return f"Er zijn {len(namen)} lampen aan: {opsomming(namen)}."

    def _vaat(self) -> str:
        ids = self.meer.instellingen.get("vaatwasser") or {}
        staat = self.hass.states.get(ids.get("status") or "")
        if staat is None or staat.state in ONBEKEND:
            return ""
        einde = self.hass.states.get(ids.get("einde") or "")
        klaar: datetime | None = dt_util.parse_datetime(einde.state) if einde else None
        if staat.state == "run":
            if klaar and (over := round((klaar - dt_util.utcnow()).total_seconds() / 60)) > 0:
                return f"De vaatwasser is nog {duur(over)} bezig."
            return "De vaatwasser is bezig."
        return {
            "finished": "De vaatwasser is klaar.",
            "delayedstart": "De vaatwasser start later.",
            "pause": "De vaatwasser staat op pauze.",
            "actionrequired": "De vaatwasser vraagt aandacht.",
            "error": "De vaatwasser heeft een storing.",
        }.get(staat.state, "De vaatwasser staat uit.")

    async def auto(self, tekst: str, user_id: str | None) -> str:
        """De opdracht op de iPhone stuurt breedte en lengte mee, met een punt of een komma."""
        getallen = [float(g.replace(",", ".")) for g in GETAL.findall(tekst)]
        if (
            self.meer.parkeren is None
            or len(getallen) != 2
            or abs(getallen[0]) > 90
            or abs(getallen[1]) > 180
        ):
            return "Ik kan de plek van de auto niet lezen."
        try:
            thuis = await self.meer.parkeren.async_exact(user_id, (getallen[0], getallen[1]))
        except HomeAssistantError as err:
            return str(err)
        return "De auto staat thuis." if thuis else "De plek van de auto is bewaard."

    async def uit(self) -> str:
        """Alle lampen uit, en zeg welke dat waren."""
        try:
            namen = await self.thuis.async_alles_uit()
        except HomeAssistantError as err:
            _LOGGER.warning("Lampen uitzetten lukt niet: %s", err)
            return "De lampen uitzetten lukt nu niet."
        if not namen:
            return "Alle lampen waren al uit."
        return f"{opsomming(namen)} {'zijn' if len(namen) > 1 else 'is'} uit."
