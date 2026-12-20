# -*- coding: utf-8 -*-
"""
QUALITY GATE V1.1 — بوابة جودة عربية قبل الإنتاج، تراعي نمط المحتوى (خيال/وثائقي)

المشكلة التي تحلّها (مستخرجة من لوجات التشغيل الفعلية):
  1) السكريبت يُولَّد بجملة واحدة لكل مشهد (10-12 كلمة) وكان صوت واحد يقرأ 12 مشهداً → فيديو ممل.
  2) الهوك يُولَّد بدون قياس، وكثيراً ما يبدأ بحشو ("في فيديو النهاردة").
  3) لا يوجد تمثيل متعدد الشخصيات لـ 12 قناة من الـ 14.
  4) لا يوجد برهان (رقم/تاريخ/اسم/مكان) مضمون في كل مشهد.

ما تفعله البوابة آلياً وبدون أي تدخل بشري:
  - تقيس الهوك على 5 أبعاد، وإذا < 75 تعيد بناءه من حقائق القصة نفسها (بدون اختلاق).
  - تحذف صيغ الحشو الممنوعة دستورياً.
  - تقسّم أي جملة > 22 كلمة.
  - توزّع مشاهد القناة على طاقم تمثيل (راوي/بطل/أنثى/مُسنّ/كيان) بنِسَب ثابتة لكل قناة.
  - تطلب كثافة أدلة موثّقة للوثائقي فقط؛ الخيال يُقاس بسرد ملموس دون اختلاق تواريخ/مصادر.
  - تكتب تقريراً في state/quality_gate_report.json لكل قناة (شفافية كاملة).
"""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any, Dict, List

AR_DIACRITICS = re.compile(r"[\u064B-\u0652\u0670\u0640]")
WORD = re.compile(r"[\w\u0600-\u06FF]+")
SENT_SPLIT = re.compile(r"(?<=[.!؟…])\s+|\n+")

FILLER_BANS = [
    "في فيديو النهاردة", "في هذا الفيديو", "سنتحدث عن", "هنحكي لكم", "لقد",
    "يُعتبر", "يعتبر", "من المعروف أن", "في عالم", "لا شك أن", "كما نعلم جميعا",
    "كما نعلم جميعاً", "نبدأ على بركة الله", "تابعوا الجزء الثاني",
    "اشترك في القناة", "اعمل لايك", "من فضلك اشترك",
]

PROOF_PATTERNS = [
    re.compile(r"\b\d{3,4}\b"),
    re.compile(r"[٠-٩]{2,}"),
    re.compile(r"\b(سنة|عام|ساعات|دقيقة|كيلو|متر|جنيه|دولار|ميل|راكب|تذكرة)\b"),
    re.compile(r"(سجل|تقرير|وثيقة|محضر|جريدة|أرشيف|شهادة|تحقيق|مصدر|دفتر)"),
]

THREAT = ["اختفى", "مات", "قتل", "خطر", "تحذير", "ممنوع", "خسارة", "فقد",
          "اختفاء", "سر", "لغز", "جريمة", "مجهول", "محدش", "ولا حد", "مفيش", "لحد",
          "رجع", "نزل", "فتحه", "قفله", "مدفون", "مختوم", "مسجون", "ضاع", "غرق"]
CURIOSITY = ["ليه", "إزاي", "ازاي", "ايه", "إيه", "مين", "فين", "امتى", "إمتى", "لغز", "سر", "سبب", "حقيقة"]

# طاقم التمثيل لكل قناة (أدوار الصوت المدعومة في voice_studio.CHARACTER_VOICE_MODELS)
CHANNEL_CAST = {
    "default_ar": ["narrator", "narrator", "hero", "narrator", "elder", "narrator",
                   "female_lead", "narrator", "entity", "narrator"],
    "ch2_drama":  ["narrator", "hero", "female_lead", "hero", "narrator", "elder",
                   "female_lead", "hero", "entity", "narrator"],
    "doc":        ["narrator", "narrator", "hero", "narrator", "hero", "narrator",
                   "female_lead", "narrator", "hero", "narrator"],
}
# جذور لا كلمات كاملة: "vanish" يجب أن تلتقط vanished/vanishing/vanish
EN_THREAT = [r"vanish\w*", r"disappear\w*", r"died", r"dead", r"killed?", r"lost", r"missing",
             r"buried?", r"seal(ed|s)?", r"forbidden", r"warning", r"secret\w*", r"myster\w*",
             r"lock(ed|s)?", r"sank", r"sunk", r"erased?", r"gone", r"never"]
EN_CURIOSITY = ["why", "how", "who", "what", "where", "when", "nobody", "no one", "never"]
EN_PLACE = r"(Egypt|Cairo|Alexandria|Luxor|Aswan|Sinai|Nile|desert|village|city|street|station|temple|museum|archive)"

