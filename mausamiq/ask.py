"""Ask MausamIQ: answers questions about the air, heat and weather of one
place from its live snapshot. A free AI writes the answer from a compact data
summary; built-in rules answer when every AI is busy (and are also used to
check that the AI did not invent numbers far from the data)."""

from __future__ import annotations

import json
import re

import pandas as pd

from . import advice, aqi, heat, llm
from .forecast import Snapshot
from .i18n import day_label, span_label, time_label
from .langs import OUTPUT, detect, script_ok

MAX_QUESTION = 500


def _r(v, n=0):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    return round(float(v), n) if n else int(round(float(v)))


def daily_table(snap: Snapshot) -> list[dict]:
    """Per day (today + 3): PM2.5 and AQI from the forecast, temperatures and rain from the weather."""
    f = snap.frame
    now = pd.Timestamp.now(tz=f.index.tz).floor("h")
    out = []
    w = heat.daily_summary(f[f.index >= now.normalize()])
    rain = f["precipitation"].groupby(f.index.date).sum() if "precipitation" in f else pd.Series(dtype=float)
    for d, row in w.head(4).iterrows():
        entry = {"date": str(d), "tmax": _r(row.get("tmax"), 1), "tmin": _r(row.get("tmin"), 1),
                 "heat_index_max": _r(row.get("hi_max"), 1), "wet_bulb_max": _r(row.get("wb_max"), 1),
                 "uv_max": _r(row.get("uv_max"), 1), "rain_mm": _r(rain.get(d), 1)}
        if snap.daily is not None and d in snap.daily.index:
            entry["pm25_mean"] = _r(snap.daily.loc[d, "pred"])
            a = snap.daily.loc[d, "aqi"]
            entry["aqi_pm25"] = _r(a)
            entry["air_category"] = aqi.category(a)["en"]
        out.append(entry)
    return out


def context(snap: Snapshot, profile: set[str], lang: str = "en") -> dict:
    """Compact facts the AI may use (numbers rounded, English keys)."""
    n = snap.now
    cat = aqi.category(snap.aqi_now.get("aqi"))
    plan_walk = advice.planner(snap.frame, snap.forecast, "walk", profile, hours=72)
    plan_run = advice.planner(snap.frame, snap.forecast, "exercise", profile, hours=72)

    def windows(plan):
        return [{"from": time_label(w["start"], "en"), "to": f"{w['end']:%H:%M}",
                 "rating": advice.RATING[w["rating"]]["en"], "pm25": _r(w["pm25"])} for w in advice.best_windows(plan, limit=4)]

    return {
        "place": snap.city.en, "state": snap.city.state, "time_ist": f"{n['time']:%Y-%m-%d %H:%M}",
        "aqi_now": _r(snap.aqi_now.get("aqi")), "air_category": cat["en"], "air_health_note": cat["impact"]["en"],
        "main_pollutant": aqi.NAMES.get(snap.aqi_now.get("prominent") or "", None),
        "pm25_source": snap.aqi_now.get("pm25_source"),
        "temperature_c": _r(n.get("temperature_2m"), 1), "heat_index_c": _r(n.get("heat_index"), 1),
        "humidity_pct": _r(n.get("relative_humidity_2m")), "wind_kmh": _r(n.get("wind_speed_10m")),
        "uv_index": _r(n.get("uv_index"), 1), "dust_ugm3": _r(n.get("dust")),
        "alerts": [{"date": str(a["date"]), "kind": a["kind"], "value": a["value"]} for a in snap.alerts],
        "days": daily_table(snap),
        "best_walk_times": windows(plan_walk), "best_exercise_times": windows(plan_run),
        "forecast_method": {"ml": "MausamIQ ML model", "cams_corrected": "CAMS corrected by stations",
                            "cams": "CAMS"}[snap.mode],
        "health_profile": sorted(profile),
        "advice": advice.advice(snap.aqi_now.get("aqi"), n.get("heat_index"), profile, "en"),
    }


SYSTEM = """You are MausamIQ, a friendly air-quality and weather helper for India by Ibtidaa Tech.
Answer the user's question using ONLY the JSON data given. Rules:
- Reply in {language}. Keep it short: 2-6 sentences or a few bullets.
- Quote numbers exactly from the data (AQI, °C, times); never invent values, places or dates not in the data.
- Times are IST. 'Today' is the first day in 'days'.
- If the data cannot answer (e.g. a different city, or more than 3 days ahead), say so and suggest the right page
  (Compare cities, Seasonal trends) instead of guessing.
- Give practical, cautious health advice; for medical emergencies say: call 108. Do not diagnose.
- No markdown headings. No emojis."""


