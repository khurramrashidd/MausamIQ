"""Shareable city card (1080 x 1350 PNG) for WhatsApp and social media.

Drawn with fpdf2 + HarfBuzz shaping (Hindi and right-to-left Urdu come out
right on every computer), then turned into a PNG with pdfium."""

from __future__ import annotations

import io

from fpdf import FPDF

from . import APP_URL, COMPANY, FONTS

W, H = 1080, 1350
NAVY = (15, 71, 132)
INK = (20, 35, 31)
MUTED = (91, 107, 122)
FONT_FILES = {
    "Latin": ("NotoSans-Regular.ttf", "NotoSans-Bold.ttf"),
    "Deva": ("NotoSansDevanagari-Regular.ttf", "NotoSansDevanagari-Bold.ttf"),
    "Arab": ("NotoNaskhArabic-Regular.ttf", "NotoNaskhArabic-Bold.ttf"),
}


def rgb(hex_colour: str) -> tuple[int, int, int]:
    h = hex_colour.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


class Doc(FPDF):
    """FPDF with the three Noto families and text shaping."""

    def __init__(self, unit: str = "pt", fmt=(W, H)):
        super().__init__(unit=unit, format=fmt)
        for family, (reg, bold) in FONT_FILES.items():
            self.add_font(family, "", str(FONTS / reg))
            self.add_font(family, "B", str(FONTS / bold))
        self.set_text_shaping(True)
        self.set_fallback_fonts(["Latin", "Deva", "Arab"], exact_match=False)

    def rtl(self, on: bool) -> None:
        self.set_text_shaping(True, direction="rtl") if on else self.set_text_shaping(True)


def family(lang: str) -> str:
    return {"hi": "Deva", "ur": "Arab"}.get(lang, "Latin")


