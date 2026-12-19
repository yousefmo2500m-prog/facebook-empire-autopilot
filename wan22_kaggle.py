# -*- coding: utf-8 -*-
"""🎬 محرك Wan 2.2 على Kaggle — مصدر فيديو إضافي بـ GPU مجاني (T4 16GB).

ليه؟ خط الإنتاج بتاعنا شغال على GitHub Actions (لينكس **من غير GPU**)، وحصة ZeroGPU
المجانية هي العائق الأصلي. Kaggle بيعطي **GPU مجاني** (T4 × 16GB) لكل حساب، وعندنا
`KAGGLE_KEY_1..10` في البيئة — يعني 10 مصادر GPU مستقلة.

الموديل: `Wan-AI/Wan2.2-TI2V-5B` — الوحيد من عائلة Wan 2.2 اللي بيدخل في 16GB
(الـ A14B محتاج 80GB). بيعطي 720p وحتى 5 ثواني — مقاس مشاهدنا بالظبط.

الربط:
  1) `load_slots()` — يقرا حسابات Kaggle من البيئة.
  2) `verify_slots()` — فحص حي لكل حساب (من غير أي نشر).
  3) `generate_wan22_clip()` — يبني نوتبوك بprompt معيّن، يدفعه لـ Kaggle، يستنى، وينزّل الـ mp4.

🔴 هو مُحرك **اختياري** — شغال بس لو `EQ_WAN22_ENABLED=1`، وبنقط بس لما يكون عنده حصّة
time budget متبقي، وبيحترم `quota_guard` (الزوج اللي يقف بسبب الحصة مبيتنشرش).
"""
from __future__ import annotations

import base64
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

REPO = Path(__file__).resolve().parent
CELLS_PATH = REPO / "kaggle" / "wan22_cells.py"
DEFAULT_MODEL_ID = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"
KERNEL_SLUG = "wan22-i2v-5b"
ENABLED_ENV = "EQ_WAN22_ENABLED"
# أخف نداء على www.kaggle.com بيتفرّق بين «توكن مفيد» و«توكن مرفوض»
PROBE_URL = "https://www.kaggle.com/api/v1/kernels/list?mine=true"
# سقف زمني افتراضي لكل مقطع (تحميل الموديل ~5-8 دقايق + التوليد)
DEFAULT_BUDGET_SEC = 900.0
_KAGGLE_IMPORT_LOCK = threading.RLock()
_KAGGLE_API_CLASS = None
_KAGGLE_IMPORT_CONFIG_DIR: Optional[Path] = None

try:
    import _env_loader  # يفرّد MASTER_ENV_BUNDLE
except Exception:  # pragma: no cover
    pass


# ───────────────────────── التفعيل ─────────────────────────
def enabled() -> bool:
    v = str(os.environ.get(ENABLED_ENV, "")).strip().lower()
    return v in ("1", "true", "yes", "on")


# ───────────────────────── الحسابات ─────────────────────────
def _mask(v: str) -> str:
    v = str(v or "")
    if len(v) <= 8:
        return "*" * len(v)
    return f"{v[:4]}…{v[-4:]}({len(v)})"


def load_slots() -> List[Dict[str, str]]:
    """يقرا حسابات Kaggle من البيئة.

    الشكل الحديث (اللي موجود عندنا فعلاً): `KAGGLE_KEY_n = KGAT_...`
    ده **توكن OAuth قصير الأجل** بيشتغل كـ `Authorization: Bearer KGAT_...`
    على www.kaggle.com — من غير اسم مستخدم. والـ kaggle package بيستخدمه
    كـ `KAGGLE_API_TOKEN` (أو KAGGLE_KEY).

    الشكل القديم: `KAGGLE_USERNAME[_n]` + `KAGGLE_KEY[_n]` (مفتاح دائم).

    كمان بيدعم: مفتاح مدمج `username:key` و`KAGGLE_USER[_n]`.
    """
    users: List[str] = []
    for name in ["KAGGLE_USERNAME"] + [f"KAGGLE_USERNAME_{i}" for i in range(1, 11)]:
        v = str(os.environ.get(name, "")).strip()
        if v and v not in users:
            users.append(v)
    for name in ["KAGGLE_USER"] + [f"KAGGLE_USER_{i}" for i in range(1, 11)]:
        v = str(os.environ.get(name, "")).strip()
        if v and v not in users:
            users.append(v)

    raw_keys: List[str] = []
    for name in ["KAGGLE_API_TOKEN"] + [f"KAGGLE_API_TOKEN_{i}" for i in range(1, 11)] + \
                 ["KAGGLE_KEY"] + [f"KAGGLE_KEY_{i}" for i in range(1, 11)]:
        v = str(os.environ.get(name, "")).strip()
        if v and v not in raw_keys:
            raw_keys.append(v)

    slots: List[Dict[str, str]] = []
    for i, raw in enumerate(raw_keys, start=1):
        user, key, bearer = "", raw, bool(raw.lower().startswith("kgat_"))
        if ":" in raw and not raw.lower().startswith(("eyj", "hf_", "kgat_")):
            maybe_user, maybe_key = raw.split(":", 1)
            if maybe_user.strip() and maybe_key.strip():
                user, key = maybe_user.strip(), maybe_key.strip()
        if not user:
            user = users[(i - 1) % len(users)] if users else ""
        # التوكن القصير مش محتاج اسم مستخدم للاستعمال عبر الـAPI العلني
        if key and (user or bearer):
            slots.append({"slot": str(i), "username": user, "key": key,
                          "bearer": bearer})
    return slots


