"""72-hour PM2.5 forecast with range, raw CAMS, recent station readings, daily outlook and SHAP drivers."""

import html

import altair as alt
import pandas as pd
import streamlit as st

from mausamiq import aqi, forecast, heat, i18n, report, ui

t = ui.t
L = ui.lang()
snap = ui.snapshot()
if snap is None:
    st.stop()

st.subheader(t("fc_title") + f" · {ui.place_name(snap.city)}")
st.caption(t("mode_" + snap.mode))
NAVY, GREY, ORANGE = "#0F4784", "#8A96A3", "#E5487B"

fc = snap.forecast.reset_index().rename(columns={"index": "time", "target_time": "time"})
fc["time"] = fc["time"].dt.tz_localize(None)
lines = [fc[["time", "pred"]].rename(columns={"pred": "pm25"}).assign(series=t("series_pred")),
         fc[["time", "cams"]].rename(columns={"cams": "pm25"}).assign(series=t("series_cams"))]
if snap.obs_recent is not None and len(snap.obs_recent):
    obs = snap.obs_recent[snap.obs_recent.index >= snap.forecast.index.min() - pd.Timedelta(hours=48)]
    lines.append(pd.DataFrame({"time": obs.index.tz_localize(None), "pm25": obs.values, "series": t("series_obs")}))
long = pd.concat(lines, ignore_index=True).dropna(subset=["pm25"])
long["pm25"] = long["pm25"].round(1)
domain = [t("series_pred"), t("series_cams"), t("series_obs")]
colour = alt.Color("series:N", title=None, scale=alt.Scale(domain=domain, range=[NAVY, GREY, ORANGE]),
                   legend=alt.Legend(orient="top"))
x = alt.X("time:T", title=t("time_axis"), axis=alt.Axis(format="%d %b %H:%M", labelAngle=0, tickCount=8))
y = alt.Y("pm25:Q", title=t("pm25_axis"))
base = alt.Chart(long).encode(x=x, y=y, color=colour,
                              tooltip=[alt.Tooltip("time:T", format="%d %b %H:%M"), "series:N", "pm25:Q"])
layers = []
if fc["lo"].notna().any():
    band = alt.Chart(fc.dropna(subset=["lo", "hi"])).mark_area(opacity=0.16, color=NAVY).encode(
        x=x, y="lo:Q", y2="hi:Q", tooltip=[alt.Tooltip("time:T", format="%d %b %H:%M"),
                                          alt.Tooltip("lo:Q", format=".0f"), alt.Tooltip("hi:Q", format=".0f")])
    layers.append(band)
layers.append(base.transform_filter(alt.datum.series != t("series_obs")).mark_line(strokeWidth=2))
layers.append(base.transform_filter(alt.datum.series == t("series_obs")).mark_circle(size=40))
# CPCB 24-hour PM2.5 limits as reference lines
rules = pd.DataFrame({"y": [60, 90, 120, 250], "label": ["60", "90", "120", "250"]})
layers.append(alt.Chart(rules).mark_rule(strokeDash=[4, 4], color="#C0C7D0", strokeWidth=1).encode(y="y:Q"))
st.altair_chart(alt.layer(*layers).properties(height=360).interactive(bind_y=False), width="stretch")

st.markdown(f"#### {t('daily_outlook')}")
days = snap.daily
if days is not None and len(days):
    w = heat.daily_summary(snap.frame)
    cols = st.columns(len(days))
    for col, (d, row) in zip(cols, days.iterrows(), strict=True):
        c = aqi.category(row["aqi"])
        tmax = w.loc[d, "tmax"] if d in w.index else None
        rng = (f"<br><span style='font-size:.8rem'>{t('range')} {ui.fmt(row['lo'], 0)}–{ui.fmt(row['hi'], 0)}</span>"
               if row["lo"] == row["lo"] else "")
        col.markdown(f'<div class="mq-day" {ui.dir_attr()}><div class="d">{html.escape(i18n.day_label(d, L))}</div>'
                     f'<div class="v" style="color:#0F4784">AQI {ui.fmt(row["aqi"], 0)}</div>'
                     f'{ui.chip(c[L], c["color"], c["text"])}<br>PM2.5 {ui.fmt(row["pred"], 0)} µg/m³{rng}'
                     f'<br>{t("temperature")}: {ui.fmt(tmax, 1, " °C")}</div>', unsafe_allow_html=True)

st.markdown(f"#### {t('drivers')}")
if snap.drivers:
    st.caption(t("drivers_help"))
    rows = []
    biggest = max(abs(d["percent"]) for d in snap.drivers) or 1
    for d in snap.drivers:
        up = d["percent"] >= 0
        width = max(4, int(abs(d["percent"]) / biggest * 220))
        bar_colour = "#C62828" if up else "#11845C"
        value = f" ({d['value']})" if d.get("value") is not None else ""
        rows.append(f'<div class="mq-driver" {ui.dir_attr()}><span style="min-width:230px">'
                    f'{html.escape(forecast.driver_text(d, L))}{html.escape(value)}</span>'
                    f'<span class="bar" style="width:{width}px;background:{bar_colour}"></span>'
                    f'<span>{"+" if up else ""}{d["percent"]}% · {t("push_up") if up else t("push_down")}</span></div>')
    st.markdown("".join(rows), unsafe_allow_html=True)
else:
    st.caption(t("drivers_none"))

st.markdown(f"#### {t('heat_fc')}")
f = heat.add_heat(snap.frame)
f = f[f.index >= snap.now["time"]].head(96)
hl = pd.concat([
    pd.DataFrame({"time": f.index.tz_localize(None), "c": f["temperature_2m"], "series": t("temperature")}),
    pd.DataFrame({"time": f.index.tz_localize(None), "c": f["heat_index"], "series": t("feels")}),
]).dropna()
st.altair_chart(alt.Chart(hl).mark_line(strokeWidth=2).encode(
    x=alt.X("time:T", title=t("time_axis"), axis=alt.Axis(format="%d %b %H:%M", labelAngle=0, tickCount=8)),
    y=alt.Y("c:Q", title=t("temp_axis")),
    color=alt.Color("series:N", title=None, scale=alt.Scale(range=["#0F4784", "#E68C14"]), legend=alt.Legend(orient="top")),
    tooltip=[alt.Tooltip("time:T", format="%d %b %H:%M"), "series:N", alt.Tooltip("c:Q", format=".1f")],
).properties(height=260), width="stretch")

st.download_button(t("download_csv"), report.forecast_csv(snap), file_name=f"MausamIQ_forecast_{snap.city.key}.csv",
                   mime="text/csv", icon=":material/download:")
ui.attribution()
