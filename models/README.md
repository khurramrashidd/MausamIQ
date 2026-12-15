# models/

The weekly GitHub Action (`.github/workflows/train.yml`) writes the trained
PM2.5 model here:

- `pm25_xgb.json` - the XGBoost model
- `model_card.json` - data, test accuracy against baselines, intervals, limits
- `history.json` - every retrain run, kept or not

Until the first run, the app shows the CAMS forecast (corrected by nearby
stations when it can) and the Model card page explains how to train.
