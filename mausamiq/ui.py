"""Streamlit glue: language, the chosen place, cached snapshots, limits, shared
widgets (AQI panel, alerts, windows), sidebar, header and footer."""

from __future__ import annotations

import html
import uuid
from datetime import datetime

import pandas as pd
import streamlit as st

from . import APP_NAME, advice, aqi, branding, cities, components, config, forecast, i18n, llm, model, openaq, openmeteo
from .cities import City
from .guard import UsageGuard
from .i18n import span_label, time_label
from .langs import OUTPUT

PAGES = {
    "now": "views/now.py",
    "forecast": "views/forecast.py",
    "planner": "views/planner.py",
    "ask": "views/ask.py",
    "compare": "views/compare.py",
    "trends": "views/trends.py",
    "health": "views/health.py",
    "report": "views/report.py",
    "model": "views/model_card.py",
    "mcp": "views/mcp.py",
    "about": "views/about.py",
}
CUSTOM = "__custom__"


# ------------------------------------------------------------------ language
def lang() -> str:
    value = st.session_state.get("lang", "en")
    return value if value in i18n.LANGUAGES else "en"


def t(key: str, **kwargs) -> str:
    return i18n.translate(key, lang(), **kwargs)


def rtl() -> bool:
    return lang() == "ur"


def dir_attr() -> str:
    return 'dir="rtl"' if rtl() else 'dir="auto"'


# Widget values on pages that are not shown are forgotten by Streamlit; copy them back each run.
PERSIST = ("lang", "city_key", "profile", "activity", "cmp_cities", "cmp_metric", "mcp_tool", "chat_lang")


def keep_widget_state() -> None:
    for key in PERSIST:
        if key in st.session_state:
            st.session_state[key] = st.session_state[key]
    # pending values set by buttons, applied before the widgets are drawn
    for key in ("city_key", "chat_q"):
        nxt = st.session_state.pop(f"{key}_next", None)
        if nxt is not None:
            st.session_state[key] = nxt


# ------------------------------------------------------------ shared objects
@st.cache_resource(show_spinner=False)
def guard() -> UsageGuard:
    return UsageGuard()


def visitor_id() -> str:
    if "visitor" not in st.session_state:
        st.session_state["visitor"] = uuid.uuid4().hex
    return st.session_state["visitor"]


def allow_cloud_text() -> bool:
    return guard().allow_daily("cloud_text")


def use(action: str, count: int = 1) -> bool:
    g, vid = guard(), visitor_id()
    if g.try_use(vid, action, count):
        return True
    what = {"ai": t("what_ai"), "lookup": t("what_lookup")}[action]
    st.warning(t("limit_reached", limit=g.limits[action], what=what, minutes=g.minutes_until_free(vid, action)))
    return False


# --------------------------------------------------------------------- place
def place() -> City:
    key = st.session_state.get("city_key", cities.DEFAULT)
    custom = st.session_state.get("custom_place")
    if key == CUSTOM and custom:
        return cities.custom(custom["name"], custom["lat"], custom["lon"], custom.get("state", ""))
    return cities.get(key if key != CUSTOM else None)


def place_name(city: City | None = None) -> str:
    city = city or place()
    return getattr(city, lang(), city.en)


def set_custom(name: str, lat: float, lon: float, state: str = "") -> None:
    st.session_state["custom_place"] = {"name": name, "lat": float(lat), "lon": float(lon), "state": state}
    st.session_state["city_key_next"] = CUSTOM


def profile() -> set[str]:
    return {p for p in st.session_state.get("profile", []) if p in advice.PROFILES}


@st.cache_data(show_spinner=False, ttl=config.CACHE_MINUTES * 60, max_entries=64)
def _snapshot(city: City, stations: bool, model_stamp: str, openaq_on: bool) -> forecast.Snapshot:
    return forecast.build(city, with_stations=stations)


def snapshot(city: City | None = None, stations: bool = True) -> forecast.Snapshot | None:
    """The live snapshot, or None after showing an error."""
    city = city or place()
    try:
        with st.spinner(t("loading")):
            return _snapshot(city, stations, model.stamp(), openaq.available())
    except (openmeteo.DataError, openaq.OpenAQError) as exc:
        st.error(t("data_error", error=str(exc)[:160]))
    except Exception as exc:  # noqa: BLE001 - network trouble of any kind
        st.error(t("data_error", error=type(exc).__name__))
    return None