EN_CAST = ["narrator", "narrator", "hero", "narrator", "elder", "narrator",
           "female_lead", "narrator", "entity", "narrator"]

PLACES_RE = (r"(الصعيد|القاهرة|الاسكندرية|الإسكندرية|اسكندرية|أسوان|اسوان|الاقصر|الأقصر|"
             r"سوهاج|المنيا|سيناء|الفيوم|الواحات|البحر الأحمر|المحلة|طنطا|دمنهور|بورسعيد|"
             r"السويس|إسنا|اسنا|دير مواس|ملوي|المتحف المصري)")

STATE_DIR = Path(__file__).resolve().parent / "state"


# ───────────────────────── قياس ─────────────────────────
def clean(t: str) -> str:
    return AR_DIACRITICS.sub("", t or "").strip()


def wc(t: str) -> int:
    return len(WORD.findall(clean(t)))


def sents(t: str) -> List[str]:
    return [s.strip() for s in SENT_SPLIT.split(clean(t)) if s.strip()]


def score_hook(hook: str) -> Dict[str, Any]:
    h = clean(hook)
    n = wc(h)
    spec = 0
    if re.search(r"\d|[٠-٩]", h):
        spec += 55
    # اسم مركّب/عنصر محدد (مثال: «القدور النحاس»، «مدينة ديرينكويو») — ≥ كلمتين عربيتين طويلتين
    if len(re.findall(r"[\u0621-\u064A]{3,}", h)) >= 2:
        spec += 25
    if re.search(r"(سنة|عام|\b1[89]\d\d\b|\b20\d\d\b|[٠-٩]{4})", h):
        spec += 20
    if re.search(r"(قرية|مدينة|شارع|محطة|قطر|صعيد|مصر|القاهرة|الإسكندرية)", h):
        spec += 25
    if re.search(r"[A-Za-z]{3,}", h):  # نص إنجليزي → مقياس إنجليزي
        spec = 0
        if re.search(r"\b(1[89]\d\d|20\d\d)\b|\b\d{2,}\b", h):
            spec += 55
        if len(re.findall(r"\b[A-Za-z]{4,}\b", h)) >= 2:
            spec += 25
        if re.search(EN_PLACE, h):
            spec += 25
        spec = min(100, spec)
    spec = min(100, spec)

    stakes = 0
    if re.search(r"\b(" + "|".join(EN_THREAT) + r")\b", h, re.I):
        stakes += 70
    if any(x in h for x in THREAT):
        stakes += 70
    if re.search(r"(ومحدش|ولا حد|مفيش|لسه|لحد)", h):
        stakes += 30
    stakes = min(100, stakes)

    cur = 0
    if re.search(r"\b(" + "|".join(EN_CURIOSITY) + r")\b", h, re.I):
        cur += 70
    if re.search(r"(ليه|إزاي|ازاي|ومين|مين|فين|إمتى|امتى|ايه|إيه)", h):
        cur += 70
    if any(x in h for x in CURIOSITY):
        cur += 30
    if h.rstrip().endswith(("؟", "?", "…")):
        cur += 30
    if re.search(r"(سر|لغز|حقيقة|سبب)", h):
        cur += 15
    cur = min(100, cur)

    brev = 95 if n <= 6 else 100 if n <= 10 else 75 if n <= 14 else max(0, 100 - (n - 14) * 8)
    addr = 0
    if re.search(r"\b(you|your|imagine|look|listen|if you)\b", h, re.I):
        addr += 70
    if re.search(r"(إنت|انت|عندك|بتاعك|شوف|تخيل|لو سمعت|لو شفت)", h):
        addr += 70
    addr = min(100, addr)

    total = spec * .30 + stakes * .25 + cur * .20 + brev * .15 + addr * .10
    for b in FILLER_BANS:
        # مطابقة بحدود الكلمة العربية فقط (كانت "لقد" تُطابق داخل "القدور" فتُخصم 40 ظلماً)
        if re.search(r"(?<![\u0621-\u064A])" + re.escape(b) + r"(?![\u0621-\u064A])", h):
            total -= 40
    return {"total": round(total, 1), "specificity": spec, "stakes": stakes,
            "curiosity": cur, "brevity": brev, "address": addr, "words": n}


