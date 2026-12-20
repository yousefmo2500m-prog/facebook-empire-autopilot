# -*- coding: utf-8 -*-
"""
بوابة جودة السكربت — تمنع أي سكربت «فهرس أحداث» إنه يوصل للريندر.
تُفحص 5 حاجات حقيقية، ولو فيه مشكلة السكربت يترفض ويتعاد توليده.
"""
from __future__ import annotations
import os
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


def sanitize_pair1_visual_prompts(story: Dict[str, Any], pair_id: Any = 1) -> int:
    """Repair Pair-1 character-bearing image directions before quality checks.

    Keep the narration intact; strip only human-bearing visual clauses and retain
    object/place/event clauses. This prevents repeated LLM rewrites from burning
    API quota on an image-only policy violation, while the renderer still applies
    the full no-human safeguard independently.
    """
    try:
        if int(pair_id or 0) != 1 or not isinstance(story, dict):
            return 0
        from content_safety import strip_humans
    except Exception:
        return 0
    fixed = 0
    for scene in story.get("scenes") or []:
        if not isinstance(scene, dict):
            continue
        original = str(scene.get("visual_prompt") or "").strip()
        cleaned, hits = strip_humans(original)
        if not hits:
            continue
        cleaned = str(cleaned or "Photorealistic 35mm view of the physical artifact or place itself")
        scene["visual_prompt"] = (
            cleaned.rstrip(" .")
            + ". Object/place-only composition centered on the physical artifact and visible event."
        )
        fixed += 1
    return fixed


def fit_pair1_short_duration(story: Dict[str, Any], pair_id: Any = 1,
                             lang: str = "ar") -> int:
    """Deterministically trim only a slight Pair-1 short estimate overrun before retries.

    Preserve the opening and ending. For small overages (up to 12 words), trim the
    longest middle narration lines to a two-word buffer under the 90-second estimate
    cap. This does not waive the independent measured-audio gate before media spend.
    Larger rewrites remain the generator's responsibility.
    """
    try:
        if int(pair_id or 0) != 1 or not isinstance(story, dict):
            return 0
        wps = max(1.8, float(os.environ.get("EQ_WORDS_PER_SEC", "2.16")))
        configured_max = float(os.environ.get("EQ_GATE_MAX_SEC", "63.0"))
        max_sec = _estimated_gate_max_sec({"pair_id": 1}, configured_max)
        word_cap = max(1, int(max_sec * wps) - 2)
    except (TypeError, ValueError):
        return 0
    scenes = story.get("scenes") or []
    if len(scenes) < 3 or any(not isinstance(scene, dict) for scene in scenes):
        return 0
    total = sum(_ar_words(scene.get("dialogue", "")) for scene in scenes)
    excess = total - word_cap
    if excess <= 0 or excess > 12:
        return 0
    original_total = total
    middle = sorted(
        range(1, len(scenes) - 1),
        key=lambda i: _ar_words(scenes[i].get("dialogue", "")),
        reverse=True,
    )
    for idx in middle:
        if total <= word_cap:
            break
        scene = scenes[idx]
        before = _ar_words(scene.get("dialogue", ""))
        if before <= 6:
            continue
        target = max(6, before - (total - word_cap))
        scene["dialogue"] = trim_words(scene.get("dialogue", ""), target, lang=lang)
        after = _ar_words(scene.get("dialogue", ""))
        total -= max(0, before - after)
    return max(0, original_total - total)


def _estimated_gate_max_sec(channel: Optional[Dict[str, Any]], configured_max: float) -> float:
    """Pair 1 may estimate up to 90 seconds; measured audio remains the hard pre-I2V gate."""
    try:
        if int((channel or {}).get("pair_id") or 0) == 1:
            return float(os.environ.get("EQ_PAIR1_GATE_MAX_SEC", "90.0"))
    except (TypeError, ValueError):
        pass
    return float(configured_max)


