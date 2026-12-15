"""MausamIQ - air, heat and weather for Indian cities, with an ML PM2.5 forecast.
By Ibtidaa Tech.

Entry point for Streamlit:  streamlit run app.py
MCP server (Claude Desktop, VS Code ...):  python mcp_server.py
"""

from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent

st.set_page_config(
    page_title="MausamIQ · Ibtidaa Tech",
    page_icon=str(ROOT / "assets" / "logo.png"),
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "About": "MausamIQ by Ibtidaa Tech, From Beginning to Impact. https://ibtidaatech.com",
        "Report a bug": "mailto:ibtidaatech@gmail.com",
    },
)

from mausamiq import branding, ui  # noqa: E402  (after set_page_config)

if branding.LOGO_PNG.exists():
    st.logo(str(branding.LOGO_PNG), link="https://ibtidaatech.com", size="large")

ui.keep_widget_state()
ui.inject_css()
t = ui.t
P = ui.PAGES
pages = [
    st.Page(P["now"], title=t("nav_now"), icon=":material/air:", url_path="now", default=True),
    st.Page(P["forecast"], title=t("nav_forecast"), icon=":material/show_chart:", url_path="forecast"),
    st.Page(P["planner"], title=t("nav_planner"), icon=":material/directions_walk:", url_path="planner"),
    st.Page(P["ask"], title=t("nav_ask"), icon=":material/forum:", url_path="ask"),
    st.Page(P["compare"], title=t("nav_compare"), icon=":material/map:", url_path="compare"),
    st.Page(P["trends"], title=t("nav_trends"), icon=":material/calendar_month:", url_path="trends"),
    st.Page(P["health"], title=t("nav_health"), icon=":material/health_and_safety:", url_path="health"),
    st.Page(P["report"], title=t("nav_report"), icon=":material/picture_as_pdf:", url_path="report"),
    st.Page(P["model"], title=t("nav_model"), icon=":material/model_training:", url_path="model"),
    st.Page(P["mcp"], title=t("nav_mcp"), icon=":material/hub:", url_path="mcp"),
    st.Page(P["about"], title=t("nav_about"), icon=":material/info:", url_path="about"),
]
nav = st.navigation(pages, position="sidebar")

ui.sidebar()
ui.header()
nav.run()
ui.footer()
