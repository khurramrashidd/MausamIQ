"""Settings. Every value can come from an environment variable or from
Streamlit secrets (.streamlit/secrets.toml locally, App settings > Secrets on
Streamlit Community Cloud). With no keys at all, MausamIQ still works:
Open-Meteo needs no key, and the AI starts with a free no-key service."""

from __future__ import annotations

import os


def get_secret(name: str, default: str = "") -> str:
    value = os.environ.get(name, "").strip()
    if value:
        return value
    try:
        import streamlit as st

        value = str(st.secrets.get(name, "")).strip()
    except Exception:  # noqa: BLE001 - no secrets file, or not running under Streamlit
        value = ""
    return value or default


def _int(name: str, default: int) -> int:
    try:
        return int(get_secret(name, str(default)))
    except ValueError:
        return default


def ai_offline() -> bool:
    """MAUSAMIQ_AI_OFFLINE=1 skips every AI service (the built-in rules answer)."""
    return get_secret("MAUSAMIQ_AI_OFFLINE", "").lower() in ("1", "true", "yes")


def net_offline() -> bool:
    """MAUSAMIQ_NET_OFFLINE=1 skips every web lookup. Used by the tests."""
    return get_secret("MAUSAMIQ_NET_OFFLINE", "").lower() in ("1", "true", "yes")


# ------------------------------------------------------------------ keys
def pollinations_key() -> str:
    return get_secret("POLLINATIONS_API_KEY")


def cloudflare() -> tuple[str, str]:
    return get_secret("CLOUDFLARE_ACCOUNT_ID"), get_secret("CLOUDFLARE_API_TOKEN")


def groq_key() -> str:
    return get_secret("GROQ_API_KEY")


def gemini_key() -> str:
    return get_secret("GEMINI_API_KEY")


def openaq_key() -> str:
    """Free key from explore.openaq.org: real station readings for the ML forecast."""
    return get_secret("OPENAQ_API_KEY")


# ---------------------------------------------------------------- models
GEMINI_MODEL = lambda: get_secret("GEMINI_MODEL", "gemini-3.6-flash")  # noqa: E731
GROQ_MODEL = lambda: get_secret("GROQ_MODEL", "openai/gpt-oss-20b")  # noqa: E731
CF_TEXT_MODEL = lambda: get_secret("CLOUDFLARE_TEXT_MODEL", "@cf/meta/llama-3.1-8b-instruct-fp8")  # noqa: E731
POLLINATIONS_MODEL = lambda: get_secret("POLLINATIONS_TEXT_MODEL", "openai")  # noqa: E731

# Seconds between keyless Pollinations calls from this server (their anonymous
# limit is about one request every 15 seconds per IP address).
POLLINATIONS_GAP_KEYLESS = 15.5
POLLINATIONS_GAP_KEY = 1.0
POLLINATIONS_MAX_WAIT = _int("MAUSAMIQ_POLLINATIONS_MAX_WAIT", 40)

# ---------------------------------------------------------------- limits
AI_PER_HOUR = _int("MAUSAMIQ_AI_PER_HOUR", 40)  # AI answers per visitor per hour
LOOKUPS_PER_HOUR = _int("MAUSAMIQ_LOOKUPS_PER_HOUR", 300)  # city lookups per visitor per hour
CLOUD_TEXT_PER_DAY = _int("MAUSAMIQ_CLOUD_TEXT_PER_DAY", 800)  # keyed AI calls per day, whole app
CACHE_MINUTES = _int("MAUSAMIQ_CACHE_MINUTES", 30)  # live data cache
TIMEZONE = "Asia/Kolkata"
