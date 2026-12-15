"""3-day outdoor planner: every hour rated for an activity, with the best stretches."""

import altair as alt
import pandas as pd
import streamlit as st

from mausamiq import advice, i18n, ui

t = ui.t
L = ui.lang()
ui.hero(t("plan_title"), t("plan_text"))
snap = ui.snapshot()
if snap is None:
    st.stop()

labels = {k: v[L] for k, v in advice.ACTIVITIES.items()}
if "activity" not in st.session_state:
    st.session_state["activity"] = "walk"
activity = st.segmented_control(t("activity"), list(labels), key="activity", format_func=labels.get) or "walk"
prof = ui.profile()
if prof:
    st.caption(t("profile_side", items=", ".join(advice.PROFILES[p][L] for p in sorted(prof))))
plan = advice.planner(snap.frame, snap.forecast, activity, prof, hours=72)
if plan.empty:
    st.info(t("no_window"))
    st.stop()

st.markdown(f"#### {t('best_windows')} · {ui.place_name(snap.city)}")
ui.windows_block(advice.best_windows(plan, limit=5))
st.caption(t("night_note"))

st.markdown(f"#### {t('hour_grid')}")
reason_names = {"air": t("reason_air"), "heat": t("reason_heat"), "uv": t("reason_uv"), "rain": t("reason_rain")}
grid = pd.DataFrame({
    "day": [i18n.day_label(ts.date(), L) for ts in plan.index],
    "order": [ts.date().toordinal() for ts in plan.index],
    "hour": plan.index.hour,
    "rating": [advice.RATING[r][L] for r in plan["rating"]],
    "pm25": plan["pm25"].round(0),
    "heat_index": plan["heat_index"].round(1),
    "why": [", ".join(reason_names[x] for x in r) for r in plan["reasons"]],
})
order = list(dict.fromkeys(grid.sort_values("order")["day"]))
domain = [advice.RATING[k][L] for k in (0, 1, 2)]
chart = alt.Chart(grid).mark_rect(cornerRadius=3, stroke="#FFFFFF", strokeWidth=2).encode(
    x=alt.X("hour:O", title=t("hour"), axis=alt.Axis(labelAngle=0)),
    y=alt.Y("day:N", title=None, sort=order, axis=alt.Axis(labelOverlap=False, labelLimit=160)),
    color=alt.Color("rating:N", title=t("rating"), legend=alt.Legend(orient="top"),
                    scale=alt.Scale(domain=domain, range=[advice.RATING[k]["color"] for k in (0, 1, 2)])),
    tooltip=[alt.Tooltip("day:N", title=t("day")), alt.Tooltip("hour:O", title=t("hour")),
             alt.Tooltip("rating:N", title=t("rating")), alt.Tooltip("pm25:Q", title="PM2.5"),
             alt.Tooltip("heat_index:Q", title=t("feels")), alt.Tooltip("why:N", title="")],
).properties(height=alt.Step(42))
st.altair_chart(chart, width="stretch")
st.markdown(f"#### {t('advice')}")
ui.tips_block(advice.advice(snap.aqi_now.get("aqi"), snap.now.get("heat_index"), prof, L))
ui.attribution()