def deferable_pair1_duration_estimate(problems: List[str], stats: Dict[str, Any], pair_id: Any = 1) -> bool:
    """Defer only a modest duration-estimate-only issue to the measured-audio gate."""
    try:
        if int(pair_id or 0) != 1 or not problems:
            return False
        if not all("طول الكلام" in str(p) or "duration" in str(p).lower() for p in problems):
            return False
        estimate = float(stats.get("est_seconds"))
        minimum = float(os.environ.get("EQ_GATE_MIN_SEC", "50.5")) - 5.0
        configured_max = float(os.environ.get("EQ_GATE_MAX_SEC", "63.0"))
        maximum = _estimated_gate_max_sec({"pair_id": 1}, configured_max)
        return minimum <= estimate <= maximum
    except (TypeError, ValueError, AttributeError):
        return False


def pair1_measured_audio_in_range(duration_sec: Any, min_sec: float, max_sec: float, pair_id: Any = 1) -> bool:
    """Require actual Pair-1 narration to meet the target before spending image quota."""
    try:
        if int(pair_id or 0) != 1:
            return True
        measured = float(duration_sec)
        return float(min_sec) <= measured <= float(max_sec)
    except (TypeError, ValueError):
        return False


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
    # 🔴 معدل التقدير لازم يطابق الصوت الحقيقي. اتقاس فعلياً من الرندر:
    # 149 كلمة → 64.12 ثانية = 2.32 كلمة/ثانية (مش 2.55).
    # التقدير القديم كان بيعدّي قصص 58ث تقديري اللي بتطلع 64ث حقيقي → فشل البوابة.
    # اتقاس مرتين من رندر حقيقي: 116 كلمة → 63.32 ثانية = 1.83 ك/ث
    # 🔴 المعدل مقيس من رندر حقيقي: 149 كلمة → 68.97ث (2.38 ك/ث) و133 → 57.5ث (2.31).
    # القيمة القديمة (1.83) كانت بتبالغ في التقدير فالبوابة ترفض نصوص سليمة وتولّد هدْرًا.
    _wps = float(os.environ.get("EQ_WORDS_PER_SEC", "2.16"))
    est_sec = total_words / max(1.8, _wps)
    stats.update(words=total_words, est_seconds=round(est_sec, 1))
    # Pair 1 له نافذة تقدير حتى 90ث؛ التحقق من مدة الصوت الفعلية يبقى قبل أي صور.
    _gmin = float(os.environ.get("EQ_GATE_MIN_SEC", "50.5"))
    _gmax = _estimated_gate_max_sec(channel, float(os.environ.get("EQ_GATE_MAX_SEC", "63.0")))
    if not (_gmin <= est_sec <= _gmax):
        problems.append(f"طول الكلام التقديري {est_sec:.0f} ثانية خارج نطاق {_gmin:.0f}-{_gmax:.0f}")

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
    # ⑨أ 🔴 بند 1/2 من ملاحظات صاحب المشروع (14-12-2026): ممنوع أي بطل/ملامح في
    # الوصف البصري نهائياً، وممنوع إيحاء «كاميرا على صورة ثابتة».
    try:
        _vd_block = 0
        for s in scenes:
            _vp = str(s.get("visual_prompt", "")).lower()
            if any(h in _vp for h in ("protagonist", "hero face", "his face", "her face",
                                      "close-up of his face", "expressive face",
                                      "facial features", "وش البطل", "ملامح البطل")):
                _vd_block += 1
        stats["protagonist_shots"] = _vd_block
        if _vd_block:
            problems.append(
                f"{_vd_block} مشاهد فيها بطل/ملامح في الوصف البصري — ممنوع نهائياً: "
                "الوصف لازم يكون للموقف/الشيء نفسه")
    except Exception:
        pass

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

    # ⑨ب المشهد الأخير لازم يقفل القصة (حل واضح) مش يسيب سؤال مفتوح بس
    if scenes:
        _lres, _lq = resolution_and_cta(scenes[-1].get("dialogue", ""))
        stats["ending_resolution_words"] = _ar_words(_lres)
        if _ar_words(_lres) < 6:
            problems.append("المشهد الأخير مفيهوش حل للقصة — لازم الحل يبان في آخر سطرين وبعدها سؤال التعليقات")
        if CLIFFHANGER_RE.search(" ".join(str(x.get("dialogue", "")) for x in scenes)):
            problems.append("فيه جملة بتأجل الحل للحلقة الجاية — القصة لازم تخلص بحل كامل في الحلقة دي")

    # ⑫ كثافة الأدلة الموثقة تخص الوثائقيات فقط. الخيال يُقيّم على خطّاف
    # قصصي ملموس وبنية/تحول/حل، ولا يُجبر على اختلاق تواريخ أو مصادر حقيقية.
    try:
        from quality_gate import (
            proof_density, proof_min, hook_score_min, score_hook, score_fiction_hook,
        )
        _hook = str(story.get("hook_title") or (scenes[0].get("dialogue", "") if scenes else ""))
        if _mode == "documentary":
            _pd = proof_density(blob, lang=lang)
            stats["proof_density"] = _pd
            _pmin = proof_min()
            if _pd < _pmin:
                problems.append(
                    f"كثافة الأدلة {_pd} أقل من {_pmin} لكل 10 ثوانٍ — السكربت كلام عام بدون حقائق موثّقة")
            _hs = score_hook(_hook)
            stats["hook_score_basis"] = "documentary"
        else:
            # لا تُعرض كثافة المصادر كأنها مطلوبة للخيال؛ لا تخفيف لبقية بوابات النص.
            stats["proof_density"] = None
            stats["proof_requirement"] = "not_applicable_to_fiction"
            _hs = score_fiction_hook(_hook)
            stats["hook_score_basis"] = "fiction_narrative"
        stats["hook_score"] = _hs.get("total")
        _hmin = hook_score_min()
        if float(_hs.get("total") or 0) < _hmin:
            problems.append(
                f"قوة الخطّاف ({stats['hook_score']}) أقل من {_hmin} — أول 3 ثوانٍ مش تشدّ")
    except Exception as _qe:
        print(f"[ScriptGate] بوابة جودة الأدلة/الخطّاف غير متاحة: {_qe}")

    # ⑩ القناة خرجت عن تخصصها (مثلاً سرداب الأساطير بقى تقرير مخابرات)
    if channel is not None:
        try:
            from inspiration_policy import out_of_lane_motifs, lane_for
            _hits = out_of_lane_motifs(channel, blob if lang == "ar" else "")
            stats["lane"] = lane_for(channel)
            stats["off_lane"] = _hits
            if _hits:
                problems.append(
                    "القناة خرجت عن تخصصها — الكلام فيه: " + ", ".join(_hits[:3])
                    + f" (القناة المفروض في مجال: {lane_for(channel)})"
                )
        except Exception:
            pass

        # ⑪ نفس الفكرة (موتيف) اتاخدت في آخر 6 حلقات
        try:
            from story_brain import recent_motifs, motif_of
            _mo = motif_of(story)
            stats["motif"] = _mo
            _rec = recent_motifs(channel)
            stats["recent_motifs"] = _rec
            if _mo and _mo in _rec:
                problems.append(f"نفس فكرة الحلقة اتاخدت قبل كده ({_mo}) — مطلوب فكرة جديدة")
        except Exception:
            pass

    return (len(problems) == 0), problems, stats