# ------------------------------------------------------------------ display
def hero(title: str, text: str) -> None:
    st.markdown(f'<div class="mq-hero" {dir_attr()}><h1>{html.escape(title)}</h1><p>{html.escape(text)}</p></div>',
                unsafe_allow_html=True)


def aqi_panel(snap: forecast.Snapshot) -> None:
    a = snap.aqi_now.get("aqi")
    cat = aqi.category(a)
    prom = aqi.NAMES.get(snap.aqi_now.get("prominent") or "", "")
    src = (t("from_stations", v=round(snap.aqi_now["station_pm25_24h"])) if snap.aqi_now.get("station_pm25_24h")
           else t("from_cams"))
    dark = " dark" if cat["text"] != "#FFFFFF" else ""
    num = str(int(round(a))) if a is not None else "–"
    st.markdown(
        f'<div class="mq-aqi{dark}" style="background:{cat["color"]};color:{cat["text"]}" {dir_attr()}>'
        f'<div class="meta">{html.escape(t("aqi"))}</div><div class="num">{num}</div>'
        f'<div class="cat">{html.escape(cat[lang()])}</div>'
        f'<div class="meta">{html.escape(cat["impact"][lang()])}</div>'
        f'<div class="meta">{html.escape(t("prominent", p=prom)) if prom else ""}<br>{html.escape(src)}</div></div>',
        unsafe_allow_html=True)


def chip(text: str, colour: str, ink: str = "#FFFFFF") -> str:
    return f'<span class="mq-chip" style="background:{colour};color:{ink}">{html.escape(text)}</span>'


def alerts_block(snap: forecast.Snapshot) -> None:
    if not snap.alerts:
        st.success(t("no_alerts"), icon=":material/check_circle:")
        return
    colours = {"severe_heatwave": "#8B0000", "heatwave": "#C62828", "hot_day": "#E68C14", "humid_heat_danger": "#8B0000",
               "humid_heat": "#C62828", "hot_night": "#E68C14", "uv_extreme": "#7B3FA0", "dust_high": "#A0522D"}
    rows = [f'<div class="mq-alert" style="--c:{colours.get(a["kind"], "#C62828")}" {dir_attr()}>'
            f'<b>{html.escape(i18n.day_label(a["date"], lang()))}</b> · {html.escape(t("alert_" + a["kind"], v=a["value"]))}'
            f"</div>" for a in snap.alerts]
    st.markdown("".join(rows), unsafe_allow_html=True)


def windows_block(wins: list[dict]) -> None:
    if not wins:
        st.info(t("no_window"), icon=":material/schedule:")
        return
    out = []
    for w in wins:
        r = advice.RATING[w["rating"]]
        pm = f" · PM2.5 ~{round(w['pm25'])}" if w.get("pm25") == w.get("pm25") else ""
        out.append(f'<span class="mq-window" style="--c:{r["color"]}" {dir_attr()}>'
                   f'<b>{html.escape(span_label(w["start"], w["end"], lang()))}</b> · {html.escape(r[lang()])}{pm}</span>')
    st.markdown("".join(out), unsafe_allow_html=True)


def tips_block(lines: list[str]) -> None:
    st.markdown("".join(f'<div class="mq-tip" {dir_attr()}>{html.escape(x)}</div>' for x in lines), unsafe_allow_html=True)


def read_aloud(text: str, key: str) -> None:
    code = lang()
    components.read_aloud(text, OUTPUT[code]["speech"], t("read_aloud"), t("stop"), key,
                          novoice=t("no_voice", lang=OUTPUT[code]["label"]))


def when(ts) -> str:
    return time_label(ts, lang())


def attribution() -> None:
    st.markdown(f'<div class="mq-attr" {dir_attr()}>{html.escape(t("attribution"))}</div>', unsafe_allow_html=True)


def fmt(v, n: int = 1, unit: str = "") -> str:
    if v is None or pd.isna(v):
        return "–"
    return f"{round(float(v), n) if n else int(round(float(v)))}{unit}"


# ------------------------------------------------------------------ chrome
def inject_css() -> None:
    st.markdown(branding.css(), unsafe_allow_html=True)
    if rtl():
        st.markdown(branding.rtl_css(), unsafe_allow_html=True)


