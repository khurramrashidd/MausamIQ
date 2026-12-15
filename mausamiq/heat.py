"""Heat: heat index, wet-bulb temperature, categories and alerts, plus UV and
dust levels. Formulas, not ML: these quantities are physics, so they are
computed directly.

- Heat index: Rothfusz regression (US National Weather Service), with its
  low-humidity and high-humidity adjustments; below 27 °C it is the simple Steadman form.
- Wet-bulb temperature: Stull (2011), valid for 5-99 % humidity and -20 to 50 °C.
- Heatwave thresholds: IMD's absolute criterion for the plains (max ≥ 45 °C heatwave,
  ≥ 47 °C severe) plus 'hot day' at 40 °C; IMD's full rule also uses departure from
  normal, which needs station normals that MausamIQ does not have.
- Hot night: minimum temperature at or above 28 °C (little relief overnight).
- Humid heat: wet-bulb at or above 28 °C is hard work for the body; 31 °C is dangerous
  for sustained activity even for healthy people."""

from __future__ import annotations

import math

import pandas as pd

HEAT_CATEGORIES = [
    {"key": "none", "max": 27, "color": "#11845C", "en": "Comfortable", "hi": "आरामदायक", "ur": "آرام دہ"},
    {"key": "caution", "max": 32, "color": "#E6C200", "en": "Caution", "hi": "सावधानी", "ur": "احتیاط"},
    {"key": "extreme_caution", "max": 41, "color": "#F29B1D", "en": "Extreme caution", "hi": "बहुत सावधानी",
     "ur": "بہت احتیاط"},
    {"key": "danger", "max": 54, "color": "#E0452B", "en": "Danger", "hi": "ख़तरा", "ur": "خطرہ"},
    {"key": "extreme_danger", "max": 999, "color": "#8B0000", "en": "Extreme danger", "hi": "अत्यधिक ख़तरा",
     "ur": "انتہائی خطرہ"},
]
UV_CATEGORIES = [
    {"max": 2.99, "key": "low", "color": "#3EA72D", "en": "Low", "hi": "कम", "ur": "کم"},
    {"max": 5.99, "key": "moderate", "color": "#FFF300", "en": "Moderate", "hi": "मध्यम", "ur": "درمیانہ"},
    {"max": 7.99, "key": "high", "color": "#F18B00", "en": "High", "hi": "ज़्यादा", "ur": "زیادہ"},
    {"max": 10.99, "key": "very_high", "color": "#E53210", "en": "Very high", "hi": "बहुत ज़्यादा", "ur": "بہت زیادہ"},
    {"max": 99, "key": "extreme", "color": "#B567A4", "en": "Extreme", "hi": "अत्यधिक", "ur": "انتہائی"},
]
DUST_CATEGORIES = [  # µg/m3 of desert dust; MausamIQ's own bands
    {"max": 49.99, "key": "low", "en": "Low", "hi": "कम", "ur": "کم"},
    {"max": 149.99, "key": "moderate", "en": "Moderate", "hi": "मध्यम", "ur": "درمیانہ"},
    {"max": 399.99, "key": "high", "en": "High", "hi": "ज़्यादा", "ur": "زیادہ"},
    {"max": 1e9, "key": "very_high", "en": "Very high", "hi": "बहुत ज़्यादा", "ur": "بہت زیادہ"},
]


def heat_index(t_c: float, rh: float) -> float:
    """Heat index in °C from air temperature (°C) and relative humidity (%)."""
    if t_c is None or rh is None or math.isnan(t_c) or math.isnan(rh):
        return float("nan")
    t = t_c * 9 / 5 + 32
    simple = 0.5 * (t + 61.0 + (t - 68.0) * 1.2 + rh * 0.094)
    if (simple + t) / 2 < 80:
        hi = simple
    else:
        hi = (-42.379 + 2.04901523 * t + 10.14333127 * rh - 0.22475541 * t * rh - 0.00683783 * t * t
              - 0.05481717 * rh * rh + 0.00122874 * t * t * rh + 0.00085282 * t * rh * rh
              - 0.00000199 * t * t * rh * rh)
        if rh < 13 and 80 <= t <= 112:
            hi -= ((13 - rh) / 4) * math.sqrt((17 - abs(t - 95)) / 17)
        elif rh > 85 and 80 <= t <= 87:
            hi += ((rh - 85) / 10) * ((87 - t) / 5)
    return round((hi - 32) * 5 / 9, 1)


