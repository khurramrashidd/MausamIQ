"""Interface text in English, Hindi and Urdu, plus date and time formatting."""

from __future__ import annotations

from datetime import date, datetime

LANGUAGES = {"en": "English", "hi": "हिन्दी", "ur": "اردو"}


def _t(en: str, hi: str, ur: str) -> dict:
    return {"en": en, "hi": hi, "ur": ur}


S: dict[str, dict[str, str]] = {
    # ----------------------------------------------------------- shell
    "tagline": _t("Air, heat and weather for your city, with an ML forecast and health advice.",
                  "आपके शहर की हवा, गर्मी और मौसम, ML पूर्वानुमान और सेहत की सलाह के साथ।",
                  "آپ کے شہر کی ہوا، گرمی اور موسم، ML پیش گوئی اور صحت کے مشورے کے ساتھ۔"),
    "by": _t("by Ibtidaa Tech", "Ibtidaa Tech की पेशकश", "Ibtidaa Tech کی پیشکش"),
    "rights": _t("Ibtidaa Tech · From Beginning to Impact", "Ibtidaa Tech · शुरुआत से असर तक", "Ibtidaa Tech · آغاز سے اثر تک"),
    "nav_now": _t("Now", "अभी", "ابھی"),
    "nav_forecast": _t("72-hour forecast", "72 घंटे का पूर्वानुमान", "72 گھنٹے کی پیش گوئی"),
    "nav_planner": _t("Outdoor planner", "बाहर जाने की योजना", "باہر جانے کا منصوبہ"),
    "nav_ask": _t("Ask MausamIQ", "MausamIQ से पूछें", "MausamIQ سے پوچھیں"),
    "nav_compare": _t("Compare cities", "शहरों की तुलना", "شہروں کا موازنہ"),
    "nav_trends": _t("Seasonal trends", "मौसमी रुझान", "موسمی رجحانات"),
    "nav_health": _t("Health & tips", "सेहत और सुझाव", "صحت اور مشورے"),
    "nav_report": _t("Report & card", "रिपोर्ट और कार्ड", "رپورٹ اور کارڈ"),
    "nav_model": _t("Model card", "मॉडल कार्ड", "ماڈل کارڈ"),
    "nav_mcp": _t("MCP tools", "MCP टूल्स", "MCP ٹولز"),
    "nav_about": _t("About", "परिचय", "تعارف"),
    "ui_language": _t("App language", "ऐप की भाषा", "ایپ کی زبان"),
    "place": _t("Place", "जगह", "جگہ"),
    "city": _t("City", "शहर", "شہر"),
    "search_place": _t("Or search any place in India", "या भारत में कोई भी जगह खोजें", "یا بھارت میں کوئی بھی جگہ تلاش کریں"),
    "search_ph": _t("e.g. Panvel, Shimla, Gaya", "जैसे पनवेल, शिमला, गया", "جیسے پنویل، شملہ، گیا"),
    "search_btn": _t("Search", "खोजें", "تلاش کریں"),
    "no_results": _t("No place found with that name.", "इस नाम की कोई जगह नहीं मिली।", "اس نام کی کوئی جگہ نہیں ملی۔"),
    "pick_result": _t("Choose the place", "जगह चुनें", "جگہ چنیں"),
    "use_place": _t("Use this place", "यह जगह चुनें", "یہ جگہ چنیں"),
    "my_location": _t("Use my location", "मेरी लोकेशन", "میری لوکیشن"),
    "finding": _t("Finding you…", "लोकेशन ढूँढ रहे हैं…", "لوکیشن ڈھونڈ رہے ہیں…"),
    "denied": _t("Location permission was denied.", "लोकेशन की अनुमति नहीं मिली।", "لوکیشن کی اجازت نہیں ملی۔"),
    "failed": _t("Could not get your location.", "आपकी लोकेशन नहीं मिल सकी।", "آپ کی لوکیشن نہیں مل سکی۔"),
    "unsupported": _t("Not supported in this browser.", "इस ब्राउज़र में यह सुविधा नहीं है।", "اس براؤزر میں یہ سہولت نہیں ہے۔"),
    "my_place": _t("My location", "मेरी लोकेशन", "میری لوکیشن"),
    "near": _t("near {city} ({km} km)", "{city} के पास ({km} किमी)", "{city} کے قریب ({km} کلومیٹر)"),
    "location_note": _t("Your position is used only to fetch data for that spot. It is not stored.",
                        "आपकी लोकेशन सिर्फ़ उस जगह का डेटा लाने के लिए इस्तेमाल होती है। इसे सहेजा नहीं जाता।",
                        "آپ کی لوکیشن صرف اس جگہ کا ڈیٹا لانے کے لیے استعمال ہوتی ہے۔ اسے محفوظ نہیں کیا جاتا۔"),
    "profile_side": _t("My health profile: {items}", "मेरी सेहत प्रोफ़ाइल: {items}", "میری صحت پروفائل: {items}"),
    "profile_none": _t("No health profile set (Health & tips page).", "कोई सेहत प्रोफ़ाइल नहीं (सेहत और सुझाव पेज)।",
                       "کوئی صحت پروفائل نہیں (صحت اور مشورے صفحہ)۔"),
    "data_status": _t("Data", "डेटा", "ڈیٹا"),
    "status_openmeteo": _t("Weather and CAMS air: Open-Meteo (no key)", "मौसम और CAMS हवा: Open-Meteo (key नहीं)",
                           "موسم اور CAMS ہوا: Open-Meteo (key نہیں)"),
    "status_openaq_on": _t("Station readings: OpenAQ on", "स्टेशन रीडिंग: OpenAQ चालू", "اسٹیشن ریڈنگ: OpenAQ چالو"),
    "status_openaq_off": _t("Station readings: add OPENAQ_API_KEY", "स्टेशन रीडिंग: OPENAQ_API_KEY जोड़ें",
                            "اسٹیشن ریڈنگ: OPENAQ_API_KEY شامل کریں"),
    "status_model_on": _t("ML model: trained {date}", "ML मॉडल: {date} को ट्रेन हुआ", "ML ماڈل: {date} کو ٹرین ہوا"),
    "status_model_off": _t("ML model: not trained yet (CAMS shown)", "ML मॉडल: अभी ट्रेन नहीं हुआ (CAMS दिखाया)",
                           "ML ماڈل: ابھی ٹرین نہیں ہوا (CAMS دکھایا)"),
    "ai_services": _t("Free AI, tried in this order", "मुफ़्त AI, इसी क्रम में", "مفت AI، اسی ترتیب میں"),
    "ai_on": _t("on", "चालू", "چالو"),
    "ai_no_key": _t("no key", "key नहीं", "key نہیں"),
    "ai_rules": _t("Built-in rules (always on)", "बिल्ट-इन नियम (हमेशा चालू)", "بلٹ اِن اصول (ہمیشہ چالو)"),
    "limit_reached": _t("You have used this hour's {limit} {what}. Try again in about {minutes} min.",
                        "आपने इस घंटे की {limit} {what} इस्तेमाल कर लीं। लगभग {minutes} मिनट बाद फिर कोशिश करें।",
                        "آپ نے اس گھنٹے کی {limit} {what} استعمال کر لیں۔ تقریباً {minutes} منٹ بعد دوبارہ کوشش کریں۔"),
    "what_ai": _t("AI answers", "AI जवाब", "AI جوابات"),
    "what_lookup": _t("lookups", "खोजें", "تلاشیں"),
    "data_error": _t("Could not load data for this place right now ({error}). Please try again in a minute.",
                     "अभी इस जगह का डेटा नहीं आ सका ({error})। एक मिनट बाद फिर कोशिश करें।",
                     "ابھی اس جگہ کا ڈیٹا نہیں آ سکا ({error})۔ ایک منٹ بعد دوبارہ کوشش کریں۔"),
    "loading": _t("Fetching weather and air quality…", "मौसम और हवा का डेटा ला रहे हैं…", "موسم اور ہوا کا ڈیٹا لا رہے ہیں…"),
    "read_aloud": _t("Read aloud", "सुनें", "سنیں"),
    "stop": _t("Stop", "रोकें", "روکیں"),
    "no_voice": _t("No {lang} voice on this device", "इस डिवाइस पर {lang} आवाज़ नहीं", "اس ڈیوائس پر {lang} آواز نہیں"),
    "attribution": _t("Weather: Open-Meteo (CC BY 4.0, ERA5 and forecast models). Air quality: CAMS via Open-Meteo. "
                      "Station readings: OpenAQ. Not affiliated with IMD or CPCB.",
                      "मौसम: Open-Meteo (CC BY 4.0, ERA5 और पूर्वानुमान मॉडल)। हवा: Open-Meteo के ज़रिए CAMS। "
                      "स्टेशन रीडिंग: OpenAQ। IMD या CPCB से संबद्ध नहीं।",
                      "موسم: Open-Meteo (CC BY 4.0، ERA5 اور پیش گوئی ماڈل)۔ ہوا: Open-Meteo کے ذریعے CAMS۔ "
                      "اسٹیشن ریڈنگ: OpenAQ۔ IMD یا CPCB سے وابستہ نہیں۔"),
    "disclaimer": _t("MausamIQ is an information tool, not an official warning service. For official warnings follow IMD "
                     "and your state authorities; for medical help call 108.",
                     "MausamIQ जानकारी का साधन है, आधिकारिक चेतावनी सेवा नहीं। आधिकारिक चेतावनी के लिए IMD और राज्य "
                     "प्रशासन को देखें; मेडिकल मदद के लिए 108 पर कॉल करें।",
                     "MausamIQ معلومات کا ذریعہ ہے، سرکاری انتباہی سروس نہیں۔ سرکاری انتباہ کے لیے IMD اور ریاستی انتظامیہ "
                     "کو دیکھیں؛ طبی مدد کے لیے 108 پر کال کریں۔"),
    # ----------------------------------------------------------- now
    "now_title": _t("Right now in {place}", "{place} में अभी", "{place} میں ابھی"),
    "updated": _t("Updated {time} IST", "{time} IST पर अपडेट", "{time} IST پر اپڈیٹ"),
    "aqi": _t("Air Quality Index (CPCB)", "वायु गुणवत्ता सूचकांक (CPCB)", "ہوا کے معیار کا اشاریہ (CPCB)"),
    "prominent": _t("Main pollutant: {p}", "मुख्य प्रदूषक: {p}", "اہم آلودگی: {p}"),
    "from_stations": _t("PM2.5 from nearby stations (24-hour mean {v} µg/m³)",
                        "PM2.5 पास के स्टेशनों से (24 घंटे का औसत {v} µg/m³)",
                        "PM2.5 قریبی اسٹیشنوں سے (24 گھنٹے کا اوسط {v} µg/m³)"),
    "from_cams": _t("Estimated from the CAMS model (no station reading used)",
                    "CAMS मॉडल से अनुमान (स्टेशन रीडिंग नहीं)", "CAMS ماڈل سے اندازہ (اسٹیشن ریڈنگ نہیں)"),
    "feels_short": _t("Feels °C", "महसूस °C", "محسوس °C"),
    "feels": _t("Heat index", "महसूस होने वाला तापमान", "محسوس ہونے والا درجہ حرارت"),
    "temperature": _t("Temperature", "तापमान", "درجہ حرارت"),
    "humidity": _t("Humidity", "नमी", "نمی"),
    "wind": _t("Wind", "हवा की रफ़्तार", "ہوا کی رفتار"),
    "uv": _t("UV index", "UV इंडेक्स", "UV انڈیکس"),
    "dust": _t("Desert dust", "रेगिस्तानी धूल", "صحرائی گرد"),
    "wet_bulb": _t("Wet-bulb", "वेट-बल्ब", "ویٹ بلب"),
    "rain": _t("Rain", "बारिश", "بارش"),
    "pollutants": _t("Pollutants (CPCB sub-index)", "प्रदूषक (CPCB उप-सूचकांक)", "آلودگیاں (CPCB ذیلی اشاریہ)"),
    "pollutant": _t("Pollutant", "प्रदूषक", "آلودگی"),
    "level": _t("Level", "स्तर", "سطح"),
    "sub_index": _t("Sub-index", "उप-सूचकांक", "ذیلی اشاریہ"),
    "alerts": _t("Alerts for the next 3 days", "अगले 3 दिनों की चेतावनियाँ", "اگلے 3 دنوں کے انتباہ"),
    "no_alerts": _t("No heat, UV or dust alerts for the next 3 days.", "अगले 3 दिनों में गर्मी, UV या धूल की कोई चेतावनी नहीं।",
                    "اگلے 3 دنوں میں گرمی، UV یا گرد کا کوئی انتباہ نہیں۔"),
    "advice": _t("What to do", "क्या करें", "کیا کریں"),
    "best_today": _t("Best hours to be outside", "बाहर जाने के सबसे अच्छे घंटे", "باہر جانے کے بہترین گھنٹے"),
    "no_window": _t("No good stretch in the next day; keep outdoor time short.",
                    "अगले दिन में कोई अच्छा समय नहीं; बाहर कम समय रहें।", "اگلے دن میں کوئی اچھا وقت نہیں؛ باہر کم وقت رہیں۔"),
    "stations_title": _t("Nearby monitoring stations", "पास के निगरानी स्टेशन", "قریبی نگرانی اسٹیشن"),
    "no_stations": _t("No OpenAQ station with recent PM2.5 readings within 25 km.",
                      "25 किमी में हाल की PM2.5 रीडिंग वाला कोई OpenAQ स्टेशन नहीं।",
                      "25 کلومیٹر میں حالیہ PM2.5 ریڈنگ والا کوئی OpenAQ اسٹیشن نہیں۔"),
    "openaq_off": _t("Live station readings are off. Add a free OPENAQ_API_KEY (explore.openaq.org) to use them.",
                     "लाइव स्टेशन रीडिंग बंद हैं। इन्हें इस्तेमाल करने के लिए मुफ़्त OPENAQ_API_KEY (explore.openaq.org) जोड़ें।",
                     "لائیو اسٹیشن ریڈنگ بند ہیں۔ انہیں استعمال کرنے کے لیے مفت OPENAQ_API_KEY (explore.openaq.org) شامل کریں۔"),
    "summary_line": _t("{place}: air quality {cat} (AQI {aqi}). Temperature {t}°C, feels like {hi}°C.",
                       "{place}: हवा {cat} (AQI {aqi})। तापमान {t}°C, महसूस {hi}°C।",
                       "{place}: ہوا {cat} (AQI {aqi})۔ درجہ حرارت {t}°C، محسوس {hi}°C۔"),
    # alerts
    "alert_severe_heatwave": _t("Severe heatwave: maximum {v}°C", "भीषण लू: अधिकतम {v}°C", "شدید لو: زیادہ سے زیادہ {v}°C"),
    "alert_heatwave": _t("Heatwave: maximum {v}°C", "लू: अधिकतम {v}°C", "لو: زیادہ سے زیادہ {v}°C"),
    "alert_hot_day": _t("Hot day: maximum {v}°C", "गर्म दिन: अधिकतम {v}°C", "گرم دن: زیادہ سے زیادہ {v}°C"),
    "alert_humid_heat_danger": _t("Dangerous humid heat: wet-bulb {v}°C", "ख़तरनाक उमस भरी गर्मी: वेट-बल्ब {v}°C",
                                  "خطرناک حبس والی گرمی: ویٹ بلب {v}°C"),
    "alert_humid_heat": _t("Humid heat: wet-bulb {v}°C", "उमस भरी गर्मी: वेट-बल्ब {v}°C", "حبس والی گرمی: ویٹ بلب {v}°C"),
    "alert_hot_night": _t("Hot night: minimum {v}°C", "गर्म रात: न्यूनतम {v}°C", "گرم رات: کم سے کم {v}°C"),
    "alert_uv_extreme": _t("Extreme UV: index {v}", "अत्यधिक UV: इंडेक्स {v}", "انتہائی UV: انڈیکس {v}"),
    "alert_dust_high": _t("High desert dust: {v} µg/m³", "ज़्यादा रेगिस्तानी धूल: {v} µg/m³", "زیادہ صحرائی گرد: {v} µg/m³"),
    # ----------------------------------------------------------- forecast
    "fc_title": _t("PM2.5 forecast for the next 72 hours", "अगले 72 घंटों का PM2.5 पूर्वानुमान", "اگلے 72 گھنٹوں کی PM2.5 پیش گوئی"),
    "mode_ml": _t("MausamIQ ML model (XGBoost) trained on real station readings; shaded band = 80 % range.",
                  "असली स्टेशन रीडिंग पर ट्रेन हुआ MausamIQ ML मॉडल (XGBoost); छायांकित पट्टी = 80 % दायरा।",
                  "اصلی اسٹیشن ریڈنگ پر ٹرین ہوا MausamIQ ML ماڈل (XGBoost)؛ سایہ دار پٹی = 80 % دائرہ۔"),
    "mode_cams_corrected": _t("The ML model is not trained yet, so this is the CAMS forecast corrected by how far it was "
                              "off from nearby stations over the last day.",
                              "ML मॉडल अभी ट्रेन नहीं हुआ, इसलिए यह CAMS पूर्वानुमान है, जिसे पिछले दिन पास के स्टेशनों से "
                              "उसकी ग़लती के हिसाब से सुधारा गया है।",
                              "ML ماڈل ابھی ٹرین نہیں ہوا، اس لیے یہ CAMS پیش گوئی ہے، جسے پچھلے دن قریبی اسٹیشنوں سے "
                              "اس کی غلطی کے حساب سے درست کیا گیا ہے۔"),
    "mode_cams": _t("The ML model is not trained yet and there are no station readings here, so this is the raw CAMS "
                    "forecast.", "ML मॉडल अभी ट्रेन नहीं हुआ और यहाँ स्टेशन रीडिंग नहीं हैं, इसलिए यह सीधा CAMS पूर्वानुमान है।",
                    "ML ماڈل ابھی ٹرین نہیں ہوا اور یہاں اسٹیشن ریڈنگ نہیں ہیں، اس لیے یہ سیدھی CAMS پیش گوئی ہے۔"),
    "series_pred": _t("MausamIQ forecast", "MausamIQ पूर्वानुमान", "MausamIQ پیش گوئی"),
    "series_cams": _t("CAMS (raw)", "CAMS (सीधा)", "CAMS (سیدھا)"),
    "series_obs": _t("Station readings", "स्टेशन रीडिंग", "اسٹیشن ریڈنگ"),
    "pm25_axis": _t("PM2.5 (µg/m³)", "PM2.5 (µg/m³)", "PM2.5 (µg/m³)"),
    "time_axis": _t("Time (IST)", "समय (IST)", "وقت (IST)"),
    "daily_outlook": _t("Day by day", "दिन-ब-दिन", "دن بہ دن"),
    "drivers": _t("Why this forecast? (next 24 hours)", "यह पूर्वानुमान क्यों? (अगले 24 घंटे)", "یہ پیش گوئی کیوں؟ (اگلے 24 گھنٹے)"),
    "drivers_help": _t("SHAP values from the model: how much each input pushes PM2.5 up or down compared with an average "
                       "hour.", "मॉडल के SHAP मान: हर इनपुट PM2.5 को औसत घंटे के मुक़ाबले कितना ऊपर या नीचे करता है।",
                       "ماڈل کی SHAP قدریں: ہر ان پٹ PM2.5 کو اوسط گھنٹے کے مقابلے کتنا اوپر یا نیچے کرتا ہے۔"),
    "drivers_none": _t("Drivers appear once the ML model is trained.", "ML मॉडल ट्रेन होने के बाद कारण दिखेंगे।",
                       "ML ماڈل ٹرین ہونے کے بعد وجوہات دکھیں گی۔"),
    "push_up": _t("pushes up", "बढ़ाता है", "بڑھاتا ہے"),
    "push_down": _t("pulls down", "घटाता है", "گھٹاتا ہے"),
    "heat_fc": _t("Temperature and heat index", "तापमान और महसूस होने वाला तापमान", "درجہ حرارت اور محسوس ہونے والا درجہ حرارت"),
    "temp_axis": _t("°C", "°C", "°C"),
    "download_csv": _t("Download forecast (CSV)", "पूर्वानुमान डाउनलोड करें (CSV)", "پیش گوئی ڈاؤن لوڈ کریں (CSV)"),
    "range": _t("range", "दायरा", "دائرہ"),
    # ----------------------------------------------------------- planner
    "plan_title": _t("Plan your time outside", "बाहर का समय तय करें", "باہر کا وقت طے کریں"),
    "plan_text": _t("Pick an activity. MausamIQ rates every hour of the next 3 days for air, heat, UV and rain, using your "
                    "health profile.", "एक गतिविधि चुनें। MausamIQ आपकी सेहत प्रोफ़ाइल के हिसाब से अगले 3 दिनों के हर घंटे को "
                    "हवा, गर्मी, UV और बारिश पर आँकता है।",
                    "ایک سرگرمی چنیں۔ MausamIQ آپ کی صحت پروفائل کے حساب سے اگلے 3 دنوں کے ہر گھنٹے کو ہوا، گرمی، UV اور "
                    "بارش پر پرکھتا ہے۔"),
    "activity": _t("Activity", "गतिविधि", "سرگرمی"),
    "best_windows": _t("Best times", "सबसे अच्छा समय", "بہترین وقت"),
    "hour_grid": _t("Hour by hour", "घंटा-दर-घंटा", "گھنٹہ بہ گھنٹہ"),
    "reason_air": _t("air", "हवा", "ہوا"),
    "reason_heat": _t("heat", "गर्मी", "گرمی"),
    "reason_uv": _t("UV", "UV", "UV"),
    "reason_rain": _t("rain", "बारिश", "بارش"),
    "because": _t("because of {why}", "वजह: {why}", "وجہ: {why}"),
    "day": _t("Day", "दिन", "دن"),
    "hour": _t("Hour", "घंटा", "گھنٹہ"),
    "rating": _t("Rating", "रेटिंग", "ریٹنگ"),
    "night_note": _t("Night hours (22:00-05:00) are left out of the best times.",
                     "रात के घंटे (22:00-05:00) सबसे अच्छे समय में नहीं गिने गए।",
                     "رات کے گھنٹے (22:00-05:00) بہترین وقت میں شامل نہیں کیے گئے۔"),
    # ----------------------------------------------------------- ask
    "ask_title": _t("Ask MausamIQ", "MausamIQ से पूछें", "MausamIQ سے پوچھیں"),
    "ask_text": _t("Ask about the air, heat or weather here. Answers use the live data and forecast for {place}.",
                   "यहाँ की हवा, गर्मी या मौसम के बारे में पूछें। जवाब {place} के लाइव डेटा और पूर्वानुमान से आते हैं।",
                   "یہاں کی ہوا، گرمی یا موسم کے بارے میں پوچھیں۔ جواب {place} کے لائیو ڈیٹا اور پیش گوئی سے آتے ہیں۔"),
    "ask_ph": _t("e.g. Can I go for a run tomorrow morning?", "जैसे क्या मैं कल सुबह दौड़ने जा सकता हूँ?",
                 "جیسے کیا میں کل صبح دوڑنے جا سکتا ہوں؟"),
    "suggestions": _t("Try asking", "ऐसे पूछें", "ایسے پوچھیں"),
    "q1": _t("Is it safe to go for a run tomorrow morning?", "क्या कल सुबह दौड़ना ठीक रहेगा?", "کیا کل صبح دوڑنا ٹھیک رہے گا؟"),
    "q2": _t("When is the cleanest air in the next 3 days?", "अगले 3 दिनों में सबसे साफ़ हवा कब होगी?",
             "اگلے 3 دنوں میں سب سے صاف ہوا کب ہوگی؟"),
    "q3": _t("Should I wear a mask today?", "क्या आज मास्क पहनना चाहिए?", "کیا آج ماسک پہننا چاہیے؟"),
    "q4": _t("Will it be very hot this week?", "क्या इस हफ़्ते बहुत गर्मी होगी?", "کیا اس ہفتے بہت گرمی ہوگی؟"),
    "speak": _t("Speak your question", "सवाल बोलें", "سوال بولیں"),
    "listening": _t("Listening…", "सुन रहे हैं…", "سن رہے ہیں…"),
    "answer_by": _t("Answered by: {by}", "जवाब दिया: {by}", "جواب دیا: {by}"),
    "clear_chat": _t("Clear chat", "चैट साफ़ करें", "چیٹ صاف کریں"),
    "answer_in": _t("Answer in", "जवाब की भाषा", "جواب کی زبان"),
    "thinking": _t("Thinking…", "सोच रहे हैं…", "سوچ رہے ہیں…"),
    # ----------------------------------------------------------- compare
    "cmp_title": _t("Compare cities", "शहरों की तुलना", "شہروں کا موازنہ"),
    "cmp_text": _t("Air and heat right now and tomorrow, side by side. For speed this page uses CAMS and weather only "
                   "(no station readings).", "अभी और कल की हवा और गर्मी, साथ-साथ। तेज़ी के लिए यह पेज सिर्फ़ CAMS और मौसम "
                   "इस्तेमाल करता है (स्टेशन रीडिंग नहीं)।",
                   "ابھی اور کل کی ہوا اور گرمی، ساتھ ساتھ۔ تیزی کے لیے یہ صفحہ صرف CAMS اور موسم استعمال کرتا ہے "
                   "(اسٹیشن ریڈنگ نہیں)۔"),
    "cmp_pick": _t("Cities (up to 10)", "शहर (10 तक)", "شہر (10 تک)"),
    "cmp_metric": _t("Show on the map", "नक़्शे पर दिखाएँ", "نقشے پر دکھائیں"),
    "aqi_now": _t("AQI now", "अभी AQI", "ابھی AQI"),
    "aqi_tomorrow": _t("AQI tomorrow", "कल AQI", "کل AQI"),
    "tmax_tomorrow": _t("Max °C tomorrow", "कल अधिकतम °C", "کل زیادہ سے زیادہ °C"),
    "category": _t("Category", "श्रेणी", "زمرہ"),
    "cleanest": _t("Cleanest air now: {city}", "अभी सबसे साफ़ हवा: {city}", "ابھی سب سے صاف ہوا: {city}"),
    "dirtiest": _t("Worst air now: {city}", "अभी सबसे ख़राब हवा: {city}", "ابھی سب سے خراب ہوا: {city}"),
    "map_note": _t("Circle size and colour follow the chosen value.", "गोले का आकार और रंग चुने गए मान के हिसाब से है।",
                   "دائرے کا سائز اور رنگ چنی گئی قدر کے حساب سے ہے۔"),
    # ----------------------------------------------------------- trends
    "tr_title": _t("The past 12 months in {place}", "{place} में पिछले 12 महीने", "{place} میں پچھلے 12 مہینے"),
    "tr_text": _t("Monthly weather from ERA5 and air quality from the CAMS archive. Useful to see when the air is worst, "
                  "when heat peaks and when it rains.",
                  "ERA5 से हर महीने का मौसम और CAMS आर्काइव से हवा। देखें कि हवा कब सबसे ख़राब होती है, गर्मी कब चरम पर होती "
                  "है और बारिश कब होती है।",
                  "ERA5 سے ہر مہینے کا موسم اور CAMS آرکائیو سے ہوا۔ دیکھیں کہ ہوا کب سب سے خراب ہوتی ہے، گرمی کب عروج پر "
                  "ہوتی ہے اور بارش کب ہوتی ہے۔"),
    "load_trends": _t("Load the last 12 months", "पिछले 12 महीने लोड करें", "پچھلے 12 مہینے لوڈ کریں"),
    "month": _t("Month", "महीना", "مہینہ"),
    "pm25_month": _t("Average PM2.5 by month", "हर महीने का औसत PM2.5", "ہر مہینے کا اوسط PM2.5"),
    "temp_month": _t("Temperature by month (mean daily max and min)", "हर महीने का तापमान (औसत दैनिक अधिकतम और न्यूनतम)",
                     "ہر مہینے کا درجہ حرارت (اوسط روزانہ زیادہ سے زیادہ اور کم سے کم)"),
    "rain_month": _t("Rain by month (mm)", "हर महीने की बारिश (मिमी)", "ہر مہینے کی بارش (ملی میٹر)"),
    "hour_month": _t("PM2.5 by hour of day and month", "दिन के घंटे और महीने के हिसाब से PM2.5",
                     "دن کے گھنٹے اور مہینے کے حساب سے PM2.5"),
    "hl_worst": _t("Worst air", "सबसे ख़राब हवा", "سب سے خراب ہوا"),
    "hl_clean": _t("Cleanest air", "सबसे साफ़ हवा", "سب سے صاف ہوا"),
    "hl_hot": _t("Hottest month", "सबसे गर्म महीना", "سب سے گرم مہینہ"),
    "hl_poor_days": _t("Days of poor air or worse", "ख़राब या बदतर हवा वाले दिन", "خراب یا بدتر ہوا والے دن"),
    "hl_hot_days": _t("Days at 40°C or more", "40°C या ज़्यादा वाले दिन", "40°C یا زیادہ والے دن"),
    "hl_rain": _t("Total rain", "कुल बारिश", "کل بارش"),
    "tmax_mean": _t("Mean max", "औसत अधिकतम", "اوسط زیادہ سے زیادہ"),
    "tmin_mean": _t("Mean min", "औसत न्यूनतम", "اوسط کم سے کم"),
    # ----------------------------------------------------------- health
    "hl_title": _t("Your health profile and tips", "आपकी सेहत प्रोफ़ाइल और सुझाव", "آپ کی صحت پروفائل اور مشورے"),
    "hl_text": _t("Tick what applies to you or the people you look after. Advice and the planner become stricter. "
                  "This stays in this browser session only and is never sent anywhere.",
                  "जो आप या आपके परिवार पर लागू हो, उसे चुनें। सलाह और प्लानर ज़्यादा सख़्त हो जाते हैं। यह सिर्फ़ इस ब्राउज़र "
                  "सेशन में रहता है और कहीं भेजा नहीं जाता।",
                  "جو آپ یا آپ کے گھر والوں پر لاگو ہو، اسے چنیں۔ مشورہ اور پلانر زیادہ سخت ہو جاتے ہیں۔ یہ صرف اس براؤزر "
                  "سیشن میں رہتا ہے اور کہیں بھیجا نہیں جاتا۔"),
    "profile": _t("Health profile", "सेहत प्रोफ़ाइल", "صحت پروفائل"),
    "your_advice": _t("Advice for you today in {place}", "आज {place} में आपके लिए सलाह", "آج {place} میں آپ کے لیے مشورہ"),
    "tips_mask": _t("Masks", "मास्क", "ماسک"),
    "tips_indoor": _t("Cleaner air at home", "घर में साफ़ हवा", "گھر میں صاف ہوا"),
    "tips_cooling": _t("Staying cool", "ठंडक बनाए रखें", "ٹھنڈک برقرار رکھیں"),
    "emergency": _t("Emergency: ambulance **108**, all emergencies **112**.", "आपात स्थिति: एंबुलेंस **108**, सभी आपात स्थितियाँ **112**।",
                    "ہنگامی حالت: ایمبولینس **108**، تمام ہنگامی حالات **112**۔"),
    "not_medical": _t("General guidance, not medical advice. Follow your doctor's plan if you have one.",
                      "सामान्य जानकारी, डॉक्टरी सलाह नहीं। अगर आपके डॉक्टर ने कोई योजना दी है तो उसी को मानें।",
                      "عام رہنمائی، طبی مشورہ نہیں۔ اگر آپ کے ڈاکٹر نے کوئی منصوبہ دیا ہے تو اسی پر عمل کریں۔"),
    # ----------------------------------------------------------- report & card
    "rp_title": _t("City report and shareable card", "शहर की रिपोर्ट और शेयर करने वाला कार्ड", "شہر کی رپورٹ اور شیئر کرنے والا کارڈ"),
    "rp_text": _t("A PDF report for {place} (conditions now, 3-day outlook, alerts and advice), the hourly data as CSV, and "
                  "a picture card for WhatsApp.",
                  "{place} की PDF रिपोर्ट (अभी के हालात, 3 दिन का अनुमान, चेतावनियाँ और सलाह), घंटेवार डेटा CSV में, और "
                  "WhatsApp के लिए तस्वीर वाला कार्ड।",
                  "{place} کی PDF رپورٹ (ابھی کے حالات، 3 دن کا اندازہ، انتباہ اور مشورہ)، گھنٹہ وار ڈیٹا CSV میں، اور "
                  "WhatsApp کے لیے تصویر والا کارڈ۔"),
    "make_pdf": _t("Download PDF report", "PDF रिपोर्ट डाउनलोड करें", "PDF رپورٹ ڈاؤن لوڈ کریں"),
    "make_csv": _t("Download hourly data (CSV)", "घंटेवार डेटा डाउनलोड करें (CSV)", "گھنٹہ وار ڈیٹا ڈاؤن لوڈ کریں (CSV)"),
    "make_card": _t("Download card (PNG)", "कार्ड डाउनलोड करें (PNG)", "کارڈ ڈاؤن لوڈ کریں (PNG)"),
    "card_preview": _t("Card preview", "कार्ड की झलक", "کارڈ کی جھلک"),
    "report_lang": _t("Report language: {lang}", "रिपोर्ट की भाषा: {lang}", "رپورٹ کی زبان: {lang}"),
    "share_text": _t("Share text", "शेयर करने का टेक्स्ट", "شیئر کرنے کا متن"),
    # ----------------------------------------------------------- model card
    "mc_title": _t("Model card: how good is the forecast?", "मॉडल कार्ड: पूर्वानुमान कितना अच्छा है?",
                   "ماڈل کارڈ: پیش گوئی کتنی اچھی ہے؟"),
    "mc_text": _t("MausamIQ learns from real station PM2.5 readings (OpenAQ) how the free CAMS forecast and the weather "
                  "relate to what stations actually measure. It is retrained every week by a GitHub Action and kept only "
                  "if it beats CAMS, persistence and corrected CAMS on the latest weeks it has never seen.",
                  "MausamIQ असली स्टेशन PM2.5 रीडिंग (OpenAQ) से सीखता है कि मुफ़्त CAMS पूर्वानुमान और मौसम का स्टेशनों पर "
                  "मापी गई हवा से क्या रिश्ता है। GitHub Action इसे हर हफ़्ते दोबारा ट्रेन करता है, और यह तभी रखा जाता है "
                  "जब नए, बिना देखे हफ़्तों पर CAMS, पर्सिस्टेंस और सुधरे CAMS से बेहतर हो।",
                  "MausamIQ اصلی اسٹیشن PM2.5 ریڈنگ (OpenAQ) سے سیکھتا ہے کہ مفت CAMS پیش گوئی اور موسم کا اسٹیشنوں پر "
                  "ماپی گئی ہوا سے کیا تعلق ہے۔ GitHub Action اسے ہر ہفتے دوبارہ ٹرین کرتا ہے، اور یہ تبھی رکھا جاتا ہے جب "
                  "نئے، بغیر دیکھے ہفتوں پر CAMS، پرسسٹنس اور درست کیے گئے CAMS سے بہتر ہو۔"),
    "mc_none": _t("No model has been trained yet. Until then the app shows the CAMS forecast (corrected by nearby stations "
                  "when it can). To train: add OPENAQ_API_KEY as a GitHub Actions secret and run the 'Weekly model retrain' "
                  "workflow once.",
                  "अभी कोई मॉडल ट्रेन नहीं हुआ है। तब तक ऐप CAMS पूर्वानुमान दिखाता है (जहाँ हो सके, पास के स्टेशनों से "
                  "सुधारा हुआ)। ट्रेन करने के लिए: OPENAQ_API_KEY को GitHub Actions secret में जोड़ें और 'Weekly model "
                  "retrain' workflow एक बार चलाएँ।",
                  "ابھی کوئی ماڈل ٹرین نہیں ہوا ہے۔ تب تک ایپ CAMS پیش گوئی دکھاتی ہے (جہاں ہو سکے، قریبی اسٹیشنوں سے درست "
                  "کی ہوئی)۔ ٹرین کرنے کے لیے: OPENAQ_API_KEY کو GitHub Actions secret میں شامل کریں اور 'Weekly model "
                  "retrain' workflow ایک بار چلائیں۔"),
    "mc_trained": _t("Trained", "ट्रेन हुआ", "ٹرین ہوا"),
    "mc_trees": _t("Trees", "पेड़ (trees)", "درخت (trees)"),
    "mc_samples": _t("Training samples", "ट्रेनिंग सैंपल", "ٹریننگ سیمپل"),
    "mc_cities": _t("Cities with stations", "स्टेशन वाले शहर", "اسٹیشن والے شہر"),
    "mc_accuracy": _t("Accuracy on the latest {days} days (never seen in training)",
                      "पिछले {days} दिनों पर सटीकता (ट्रेनिंग में कभी नहीं देखे)",
                      "پچھلے {days} دنوں پر درستگی (ٹریننگ میں کبھی نہیں دیکھے)"),
    "mc_method": _t("Method", "तरीक़ा", "طریقہ"),
    "mc_mae": _t("Mean error (µg/m³)", "औसत ग़लती (µg/m³)", "اوسط غلطی (µg/m³)"),
    "mc_band": _t("Right AQI band", "सही AQI श्रेणी", "صحیح AQI زمرہ"),
    "mc_bias": _t("Bias", "झुकाव (bias)", "جھکاؤ (bias)"),
    "mc_r2": _t("R²", "R²", "R²"),
    "m_model": _t("MausamIQ ML", "MausamIQ ML", "MausamIQ ML"),
    "m_cams": _t("CAMS (raw)", "CAMS (सीधा)", "CAMS (سیدھا)"),
    "m_persistence": _t("Persistence (same as now)", "पर्सिस्टेंस (अभी जैसा)", "پرسسٹنس (ابھی جیسا)"),
    "m_cams_bias": _t("CAMS corrected by stations", "स्टेशनों से सुधरा CAMS", "اسٹیشنوں سے درست CAMS"),
    "mc_skill": _t("{p}% lower error than raw CAMS", "सीधे CAMS से {p}% कम ग़लती", "سیدھے CAMS سے {p}% کم غلطی"),
    "mc_by_horizon": _t("Error by how far ahead", "कितना आगे, उसके हिसाब से ग़लती", "کتنا آگے، اس کے حساب سے غلطی"),
    "mc_by_city": _t("Error by city", "शहर के हिसाब से ग़लती", "شہر کے حساب سے غلطی"),
    "mc_no_station": _t("For places without stations (station inputs hidden): mean error {m} vs CAMS {c}.",
                        "बिना स्टेशन वाली जगहों के लिए (स्टेशन इनपुट छिपाकर): औसत ग़लती {m}, CAMS {c}।",
                        "بغیر اسٹیشن والی جگہوں کے لیے (اسٹیشن ان پٹ چھپا کر): اوسط غلطی {m}، CAMS {c}۔"),
    "mc_coverage": _t("80 % range held the real value {p}% of the time.", "80 % दायरे में असली मान {p}% बार रहा।",
                      "80 % دائرے میں اصلی قدر {p}% بار رہی۔"),
    "mc_importance": _t("What the model relies on most", "मॉडल सबसे ज़्यादा किस पर निर्भर है", "ماڈل سب سے زیادہ کس پر انحصار کرتا ہے"),
    "mc_history": _t("Retrain history", "दोबारा ट्रेनिंग का इतिहास", "دوبارہ ٹریننگ کی تاریخ"),
    "mc_limits": _t("Limits", "सीमाएँ", "حدود"),
    "mc_gate": _t("Quality gate: {result}", "गुणवत्ता जाँच: {result}", "معیار کی جانچ: {result}"),
    "horizon": _t("Hours ahead", "कितने घंटे आगे", "کتنے گھنٹے آگے"),
    # ----------------------------------------------------------- mcp
    "mcp_title": _t("MausamIQ as an MCP server", "MCP सर्वर के रूप में MausamIQ", "MCP سرور کے طور پر MausamIQ"),
    "mcp_text": _t("The same data and forecast are available to AI assistants (Claude Desktop, VS Code, Cursor) through "
                   "the Model Context Protocol. Try the tools here, then run your own copy with `python mcp_server.py`.",
                   "यही डेटा और पूर्वानुमान Model Context Protocol के ज़रिए AI सहायकों (Claude Desktop, VS Code, Cursor) को "
                   "मिलता है। टूल्स यहाँ आज़माएँ, फिर `python mcp_server.py` से अपनी कॉपी चलाएँ।",
                   "یہی ڈیٹا اور پیش گوئی Model Context Protocol کے ذریعے AI معاونین (Claude Desktop، VS Code، Cursor) کو "
                   "ملتی ہے۔ ٹولز یہاں آزمائیں، پھر `python mcp_server.py` سے اپنی کاپی چلائیں۔"),
    "mcp_tool": _t("Tool", "टूल", "ٹول"),
    "mcp_run": _t("Run tool", "टूल चलाएँ", "ٹول چلائیں"),
    "mcp_args": _t("Arguments", "आर्ग्युमेंट", "آرگیومنٹس"),
    "mcp_result": _t("Result", "नतीजा", "نتیجہ"),
    "mcp_connect": _t("Connect it to your AI app", "अपने AI ऐप से जोड़ें", "اپنی AI ایپ سے جوڑیں"),
    # ----------------------------------------------------------- about
    "ab_title": _t("About MausamIQ", "MausamIQ के बारे में", "MausamIQ کے بارے میں"),
    "ab_text": _t("MausamIQ turns free, open weather and air-quality data into clear, local advice: what the air and heat "
                  "are like now, what the next 72 hours look like, and when it is safest to be outside. It began as the "
                  "Urban Climate Intelligence System notebook and was rebuilt as a full app with a properly tested ML "
                  "forecast.",
                  "MausamIQ मुफ़्त, खुले मौसम और हवा के डेटा को साफ़, स्थानीय सलाह में बदलता है: अभी हवा और गर्मी कैसी है, "
                  "अगले 72 घंटे कैसे होंगे, और बाहर जाना कब सबसे सुरक्षित है। यह Urban Climate Intelligence System नोटबुक से "
                  "शुरू हुआ और अच्छी तरह जाँचे गए ML पूर्वानुमान के साथ पूरे ऐप के रूप में दोबारा बना।",
                  "MausamIQ مفت، کھلے موسم اور ہوا کے ڈیٹا کو واضح، مقامی مشورے میں بدلتا ہے: ابھی ہوا اور گرمی کیسی ہے، "
                  "اگلے 72 گھنٹے کیسے ہوں گے، اور باہر جانا کب سب سے محفوظ ہے۔ یہ Urban Climate Intelligence System نوٹ بک "
                  "سے شروع ہوا اور اچھی طرح جانچی گئی ML پیش گوئی کے ساتھ مکمل ایپ کے طور پر دوبارہ بنا۔"),
    "ab_sdg": _t("UN Sustainable Development Goals", "संयुक्त राष्ट्र सतत विकास लक्ष्य", "اقوام متحدہ کے پائیدار ترقی کے اہداف"),
    "sdg11": _t("Target 11.6: reduce the environmental impact of cities, with special attention to air quality. "
                "MausamIQ makes city air quality visible, forecast and comparable.",
                "लक्ष्य 11.6: शहरों का पर्यावरण पर असर घटाना, ख़ास तौर पर हवा की गुणवत्ता। MausamIQ शहर की हवा को दिखाता, "
                "पूर्वानुमानित और तुलनीय बनाता है।",
                "ہدف 11.6: شہروں کا ماحول پر اثر کم کرنا، خاص طور پر ہوا کا معیار۔ MausamIQ شہر کی ہوا کو نمایاں، قابل پیش "
                "گوئی اور قابل موازنہ بناتا ہے۔"),
    "sdg3": _t("Target 3.9: reduce illness and deaths from air pollution. Personal advice and the outdoor planner help "
               "people, especially sensitive groups, avoid the worst exposure.",
               "लक्ष्य 3.9: वायु प्रदूषण से होने वाली बीमारी और मौतें घटाना। निजी सलाह और आउटडोर प्लानर लोगों, ख़ासकर "
               "संवेदनशील समूहों, को सबसे बुरे असर से बचने में मदद करते हैं।",
               "ہدف 3.9: فضائی آلودگی سے ہونے والی بیماری اور اموات کم کرنا۔ ذاتی مشورہ اور آؤٹ ڈور پلانر لوگوں، خاص طور پر "
               "حساس گروہوں، کو سب سے برے اثر سے بچنے میں مدد کرتے ہیں۔"),
    "sdg13": _t("Target 13.1: strengthen resilience to climate hazards. Heatwave, humid-heat and hot-night alerts plus "
                "cooling tips help people prepare for extreme heat.",
                "लक्ष्य 13.1: जलवायु ख़तरों से निपटने की क्षमता बढ़ाना। लू, उमस भरी गर्मी और गर्म रात की चेतावनियाँ और "
                "ठंडक के सुझाव लोगों को अत्यधिक गर्मी के लिए तैयार करते हैं।",
                "ہدف 13.1: موسمیاتی خطرات سے نمٹنے کی صلاحیت بڑھانا۔ لو، حبس والی گرمی اور گرم رات کے انتباہ اور ٹھنڈک کے "
                "مشورے لوگوں کو شدید گرمی کے لیے تیار کرتے ہیں۔"),
    "ab_how": _t("How it works", "यह कैसे काम करता है", "یہ کیسے کام کرتا ہے"),
    "ab_how_1": _t("Weather and CAMS air-quality forecasts come from Open-Meteo, with no key.",
                   "मौसम और CAMS हवा का पूर्वानुमान Open-Meteo से आता है, बिना key के।",
                   "موسم اور CAMS ہوا کی پیش گوئی Open-Meteo سے آتی ہے، بغیر key کے۔"),
    "ab_how_2": _t("Real PM2.5 readings from monitoring stations come from OpenAQ (free key).",
                   "निगरानी स्टेशनों की असली PM2.5 रीडिंग OpenAQ से आती है (मुफ़्त key)।",
                   "نگرانی اسٹیشنوں کی اصلی PM2.5 ریڈنگ OpenAQ سے آتی ہے (مفت key)۔"),
    "ab_how_3": _t("AQI follows India's National Air Quality Index (CPCB). Heat index and wet-bulb are computed from "
                   "temperature and humidity.", "AQI भारत के राष्ट्रीय वायु गुणवत्ता सूचकांक (CPCB) के अनुसार है। हीट इंडेक्स और "
                   "वेट-बल्ब तापमान और नमी से निकाले जाते हैं।",
                   "AQI بھارت کے قومی فضائی معیار اشاریے (CPCB) کے مطابق ہے۔ ہیٹ انڈیکس اور ویٹ بلب درجہ حرارت اور نمی سے "
                   "نکالے جاتے ہیں۔"),
    "ab_how_4": _t("An XGBoost model, retrained weekly, corrects the CAMS forecast towards what stations measure; SHAP "
                   "explains each forecast.", "हर हफ़्ते ट्रेन होने वाला XGBoost मॉडल CAMS पूर्वानुमान को स्टेशनों के माप की ओर "
                   "सुधारता है; SHAP हर पूर्वानुमान की वजह बताता है।",
                   "ہر ہفتے ٹرین ہونے والا XGBoost ماڈل CAMS پیش گوئی کو اسٹیشنوں کی پیمائش کی طرف درست کرتا ہے؛ SHAP ہر "
                   "پیش گوئی کی وجہ بتاتا ہے۔"),
    "ab_how_5": _t("Ask MausamIQ uses free AI services, with built-in rules when they are busy.",
                   "MausamIQ से पूछें मुफ़्त AI सेवाएँ इस्तेमाल करता है, और उनके व्यस्त होने पर बिल्ट-इन नियम।",
                   "MausamIQ سے پوچھیں مفت AI سروسز استعمال کرتا ہے، اور ان کے مصروف ہونے پر بلٹ اِن اصول۔"),
    "ab_not_imd": _t("MausamIQ is an independent Ibtidaa Tech project. It is not affiliated with IMD (India Meteorological "
                     "Department), its MAUSAM app, or CPCB.",
                     "MausamIQ, Ibtidaa Tech का एक स्वतंत्र प्रोजेक्ट है। यह IMD (भारत मौसम विज्ञान विभाग), उसके MAUSAM ऐप, "
                     "या CPCB से संबद्ध नहीं है।",
                     "MausamIQ، Ibtidaa Tech کا ایک آزاد پروجیکٹ ہے۔ یہ IMD (محکمہ موسمیات بھارت)، اس کی MAUSAM ایپ، "
                     "یا CPCB سے وابستہ نہیں ہے۔"),
    "ab_previous": _t("Earlier version", "पुराना संस्करण", "پرانا ورژن"),
    "ab_source": _t("Source code", "सोर्स कोड", "سورس کوڈ"),
    "ab_credits": _t("Data credits", "डेटा का श्रेय", "ڈیٹا کا کریڈٹ"),
    "ab_company": _t("Made by Ibtidaa Tech", "Ibtidaa Tech द्वारा बनाया गया", "Ibtidaa Tech کی تیار کردہ"),
    "ab_company_text": _t("Ibtidaa Tech builds free, useful tools for India: From Beginning to Impact.",
                          "Ibtidaa Tech भारत के लिए मुफ़्त, काम के टूल बनाता है: शुरुआत से असर तक।",
                          "Ibtidaa Tech بھارت کے لیے مفت، کارآمد ٹولز بناتا ہے: آغاز سے اثر تک۔"),
}

