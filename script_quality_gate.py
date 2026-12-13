# -*- coding: utf-8 -*-
"""
بوابة جودة السكربت — تمنع أي سكربت «فهرس أحداث» إنه يوصل للريندر.
تُفحص 5 حاجات حقيقية، ولو فيه مشكلة السكربت يترفض ويتعاد توليده.
"""
from __future__ import annotations
import re
from typing import Any, Dict, List, Optional, Tuple

FILLER_PATTERNS = [
    r"بعدين\s+حصل", r"وبعدها\s+حصل", r"وفي\s+النهاية", r"كما\s+نعلم",
    r"شوفوا\s+الصورة", r"على\s+الشاشة", r"في\s+هذا\s+الفيديو",
    r"أهلا\s+بكم", r"مرحبا\s+بكم",
]
# دقة أهم من العمومية: «facial features» في وصف البطل مش لقطة قريبة،
# و«face» وحدها كانت بتدي إنذارات كاذبة. بنقيس حجم اللقطة الحقيقي بس.
CLOSE_FACE_HINTS = [
    "close-up of", "closeup of", "close up of", "extreme close-up",
    "portrait shot", "face close-up", "close-up shot of the face",
    "stunned face", "face fills the frame", "لقطة قريبة من الوش",
]
FACE_EXCLUDE = [
    "facial features", "hands", "object", "macro", "insert", "wide",
    "establishing", "drone", "pov", "over-the-shoulder", "ots", "screen",
    "document", "map", "tool", "evidence",
]
EVENT_SUBJECT_HINTS = [
    "wide", "drone", "macro", "insert", "pov", "hands", "over-the-shoulder",
    "ots", "object", "screen", "control room", "map", "document", "tool",
]


def _ar_words(t: str) -> int:
    return len([w for w in re.split(r"\s+", (t or "").strip()) if w])