def wet_bulb(t_c: float, rh: float) -> float:
    """Wet-bulb temperature (°C), Stull 2011."""
    if t_c is None or rh is None or math.isnan(t_c) or math.isnan(rh):
        return float("nan")
    rh = min(max(rh, 5.0), 99.0)
    wb = (t_c * math.atan(0.151977 * math.sqrt(rh + 8.313659)) + math.atan(t_c + rh) - math.atan(rh - 1.676331)
          + 0.00391838 * rh ** 1.5 * math.atan(0.023101 * rh) - 4.686035)
    return round(wb, 1)


def heat_category(hi_c: float) -> dict:
    if hi_c is None or math.isnan(hi_c):
        return HEAT_CATEGORIES[0]
    return next(c for c in HEAT_CATEGORIES if hi_c < c["max"])


def uv_category(uv: float | None) -> dict:
    if uv is None or (isinstance(uv, float) and math.isnan(uv)):
        return UV_CATEGORIES[0]
    return next(c for c in UV_CATEGORIES if uv <= c["max"])


def dust_category(dust: float | None) -> dict:
    if dust is None or (isinstance(dust, float) and math.isnan(dust)):
        return DUST_CATEGORIES[0]
    return next(c for c in DUST_CATEGORIES if dust <= c["max"])


def add_heat(df: pd.DataFrame) -> pd.DataFrame:
    """Add heat_index and wet_bulb columns to an hourly weather frame."""
    out = df.copy()
    if "temperature_2m" in out and "relative_humidity_2m" in out:
        out["heat_index"] = [heat_index(t, h) for t, h in zip(out["temperature_2m"], out["relative_humidity_2m"],
                                                               strict=True)]
        out["wet_bulb"] = [wet_bulb(t, h) for t, h in zip(out["temperature_2m"], out["relative_humidity_2m"],
                                                         strict=True)]
    return out


def daily_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Per-day max/min temperature, max heat index and wet-bulb, max UV."""
    d = add_heat(df)
    agg = {"temperature_2m": ["max", "min"], "heat_index": "max", "wet_bulb": "max"}
    if "uv_index" in d:
        agg["uv_index"] = "max"
    if "dust" in d:
        agg["dust"] = "max"
    g = d.groupby(d.index.date).agg(agg)
    g.columns = ["_".join(c) if isinstance(c, tuple) else c for c in g.columns]
    return g.rename(columns={"temperature_2m_max": "tmax", "temperature_2m_min": "tmin", "heat_index_max": "hi_max",
                             "wet_bulb_max": "wb_max", "uv_index_max": "uv_max", "dust_max": "dust_max"})


def alerts(df: pd.DataFrame, days_ahead: int = 3) -> list[dict]:
    """Heat alerts for today and the next days: {date, kind, value}. kind in
    severe_heatwave, heatwave, hot_day, humid_heat_danger, humid_heat, hot_night, uv_extreme, dust_high."""
    out: list[dict] = []
    if df.empty:
        return out
    today = pd.Timestamp.now(tz=df.index.tz).date() if df.index.tz is not None else df.index.max().date()
    daily = daily_summary(df)
    daily = daily[[d >= today for d in daily.index]].head(days_ahead)
    for day, row in daily.iterrows():
        tmax, tmin, wb = row.get("tmax"), row.get("tmin"), row.get("wb_max")
        if tmax is not None and not math.isnan(tmax):
            if tmax >= 47:
                out.append({"date": day, "kind": "severe_heatwave", "value": round(tmax, 1)})
            elif tmax >= 45:
                out.append({"date": day, "kind": "heatwave", "value": round(tmax, 1)})
            elif tmax >= 40:
                out.append({"date": day, "kind": "hot_day", "value": round(tmax, 1)})
        if wb is not None and not math.isnan(wb):
            if wb >= 31:
                out.append({"date": day, "kind": "humid_heat_danger", "value": round(wb, 1)})
            elif wb >= 28:
                out.append({"date": day, "kind": "humid_heat", "value": round(wb, 1)})
        if tmin is not None and not math.isnan(tmin) and tmin >= 28:
            out.append({"date": day, "kind": "hot_night", "value": round(tmin, 1)})
        uv = row.get("uv_max")
        if uv is not None and not math.isnan(uv) and uv >= 11:
            out.append({"date": day, "kind": "uv_extreme", "value": round(uv, 1)})
        dust = row.get("dust_max")
        if dust is not None and not math.isnan(dust) and dust >= 150:
            out.append({"date": day, "kind": "dust_high", "value": round(dust)})
    return out