def header() -> None:
    st.markdown(branding.header_html(t("tagline"), t("by")), unsafe_allow_html=True)


def footer() -> None:
    st.caption(t("disclaimer"))
    st.markdown(branding.footer_html(datetime.now().year, t("rights")), unsafe_allow_html=True)


def services_html() -> str:
    on = llm.configured()
    rows = []
    for name in llm.ORDER:
        state = f'<span class="on">{t("ai_on")}</span>' if on[name] else f'<span class="off">{t("ai_no_key")}</span>'
        rows.append(f"{len(rows) + 1}. {html.escape(llm.PROVIDER_LABELS[name])}: {state}")
    rows.append(f"{len(rows) + 1}. {html.escape(t('ai_rules'))}")
    return '<div class="mq-status">' + "<br>".join(rows) + "</div>"


def place_picker() -> None:
    custom = st.session_state.get("custom_place")
    keys = list(cities.CITIES)
    labels = {k: getattr(c, lang(), c.en) + (f" · {c.state}" if c.state != c.en else "") for k, c in cities.CITIES.items()}
    if custom:
        keys = [CUSTOM] + keys
        labels[CUSTOM] = custom["name"]
    if st.session_state.get("city_key") not in keys:
        st.session_state["city_key"] = cities.DEFAULT
    st.selectbox(t("city"), keys, key="city_key", format_func=labels.get)
    with st.expander(t("search_place")):
        q = st.text_input(t("search_place"), key="place_q", placeholder=t("search_ph"), label_visibility="collapsed")
        if st.button(t("search_btn"), key="place_go", icon=":material/search:", width="stretch") and q.strip():
            if use("lookup"):
                try:
                    st.session_state["place_hits"] = openmeteo.geocode(q)
                except Exception:  # noqa: BLE001
                    st.session_state["place_hits"] = []
                st.session_state["place_hits_q"] = q
        hits = st.session_state.get("place_hits")
        if hits is not None:
            if not hits:
                st.caption(t("no_results"))
            else:
                opts = {i: f"{h['name']}, {h['state']}".strip(", ") for i, h in enumerate(hits)}
                pick = st.radio(t("pick_result"), list(opts), format_func=opts.get, key="place_pick")
                if st.button(t("use_place"), key="place_use", width="stretch"):
                    h = hits[pick]
                    set_custom(opts[pick], h["lat"], h["lon"], h["state"])
                    st.session_state.pop("place_hits", None)
                    st.rerun()
    pos = components.my_location({"label": t("my_location"), "finding": t("finding"), "denied": t("denied"),
                                  "failed": t("failed"), "unsupported": t("unsupported")}, key="geo")
    if pos:
        near, km = cities.nearest(pos["lat"], pos["lon"])
        name = f"{t('my_place')} · " + t("near", city=getattr(near, lang(), near.en), km=round(km))
        prev = st.session_state.get("custom_place") or {}
        if (round(prev.get("lat", 0), 3), round(prev.get("lon", 0), 3)) != (round(pos["lat"], 3), round(pos["lon"], 3)):
            set_custom(name, pos["lat"], pos["lon"], near.state)
            st.rerun()
    st.caption(t("location_note"))


def sidebar() -> None:
    with st.sidebar:
        st.selectbox(t("ui_language"), list(i18n.LANGUAGES), key="lang", format_func=i18n.LANGUAGES.get)
        st.markdown(f"**{t('place')}**")
        place_picker()
        prof = profile()
        st.caption(t("profile_side", items=", ".join(advice.PROFILES[p][lang()] for p in sorted(prof))) if prof
                   else t("profile_none"))
        st.divider()
        st.markdown(f"**{t('data_status')}**")
        card = model.card()
        st.caption(t("status_openmeteo"))
        st.caption(t("status_openaq_on") if openaq.available() else t("status_openaq_off"))
        st.caption(t("status_model_on", date=str(card.get("trained_at", ""))[:10]) if card else t("status_model_off"))
        st.markdown(f"**{t('ai_services')}**")
        st.markdown(services_html(), unsafe_allow_html=True)
        st.divider()
        if branding.IBTIDAA_LOGO.exists():
            st.image(str(branding.IBTIDAA_LOGO), width="stretch")
        st.caption(f"{APP_NAME} · Ibtidaa Tech")
