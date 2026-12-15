"""Seasonal trends for one place: the past 12 months, month by month, from
ERA5 weather and the CAMS air-quality archive (both via Open-Meteo)."""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd

from . import aqi, heat, openmeteo


def year(lat: float, lon: float, end: date | None = None, days: int = 365) -> pd.DataFrame:
    """Hourly history for the last `days` (ERA5 lags real time by about 5 days)."""
    end = end or (date.today() - timedelta(days=6))
    return openmeteo.history(lat, lon, end - timedelta(days=days - 1), end)


def monthly(hourly: pd.DataFrame) -> pd.DataFrame:
    """One row per month: temperatures, heat, rain, PM2.5 and the number of days in each air band."""
    if hourly.empty:
        return pd.DataFrame()
    h = heat.add_heat(hourly)
    daily = pd.DataFrame({
        "tmax": h["temperature_2m"].resample("D").max(),
        "tmin": h["temperature_2m"].resample("D").min(),
        "rain": h["precipitation"].resample("D").sum(min_count=1) if "precipitation" in h else None,
        "hi_max": h["heat_index"].resample("D").max(),
        "pm25": h["pm2_5"].resample("D").mean() if "pm2_5" in h else None,
        "dust": h["dust"].resample("D").max() if "dust" in h else None,
    })
    daily["aqi_pm25"] = daily["pm25"].map(lambda v: aqi.sub_index("pm2_5", v))
    m = daily.resample("MS")
    out = pd.DataFrame({
        "tmax_mean": m["tmax"].mean(), "tmax_peak": m["tmax"].max(), "tmin_mean": m["tmin"].mean(),
        "rain_total": m["rain"].sum(min_count=1), "rain_days": m["rain"].apply(lambda s: int((s >= 2.5).sum())),
        "pm25_mean": m["pm25"].mean(),
        "days_poor_or_worse": m["aqi_pm25"].apply(lambda s: int((s > 200).sum())),
        "days_good": m["aqi_pm25"].apply(lambda s: int((s <= 100).sum())),
        "hot_days": m["tmax"].apply(lambda s: int((s >= 40).sum())),
        "dusty_days": m["dust"].apply(lambda s: int((s >= 150).sum())),
        "days": m["tmax"].count(),
    })
    out = out[out["days"] >= 7].round(1)
    out.index = out.index.strftime("%Y-%m")
    return out


def hour_by_month(hourly: pd.DataFrame, column: str = "pm2_5") -> pd.DataFrame:
    """Average of `column` for each hour of the day in each month (rows month, columns hour)."""
    if hourly.empty or column not in hourly:
        return pd.DataFrame()
    s = hourly[column].dropna()
    table = s.groupby([s.index.strftime("%Y-%m").rename("ym"), s.index.hour.rename("hour")]).mean().unstack()
    table.index.name, table.columns.name = "ym", "hour"
    return table.round(1)


def highlights(m: pd.DataFrame) -> dict:
    """Simple facts for the page and the chat."""
    if m.empty:
        return {}
    out = {"months": len(m)}
    if m["pm25_mean"].notna().any():
        out["worst_air_month"] = m["pm25_mean"].idxmax()
        out["cleanest_air_month"] = m["pm25_mean"].idxmin()
        out["poor_air_days"] = int(m["days_poor_or_worse"].sum())
    out["hottest_month"] = m["tmax_mean"].idxmax()
    out["coolest_month"] = m["tmax_mean"].idxmin()
    out["peak_temperature"] = float(m["tmax_peak"].max())
    out["hot_days"] = int(m["hot_days"].sum())
    if m["rain_total"].notna().any():
        out["wettest_month"] = m["rain_total"].idxmax()
        out["rain_total"] = float(m["rain_total"].sum())
    return out
