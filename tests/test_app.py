"""End-to-end UI checks with Streamlit's AppTest (no browser), offline: the
synthetic world for data and the built-in rules instead of online AI."""

from __future__ import annotations

import pytest
from conftest import ROOT
from streamlit.testing.v1 import AppTest

APP = str(ROOT / "app.py")
PAGES = ["views/now.py", "views/forecast.py", "views/planner.py", "views/ask.py", "views/compare.py",
         "views/trends.py", "views/health.py", "views/report.py", "views/model_card.py", "views/mcp.py",
         "views/about.py"]


def _app(lang: str = "en") -> AppTest:
    at = AppTest.from_file(APP, default_timeout=180)
    at.session_state["lang"] = lang
    return at


def _ok(at: AppTest) -> None:
    assert not at.exception, [e.value for e in at.exception]


def _text(at: AppTest) -> str:
    return " ".join([m.value for m in at.markdown] + [c.value for c in at.caption] + [s.value for s in at.subheader])


def _button(at: AppTest, label: str):
    found = [b for b in at.button if b.label == label]
    assert found, [b.label for b in at.button]
    return found[0]


def _open(page: str, lang: str = "en") -> AppTest:
    at = _app(lang)
    at.run()
    at.switch_page(page).run()
    _ok(at)
    return at


@pytest.mark.parametrize("lang", ["en", "hi", "ur"])
@pytest.mark.parametrize("page", PAGES)
def test_pages_render(page, lang):
    at = _open(page, lang)
    assert "Ibtidaa Tech" in _text(at)


def test_now_page_content():
    at = _open("views/now.py")
    text = _text(at)
    assert "Right now in Delhi" in text and "Air Quality Index (CPCB)" in text
    assert "PM2.5 from nearby stations" in text and "Station 1" in at.dataframe[0].value.to_string()
    assert any(m.label == "Heat index" for m in at.metric)


def test_switch_city_and_search_place():
    at = _open("views/now.py")
    at.selectbox(key="city_key").set_value("chennai").run()
    _ok(at)
    assert "Right now in Chennai" in _text(at)
    at.text_input(key="place_q").input("Panvel")
    _button(at, "Search").click().run()
    _ok(at)
    _button(at, "Use this place").click().run()
    _ok(at)
    assert at.session_state["city_key"] == "__custom__"
    assert "Right now in Panvel, Somewhere" in _text(at)


def test_forecast_page_ml_and_fallback(no_model):
    at = _open("views/forecast.py")
    assert "The ML model is not trained yet" in _text(at)
    assert "Drivers appear once the ML model is trained." in _text(at)


def test_forecast_page_with_model():
    at = _open("views/forecast.py")
    text = _text(at)
    assert "MausamIQ ML model (XGBoost)" in text and "pushes up" in text or "pulls down" in text
    assert [d for d in at.get("download_button")]


def test_planner_activity_and_profile():
    at = _open("views/health.py")
    at.session_state["profile"] = ["asthma"]
    at.run()
    _ok(at)
    assert "Carry your reliever inhaler" in _text(at)
    at.switch_page("views/planner.py").run()
    _ok(at)
    assert at.session_state["profile"] == ["asthma"]
    assert "Asthma / lung disease" in _text(at)
    at.session_state["activity"] = "kids"
    at.run()
    _ok(at)
    assert "Best times" in _text(at)


def test_chat_with_rules_then_clear():
    at = _open("views/ask.py")
    _button(at, "Should I wear a mask today?").click().run()
    _ok(at)
    chat = at.session_state["chat_delhi"]
    assert chat[0]["role"] == "user" and chat[1]["provider"] == "rules"
    assert "N95" in chat[1]["content"] or "mask" in chat[1]["content"]
    at.chat_input(key="chat_q").set_value("Will it rain tomorrow?").run()
    _ok(at)
    assert len(at.session_state["chat_delhi"]) == 4
    _button(at, "Clear chat").click().run()
    assert at.session_state["chat_delhi"] == []


def test_chat_hindi_answer_language():
    at = _open("views/ask.py", "hi")
    _button(at, "क्या आज मास्क पहनना चाहिए?").click().run()
    _ok(at)
    answer = at.session_state["chat_delhi"][1]["content"]
    assert "दिल्ली" in answer


def test_compare_page():
    at = _open("views/compare.py")
    assert "Worst air now" in " ".join(e.value for e in at.error)
    assert len(at.dataframe[0].value) == 6
    at.session_state["cmp_metric"] = "tmax_tomorrow"
    at.run()
    _ok(at)


def test_trends_load():
    at = _open("views/trends.py")
    _button(at, "Load the last 12 months").click().run()
    _ok(at)
    assert any(m.label == "Worst air" for m in at.metric)


def test_report_downloads():
    at = _open("views/report.py", "ur")
    labels = [d.proto.label for d in at.get("download_button")]
    assert len(labels) == 3


def test_model_card_page(no_model):
    at = _open("views/model_card.py")
    assert "No model has been trained yet" in " ".join(i.value for i in at.info)


def test_model_card_with_model():
    at = _open("views/model_card.py")
    assert "lower error than raw CAMS" in " ".join(s.value for s in at.success)
    assert len(at.dataframe) >= 2


def test_mcp_page_runs_tool():
    at = _open("views/mcp.py")
    at.selectbox(key="mcp_tool").set_value("aqi_calculator").run()
    _button(at, "Run tool").click().run()
    _ok(at)
    assert at.json and "Poor" in at.json[0].value


def test_chat_limit(monkeypatch):
    from mausamiq import ui

    at = _open("views/ask.py")
    monkeypatch.setitem(ui.guard().limits, "ai", 0)
    _button(at, "Should I wear a mask today?").click().run()
    _ok(at)
    assert at.warning and "Try again" in at.warning[0].value