def check_script(story: Dict[str, Any], lang: str = "ar",
                 channel: Optional[Dict[str, Any]] = None) -> Tuple[bool, List[str], Dict[str, Any]]:
    """يرجع (ناجح؟, قائمة المشاكل, إحصائيات)"""
    problems: List[str] = []
    scenes = story.get("scenes") or []
    stats: Dict[str, Any] = {"scenes": len(scenes), "content_mode": ""}
    if channel is not None:
        try:
            from inspiration_policy import content_mode_for
            stats["content_mode"] = content_mode_for(channel)
        except Exception:
            pass

    if len(scenes) != 14:
        problems.append(f"عدد المشاهد {len(scenes)} بدل 14 — القصة مش مكتملة")

    # ① مدة الكلام التقديرية
    total_words = sum(_ar_words(s.get("dialogue", "")) for s in scenes)
    est_sec = total_words / 2.55  # سرعة راوي عربي طبيعية
    stats.update(words=total_words, est_seconds=round(est_sec, 1))
    if not (48 <= est_sec <= 62):
        problems.append(f"طول الكلام التقديري {est_sec:.0f} ثانية خارج نطاق 48-62")

    # ② قصة مش ملخص: لازم يكون فيه بطل/هدف/عقبة/تحوّل
    core = story.get("story_core") or {}
    missing_core = [k for k in ("protagonist", "want", "obstacle", "turn", "ending") if not str(core.get(k, "")).strip()]
    stats["story_core_missing"] = missing_core
    if len(missing_core) >= 2:
        problems.append(f"القصة ناقصة الأركان: {', '.join(missing_core)} — دي ملخص مش قصة")

    # ③ قصة متسلسلة: الكلام ماينفعش يبقى جمل منفصلة عن بعضها
    try:
        from story_brain import _is_duplicate_story  # noqa: F401
    except Exception:
        pass
    # كشف التكرار الرأسي: نفس بداية كل الجمل = فهرس
    starters = [re.split(r"\s+", s.get("dialogue", "").strip())[0] for s in scenes if s.get("dialogue")]
    if starters and len(set(starters)) < len(starters) * 0.5:
        problems.append("أغلب المشاهد بتبدأ بنفس الكلمة — ده أسلوب فهرس مش سرد")

    # ④ تنويع الكاميرا: ممنوع الوش القريب في أكتر من مشهدين
    close_faces = 0
    for s in scenes:
        vp = (str(s.get("visual_prompt", "")) + " " + str(s.get("shot_type", ""))).lower()
        subj = str(s.get("subject", "")).lower()
        if any(h in vp for h in CLOSE_FACE_HINTS) and not any(h in vp for h in FACE_EXCLUDE):
            close_faces += 1
    stats["close_face_shots"] = close_faces
    if close_faces > 2:
        problems.append(f"{close_faces} مشاهد فيهم وش البطل قريب (الحد 2) — المتفرج محتاج يشوف الحدث مش الوش")

    # ⑤ تنويع اللقطات
    cams = {str(s.get("camera", "")).strip() for s in scenes if s.get("camera")}
    stats["distinct_cameras"] = len(cams)
    if cams and len(cams) < 5:
        problems.append(f"تنويع الكاميرا ضعيف ({len(cams)} نوع) — محتاجين 5 على الأقل")

    # ⑥ ممنوع الكلام الحشو
    blob = " ".join(s.get("dialogue", "") for s in scenes)
    for pat in FILLER_PATTERNS:
        if re.search(pat, blob):
            problems.append(f"فيه عبارة حشو ممنوعة: {pat}")
            break

    # ⑦ ممنوع طلب لايك/اشتراك قبل المشهد الأخير (بيقطع القصة)
    cta = ("اعمل لايك", "اشترك", "اشتركوا", "سجّل", "subscribe", "like and", "follow us", "تابعونا")
    early_cta = []
    for i, sc_ in enumerate(scenes[:-1]):
        d = str(sc_.get("dialogue", ""))
        if any(c in d for c in cta):
            early_cta.append(i + 1)
    if early_cta:
        problems.append(f"طلب لايك/اشتراك في مشاهد {early_cta} — لازم في المشهد 14 بس")

    # ⑧ كل مشهد لازم يكون ليه visual_prompt حقيقي (مش فيه وش البطل بس)
    empty_vp = [i + 1 for i, s in enumerate(scenes) if len(str(s.get("visual_prompt", "")).strip()) < 25]
    if empty_vp:
        problems.append(f"مشاهد بدون وصف بصري كافي: {empty_vp}")

    # ⑨ فحص نوع المحتوى — بيتغير حسب القناة (وثائقي ولا خيال)
    _mode = str(stats.get("content_mode") or "").strip()
    if lang == "ar" and _mode == "documentary":
        blob_ar = " ".join(str(x.get("dialogue", "")) for x in scenes)
        has_year = bool(re.search(r"\b(1[0-9]{3}|20[0-2][0-9])\b|سنة\s+[أ-ي]+", blob_ar))
        has_number = bool(re.search(r"\b\d+\b|مليون|ألف|مية|تلات|عشر", blob_ar))
        REAL_PLACES = ["مصر", "سيوة", "الأقصر", "أسوان", "الإسكندرية", "بابل", "أنتويرب", "لندن",
                       "باريس", "روما", "الصين", "الهند", "العراق", "سوريا", "تركيا", "اليونان",
                       "إيطاليا", "فرنسا", "ألمانيا", "أمريكا", "السودان", "ليبيا", "فلسطين",
                       "ديرينكويو", "كابادوكيا", "أثينا", "اليمن", "مأرب", "طليطلة", "الفاتيكان",
                       "برلين", "موسكو", "طوكيو", "أنغكور", "البحر الميت", "النيل", "الصحرا"]
        has_place = any(pl in blob_ar for pl in REAL_PLACES)
        stats.update(has_year=has_year, has_number=has_number, has_place=has_place)
        missing = []
        if not has_year:
            missing.append("سنة محددة")
        if not has_place:
            missing.append("مكان حقيقي بالاسم")
        if not has_number:
            missing.append("رقم موثق")
        if missing:
            problems.append(f"مش وثائقي كفاية — ناقص: {', '.join(missing)}")

    if lang == "ar" and _mode == "fiction":
        # القناة خيال: ممنوع تدّعي إنها واقعة موثقة (مصداقية + حقوق)
        blob_f = " ".join(str(x.get("dialogue", "")) for x in scenes)
        FAKE_CLAIM = ["وثيقة رسمية", "ملف سري حقيقي", "أكدت المصادر", "سجل تاريخي موثق",
                      "حسب الوثائق", "بريطانيا وثقت", "الحكومة اعترفت"]
        false = [w for w in FAKE_CLAIM if w in blob_f]
        if false:
            problems.append(f"قناة خيال بس السكربت بيدّعي توثيق: {', '.join(false[:3])}")

    return (len(problems) == 0), problems, stats


# كلمات لو الجملة خلصت بيها تبقى مقطوعة ومش مفهومة
DANGLING = {
    "عن", "في", "من", "إلى", "على", "مع", "بس", "و", "أو", "اللي", "إن", "أن",
    "كان", "كانت", "ده", "دي", "هو", "هي", "مش", "ولا", "لحد", "حتى", "كإن",
    "جوه", "عشان", "علشان", "لأن", "زي", "بعد", "قبل", "عند", "لدى", "بين",
}