def probe_bearer_keys(timeout: int = 25, url: str = PROBE_URL) -> List[Dict[str, Any]]:
    """فحص حي: مفاتيح KAGGLE_KEY_n (شكل KGAT…) كتوكن Bearer على www.kaggle.com.

    بتستخدم /api/v1/kernels/status/{slug} — أخف نداء بيسحب 401 لو التوكن مش مفيد.
    """
    out: List[Dict[str, Any]] = []
    import requests
    candidates = [k for k in sorted(os.environ)
                  if re.fullmatch(r"KAGGLE_KEY(?:_\d+)?", k)]
    for k in candidates:
        tok = str(os.environ.get(k, ""))
        if not tok:
            continue
        try:
            r = requests.get(
                url, headers={"Authorization": f"Bearer {tok}"}, timeout=timeout)
            out.append({"name": k, "len": len(tok), "shape": _mask(tok),
                        "http": r.status_code, "usable": r.status_code != 401})
        except Exception as e:
            out.append({"name": k, "len": len(tok), "shape": _mask(tok),
                        "http": None, "usable": False,
                        "error": f"{type(e).__name__}: {str(e)[:120]}"})
    return out


def discover_accounts(timeout: int = 25) -> Dict[str, Any]:
    """يحاول يلاقي اسم مستخدم صحيح لكل مفتاح من KAGGLE_KEY_n.

    المشكلة: المفاتيح (شكل KGAT…) موجودة بس من غير أسماء مستخدمين، و Kaggle
    بيسمح بتشغيل نوتبوك باسم المستخدم بس. هنا بنجرّب شوية نداءات خفيفة
    ممكن ترجع اسم الحساب، ومع كل اسم نعمل فحص «حي» باستخدام kaggle package
    (ملاحظة: لو المفتاح رجع 401 يبقى مش Kaggle أصلاً ونوقف).
    """
    import requests
    keys = []
    for k in sorted(os.environ):
        if re.fullmatch(r"KAGGLE_KEY(?:_\d+)?", k):
            v = str(os.environ.get(k, ""))
            if v:
                keys.append((k, v))
    out: Dict[str, Any] = {"keys": len(keys), "candidates": [], "verified": [],
                           "conclusion": ""}
    for name, tok in keys:
        rec: Dict[str, Any] = {"name": name, "shape": _mask(tok), "user": None,
                              "http": None, "note": ""}
        user = None
        # 1) من متغيّر بيئة ممكن يكون اتخزّن جنب المفتاح
        for cand in (f"KAGGLE_USERNAME_{name.split('_')[-1]}" if name[-1].isdigit() else "KAGGLE_USERNAME",
                     "KAGGLE_USERNAME", "KAGGLE_USER"):
            v = str(os.environ.get(cand, "")).strip()
            if v:
                user = v
                rec["user_source"] = cand
                break
        # 2) تجربة نداء بروفايل — لو رجع اسم ناخده
        try:
            r = requests.get("https://www.kaggle.com/api/v1/user/info",
                             headers={"Authorization": f"Bearer {tok}"}, timeout=timeout)
            rec["http"] = r.status_code
            if r.status_code == 200:
                try:
                    j = r.json()
                    user = user or (j.get("username") or j.get("userName") or "").strip() or None
                except Exception:
                    pass
        except Exception as e:
            rec["note"] = f"{type(e).__name__}: {str(e)[:90]}"
        rec["user"] = user
        out["candidates"].append(rec)
        # 3) فحص حي بالمفتاح + الاسم اللي لاقيناه
        if user:
            try:
                api = _api(user, tok)
                api.kernels_list(user=user, page_size=1)
                out["verified"].append({"name": name, "user": user})
            except Exception as e:
                rec["live"] = f"{type(e).__name__}: {str(e)[:120]}"
    usable = [v for v in out["verified"]]
    out["conclusion"] = (
        f"{len(usable)}/{len(keys)} مفتاح اتأكد إنه شغال على Kaggle"
        if usable else
        "مفيش مفتاح بيتأكد إنه Kaggle — شكل KGAT غالبًا من مزوّد تاني")
    return out


