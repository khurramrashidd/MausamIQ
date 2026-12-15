"""MausamIQ: air quality and heat for Indian cities, with an ML forecast that
learns from real monitoring stations, explained with SHAP. A product of
Ibtidaa Tech. Not affiliated with the India Meteorological Department."""

from pathlib import Path

APP_NAME = "MausamIQ"
APP_VERSION = "1.0.0"
REPO_URL = "https://github.com/khurramrashidd/MausamIQ"
APP_URL = "https://mausamiq.streamlit.app"
PREVIOUS_REPO_URL = "https://github.com/khurramrashidd/Urban-Climate-Intelligence-System"

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS = ASSETS / "fonts"
MODELS = ROOT / "models"

COMPANY = {
    "name": "Ibtidaa Tech",
    "tagline": "From Beginning to Impact",
    "mission": "Ibtidaa Tech builds sustainable, AI-powered products as a service, "
    "turning meaningful ideas into real-world impact.",
    "website": "https://ibtidaatech.com",
    "email": "ibtidaatech@gmail.com",
    "linkedin": "https://www.linkedin.com/company/ibtidaatech/",
    "youtube": "https://www.youtube.com/@IbtidaaTech",
    "instagram": "https://www.instagram.com/ibtidaatech/",
    "whatsapp": "https://whatsapp.com/channel/0029Vb6R2Pq0wajovObeUw1d",
}

AUTHOR = {
    "name": "Khurram Rashid",
    "github": "https://github.com/khurramrashidd",
    "linkedin": "https://www.linkedin.com/in/khurramrashidd",
}

ATTRIBUTION = ("Weather and air-quality data: Open-Meteo.com (CC BY 4.0), with air quality from the Copernicus "
               "Atmosphere Monitoring Service (CAMS). Station readings: OpenAQ. Not affiliated with IMD or CPCB.")