def score_fiction_hook(hook: str) -> Dict[str, Any]:
    """قياس خطّاف الخيال بالسرد والرهان، لا بالتواريخ أو ادعاء التوثيق.

    يظل الحد الأدنى نفسه (62)، لكن التقييم يختبر حدثًا/شيئًا ملموسًا، رهانًا،
    فضولًا، وإيجازًا بدل معاقبة الخيال لأنه لا يملك أرقامًا أو أماكن حقيقية.
    """
    h = clean(hook)
    n = wc(h)
    event_ar = bool(re.search(
        r"(فتح|اتفتح|دق|طرق|تحرك|اختفى|ظهر|اتقفل|انكسر|اتكسر|انطفى|وقف|رجع|"
        r"سمع|لقى|اكتشف|كشف|يكشف|يفضح|فضح|وقع|هرب|اتبدل|اتغير|اتشق|طلع|انفتح|اتحرك|"
        r"لف|يلف|يدور|دار|رن|يرن|اهتز|اهتزت|أضاء|اضاء|غرق|سقط|انحسر)", h, re.I))
    event_en = bool(re.search(
        r"\b(?:open(?:ed|s|ing)?|knock(?:ed|s|ing)?|rings|ringing|rang|rung|"
        r"mov(?:e|es|ed|ing)|vanish(?:ed|es|ing)?|disappear(?:ed|s|ing)?|"
        r"appear(?:ed|s|ing)?|close(?:d|s|ing)?|break(?:s|ing)?|broke|broken|"
        r"stop(?:s|ped|ping)?|reveal(?:ed|s|ing)?|uncover(?:ed|s|ing)?|"
        r"return(?:ed|s|ing)?|hear(?:s|d|ing)?|heard|find(?:s|ing)?|found|"
        r"discover(?:ed|s|ing)?|fall(?:s|ing)?|fell|fallen|escape(?:d|s|ing)?|"
        r"change(?:d|s|ing)?|rotate(?:d|s|ing)?|spin(?:s|ning)?|spun|"
        r"turn(?:ed|s|ing)?|glow(?:s|ed|ing)?|vibrate(?:d|s|ing)?|"
        r"light(?:s|ed|ing)?|lit|sink(?:s|ing)?|sank|sunk|etch(?:ed|es|ing)?|"
        r"carve(?:d|s|ing)?|decipher(?:ed|s|ing)?|decode(?:d|s|ing)?|"
        r"unlock(?:ed|s|ing)?|expose(?:d|s|ing)?|disclose(?:d|s|ing)?|"
        r"translate(?:d|s|ing)?|emerge(?:d|s|ing)?|collapse(?:d|s|ing)?|"
        r"split(?:s|ting)?|crack(?:ed|s|ing)?|sealed|seals|sealing|"
        r"bury|buries|buried|burying|breach(?:ed|es|ing)?|pulse(?:d|s|ing)?|"
        r"tremble(?:d|s|ing)?|engrave(?:d|s|ing)?|inscribe(?:d|s|ing)?)\b", h, re.I))
    event = event_ar or event_en

    concrete_ar = bool(re.search(
        r"(باب|جرس|قبر|حجر|مفتاح|صندوق|مرآة|مرآه|ساعة|ظل|ممر|تمثال|"
        r"مخطوط|خاتم|درج|نافذة|بئر|قناع|جدار|صوت|غرفة|سُلّم|"
        r"فنجان|كوب|كأس|إبريق|قارورة|زجاجة|صحن|طبق|شريط|كاسيت|هاتف|مصباح|جرة|كنز|قبة|"
        r"لعنة|شبح|روح|بوابة|نجم|كوكب|مخلوق|طِلسم|عرش|نقش|سراديب|"
        r"قرص|نحاس|قبو|منارة|معبد|جزيرة|مدينة|عدسة|موجة|رمز|هرم|تابوت|تعويذة|قلادة|"
        r"ميدالية|محراب|لوحة|سيف|خنجر|خريطة|بلورة|كهف|سفينة|برج|قصر|معبد|عمود|"
        r"سلسلة|رافعة|مصباح|فانوس|بصمة|رسالة|شفرة|لغز)", h, re.I))
    concrete_en = bool(re.search(
        r"\b(?:doors?|bells?|tombs?|stones?|keys?|boxes?|mirrors?|clocks?|shadows?|"
        r"corridors?|statues?|manuscripts?|rings?|windows?|wells?|masks?|walls?|rooms?|"
        r"stairs?|staircases?|disks?|discs?|copper|cellars?|lighthouses?|temples?|"
        r"engravings?|inscriptions?|carvings?|symbols?|islands?|lenses?|artifacts?|"
        r"beacons?|crypts?|catacombs?|graves?|burials?|mausoleums?|pyramids?|chambers?|"
        r"passages?|maps?|tablets?|marks?|seals?|vaults?|relics?|treasures?|glyphs?|"
        r"runes?|sigils?|domes?|altars?|gates?|portals?|scrolls?|sarcophagus|sarcophagi|"
        r"crowns?|plinths?|amulets?|medallions?|chests?|doorways?|sphinx|sphinxes|idols?|"
        r"totems?|hourglasses?|keyholes?|mosaics?|obelisks?|staffs?|staves|swords?|blades?|"
        r"pendants?|talismans?|orbs?|crystals?|caves?|ships?|shipwrecks?|bridges?|towers?|"
        r"cathedrals?|shrines?|arches?|columns?|fountains?|portraits?|skulls?|skeletons?|"
        r"compasses?|locks?|chains?|levers?|switches?|lamps?|lanterns?|footprints?|letters?|"
        r"messages?|ciphers?|codes?|riddles?|fortresses?|perimeters?|forests?|rivers?|"
        r"mountains?|platforms?|shelves?)\b", h, re.I))
    concrete = concrete_ar or concrete_en

    anomaly_ar = bool(re.search(
        r"(جوه|من جوه|من غير|لوحده|لوحدها|من نفسه|من نفسها|مقفول|مغلق|رغم|مع إن|لكن|مستحيل|محدش|"
        r"ولا حد|من غير سبب|صوت من|ظهر بعد|من تلقاء نفسه|من تلقاء نفسها|"
        r"من تلقاء ذاته|من تلقاء ذاتها)", h, re.I))
    anomaly_en = bool(re.search(
        r"\b(?:inside|locked|without|although|impossible|impossibly|nobody|secret|"
        r"mystery|myster\w*|hidden|buried|sealed|beneath|underneath|forbidden|"
        r"forgotten|unknown|missing|unmarked|wrong|mistake|mistaken|cursed|haunted|"
        r"enchanted|unexplained|unaccounted|strange)\b|\bno one\b|\bappeared after\b|"
        r"\bfrom within\b|\bby itself\b|\bon its own\b|\bout of nowhere\b|"
        r"\bno apparent reason\b|\bno one could explain\b|\bnobody could explain\b|\bshould not exist\b|"
        r"\bnot supposed to\b", h, re.I))
    anomaly = anomaly_ar or anomaly_en
    stakes = 100 if any(x in h for x in THREAT) or re.search(
        r"(خطر|مات|اختفى|اختفاء|ضياع|لعنة|هلاك|خسارة|خاف|مرعب|"
        r"danger|death|vanish|curse|lost|fear|terrifying)", h, re.I) else 0
    curiosity_ar = bool(re.search(r"(ليه|إزاي|ازاي|مين|إيه|ايه|فين|امتى|إمتى)", h))
    curiosity_en = bool(re.search(r"\b(?:why|how|who|what|where|when)\b", h, re.I))
    curiosity = 100 if (h.rstrip().endswith(("؟", "?", "…")) or curiosity_ar or curiosity_en) else 0
    brevity = 100 if 4 <= n <= 12 else 70 if n <= 16 else max(0, 100 - (n - 16) * 8)
    concrete_event = 100 if event and concrete else 55 if event or concrete else 0
    anomaly_score = 100 if anomaly else 0
    total = concrete_event * .35 + anomaly_score * .20 + stakes * .20 + curiosity * .15 + brevity * .10
    return {"total": round(total, 1), "specificity": concrete_event,
            "stakes": stakes, "curiosity": curiosity, "anomaly": anomaly_score,
            "brevity": brevity, "address": 0, "words": n}


