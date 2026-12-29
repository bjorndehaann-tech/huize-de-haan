"""Cijfers over zon, stroom, gas en kosten uit de statistieken van Home Assistant."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from statistics import mean
from typing import Any

from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import DOMAIN

PRIJZEN = {
    "af": f"sensor.{DOMAIN}_stroomprijs",
    "te": f"sensor.{DOMAIN}_terugleverprijs",
    "gas": f"sensor.{DOMAIN}_gasprijs",
}
MIN_DAGEN = 7
OPVALLEND = 1.6


async def cijfers(
    hass: HomeAssistant, bron: dict[str, Any], begin: datetime, einde: datetime
) -> dict[str, Any] | None:
    """Tel alles op, in totaal en per dag. Niets als er nog geen cijfers zijn."""
    meters = {
        "zon": (bron.get("zon") or {}).get("totaal"),
        "af": (bron.get("net") or {}).get("afname"),
        "te": (bron.get("net") or {}).get("terug"),
        "gas": bron.get("gas"),
    }
    reeks = await get_instance(hass).async_add_executor_job(
        statistics_during_period,
        hass,
        dt_util.as_utc(begin),
        dt_util.as_utc(einde),
        {i for i in (*meters.values(), *PRIJZEN.values()) if i},
        "hour",
        {"energy": "kWh", "volume": "m³"},
        {"change", "mean"},
    )
    uren = {
        k: {r["start"]: r["change"] for r in reeks.get(i, []) if r.get("change") is not None}
        for k, i in meters.items()
    }
    if not uren["af"]:
        return None
    dagen: dict[str, dict[str, float]] = {}
    for k, waarden in uren.items():
        for uur, aantal in waarden.items():
            dag = dt_util.as_local(dt_util.utc_from_timestamp(uur)).date().isoformat()
            dagen.setdefault(dag, {"zon": 0.0, "af": 0.0, "te": 0.0, "gas": 0.0})[k] += aantal
    kosten = met = zonder = 0.0
    for k, i in PRIJZEN.items():
        prijs = {r["start"]: r["mean"] for r in reeks.get(i, []) if r.get("mean") is not None}
        for uur, aantal in uren[k].items():
            if uur in prijs:
                kosten += aantal * prijs[uur] * (-1 if k == "te" else 1)
                met += abs(aantal)
            else:
                zonder += abs(aantal)
    som = {k: sum(v.values()) for k, v in uren.items()}
    return {
        **som,
        "verbruik": max(0.0, som["zon"] + som["af"] - som["te"]),
        "eigen": min(1.0, max(0.0, (som["zon"] - som["te"]) / som["zon"]))
        if som["zon"] > 1
        else None,
        "met_gas": bool(uren["gas"]),
        "kosten": kosten if met else None,
        "volledig": zonder <= met * 0.05,
        "dagen": [
            {"dag": d, **w, "verbruik": max(0.0, w["zon"] + w["af"] - w["te"])}
            for d, w in sorted(dagen.items())
        ],
    }


def opvallend(dagen: list[dict[str, Any]], gisteren: date) -> dict[str, tuple[float, float]]:
    """Stroom of gas van gisteren, als dat veel meer was dan in de weken ervoor."""
    per_dag = {d["dag"]: d for d in dagen}
    nu = per_dag.pop(gisteren.isoformat(), None)
    # De eerste dag telt niet mee, want die is meestal niet compleet.
    eerder = [d for k, d in sorted(per_dag.items()) if k < gisteren.isoformat()][1:]
    if nu is None or len(eerder) < MIN_DAGEN:
        return {}
    uit = {}
    for soort, extra in (("verbruik", 4.0), ("gas", 2.0)):
        gewoon = mean(d[soort] for d in eerder)
        if nu[soort] > gewoon * OPVALLEND and nu[soort] - gewoon > extra:
            uit[soort] = (nu[soort], gewoon)
    return uit


def maand(tekst: str | None) -> tuple[datetime, datetime]:
    """Begin en einde van een maand, zoals 2027-01. Leeg is deze maand."""
    vandaag = dt_util.now().date()
    eerste = date.fromisoformat(f"{tekst}-01") if tekst else vandaag.replace(day=1)
    volgende = (eerste + timedelta(days=32)).replace(day=1)
    return (
        dt_util.start_of_local_day(eerste),
        min(dt_util.start_of_local_day(volgende), dt_util.now()),
    )