# كلمات لو الجملة خلصت بيها تبقى مقطوعة ومش مفهومة
DANGLING = {
    "عن", "في", "من", "إلى", "على", "مع", "بس", "و", "أو", "اللي", "إن", "أن",
    "كان", "كانت", "ده", "دي", "هو", "هي", "مش", "ولا", "لحد", "حتى", "كإن",
    "جوه", "عشان", "علشان", "لأن", "زي", "بعد", "قبل", "عند", "لدى", "بين",
}
EN_DANGLING = {
    "a", "an", "the", "and", "or", "but", "so", "to", "of", "in", "on", "at",
    "from", "with", "by", "for", "as", "than", "into", "onto", "over", "under",
    "because", "while", "who", "which", "that", "where", "when", "whose", "if",
    "is", "was", "were", "are", "be", "been", "being",
}


def trim_words(dialogue: str, max_words: int = 11, lang: str = "ar") -> str:
    """Trim at a clause boundary where possible; avoid dangling words in either language."""
    d = str(dialogue or "").strip()
    ws = d.split()
    if len(ws) <= max_words:
        return d
    dangling = EN_DANGLING if str(lang or "").lower().startswith("en") else DANGLING

    # Prefer a complete clause/sentence that fits, rather than a blind word cut.
    for sep in ("،", "؛", ",", ";", " — ", " - ", "—", "..", ". ", "! ", "? "):
        idx = d.find(sep)
        while idx != -1:
            head = d[:idx].strip()
            head_words = head.split()
            last = head_words[-1].strip(" .،,؛:!?…-").lower() if head_words else ""
            if 7 <= len(head_words) <= max_words and last and last not in dangling:
                return head.rstrip(" .،,؛:!?…-") + "."
            idx = d.find(sep, idx + 1)

    # Otherwise shorten gradually until the last word is a complete token.
    n = min(max_words, len(ws))
    while n >= 6:
        cand = ws[:n]
        last = cand[-1].strip(" .،,؛:!?…-").lower()
        if last and last not in dangling:
            return " ".join(cand).rstrip(" .،,؛:!?…-") + "."
        n -= 1
    return " ".join(ws[:max(1, min(max_words, 7))]).rstrip(" .،,؛:!?…-") + "."


