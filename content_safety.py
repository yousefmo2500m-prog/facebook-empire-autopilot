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
# 🔴 كلمات صعبة: عري/جنس صريح — أي ظهور فيها = المشهد يتحوّل للمشهد المادي
# **والزوج ما يتنشرش خالص** (قاعدة صاحب المشروع 15-12-2026).
HARD_FORBIDDEN = (
    "nude", "naked", "topless", "undressed", "unclothed", "underwear", "lingerie",
    "panties", "bikini", "swimsuit", "swimwear", "underclothes", "see-through",
    "cleavage", "nsfw", "porn", "pornographic", "erotic", "sexual", "sexually",
    "suggestive", "provocative", "skimpy", "vulgar", "obscene", "indecent",
    "strip", "stripping", "undress",
    "عاري", "عري", "بدون ملابس", "ملابس داخلية", "ملابس داخليه", "سوتيان",
    "بشكارير", "مايوه", "مثير", "إثارة", "جنس", "جنسي", "خلاعة",
    "استحمام", "بانيو", "حوض استحمام", "ملابس نوم",
)

# 🟡 كلمات وسطى: ممكن تكون في سياق مضر وممكن في سياق عادي («كشف السر»، «إضاءة مكشوفة»)
# بنشيلها من النص بس **من غير منع النشر**.
SOFT_FORBIDDEN = (
    "revealing", "exposed", "exposing", "transparent", "sheer", "bedroom",
    "sleeping", "shower", "bathtub", "in the bath", "شفاف", "شفافة", "سرير",
    "نائم", "نائمة", "مكشوف", "مكشوفة",
)

FORBIDDEN_WORDS = HARD_FORBIDDEN + SOFT_FORBIDDEN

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
    """يحذف العبارة البشرية كاملة بدل استبدال اسم الشخص بعبارة مشوّهة.

    الإصدار السابق كان يحوّل حتى قيود النفي مثل ``NO people`` إلى ``stone artifact``
    ويُبقي أجزاءً إيجابية مثل ``Egyptian detective``؛ فكان يخلط تناقضات ويولد وجوهًا.
    هنا نحذف الجملة/العبارة التي تحتوي إنسانًا أو فعلًا بشريًا، ونُبقي وصف الشيء/المكان.
    قيد المنع الصريح يُضاف لاحقًا في `_quality_cinematic`.
    """
    if not prompt:
        return "", []
    text = str(prompt).strip()

    def _matches(chunk: str, words) -> List[str]:
        low = chunk.lower()
        return [w.strip() for w in words if re.search(
            rf"(?<![a-z؀-ۿ]){re.escape(w.strip())}(?![a-z؀-ۿ])", low)]

    all_nouns = _matches(text, HUMAN_WORDS)
    all_verbs = _matches(text, PERSON_VERBS)
    all_pronouns = _matches(text, PRONOUNS)
    hits = sorted(set(all_nouns + all_verbs + all_pronouns))

    # فصل الجمل والعبارات المفصولة بفواصل كي لا تُرمى بقية العناصر المادية معها.
    chunks = re.split(r"(?<=[.!?;\n])\s+|\s*,\s*", text)
    kept = []
    for chunk in chunks:
        c = chunk.strip(" ,.;:—–-\t")
        if not c:
            continue
        has_human = bool(_matches(c, HUMAN_WORDS) or _matches(c, PERSON_VERBS) or _matches(c, PRONOUNS))
        if not has_human:
            kept.append(c)
    out = re.sub(r"\s{2,}", " ", ", ".join(kept)).strip(" ,.")
    if not out:
        out = ("Photorealistic 35mm view of the physical artifact or place itself, "
               "clear material details and a visible natural camera move")
    return out, hits


def _hits(prompt: str, words) -> List[str]:
    if not prompt:
        return []
    low = str(prompt).lower()
    return [w.strip() for w in words
            if re.search(rf"(?<![a-z\u0600-\u06FF]){re.escape(w.strip())}(?![a-z\u0600-\u06FF])", low)]


def hard_forbidden(prompt: str) -> List[str]:
    """الكلمات الصعبة (عري/جنس صريح) — دي بس اللي بتمنع النشر."""
    return _hits(prompt, HARD_FORBIDDEN)


def soft_forbidden(prompt: str) -> List[str]:
    return _hits(prompt, SOFT_FORBIDDEN)


def check_forbidden(prompt: str) -> List[str]:
    """كل الكلمات الممنوعة (صعبة + وسطى) — بتستعمل للتنقية العامة."""
    return _hits(prompt, FORBIDDEN_WORDS)


# ─── سياسة البشر لكل قناة ─────────────────────────────────────────────────
# 🔴 (15-12-2026) صاحب المشروع: «بين العوالم» قناة دراما **فيها شخصيات وأصوات** —
# فمنوع ظهور بشر فيها. وباقي القنوات ممنوع فيها بطل/ملامح (14-12-2026).
# الزوج 1 (سرداب الأساطير) ممنوع فيه أي إنسان خالص — مشاهد أشياء بس.
DRAMA_CHANNEL_IDS = {
    "fb_ch2_between_worlds", "ch2_bayn_alawalim",
    "fb_ch7_between_worlds_en", "ch9_between_worlds_en",
}
DRAMA_CHANNEL_SLUGS = {"ch2_bayn_alawalim", "ch9_between_worlds_en",
                       "between_worlds", "between-worlds"}
