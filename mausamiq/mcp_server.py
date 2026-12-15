"""MausamIQ MCP server (official MCP Python SDK).

Eight read-only tools, two resources and two prompts, for Claude Desktop,
Claude Code, VS Code, Cursor or any MCP app:

    python mcp_server.py               # stdio
    python mcp_server.py --http        # Streamable HTTP on http://127.0.0.1:8000/mcp

Places can be a preset city key ("delhi"), a place name ("Panvel") or
"lat,lon" ("19.0,73.1")."""

from __future__ import annotations

import argparse
import re
from typing import Annotated, Literal

import pandas as pd
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from . import APP_NAME, APP_VERSION, ATTRIBUTION, REPO_URL, advice, aqi, cities, forecast, model, openmeteo
from .ask import daily_table
from .cities import City

READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=True, idempotentHint=True)
OFFLINE = ToolAnnotations(readOnlyHint=True, openWorldHint=False, idempotentHint=True)
Activity = Literal["walk", "exercise", "kids", "work"]
Group = Literal["asthma", "heart", "pregnancy", "child", "elderly", "outdoor_worker"]
PlaceArg = Annotated[str, Field(description="City key (e.g. 'delhi'), a place name in India (e.g. 'Panvel'), or 'lat,lon'")]
INSTRUCTIONS = (
    "MausamIQ gives air quality (India's CPCB AQI), heat (heat index, wet-bulb, heatwave alerts), UV, dust and a 72-hour "
    "PM2.5 forecast for any place in India. Use current_conditions first, pm25_forecast for the next days, and "
    "best_outdoor_times to plan activities. Times are IST. Quote numbers as returned. MausamIQ is not an official "
    "IMD/CPCB warning service; for medical emergencies the number is 108. " + ATTRIBUTION
)
_LATLON = re.compile(r"^\s*(-?\d{1,2}(?:\.\d+)?)\s*,\s*(-?\d{1,3}(?:\.\d+)?)\s*$")


def resolve(place: str) -> City:
    place = (place or "").strip()
    if not place:
        raise ToolError("Give a place: a city key, a place name or 'lat,lon'.")
    key = place.lower().replace(" ", "_")
    if key in cities.CITIES:
        return cities.CITIES[key]
    for c in cities.CITIES.values():
        if place.lower() in (c.en.lower(), c.hi, c.ur):
            return c
    m = _LATLON.match(place)
    if m:
        lat, lon = float(m.group(1)), float(m.group(2))
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ToolError("Latitude or longitude out of range.")
        near, km = cities.nearest(lat, lon)
        return cities.custom(f"{lat:.3f}, {lon:.3f} (near {near.en}, {km:.0f} km)", lat, lon)
    try:
        found = openmeteo.geocode(place, limit=1)
    except openmeteo.DataError as exc:
        raise ToolError(f"Place search failed: {exc}") from exc
    if not found:
        raise ToolError(f"No place in India called '{place}'. Try a nearby city or 'lat,lon'.")
    r = found[0]
    return cities.custom(f"{r['name']}, {r['state']}".strip(", "), r["lat"], r["lon"], r["state"])


def _snap(place: str, stations: bool = True) -> forecast.Snapshot:
    city = resolve(place)
    try:
        return forecast.build(city, with_stations=stations)
    except openmeteo.DataError as exc:
        raise ToolError(f"Could not load data for {city.en}: {exc}") from exc


def _num(v, n: int = 1):
    return None if v is None or pd.isna(v) else round(float(v), n)


def conditions(s: forecast.Snapshot) -> dict:
    n = s.now
    a = s.aqi_now.get("aqi")
    cat = aqi.category(a)
    return {
        "place": s.city.en, "lat": s.city.lat, "lon": s.city.lon, "time_ist": f"{n['time']:%Y-%m-%d %H:%M}",
        "aqi": _num(a, 0), "aqi_category": cat["en"], "health_impact": cat["impact"]["en"],
        "main_pollutant": aqi.NAMES.get(s.aqi_now.get("prominent") or ""),
        "sub_indices": {aqi.NAMES[k]: _num(v, 0) for k, v in s.aqi_now.get("subs", {}).items()},
        "pm25_source": s.aqi_now.get("pm25_source"), "station_pm25_24h": _num(s.aqi_now.get("station_pm25_24h")),
        "temperature_c": _num(n.get("temperature_2m")), "heat_index_c": _num(n.get("heat_index")),
        "wet_bulb_c": _num(n.get("wet_bulb")), "humidity_pct": _num(n.get("relative_humidity_2m"), 0),
        "wind_kmh": _num(n.get("wind_speed_10m"), 0), "uv_index": _num(n.get("uv_index")), "dust_ugm3": _num(n.get("dust"), 0),
        "alerts": [{"date": str(x["date"]), "kind": x["kind"], "value": x["value"]} for x in s.alerts],
        "stations": [{"name": st.get("name"), "distance_km": st.get("km"), "reference_monitor": st.get("monitor")} for st in s.stations][:5],
    }