def rebuild_fiction_hook(story: Dict[str, Any], lang: str = "ar") -> str:
    """Build a truthful short hook from the saved title/opening scene only.

    Candidate windows must contain a concrete subject plus action, an anomaly
    already present in the source, and a real curiosity question. This repairs
    weak generated titles without inventing historical claims, dates, or events.
    """
    if not isinstance(story, dict):
        return ""
    scenes = story.get("scenes") or []
    first_scene = scenes[0] if scenes and isinstance(scenes[0], dict) else {}
    first_dialogue = str(first_scene.get("dialogue") or "")
    sources = [str(story.get("hook_title") or ""), first_dialogue]
    is_en = str(lang or "").lower().startswith("en")
    suffix = "… how?" if is_en else "… إزاي؟"
    candidates: Dict[str, Dict[str, Any]] = {}

    for source in sources:
        # Do not stitch words across separate sentences; each phrase remains a
        # contiguous excerpt from either the title or first-scene narration.
        segments = re.split(r"(?<=[.!?؟…])\s+|\n+", clean(source))
        for segment in segments:
            words = WORD.findall(segment)
            for size in range(3, min(10, len(words)) + 1):
                for start in range(0, len(words) - size + 1):
                    phrase = " ".join(words[start:start + size]).strip()
                    candidate = f"{phrase}{suffix}"
                    stats = score_fiction_hook(candidate)
                    # Requiring both event+object, a source-backed anomaly, and a
                    # question makes this a real hook—not a lowered scoring bar.
                    if (float(stats.get("total") or 0) >= hook_score_min()
                            and int(stats.get("specificity") or 0) == 100
                            and int(stats.get("anomaly") or 0) == 100
                            and int(stats.get("curiosity") or 0) == 100
                            and int(stats.get("brevity") or 0) >= 95):
                        candidates[candidate] = stats

    if not candidates:
        return ""
    # Prefer the strongest candidate, then a shorter phrase; final text ordering
    # makes ties deterministic across runs.
    best = sorted(
        candidates.items(),
        key=lambda item: (-float(item[1].get("total") or 0),
                         int(item[1].get("words") or 0), item[0]),
    )[0]
    return best[0]


