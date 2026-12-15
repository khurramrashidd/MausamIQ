"""Core logic, offline: AQI, heat, features, training, forecast, advice, chat rules, files, MCP."""

from __future__ import annotations

import json
import string

import numpy as np
import pandas as pd
import pytest
from conftest import MODEL_DIR, train_once

from mausamiq import (
    advice,
    aqi,
    ask,
    card,
    cities,
    features,
    forecast,
    heat,
    i18n,
    mcp_bridge,
    model,
    openaq,
    openmeteo,
    report,
    seasonal,
)


# ----------------------------------------------------------------------- AQI
@pytest.mark.parametrize("conc,expected", [(0, 0), (30, 50), (31, 51), (60, 100), (90, 200), (120, 300),
                                           (121, 301), (250, 400), (300, 420.5), (30.4, 51)])
def test_pm25_sub_index(conc, expected):
    assert aqi.sub_index("pm2_5", conc) == pytest.approx(expected, abs=0.1)


def test_aqi_categories_and_missing():
    assert aqi.category(45)["key"] == "good"
    assert aqi.category(100)["key"] == "satisfactory"
    assert aqi.category(201)["key"] == "poor"
    assert aqi.category(480)["key"] == "severe"
    assert aqi.category(None)["key"] == "unknown"
    assert aqi.sub_index("pm2_5", None) is None
    assert aqi.sub_index("carbon_monoxide", 2.0) == pytest.approx(100)


def test_current_aqi_uses_rolling_means_and_prominent():
    idx = pd.date_range("2026-01-01", periods=30, freq="h", tz="Asia/Kolkata")
    df = pd.DataFrame({"pm2_5": 100.0, "pm10": 80.0, "nitrogen_dioxide": 20.0, "ozone": 30.0,
                       "carbon_monoxide": 500.0, "sulphur_dioxide": 5.0}, index=idx)
    cur = aqi.current(df)
    assert cur["prominent"] == "pm2_5"
    assert cur["aqi"] == pytest.approx(aqi.sub_index("pm2_5", 100.0))
    empty = aqi.current(pd.DataFrame({"pm2_5": [np.nan] * 3}, index=idx[:3]))
    assert empty["aqi"] is None


# ---------------------------------------------------------------------- heat
def test_heat_index_and_wet_bulb():
    assert heat.heat_index(35, 75) == pytest.approx(53.3, abs=0.6)
    assert heat.wet_bulb(35, 75) == pytest.approx(31.1, abs=0.3)
    assert heat.heat_index(20, 50) < 22
    assert heat.heat_category(45)["key"] == "danger"


def test_heat_alerts():
    today = pd.Timestamp.now(tz="Asia/Kolkata").normalize()
    idx = pd.date_range(today, periods=72, freq="h")
    hours = idx.hour.to_numpy()
    temp = 36 + 11 * np.sin(np.pi * np.clip(hours - 6, 0, 12) / 12)  # max about 47
    df = pd.DataFrame({"temperature_2m": temp, "relative_humidity_2m": 20.0, "uv_index": 11.5, "dust": 200.0}, index=idx)
    kinds = {a["kind"] for a in heat.alerts(df)}
    assert {"severe_heatwave", "uv_extreme", "dust_high", "hot_night"} <= kinds


# ------------------------------------------------------------------ features
def test_features_use_only_past_station_data():
    world = openmeteo.history(28.61, 77.21, pd.Timestamp("2026-03-01").date(), pd.Timestamp("2026-03-10").date())
    world["obs_pm25"] = np.arange(len(world), dtype=float)
    base = features.prepare(world)
    origin = base.index[100]
    X = features.make(base, [1, 24, 48], pd.Index([origin]))
    assert len(X) == 3 and list(X.columns[: len(features.FEATURES)]) == features.FEATURES
    assert (X["obs_now"] == 100).all()  # value at the origin, for every horizon
    assert set(X["y"]) == {101, 124, 148}  # targets are the future
    assert X.loc[X["h"] == 48, "obs_same_hour_yday"].isna().all()  # t+48-24 is still in the future
    assert X.loc[X["h"] == 24, "obs_same_hour_yday"].iloc[0] == 100
    hidden = features.hide_station_data(X[features.FEATURES], 1.0)
    assert hidden[features.OBS_FEATURES].isna().all().all()


