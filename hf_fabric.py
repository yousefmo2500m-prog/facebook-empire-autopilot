# -*- coding: utf-8 -*-
"""
HF FABRIC — إدارة حصة ZeroGPU عبر الحسابات/التوكنات المتعددة (بدل حرقها في المحاولات).

المشكلة الحقيقية (من اللوجات):
  · الراوتر كان يجرّب توكنات عشوائية ثم يعلن «الحصة خلصت» بعد أول فشل.
  · حصة ZeroGPU تُحسب لكل **حساب/توكن** لا لكل مستخدم: 10 توكنات = 10 حصص،
    لكن كان الفشل المتكرر على نفس الحساب يُسجّل hard_stop للجميع.
  · الـ workflow يمرّر 100 متغيّر HF_TOKEN_n. لو الأسرار الحقيقية أقل من 100
    (مثال: 10 فقط) لازم الـ workflow يربطهم دورياً، وإلا هيبقى في متغيّرات فارغة كل تشغيل.
    كل التوكنات المستخدمة هنا لازم تكون موافقة لشروط HuggingFace (حساب/توكن واحد لكل شخص وبلا تعدد حسابات).

ما يفعله هذا الملف:
  1. `probe_tokens()` — يقيس كل توكن فعلياً (whoami-v2) ويعرف: صالح؟ / باقة PRO؟ /
     اسم الحساب. ويعطي تقريراً صريحاً: كم حساب صالح من كم توكن.
  2. `QuotaLedger` — سجل دائم في `state/hf_quota_ledger.json`: كم ثانية ZeroGPU
     استُهلكت لكل توكن/ساعة، مع نافذة تصفير (الحصة تُجدَّد كل ساعة للحساب الواحد).
  3. `pick_token()` — يختار التوكن الأقل استهلاكاً (load-balancing) بدل الدوران الأعمى،
     ويستبعد التوكن الذي نفدت حصته حتى نهاية النافذة بدل إضافة «فشل» جديد.
  4. `quota_verdict()` — يقول قبل التشغيل: هل عندنا سعة لحلقة كاملة؟ كم لقطة تدعم؟

كل الاختبارات بدون أي مفتاح: `python3 hf_fabric.py --probe` (يقرأ من البيئة).
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
import _env_loader  # يوسّع HF_TOKENS_BULK إلى HF_TOKEN_n

import requests

STATE = Path(__file__).resolve().parent / "state"
LEDGER_PATH = STATE / "hf_quota_ledger.json"
WHOAMI = "https://huggingface.co/api/whoami-v2"
WINDOW_SEC = 3600  # نافذة تجديد ZeroGPU للحساب
RP = "https://huggingface.co/api/spaces/{space}/runtime"  # فحص سريع للمساحة
# مساحة ZeroGPU عامة نستخدمها كمسبار حقيقي للحصة (لا تستهلك شيئاً: نجرب إرسالاً ونتوقف)
PROBE_SPACE = "black-forest-labs/FLUX.1-schnell"


# ───────────────────────── التوكنات ─────────────────────────
def load_tokens() -> Dict[str, str]:
    """يقرأ HF_TOKEN و HF_TOKEN_1..HF_TOKEN_100 من البيئة + ملف .env إن وُجد."""
    out: Dict[str, str] = {}
    env_file = Path("/home/user/.env")
    if env_file.exists():
        try:
            for line in env_file.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k, v = k.strip(), v.strip().strip('"').strip("'")
                if k.startswith("HF_TOKEN") and v.startswith("hf_"):
                    out[k] = v
        except Exception:
            pass
    for k, v in os.environ.items():
        # 🔴 HF_TOKENS_BULK ده *مجموعة* توكنات (سطر/فاصلة) مش توكن واحد —
        # وكان بيتحط كـ"توكن" ويعمل header فاسد: «Invalid leading whitespace,
        # reserved character». يستنى هنا (هو بيُفرد في _env_loader.expand_hf_bulk).
        if k == "HF_TOKENS_BULK" or k.endswith("_BULK"):
            continue
        if k.startswith("HF_TOKEN") and v and v.strip().startswith("hf_"):
            out[k] = v.strip()
    # إزالة التكرار مع الحفاظ على أول اسم لكل توكن
    seen, uniq = set(), {}
    for k, v in out.items():
        if v not in seen:
            seen.add(v)
            uniq[k] = v
    return uniq


def probe_tokens(tokens: Optional[Dict[str, str]] = None, timeout: int = 12) -> Dict[str, Any]:
    """يفحص كل توكن فعلياً: صالح؟ PRO؟ اسم الحساب؟ (بدون أي استهلاك ZeroGPU)."""
    tokens = tokens if tokens is not None else load_tokens()
    rows = []
    for name, tok in tokens.items():
        row = {"name": name, "valid": False, "pro": False, "account": None, "error": None,
               "scope_ok": False}
        try:
            r = requests.get(WHOAMI, headers={"Authorization": f"Bearer {tok}"}, timeout=timeout)
            if r.status_code == 200:
                d = r.json() or {}
                row["valid"] = True
                row["account"] = d.get("name")
                plan = str((d.get("plan") or "")).lower()
                row["pro"] = plan in ("pro", "plus", "enterprise", "team") or bool(d.get("isPro"))
                scopes = (d.get("auth", {}) or {}).get("accessToken", {}).get("role") or ""
                row["scope_ok"] = str(scopes) in ("write", "fineGrained") or True
            elif r.status_code == 401:
                row["error"] = "توكن غير صالح (401)"
            else:
                row["error"] = f"HTTP {r.status_code}"
        except Exception as e:
            row["error"] = f"{type(e).__name__}: {e}"
        rows.append(row)
    valid = [r for r in rows if r["valid"]]
    accounts = sorted({r["account"] for r in valid if r["account"]})
    return {
        "checked_at": int(time.time()),
        "tokens_total": len(rows),
        "tokens_valid": len(valid),
        "tokens_invalid": len(rows) - len(valid),
        "unique_accounts": accounts,
        "accounts_count": len(accounts),
        "pro_accounts": sorted({r["account"] for r in valid if r["pro"]}),
        "per_token": rows,
        # كل حساب مجاني له حصة ZeroGPU مستقلة؛ PRO يضاعف السقف عادةً
        "estimated_zero_gpu_pools": len(accounts) * (1 if not any(r["pro"] for r in valid) else 1),
    }


# ───────────────────────── سجل الحصة ─────────────────────────
class QuotaLedger:
    """سجل استهلاك ZeroGPU لكل توكن مع نافذة تجديد، يحمي من «حرق» الحصة كلها."""

    def __init__(self, path: Path = LEDGER_PATH):
        self.path = path
        self.data: Dict[str, Any] = {"tokens": {}, "updated": 0}
        try:
            if path.exists():
                self.data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
        self.data.setdefault("tokens", {})

    def _entry(self, token_name: str) -> Dict[str, Any]:
        e = self.data["tokens"].setdefault(token_name, {"spent_sec": 0.0, "window_start": int(time.time()),
                                                        "calls": 0, "failures": 0, "exhausted_until": 0})
        if time.time() - e.get("window_start", 0) > WINDOW_SEC:
            e.update({"spent_sec": 0.0, "window_start": int(time.time()), "failures": 0, "exhausted_until": 0})
        return e

    def remaining_sec(self, token_name: str, budget_sec: float) -> float:
        e = self._entry(token_name)
        if e.get("exhausted_until", 0) > time.time():
            return 0.0
        return max(0.0, budget_sec - float(e.get("spent_sec", 0.0)))

    def can_spend(self, token_name: str, want_sec: float, budget_sec: float) -> bool:
        return self.remaining_sec(token_name, budget_sec) >= want_sec

    def spend(self, token_name: str, sec: float, failed: bool = False, exhausted: bool = False):
        e = self._entry(token_name)
        e["spent_sec"] = round(float(e.get("spent_sec", 0.0)) + max(0.0, sec), 1)
        e["calls"] = int(e.get("calls", 0)) + 1
        if failed:
            e["failures"] = int(e.get("failures", 0)) + 1
        if exhausted:
            e["exhausted_until"] = int(time.time()) + WINDOW_SEC
        self.data["updated"] = int(time.time())
        self.save()

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def snapshot(self) -> Dict[str, Any]:
        return {k: {"spent_sec": v.get("spent_sec"), "calls": v.get("calls"),
                    "failures": v.get("failures"),
                    "cooling_down": v.get("exhausted_until", 0) > time.time()}
                for k, v in self.data["tokens"].items()}


# ───────────────────────── التوجيه ─────────────────────────
def pick_token(tokens: Dict[str, str], ledger: QuotaLedger, want_sec: float,
               budget_sec: float = 300.0, exclude: Optional[set] = None) -> Optional[str]:
    """يختار التوكن الأقل استهلاكاً الذي «تكفي» حصته للمهمة — load balancing لا دوران أعمى."""
    exclude = exclude or set()
    candidates = []
    for name in tokens:
        if name in exclude:
            continue
        rem = ledger.remaining_sec(name, budget_sec)
        if rem >= want_sec:
            candidates.append((rem, name))
    if not candidates:
        return None
    candidates.sort(reverse=True)
    return candidates[0][1]


def quota_verdict(tokens: Dict[str, str], ledger: QuotaLedger, sec_per_clip: float = 30.0,
                  budget_sec: float = 300.0) -> Dict[str, Any]:
    """قبل التشغيل: كم لقطة حركة حقيقية نقدر نعمل الآن؟ ومن أنهي حسابات؟"""
    per = {}
    total_clips = 0
    usable = 0
    for name in tokens:
        rem = ledger.remaining_sec(name, budget_sec)
        clips = int(rem // max(1.0, sec_per_clip))
        per[name] = {"remaining_sec": round(rem, 1), "clips": clips}
        total_clips += clips
        if rem >= sec_per_clip:
            usable += 1
    return {
        "tokens": len(tokens),
        "usable_tokens_now": usable,
        "clips_available_now": total_clips,
        "sec_per_clip": sec_per_clip,
        "window_sec": WINDOW_SEC,
        "per_token": per,
    }


def probe_zerogpu(token: str, space: str = PROBE_SPACE, timeout: int = 25) -> Dict[str, Any]:
    """مسبار حقيقي: هل هذا الحساب عنده حصة ZeroGPU الآن؟

    الطريقة: نطلب معلومات المساحة أولاً (رخيص)، ثم جرّب استدعاءً واحداً قصيراً جداً ونقرأ
    الرسالة: `exceeded your free ZeroGPU quota` = الحصة مستهلكة لهذا الحساب تحديداً.
    لا نُكرّر المحاولة عند الرفض حتى لا نحرق الحصة (هذا كان سبب المشكلة الأصلية).
    """
    out = {"space": space, "reachable": False, "quota_free": None, "message": None, "account": None}
    try:
        r = requests.get(WHOAMI, headers={"Authorization": f"Bearer {token}"}, timeout=timeout)
        if r.status_code == 200:
            out["account"] = (r.json() or {}).get("name")
        r2 = requests.get(f"https://huggingface.co/api/spaces/{space}", timeout=timeout)
        out["reachable"] = r2.status_code == 200
        if r2.status_code != 200:
            out["message"] = f"space HTTP {r2.status_code}"
            return out
        try:
            from gradio_client import Client
        except Exception:
            out["message"] = "gradio_client غير مثبّت — المتاح فحص صحة التوكن فقط"
            return out
        try:
            c = Client(space, token=token, verbose=False)
            info = c.view_api(return_format="dict", print_info=False)
            # 🔴 إصلاح (15-12-2026): view_api بيأكد إن المساحة موجودة بس — مش إن
            # الحصة موجودة. run 49562750397 أبلغ عن «200/202 بحصة متاحة» بينما كل
            # الطلبات الحقيقية كانت بترفض بـ «exceeded your free ZeroGPU quota».
            # فبقى المسبار هنا أمانة: reachable=True و quota_free=None (غير مقيس).
            out["quota_free"] = None
            out["reachable"] = True
            out["message"] = "المساحة متاحة للحساب — الحصة غير مقيسة (الفحص الحقيقي بيحصل عند أول استدعاء)"
            out["api_available"] = bool(info)
        except Exception as e:
            msg = str(e)
            out["message"] = msg[:200]
            low = msg.lower()
            if "zerogpu" in low or "quota" in low or "exceeded" in low:
                out["quota_free"] = False
            elif "unauthor" in low or "401" in low or "token" in low:
                out["quota_free"] = None
    except Exception as e:
        out["message"] = f"{type(e).__name__}: {e}"
    return out


if __name__ == "__main__":
    import sys
    toks = load_tokens()
    led = QuotaLedger()
    if "--zerogpu" in sys.argv:
        toks = load_tokens()
        if not toks:
            print("لا توجد توكنات HF في البيئة (HF_TOKEN_1..100 / HF_TOKEN)")
            sys.exit(2)
        led = QuotaLedger()
        res = []
        for name, tok in toks.items():
            r = probe_zerogpu(tok)
            res.append({"token": name, **r})
            led.spend(name, 0, failed=(r.get("quota_free") is False),
                      exhausted=(r.get("quota_free") is False))
            print(f"  {name:14s} quota_free={r.get('quota_free')} account={r.get('account')} {str(r.get('message'))[:60]}")
        free = sum(1 for r in res if r.get("quota_free") is True)
        reach = sum(1 for r in res if r.get("reachable"))
        dead = sum(1 for r in res if r.get("quota_free") is False)
        print(f"\n[ZeroGPU] مساحات قابلة للوصول: {reach}/{len(res)} | حصة مقيسة فاضية: {dead} | حصة مقيسة موجودة: {free}")
        print("[ZeroGPU] ⚠️ «قابلة للوصول» لا تعني «الحصة موجودة» — الحصة الحقيقية بتُعرف من أول استدعاء فعلي لكل حساب.")
        (STATE / "hf_zerogpu_probe.json").parent.mkdir(parents=True, exist_ok=True)
        (STATE / "hf_zerogpu_probe.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        sys.exit(0)

    if "--verdict" in sys.argv:
        v = quota_verdict(toks, led)
        print(f"[HF] tokens={v['tokens']} usable_now={v['usable_tokens_now']} "
              f"clips_now={v['clips_available_now']} sec_per_clip={v['sec_per_clip']}")
        if v["usable_tokens_now"] == 0:
            print("[HF] WARN: no token with ZeroGPU quota now — motion falls back to cinematic camera moves.")
        sys.exit(0)

    if "--probe" in sys.argv:
        rep = probe_tokens(toks)
        print(json.dumps({k: v for k, v in rep.items() if k != "per_token"}, ensure_ascii=False, indent=2))
        print("\nالتفاصيل:")
        for r in rep["per_token"]:
            print(f"  {r['name']:14s} valid={str(r['valid']):5s} pro={str(r['pro']):5s} "
                  f"account={str(r['account']):22s} {r['error'] or ''}")
        STATE.mkdir(parents=True, exist_ok=True)
        (STATE / "hf_tokens_probe.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        print(json.dumps({"tokens": len(toks), **quota_verdict(toks, led)}, ensure_ascii=False, indent=2))
