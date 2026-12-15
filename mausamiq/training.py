"""Training pipeline (run weekly by GitHub Actions through scripts/train.py).

1. Collect: for each city, real hourly PM2.5 from the nearest OpenAQ stations,
   plus Open-Meteo weather (ERA5) and CAMS air-quality history.
2. Build samples: (forecast time t, horizon h) -> station PM2.5 at t+h.
3. Split by time: train | validation (early stopping, interval calibration) | test (last weeks, never seen).
4. Score on the test weeks against three baselines: raw CAMS, persistence
   (station value now) and CAMS corrected by its recent error.
5. Quality gate: the new model is saved only if it beats every baseline.

Known limit, written into the model card: in training, the 'forecast' inputs
for t+h come from archived CAMS and ERA5 values, which are closer to the truth
than a real forecast made at time t. Live skill is therefore a little lower
than the test score."""

from __future__ import annotations

import json
import platform
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import APP_VERSION, cities, openaq, openmeteo
from .features import FEATURES, OBS_FEATURES, hide_station_data, make, prepare
from .model import BUCKETS, CARD_FILE, HISTORY_FILE, MODEL_FILE, TRAIN_HORIZONS, baselines, bucket, metrics, skill

MIN_HOURS = 24 * 60  # a city needs at least 60 days of station data


@dataclass
class CityData:
    key: str
    name: str
    frame: pd.DataFrame
    stations: list[dict] = field(default_factory=list)


def collect(city_keys: list[str], days: int = 540, max_sensors: int = 3, log=print) -> list[CityData]:
    end_d = date.today() - timedelta(days=6)  # ERA5 archive runs about 5 days behind
    start_d = end_d - timedelta(days=days)
    start = datetime(start_d.year, start_d.month, start_d.day, tzinfo=timezone.utc)
    end = datetime(end_d.year, end_d.month, end_d.day, 23, tzinfo=timezone.utc)
    out: list[CityData] = []
    for key in city_keys:
        c = cities.get(key)
        try:
            obs, used = openaq.city_pm25(c.lat, c.lon, start, end, max_sensors=max_sensors, recent_days=90)
        except openaq.OpenAQError as exc:
            log(f"  {c.en}: OpenAQ problem ({exc}); skipped")
            continue
        if obs.notna().sum() < MIN_HOURS:
            log(f"  {c.en}: only {int(obs.notna().sum())} station hours; skipped")
            continue
        try:
            om = openmeteo.history(c.lat, c.lon, start_d, end_d)
        except openmeteo.DataError as exc:
            log(f"  {c.en}: Open-Meteo problem ({exc}); skipped")
            continue
        frame = om.join(obs.rename("obs_pm25"), how="left")
        log(f"  {c.en}: {int(obs.notna().sum())} station hours from {len(used)} sensor(s)")
        out.append(CityData(key, c.en, frame, used))
    return out


def samples(data: list[CityData], origin_step: int = 3) -> pd.DataFrame:
    parts = []
    for d in data:
        base = prepare(d.frame)
        origins = base.index[::origin_step]
        s = make(base, TRAIN_HORIZONS, origins)
        s = s[s["y"].notna() & s["cams_pm25"].notna()]
        s["city"] = d.key
        parts.append(s)
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def split(s: pd.DataFrame, test_days: int, val_days: int) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    last = s["target_time"].max()
    test_start = last - pd.Timedelta(days=test_days)
    val_start = test_start - pd.Timedelta(days=val_days)
    test = s[s["origin"] >= test_start]
    val = s[(s["origin"] >= val_start) & (s["target_time"] < test_start)]
    train = s[s["target_time"] < val_start]
    return train, val, test


