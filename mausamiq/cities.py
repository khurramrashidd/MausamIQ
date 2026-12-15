"""Indian city presets: name in English / Hindi / Urdu, state, and centre
coordinates. Any other place works too, by search or by the browser's
location."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class City:
    key: str
    en: str
    hi: str
    ur: str
    state: str
    lat: float
    lon: float

    def name(self, lang: str = "en") -> str:
        return {"hi": self.hi, "ur": self.ur}.get(lang, self.en)


_RAW = [
    ("delhi", "Delhi", "दिल्ली", "دہلی", "Delhi", 28.6139, 77.2090),
    ("mumbai", "Mumbai", "मुंबई", "ممبئی", "Maharashtra", 19.0760, 72.8777),
    ("navi_mumbai", "Navi Mumbai", "नवी मुंबई", "نوی ممبئی", "Maharashtra", 19.0330, 73.0297),
    ("kolkata", "Kolkata", "कोलकाता", "کولکاتا", "West Bengal", 22.5726, 88.3639),
    ("chennai", "Chennai", "चेन्नई", "چنئی", "Tamil Nadu", 13.0827, 80.2707),
    ("bengaluru", "Bengaluru", "बेंगलुरु", "بنگلورو", "Karnataka", 12.9716, 77.5946),
    ("hyderabad", "Hyderabad", "हैदराबाद", "حیدرآباد", "Telangana", 17.3850, 78.4867),
    ("ahmedabad", "Ahmedabad", "अहमदाबाद", "احمد آباد", "Gujarat", 23.0225, 72.5714),
    ("surat", "Surat", "सूरत", "سورت", "Gujarat", 21.1702, 72.8311),
    ("pune", "Pune", "पुणे", "پونے", "Maharashtra", 18.5204, 73.8567),
    ("nagpur", "Nagpur", "नागपुर", "ناگپور", "Maharashtra", 21.1458, 79.0882),
    ("jaipur", "Jaipur", "जयपुर", "جے پور", "Rajasthan", 26.9124, 75.7873),
    ("lucknow", "Lucknow", "लखनऊ", "لکھنؤ", "Uttar Pradesh", 26.8467, 80.9462),
    ("kanpur", "Kanpur", "कानपुर", "کانپور", "Uttar Pradesh", 26.4499, 80.3319),
    ("agra", "Agra", "आगरा", "آگرہ", "Uttar Pradesh", 27.1767, 78.0081),
    ("varanasi", "Varanasi", "वाराणसी", "وارانسی", "Uttar Pradesh", 25.3176, 82.9739),
    ("noida", "Noida", "नोएडा", "نوئیڈا", "Uttar Pradesh", 28.5355, 77.3910),
    ("ghaziabad", "Ghaziabad", "ग़ाज़ियाबाद", "غازی آباد", "Uttar Pradesh", 28.6692, 77.4538),
    ("gurugram", "Gurugram", "गुरुग्राम", "گروگرام", "Haryana", 28.4595, 77.0266),
    ("chandigarh", "Chandigarh", "चंडीगढ़", "چنڈی گڑھ", "Chandigarh", 30.7333, 76.7794),
    ("ludhiana", "Ludhiana", "लुधियाना", "لدھیانہ", "Punjab", 30.9010, 75.8573),
    ("amritsar", "Amritsar", "अमृतसर", "امرتسر", "Punjab", 31.6340, 74.8723),
    ("dehradun", "Dehradun", "देहरादून", "دہرادون", "Uttarakhand", 30.3165, 78.0322),
    ("srinagar", "Srinagar", "श्रीनगर", "سری نگر", "Jammu and Kashmir", 34.0837, 74.7973),
    ("patna", "Patna", "पटना", "پٹنہ", "Bihar", 25.5941, 85.1376),
    ("ranchi", "Ranchi", "रांची", "رانچی", "Jharkhand", 23.3441, 85.3096),
    ("bhopal", "Bhopal", "भोपाल", "بھوپال", "Madhya Pradesh", 23.2599, 77.4126),
    ("indore", "Indore", "इंदौर", "اندور", "Madhya Pradesh", 22.7196, 75.8577),
    ("raipur", "Raipur", "रायपुर", "رائے پور", "Chhattisgarh", 21.2514, 81.6296),
    ("bhubaneswar", "Bhubaneswar", "भुवनेश्वर", "بھونیشور", "Odisha", 20.2961, 85.8245),
    ("guwahati", "Guwahati", "गुवाहाटी", "گوہاٹی", "Assam", 26.1445, 91.7362),
    ("visakhapatnam", "Visakhapatnam", "विशाखापत्तनम", "وشاکھاپٹنم", "Andhra Pradesh", 17.6868, 83.2185),
    ("kochi", "Kochi", "कोच्चि", "کوچی", "Kerala", 9.9312, 76.2673),
    ("thiruvananthapuram", "Thiruvananthapuram", "तिरुवनंतपुरम", "ترواننتا پورم", "Kerala", 8.5241, 76.9366),
    ("coimbatore", "Coimbatore", "कोयंबटूर", "کوئمبٹور", "Tamil Nadu", 11.0168, 76.9558),
]
CITIES: dict[str, City] = {r[0]: City(*r) for r in _RAW}
DEFAULT = "delhi"


def get(key: str | None) -> City:
    return CITIES.get(key or DEFAULT, CITIES[DEFAULT])


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def nearest(lat: float, lon: float) -> tuple[City, float]:
    best = min(CITIES.values(), key=lambda c: distance_km(lat, lon, c.lat, c.lon))
    return best, distance_km(lat, lon, best.lat, best.lon)


def custom(name: str, lat: float, lon: float, state: str = "") -> City:
    """A place that is not in the preset list (from search or GPS)."""
    key = f"custom_{lat:.3f}_{lon:.3f}"
    return City(key, name, name, name, state, round(lat, 4), round(lon, 4))