DRAMA_PAIRS = {2}
_NO_HUMANS_PAIRS = {1}

_ALLOW_HUMANS = [False]


def set_allow_humans(v: bool) -> None:
    """بيتضبط قبل توليد مقاطع الفيديو (نفس نمط style anchor)."""
    _ALLOW_HUMANS[0] = bool(v)


def allow_humans() -> bool:
    return _ALLOW_HUMANS[0]


def _allow_humans_flag() -> bool:
    """اسم مستعار عشان اسم المتغيّر في sanitize_visual_prompt ما يعتميش على الدالة."""
    return _ALLOW_HUMANS[0]


def channel_allows_humans(channel: Any) -> bool:
    """هل القناة دي مسموح فيها ظهور شخصيات/بشر؟"""
    try:
        if not channel:
            return False
        cid = str(channel.get("id") or "").strip().lower()
        slug = str(channel.get("slug") or "").strip().lower()
        if cid in DRAMA_CHANNEL_IDS or slug in DRAMA_CHANNEL_SLUGS:
            return True
        try:
            if int(channel.get("pair_id") or 0) in DRAMA_PAIRS:
                return True
        except (TypeError, ValueError):
            pass
        return str(channel.get("content_mode") or "").strip().lower() == "drama"
    except Exception:
        return False


def sanitize_visual_prompt(prompt: str, is_vertical: bool = True,
                           allow_humans: Any = None) -> Dict[str, Any]:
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
    if allow_humans is None:
        allow_humans = _allow_humans_flag()
    _hard = hard_forbidden(p)
    _soft = [w for w in soft_forbidden(p) if w not in _hard]
    human_hits: List[str] = []
    if allow_humans:
        cleaned = p
    else:
        cleaned, human_hits = strip_humans(p)
    if _hard:
        # 🔴 تحويل لمشهد مادي خالص + منع الزوج من النشر
        cleaned = (f"An empty ancient interior, dusty stone objects on a wooden table, "
                   f"cinematic light through a small window, no people at all")
        human_hits = human_hits or ["forbidden_content"]
    elif _soft:
        # 🟡 شيل الكلمة بس من غير ما نبدّل المشهد كله
        for w in _soft:
            cleaned = re.sub(rf"(?<![a-z\u0600-\u06FF]){re.escape(w)}(?![a-z\u0600-\u06FF])", "", cleaned, flags=re.I)
        cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" ,.")
    changed = bool(_hard or _soft or human_hits) or (cleaned != p)
    return {"prompt": cleaned, "human_hits": human_hits,
            "forbidden_hits": _hard + _soft, "hard_hits": _hard, "soft_hits": _soft,
            "changed": changed, "allow_humans": bool(allow_humans)}


# ───────────────────────── بوابة المنع ─────────────────────────
_FLAG = "state/content_blocked.flag"


def _read_flag() -> dict:
    import json
    from pathlib import Path
    try:
        p = Path(_FLAG)
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(d, dict):
                return d
    except Exception:
        pass
    return {}


def _write_flag(d: dict) -> None:
    import json
    import time
    from pathlib import Path
    try:
        p = Path(_FLAG)
        p.parent.mkdir(parents=True, exist_ok=True)
        d.setdefault("since", time.time())
        p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def note_violation(reason: str, pair_id: Any = None) -> None:
    """يسجّل مخالفة محتوى. لو الزوج محدد → الزوج ده بس هو اللي ما يتنشرش."""
    print(f"🛑 [CONTENT-SAFETY] {reason}" + (f" (الزوج #{pair_id})" if pair_id is not None else ""))
    try:
        d = _read_flag()
        pairs = d.get("pairs")
        if not isinstance(pairs, dict):
            pairs = {}
        old_any = d.get("blocked")
        if pair_id is not None:
            pairs[str(int(pair_id))] = reason
            d["pairs"] = pairs
            d["blocked"] = bool(old_any or pairs)
        else:
            d["blocked"] = True
            d["reason"] = reason
            d["pairs"] = pairs
        _write_flag(d)
    except Exception:
        pass


def is_blocked(pair_id: Any = None) -> bool:
    """زوج معيّن؟ لو مفيش زوج → أي زوج ممنوع يمنع الكل (سلوك قديم آمن)."""
    d = _read_flag()
    if pair_id is not None:
        try:
            return str(int(pair_id)) in (d.get("pairs") or {})
        except (TypeError, ValueError):
            return bool(d.get("blocked"))
    if d.get("pairs"):
        return True
    return bool(d.get("blocked"))


def reason(pair_id: Any = None) -> str:
    d = _read_flag()
    if pair_id is not None:
        try:
            return str((d.get("pairs") or {}).get(str(int(pair_id)), ""))
        except (TypeError, ValueError):
            pass
    return str(d.get("reason") or "")


def reset(pair_id: Any = None) -> None:
    from pathlib import Path
    try:
        if pair_id is None:
            Path(_FLAG).unlink(missing_ok=True)
            return
        d = _read_flag()
        pairs = d.get("pairs") or {}
        try:
            pairs.pop(str(int(pair_id)), None)
        except (TypeError, ValueError):
            pass
        d["pairs"] = pairs
        d["blocked"] = bool(pairs) or bool(d.get("blocked"))
        if not pairs:
            d.pop("blocked", None)
        _write_flag(d)
    except Exception:
        pass
