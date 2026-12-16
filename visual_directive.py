# -*- coding: utf-8 -*-
"""🎥 توجيه الأسلوب البصري لكل زوج قنوات — صاحب المشروع حدد الاتجاه (14-12-2026):

1. مفيش «بطل» ولا ملامح شخص في الكادر — المشاهد لعناصر وأشياء ومواقف مبهرة.
2. قناة «سرداب الأساطير» (الزوج 1): **ممنوع أي إنسان خالص** — مشاهد أشياء أثرية
   عالية الجودة بتتحول بشكل سحري/فيزيائي مبهر (مثال صاحب المشروع: صولجان يلمس
   حجر فيحوله لحديد ذهب تدريجياً حتى يتبخر).
3. الكاميرا تتحرك حقيقة (مطاردة/طيران/كشف) — مش زوم ثابت على صورة.
4. كل المشاهد مولّدة بالذكاء الاصطناعي — ممنوع Pixabay أو أي ستوك.
"""
from __future__ import annotations

from typing import Any, Dict

# لكل زوج: هل مسموح بظهور بشر؟
NO_PEOPLE_PAIRS = {1}          # سرداب الأساطير: ممنوع أي إنسان خالص
SITUATION_PAIRS = {2, 3, 4, 5, 6, 7}   # مواقف وأشياء، ممنوع وش البطل كموضوع

# بصمة بصرية لكل زوج (بالإنجليزية للـ prompt + بالعربي للتوجيه)
PAIR_VISUAL_SIGNATURE = {
    1: {
        "en": ("hyper-detailed ancient artifact or relic as the SOLE subject of the frame, "
               "undergoing a visible magical-physical transformation (rock turning to gold grain by "
               "grain and crumbling to dust, metal blooming with light, sand reshaping into a monument), "
               "volumetric god-rays, macro textures, museum-grade cinematic lighting, NO people, NO faces, "
               "NO hands, NO text"),
        "ar": ("المشهد كله لقطة على **شيء/أثر عتيق** بس — مفيش أي إنسان ولا وش ولا إيد خالص. "
               "الشيء بيتحول قدام الكاميرا بطريقة مبهرة (حجر بيصير دهب حبة حبة ويتبخر، "
               "معدن بيزهر بنور، رمل بيتكون كمعلم). لقطات ماكرو عالية الجودة بإضاءة المتحف."),
    },
    2: {
        # 🔴 (15-12-2026) صاحب المشروع: «بين العوالم» قناة **دراما فيها شخصيات
        # وأصوات** — ظهور ممثلين فيها مسموح (ومطلوب)، بس ممنوع عري/جنس نهائياً.
        "en": ("live-action dramatic series scene with actors and characters in a haunting "
               "situational shot of the impossible event — a doorway, a threshold, a shifting room — "
               "cinematic Egyptian drama lighting, fully clothed actors, no text"),
        "ar": ("مشهد دراما حيّة بممثلين وشخصيات في موقف خارق (بوابة، عتبة، غرفة بتتغير)، "
               "إضاءة درامية مصرية، الممثلين بملابس كاملة — ممنوع عري/جنس نهائياً."),
    },
    3: {
        "en": ("real historical site or artefact photographed cinematically — carved stone, excavation "
               "layers, ancient tools — with real textures and scale, no invented characters, no text"),
        "ar": "مشاهد أثرية حقيقية: حجر منقوش، طبقات حفائر، أدوات قديمة — بلا شخصيات مخترعة.",
    },
    4: {
        "en": ("a declassified document, evidence bag, sealed file or locked drawer as the subject, "
               "forensic macro detail, no hero face, no text overlays"),
        "ar": "المشهد للملف/الوثيقة/الدليل المادي نفسه بتفاصيل ماكرو — مفيش وش بطل.",
    },
    5: {
        "en": ("a cosmic-scale phenomenon or laboratory apparatus — nebula, particle trail, lens, "
               "holographic readout — awe-inspiring scale, no people, no text"),
        "ar": "مشهد ظاهرة كونية أو جهاز مختبر مبهرة — مفيش بشر.",
    },
    6: {
        "en": ("an everyday Egyptian object or place where something impossible is happening — "
               "a kettle, a mirror, a doorway — situational tension, no hero close-up, no text"),
        "ar": "مشهد الشيء/المكان اللي بيحصل فيه المستحيل — مفيش وش بطل.",
    },
    7: {
        "en": ("the small decisive clue object (a watch, a fingerprint, a receipt) in extreme macro, "
               "forensic realism, no hero face, no text"),
        "ar": "مشهد الدليل الصغير (ساعة، بصمة، فاتورة) بماكرو تحقيلي — مفيش وش بطل.",
    },
}