CTA_WORDS = ["اعمل لايك", "اعملوا لايك", "اشترك", "اشتركوا", "سجّل", "سجل",
             "subscribe", "like and", "follow us", "تابعونا", "تابعوا"]

# صيغ سؤال التفاعل اللي بتيجي في آخر مشهد
_QUESTION_RE = re.compile(r"(تفتكر|تفتكروا|إيه رأيك|ايه رايك|رأيك إيه|مين فيكم|قولوا|قولولي|شاركونا|اتوقع|تتوقع|خمن|خمنوا)")
_CTA_FRAG_RE = re.compile(
    r"(اكتب(\s+لينا)?\s+(تعليق|رأيك|رايك)[^.؟!]*|"
    r"(اعمل|اعملوا)\s+لايك[^.؟!]*|"
    r"(اشترك|اشتركوا|تابعونا|اعمل\s+متابعة)[^.؟!]*|"
    r"قولوا\s+رأيكم\s+في\s+التعليقات[^.؟!]*|"
    r"في\s+التعليقات[^.؟!]*|"
    r"لايك\s+و?\s*اشترك[^.؟!]*)",
    re.I,
)


# وعود "الحلقة الجاية" = ممنوع: القصة لازم تخلص بحل، مش تعلّق المتفرج
CLIFFHANGER_RE = re.compile(
    r"((ال|لل|ب|و)?حلقة\s*(ال)?(الجاية|القادمة|اللي\s+جاية)|"
    r"الرحلة\s+الجاية|تابعنا\s+للرحلة|تابعونا\s+في|"
    r"هتعرف(وا)?\s+(الباقي\s+)?في\s+الحلقة|استنوا\s+الحلقة|"
    r"تعرف\s+(إيه\s+)?الباقي|الباقي\s+في\s+الحلقة|"
    r"بكرة\s+هتعرف|اعرف\s+الباقي|مستنينا\s+ورا|"
    r"اللي\s+مستنينا|هيحصل\s+بعد\s+كده|لسه\s+هتشوف|"
    r"لسه\s+بتبدأ|لسه\s+في\s+البداية|كانت\s+مجرد\s+بداية|"
    r"هي\s+مجرد\s+البداية|دي\s+كانت\s+البداية|لسه\s+مستمرة)", re.I)