def train(data: list[CityData], out: Path, test_days: int = 45, val_days: int = 21, mask_frac: float = 0.15,
          n_estimators: int = 800, seed: int = 42, gate: bool = True, log=print) -> dict:
    import xgboost as xgb

    s = samples(data)
    if s.empty:
        raise ValueError("No training samples.")
    tr, va, te = split(s, test_days, val_days)
    if min(len(tr), len(va), len(te)) < 200:
        raise ValueError(f"Too little data after the time split (train {len(tr)}, val {len(va)}, test {len(te)}).")
    log(f"Samples: train {len(tr):,}, validation {len(va):,}, test {len(te):,}")
    Xtr = hide_station_data(tr[FEATURES], mask_frac, seed).astype(np.float32)
    Xva = va[FEATURES].astype(np.float32)
    params = {"max_depth": 7, "eta": 0.05, "subsample": 0.8, "colsample_bytree": 0.8, "min_child_weight": 5,
              "lambda": 2.0, "tree_method": "hist", "objective": "reg:squarederror", "eval_metric": "mae",
              "seed": seed, "nthread": -1}
    dtrain = xgb.DMatrix(Xtr, label=np.log1p(tr["y"].to_numpy()), feature_names=FEATURES)
    dval = xgb.DMatrix(Xva, label=np.log1p(va["y"].to_numpy()), feature_names=FEATURES)
    booster = xgb.train(params, dtrain, num_boost_round=n_estimators, evals=[(dval, "validation")],
                        early_stopping_rounds=50, verbose_eval=False)
    best_iteration = int(getattr(booster, "best_iteration", n_estimators - 1)) + 1
    booster = booster[:best_iteration]  # keep the best trees only
    dm = lambda X: xgb.DMatrix(X[FEATURES].astype(np.float32), feature_names=FEATURES)  # noqa: E731

    # intervals: 10th / 90th percentile of validation errors (log space) per horizon bucket,
    # separately for places with and without station readings
    va_log = np.log1p(va["y"].to_numpy())
    va_err = va_log - booster.predict(dm(va))
    va_err_ns = va_log - booster.predict(dm(hide_station_data(va[FEATURES], 1.0)))
    residual_q = {}
    for lo, hi in BUCKETS:
        m = ((va["h"] >= lo) & (va["h"] <= hi)).to_numpy()
        if m.sum() >= 30:
            residual_q[f"{lo}-{hi} h"] = {
                "p10": round(float(np.quantile(va_err[m], 0.1)), 4), "p90": round(float(np.quantile(va_err[m], 0.9)), 4),
                "p10_ns": round(float(np.quantile(va_err_ns[m], 0.1)), 4),
                "p90_ns": round(float(np.quantile(va_err_ns[m], 0.9)), 4)}

    # test: compare on rows where every baseline exists
    pred = np.clip(np.expm1(booster.predict(dm(te))), 0, None)
    base = baselines(te)
    common = ~(np.isnan(base["persistence"]) | np.isnan(base["cams_bias"]))
    y = te["y"].to_numpy()
    overall = {"model": metrics(y[common], pred[common])}
    for name, b in base.items():
        overall[name] = metrics(y[common], b[common])
    by_bucket = {}
    for lo, hi in BUCKETS:
        m = common & (te["h"].between(lo, hi)).to_numpy()
        by_bucket[f"{lo}-{hi} h"] = {"model": metrics(y[m], pred[m]), "cams": metrics(y[m], base["cams"][m]),
                                     "persistence": metrics(y[m], base["persistence"][m])}
    by_city = {}
    for key, idx in te.groupby("city").groups.items():
        rows = te.index.get_indexer(idx)
        by_city[key] = {"model": metrics(y[rows], pred[rows]), "cams": metrics(y[rows], base["cams"][rows])}
    hidden = hide_station_data(te[FEATURES], 1.0)
    pred_nostation = np.clip(np.expm1(booster.predict(dm(hidden))), 0, None)
    no_station = {"model": metrics(y[common], pred_nostation[common]), "cams": metrics(y[common], base["cams"][common])}
    # coverage of the 80 % range on the test weeks (should be near 0.8)
    def _coverage(p: np.ndarray, sfx: str) -> float | None:
        inside = []
        for i, h in enumerate(te["h"].to_numpy()):
            q = residual_q.get(bucket(h))
            if q:
                lp = np.log1p(p[i])
                inside.append(np.expm1(lp + q["p10" + sfx]) <= y[i] <= np.expm1(lp + q["p90" + sfx]))
        return round(float(np.mean(inside)), 3) if inside else None

    coverage, coverage_ns = _coverage(pred, ""), _coverage(pred_nostation, "_ns")

    # global SHAP importance on a sample of test rows
    sample = te.sample(min(len(te), 5000), random_state=seed)
    contrib = booster.predict(dm(sample), pred_contribs=True)[:, :-1]
    importance = sorted(((f, round(float(v), 4)) for f, v in zip(FEATURES, np.abs(contrib).mean(axis=0), strict=True)),
                        key=lambda x: -x[1])[:15]

    mae_m = overall["model"]["mae"]
    refs = {k: overall[k]["mae"] for k in ("cams", "persistence", "cams_bias")}
    passed = all(mae_m < v for v in refs.values())
    reason = "beats all baselines" if passed else "does not beat: " + ", ".join(k for k, v in refs.items() if mae_m >= v)
    now = datetime.now(timezone.utc).isoformat(timespec="minutes")
    card = {
        "app_version": APP_VERSION, "trained_at": now, "features": FEATURES, "target": "station PM2.5 (µg/m³)",
        "horizons": TRAIN_HORIZONS, "trees": best_iteration,
        "data": {"start": str(s["origin"].min())[:10], "end": str(s["target_time"].max())[:10],
                 "samples": {"train": len(tr), "validation": len(va), "test": len(te)},
                 "cities": [{"key": d.key, "name": d.name, "station_hours": int(d.frame["obs_pm25"].notna().sum()),
                             "stations": [st["name"] for st in d.stations]} for d in data],
                 "test_days": test_days, "station_features_hidden_share": mask_frac},
        "metrics": {"overall": overall, "by_horizon": by_bucket, "by_city": by_city, "without_station_data": no_station,
                    "interval_coverage_80": coverage, "interval_coverage_80_without_station_data": coverage_ns,
                    "skill_vs_cams": skill(mae_m, refs["cams"]), "skill_vs_persistence": skill(mae_m, refs["persistence"])},
        "residual_q": residual_q, "importance": importance,
        "gate": {"passed": passed, "reason": reason, "enforced": gate},
        "versions": {"xgboost": xgb.__version__, "python": platform.python_version()},
        "limits": [
            "Trained on archived CAMS and ERA5 values for the forecast hours; real forecasts are less accurate, so "
            "live errors are somewhat larger than the test score.",
            "Station readings come from OpenAQ and can include gaps, faults and calibration differences.",
            "One model is shared by all cities; cities without nearby stations rely on CAMS plus weather only.",
        ],
    }
    out.mkdir(parents=True, exist_ok=True)
    hist_path = out / HISTORY_FILE
    hist = json.loads(hist_path.read_text(encoding="utf-8")) if hist_path.exists() else []
    hist.append({"trained_at": now, "mae_model": mae_m, "mae_cams": refs["cams"], "mae_persistence": refs["persistence"],
                 "mae_cams_bias": refs["cams_bias"], "samples": len(s), "cities": len(data), "passed": passed})
    hist_path.write_text(json.dumps(hist[-104:], indent=2), encoding="utf-8")
    if passed or not gate:
        booster.save_model(str(out / MODEL_FILE))
        (out / CARD_FILE).write_text(json.dumps(card, indent=2, default=str), encoding="utf-8")
        log(f"Saved model: MAE {mae_m} vs CAMS {refs['cams']}, persistence {refs['persistence']}, "
            f"corrected CAMS {refs['cams_bias']}")
    else:
        log(f"Quality gate failed ({reason}); the previous model is kept.")
    return card


def station_features_present(X: pd.DataFrame) -> bool:
    return bool(X[OBS_FEATURES].notna().any().any())
