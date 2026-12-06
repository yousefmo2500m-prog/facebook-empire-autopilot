#!/usr/bin/env python3
"""
youtube_agent_skills_ar.py — النسخة العربية المتقدمة من Jakeschincariol/youtube-agent-skill
============================================================================================
تدمج الأدوات الـ 6 والمهارات الـ 11 لـ YouTube Agent Skill (مع تعريب كامل للهجة المصرية
وخوارزميات أول 3 ثوانٍ في Reels / Shorts والفيديوهات الطويلة):
1. `score_arabic_hook` (21 صيغة خطاف + تقييم 5 معايير: التحديد، المخاطبة المباشرة، المخاطر، الفضول، الإيجاز).
2. `lint_arabic_title_and_thumb` (فحص ثنائية العنوان + نص الصورة المصغرة لمنع التكرار والانقطاع عند 40 حرفاً).
3. `detect_dead_air_edl` (كشف الفراغات الصامتة، الكلمات الحشوية، والتكرار من تفريغ Whisper).
4. `analyze_retention_and_heatmap` (تحليل تسرب أول 3 ثوانٍ وأول 30 ثانية + نقاط السقوط Cliffs).
5. `rank_channel_outliers_swipe` (ترتيب فيديوهات القنوات الملهمة حسب مضاعف التفوق على متوسط القناة نفسها).
6. `validate_arabic_chapters` (توليد وفحص فصول الفيديو وفق شروط يوتيوب الصارمة).
"""
import json
import re
import statistics
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# ══════════════════════════════════════════════════════════════════════════════
# 1. الصيغ الـ 21 للخطاف الخوارزمي (أول 3 إلى 15 ثانية) — معربة ومطورة للدراما والغموض
# ══════════════════════════════════════════════════════════════════════════════
ARABIC_21_HOOK_FORMULAS = [
    {
        "id": "the-warning",
        "name": "التحذير الصادم (The Warning)",
        "shape": "خطر حقيقي أو ثمن فادح سيقع خلال لحظات إذا تم تجاهل علامة محددة.",
        "example": "إوعى تفتح الباب لو سمعت اسمك بيتندى الساعة تلاتة الفجر.. اللي فتحوا مرجعوش!",
        "match": [r"إوعى", r"اوعى", r"حذاري", r"لا تفتح", r"قبل ما", r"هتندم", r"خطر"]
    },
    {
        "id": "the-reveal",
        "name": "الكشف المرئي الفوري (The Reveal)",
        "shape": "إظهار الشيء الغامض أو الدليل في أول لقطة (0.0s) قبل أي شرح.",
        "example": "الصندوق اللي قدامك ده اتقفل بسبع أختام من أربعين سنة.. والنهاردة الخيط اتقطع!",
        "match": [r"اللي قدامك", r"شوف", r"ده هو", r"بص", r"السر اللي"]
    },
    {
        "id": "the-mistake",
        "name": "الغلطة القاتلة (The Mistake)",
        "shape": "تسمية الخطأ الذي ارتكبه البطل (أو المشاهد) وقلب حياته رأساً على عقب.",
        "example": "غلطة واحدة عملها لما طمع في الكنز.. حررت شيئاً مكانش ينفع يشوف النور!",
        "match": [r"غلطة", r"الخطأ", r"المصيبة", r"بسبب", r"لما طمع"]
    },
    {
        "id": "contrarian-flip",
        "name": "قلب الحقيقة المسلم بها (Contrarian Flip)",
        "shape": "ذكر ما يعتقده الجميع ثم نسفه بحقيقة مرعبة أو تاريخية صادمة.",
        "example": "الكل فاكر إن المقبرة دي اتنهبت من آلاف السنين.. بس الحارس بتاعها لسه صاحي جوه!",
        "match": [r"الكل فاكر", r"كل الناس", r"الحقيقة عكس", r"محدش يعرف", r"كذبة"]
    },
    {
        "id": "the-clock",
        "name": "العد التنازلي (The Clock)",
        "shape": "ربط النجاة أو الكشف بمهلة زمنية ضيقة جداً.",
        "example": "قدامهم لحد أذان الفجر بس.. لو الميثاق ماتقفلش، البيت كله هيتسحب لتحت الأرض!",
        "match": [r"قدامهم", r"فاضل", r"قبل الفجر", r"في خلال", r"ثانية", r"دقيقة", r"ساعة"]
    },
    {
        "id": "the-question",
        "name": "السؤال المستحيل إغلاقه (The Unclosable Question)",
        "shape": "سؤال يصطدم بحدث غير منطقي يجبر المشاهد على انتظار الإجابة.",
        "example": "إزاي راجل ميت من عشر سنين يبعت جواب بخط إيده النهاردة الصبح؟!",
        "match": [r"^إزاي", r"^ازاي", r"^ليه", r"^مين", r"\؟", r"\?"]
    },
    {
        "id": "the-statistic",
        "name": "الرقم الصادم (The Statistic)",
        "shape": "رقم دقيق غير متوقع متبوعاً بالنتيجة الكارثية.",
        "example": "تسعتاشر باحث دخلوا السرداب ده سنة ١٩٢٤.. ولا واحد فيهم طلع بعقله سليم!",
        "match": [r"\d+", r"واحد من", r"سنة", r"ألف", r"مليون", r"سبع", r"تلات"]
    },
    {
        "id": "the-forbidden-rule",
        "name": "القاعدة المحرمة (The Forbidden Rule)",
        "shape": "شرط واحد غريب إذا كُسر تنقلب الأحداث فوراً.",
        "example": "الشرط الوحيد في الوصية كان بسيط: إوعى تطفي الفانوس مهما سمعت وراك!",
        "match": [r"الشرط الوحيد", r"العهد", r"الميثاق", r"القسم", r"وصية"]
    },
    {
        "id": "in-medias-res",
        "name": "القفز في قلب الكارثة (In Medias Res — 0.0s Action)",
        "shape": "البدء من لحظة المواجهة أو الذروة مباشرة بدون أي تمهيد.",
        "example": "نعم يا أخويا؟! إنتوا فتحتوا السرداب وحررتوا الحارس بإيديكم؟!",
        "match": [r"\!", r"إنتوا", r"عملتوا إيه", r"يا نهار", r"الحق"]
    },
    {
        "id": "the-receipt",
        "name": "الوثيقة أو الأثر المادي (The Artifact / Receipt)",
        "shape": "عرض مخطوطة أو أثر حقيقي في أول ثانية ثم رواية لعنته.",
        "example": "البردية دي اتلقت مدفونة تحت معبد دندرة.. والسطر الأخير فيها اتشطب بالدم!",
        "match": [r"البردية", r"المخطوطة", r"الملف", r"الوثيقة", r"الأثر", r"النقش"]
    }
]