def strip_cliffhanger(dialogue: str) -> str:
    """يشيل أي جملة بتوعد بحلقة جاية أو بتأجل الحل."""
    d = str(dialogue or "")
    out = []
    for sent in re.split(r"(?<=[.!؟])\s+|\n+", d):
        if sent and CLIFFHANGER_RE.search(sent):
            continue
        out.append(sent)
    return " ".join(x for x in out if x).strip()


def resolution_and_cta(dialogue: str) -> tuple:
    """يفصل آخر مشهد إلى (حل القصة, سؤال تفاعل).

    المشكلة اللي الدالة دي بتحلها: الموديل كان بيلزق 'اكتب تعليق' في نص الحكاية
    وبيسيب آخر جملة سؤال مفتوح من غير أي حل — والمطلوب إن القصة تخلص بحل واضح،
    وبعدها سؤال، وبعدها دعوة واحدة بس.
    """
    d = strip_cliffhanger(dialogue)
    d = _CTA_FRAG_RE.sub(" ", d)
    d = re.sub(r"\s{2,}", " ", d).strip(" .،,؛:-")
    parts = [x.strip(" .،,؛:-") for x in re.split(r"(?<=[.!؟])\s+|\.\.+|\n", d) if x.strip(" .،,؛:-")]
    body, tail = [], ""
    for pt in parts:
        if _QUESTION_RE.search(pt) or pt.endswith("؟"):
            tail = pt
        else:
            body.append(pt)
    return " ".join(body).strip(" .،,؛:-"), tail.strip(" .،,؛:-")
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


def finalize_endings(story: Dict[str, Any]) -> Dict[str, Any]:
    """يظبط المشهد الأخير بس: حل القصة + سؤال + دعوة واحدة (بدون مسح مشاهد)."""
    scenes = story.get("scenes") or []
    if not scenes:
        return story
    last = scenes[-1]
    _res, _q = resolution_and_cta(last.get("dialogue", ""))
    if _ar_words(_res) < 6 and len(scenes) > 1:
        # المشهد 14 سؤال بس: ننقل جملة الحل من 13 ليه (نقل مش تكرار)
        _p_res, _p_q = resolution_and_cta(scenes[-2].get("dialogue", ""))
        _p_sents = [x.strip(" .،,؛:-") for x in re.split(r"(?<=[.!؟])\s+|\n+", _p_res) if x.strip(" .،,؛:-")]
        if _p_sents and _ar_words(_p_sents[-1]) >= 6:
            _res = _p_sents[-1]
            _q = _q or _p_q
            _rest = " ".join(_p_sents[:-1]).rstrip(" .،,؛:-")
            # لو مشهد 13 كله كان الحل، نبدّله بمشهد انتقال قصير بدل ما يفضل فاضي
            scenes[-2]["dialogue"] = (_rest + "." if _rest else
                                      "وكل الخيوط اللي كانت متفرقة بدأت تتجمع في نقطة واحدة.")
    if _ar_words(_res) >= 6:
        _q = (_q or "").strip()
        # سؤال التفاعل لازم يكون سؤال حقيقي، مش كلمة عامة زي «شاركونا؟»
        if _ar_words(_q) < 3 or _q.strip(" .،,؛:-؟?!") in ("شاركونا", "قولوا", "رأيك", "رأيكم", "إيه رأيك"):
            _q = "إيه رأيك في اللي شفته ده"
        _q = _q.rstrip(" .،,؛:-؟?!")
        last["dialogue"] = (_res.rstrip(" .،,؛:-") + ".\n" + _q + "؟\n"
                            + "اكتب رأيك في التعليقات واشترك في القناة.")
    else:
        last["dialogue"] = (
            (_q.rstrip(" .،,؛:-؟?!") + "؟\n" if _q else "")
            + "اكتب رأيك في التعليقات واشترك في القناة.")
    story["scenes"] = scenes
    return story