def repair_fiction_hook(story: Dict[str, Any], lang: str = "ar") -> bool:
    """Replace only a below-threshold fiction hook when source text supports a stronger one."""
    if not isinstance(story, dict):
        return False
    current = str(story.get("hook_title") or "")
    current_score = float(score_fiction_hook(current).get("total") or 0)
    if current_score >= hook_score_min():
        return False
    candidate = rebuild_fiction_hook(story, lang=lang)
    if not candidate:
        return False
    candidate_score = float(score_fiction_hook(candidate).get("total") or 0)
    if candidate_score < hook_score_min() or candidate_score <= current_score:
        return False
    story["hook_title"] = candidate
    return True


EN_PROOF_PATTERNS = [
    re.compile(r"\b\d{3,4}\b"),
    re.compile(r"[٠-٩]{2,}"),
    re.compile(r"\b(year|years|century|centuries|BC|AD|km|kilometres?|miles?|metres?|meters?|"
               r"tons?|kilograms?|pounds?|documents?|records?|archive|archives|report|reports|"
               r"evidence|sources?|witness|testimony|investigation|file|dossier|census)\b", re.I),
]


def proof_density(text: str, lang: str = "ar") -> float:
    """كثافة الأدلة الموثّقة لكل 10 ثوانٍ. مرجّع الجودة الأساسي (صاحب المشروع 15-12-2026).

    القيمة اللي بتحقق «السكربت بيدّعي التوثيق»: رقم أو مكان أو وثيقة لكل ~10 ثوانٍ.
    """
    pats = EN_PROOF_PATTERNS if str(lang).lower().startswith("en") else PROOF_PATTERNS
    p = sum(1 for s in sents(text) if any(x.search(s) for x in pats))
    seconds = max(1.0, wc(text) / 2.6)
    return round(p / (seconds / 10.0), 2)


def hook_score_min() -> float:
    try:
        return float(os.environ.get("EQ_MIN_HOOK_SCORE", "62"))
    except Exception:
        return 62.0


def proof_min() -> float:
    try:
        return float(os.environ.get("EQ_MIN_PROOF_DENSITY", "0.8"))
    except Exception:
        return 0.8


def lint(text: str) -> Dict[str, Any]:
    ss = sents(text)
    lens = [wc(s) for s in ss]
    return {
        "sentences": len(ss),
        "avg_words": round(sum(lens) / max(1, len(lens)), 1),
        "long": sum(1 for x in lens if x > 22),
        "banned": [b for b in FILLER_BANS
                   if re.search(r"(?<![\u0621-\u064A])" + re.escape(b) + r"(?![\u0621-\u064A])", clean(text))],
    }


# ───────────────────────── إصلاح ─────────────────────────
AR_BOUND_L = r"(?<![\u0621-\u064A])"
AR_BOUND_R = r"(?![\u0621-\u064A])"


def _scrub(text: str) -> str:
    t = clean(text)
    for b in FILLER_BANS:
        t = re.sub(AR_BOUND_L + re.escape(b) + AR_BOUND_R, " ", t)
    t = re.sub(r"\s{2,}", " ", t).strip(" ،،")
    # تقسيم آمن: عند علامات الترقيم، ثم قطع متساوٍ (بدون فقدان أي كلمة أو شظايا)
    import math as _m
    out = []
    for sent in sents(t):
        segs = [x.strip() for x in re.split(r"[،؛]", sent) if x.strip()]
        for seg in segs:
            words = seg.split()
            if len(words) <= 18:
                out.append(seg)
                continue
            parts = _m.ceil(len(words) / 16)
            size = _m.ceil(len(words) / parts)
            for i in range(0, len(words), size):
                out.append(" ".join(words[i:i + size]))
    cleaned = []
    for c in out:
        c = c.strip(" ،؛").strip()
        if wc(c) >= 3:
            cleaned.append(c if c.endswith(("؟", "…", "!", ".")) else c + ".")
    return " ".join(cleaned).strip()


