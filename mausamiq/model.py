"""The PM2.5 forecast model: XGBoost on log1p(PM2.5), trained on real station
readings, plus everything needed to judge it honestly (baselines, metrics,
intervals) and to explain it (SHAP values from XGBoost's own TreeSHAP)."""

from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from . import MODELS
from .aqi import sub_index
from .features import FEATURES

MODEL_FILE = "pm25_xgb.json"
CARD_FILE = "model_card.json"
HISTORY_FILE = "history.json"
BUCKETS = [(1, 6), (7, 24), (25, 48), (49, 72)]
TRAIN_HORIZONS = [1, 2, 3, 6, 9, 12, 18, 24, 30, 36, 48, 60, 72]


def bucket(h: float) -> str:
    return next(f"{lo}-{hi} h" for lo, hi in BUCKETS if lo <= h <= hi) if 1 <= h <= 72 else "other"


def band(pm25: float) -> int:
    """CPCB category index 0-5 from a PM2.5 value."""
    v = sub_index("pm2_5", pm25)
    if v is None:
        return -1
    return 0 if v <= 50 else 1 if v <= 100 else 2 if v <= 200 else 3 if v <= 300 else 4 if v <= 400 else 5


def metrics(y: np.ndarray, p: np.ndarray) -> dict:
    y, p = np.asarray(y, float), np.asarray(p, float)
    ok = ~(np.isnan(y) | np.isnan(p))
    y, p = y[ok], p[ok]
    if len(y) == 0:
        return {"n": 0}
    err = p - y
    ss = float(((y - y.mean()) ** 2).sum()) or 1.0
    return {"n": int(len(y)), "mae": round(float(np.abs(err).mean()), 2), "rmse": round(float(np.sqrt((err ** 2).mean())), 2),
            "bias": round(float(err.mean()), 2), "r2": round(1 - float((err ** 2).sum()) / ss, 3),
            "band_acc": round(float(np.mean([band(a) == band(b) for a, b in zip(y, p, strict=True)])), 3)}


def baselines(X: pd.DataFrame) -> dict[str, np.ndarray]:
    """Simple forecasts the model has to beat."""
    cams = X["cams_pm25"].to_numpy(float)
    persist = X["obs_now"].to_numpy(float)
    corrected = np.clip(cams + X["bias_mean24"].to_numpy(float), 0, None)
    corrected = np.where(np.isnan(corrected), cams, corrected)
    return {"cams": cams, "persistence": persist, "cams_bias": corrected}


@dataclass
class Forecaster:
    booster: object
    card: dict

    @property
    def residual_q(self) -> dict:
        return self.card.get("residual_q", {})

    def _dm(self, X: pd.DataFrame):
        import xgboost as xgb

        return xgb.DMatrix(X[FEATURES].astype(float), feature_names=FEATURES)

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return np.clip(np.expm1(self.booster.predict(self._dm(X))), 0, None)

    def interval(self, X: pd.DataFrame, pred: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """80 % range from the model's own past errors (log space), per horizon bucket; wider where
        there are no station readings."""
        lo, hi = np.empty(len(pred)), np.empty(len(pred))
        logp = np.log1p(pred)
        has_obs = X["obs_now"].notna().to_numpy() if "obs_now" in X else np.zeros(len(pred), bool)
        for i, h in enumerate(X["h"].to_numpy()):
            q = self.residual_q.get(bucket(h), {})
            sfx = "" if has_obs[i] else "_ns"
            lo[i] = np.expm1(logp[i] + q.get("p10" + sfx, q.get("p10", -0.35)))
            hi[i] = np.expm1(logp[i] + q.get("p90" + sfx, q.get("p90", 0.35)))
        return np.clip(lo, 0, None), hi

    def contributions(self, X: pd.DataFrame) -> pd.DataFrame:
        """SHAP values (log space) per row and feature; the last column 'bias' is the base value."""
        contrib = self.booster.predict(self._dm(X), pred_contribs=True)
        return pd.DataFrame(contrib, columns=FEATURES + ["bias"], index=X.index)


def models_dir() -> Path:
    """models/ in the repo, or MAUSAMIQ_MODELS_DIR (used by the tests)."""
    return Path(os.environ.get("MAUSAMIQ_MODELS_DIR") or MODELS)


def stamp(folder: Path | None = None) -> str:
    """Changes whenever the model in use changes (folder or file time): a cache key for live results."""
    path = folder or models_dir()
    f = path / MODEL_FILE
    return f"{path}:{f.stat().st_mtime if f.exists() else 0}"


def load(folder: Path | None = None) -> Forecaster | None:
    path = folder or models_dir()
    stamp = (path / MODEL_FILE).stat().st_mtime if (path / MODEL_FILE).exists() else 0
    return _load(str(path), stamp)


@lru_cache(maxsize=4)
def _load(folder: str, stamp: float) -> Forecaster | None:
    path = Path(folder) / MODEL_FILE
    card_path = Path(folder) / CARD_FILE
    if not path.exists() or not card_path.exists():
        return None
    try:
        import xgboost as xgb

        booster = xgb.Booster()
        booster.load_model(str(path))
        card = json.loads(card_path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 - a broken file must not break the app
        return None
    if card.get("features") != FEATURES:
        return None  # trained with another feature set: retrain needed
    return Forecaster(booster, card)


def card(folder: Path | None = None) -> dict | None:
    p = (folder or models_dir()) / CARD_FILE
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    except ValueError:
        return None


def history(folder: Path | None = None) -> list[dict]:
    p = (folder or models_dir()) / HISTORY_FILE
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
    except ValueError:
        return []


def skill(model_mae: float, ref_mae: float) -> float | None:
    if not ref_mae or math.isnan(ref_mae):
        return None
    return round(1 - model_mae / ref_mae, 3)
