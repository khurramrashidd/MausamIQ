"""A synthetic but physically sensible world for the tests: hourly weather,
'true' PM2.5 (winter and night peaks, low wind and no rain make it worse),
CAMS that runs low and noisy, and stations that measure the truth with noise.
Served through fake Open-Meteo and OpenAQ endpoints."""

from __future__ import annotations

import hashlib
import math
from datetime import date, datetime, timedelta, timezone

import httpx
import numpy as np
import pandas as pd

TZ = "Asia/Kolkata"
NO_STATIONS = {"srinagar"}  # a city with no OpenAQ stations


def _seed(lat: float, lon: float) -> int:
    return int(hashlib.md5(f"{lat:.2f},{lon:.2f}".encode()).hexdigest()[:8], 16)


def world(lat: float, lon: float, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
    """Deterministic hourly world between two IST timestamps (inclusive)."""
    idx = pd.date_range(start.floor("D"), end, freq="h", tz=TZ)
    # generate from a fixed anchor so overlapping requests agree
    anchor = pd.Timestamp("2022-01-01", tz=TZ)
    hours = ((idx - anchor) / pd.Timedelta(hours=1)).to_numpy()
    s = _seed(lat, lon)
    rng_vals = np.array([(math.sin(h * 0.7311 + s % 97) * 43758.5453) % 1 for h in hours])  # cheap stable noise
    rng2 = np.array([(math.sin(h * 1.137 + s % 89) * 24634.6345) % 1 for h in hours])
    doy = idx.day_of_year.to_numpy()
    hod = idx.hour.to_numpy()
    winter = 0.5 * (1 + np.cos(2 * np.pi * (doy - 10) / 365.25))  # 1 in Jan, 0 in Jul
    temp = 26 + 8 * (1 - winter) - 6 * winter + 6 * np.sin(2 * np.pi * (hod - 9) / 24) + 3 * (rng_vals - 0.5)
    rh = np.clip(60 + 20 * np.cos(2 * np.pi * (hod - 4) / 24) * 0.5 + 15 * (rng2 - 0.5) + 10 * (1 - winter), 10, 100)
    synoptic = np.sin(2 * np.pi * hours / (24 * 4.3) + s % 7)
    wind = np.clip(8 + 6 * synoptic + 4 * np.sin(2 * np.pi * (hod - 14) / 24) + 3 * (rng_vals - 0.5), 0.3, 40)
    rain = np.where((rng2 > 0.93) & (winter < 0.6), 6 * rng_vals, 0.0)
    rain_6h = pd.Series(rain).rolling(6, min_periods=1).sum().to_numpy()
    night = 0.5 * (1 + np.cos(2 * np.pi * (hod - 1) / 24))
    base_level = 25 + (s % 40)
    true = (base_level * (1 + 2.2 * winter) * (1 + 0.6 * night) * (10 / (wind + 4)) * np.exp(-0.12 * rain_6h)
            * (0.85 + 0.3 * rng2))
    # local sources CAMS cannot see (traffic, burning, construction): slow multi-day swings
    local = 1 + 0.25 * np.sin(2 * np.pi * hours / (24 * 2.7) + s % 5) + 0.15 * np.sin(2 * np.pi * hours / (24 * 6.1) + s % 11)
    true = true * local
    true = pd.Series(true).ewm(span=5).mean().to_numpy()  # pollution builds up and clears slowly
    cams = 0.6 * true / local + 8 + 10 * (rng_vals - 0.5)
    obs = true * (0.95 + 0.1 * rng_vals)
    df = pd.DataFrame({
        "temperature_2m": temp.round(1), "relative_humidity_2m": rh.round(0), "dew_point_2m": (temp - (100 - rh) / 5).round(1),
        "apparent_temperature": (temp + 2).round(1), "precipitation": rain.round(1), "cloud_cover": (rng2 * 100).round(0),
        "wind_speed_10m": wind.round(1), "wind_direction_10m": ((hours * 3 + s) % 360).round(0),
        "surface_pressure": (1008 + 6 * winter).round(1), "shortwave_radiation": np.clip(800 * np.sin(np.pi * (hod - 6) / 12), 0, None).round(0),
        "pm2_5": np.clip(cams, 1, None).round(1), "pm10": np.clip(cams * 1.7, 2, None).round(1),
        "carbon_monoxide": (300 + 6 * cams).round(0), "nitrogen_dioxide": (10 + 0.3 * cams).round(1),
        "sulphur_dioxide": (5 + 0.05 * cams).round(1), "ozone": np.clip(60 * (1 - night) + 10, 0, None).round(1),
        "dust": (5 + 20 * rng_vals * (1 - winter)).round(1), "uv_index": np.clip(9 * np.sin(np.pi * (hod - 6) / 12), 0, None).round(1),
        "aerosol_optical_depth": (0.2 + cams / 200).round(3), "obs": np.clip(obs, 1, None).round(1),
    }, index=idx)
    return df[(df.index >= start) & (df.index <= end)]


def _now() -> pd.Timestamp:
    return pd.Timestamp.now(tz=TZ).floor("h")


def _hourly_json(df: pd.DataFrame, cols: list[str]) -> dict:
    return {"hourly": {"time": [t.strftime("%Y-%m-%dT%H:%M") for t in df.index],
                       **{c: df[c].tolist() for c in cols if c in df}}}


STATION_IDS: dict[int, tuple[float, float]] = {}


def handler(request: httpx.Request, log: list | None = None) -> httpx.Response:
    if log is not None:
        log.append(request)
    url = request.url
    p = url.params
    host = url.host
    if host in ("api.open-meteo.com", "archive-api.open-meteo.com", "air-quality-api.open-meteo.com"):
        lat, lon = float(p["latitude"]), float(p["longitude"])
        if "start_date" in p:
            start = pd.Timestamp(p["start_date"], tz=TZ)
            end = pd.Timestamp(p["end_date"], tz=TZ) + pd.Timedelta(hours=23)
        else:
            today = _now().floor("D")
            start = today - pd.Timedelta(days=int(p.get("past_days", 0)))
            end = today + pd.Timedelta(days=int(p.get("forecast_days", 7))) - pd.Timedelta(hours=1)
        cols = p["hourly"].split(",")
        return httpx.Response(200, json=_hourly_json(world(lat, lon, start, end), cols))
    if host == "geocoding-api.open-meteo.com":
        name = p.get("name", "").lower()
        if "zzz" in name:
            return httpx.Response(200, json={})
        return httpx.Response(200, json={"results": [{"name": p.get("name").title(), "admin1": "Somewhere",
                                                      "latitude": 24.5, "longitude": 80.1, "country_code": "IN"}]})
    if host == "api.openaq.org":
        if request.headers.get("X-API-Key") != "test-openaq":
            return httpx.Response(401, json={"detail": "bad key"})
        if url.path == "/v3/locations":
            lat, lon = (float(x) for x in p["coordinates"].split(","))
            if abs(lat - 34.0837) < 0.01:  # Srinagar: no stations
                return httpx.Response(200, json={"results": []})
            last = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:00:00Z")
            results = []
            for k in range(2):
                sid = _seed(lat, lon) % 100000 * 10 + k
                STATION_IDS[sid] = (lat, lon)
                results.append({"id": sid // 10, "name": f"Station {k + 1}", "isMonitor": True,
                                "coordinates": {"latitude": lat + 0.01 * k, "longitude": lon},
                                "datetimeLast": {"utc": last},
                                "sensors": [{"id": sid, "parameter": {"id": 2, "name": "pm25"}},
                                            {"id": sid + 5, "parameter": {"id": 1, "name": "pm10"}}]})
            return httpx.Response(200, json={"results": results})
        if url.path.startswith("/v3/sensors/") and url.path.endswith("/hours"):
            sid = int(url.path.split("/")[3])
            lat, lon = STATION_IDS[sid]
            start = pd.Timestamp(p["datetime_from"]).tz_convert(TZ)
            end = pd.Timestamp(p["datetime_to"]).tz_convert(TZ)
            end = min(end, _now())
            df = world(lat, lon, start, end)
            if sid % 10 == 1:
                df = df.iloc[::2]  # second station has gaps
            limit, page = int(p.get("limit", 100)), int(p.get("page", 1))
            chunk = df.iloc[(page - 1) * limit: page * limit]
            results = [{"value": float(v) + (0.5 if sid % 10 else 0), "parameter": {"name": "pm25"},
                        "period": {"datetimeFrom": {"utc": t.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")}}}
                       for t, v in zip(chunk.index, chunk["obs"], strict=True)]
            return httpx.Response(200, json={"results": results})
    return httpx.Response(404, json={"error": True, "reason": "not faked"})


def transport(log: list | None = None) -> httpx.MockTransport:
    return httpx.MockTransport(lambda r: handler(r, log))


def history_days(days: int) -> tuple[date, date]:
    end = date.today() - timedelta(days=6)
    return end - timedelta(days=days), end
