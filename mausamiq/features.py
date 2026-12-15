"""Feature engineering shared by training (scripts/train.py) and the live
forecast, so both see exactly the same inputs.

The task: at forecast time t, predict the station-measured PM2.5 at t+h
(h = 1..72 hours). Inputs known at time t:

- what CAMS (the global air-quality model) and the weather forecast say for t+h,
- calendar features of t+h,
- what the stations measured up to t, and how far CAMS was off recently.

Station features may be missing (no key, no station nearby); the model is
trained with some of them hidden so it still works without them."""

from __future__ import annotations

import numpy as np
import pandas as pd

CAMS = {"pm2_5": "cams_pm25", "pm10": "cams_pm10", "nitrogen_dioxide": "cams_no2", "ozone": "cams_o3",
        "carbon_monoxide": "cams_co", "dust": "cams_dust", "aerosol_optical_depth": "cams_aod"}
WEATHER = {"temperature_2m": "temp", "relative_humidity_2m": "rh", "dew_point_2m": "dew", "precipitation": "rain",
           "cloud_cover": "cloud", "wind_speed_10m": "wind", "surface_pressure": "pressure",
           "shortwave_radiation": "sun"}
OBS_FEATURES = ["obs_now", "obs_mean24", "obs_lag24", "obs_trend6", "obs_same_hour_yday", "bias_now", "bias_mean24",
                "ratio_mean24"]
FEATURES = (["h"] + list(CAMS.values()) + ["cams_now", "cams_mean24_ahead"] + list(WEATHER.values())
            + ["wind_u", "wind_v", "rain_6h", "wind_6h", "hour_sin", "hour_cos", "doy_sin", "doy_cos", "dow"]
            + OBS_FEATURES)

