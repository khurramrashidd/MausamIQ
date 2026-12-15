"""Now: AQI, heat and weather for the chosen place, alerts, advice, best hours, stations."""

import html

import pandas as pd
import streamlit as st

from mausamiq import advice, aqi, heat, openaq, ui

t = ui.t
L = ui.lang()
snap = ui.snapshot()
if snap is None:
    st.stop()

st.subheader(t("now_title", place=ui.place_name(snap.city)))
st.caption(t("updated", time=ui.when(snap.now["time"])))
n = snap.now
left, right = st.columns([1, 1.6], gap="medium")
with left:
    ui.aqi_panel(snap)
with right:
    hi_cat = heat.heat_category(n.get("heat_index") if n.get("heat_index") is not None else float("nan"))
    uv_cat = heat.uv_category(n.get("uv_index"))
    dust_cat = heat.dust_category(n.get("dust"))
    c1, c2, c3 = st.columns(3)
    c1.metric(t("temperature"), ui.fmt(n.get("temperature_2m"), 1, " °C"))
    c2.metric(t("feels"), ui.fmt(n.get("heat_index"), 1, " °C"), hi_cat[L], delta_color="off", delta_arrow="off")
    c3.metric(t("humidity"), ui.fmt(n.get("relative_humidity_2m"), 0, " %"))
    c4, c5, c6 = st.columns(3)
    c4.metric(t("wind"), ui.fmt(n.get("wind_speed_10m"), 0, " km/h"))
    c5.metric(t("uv"), ui.fmt(n.get("uv_index"), 1), uv_cat[L], delta_color="off", delta_arrow="off")
    c6.metric(t("dust"), ui.fmt(n.get("dust"), 0, " µg/m³"), dust_cat[L], delta_color="off", delta_arrow="off")
    st.caption(f"{t('wet_bulb')}: {ui.fmt(n.get('wet_bulb'), 1, ' °C')} · {t('rain')}: {ui.fmt(n.get('precipitation'), 1, ' mm')}")

summary = t("summary_line", place=ui.place_name(snap.city), cat=aqi.category(snap.aqi_now.get("aqi"))[L],
            aqi=ui.fmt(snap.aqi_now.get("aqi"), 0), t=ui.fmt(n.get("temperature_2m")), hi=ui.fmt(n.get("heat_index")))
tips = advice.advice(snap.aqi_now.get("aqi"), n.get("heat_index"), ui.profile(), L)
ui.read_aloud(summary + " " + " ".join(tips[:3]), key="now_read")

col_a, col_b = st.columns(2, gap="large")
with col_a:
    st.markdown(f"#### {t('alerts')}")
    ui.alerts_block(snap)
    st.markdown(f"#### {t('advice')}")
    ui.tips_block(tips)
with col_b:
    st.markdown(f"#### {t('best_today')}")
    for act in ("walk", "exercise"):
        plan = advice.planner(snap.frame, snap.forecast, act, ui.profile(), hours=24)
        st.markdown(f"**{advice.ACTIVITIES[act][L]}**")
        ui.windows_block(advice.best_windows(plan, limit=2))
    st.markdown(f"#### {t('pollutants')}")
    subs = snap.aqi_now.get("subs", {})
    if subs:
        rows = []
        for k, v in sorted(subs.items(), key=lambda kv: -kv[1]):
            c = aqi.category(v)
            rows.append(f"<tr><td>{html.escape(aqi.NAMES[k])}</td><td><b>{int(round(v))}</b></td>"
                        f"<td>{ui.chip(c[L], c['color'], c['text'])}</td></tr>")
        st.markdown(f'<table style="width:100%" {ui.dir_attr()}><tr><th>{t("pollutant")}</th><th>{t("sub_index")}</th>'
                    f'<th>{t("level")}</th></tr>{"".join(rows)}</table>', unsafe_allow_html=True)

st.markdown(f"#### {t('stations_title')}")
if not openaq.available():
    st.caption(t("openaq_off"))
elif not snap.stations:
    st.caption(t("no_stations"))
else:
    seen, rows = set(), []
    for s in snap.stations:
        if s["location_id"] in seen:
            continue
        seen.add(s["location_id"])
        rows.append({"Station": s["name"], "km": s["km"], "Reference monitor": "✓" if s["monitor"] else "",
                     "Last reading (UTC)": (s.get("last") or "")[:16].replace("T", " ")})
    st.dataframe(pd.DataFrame(rows[:8]), hide_index=True, width="stretch")
ui.attribution()
