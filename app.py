# -*- coding: utf-8 -*-
"""
تسيير الخارطة الميلادية بالتنجيم العربي القديم - تطوير استرو رادار
ملف بايثون واحد متكامل للعمل على منصة Streamlit باستخدام مكتبة swisseph (pyswisseph)

المتطلبات للتشغيل مع تحميل كافة دول ومدن العالم:
    pip install streamlit pyswisseph pandas geonamescache timezonefinder

التشغيل:
    streamlit run astro_radar_tasyir.py
"""

import datetime
import html
import math
from typing import Dict, List, Optional, Tuple

import pandas as pd
import streamlit as st
import swisseph as swe
import os
import uuid
# ==================== 1. Security (Fixed) ====================
KEY_FILE = "license.key"

def get_machine_id():
    return hex(uuid.getnode())

def generate_password(mid):
    # مطابقة تامة لمنطق أداة فك الحماية الثابتة
    digits = ''.join(filter(str.isdigit, mid))
    if not digits: 
        try:
            digits = str(int(mid, 16))
        except:
            return "Error"
    num = int(digits)
    result = round(abs(num / 2 * 3.14))
    return str(result)[:6]

if 'authenticated' not in st.session_state:
    st.session_state['authenticated'] = os.path.exists(KEY_FILE)

if not st.session_state['authenticated']:
    st.set_page_config(page_title="Security", layout="centered")
    st.title("Security Activation - Ask the programmer for your password")
    st.warning("Send your Machine ID to programmer email : mulham81ahmed@gmail.com ")

    mid = get_machine_id()
    st.info(f"Machine ID: {mid}")
    pwd = st.text_input("Enter Activation Key:", type="password")
    
    if st.button("Activate"):
        if pwd == generate_password(mid):
            with open(KEY_FILE, "w") as f: 
                f.write(pwd)
            st.session_state['authenticated'] = True
            st.rerun()
        else:
            st.error("Invalid Activation Key.")
            
    st.stop()
try:
    import geonamescache  # لتحميل كافة دول العالم (~250 دولة) وكافة المدن (~26,000+ مدينة) مرتبة بالسكان
except ImportError:
    geonamescache = None

try:
    import zoneinfo
except Exception:
    zoneinfo = None

try:
    from timezonefinder import TimezoneFinder

    _TF = TimezoneFinder()
except Exception:
    _TF = None