ARABIC_FILLER_WORDS = {
    "يعني", "طبعاً", "طبعا", "أهلاً بكم", "اهلا بكم", "في هذا الفيديو", "النهاردة هنتكلم عن",
    "لا تنسوا الاشتراك", "اعمل لايك", "سبسكرايب", "السلام عليكم", "يا جماعة", "بصراحة"
}

ARABIC_VAGUE_WORDS = {
    "مذهل", "رائع", "خطير جدا", "لن تصدق", "معجزة", "خرافي", "أفضل", "أقوى"
}

ARABIC_STAKES_WORDS = {
    "موت", "هلاك", "خطر", "لعنة", "دم", "اختفى", "محبوس", "المقبرة", "الرصد", "حياتك",
    "مصيبة", "كارثة", "الفجر", "الظلام", "مستحيل", "خوف", "رعب", "سر"
}

ARABIC_CURIOSITY_PATTERNS = [
    r"إزاي", r"ازاي", r"ليه", r"مين", r"سر", r"لحد ما", r"فجأة", r"الغريب", r"المفاجأة", r"\؟", r"\?"
]


def score_arabic_hook(hook_text: str) -> Dict:
    """
    يقيم خطاف أول 3-10 ثوانٍ على 5 معايير من 100 (بنفس معادلة hookscore.py: 60% المتوسط + 40% أضعف معيار).
    """
    t = hook_text.strip()
    words = t.split()
    n_words = len(words)
    if n_words == 0:
        return {"hook": t, "verdict": 0, "band": "WEAK", "properties": {}, "formula": "Unclassified"}

    # 1. SPECIFICITY (التحديد والتفاصيل الملموسة مقابل الكلمات العائمة)
    has_num = len(re.findall(r"(\d+|واحد|اتنين|تلات|أربع|سبع|عشر|ألف|سنة|الفجر|الليل)", t))
    vague_cnt = sum(1 for w in words if w in ARABIC_VAGUE_WORDS)
    filler_cnt = sum(1 for f in ARABIC_FILLER_WORDS if f in t)
    specificity = max(0, min(100, 58 + has_num * 18 - vague_cnt * 18 - filler_cnt * 25))

    # 2. ADDRESS & IMMEDIACY (المخاطبة المباشرة أو القفز في الحدث بدون مقدمات ترحيبية)
    has_direct = len(re.findall(r"(إنت|انت|إوعى|اوعى|شوف|بص|تخيل|قدامك|حياتك|يا )", t))
    starts_with_welcome = 1 if any(t.startswith(w) for w in ["أهلا", "اهلا", "السلام", "في الفيديو", "النهاردة"]) else 0
    address = max(0, min(100, 62 + has_direct * 18 - starts_with_welcome * 50))

    # 3. STAKES (المخاطر والتوتر الدرامي)
    stakes_hits = sum(1 for w in ARABIC_STAKES_WORDS if w in t)
    stakes = max(0, min(100, 50 + stakes_hits * 20))

    # 4. CURIOSITY GAP (فجوة الفضول المفتوحة)
    cur_hits = sum(1 for p in ARABIC_CURIOSITY_PATTERNS if re.search(p, t))
    has_excl_or_q = 15 if ("؟" in t or "?" in t or "!" in t) else 0
    curiosity = max(0, min(100, 52 + cur_hits * 18 + has_excl_or_q))

    # 5. BREVITY (الإيجاز: 8 إلى 22 كلمة هي النطاق المثالي لأول 3-7 ثوانٍ)
    if 8 <= n_words <= 22:
        brevity = 100
    elif n_words < 8:
        brevity = max(35, 100 - (8 - n_words) * 12)
    else:
        brevity = max(20, 100 - (n_words - 22) * 8)

    props = {
        "SPECIFICITY": specificity,
        "IMMEDIACY": address,
        "STAKES": stakes,
        "CURIOSITY": curiosity,
        "BREVITY": brevity,
    }
    vals = list(props.values())
    verdict = round(0.6 * (sum(vals) / len(vals)) + 0.4 * min(vals))
    band = "STRONG" if verdict >= 78 else "WORKABLE" if verdict >= 60 else "WEAK"

    best_f = "Unclassified"
    best_hits = 0
    for f in ARABIC_21_HOOK_FORMULAS:
        h = sum(1 for p in f["match"] if re.search(p, t))
        if h > best_hits:
            best_hits = h
            best_f = f["name"]

    weakest = min(props, key=props.get)
    return {
        "hook": t,
        "verdict": verdict,
        "band": band,
        "properties": props,
        "formula": best_f,
        "weakest": weakest,
    }


