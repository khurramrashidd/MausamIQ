# Changelog

## 1.0.0 – 2026-12-14

First release of MausamIQ, the upgrade of the Urban Climate Intelligence System Colab notebook
(OpenWeatherMap + stacked ensemble + Gradio).

- Streamlit app with Ibtidaa Tech branding; interface in English, Hindi and Urdu (right-to-left)
- Keyless data: Open-Meteo weather, ERA5 history, CAMS air quality and geocoding; OpenAQ station readings with a
  free key
- India's CPCB AQI with correct averaging, sub-indices, categories and health impacts
- Heat index, wet-bulb, UV and dust; heatwave, humid-heat, hot-night, UV and dust alerts
- PM2.5 forecast for 1-72 hours from an XGBoost model trained on real station readings, with 80 % ranges, SHAP
  drivers, a quality gate against CAMS, persistence and station-corrected CAMS, and a weekly GitHub Action retrain;
  CAMS fallback (station-corrected when possible) until the first model exists
- Model card page: data, accuracy against baselines, by horizon and city, interval coverage, importance, history
- Outdoor planner (hour-by-hour ratings for 4 activities), personal health profile (session only), tips
- Ask MausamIQ chat (free AI chain, number check, built-in rules) with speech input and read aloud
- Compare cities (map and chart), 12-month seasonal trends
- PDF city report, CSV data and a shareable PNG card in three languages
- Place search and "Use my location"
- MCP server: 8 tools, 2 resources and 2 prompts (stdio and Streamable HTTP)
- No API key in the code; all keys optional and read from secrets
- Offline test suite on a synthetic world (fake Open-Meteo and OpenAQ) and GitHub Actions workflows