def make_pdf(c: dict, lang: str = "en") -> bytes:
    """c: place, when, aqi, category, colour, text_colour, impact, temp, feels, humidity,
    days [{label, aqi, category, colour, tmax}], tips [str], labels {...}."""
    pdf = Doc()
    pdf.set_auto_page_break(False)
    pdf.set_margins(70, 70, 70)
    pdf.add_page()
    fam, align, ur = family(lang), ("R" if lang == "ur" else "L"), lang == "ur"
    L = c["labels"]
    pdf.set_fill_color(246, 248, 252)
    pdf.rect(0, 0, W, H, style="F")
    pdf.set_fill_color(*NAVY)
    pdf.rect(0, 0, W, 170, style="F")
    pdf.set_fill_color(242, 169, 59)
    pdf.rect(0, 170, W, 10, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(330 if ur else 70, 44)
    pdf.set_font(fam, "B", 50)
    pdf.rtl(ur)
    pdf.cell(W - 400, 64, c["place"][:24], align=align)
    pdf.set_xy(330 if ur else 70, 110)
    pdf.set_font(fam, "", 26)
    pdf.cell(W - 400, 34, c["when"], align=align)
    pdf.rtl(False)
    pdf.set_xy(70, 64)
    pdf.set_font("Latin", "B", 26)
    pdf.set_text_color(242, 169, 59)
    pdf.cell(W - 140, 34, "MausamIQ", align="L" if ur else "R")
    pdf.set_xy(70, 104)
    pdf.set_font("Latin", "", 20)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(W - 140, 30, "by Ibtidaa Tech", align="L" if ur else "R")
    # AQI block
    colour = rgb(c["colour"])
    text = rgb(c.get("text_colour", "#FFFFFF"))
    pdf.set_fill_color(*colour)
    pdf.rect(70, 220, W - 140, 330, style="F", round_corners=True, corner_radius=30)
    pdf.set_text_color(*text)
    pdf.set_xy(110, 246)
    pdf.set_font(fam, "", 30)
    pdf.rtl(ur)
    pdf.cell(W - 220, 40, L["aqi"], align=align)
    pdf.rtl(False)
    pdf.set_xy(110, 290)
    pdf.set_font("Latin", "B", 150)
    pdf.cell(W - 220, 160, str(c["aqi"]), align="R" if ur else "L")
    pdf.rtl(ur)
    pdf.set_xy(110, 452)
    pdf.set_font(fam, "B", 48)
    pdf.cell(W - 220, 64, c["category"], align=align)
    pdf.rtl(False)
    # weather row
    y = 590
    cols = [(L["temperature"], f"{c['temp']}°C"), (L["feels"], f"{c['feels']}°C"), (L["humidity"], f"{c['humidity']}%")]
    if ur:
        cols = cols[::-1]
    w = (W - 140 - 2 * 24) / 3
    for i, (lab, val) in enumerate(cols):
        x = 70 + i * (w + 24)
        pdf.set_fill_color(255, 255, 255)
        pdf.set_draw_color(227, 232, 240)
        pdf.rect(x, y, w, 150, style="DF", round_corners=True, corner_radius=20)
        pdf.set_text_color(*MUTED)
        pdf.set_xy(x, y + 18)
        pdf.set_font(fam, "", 26)
        pdf.rtl(ur)
        pdf.cell(w, 36, lab, align="C")
        pdf.rtl(False)
        pdf.set_text_color(*NAVY)
        pdf.set_xy(x, y + 62)
        pdf.set_font("Latin", "B", 56)
        pdf.cell(w, 70, val, align="C")
    # 3-day outlook
    y = 780
    days = c.get("days", [])[:3]
    if ur:
        days = days[::-1]
    if days:
        w = (W - 140 - 2 * 24) / 3
        for i, d in enumerate(days):
            x = 70 + i * (w + 24)
            pdf.set_fill_color(255, 255, 255)
            pdf.rect(x, y, w, 190, style="DF", round_corners=True, corner_radius=20)
            pdf.set_text_color(*INK)
            pdf.set_xy(x, y + 14)
            pdf.set_font(fam, "B", 28)
            pdf.rtl(ur)
            pdf.cell(w, 40, d["label"], align="C")
            pdf.rtl(False)
            pdf.set_fill_color(*rgb(d["colour"]))
            pdf.rect(x + 30, y + 66, w - 60, 56, style="F", round_corners=True, corner_radius=28)
            pdf.set_text_color(*rgb(d.get("text_colour", "#FFFFFF")))
            pdf.set_xy(x + 30, y + 72)
            pdf.set_font("Latin", "B", 30)
            pdf.cell(w - 60, 44, f"AQI {d['aqi']}", align="C")
            pdf.set_text_color(*MUTED)
            pdf.set_xy(x, y + 134)
            pdf.set_font("Latin", "", 28)
            pdf.cell(w, 40, f"{d['tmax']}°C", align="C")
    # tips
    y = 1010
    pdf.set_text_color(*INK)
    pdf.rtl(ur)
    for tip in c.get("tips", [])[:2]:
        pdf.set_fill_color(*colour)
        pdf.ellipse(W - 90 if ur else 74, y + 14, 16, 16, style="F")
        pdf.set_xy(70 if ur else 106, y)
        pdf.set_font(fam, "", 28)
        pdf.multi_cell(W - 176, 40, tip[:120], align=align)
        y = pdf.get_y() + 14
        if y > 1200:
            break
    pdf.rtl(False)
    pdf.set_text_color(*MUTED)
    pdf.set_xy(70, 1262)
    pdf.set_font("Latin", "", 23)
    pdf.cell(W - 140, 34, f"MausamIQ · {APP_URL.removeprefix('https://')}  ·  {COMPANY['website'].removeprefix('https://')}",
             align="C")
    pdf.set_xy(70, 1294)
    pdf.set_font("Latin", "", 18)
    pdf.cell(W - 140, 26, "Data: Open-Meteo, CAMS, OpenAQ · Not an official IMD/CPCB warning", align="C")
    return bytes(pdf.output())


def to_png(pdf_bytes: bytes, scale: float = 1.0) -> bytes:
    import pypdfium2 as pdfium

    doc = pdfium.PdfDocument(pdf_bytes)
    try:
        image = doc[0].render(scale=scale).to_pil()
    finally:
        doc.close()
    buf = io.BytesIO()
    image.convert("RGB").save(buf, format="PNG")
    return buf.getvalue()


def make_png(c: dict, lang: str = "en") -> bytes:
    return to_png(make_pdf(c, lang))
