"""Three tiny browser components (Streamlit components v2, no extra packages):

- live speech recognition for questions (Chrome / Edge only; uses the browser's speech service)
- read aloud (speechSynthesis; works in all modern browsers, free and offline)
- my location (navigator.geolocation; the browser asks the visitor first, and the
  position is used only to fetch that place's data, never stored)

Text is passed as data and used only through textContent / speech APIs,
never inserted as HTML."""

from __future__ import annotations

import streamlit as st

_CSS = """
.mq-btn { font: inherit; font-size: .875rem; padding: .5rem .9rem; border-radius: .5rem; cursor: pointer;
  width: 100%; min-height: 2.5rem; border: 1px solid var(--st-border-color, #d5dae3);
  background: var(--st-background-color, #ffffff); color: var(--st-text-color, #14231f); }
.mq-btn:hover { border-color: var(--st-primary-color, #0f4784); }
.mq-btn.on { background: #e5487b; color: #fff; border-color: #e5487b; }
.mq-btn:disabled { opacity: .55; cursor: not-allowed; }
.mq-live { margin-top: .5rem; font-size: .9rem; color: var(--st-text-color, #14231f); min-height: 1.2rem; }
"""

_SPEECH_JS = """
export default function(component) {
  const { data, setTriggerValue, parentElement } = component;
  parentElement.querySelectorAll('div.mq-speech').forEach(e => e.remove());
  const d = data || {};
  const root = document.createElement('div');
  root.className = 'mq-speech';
  const btn = document.createElement('button');
  btn.type = 'button'; btn.className = 'mq-btn'; btn.textContent = d.start || 'Start';
  const out = document.createElement('div'); out.className = 'mq-live';
  root.append(btn, out); parentElement.appendChild(root);
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { btn.disabled = true; out.textContent = d.unsupported || 'Not supported in this browser.'; return () => root.remove(); }
  let rec = null; let finalText = '';
  btn.onclick = () => {
    if (rec) { rec.stop(); return; }
    rec = new SR(); rec.lang = d.lang || 'en-IN'; rec.interimResults = true; rec.continuous = true;
    finalText = '';
    rec.onresult = (e) => {
      let interim = '';
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const r = e.results[i];
        if (r.isFinal) { finalText += r[0].transcript + ' '; } else { interim += r[0].transcript; }
      }
      out.textContent = (finalText + interim).trim();
    };
    rec.onerror = (e) => { out.textContent = (d.error || 'Error:') + ' ' + e.error; };
    rec.onend = () => {
      btn.textContent = d.start || 'Start'; btn.classList.remove('on');
      const t = (finalText.trim() || '').slice(0, 600); rec = null;
      if (t) { setTriggerValue('transcript', t); }
    };
    rec.start(); btn.textContent = d.stop || 'Stop'; btn.classList.add('on'); out.textContent = d.listening || '...';
  };
  return () => { if (rec) { try { rec.abort(); } catch (e) {} } root.remove(); };
}
"""

_SPEAK_JS = """
export default function(component) {
  const { data, parentElement } = component;
  parentElement.querySelectorAll('button.mq-btn').forEach(e => e.remove());
  const d = data || {};
  const btn = document.createElement('button');
  btn.type = 'button'; btn.className = 'mq-btn'; btn.textContent = d.label || 'Read aloud';
  parentElement.appendChild(btn);
  btn.onclick = () => {
    if (!('speechSynthesis' in window)) { btn.textContent = d.unsupported || 'Not supported'; btn.disabled = true; return; }
    const synth = window.speechSynthesis;
    if (synth.speaking) { synth.cancel(); btn.textContent = d.label || 'Read aloud'; return; }
    const u = new SpeechSynthesisUtterance(String(d.text || ''));
    u.lang = d.lang || 'en-IN'; u.rate = 0.95;
    const prefix = u.lang.slice(0, 2).toLowerCase();
    const voices = synth.getVoices();
    const voice = voices.find(v => (v.lang || '').toLowerCase().startsWith(prefix));
    if (voice) { u.voice = voice; }
    else if (voices.length && prefix !== 'en' && d.novoice) {
      btn.textContent = d.novoice; setTimeout(() => { btn.textContent = d.label || 'Read aloud'; }, 3500); return;
    }
    u.onend = () => { btn.textContent = d.label || 'Read aloud'; };
    btn.textContent = d.stop || 'Stop';
    synth.speak(u);
  };
  return () => btn.remove();
}
"""

_GEO_JS = """
export default function(component) {
  const { data, setTriggerValue, parentElement } = component;
  parentElement.querySelectorAll('div.mq-geo').forEach(e => e.remove());
  const d = data || {};
  const root = document.createElement('div'); root.className = 'mq-geo';
  const btn = document.createElement('button');
  btn.type = 'button'; btn.className = 'mq-btn'; btn.textContent = d.label || 'Use my location';
  const out = document.createElement('div'); out.className = 'mq-live';
  root.append(btn, out); parentElement.appendChild(root);
  btn.onclick = () => {
    if (!('geolocation' in navigator)) { out.textContent = d.unsupported || 'Not supported'; return; }
    btn.disabled = true; out.textContent = d.finding || '...';
    navigator.geolocation.getCurrentPosition((pos) => {
      btn.disabled = false; out.textContent = '';
      setTriggerValue('position', {lat: pos.coords.latitude, lon: pos.coords.longitude,
                                   accuracy: Math.round(pos.coords.accuracy || 0)});
    }, (err) => {
      btn.disabled = false;
      out.textContent = (err && err.code === 1) ? (d.denied || 'Permission denied') : (d.failed || 'Could not get location');
    }, {enableHighAccuracy: false, timeout: 15000, maximumAge: 600000});
  };
  return () => root.remove();
}
"""

try:
    _geo = st.components.v2.component("mausamiq.my_location", css=_CSS, js=_GEO_JS)
except Exception:  # noqa: BLE001
    _geo = None

try:
    _speech = st.components.v2.component("mausamiq.live_speech", css=_CSS, js=_SPEECH_JS)
    _speak = st.components.v2.component("mausamiq.read_aloud", css=_CSS, js=_SPEAK_JS)
except Exception:  # noqa: BLE001 - very old Streamlit without components v2
    _speech = _speak = None


def live_speech(lang: str, labels: dict, key: str = "live_speech") -> str | None:
    """Returns the final transcript once, right after the user stops speaking."""
    if _speech is None:
        st.caption(labels.get("unsupported", ""))
        return None
    result = _speech(data={"lang": lang, **labels}, key=key, on_transcript_change=lambda: None)
    return getattr(result, "transcript", None) if result is not None else None


def read_aloud(text: str, lang: str, label: str, stop: str, key: str, novoice: str = "") -> None:
    if _speak is None or not text:
        return
    _speak(data={"text": text[:4000], "lang": lang, "label": label, "stop": stop, "novoice": novoice}, key=key)


def my_location(labels: dict, key: str = "my_location") -> dict | None:
    """Returns {lat, lon, accuracy} once, right after the browser shares the position."""
    if _geo is None:
        return None
    result = _geo(data=labels, key=key, on_position_change=lambda: None)
    pos = getattr(result, "position", None) if result is not None else None
    if isinstance(pos, dict) and "lat" in pos and "lon" in pos:
        try:
            lat, lon = float(pos["lat"]), float(pos["lon"])
        except (TypeError, ValueError):
            return None
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            return {"lat": lat, "lon": lon, "accuracy": pos.get("accuracy")}
    return None
