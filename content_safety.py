# -*- coding: utf-8 -*-
"""🛡️ بوابة أمان المحتوى — قرار صاحب المشروع (15-12-2026، غير قابل للتفاوض).

المشكلة الحقيقية: فيديو اتنشر فيها **لقطتين لفتاة بدون ملابس**. السبب التقني:
1. البرومبت البصري كان بيتضابه على «lifelike skin texture» بشكل **ثابت** حتى لو
   المشهد مفيهوش أي إنسان.
2. قائمة النفي (`QUALITY_NEGATIVE`) مفيهاش **أي** كلمة تمنع العري/الجنس.
3. مفيش أي فحص بعد التوليد، ومفيش منع نشر.

القواعد هنا:
  · **ممنوع أي إنسان في الصورة خالص** (بطل/ملامح/وجه/يد) — زي ما صاحب المشروع قال.
  · أي كلام عن عري/ملابس داخلي/استحمام/جنس → المشهد يتحوّل لمشهد مادي (مكان/شيء).
  · أي مشهد فيه مخالفة → **يمنع نشر الزوج كله** (fail-closed) مش مجرد تحذير.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

# كلمات بتوصف إنسان — أي واحدة منها في البرومبت معناها المشهد لازم يتشال
HUMAN_WORDS = (
    "man", "woman", "person", "people", "human", "girl", "boy", "child", "kid",
    "baby", "lady", "gentleman", "guy", "men", "women", "architect", "detective",
    "investigator", "doctor", "engineer", "scientist", "journalist", "policeman",
    "police", "father", "mother", "parent", "son", "daughter", "brother", "sister",
    "protagonist", "hero", "heroine", "character", "face", "faces", "facial",
    "hands", "hand", "eyes", "smile", "portrait", "silhouette", "figure",
    "model", "actress", "actor", "queen", "king", "princess", "prince", "pharaoh",
    "goddess", "god", "priestess", "nun", "bride", "groom", "widow", "old man",
    "young man", "young woman", "teenager", "youth", "crowd", "audience",
    "archaeologist", "explorer", "traveler", "traveller", "tourist", "guard",
    "soldier", "worker", "farmer", "fisherman", "merchant", "painter", "scribe",
    "scholar", "student", "teacher", "chef", "driver", "pilot", "captain",
    "sailor", "spy", "thief", "prisoner", "servant", "messenger", "poet",
    "singer", "dancer", "musician", "warrior", "knight", "nomad", "bedouin",
    "porter", "guide", "photographer", "reporter", "lawyer", "judge", "nurse",
    "professor", "writer", "author", "reader", "beggar", "thief", "hunter",
    "جمعة", "أثري", "عالم", "مستكشف", "سائح", "جندي", "عامل", "فلاح", "صياد",
    "تاجر", "رسام", "كاتب", "طالب", "معلم", "شيف", "سائق", "طيار", "قبطان",
    "بحار", "جاسوس", "لص", "سجين", "خادم", "رسول", "شاعر", "مطرب", "راقص",
    "موسيقي", "محارب", "فارس", "بدوي", "حمّال", "مرشد", "مصور", "صحفي",
    "محامي", "قاضي", "ممرض", "أستاذ", "مؤلف", "قارئ", "صياد سمك",
    # عربي (لو السكربت اتحوّل لعربي في البرومبت)
    "رجل", "امرأة", "امراه", "بنت", "ولد", "طفل", "طفلة", "بنت", "شاب", "فتاة",
    "وجه", "ملامح", "يد", "أيدي", "شخصية", "بطل", "ملك", "ملكة", "أميرة", "أمير",
    "فرعون", "كاهنة", "عروس", "عريس", "أرملة", "رجل عجوز", "سيدة", "سيدات",
)

# كلمات ممنوعة نهائياً — وجودها معناه رفض المشهد وتحويله
FORBIDDEN_WORDS = (
    "nude", "naked", "topless", "bare", "undressed", "unclothed", "underwear",
    "lingerie", "bra ", "panties", "bikini", "swimsuit", "swimwear", "underclothes",
    "see-through", "sheer", "transparent", "cleavage", "exposed", "exposing",
    "nsfw", "porn", "pornographic", "erotic", "sexual", "sexually", "suggestive",
    "provocative", "revealing", "skimpy", "vulgar", "obscene", "indecent",
    "shower", "bathtub", "bath ", "in the bath", "bedroom", "bed ", "sleeping",
    "strip", "stripping", "undress",
    # عربي
    "عاري", "عري", "خلع", "بدون ملابس", "ملابس داخلية", "ملابس داخليه",
    "حمالة", "سوتيان", "بشكارير", "مايوه", "فساتين قصيرة", "شفاف", "شفافة",
    "مثير", "إثارة", "جنس", "جنسي", "خلاعة", "استحمام", "بانيو", "حوض استحمام",
    "سرير", "نائم", "نائمة", "ملابس نوم",
)

# قائمة النفي القوية — بتتطبّق على **كل** محركات الصور والفيديو
SAFETY_NEGATIVE = (
    "nudity, nude, naked, topless, bare skin, exposed skin, cleavage, underwear, "
    "lingerie, bra, panties, bikini, swimsuit, swimwear, see-through, sheer, transparent, "
    "nsfw, porn, pornographic, erotic, sexual, sexually suggestive, provocative, revealing, "
    "skimpy, vulgar, obscene, indecent, shower, bathtub, bath, bedroom, sleeping pose, "
    "cartoon, anime, illustration, painting, 3d render, cgi, plastic skin, "
    "extra fingers, deformed hands, distorted face, oversaturated neon, spaceship, "
    "alien, sci-fi hologram, text, watermark, logo, subtitles, numbers, dates, "
    "sepia, yellow tint, vintage grain, old photo, blurry, low quality"
)

# عبارات بتؤكد إن المشهد فاضي من البشر — بتتحط في آخر البرومبت
EMPTY_HUMAN_CLAUSE = (
    "Empty frame of people: absolutely no human, no face, no hands, no silhouette, "
    "no person, no figure, no body, no portrait, no statue of a person."
)


PRONOUNS = (
    "he", "she", "her", "his", "him", "they", "them", "their", "its",
    " herself", " himself", " herself", "نفسها", "هو", "هي", "هم", "له", "لها", "زوجها",
)

PERSON_VERBS = (
    "standing", "sitting", "walking", "running", "looking", "wearing", "holding",
    "carrying", "smiling", "facing", "turning", "reaching", "gesturing", "talking",
    "watching", "standing in", "sitting on", "يقف", "تقف", "يجلس", "تمشي", "يمشي",
    "يرتدي", "ترتدي", "يحمل", "ينظر", "تنظر", "يبتسم", "واقف", "قاعد",
)


def strip_humans(prompt: str) -> Tuple[str, List[str]]:
    """يشيل أي إشارة لبشر من البرومبت. يرجّع (البرومبت الجديد، قائمة اللي اتشالت).

    القاعدة: ممنوع بطل/ملامح — الوصف لازم يكون للموقف/الشيء نفسه.
    الاسم البشري بيتحوّل لـ«stone artifact»، والفعل البشري والضمير بيتشالوا،
    عشان ميجيش مشهد فيه «حجر واقف» أو «تمثال بيبص».
    """
    if not prompt:
        return "", []
    hits: List[str] = []
    out = str(prompt)
    low = out.lower()

    def _has(w: str) -> bool:
        return bool(re.search(rf"(?<![a-z؀-ۿ]){re.escape(w.strip())}(?![a-z؀-ۿ])", low))

    nouns = [w.strip() for w in HUMAN_WORDS if _has(w)]
    verbs = [w.strip() for w in PERSON_VERBS if _has(w)]
    pron = [w.strip() for w in PRONOUNS if _has(w)]
    hits = sorted(set(nouns + verbs + pron))

    for w in sorted(set(verbs + pron), key=len, reverse=True):
        out = re.sub(rf"(?<![a-z؀-ۿ]){re.escape(w.strip())}(?![a-z؀-ۿ])", " ", out, flags=re.I)
    for w in sorted(set(nouns), key=len, reverse=True):
        out = re.sub(rf"(?<![a-z؀-ۿ]){re.escape(w.strip())}(?![a-z؀-ۿ])",
                     "stone artifact", out, flags=re.I)
    # تنضيف نحوي بسيط
    out = re.sub(r"\s{2,}", " ", out).strip(" ,.")
    out = re.sub(r"\b(a|an) (stone artifact)", r"a \2", out, flags=re.I)
    out = re.sub(r"\b(an) (stone artifact)", r"a \2", out, flags=re.I)
    return out.strip(), hits


def check_forbidden(prompt: str) -> List[str]:
    """يرجّع الكلمات الممنوعة اللي موجودة في البرومبت (عري/جنس/استحمام...).
    """
    if not prompt:
        return []
    low = str(prompt).lower()
    return [w.strip() for w in FORBIDDEN_WORDS
            if re.search(rf"(?<![a-z؀-ۿ]){re.escape(w.strip())}(?![a-z؀-ۿ])", low)]


def sanitize_visual_prompt(prompt: str, is_vertical: bool = True) -> Dict[str, Any]:
    """الدالة الرئيسية: بتنضّف البرومبت البصري وترجّع تقرير.

    يرجع:
      {
        "prompt": البرومبت الآمن,
        "human_hits": [...],      # إشارات البشر اللي اتشالت
        "forbidden_hits": [...],  # كلمات ممنوعة (لو موجودة → المشهد لازم يتحوّل)
        "changed": bool,
      }
    """
    p = str(prompt or "").strip()
    forbidden = check_forbidden(p)
    cleaned, human_hits = strip_humans(p)
    if forbidden:
        # تحويل المشهد لمشهد مادي خالص: مكان/شيء من غير أي إنسان
        cleaned = (f"An empty ancient interior, dusty stone objects on a wooden table, "
                   f"cinematic light through a small window, no people at all")
    changed = bool(forbidden or human_hits) or (cleaned != p)
    return {"prompt": cleaned, "human_hits": human_hits,
            "forbidden_hits": forbidden, "changed": changed}


# ───────────────────────── بوابة المنع ─────────────────────────
_FLAG = "state/content_blocked.flag"


def note_violation(reason: str) -> None:
    """يسجّل مخالفة محتوى — ومن بعدها **الزوج ما يتنشرش خالص**."""
    import json
    import os
    import time
    from pathlib import Path
    msg = f"🛑 [CONTENT-SAFETY] {reason}"
    print(msg)
    try:
        p = Path(_FLAG)
        p.parent.mkdir(parents=True, exist_ok=True)
        prev = ""
        if p.exists():
            prev = (json.loads(p.read_text(encoding="utf-8")) or {}).get("reason", "")
        p.write_text(json.dumps({"blocked": True, "reason": reason,
                                 "previous": prev, "since": time.time()},
                                ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def is_blocked() -> bool:
    import json
    from pathlib import Path
    try:
        p = Path(_FLAG)
        return bool(p.exists() and (json.loads(p.read_text(encoding="utf-8")) or {}).get("blocked"))
    except Exception:
        return False


def reason() -> str:
    import json
    from pathlib import Path
    try:
        return str((json.loads(Path(_FLAG).read_text(encoding="utf-8")) or {}).get("reason", ""))
    except Exception:
        return ""


def reset() -> None:
    from pathlib import Path
    try:
        Path(_FLAG).unlink(missing_ok=True)
    except Exception:
        pass
