"""Seasonal trends: the past 12 months, by month and by hour of day."""

import altair as alt
import pandas as pd
import streamlit as st

from mausamiq import i18n, seasonal, ui

t = ui.t
L = ui.lang()
city = ui.place()
ui.hero(t("tr_title", place=ui.place_name(city)), t("tr_text"))


@st.cache_data(show_spinner=False, ttl=12 * 3600, max_entries=24)
def load(lat: float, lon: float):
    hourly = seasonal.year(lat, lon)
    return seasonal.monthly(hourly), seasonal.hour_by_month(hourly)


key = f"trends_{city.key}"
if not st.session_state.get(key):
    if st.button(t("load_trends"), icon=":material/calendar_month:", type="primary"):
        st.session_state[key] = True
        st.rerun()
    st.stop()
try:
    with st.spinner(t("loading")):
        monthly, hours = load(city.lat, city.lon)
except Exception as exc:  # noqa: BLE001
    st.error(t("data_error", error=str(exc)[:160]))
    st.stop()
if monthly.empty:
    st.info(t("data_error", error="no data"))
    st.stop()

hl = seasonal.highlights(monthly)
cols = st.columns(3) + st.columns(3)
cols[0].metric(t("hl_worst"), i18n.month_label(hl.get("worst_air_month", ""), L))
cols[1].metric(t("hl_clean"), i18n.month_label(hl.get("cleanest_air_month", ""), L))
cols[2].metric(t("hl_hot"), i18n.month_label(hl.get("hottest_month", ""), L))
cols[3].metric(t("hl_poor_days"), hl.get("poor_air_days", "–"))
cols[4].metric(t("hl_hot_days"), hl.get("hot_days", "–"))
cols[5].metric(t("hl_rain"), f"{round(hl.get('rain_total', 0))} mm")

m = monthly.reset_index(names="ym")
m["month"] = [i18n.month_label(x, L) for x in m["ym"]]
order = list(m["month"])
x = alt.X("month:N", sort=order, title=None, axis=alt.Axis(labelAngle=-40))
a, b = st.columns(2, gap="large")
with a:
    st.markdown(f"#### {t('pm25_month')}")
    st.altair_chart(alt.Chart(m).mark_bar(cornerRadiusEnd=4, color="#0F4784").encode(
        x=x, y=alt.Y("pm25_mean:Q", title=t("pm25_axis")),
        tooltip=[alt.Tooltip("month:N", title=t("month")), alt.Tooltip("pm25_mean:Q", title="PM2.5"),
                 alt.Tooltip("days_poor_or_worse:Q", title=t("hl_poor_days"))]).properties(height=280), width="stretch")
with b:
    st.markdown(f"#### {t('temp_month')}")
    tl = pd.concat([m[["month", "tmax_mean"]].rename(columns={"tmax_mean": "c"}).assign(series=t("tmax_mean")),
                    m[["month", "tmin_mean"]].rename(columns={"tmin_mean": "c"}).assign(series=t("tmin_mean"))])
    st.altair_chart(alt.Chart(tl).mark_line(point=alt.OverlayMarkDef(size=60), strokeWidth=2).encode(
        x=x, y=alt.Y("c:Q", title="°C"),
        color=alt.Color("series:N", title=None, scale=alt.Scale(range=["#E68C14", "#0F4784"]), legend=alt.Legend(orient="top")),
        tooltip=["month:N", "series:N", alt.Tooltip("c:Q", format=".1f")]).properties(height=280), width="stretch")
c, d = st.columns(2, gap="large")
with c:
    st.markdown(f"#### {t('rain_month')}")
    st.altair_chart(alt.Chart(m).mark_bar(cornerRadiusEnd=4, color="#10A6D8").encode(
        x=x, y=alt.Y("rain_total:Q", title="mm"),
        tooltip=[alt.Tooltip("month:N", title=t("month")), alt.Tooltip("rain_total:Q", title="mm")]).properties(height=260),
        width="stretch")
with d:
    st.markdown(f"#### {t('hour_month')}")
    if not hours.empty:
        hm = hours.stack().rename("pm25").reset_index()
        hm["month"] = [i18n.month_label(x_, L) for x_ in hm["ym"]]
        st.altair_chart(alt.Chart(hm).mark_rect().encode(
            x=alt.X("hour:O", title=t("hour"), axis=alt.Axis(labelAngle=0, values=list(range(0, 24, 3)))),
            y=alt.Y("month:N", sort=order, title=None),
            color=alt.Color("pm25:Q", title="PM2.5", scale=alt.Scale(scheme="blues")),
            tooltip=["month:N", "hour:O", alt.Tooltip("pm25:Q", format=".0f")]).properties(height=260), width="stretch")
with st.expander(t("month")):
    st.dataframe(monthly, width="stretch")
ui.attribution()