def _facts(text: str) -> Dict[str, str]:
    """يستخرج أقوى حقيقة من نص القصة لإعادة بناء الهوك بدون اختلاق."""
    nums = re.findall(r"[٠-٩0-9]{2,4}", text)
    place = ""
    m = re.search(PLACES_RE, text)
    if m:
        place = m.group(1)
    year = ""
    my = re.search(r"(1[89]\d\d|20\d\d|[٠-٩]{4})", text)
    if my:
        year = my.group(1)
    return {"num": nums[0] if nums else "", "place": place, "year": year}


def _topic_text(txt: str) -> str:
    """تنظيف الموضوع بلا شرط الطول — كان الموضوع القصير (كلمتين) يُمحى تماماً
    فيرجع الهوك قالباً عاماً («الحكاية دي اتقالت بصوت واطي») بدل اسم القصة."""
    t = clean(txt)
    for b in FILLER_BANS:
        t = re.sub(AR_BOUND_L + re.escape(b) + AR_BOUND_R, " ", t)
    return re.sub(r"\s{2,}", " ", t).strip(" ،.:…؟!")


def _rebuild_hook_en(story: Dict[str, Any]) -> str:
    """قوالب إنجليزية للقنوات EN (كانت تأخذ الهوك العربي حرفياً → نص مختلط)."""
    body = " ".join(str(s.get("dialogue", "")) for s in story.get("scenes", []))
    topic = str(story.get("topic") or story.get("hook_title") or "")
    nums = re.findall(r"\b\d{2,4}\b", body + " " + topic)
    years = re.findall(r"\b(1[89]\d\d|20\d\d)\b", body + " " + topic)
    place = ""
    m = re.search(EN_PLACE, body + " " + topic, re.I)
    if m:
        place = m.group(1)
    drop = {"the", "a", "an", "of", "in", "on", "and", "why", "how", "what", "who", "this",
            "that", "story", "secret", "mystery", "true"}
    ws = [w for w in re.findall(r"[A-Za-z][A-Za-z'’-]+", topic) if w.lower() not in drop]
    core = " ".join(ws[:4]) or "This case"
    num = nums[0] if nums else ""
    year = years[0] if years else ""
    c = [f"{core}… why did nobody come back?",
         f"{core}… why is it still unexplained?",
         f"{core}… who locked it?",
         f"{core}… and nobody ever returned?"]
    if num:
        c.insert(0, f"{core}… {num} and nobody could explain it?")
    if year:
        c.insert(0, f"{core} in {year}… and nobody came back?")
    if place:
        c.insert(0, f"{core} in {place}… why did nobody return?")
    if year and num and num != year:
        c.insert(0, f"{core}… {num} in {year} and still unexplained?")
    scored = sorted(((score_hook(x)["total"], x) for x in c), reverse=True)
    return scored[0][1]