def answer(question: str, snap: Snapshot, profile: set[str], lang: str = "en", history: list[dict] | None = None,
           allow_cloud=None) -> tuple[str, str]:
    """Returns (answer, provider). provider is 'rules' when the built-in rules answered."""
    question = " ".join((question or "").split())[:MAX_QUESTION]
    out_lang = lang if lang in OUTPUT else detect(question)
    data = context(snap, profile)
    convo = ""
    for turn in (history or [])[-4:]:
        convo += f"{turn['role']}: {turn['content'][:400]}\n"
    earlier = "EARLIER:\n" + convo if convo else ""
    user = f"DATA:\n{json.dumps(data, ensure_ascii=False)}\n\n{earlier}QUESTION: {question}"
    system = SYSTEM.format(language=OUTPUT[out_lang]["name"])

    def ok(text: str) -> bool:
        text = text.strip()
        if len(text) < 15:
            return False
        if out_lang in ("hi", "ur") and not script_ok(text, out_lang):
            return False
        return numbers_ok(text, data)

    result = llm.complete(system, user, ok, max_tokens=500, allow_cloud=allow_cloud)
    if result is not None and result.provider != "rules" and result.text.strip():
        return result.text.strip(), result.provider
    rl = out_lang if out_lang in ("en", "hi", "ur") else "en"
    return rules_answer(question, snap, profile, rl), "rules"


_NUM = re.compile(r"(?<![\w.])(\d{2,3})(?:\.\d)?(?![\w.])")


def numbers_ok(text: str, data: dict) -> bool:
    """Reject replies whose AQI-sized numbers (50-500) are far from every number in the data."""
    known = {float(v) for v in re.findall(r"\d+(?:\.\d+)?", json.dumps(data))}
    for m in _NUM.finditer(text):
        v = float(m.group(1))
        if 50 <= v <= 500 and not any(abs(v - k) <= max(3, 0.05 * k) for k in known):
            return False
    return True


# --------------------------------------------------------------------- rules
_INTENTS = {
    "exercise": r"run|jog|exercis|walk|cycl|sport|gym|cricket|football|play|outside|out side|bahar|बाहर|باہر|daud|दौड़|"
                r"دوڑ|कसरत|ورزش|सैर|سیر|khel|खेल|کھیل",
    "mask": r"mask|मास्क|ماسک|n95",
    "best_time": r"best time|when|cleanest|kab|कब|کب|sabse saaf|सबसे साफ़|سب سے صاف",
    "heat": r"hot|heat|temperat|garmi|गर्मी|گرمی|लू|لو|tapman|तापमान|درجہ|humid|umas|उमस|حبس",
    "rain": r"rain|barish|baarish|बारिश|بارش|umbrella|छाता|چھتری",
    "tomorrow": r"tomorrow|kal\b|कल|کل",
    "window": r"window|khidki|खिड़की|کھڑکی|ventilat|purifier|प्यूरीफ़ायर|پیوریفائر",
}


def _has(intent: str, q: str) -> bool:
    return re.search(_INTENTS[intent], q, re.IGNORECASE) is not None


def rules_answer(question: str, snap: Snapshot, profile: set[str], lang: str = "en") -> str:
    q = question.lower()
    n = snap.now
    a = snap.aqi_now.get("aqi")
    cat = aqi.category(a)
    lines: list[str] = []
    T = _RULE_TEXT

    def tr(key, **kw):
        return T[key][lang].format(**kw)

    lines.append(tr("now", place=snap.city.en if lang == "en" else getattr(snap.city, lang), cat=cat[lang],
                    aqi=_r(a) if a is not None else "-", t=_r(n.get("temperature_2m"), 1), hi=_r(n.get("heat_index"), 1)))
    days = daily_table(snap)
    if _has("tomorrow", q) and len(days) > 1:
        d = days[1]
        c = aqi.category(d.get("aqi_pm25"))
        lines.append(tr("tomorrow", cat=c[lang], aqi=d.get("aqi_pm25") or "-", tmax=d.get("tmax"), tmin=d.get("tmin")))
    if _has("exercise", q) or _has("best_time", q):
        activity = "exercise" if re.search(r"run|jog|exercis|cycl|sport|gym|daud|दौड़|دوڑ|कसरत|ورزش", q) else "walk"
        plan = advice.planner(snap.frame, snap.forecast, activity, profile, hours=72)
        if _has("tomorrow", q) and not plan.empty:
            tomorrow = (pd.Timestamp.now(tz=plan.index.tz) + pd.Timedelta(days=1)).date()
            plan = plan[plan.index.date == tomorrow]
        wins = advice.best_windows(plan, limit=2)
        if wins:
            parts = [f"{span_label(w['start'], w['end'], lang)} ({advice.RATING[w['rating']][lang]})" for w in wins]
            lines.append(tr("best", act=advice.ACTIVITIES[activity][lang], times="; ".join(parts)))
        else:
            lines.append(tr("no_best"))
    if _has("mask", q):
        lines.append(tr("mask_yes") if (a or 0) > 200 or ((a or 0) > 100 and profile & advice.SENSITIVE) else tr("mask_no"))
    if _has("heat", q):
        hot = [x for x in days if (x.get("tmax") or 0) >= 40 or (x.get("heat_index_max") or 0) >= 41]
        if hot:
            lines.append(tr("hot", days=", ".join(day_label(pd.Timestamp(x["date"]).date(), lang) for x in hot),
                            tmax=max(x["tmax"] for x in hot)))
        else:
            lines.append(tr("not_hot", tmax=max((x.get("tmax") or 0) for x in days) if days else "-"))
    if _has("rain", q):
        wet = [x for x in days if (x.get("rain_mm") or 0) >= 1]
        lines.append(tr("rain", days=", ".join(f"{day_label(pd.Timestamp(x['date']).date(), lang)} ({x['rain_mm']} mm)"
                                              for x in wet)) if wet else tr("no_rain"))
    if _has("window", q):
        lines.append(advice.TIPS["indoor"][lang][0])
    tips = advice.advice(a, n.get("heat_index"), profile, lang)
    if len(lines) == 1 and tips:
        lines += tips[:2]
    lines.append(T["rules_note"][lang])
    return "\n\n".join(lines)


