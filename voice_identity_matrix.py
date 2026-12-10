# -*- coding: utf-8 -*-
"""
VOICE IDENTITY MATRIX — بصمة صوتية مختلفة جوهرياً لكل قناة من الـ 14
يحلّ السبب #2 للتشابه: كل القنوات كانت تستهلك نفس النماذج/الراوي المركزي.

لكل قناة: راوٍ أساسي + ممثل ثانٍ + سرعة كلام + طبقة (pitch) + أسلوب مِكس.
المصفوفة تُطبَّق آلياً في voice_studio عند التوليد (لا تحتاج أي تدخل).
"""
from __future__ import annotations
from typing import Any, Dict

# role -> (ref_voice_id, fish_key_slot)
BASE_VOICES = {
    "atef_narrator":      ("6bbe84ec2319482b967dc793c4a771f1", 1),
    "mohy_narrator":      ("6d4fb244195f4f81b43d057f0ee39ca7", 5),
    "lost_epochs_narrator": ("bd2f5485854f495688f65bcabb15b9b5", 3),
    "classified_narrator": ("5d97bfa772364271bedb95cce52f71f7", 4),
    "cosmic_narrator":    ("f643b797ecc748929541542e05c0b4f5", 5),
    "hero":               ("afa3c3a6f58146f5945d85d90fa2fab6", 1),
    "female_lead":        ("d2b86a1cf2d94cb697f914f875f58781", 2),
    "elder":              ("188f933ef23f43208d085351e2e8f4ad", 2),
    "entity":             ("2241075e4dc643dd86f6a65bbc3b430f", 3),
    "narrator_en":        ("5d97bfa772364271bedb95cce52f71f7", 4),
}

# بصمة كل قناة — القيم مقصودة لتكون متباعدة عن بعضها بشكل مسموع
CHANNEL_VOICE_MATRIX: Dict[str, Dict[str, Any]] = {
    # ── الزوج 1 ──
    "fb_ch1_mythic_lore":   {"narrator": "atef_narrator", "second": "elder",  "rate": "+0%",  "pitch_hz": -18, "eq": "warm_low",  "lang": "ar"},
    "fb_ch6_mythic_vault_en": {"narrator": "narrator_en", "second": "hero",   "rate": "+2%",  "pitch_hz": -10, "eq": "cinema",    "lang": "en"},
    # ── الزوج 2 ──
    "fb_ch2_between_worlds": {"narrator": "mohy_narrator", "second": "female_lead", "rate": "+4%", "pitch_hz": 0, "eq": "drama",    "lang": "ar"},
    "fb_ch7_between_worlds_en": {"narrator": "narrator_en", "second": "female_lead", "rate": "+6%", "pitch_hz": 6, "eq": "drama",   "lang": "en"},
    # ── الزوج 3 ──
    "fb_ch3_lost_epochs":   {"narrator": "lost_epochs_narrator", "second": "hero", "rate": "-4%", "pitch_hz": -24, "eq": "archive",  "lang": "ar"},
    "fb_ch8_lost_epochs_en": {"narrator": "narrator_en", "second": "hero",    "rate": "-2%",  "pitch_hz": -20, "eq": "archive",   "lang": "en"},
    # ── الزوج 4 ──
    "fb_ch4_classified_files": {"narrator": "classified_narrator", "second": "entity", "rate": "+2%", "pitch_hz": -8, "eq": "cold_radio", "lang": "ar"},
    "fb_ch9_classified_en": {"narrator": "narrator_en", "second": "entity",   "rate": "+1%",  "pitch_hz": -6,  "eq": "cold_radio", "lang": "en"},
    # ── الزوج 5 ──
    "fb_ch5_cosmic_code":   {"narrator": "cosmic_narrator", "second": "elder",  "rate": "-3%", "pitch_hz": -30, "eq": "deep_space", "lang": "ar"},
    "fb_ch10_cosmic_en":    {"narrator": "narrator_en", "second": "elder",     "rate": "-5%", "pitch_hz": -28, "eq": "deep_space", "lang": "en"},
    # ── الزوج 6 (دفتر راوي) ──
    "ch6_daftar_rawi":      {"narrator": "kore_daftar_rawi", "second": "hero", "rate": "+3%",  "pitch_hz": 0,   "eq": "folk_warm",  "lang": "ar"},
    "ch13_storytellers_ledger_en": {"narrator": "narrator_en", "second": "hero", "rate": "+3%", "pitch_hz": 4,  "eq": "folk_warm",  "lang": "en"},
    # ── الزوج 7 (الدليل الأخير) ──
    "ch7_aldalil_alakhir":  {"narrator": "kore_eldalil_elakhir", "second": "entity", "rate": "-2%", "pitch_hz": -12, "eq": "true_crime", "lang": "ar"},
    "ch14_the_final_clue_en": {"narrator": "narrator_en", "second": "entity",  "rate": "-3%",  "pitch_hz": -14, "eq": "true_crime", "lang": "en"},
}

DEFAULT_MATRIX = {"narrator": "kore_daftar_rawi", "second": "hero", "rate": "+0%",
                  "pitch_hz": 0, "eq": "folk_warm", "lang": "ar"}

# مقاطع المِكس (تُترجم في voice_studio إلى فلاتر ffmpeg)
EQ_PRESETS = {
    "warm_low":   "equalizer=f=120:width_type=o:width=1.4:g=3,equalizer=f=3200:width_type=o:width=1.2:g=-2",
    "cinema":     "equalizer=f=90:width_type=o:width=1.6:g=4,equalizer=f=5000:width_type=o:width=1:g=1.5",
    "drama":      "equalizer=f=200:width_type=o:width=1.2:g=2,equalizer=f=4000:width_type=o:width=1:g=2",
    "archive":    "highpass=f=90,lowpass=f=9000,equalizer=f=250:width_type=o:width=1:g=2",
    "cold_radio": "highpass=f=150,equalizer=f=1800:width_type=o:width=1.2:g=3,acompressor=threshold=0.1:ratio=4",
    "deep_space": "lowpass=f=7000,equalizer=f=70:width_type=o:width=1.6:g=5",
    "folk_warm":  "equalizer=f=180:width_type=o:width=1.4:g=2.5,equalizer=f=6000:width_type=o:width=1:g=-1.5",
    "true_crime": "lowpass=f=8000,equalizer=f=140:width_type=o:width=1.4:g=3.5,acompressor=threshold=0.12:ratio=3",
}


def for_channel(channel_id: str, lang: str = "ar") -> Dict[str, Any]:
    m = CHANNEL_VOICE_MATRIX.get(str(channel_id))
    if m:
        return m
    d = dict(DEFAULT_MATRIX)
    d["lang"] = lang
    return d


def second_voice(channel_id: str) -> str:
    return for_channel(channel_id)["second"]


def eq_chain(channel_id: str) -> str:
    return EQ_PRESETS.get(for_channel(channel_id)["eq"], "")


def rate(channel_id: str) -> str:
    return for_channel(channel_id)["rate"]


def describe() -> Dict[str, Any]:
    return {"channels": len(CHANNEL_VOICE_MATRIX),
            "distinct_primaries": len({v["narrator"] for v in CHANNEL_VOICE_MATRIX.values()}),
            "distinct_eq": len({v["eq"] for v in CHANNEL_VOICE_MATRIX.values()})}