def _config_dir(username: str, key: str) -> Path:
    d = Path(tempfile.mkdtemp(prefix=f"kaggle_{username or 'anon'}_"))
    (d / "kaggle.json").write_text(
        json.dumps({"username": username, "key": key}), encoding="utf-8")
    return d


def _import_kaggle_api():
    """استيراد متسلسل وآمن لحزمة Kaggle بعيدًا عن مجلد kaggle/ المحلي.

    Kaggle 2.x يقرأ KAGGLE_CONFIG_DIR أثناء استيراد الوحدة، لا عند إنشاء
    العميل فقط. لو كان المسار الافتراضي ملفًا/غير صالح، يفشل أول import ويترك
    وحدة جزئية؛ الاستيراد التالي يظهر كـ circular-import مضلل. نستخدم مجلدًا
    مؤقتًا صالحًا، ونمنع توازي أول import من عمال المقاطع.
    """
    global _KAGGLE_API_CLASS, _KAGGLE_IMPORT_CONFIG_DIR
    with _KAGGLE_IMPORT_LOCK:
        if _KAGGLE_API_CLASS is not None:
            return _KAGGLE_API_CLASS
        import sys as _sys
        cwd = os.path.abspath(os.getcwd())
        saved_path = list(_sys.path)
        env_names = ("KAGGLE_CONFIG_DIR", "KAGGLE_API_TOKEN", "KAGGLE_USERNAME", "KAGGLE_KEY")
        saved_env = {name: os.environ.get(name) for name in env_names}
        had_env = {name: name in os.environ for name in env_names}
        bootstrap = Path(tempfile.mkdtemp(prefix="kaggle_import_config_"))
        os.environ["KAGGLE_CONFIG_DIR"] = str(bootstrap)
        # Avoid side-effect authentication of a possibly unrelated global account
        # while Kaggle's package-level singleton is initialized.
        for name in env_names[1:]:
            os.environ.pop(name, None)
        _sys.path = [p for p in saved_path
                     if os.path.abspath(p or cwd) != cwd]
        try:
            # Import the supported top-level package first. Directly importing
            # kaggle.api.kaggle_api_extended can re-enter kaggle/__init__.py on
            # Python 3.11 and fail with KaggleApi from a partially initialized
            # module, even though the package's own import path is valid.
            import kaggle as kaggle_package
            KaggleApi = type(getattr(kaggle_package, "api", None))
            if KaggleApi is type(None) or KaggleApi.__name__ != "KaggleApi":
                raise ImportError("Kaggle top-level package did not expose its KaggleApi client")
            _KAGGLE_API_CLASS = KaggleApi
            _KAGGLE_IMPORT_CONFIG_DIR = bootstrap
            return KaggleApi
        finally:
            _sys.path = saved_path
            for name in env_names:
                if had_env[name]:
                    os.environ[name] = saved_env[name] or ""
                else:
                    os.environ.pop(name, None)