_RULE_TEXT = {
    "now": {"en": "Right now in {place} the air is {cat} (AQI {aqi}); it is {t}°C and feels like {hi}°C.",
            "hi": "{place} में अभी हवा {cat} है (AQI {aqi}); तापमान {t}°C है और महसूस {hi}°C होता है।",
            "ur": "{place} میں ابھی ہوا {cat} ہے (AQI {aqi})؛ درجہ حرارت {t}°C ہے اور محسوس {hi}°C ہوتا ہے۔"},
    "tomorrow": {"en": "Tomorrow: air {cat} (AQI about {aqi}), {tmin}-{tmax}°C.",
                 "hi": "कल: हवा {cat} (AQI लगभग {aqi}), {tmin}-{tmax}°C।",
                 "ur": "کل: ہوا {cat} (AQI تقریباً {aqi})، {tmin}-{tmax}°C۔"},
    "best": {"en": "Best times for {act}: {times}.", "hi": "{act} के लिए सबसे अच्छा समय: {times}।",
             "ur": "{act} کے لیے بہترین وقت: {times}۔"},
    "no_best": {"en": "There is no good stretch for that in the next 3 days; keep it short and indoors if you can.",
                "hi": "अगले 3 दिनों में इसके लिए कोई अच्छा समय नहीं; हो सके तो कम समय और घर के अंदर करें।",
                "ur": "اگلے 3 دنوں میں اس کے لیے کوئی اچھا وقت نہیں؛ ہو سکے تو کم وقت اور گھر کے اندر کریں۔"},
    "mask_yes": {"en": "Yes: wear a well-fitted N95 or FFP2 mask if you will be outside for long.",
                 "hi": "हाँ: देर तक बाहर रहना हो तो ठीक से फ़िट N95 या FFP2 मास्क पहनें।",
                 "ur": "جی ہاں: دیر تک باہر رہنا ہو تو ٹھیک سے فٹ N95 یا FFP2 ماسک پہنیں۔"},
    "mask_no": {"en": "A mask is not really needed for the air right now; carry one if you are sensitive.",
                "hi": "अभी की हवा के लिए मास्क ज़रूरी नहीं; संवेदनशील हों तो साथ रखें।",
                "ur": "ابھی کی ہوا کے لیے ماسک ضروری نہیں؛ حساس ہوں تو ساتھ رکھیں۔"},
    "hot": {"en": "Hot days ahead: {days} (up to {tmax}°C). Avoid the sun from 12 to 4 pm and drink water often.",
            "hi": "आगे गर्म दिन: {days} ({tmax}°C तक)। दोपहर 12 से 4 बजे तक धूप से बचें और बार-बार पानी पिएँ।",
            "ur": "آگے گرم دن: {days} ({tmax}°C تک)۔ دوپہر 12 سے 4 بجے تک دھوپ سے بچیں اور بار بار پانی پئیں۔"},
    "not_hot": {"en": "No extreme heat in the next 3 days (highest about {tmax}°C).",
                "hi": "अगले 3 दिनों में बहुत ज़्यादा गर्मी नहीं (सबसे ज़्यादा लगभग {tmax}°C)।",
                "ur": "اگلے 3 دنوں میں بہت زیادہ گرمی نہیں (سب سے زیادہ تقریباً {tmax}°C)۔"},
    "rain": {"en": "Rain expected: {days}.", "hi": "बारिश की संभावना: {days}।", "ur": "بارش کا امکان: {days}۔"},
    "no_rain": {"en": "No real rain in the next 3 days.", "hi": "अगले 3 दिनों में ख़ास बारिश नहीं।",
                "ur": "اگلے 3 دنوں میں خاص بارش نہیں۔"},
    "rules_note": {"en": "(Answered by MausamIQ's built-in rules.)", "hi": "(MausamIQ के बिल्ट-इन नियमों से जवाब।)",
                   "ur": "(MausamIQ کے بلٹ اِن اصولوں سے جواب۔)"},
}