LABELS = {
    "h": "Hours ahead", "cams_pm25": "CAMS PM2.5 forecast", "cams_pm10": "CAMS PM10 forecast",
    "cams_no2": "CAMS NO₂ forecast", "cams_o3": "CAMS ozone forecast", "cams_co": "CAMS CO forecast",
    "cams_dust": "Desert dust", "cams_aod": "Haze (aerosol optical depth)", "cams_now": "CAMS PM2.5 now",
    "cams_mean24_ahead": "CAMS PM2.5, next-24 h average", "temp": "Temperature", "rh": "Humidity",
    "dew": "Dew point", "rain": "Rain", "cloud": "Cloud cover", "wind": "Wind speed", "pressure": "Air pressure",
    "sun": "Sunshine", "wind_u": "Wind from west/east", "wind_v": "Wind from south/north", "rain_6h": "Rain, last 6 h",
    "wind_6h": "Wind, last 6 h", "hour_sin": "Time of day", "hour_cos": "Time of day", "doy_sin": "Season",
    "doy_cos": "Season", "dow": "Day of week", "obs_now": "Station PM2.5 now", "obs_mean24": "Station PM2.5, last 24 h",
    "obs_lag24": "Station PM2.5 yesterday", "obs_trend6": "Station trend, last 6 h",
    "obs_same_hour_yday": "Station PM2.5, same hour yesterday", "bias_now": "How far CAMS is off now",
    "bias_mean24": "How far CAMS was off, last 24 h", "ratio_mean24": "Station ÷ CAMS, last 24 h",
}
LABELS_HI = {
    "h": "कितने घंटे आगे", "cams_pm25": "CAMS PM2.5 पूर्वानुमान", "cams_pm10": "CAMS PM10 पूर्वानुमान",
    "cams_no2": "CAMS NO₂ पूर्वानुमान", "cams_o3": "CAMS ओज़ोन पूर्वानुमान", "cams_co": "CAMS CO पूर्वानुमान",
    "cams_dust": "रेगिस्तानी धूल", "cams_aod": "धुंध (एरोसोल)", "cams_now": "अभी CAMS PM2.5",
    "cams_mean24_ahead": "CAMS PM2.5, अगले 24 घंटे का औसत", "temp": "तापमान", "rh": "नमी", "dew": "ओस बिंदु",
    "rain": "बारिश", "cloud": "बादल", "wind": "हवा की रफ़्तार", "pressure": "वायुदाब", "sun": "धूप",
    "wind_u": "पश्चिम/पूर्व की हवा", "wind_v": "दक्षिण/उत्तर की हवा", "rain_6h": "पिछले 6 घंटे की बारिश",
    "wind_6h": "पिछले 6 घंटे की हवा", "hour_sin": "दिन का समय", "hour_cos": "दिन का समय", "doy_sin": "मौसम",
    "doy_cos": "मौसम", "dow": "हफ़्ते का दिन", "obs_now": "स्टेशन PM2.5 अभी", "obs_mean24": "स्टेशन PM2.5, पिछले 24 घंटे",
    "obs_lag24": "स्टेशन PM2.5 कल", "obs_trend6": "स्टेशन रुझान, पिछले 6 घंटे", "obs_same_hour_yday": "कल इसी समय स्टेशन PM2.5",
    "bias_now": "CAMS अभी कितना ग़लत", "bias_mean24": "CAMS पिछले 24 घंटे कितना ग़लत", "ratio_mean24": "स्टेशन ÷ CAMS, 24 घंटे",
}
LABELS_UR = {
    "h": "کتنے گھنٹے آگے", "cams_pm25": "CAMS PM2.5 پیش گوئی", "cams_pm10": "CAMS PM10 پیش گوئی",
    "cams_no2": "CAMS NO₂ پیش گوئی", "cams_o3": "CAMS اوزون پیش گوئی", "cams_co": "CAMS CO پیش گوئی",
    "cams_dust": "ریگستانی گرد", "cams_aod": "دھند (ایروسول)", "cams_now": "ابھی CAMS PM2.5",
    "cams_mean24_ahead": "CAMS PM2.5، اگلے 24 گھنٹے کا اوسط", "temp": "درجہ حرارت", "rh": "نمی", "dew": "شبنم نقطہ",
    "rain": "بارش", "cloud": "بادل", "wind": "ہوا کی رفتار", "pressure": "ہوا کا دباؤ", "sun": "دھوپ",
    "wind_u": "مغرب/مشرق کی ہوا", "wind_v": "جنوب/شمال کی ہوا", "rain_6h": "پچھلے 6 گھنٹے کی بارش",
    "wind_6h": "پچھلے 6 گھنٹے کی ہوا", "hour_sin": "دن کا وقت", "hour_cos": "دن کا وقت", "doy_sin": "موسم",
    "doy_cos": "موسم", "dow": "ہفتے کا دن", "obs_now": "اسٹیشن PM2.5 ابھی", "obs_mean24": "اسٹیشن PM2.5، پچھلے 24 گھنٹے",
    "obs_lag24": "اسٹیشن PM2.5 کل", "obs_trend6": "اسٹیشن رجحان، پچھلے 6 گھنٹے", "obs_same_hour_yday": "کل اسی وقت اسٹیشن PM2.5",
    "bias_now": "CAMS ابھی کتنا غلط", "bias_mean24": "CAMS پچھلے 24 گھنٹے کتنا غلط", "ratio_mean24": "اسٹیشن ÷ CAMS، 24 گھنٹے",
}
GROUPS = {"hour_sin": "time", "hour_cos": "time", "doy_sin": "season", "doy_cos": "season"}  # merged for SHAP display


