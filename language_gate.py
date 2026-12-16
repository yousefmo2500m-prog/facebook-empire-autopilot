# -*- coding: utf-8 -*-
"""بوابة اللغة — تضمن إن كل نص بيتظهر للجمهور في لغة القناة بالظبط.

المشكلة اللي بتحلها (صاحب المشروع 15-12-2026):
- الفيديو الإنجليزي كان بيطلع آخره (وشاشة النهاية) **بالعربي** لأن الكود كان بيحدّد
  اللغة عن طريق «هل فيه حرف عربي في الشارة/الحوار» بدل ما يسأل القناة نفسها.
- العنوان والتعليق المثبت كانوا بيتكتبوا بلغتين مختلفتين في القناة الواحدة.

القواعد:
- القناة `ar` → ممنوع أي شيء فيها بلا عربي خالص في العنوان/الوصف/التعليق المثبت.
- القناة `en` → **ممنوع أي حرف عربي** في العنوان/الوصف/التعليق المثبت/نص الغلاف.
- أي مخالفة → تُصلَح من بديل متاح، أو تُمنع عملية النشر مع رسالة دقيقة.
"""

import re
from typing import Any, Dict, List, Optional, Tuple

AR_RE = re.compile(r"[؀-ۿﭐ-﷿ﹰ-﻿]")


def has_arabic(text: Any) -> bool:
    return bool(AR_RE.search(str(text or "")))


def lang_of(text: Any) -> str:
    return "ar" if has_arabic(text) else "en"


def pure(text: Any, lang: str) -> Tuple[bool, str]:
    """يرجّع (النص سليم للغة دي؟، النص بعد التصحيح إن أمكن)."""
    t = str(text or "").strip()
    if lang == "ar":
        return (has_arabic(t), t)
    return (not has_arabic(t), t)


# ─── التعليق المثبت: اللي بيجيب تفاعل فعلي ───────────────────────────────
GENERIC_COMMENT_RE = re.compile(
    r"(اكتب رأيك|قول رأيك|شاركنا برأيك|اكتب تحليلك|رأيك ايه|رأيك إيه|"
    r"write your opinion|share your thoughts|drop your theory|what do you think|"
    r"leave a comment|comment below)",
    re.I,
)


def is_generic_comment(text: Any) -> bool:
    return bool(GENERIC_COMMENT_RE.search(str(text or "")))


def choice_question(lang: str) -> str:
    """سؤال الاختيارات فقط (للـCTA على الفيديو)."""
    if lang == "ar":
        return "تهرب 🏃 ولا تواجه 👀؟ اكتب (هروب) أو (مواجهة)"
    return "RUN 🏃 or FIGHT 👀? DROP 'RUN' OR 'FIGHT' BELOW!"


def choice_comment(lang: str, title: str = "") -> str:
    """سؤال باختيارات — بيشجّع الرد حتى من غير كتابة (صاحب المشروع 15-12-2026)."""
    t = str(title or "").strip()
    # عنوان العنوان لايكونش بلغة مخالفة — وإلا بوابة اللغة هترفض التعليق نفسه
    if t and lang_of(t) != lang:
        t = ""
    if lang == "ar":
        q = "لو كنت مكانه في لحظة المواجهة الأخيرة.. تهرب 🏃 ولا تواجه 👀؟"
        tail = "اكتب (هروب) أو (مواجهة) — وأول 10 إجابات هنرد عليهم في الجزء الثاني 🔥"
        return f"{t}\n\n{q}\n{tail}" if t else f"{q}\n{tail}"
    q = "If you were in his place at the final moment — RUN 🏃 or FIGHT 👀?"
    tail = "Drop 'RUN' or 'FIGHT' below — we reply to the first 10 answers in Part 2 🔥"
    return f"{t}\n\n{q}\n{tail}" if t else f"{q}\n{tail}"


def resolve_field(
    value: Any,
    lang: str,
    alternatives: Optional[List[Any]] = None,
    fallback: str = "",
) -> Tuple[str, bool, str]:
    """يختار نص مطابق لغة القناة. يرجّع (النص، اتصلح؟، رسالة).

    الأولوية: القيمة الحالية لو سليمة، وبعدين البدائل، وبعدين الـfallback.
    """
    alts = [a for a in (alternatives or []) if str(a or "").strip()]
    for cand in [value] + alts + ([fallback] if fallback else []):
        t = str(cand or "").strip()
        if not t:
            continue
        ok, _ = pure(t, lang)
        if ok:
            return t, (cand is not value), ""
    return "", False, f"no_{lang}_text_available"


def audit_channel_texts(
    lang: str,
    title: str = "",
    description: str = "",
    pinned: str = "",
    cover_text: str = "",
) -> List[Dict[str, str]]:
    """يفحص كل النصوص العامة. يرجّع قائمة مخالفات."""
    out: List[Dict[str, str]] = []
    for field, val in (("title", title), ("description", description),
                       ("pinned_comment", pinned), ("cover_text", cover_text)):
        v = str(val or "").strip()
        if not v:
            continue
        ok, _ = pure(v, lang)
        if not ok:
            out.append({
                "field": field,
                "lang": lang,
                "found": lang_of(v),
                "sample": v[:60],
            })
    return out


def assert_or_fix(
    lang: str,
    title: Any = "",
    description: Any = "",
    pinned: Any = "",
    cover_text: Any = "",
    alternatives: Optional[Dict[str, List[Any]]] = None,
) -> Dict[str, Any]:
    """يفحص ويصلّح. يرجّع dict فيها القيم النهائية + المخالفات + هل فيه مانع."""
    alts = alternatives or {}
    fixed: Dict[str, Any] = {}
    violations = audit_channel_texts(lang, title, description, pinned, cover_text)
    blocking = False
    for field, cur in (("title", title), ("description", description),
                       ("pinned_comment", pinned), ("cover_text", cover_text)):
        c = str(cur or "").strip()
        if c:
            ok, _ = pure(c, lang)
            if ok:
                fixed[field] = c
                continue
        txt, changed, msg = resolve_field(
            c, lang, alts.get(field), fallback="" if field != "pinned_comment" else choice_comment(lang, str(title or "")))
        if not txt:
            blocking = True
            fixed[field] = ""
            continue
        fixed[field] = txt
        if changed and c:
            violations.append({"field": field, "lang": lang, "action": "auto_fixed", "to": txt[:60]})
    return {"ok": not blocking, "values": fixed, "violations": violations, "blocking": blocking}