# ------------------------------------------------------------------ training
def test_training_beats_baselines_and_writes_card():
    c = train_once()["card"]
    m = c["metrics"]
    assert c["gate"]["passed"]
    assert m["overall"]["model"]["mae"] < m["overall"]["cams"]["mae"]
    assert m["overall"]["model"]["mae"] < m["overall"]["persistence"]["mae"]
    assert m["overall"]["model"]["mae"] < m["overall"]["cams_bias"]["mae"]
    assert m["without_station_data"]["model"]["mae"] < m["without_station_data"]["cams"]["mae"]
    assert 0.6 <= m["interval_coverage_80"] <= 0.95
    assert c["features"] == features.FEATURES
    for name in (model.MODEL_FILE, model.CARD_FILE, model.HISTORY_FILE):
        assert (MODEL_DIR / name).exists()
    assert [x["key"] for x in c["data"]["cities"]] == ["delhi", "mumbai", "lucknow"]  # Srinagar has no stations


def test_model_with_other_features_is_ignored(tmp_path):
    for name in (model.MODEL_FILE, model.HISTORY_FILE):
        (tmp_path / name).write_bytes((MODEL_DIR / name).read_bytes())
    c = json.loads((MODEL_DIR / model.CARD_FILE).read_text())
    c["features"] = c["features"][:-1]
    (tmp_path / model.CARD_FILE).write_text(json.dumps(c))
    assert model.load(tmp_path) is None
    assert model.load(MODEL_DIR) is not None


# ------------------------------------------------------------------ forecast
def test_forecast_with_model():
    s = forecast.build(cities.get("delhi"))
    assert s.mode == "ml"
    assert len(s.forecast) == 72
    f = s.forecast
    assert (f["lo"] <= f["pred"] + 1e-6).all() and (f["pred"] <= f["hi"] + 1e-6).all()
    assert s.drivers and all("percent" in d for d in s.drivers)
    assert s.aqi_now["pm25_source"] == "stations" and s.stations
    assert s.daily is not None and len(s.daily) >= 3


def test_forecast_fallbacks(no_model):
    s = forecast.build(cities.get("mumbai"))
    assert s.mode == "cams_corrected" and s.forecast["lo"].isna().all() and not s.drivers
    s2 = forecast.build(cities.get("srinagar"))  # no stations
    assert s2.mode == "cams" and s2.aqi_now["pm25_source"] == "cams"


def test_forecast_without_openaq_key(no_openaq):
    assert not openaq.available()
    s = forecast.build(cities.get("kolkata"))
    assert s.stations == [] and s.mode == "ml"


# -------------------------------------------------------------------- advice
def test_rating_is_stricter_for_sensitive_people():
    r_normal, _ = advice.rate("exercise", 2, 0, 0, 0, sensitive=False)
    r_sensitive, why = advice.rate("exercise", 2, 0, 0, 0, sensitive=True)
    assert r_normal == 1 and r_sensitive == 2 and why == ["air"]
    assert advice.rate("work", 0, 4, 0, 0, sensitive=False)[0] == 2
    assert advice.rate("walk", 0, 0, 0, 5, sensitive=False) == (1, ["rain"])


def test_planner_and_windows():
    s = forecast.build(cities.get("bengaluru"))
    plan = advice.planner(s.frame, s.forecast, "walk", set(), hours=72)
    assert 60 <= len(plan) <= 72 and set(plan["rating"]) <= {0, 1, 2}
    wins = advice.best_windows(plan)
    for w in wins:
        assert 5 <= w["start"].hour <= 21 and w["end"] > w["start"]


def test_advice_languages_and_profiles():
    for lang in ("en", "hi", "ur"):
        tips = advice.advice(250, 45, {"asthma", "outdoor_worker"}, lang)
        assert len(tips) >= 5
    assert advice.advice(30, 20, set(), "en") == ["Air is clean. Enjoy time outdoors."]
    assert len(advice.advice(150, None, {"heart"}, "en")) > len(advice.advice(150, None, set(), "en"))


# ---------------------------------------------------------------------- chat
def test_rules_answer_all_languages():
    s = forecast.build(cities.get("delhi"))
    for lang, q in (("en", "Should I wear a mask? Can I run tomorrow?"), ("hi", "क्या कल बारिश होगी? मास्क?"),
                    ("ur", "کیا گرمی ہوگی؟")):
        text, by = ask.answer(q, s, set(), lang)
        assert by == "rules" and len(text) > 40
        assert ask._RULE_TEXT["rules_note"][lang] in text


def test_scripted_ai_answer_and_number_check(scripted_ai):
    replies, seen = scripted_ai
    s = forecast.build(cities.get("delhi"))
    a = int(round(s.aqi_now["aqi"]))
    replies.append(lambda sy, u: f"The AQI is {a}, so keep your run short and indoors today.")
    text, by = ask.answer("Can I run?", s, set(), "en")
    assert by == "pollinations" and str(a) in text
    data = json.loads(seen[0][1].split("DATA:\n", 1)[1].split("\n\n", 1)[0])
    assert data["aqi_now"] == a and data["days"]
    replies.clear()
    replies.append(lambda sy, u: "The AQI is 137 and falling, enjoy the clean air outside.")  # invented number
    text, by = ask.answer("Can I run?", s, set(), "en")
    assert by == "rules"


