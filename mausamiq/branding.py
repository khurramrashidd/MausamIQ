"""Ibtidaa Tech brand constants, SDG colours and page CSS (same look as the
other Ibtidaa Tech Streamlit apps: AgriSpectra, DocSawal, VoiceRang, InfoDost, FactDost)."""

from __future__ import annotations

import html
import re

from . import APP_NAME, APP_VERSION, ASSETS, COMPANY

LOGO_PNG = ASSETS / "logo.png"
LOGO_SVG = ASSETS / "logo.svg"
IBTIDAA_LOGO = ASSETS / "ibtidaa-logo-card.png"

BRAND = {
    "primary": "#0F4784",
    "primary_dark": "#0A3361",
    "accent": "#F2A93B",
    "cyan": "#10A6D8",
    "pink": "#E5487B",
    "green": "#3CB371",
    "bg": "#F6F8FC",
    "card": "#FFFFFF",
    "ink": "#14231F",
    "muted": "#5B6B7A",
    "border": "#E3E8F0",
}

# Official UN SDG colours.
SDG = {
    11: {"color": "#FD9D24", "en": "Sustainable Cities & Communities", "hi": "टिकाऊ शहर और समुदाय",
         "ur": "پائیدار شہر اور برادریاں", "label": "SDG 11"},
    3: {"color": "#4C9F38", "en": "Good Health & Well-being", "hi": "अच्छा स्वास्थ्य और कल्याण",
        "ur": "اچھی صحت اور بہبود", "label": "SDG 3"},
    13: {"color": "#3F7E44", "en": "Climate Action", "hi": "जलवायु कार्रवाई", "ur": "موسمیاتی اقدام", "label": "SDG 13"},
}
SDGS = (11, 3, 13)
SDG_URL = "https://sdgs.un.org/goals/goal{n}"


def logo_svg(size: int = 46) -> str:
    svg = re.sub(r"<!--.*?-->", "", LOGO_SVG.read_text(encoding="utf-8"), flags=re.DOTALL)
    svg = re.sub(r">\s+<", "><", svg.strip())
    return svg.replace('width="64" height="64"', f'width="{size}" height="{size}"', 1)