def label(feature: str, lang: str = "en") -> str:
    table = {"hi": LABELS_HI, "ur": LABELS_UR}.get(lang, LABELS)
    return table.get(feature, LABELS.get(feature, feature))


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Hourly frame -> base columns used by every horizon. `df` has Open-Meteo
    columns and optionally `obs_pm25` (station PM2.5)."""
    df = df.sort_index()
    df = df[~df.index.duplicated()]
    full = pd.date_range(df.index.min(), df.index.max(), freq="h", tz=df.index.tz)
    df = df.reindex(full)
    base = pd.DataFrame(index=df.index)
    for src, dst in {**CAMS, **WEATHER}.items():
        base[dst] = df[src].astype(float) if src in df else np.nan
    wd = np.deg2rad(df["wind_direction_10m"].astype(float)) if "wind_direction_10m" in df else np.nan
    base["wind_u"] = -base["wind"] * np.sin(wd)
    base["wind_v"] = -base["wind"] * np.cos(wd)
    base["rain_6h"] = base["rain"].rolling(6, min_periods=1).sum()
    base["wind_6h"] = base["wind"].rolling(6, min_periods=1).mean()
    base["cams_mean24_ahead"] = base["cams_pm25"][::-1].rolling(24, min_periods=6).mean()[::-1]
    idx = base.index
    base["hour_sin"] = np.sin(2 * np.pi * idx.hour / 24)
    base["hour_cos"] = np.cos(2 * np.pi * idx.hour / 24)
    doy = idx.day_of_year
    base["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
    base["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
    base["dow"] = idx.day_of_week.astype(float)
    obs = df["obs_pm25"].astype(float) if "obs_pm25" in df else pd.Series(np.nan, index=idx)
    base["obs"] = obs
    # origin-time (t) features from the stations
    base["obs_now"] = obs
    base["obs_mean24"] = obs.rolling(24, min_periods=12).mean()
    base["obs_lag24"] = obs.shift(24)
    base["obs_trend6"] = obs - obs.shift(6)
    bias = obs - base["cams_pm25"]
    base["bias_now"] = bias
    base["bias_mean24"] = bias.rolling(24, min_periods=12).mean()
    ratio = (obs.rolling(24, min_periods=12).mean() / base["cams_pm25"].rolling(24, min_periods=12).mean())
    base["ratio_mean24"] = ratio.clip(0.05, 20)
    base["cams_now"] = base["cams_pm25"]
    return base


TARGET_TIME = list(CAMS.values()) + ["cams_mean24_ahead"] + list(WEATHER.values()) + \
    ["wind_u", "wind_v", "rain_6h", "wind_6h", "hour_sin", "hour_cos", "doy_sin", "doy_cos", "dow"]
ORIGIN_TIME = ["cams_now", "obs_now", "obs_mean24", "obs_lag24", "obs_trend6", "bias_now", "bias_mean24", "ratio_mean24"]


def make(base: pd.DataFrame, horizons: list[int], origins: pd.Index | None = None) -> pd.DataFrame:
    """One row per (origin, horizon): FEATURES + origin, target_time, y (station PM2.5 at t+h, may be NaN)."""
    origins = base.index if origins is None else origins
    pos = base.index.get_indexer(origins)
    pos = pos[pos >= 0]
    n = len(base)
    tt = base[TARGET_TIME].to_numpy()
    ot = base[ORIGIN_TIME].to_numpy()
    obs = base["obs"].to_numpy()
    frames = []
    for h in horizons:
        tpos = pos + h
        ok = tpos < n
        p, q = pos[ok], tpos[ok]
        part = pd.DataFrame(tt[q], columns=TARGET_TIME)
        for j, col in enumerate(ORIGIN_TIME):
            part[col] = ot[p, j]
        same = q - 24
        part["obs_same_hour_yday"] = np.where((same <= p) & (same >= 0), obs[np.clip(same, 0, n - 1)], np.nan)
        part["h"] = float(h)
        part["origin"] = base.index[p]
        part["target_time"] = base.index[q]
        part["y"] = obs[q]
        frames.append(part)
    if not frames:
        return pd.DataFrame(columns=FEATURES + ["origin", "target_time", "y"])
    out = pd.concat(frames, ignore_index=True)
    return out[FEATURES + ["origin", "target_time", "y"]]


def hide_station_data(X: pd.DataFrame, frac: float, seed: int = 0) -> pd.DataFrame:
    """Blank the station features for a share of rows, so the model also learns the no-station case."""
    rng = np.random.default_rng(seed)
    X = X.copy()
    mask = rng.random(len(X)) < frac
    X.loc[mask, OBS_FEATURES] = np.nan
    return X
