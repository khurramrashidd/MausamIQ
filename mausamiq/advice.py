"""Health advice, hour-by-hour outdoor planner and practical tips, in English,
Hindi and Urdu. Rule-based (always available); the AI only rewrites them
more personally in the Ask page.

Air bands use the CPCB scale on the hourly PM2.5 forecast; heat bands use the
heat index. Sensitive groups: asthma or lung disease, heart disease,
pregnancy, children, older adults."""

from __future__ import annotations

import math

import pandas as pd

from .aqi import sub_index
from .heat import heat_index

PROFILES = {
    "asthma": {"en": "Asthma / lung disease", "hi": "अस्थमा / फेफड़ों की बीमारी", "ur": "دمہ / پھیپھڑوں کی بیماری"},
    "heart": {"en": "Heart disease", "hi": "दिल की बीमारी", "ur": "دل کی بیماری"},
    "pregnancy": {"en": "Pregnancy", "hi": "गर्भावस्था", "ur": "حمل"},
    "child": {"en": "Young children", "hi": "छोटे बच्चे", "ur": "چھوٹے بچے"},
    "elderly": {"en": "Older adults (65+)", "hi": "बुज़ुर्ग (65+)", "ur": "بزرگ (65+)"},
    "outdoor_worker": {"en": "Outdoor worker", "hi": "बाहर काम करने वाले", "ur": "باہر کام کرنے والے"},
}
SENSITIVE = {"asthma", "heart", "pregnancy", "child", "elderly"}
ACTIVITIES = {
    "walk": {"en": "Walk / errands", "hi": "सैर / काम से बाहर", "ur": "سیر / کام سے باہر"},
    "exercise": {"en": "Run / cycle / sport", "hi": "दौड़ / साइकिल / खेल", "ur": "دوڑ / سائیکل / کھیل"},
    "kids": {"en": "Children playing outside", "hi": "बच्चों का बाहर खेलना", "ur": "بچوں کا باہر کھیلنا"},
    "work": {"en": "Outdoor work", "hi": "बाहर का काम", "ur": "باہر کا کام"},
}
RATING = {0: {"en": "Good", "hi": "अच्छा", "ur": "اچھا", "color": "#11845C"},
          1: {"en": "Take care", "hi": "सावधानी", "ur": "احتیاط", "color": "#E6A700"},
          2: {"en": "Avoid", "hi": "न जाएँ", "ur": "نہ جائیں", "color": "#D93025"}}


def air_band(pm25: float | None) -> int:
    """0 good, 1 satisfactory, 2 moderate, 3 poor, 4 very poor, 5 severe (from an hourly PM2.5 value)."""
    v = sub_index("pm2_5", pm25)
    if v is None:
        return 1
    return 0 if v <= 50 else 1 if v <= 100 else 2 if v <= 200 else 3 if v <= 300 else 4 if v <= 400 else 5


def heat_band(hi: float | None) -> int:
    """0 comfortable, 1 caution (27-32), 2 extreme caution (32-41), 3 danger (41-54), 4 extreme danger."""
    if hi is None or math.isnan(hi):
        return 0
    return 0 if hi < 27 else 1 if hi < 32 else 2 if hi < 41 else 3 if hi < 54 else 4


def rate(activity: str, air: int, heat_b: int, uv: float | None, rain: float | None, sensitive: bool) -> tuple[int, list[str]]:
    """0 good / 1 take care / 2 avoid, with reason keys."""
    reasons = []
    r = 0
    air_avoid = {"exercise": 2 if sensitive else 3, "kids": 2, "walk": 3 if sensitive else 4, "work": 4}[activity]
    air_care = {"exercise": 1 if sensitive else 2, "kids": 1, "walk": 2 if sensitive else 3, "work": 3}[activity]
    if air >= air_avoid:
        r, _ = 2, reasons.append("air")
    elif air >= air_care:
        r, _ = max(r, 1), reasons.append("air")
    heat_avoid = {"exercise": 3, "kids": 3, "walk": 4, "work": 4}[activity]
    heat_care = {"exercise": 2, "kids": 2, "walk": 2, "work": 2}[activity]
    if sensitive:
        heat_avoid, heat_care = heat_avoid - 1, max(1, heat_care - 1)
    if heat_b >= heat_avoid:
        r, _ = 2, reasons.append("heat")
    elif heat_b >= heat_care:
        r, _ = max(r, 1), reasons.append("heat")
    if uv is not None and not math.isnan(uv) and uv >= 8 and activity in ("exercise", "kids", "work"):
        r, _ = max(r, 1), reasons.append("uv")
    if rain is not None and not math.isnan(rain) and rain >= 2:
        r, _ = max(r, 1), reasons.append("rain")
    return r, reasons


