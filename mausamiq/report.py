"""City report (PDF), hourly data (CSV) and the data for the shareable card."""

from __future__ import annotations

import io

import pandas as pd

from . import APP_NAME, APP_URL, APP_VERSION, COMPANY, advice, aqi
from .ask import daily_table
from .card import Doc, family, rgb
from .forecast import Snapshot
from .i18n import day_label, span_label, time_label, translate

CSV_COLUMNS = {
    "temperature_2m": "temperature_c", "relative_humidity_2m": "humidity_pct", "apparent_temperature": "apparent_temp_c",
    "heat_index": "heat_index_c", "wet_bulb": "wet_bulb_c", "precipitation": "rain_mm", "wind_speed_10m": "wind_kmh",
    "wind_direction_10m": "wind_dir_deg", "uv_index": "uv_index", "pm2_5": "cams_pm25_ugm3", "pm10": "cams_pm10_ugm3",
    "nitrogen_dioxide": "cams_no2_ugm3", "ozone": "cams_o3_ugm3", "sulphur_dioxide": "cams_so2_ugm3",
    "carbon_monoxide": "cams_co_ugm3", "dust": "dust_ugm3", "obs_pm25": "station_pm25_ugm3",
}


def place_name(snap: Snapshot, lang: str) -> str:
    return getattr(snap.city, lang, snap.city.en) if lang in ("en", "hi", "ur") else snap.city.en


def hourly_csv(snap: Snapshot) -> bytes:
    f = snap.frame.copy()
    cols = [c for c in CSV_COLUMNS if c in f]
    out = f[cols].rename(columns=CSV_COLUMNS)
    fc = snap.forecast.rename(columns={"pred": "mausamiq_pm25_ugm3", "lo": "pm25_low_80", "hi": "pm25_high_80",
                                       "aqi": "forecast_aqi_pm25"}).drop(columns=["cams"])
    out = out.join(fc, how="left")
    out.index = out.index.strftime("%Y-%m-%d %H:%M")
    out.index.name = "time_ist"
    buf = io.StringIO()
    buf.write(f"# {APP_NAME} {APP_VERSION} · {snap.city.en} ({snap.city.lat}, {snap.city.lon}) · forecast method: "
              f"{snap.mode}\n# Data: Open-Meteo (CC BY 4.0), CAMS, OpenAQ. {APP_URL}\n")
    out.round(2).to_csv(buf)
    return buf.getvalue().encode("utf-8")


def forecast_csv(snap: Snapshot) -> bytes:
    fc = snap.forecast.copy()
    fc.index = fc.index.strftime("%Y-%m-%d %H:%M")
    fc.index.name = "time_ist"
    fc = fc.rename(columns={"pred": "pm25", "lo": "pm25_low_80", "hi": "pm25_high_80", "cams": "cams_pm25",
                            "aqi": "aqi_pm25_24h"})
    return fc.round(1).to_csv().encode("utf-8")


def card_data(snap: Snapshot, lang: str, profile: set[str]) -> dict:
    a = snap.aqi_now.get("aqi")
    cat = aqi.category(a)
    days = []
    for d in daily_table(snap)[1:4]:
        c = aqi.category(d.get("aqi_pm25"))
        days.append({"label": day_label(pd.Timestamp(d["date"]).date(), lang), "aqi": d.get("aqi_pm25") or "-",
                     "colour": c["color"], "text_colour": c["text"], "tmax": d.get("tmax")})
    tips = advice.advice(a, snap.now.get("heat_index"), profile, lang)
    return {
        "place": place_name(snap, lang), "when": time_label(snap.now["time"], lang) + " IST",
        "aqi": int(round(a)) if a is not None else "-", "category": cat[lang], "colour": cat["color"],
        "text_colour": cat["text"], "impact": cat["impact"][lang],
        "temp": _f(snap.now.get("temperature_2m")), "feels": _f(snap.now.get("heat_index")),
        "humidity": _f(snap.now.get("relative_humidity_2m"), 0), "days": days, "tips": tips[:2],
        "labels": {k: translate(k, lang) for k in ("aqi", "temperature", "feels", "humidity")},
    }


def share_text(snap: Snapshot, lang: str) -> str:
    a = snap.aqi_now.get("aqi")
    cat = aqi.category(a)
    line = translate("summary_line", lang, place=place_name(snap, lang), cat=cat[lang],
                     aqi=int(round(a)) if a is not None else "-", t=_f(snap.now.get("temperature_2m")),
                     hi=_f(snap.now.get("heat_index")))
    return f"{line}\n{APP_NAME}: {APP_URL}"


def _f(v, n: int = 1):
    if v is None or pd.isna(v):
        return "-"
    return round(float(v), n) if n else int(round(float(v)))