WEEKDAYS = {"hi": ["सोम", "मंगल", "बुध", "गुरु", "शुक्र", "शनि", "रवि"],
            "ur": ["پیر", "منگل", "بدھ", "جمعرات", "جمعہ", "ہفتہ", "اتوار"],
            "en": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]}
MONTHS = {"hi": ["जन", "फ़र", "मार्च", "अप्रै", "मई", "जून", "जुला", "अग", "सित", "अक्टू", "नव", "दिस"],
          "ur": ["جنوری", "فروری", "مارچ", "اپریل", "مئی", "جون", "جولائی", "اگست", "ستمبر", "اکتوبر", "نومبر", "دسمبر"],
          "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]}
TODAY = _t("Today", "आज", "آج")
TOMORROW = _t("Tomorrow", "कल", "کل")


def translate(key: str, ui_lang: str = "en", /, **kwargs) -> str:
    entry = S.get(key)
    if entry is None:
        return key
    text = entry.get(ui_lang) or entry["en"]
    return text.format(**kwargs) if kwargs else text


def day_label(d: date | datetime, lang: str = "en", today: date | None = None) -> str:
    lang = lang if lang in WEEKDAYS else "en"
    d = d.date() if isinstance(d, datetime) else d
    today = today or date.today()
    if d == today:
        return TODAY[lang]
    if (d - today).days == 1:
        return TOMORROW[lang]
    return f"{WEEKDAYS[lang][d.weekday()]} {d.day} {MONTHS[lang][d.month - 1]}"


def time_label(ts, lang: str = "en", today: date | None = None) -> str:
    return f"{day_label(ts, lang, today)} {ts:%H:%M}"


def span_label(start, end, lang: str = "en", today: date | None = None) -> str:
    """'Wed 16 Dec 14:00-22:00'; in Urdu written with words so right-to-left text keeps the order."""
    if lang == "ur":
        return f"{time_label(start, lang, today)} سے {end:%H:%M} تک"
    return f"{time_label(start, lang, today)}-{end:%H:%M}"


def month_label(ym: str, lang: str = "en") -> str:
    """'2026-03' -> 'Mar 2026'."""
    lang = lang if lang in MONTHS else "en"
    try:
        y, m = ym.split("-")
        return f"{MONTHS[lang][int(m) - 1]} {y}"
    except (ValueError, IndexError):
        return ym
