"""Personal health profile (session only), advice for today, and practical tips."""

import streamlit as st

from mausamiq import advice, ui

t = ui.t
L = ui.lang()
ui.hero(t("hl_title"), t("hl_text"))
labels = {k: v[L] for k, v in advice.PROFILES.items()}
st.session_state.setdefault("profile", [])
st.pills(t("profile"), list(labels), key="profile", format_func=labels.get, selection_mode="multi")

snap = ui.snapshot()
if snap is not None:
    st.markdown(f"#### {t('your_advice', place=ui.place_name(snap.city))}")
    tips = advice.advice(snap.aqi_now.get("aqi"), snap.now.get("heat_index"), ui.profile(), L)
    ui.tips_block(tips)
    ui.read_aloud(" ".join(tips), key="health_read")
    plan = advice.planner(snap.frame, snap.forecast, "walk", ui.profile(), hours=36)
    st.markdown(f"**{t('best_today')}**")
    ui.windows_block(advice.best_windows(plan, limit=3))

st.markdown(f"#### {t('tips_mask')} · {t('tips_indoor')} · {t('tips_cooling')}")
tabs = st.tabs([t("tips_mask"), t("tips_indoor"), t("tips_cooling")])
for tab, key in zip(tabs, ("mask", "indoor", "cooling"), strict=True):
    with tab:
        ui.tips_block(advice.TIPS[key][L])
st.warning(t("emergency"), icon=":material/emergency:")
st.caption(t("not_medical"))
