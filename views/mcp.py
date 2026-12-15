"""MCP tools: try MausamIQ's MCP server from the browser, and connect it to an AI app."""

import json

import streamlit as st

from mausamiq import mcp_bridge, ui

t = ui.t
ui.hero(t("mcp_title"), t("mcp_text"))
tools = {x.name: x for x in mcp_bridge.list_tools()}
EXAMPLES = {
    "search_place": {"name": "Panvel"},
    "current_conditions": {"place": ui.place().key if not ui.place().key.startswith("custom_") else
                           f"{ui.place().lat},{ui.place().lon}"},
    "pm25_forecast": {"place": "delhi", "hours": 24, "step": 3},
    "best_outdoor_times": {"place": "mumbai", "activity": "exercise", "groups": ["asthma"]},
    "compare_cities": {"places": ["delhi", "kolkata", "chennai", "bengaluru"]},
    "aqi_calculator": {"pm25": 95, "pm10": 180, "no2": 40},
    "heat_stress": {"temperature_c": 38, "humidity_pct": 65},
    "forecast_model_card": {},
}
if st.session_state.get("mcp_tool") not in tools:
    st.session_state["mcp_tool"] = "current_conditions"
name = st.selectbox(t("mcp_tool"), list(tools), key="mcp_tool")
info = tools[name]
st.markdown(f"**{info.title}** · `{name}` {'· read-only' if info.read_only else ''}")
st.caption(info.description)
args_text = st.text_area(t("mcp_args"), json.dumps(EXAMPLES.get(name, {}), ensure_ascii=False), key=f"mcp_args_{name}",
                         height=90)
if st.button(t("mcp_run"), type="primary", icon=":material/play_arrow:"):
    try:
        args = json.loads(args_text or "{}")
    except ValueError as exc:
        st.error(f"JSON: {exc}")
        st.stop()
    with st.spinner(t("loading")):
        call = mcp_bridge.call(name, args if isinstance(args, dict) else {})
    st.markdown(f"**{t('mcp_result')}** · {call.ms} ms")
    if call.ok:
        st.json(call.data, expanded=2)
    else:
        st.error(call.error)

with st.expander(t("mcp_connect"), expanded=False):
    st.markdown("**Claude Desktop** (`claude_desktop_config.json`), **VS Code** (`.vscode/mcp.json` is included), "
                "**Cursor** or any MCP client:")
    st.code(json.dumps({"mcpServers": {"mausamiq": {"command": "python", "args": ["C:/path/to/MausamIQ/mcp_server.py"]}}},
                       indent=2), language="json")
    st.code("python mcp_server.py            # stdio\npython mcp_server.py --http     # http://127.0.0.1:8000/mcp",
            language="bash")
    extras = mcp_bridge.extras()
    st.markdown("**Resources:** " + ", ".join(f"`{r['uri']}`" for r in extras["resources"]))
    st.markdown("**Prompts:** " + ", ".join(f"`{p['name']}`" for p in extras["prompts"]))
