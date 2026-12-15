"""OpenAQ v3 client: real PM2.5 readings from monitoring stations (in India
mostly CPCB and state board monitors). Needs a free key (explore.openaq.org),
sent as the X-API-Key header. Free tier: 60 requests a minute, 2,000 an hour."""

from __future__ import annotations

import threading
import time
from datetime import datetime, timedelta, timezone

import httpx
import pandas as pd

from . import APP_VERSION, REPO_URL, config
from .cities import distance_km

BASE = "https://api.openaq.org/v3"
USER_AGENT = f"MausamIQ/{APP_VERSION} (+{REPO_URL})"
MIN_GAP = 1.1  # seconds between requests, stays under 60 a minute
PM25_MAX = 1500  # readings above this are sensor faults


class OpenAQError(Exception):
    pass


_transport: httpx.BaseTransport | None = None
_last = [0.0]
_lock = threading.Lock()
_cache: dict[tuple, tuple[float, object]] = {}


def set_transport(transport: httpx.BaseTransport | None) -> None:
    global _transport
    _transport = transport
    _cache.clear()


def available() -> bool:
    return bool(config.openaq_key()) and not config.net_offline()


def _get(path: str, params: dict, ttl: int = 0) -> dict:
    key = config.openaq_key()
    if not key:
        raise OpenAQError("No OPENAQ_API_KEY set.")
    ck = (path, tuple(sorted(params.items())))
    if ttl:
        hit = _cache.get(ck)
        if hit and time.time() - hit[0] < ttl:
            return hit[1]
    for attempt in range(4):
        if _transport is None:
            with _lock:
                wait = MIN_GAP - (time.time() - _last[0])
                if wait > 0:
                    time.sleep(wait)
                _last[0] = time.time()
        try:
            with httpx.Client(timeout=httpx.Timeout(30.0, connect=10.0), transport=_transport,
                              headers={"X-API-Key": key, "User-Agent": USER_AGENT}) as c:
                r = c.get(BASE + path, params=params)
        except httpx.HTTPError as exc:
            if attempt == 3:
                raise OpenAQError(f"Could not reach OpenAQ ({type(exc).__name__}).") from exc
            continue
        if r.status_code == 429:
            reset = int(r.headers.get("x-ratelimit-reset", "30") or 30)
            if _transport is None:
                time.sleep(min(max(reset, 5), 120))
            continue
        if r.status_code >= 500 and attempt < 3:
            continue
        if r.status_code >= 400:
            raise OpenAQError(f"OpenAQ answered HTTP {r.status_code}.")
        data = r.json()
        if ttl:
            _cache[ck] = (time.time(), data)
        return data
    raise OpenAQError("OpenAQ kept refusing (rate limit).")


def stations(lat: float, lon: float, radius_m: int = 25000, recent_days: int | None = 30) -> list[dict]:
    """PM2.5 sensors near a point, reference monitors first, nearest first."""
    data = _get("/locations", {"coordinates": f"{lat:.4f},{lon:.4f}", "radius": str(min(radius_m, 25000)),
                               "limit": "100"}, ttl=6 * 3600)
    cutoff = datetime.now(timezone.utc) - timedelta(days=recent_days) if recent_days else None
    out = []
    for loc in data.get("results", []):
        coords = loc.get("coordinates") or {}
        last = ((loc.get("datetimeLast") or {}).get("utc")) or ""
        if cutoff and last:
            try:
                if datetime.fromisoformat(last.replace("Z", "+00:00")) < cutoff:
                    continue
            except ValueError:
                pass
        for s in loc.get("sensors", []):
            if (s.get("parameter") or {}).get("name") != "pm25":
                continue
            out.append({"location_id": loc.get("id"), "name": loc.get("name", ""), "sensor_id": s["id"],
                        "monitor": bool(loc.get("isMonitor")), "last": last,
                        "km": round(distance_km(lat, lon, coords.get("latitude", lat), coords.get("longitude", lon)), 1)})
    out.sort(key=lambda x: (not x["monitor"], x["km"]))
    return out


def sensor_hours(sensor_id: int, start: datetime, end: datetime) -> pd.Series:
    """Hourly PM2.5 for one sensor (UTC input), as an IST-indexed series."""
    values: dict[pd.Timestamp, float] = {}
    page = 1
    while True:
        data = _get(f"/sensors/{sensor_id}/hours", {
            "datetime_from": start.strftime("%Y-%m-%dT%H:%M:%SZ"), "datetime_to": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "limit": "1000", "page": str(page)})
        results = data.get("results", [])
        for r in results:
            v = r.get("value")
            stamp = (((r.get("period") or {}).get("datetimeFrom")) or {}).get("utc")
            if v is None or stamp is None or not (0 <= float(v) <= PM25_MAX):
                continue
            values[pd.Timestamp(stamp).tz_convert(config.TIMEZONE).floor("h")] = float(v)
        if len(results) < 1000 or page >= 60:
            break
        page += 1
    if not values:
        return pd.Series(dtype=float, name="obs_pm25")
    s = pd.Series(values, name="obs_pm25").sort_index()
    return s[~s.index.duplicated()]


def city_pm25(lat: float, lon: float, start: datetime, end: datetime, max_sensors: int = 4,
              recent_days: int | None = 30) -> tuple[pd.Series, list[dict]]:
    """Median hourly PM2.5 across the nearest stations, and the stations used."""
    found = stations(lat, lon, recent_days=recent_days)[:max_sensors]
    series = []
    used = []
    for st in found:
        try:
            s = sensor_hours(st["sensor_id"], start, end)
        except OpenAQError:
            continue
        if len(s) >= 6:
            series.append(s.rename(str(st["sensor_id"])))
            used.append(st)
    if not series:
        return pd.Series(dtype=float, name="obs_pm25"), []
    merged = pd.concat(series, axis=1).median(axis=1, skipna=True).rename("obs_pm25")
    return merged, used


def recent(lat: float, lon: float, hours: int = 72) -> tuple[pd.Series, list[dict]]:
    """Last few days of station PM2.5 for the live forecast (cached 30 minutes)."""
    key = ("recent", round(lat, 3), round(lon, 3), hours)
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < 1800:
        return hit[1]
    end = datetime.now(timezone.utc)
    result = city_pm25(lat, lon, end - timedelta(hours=hours), end, max_sensors=3, recent_days=7)
    _cache[key] = (time.time(), result)
    return result
