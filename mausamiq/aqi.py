"""India's National Air Quality Index (CPCB, 2014).

Sub-index for each pollutant by linear interpolation between breakpoints; the
AQI is the highest sub-index. Averaging: 24 hours for PM2.5, PM10, NO2 and SO2;
8 hours for O3 and CO (CO in mg/m3). Open-Meteo gives CO in µg/m3."""

from __future__ import annotations

import math

import pandas as pd

INDEX = [(0, 50), (51, 100), (101, 200), (201, 300), (301, 400), (401, 500)]
BREAKPOINTS = {
    "pm2_5": [(0, 30), (31, 60), (61, 90), (91, 120), (121, 250), (251, 500)],
    "pm10": [(0, 50), (51, 100), (101, 250), (251, 350), (351, 430), (431, 600)],
    "nitrogen_dioxide": [(0, 40), (41, 80), (81, 180), (181, 280), (281, 400), (401, 800)],
    "sulphur_dioxide": [(0, 40), (41, 80), (81, 380), (381, 800), (801, 1600), (1601, 2400)],
    "ozone": [(0, 50), (51, 100), (101, 168), (169, 208), (209, 748), (749, 1000)],
    "carbon_monoxide": [(0, 1.0), (1.1, 2.0), (2.1, 10), (10.1, 17), (17.1, 34), (34.1, 50)],  # mg/m3
}
WINDOW = {"pm2_5": 24, "pm10": 24, "nitrogen_dioxide": 24, "sulphur_dioxide": 24, "ozone": 8, "carbon_monoxide": 8}
NAMES = {"pm2_5": "PM2.5", "pm10": "PM10", "nitrogen_dioxide": "NO₂", "sulphur_dioxide": "SO₂", "ozone": "O₃",
         "carbon_monoxide": "CO"}

CATEGORIES = [
    {"key": "good", "min": 0, "max": 50, "color": "#00B050", "text": "#0B3D1E",
     "en": "Good", "hi": "अच्छा", "ur": "اچھا",
     "impact": {"en": "Minimal impact.", "hi": "न्यूनतम असर।", "ur": "کم سے کم اثر۔"}},
    {"key": "satisfactory", "min": 51, "max": 100, "color": "#92D050", "text": "#1F3A0B",
     "en": "Satisfactory", "hi": "संतोषजनक", "ur": "تسلی بخش",
     "impact": {"en": "Minor breathing discomfort for sensitive people.",
                "hi": "संवेदनशील लोगों को सांस में हल्की तकलीफ़।", "ur": "حساس لوگوں کو سانس میں ہلکی تکلیف۔"}},
    {"key": "moderate", "min": 101, "max": 200, "color": "#FFFF00", "text": "#3A3A00",
     "en": "Moderate", "hi": "मध्यम", "ur": "درمیانہ",
     "impact": {"en": "Breathing discomfort for people with lung disease, asthma or heart disease.",
                "hi": "फेफड़ों, अस्थमा या दिल के मरीज़ों को सांस में तकलीफ़।",
                "ur": "پھیپھڑوں، دمہ یا دل کے مریضوں کو سانس میں تکلیف۔"}},
    {"key": "poor", "min": 201, "max": 300, "color": "#FF9900", "text": "#3D2400",
     "en": "Poor", "hi": "ख़राब", "ur": "خراب",
     "impact": {"en": "Breathing discomfort for most people on long exposure.",
                "hi": "लंबे समय तक रहने पर ज़्यादातर लोगों को सांस में तकलीफ़।",
                "ur": "زیادہ دیر رہنے پر اکثر لوگوں کو سانس میں تکلیف۔"}},
    {"key": "very_poor", "min": 301, "max": 400, "color": "#FF0000", "text": "#FFFFFF",
     "en": "Very poor", "hi": "बहुत ख़राब", "ur": "بہت خراب",
     "impact": {"en": "Respiratory illness on prolonged exposure.",
                "hi": "लंबे समय तक रहने पर सांस की बीमारी।", "ur": "زیادہ دیر رہنے پر سانس کی بیماری۔"}},
    {"key": "severe", "min": 401, "max": 500, "color": "#C00000", "text": "#FFFFFF",
     "en": "Severe", "hi": "गंभीर", "ur": "شدید",
     "impact": {"en": "Affects healthy people and seriously affects those with existing diseases.",
                "hi": "स्वस्थ लोगों पर भी असर, बीमार लोगों पर गंभीर असर।",
                "ur": "صحت مند لوگوں پر بھی اثر، بیمار لوگوں پر شدید اثر۔"}},
]


def sub_index(pollutant: str, conc: float | None) -> float | None:
    """CPCB sub-index (0-500): I = Ilo + (Ihi - Ilo) * (C - BPlo) / (BPhi - BPlo).
    A value in the gap between two written ranges (e.g. PM2.5 30.4) belongs to the upper one."""
    if conc is None or (isinstance(conc, float) and math.isnan(conc)) or conc < 0:
        return None
    for (lo, hi), (ilo, ihi) in zip(BREAKPOINTS[pollutant], INDEX, strict=True):
        if conc <= hi:
            c = max(conc, lo)
            return round(ilo + (ihi - ilo) * (c - lo) / (hi - lo), 1)
    return 500.0


def category(aqi_value: float | None) -> dict:
    if aqi_value is None or (isinstance(aqi_value, float) and math.isnan(aqi_value)):
        return {"key": "unknown", "color": "#9AA5B1", "text": "#FFFFFF", "en": "No data", "hi": "डेटा नहीं",
                "ur": "ڈیٹا نہیں", "impact": {"en": "", "hi": "", "ur": ""}, "min": 0, "max": 0}
    v = round(aqi_value)
    return next((c for c in CATEGORIES if v <= c["max"]), CATEGORIES[-1])


def averaged(df: pd.DataFrame) -> pd.DataFrame:
    """Rolling CPCB averages for an hourly frame with Open-Meteo pollutant columns."""
    out = pd.DataFrame(index=df.index)
    for col, hours in WINDOW.items():
        if col in df:
            series = df[col].astype(float)
            if col == "carbon_monoxide":
                series = series / 1000.0  # µg/m3 -> mg/m3
            out[col] = series.rolling(hours, min_periods=max(1, int(hours * 0.75))).mean()
    return out


def aqi_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Hourly sub-indices, AQI and prominent pollutant (from rolling averages)."""
    avg = averaged(df)
    subs = pd.DataFrame({col: [sub_index(col, v) for v in avg[col]] for col in avg.columns}, index=avg.index)
    subs = subs.astype(float)
    out = subs.copy()
    out["aqi"] = subs.max(axis=1, skipna=True)
    filled = subs.fillna(-1.0)
    out["prominent"] = filled.idxmax(axis=1).where(subs.notna().any(axis=1))
    return out


def current(df: pd.DataFrame) -> dict:
    """AQI for the latest hour that has data."""
    frame = aqi_frame(df).dropna(subset=["aqi"])
    if frame.empty:
        return {"aqi": None, "prominent": None, "subs": {}, "time": None}
    row = frame.iloc[-1]
    subs = {k: row[k] for k in WINDOW if k in frame and not pd.isna(row[k])}
    return {"aqi": float(row["aqi"]), "prominent": row["prominent"], "subs": subs, "time": frame.index[-1]}


def pm25_aqi(values: pd.Series) -> pd.Series:
    """AQI from PM2.5 alone (24-hour rolling mean), for forecast charts."""
    rolled = values.rolling(24, min_periods=6).mean()
    return rolled.map(lambda v: sub_index("pm2_5", v))
