"""Ask MausamIQ: a chat about this place's air, heat and weather."""

import html

import streamlit as st

from mausamiq import ask, components, llm, ui
from mausamiq.langs import OUTPUT

t = ui.t
L = ui.lang()
snap = ui.snapshot()
if snap is None:
    st.stop()
ui.hero(t("ask_title"), t("ask_text", place=ui.place_name(snap.city)))

key = f"chat_{snap.city.key}"
history: list[dict] = st.session_state.setdefault(key, [])
top = st.columns([2, 1])
with top[1]:
    langs = {k: v["label"] for k, v in OUTPUT.items()}
    if "chat_lang" not in st.session_state:
        st.session_state["chat_lang"] = L
    out_lang = st.selectbox(t("answer_in"), list(langs), key="chat_lang", format_func=langs.get)
with top[0]:
    st.caption(t("suggestions"))
    cols = st.columns(2)
    for i, q in enumerate(("q1", "q2", "q3", "q4")):
        if cols[i % 2].button(t(q), key=f"sugg_{q}", width="stretch"):
            st.session_state["pending_q"] = t(q)

with st.expander(t("speak"), icon=":material/mic:"):
    spoken = components.live_speech(OUTPUT[out_lang]["speech"], {"start": t("speak"), "stop": t("stop"),
                                    "listening": t("listening"), "unsupported": t("unsupported")}, key="ask_speech")
    if spoken:
        st.session_state["pending_q"] = spoken

for i, turn in enumerate(history):
    with st.chat_message(turn["role"], avatar=":material/person:" if turn["role"] == "user" else ":material/air:"):
        d = 'dir="rtl" class="mq-rtl"' if turn.get("lang") == "ur" else 'dir="auto"'
        body = html.escape(turn["content"]).replace("\n", "<br>")
        st.markdown(f"<div {d}>{body}</div>", unsafe_allow_html=True)
        if turn["role"] == "assistant":
            st.caption(t("answer_by", by=llm.PROVIDER_LABELS.get(turn.get("provider", "rules"), turn.get("provider", ""))))
            if i == len(history) - 1:
                code = turn.get("lang", L)
                components.read_aloud(turn["content"], OUTPUT[code]["speech"], t("read_aloud"), t("stop"),
                                      key=f"read_{i}", novoice=t("no_voice", lang=OUTPUT[code]["label"]))

question = st.chat_input(t("ask_ph"), key="chat_q") or st.session_state.pop("pending_q", None)
if question:
    question = question.strip()[: ask.MAX_QUESTION]
    if question and ui.use("ai"):
        history.append({"role": "user", "content": question, "lang": out_lang})
        with st.spinner(t("thinking")):
            text, provider = ask.answer(question, snap, ui.profile(), out_lang, history[:-1],
                                        allow_cloud=ui.allow_cloud_text)
        history.append({"role": "assistant", "content": text, "provider": provider, "lang": out_lang})
        st.rerun()

if history and st.button(t("clear_chat"), icon=":material/delete:"):
    st.session_state[key] = []
    st.rerun()
