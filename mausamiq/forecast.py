"""Live picture for one place: conditions now, alerts, and the 72-hour PM2.5
forecast (ML model if trained, otherwise CAMS, corrected by stations when it
can be), with SHAP drivers."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import aqi, heat, model, openaq, openmeteo
from .cities import City
from .features import GROUPS, label, make, prepare

HORIZONS = list(range(1, 73))


@dataclass
class Snapshot:
    city: City
    frame: pd.DataFrame  # hourly, past 3 days to 4 days ahead (weather + CAMS + obs)
    now: dict
    aqi_now: dict
    alerts: list[dict]
    forecast: pd.DataFrame  # target_time index: cams, pred, lo, hi, aqi
    mode: str  # "ml", "cams_corrected" or "cams"
    stations: list[dict] = field(default_factory=list)
    drivers: list[dict] = field(default_factory=list)
    obs_recent: pd.Series | None = None
    model_card: dict | None = None
    daily: pd.DataFrame | None = None


def _now_index(frame: pd.DataFrame) -> pd.Timestamp:
    now = pd.Timestamp.now(tz=frame.index.tz).floor("h")
    past = frame.index[frame.index <= now]
    return past.max() if len(past) else frame.index.min()


def _val(row: pd.Series, key: str):
    v = row.get(key)
    return None if v is None or (isinstance(v, float) and math.isnan(v)) else float(v)


def build(city: City, with_stations: bool = True) -> Snapshot:
    frame = openmeteo.live(city.lat, city.lon, past_days=3, forecast_days=4)
    if frame.empty:
        raise openmeteo.DataError("No data for this place.")
    obs = pd.Series(dtype=float)
    stations: list[dict] = []
    if with_stations and openaq.available():
        try:
            obs, stations = openaq.recent(city.lat, city.lon, hours=72)
        except openaq.OpenAQError:
            obs, stations = pd.Series(dtype=float), []
    if len(obs):
        frame = frame.join(obs.rename("obs_pm25"), how="left")
    frame = heat.add_heat(frame)
    t0 = _now_index(frame)
    row = frame.loc[t0]
    now = {k: _val(row, k) for k in ("temperature_2m", "relative_humidity_2m", "apparent_temperature", "heat_index",
                                     "wet_bulb", "wind_speed_10m", "wind_direction_10m", "precipitation", "uv_index",
                                     "dust", "pm2_5", "pm10", "nitrogen_dioxide", "ozone", "carbon_monoxide",
                                     "sulphur_dioxide", "cloud_cover")}
    now["time"] = t0
    upto = frame[frame.index <= t0].copy()
    station_pm = None
    if "obs_pm25" in upto and upto["obs_pm25"].tail(24).notna().sum() >= 12:
        station_pm = float(upto["obs_pm25"].tail(24).mean())
        upto["pm2_5"] = upto["obs_pm25"].combine_first(upto["pm2_5"])  # real readings where we have them
    aqi_now = aqi.current(upto)
    aqi_now["pm25_source"] = "stations" if station_pm is not None else "cams"
    aqi_now["station_pm25_24h"] = station_pm

    base = prepare(frame)
    X = make(base, HORIZONS, pd.Index([t0]))
    X = X[X["cams_pm25"].notna()].reset_index(drop=True)
    fc = model.load()
    drivers: list[dict] = []
    if fc is not None and len(X):
        pred = fc.predict(X)
        lo, hi = fc.interval(X, pred)
        mode = "ml"
        contrib = fc.contributions(X[X["h"] <= 24]) if (X["h"] <= 24).any() else None
        if contrib is not None:
            drivers = summarise_drivers(contrib, X[X["h"] <= 24])
    else:
        corrected = (X["cams_pm25"] + X["bias_mean24"]).clip(lower=0)
        has_bias = X["bias_mean24"].notna().all() and len(X)
        pred = (corrected if has_bias else X["cams_pm25"]).to_numpy(float)
        lo = hi = np.full(len(pred), np.nan)
        mode = "cams_corrected" if has_bias else "cams"
    fcst = pd.DataFrame({"cams": X["cams_pm25"].to_numpy(float), "pred": pred, "lo": lo, "hi": hi},
                        index=pd.DatetimeIndex(X["target_time"]))
    # AQI band from the 24-hour rolling mean, using past readings to start the window
    past = upto["pm2_5"].tail(23)
    rolled = pd.concat([past, fcst["pred"]]).rolling(24, min_periods=6).mean()
    fcst["aqi"] = rolled.loc[fcst.index].map(lambda v: aqi.sub_index("pm2_5", v))
    daily = fcst.groupby(fcst.index.date).agg(pred=("pred", "mean"), cams=("cams", "mean"), lo=("lo", "mean"),
                                               hi=("hi", "mean"))
    daily["aqi"] = daily["pred"].map(lambda v: aqi.sub_index("pm2_5", v))
    return Snapshot(city=city, frame=frame, now=now, aqi_now=aqi_now, alerts=heat.alerts(frame), forecast=fcst,
                    mode=mode, stations=stations, drivers=drivers,
                    obs_recent=frame["obs_pm25"].dropna() if "obs_pm25" in frame else None,
                    model_card=fc.card if fc else None, daily=daily)


def summarise_drivers(contrib: pd.DataFrame, X: pd.DataFrame, top: int = 6) -> list[dict]:
    """Average SHAP value per feature over the next 24 hours (log space ≈ % change)."""
    c = contrib.drop(columns=["bias"]).mean()
    grouped: dict[str, float] = {}
    for f, v in c.items():
        g = GROUPS.get(f, f)
        grouped[g] = grouped.get(g, 0.0) + float(v)
    out = []
    for f, v in sorted(grouped.items(), key=lambda kv: -abs(kv[1]))[:top]:
        src = next((k for k, g in GROUPS.items() if g == f), f)
        value = float(X[src].mean()) if src in X and X[src].notna().any() else None
        out.append({"feature": src, "effect": round(v, 4), "percent": round((math.exp(v) - 1) * 100, 1),
                    "value": None if value is None else round(value, 1)})
    return out


def driver_text(d: dict, lang: str = "en") -> str:
    name = label(d["feature"], lang)
    if d["feature"] in GROUPS:
        name = {"time": {"en": "Time of day", "hi": "दिन का समय", "ur": "دن کا وقت"},
                "season": {"en": "Season", "hi": "मौसम", "ur": "موسم"}}[GROUPS[d["feature"]]][lang if lang in
                                                                                                   ("en", "hi", "ur") else "en"]
    return name
