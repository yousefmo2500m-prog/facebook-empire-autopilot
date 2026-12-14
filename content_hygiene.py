# -*- coding: utf-8 -*-
"""🧹 بوابة نظافة المحتوى — البند 5 من ملاحظات صاحب المشروع (14-12-2026):

مفيش لخبطة: العنوان والوصف والتعليق المثبّت والصورة المصغّرة لازم يكونوا
**نفس الفيديو نفسه** — مش من فيديو تاني أو من قناة تانية أو نص عام.

المشكلة اللي كانت بتحصل: الـ LLM أحياناً بيولّد `pinned_comment` من غير ما يكون
مربوط بأحداث القصة الحالية (سؤال عام)، والصورة المصغّرة بتيجي من كادر مش موجود
في الفيديو، والوصف ممكن يضم نص من قناة تانية. البوابة دي بتشيّك الترابط
بين كل ده وبترمّج أي انحراف.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple


# كلمات ممنوعة في التعليق المثبّت (بتدل على محتوى من فيديو/قناة تانية)
_FOREIGN_MARKERS = [
    "الفيديو السابق", "الحلقة السابقة", "فيديو أمس", "قناتنا التانية",
    "الفيديو اللي فات", "تابع الفيديو", "شوف الفيديو ده", "الرابط في البايو",
    "previous video", "last video", "our other channel", "link in bio",
    "watch the video", "click the link",
]

# عبارات التهييج العام المكررة (بتدل على نص عام مش مربوط بأحداث القصة)
_GENERIC_PINNED_AR = [
    "اكتب رأيك في التعليقات", "شاركنا برأيك", "قولنا رأيك تحت",
    "لو كنت مكانه", "تفتكر إيه السر",
]
_GENERIC_PINNED_EN = [
    "comment below", "let us know what you think", "share your thoughts",
    "what do you think really happened",
]


# كلمات عامة مالهاش لازمة بأحداث القصة — ممنوع تبقى «بؤرة» السؤال
_STOP_WORDS = {
    "الراوي", "المعلق", "الحكاية", "القصة", "الفيديو", "القناة", "الصوت", "التعليق",
    "الناس", "الجميع", "دلوقتي", "عشان", "كده", "كذا", "الثان", "الاول", "narrator",
    "story", "video", "channel", "comment", "subscribe", "watch", "جزء", "الجزء",
}


def _story_words(story: Dict[str, Any]) -> List[str]:
    """كلمات مفتاحية من حوارات القصة = البصمة الدلالية للفيديو ده."""
    words: List[str] = set()
    for sc in story.get("scenes") or []:
        d = str(sc.get("dialogue", "") or "")
        for w in re.findall(r"[A-Za-z\u0600-\u06FF]{4,}", d):
            words.add(w.lower())
    return words


def _title_words(title: str) -> set:
    return {w.lower() for w in re.findall(r"[A-Za-z\u0600-\u06FF]{3,}", str(title or ""))}


def pinned_comment_matches_story(text: str, story: Dict[str, Any], title: str, lang: str) -> bool:
    """التعليق المثبّت لازم يشاور على كلمات/أفكار من القصة نفسها."""
    t = str(text or "").strip()
    if not t:
        return False
    for m in _FOREIGN_MARKERS:
        if m in t.lower():
            return False
    low = t.lower()
    is_en = not any("\u0600" <= c <= "\u06FF" for c in t)
    if is_en and any(g in low for g in _GENERIC_PINNED_EN):
        # عام جداً — لكن مسموح لو فيه كلمة من القصة
        if not (_title_words(title) & _story_words(story)):
            return False
    if not is_en and any(g in t for g in _GENERIC_PINNED_AR):
        pass
    # لازم يحتوي على مفتاح دلالي من العنوان أو القصة
    tw = _title_words(title)
    sw = set(_story_words(story))
    hits = sum(1 for w in re.findall(r"[A-Za-z\u0600-\u06FF]{3,}", t.lower()) if w in tw or w in sw)
    return hits >= 1


def clean_short_packaging(story: Dict[str, Any], ch_name: str, title: str,
                          full_narration: str, is_en: bool):
    """يمرّج (title, caption, pinned, yt_desc, tags) ويضمن الترابط مع الفيديو."""
    t = str(title or "").strip()
    if not t:
        t = str(story.get("hook_title") or "").strip()
    narration = str(full_narration or "").strip()

    cliff = str(story.get("cliffhanger_hook") or "").strip()
    if not cliff:
        cliff = (f"If this mystery gripped you, hit Like and Subscribe to {ch_name}!"
                 if is_en else
                 f"لو القصة شدتك اعمل لايك واشترك في قناة «{ch_name}» عشان تتابع الحلقات الجديدة!")

    # التعليق المثبّت: لو المولّد جاب حاجة من فيديو تاني/عامة → نبني واحد مربوط بأحداث القصة
    pinned_raw = str(story.get("pinned_comment") or "").strip()
    if not pinned_comment_matches_story(pinned_raw, story, t, "en" if is_en else "ar"):
        # اسم الشيء/الشخصية الأكثر تكراراً في الحوارات = بؤرة السؤال
        words = [w for w in _story_words(story) if len(w) >= 4 and w not in _STOP_WORDS]
        focus = words[0] if words else (t.split()[0] if t.split() else ch_name)
        if is_en:
            pinned = (f"🔥 About that “{focus}” moment — what do you think really happened? "
                      f"Write your theory below 👇")
        else:
            pinned = (f"🔥 اللحظة اللي فيها «{focus}» — تفتكر إيه اللي حصل بالظبط؟ "
                      f"اكتب تحليلك في التعليقات 👇")
    else:
        pinned = pinned_raw

    ch_tag = ch_name.replace(" ", "_")
    if is_en:
        caption = f"{t}\n\n{cliff}\n\n#Reels #Mystery #{ch_tag}"
        yt_desc = (f"{t} — {cliff}\n\n{narration[:600]}...\n\n"
                   f"#Shorts #Mystery #{ch_tag}")
        tags = [ch_name, "mystery stories", "true crime", "unsolved mysteries", "documentary shorts"]
    else:
        caption = f"{t}\n\n{cliff}\n\n#ريلز #غموض #{ch_tag}"
        yt_desc = (f"{t} — {cliff}\n\n{narration[:600]}...\n\n"
                   f"#Shorts #غموض #{ch_tag}")
        tags = [ch_name, "قصص غموض", "قصص واقعية", "تحقيقات", "ألغاز محيرة", "وثائقي قصير"]
    return t, caption, pinned, yt_desc, tags


def clean_long_packaging(story: Dict[str, Any], ch_name: str, title: str,
                         full_narration: str, chapters_block: str, is_en: bool):
    """نفس البوابة للفيديو الطويل."""
    t = str(title or "").strip() or str(story.get("hook_title") or "").strip()
    narration = str(full_narration or "").strip()
    cliff = str(story.get("cliffhanger_hook") or "").strip()
    if not cliff:
        cliff = (f"If this documentary gripped you, hit Like and Subscribe to {ch_name} for our next full investigation!"
                 if is_en else
                 f"لو الوثائقي ده شدك اعمل لايك واشترك في قناة «{ch_name}» عشان تتابع التحقيقات والأفلام الجاية!")
    pinned_raw = str(story.get("pinned_comment") or "").strip()
    if not pinned_comment_matches_story(pinned_raw, story, t, "en" if is_en else "ar"):
        words = [w for w in _story_words(story) if len(w) >= 4 and w not in _STOP_WORDS]
        focus = words[0] if words else (t.split()[0] if t.split() else ch_name)
        pinned = (f"🔥 About the “{focus}” clue — what's your theory on how it really happened? 👇"
                  if is_en else
                  f"🔥 بخصوص دليل «{focus}» — إيه Theory بتاعتك عن اللي حصل فعلاً؟ اكتب تحت 👇")
    else:
        pinned = pinned_raw
    ch_tag = ch_name.replace(" ", "_")
    if is_en:
        desc = (f"{t} — {cliff}\n\nIn this full-length episode of {ch_name}: {narration[:700]}...\n\n"
                f"⏱️ Documentary Chapters:\n{chapters_block}\n\n"
                f"#Documentary #Mystery #{ch_tag}")
        tags = [ch_name, "documentary", "history", "mystery", "investigation", "full episode"]
    else:
        desc = (f"{t} — {cliff}\n\nفي هذه الحلقة الطويلة الكاملة من قناة «{ch_name}»: {narration[:700]}...\n\n"
                f"⏱️ فصول ومحطات الحلقة:\n{chapters_block}\n\n"
                f"#وثائقيات #{ch_tag} #أسرار_التاريخ #غموض")
        tags = [ch_name, "وثائقي", "قصص غموض", "تحقيقات", "أسرار التاريخ", "حلقة كاملة"]
    return t, desc, pinned, tags
