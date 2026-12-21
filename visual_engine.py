# -*- coding: utf-8 -*-
"""
محرك الفيديو السينمائي المتحرك الفائق V6.0 (100% Real Moving Video I2V: LTX-Video HD 576x1024 + Wan 2.2 14B I2V + 35mm Live-Action FLUX)
- يلتزم حرفياً بدستور الإنتاج السينمائي الإلزامي (صفر صور ثابتة أو Zoompan Slideshow):
  1) يولد كادرات تصوير سينمائي حي (RAW 35mm Live-Action Egyptian Cinema) بأبعاد 9:16 أو 16:9 أصلية عبر حوض الـ 100 توكن (black-forest-labs/FLUX.1-schnell).
  2) يحرك كل كادر فعلياً (Image-to-Video) بدقة عالية HD (576x1024 عمودي / 1024x576 أفقي) مع الحفاظ التام على النسبة البصرية (ImageOps.fit بدون أي مط أو تشويه للوجوه) عبر:
     - المحرك الأساسي السريع: Lightricks/ltx-video-distilled (بدقة 576x1024 الأصلية و improve_texture_flag=True).
     - المحرك الدرامي الرديف للقطات المقربة: linoyts/wan2-2-i2v-rCM (Wan 2.2 14B I2V).
  3) يرفع الدقة إلى 1080x1920 (أو 1920x1080) عبر فلتر Lanczos + Contrast Adaptive Sharpening (cas=0.65) + Unsharp مع حركة Ping-Pong انسيابية تطابق مدة الصوت بدقة.
"""

import base64
import math
import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import List, Optional
import requests
from PIL import Image, ImageOps
import _env_loader
from pair1_timing import (
    PAIR1_I2V_REQUEST_HEADROOM_SEC,
    PAIR1_LTX_MAX_REQUEST_SEC,
)

try:
    import imageio_ffmpeg
    FFMPEG_BIN = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:
    FFMPEG_BIN = shutil.which("ffmpeg") or "ffmpeg"

_HF_ROTATION_IDX = (int(os.environ.get("EMPIRE_PAIR_ID", "1") or "1") - 1) * 14
_EXHAUSTED_FLUX_TOKENS = set()
_ANON_HF_LOCAL = threading.local()


def _is_pair1_run() -> bool:
    """Scope the current quota/prompt safeguards to pair 1 as requested."""
    pair = (os.environ.get("EQ_PAIR_NUM") or os.environ.get("EMPIRE_PAIR_ID") or "").strip()
    return pair in ("1", "01")


def _anon_hf_client(space: str):
    """Cached per worker; keep this path anonymous, with replica pinning only for pair 1.

    Hugging Face may serve a Space from multiple replicas. For pair 1, pin the client
    to the replica that answers the public config probe so Gradio does not download a
    temporary /tmp/gradio result from the wrong replica (403 File not allowed).
    """
    clients = getattr(_ANON_HF_LOCAL, "clients", None)
    if clients is None:
        clients = {}
        _ANON_HF_LOCAL.clients = clients
    client = clients.get(space)
    if client is None:
        from gradio_client import Client
        # Explicit False is essential: token=None silently reuses HF_TOKEN from the
        # runner, which would spend the user's ZeroGPU quota despite this being
        # intended as an anonymous/public fallback.
        src = space
        if _is_pair1_run():
            slug = re.sub(r"[^a-z0-9-]", "-", space.lower().replace("/", "-"))
            try:
                probe = requests.get(f"https://{slug}.hf.space/config", timeout=15)
                replica = (probe.headers.get("x-proxied-replica") or "").strip()
                if probe.ok and re.fullmatch(r"[a-zA-Z0-9-]+", replica):
                    src = f"https://{slug}--{replica}.hf.space"
                    print(f"[i] Pair-1 anonymous HF Space pinned to replica {replica} for result-file routing")
                else:
                    print(f"[!] Pair-1 replica discovery unavailable (HTTP {probe.status_code}); using standard routing")
            except Exception as e:
                print(f"[!] Pair-1 replica discovery failed ({type(e).__name__}); using standard Space routing")
        client = Client(src, token=False, verbose=False)
        clients[space] = client
    return client

# ── بوابة الجودة G6 (بصريات): قالب سينمائي إلزامي ──
# 🛡️ قائمة النفي بقت **قوية** وفيها منع صريح للعري/الجنس/الاستحمام (15-12-2026).
# كان مفيهاش أي كلمة أمان — ودي سبب ظهور لقطات غير لائقة في فيديو اتنشر.
try:
    from content_safety import SAFETY_NEGATIVE as QUALITY_NEGATIVE
except Exception:  # pragma: no cover
    QUALITY_NEGATIVE = ("nudity, nude, naked, topless, bare skin, exposed skin, cleavage, "
                        "underwear, lingerie, bikini, swimsuit, see-through, sheer, transparent, "
                        "nsfw, porn, pornographic, erotic, sexual, suggestive, provocative, revealing, "
                        "cartoon, anime, illustration, painting, 3d render, cgi, plastic skin, "
                        "extra fingers, deformed hands, distorted face, oversaturated neon, spaceship, "
                        "alien, sci-fi hologram, text, watermark, logo, subtitles, numbers, dates, "
                        "sepia, yellow tint, vintage grain, old photo, blurry, low quality")
# 🛡️ نفس قائمة النفي القوية بس بصيغة أقصر لمحركات الفيديو (I2V)
_I2V_NEG = (QUALITY_NEGATIVE +
            ", inconsistent motion, jittery, static image, floating particles, green smoke")
CULTURAL_ANCHORS = ("modern luxury interior, polished marble, glass reflection, dramatic studio light, "
                    "clean architectural lines, crisp optical focus")

def _quality_cinematic(prompt: str, is_vertical: bool) -> str:
    """يصيغ الوصف كصورة فوتوغرافية وثائقية حقيقية 100% بكاميرا 35mm DSLR بإضاءة طبيعية واقعية بدون أي مظهر كرتوني أو بلاستيكي أو اصفرار.

    🔴 (صاحب المشروع 14-12-2026) ممنوع بطل/ملامح: أي برومبت فيه إِشارة لبشر
    بيتحوّل للمشهد المادي نفسه. الزوج 1 (سرداب الأساطير) ممنوع فيه أي إنسان خالص.
    """
    orient = "Vertical 9:16 documentary photograph" if is_vertical else "Wide 16:9 documentary photograph"
    # 🛡️ (15-12-2026) منع صريح: أي إشارة لبشر بتتشال من البرومبت خالص.
    # القاعدة القديمة كانت بتتطبق كـ"تحذير" بس والبرومبت كان بيفضل فيه إنسان —
    # فاتح باب لظهور وجوه و أجساد. بقيت قاسية: تشيل uman وتشيل الجلد البشري.
    try:
        from content_safety import sanitize_visual_prompt, EMPTY_HUMAN_CLAUSE, allow_humans
        safe = sanitize_visual_prompt(prompt, is_vertical=is_vertical)
        base_prompt = safe["prompt"]
        _allow = bool(safe.get("allow_humans") or allow_humans())
    except Exception:
        base_prompt = prompt
        _allow = False
        EMPTY_HUMAN_CLAUSE = ("Empty frame of people: absolutely no human, no face, no hands, "
                              "no silhouette, no person, no figure, no body, no portrait.")
    # 🔴 (15-12-2026) قناة «بين العوالم» (دراما) مسموح فيها شخصيات — فمفيش بند
    # «ممنوع بشر» يتتحقنها. باقي القنوات تبقى منع صريح.
    _human_clause = "" if _allow else f"{EMPTY_HUMAN_CLAUSE} "
    _color_clause = (
        "true-to-life colors, neutral white balance, moderate natural contrast, no overall blue/cyan filter, "
        "no heavy teal-orange grade, no oversaturation, preserve natural warm practical light"
        if _is_pair1_run() else "true-to-life natural colors, sharp optical focus, real-world textures, zero CGI, zero plastic look, zero yellow tint"
    )
    return (
        f"{orient} taken with a full-frame 35mm DSLR camera, 50mm lens, natural realistic lighting: {base_prompt}. "
        f"{_human_clause}{_color_clause}, sharp optical focus, real-world textures, no text, no numbers, no watermark"
    )
_EXHAUSTED_LTX_TOKENS = set()
_PAIR1_USED_LTX_TOKENS = set()
_FLUX_FAIL_STREAK = 0
_FLUX_HARD_STOP = False

# ══════ بوابة الحصة (G5): توزيع ذكي عبر 100 حساب HuggingFace مستقلة ══════
import threading as _threading
_QUOTA_LOCK = _threading.Lock()
_LTX_SELECTION_LOCK = _threading.Lock()
_QUOTA_STATE = {"attempts": 0, "failures": 0, "hard_stop": False}
MAX_ATTEMPTS_PER_SCENE = int(os.environ.get("EQ_MAX_I2V_ATTEMPTS", "1" if _is_pair1_run() else "4"))


def _attempt_limit() -> int:
    """Pair 1 gets one bounded I2V attempt by default; never fan out blindly."""
    default = 1 if _is_pair1_run() else MAX_ATTEMPTS_PER_SCENE
    try:
        return max(1, min(6, int(os.environ.get("EQ_MAX_I2V_ATTEMPTS", str(default)))))
    except (TypeError, ValueError):
        return max(1, min(6, default))


def _hf_pool_size() -> int:
    """عدد توكنات HuggingFace المتاحة — عشان سقف الفشل يكون نسبي مش ثابت."""
    try:
        import hf_fabric as _hf
        return len(_hf.load_tokens())
    except Exception:
        return 0


# 🔴 سقف الفشل يتناسب مع مجمع الحسابات؛ لا تجعل Pair 1 يتوقف بعد أول خطأ عابر.
# حساب Pair 1 له تدوير حصص مستقل ومحدود (FLUX/LTX/Kaggle)، أما هذا العداد
# فهو قاطع عام ويُحسب فقط لرفض الحصة/السعة، لا لمهلة شبكة أو خطأ API عابر.
_HF_POOL = _hf_pool_size()


