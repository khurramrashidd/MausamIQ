"""Compare cities: AQI now and tomorrow, tomorrow's heat, on a map and a chart."""

import altair as alt
import pandas as pd
import streamlit as st

from mausamiq import aqi, cities, heat, ui
from mausamiq.ask import daily_table

t = ui.t
L = ui.lang()
ui.hero(t("cmp_title"), t("cmp_text"))
names = {k: getattr(c, L, c.en) for k, c in cities.CITIES.items()}
if "cmp_cities" not in st.session_state:
    st.session_state["cmp_cities"] = ["delhi", "mumbai", "kolkata", "chennai", "bengaluru", "lucknow"]
picked = st.multiselect(t("cmp_pick"), list(names), key="cmp_cities", format_func=names.get, max_selections=10)
metrics = {"aqi_now": t("aqi_now"), "aqi_tomorrow": t("aqi_tomorrow"), "tmax_tomorrow": t("tmax_tomorrow")}
if "cmp_metric" not in st.session_state:
    st.session_state["cmp_metric"] = "aqi_now"
metric = st.segmented_control(t("cmp_metric"), list(metrics), key="cmp_metric", format_func=metrics.get) or "aqi_now"
if not picked:
    st.stop()

rows = []
progress = st.progress(0.0, text=t("loading"))
for i, key in enumerate(picked):
    c = cities.CITIES[key]
    snap = ui.snapshot(c, stations=False)
    progress.progress((i + 1) / len(picked), text=t("loading"))
    if snap is None:
        continue
    days = daily_table(snap)
    tom = days[1] if len(days) > 1 else {}
    a = snap.aqi_now.get("aqi")
    rows.append({"key": key, "city": names[key], "lat": c.lat, "lon": c.lon, "aqi_now": round(a) if a is not None else None,
                 "aqi_tomorrow": tom.get("aqi_pm25"), "tmax_tomorrow": tom.get("tmax")})
progress.empty()
if not rows:
    st.stop()
df = pd.DataFrame(rows)


def colour_for(m: str, v) -> str:
    if v is None or pd.isna(v):
        return "#9AA5B1"
    if m == "tmax_tomorrow":
        return {"none": "#11845C", "caution": "#E6C200", "extreme_caution": "#F29B1D", "danger": "#E0452B",
                "extreme_danger": "#8B0000"}[heat.heat_category(float(v))["key"]]
    return aqi.category(v)["color"]


df["colour"] = [colour_for(metric, v) for v in df[metric]]
df["category"] = [aqi.category(v)[L] for v in df["aqi_now"]]
clean = df.dropna(subset=["aqi_now"]).sort_values("aqi_now")
if len(clean):
    c1, c2 = st.columns(2)
    c1.success(t("cleanest", city=clean.iloc[0]["city"]), icon=":material/eco:")
    c2.error(t("dirtiest", city=clean.iloc[-1]["city"]), icon=":material/warning:")

left, right = st.columns([1.2, 1], gap="large")
with left:
    vals = df[metric].fillna(0).astype(float)
    span = max(vals.max() - vals.min(), 1)
    df["size"] = 9000 + (vals - vals.min()) / span * 40000
    st.map(df, latitude="lat", longitude="lon", size="size", color="colour", zoom=3.4)
    st.caption(t("map_note"))
with right:
    chart_df = df.dropna(subset=[metric]).sort_values(metric)
    st.altair_chart(alt.Chart(chart_df).mark_bar(cornerRadiusEnd=4, height=18).encode(
        x=alt.X(f"{metric}:Q", title=metrics[metric]),
        y=alt.Y("city:N", sort=list(chart_df["city"]), title=None),
        color=alt.Color("colour:N", scale=None, legend=None),
        tooltip=[alt.Tooltip("city:N", title=t("city")), alt.Tooltip(f"{metric}:Q", title=metrics[metric])],
    ).properties(height=40 + 30 * len(chart_df)), width="stretch")

table = df[["city", "aqi_now", "category", "aqi_tomorrow", "tmax_tomorrow"]].rename(columns={
    "city": t("city"), "aqi_now": t("aqi_now"), "category": t("category"), "aqi_tomorrow": t("aqi_tomorrow"),
    "tmax_tomorrow": t("tmax_tomorrow")})
st.dataframe(table, hide_index=True, width="stretch")
ui.attribution()