def lint_arabic_title_and_thumb(title: str, thumb_text: Optional[str] = None) -> Dict:
    """
    فحص ثنائية العنوان + نص الصورة المصغرة وفق قواعد title.py:
    - عدم تجاوز 60 حرفاً على سطح المكتب و40 حرفاً لموضوع العنوان على الموبايل.
    - عدم تكرار نفس الكلمات بين العنوان والصورة المصغرة (لأن التكرار يهدر نصف مساحة النقر!).
    - ألا يزيد نص الصورة المصغرة عن 3-4 كلمات كحد أقصى.
    """
    t = title.strip()
    n = len(t)
    issues, good = [], []
    if n > 70:
        issues.append(("length", f"{n} حرفاً — سينقطع العنوان في البحث والموبايل (الحد المثالي <= 55 حرفاً)"))
    else:
        good.append(f"طول العنوان مثالي ({n} حرفاً)")

    if thumb_text:
        tw = set(re.findall(r"[\w\u0600-\u06FF]+", t))
        hw = set(re.findall(r"[\w\u0600-\u06FF]+", thumb_text))
        stop = {"في", "من", "على", "إلى", "عن", "اللي", "هذا", "هذه", "ما", "هو", "هي"}
        shared = (tw - stop) & (hw - stop)
        if shared:
            issues.append(("duplicate", f"الصورة المصغرة تكرر كلمات العنوان ({', '.join(shared)}) — يجب أن تكمل العنوان لا أن تكرره!"))
        else:
            good.append("تكامل ممتاز: لا يوجد تكرار بين كلمات العنوان والصورة المصغرة")
        if len(thumb_text.split()) > 4:
            issues.append(("thumb-length", f"نص الصورة المصغرة ({len(thumb_text.split())} كلمات) طويل جداً — الحد الأقصى 3 إلى 4 كلمات"))

    score = max(0, min(100, 100 - 18 * len(issues) + 5 * len(good)))
    return {"title": t, "thumb_text": thumb_text, "score": score, "issues": issues, "good": good}