def autofix_script(story: Dict[str, Any], pair_id: Any = 0,
                   channel: Optional[Dict[str, Any]] = None,
                   content_mode: Optional[str] = None) -> Dict[str, Any]:
    """إصلاحات حتمية على السكربت: اللايك + الوش القريب + الحشو + الأرقام العشوائية."""
    scenes = story.get("scenes") or []
    if not scenes:
        return story
    declared_lang = str((channel or {}).get("lang") or story.get("lang") or "").strip().lower()
    if declared_lang:
        script_lang = "en" if declared_lang.startswith("en") else "ar"
    else:
        opening_text = str(story.get("hook_title") or "") + " " + str(scenes[0].get("dialogue") or "")
        script_lang = "en" if re.search(r"[A-Za-z]{3,}", opening_text) else "ar"

    # ⓪ تنظيف كل جملة: حشو + أرقام عشوائية طويلة
    for sc_ in scenes:
        d = str(sc_.get("dialogue", ""))
        d = FILLER_RE.sub("", d).strip()
        d = re.sub(r"\b\d{1,3}[_\-]\d{3,6}\b", "", d)
        d = re.sub(r"\b\d{5,}\b", "", d)
        d = re.sub(r"\s{2,}", " ", d).strip(" .،")
        if re.search(r"\s+(مش|ولا|و|في|على|من|إلى|عن|مع)\s*\.?$", d):
            d = re.sub(r"\s+(مش|ولا|و|في|على|من|إلى|عن|مع)\s*\.?$", "", d).rstrip(" .،") + "."
        if d.count(".") > 1 and d.endswith("!."):
            d = d[:-1]
        _ws = d.split()
        while len(_ws) > 5 and _ws[-1].strip(" .،,؛:!?…-") in DANGLING:
            _ws.pop()
        if len(_ws) >= 5:
            d = " ".join(_ws).rstrip(" .،,؛:!?…-") + "."
        if len(d.split()) >= 5:
            sc_.setdefault("_orig_dialogue", sc_.get("dialogue"))
            sc_["dialogue"] = d
    story["scenes"] = scenes

    # ① الدعوة للاشتراك: تتشال من أي مشهد قبل الأخير
    for i, sc_ in enumerate(scenes[:-1]):
        d = str(sc_.get("dialogue", ""))
        if not any(c in d for c in CTA_WORDS):
            continue
        cleaned = _cuta_cta_sentence(d)
        sc_["dialogue"] = cleaned if (cleaned and _ar_words(cleaned) >= 6) else "والخطر بقى قريب جداً ومحدش عارف اللي جاي."
    story["scenes"] = scenes
    finalize_endings(story)

    # ①ب لا نقص Pair-1 نصاً طويلاً عشوائياً: نصلح فقط تجاوزاً تقديرياً صغيراً،
    # ونبقي حد 90ث ثم قياس الصوت الحقيقي قبل أي توليد وسائط بوابتين مستقلتين.
    try:
        is_pair1 = int(pair_id or 0) == 1
    except (TypeError, ValueError):
        is_pair1 = False
    if is_pair1:
        # Apply the same source-backed repair to generated fiction retries, not
        # only the first story. Documentary hooks retain their own scoring rules.
        mode = str(content_mode or story.get("content_mode") or "").strip().lower()
        if channel is not None:
            try:
                from inspiration_policy import content_mode_for
                mode = content_mode_for(channel)
            except Exception:
                pass
        if mode == "fiction":
            try:
                from quality_gate import repair_fiction_hook
                hook_text = str(story.get("hook_title") or "") + " " + str(scenes[0].get("dialogue") or "")
                hook_lang = str(story.get("lang") or ("en" if re.search(r"[A-Za-z]{3,}", hook_text) else "ar"))
                if repair_fiction_hook(story, lang=hook_lang):
                    print(f"[ScriptGate] Rebuilt weak Pair-1 fiction hook from opening scene: {story['hook_title']}")
            except Exception as _hook_error:
                print(f"[ScriptGate] Pair-1 hook repair unavailable: {type(_hook_error).__name__}")
        try:
            _trimmed_words = fit_pair1_short_duration(story, pair_id=pair_id, lang=script_lang)
            if _trimmed_words:
                print(
                    f"[ScriptGate] Applied deterministic Pair-1 small-overrun trim: "
                    f"-{_trimmed_words} words; actual voice duration remains a hard gate before media generation."
                )
        except Exception as _duration_error:
            print(f"[ScriptGate] Pair-1 duration autofix unavailable: {type(_duration_error).__name__}")
    total = sum(_ar_words(x.get("dialogue", "")) for x in scenes)
    if total > 145 and not is_pair1:
        order = sorted(range(len(scenes) - 1), key=lambda i: -_ar_words(scenes[i].get("dialogue", "")))
        for i in order:
            if total <= 142:
                break
            before = _ar_words(scenes[i].get("dialogue", ""))
            scenes[i]["dialogue"] = trim_words(scenes[i].get("dialogue", ""), 10, lang=script_lang)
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
                   target_min: int = 96, target_max: int = 105) -> Dict[str, Any]:
    # الميزانية من المعدل المقيس (1.83 كلمة/ث):
    # 96 كلمة = 52.5ث | 105 كلمة = 57.4ث → داخل 50–60.3 بأمان.
    # 116 كلمة كانت بتطلع 63.3ث وترفضها البوابة.
    """يمرّر السكربت على الموديل لتقصير الكلام للميزانية بدون فقدان المعنى."""
    scenes = story.get("scenes") or []
    if not scenes or llm_fn is None:
        return story
    # لازم القاعدة تتحسب من الهدف نفسه، مش رقم ثابت — وإلا بتتعارض مع الطلب
    _per_min = max(4, int(round(target_min / max(1, len(scenes)))) - 1)
    _per_max = max(_per_min + 1, int(round(target_max / max(1, len(scenes)))) + 1)
    numbered = "\n".join(f"{i+1}. {s.get('dialogue','')}" for i, s in enumerate(scenes))
    prompt = f"""عندك 14 جملة من سكربت شورت مصري. المطلوب: قصّر كل جملة عشان **إجمالي الكلام كله يبقى من {target_min} لـ {target_max} كلمة**.

قواعد صارمة:
- كل جملة تفضل **جملة كاملة المعنى** (مش مقطوعة، ومش كلمة واحدة).
- كل جملة تبقى من {_per_min} لـ {_per_max} كلمات بالظبط (عشان المجموع يوصل للهدف).
- ممنوع تحذف أي حدث أو معلومة — عدّل الصياغة بس (شيل الحشو، أو زوّد تفصيلة صغيرة لو محتاج طول).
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


def strengthen_script(story: Dict[str, Any], llm_fn, lang: str = "ar",
                      target_min: int = 96, target_max: int = 105) -> Dict[str, Any]:
    """🔴 بوابة الأدلة (صاحب المشروع 15-12-2026): يعيد كتابة السكربت بحقائق موثّقة.

    اللي كان بيحصل: السكربت كان كلام عام بلا أرقام/أماكن/وثائق (proof=0.2) ومع ذلك
    كان بيعدّي البوابة. هنا بنطلب من الموديل يدسّ في كل مشهد **معلومة محددة**
    (سنة، رقم، مكان حقيقي بالاسم، وثيقة/سجل/أرشيف) من غير ما يعدّي ميزانية الكلام.
    """
    scenes = story.get("scenes") or []
    if not scenes or llm_fn is None:
        return story
    _per = max(4, int(round(target_max / max(1, len(scenes)))))
    numbered = "\n".join(f"{i+1}. {s.get('dialogue','')}" for i, s in enumerate(scenes))
    title = str(story.get("hook_title") or "")
    topic = str(story.get("topic") or story.get("assigned_topic") or "")
    if lang == "ar":
        prompt = f"""أنت كاتب وثائقيات مصري. عندك 14 جملة من سكربت شورت. المطلوب إعادة كتابتها **بنفس الترتيب ونفس المعنى** لكن بحقن حقائق موثّقة محددة.