# ----------------------------------------------------------------- PDF report
def make_pdf(snap: Snapshot, lang: str, profile: set[str]) -> bytes:
    pdf = Doc(unit="mm", fmt="A4")
    pdf.set_auto_page_break(True, margin=16)
    pdf.set_margins(16, 16, 16)
    pdf.add_page()
    fam, ur = family(lang), lang == "ur"
    align = "R" if ur else "L"
    W = pdf.w - 32

    def T(key, **kw):
        return translate(key, lang, **kw)

    def heading(text):
        pdf.ln(3)
        pdf.set_text_color(15, 71, 132)
        pdf.set_font(fam, "B", 13)
        pdf.rtl(ur)
        pdf.multi_cell(W, 7, text, align=align, new_x="LMARGIN", new_y="NEXT")
        pdf.rtl(False)
        pdf.set_text_color(20, 35, 31)

    def para(text, size=10.5):
        pdf.set_font(fam, "", size)
        pdf.rtl(ur)
        pdf.multi_cell(W, 5.6, text, align=align, new_x="LMARGIN", new_y="NEXT")
        pdf.rtl(False)

    # header band
    pdf.set_fill_color(15, 71, 132)
    pdf.rect(0, 0, pdf.w, 30, style="F")
    pdf.set_fill_color(242, 169, 59)
    pdf.rect(0, 30, pdf.w, 1.6, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(16, 7)
    pdf.set_font("Latin", "B", 20)
    pdf.cell(W / 2, 10, APP_NAME)
    pdf.set_font("Latin", "", 9)
    pdf.set_xy(16, 18)
    pdf.cell(W / 2, 6, "by Ibtidaa Tech · From Beginning to Impact")
    pdf.set_xy(16 + W / 2, 9)
    pdf.set_font(fam, "B", 13)
    pdf.rtl(ur)
    pdf.cell(W / 2, 8, place_name(snap, lang), align="R")
    pdf.rtl(False)
    pdf.set_xy(16 + W / 2, 18)
    pdf.set_font(fam, "", 9)
    pdf.cell(W / 2, 6, f"{snap.city.lat}, {snap.city.lon} · " + time_label(snap.now["time"], lang) + " IST", align="R")
    pdf.set_y(38)
    pdf.set_text_color(20, 35, 31)

    # AQI box
    a = snap.aqi_now.get("aqi")
    cat = aqi.category(a)
    y = pdf.get_y()
    pdf.set_fill_color(*rgb(cat["color"]))
    pdf.rect(16, y, 62, 36, style="F", round_corners=True, corner_radius=4)
    pdf.set_text_color(*rgb(cat["text"]))
    pdf.set_xy(16, y + 3)
    pdf.set_font(fam, "", 8.5)
    pdf.cell(62, 5, translate("aqi", lang), align="C")
    pdf.set_xy(16, y + 9)
    pdf.set_font("Latin", "B", 26)
    pdf.cell(62, 13, str(int(round(a))) if a is not None else "-", align="C")
    pdf.set_xy(16, y + 25)
    pdf.set_font(fam, "B", 11)
    pdf.cell(62, 7, cat[lang], align="C")
    # weather facts next to it
    pdf.set_text_color(20, 35, 31)
    n = snap.now
    facts = [
        (T("temperature"), f"{_f(n.get('temperature_2m'))} °C"), (T("feels"), f"{_f(n.get('heat_index'))} °C"),
        (T("humidity"), f"{_f(n.get('relative_humidity_2m'), 0)} %"), (T("wind"), f"{_f(n.get('wind_speed_10m'), 0)} km/h"),
        (T("uv"), f"{_f(n.get('uv_index'))}"), (T("wet_bulb"), f"{_f(n.get('wet_bulb'))} °C"),
    ]
    for i, (lab, val) in enumerate(facts):
        col, row = i % 3, i // 3
        x, yy = 84 + col * 37, y + row * 18
        pdf.set_xy(x, yy + 1)
        pdf.set_font(fam, "", 8)
        pdf.set_text_color(91, 107, 122)
        pdf.cell(36, 5, lab)
        pdf.set_xy(x, yy + 6.5)
        pdf.set_font("Latin", "B", 12)
        pdf.set_text_color(15, 71, 132)
        pdf.cell(36, 7, val)
    pdf.set_text_color(20, 35, 31)
    pdf.set_xy(16, y + 40)
    para(cat["impact"][lang] + " " + (T("from_stations", v=round(snap.aqi_now["station_pm25_24h"]))
                                      if snap.aqi_now.get("station_pm25_24h") else T("from_cams")), 9.5)

    # pollutants
    heading(T("pollutants"))
    subs = snap.aqi_now.get("subs", {})
    if subs:
        pdf.set_font("Latin", "", 9.5)
        line = "   ·   ".join(f"{aqi.NAMES[k]} {int(round(v))}" for k, v in sorted(subs.items(), key=lambda kv: -kv[1]))
        pdf.multi_cell(W, 5.6, line, new_x="LMARGIN", new_y="NEXT")

    # alerts
    heading(T("alerts"))
    if snap.alerts:
        for al in snap.alerts:
            para(f"• {day_label(al['date'], lang)}: " + T("alert_" + al["kind"], v=al["value"]))
    else:
        para(T("no_alerts"))

    # outlook table
    heading(T("daily_outlook"))
    rows = daily_table(snap)
    headers = [T("day"), "AQI", "PM2.5", "Max °C", "Min °C", T("feels_short"), T("rain")]
    widths = [W * 0.22] + [W * 0.13] * 6
    if ur:
        headers, widths = headers[::-1], widths[::-1]
    pdf.set_x(16)
    pdf.set_font(fam, "B", 9)
    pdf.set_fill_color(234, 240, 248)
    for h, w in zip(headers, widths, strict=True):
        pdf.cell(w, 7, h, border=0, align="C", fill=True)
    pdf.ln(7)
    pdf.set_font(fam, "", 9.5)
    for d in rows:
        vals = [day_label(pd.Timestamp(d["date"]).date(), lang), d.get("aqi_pm25", "-"), d.get("pm25_mean", "-"),
                d.get("tmax"), d.get("tmin"), d.get("heat_index_max"), f"{d.get('rain_mm')} mm"]
        vals = ["-" if v is None else str(v) for v in vals]
        if ur:
            vals = vals[::-1]
        pdf.set_x(16)
        for v, w in zip(vals, widths, strict=True):
            pdf.cell(w, 6.5, v, align="C")
        pdf.ln(6.5)

    # forecast chart (PM2.5, 72 h)
    heading(T("fc_title"))
    _chart(pdf, snap, W, lang)
    para(T("mode_" + snap.mode), 8.5)

    # best times + advice
    heading(T("best_today"))
    for act in ("walk", "exercise"):
        wins = advice.best_windows(advice.planner(snap.frame, snap.forecast, act, profile), limit=3)
        txt = "; ".join(span_label(w["start"], w["end"], lang) for w in wins) or T("no_window")
        para(f"{advice.ACTIVITIES[act][lang]}: {txt}")
    heading(T("advice"))
    for tip in advice.advice(a, n.get("heat_index"), profile, lang):
        para("• " + tip)

    # footer
    pdf.ln(4)
    pdf.set_text_color(91, 107, 122)
    para(T("attribution"), 8)
    para(T("disclaimer"), 8)
    pdf.set_font("Latin", "", 8)
    pdf.multi_cell(W, 4.6, f"{APP_NAME} v{APP_VERSION} · {APP_URL} · {COMPANY['website']} · {COMPANY['email']}",
                   align="C", new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def _chart(pdf: Doc, snap: Snapshot, W: float, lang: str) -> None:
    fc = snap.forecast.dropna(subset=["pred"])
    if fc.empty:
        return
    x0, y0, w, h = 26, pdf.get_y() + 2, W - 12, 42
    if y0 + h + 12 > pdf.h - 16:
        pdf.add_page()
        y0 = pdf.get_y() + 2
    top = max(float(fc[["pred", "cams"]].max().max()), float(fc["hi"].max()) if fc["hi"].notna().any() else 0) * 1.1
    top = max(top, 40)
    # AQI band backgrounds (24-hour PM2.5 limits)
    for lo, hi_, col in ((0, 30, "#00B050"), (30, 60, "#92D050"), (60, 90, "#FFFF00"), (90, 120, "#FF9900"),
                         (120, 250, "#FF0000"), (250, 1000, "#C00000")):
        if lo >= top:
            break
        r, g, b = rgb(col)
        pdf.set_fill_color(int(r + (255 - r) * 0.82), int(g + (255 - g) * 0.82), int(b + (255 - b) * 0.82))
        y_hi, y_lo = y0 + h - min(hi_, top) / top * h, y0 + h - lo / top * h
        pdf.rect(x0, y_hi, w, y_lo - y_hi, style="F")
    n = len(fc)

    def px(i):
        return x0 + i / max(n - 1, 1) * w

    def py(v):
        return y0 + h - min(max(v, 0), top) / top * h

    pdf.set_draw_color(150, 150, 150)
    pdf.set_line_width(0.3)
    pdf.polyline([(px(i), py(v)) for i, v in enumerate(fc["cams"])])
    pdf.set_draw_color(15, 71, 132)
    pdf.set_line_width(0.7)
    pdf.polyline([(px(i), py(v)) for i, v in enumerate(fc["pred"])])
    pdf.set_line_width(0.2)
    pdf.set_font("Latin", "", 7)
    pdf.set_text_color(91, 107, 122)
    for frac in (0, 0.5, 1):
        v = top * frac
        pdf.set_xy(x0 - 10, py(v) - 2)
        pdf.cell(9, 4, f"{v:.0f}", align="R")
    for i in range(0, n, 12):
        pdf.set_xy(px(i) - 10, y0 + h + 1)
        pdf.cell(20, 4, f"{fc.index[i]:%d/%m %H:%M}", align="C")
    pdf.set_xy(x0, y0 + h + 6)
    pdf.set_text_color(15, 71, 132)
    pdf.cell(w / 2, 4, f"— {translate('series_pred', lang)} (µg/m³)")
    pdf.set_text_color(130, 130, 130)
    pdf.cell(w / 2, 4, f"— {translate('series_cams', lang)}", align="R")
    pdf.set_text_color(20, 35, 31)
    pdf.set_xy(16, y0 + h + 12)