def trim_words(dialogue: str, max_words: int = 11) -> str:
    """يقصّر الجملة عند حد معنى كامل — مش عند عدد كلمات أعمى."""
    d = str(dialogue or "").strip()
    ws = d.split()
    if len(ws) <= max_words:
        return d

    # جرّب نقاط القطع الطبيعية الأول (فاصلة/شرطة) بعد 7 كلمات على الأقل
    for sep in ("،", "؛", ",", " - ", ".."):
        idx = d.find(sep)
        while idx != -1:
            head = d[:idx].strip()
            if 7 <= len(head.split()) <= max_words + 2:
                return head.rstrip(" .،,؛:!?…-") + "."
            idx = d.find(sep, idx + 1)

    # وإلا: اقصر تدريجياً لحد ما آخر كلمة تبقى كلمة معنى كامل
    n = min(max_words + 2, len(ws))
    while n >= 6:
        cand = ws[:n]
        last = cand[-1].strip(" .،,؛:!?…-")
        if last and last not in DANGLING:
            return " ".join(cand).rstrip(" .،,؛:!?…-") + "."
        n -= 1
    return " ".join(ws[:7]).rstrip(" .،,؛:!?…-") + "."


CTA_WORDS = ["اعمل لايك", "اعملوا لايك", "اشترك", "اشتركوا", "سجّل", "سجل",
             "subscribe", "like and", "follow us", "تابعونا", "تابعوا"]
def _cuta_cta_sentence(dialogue: str):
    """يشيل جملة طلب اللايك من نهاية الجملة، ويرجّع الباقي (أو None لو مفيش)."""
    d = str(dialogue or "")
    low = d
    # دور على علامة ترقيم قبل الطلب (نقطة/فاصلة/تعجب) ونقطع منها
    for c in CTA_WORDS:
        idx = low.find(c)
        while idx != -1:
            # لازم الطلب يكون في آخر الجملة (آخر 60 حرف) عشان مانقطعش الحكاية
            if idx >= len(d) - 70:
                head = d[:idx]
                head = re.sub(r"[\s.،,؛:!?…\-]+$", "", head).strip()
                if head:
                    return head + "."
                return None
            idx = low.find(c, idx + 1)
    return None


FILLER_RE = re.compile(r"(شوفوا\s+الصورة|على\s+الشاشة|في\s+هذا\s+الفيديو|أهلاً\s+بكم|مرحباً\s+بكم|كما\s+نعلم)[،,\s]*")