def planner(frame: pd.DataFrame, forecast: pd.DataFrame | None, activity: str, profile: set[str],
            hours: int = 72) -> pd.DataFrame:
    """Hour-by-hour rating for the next `hours`: index = time; columns pm25, heat_index, uv, rain, air, heat, rating, reasons."""
    now = pd.Timestamp.now(tz=frame.index.tz).floor("h")
    f = frame[(frame.index > now) & (frame.index <= now + pd.Timedelta(hours=hours))].copy()
    pm = f["pm2_5"].astype(float) if "pm2_5" in f else pd.Series(float("nan"), index=f.index)
    if forecast is not None and not forecast.empty:
        pm = forecast["pred"].reindex(f.index).combine_first(pm)
    hi = f["heat_index"] if "heat_index" in f else pd.Series(
        [heat_index(t, h) for t, h in zip(f["temperature_2m"], f["relative_humidity_2m"], strict=True)], index=f.index)
    sensitive = bool(profile & SENSITIVE) or activity == "kids"
    rows = []
    for t in f.index:
        a, hb = air_band(pm.get(t)), heat_band(hi.get(t))
        uv, rain = f["uv_index"].get(t) if "uv_index" in f else None, f["precipitation"].get(t) if "precipitation" in f else None
        r, why = rate(activity, a, hb, uv, rain, sensitive)
        rows.append({"time": t, "pm25": pm.get(t), "heat_index": hi.get(t), "uv": uv, "rain": rain, "air": a,
                     "heat": hb, "rating": r, "reasons": why})
    return pd.DataFrame(rows).set_index("time") if rows else pd.DataFrame()


def best_windows(plan: pd.DataFrame, day_only: bool = True, min_len: int = 1, limit: int = 3) -> list[dict]:
    """Best stretches of hours (rating 0 first, then 1), daytime 05:00-21:00 by default."""
    if plan.empty:
        return []
    p = plan[(plan.index.hour >= 5) & (plan.index.hour <= 21)] if day_only else plan
    out = []
    for target in (0, 1):
        run: list[pd.Timestamp] = []
        for t, row in p.iterrows():
            if row["rating"] == target and (not run or t - run[-1] == pd.Timedelta(hours=1)):
                run.append(t)
            else:
                if len(run) >= min_len:
                    out.append({"start": run[0], "end": run[-1] + pd.Timedelta(hours=1), "rating": target,
                                "pm25": float(p.loc[run, "pm25"].mean())})
                run = [t] if row["rating"] == target else []
        if len(run) >= min_len:
            out.append({"start": run[0], "end": run[-1] + pd.Timedelta(hours=1), "rating": target,
                        "pm25": float(p.loc[run, "pm25"].mean())})
        if out:
            break
    out.sort(key=lambda w: (w["rating"], -(w["end"] - w["start"]).total_seconds(), w["pm25"]))
    return out[:limit]


