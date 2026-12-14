# -*- coding: utf-8 -*-
"""🛡️ حارس الحصة — بند 6 من ملاحظات صاحب المشروع (14-12-2026).

المشكلة: لما حصة الذكاء الاصطناعي المجانية كانت تخلص في نص دورة الإنتاج،
النظام كان يكمل بأي بديل رديء (ستوك/لوحة ثابتة) أو يفشل الزوج كله ويضيع.

القواعد الجديدة:
1. مفيش بديل رديء خالص — اللي فشل يفشل نظيف.
2. لو الحصة خلصت، الزوج اللي وقف **ما يتنشرش خالص** (حماية للقناة).
3. الزوج اللي وقف بيتسجّل في `state/pair_resume.json` ويتكمل من نفس القصة
   أوّل ما الحصة تتجدّد — عشان ميكونش الزوج الوحيد اللي مالتشرش له.

الحالة دي عامة (process-wide) وبتتسجل كمان في ملف الحالة عشان يعدّي بين الـ runs.
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path
from typing import Any, Dict, Optional

_LOCK = threading.Lock()
_STATE = {
    "exhausted": False,
    "reason": "",
    "since": 0.0,
    "hf_failures": 0,
    "hf_attempts": 0,
    "pollinations_disabled": False,
    "pollinations_reason": "",
}

_REPO = Path(__file__).resolve().parent
_FLAG_PATH = _REPO / "state" / "quota_exhausted.flag"


class QuotaExhausted(RuntimeError):
    """حصة الذكاء الاصطناعي خلصت — الوقفة دي مقصودة مش عطل."""


def reset() -> None:
    """تصفير حالة الحصة (أول كل run جديد)."""
    with _LOCK:
        _STATE.update(exhausted=False, reason="", since=0.0,
                      hf_failures=0, hf_attempts=0,
                      pollinations_disabled=False, pollinations_reason="")
    try:
        _FLAG_PATH.unlink(missing_ok=True)
    except Exception:
        pass


def mark_exhausted(reason: str) -> None:
    with _LOCK:
        if not _STATE["exhausted"]:
            print(f"🛑 [QUOTA-GUARD] الحصة خلصت: {reason} — الزوج اللي وقف هيتسجّل للإكمال لاحقاً.")
        _STATE["exhausted"] = True
        _STATE["reason"] = reason
        _STATE["since"] = time.time()
    try:
        _FLAG_PATH.parent.mkdir(parents=True, exist_ok=True)
        _FLAG_PATH.write_text(json.dumps(
            {"exhausted": True, "reason": reason, "since": _STATE["since"]},
            ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def is_exhausted() -> bool:
    with _LOCK:
        return bool(_STATE["exhausted"])


def reason() -> str:
    with _LOCK:
        return str(_STATE["reason"])


def note_attempt() -> None:
    with _LOCK:
        _STATE["hf_attempts"] += 1


def note_failure() -> None:
    with _LOCK:
        _STATE["hf_failures"] += 1


def note_pollinations_disabled(why: str) -> None:
    with _LOCK:
        _STATE["pollinations_disabled"] = True
        _STATE["pollinations_reason"] = str(why or "")[:200]


def snapshot() -> Dict[str, Any]:
    with _LOCK:
        return dict(_STATE)


def raise_if_exhausted() -> None:
    if is_exhausted():
        raise QuotaExhausted(reason() or "حصة الذكاء الاصطناعي انتهت")


def load_flag_from_state() -> bool:
    """لو الـ run السابق وسّف إن الحصة خلصت، نكون متشكيلين."""
    try:
        if _FLAG_PATH.exists():
            d = json.loads(_FLAG_PATH.read_text(encoding="utf-8"))
            if d.get("exhausted"):
                _STATE["exhausted"] = True
                _STATE["reason"] = str(d.get("reason") or "")
                _STATE["since"] = float(d.get("since") or 0.0)
                return True
    except Exception:
        pass
    return False
