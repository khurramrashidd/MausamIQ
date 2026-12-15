"""Test setup: fully offline. Open-Meteo and OpenAQ are answered by the
synthetic world in synth.py, the AI chain is off (built-in rules) unless a
test scripts it, and a small model is trained once on synthetic data."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent
for p in (ROOT, TESTS):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

os.environ["MAUSAMIQ_AI_OFFLINE"] = "1"
os.environ["OPENAQ_API_KEY"] = "test-openaq"
KEYS = ("POLLINATIONS_API_KEY", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN", "GROQ_API_KEY", "GEMINI_API_KEY")
for _k in KEYS:
    os.environ[_k] = ""
MODEL_DIR = Path(tempfile.mkdtemp(prefix="mausamiq_model_"))
EMPTY_DIR = Path(tempfile.mkdtemp(prefix="mausamiq_nomodel_"))
os.environ["MAUSAMIQ_MODELS_DIR"] = str(MODEL_DIR)

import mausamiq.config as _cfg  # noqa: E402

_real_get_secret = _cfg.get_secret


def _test_get_secret(name: str, default: str = "") -> str:
    """Ignore a developer's real .streamlit/secrets.toml while testing."""
    if name in KEYS or name.startswith("MAUSAMIQ_") or name == "OPENAQ_API_KEY":
        return os.environ.get(name, "") or default
    return _real_get_secret(name, default)


_cfg.get_secret = _test_get_secret

import synth  # noqa: E402

from mausamiq import openaq, openmeteo, training  # noqa: E402

openaq.MIN_GAP = 0.0
_TRANSPORT = synth.transport()
openmeteo.set_transport(_TRANSPORT)
openaq.set_transport(_TRANSPORT)

_TRAINED: dict = {}


def train_once() -> dict:
    """A small model on 3 synthetic cities (about 15 s), shared by every test."""
    if not _TRAINED:
        data = training.collect(["delhi", "mumbai", "lucknow", "srinagar"], days=300, max_sensors=2, log=lambda m: None)
        _TRAINED["data"] = data
        _TRAINED["card"] = training.train(data, MODEL_DIR, n_estimators=120, log=lambda m: None)
    return _TRAINED


def pytest_configure(config):
    train_once()


@pytest.fixture
def no_model(monkeypatch):
    monkeypatch.setenv("MAUSAMIQ_MODELS_DIR", str(EMPTY_DIR))
    yield


@pytest.fixture
def no_openaq(monkeypatch):
    monkeypatch.setenv("OPENAQ_API_KEY", "")
    yield


@pytest.fixture
def scripted_ai(monkeypatch):
    """Turn the AI chain on, with Pollinations replaced by `replies`: functions
    (system, user) -> str|None tried in order; None means 'not me'."""
    from mausamiq import llm

    monkeypatch.setenv("MAUSAMIQ_AI_OFFLINE", "0")
    replies: list = []
    seen: list[tuple[str, str]] = []

    def fake(system, user, max_tokens, transport=None):
        seen.append((system, user))
        for fn in replies:
            out = fn(system, user)
            if out is not None:
                return out
        raise llm.ServiceError("busy", 429)

    monkeypatch.setitem(llm.PROVIDERS, "pollinations", fake)
    return replies, seen
