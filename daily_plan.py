# -*- coding: utf-8 -*-
"""خطة اليوم بمواعيد نهائية (صاحب المشروع 17-12-2026: «حط خطى بمواعيد ومتأخرش عنها»).

الفكرة: في بداية كل تشغيل بنبني خطة اليوم (كل زوج/مرحلة له موعد نهائي)،
بنحفظها في `state/daily_plan.json`، وبنطبّعها في الأول — ولو مرحلة عدّت موعدها
بتحذّر واضح بدل ما تستمر ساعات.

الميزانية الافتراضية: 6 ساعات من بداية التشغيل (EQ_DAY_DEADLINE_SEC).
"""

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

STATE_DIR = Path(__file__).resolve().parent / "state"
PLAN_FILE = STATE_DIR / "daily_plan.json"
DEFAULT_BUDGET_SEC = 6 * 3600.0


def day_budget_sec() -> float:
    try:
        return float(os.environ.get("EQ_DAY_DEADLINE_SEC", str(DEFAULT_BUDGET_SEC)) or DEFAULT_BUDGET_SEC)
    except Exception:
        return DEFAULT_BUDGET_SEC


def build_plan(
    pairs: List[Any],
    long_pairs: Optional[set] = None,
    start_ts: Optional[float] = None,
    per_pair_sec: Optional[float] = None,
) -> Dict[str, Any]:
    """يبني خطة اليوم: كل زوج له موعد نهائي."""
    long_pairs = long_pairs or set()
    t0 = float(start_ts if start_ts is not None else time.time())
    budget = day_budget_sec()
    n = max(1, len(pairs))
    # كل زوج ياخد نصيب متساوي من الميزانية، والفيديو الطويل ياخد نصيب أكبر
    weights = [2.0 if (isinstance(p, tuple) and p and _pid(p) in long_pairs) else 1.0 for p in pairs]
    wsum = sum(weights) or 1.0
    stages: List[Dict[str, Any]] = []
    cursor = t0
    for p, w in zip(pairs, weights):
        pid = _pid(p)
        slot = budget * (w / wsum)
        stages.append({
            "pair_id": pid,
            "has_long": pid in long_pairs,
            "deadline": round(cursor + slot, 1),
            "deadline_hhmm": _hhmm(cursor + slot),
        })
        cursor += slot
    plan = {
        "start_ts": round(t0, 1),
        "start_hhmm": _hhmm(t0),
        "budget_sec": round(budget, 1),
        "day_end_hhmm": _hhmm(t0 + budget),
        "stages": stages,
        "per_pair_sec": round(budget / n, 1),
    }
    return plan


def _pid(p: Any) -> Any:
    try:
        return p[0] if isinstance(p, (tuple, list)) else p
    except Exception:
        return None


def _hhmm(ts: float) -> str:
    import datetime as _dt
    try:
        return _dt.datetime.fromtimestamp(float(ts)).astimezone().strftime("%H:%M")
    except Exception:
        return "--:--"


def save(plan: Dict[str, Any]) -> None:
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        PLAN_FILE.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def load() -> Dict[str, Any]:
    try:
        return json.loads(PLAN_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def print_plan(plan: Dict[str, Any]) -> None:
    if not plan:
        print("[🗓️] مفيش خطة يوم محفوظة.")
        return
    print(f"\n🗓️ [خطة اليوم] البداية {plan.get('start_hhmm')} | "
          f"نهاية الميزانية {plan.get('day_end_hhmm')} "
          f"({int(float(plan.get('budget_sec') or 0)//3600)}س)")
    for st in plan.get("stages", []):
        flag = "🎬 طويل" if st.get("has_long") else "📱 شورتس"
        print(f"   • الزوج #{st.get('pair_id'):>2} {flag} → الموعد النهائي {st.get('deadline_hhmm')}")


def check_stage(pair_id: Any, plan: Optional[Dict[str, Any]] = None) -> None:
    """تحذير لو الزوج عدّى موعده النهائي في خطة اليوم."""
    plan = plan or load()
    try:
        pid = int(pair_id)
    except (TypeError, ValueError):
        return
    for st in plan.get("stages", []):
        if int(st.get("pair_id") or -1) == pid:
            if time.time() > float(st.get("deadline") or 0):
                over = int(time.time() - float(st.get("deadline") or 0))
                print(f"⏰ [خطة اليوم] الزوج #{pid:02d} عدّى موعده ({st.get('deadline_hhmm')}) "
                      f"بـ {over//60} دقيقة — بنكمل بأسرع مسار.")
            return


def remaining_sec() -> float:
    plan = load()
    end = float((plan.get("stages") or [{}])[-1].get("deadline") or 0)
    return max(0.0, end - time.time()) if end else day_budget_sec()