def _api(username: str, key: str):
    """عميل Kaggle الرسمي — إعداد مؤقت مع عزل اعتماد كل حساب."""
    KaggleApi = _import_kaggle_api()
    d = Path(tempfile.mkdtemp(prefix="kaggle_account_"))
    bearer = str(key).lower().startswith("kgat_")
    if bearer:
        (d / "kaggle.json").write_text(json.dumps({}), encoding="utf-8")
    else:
        (d / "kaggle.json").write_text(
            json.dumps({"username": username, "key": key}), encoding="utf-8")
    try:
        os.chmod(d / "kaggle.json", 0o600)
    except OSError:
        pass

    env_names = ("KAGGLE_CONFIG_DIR", "KAGGLE_API_TOKEN", "KAGGLE_USERNAME", "KAGGLE_KEY")
    saved_env = {name: os.environ.get(name) for name in env_names}
    had_env = {name: name in os.environ for name in env_names}
    os.environ["KAGGLE_CONFIG_DIR"] = str(d)
    # Never let another Kaggle account's environment credentials shadow this slot.
    for name in ("KAGGLE_API_TOKEN", "KAGGLE_USERNAME", "KAGGLE_KEY"):
        os.environ.pop(name, None)
    if bearer:
        os.environ["KAGGLE_API_TOKEN"] = key
    try:
        api = KaggleApi()
        # KaggleApi 2.x stores these as class attributes set at import time.
        # Set per-instance paths so each slot reads only its own credentials.
        api.config_dir = str(d)
        api.config = str(d / "kaggle.json")
        api.authenticate()
        return api
    finally:
        for name in env_names:
            if had_env[name]:
                os.environ[name] = saved_env[name] or ""
            else:
                os.environ.pop(name, None)


def _username_of(api, token: str = "") -> str:
    """اسم المستخدم الحقيقي اللي الـ package استخرجه من التوكن."""
    try:
        u = str(api.config_values.get(api.CONFIG_NAME_USER, "") or "")
        if u:
            return u
    except Exception:
        pass
    # احتياطي: ننداء introspect بنفسنا
    try:
        return str(api._introspect_token(token) or "") if token else ""
    except Exception:
        return ""


def introspect_tokens() -> Dict[str, Any]:
    """فحص حي خام: نتيجة introspect لكل توكن KGAT + إعدادات العميل.

    بيجيب من الـ package نفسه: هل التوكن active وهل رجّع اسم مستخدم.
    """
    out: List[Dict[str, Any]] = []
    for s in load_slots():
        if not s.get("bearer"):
            continue
        rec: Dict[str, Any] = {"slot": s["slot"], "shape": _mask(s["key"])}
        try:
            api = _api("", s["key"])
            rec["auth_method"] = str(api.config_values.get(api.CONFIG_NAME_AUTH_METHOD, ""))
            rec["config_user"] = str(api.config_values.get(api.CONFIG_NAME_USER, ""))
            rec["config_token"] = _mask(str(api.config_values.get(api.CONFIG_NAME_TOKEN, "")))
            try:
                name = api._introspect_token(s["key"])
                rec["introspect_username"] = name or ""
                rec["introspect_ok"] = bool(name)
            except Exception as e:
                rec["introspect_ok"] = False
                rec["introspect_error"] = f"{type(e).__name__}: {str(e)[:160]}"
        except Exception as e:
            rec["client_error"] = f"{type(e).__name__}: {str(e)[:160]}"
        out.append(rec)
    return {"tokens": len(out), "rows": out}


# 🔴 الحسابات المُتحقَّقة بالهاتف (صاحب المشروع 15-12-2026: رقم واحد = حساب واحد).
# الحسابات غير المُتحقَّقة مفيهاش GPU ولا إنترنت → بنفضّل المُتحقَّق دايمًا.
VERIFIED_USERS_ENV = "WAN22_VERIFIED_USERS"
DEFAULT_VERIFIED_USERS = "yousef123e"


def verified_users() -> List[str]:
    raw = str(os.environ.get(VERIFIED_USERS_ENV, DEFAULT_VERIFIED_USERS) or "")
    out: List[str] = []
    for u in re.split(r"[,;\s]+", raw):
        u = u.strip().lower()
        if u and u not in out:
            out.append(u)
    return out