def _default_quota_failure_limit(pool_size: int) -> int:
    pool_size = max(0, int(pool_size))
    return 4 if pool_size <= 8 else max(8, pool_size // 4)


DEFAULT_MAX_FAILURES = _default_quota_failure_limit(_HF_POOL)
try:
    MAX_FAILURES_PER_RUN = max(1, int(os.environ.get("EQ_MAX_I2V_FAILURES", str(DEFAULT_MAX_FAILURES))))
except (TypeError, ValueError):
    MAX_FAILURES_PER_RUN = DEFAULT_MAX_FAILURES
print(f"[QUOTA-GUARD] مجمع HF = {_HF_POOL} توكن → سقف فشل I2V لهذه الدورة = {MAX_FAILURES_PER_RUN}")

# 🔴 سقف زمني إجمالي لمحركات ZeroGPU على مدار الدورة كلها.
# تشخيص 14-12-2026: موجات «112ث مطلوبة مقابل 42ث متبقية» كانت بتعيد المحاولة
# بسرعة من غير ما توقف المحرك، فالوقت بيتاكل والرندر بيموت في التايم آوت.
# هنا بنقيس الوقت الفعلي: أول ما نعدّي السقف نوقف I2V ونحوّل الباقي للستوك المجاني.
_I2V_BUDGET_SEC = float(os.environ.get("EQ_ZEROGPU_BUDGET_SEC", "21600"))
_I2V_DEADLINE = time.monotonic() + _I2V_BUDGET_SEC


def _quota_guard(kind: str) -> bool:
    """يسمح بالمحاولة أو يوقفها قبل أن تُحرق حصة المشروع كله.

    🛡️ بند 6 (صاحب المشروع 14-12-2026): أول ما الحصة تخلص، بنوسّس حارس الحصة
    العام (`quota_guard`) عشان الزوج اللي واقف يتسجّل ويتكمل من نفس القصة في
    التشغيل الجاي — من غير أي بديل رديء.
    """
    try:
        import quota_guard as _qg
    except Exception:
        _qg = None
    if _is_pair1_run() and _qg is not None and _qg.is_exhausted():
        with _QUOTA_LOCK:
            _QUOTA_STATE["hard_stop"] = True
        print(f"[🛑 QUOTA-GUARD] الزوج 1: وقف {kind} بعد نفاد حصة أحد المسارات.")
        return False
    with _QUOTA_LOCK:
        if _QUOTA_STATE["hard_stop"]:
            if _qg is not None:
                _qg.mark_exhausted(f"{kind}: الحصة كانت خلصت في هذه الدورة")
            return False
        if time.monotonic() > _I2V_DEADLINE:
            _QUOTA_STATE["hard_stop"] = True
            print(f"[⏱ QUOTA-GUARD] سقف الوقت {_I2V_BUDGET_SEC:.0f}ث انتهى — إيقاف {kind}.")
            if _qg is not None:
                _qg.mark_exhausted(f"انتهى سقف وقت ZeroGPU ({_I2V_BUDGET_SEC:.0f}ث) أثناء {kind}")
            return False
        _QUOTA_STATE["attempts"] += 1
        if _QUOTA_STATE["failures"] >= MAX_FAILURES_PER_RUN:
            _QUOTA_STATE["hard_stop"] = True
            print(f"[⛔ QUOTA-GUARD] إيقاف محاولات {kind}: تجاوزنا {MAX_FAILURES_PER_RUN} فشل في هذه الدورة.")
            if _qg is not None:
                _qg.mark_exhausted(f"تجاوزنا {MAX_FAILURES_PER_RUN} فشل I2V في هذه الدورة ({kind})")
            return False
        return True


def _quota_note_failure(kind: str):
    """يسجّل رفض حصة/سعة صريحًا؛ أخطاء الشبكة العادية لا تدخل في عداد الحصة."""
    with _QUOTA_LOCK:
        _QUOTA_STATE["failures"] += 1
    try:
        import quota_guard as _qg_f
        _qg_f.note_failure()
    except Exception:
        pass


def _flux_space_for_attempt(attempt: int, pair1: bool = False) -> str:
    """Use one best-quality FLUX attempt, then the fast model for Pair-1 free quotas."""
    if pair1:
        return "black-forest-labs/FLUX.1-dev" if int(attempt) == 0 else "black-forest-labs/FLUX.1-schnell"
    return "black-forest-labs/FLUX.1-dev" if int(attempt) < 60 else "black-forest-labs/FLUX.1-schnell"


def _is_quota_refusal(err_s: str) -> bool:
    """هل الرفض سببه الحصة/حد الطلبات؟ (وليس خطأ شبكة أو باراميتر)."""
    low = str(err_s).lower()
    hard_capacity_terms = (
        "zerogpu", "quota", "exceeded", "runs limit", "limit exceeded",
        "no gpu available", "no gpu was available", "no hardware available",
        "capacity exhausted", "rate limit", "too many requests",
    )
    status_code = bool(re.search(r"\b(?:HTTP\s*)?(?:402|429)\b", low))
    return status_code or any(term in low for term in hard_capacity_terms)


def _safe_quota_error_excerpt(err_s: str, token_value: str = "", limit: int = 220) -> str:
    """Keep diagnostic capacity text while redacting HF/Bearer credentials."""
    text = re.sub(r"(?i)(authorization\s*[:=]\s*bearer\s+)[^\s,;]+", r"\1[REDACTED]", str(err_s or ""))
    text = re.sub(r"(?i)\bbearer\s+[^\s,;]+", "Bearer [REDACTED]", text)
    text = re.sub(r"(?i)\bhf_[a-z0-9_-]{12,}\b", "[HF_TOKEN_REDACTED]", text)
    if token_value:
        text = text.replace(str(token_value), "[HF_TOKEN_REDACTED]")
    return re.sub(r"\s+", " ", text).strip()[:max(40, int(limit))]


_EXHAUSTED_WAN_TOKENS = set()
_SEEN_STOCK_URLS = set()
_POLLINATIONS_LOCK = threading.Lock()
_POLLINATIONS_LAST_CALL = [0.0]
_POLLINATIONS_MIN_INTERVAL_SEC = 45.0  # documented no-key Classic API limit
_HF_ZEROGPU_SEM = threading.Semaphore(2)

# الكلمات الكرتونية/الخيالية/القديمة المحظورة التي تسبب مظهر الرسم أو الاصفرار في FLUX
# 🔴 توقيع أسلوب موحّد (صاحب المشروع 15-12-2026): كل مشاهد الفيديو الواحد لازم تطلع
# من نفس الفيلم بنفس درجة اللون ونفس العدسة — عشان المشاهد تبقى متناسقة مش «عابر».
_STYLE_ANCHOR: list = [""]


def set_style_anchor(text: str) -> None:
    _STYLE_ANCHOR[0] = str(text or "").strip()


def style_anchor() -> str:
    return _STYLE_ANCHOR[0]


def default_style_anchor(channel_slug: str = "", topic: str = "", lang: str = "") -> str:
    """Deterministic film signature; pair-1 twins share one non-yellow grade."""
    slug = str(channel_slug or "").lower()
    if any(k in slug for k in ("ch1_serdab_alasateer", "ch8_mythic_vault_en", "mythic_vault")):
        return (
            "same film and identical natural color balance across Arabic and English: 35mm live-action documentary cinema, "
            "neutral daylight white balance, true-to-life limestone, copper, water and vegetation, "
            "moderate natural contrast with detail retained in highlights and shadows, "
            "warm practical light only where motivated by fire or sunset, neutral environmental shadows, "
            "no global cyan/blue or orange cast, no heavy teal-orange grade, no oversaturation, no HDR, no sepia, "
            "natural film texture, no text, no watermark"
        )
    import hashlib
    seed = f"{channel_slug}|{topic}|{lang}"
    h = int(hashlib.md5(seed.encode("utf-8")).hexdigest()[:8], 16)
    palettes = [
        "warm desert-gold and deep amber shadow palette",
        "cold slate-blue and bone-white palette",
        "bronze, oxblood and charcoal palette",
        "dusty rose, sand and ink-black palette",
        "olive-bronze and midnight-teal palette",
    ]
    lenses = ["anamorphic 35mm, shallow depth of field", "spherical 50mm, deep focus",
              "anamorphic 50mm, gentle lens breathing"]
    pal = palettes[h % len(palettes)]
    lens = lenses[(h // 7) % len(lenses)]
    return (f"same film, same production, consistent color grade and lens language: "
            f"ARRI Alexa 35mm, {lens}, {pal}, natural film grain, "
            f"no color shift between shots, no text, no watermark")


_FORBIDDEN_STYLE_TERMS = (
    "talismanic markings", "jinn queen", "pharaonic embroidery", "comic", "anime",
    "illustration", "painting", "cartoon", "3d render", "cgi", "neon", "cyberpunk",
    "white turban", "turban", "wool cloak", "sepia", "yellowed", "vintage 1980s",
    "vintage 1984", "1984", "1973", "old photograph", "tungsten", "kerosene lantern"
)


def _get_hf_tokens(excluded: Optional[set] = None) -> List[str]:
    excl = excluded or set()
    tokens = []
    # ✅ التعديل الوحيد المسموح: كل الـ202 توكن كانت الكود بيقرا 100 بس.
    # 102 حساب كانوا غير مرئيين بالكامل. (بقية الكود زي الأصل تماماً)
    _limit = max(300, int(os.environ.get("_HF_BULK_COUNT", "0") or 0) + 5)
    for i in range(1, _limit + 1):
        # تنظيف التوكن: الأسرار في GitHub ممكن توصل فيها اقتباسات/مسافات داخلية
        # (ده كان بيعمل InvalidHeader و401) — ناخد أول سلسلة نظيفة بس.
        t = os.environ.get(f"HF_TOKEN_{i}", "").strip().strip("'\"`")
        t = t.split()[0] if t.split() else ""
        if t and t not in tokens and t not in excl:
            tokens.append(t)
    main_t = os.environ.get("HF_TOKEN", "").strip().strip("'\"`")
    main_t = main_t.split()[0] if main_t.split() else ""
    if main_t and main_t not in tokens and main_t not in excl:
        tokens.insert(0, main_t)
    return tokens


try:  # إدارة الحصة عبر الحسابات (100 حساب = 100 حصة ZeroGPU مستقلة)
    import hf_fabric as _HF_FABRIC
except Exception:  # pragma: no cover
    _HF_FABRIC = None


def _next_hf_token(offset: int = 0, excluded: Optional[set] = None, want_sec: float = 30.0) -> Optional[str]:
    """يوزع الطلبات بالتوازي الفعلي عبر 100 حساب HuggingFace مستقل بدون تصادم."""
    global _HF_ROTATION_IDX
    tokens = _get_hf_tokens(excluded=excluded)
    if not tokens:
        return None
    with _QUOTA_LOCK:
        idx = (_HF_ROTATION_IDX + offset * 7) % len(tokens)
        _HF_ROTATION_IDX = (_HF_ROTATION_IDX + 1) % len(tokens)
        return tokens[idx]


def _ltx_request_duration(duration_sec: float, pair1: bool = False) -> float:
    """Keep the existing provider request cushion and obey each Pair's UI ceiling."""
    max_duration = PAIR1_LTX_MAX_REQUEST_SEC if pair1 else 7.0
    return max(
        5.0,
        min(max_duration, round(float(duration_sec) + PAIR1_I2V_REQUEST_HEADROOM_SEC, 1)),
    )


def _processed_motion_output_duration(
    raw_duration: float,
    target_duration: float,
    requested_duration: float,
    pair1: bool = False,
) -> float:
    """Keep Pair-1 provider headroom at real speed; other pairs keep legacy trimming."""
    target = float(target_duration)
    requested = float(requested_duration)
    if not math.isfinite(target) or target <= 0.0 or not math.isfinite(requested) or requested <= 0.0:
        raise ValueError("Motion duration inputs must be finite positive measurements")
    if not pair1:
        return max(2.5, target)
    raw = float(raw_duration)
    if not math.isfinite(raw) or raw <= 0.0:
        raise ValueError("Pair-1 provider motion duration must be a finite positive measurement")
    request_cap = max(target, requested)
    return min(max(target, raw), request_cap)


def _pair1_ltx_candidate_limit(pool_size: int) -> int:
    """Bound Pair-1 LTX quota discovery to distinct accounts, never generic retries."""
    try:
        configured = int(os.environ.get("EQ_PAIR1_LTX_QUOTA_CANDIDATES", "5"))
    except (TypeError, ValueError):
        configured = 5
    return min(max(0, int(pool_size)), max(1, min(configured, 8)))


def _next_pair1_ltx_token(offset: int = 0) -> Optional[str]:
    """Reserve an untried Pair-1 account; never send concurrent scenes to one token."""
    with _LTX_SELECTION_LOCK:
        excluded = _EXHAUSTED_LTX_TOKENS | _PAIR1_USED_LTX_TOKENS
        token = _next_hf_token(offset, excluded=excluded, want_sec=120.0)
        if token:
            _PAIR1_USED_LTX_TOKENS.add(token)
        return token


def _hf_note_spend(token_value: str, sec: float, failed: bool = False, exhausted: bool = False):
    """يُسجّل استهلاك ZeroGPU/الفشل في السجل الدائم (state/hf_quota_ledger.json)."""
    if _HF_FABRIC is None:
        return
    try:
        names = {f"HF_TOKEN_{i}": t for i, t in enumerate(_get_hf_tokens(), start=1)}
        name = next((n for n, v in names.items() if v == token_value), "HF_TOKEN_unmapped")
        _HF_FABRIC.QuotaLedger().spend(name, sec=sec, failed=failed, exhausted=exhausted)
    except Exception:
        pass


def _enrich_cinematic_prompt(raw_prompt: str, is_vertical: bool = True, angle_variant: str = "main") -> str:
    """
    الصياغة السينمائية المعتمدة V13.0/V10.1:
    - تحقيقات الدليل الأخير (FBI / Forensic / Heist): تصوير وثائقي تحقيقي داكن وواقعي 100% (Chiaroscuro، ملفات وأدلة وخرائط، 0% كرتون).
    - دراما وتشويق (دفتر راوي / بين العوالم): تصوير سينمائي مصري واقعي حي 35mm ARRI Alexa.
    - باقي القنوات: 8K IMAX Photorealistic 35mm.
    """
    base = raw_prompt.strip()
    for bad in _FORBIDDEN_STYLE_TERMS:
        base = re.sub(re.escape(bad), "", base, flags=re.IGNORECASE)

    aspect_lbl = "Vertical 9:16" if is_vertical else "Horizontal 16:9"
    low = base.lower()
    if any(k in low for k in ("fbi", "forensic", "evidence", "heist", "crime scene", "dossier", "investigative", "vault", "scalpel", "vhs", "blueprint", "map", "police", "museum", "parachut", "boeing", "prison", "alcatraz", "cipher")):
        prefix = (
            f"{aspect_lbl} realistic investigative documentary photograph taken with a 35mm DSLR camera, "
            "natural indoor and forensic lighting, authentic physical crime scene evidence, sharp optical focus: "
        )
    elif any(k in low for k in ("two-shot", "over-the-shoulder", "shot-reverse-shot", "reaction close-up", "egyptian", "cairo", "train", "carriage", "hospital", "doctor", "station", "apartment")):
        prefix = (
            f"{aspect_lbl} realistic live-action documentary photograph taken with a 35mm DSLR camera, "
            "natural daylight and indoor lighting, sharp optical focus: "
        )
    else:
        prefix = (
            f"{aspect_lbl} realistic documentary photograph taken with a 35mm DSLR camera, "
            "true-to-life natural colors, natural lighting, sharp focus: "
        )
    _anchor = style_anchor()
    _tail = (f". Same film as the rest of the episode: {_anchor}. "
             if _anchor else ". ")
    # 📌 بصمة القناة الملهمة (صاحب المشروع 17-12-2026) — إضاءة/ألوان/لقطات/حركة
    try:
        from inspiration_policy import visual_terms as _vterms
        _vt = _vterms()
        if _vt:
            _tail += f"Inspired look: {_vt}. "
    except Exception:
        pass
    # 🎯 وصفة اللقطة (Phase 2 — صاحب المشروع 17-12-2026): كادر/كاميرا/انتقال/إيقاع
    try:
        from inspiration_policy import shot_recipe_text as _sr
        _srt = _sr()
        if _srt:
            _tail += f"Shot recipe: {_srt}. "
    except Exception:
        pass
    try:
        from content_safety import allow_humans as _allow_humans
        _humans_allowed = bool(_allow_humans())
    except Exception:
        _humans_allowed = False
    _no_humans = ("" if _humans_allowed else
                  ", no people, no person, no human, no face, no hands, no body")
    return (f"{prefix}{base}{_tail}"
            "Zero cartoon, zero CGI, zero plastic skin, zero yellow tint, no text, no letters, "
            f"no numbers, no watermark, no logos{_no_humans}.")


def _try_cloudflare_flux_image(prompt: str, out_img: Path, target_w: int, target_h: int, call_idx: int) -> bool:
    """Use the already-configured Workers AI FLUX fallback without touching HF quota."""
    cf_acc = os.environ.get("CF_ACCOUNT_ID", "").strip()
    cf_tok = os.environ.get("CF_API_TOKEN", "").strip()
    if not (cf_acc and cf_tok):
        return False
    with _POLLINATIONS_LOCK:
        for _ in range(3):
            try:
                import io
                cf_url = f"https://api.cloudflare.com/client/v4/accounts/{cf_acc}/ai/run/@cf/black-forest-labs/flux-1-schnell"
                response = requests.post(
                    cf_url,
                    headers={"Authorization": f"Bearer {cf_tok}"},
                    json={"prompt": prompt, "steps": 4},
                    timeout=30,
                )
                if response.status_code == 200:
                    image_b64 = response.json().get("result", {}).get("image")
                    if image_b64:
                        image_bytes = base64.b64decode(image_b64)
                        if len(image_bytes) > 15000:
                            with Image.open(io.BytesIO(image_bytes)) as image:
                                ImageOps.fit(image.convert("RGB"), (target_w, target_h), method=Image.Resampling.LANCZOS).save(
                                    str(out_img), "JPEG", quality=96
                                )
                            if out_img.exists() and out_img.stat().st_size > 15000:
                                print(
                                    f"[✓] Cloudflare FLUX.1-schnell Keyframe ({target_w}x{target_h}) "
                                    f"generated [scene #{call_idx+1}] ({out_img.stat().st_size // 1024} KB)"
                                )
                                return True
                time.sleep(0.5)
            except Exception as exc:
                print(f"[!] Cloudflare FLUX notice: {type(exc).__name__}")
                time.sleep(0.5)
    return False


def generate_flux_image(
    prompt: str,
    out_img: Path,
    is_vertical: bool = True,
    call_idx: int = 0,
    angle_variant: str = "main"
) -> bool:
    """توليد كادر تصوير سينمائي حي 35mm بدقة 768x1344 (9:16) أو 1344x768 (16:9) عبر black-forest-labs/FLUX.1-schnell بدون أي علامات مائية."""
    out_img = Path(out_img)
    out_img.parent.mkdir(parents=True, exist_ok=True)
    if _is_pair1_run():
        try:
            import quota_guard as _qg_img
            if _qg_img.is_exhausted():
                print(f"[🛑 QUOTA-GUARD] الزوج 1: تخطي صورة المشهد #{call_idx+1} بعد نفاد الحصة.")
                return False
        except Exception:
            pass
    enriched_prompt = _quality_cinematic(_enrich_cinematic_prompt(prompt, is_vertical=is_vertical, angle_variant=angle_variant), is_vertical)
    target_w, target_h = (768, 1344) if is_vertical else (1344, 768)

    # 1.5 Cloudflare Workers AI (كاحتياط ثانوي فقط بعد FLUX.1-dev الأصلي)
    if False:
        try:
            import io
            cf_url = f"https://api.cloudflare.com/client/v4/accounts/{cf_acc}/ai/run/@cf/black-forest-labs/flux-1-schnell"
            r = requests.post(
                cf_url,
                headers={"Authorization": f"Bearer {cf_tok}"},
                json={"prompt": enriched_prompt, "negative_prompt": QUALITY_NEGATIVE, "steps": 6},
                timeout=30
            )
            if r.status_code == 200:
                b64 = r.json().get("result", {}).get("image")
                if b64:
                    img_bytes = base64.b64decode(b64)
                    if len(img_bytes) > 15000:
                        with Image.open(io.BytesIO(img_bytes)) as im:
                            ImageOps.fit(im.convert("RGB"), (target_w, target_h), method=Image.Resampling.LANCZOS).save(str(out_img), "JPEG", quality=96)
                        print(f"[✓] Cloudflare FLUX.1-schnell Keyframe ({target_w}x{target_h}) generated ({out_img.stat().st_size // 1024} KB)")
                        return True
        except Exception as e:
            print(f"[!] Cloudflare FLUX notice: {e}")

    # Free no-key Classic image API: documented 1 image / 45s per IP, max area 768x768.
    # Never hammer retries; serialize and pace every request so the free route is used honestly.
    try:
        if os.environ.get("EQ_IMAGE_ORDER", "pollinations").strip().lower() in ("hf", "anon_hf"):
            raise RuntimeError("hf_preferred_by_env")
        import io
        import urllib.parse
        if _is_pair1_run():
            # Pair 1 only: front-load its approved grade and retain enough of the scene.
            # The old 300-char slice dropped Phase 1/2 palette guidance at the prompt tail.
            anchor = style_anchor()
            scene_text = re.sub(r"\s+", " ", enriched_prompt).strip()[:900]
            short_clean_p = (
                "Photorealistic natural-color 35mm live-action frame; neutral daylight white balance; "
                "true-to-life stone, copper, water and vegetation; moderate contrast with shadow detail; "
                "warm practical light only when the scene motivates it, subtle cool ambient shadows; "
                "no overall blue/cyan filter, no heavy teal-orange grade, no oversaturation, no HDR, no sepia. "
                f"Maintain this film grade: {anchor[:700]}. Scene: {scene_text}. "
                "No text, watermark, logo, people, faces, hands, artificial color cast, or washed-out monochrome."
            )
            request_w, request_h = (432, 768) if is_vertical else (768, 432)
        else:
            # Preserve the existing behavior for all other pairs.
            short_clean_p = (
                "photorealistic cinematic 35mm film frame, dramatic natural lighting, "
                f"realistic physical materials: {enriched_prompt[:300]}. "
                "No text, no watermark, no logo, no people, no person, no human, no face, no body."
            )
            request_w, request_h = (768, 768)
        q_enc = urllib.parse.quote(short_clean_p)
        seed_val = 2026 + call_idx * 17
        p_url = f"https://image.pollinations.ai/prompt/{q_enc}?width={request_w}&height={request_h}&seed={seed_val}&nologo=true"
        with _POLLINATIONS_LOCK:
            wait = max(0.0, _POLLINATIONS_MIN_INTERVAL_SEC - (time.monotonic() - _POLLINATIONS_LAST_CALL[0]))
            if wait:
                print(f"[Pollinations free limit] waiting {wait:.0f}s before next image request")
                time.sleep(wait)
            if _is_pair1_run():
                try:
                    import quota_guard as _qg_pace
                    if _qg_pace.is_exhausted():
                        print("[🛑 QUOTA-GUARD] الزوج 1: أُلغيت صورة منتظرة بعد نفاد الحصة.")
                        return False
                except Exception:
                    pass
            _POLLINATIONS_LAST_CALL[0] = time.monotonic()
            try:
                rp = requests.get(p_url, timeout=75)
                if rp.status_code == 200 and len(rp.content) > 15000:
                    with Image.open(io.BytesIO(rp.content)) as im:
                        rgb_im = im.convert("RGB")
                        cw, ch = rgb_im.size
                        cropped = rgb_im.crop((int(cw * 0.03), int(ch * 0.03), int(cw * 0.94), int(ch * 0.94)))
                        ImageOps.fit(cropped, (target_w, target_h), method=Image.Resampling.LANCZOS).save(str(out_img), "JPEG", quality=96)
                    print(f"[✓] Pollinations Classic keyframe ({target_w}x{target_h}) generated ({out_img.stat().st_size // 1024} KB)")
                    return True
                print(f"[Pollinations Classic] no image returned (HTTP {rp.status_code}, {len(rp.content)} bytes); not retrying this request")
                if rp.status_code in (401, 402, 403, 429):
                    try:
                        import quota_guard as _qg_p
                        _qg_p.mark_exhausted(f"Pollinations free image endpoint HTTP {rp.status_code}; stop this run before repeated retries")
                    except Exception:
                        pass
            except Exception as e:
                print(f"[Pollinations Classic] request failed ({type(e).__name__}); not retrying this request")
    except Exception as e:
        print(f"[!] Pollinations image notice: {type(e).__name__}")

    # In quota-protection mode, never fall through to a ZeroGPU image request.
    # Pollinations failure is explicit so the caller can stop safely.
    if os.environ.get("EQ_IMAGE_ORDER", "pollinations").strip().lower() == "pollinations_only":
        print(f"[✗] Pollinations-only mode: no keyframe available for scene #{call_idx+1}; HF quota untouched.")
        return False

    # Pair 1 has preconfigured Cloudflare credentials in the production workflow.
    # Prefer this separate quota pool before consuming any HF ZeroGPU candidates.
    if _is_pair1_run() and _try_cloudflare_flux_image(enriched_prompt, out_img, target_w, target_h, call_idx):
        return True

    # 1. HuggingFace ZeroGPU Pool (100 tokens): المحرك الأساسي الفائق black-forest-labs/FLUX.1-dev (24 خطوة واقعية كاملة) ثم FLUX.1-schnell
    global _FLUX_HARD_STOP, _FLUX_FAIL_STREAK
    hf_tokens = _get_hf_tokens(excluded=_EXHAUSTED_FLUX_TOKENS)
    if not hf_tokens:
        _EXHAUSTED_FLUX_TOKENS.clear()
        hf_tokens = _get_hf_tokens()
    # مهم جداً: لما الحصة تكون خلصت على كل الحسابات، مفيش فايدة نعيد المحاولة
    # 1752 مرة على كل مشهد (ده اللي كان بيعلّق التشغيل ساعات).
    # ✅ الإصلاح: العدّاد العام كان بيوقف **كل** الحسابات بعد 40 فشل
    # (حتى على حسابات مختلفة). دلوقتي بنحكم على الحسابات نفسها:
    # لو _EXHAUSTED_FLUX_TOKENS خلصت كلها = مفيش فايدة، نوقف.
    _left_tokens = [t for t in _get_hf_tokens() if t not in _EXHAUSTED_FLUX_TOKENS]
    if _FLUX_HARD_STOP:
        # فشلنا في 90+ محاولة متتالية: الحصة ميتة النهاردة — منضيّعش وقت على الحسابات
        hf_tokens = []
    _pair1_quota_refused = False
    if hf_tokens and _left_tokens:
        try:
            from gradio_client import Client
            # Keep Pair 1 rotation deliberately small: a quota refusal excludes
            # that token and allows only the configured number of distinct
            # candidates. Other runs retain their existing minimum retry policy.
            _configured_tries = max(1, int(os.environ.get("EQ_FLUX_MAX_TRY", "6")))
            _max_try = min(
                len(hf_tokens),
                _configured_tries if _is_pair1_run() else max(3, _configured_tries),
            )
            for attempt in range(_max_try):
                tok = _next_hf_token(call_idx * 7 + attempt * 3 + 11, excluded=_EXHAUSTED_FLUX_TOKENS)
                if not tok:
                    break
                sp_kf = _flux_space_for_attempt(attempt, pair1=_is_pair1_run())
                try:
                    with _HF_ZEROGPU_SEM:
                        client = Client(sp_kf, token=tok, verbose=False)
                        if sp_kf == "black-forest-labs/FLUX.1-dev":
                            job = client.submit(
                                prompt=enriched_prompt,
                                seed=2026 + call_idx * 29 + attempt,
                                randomize_seed=False,
                                width=target_w,
                                height=target_h,
                                guidance_scale=3.5,
                                num_inference_steps=24,
                                api_name="/infer"
                            )
                        else:
                            job = client.submit(
                                prompt=enriched_prompt,
                                seed=2026 + call_idx * 29 + attempt,
                                randomize_seed=False,
                                width=target_w,
                                height=target_h,
                                num_inference_steps=4,
                                api_name="/infer"
                            )
                        res = job.result(timeout=42)
                    img_path = res[0] if isinstance(res, (tuple, list)) else res
                    if isinstance(img_path, list) and img_path:
                        img_path = img_path[0]
                    if isinstance(img_path, dict):
                        img_path = (img_path.get("image") or {}).get("path") if isinstance(img_path.get("image"), dict) else (img_path.get("path") or img_path.get("url"))
                    if img_path and os.path.exists(img_path):
                        with Image.open(img_path) as im:
                            ImageOps.fit(im.convert("RGB"), (target_w, target_h), method=Image.Resampling.LANCZOS).save(str(out_img), "JPEG", quality=97)
                        if out_img.exists() and out_img.stat().st_size > 15000:
                            print(f"[✓] Native 35mm DSLR Keyframe ({target_w}x{target_h}) generated via {sp_kf} [scene #{call_idx+1}] ({out_img.stat().st_size // 1024} KB)")
                            _FLUX_FAIL_STREAK = 0
                            return True
                except Exception as e:
                    err_s = str(e)
                    m_left = re.search(r"vs\.\s*(-?\d+)s\s*left", err_s)
                    capacity_refusal = _is_quota_refusal(err_s) or bool(
                        m_left and int(m_left.group(1)) < 8
                    )
                    if _is_pair1_run() and capacity_refusal:
                        _EXHAUSTED_FLUX_TOKENS.add(tok)
                        _pair1_quota_refused = True
                        print(
                            f"[↪ PAIR1 FLUX] quota/capacity refusal on candidate {attempt + 1}/{_max_try} ({sp_kf}); "
                            "excluding this account and trying the next bounded candidate."
                        )
                        print(f"[PAIR1 FLUX DIAGNOSTIC] {_safe_quota_error_excerpt(err_s, tok)}")
                        continue
                    if capacity_refusal:
                        _EXHAUSTED_FLUX_TOKENS.add(tok)
                        _quota_note_failure("FLUX")
                    # A timeout, transport error, or bad Space response is not proof
                    # that a ZeroGPU account is out of quota. Keep it out of the
                    # quota circuit-breaker count; Pair 1 has separate bounded retries.
                    _FLUX_FAIL_STREAK += 1
                    if _FLUX_FAIL_STREAK >= 20:
                        _FLUX_HARD_STOP = True
                        try:
                            import quota_guard as _qg_flux
                            _qg_flux.mark_exhausted(
                                "FLUX hit 20 consecutive request failures; stopping before more account probes"
                            )
                        except Exception:
                            pass
                    if _FLUX_FAIL_STREAK in (5, 10, 15):
                        print(f"[!] FLUX request failure streak: {_FLUX_FAIL_STREAK} — switching to configured fallbacks")
                    if _FLUX_FAIL_STREAK < 20:
                        print(f"[!] HF {sp_kf} retry #{attempt+1} ({err_s[:70]})")
                    time.sleep(0.2)
        except Exception:
            pass

    # Defer the Pair-1 hard stop until every enabled backend has had its bounded
    # chance. If HF quota was refused and the anonymous fallback is disabled or
    # unavailable, the final fail-closed return below records exhaustion.

    # Other pairs retain the existing HF-first order; Pair 1 already tried
    # Cloudflare before ZeroGPU so it must not spend that fallback twice.
    if not _is_pair1_run() and _try_cloudflare_flux_image(enriched_prompt, out_img, target_w, target_h, call_idx):
        return True

    # 3. Public Hugging Face FLUX.1-schnell fallback: no token, no paid endpoint.
    # It is opt-in-safe and fail-closed; no local still/stock substitution.
    if os.environ.get("EQ_ANON_HF_FALLBACK", "1").strip().lower() not in ("0", "false", "off"):
        try:
            client = _anon_hf_client("black-forest-labs/FLUX.1-schnell")
            job = client.submit(
                prompt=enriched_prompt,
                seed=2026 + call_idx * 17,
                randomize_seed=False,
                width=target_w,
                height=target_h,
                num_inference_steps=4,
                api_name="/infer",
            )
            res = job.result(timeout=float(os.environ.get("EQ_ANON_IMAGE_TIMEOUT", "65")))
            img_obj = res[0] if isinstance(res, (tuple, list)) else res
            img_path = img_obj.get("path") if isinstance(img_obj, dict) else img_obj
            if img_path and os.path.exists(str(img_path)):
                with Image.open(str(img_path)) as im:
                    ImageOps.fit(im.convert("RGB"), (target_w, target_h), method=Image.Resampling.LANCZOS).save(
                        str(out_img), "JPEG", quality=96)
                if out_img.exists() and out_img.stat().st_size > 15000:
                    print(f"[✓] Anonymous HF FLUX.1-schnell keyframe ({target_w}x{target_h}) generated ({out_img.stat().st_size // 1024} KB)")
                    return True
        except Exception as e:
            print(f"[!] Anonymous HF FLUX unavailable for scene #{call_idx+1}: {str(e)[:120]}")

    if _is_pair1_run() and _pair1_quota_refused:
        try:
            import quota_guard as _qg_flux
            _qg_flux.mark_exhausted(
                f"Pair-1 FLUX: bounded {_max_try}-candidate rotation had quota refusal(s); "
                "configured image fallbacks failed or were disabled; stop before I2V/render and resume later."
            )
        except Exception:
            pass
    return False


def _probe_video_duration(video_path: Path, *, strict: bool = False) -> float:
    try:
        out = subprocess.run([FFMPEG_BIN, "-i", str(video_path)], capture_output=True, text=True).stderr
        m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", out)
        if m:
            return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    except Exception:
        pass
    # Pair 1 must never treat an unreadable provider clip as a plausible 3.5s asset.
    return 0.0 if strict else 3.5


def _fallback_plate_image(call_idx: int, is_vertical: bool = True):
    """لوحة صور محلية من المستودع (producer plates / أغلفة القنوات) كاحتياطي أخير."""
    repo_root = Path(__file__).resolve().parent
    plates = sorted((repo_root / "producer" / "empire_quality" / "assets" / "plates").glob("*.jpg"))
    if plates:
        return plates[int(call_idx) % len(plates)]
    covers = sorted((repo_root / "branding").rglob("profile_avatar.jpg")) if (repo_root / "branding").exists() else []
    if covers:
        return covers[int(call_idx) % len(covers)]
    return None


def _make_local_plate(dest: Path, is_vertical: bool, call_idx: int) -> Path:
    """آخر احتياطي: لوحة سينمائية داكنة متدرجة (Pillow) لو المستودع فاضي."""
    import random as _random
    from PIL import ImageDraw as _Draw
    w, h = (1080, 1920) if is_vertical else (1920, 1080)
    small = Image.new("RGB", (64, 64))
    px = small.load()
    rng = _random.Random(2026 + int(call_idx))
    base = [(24, 20, 16), (38, 30, 22), (16, 18, 24), (30, 24, 18)]
    c1 = base[int(call_idx) % len(base)]
    for y in range(64):
        for x in range(64):
            t = (x + y) / 128.0
            px[x, y] = tuple(int(c * (0.55 + 0.7 * t)) for c in c1)
    img = small.resize((w, h), Image.Resampling.BILINEAR).convert("RGB")
    d = _Draw.Draw(img, "RGBA")
    for _ in range(2600):
        x, y = rng.randrange(w), rng.randrange(h)
        v = rng.randrange(140, 230)
        d.point((x, y), fill=(v, v, v, 26))
    img.save(str(dest), "JPEG", quality=92)
    return dest


def _local_motion_clip(img_path, out_mp4: Path, is_vertical: bool = True,
                       duration_sec: float = 5.5, call_idx: int = 0) -> bool:
    # 🔴 بند 2 من ملاحظات صاحب المشروع (14-12-2026): ممنوع الكاميرا الطالعة النازلة
    # على صورة ثابتة. الدالة دي بقت معطّلة افتراضياً — مفيش مرجع احتياطي ثابت.
    if os.environ.get("EQ_NO_STATIC_PLATES", "1").strip() not in ("0", "false", "False"):
        print(f"[✗] Static-plate Ken Burns motion is FORBIDDEN by owner policy — scene #{int(call_idx)+1} will not use a frozen frame.")
        return False
    """حركة كاميرا محلية (Ken Burns zoompan) من صورة ثابتة — ضمان إكمال الإنتاج.

    لما حصص HuggingFace المجانية (FLUX/I2V) بتخلص في نص المشاهد، النظام كان
    بيوقف الفيديو كله (ملفات ناقصة → concat يقع). الاحتياطي ده بيحرّك الكادر
    نفسه محلياً بفلتر ffmpeg فالفيديو بيكمل ويتنشر دائماً، والمشاهد الناجحة
    بـ I2V الحقيقي بتفضل هي الأساس.
    """
    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    src = Path(img_path) if img_path else None
    if not src or not src.exists() or src.stat().st_size < 8000:
        plate = _fallback_plate_image(call_idx, is_vertical)
        if plate is not None:
            src = Path(plate)
        else:
            src = _make_local_plate(out_mp4.parent / f"_local_plate_{int(call_idx):02d}.jpg", is_vertical, call_idx)
    fw, fh = (1080, 1920) if is_vertical else (1920, 1080)
    dur = max(2.5, float(duration_sec or 5.5))
    frames = max(30, int(dur * 30))
    vf = (
        f"scale={fw * 2}:{fh * 2}:force_original_aspect_ratio=increase,"
        f"crop={fw * 2}:{fh * 2},"
        f"zoompan=z='1+0.10*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={fw}x{fh}:fps=30,"
        f"cas=0.32,fps=30,format=yuv420p"
    )
    try:
        subprocess.run(
            [FFMPEG_BIN, "-y", "-loop", "1", "-i", str(src), "-vf", vf,
             "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
             "-an", str(out_mp4)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
        return out_mp4.exists() and out_mp4.stat().st_size > 20000
    except Exception as e:
        print(f"[!] local motion clip failed ({e})")
        return False


def animate_image_to_hd_video(
    img_path: Path,
    motion_prompt: str,
    out_mp4: Path,
    is_vertical: bool = True,
    duration_sec: float = 5.5,
    call_idx: int = 0,
    prefer_wan: bool = False,
    driving_audio_path: Optional[Path] = None
) -> bool:
    """
    تحريك الكادر السينمائي فعلياً (Image-to-Video) بدقة HD عبر:
    1) محركات Wan 2.2 14B (linoyts/wan2-2-i2v-rCM & zerogpu-aoti/wan2-2-fp8da-aoti-faster & Upsampler/wan-2-2-14b-image-to-video & r3gm/wan2-2-fp8da-aoti-preview2)
       لإنتاج حركة سينمائية حية طبيعية 100% بدون أي تشويه أو جزيئات عائشوائية.
    2) المحرك الرديف السريع Lightricks/ltx-video-distilled بدقة 576x1024 HD.
    ثم رفعه إلى 1080p بفلتر Lanczos + CAS=0.70 ومطابقة زمن الصوت بدقة.
    """
    from gradio_client import Client, handle_file

    img_path = Path(img_path)
    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    i2v_w, i2v_h = (576, 1024) if is_vertical else (1024, 576)
    final_w, final_h = (1080, 1920) if is_vertical else (1920, 1080)
    prep_img = out_mp4.parent / f"_prep_{call_idx:02d}_{i2v_w}x{i2v_h}.jpg"
    raw_i2v = out_mp4.parent / f"_raw_i2v_{call_idx:02d}.mp4"

    with Image.open(img_path) as im:
        fitted = ImageOps.fit(im.convert("RGB"), (i2v_w, i2v_h), method=Image.Resampling.LANCZOS)
        fitted.save(str(prep_img), "JPEG", quality=98)

    # 🔴 (15-12-2026) الحركة كانت مثبّتة على «وش البطل وعيونه وإيده» في **كل**
    # المشاهد — وده اللي كان بيطلّع وجوه في قنوات ممنوع فيها بطل، ويعمل فيديوهات
    # مفيهاش أي تناسق بصري. دلوقتي الحركة بقت شرطية حسب القناة:
    try:
        _allow_h = allow_humans()
    except Exception:
        _allow_h = False
    if _allow_h:
        camera_choreography_styles = [
            "fast dramatic dolly push-in toward the actor's reaction and the physical evidence, expressive performance",
            "smooth 3D orbital parallax camera pan with volumetric dust motes and natural head turn",
            "cinematic macro rack-focus reveal onto the crucial evidence held in trembling hands, dramatic rim lighting shift",
            "low-angle suspense tracking shot following the character's decisive movement through dramatic shadows",
            "over-the-shoulder cinema reveal with natural actor gestures, flickering atmospheric light, realistic physics",
            "intense close-up dramatic reaction shot with subtle head nod and dynamic camera push-in",
        ]
        _motion_quality = "lifelike human motion, fully clothed actors, no nudity, no revealing clothing"
    else:
        camera_choreography_styles = [
            "fast dramatic dolly push-in toward the physical evidence and the object's surface transformation",
            "smooth 3D orbital parallax camera pan with volumetric dust motes, no people",
            "cinematic macro rack-focus reveal onto the crucial artefact and its changing material, dramatic rim lighting shift",
            "low-angle suspense tracking shot across the environment as the object changes state, dramatic shadows",
            "crane reveal of the place and the central object, flickering atmospheric light, realistic physics",
            "extreme macro material transformation with dynamic camera sweep, no people, no faces, no hands",
        ]
        _motion_quality = "no people, no person, no human, no face, no hands, no body"
    cam_style = camera_choreography_styles[call_idx % len(camera_choreography_styles)]
    if _is_pair1_run() and not _allow_h:
        # Pair 1 uses only directly observed broad cues. Do not add a random,
        # unverified camera move that can fight the action described per scene.
        clean_motion = (
            "Photorealistic live-action footage at natural speed; preserve the same subject, setting, "
            "materials, and geometry as the input frame; one physically coherent continuous action; "
            "camera movement follows the described story beat, no unrelated cutaway, no new character, "
            f"no people, no faces, no hands. Scene action: {motion_prompt}."
        )
    else:
        clean_motion = (
            f"Realistic live-action cinema shot, {cam_style}, {_motion_quality}, "
            f"crisp optical clarity: {motion_prompt}."
        )

    animated_ok = False

    if time.monotonic() > _I2V_DEADLINE:
        print(f"[⏱] سقف I2V الزمني انتهى ({_I2V_BUDGET_SEC:.0f}ث) → ستوك/لوحة محلية للمشهد #{call_idx+1}")
        return False

    def _extract_vp(res_obj):
        if isinstance(res_obj, str):
            return res_obj
        if isinstance(res_obj, dict):
            return res_obj.get("video") or res_obj.get("path")
        if isinstance(res_obj, (list, tuple)):
            for item in res_obj:
                p = _extract_vp(item)
                if p and isinstance(p, str):
                    return p
        return None

    # 1. المحرك الأول: Lightricks/ltx-video-distilled بدقة 576x1024 HD (إذا لم تكن حصة الـ 120 ثانية مستهلكة)
    req_dur = _ltx_request_duration(duration_sec, pair1=_is_pair1_run())
    _pair1_ltx_quota_refused = False
    _pair1_ltx_nonquota_failed = False
    _pair1_ltx_candidates = 0
    if _is_pair1_run() and not prefer_wan:
        _available_ltx_tokens = _get_hf_tokens(
            excluded=_EXHAUSTED_LTX_TOKENS | _PAIR1_USED_LTX_TOKENS
        )
        ltx_tries = _pair1_ltx_candidate_limit(len(_available_ltx_tokens))
        # One request per distinct account. Only a quota refusal permits moving
        # to the next account; timeouts/other errors remain fail-fast.
        _pair1_ltx_candidates = ltx_tries
        if ltx_tries == 0:
            # No untried HF account remains in this run; an independent Kaggle
            # fallback may still work without touching ZeroGPU quota.
            _pair1_ltx_quota_refused = True
    else:
        ltx_tries = _attempt_limit() if not prefer_wan else 0
    for attempt in range(ltx_tries):
        if _is_pair1_run() and not _quota_guard("LTX-Video"):
            break
        if _is_pair1_run():
            tok = _next_pair1_ltx_token(call_idx * 7 + attempt + 11)
        else:
            tok = _next_hf_token(call_idx * 7 + attempt + 11, excluded=_EXHAUSTED_LTX_TOKENS)
        if not tok:
            if _is_pair1_run() and (_EXHAUSTED_LTX_TOKENS or _PAIR1_USED_LTX_TOKENS):
                _pair1_ltx_quota_refused = True
            break
        try:
            c_ltx = Client("Lightricks/ltx-video-distilled", token=tok, verbose=False)
            job_ltx = c_ltx.submit(
                prompt=clean_motion,
                negative_prompt=_I2V_NEG,
                input_image_filepath=handle_file(str(prep_img)),
                input_video_filepath=None,
                height_ui=i2v_h,
                width_ui=i2v_w,
                mode="image-to-video",
                duration_ui=req_dur,
                ui_frames_to_use=9,
                seed_ui=200 + call_idx * 19 + attempt,
                randomize_seed=True,
                ui_guidance_scale=1.0,
                improve_texture_flag=True,
                api_name="/image_to_video"
            )
            res_ltx = job_ltx.result(timeout=65)
            vp = _extract_vp(res_ltx)
            if vp and os.path.exists(vp) and os.path.getsize(vp) > 50000:
                shutil.copy2(vp, raw_i2v)
                animated_ok = True
                if _is_pair1_run():
                    _PAIR1_USED_LTX_TOKENS.add(tok)
                    _hf_note_spend(tok, 120.0, failed=False)
                print(f"[✓] LTX-Video HD ({i2v_w}x{i2v_h}) animated scene #{call_idx+1} ({raw_i2v.stat().st_size // 1024} KB)")
                break
            if _is_pair1_run():
                _pair1_ltx_nonquota_failed = True
                print("[PAIR1 LTX DIAGNOSTIC] Provider returned no usable clip path/file; skip shared-HF retries.")
                break
        except Exception as e:
            err_s = str(e)
            if _is_pair1_run() and _is_quota_refusal(err_s):
                _EXHAUSTED_LTX_TOKENS.add(tok)
                _pair1_ltx_quota_refused = True
                _hf_note_spend(tok, 120.0, failed=True, exhausted=True)
                print(
                    f"[↪ PAIR1 LTX] quota refusal on account candidate {attempt + 1}/{ltx_tries}; "
                    "exclude this account and try the next bounded candidate."
                )
                print(f"[PAIR1 LTX DIAGNOSTIC] {_safe_quota_error_excerpt(err_s, tok)}")
                continue
            if _is_quota_refusal(err_s):
                _EXHAUSTED_LTX_TOKENS.add(tok)
                _hf_note_spend(tok, req_dur, failed=True, exhausted=True)
                _quota_note_failure("LTX-Video")
                print(f"[🛑] LTX-Video: رفض حصة — بنوقف المحرك ده فورًا بدل ما نجرّب حسابات تانية تحرق.")
                break
            if _is_pair1_run():
                _pair1_ltx_nonquota_failed = True
                detail = _safe_quota_error_excerpt(
                    err_s or f"{type(e).__name__}: {e!r}", tok, limit=140
                )
                print(f"[PAIR1 LTX DIAGNOSTIC] Non-quota provider failure: {detail or type(e).__name__}")
                break
            print(f"[!] LTX-Video HD retry #{attempt+1} ({err_s[:70]})")
            time.sleep(0.2)

    # Pair 1 never retries a different Hugging Face space or the same LTX
    # endpoint after a normal provider error. It may use one already-configured,
    # independent Kaggle I2V fallback, then still fails closed if that fails.
    if _is_pair1_run() and not animated_ok and not _pair1_ltx_quota_refused:
        if _pair1_ltx_nonquota_failed:
            print("[PAIR1 I2V] Skipping shared-HF retries; one independent Kaggle fallback is allowed.")
        else:
            print("[PAIR1 FAIL-CLOSED] Primary I2V unavailable before a safe fallback path; no retry.")
            return False

    # All Pair-1 primary failures skip the shared ZeroGPU pool's other spaces;
    # only the independent Kaggle fallback may run.
    if not animated_ok and not (_is_pair1_run() and (_pair1_ltx_quota_refused or _pair1_ltx_nonquota_failed)):
        wan_cluster = [
            "linoyts/wan2-2-i2v-rCM",
            "zerogpu-aoti/wan2-2-fp8da-aoti-faster",
            "Upsampler/wan-2-2-14b-image-to-video",
            "r3gm/wan2-2-fp8da-aoti-preview2",
        ]
        for attempt in range(_attempt_limit()):
            if not _quota_guard("Wan 2.2"):
                break
            tok = _next_hf_token(call_idx * 9 + attempt * 2 + 3, excluded=_EXHAUSTED_WAN_TOKENS)
            if not tok:
                _EXHAUSTED_WAN_TOKENS.clear()
                tok = _next_hf_token(call_idx * 5 + attempt)
                if not tok:
                    break
            sp_name = wan_cluster[(call_idx + attempt) % len(wan_cluster)]
            dur_w = 3.5 if attempt < 20 else 3.0
            steps_w = 4
            neg_w = _I2V_NEG
            try:
                c_wan = Client(sp_name, token=tok, verbose=False)
                if sp_name in ("linoyts/wan2-2-i2v-rCM", "zerogpu-aoti/wan2-2-fp8da-aoti-faster"):
                    job_wan = c_wan.submit(
                        input_image=handle_file(str(prep_img)),
                        prompt=clean_motion,
                        steps=steps_w,
                        negative_prompt=neg_w,
                        duration_seconds=dur_w,
                        guidance_scale=1.0,
                        guidance_scale_2=1.0,
                        seed=2026 + call_idx * 17 + attempt,
                        randomize_seed=False,
                        api_name="/generate_video"
                    )
                elif sp_name == "Upsampler/wan-2-2-14b-image-to-video":
                    job_wan = c_wan.submit(
                        input_image=handle_file(str(prep_img)),
                        prompt=clean_motion,
                        steps=steps_w,
                        negative_prompt=neg_w,
                        duration_seconds=dur_w,
                        guidance_scale=1.0,
                        guidance_scale_2=1.0,
                        seed=2026 + call_idx * 17 + attempt,
                        randomize_seed=False,
                        end_image=None,
                        api_name="/generate_video"
                    )
                else:
                    job_wan = c_wan.submit(
                        input_image=handle_file(str(prep_img)),
                        last_image=None,
                        prompt=clean_motion,
                        steps=steps_w,
                        negative_prompt=neg_w,
                        duration_seconds=dur_w,
                        guidance_scale=1.0,
                        guidance_scale_2=1.0,
                        seed=2026 + call_idx * 17 + attempt,
                        randomize_seed=False,
                        quality=6,
                        scheduler="UniPCMultistep",
                        flow_shift=3.0,
                        frame_multiplier=16,
                        upscale_model="2xNomosUni_compact_otf_medium",
                        upscale_factor=1.0,
                        video_component=True,
                        safe_mode=True,
                        enable_safety_checker=True,
                        api_name="/generate_video"
                    )
                res_wan = job_wan.result(timeout=65)
                vp = _extract_vp(res_wan)
                if vp and os.path.exists(vp) and os.path.getsize(vp) > 50000:
                    shutil.copy2(vp, raw_i2v)
                    animated_ok = True
                    _hf_note_spend(tok, dur_w)
                    print(f"[✓] Wan 2.2 14B ({sp_name}) animated scene #{call_idx+1} ({raw_i2v.stat().st_size // 1024} KB)")
                    break
            except Exception as e:
                err_s = str(e)
                if _is_pair1_run() and _is_quota_refusal(err_s):
                    try:
                        import quota_guard as _qg_wan
                        _qg_wan.mark_exhausted(f"Pair-1 Wan quota refusal; stop remaining motion backends: {err_s[:180]}")
                    except Exception:
                        pass
                    print("[🛑 PAIR1 FAIL-FAST] Wan quota/capacity refusal; stop without cycling other spaces.")
                    break
                m_left = re.search(r"vs\.\s*(-?\d+)s\s*left", err_s)
                if "runs limit" in err_s.lower() or (m_left and int(m_left.group(1)) < 15):
                    _EXHAUSTED_WAN_TOKENS.add(tok)
                    _hf_note_spend(tok, dur_w, failed=True, exhausted=True)
                    _quota_note_failure("Wan 2.2")
                    print(f"[🛑] Wan 2.2: رفض حصة — بنوقف المحرك ده فورًا بدل ما نجرّب حسابات تانية تحرق.")
                    break
                print(f"[!] Wan 2.2 ({sp_name}) retry #{attempt+1} ({err_s[:70]})")
                time.sleep(0.2)

    # Pair-1 quota refusals already consumed the bounded distinct-account
    # rotation above; do not re-enter the same HF space through another branch.
    if not animated_ok and not (_is_pair1_run() and (_pair1_ltx_quota_refused or _pair1_ltx_nonquota_failed)):
        req_dur = max(4.5, min(6.0, round(float(duration_sec), 1)))
        # كان 15 محاولة ثابتة بتتجاهل EQ_MAX_I2V_ATTEMPTS — دلوقتي نحترم سقف المحاولات
        for attempt in range(_attempt_limit()):
            if not _quota_guard("LTX-Video"):
                break
            tok = _next_hf_token(call_idx * 7 + attempt + 55, excluded=_EXHAUSTED_LTX_TOKENS)
            if not tok:
                _EXHAUSTED_LTX_TOKENS.clear()
                tok = _next_hf_token(call_idx * 7 + attempt)
                if not tok:
                    break
            try:
                c_ltx = Client("Lightricks/ltx-video-distilled", token=tok, verbose=False)
                job_ltx = c_ltx.submit(
                    prompt=clean_motion,
                    negative_prompt=_I2V_NEG,
                    input_image_filepath=handle_file(str(prep_img)),
                    input_video_filepath=None,
                    height_ui=i2v_h,
                    width_ui=i2v_w,
                    mode="image-to-video",
                    duration_ui=req_dur,
                    ui_frames_to_use=9,
                    seed_ui=200 + call_idx * 19 + attempt,
                    randomize_seed=False,
                    ui_guidance_scale=2.5,
                    improve_texture_flag=True,
                    api_name="/image_to_video"
                )
                res_ltx = job_ltx.result(timeout=65)
                vp = _extract_vp(res_ltx)
                if vp and os.path.exists(vp) and os.path.getsize(vp) > 50000:
                    shutil.copy2(vp, raw_i2v)
                    animated_ok = True
                    print(f"[✓] LTX-Video HD ({i2v_w}x{i2v_h}) animated scene #{call_idx+1} ({raw_i2v.stat().st_size // 1024} KB)")
                    break
            except Exception as e:
                err_s = str(e)
                m_left = re.search(r"vs\.\s*(-?\d+)s\s*left", err_s)
                if "runs limit" in err_s.lower() or (m_left and int(m_left.group(1)) < 10):
                    _EXHAUSTED_LTX_TOKENS.add(tok)
                    _quota_note_failure("LTX-Video")
                    print(f"[🛑] LTX-Video (رديف): رفض حصة — بنوقف المحرك ده فورًا.")
                    break
                print(f"[!] LTX-Video HD retry #{attempt+1} ({err_s[:70]})")
                time.sleep(0.2)

    # 2b. محرك Wan 2.2 على Kaggle — GPU مجاني مستقل (T4 16GB)، بديل حقيقي عن ZeroGPU.
    # 🔴 اختياري تمامًا: شغال بس لو EQ_WAN22_ENABLED=1، وبنقط بس لو فاضل time budget
    # ومن غير ما نخالف حارس الحصة (الزوج اللي يقف بسبب الحصة مبيتنشرش خالص).
    if not animated_ok:
        try:
            import wan22_kaggle as _w22
            if _w22.enabled() and _quota_guard("Wan22-Kaggle") and time.monotonic() < _I2V_DEADLINE:
                _budget = max(120.0, (_I2V_DEADLINE - time.monotonic()) * 0.85)
                _r22 = _w22.generate_wan22_clip(
                    prompt=clean_motion,
                    out_mp4=raw_i2v,
                    image_path=img_path,
                    is_vertical=is_vertical,
                    duration_sec=duration_sec,
                    call_idx=call_idx,
                    slot_idx=call_idx,
                    budget_sec=_budget,
                )
                if _r22.get("success") and raw_i2v.exists() and raw_i2v.stat().st_size > 50_000:
                    animated_ok = True
                    print(f"[✓] Wan 2.2 على Kaggle animated scene #{call_idx+1} "
                          f"({raw_i2v.stat().st_size // 1024} KB) — {_r22.get('seconds')}s")
                else:
                    print(f"[~] Wan 2.2/Kaggle: {_r22.get('reason')}")
        except Exception as _e22:
            print(f"[~] Wan 2.2/Kaggle غير متاح للمشهد #{call_idx+1}: {_e22}")

    if _is_pair1_run() and not animated_ok and _pair1_ltx_quota_refused:
        try:
            import quota_guard as _qg_pair1_ltx
            _qg_pair1_ltx.mark_exhausted(
                f"Pair-1 LTX quota refused across {_pair1_ltx_candidates} distinct HF account candidate(s); "
                "independent Kaggle I2V fallback unavailable or failed."
            )
        except Exception:
            pass
        print("[PAIR1 FAIL-CLOSED] Bounded HF quota rotation and the independent Kaggle fallback failed; stop before render.")
        return False
    if _is_pair1_run() and not animated_ok and _pair1_ltx_nonquota_failed:
        print("[PAIR1 FAIL-CLOSED] Independent Kaggle I2V fallback unavailable or failed after the primary provider error; no shared-HF retry.")

    # Public no-token LTX fallback. This was live-tested against the public Space;
    # it is still real I2V (never a Ken Burns/static fallback).
    if (not animated_ok and
        not (_is_pair1_run() and _pair1_ltx_nonquota_failed) and
        os.environ.get("EQ_ANON_HF_FALLBACK", "1").strip().lower() not in ("0", "false", "off") and
        time.monotonic() <= _I2V_DEADLINE and (not _is_pair1_run() or _quota_guard("Anonymous HF LTX"))):
        try:
            from gradio_client import handle_file
            client = _anon_hf_client("Lightricks/ltx-video-distilled")
            req_dur = max(4.5, min(6.0, round(float(duration_sec), 1)))
            job = client.submit(
                prompt=clean_motion,
                negative_prompt=_I2V_NEG,
                input_image_filepath=handle_file(str(prep_img)),
                input_video_filepath=None,
                height_ui=i2v_h,
                width_ui=i2v_w,
                mode="image-to-video",
                duration_ui=req_dur,
                ui_frames_to_use=9,
                seed_ui=200 + call_idx * 19,
                randomize_seed=False,
                ui_guidance_scale=1.0,
                improve_texture_flag=True,
                api_name="/image_to_video",
            )
            res = job.result(timeout=float(os.environ.get("EQ_ANON_I2V_TIMEOUT", "95")))
            vp = _extract_vp(res)
            if vp and os.path.exists(vp) and os.path.getsize(vp) > 50000:
                shutil.copy2(vp, raw_i2v)
                animated_ok = True
                print(f"[✓] Anonymous HF LTX I2V animated scene #{call_idx+1} ({raw_i2v.stat().st_size // 1024} KB)")
        except Exception as e:
            err_s = str(e)
            low_err = err_s.lower()
            err_limit = 420 if _is_pair1_run() else 140
            print(f"[!] Anonymous HF LTX unavailable for scene #{call_idx+1}: {err_s[:err_limit]}")
            auth_denied = "401" in low_err or "repository not found" in low_err or "unauthorized" in low_err
            anon_capacity_denied = _is_pair1_run() and ("zerogpu quota" in low_err or "no gpu was available" in low_err)
            if auth_denied or anon_capacity_denied:
                # Preserve the old auth-denial behavior for other runs; only pair 1
                # also fails closed on anonymous ZeroGPU quota/capacity rejection.
                try:
                    import quota_guard as _qg_ltx
                    reason = ("Public LTX anonymous endpoint returned 401/Repository Not Found"
                              if auth_denied else "Pair 1 anonymous LTX quota exhausted or no GPU available")
                    _qg_ltx.mark_exhausted(reason)
                except Exception:
                    pass

    prep_img.unlink(missing_ok=True)
    target_dur = max(2.5, float(duration_sec))

    if not animated_ok or not raw_i2v.exists():
        # 🔴 صاحب المشروع (14-12-2026): ممنوع Ken Burns على صورة ثابتة وممنوع ستوك.
        # رجوع أخير فقط: لو الكادر نفسه اتولّد بالذكاء الاصطناعي ونجح تاني — وإلا فشل نظيف.
        print(f"[~] I2V unavailable for scene #{call_idx+1} → NO stock / NO static plate; fail closed before render.")
        try:
            import quota_guard as _qg0
            if _qg0.is_exhausted() or time.monotonic() > _I2V_DEADLINE:
                _qg0.mark_exhausted(f"فشل I2V للمشهد #{call_idx+1} بعد كل المحاولات")
        except Exception:
            pass
        return False

    # 3. رفع الدقة إلى 1080p عبر Lanczos + CAS=0.32 نقي بدون أي اصفرار أو تشويه لوني
    pair1_run = _is_pair1_run()
    measured_raw_duration = _probe_video_duration(raw_i2v, strict=pair1_run)
    if pair1_run and (not math.isfinite(measured_raw_duration) or measured_raw_duration <= 0.0):
        reason = f"Pair-1 provider motion duration is invalid/unreadable for scene #{call_idx+1}; refusing to guess."
        print(f"[✗] {reason}")
        raw_i2v.unlink(missing_ok=True)
        return False
    raw_dur = measured_raw_duration if pair1_run else max(1.5, measured_raw_duration)
    if pair1_run and raw_dur + 0.08 < target_dur:
        reason = (f"Pair-1 natural-speed guard rejected {raw_dur:.2f}s motion for a "
                  f"{target_dur:.2f}s segment; no speed change or further paid/quota retries")
        print(f"[✗] {reason}.")
        raw_i2v.unlink(missing_ok=True)
        try:
            import quota_guard as _qg_duration
            _qg_duration.mark_exhausted(reason)
        except Exception:
            pass
        return False
    output_dur = _processed_motion_output_duration(
        raw_dur, target_dur, req_dur, pair1=pair1_run
    )
    if pair1_run and output_dur > target_dur + 0.08:
        print(
            f"[PAIR1 COVERAGE] Retaining {output_dur - target_dur:.2f}s of provider-generated "
            "natural-speed headroom for the bilingual twin; the renderer trims per-language."
        )
    pts_factor = (1.0 if pair1_run else
                  round((target_dur + 0.08) / raw_dur, 4) if raw_dur < target_dur else 1.0)
    vf_chain = (
        f"setpts={pts_factor}*PTS,"
        f"scale={final_w}:{final_h}:force_original_aspect_ratio=increase:flags=lanczos,"
        f"crop={final_w}:{final_h},"
        f"cas=0.32,"
        f"fps=30,"
        f"format=yuv420p"
    )
    try:
        subprocess.run([
            FFMPEG_BIN, "-y", "-threads", "2", "-i", str(raw_i2v),
            "-t", f"{output_dur:.3f}",
            "-vf", vf_chain,
            "-an",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
            str(out_mp4)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        raw_i2v.unlink(missing_ok=True)
        return out_mp4.exists() and out_mp4.stat().st_size > 20000
    except Exception as e:
        print(f"[!] HD Upscale error: {e}")
        raw_i2v.unlink(missing_ok=True)
        return False


def _stock_video_to_clip(src: Path, out_mp4: Path, is_vertical: bool, duration_sec: float) -> bool:
    """يقصّ مخرج ستوك فيديو حقيقي على مدة المشهد والنسبة المطلوبة تماماً."""
    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    tw, th = (1080, 1920) if is_vertical else (1920, 1080)
    vf = (
        f"scale={tw}:{th}:force_original_aspect_ratio=increase:flags=lanczos,"
        f"crop={tw}:{th},fps=30,format=yuv420p"
    )
    try:
        subprocess.run([
            FFMPEG_BIN, "-y", "-stream_loop", "-1", "-i", str(src),
            "-t", f"{max(1.0, float(duration_sec)):.2f}",
            "-vf", vf, "-an",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            str(out_mp4)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
        return out_mp4.exists() and out_mp4.stat().st_size > 20000
    except Exception as e:
        print(f"[!] Stock clip trim failed: {str(e)[:120]}")
        return False


def _pixabay_video_clip(query: str, out_mp4: Path, is_vertical: bool = True,
                        duration_sec: float = 5.0, call_idx: int = 0) -> bool:
    """رديف حقيقي بدون أي حصة ZeroGPU: Pixabay Videos (مفتاح مجاني)."""
    out_mp4 = Path(out_mp4)
    # 🔴 صاحب المشروع (14-12-2026): ممنوع Pixabay/أي ستوك تماماً — كل المشاهد AI-generated.
    if os.environ.get("EQ_STOCK_VIDEO", "forbidden").strip().lower() != "allowed":
        print("[✗] Stock/Pixabay video is FORBIDDEN by owner policy — skipping.")
        return False
    key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not key:
        return False
    try:
        import requests as _rq
        r = _rq.get(
            "https://pixabay.com/api/videos/",
            params={"key": key, "q": query or "mystery", "per_page": 5, "safesearch": "true"},
            timeout=25,
        )
        hits = (r.json() or {}).get("hits") or []
        tmp_src = out_mp4.parent / f"_stock_src_{call_idx}.mp4"
        for h in hits:
            vids = h.get("videos") or {}
            v = vids.get("medium") or vids.get("small") or vids.get("tiny") or {}
            src = v.get("url") if isinstance(v, dict) else None
            if not src:
                continue
            try:
                rr = _rq.get(src, timeout=60)
                if rr.status_code != 200 or len(rr.content) < 20000:
                    continue
                tmp_src.write_bytes(rr.content)
            except Exception:
                continue
            if _stock_video_to_clip(tmp_src, out_mp4, is_vertical, duration_sec):
                print(f"[✓] Real stock video clip (Pixabay) for scene #{call_idx+1} ({out_mp4.stat().st_size // 1024} KB)")
                tmp_src.unlink(missing_ok=True)
                return True
        tmp_src.unlink(missing_ok=True)
    except Exception as e:
        print(f"[!] Pixabay stock fallback notice: {str(e)[:120]}")
    return False


def _ai_motion_retry(prompt: str, img_a: Path, out_mp4: Path, is_vertical: bool,
                     duration_sec: float, call_idx: int, prefer_wan: bool,
                     rounds: int = 3) -> bool:
    """🔁 إعادة محاولة حقيقية بالذكاء الاصطناعي فقط — ممنوع الإنزال للستوك/اللوحة الثابتة.

    كل محاولة بتولّد **كادر جديد** (keyframe) بمود حركة مختلف عن اللي فات،
    عشان الحصة المجانية المرة قد يكون فاضت بمود معين أو النقطة الواحدة مش فاضية.
    """
    motion_modes = [
        "the object slowly rotates while its surface transforms, camera dolly-in",
        "camera cranes upward as the material blooms with light, macro detail",
        "camera orbits around the object, volumetric dust and god-rays, transformation",
        "extreme macro rack focus as the surface changes state, cinematic light sweep",
    ]
    for r in range(max(1, int(rounds))):
        try:
            import quota_guard as _qg_r
            if _qg_r.is_exhausted():
                print(f"[🛡️] الحصة خلصت — إيقاف إعادة المحاولة للمشهد #{call_idx+1}.")
                return False
        except Exception:
            pass
        try:
            generate_flux_image(prompt, img_a, is_vertical=is_vertical,
                                call_idx=call_idx * 7 + r + 1, angle_variant="main")
        except Exception as _e:
            print(f"[!] keyframe retry {r+1} failed: {_e}")
        if not img_a.exists() or img_a.stat().st_size < 12000:
            continue
        mp = f"{prompt} — camera motion: {motion_modes[r % len(motion_modes)]}"
        try:
            if animate_image_to_hd_video(
                img_path=img_a, motion_prompt=mp, out_mp4=out_mp4,
                is_vertical=is_vertical, duration_sec=duration_sec,
                call_idx=call_idx + 40 + r, prefer_wan=prefer_wan
            ):
                return True
        except Exception as _e:
            print(f"[!] I2V retry {r+1} failed for scene #{call_idx+1}: {_e}")
    return False


def generate_flux_motion_clip(
    prompt: str,
    out_mp4: Path,
    is_vertical: bool = True,
    duration_sec: float = 5.0,
    call_idx: int = 0,
    existing_img: Optional[Path] = None,
    prefer_wan: bool = False
) -> bool:
    """توليد كادر سينمائي 35mm وتحريكه بالكامل عبر I2V (Wan 2.2 14B + LTX-Video HD 576x1024).

    🔴 ممنوع (صاحب المشروع 14-12-2026): Pixabay أو أي ستوك، وممنوع اللوحة الثابتة
    بالكاميرا الطالعة النازلة. لو الذكاء الاصطناعي فشل في كل المحاولات، الكادر
    يولّد تاني بزوايا/حركة مختلفة لحد ما ينجح — أو يفشل المشهد بدون أي ستوك.
    """
    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    retry_rounds = max(1, min(4, int(os.environ.get("EQ_AI_MOTION_RETRY_ROUNDS", "3"))))

    # 🛑 بوابة أمان المحتوى (15-12-2026): أي كلام عن عري/جنس/استحمام في الوصف البصري
    # = مشهد مرفوض والزوج كله يتمنع من النشر. مفيش 任何 استثناء.
    try:
        from content_safety import hard_forbidden, note_violation
        _bad = hard_forbidden(prompt)
        if _bad:
            # 🔴 الكلام الصعب (عري/جنس صريح) بس هو اللي بيمنع النشر.
            # الكلمات الوسطى (revealing/exposed...) بتتشال من غير منع.
            try:
                _pid = os.environ.get("EMPIRE_PAIR_ID", "")
            except Exception:
                _pid = ""
            note_violation(
                f"المشهد #{call_idx+1} الوصف البصري فيه كلام ممنوع: {_bad} — "
                "تحويل لمشهد مادي خالص ومنع نشر الزوج.", pair_id=_pid)
    except Exception:
        pass

    # 🛡️ خروج سريع: لو الحصة خلصت، مفيش داعي نحاول مشهد ورا مشهد بتايم-آوت طويل
    # (ده اللي كان بياخد 3+ ساعات في تشغيل 14-12-2026).
    try:
        import quota_guard as _qg_fast
        if _qg_fast.is_exhausted():
            print(f"[🛡️] الحصة خلصت — المشهد #{call_idx+1} مش هنتعب له (الزوج هيتسجّل للإكمال).")
            return False
    except Exception:
        pass

    img_a = existing_img if (existing_img and existing_img.exists()) else (out_mp4.parent / f"_kf_{call_idx:02d}.jpg")
    if not img_a.exists() or img_a.stat().st_size < 12000:
        generate_flux_image(prompt, img_a, is_vertical=is_vertical, call_idx=call_idx, angle_variant="main")

    if not img_a.exists() or img_a.stat().st_size < 12000:
        if _is_pair1_run():
            print(f"[PAIR1 FAIL-CLOSED] Keyframe unavailable for scene #{call_idx+1}; no image retry.")
            return False
        print(f"[{'~'}] FLUX keyframe unavailable for scene #{call_idx+1} → AI retry only (no stock)")
        if _ai_motion_retry(prompt, img_a, out_mp4, is_vertical, duration_sec,
                            call_idx, prefer_wan, rounds=retry_rounds):
            return True
        return False

    try:
        ok = animate_image_to_hd_video(
            img_path=img_a,
            motion_prompt=prompt,
            out_mp4=out_mp4,
            is_vertical=is_vertical,
            duration_sec=duration_sec,
            call_idx=call_idx,
            prefer_wan=prefer_wan
        )
    except Exception as e:
        print(f"[~] I2V animate failed for scene #{call_idx+1} ({e}) → AI retry only")
        ok = False

    if not ok and _is_pair1_run():
        print(f"[PAIR1 FAIL-CLOSED] I2V failed for scene #{call_idx+1}; no repeated request or fallback.")
        return False
    if not ok:
        print(f"[~] I2V غير متاح للمشهد #{call_idx+1} → إعادة محاولة بالذكاء الاصطناعي فقط (ممنوع ستوك/لوحة ثابتة)")
        ok = _ai_motion_retry(prompt, img_a, out_mp4, is_vertical, duration_sec,
                              call_idx, prefer_wan, rounds=retry_rounds)
    return ok


def generate_ai_video_clip(
    prompt: str,
    out_mp4: Path,
    is_vertical: bool = True,
    duration_sec: float = 5.0,
    call_idx: int = 0,
    **kwargs
) -> bool:
    return generate_flux_motion_clip(
        prompt=prompt,
        out_mp4=out_mp4,
        is_vertical=is_vertical,
        duration_sec=duration_sec,
        call_idx=call_idx,
        existing_img=kwargs.get("existing_img"),
        prefer_wan=bool(kwargs.get("prefer_wan", False)),
    )




def fetch_real_stock_video_clip(
    query: str,
    out_mp4: Path,
    is_vertical: bool = True,
    duration_sec: float = 5.0,
    call_idx: int = 0,
    **kwargs
) -> bool:
    """🔒 رديف الذكاء الاصطناعي فقط (صاحب المشروع 14-12-2026): ممنوع Pixabay/ستوك.

    قبل كده كانت الدالة بتنادي على Pixabay أولاً — دلوقتي الستوك ممنوع نهائياً
    والمسار كله ذكاء اصطناعي (كادر + I2V) مع إعادة محاولة بزاوية جديدة.
    """
    if generate_flux_motion_clip(
        prompt=query,
        out_mp4=out_mp4,
        is_vertical=is_vertical,
        duration_sec=duration_sec,
        call_idx=call_idx
    ):
        return True
    # إعادة محاولة أخيرة بزاوية/حركة مختلفة — من غير أي ستوك
    return generate_flux_motion_clip(
        prompt=f"{query} — alternate cinematic angle, moving camera, object transformation",
        out_mp4=out_mp4,
        is_vertical=is_vertical,
        duration_sec=duration_sec,
        call_idx=call_idx + 5
    )



if __name__ == "__main__":
    print(f"Visual Engine V6.0 (100% Real I2V HD) Ready — {len(_get_hf_tokens())} HuggingFace Tokens Loaded!")