def pair_of(channel: Dict[str, Any]) -> int:
    try:
        return int(channel.get("pair_id") or 0)
    except (TypeError, ValueError):
        return 0


def visual_directive(channel: Dict[str, Any], lang: str = "ar") -> str:
    """نص التوجيه البصري اللي بيتحقن في برومبت القصة."""
    p = pair_of(channel)
    sig = PAIR_VISUAL_SIGNATURE.get(p)
    if not sig:
        return ""
    body = sig["ar"] if str(lang).lower().startswith("ar") else sig["en"]
    if p in NO_PEOPLE_PAIRS:
        head = ("🔴 القاعدة الحاسمة (صاحب المشروع): ممنوع أي إنسان في أي مشهد خالص — "
                "لا وش، لا إيد، لا ظهر، لا ظل إنسان. الكادر فيه **شيء/أثر عتيق بس**.\n")
    elif p == 2:
        head = ("🟢 قناة «بين العوالم» دراما فيها شخصيات وأصوات — **ظهور ممثلين مسموح ومطلوب**، "
                "بشرط ملابس كاملة. 🔴 ممنوع نهائياً: أي عري/جنس/ملابس داخلية/استحمام.\n")
    else:
        head = ("🔴 القاعدة الحاسمة (صاحب المشروع): مفيش «بطل» ولا ملامح شخص في الكادر. "
                "كل مشهد يكون **موقف أو شيء مبهر** — ممنوع وش بطل قريب كمحتوى المشهد.\n")
    return head + f"🎥 بصمة المشهد: {body}\n"


def sanitize_visual_prompt(prompt: str, channel: Dict[str, Any]) -> str:
    """شبكة أمان: يشيل أي إشارة لبطل/وش/إيد من الـ visual_prompt المولّد."""
    p = str(prompt or "").strip()
    if not p:
        return p
    bad = [
        "protagonist", "the hero", "hero's", "hero face", "main character",
        "his face", "her face", "close-up of his face", "close-up of her face",
        "expressive face", "facial features", "وش البطل", "ملامح البطل", "بطل الفيلم",
    ]
    low = p.lower()
    for b in bad:
        if b in low:
            p = "cinematic situational shot, the event and the physical object only, " \
                "no people, no faces, no hands, no text — " + p
            break
    if pair_of(channel) in NO_PEOPLE_PAIRS:
        # الزوج 1: تأكيد قاطع
        p = "NO people, NO faces, NO hands, NO human silhouette. Only the ancient artefact/object. " + p
    elif pair_of(channel) == 2:
        # دراما: ممثلين مسموحين بس بملابس كاملة — ومنع جنسي صريح دايمًا
        p = "Fully clothed actors. Absolutely no nudity, no revealing clothing, no sexual content. " + p
    return p


def motion_prompt_block(channel: Dict[str, Any]) -> str:
    """حركة الكاميرا المطلوبة — динаاميكية، مش زوم ثابت."""
    return (
        "Camera must MOVE like a film: dolly-in, crane rise, orbital arc, tracking pass, "
        "or macro rack-focus pull. Never a static locked-off frame. The object itself also "
        "changes state inside the shot."
    )