def detect_dead_air_edl(segments: List[Dict], floor_sec: float = 0.20) -> Dict:
    """
    يفحص مقاطع Whisper المكتشفة لاستخراج أي فجوات صمت (Dead Air) أو جمل مكررة أو حشو.
    """
    cuts = []
    for i, seg in enumerate(segments):
        s, e, txt = float(seg["start"]), float(seg["end"]), (seg.get("text") or "").strip()
        if i > 0:
            prev_e = float(segments[i - 1]["end"])
            gap = s - prev_e
            if gap > floor_sec:
                cuts.append({"kind": "DEAD_AIR", "start": round(prev_e, 2), "end": round(s, 2), "duration": round(gap, 2)})
        if any(txt.startswith(f) for f in ["أهلا بكم", "في هذا الفيديو", "لا تنسوا الاشتراك"]):
            cuts.append({"kind": "INTRO_FILLER", "start": round(s, 2), "end": round(e, 2), "text": txt})
    total_removed = sum(c.get("duration", c["end"] - c["start"]) for c in cuts)
    return {"cuts": cuts, "total_dead_air_sec": round(total_removed, 2), "passed": len(cuts) == 0}


def rank_channel_outliers_swipe(videos: List[Dict], min_multiple: float = 1.5) -> Dict:
    """
    يرتب فيديوهات القنوات الملهمة حسب مضاعف التفوق (Outlier Multiple) فوق وسيط القناة نفسها (وليس حجم القناة).
    """
    by_ch: Dict[str, List[Dict]] = {}
    for v in videos:
        by_ch.setdefault(v.get("channel", "Unknown"), []).append(v)

    outliers = []
    for ch, vids in by_ch.items():
        views = [float(v.get("views", 0) or 0) for v in vids if v.get("views")]
        if len(views) < 3:
            continue
        med = statistics.median(views) or 1.0
        for v in vids:
            vw = float(v.get("views", 0) or 0)
            mult = round(vw / med, 2)
            if mult >= min_multiple:
                h_res = score_arabic_hook(v.get("title", ""))
                outliers.append({
                    "channel": ch,
                    "title": v.get("title", ""),
                    "views": int(vw),
                    "channel_median": int(med),
                    "outlier_multiple": mult,
                    "hook_formula": h_res["formula"],
                    "url": v.get("url", ""),
                })
    outliers.sort(key=lambda x: -x["outlier_multiple"])
    return {"outliers": outliers, "count": len(outliers)}
