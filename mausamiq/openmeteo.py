"""Open-Meteo client (free, no key, non-commercial use, CC BY 4.0).

- Weather forecast + recent past: api.open-meteo.com/v1/forecast
- Weather history (ERA5): archive-api.open-meteo.com/v1/archive
- Air quality forecast + history (CAMS): air-quality-api.open-meteo.com/v1/air-quality
- Place search: geocoding-api.open-meteo.com/v1/search

Every frame is hourly, indexed by Indian Standard Time."""

from __future__ import annotations

import threading
import time
from datetime import date

import httpx
import pandas as pd

from . import APP_VERSION, REPO_URL, config

USER_AGENT = f"MausamIQ/{APP_VERSION} (+{REPO_URL})"
TZ = config.TIMEZONE
WEATHER_VARS = ["temperature_2m", "relative_humidity_2m", "dew_point_2m", "apparent_temperature", "precipitation",
                "cloud_cover", "wind_speed_10m", "wind_direction_10m", "surface_pressure", "shortwave_radiation"]
AIR_VARS = ["pm2_5", "pm10", "carbon_monoxide", "nitrogen_dioxide", "sulphur_dioxide", "ozone", "dust", "uv_index",
            "aerosol_optical_depth"]
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
AIR_HISTORY_START = date(2022, 8, 1)  # CAMS global forecast archive on Open-Meteo


class DataError(Exception):
    """Open-Meteo could not be reached or sent an error."""


_cache: dict[tuple, tuple[float, object]] = {}
_lock = threading.Lock()
_transport: httpx.BaseTransport | None = None


def set_transport(transport: httpx.BaseTransport | None) -> None:
    global _transport
    _transport = transport
    with _lock:
        _cache.clear()


def _get(url: str, params: dict, ttl: int) -> dict:
    key = (url, tuple(sorted(params.items())))
    with _lock:
        hit = _cache.get(key)
        if hit and time.time() - hit[0] < ttl:
            return hit[1]
    if config.net_offline():
        raise DataError("Network lookups are switched off.")
    last: Exception | None = None
    for attempt in range(3):
        try:
            with httpx.Client(timeout=httpx.Timeout(30.0, connect=10.0), transport=_transport,
                              headers={"User-Agent": USER_AGENT}) as c:
                r = c.get(url, params=params)
            if r.status_code == 429 or r.status_code >= 500:
                last = DataError(f"Open-Meteo answered HTTP {r.status_code}.")
                time.sleep(1.5 * (attempt + 1) if _transport is None else 0)
                continue
            data = r.json()
            if r.status_code >= 400 or data.get("error"):
                raise DataError(str(data.get("reason") or f"HTTP {r.status_code}"))
            with _lock:
                _cache[key] = (time.time(), data)
            return data
        except (httpx.HTTPError, ValueError) as exc:
            last = DataError(f"Could not reach Open-Meteo ({type(exc).__name__}).")
    raise last or DataError("Open-Meteo did not answer.")


def _frame(data: dict, block: str = "hourly") -> pd.DataFrame:
    part = data.get(block) or {}
    if not part.get("time"):
        return pd.DataFrame()
    df = pd.DataFrame(part)
    idx = pd.to_datetime(df.pop("time"))
    df.index = idx.dt.tz_localize(TZ, ambiguous="NaT", nonexistent="shift_forward") if block == "hourly" else idx
    df.index.name = "time"
    return df.apply(pd.to_numeric, errors="coerce")


def _base(lat: float, lon: float) -> dict:
    return {"latitude": f"{lat:.4f}", "longitude": f"{lon:.4f}", "timezone": TZ}


# --------------------------------------------------------------------- live
def weather(lat: float, lon: float, past_days: int = 2, forecast_days: int = 4) -> pd.DataFrame:
    data = _get(FORECAST_URL, {**_base(lat, lon), "hourly": ",".join(WEATHER_VARS), "past_days": str(past_days),
                               "forecast_days": str(forecast_days), "wind_speed_unit": "kmh"},
                ttl=config.CACHE_MINUTES * 60)
    return _frame(data)


def air(lat: float, lon: float, past_days: int = 2, forecast_days: int = 4) -> pd.DataFrame:
    data = _get(AIR_URL, {**_base(lat, lon), "hourly": ",".join(AIR_VARS), "past_days": str(past_days),
                          "forecast_days": str(min(forecast_days, 5))}, ttl=config.CACHE_MINUTES * 60)
    return _frame(data)


def live(lat: float, lon: float, past_days: int = 2, forecast_days: int = 4) -> pd.DataFrame:
    """Weather + air quality, hourly, from `past_days` ago to `forecast_days` ahead."""
    w = weather(lat, lon, past_days, forecast_days)
    a = air(lat, lon, past_days, forecast_days)
    return w.join(a, how="outer").sort_index()


# ------------------------------------------------------------------ history
def history(lat: float, lon: float, start: date, end: date) -> pd.DataFrame:
    """Hourly weather (ERA5) + air quality (CAMS) between two dates (inclusive)."""
    start_air = max(start, AIR_HISTORY_START)
    w = _frame(_get(ARCHIVE_URL, {**_base(lat, lon), "hourly": ",".join(WEATHER_VARS), "start_date": start.isoformat(),
                                  "end_date": end.isoformat(), "wind_speed_unit": "kmh"}, ttl=12 * 3600))
    a = _frame(_get(AIR_URL, {**_base(lat, lon), "hourly": ",".join(AIR_VARS), "start_date": start_air.isoformat(),
                              "end_date": end.isoformat()}, ttl=12 * 3600))
    return w.join(a, how="outer").sort_index()


def air_history(lat: float, lon: float, start: date, end: date) -> pd.DataFrame:
    start = max(start, AIR_HISTORY_START)
    return _frame(_get(AIR_URL, {**_base(lat, lon), "hourly": "pm2_5,pm10,nitrogen_dioxide,ozone,dust",
                                 "start_date": start.isoformat(), "end_date": end.isoformat()}, ttl=12 * 3600))


# ------------------------------------------------------------------- search
def geocode(name: str, limit: int = 6) -> list[dict]:
    name = " ".join((name or "").split())[:80]
    if len(name) < 2:
        return []
    data = _get(GEO_URL, {"name": name, "count": str(limit), "language": "en", "format": "json", "countryCode": "IN"},
                ttl=24 * 3600)
    return [{"name": r.get("name", ""), "state": r.get("admin1", ""), "lat": r["latitude"], "lon": r["longitude"]}
            for r in data.get("results", []) or [] if "latitude" in r]