# ==============================================================================
# 1. إعدادات الصفحة والتصميم الاحترافي العربي (RTL)
# ==============================================================================
st.set_page_config(
    page_title="تسيير الخارطة الميلادية بالتنجيم العربي القديم - تطوير استرو رادار",
    page_icon="☉",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&display=swap');
    html, body, [class*="css"] {
        direction: rtl;
        text-align: right;
        font-family: 'IBM Plex Sans Arabic', sans-serif;
        background-color: #f8fafc;
        color: #0f172a;
    }
    .stSelectbox, .stTextInput, .stDateInput, .stTimeInput, .stRadio, .stNumberInput {
        direction: rtl;
        text-align: right;
    }
    .astro-banner {
        background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
        color: #ffffff;
        padding: 20px 24px;
        border-radius: 12px;
        margin-bottom: 20px;
        border: 1px solid #1e293b;
    }
    .astro-banner h1 {
        font-family: 'Amiri', serif;
        color: #ffffff;
        margin: 0;
        font-size: 28px;
    }
    .astro-banner p {
        color: #cbd5e1;
        margin: 6px 0 0 0;
        font-size: 13px;
    }
    div[data-testid="stMetric"] {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 12px 16px;
    }
    @media print {
        section[data-testid="stSidebar"], .stButton, .stDownloadButton {
            display: none !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==============================================================================
# 2. قاعدة بيانات الدول والمدن الشاملة (تحميل كافة الدول والمدن مرتبة حسب السكان)
# ==============================================================================
ARABIC_COUNTRY_NAMES: Dict[str, str] = {
    "SA": "المملكة العربية السعودية", "EG": "مصر", "AE": "الإمارات العربية المتحدة",
    "IQ": "العراق", "SY": "سوريا", "JO": "الأردن", "LB": "لبنان", "PS": "فلسطين",
    "KW": "الكويت", "QA": "قطر", "BH": "البحرين", "OM": "سلطنة عُمان",
    "YE": "اليمن", "MA": "المغرب", "DZ": "الجزائر", "TN": "تونس",
    "LY": "ليبيا", "SD": "السودان", "MR": "موريتانيا", "SO": "الصومال",
    "DJ": "جيبوتي", "KM": "جزر القمر", "TR": "تركيا", "IR": "إيران",
    "GB": "المملكة المتحدة", "US": "الولايات المتحدة الأمريكية", "FR": "فرنسا",
    "DE": "ألمانيا", "IT": "إيطاليا", "ES": "إسبانيا", "CA": "كندا",
    "AU": "أستراليا", "RU": "روسيا", "CN": "الصين", "JP": "اليابان",
    "IN": "الهند", "PK": "باكستان", "ID": "إندونيسيا", "MY": "ماليزيا",
    "BR": "البرازيل", "AR": "الأرجنتين", "MX": "المكسيك", "ZA": "جنوب أفريقيا",
    "NG": "نيجيريا", "KE": "كينيا", "ET": "إثيوبيا", "NL": "هولندا",
    "BE": "بلجيكا", "CH": "سويسرا", "AT": "النمسا", "SE": "السويد",
    "NO": "النرويج", "DK": "الدنمارك", "FI": "فنلندا", "PL": "بولندا",
    "GR": "اليونان", "PT": "البرتغال", "IE": "أيرلندا", "KR": "كوريا الجنوبية",
    "TH": "تايلاند", "VN": "فيتنام", "PH": "الفلبين", "BD": "بنغلاديش",
    "AF": "أفغانستان", "UZ": "أوزبكستان", "KZ": "كازاخستان", "AZ": "أذربيجان",
    "NZ": "نيوزيلندا", "SG": "سنغافورة", "CU": "كوبا",
    "CO": "كولومبيا", "CL": "تشيلي", "PE": "بيرو", "VE": "فنزويلا",
}

FALLBACK_COUNTRIES_CITIES: Dict[str, Dict] = {
    "SA": {"name": "المملكة العربية السعودية", "utc": 3.0, "cities": [
        {"name": "الرياض", "lat": 24.7136, "lon": 46.6753, "pop": 7676654, "tz": "Asia/Riyadh"},
        {"name": "جدة", "lat": 21.4858, "lon": 39.1925, "pop": 4697000, "tz": "Asia/Riyadh"},
        {"name": "مكة المكرمة", "lat": 21.3891, "lon": 39.8579, "pop": 2427924, "tz": "Asia/Riyadh"},
        {"name": "المدينة المنورة", "lat": 24.5247, "lon": 39.5692, "pop": 1512000, "tz": "Asia/Riyadh"},
        {"name": "الدمام", "lat": 26.4207, "lon": 50.0888, "pop": 1252523, "tz": "Asia/Riyadh"},
    ]},
    "EG": {"name": "مصر", "utc": 2.0, "cities": [
        {"name": "القاهرة", "lat": 30.0444, "lon": 31.2357, "pop": 10107125, "tz": "Africa/Cairo"},
        {"name": "الإسكندرية", "lat": 31.2001, "lon": 29.9187, "pop": 5480000, "tz": "Africa/Cairo"},
        {"name": "الجيزة", "lat": 30.0131, "lon": 31.2089, "pop": 4367343, "tz": "Africa/Cairo"},
    ]},
    "AE": {"name": "الإمارات العربية المتحدة", "utc": 4.0, "cities": [
        {"name": "دبي", "lat": 25.2048, "lon": 55.2708, "pop": 3564931, "tz": "Asia/Dubai"},
        {"name": "أبوظبي", "lat": 24.4539, "lon": 54.3773, "pop": 1540000, "tz": "Asia/Dubai"},
        {"name": "الشارقة", "lat": 25.3463, "lon": 55.4209, "pop": 1405843, "tz": "Asia/Dubai"},
    ]},
    "SY": {"name": "سوريا", "utc": 3.0, "cities": [
        {"name": "دمشق", "lat": 33.5138, "lon": 36.2765, "pop": 2584771, "tz": "Asia/Damascus"},
        {"name": "حلب", "lat": 36.2021, "lon": 37.1343, "pop": 2222000, "tz": "Asia/Damascus"},
        {"name": "حمص", "lat": 34.7324, "lon": 36.7137, "pop": 1033096, "tz": "Asia/Damascus"},
        {"name": "حماة", "lat": 35.1318, "lon": 36.7578, "pop": 854000, "tz": "Asia/Damascus"},
        {"name": "اللاذقية", "lat": 35.5317, "lon": 35.7901, "pop": 650558, "tz": "Asia/Damascus"},
    ]},
}


def _estimate_utc_offset(
    lat: float,
    lon: float,
    birth_date: Optional[datetime.date] = None,
    tz_hint: str = "",
) -> float:
    if zoneinfo is not None:
        tz_name = tz_hint.strip() if tz_hint else ""
        if not tz_name and _TF is not None:
            try:
                tz_name = _TF.timezone_at(lat=lat, lng=lon) or ""
            except Exception:
                tz_name = ""
        if tz_name:
            try:
                tz = zoneinfo.ZoneInfo(tz_name)
                ref_dt = (
                    datetime.datetime(birth_date.year, birth_date.month, birth_date.day, 12, 0, tzinfo=tz)
                    if birth_date is not None
                    else datetime.datetime.now(tz)
                )
                off = ref_dt.utcoffset()
                if off is not None:
                    return round((off.total_seconds() / 3600.0) * 2) / 2.0
            except Exception:
                pass
    return round((lon / 15.0) * 2) / 2.0


@st.cache_data(show_spinner=False)
def load_all_world_countries_and_cities() -> Tuple[List[Dict], Dict[str, List[Dict]]]:
    """تحميل كافة دول العالم وكافة المدن مرتبة تنازلياً حسب التعداد السكاني."""
    if geonamescache is not None:
        try:
            gc = geonamescache.GeonamesCache(min_city_population=500)
        except TypeError:
            gc = geonamescache.GeonamesCache()
        raw_countries = gc.get_countries()
        raw_cities = gc.get_cities()

        cities_by_country: Dict[str, List[Dict]] = {}
        for _cid, c in raw_cities.items():
            cc = str(c.get("countrycode", "")).upper()
            cname = str(c.get("name", "")).strip()
            if not cc or not cname:
                continue
            cities_by_country.setdefault(cc, []).append(
                {
                    "name": cname,
                    "lat": float(c.get("latitude") or 0.0),
                    "lon": float(c.get("longitude") or 0.0),
                    "pop": int(c.get("population") or 0),
                    "tz": str(c.get("timezone") or ""),
                }
            )

        for _cc, clist in cities_by_country.items():
            clist.sort(key=lambda x: x["pop"], reverse=True)

        arab_set = {
            "SA", "EG", "AE", "IQ", "SY", "JO", "LB", "PS", "KW", "QA",
            "BH", "OM", "YE", "MA", "DZ", "TN", "LY", "SD", "MR", "SO", "DJ", "KM",
        }
        countries_list = []
        for cc, info in raw_countries.items():
            cc_up = str(cc).upper()
            en_name = str(info.get("name", cc_up))
            ar_name = ARABIC_COUNTRY_NAMES.get(cc_up, en_name)
            if not cities_by_country.get(cc_up):
                # ضمان عدم استثناء أي دولة حتى الجزر والدول الصغرى
                capital = str(info.get("capital", "") or en_name)
                cities_by_country[cc_up] = [
                    {"name": capital, "lat": 0.0, "lon": 0.0, "pop": int(info.get("population") or 1000), "tz": ""}
                ]
            countries_list.append(
                {
                    "code": cc_up,
                    "name_ar": ar_name,
                    "name_en": en_name,
                    "is_arab": cc_up in arab_set,
                    "city_count": len(cities_by_country[cc_up]),
                }
            )

        countries_list.sort(key=lambda x: (0 if x["is_arab"] else 1, x["name_ar"]))
        return countries_list, cities_by_country

    # Fallback إذا لم يتم تثبيت geonamescache
    countries_list = []
    cities_by_country = {}
    for cc, data in FALLBACK_COUNTRIES_CITIES.items():
        countries_list.append(
            {
                "code": cc,
                "name_ar": data["name"],
                "name_en": cc,
                "is_arab": True,
                "city_count": len(data["cities"]),
            }
        )
        cities_by_country[cc] = sorted(data["cities"], key=lambda x: x["pop"], reverse=True)
    return countries_list, cities_by_country


# ==============================================================================
# 3. الثوابت الفلكية العربية القديمة (البروج، الكواكب، الحدود المصرية، السنين)
# ==============================================================================
PLANETS_SWE = {
    "Sun": (swe.SUN, "الشمس", "☉", True, False, 19, 69.5, 120),
    "Moon": (swe.MOON, "القمر", "☽", True, False, 25, 66.5, 108),
    "Mercury": (swe.MERCURY, "عطارد", "☿", False, False, 20, 48.0, 76),
    "Venus": (swe.VENUS, "الزهرة", "♀", True, False, 8, 45.0, 82),
    "Mars": (swe.MARS, "المريخ", "♂", False, True, 15, 40.5, 66),
    "Jupiter": (swe.JUPITER, "المشتري", "♃", True, False, 12, 45.5, 79),
    "Saturn": (swe.SATURN, "زحل", "♄", False, True, 30, 43.5, 57),
}

ZODIAC_SIGNS = [
    ("الحمل", "♈", "Mars", "Sun", "Sun", "Jupiter", "Saturn", [(6, "Jupiter"), (12, "Venus"), (20, "Mercury"), (25, "Mars"), (30, "Saturn")], ("Mars", "Sun", "Venus")),
    ("الثور", "♉", "Venus", "Moon", "Venus", "Moon", "Mars", [(8, "Venus"), (14, "Mercury"), (22, "Jupiter"), (27, "Saturn"), (30, "Mars")], ("Mercury", "Moon", "Saturn")),
    ("الجوزاء", "♊", "Mercury", None, "Saturn", "Mercury", "Jupiter", [(6, "Mercury"), (12, "Jupiter"), (17, "Venus"), (24, "Mars"), (30, "Saturn")], ("Jupiter", "Mars", "Sun")),
    ("السرطان", "♋", "Moon", "Jupiter", "Venus", "Mars", "Moon", [(7, "Mars"), (13, "Venus"), (19, "Mercury"), (26, "Jupiter"), (30, "Saturn")], ("Venus", "Mercury", "Moon")),
    ("الأسد", "♌", "Sun", None, "Sun", "Jupiter", "Saturn", [(6, "Jupiter"), (11, "Venus"), (18, "Saturn"), (24, "Mercury"), (30, "Mars")], ("Saturn", "Jupiter", "Mars")),
    ("العذراء", "♍", "Mercury", "Mercury", "Venus", "Moon", "Mars", [(7, "Mercury"), (17, "Venus"), (21, "Jupiter"), (28, "Mars"), (30, "Saturn")], ("Sun", "Venus", "Mercury")),
    ("الميزان", "♎", "Venus", "Saturn", "Saturn", "Mercury", "Jupiter", [(6, "Saturn"), (14, "Mercury"), (21, "Jupiter"), (28, "Venus"), (30, "Mars")], ("Moon", "Saturn", "Jupiter")),
    ("العقرب", "♏", "Mars", None, "Venus", "Mars", "Moon", [(7, "Mars"), (11, "Venus"), (19, "Mercury"), (24, "Jupiter"), (30, "Saturn")], ("Mars", "Sun", "Venus")),
    ("القوس", "♐", "Jupiter", None, "Sun", "Jupiter", "Saturn", [(12, "Jupiter"), (17, "Venus"), (21, "Mercury"), (26, "Saturn"), (30, "Mars")], ("Mercury", "Moon", "Saturn")),
    ("الجدي", "♑", "Saturn", "Mars", "Venus", "Moon", "Mars", [(7, "Mercury"), (14, "Jupiter"), (22, "Venus"), (26, "Saturn"), (30, "Mars")], ("Jupiter", "Mars", "Sun")),
    ("الدلو", "♒", "Saturn", None, "Saturn", "Mercury", "Jupiter", [(7, "Mercury"), (13, "Venus"), (20, "Jupiter"), (25, "Mars"), (30, "Saturn")], ("Venus", "Mercury", "Moon")),
    ("الحوت", "♓", "Jupiter", "Venus", "Venus", "Mars", "Moon", [(12, "Venus"), (16, "Jupiter"), (19, "Mercury"), (28, "Mars"), (30, "Saturn")], ("Saturn", "Jupiter", "Mars")),
]

HOUSE_TITLES = {
    1: "البيت الأول (الطالع)",
    2: "البيت الثاني (المال)",
    3: "البيت الثالث (الإخوة)",
    4: "البيت الرابع (الآباء والعقار)",
    5: "البيت الخامس (الأبناء)",
    6: "البيت السادس (الصحة والمرض)",
    7: "البيت السابع (الزواج)",
    8: "البيت الثامن (المواريث والأزمات)",
    9: "البيت التاسع (السفر والعلم)",
    10: "البيت العاشر (العمل والسلطان)",
    11: "البيت الحادي عشر (الرجاء والأصدقاء)",
    12: "البيت الثاني عشر (الأعداء الخفيون)",
}


def norm_deg(deg: float) -> float:
    return deg % 360.0


def format_deg_min(lon: float) -> str:
    lon = norm_deg(lon)
    sign_idx = int(lon // 30) % 12
    deg_in = lon % 30.0
    d = int(deg_in)
    m = int(round((deg_in - d) * 60))
    if m == 60:
        d += 1
        m = 0
    return f"{d:02d}° {m:02d}' {ZODIAC_SIGNS[sign_idx][0]}"


def whole_sign_house(point_lon: float, asc_lon: float) -> int:
    asc_s = int(norm_deg(asc_lon) // 30) % 12
    pt_s = int(norm_deg(point_lon) // 30) % 12
    return ((pt_s - asc_s) % 12) + 1


def get_term_ruler(lon: float) -> str:
    sign_idx = int(norm_deg(lon) // 30) % 12
    deg = norm_deg(lon) % 30.0
    for end_deg, ruler in ZODIAC_SIGNS[sign_idx][7]:
        if deg < end_deg:
            return ruler
    return ZODIAC_SIGNS[sign_idx][7][-1][1]


def get_face_ruler(lon: float) -> str:
    sign_idx = int(norm_deg(lon) // 30) % 12
    deg = norm_deg(lon) % 30.0
    face_idx = min(2, int(deg // 10))
    return ZODIAC_SIGNS[sign_idx][8][face_idx]


def dignity_breakdown_at_lon(lon: float, is_diurnal: bool) -> Dict[str, Tuple[int, List[str]]]:
    sign_idx = int(norm_deg(lon) // 30) % 12
    sign = ZODIAC_SIGNS[sign_idx]
    scores: Dict[str, int] = {pid: 0 for pid in PLANETS_SWE}
    labels: Dict[str, List[str]] = {pid: [] for pid in PLANETS_SWE}

    dom = sign[2]
    scores[dom] += 5
    labels[dom].append("بيت")

    if sign[3]:
        ex = sign[3]
        scores[ex] += 4
        labels[ex].append("شرف")

    trip = sign[4] if is_diurnal else sign[5]
    scores[trip] += 3
    labels[trip].append("مثلثة")

    term = get_term_ruler(lon)
    scores[term] += 2
    labels[term].append("حد")

    face = get_face_ruler(lon)
    scores[face] += 1
    labels[face].append("وجه")

    return {pid: (scores[pid], labels[pid]) for pid in PLANETS_SWE}


def angular_dist(a: float, b: float) -> float:
    d = abs(norm_deg(a) - norm_deg(b))
    return 360.0 - d if d > 180.0 else d


def detect_aspect(lon1: float, lon2: float, max_orb: float = 6.0) -> Optional[Tuple[str, float, bool, bool]]:
    dist = angular_dist(lon1, lon2)
    aspects = [
        (0.0, "اقتران", False, False),
        (60.0, "تسديس", False, True),
        (90.0, "تربيع", True, False),
        (120.0, "تثليث", False, True),
        (180.0, "مقابلة", True, False),
    ]
    for target, name, is_hard, is_soft in aspects:
        orb = abs(dist - target)
        if orb <= max_orb:
            return (name, orb, is_hard, is_soft)
    return None


def essential_dignity(planet_id: str, lon: float, is_diurnal: bool) -> Tuple[int, List[str]]:
    sign_idx = int(norm_deg(lon) // 30) % 12
    opp_idx = (sign_idx + 6) % 12
    sign = ZODIAC_SIGNS[sign_idx]
    opp_sign = ZODIAC_SIGNS[opp_idx]
    score = 0
    labels = []
    if sign[2] == planet_id:
        score += 5
        labels.append("بيت")
    if sign[3] == planet_id:
        score += 4
        labels.append("شرف")
    trip = sign[4] if is_diurnal else sign[5]
    if trip == planet_id or sign[6] == planet_id:
        score += 3
        labels.append("مثلثة")
    if get_term_ruler(lon) == planet_id:
        score += 2
        labels.append("حد")
    if get_face_ruler(lon) == planet_id:
        score += 1
        labels.append("وجه")
    if opp_sign[2] == planet_id:
        score -= 5
        labels.append("وبال")
    if opp_sign[3] == planet_id:
        score -= 4
        labels.append("هبوط")
    if not labels:
        labels.append("غريب")
    return score, labels


# ==============================================================================
# 4. حساب أوقات الشروق والزوال والغروب والفجر عبر swisseph.rise_trans
# ==============================================================================
def resolve_birth_jd_ut(
    birth_date: datetime.date,
    lat: float,
    lon: float,
    utc_offset: float,
    time_mode: str,
    approx_period: str,
    exact_time: datetime.time,
) -> Tuple[float, str]:
    if time_mode == "ساعة ميلاد دقيقة (ساعة ودقيقة)":
        local_dt = datetime.datetime.combine(birth_date, exact_time)
        utc_dt = local_dt - datetime.timedelta(hours=utc_offset)
        ut_hour = utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0
        jd_ut = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, ut_hour)
        return jd_ut, f"{exact_time.strftime('%H:%M')} (دقيق)"

    local_midnight_utc = datetime.datetime(birth_date.year, birth_date.month, birth_date.day) - datetime.timedelta(
        hours=utc_offset
    )
    jd_start = swe.julday(
        local_midnight_utc.year,
        local_midnight_utc.month,
        local_midnight_utc.day,
        local_midnight_utc.hour + local_midnight_utc.minute / 60.0,
    )
    geopos = (lon, lat, 0.0)

    def _calc_event(flag: int, jd_ref: float, fallback_offset_h: float) -> float:
        for ephe_flag in (swe.FLG_SWIEPH, swe.FLG_MOSEPH):
            try:
                res_flag, tret = swe.rise_trans(jd_ref, swe.SUN, flag, geopos, 0.0, 0.0, ephe_flag)
                if res_flag >= 0 and tret:
                    return float(tret[0])
            except Exception:
                continue
        return jd_ref + fallback_offset_h / 24.0

    disc_center = getattr(swe, "BIT_DISC_CENTER", 256)
    mtransit_flag = getattr(swe, "CALC_MTRANSIT", getattr(swe, "CALC_MTRANS", 4))
    jd_sunrise = _calc_event(swe.CALC_RISE | disc_center, jd_start, 6.0)
    jd_noon = _calc_event(mtransit_flag, jd_start, 12.0)
    jd_sunset = _calc_event(swe.CALC_SET | disc_center, jd_start, 18.0)
    jd_dawn = jd_sunrise - (1.25 / 24.0)
    jd_next_dawn = jd_dawn + 1.0

    if approx_period == "فترة صباحية: بعد شروق الشمس إلى قبل الظهر":
        jd_mid = (jd_sunrise + jd_noon) / 2.0
    elif approx_period == "فترة الظهيرة والعصر: من بعد الظهر حتى الغروب":
        jd_mid = (jd_noon + jd_sunset) / 2.0
    elif approx_period == "فترة المساء والليل: من بعد غروب الشمس حتى الفجر":
        jd_mid = (jd_sunset + jd_next_dawn) / 2.0
    else:
        jd_mid = (jd_dawn + jd_sunrise) / 2.0

    _, _, _, ut_h = swe.revjul(jd_mid)
    local_h = (ut_h + utc_offset) % 24.0
    hh = int(local_h)
    mm = int(round((local_h - hh) * 60)) % 60
    return jd_mid, f"وسط الفترة التقريبية ≈ {hh:02d}:{mm:02d}"


# ==============================================================================
# 5. حساب الخارطة الميلادية (Whole Sign) ورسمة دائرة البروج SVG
# ==============================================================================
def compute_natal_chart(
    name: str,
    city_name: str,
    country_name: str,
    birth_date: datetime.date,
    lat: float,
    lon: float,
    utc_offset: float,
    time_mode: str,
    approx_period: str,
    exact_time: datetime.time,
) -> Dict:
    swe.set_ephe_path("")
    safe_lat = max(-89.0, min(89.0, float(lat)))
    safe_lon = float(lon)
    jd_ut, time_display = resolve_birth_jd_ut(
        birth_date, safe_lat, safe_lon, utc_offset, time_mode, approx_period, exact_time
    )

    _cusps, ascmc = swe.houses(jd_ut, safe_lat, safe_lon, b"W")
    asc = norm_deg(ascmc[0])
    mc = norm_deg(ascmc[1])
    dsc = norm_deg(asc + 180.0)
    ic = norm_deg(mc + 180.0)

    planets = {}
    for pid, (swe_id, name_ar, sym, is_ben, is_mal, ym, ymid, yg) in PLANETS_SWE.items():
        xx = None
        for ephe_flag in (swe.FLG_SWIEPH | swe.FLG_SPEED, swe.FLG_MOSEPH | swe.FLG_SPEED):
            try:
                xx, _ = swe.calc_ut(jd_ut, swe_id, ephe_flag)
                break
            except Exception:
                continue
        if xx is None:
            xx, _ = swe.calc_ut(jd_ut, swe_id, swe.FLG_MOSEPH | swe.FLG_SPEED)
        p_lon = norm_deg(xx[0])
        speed = xx[3]
        planets[pid] = {
            "id": pid,
            "name_ar": name_ar,
            "symbol": sym,
            "lon": p_lon,
            "formatted": format_deg_min(p_lon),
            "house": whole_sign_house(p_lon, asc),
            "speed": speed,
            "retro": speed < 0,
            "is_ben": is_ben,
            "is_mal": is_mal,
        }

    sun_house = planets["Sun"]["house"]
    is_diurnal = 7 <= sun_house <= 12

    sun_lon = planets["Sun"]["lon"]
    moon_lon = planets["Moon"]["lon"]
    ven_lon = planets["Venus"]["lon"]
    mar_lon = planets["Mars"]["lon"]
    jup_lon = planets["Jupiter"]["lon"]
    sat_lon = planets["Saturn"]["lon"]

    fortune_lon = norm_deg(asc + moon_lon - sun_lon) if is_diurnal else norm_deg(asc + sun_lon - moon_lon)

    lots = {
        "سهم السعادة": {"lon": fortune_lon, "house": whole_sign_house(fortune_lon, asc), "formatted": format_deg_min(fortune_lon), "formula": "الطالع + القمر - الشمس" if is_diurnal else "الطالع + الشمس - القمر"},
        "سهم الطالع": {"lon": asc, "house": 1, "formatted": format_deg_min(asc), "formula": "درجة الطالع الأصلية"},
        "سهم العاشر": {"lon": mc, "house": whole_sign_house(mc, asc), "formatted": format_deg_min(mc), "formula": "درجة وسط السماء (العاشر)"},
        "سهم السابع": {"lon": dsc, "house": 7, "formatted": format_deg_min(dsc), "formula": "درجة الطالع + 180°"},
        "سهم الرابع": {"lon": ic, "house": whole_sign_house(ic, asc), "formatted": format_deg_min(ic), "formula": "درجة وسط السماء + 180°"},
    }

    extra_lots = {
        "marriage": norm_deg(asc + ven_lon - sat_lon),
        "children": norm_deg(asc + sat_lon - jup_lon) if is_diurnal else norm_deg(asc + jup_lon - sat_lon),
        "father": norm_deg(asc + sat_lon - sun_lon) if is_diurnal else norm_deg(asc + sun_lon - sat_lon),
        "mother": norm_deg(asc + moon_lon - ven_lon) if is_diurnal else norm_deg(asc + ven_lon - moon_lon),
        "siblings": norm_deg(asc + jup_lon - sat_lon) if is_diurnal else norm_deg(asc + sat_lon - jup_lon),
        "illness": norm_deg(asc + mar_lon - sat_lon) if is_diurnal else norm_deg(asc + sat_lon - mar_lon),
    }

    return {
        "name": name,
        "city_name": city_name,
        "country_name": country_name,
        "lat": lat,
        "lon": lon,
        "birth_date": birth_date,
        "jd_ut": jd_ut,
        "time_display": time_display,
        "is_diurnal": is_diurnal,
        "asc": asc,
        "mc": mc,
        "dsc": dsc,
        "ic": ic,
        "planets": planets,
        "lots": lots,
        "extra_lots": extra_lots,
    }


def render_zodiac_wheel_svg(chart: Dict, directed_age: Optional[int] = None) -> str:
    """توليد رسمة دائرة البروج SVG بنظام كل برج بيت مع الكواكب السبعة والأسهم."""
    cx, cy = 260.0, 260.0
    r_outer, r_sign, r_house, r_center = 236.0, 194.0, 158.0, 68.0
    asc_sign_idx = int(norm_deg(chart["asc"]) // 30) % 12
    asc_start = asc_sign_idx * 30.0

    def _xy(r: float, ang_deg: float) -> Tuple[float, float]:
        rad = math.radians(ang_deg)
        return cx + r * math.cos(rad), cy - r * math.sin(rad)

    parts = [
        '<svg viewBox="0 0 520 520" xmlns="http://www.w3.org/2000/svg" style="max-width:440px;width:100%;height:auto;display:block;margin:auto;font-family:Tahoma,Arial,sans-serif;">',
        f'<circle cx="{cx}" cy="{cy}" r="{r_outer}" fill="#f8fafc" stroke="#94a3b8" stroke-width="1.3"/>',
        f'<circle cx="{cx}" cy="{cy}" r="{r_sign}" fill="#ffffff" stroke="#cbd5e1" stroke-width="1"/>',
        f'<circle cx="{cx}" cy="{cy}" r="{r_house}" fill="#ffffff" stroke="#e2e8f0" stroke-width="1"/>',
        f'<circle cx="{cx}" cy="{cy}" r="{r_center}" fill="#f8fafc" stroke="#94a3b8" stroke-width="1"/>',
    ]

    for h_off in range(12):
        s_idx = (asc_sign_idx + h_off) % 12
        s_name, s_sym = ZODIAC_SIGNS[s_idx][0], ZODIAC_SIGNS[s_idx][1]
        scr = 180.0 + h_off * 30.0
        mid = scr + 15.0
        x1, y1 = _xy(r_outer, scr)
        x2, y2 = _xy(r_center, scr)
        lx, ly = _xy((r_outer + r_sign) / 2.0, mid)
        hx, hy = _xy((r_sign + r_house) / 2.0, mid)
        stroke = "#64748b" if h_off % 3 == 0 else "#e2e8f0"
        sw = "1.3" if h_off % 3 == 0 else "0.8"
        parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{sw}"/>')
        parts.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" dominant-baseline="central" font-size="11" font-weight="bold" fill="#0f172a">{s_sym} {s_name}</text>')
        parts.append(f'<text x="{hx:.1f}" y="{hy:.1f}" text-anchor="middle" dominant-baseline="central" font-size="10" fill="#475569">{h_off + 1}</text>')

    for pid, p in chart["planets"].items():
        scr_ang = 180.0 + norm_deg(p["lon"] - asc_start)
        dx, dy = _xy(r_sign - 4.0, scr_ang)
        tx, ty = _xy(r_center + 34.0, scr_ang)
        col = "#9a3412" if p["is_mal"] else "#0f294a"
        parts.append(f'<line x1="{dx:.1f}" y1="{dy:.1f}" x2="{tx:.1f}" y2="{ty:.1f}" stroke="#cbd5e1" stroke-width="0.8"/>')
        parts.append(f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="3.2" fill="{col}"/>')
        parts.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="middle" dominant-baseline="central" font-size="10" font-weight="bold" fill="{col}">{p["symbol"]} {p["name_ar"]}</text>')

    fort_ang = 180.0 + norm_deg(chart["lots"]["سهم السعادة"]["lon"] - asc_start)
    fx, fy = _xy(r_house - 18.0, fort_ang)
    parts.append(f'<text x="{fx:.1f}" y="{fy:.1f}" text-anchor="middle" dominant-baseline="central" font-size="9" font-weight="bold" fill="#0f766e">⊗ السعادة</text>')

    if directed_age is not None and directed_age > 0:
        d_ang = 180.0 + norm_deg((chart["asc"] + directed_age) - asc_start)
        px1, py1 = _xy(r_outer + 2.0, d_ang)
        px2, py2 = _xy(r_center, d_ang)
        parts.append(f'<line x1="{px1:.1f}" y1="{py1:.1f}" x2="{px2:.1f}" y2="{py2:.1f}" stroke="#b45309" stroke-width="1.8" stroke-dasharray="4 3"/>')
        parts.append(f'<circle cx="{px1:.1f}" cy="{py1:.1f}" r="4.5" fill="#b45309"/>')

    sect_lbl = "خارطة نهارية" if chart["is_diurnal"] else "خارطة ليلية"
    parts.append(f'<text x="{cx}" y="{cy - 10}" text-anchor="middle" font-size="11" font-weight="bold" fill="#0f172a">{sect_lbl}</text>')
    parts.append(f'<text x="{cx}" y="{cy + 8}" text-anchor="middle" font-size="10" fill="#475569">{chart["birth_date"]}</text>')
    parts.append(f'<text x="{cx}" y="{cy + 24}" text-anchor="middle" font-size="9.5" fill="#64748b">{html.escape(chart["city_name"])}</text>')
    parts.append("</svg>")
    return "".join(parts)


# ==============================================================================
# 6. استخراج الهيلاج والكدخداه والأدلة العربية الكاملة
# ==============================================================================
def extract_hyleg_and_significators(chart: Dict) -> Tuple[Dict, List[Dict]]:
    hyleg_houses = {1, 7, 9, 10, 11}
    planets = chart["planets"]
    asc = chart["asc"]
    fortune = chart["lots"]["سهم السعادة"]
    is_diurnal = chart["is_diurnal"]

    if is_diurnal:
        if planets["Sun"]["house"] in hyleg_houses:
            h_name, h_type, h_lon, h_house = "الشمس", "Sun", planets["Sun"]["lon"], planets["Sun"]["house"]
        elif planets["Moon"]["house"] in hyleg_houses:
            h_name, h_type, h_lon, h_house = "القمر", "Moon", planets["Moon"]["lon"], planets["Moon"]["house"]
        elif fortune["house"] in hyleg_houses:
            h_name, h_type, h_lon, h_house = "سهم السعادة", "Fortune", fortune["lon"], fortune["house"]
        else:
            h_name, h_type, h_lon, h_house = "الطالع", "Ascendant", asc, 1
    else:
        if planets["Moon"]["house"] in hyleg_houses:
            h_name, h_type, h_lon, h_house = "القمر", "Moon", planets["Moon"]["lon"], planets["Moon"]["house"]
        elif planets["Sun"]["house"] in hyleg_houses:
            h_name, h_type, h_lon, h_house = "الشمس", "Sun", planets["Sun"]["lon"], planets["Sun"]["house"]
        elif fortune["house"] in hyleg_houses:
            h_name, h_type, h_lon, h_house = "سهم السعادة", "Fortune", fortune["lon"], fortune["house"]
        else:
            h_name, h_type, h_lon, h_house = "الطالع", "Ascendant", asc, 1

    # اختيار الكدخداه عبر مفاضلة الحظوظ الخمسة في درجة الهيلاج مع شرط الاتصال (أو كون الكوكب هو الهيلاج نفسه)
    breakdown = dignity_breakdown_at_lon(h_lon, is_diurnal)
    candidates = sorted(
        [pid for pid, (sc, _lbls) in breakdown.items() if sc > 0],
        key=lambda pid: (
            breakdown[pid][0],
            essential_dignity(pid, planets[pid]["lon"], is_diurnal)[0],
        ),
        reverse=True,
    )

    sign_idx = int(norm_deg(h_lon) // 30) % 12
    alcocoden = ZODIAC_SIGNS[sign_idx][2]
    for cand in candidates:
        if cand == h_type or detect_aspect(planets[cand]["lon"], h_lon, 10.0):
            alcocoden = cand
            break

    alc = planets[alcocoden]
    alc_score, alc_labels = essential_dignity(alcocoden, alc["lon"], is_diurnal)
    _, _, _, _, _, ym, ymid, yg = PLANETS_SWE[alcocoden]

    if alc["house"] in {1, 4, 7, 10} and alc_score >= 3 and not alc["retro"]:
        base_years = yg
        years_kind = "السنين الكبرى"
    elif alc["house"] in {1, 4, 7, 10, 2, 5, 8, 11} or alc_score >= 0:
        base_years = ymid
        years_kind = "السنين الوسطى"
    else:
        base_years = ym
        years_kind = "السنين الصغرى"

    total_years = base_years
    for other_id in ("Jupiter", "Venus", "Saturn", "Mars"):
        if other_id == alcocoden:
            continue
        asp = detect_aspect(alc["lon"], planets[other_id]["lon"], 7.0)
        if not asp:
            continue
        other_minor = PLANETS_SWE[other_id][5]
        other_sc, _ = essential_dignity(other_id, planets[other_id]["lon"], is_diurnal)
        if other_id in ("Jupiter", "Venus") and (asp[0] == "اقتران" or asp[3]):
            total_years += other_minor
        elif other_id in ("Saturn", "Mars") and (asp[0] == "اقتران" or asp[2]):
            if other_sc >= 4:
                total_years -= round(other_minor * 0.25)
            elif alc_score < 0:
                total_years -= round(other_minor * 0.6)
            else:
                total_years -= round(other_minor * 0.4)

    if alc["retro"]:
        total_years -= 5

    raw_age = max(24, min(120, int(round(total_years))))
    max_tasyir = 90 if raw_age >= 90 else raw_age

    hyleg_pts, hyleg_pt_labels = breakdown[alcocoden]
    hyleg_pt_str = "، ".join(hyleg_pt_labels) if hyleg_pt_labels else "رب البرج"
    alc_labels_str = "، ".join(alc_labels)
    mechanism_ar = (
        f"مفاضلة الحظوظ الخمسة ({hyleg_pts} نقاط في درجة الهيلاج: {hyleg_pt_str}) "
        f"· {years_kind} · {alc_labels_str}"
    )

    hyleg_info = {
        "hyleg_name": h_name,
        "hyleg_lon": h_lon,
        "hyleg_formatted": format_deg_min(h_lon),
        "hyleg_house": h_house,
        "alcocoden_name": alc["name_ar"],
        "alcocoden_id": alcocoden,
        "alcocoden_house": alc["house"],
        "years_kind": years_kind,
        "raw_age": raw_age,
        "max_tasyir": max_tasyir,
        "supports_90": raw_age >= 90,
        "alc_labels": alc_labels_str,
        "alcocoden_hyleg_points": hyleg_pts,
        "alcocoden_hyleg_labels": hyleg_pt_str,
        "mechanism_ar": mechanism_ar,
    }

    asc_sign = int(norm_deg(asc) // 30) % 12

    def _house_ruler(h_num: int) -> str:
        return ZODIAC_SIGNS[(asc_sign + h_num - 1) % 12][2]

    def _best_in_house(h_num: int) -> Optional[str]:
        inside = [pid for pid, p in planets.items() if p["house"] == h_num]
        if not inside:
            return None
        inside.sort(key=lambda p: essential_dignity(p, planets[p]["lon"], is_diurnal)[0], reverse=True)
        return inside[0]

    def _make_sig(title: str, h_num: int, lot_name: str, lot_lon: float, forced_planet: Optional[str] = None) -> Dict:
        ruler = _house_ruler(h_num)
        primary = forced_planet or _best_in_house(h_num) or ruler
        p_obj = planets[primary]
        sc, lbls = essential_dignity(primary, p_obj["lon"], is_diurnal)
        return {
            "الدليل": title,
            "الكوكب المختص": p_obj["name_ar"],
            "البيت": p_obj["house"],
            "الموقع": p_obj["formatted"],
            "رب البيت": planets[ruler]["name_ar"],
            "السهم المرافق": f"{lot_name} ({format_deg_min(lot_lon)})",
            "الحظوظ": "، ".join(lbls),
            "primary_id": primary,
            "lot_lon": lot_lon,
            "score": sc,
        }

    sigs = [
        _make_sig("دليل العمر (الهيلاج)", h_house, "الهيلاج", h_lon, alcocoden),
        _make_sig("دليل العمل والمنصب", 10, "سهم العاشر", chart["lots"]["سهم العاشر"]["lon"]),
        _make_sig("دليل الزواج والشراكة", 7, "سهم السابع", chart["lots"]["سهم السابع"]["lon"]),
        _make_sig("دليل الإنجاب والأبناء", 5, "سهم الأولاد", chart["extra_lots"]["children"]),
        _make_sig("دليل المال والرزق", 2, "سهم السعادة", chart["lots"]["سهم السعادة"]["lon"]),
        _make_sig("دليل الصحة والبدن", 6, "سهم المرض", chart["extra_lots"]["illness"]),
        _make_sig("دليل الأم", 10, "سهم الأم", chart["extra_lots"]["mother"], "Venus" if is_diurnal else "Moon"),
        _make_sig("دليل الأب", 4, "سهم الأب", chart["extra_lots"]["father"], "Sun" if is_diurnal else "Saturn"),
        _make_sig("دليل الإخوة", 3, "سهم الإخوة", chart["extra_lots"]["siblings"]),
    ]
    return hyleg_info, sigs


# ==============================================================================
# 7. محرك التسيير السنوي (التحذيرات الجدية فقط والإيجابيات المنطقية فقط)
# ==============================================================================
def _eval_domain(directed_lon: float, label: str, chart: Dict) -> Tuple[int, str]:
    score = 0
    drivers = []
    for pid, np in chart["planets"].items():
        asp = detect_aspect(directed_lon, np["lon"], 1.35)
        if not asp:
            continue
        asp_name, orb, is_hard, is_soft = asp
        if np["is_ben"]:
            score += 3 if (asp_name == "اقتران" or is_soft) else 1
            drivers.append(f"{label} ({asp_name} {np['name_ar']})")
        elif np["is_mal"]:
            score -= 3 if (asp_name == "اقتران" or is_hard) else 1
            drivers.append(f"{label} ({asp_name} {np['name_ar']})")
        else:
            score += -1 if is_hard else 1
            drivers.append(f"{label} ({asp_name} عطارد)")

    term = get_term_ruler(directed_lon)
    term_p = chart["planets"][term]
    if term_p["is_ben"]:
        score += 1
    elif term_p["is_mal"]:
        score -= 1
    if not drivers:
        h = whole_sign_house(directed_lon, chart["asc"])
        drivers.append(f"مسير {label} في البيت {h} · حد {term_p['name_ar']} ({format_deg_min(directed_lon)})")
    return score, drivers[0]


def _warning_level(score: int) -> Optional[str]:
    if score <= -3:
        return "قوي جداً"
    if score == -2:
        return "قوي"
    if score in (-1, 0):
        return "متوسط"
    return None  # شطب أي تحذير خفيف ("تنبيه") لتخفيف الرعب


def _positive_level(score: int) -> Optional[str]:
    if score >= 3:
        return "قوي جداً"
    if score == 2:
        return "قوي"
    if score == 1:
        return "داعم"
    if score == 0:
        return "متوسط"
    return None  # شطب كلمة "محتمل" والإبقاء على الدرجات المنطقية فقط


def generate_tasyir_years(chart: Dict, hyleg: Dict, sigs: List[Dict]) -> List[Dict]:
    max_age = hyleg["max_tasyir"]
    birth_year = chart["birth_date"].year
    sig_by_title = {s["الدليل"]: s for s in sigs}
    rows = []

    for age in range(0, max_age + 1):
        d_asc = norm_deg(chart["lots"]["سهم الطالع"]["lon"] + age)
        d_10 = norm_deg(chart["lots"]["سهم العاشر"]["lon"] + age)
        d_7 = norm_deg(chart["lots"]["سهم السابع"]["lon"] + age)
        d_4 = norm_deg(chart["lots"]["سهم الرابع"]["lon"] + age)
        d_fort = norm_deg(chart["lots"]["سهم السعادة"]["lon"] + age)

        directed_planets = []
        for pid, p in chart["planets"].items():
            d_lon = norm_deg(p["lon"] + age)
            directed_planets.append(
                {
                    "name": p["name_ar"],
                    "formatted": format_deg_min(d_lon),
                    "house": whole_sign_house(d_lon, chart["asc"]),
                    "term": chart["planets"][get_term_ruler(d_lon)]["name_ar"],
                }
            )

        sc_career, dr_career = _eval_domain(d_10, "سهم العاشر", chart)
        sc_marr, dr_marr = _eval_domain(d_7, "سهم السابع", chart)
        sc_wealth, dr_wealth = _eval_domain(d_fort, "سهم السعادة", chart)
        sc_child, dr_child = _eval_domain(
            norm_deg(chart["planets"][sig_by_title["دليل الإنجاب والأبناء"]["primary_id"]]["lon"] + age),
            "دليل الأبناء",
            chart,
        )
        sc_health, dr_health = _eval_domain(d_asc, "سهم الطالع", chart)
        sc_mother, dr_mother = _eval_domain(
            norm_deg(chart["planets"][sig_by_title["دليل الأم"]["primary_id"]]["lon"] + age),
            "دليل الأم",
            chart,
        )
        sc_father, dr_father = _eval_domain(
            norm_deg(chart["planets"][sig_by_title["دليل الأب"]["primary_id"]]["lon"] + age),
            "دليل الأب",
            chart,
        )
        sc_sib, dr_sib = _eval_domain(
            norm_deg(chart["planets"][sig_by_title["دليل الإخوة"]["primary_id"]]["lon"] + age),
            "دليل الإخوة",
            chart,
        )
        sc_prop, dr_prop = _eval_domain(d_4, "سهم الرابع", chart)

        total_score = (sc_career + sc_marr + sc_wealth + sc_child + sc_health + sc_mother + sc_father + sc_sib + sc_prop) * 4
        if total_score >= 12:
            year_tone = "سنة مستقرة"
        elif total_score <= -12:
            year_tone = "سنة خطرة فلكيا"
        else:
            year_tone = "سنة تغيير"

        warn_candidates = [
            (sc_marr, f"الطلاق والخلافات الزوجية: ضغط على دلالة السابع والشراكة — {dr_marr}"),
            (sc_career, f"ترك العمل أو أزمة المنصب: توتر وظيفي في العاشر — {dr_career}"),
            (sc_wealth, f"فقدان المال أو خسارة مالية: دلالة إنفاق أو تراجع سيولة — {dr_wealth}"),
            (min(sc_father, sc_mother), f"مرض الأهل (الأب أو الأم): متابعة طبية لازمة للوالدين — {dr_father if sc_father <= sc_mother else dr_mother}"),
            (sc_child, f"مرض الأبناء أو وعكة تخصهم: عناية صحية إضافية بالأبناء — {dr_child}"),
            (round((sc_father + sc_mother) / 2), f"ظرف عائلي دقيق يمس أحد أفراد الأهل — {dr_prop}"),
            (sc_sib, f"قطيعة أو أزمة تمس الإخوة: تجنب الخلافات العائلية — {dr_sib}"),
            (sc_child - 1, f"أزمة أو عارض يخص مسار الأبناء — {dr_child}"),
            (sc_health, f"حذر صحي شخصي: إرهاق بدني يستوجب الراحة والفحص — {dr_health}"),
            (sc_prop, f"الخصومات والعقار والسفر: مراجعة العقود العقارية — {dr_prop}"),
        ]

        warnings = []
        for sc, text in warn_candidates:
            lvl = _warning_level(sc)
            if lvl is not None:
                warnings.append(f"[{lvl}] {text}")

        pos_candidates = [
            (sc_marr, f"الزواج وعقد القران: فرصة ارتباط واستقرار أسري — {dr_marr}"),
            (sc_marr, f"الخطوبة وبداية ارتباط جاد: صفاء ومودة عاطفية — {dr_marr}"),
            (sc_career, f"الحصول على وظيفة جديدة أو فرصة عمل موفقة — {dr_career}"),
            (sc_career, f"نيل منصب قيادي أو رفعة ومكانة اجتماعية — {dr_career}"),
            (round((sc_career + sc_wealth) / 2), f"الترقية في الوظيفة وعلاوة مهنية — {dr_career}"),
            (sc_wealth, f"الحصول على مبلغ مالي وزيادة في الدخل — {dr_wealth}"),
            (sc_prop, f"شراء منزل أو عقار وتيسير السكن — {dr_prop}"),
            (round((sc_sib + sc_wealth) / 2), f"شراء سيارة أو مركبة جديدة وتيسير التنقل — {dr_sib}"),
            (sc_child, f"بشارة إنجاب أو تفوق للأبناء — {dr_child}"),
            (sc_health, f"مناسبة عائلية سعيدة وشفاء واستقرار عام — {dr_health}"),
        ]

        positives = []
        for sc, text in pos_candidates:
            lvl = _positive_level(sc)
            if lvl is not None:
                positives.append(f"[{lvl}] {text}")

        rows.append(
            {
                "age": age,
                "year": birth_year + age,
                "tone": year_tone,
                "d_asc": format_deg_min(d_asc),
                "d_10": format_deg_min(d_10),
                "d_7": format_deg_min(d_7),
                "d_4": format_deg_min(d_4),
                "d_fort": format_deg_min(d_fort),
                "directed_planets": directed_planets,
                "warnings": warnings,
                "positives": positives,
            }
        )
    return rows


# ==============================================================================
# 8. بناء التقرير الشامل القابل للطباعة (يشمل رسمة الزودياك، الخارطة والأدلة، والتسيير)
# ==============================================================================
def build_printable_html(chart: Dict, hyleg: Dict, sigs: List[Dict], tasyir_rows: List[Dict]) -> str:
    wheel_svg = render_zodiac_wheel_svg(chart)

    planet_rows = "".join(
        f"<tr><td>{p['symbol']} {html.escape(p['name_ar'])}</td><td>{html.escape(p['formatted'])}</td>"
        f"<td>{HOUSE_TITLES[p['house']]}</td><td>{'راجع ↺' if p['retro'] else 'مستقيم →'}</td></tr>"
        for p in chart["planets"].values()
    )

    lot_rows = "".join(
        f"<tr><td>{html.escape(k)}</td><td>{html.escape(v['formatted'])}</td>"
        f"<td>البيت {v['house']}</td><td>{html.escape(v['formula'])}</td></tr>"
        for k, v in chart["lots"].items()
    )

    sig_rows = "".join(
        f"<tr><td>{html.escape(s['الدليل'])}</td><td>{html.escape(s['الكوكب المختص'])}</td>"
        f"<td>البيت {s['البيت']}</td><td>{html.escape(s['الموقع'])}</td><td>{html.escape(s['رب البيت'])} ({html.escape(s['الحظوظ'])})</td>"
        f"<td>{html.escape(s['السهم المرافق'])}</td></tr>"
        for s in sigs
    )

    year_blocks = "".join(
        f"""
        <div class="yr">
            <h3>العمر {r['age']} سنة (عام {r['year']} م) — تصنيف السنة: {html.escape(r['tone'])}</h3>
            <p class="coords"><strong>الأسهم المسيرة:</strong> الطالع: {html.escape(r['d_asc'])} | العاشر: {html.escape(r['d_10'])} | السابع: {html.escape(r['d_7'])} | الرابع: {html.escape(r['d_4'])} | السعادة: {html.escape(r['d_fort'])}</p>
            <p class="coords"><strong>الكواكب المسيرة:</strong> {' | '.join(f"{html.escape(dp['name'])}: {html.escape(dp['formatted'])} (ب{dp['house']} · حد {html.escape(dp['term'])})" for dp in r['directed_planets'])}</p>
            <div class="cols">
                <div><strong>التحذيرات الجدية ({len(r['warnings'])}):</strong>{'<ul>' + ''.join(f'<li>{html.escape(w)}</li>' for w in r['warnings']) + '</ul>' if r['warnings'] else '<p>لا توجد تحذيرات جدية في هذه السنة.</p>'}</div>
                <div><strong>الأمور الإيجابية ({len(r['positives'])}):</strong>{'<ul>' + ''.join(f'<li>{html.escape(p)}</li>' for p in r['positives']) + '</ul>' if r['positives'] else '<p>لا توجد فرص مرجحة في هذه السنة.</p>'}</div>
            </div>
        </div>
        """
        for r in tasyir_rows
    )

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<title>التقرير الفلكي الشامل - {html.escape(chart['name'])}</title>
<style>
body {{ font-family: Tahoma, Arial, sans-serif; direction: rtl; color: #0f172a; margin: 24px; line-height: 1.55; }}
h1 {{ color: #0f172a; border-bottom: 2px solid #0f172a; padding-bottom: 10px; font-size: 22px; }}
h2 {{ color: #1e3a8a; border-bottom: 1px solid #cbd5e1; padding-bottom: 6px; margin-top: 22px; font-size: 17px; }}
h3 {{ color: #0f172a; font-size: 14px; margin-bottom: 6px; }}
table {{ width: 100%; border-collapse: collapse; margin: 12px 0; font-size: 12px; }}
th, td {{ border: 1px solid #cbd5e1; padding: 6px 8px; text-align: right; }}
th {{ background: #f1f5f9; }}
.wheel-wrap {{ max-width: 440px; margin: 16px auto; text-align: center; }}
.yr {{ border: 1px solid #cbd5e1; border-radius: 6px; padding: 10px 14px; margin-bottom: 14px; page-break-inside: avoid; }}
.coords {{ font-size: 11.5px; color: #334155; background: #f8fafc; padding: 6px 10px; border: 1px solid #e2e8f0; margin: 4px 0; }}
.cols {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; font-size: 12px; }}
@media print {{ button {{ display: none; }} }}
</style>
</head>
<body>
<button onclick="window.print()">طباعة التقرير الكامل</button>
<h1>تسيير الخارطة الميلادية بالتنجيم العربي القديم - تطوير استرو رادار</h1>
<p><strong>الاسم:</strong> {html.escape(chart['name'])} | <strong>تاريخ الميلاد:</strong> {chart['birth_date']} | <strong>الدولة والمدينة:</strong> {html.escape(chart['country_name'])} - {html.escape(chart['city_name'])} | <strong>الوقت:</strong> {html.escape(chart['time_display'])}</p>
<p><strong>الحيز:</strong> {'نهارية' if chart['is_diurnal'] else 'ليلية'} | <strong>الطالع:</strong> {html.escape(format_deg_min(chart['asc']))} | <strong>وسط السماء:</strong> {html.escape(format_deg_min(chart['mc']))} | <strong>الهيلاج والكدخداه:</strong> {html.escape(hyleg['hyleg_name'])} / {html.escape(hyleg['alcocoden_name'])} (الحد الأقصى للتسيير: {hyleg['max_tasyir']} سنة)</p>
<p><strong>آلية اختيار الكدخداه:</strong> {html.escape(hyleg['mechanism_ar'])}</p>
<h2>أولاً: رسمة دائرة البروج (نظام كل برج بيت)</h2>
<div class="wheel-wrap">{wheel_svg}</div>
<h2>ثانياً: الكواكب السبعة الأساسية</h2>
<table><thead><tr><th>الكوكب</th><th>الدرجة والبرج</th><th>البيت</th><th>الحركة</th></tr></thead><tbody>{planet_rows}</tbody></table>
<h2>ثالثاً: الأسهم الخمسة المسيرة</h2>
<table><thead><tr><th>السهم</th><th>الموقع الفلكي</th><th>البيت</th><th>المعادلة</th></tr></thead><tbody>{lot_rows}</tbody></table>
<h2>رابعاً: الأدلة التسعة المستخرجة في الخارطة</h2>
<table><thead><tr><th>الدليل</th><th>الكوكب المختص</th><th>البيت</th><th>الموقع</th><th>رب البيت والحظوظ</th><th>السهم المرافق</th></tr></thead><tbody>{sig_rows}</tbody></table>
<h2>خامساً: التسيير السنوي الشامل (من الولادة حتى {hyleg['max_tasyir']} سنة)</h2>
{year_blocks}
</body>
</html>"""


# ==============================================================================
# 9. واجهة المستخدم التفاعلية في Streamlit
# ==============================================================================
def _render_df(df: pd.DataFrame) -> None:
    """عرض الجداول بتوافق تام مع إصدارات Streamlit 1.67+ والإصدارات الأقدم."""
    try:
        st.dataframe(df, width="stretch", hide_index=True)
    except TypeError:
        st.dataframe(df, use_container_width=True, hide_index=True)


def _render_svg_wheel(svg_markup: str, height: int = 460) -> None:
    """عرض رسمة البروج عبر iframe HTML لضمان عدم حذف وسوم SVG من Markdown."""
    wrapped = (
        '<!DOCTYPE html><html lang="ar" dir="rtl"><body '
        'style="margin:0;padding:0;background:transparent;display:flex;justify-content:center;align-items:center;">'
        f"{svg_markup}</body></html>"
    )
    st.components.v1.html(wrapped, height=height, scrolling=False)


def main():
    st.markdown(
        """
        <div class="astro-banner">
            <h1>تسيير الخارطة الميلادية بالتنجيم العربي القديم - تطوير استرو رادار</h1>
            <p>الحساب الفلكي الدقيق عبر Swiss Ephemeris · نظام البيوت الكاملة (كل برج بيت) · التسيير بدرجة لكل سنة</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    countries_list, cities_by_country = load_all_world_countries_and_cities()
    default_country_idx = next((i for i, c in enumerate(countries_list) if c["code"] == "SA"), 0)

    with st.sidebar:
        st.header("بيانات الخارطة الميلادية")
        name = st.text_input("الاسم الكامل", value="أحمد بن عبد الله")
        birth_date = st.date_input(
            "تاريخ الميلاد كاملاً",
            value=datetime.date(1990, 5, 15),
            min_value=datetime.date(1900, 1, 1),
            max_value=datetime.date(2035, 12, 31),
        )

        # تحميل كافة دول العالم بلا استثناء
        selected_country = st.selectbox(
            f"الدولة (محمّلة بالكامل: {len(countries_list)} دولة)",
            options=countries_list,
            index=default_country_idx,
            format_func=lambda c: f"{c['name_ar']} ({c['name_en']})",
        )
        country_cities = cities_by_country.get(selected_country["code"], []) or [
            {"name": selected_country["name_ar"], "lat": 24.7136, "lon": 46.6753, "pop": 1000, "tz": ""}
        ]
        city_search = st.text_input("بحث سريع في مدن الدولة (اختياري)", value="")
        filtered_cities = (
            [c for c in country_cities if city_search.strip().lower() in c["name"].lower()]
            if city_search.strip()
            else country_cities
        ) or country_cities

        city = st.selectbox(
            f"المدينة (مرتبة بالسكان: {len(country_cities)} مدينة)",
            options=filtered_cities,
            format_func=lambda c: f"{c['name']} — السكان: {c['pop']:,}",
        )

        default_utc = _estimate_utc_offset(city["lat"], city["lon"], birth_date, city.get("tz", ""))
        tz_ctx = (selected_country["code"], city["name"], str(birth_date))
        if hasattr(st, "session_state"):
            if st.session_state.get("_last_tz_ctx") != tz_ctx:
                st.session_state["_last_tz_ctx"] = tz_ctx
                st.session_state["utc_offset_input"] = float(default_utc)
            utc_offset = st.number_input("فرق التوقيت (UTC)", key="utc_offset_input", step=0.5)
        else:
            utc_offset = st.number_input("فرق التوقيت (UTC)", value=float(default_utc), step=0.5)

        time_mode = st.radio(
            "طريقة إدخال وقت الميلاد",
            options=["مجال تقريبي للوقت (لمن لا يعرف ساعة ميلاده)", "ساعة ميلاد دقيقة (ساعة ودقيقة)"],
        )
        approx_period = "فترة صباحية: بعد شروق الشمس إلى قبل الظهر"
        exact_time = datetime.time(8, 30)
        if time_mode.startswith("مجال"):
            approx_period = st.selectbox(
                "اختر الفترة التقريبية للولادة",
                options=[
                    "فترة صباحية: بعد شروق الشمس إلى قبل الظهر",
                    "فترة الظهيرة والعصر: من بعد الظهر حتى الغروب",
                    "فترة المساء والليل: من بعد غروب الشمس حتى الفجر",
                    "قبل شروق الشمس",
                ],
            )
        else:
            exact_time = st.time_input("ساعة الميلاد الدقيقة", value=datetime.time(8, 30))

        st.info("نظام البيوت: كل برج بيت (Whole Sign) · التسيير: درجة واحدة لكل سنة باتجاه الزودياك")

    clean_name = name.strip() or "صاحب الخارطة"
    chart = compute_natal_chart(
        name=clean_name,
        city_name=city["name"],
        country_name=selected_country["name_ar"],
        birth_date=birth_date,
        lat=city["lat"],
        lon=city["lon"],
        utc_offset=utc_offset,
        time_mode=time_mode,
        approx_period=approx_period,
        exact_time=exact_time,
    )
    hyleg, sigs = extract_hyleg_and_significators(chart)
    tasyir_rows = generate_tasyir_years(chart, hyleg, sigs)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("الطالع (كل برج بيت)", format_deg_min(chart["asc"]))
    c2.metric("نوع الخارطة", "نهارية" if chart["is_diurnal"] else "ليلية")
    c3.metric("الهيلاج والكدخداه", f"{hyleg['hyleg_name']} / {hyleg['alcocoden_name']}")
    c4.metric("الحد الأقصى للتسيير", f"{hyleg['max_tasyir']} سنة (تقديري: {hyleg['raw_age']})")
    st.caption(f"آلية اختيار الكدخداه: {hyleg['mechanism_ar']}")

    tab1, tab2, tab3 = st.tabs(["الخارطة والأدلة", "التسيير السنوي", "التقرير المطبوع الشامل"])

    with tab1:
        col_wheel, col_tbl = st.columns([5, 7])
        with col_wheel:
            st.subheader("دائرة البروج والبيوت الكاملة")
            _render_svg_wheel(render_zodiac_wheel_svg(chart), height=460)
        with col_tbl:
            st.subheader("الكواكب السبعة الأساسية")
            df_planets = pd.DataFrame(
                [
                    {
                        "الكوكب": f"{p['symbol']} {p['name_ar']}",
                        "الدرجة والبرج": p["formatted"],
                        "البيت": HOUSE_TITLES[p["house"]],
                        "الحركة": "راجع" if p["retro"] else "مستقيم",
                    }
                    for p in chart["planets"].values()
                ]
            )
            _render_df(df_planets)

            st.subheader("الأسهم الخمسة المسيرة")
            df_lots = pd.DataFrame(
                [
                    {"السهم": k, "الموقع الفلكي": v["formatted"], "البيت": HOUSE_TITLES[v["house"]], "المعادلة": v["formula"]}
                    for k, v in chart["lots"].items()
                ]
            )
            _render_df(df_lots)

        st.subheader("الأدلة التسعة المستخرجة في التنجيم العربي القديم")
        df_sigs = pd.DataFrame(
            [
                {
                    "الدليل": s["الدليل"],
                    "الكوكب المختص": s["الكوكب المختص"],
                    "البيت": s["البيت"],
                    "الموقع": s["الموقع"],
                    "رب البيت": s["رب البيت"],
                    "السهم المرافق": s["السهم المرافق"],
                    "الحظوظ": s["الحظوظ"],
                }
                for s in sigs
            ]
        )
        _render_df(df_sigs)

    with tab2:
        selected_age = st.slider("اختر العمر (بالسنوات) لعرض تفاصيل التسيير", 0, hyleg["max_tasyir"], min(30, hyleg["max_tasyir"]))
        row = tasyir_rows[selected_age]
        st.markdown(f"### العمر: {row['age']} سنة ({row['year']} م) — تصنيف السنة: **{row['tone']}**")
        st.write(
            f"**سهم الطالع المسير:** {row['d_asc']} · **سهم العاشر:** {row['d_10']} · "
            f"**سهم السابع:** {row['d_7']} · **سهم الرابع:** {row['d_4']} · **سهم السعادة:** {row['d_fort']}"
        )
        df_dir_planets = pd.DataFrame(
            [
                {
                    "الكوكب المسير": dp["name"],
                    "الموقع المسير": dp["formatted"],
                    "البيت": HOUSE_TITLES[dp["house"]],
                    "صاحب الحد": dp["term"],
                }
                for dp in row["directed_planets"]
            ]
        )
        _render_df(df_dir_planets)
        col_w, col_p = st.columns(2)
        with col_w:
            st.error(f"التحذيرات الجدية ({len(row['warnings'])})")
            if row["warnings"]:
                for w in row["warnings"]:
                    st.write(w)
            else:
                st.write("لا توجد تحذيرات جدية (متوسط / قوي / قوي جداً) في هذه السنة.")
        with col_p:
            st.success(f"الأمور الإيجابية ({len(row['positives'])})")
            if row["positives"]:
                for p in row["positives"]:
                    st.write(p)
            else:
                st.write("لا توجد فرص مرجحة في هذه السنة.")

    with tab3:
        printable_html = build_printable_html(chart, hyleg, sigs, tasyir_rows)
        st.download_button(
            label="تحميل التقرير الشامل القابل للطباعة (يشمل الرسمة والأدلة وكل السنوات)",
            data=printable_html.encode("utf-8"),
            file_name=f"tasyir_full_report_{clean_name.replace(' ', '_')}.html",
            mime="text/html",
        )
        st.components.v1.html(printable_html, height=780, scrolling=True)


if __name__ == "__main__":
    main()