def autofix_script(story: Dict[str, Any]) -> Dict[str, Any]:
    """إصلاحات حتمية على السكربت: اللايك + الوش القريب + الحشو + الأرقام العشوائية."""
    scenes = story.get("scenes") or []
    if not scenes:
        return story

    # ⓪ تنظيف كل جملة: حشو + أرقام عشوائية طويلة
    for sc_ in scenes:
        d = str(sc_.get("dialogue", ""))
        d = FILLER_RE.sub("", d).strip()
        d = re.sub(r"\b\d{1,3}[_\-]\d{3,6}\b", "", d)     # 30093 / 27-28533
        d = re.sub(r"\b\d{5,}\b", "", d)                    # أرقام طويلة بلا معنى
        d = re.sub(r"\s{2,}", " ", d).strip(" .،")
        # جملة مقطوعة في آخرها = مرفوضة، نشيل آخر جزء ناقص
        if re.search(r"\s+(مش|ولا|و|في|على|من|إلى|عن|مع)\s*\.?$", d):
            d = re.sub(r"\s+(مش|ولا|و|في|على|من|إلى|عن|مع)\s*\.?$", "", d).rstrip(" .،") + "."
        if d.count(".") > 1 and d.endswith("!."):
            d = d[:-1]
        # جملة مقطوعة في الآخر: نشيل آخر كلمة/كلمتين لحد ما المعنى يكتمل
        _ws = d.split()
        while len(_ws) > 5 and _ws[-1].strip(" .،,؛:!?…-") in DANGLING:
            _ws.pop()
        if len(_ws) >= 5:
            d = " ".join(_ws).rstrip(" .،,؛:!?…-") + "."
        if len(d.split()) >= 5:
            sc_.setdefault("_orig_dialogue", sc_.get("dialogue"))
            sc_["dialogue"] = d + "."
    story["scenes"] = scenes

    # ① طلب اللايك/الاشتراك: يتشال من أي مشهد قبل الأخير ويندمج في الأخير
    moved = False
    for i, sc_ in enumerate(scenes[:-1]):
        d = str(sc_.get("dialogue", ""))
        if not any(c in d for c in CTA_WORDS):
            continue
        cleaned = _cuta_cta_sentence(d)
        if cleaned and _ar_words(cleaned) >= 6:
            sc_["dialogue"] = cleaned
        else:
            # الجملة كلها كانت طلب — خليها سطر من الحكاية
            sc_["dialogue"] = "والخطر بقى قريب جداً ومحدش عارف اللي جاي."
        moved = True
    # المشهد الأخير دايماً: نشيل تكرار الدعوة/السؤال ونخلي واحد بس
    last = scenes[-1]
    ld = str(last.get("dialogue", "")).strip()
    # اقسم على علامات الجملة وشيل أي جزء مكرر فيه دعوة/سؤال
    chunks = [c.strip() for c in re.split(r"(?<=[.!؟])\s+|\.\.+", ld) if c.strip()]
    seen_q = seen_c = False
    kept = []
    for c in chunks:
        is_c = any(w in c for w in CTA_WORDS)
        is_q = ("تفتكر" in c) or ("رأيك" in c) or c.rstrip().endswith("؟")
        if is_c and seen_c:
            continue
        if is_q and seen_q and not is_c:
            continue
        seen_c = seen_c or is_c
        seen_q = seen_q or is_q
        kept.append(c)
    ld2 = " ".join(kept).strip(" .،!؟")
    # رجّع الترقيم بشكل صحيح
    ld2 = ld2.replace("..", ".").strip()
    if not any(w in ld2 for w in CTA_WORDS):
        ld2 = ld2.rstrip("؟?!. ") + ".. قولوا رأيكم في التعليقات واشتركوا."
    elif not ld2.endswith(("؟", "!", ".")):
        ld2 += "."
    last["dialogue"] = ld2

    # ①ب ضغط حتمي: لو الكلام لسه طويل، قصّر أطول الجمل
    total = sum(_ar_words(x.get("dialogue", "")) for x in scenes)
    if total > 145:
        order = sorted(range(len(scenes) - 1), key=lambda i: -_ar_words(scenes[i].get("dialogue", "")))
        for i in order:
            if total <= 142:
                break
            before = _ar_words(scenes[i].get("dialogue", ""))
            scenes[i]["dialogue"] = trim_words(scenes[i].get("dialogue", ""), 10)
            total -= before - _ar_words(scenes[i]["dialogue"])

    # ② تكرار الوش القريب: أي مشهد زيادة بيتحول للحدث/الشيء
    face_idx = []
    for i, sc_ in enumerate(scenes):
        vp = (str(sc_.get("visual_prompt", "")) + " " + str(sc_.get("shot_type", ""))).lower()
        if any(h in vp for h in CLOSE_FACE_HINTS) and not any(h in vp for h in FACE_EXCLUDE):
            face_idx.append(i)
    for i in face_idx[2:]:
        sc_ = scenes[i]
        vp = str(sc_.get("visual_prompt", ""))
        vp = re.sub(r"(?i)(extreme\s+)?close[- ]?up\s+(shot\s+)?(of\s+)?(the\s+)?(protagonist'?s?|his|her)?\s*(stunned\s+)?(face|eyes)?", "wide shot of the environment and the physical evidence", vp)
        if "wide" not in vp.lower():
            vp = "Wide establishing shot showing the event and the physical evidence in the environment. " + vp
        sc_["visual_prompt"] = vp
        sc_["shot_type"] = "wide_event_shot"
        sc_["camera"] = sc_.get("camera") or "wide_static_or_drone"

    story["scenes"] = scenes
    return story


def tighten_script(story: Dict[str, Any], llm_fn, lang: str = "ar",
                   target_min: int = 128, target_max: int = 145) -> Dict[str, Any]:
    """يمرّر السكربت على الموديل لتقصير الكلام للميزانية بدون فقدان المعنى."""
    scenes = story.get("scenes") or []
    if not scenes or llm_fn is None:
        return story
    numbered = "\n".join(f"{i+1}. {s.get('dialogue','')}" for i, s in enumerate(scenes))
    prompt = f"""عندك 14 جملة من سكربت شورت مصري. المطلوب: قصّر كل جملة عشان **إجمالي الكلام كله يبقى من {target_min} لـ {target_max} كلمة**.

قواعد صارمة:
- كل جملة تفضل **جملة كاملة المعنى** (مش مقطوعة، ومش كلمة واحدة).
- كل جملة تبقى من 9 لـ 10 كلمات.
- ممنوع تحذف أي حدث أو معلومة — قصّر الصياغة بس (شيل الحشو والصفات الزيادة).
- نفس الترتيب ونفس المعنى بالظبط.
- عامية مصرية صافية، ممنوع فصحى.

الجمل الحالية:
{numbered}

أخرج JSON فقط: {{"dialogues": ["جملة 1 الجديدة", "جملة 2", ...]}} بعدد 14 جملة بالظبط."""
    try:
        res = llm_fn(prompt)
        if not isinstance(res, dict):
            return story
        new_d = res.get("dialogues") or []
        if len(new_d) != len(scenes):
            return story
        for sc_, txt in zip(scenes, new_d):
            t = str(txt or "").strip()
            if t and 5 <= _ar_words(t) <= 14:
                sc_["dialogue"] = t
        story["scenes"] = scenes
        return story
    except Exception:
        return story