def test_hindi_answer_must_be_in_devanagari(scripted_ai):
    replies, _ = scripted_ai
    replies.append(lambda sy, u: "This answer is in English even though Hindi was asked for.")
    s = forecast.build(cities.get("delhi"))
    _, by = ask.answer("हवा कैसी है?", s, set(), "hi")
    assert by == "rules"


# --------------------------------------------------------------------- files
@pytest.mark.parametrize("lang", ["en", "hi", "ur"])
def test_report_card_csv(lang):
    s = forecast.build(cities.get("lucknow"))
    pdf = report.make_pdf(s, lang, {"asthma"})
    assert pdf[:4] == b"%PDF" and len(pdf) > 20000
    png = card.make_png(report.card_data(s, lang, set()), lang)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    csv = report.hourly_csv(s).decode()
    assert "station_pm25_ugm3" in csv and "mausamiq_pm25_ugm3" in csv
    assert "https://mausamiq.streamlit.app" in report.share_text(s, lang)


def test_seasonal():
    hourly = seasonal.year(19.07, 72.88)
    m = seasonal.monthly(hourly)
    assert 12 <= len(m) <= 13
    hl = seasonal.highlights(m)
    assert hl["worst_air_month"] in m.index and hl["hottest_month"] in m.index
    assert seasonal.hour_by_month(hourly).shape[1] == 24


def test_geocode_and_cities():
    assert openmeteo.geocode("Panvel")[0]["name"] == "Panvel"
    assert openmeteo.geocode("zzzz") == []
    near, km = cities.nearest(18.99, 73.11)
    assert near.key in ("navi_mumbai", "mumbai", "thane") and km < 40


# ---------------------------------------------------------------------- i18n
def test_every_string_has_three_languages_with_same_placeholders():
    fmt = string.Formatter()
    for key, entry in i18n.S.items():
        assert set(entry) == {"en", "hi", "ur"}, key
        names = [{f for _, f, _, _ in fmt.parse(entry[lang]) if f} for lang in ("en", "hi", "ur")]
        assert names[0] == names[1] == names[2], key


def test_day_and_span_labels():
    today = pd.Timestamp("2026-12-14").date()
    assert i18n.day_label(today, "en", today) == "Today"
    assert i18n.day_label(pd.Timestamp("2026-12-16").date(), "hi", today).startswith("बुध")
    a, b = pd.Timestamp("2026-12-16 14:00"), pd.Timestamp("2026-12-16 22:00")
    assert i18n.span_label(a, b, "ur", today).endswith("22:00 تک")


# ----------------------------------------------------------------------- MCP
def test_mcp_tools():
    names = [t.name for t in mcp_bridge.list_tools()]
    assert names == ["search_place", "current_conditions", "pm25_forecast", "best_outdoor_times", "compare_cities",
                     "aqi_calculator", "heat_stress", "forecast_model_card"]
    c = mcp_bridge.call("current_conditions", {"place": "delhi"})
    assert c.ok and c.data["aqi"] and c.data["stations"]
    f = mcp_bridge.call("pm25_forecast", {"place": "19.0,73.1", "hours": 12, "step": 6})
    assert f.ok and len(f.data["hourly"]) == 2 and f.data["method"] == "ml"
    b = mcp_bridge.call("best_outdoor_times", {"place": "Lucknow", "activity": "kids", "groups": ["asthma"]})
    assert b.ok and b.data["groups"] == ["asthma"]
    cmp_ = mcp_bridge.call("compare_cities", {"places": ["delhi", "chennai"]})
    assert cmp_.ok and len(cmp_.data["cities"]) == 2
    calc = mcp_bridge.call("aqi_calculator", {"pm25": 95, "pm10": 180, "no2": 40})
    assert calc.ok and calc.data["category"] == "Poor" and calc.data["main_pollutant"] == "PM2.5"
    assert not mcp_bridge.call("aqi_calculator", {}).ok
    assert not mcp_bridge.call("current_conditions", {"place": "zzzz"}).ok
    assert mcp_bridge.call("forecast_model_card", {}).data["trained"]
    ex = mcp_bridge.extras()
    assert {"aqi://categories", "city://{key}"} <= {r["uri"] for r in ex["resources"]}
    assert {p["name"] for p in ex["prompts"]} == {"should_i_go_out", "city_briefing"}
