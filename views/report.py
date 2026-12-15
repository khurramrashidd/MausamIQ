"""City report (PDF), hourly data (CSV) and a shareable PNG card."""

import streamlit as st

from mausamiq import card, i18n, report, ui

t = ui.t
L = ui.lang()
snap = ui.snapshot()
if snap is None:
    st.stop()
ui.hero(t("rp_title"), t("rp_text", place=ui.place_name(snap.city)))
st.caption(t("report_lang", lang=i18n.LANGUAGES[L]))
prof = frozenset(ui.profile())


@st.cache_data(show_spinner=False, ttl=1800, max_entries=32)
def files(city_key: str, stamp: str, lang: str, profile: frozenset, _snap) -> tuple[bytes, bytes, bytes]:
    pdf = report.make_pdf(_snap, lang, set(profile))
    png = card.make_png(report.card_data(_snap, lang, set(profile)), lang)
    return pdf, png, report.hourly_csv(_snap)


try:
    with st.spinner(t("loading")):
        pdf, png, csv = files(snap.city.key, str(snap.now["time"]), L, prof, snap)
except Exception as exc:  # noqa: BLE001 - a file problem must never break the page
    st.error(f"{type(exc).__name__}: {str(exc)[:160]}")
    st.stop()

slug = snap.city.key.replace("custom_", "place_")
c1, c2, c3 = st.columns(3)
c1.download_button(t("make_pdf"), pdf, file_name=f"MausamIQ_{slug}.pdf", mime="application/pdf",
                   icon=":material/picture_as_pdf:", width="stretch", type="primary")
c2.download_button(t("make_csv"), csv, file_name=f"MausamIQ_{slug}_hourly.csv", mime="text/csv",
                   icon=":material/table:", width="stretch")
c3.download_button(t("make_card"), png, file_name=f"MausamIQ_{slug}.png", mime="image/png",
                   icon=":material/share:", width="stretch")
left, right = st.columns([1, 1.2], gap="large")
with left:
    st.markdown(f"#### {t('card_preview')}")
    st.image(png, width="stretch")
with right:
    st.markdown(f"#### {t('share_text')}")
    share = report.share_text(snap, L)
    if ui.rtl():
        ui.tips_block(share.splitlines())
    else:
        st.code(share, language=None, wrap_lines=True)
ui.attribution()
