# -*- coding: utf-8 -*-
"""
Empire Quality Engine — Arabic text QA + hook scoring.
يقيس بوابات الجودة G1..G3 على النص العربي (فصحى/عامية مصرية).
لا يعتمد على أي API — يعمل محلياً 100%.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field

AR_DIACRITICS = re.compile(r"[\u064B-\u0652\u0670\u0640]")
WORD = re.compile(r"[\w\u0600-\u06FF]+")
SENT_SPLIT = re.compile(r"(?<=[.!؟…])\s+|\n+")

FILLER_BANS = [
    "في فيديو النهاردة", "في هذا الفيديو", "سنتحدث عن", "هنحكي لكم",
    "لقد", "يُعتبر", "يعتبر", "من المعروف أن", "في عالم", "لا شك أن",
    "كما نعلم جميعا", "كما نعلم جميعاً", "بدون مقدمات", "نبدأ على بركة الله",
    "اشترك في القناة", "اعمل لايك", "من فضلك اشترك",
]

# مؤشرات البرهان: أرقام، سنوات، أسماء أعلام (تقريبية)، أماكن، مصادر
PROOF_PATTERNS = [
    re.compile(r"\b\d{3,4}\b"),                      # سنوات/أرقام
    re.compile(r"[٠-٩]{3,}"),                        # أرقام هندية
    re.compile(r"\b(سنة|عام|ساعات|دقيقة|كيلو|متر|جنيه|دولار|ميل)\b"),
    re.compile(r"(سجل|تقرير|وثيقة|محضر|جريدة|الأهرام|أرشيف|شهادة|تحقيق|مصدر)"),
    re.compile(r"\b(في|بـ|بمنطقة|قرية|مدينة|شارع|محطة|قطر|ميناء)\s+[A-Z\u0621-\u064A]{3,}"),
]

THREAT_WORDS = ["اختفى", "مات", "قتل", "خطر", "تحذير", "ممنوع", "خسارة", "فقد", "اختفاء",
                "سر", "لغز", "جرima", "جريمة", "مجهول", "محدش", "ولا حد", "مفيش"]
CURIOSITY_WORDS = ["ليه", "إزاي", "ايه", "إيه", "مين", "فين", "امتى", "إمتى", "لغز", "سر", "سبب", "حقيقة"]


def clean(t: str) -> str:
    return AR_DIACRITICS.sub("", t or "").strip()


def word_count(t: str) -> int:
    return len(WORD.findall(clean(t)))


def sentences(t: str) -> list[str]:
    return [s.strip() for s in SENT_SPLIT.split(clean(t)) if s.strip()]


@dataclass
class HookScore:
    total: float
    specificity: float
    stakes: float
    curiosity: float
    brevity: float
    address: float
    notes: list[str] = field(default_factory=list)


def score_hook(hook: str) -> HookScore:
    """تقييم الهوك على 100 — مطابق لمنهجية youtube-agent-skill لكن بالعربية."""
    h = clean(hook)
    w = word_count(h)
    notes = []

    specificity = 0.0
    if re.search(r"\d", h):
        specificity += 55
    if re.search(r"(سنة|عام||\b1[89]\d\d\b|\b20\d\d\b)", h):
        specificity += 20
    if re.search(r"(قرية|مدينة|شارع|محطة|قطر|صعيد|مصر|الإسكندرية|القاهرة)[^.]*", h):
        specificity += 25
    specificity = min(100, specificity)

    stakes = 0.0
    if any(x in h for x in THREAT_WORDS):
        stakes += 70
    if re.search(r"(ومحدش|ولا حد|مفيش|لسه|لحد دلوقتي|لحد النهاردة)", h):
        stakes += 30
    stakes = min(100, stakes)

    curiosity = 0.0
    if any(x in h for x in CURIOSITY_WORDS):
        curiosity += 55
    if h.rstrip().endswith(("؟", "?", "…", "...")):
        curiosity += 30
    if re.search(r"(سر|لغز|حقيقة|سبب)", h):
        curiosity += 15
    curiosity = min(100, curiosity)

    # الإيجاز: 8 كلمات مثالية، عقوبة بعد 14
    if w <= 6:
        brevity = 95
    elif w <= 10:
        brevity = 100
    elif w <= 14:
        brevity = 75
    else:
        brevity = max(0, 100 - (w - 14) * 8)
        notes.append(f"الهوك طويل ({w} كلمة) — اختصره لـ 10")

    address = 0.0
    if re.search(r"(إنت|انت|عندك|بتاعك|شوف|تخيل|لو سمعت|لو شفت)", h):
        address += 70
    if re.search(r"^[«\"]", h):
        address += 15
    address = min(100, address)

    total = (specificity * 0.30 + stakes * 0.25 + curiosity * 0.20
             + brevity * 0.15 + address * 0.10)

    for x in FILLER_BANS:
        if x in h:
            total -= 40
            notes.append(f"حشو ممنوع في الهوك: «{x}»")

    return HookScore(round(total, 1), round(specificity), round(stakes),
                     round(curiosity), round(brevity), round(address), notes)


def proof_density(text: str) -> float:
    """حقائق لكل 10 ثواني (بافتراض 2.6 كلمة/ثانية)."""
    sents = sentences(text)
    proofs = 0
    for s in sents:
        if any(p.search(s) for p in PROOF_PATTERNS):
            proofs += 1
    wc = word_count(text)
    seconds = max(1.0, wc / 2.6)
    return round(proofs / (seconds / 10.0), 2)


def lint_sentences(text: str) -> dict:
    sents = sentences(text)
    lens = [word_count(s) for s in sents]
    long_ones = [(s, n) for s, n in zip(sents, lens) if n > 22]
    avg = round(sum(lens) / max(1, len(lens)), 1)
    ban_hits = [b for b in FILLER_BANS if b in clean(text)]
    return {
        "sentences": len(sents),
        "avg_words": avg,
        "long_sentences": len(long_ones),
        "banned_phrases": ban_hits,
        "ok": (avg <= 16 and len(long_ones) == 0 and not ban_hits),
    }


def score_script(script: dict) -> dict:
    """script = {"hook": str, "body": str, "cta": str, "proofs": [...]}"""
    hook = script.get("hook", "")
    body = script.get("body", "")
    hs = score_hook(hook)
    pd = proof_density(body)
    lint = lint_sentences(body)
    gates = {
        "G1_hook": hs.total >= 75,
        "G2_proof": pd >= 1.0,
        "G3_sentence": lint["ok"],
    }
    return {
        "hook_score": hs.total,
        "hook_breakdown": hs.__dict__,
        "proof_density": pd,
        "lint": lint,
        "gates": gates,
        "pass": all(gates.values()),
    }


if __name__ == "__main__":
    import json, sys
    t = sys.argv[1] if len(sys.argv) > 1 else "القطر الصعيدي في 1954 كان بيمشي لوحده… 47 راكب ركبوه ومحدش نزل؟"
    print(json.dumps(score_hook(t).__dict__, ensure_ascii=False, indent=2))