def build_server(log_level: str = "INFO") -> MCPServer:
    server = MCPServer(APP_NAME, title="MausamIQ: air, heat and weather for India", instructions=INSTRUCTIONS,
                       website_url=REPO_URL, version=APP_VERSION, log_level=log_level)

    @server.tool(annotations=READ_ONLY)
    def search_place(name: Annotated[str, Field(description="Place name in India, e.g. 'Panvel' or 'Gaya'")]) -> dict:
        """Find places in India by name: name, state, latitude and longitude. Pass 'lat,lon' to other tools."""
        if len(name.strip()) < 2:
            raise ToolError("Type at least 2 letters.")
        try:
            return {"results": openmeteo.geocode(name, limit=6)}
        except openmeteo.DataError as exc:
            raise ToolError(f"Place search failed: {exc}") from exc

    @server.tool(annotations=READ_ONLY)
    def current_conditions(place: PlaceArg) -> dict:
        """Air quality and heat right now: CPCB AQI with category and main pollutant, pollutant sub-indices,
        temperature, heat index, wet-bulb, humidity, wind, UV, desert dust, heat/UV/dust alerts for 3 days, and
        nearby monitoring stations."""
        return conditions(_snap(place))

    @server.tool(annotations=READ_ONLY)
    def pm25_forecast(place: PlaceArg,
                      hours: Annotated[int, Field(ge=6, le=72, description="How many hours ahead (6-72)")] = 72,
                      step: Annotated[int, Field(ge=1, le=6, description="Return every Nth hour")] = 3) -> dict:
        """PM2.5 forecast (µg/m³) for up to 72 hours with an 80 % range, the AQI band from the 24-hour mean, a
        day-by-day outlook (PM2.5, AQI, max/min temperature, heat index, rain) and, when the ML model is trained, the
        main drivers (SHAP). Method is 'ml', 'cams_corrected' or 'cams'."""
        s = _snap(place)
        fc = s.forecast.head(hours).iloc[::step]
        rows = [{"time_ist": f"{t:%Y-%m-%d %H:%M}", "pm25": _num(r["pred"]), "low_80": _num(r["lo"]),
                 "high_80": _num(r["hi"]), "cams_pm25": _num(r["cams"]), "aqi_24h": _num(r["aqi"], 0)}
                for t, r in fc.iterrows()]
        return {"place": s.city.en, "method": s.mode, "hourly": rows, "days": daily_table(s),
                "drivers_next_24h": [{"input": d["feature"], "effect_percent": d["percent"]} for d in s.drivers]}

    @server.tool(annotations=READ_ONLY)
    def best_outdoor_times(place: PlaceArg, activity: Activity = "walk",
                           groups: Annotated[list[Group], Field(description="Health groups to protect")] | None = None,
                           ) -> dict:
        """Best stretches in the next 3 days (05:00-22:00) for an activity, rated Good / Take care / Avoid from air,
        heat, UV and rain, stricter for sensitive groups; plus advice for now."""
        s = _snap(place)
        profile = set(groups or [])
        plan = advice.planner(s.frame, s.forecast, activity, profile)
        wins = [{"from": f"{w['start']:%Y-%m-%d %H:%M}", "to": f"{w['end']:%Y-%m-%d %H:%M}",
                 "rating": advice.RATING[w["rating"]]["en"], "pm25_mean": _num(w["pm25"])}
                for w in advice.best_windows(plan, limit=5)]
        counts = plan["rating"].value_counts().to_dict() if not plan.empty else {}
        return {"place": s.city.en, "activity": activity, "groups": sorted(profile), "best_times": wins,
                "hours": {advice.RATING[k]["en"]: int(v) for k, v in counts.items()},
                "advice_now": advice.advice(s.aqi_now.get("aqi"), s.now.get("heat_index"), profile, "en")}

    @server.tool(annotations=READ_ONLY)
    def compare_cities(places: Annotated[list[str], Field(min_length=2, max_length=10,
                                                          description="2-10 city keys, names or 'lat,lon'")]) -> dict:
        """AQI now and tomorrow, and tomorrow's max temperature, for several places (CAMS + weather; no stations),
        sorted from cleanest to dirtiest air."""
        rows = []
        for p in places[:10]:
            s = _snap(p, stations=False)
            days = daily_table(s)
            rows.append({"place": s.city.en, "aqi_now": _num(s.aqi_now.get("aqi"), 0),
                         "category_now": aqi.category(s.aqi_now.get("aqi"))["en"],
                         "aqi_tomorrow": days[1].get("aqi_pm25") if len(days) > 1 else None,
                         "tmax_tomorrow": days[1].get("tmax") if len(days) > 1 else None})
        rows.sort(key=lambda r: (r["aqi_now"] is None, r["aqi_now"] or 0))
        return {"cities": rows}

    @server.tool(annotations=OFFLINE)
    def aqi_calculator(
        pm25: Annotated[float | None, Field(ge=0, description="24-hour mean PM2.5, µg/m³")] = None,
        pm10: Annotated[float | None, Field(ge=0, description="24-hour mean PM10, µg/m³")] = None,
        no2: Annotated[float | None, Field(ge=0, description="24-hour mean NO2, µg/m³")] = None,
        so2: Annotated[float | None, Field(ge=0, description="24-hour mean SO2, µg/m³")] = None,
        o3: Annotated[float | None, Field(ge=0, description="8-hour mean O3, µg/m³")] = None,
        co: Annotated[float | None, Field(ge=0, description="8-hour mean CO, mg/m³")] = None,
    ) -> dict:
        """India's National AQI (CPCB) from pollutant concentrations: sub-index for each, the AQI (highest), the
        category and its health impact."""
        values = {"pm2_5": pm25, "pm10": pm10, "nitrogen_dioxide": no2, "sulphur_dioxide": so2, "ozone": o3,
                  "carbon_monoxide": co}
        subs = {aqi.NAMES[k]: aqi.sub_index(k, v) for k, v in values.items() if v is not None}
        if not subs:
            raise ToolError("Give at least one concentration.")
        top = max(subs, key=lambda k: subs[k])
        cat = aqi.category(subs[top])
        note = "CPCB needs at least 3 pollutants including PM2.5 or PM10 for an official AQI." if len(subs) < 3 else ""
        return {"aqi": subs[top], "category": cat["en"], "health_impact": cat["impact"]["en"], "main_pollutant": top,
                "sub_indices": subs, "note": note}

    @server.tool(annotations=OFFLINE)
    def heat_stress(temperature_c: Annotated[float, Field(ge=-30, le=60)],
                    humidity_pct: Annotated[float, Field(ge=1, le=100)]) -> dict:
        """Heat index and wet-bulb temperature from temperature and humidity, with the heat category."""
        from . import heat

        hi = heat.heat_index(temperature_c, humidity_pct)
        wb = heat.wet_bulb(temperature_c, humidity_pct)
        return {"heat_index_c": hi, "wet_bulb_c": wb, "heat_category": heat.heat_category(hi)["en"],
                "humid_heat": "dangerous" if wb >= 31 else "high" if wb >= 28 else "normal"}

    @server.tool(annotations=OFFLINE)
    def forecast_model_card() -> dict:
        """How accurate MausamIQ's ML PM2.5 forecast is: training date, data, test error against CAMS and other
        baselines, interval coverage and limits. Empty if the model is not trained yet."""
        c = model.card()
        if not c:
            return {"trained": False, "note": "No model yet; forecasts use CAMS, corrected by stations when possible."}
        m = c.get("metrics", {})
        return {"trained": True, "trained_at": c.get("trained_at"), "data": c.get("data"),
                "test_overall": m.get("overall"), "without_station_data": m.get("without_station_data"),
                "interval_coverage_80": m.get("interval_coverage_80"), "skill_vs_cams": m.get("skill_vs_cams"),
                "gate": c.get("gate"), "limits": c.get("limits")}

    @server.resource("aqi://categories", name="aqi_categories", title="CPCB AQI categories",
                     description="India's AQI bands, colours and health impacts", mime_type="text/markdown")
    def aqi_categories() -> str:
        lines = ["# India National AQI (CPCB)", "", "| AQI | Category | Health impact |", "|---|---|---|"]
        lines += [f"| {c['min']}-{c['max']} | {c['en']} | {c['impact']['en']} |" for c in aqi.CATEGORIES]
        lines += ["", "PM2.5 breakpoints (24 h, µg/m³): 0-30, 31-60, 61-90, 91-120, 121-250, 250+"]
        return "\n".join(lines)

    @server.resource("city://{key}", name="city", title="Preset city",
                     description="Coordinates and names (English, Hindi, Urdu) of a preset city", mime_type="application/json")
    def city_resource(key: str) -> dict:
        c = cities.CITIES.get(key.lower())
        if not c:
            raise ToolError(f"Unknown city '{key}'. Known: {', '.join(cities.CITIES)}")
        return {"key": c.key, "en": c.en, "hi": c.hi, "ur": c.ur, "state": c.state, "lat": c.lat, "lon": c.lon}

    @server.prompt(title="Should I go outside?")
    def should_i_go_out(place: str, activity: str = "walk", lang: str = "en") -> str:
        return (f"Using MausamIQ tools, check current_conditions and best_outdoor_times for '{place}' (activity: "
                f"{activity}). Then answer in language '{lang}' in 3-5 sentences: is it a good idea now, the best time "
                "in the next 3 days, and one practical precaution. Quote the numbers from the tools.")

    @server.prompt(title="City air and heat briefing")
    def city_briefing(place: str, lang: str = "en") -> str:
        return (f"Using MausamIQ tools current_conditions and pm25_forecast for '{place}', write a short briefing in "
                f"language '{lang}': air and heat now, the next 3 days, any alerts, and who should take care. "
                "Mention that it is not an official IMD/CPCB warning.")

    return server


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="MausamIQ MCP server (air quality, heat and forecast tools).")
    parser.add_argument("--http", action="store_true", help="serve Streamable HTTP instead of stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)
    server = build_server()
    if args.http:
        print(f"MausamIQ MCP server on http://{args.host}:{args.port}/mcp  (Ctrl+C to stop)", flush=True)
        server.run("streamable-http", host=args.host, port=args.port)
    else:
        server.run("stdio")


if __name__ == "__main__":
    main()
