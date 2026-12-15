"""About: what MausamIQ is, how it works, the SDGs it serves, data credits and Ibtidaa Tech."""

import html

import streamlit as st

from mausamiq import APP_VERSION, ATTRIBUTION, AUTHOR, COMPANY, PREVIOUS_REPO_URL, REPO_URL, branding, ui

t = ui.t
lab = ui.lang()
ui.hero(t("ab_title"), t("ab_text"))

st.markdown(f"### {t('ab_how')}")
st.graphviz_chart("""
digraph G {
  rankdir=LR; bgcolor="transparent";
  node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, color="#E3E8F0", fillcolor="#FFFFFF"];
  edge [color="#5B6B7A"];
  om [label="Open-Meteo\\nweather + CAMS air\\n(no key)", fillcolor="#EAF0F8"];
  oaq [label="OpenAQ\\nstation PM2.5\\n(free key)", fillcolor="#EAF0F8"];
  calc [label="CPCB AQI, heat index,\\nwet-bulb, alerts"];
  ml [label="XGBoost PM2.5 model\\n1-72 h + 80% range + SHAP\\nretrained weekly", fillcolor="#0F4784", fontcolor="white"];
  out [label="Now, forecast, planner,\\nadvice, chat, report,\\ncard, MCP tools", fillcolor="#F2A93B"];
  om -> calc; oaq -> calc; om -> ml; oaq -> ml; calc -> out; ml -> out;
}
""", width="stretch")
for i in range(1, 6):
    st.markdown(f"- {t(f'ab_how_{i}')}")

st.markdown(f"### {t('ab_sdg')}")
st.markdown(branding.sdg_badges(branding.SDGS, lab), unsafe_allow_html=True)
cols = st.columns(3)
for col, goal in zip(cols, branding.SDGS, strict=True):
    info = branding.SDG[goal]
    with col:
        st.markdown(branding.card(f"{info['label']} · {info[lab]}", t(f"sdg{goal}"), info["color"]), unsafe_allow_html=True)

st.info(t("ab_not_imd"), icon=":material/info:")

st.markdown(f"### {t('ab_company')}")
c1, c2 = st.columns([1, 3], vertical_alignment="center")
with c1:
    if branding.IBTIDAA_LOGO.exists():
        st.image(str(branding.IBTIDAA_LOGO), width="stretch")
with c2:
    st.write(t("ab_company_text"))
    links = " · ".join(f'<a href="{html.escape(u)}" target="_blank">{n}</a>' for n, u in (
        ("ibtidaatech.com", COMPANY["website"]), ("LinkedIn", COMPANY["linkedin"]), ("YouTube", COMPANY["youtube"]),
        ("Instagram", COMPANY["instagram"]), ("WhatsApp", COMPANY["whatsapp"])))
    st.markdown(links, unsafe_allow_html=True)
    st.caption(f"Built by {AUTHOR['name']} · {AUTHOR['github']}")

st.markdown(f"### {t('ab_credits')}")
st.caption(ATTRIBUTION)
st.caption(f"MausamIQ v{APP_VERSION} · [{t('ab_source')}]({REPO_URL}) · [{t('ab_previous')}]({PREVIOUS_REPO_URL}) · "
           "Noto fonts under the SIL Open Font License")
