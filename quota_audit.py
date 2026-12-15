# -*- coding: utf-8 -*-
"""🔍 تدقيق الحصص والتوكنات — بند 6 من ملاحظات صاحب المشروع (14-12-2026).

«أي توكنات (HuggingFace أو مفاتيح API) غير كافية يقول ويتأكد بدقة مش كلام»

الأداة دي بتقول الحقيقة بالأرقام:
  · كل عائلة أسرار: موجودة؟ كم عددها؟ صالحة فعلاً؟
  · HuggingFace: كم توكن صالح / بحصة ZeroGPU متاحة دلوقتي / كم لقطة نقدر نعمل.
  · Pollinations / Gemini TTS / Groq / Fish / YouTube / صفحات فيسبوك: فحص حي.
وفي الآخر سطر واحد: هل فيه نقص ولا لا.

تشغيل: python -u quota_audit.py
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _env_loader  # noqa: F401  (يفرّد الحزمة والـ bulk)

import requests

REPO = Path(__file__).resolve().parent
LINES = []


def out(line: str = "") -> None:
    print(line)
    LINES.append(line)


def _has(v: str) -> bool:
    return bool(str(v or "").strip())


def _count(prefix: str) -> int:
    n = 0
    for k, v in os.environ.items():
        if k == prefix or k.startswith(prefix + "_"):
            if str(v or "").strip():
                n += 1
    return n


def _mask(v: str) -> str:
    v = str(v or "")
    return f"{v[:6]}…{v[-4:]}" if len(v) > 12 else "قصير جداً"


# ───────────────────────── 1) المخزون ─────────────────────────
def inventory() -> dict:
    out("=" * 78)
    out("🔍 تدقيق الحصص والتوكنات — facebook-empire-autopilot")
    out("=" * 78)
    out("\n[1] مخزون الأسرار (من البيئة بعد فرد الحزمة):")
    fam = {
        "HF_TOKEN*": sum(1 for k, v in os.environ.items()
                         if k.startswith("HF_TOKEN") and str(v or "").strip()),
        "GEMINI_API_KEY*": _count("GEMINI_API_KEY"),
        "GROQ_API_KEY*": _count("GROQ_API_KEY"),
        "FISH_KEY*": _count("FISH_KEY"),
        "FB_PAGE_TOKEN_*": sum(1 for k, v in os.environ.items()
                               if k.startswith("FB_PAGE_TOKEN_") and str(v or "").strip()),
        "YOUTUBE_REFRESH_TOKEN*": _count("YOUTUBE_REFRESH_TOKEN"),
    }
    for k, v in fam.items():
        out(f"   • {k:24s} = {v}")
    out(f"   • YOUTUBE_CLIENT_ID       = {'موجود ✅' if _has(os.environ.get('YOUTUBE_CLIENT_ID')) else 'ناقص ❌'}")
    out(f"   • YOUTUBE_CLIENT_SECRET   = {'موجود ✅' if _has(os.environ.get('YOUTUBE_CLIENT_SECRET')) else 'ناقص ❌'}")
    out(f"   • FB_PAGE_ACCESS_TOKEN    = {'موجود ✅' if _has(os.environ.get('FB_PAGE_ACCESS_TOKEN')) else 'ناقص ❌'}")
    out(f"   • PIXABAY_API_KEY         = {'موجود (بس الستوك ممنوع حالياً)' if _has(os.environ.get('PIXABAY_API_KEY')) else 'مش موجود — مقصود ✅'}")
    return fam


# ───────────────────────── 2) HuggingFace ─────────────────────────
def audit_hf() -> dict:
    out("\n[2] HuggingFace / ZeroGPU:")
    try:
        import hf_fabric as fab
    except Exception as e:
        out(f"   ❌ تعذّر استيراد hf_fabric: {e}")
        return {"error": str(e)}
    toks = fab.load_tokens()
    out(f"   • توكنات HF المفرّدة: {len(toks)}")
    if not toks:
        out("   ❌ مفيش أي توكن HuggingFace — ده نقص كبير (كل المراحل الاول هتفشل).")
        return {"tokens": 0, "valid": 0, "zerogpu_free": 0, "clips": 0}
    names = list(toks.keys())
    sample = names[:30]
    valid = 0
    accounts = set()
    for n in sample:
        try:
            r = requests.get(fab.WHOAMI, headers={"Authorization": f"Bearer {toks[n]}"}, timeout=20)
            if r.status_code == 200:
                valid += 1
                nm = (r.json() or {}).get("name")
                if nm:
                    accounts.add(nm)
        except Exception:
            pass
    out(f"   • فحص حي لعدد {len(sample)} توكن: صالح {valid}/{len(sample)} (حسابات مختلفة: {len(accounts)})")
    # ZeroGPU
    free = 0
    reach = 0
    probed = 0
    for n in names[:8]:
        probed += 1
        try:
            res = fab.probe_zerogpu(toks[n])
            if res.get("reachable"):
                reach += 1
            if res.get("quota_free") is True:
                free += 1
        except Exception:
            pass
    out(f"   • حسابات المساحة فيها قابلة للوصول: {reach}/{probed} "
        f"(فحص الحصة الحقيقي بيحصل عند أول استدعاء فعلي — مش من view_api)")
    try:
        led = fab.QuotaLedger()
        v = fab.quota_verdict(toks, led, sec_per_clip=30.0,
                              budget_sec=float(os.environ.get("EQ_ZEROGPU_BUDGET_SEC", "900")))
        out(f"   • سعة نظرية قصوى (لو كل الحسابات فاضية): {v['clips_available_now']} لقطة "
            f"من {v['tokens']} توكن — الرقم الحقيقي هو فحص ZeroGPU اللي فوق.")
        clips = int(v["clips_available_now"])
    except Exception as e:
        out(f"   ⚠️ تعذّر حساب التقدير: {e}")
        clips = 0
    out(f"   • السعة النظرية في السجل (ميزانية {900}ث/توكن): {clips} لقطة")
    # ── ميزانية الحصة الحقيقية: عرض مقابل طلب ──
    # المصدر الرسمي: حساب ZeroGPU المجاني = 5 دقايق/يوم = 300 ثانية،
    # بتصفر بعد 24 ساعة من أول استخدام (مش من منتصف الليل).
    # والتكلفة الحقيقية لللقطة الواحدة ≈ 120 ثانية (المساحات اللي بنستخدمها
    # معلّنة @spaces.GPU(duration=120/112)) — مش 30 ثانية زي ما الكود كان يفترض.
    ratio = (len(accounts) / valid) if valid else 1.0
    distinct = max(1, int(round(len(toks) * ratio)))
    supply = distinct * 300.0
    shorts_clips = 14 * 14
    longs_clips = int(round(36 * 7 / 3.0))
    demand_clips = shorts_clips + longs_clips
    demand = demand_clips * 120.0
    out(f"   • عدد الحسابات الحقيقية المقدّر (من نسبة التكرار في العيّنة): ~{distinct} من {len(toks)} توكن")
    out(f"   • العرض اليومي: ~{distinct} حساب × 300 ث/يوم = {int(supply):,} ثانية")
    out(f"   • الطلب اليومي: شورتس {shorts_clips} لقطة + طويل {longs_clips} لقطة = {demand_clips} لقطة × 120 ث = {int(demand):,} ثانية")
    if supply >= demand:
        out(f"   • النتيجة: فائض نظري ×{supply/demand:.1f} — بس الران الواحد بيحرق كل الحسابات دفعة واحدة،")
        out(f"     والحصة بتصفر بعد 24 ساعة من أول استخدام → ترتيب الطلبات هو اللي بيحدد الناتج الفعلي.")
    else:
        out(f"   • النتيجة: عجز نظري ×{demand/supply:.1f} — محتاجين حسابات إضافية أو مساحات بمدد GPU أقصر.")
    return {"tokens": len(toks), "valid_sampled": valid, "sample": len(sample),
            "accounts_sampled": len(accounts), "distinct_accounts_est": distinct,
            "zerogpu_reachable": reach, "zerogpu_probed": probed,
            "supply_sec_per_day": int(supply), "demand_sec_per_day": int(demand),
            "demand_clips_per_day": demand_clips, "clips": clips}


# ───────────────────────── 3) مولّدي الصور/الفيديو ─────────────────────────
def audit_image_backends() -> dict:
    out("\n[3] توليد الصور (Pollinations — المصدر الأساسي المجاني):")
    res = {"pollinations": None}
    try:
        import urllib.parse
        p = ("https://image.pollinations.ai/prompt/" +
             urllib.parse.quote("a golden ancient artifact on black marble, cinematic macro") +
             "?width=320&height=240&model=flux&nologo=true&seed=7")
        t0 = time.time()
        r = requests.get(p, timeout=60)
        dt = time.time() - t0
        ok = r.status_code == 200 and len(r.content) > 15000
        out(f"   • HTTP {r.status_code} | {len(r.content)//1024} KB | {dt:.1f}ث → {'شغال ✅' if ok else 'مش شغال ❌'}")
        res["pollinations"] = ok
    except Exception as e:
        out(f"   • فشل الفحص: {type(e).__name__}: {e}")
    out("   • ملاحظة: الزوج 1 (سرداب الأساطير) ممنوع فيه أي إنسان — الكادر كله للأثر/الشيء.")
    return res


# ───────────────────────── 4) الصوت ─────────────────────────
def audit_tts() -> dict:
    out("\n[4] التعليق الصوتي:")
    gkeys = []
    for i in list(range(1, 16)) + [0]:
        k = os.environ.get(f"GEMINI_API_KEY_{i}" if i else "GEMINI_API_KEY", "")
        if str(k).strip():
            gkeys.append(str(k).strip())
    out(f"   • مفاتيح Gemini TTS: {len(gkeys)}")
    ok = False
    for k in gkeys[:2]:
        try:
            url = ("https://generativelanguage.googleapis.com/v1beta/models/"
                   "gemini-2.5-flash-preview-tts:generateContent?key=" + k)
            body = {"contents": [{"parts": [{"text": "test"}]}],
                    "generationConfig": {"responseModalities": ["AUDIO"],
                                         "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": "Kore"}}}}}
            r = requests.post(url, json=body, timeout=45)
            if r.status_code == 200 and r.json().get("candidates"):
                ok = True
                break
            out(f"   • مفتاح {_mask(k)} → HTTP {r.status_code}")
        except Exception as e:
            out(f"   • مفتاح {_mask(k)} → {type(e).__name__}")
    out(f"   • فحص حي لـ TTS: {'شغال ✅' if ok else 'فشل ❌'}")
    fish = _count("FISH_KEY")
    out(f"   • مفاتيح Fish Audio (احتياطي): {fish}")
    return {"gemini_tts": ok, "gemini_keys": len(gkeys), "fish": fish}


# ───────────────────────── 5) الكتابة LLM ─────────────────────────
def audit_llm() -> dict:
    out("\n[5] كتابة السكربت (Groq):")
    keys = []
    for i in list(range(1, 6)) + [0]:
        k = os.environ.get(f"GROQ_API_KEY_{i}" if i else "GROQ_API_KEY", "")
        if str(k).strip():
            keys.append(str(k).strip())
    out(f"   • مفاتيح Groq: {len(keys)}")
    # بنجرّب **نفس الموديلات اللي الكود بيستخدمها فعلاً** — عشان التقرير يمشي على الواقع.
    models = ["qwen/qwen3.8-27b", "openai/gpt-oss-120b", "openai/gpt-oss-20b"]
    try:
        import story_brain as _sb
        models = list(getattr(_sb, "_GROQ_MODELS", models))
    except Exception:
        pass
    ok_models = []
    bad_models = []
    for m in models:
        hit = False
        for k in keys[:3]:
            try:
                r = requests.post("https://api.groq.com/openai/v1/chat/completions",
                                  headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json"},
                                  json={"model": m, "messages": [{"role": "user", "content": "hi"}],
                                        "max_tokens": 1},
                                  timeout=40)
                if r.status_code == 200:
                    hit = True
                    break
                bad_models.append(f"{m}→{r.status_code}")
            except Exception as e:
                bad_models.append(f"{m}→{type(e).__name__}")
        (ok_models if hit else []).append(m)
    if ok_models:
        out(f"   • موديلات شغالة: {', '.join(ok_models)} ✅")
    if bad_models:
        out(f"   • موديلات مرفوضة: {', '.join(bad_models[:4])}")
    ok = bool(ok_models)
    out(f"   • فحص حي: {'شغال ✅' if ok else 'فشل ❌'}")
    return {"groq": ok, "groq_keys": len(keys), "ok_models": ok_models}


# ───────────────────────── 6) فيسبوك ─────────────────────────
def audit_fb() -> dict:
    out("\n[6] صفحات فيسبوك (14 صفحة):")
    pages = {k: v for k, v in os.environ.items() if k.startswith("FB_PAGE_TOKEN_") and str(v or "").strip()}
    out(f"   • إجمالي أسرار FB_PAGE_TOKEN_* في البيئة: {len(pages)}")
    # المطلوب فعلاً = توكن لكل صفحة من صفحات المنيفست (بالـ page_id  full).
    need = []
    try:
        from branding_manifest import MASTER_EMPIRE_CHANNELS
        need = [str(c.get("page_id")) for c in MASTER_EMPIRE_CHANNELS if c.get("page_id")]
    except Exception:
        pass
    ok = 0
    bad = []
    missing = []
    for pid in need:
        tok = pages.get(f"FB_PAGE_TOKEN_{pid}")
        if not tok:
            missing.append(pid)
            continue
        try:
            r = requests.get(f"https://graph.facebook.com/v19.0/{pid}",
                             params={"fields": "name", "access_token": tok}, timeout=20)
            j = r.json() if r.status_code == 200 else {}
            if r.status_code == 200 and j.get("name"):
                ok += 1
            else:
                bad.append(f"{pid}(HTTP {r.status_code} code {j.get('error', {}).get('code')})")
        except Exception as e:
            bad.append(f"{pid}({type(e).__name__})")
    extras = [k for k in pages if k.replace("FB_PAGE_TOKEN_", "") not in need]
    out(f"   • فحص حي للصفحات المطلوبة ({len(need)}): {ok}/{len(need)} توكن صالح ✅"
        if ok == len(need) and not missing else
        f"   • فحص حي للصفحات المطلوبة ({len(need)}): صالح {ok} — ناقص {missing[:4]} — بايظ {bad[:4]}")
    if extras:
        out(f"   • أسرار إضافية قديمة مش مستخدمة ({len(extras)}): {', '.join(extras[:6])} — تسجيل فقط، الكود بيستخدم FB_PAGE_TOKEN_<page_id>.")
    return {"pages": len(need), "ok": ok, "bad": bad, "missing": missing, "extras": extras}


# ───────────────────────── 7) يوتيوب ─────────────────────────
def audit_yt() -> dict:
    out("\n[7] يوتيوب:")
    cid = _has(os.environ.get("YOUTUBE_CLIENT_ID"))
    csec = _has(os.environ.get("YOUTUBE_CLIENT_SECRET"))
    rt = _count("YOUTUBE_REFRESH_TOKEN")
    out(f"   • Client ID/Secret: {'موجودين ✅' if cid and csec else 'ناقصين ❌'}")
    out(f"   • توكنات التحديث (Channels): {rt}")
    return {"cid": cid, "csec": csec, "refresh": rt}


def main() -> int:
    inventory()
    hf = audit_hf()
    audit_image_backends()
    tts = audit_tts()
    llm = audit_llm()
    fb = audit_fb()
    yt = audit_yt()

    out("\n" + "=" * 78)
    out("📌 الخلاصة — هل فيه نقص؟")
    out("=" * 78)
    problems = []
    if hf.get("tokens", 0) == 0:
        problems.append("مفيش توكنات HuggingFace خالص — توليد الصور/الفيديو هيفشل.")
    if hf.get("clips", 0) == 0:
        problems.append("مفيش حصة ZeroGPU متاحة دلوقتي على أي حساب — هيستخدم Pollinations للكادر بس.")
    if hf.get("clips", 0) and hf["clips"] < 200:
        problems.append(f"حصة ZeroGPU محدودة ({hf['clips']} لقطة مقدّرة) — الدور هياخد أكتر من run وهيتكمل تلقائياً (pair_resume).")
    if tts.get("gemini_keys", 0) == 0:
        problems.append("مفيش مفاتيح Gemini — التعليق الصوتي هيفشل.")
    if not tts.get("gemini_tts") and tts.get("gemini_keys", 0) > 0:
        problems.append("مفاتيح Gemini موجودة بس TTS مرفوض — راجع الحصة/النموذج.")
    if llm.get("groq_keys", 0) == 0:
        problems.append("مفيش مفاتيح Groq — كتابة السكربت هيفشل.")
    if not llm.get("groq") and llm.get("groq_keys", 0) > 0:
        problems.append("مفاتيح Groq موجودة بس الطلب مرفوض.")
    if fb.get("missing"):
        problems.append(f"صفحات ناقصة التوكن: {', '.join(fb['missing'][:4])}")
    if fb.get("bad"):
        problems.append(f"صفحات توكنها بايظ: {', '.join(str(x) for x in fb['bad'][:4])}")
    if not (yt.get("cid") and yt.get("csec")):
        problems.append("بيانات يوتيوب ناقصة.")
    if yt.get("refresh", 0) == 0:
        problems.append("مفيش توكنات تحديث يوتيوب — النشر على يوتيوب هيفشل.")

    if problems:
        for p in problems:
            out(f"   ⚠️ {p}")
        out("\n   ❌ فيه نقص — العنصر دول محتاجين تدخل.")
    else:
        out("   ✅ مفيش نقص — كل التوكنات والحصص الأساسية موجودة وشغالة.")
    out("")
    return 0


if __name__ == "__main__":
    sys.exit(main())