def css() -> str:
    b = BRAND
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+Devanagari:wght@400;600&display=swap');
.block-container {{ padding-top: 3.2rem; padding-bottom: 1rem; max-width: 1200px; }}
html, body, [class*="css"] {{ font-family: 'Inter', 'Segoe UI', 'Noto Sans Devanagari', sans-serif; }}
.mq-header {{
    display:flex; align-items:center; gap:14px; padding:14px 20px; margin-bottom:14px;
    background: linear-gradient(110deg, {b['primary']} 0%, {b['primary_dark']} 70%, #0b2f52 100%);
    border-radius:16px; color:#fff; box-shadow:0 6px 20px rgba(15,71,132,.18);
}}
.mq-header .t1 {{ font-size:1.45rem; font-weight:700; letter-spacing:.2px; line-height:1.2; }}
.mq-header .t2 {{ font-size:.88rem; opacity:.9; }}
.mq-header a.pill, .mq-header a.pill:hover {{
    margin-left:auto; background:{b['accent']}; color:#1b1300 !important; font-weight:600; font-size:.78rem;
    padding:5px 12px; border-radius:999px; white-space:nowrap; text-decoration:none !important;
}}
.mq-line {{ height:4px; border-radius:4px; margin:-8px 0 16px 0;
    background:linear-gradient(90deg,#FFFFFF,{b['cyan']} 30%,{b['accent']} 55%,{b['pink']} 75%,{b['green']}); }}
.mq-card {{ background:{b['card']}; border:1px solid {b['border']}; border-radius:14px; padding:16px 18px;
    box-shadow:0 1px 3px rgba(16,24,40,.05); height:100%; }}
.mq-card h4 {{ margin:0 0 6px 0; color:{b['primary']}; font-size:1.02rem; }}
.mq-card p {{ margin:0; color:{b['muted']}; font-size:.92rem; }}
.mq-sdg-card {{ border-left:6px solid var(--c); }}
.mq-hero {{ background: radial-gradient(1200px 300px at 0% 0%, #e8f1fb 0%, {b['bg']} 60%);
    border:1px solid {b['border']}; border-radius:18px; padding:20px 24px; margin-bottom:12px; }}
.mq-hero h1 {{ color:{b['primary']}; font-size:1.6rem; line-height:1.25; margin:0 0 8px 0; padding:0; }}
.mq-hero p {{ color:{b['ink']}; font-size:.98rem; margin:0; }}
a.mq-sdg {{ display:inline-flex; align-items:center; gap:8px; padding:6px 12px 6px 6px; margin:3px 6px 3px 0;
    border-radius:999px; background:#fff; border:1px solid {b['border']}; font-size:.86rem;
    color:{b['ink']} !important; text-decoration:none !important; }}
a.mq-sdg b {{ color:#fff; border-radius:999px; padding:2px 9px; font-size:.8rem; }}
.mq-meta {{ color:{b['muted']}; font-size:.9rem; margin:-4px 0 8px 0; }}
.mq-pill {{ display:inline-block; padding:2px 10px; margin:2px 4px 2px 0; border-radius:999px; font-size:.8rem;
    background:#EAF0F8; color:{b['primary']}; border:1px solid {b['border']}; }}
.mq-tool {{ font-family: ui-monospace, Menlo, Consolas, monospace; font-size:.84rem; }}
.mq-ok {{ color:#11845c; font-weight:600; }}
.mq-bad {{ color:#b42318; font-weight:600; }}
.mq-event {{ border-left:4px solid {b['accent']}; padding:6px 12px; margin:6px 0; background:#fff;
    border-radius:0 10px 10px 0; }}
.mq-event b {{ color:{b['primary']}; }}
.mq-rtl {{ direction:rtl; text-align:right; font-family:'Noto Naskh Arabic','Noto Nastaliq Urdu',serif;
    font-size:1.08rem; line-height:1.9; }}
.mq-stats {{ display:flex; flex-wrap:wrap; gap:10px; margin:6px 0 12px 0; }}
.mq-stats div {{ background:#fff; border:1px solid {b['border']}; border-radius:12px; padding:8px 14px; min-width:110px; }}
.mq-stats span {{ display:block; color:{b['muted']}; font-size:.78rem; }}
.mq-stats b {{ color:{b['primary']}; font-size:1.05rem; }}
.mq-step {{ background:#fff; border:1px solid {b['border']}; border-radius:12px; padding:10px 14px; margin:6px 0; }}
.mq-step b {{ color:{b['primary']}; }}
.mq-src {{ background:#fff; border:1px solid {b['border']}; border-radius:12px; padding:10px 14px; margin:6px 0; font-size:.92rem; }}
.mq-rtl, .mq-rtl p, .mq-rtl li {{ direction:rtl; text-align:right; font-family:'Noto Naskh Arabic','Noto Nastaliq Urdu',serif; }}
.mq-attr {{ color:{b['muted']}; font-size:.78rem; }}
.mq-status {{ font-size:.82rem; line-height:1.55; color:{b['ink']}; }}
.mq-status .on {{ color:#11845c; font-weight:600; }}
.mq-status .off {{ color:{b['muted']}; }}
.mq-footer {{ margin-top:28px; padding:14px 4px 4px 4px; border-top:1px solid {b['border']};
    color:{b['muted']}; font-size:.84rem; text-align:center; }}
.mq-footer a {{ color:{b['primary']}; text-decoration:none; }}
.mq-aqi {{ border-radius:18px; padding:18px 22px; color:#fff; box-shadow:0 6px 18px rgba(16,24,40,.12); height:100%; }}
.mq-aqi .num {{ font-size:3rem; font-weight:700; line-height:1; }}
.mq-aqi .cat {{ font-size:1.25rem; font-weight:600; margin-top:4px; }}
.mq-aqi .meta {{ font-size:.88rem; opacity:.95; margin-top:6px; }}
.mq-aqi.dark {{ color:#14231F; }}
.mq-alert {{ border-radius:12px; padding:10px 14px; margin:6px 0; border:1px solid var(--c); border-left:6px solid var(--c);
    background:#fff; font-size:.93rem; }}
.mq-alert b {{ color:var(--c); }}
.mq-window {{ display:inline-block; border-radius:12px; padding:8px 14px; margin:4px 8px 4px 0; background:#fff;
    border:1px solid {b['border']}; border-left:6px solid var(--c); font-size:.92rem; }}
.mq-day {{ background:#fff; border:1px solid {b['border']}; border-radius:14px; padding:12px 14px; height:100%; }}
.mq-day .d {{ color:{b['muted']}; font-size:.82rem; }}
.mq-day .v {{ font-size:1.5rem; font-weight:700; }}
.mq-chip {{ display:inline-block; padding:2px 10px; border-radius:999px; color:#fff; font-size:.8rem; font-weight:600; }}
.mq-driver {{ display:flex; align-items:center; gap:10px; margin:4px 0; font-size:.9rem; }}
.mq-driver .bar {{ height:10px; border-radius:5px; }}
.mq-tip {{ background:#fff; border:1px solid {b['border']}; border-radius:12px; padding:8px 14px; margin:5px 0; font-size:.93rem; }}
div[data-testid="stMetric"] {{ background:#fff; border:1px solid {b['border']}; border-radius:12px; padding:10px 14px; }}
</style>
"""


def header_html(tagline: str, by: str) -> str:
    return f"""<div class="mq-header">{logo_svg(46)}
<div><div class="t1">{html.escape(APP_NAME)}</div><div class="t2">{html.escape(tagline)}</div></div>
<a class="pill" href="{COMPANY['website']}" target="_blank">{html.escape(by)}</a></div>
<div class="mq-line"></div>"""


def footer_html(year: int, rights: str) -> str:
    c = COMPANY
    return f"""<div class="mq-footer">&copy; {year} {html.escape(rights)}<br>
<a href="{c['website']}" target="_blank">ibtidaatech.com</a> &middot;
<a href="mailto:{c['email']}">{c['email']}</a> &middot;
<a href="{c['linkedin']}" target="_blank">LinkedIn</a> &middot;
<a href="{c['youtube']}" target="_blank">YouTube</a> &middot;
<a href="{c['instagram']}" target="_blank">Instagram</a> &middot;
<a href="{c['whatsapp']}" target="_blank">WhatsApp</a> &middot;
{html.escape(APP_NAME)} v{APP_VERSION}</div>"""


def sdg_badges(goals, lang: str = "en") -> str:
    out = []
    for g in goals:
        info = SDG[g]
        out.append(f'<a class="mq-sdg" href="{SDG_URL.format(n=g)}" target="_blank">'
                   f'<b style="background:{info["color"]}">{info["label"]}</b>{html.escape(info[lang])}</a>')
    return "".join(out)


def card(title: str, body: str, color: str | None = None) -> str:
    style = f' style="--c:{color}"' if color else ""
    cls = "mq-card mq-sdg-card" if color else "mq-card"
    return f'<div class="{cls}"{style}><h4>{html.escape(title)}</h4><p>{html.escape(body)}</p></div>'


def rtl_css() -> str:
    """Extra CSS when the interface language is Urdu."""
    return """<style>
[data-testid="stMain"] [data-testid="stMarkdownContainer"], [data-testid="stMain"] label,
[data-testid="stMain"] [data-testid="stCaptionContainer"], [data-testid="stSidebar"] label,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] { direction: rtl; text-align: right; }
.mq-footer, .mq-header, .mq-header * { direction: ltr; }
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * { direction: ltr; text-align: right; }
.vega-embed, .vega-embed * { direction: ltr; }
.mq-header div { text-align: left; }
</style>"""
