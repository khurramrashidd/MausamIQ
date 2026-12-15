# MausamIQ

**Air, heat and weather for your city, with an ML forecast and health advice.**
A product of [Ibtidaa Tech](https://ibtidaatech.com) · *From Beginning to Impact*

**Live app:** https://mausamiq.streamlit.app

MausamIQ ("weather IQ") turns free, open weather and air-quality data into clear, local advice for any place in
India: how clean the air is right now on India's official **CPCB AQI** scale, how hot it really feels, what the next
**72 hours** look like, and **when it is safest to be outside**, in **English, Hindi and Urdu**.

The PM2.5 forecast is a real, tested machine-learning model: an **XGBoost** model that learns from **real monitoring
station readings** (OpenAQ) how the free CAMS forecast and the weather relate to what stations actually measure. It
is **retrained every week** by a GitHub Action, kept only if it beats the baselines on weeks it has never seen, and
every forecast is explained with **SHAP**.

No sign-up and no key is needed to use it: weather and CAMS air quality come from Open-Meteo, and the chat starts with
a free AI that needs no key.

> MausamIQ is the upgraded version of the [Urban Climate Intelligence System](https://github.com/khurramrashidd/Urban-Climate-Intelligence-System)
> Colab notebook. It is an independent Ibtidaa Tech project and is **not affiliated with IMD** (India Meteorological
> Department), its MAUSAM app, or **CPCB**.

---

## Features

**Now**
- India's National AQI (CPCB 2014): sub-index for PM2.5, PM10, NO₂, SO₂, O₃ and CO with the correct 24-hour / 8-hour
  averages, the category colour and health impact, and the main pollutant
- PM2.5 from **nearby monitoring stations** when there are any within 25 km (OpenAQ), otherwise the CAMS estimate
- Temperature, **heat index**, **wet-bulb temperature**, humidity, wind, **UV index** and **desert dust**
- Alerts for the next 3 days: severe heatwave (≥ 47 °C), heatwave (≥ 45 °C), hot day (≥ 40 °C), dangerous humid heat
  (wet-bulb ≥ 31 °C), humid heat (≥ 28 °C), hot night (min ≥ 28 °C), extreme UV, high dust
- What to do, best hours for a walk or a run, read aloud

**72-hour forecast**
- Hourly PM2.5 with an **80 % range**, against raw CAMS and the last two days of station readings
- Day-by-day AQI outlook; temperature and heat-index chart; CSV download
- **Why this forecast?** SHAP drivers for the next 24 hours (for example "CAMS PM2.5 forecast pushes up +27 %",
  "Wind pulls down -12 %")
- Until the first model is trained: CAMS corrected by how far it was off from nearby stations over the last day

**Outdoor planner**: every hour of the next 3 days rated *Good / Take care / Avoid* for a walk, a run, children
playing or outdoor work, from air, heat, UV and rain, and stricter for your health profile; best stretches listed.

**Ask MausamIQ**: chat about the air, heat and weather of the chosen place, by typing or speaking, answered from the
live data in English, Hindi, Urdu or Hinglish. Free AI first; built-in rules when every AI is busy. Replies that quote
AQI-sized numbers not in the data are rejected.

**Compare cities** on a map and a chart: AQI now, AQI tomorrow, tomorrow's maximum temperature.

**Seasonal trends**: the past 12 months, month by month (PM2.5, temperature, rain, poor-air days, 40 °C days) and a
PM2.5 heatmap by hour of day and month, from ERA5 and the CAMS archive.

**Health & tips**: a personal health profile (asthma / lung disease, heart disease, pregnancy, young children, older
adults, outdoor workers) kept only in your browser session; personal advice; masks, cleaner air at home and staying
cool; emergency numbers 108 and 112.

**Report & card**: a PDF city report (conditions, pollutants, alerts, 3-day table, forecast chart, best times,
advice), the hourly data as CSV, and a picture card for WhatsApp, all in English, Hindi or right-to-left Urdu.

**Model card**: training data, test accuracy against every baseline, accuracy by forecast hour and by city, accuracy
for places without stations, interval coverage, what the model relies on most, retrain history and limits.

**Your place**: 35 Indian city presets, search any place in India, or **Use my location** (the browser asks first;
the position is only used to fetch that spot's data and is never stored).

**MCP server**: the same tools for Claude Desktop, Claude Code, VS Code, Cursor or any MCP app.

---

## The ML forecast, honestly

| | |
|---|---|
| Target | PM2.5 measured by OpenAQ stations (µg/m³), median of up to 3 sensors per city |
| Horizons | 1 to 72 hours ahead (trained on 1, 2, 3, 6, 9, 12, 18, 24, 30, 36, 48, 60, 72 h) |
| Inputs | CAMS forecast for the target hour (PM2.5, PM10, NO₂, CO, SO₂, O₃, dust, AOD) and the next-24 h CAMS mean; weather for the target hour (temperature, humidity, wind as u/v, rain over 6 h, pressure, cloud, radiation); time of day, season and weekday; station readings **up to the forecast time only** (now, 24 h mean, yesterday, 6 h trend, CAMS bias) |
| Model | XGBoost (`xgb.train`, log target, early stopping), one model for all cities |
| Places without stations | 15 % of training rows hide the station inputs, so the model also learns the CAMS + weather case; the card reports that accuracy separately |
| Test | the latest 45 days, never seen in training (time split; 21 days before them for early stopping and intervals) |
| Baselines it must beat | raw CAMS, persistence (same as now), and CAMS corrected by the last 24 h station bias |
| Range | 80 % interval from validation errors per horizon, wider where there are no stations; test coverage is reported |
| Explanations | TreeSHAP (`pred_contribs`) per forecast and globally |
| Retrain | every Monday 02:47 IST (`.github/workflows/train.yml`); the new model is committed only if it passes the gate |

**Limits.** Training uses archived CAMS values for the forecast hours, so live errors are somewhat larger than the
test score. Station data can have gaps, faults and calibration differences. Ozone, NO₂ and the other pollutants are
not forecast by the ML model (their AQI uses CAMS). Heatwave alerts use IMD's absolute thresholds, not departure from
normal.

The repo ships **without a model**. The app works from the first minute with CAMS (station-corrected when it can) and
switches to the ML model as soon as the first retrain commits one.

---

## UN Sustainable Development Goals

**SDG 11 · Sustainable Cities and Communities** (target 11.6). Cities should reduce their environmental impact,
with special attention to air quality. MausamIQ makes each city's air visible, forecast and comparable, block by
block with "my location".

**SDG 3 · Good Health and Well-being** (target 3.9). Air pollution is one of the largest causes of illness and early
death in India. Personal advice, the outdoor planner and the mask, indoor-air and cooling tips help people, above all
children, older adults and people with asthma or heart disease, avoid the worst exposure.

**SDG 13 · Climate Action** (target 13.1). Heatwaves are getting longer and more humid. Heatwave, humid-heat
(wet-bulb) and hot-night alerts and practical cooling advice help people prepare for extreme heat.

---

## The MCP server

Built with the official [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) (v2). Places can be a
city key (`delhi`), a place name (`Panvel`) or `lat,lon`.

| Tool | What it does |
|---|---|
| `search_place` | Find places in India by name |
| `current_conditions` | CPCB AQI, sub-indices, heat index, wet-bulb, UV, dust, alerts, nearby stations |
| `pm25_forecast` | Up to 72 h of PM2.5 with 80 % range, day-by-day outlook, SHAP drivers |
| `best_outdoor_times` | Best stretches for an activity, stricter for sensitive groups |
| `compare_cities` | AQI now and tomorrow and tomorrow's heat for 2-10 places |
| `aqi_calculator` | CPCB AQI from concentrations (offline) |
| `heat_stress` | Heat index and wet-bulb from temperature and humidity (offline) |
| `forecast_model_card` | Accuracy, data and limits of the ML model |

Also resources `aqi://categories` and `city://{key}`, and prompts `should_i_go_out` and `city_briefing`.

**Claude Desktop** (Settings > Developer > Edit Config), with your own folder:

```json
{
  "mcpServers": {
    "mausamiq": {
      "command": "C:\\path\\to\\MausamIQ\\.venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\MausamIQ\\mcp_server.py"]
    }
  }
}
```

**Claude Code**: `claude mcp add mausamiq -- C:\path\to\MausamIQ\.venv\Scripts\python.exe C:\path\to\MausamIQ\mcp_server.py`

**VS Code**: the repo ships `.vscode/mcp.json`; open the folder and start `mausamiq` from Copilot Chat's tools.

**HTTP**: `python mcp_server.py --http --port 8000`, then connect to `http://127.0.0.1:8000/mcp`.

---

## Free services

| What | Service | Key |
|---|---|---|
| Weather forecast and history (ERA5) | Open-Meteo | none |
| Air quality forecast and archive (CAMS) | Open-Meteo Air Quality API | none |
| Place search | Open-Meteo Geocoding | none |
| Station PM2.5 (live and for training) | OpenAQ v3 | free `OPENAQ_API_KEY` |
| Chat | Pollinations > Cloudflare Workers AI > Groq > Gemini > built-in rules | Pollinations needs none; others optional |
| Read aloud, speech input, my location | the browser itself | none |

Open-Meteo is free for non-commercial use; MausamIQ is a free public service and caches every request for 30
minutes. Limits protect the free tiers: 40 chat answers and 300 place lookups per visitor per hour, 800 keyed AI calls
per day for the whole app.

---

## Project structure

```text
MausamIQ/
├── app.py                    # Streamlit entry point (11 pages)
├── mcp_server.py             # MCP server launcher (stdio, or --http)
├── scripts/train.py          # collect data and train the PM2.5 model (used by the weekly Action)
├── mausamiq/
│   ├── openmeteo.py          # weather, CAMS air quality, history, geocoding (cached)
│   ├── openaq.py             # stations near a point, hourly PM2.5, rate limits
│   ├── aqi.py                # CPCB AQI: breakpoints, sub-indices, categories
│   ├── heat.py               # heat index, wet-bulb, UV and dust levels, alerts
│   ├── features.py           # ML features per (forecast time, horizon), no look-ahead
│   ├── model.py, training.py # model, baselines, metrics, intervals, quality gate, model card
│   ├── forecast.py           # live snapshot: now, alerts, 72 h forecast, SHAP drivers, fallbacks
│   ├── advice.py             # health advice, hour ratings, best windows, tips (EN/HI/UR)
│   ├── ask.py                # chat: data summary for the AI, number check, rule answers
│   ├── report.py, card.py    # PDF report, CSV, PNG card (fpdf2 + HarfBuzz + pdfium)
│   ├── seasonal.py           # 12-month trends
│   ├── mcp_server.py, mcp_bridge.py
│   └── i18n.py, langs.py, cities.py, branding.py, ui.py, components.py, llm.py, guard.py, net.py, config.py
├── views/                    # now, forecast, planner, ask, compare, trends, health, report, model_card, mcp, about
├── models/                   # written by the weekly retrain
├── assets/                   # logo, Ibtidaa Tech logo, Noto fonts (OFL)
├── tests/                    # offline tests on a synthetic world (fake Open-Meteo and OpenAQ)
└── .streamlit/, .vscode/mcp.json, .github/workflows/ (tests.yml, train.yml)
```

---

## Run locally (Windows CMD)

```cmd
cd MausamIQ
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Open http://localhost:8501. Python 3.11 to 3.13 (3.12 recommended).

Keys are optional: copy `.streamlit\secrets.toml.example` to `.streamlit\secrets.toml` and add `OPENAQ_API_KEY` for
live station readings.

Train a model on your own computer (needs `OPENAQ_API_KEY` in the environment; about 30-60 minutes for all cities):

```cmd
set OPENAQ_API_KEY=your-key
python scripts\train.py --cities delhi,mumbai,kolkata,chennai,bengaluru,lucknow --days 365
```

Tests (offline):

```cmd
pip install -r requirements-dev.txt
python -m pytest -q
```

## Deploy on Streamlit Community Cloud

1. Push this repo to GitHub (`khurramrashidd/MausamIQ`).
2. On https://share.streamlit.io: **Create app** > repo `khurramrashidd/MausamIQ`, branch `main`, file `app.py`.
3. **Advanced settings**: Python **3.12**. Optionally paste `OPENAQ_API_KEY` (and any AI keys) into Secrets.
4. Set the app URL to `mausamiq` and deploy.

## Turn on the weekly retrain

1. Get a free key at https://explore.openaq.org.
2. GitHub repo > **Settings > Secrets and variables > Actions > New repository secret**: `OPENAQ_API_KEY`.
3. **Actions > Weekly model retrain > Run workflow** once. When it finishes, `models/` has the model and Streamlit
   Cloud redeploys with it. After that it runs every week by itself.

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `OPENAQ_API_KEY` | – | station readings (app) and training data (Action) |
| `POLLINATIONS_API_KEY` | – | optional Pollinations key |
| `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN` | – | Cloudflare Workers AI |
| `GROQ_API_KEY`, `GEMINI_API_KEY` | – | Groq, Gemini |
| `MAUSAMIQ_AI_PER_HOUR` | 40 | chat answers per visitor per hour |
| `MAUSAMIQ_LOOKUPS_PER_HOUR` | 300 | place searches per visitor per hour |
| `MAUSAMIQ_CLOUD_TEXT_PER_DAY` | 800 | keyed AI calls per day for the app |
| `MAUSAMIQ_CACHE_MINUTES` | 30 | how long live data is cached |
| `MAUSAMIQ_MODELS_DIR` | `models/` | where the model is read from |
| `MAUSAMIQ_AI_OFFLINE`, `MAUSAMIQ_NET_OFFLINE` | 0 | 1 = rules only / no web lookups |

## Privacy

No sign-up, no database and no tracking added by MausamIQ. Your health profile and chat stay in your browser session.
"Use my location" sends the position only to fetch that spot's weather and air data. Chat questions go, with the
place's data, to the free AI service that answers.

MausamIQ is an information tool, not an official warning service. For official warnings follow IMD and your state
authorities; for medical help call **108**.

## Credits

- Weather: [Open-Meteo.com](https://open-meteo.com) (CC BY 4.0), with ERA5 reanalysis (Copernicus Climate Change
  Service) and national weather-service models.
- Air quality: Copernicus Atmosphere Monitoring Service (CAMS) via the Open-Meteo Air Quality API.
- Station readings: [OpenAQ](https://openaq.org) and the agencies that publish to it (CPCB, state pollution control
  boards and others).
- AQI method: National Air Quality Index, Central Pollution Control Board (2014).
- Fonts: Noto Sans, Noto Sans Devanagari, Noto Naskh Arabic (SIL Open Font License, `assets/fonts/OFL.txt`).

---

Made by [Ibtidaa Tech](https://ibtidaatech.com) · Khurram Rashid · [GitHub](https://github.com/khurramrashidd)