الموضوع: «{topic}»
العنوان: «{title}»

قواعد صارمة:
- كل جملة تبقى من 5 لـ {_per} كلمات بالظبط.
- كل جملة لازم تحتوي على **معلومة محددة واحدة على الأقل**: سنة حقيقية، رقم موثق، مكان حقيقي بالاسم، أو وثيقة/سجل/أرشيف/جريدة/شهادة.
- ممنوع اختلاق تواريخ أو أسماء جهات وهمية — استخدم معلومات تاريخية معروفة وصحيحة عن الموضوع.
- ممنوع ادعاء «وثيقة رسمية» لو القناة خيال.
- ممنوع طلب لايك/اشتراك قبل الجملة الأخيرة.
- عامية مصرية صافية، ممنوع فصحى.

الجمل الحالية:
{numbered}

أخرج JSON فقط: {{"dialogues": ["جملة 1", "جملة 2", ...]}} بعدد {len(scenes)} جملة بالظبط."""
    else:
        prompt = f"""You are an English documentary writer. Rewrite these {len(scenes)} scenes of a short documentary script **in the same order and meaning**, but inject specific documented facts.

Topic: "{topic}"
Title: "{title}"

Strict rules:
- Each line must be 5 to {_per} words exactly.
- Each line MUST contain at least ONE specific fact: a real year, a documented number, a real place by name, or a document/record/archive/newspaper/testimony.
- NEVER invent dates or fake institutions — use well-known correct historical facts about the topic.
- No like/subscribe request before the last line.
- Punchy modern English narration.

