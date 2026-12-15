"""Languages MausamIQ understands and answers in: English, Hindi, Urdu, and
Hindi-Urdu written in English letters (Hinglish / Roman Urdu)."""

from __future__ import annotations

import re

OUTPUT = {
    "en": {"label": "English", "name": "English", "speech": "en-IN", "rtl": False},
    "hi": {"label": "हिन्दी · Hindi", "name": "Hindi (Devanagari script)", "speech": "hi-IN", "rtl": False},
    "ur": {"label": "اردو · Urdu", "name": "Urdu (Urdu script)", "speech": "ur-IN", "rtl": True},
    "hinglish": {"label": "Hinglish / Roman Urdu", "name": "Hinglish (Hindi-Urdu written in English letters)",
                 "speech": "en-IN", "rtl": False},
}
UI = {"en": "English", "hi": "हिन्दी", "ur": "اردو"}

_ROMAN_HINDUSTANI = set(["hai", "hain", "tha", "thi", "the", "nahi", "nahin", "nai", "kya", "kyu", "kyun", "kaise", "kaisa", "kab", "kahan", "kaun", "aap", "aapka", "aapki", "apna", "apni", "tum", "tumhara", "tera", "teri", "mera", "meri", "hum", "hamara", "mujhe", "tujhe", "usko", "isko", "unko", "inko", "ko", "se", "ka", "ki", "ke", "mein", "me", "par", "pe", "aur", "ya", "lekin", "bhai", "behen", "yaar", "jaldi", "abhi", "turant", "paise", "paisa", "rupay", "rupaye", "bhejo", "bhej", "karo", "karna", "kar", "diya", "dena", "de", "do", "lo", "lena", "bata", "batao", "bataiye", "bataye", "chahiye", "milega", "milenge", "mil", "gaya", "hoga", "hogi", "ho", "gaya", "raha", "rahe", "rahi", "wala", "wali", "wale", "sirf", "bas", "acha", "accha", "theek", "thik", "shukriya", "meharbani", "janab", "jaldi", "warna", "nahi_to", "sakte", "sakta", "sakti"])


def valid(code: str | None) -> str:
    return code if code in OUTPUT else "en"


def name(code: str | None) -> str:
    return OUTPUT[valid(code)]["name"]


def detect(text: str) -> str:
    """'hi' for Devanagari, 'ur' for Urdu/Arabic script, 'hinglish' for Roman
    Hindi-Urdu, else 'en'."""
    letters = [ch for ch in text or "" if ch.isalpha()]
    if not letters:
        return "en"
    deva = sum(1 for ch in letters if "ऀ" <= ch <= "ॿ")
    arab = sum(1 for ch in letters if "؀" <= ch <= "ۿ" or "ݐ" <= ch <= "ݿ" or "ﭐ" <= ch <= "﻿")
    if deva / len(letters) >= 0.3 and deva >= arab:
        return "hi"
    if arab / len(letters) >= 0.3:
        return "ur"
    words = re.findall(r"[a-z]+", (text or "").lower())
    if words and sum(1 for w in words if w in _ROMAN_HINDUSTANI) / len(words) >= 0.15:
        return "hinglish"
    return "en"


def script_ok(text: str, code: str) -> bool:
    """Is `text` written in the script `code` needs?"""
    letters = [ch for ch in text or "" if ch.isalpha()]
    if not letters:
        return False
    if code == "hi":
        return sum(1 for ch in letters if "ऀ" <= ch <= "ॿ") / len(letters) >= 0.4
    if code == "ur":
        return sum(1 for ch in letters if "؀" <= ch <= "ۿ" or "ﭐ" <= ch <= "﻿") / len(letters) >= 0.4
    return sum(1 for ch in letters if ord(ch) < 0x0250) / len(letters) >= 0.6
