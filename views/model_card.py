"""Model card: data, accuracy against baselines, intervals, importance, retrain history and limits."""

import altair as alt
import pandas as pd
import streamlit as st

from mausamiq import features, i18n, model, ui

t = ui.t
L = ui.lang()
ui.hero(t("mc_title"), t("mc_text"))
card = model.card()
history = model.history()
if not card:
    st.info(t("mc_none"), icon=":material/model_training:")
else:
    m = card["metrics"]
    data = card["data"]
    c = st.columns(4)
    try:
        trained = i18n.day_label(pd.Timestamp(card["trained_at"]).date(), L)
    except (KeyError, ValueError):
        trained = "–"
    c[0].metric(t("mc_trained"), trained, help=str(card.get("trained_at", "")))
    c[1].metric(t("mc_samples"), f"{data['samples']['train']:,}")
    c[2].metric(t("mc_cities"), len(data.get("cities", [])))
    c[3].metric(t("mc_trees"), card.get("trees", "–"))
    if m.get("skill_vs_cams") is not None:
        st.success(t("mc_skill", p=round(m["skill_vs_cams"] * 100)), icon=":material/trending_down:")

    st.markdown(f"#### {t('mc_accuracy', days=data.get('test_days', 45))}")
    names = {"model": t("m_model"), "cams": t("m_cams"), "persistence": t("m_persistence"), "cams_bias": t("m_cams_bias")}
    rows = [{t("mc_method"): names[k], t("mc_mae"): v["mae"], "RMSE": v["rmse"], t("mc_bias"): v["bias"],
             t("mc_r2"): v["r2"], t("mc_band"): f"{round(v['band_acc'] * 100)}%"} for k, v in m["overall"].items()]
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    ns = m.get("without_station_data") or {}
    if ns:
        st.caption(t("mc_no_station", m=ns["model"]["mae"], c=ns["cams"]["mae"]))
    if m.get("interval_coverage_80") is not None:
        st.caption(t("mc_coverage", p=round(m["interval_coverage_80"] * 100)))

    a, b = st.columns(2, gap="large")
    with a:
        st.markdown(f"#### {t('mc_by_horizon')}")
        hz = []
        for bucket, vals in m.get("by_horizon", {}).items():
            for k, v in vals.items():
                if v.get("n"):
                    hz.append({"bucket": bucket, "method": names.get(k, k), "mae": v["mae"]})
        if hz:
            hdf = pd.DataFrame(hz)
            st.altair_chart(alt.Chart(hdf).mark_line(point=alt.OverlayMarkDef(size=70), strokeWidth=2).encode(
                x=alt.X("bucket:N", title=t("horizon"), sort=list(m["by_horizon"]), axis=alt.Axis(labelAngle=0)),
                y=alt.Y("mae:Q", title=t("mc_mae")),
                color=alt.Color("method:N", title=None, legend=alt.Legend(orient="top"),
                                scale=alt.Scale(domain=[names["model"], names["cams"], names["persistence"]],
                                                range=["#0F4784", "#8A96A3", "#E68C14"])),
                tooltip=["bucket:N", "method:N", "mae:Q"]).properties(height=280), width="stretch")
    with b:
        st.markdown(f"#### {t('mc_importance')}")
        imp = pd.DataFrame(card.get("importance", []), columns=["feature", "value"])
        if len(imp):
            imp["label"] = [features.label(f, L) for f in imp["feature"]]
            st.altair_chart(alt.Chart(imp).mark_bar(cornerRadiusEnd=4, color="#0F4784", height=14).encode(
                x=alt.X("value:Q", title="mean |SHAP|"), y=alt.Y("label:N", sort=list(imp["label"]), title=None),
                tooltip=["label:N", "value:Q"]).properties(height=30 + 22 * len(imp)), width="stretch")

    st.markdown(f"#### {t('mc_by_city')}")
    bc = [{t("city"): k, t("m_model"): v["model"]["mae"], t("m_cams"): v["cams"]["mae"], "n": v["model"]["n"]}
          for k, v in m.get("by_city", {}).items()]
    if bc:
        st.dataframe(pd.DataFrame(bc), hide_index=True, width="stretch")
    with st.expander(t("mc_cities")):
        for city in data.get("cities", []):
            st.markdown(f"- **{city['name']}**: {city['station_hours']:,} h · {', '.join(city['stations'][:4])}")
        st.caption(f"{data.get('start')} → {data.get('end')}")
    st.markdown(f"#### {t('mc_limits')}")
    for line in card.get("limits", []):
        st.markdown(f"- {line}")
    gate = card.get("gate", {})
    st.caption(t("mc_gate", result=gate.get("reason", "")))

if history:
    st.markdown(f"#### {t('mc_history')}")
    h = pd.DataFrame(history)
    h["run"] = pd.to_datetime(h["trained_at"]).dt.tz_localize(None)
    long = pd.concat([h[["run", "mae_model"]].rename(columns={"mae_model": "mae"}).assign(method=t("m_model")),
                      h[["run", "mae_cams"]].rename(columns={"mae_cams": "mae"}).assign(method=t("m_cams"))])
    st.altair_chart(alt.Chart(long).mark_line(point=alt.OverlayMarkDef(size=60), strokeWidth=2).encode(
        x=alt.X("run:T", title=None), y=alt.Y("mae:Q", title=t("mc_mae")),
        color=alt.Color("method:N", title=None, legend=alt.Legend(orient="top"),
                        scale=alt.Scale(range=["#0F4784", "#8A96A3"])),
        tooltip=[alt.Tooltip("run:T", format="%d %b %Y"), "method:N", "mae:Q"]).properties(height=240), width="stretch")
    st.dataframe(h.drop(columns=["run"]).iloc[::-1], hide_index=True, width="stretch")