Current lines:
{numbered}

Return JSON only: {{"dialogues": ["line 1", "line 2", ...]}} with exactly {len(scenes)} lines."""
    try:
        res = llm_fn(prompt)
        if not isinstance(res, dict):
            return story
        new_d = res.get("dialogues") or []
        if len(new_d) != len(scenes):
            return story
        _changed = 0
        for sc_, txt in zip(scenes, new_d):
            t = str(txt or "").strip()
            if t and 5 <= _ar_words(t) <= (_per + 3):
                sc_["dialogue"] = t
                _changed += 1
        story["scenes"] = scenes
        print(f"[ScriptGate] 💉 حقن الحقائق: {_changed}/{len(scenes)} مشهد اتحدّث")
        # حدّث العنوان لو ضعيف
        try:
            from quality_gate import score_hook, hook_score_min
            _hs = score_hook(str(story.get("hook_title") or ""))
            if float(_hs.get("total") or 0) < hook_score_min():
                _h = llm_fn(
                    (f"اكتب عنوان يوتيوب مصري واحد (40-60 حرف) للموضوع «{topic}» — "
                     f"لازم يبدأ بكلمة تشدّ من أول 3 ثوانٍ، فيه رقم أو سنة أو سر، بدون كلام عام.")
                    if lang == "ar" else
                    (f"Write ONE YouTube title (40-60 chars) about \"{topic}\" — must hook in the "
                     f"first 3 seconds, contain a number/year or a mystery, no generic words.")
                )
                if isinstance(_h, dict):
                    for k in ("hook_title", "title"):
                        if str(_h.get(k) or "").strip():
                            story["hook_title"] = str(_h[k]).strip()
                            break
        except Exception:
            pass
        return story
    except Exception:
        return story