def prefer_verified(slots: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """يرتّب الحسابات: المُتحقَّق بالهاتف الأول، والباقي بعده."""
    ver = set(verified_users())
    return sorted(
        slots,
        key=lambda s: (
            str(s.get("username") or "").strip().lower() not in ver,
            int(s.get("slot") or 0),
        ),
    )


def select_slot(slots: List[Dict[str, str]], slot_idx: int = 0) -> Dict[str, str]:
    """اختيار من الحسابات المتحقق منها فقط إذا كانت موجودة؛ لا تدع slot_idx يتجاوزها."""
    ver = set(verified_users())
    verified = [s for s in slots if str(s.get("username") or "").strip().lower() in ver]
    pool = verified or slots
    if not pool:
        raise ValueError("No Kaggle slots available")
    return pool[int(slot_idx) % len(pool)]


def slots_with_usernames() -> List[Dict[str, str]]:
    """نفس `load_slots` بس مع اسم مستخدم حقيقي لكل توكن KGAT (via introspect)."""
    slots = load_slots()
    for s in slots:
        if s.get("bearer") and not s.get("username"):
            try:
                api = _api("", s["key"])
                s["username"] = _username_of(api, s["key"])
            except Exception as e:
                s["username"] = ""
                s["username_error"] = f"{type(e).__name__}: {str(e)[:120]}"
    return prefer_verified(slots)


def discover_env() -> List[Dict[str, str]]:
    """تقرير اكتشاف: كل متغيّرات البيئة اللي اسمها فيه KAGGLE (اسم + شكل مقنّع بس).

    السبب: لسه مش معروف شكل مفاتيح Kaggle المخزّنة (مفيش اسم مستخدم واضح).
    القناع ده بيظهر أول 4 وآخر 4 حروف + الطول — من غير أي قيمة كاملة.
    """
    out = []
    for k in sorted(os.environ):
        if "KAGGLE" not in k.upper():
            continue
        v = str(os.environ.get(k, ""))
        out.append({"name": k, "len": len(v), "shape": _mask(v),
                    "has_colon": (":" in v), "looks_jwt": v.lower().startswith("eyj")})
    return out


def verify_slots(slots: Optional[List[Dict[str, str]]] = None,
                 timeout: int = 30) -> Dict[str, Any]:
    """فحص حي لكل حساب: هل المفتاح صالح وهل الحساب موجود؟"""
    slots = slots if slots is not None else slots_with_usernames()
    out: Dict[str, Any] = {"slots_found": len(slots), "ok": [], "bad": [],
                           "raw": [], "env_discovery": discover_env()}
    for s in slots:
        rec = {"slot": s["slot"], "username": s["username"] or "(bearer)",
               "key": _mask(s["key"]), "bearer": s.get("bearer", False)}
        try:
            api = _api(s["username"], s["key"])
            who = s["username"] or None
            kerns = api.kernels_list(user=who, page_size=1) if who else \
                api.kernels_list(mine=True, page_size=1)
            rec["reachable"] = True
            rec["kernels_visible"] = len(kerns or [])
            out["ok"].append(rec)
        except Exception as e:
            rec["reachable"] = False
            rec["error"] = f"{type(e).__name__}: {str(e)[:180]}"
            out["bad"].append(rec)
        out["raw"].append(rec)
    return out


# ───────────────────────── النوتبوك ─────────────────────────
def _cells() -> List[str]:
    import importlib.util
    spec = importlib.util.spec_from_file_location("wan22_cells", str(CELLS_PATH))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return list(mod.CELLS)


def build_diag_notebook() -> str:
    """نوتبوك تشخيص صغير — بيقول حالة الـGPU والاتصال والـDNS."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("wan22_cells", str(CELLS_PATH))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    nb = {"cells": [{"cell_type": "code", "execution_count": None, "metadata": {},
                     "outputs": [], "source": [mod.DIAG_CELL]}],
          "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python",
                                      "name": "python3"},
                       "language_info": {"name": "python", "version": "3.10"}},
          "nbformat": 4, "nbformat_minor": 5}
    return json.dumps(nb, ensure_ascii=False)


def build_notebook(cfg: Dict[str, Any]) -> str:
    """يبني ملف `.ipynb` من الخلايا مع حقن الإعدادات."""
    import json as _json
    cells = _cells()
    cfg_b64 = base64.b64encode(
        _json.dumps(cfg, ensure_ascii=False).encode("utf-8")).decode("ascii")
    rendered = []
    for i, src in enumerate(cells):
        if i == 0:
            src = src.replace("__CONFIG_B64__", cfg_b64)
        rendered.append(src)
    nb = {
        "cells": [
            {"cell_type": "code", "execution_count": None, "metadata": {},
             "outputs": [], "source": s.splitlines(keepends=True)}
            for s in rendered
        ],
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.11"},
        },
        "nbformat": 4, "nbformat_minor": 5,
    }
    return _json.dumps(nb, ensure_ascii=False)


def _metadata(username: str, code_file: str = "wan22_i2v.ipynb",
              title: str = "wan22 i2v 5b", slug: str = "") -> Dict[str, Any]:
    return {
        "title": title,
        "id": f"{username}/{slug or KERNEL_SLUG}",
        "code_file": code_file,
        "language": "python",
        "kernel_type": "notebook",
        "enable_gpu": True,
        "enable_internet": True,
        "dataset_sources": [],
        "kernel_sources": [],
        "competition_sources": [],
        "category_ids": [],
    }


def _status_text(resp: Any) -> str:
    """الزبون الرسمي بيرجّع object — بنحاول كل الأشكال المعروفة."""
    for attr in ("status", "state", "kernel_state", "status_message"):
        v = getattr(resp, attr, None)
        if v:
            return str(v)
    d = getattr(resp, "to_dict", None)
    if callable(d):
        try:
            dd = d()
            for k, v in (dd or {}).items():
                if "status" in str(k).lower() or "state" in str(k).lower():
                    if v:
                        return f"{k}={v}"
        except Exception:
            pass
    return str(resp)[:200]


# ───────────────────────── التوليد ─────────────────────────
def generate_wan22_clip(
    prompt: str,
    out_mp4: Path,
    image_path: Optional[Path] = None,
    is_vertical: bool = True,
    duration_sec: float = 5.0,
    call_idx: int = 0,
    slot_idx: int = 0,
    budget_sec: float = DEFAULT_BUDGET_SEC,
    steps: int = 20,
    guidance_scale: float = 5.0,
    model_id: str = DEFAULT_MODEL_ID,
    kernel_ref: str = "",
) -> Dict[str, Any]:
    """يولّد مقطع Wan 2.2 عبر Kaggle. بيرجّع dict فيه success + السبب عند الفشل."""
    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    if not enabled():
        return {"success": False, "engine": "wan22_kaggle",
                "reason": f"{ENABLED_ENV} مش مفعّل — المحرك اختياري ومشغّلش في الإنتاج."}
    slots = slots_with_usernames()
    if not slots:
        return {"success": False, "engine": "wan22_kaggle",
                "reason": "مفيش حسابات Kaggle في البيئة (KAGGLE_KEY_n / KAGGLE_API_TOKEN)."}
    slot = select_slot(slots, slot_idx)

    # أبعاد 720p (الموديل بيعتمد مساحة ثابتة 1280*704 / 704*1280)
    w, h = (704, 1280) if is_vertical else (1280, 704)
    frames_by_dur = max(17, min(121, int(round(float(duration_sec) * 24)) | 1))
    frames_fallbacks = [f for f in (frames_by_dur, 121, 81, 49, 17) if f >= 17]

    cfg: Dict[str, Any] = {
        "model_id": model_id,
        "prompt": prompt,
        # 🛡️ منع صريح للعري/الجنس (15-12-2026) — مشهد من غير 任何 إنسان أصلاً
        "negative_prompt": ("worst quality, inconsistent motion, blurry, jittery, distorted, "
                            "static image, text, watermark, logo, extra fingers, deformed limbs, "
                            "nudity, nude, naked, topless, bare skin, exposed skin, cleavage, "
                            "underwear, lingerie, bikini, swimsuit, see-through, sheer, nsfw, porn, "
                            "erotic, sexual, suggestive, provocative, revealing, shower, bathtub, "
                            "no people, no person, no human, no face, no body"),
        "width": w, "height": h,
        "frames_fallbacks": frames_fallbacks,
        "steps": int(steps), "guidance_scale": float(guidance_scale),
        "out_path": "/kaggle/working/out.mp4",
        "image_path": "/kaggle/working/input.jpg",
        "image_b64": "",
    }
    if image_path and Path(image_path).exists():
        cfg["image_b64"] = base64.b64encode(Path(image_path).read_bytes()).decode("ascii")

    work = Path(tempfile.mkdtemp(prefix="wan22_"))
    try:
        (work / "wan22_i2v.ipynb").write_text(build_notebook(cfg), encoding="utf-8")
        meta = _metadata(slot["username"] or f"token-slot-{slot['slot']}")
        (work / "kernel-metadata.json").write_text(
            json.dumps(meta, ensure_ascii=False), encoding="utf-8")

        api = _api(slot["username"], slot["key"])
        t0 = time.time()
        if kernel_ref:
            kernel_str = kernel_ref.strip().strip("/")
            for prefix in ("/code/", "/code"):
                if kernel_str.startswith(prefix):
                    kernel_str = kernel_str[len(prefix):]
            print(f"♻️  [WAN22/KAGGLE] بنكمل على نوتبوك موجود: {kernel_str}")
        else:
            print(f"🚀 [WAN22/KAGGLE] slot={slot['slot']} user={slot['username'] or '(bearer)'} "
                  f"{w}x{h} frames={frames_fallbacks[:1]} → {slot['username']}/{KERNEL_SLUG}")
            push = api.kernels_push(str(work), acc="GPU")
            who = slot["username"] or f"token-slot-{slot['slot']}"
            ref = str(getattr(push, "ref", None) or getattr(push, "url", None)
                      or f"{who}/{KERNEL_SLUG}")
            # الـ package بيرجع أحيانًا "/code/<user>/<slug>" أو "/<user>/<slug>"
            ref = ref.strip()
            for prefix in ("/code/", "/code"):
                if ref.startswith(prefix):
                    ref = ref[len(prefix):]
            kernel_str = ref.strip("/")
            print(f"[✓] اتدفع النوتبوك: {kernel_str} ({time.time()-t0:.0f}s)")

        deadline = t0 + max(60.0, float(budget_sec))
        last_status = ""
        while time.time() < deadline:
            time.sleep(20)
            try:
                st = api.kernels_status(kernel_str)
                last_status = _status_text(st)
            except Exception as e:
                last_status = f"status-error: {type(e).__name__}: {str(e)[:100]}"
            print(f"   … {last_status} ({time.time()-t0:.0f}s)")
            low = last_status.lower()
            if any(x in low for x in ("complete", "success", "ok", "finished", "done")):
                break
            if any(x in low for x in ("error", "failed", "cancel", "fatal")):
                log_tail = ""
                try:
                    raw_logs = api.kernels_logs(kernel_str)
                    log_tail = str(raw_logs or "")[-4000:]
                    if log_tail:
                        print("[KAGGLE WORKER LOG TAIL]\n" + log_tail)
                except Exception as log_error:
                    log_tail = f"log-fetch-error={type(log_error).__name__}: {str(log_error)[:180]}"
                return {"success": False, "engine": "wan22_kaggle",
                        "reason": f"النوتبوك فشل على Kaggle: {last_status}; {log_tail}", "kernel": kernel_str}

        outdir = work / "out"
        outdir.mkdir(parents=True, exist_ok=True)
        files, _ = api.kernels_output(kernel_str, str(outdir), force=True, quiet=True)
        got = None
        for f in files or []:
            if str(f).lower().endswith(".mp4"):
                got = Path(f)
                break
        if not got or not got.exists():
            # نحاول أي ملف في المجلد
            for f in sorted(outdir.rglob("*.mp4")):
                got = f
                break
        if not got or not got.exists():
            return {"success": False, "engine": "wan22_kaggle",
                    "reason": f"مفيش out.mp4 في مخرجات Kaggle (status={last_status})",
                    "kernel": kernel_str, "files": [str(x) for x in (files or [])][:10]}
        if got.stat().st_size < 200_000:
            return {"success": False, "engine": "wan22_kaggle",
                    "reason": f"المخرج صغير جدًا ({got.stat().st_size}B)", "kernel": kernel_str}
        shutil.copy2(got, out_mp4)
        return {"success": True, "engine": "wan22_kaggle", "file": str(out_mp4),
                "bytes": out_mp4.stat().st_size, "kernel": kernel_str,
                "seconds": round(time.time() - t0, 1), "slot": slot["slot"]}
    except Exception as e:
        return {"success": False, "engine": "wan22_kaggle",
                "reason": f"{type(e).__name__}: {str(e)[:300]}"}
    finally:
        shutil.rmtree(work, ignore_errors=True)


# ───────────────────────── CLI ─────────────────────────
if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--diag", action="store_true",
                    help="نوتبوك تشخيص صغير: GPU + اتصال + DNS")
    ap.add_argument("--acc", default="GPU", help="شكل الماكينة المطلوب (GPU / NvidiaTeslaT4)")
    ap.add_argument("--logs", default="", help="إحضار لوج نوتبوك موجود (user/slug)")
    ap.add_argument("--attach", default="", help="تكملة نوتبوك موجود وتنزيل مخرجاته")
    ap.add_argument("--introspect", action="store_true",
                    help="فحص خام: introspect كل توكن KGAT")
    ap.add_argument("--discover", action="store_true",
                    help="اكتشاف أسماء حسابات Kaggle من المفاتيح + فحص حي")
    ap.add_argument("--probe-keys", action="store_true",
                    help="تجربة مفاتيح KAGGLE_KEY_n كتوكن Bearer على www.kaggle.com")
    ap.add_argument("--verify", action="store_true", help="فحص الحسابات بس")
    ap.add_argument("--prompt", default="a cinematic drone shot flying over an ancient desert temple at golden hour, volumetric light")
    ap.add_argument("--image", default="")
    ap.add_argument("--out", default="state/wan22_probe/out.mp4")
    ap.add_argument("--vertical", default="1")
    ap.add_argument("--duration", type=float, default=5.0)
    ap.add_argument("--slot", type=int, default=0)
    ap.add_argument("--budget", type=float, default=DEFAULT_BUDGET_SEC)
    a = ap.parse_args()

    if a.diag:
        os.environ[ENABLED_ENV] = "1"
        slots0 = slots_with_usernames()
        if not slots0:
            raise SystemExit("مفيش حسابات Kaggle")
        slot = slots0[(int(a.slot) - 1) % len(slots0)] if int(a.slot) > 0 else slots0[0]
        work = Path(tempfile.mkdtemp(prefix="wan22_diag_"))
        (work / "diag.ipynb").write_text(build_diag_notebook(), encoding="utf-8")
        (work / "kernel-metadata.json").write_text(
            json.dumps(_metadata(slot["username"] or "diag", code_file="diag.ipynb",
                                 title="wan22 diag", slug="wan22-diag"),
                       ensure_ascii=False), encoding="utf-8")
        api = _api(slot["username"], slot["key"])
        push = api.kernels_push(str(work), acc=a.acc)
        ref = str(getattr(push, "ref", None) or getattr(push, "url", None) or "")
        for prefix in ("/code/", "/code"):
            if ref.startswith(prefix):
                ref = ref[len(prefix):]
        ref = ref.strip("/")
        print("diag kernel:", ref)
        try:
            pull = work / "pull"
            pull.mkdir(parents=True, exist_ok=True)
            api.kernels_pull(ref, str(pull), metadata=True)
            mf = pull / "kernel-metadata.json"
            if mf.exists():
                print("== SAVED METADATA ==")
                print(mf.read_text(encoding="utf-8")[:900])
        except Exception as e:
            print("pull-metadata failed:", repr(e)[:200])
        t0 = time.time()
        last = ""
        while time.time() - t0 < 900:
            time.sleep(15)
            try:
                last = _status_text(api.kernels_status(ref))
            except Exception as e:
                last = f"status-error: {type(e).__name__}"
            print("  …", last, f"({time.time()-t0:.0f}s)")
            if any(x in last.lower() for x in ("complete", "success", "done", "error", "failed")):
                break
        print("== LOG ==")
        try:
            print(api.kernels_logs(ref))
        except Exception as e:
            print("logs failed:", repr(e)[:200])
        sys.exit(0)

    if a.logs:
        slots0 = slots_with_usernames()
        api0 = _api(slots0[0]["username"], slots0[0]["key"]) if slots0 else None
        if not api0:
            raise SystemExit("مفيش حساب Kaggle للاتصال")
        txt = api0.kernels_logs(a.logs.strip().strip("/"))
        Path("state/wan22_probe").mkdir(parents=True, exist_ok=True)
        Path("state/wan22_probe/kernel.log").write_text(str(txt), encoding="utf-8")
        print(txt)
        sys.exit(0)

    if a.attach:
        os.environ[ENABLED_ENV] = "1"
        r = generate_wan22_clip(prompt="(attach)", out_mp4=Path(a.out),
                                is_vertical=True, duration_sec=a.duration,
                                slot_idx=(int(a.slot) - 1) if int(a.slot) > 0 else 0,
                                budget_sec=a.budget, kernel_ref=a.attach)
        print(json.dumps(r, ensure_ascii=False, indent=1))
        sys.exit(0 if r.get("success") else 1)

    if a.introspect:
        print(json.dumps(introspect_tokens(), ensure_ascii=False, indent=1))
        sys.exit(0)

    if a.discover:
        print(json.dumps(discover_accounts(), ensure_ascii=False, indent=1))
        sys.exit(0)

    if a.probe_keys:
        print(json.dumps(probe_bearer_keys(), ensure_ascii=False, indent=1))
        sys.exit(0)

    if a.verify:
        r = verify_slots()
        print(json.dumps(r, ensure_ascii=False, indent=1))
        sys.exit(0 if r["ok"] else 1)

    os.environ[ENABLED_ENV] = "1"
    r = generate_wan22_clip(
        prompt=a.prompt, out_mp4=Path(a.out),
        image_path=Path(a.image) if a.image else None,
        is_vertical=str(a.vertical).lower() in ("1", "true", "yes"),
        duration_sec=a.duration,
        slot_idx=(int(a.slot) - 1) if int(a.slot) > 0 else 0,
        budget_sec=a.budget)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    sys.exit(0 if r.get("success") else 1)