# ------------------------------------------------------------------- advice
AIR_ADVICE = {
    0: {"en": ["Air is clean. Enjoy time outdoors."], "hi": ["हवा साफ़ है। बाहर समय बिताइए।"], "ur": ["ہوا صاف ہے۔ باہر وقت گزاریں۔"]},
    1: {"en": ["Air is fine for most people.", "If you are very sensitive, keep long, hard exercise short."],
        "hi": ["ज़्यादातर लोगों के लिए हवा ठीक है।", "बहुत संवेदनशील हों तो लंबी, भारी कसरत कम रखें।"],
        "ur": ["زیادہ تر لوگوں کے لیے ہوا ٹھیک ہے۔", "بہت حساس ہوں تو لمبی، بھاری ورزش کم رکھیں۔"]},
    2: {"en": ["Sensitive groups: cut down long or hard outdoor activity.", "Everyone: prefer the cleaner hours shown in the planner."],
        "hi": ["संवेदनशील लोग: लंबी या भारी बाहरी गतिविधि कम करें।", "सभी: प्लानर में दिखे साफ़ घंटों को चुनें।"],
        "ur": ["حساس لوگ: لمبی یا بھاری بیرونی سرگرمی کم کریں۔", "سب: پلانر میں دکھائے صاف گھنٹے چنیں۔"]},
    3: {"en": ["Sensitive groups: stay indoors as much as you can.", "Everyone: avoid running or sport outdoors; wear an N95 if you must be out long.",
               "Keep windows closed in the worst hours; run an air purifier if you have one."],
        "hi": ["संवेदनशील लोग: जितना हो सके घर के अंदर रहें।", "सभी: बाहर दौड़ या खेल से बचें; देर तक बाहर रहना हो तो N95 पहनें।",
               "सबसे ख़राब घंटों में खिड़कियाँ बंद रखें; एयर प्यूरीफ़ायर हो तो चलाएँ।"],
        "ur": ["حساس لوگ: جتنا ہو سکے گھر کے اندر رہیں۔", "سب: باہر دوڑ یا کھیل سے بچیں؛ دیر تک باہر رہنا ہو تو N95 پہنیں۔",
               "سب سے خراب گھنٹوں میں کھڑکیاں بند رکھیں؛ ایئر پیوریفائر ہو تو چلائیں۔"]},
    4: {"en": ["Avoid outdoor exercise. Children and older people should stay inside.", "Wear a well-fitted N95 or FFP2 outside.",
               "Keep inhalers and medicines handy; see a doctor if breathing gets hard."],
        "hi": ["बाहर कसरत न करें। बच्चे और बुज़ुर्ग अंदर रहें।", "बाहर ठीक से फ़िट N95 या FFP2 मास्क पहनें।",
               "इनहेलर और दवाएँ पास रखें; सांस में तकलीफ़ बढ़े तो डॉक्टर को दिखाएँ।"],
        "ur": ["باہر ورزش نہ کریں۔ بچے اور بزرگ اندر رہیں۔", "باہر ٹھیک سے فٹ N95 یا FFP2 ماسک پہنیں۔",
               "انہیلر اور دوائیں پاس رکھیں؛ سانس میں تکلیف بڑھے تو ڈاکٹر کو دکھائیں۔"]},
    5: {"en": ["Health emergency level: everyone should stay indoors as much as possible.", "Wear an N95 for any time outside.",
               "Seek medical help quickly for chest pain, breathlessness or dizziness."],
        "hi": ["स्वास्थ्य आपात स्तर: सभी जितना हो सके अंदर रहें।", "बाहर जाएँ तो N95 ज़रूर पहनें।",
               "सीने में दर्द, सांस फूलना या चक्कर आए तो तुरंत डॉक्टर के पास जाएँ।"],
        "ur": ["صحت کی ہنگامی سطح: سب جتنا ہو سکے اندر رہیں۔", "باہر جائیں تو N95 ضرور پہنیں۔",
               "سینے میں درد، سانس پھولنا یا چکر آئے تو فوراً ڈاکٹر کے پاس جائیں۔"]},
}
HEAT_ADVICE = {
    1: {"en": ["Drink water regularly, even if you are not thirsty."], "hi": ["प्यास न लगे तब भी बार-बार पानी पिएँ।"],
        "ur": ["پیاس نہ لگے تب بھی بار بار پانی پئیں۔"]},
    2: {"en": ["Avoid the sun from 12 to 4 pm; wear light, loose cotton and a cap.", "Drink water, lassi, buttermilk or ORS often."],
        "hi": ["दोपहर 12 से 4 बजे तक धूप से बचें; हल्के, ढीले सूती कपड़े और टोपी पहनें।", "पानी, लस्सी, छाछ या ORS बार-बार पिएँ।"],
        "ur": ["دوپہر 12 سے 4 بجے تک دھوپ سے بچیں؛ ہلکے، ڈھیلے سوتی کپڑے اور ٹوپی پہنیں۔", "پانی، لسی، چھاچھ یا ORS بار بار پئیں۔"]},
    3: {"en": ["Heat danger: stay in shade or indoors in the afternoon; never leave children or pets in a parked vehicle.",
               "Outdoor workers: rest in shade often; drink a cup of water every 15-20 minutes.",
               "Heatstroke signs: confusion, hot dry skin, fainting. Call 108 and cool the person at once."],
        "hi": ["गर्मी का ख़तरा: दोपहर में छाँव या घर में रहें; बच्चों या पालतू जानवरों को खड़ी गाड़ी में कभी न छोड़ें।",
               "बाहर काम करने वाले: बार-बार छाँव में आराम करें; हर 15-20 मिनट में एक कप पानी पिएँ।",
               "लू के लक्षण: उलझन, गर्म सूखी त्वचा, बेहोशी। 108 पर कॉल करें और व्यक्ति को तुरंत ठंडा करें।"],
        "ur": ["گرمی کا خطرہ: دوپہر میں سائے یا گھر میں رہیں؛ بچوں یا پالتو جانوروں کو کھڑی گاڑی میں کبھی نہ چھوڑیں۔",
               "باہر کام کرنے والے: بار بار سائے میں آرام کریں؛ ہر 15-20 منٹ میں ایک کپ پانی پئیں۔",
               "لو لگنے کی علامات: الجھن، گرم خشک جلد، بے ہوشی۔ 108 پر کال کریں اور اس شخص کو فوراً ٹھنڈا کریں۔"]},
    4: {"en": ["Extreme heat: avoid all hard work outdoors in the day.", "Check on older neighbours and people living alone.",
               "Heatstroke is an emergency: call 108."],
        "hi": ["अत्यधिक गर्मी: दिन में बाहर कोई भारी काम न करें।", "बुज़ुर्ग पड़ोसियों और अकेले रहने वालों का हाल पूछें।", "लू आपात स्थिति है: 108 पर कॉल करें।"],
        "ur": ["انتہائی گرمی: دن میں باہر کوئی بھاری کام نہ کریں۔", "بزرگ پڑوسیوں اور اکیلے رہنے والوں کا حال پوچھیں۔", "لو لگنا ہنگامی حالت ہے: 108 پر کال کریں۔"]},
}
PROFILE_ADVICE = {
    "asthma": {"en": "Carry your reliever inhaler; follow your asthma action plan when air is moderate or worse.",
               "hi": "अपना इनहेलर साथ रखें; हवा मध्यम या उससे ख़राब हो तो अपनी अस्थमा योजना मानें।",
               "ur": "اپنا انہیلر ساتھ رکھیں؛ ہوا درمیانی یا اس سے خراب ہو تو اپنے دمہ کے منصوبے پر عمل کریں۔"},
    "heart": {"en": "Avoid exertion in polluted or hot hours; seek care for chest pain or unusual tiredness.",
              "hi": "प्रदूषित या गर्म घंटों में मेहनत से बचें; सीने में दर्द या असामान्य थकान हो तो डॉक्टर को दिखाएँ।",
              "ur": "آلودہ یا گرم گھنٹوں میں مشقت سے بچیں؛ سینے میں درد یا غیر معمولی تھکن ہو تو ڈاکٹر کو دکھائیں۔"},
    "pregnancy": {"en": "Limit time in polluted and hot hours, drink plenty of water, and rest in cool rooms.",
                  "hi": "प्रदूषित और गर्म घंटों में बाहर कम रहें, ख़ूब पानी पिएँ और ठंडे कमरे में आराम करें।",
                  "ur": "آلودہ اور گرم گھنٹوں میں باہر کم رہیں، خوب پانی پئیں اور ٹھنڈے کمرے میں آرام کریں۔"},
    "child": {"en": "Children breathe faster and feel heat sooner: move outdoor play to the cleanest, coolest hours.",
              "hi": "बच्चे तेज़ सांस लेते हैं और गर्मी जल्दी लगती है: बाहर खेलना सबसे साफ़, ठंडे घंटों में रखें।",
              "ur": "بچے تیز سانس لیتے ہیں اور گرمی جلدی لگتی ہے: باہر کھیلنا سب سے صاف، ٹھنڈے گھنٹوں میں رکھیں۔"},
    "elderly": {"en": "Older adults: stay cool, keep medicines on time, and have someone check on you in heatwaves.",
                "hi": "बुज़ुर्ग: ठंडक में रहें, दवाएँ समय पर लें, और लू में कोई आपका हाल पूछता रहे।",
                "ur": "بزرگ: ٹھنڈک میں رہیں، دوائیں وقت پر لیں، اور لو میں کوئی آپ کا حال پوچھتا رہے۔"},
    "outdoor_worker": {"en": "Plan heavy work for early morning; take shade breaks every hour; wear an N95 in poor air.",
                       "hi": "भारी काम सुबह-सुबह रखें; हर घंटे छाँव में आराम करें; ख़राब हवा में N95 पहनें।",
                       "ur": "بھاری کام صبح سویرے رکھیں؛ ہر گھنٹے سائے میں آرام کریں؛ خراب ہوا میں N95 پہنیں۔"},
}
TIPS = {
    "mask": {"en": ["N95 / FFP2 masks filter fine dust (PM2.5); cloth and surgical masks do little against it.",
                    "Fit matters: the mask should seal around nose and chin. Beards and gaps let air in.",
                    "Wear one when the air is poor or worse and you must be outside for long. People with heart or lung "
                    "disease should ask their doctor first.", "Replace it when breathing through it gets hard or it is dirty or damp."],
             "hi": ["N95 / FFP2 मास्क बारीक धूल (PM2.5) रोकते हैं; कपड़े और सर्जिकल मास्क इसमें ज़्यादा मदद नहीं करते।",
                    "फ़िटिंग ज़रूरी है: मास्क नाक और ठुड्डी पर कसा होना चाहिए। दाढ़ी या खाली जगह से हवा अंदर आती है।",
                    "हवा ख़राब या उससे बदतर हो और देर तक बाहर रहना हो तो पहनें। दिल या फेफड़ों के मरीज़ पहले डॉक्टर से पूछें।",
                    "सांस लेना भारी लगे या मास्क गंदा या गीला हो जाए तो बदल दें।"],
             "ur": ["N95 / FFP2 ماسک باریک گرد (PM2.5) روکتے ہیں؛ کپڑے اور سرجیکل ماسک اس میں زیادہ مدد نہیں کرتے۔",
                    "فٹنگ ضروری ہے: ماسک ناک اور ٹھوڑی پر کسا ہونا چاہیے۔ داڑھی یا خالی جگہ سے ہوا اندر آتی ہے۔",
                    "ہوا خراب یا اس سے بدتر ہو اور دیر تک باہر رہنا ہو تو پہنیں۔ دل یا پھیپھڑوں کے مریض پہلے ڈاکٹر سے پوچھیں۔",
                    "سانس لینا بھاری لگے یا ماسک گندا یا گیلا ہو جائے تو بدل دیں۔"]},
    "indoor": {"en": ["Close windows during the worst hours; air out the home when the planner shows clean hours.",
                      "Avoid burning incense, mosquito coils and wood indoors; use the kitchen exhaust when cooking.",
                      "A HEPA air purifier sized for the room helps most in the bedroom at night.",
                      "Wet-mop floors instead of sweeping, so dust does not rise again."],
               "hi": ["सबसे ख़राब घंटों में खिड़कियाँ बंद रखें; प्लानर में साफ़ घंटे दिखें तब घर में हवा आने दें।",
                      "घर में अगरबत्ती, मच्छर कॉइल और लकड़ी न जलाएँ; खाना बनाते समय एग्ज़ॉस्ट चलाएँ।",
                      "कमरे के आकार का HEPA एयर प्यूरीफ़ायर रात में बेडरूम में सबसे ज़्यादा मदद करता है।",
                      "झाड़ू की जगह गीला पोछा लगाएँ, ताकि धूल फिर न उड़े।"],
               "ur": ["سب سے خراب گھنٹوں میں کھڑکیاں بند رکھیں؛ پلانر میں صاف گھنٹے دکھیں تب گھر میں ہوا آنے دیں۔",
                      "گھر میں اگربتی، مچھر کوائل اور لکڑی نہ جلائیں؛ کھانا بناتے وقت ایگزاسٹ چلائیں۔",
                      "کمرے کے سائز کا HEPA ایئر پیوریفائر رات میں بیڈروم میں سب سے زیادہ مدد کرتا ہے۔",
                      "جھاڑو کی جگہ گیلا پونچھا لگائیں، تاکہ گرد دوبارہ نہ اڑے۔"]},
    "cooling": {"en": ["Keep curtains closed on the sunny side in the day; open windows at night when it is cooler outside.",
                       "A wet cloth over the neck, a cool shower and a fan with a bowl of water help when there is no AC.",
                       "Eat light meals, fruits with water (watermelon, cucumber); avoid alcohol and very sugary drinks.",
                       "Know the danger signs of heatstroke and call 108 at once if you see them."],
                "hi": ["दिन में धूप वाली तरफ़ के पर्दे बंद रखें; रात को बाहर ठंडक हो तो खिड़कियाँ खोलें।",
                       "AC न हो तो गर्दन पर गीला कपड़ा, ठंडा स्नान और पानी के बर्तन के साथ पंखा मदद करता है।",
                       "हल्का खाना और पानी वाले फल (तरबूज़, खीरा) खाएँ; शराब और बहुत मीठे पेय से बचें।",
                       "लू के ख़तरनाक लक्षण पहचानें और दिखें तो तुरंत 108 पर कॉल करें।"],
                "ur": ["دن میں دھوپ والی طرف کے پردے بند رکھیں؛ رات کو باہر ٹھنڈک ہو تو کھڑکیاں کھولیں۔",
                       "AC نہ ہو تو گردن پر گیلا کپڑا، ٹھنڈا غسل اور پانی کے برتن کے ساتھ پنکھا مدد کرتا ہے۔",
                       "ہلکا کھانا اور پانی والے پھل (تربوز، کھیرا) کھائیں؛ شراب اور بہت میٹھے مشروبات سے بچیں۔",
                       "لو کی خطرناک علامات پہچانیں اور دکھیں تو فوراً 108 پر کال کریں۔"]},
}


def advice(aqi_value: float | None, hi_value: float | None, profile: set[str], lang: str = "en") -> list[str]:
    lang = lang if lang in ("en", "hi", "ur") else "en"
    out: list[str] = []
    if aqi_value is not None and not (isinstance(aqi_value, float) and math.isnan(aqi_value)):
        band = 0 if aqi_value <= 50 else 1 if aqi_value <= 100 else 2 if aqi_value <= 200 else 3 if aqi_value <= 300 \
            else 4 if aqi_value <= 400 else 5
        if profile & SENSITIVE and band >= 1:
            band = min(5, band + 1)  # sensitive people: advice one band stricter
        out += AIR_ADVICE[band][lang]
    hb = heat_band(hi_value)
    if hb >= 1:
        out += HEAT_ADVICE[min(hb, 4)][lang]
    for p in PROFILES:
        if p in profile:
            out.append(PROFILE_ADVICE[p][lang])
    return list(dict.fromkeys(out))


def name(table: dict, key, lang: str) -> str:
    entry = table.get(key, {})
    return entry.get(lang) or entry.get("en") or str(key)