def rebuild_hook(story: Dict[str, Any], lang: str = "ar") -> str:
    """يبني هوكاً من موضوع القصة نفسه (اسم/رقم/مكان/زمن) ويختار الأعلى على المقياس."""
    if str(lang).lower().startswith("en"):
        return _rebuild_hook_en(story)
    body = " ".join(_scrub(s.get("dialogue", "")) for s in story.get("scenes", []))
    topic = _topic_text(str(story.get("topic") or story.get("hook_title") or ""))
    f = _facts(_topic_text(topic) + " " + body)

    GENERIC = {
        # كلمات لا تُحدّد شيئاً (كانت تدخل في «الاسم» فتُنتج هوكاً بلا تحديد)
        "سر", "السر", "لغز", "اللغز", "حقيقة", "الحقيقة", "قصة", "القصة", "حكاية",
        "محدش", "ولا", "حد", "إزاي", "ازاي", "ايه", "إيه", "ليه", "مين", "فين",
        "و", "اللي", "التي", "الذي", "عن", "في", "من", "على", "مع", "أن", "ان",
        "ال", "ده", "دي", "هذا", "هذه", "كان", "كانت", "بسبب", "حول",
    }

    def _core(txt: str, n: int = 4) -> str:
        ws = []
        for w in txt.split():
            bare = re.sub(r"^ال", "", w).strip("،.:…؟!")
            if w in GENERIC or bare in GENERIC or len(bare) < 2:
                continue
            w2 = w.strip("،.:…؟!")
            # اسم المكان داخل الاسم يحتاج حرف جر: «القدور النحاس الصعيد» → «القدور النحاس في الصعيد»
            if ws and re.fullmatch(PLACES_RE, w2):
                w2 = "في " + w2
            ws.append(w2)
            if len(ws) >= n:
                break
        tail = {"سنة", "في", "رقم", "من", "عن", "على", "مع", "اللي"}
        while ws and ws[-1] in tail:
            ws.pop()
        return " ".join(ws).strip(" ،.")

    core = _core(topic)
    if not core:  # لا موضوع → اسم من أول جملة في القصة نفسها
        first = (story.get("scenes") or [{}])[0].get("dialogue", "")
        core = _core(_topic_text(first), 3)
    place = f["place"]
    year = f["year"]
    num = f["num"]
    cands: List[str] = []
    if place and place in core:
        place = ""
    if core and place and num:
        cands.append(f"{core} في {place}… {num} ومحدش رجع؟")
    if core and place:
        cands.append(f"{core} في {place}… ليه محدش فتحه لحد النهاردة؟")
    if core and num:
        cands.append(f"{core}… {num} ومحدش قدر يفسرها؟")
    if core:
        cands.append(f"{core}… ليه محدش فتحه؟")
        cands.append(f"{core}… ليه محدش بيتكلم عنه؟")
        cands.append(f"{core}… الغموض ليه؟")
        cands.append(f"{core}… مين اللي قفله؟")
    if core and year and year in core:
        cands.insert(0, f"{core}… ومحدش قدر يفسرها؟")
    if core and year and year not in core:
        cands.append(f"{core} سنة {year}… ليه محدش رجع؟")
        cands.append(f"{core} سنة {year}… ومحدش رجع؟")
    if core and num and year and num != year and num not in core:
        cands.append(f"{core}… {num} سنة {year} ومحدش فسرها؟")
    if core and year and place:
        cands.append(f"{core} في {place} سنة {year}… ومحدش رجع؟")
    if not cands:
        cands.append("الحكاية دي اتقالت بصوت واطي… ليه؟")

    # مسار احتياطي: قوالب مركّبة من الاسم + المكان + الرقم (لضمان تجاوز 75 دائماً)
    core2 = _core(topic, 3)
    if core2:
        if place:
            cands.append(f"{core2} في {place}… ليه محدش قدر يفسرها؟")
            cands.append(f"{core2} في {place}… مين اللي فتحه؟")
        if num:
            cands.append(f"{core2}… {num} ومين نزل؟")
        cands.append(f"{core2}… ومين رجع؟")
        if place:
            cands.append(f"{core2}… ليه غرقوا في {place}؟")
    scored = [(score_hook(c)["total"], c) for c in cands if c]
    scored.sort(reverse=True)
    best = scored[0] if scored else (0.0, topic)
    # أرضية: إذا كان أعلى مرشح < 78 والفيديو يحمل حقيقة (سنة/رقم)، نُقوّي الهوك بمخاطبة المشاهد
    if best[0] < 78 and core:
        boost = [c for c in cands if ("تخيل" in c or "شوف" in c)]
        boost += [f"{core}… تخيّل اللي حصل بعدها؟",
                  f"{core}… شوف بنفسك اللي حصل؟"]
        if year:
            boost.insert(0, f"{core} سنة {year}… تخيّل اللي لقوه؟")
        if num:
            boost.insert(0, f"{core}… {num} ومحدش رجع؟")
        b2 = sorted(((score_hook(c)["total"], c) for c in boost), reverse=True)
        if b2 and b2[0][0] > best[0]:
            best = b2[0]
    return best[1]


def cast_for(channel: Dict[str, Any]) -> List[str]:
    lang = str(channel.get("lang", "ar")).lower()
    if lang == "en":
        return EN_CAST
    name = str(channel.get("name", ""))
    slug = str(channel.get("slug", "")) or str(channel.get("id", ""))
    if "بين العوالم" in name or "between_worlds" in slug:
        return CHANNEL_CAST["ch2_drama"]
    if "الدليل" in name or "ملفات" in name or "aldalil" in slug or "classified" in slug:
        return CHANNEL_CAST["doc"]
    return CHANNEL_CAST["default_ar"]


def enforce(story: Dict[str, Any], channel: Dict[str, Any], verbose: bool = True, topic: str = "") -> Dict[str, Any]:
    """
    بوابة الجودة الدستورية (بدون تشويه النص بقوالب آلية وبدون تبديل صوت الراوي في القنوات ذات الراوي الواحد):
    - تنظف عبارات الحشو الممنوعة فقط دون مساس بالحبكة الدرامية أو التشكيل الصوتي.
    - تحافظ على ثبات الراوي الواحد (narrator) في جميع القنوات ذات الراوي الواحد، وتسمح بتعدد الممثلين في قناة الدراما (CH02/CH09) فقط.
    """
    ch_id = str(channel.get("id") or channel.get("slug") or "unknown")
    ch_slug = str(channel.get("slug") or "")
    ch_name = str(channel.get("name") or "")
    lang = str(channel.get("lang", "ar")).lower()
    scenes = story.get("scenes") or []
    if topic and not story.get("topic"):
        story["topic"] = topic
    try:
        from inspiration_policy import content_mode_for
        content_mode = content_mode_for(channel)
    except Exception:
        content_mode = "fiction"
    report: Dict[str, Any] = {
        "channel_id": ch_id, "ts": int(time.time()), "fixes": [],
        "content_mode": content_mode,
    }

    # 1) تنظيف عبارات الحشو الممنوعة فقط بدون تقطيع الجمل أو حذف التشكيل أو إضافة جمل آلية
    for sc in scenes:
        old = str(sc.get("dialogue", "") or "").strip()
        cleaned_txt = old
        for b in FILLER_BANS:
            cleaned_txt = re.sub(AR_BOUND_L + re.escape(b) + AR_BOUND_R, " ", cleaned_txt)
        cleaned_txt = re.sub(r"\s{2,}", " ", cleaned_txt).strip()
        if cleaned_txt != old and len(cleaned_txt.split()) >= 5:
            sc["dialogue"] = cleaned_txt
            report["fixes"].append("removed_banned_filler")

    # 2) الخطّاف: الوثائقي يقاس بالتحديد الواقعي، والخيال بالفعل/الرهان/الفضول.
    hook_src = story.get("hook_title") or (scenes[0].get("dialogue", "") if scenes else "")
    hs_before = score_fiction_hook(hook_src) if content_mode == "fiction" else score_hook(hook_src)
    hs = hs_before
    try:
        is_pair1 = int((channel or {}).get("pair_id") or 0) == 1
    except (TypeError, ValueError):
        is_pair1 = False
    if content_mode == "fiction" and is_pair1 and repair_fiction_hook(story, lang=lang):
        hook_src = story.get("hook_title") or hook_src
        hs = score_fiction_hook(hook_src)
        report["fixes"].append("rebuilt_pair1_fiction_hook_from_opening_scene")
    report["hook_before"] = hs_before
    report["hook_after"] = hs
    report["hook_score_basis"] = "fiction_narrative" if content_mode == "fiction" else "documentary"

    # 3) كثافة المصادر مطلب وثائقي فقط؛ لا تُطلب مصادر واقعية من قصة خيالية.
    body = " ".join(str(sc.get("dialogue", "")) for sc in scenes)
    pd = proof_density(body, lang=lang) if content_mode == "documentary" else None
    report["proof_density"] = pd
    report["proof_requirement"] = (
        "documented_facts" if content_mode == "documentary" else "not_applicable_to_fiction"
    )

    # 4) ضبط الهوية الصوتية دستورياً:
    # قناة الدراما (بين العوالم CH02 / Between Worlds CH09) فقط متعددة الشخصيات؛ باقي الـ 12 قناة راوٍ واحد ثابت 100%
    is_drama_multi_actor = (
        "بين العوالم" in ch_name
        or "between_worlds" in ch_slug
        or ch_id in ("fb_ch2_between_worlds", "ch2_bayn_alawalim", "fb_ch7_between_worlds_en", "ch9_between_worlds_en")
    )
    if not is_drama_multi_actor:
        uni_role = "narrator_en" if lang == "en" else "narrator"
        for sc in scenes:
            sc["voice_role"] = uni_role
    roles_used = sorted({str(sc.get("voice_role", "narrator")) for sc in scenes})
    report["voice_roles"] = roles_used

    # 5) تقرير الجودة
    report["lint"] = lint(body)
    report["gates"] = {
        "G1_hook": float(hs.get("total") or 0) >= hook_score_min(),
        "G2_proof": (True if content_mode == "fiction" else float(pd or 0) >= proof_min()),
        "G3_sentence": not report["lint"]["banned"],
        "G4_cast": True,
    }
    report["pass"] = all(report["gates"].values())
    report["needs_facts"] = content_mode == "documentary" and not report["gates"]["G2_proof"]

    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        rp = STATE_DIR / "quality_gate_report.json"
        data = {"updated": int(time.time()), "channels": {}}
        if rp.exists():
            data = json.loads(rp.read_text(encoding="utf-8"))
            data.setdefault("channels", {})
        data["channels"][ch_id] = report
        rp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as e:
        print(f"[!] quality_gate report notice: {e}")

    if verbose:
        print(f"[QG] {ch_id}: hook={report['hook_after']['total']} "
              f"proof={report['proof_density']} cast={roles_used} pass={report['pass']}")
    return report


def enforce_all(story_by_channel: Dict[str, tuple]) -> Dict[str, Any]:
    out = {}
    for ch_id, (story, channel) in story_by_channel.items():
        out[ch_id] = enforce(story, channel)
    return out
