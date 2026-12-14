# -*- coding: utf-8 -*-
"""♻️ إكمال الزوج من حيث وقف — طلب صاحب المشروع (14-12-2026).

طلب صاحب المشروع حرفيًا:
«لو الحصص خلصت ومينشرش للزوج ده خالص — بس بشرط اللي يوقف عنده يكمل منه
لما الحصص تتجدد، عشان ميبقاش الزوج ده بس اللي مش بتنشر له»

عشان كده الزوج اللي يقف بسبب الحصة:
  1) مبيتنشرش خالص (حماية القناة من فيديو ناقص/رمادي).
  2) بيتسجّل هنا مع **نفس القصة والمشاهد** اللي كانت هتتعمل.
  3) أول run جديد بيبدأ بيه قبل أي زوج تاني، ويكمّل المراحل الناقصة بس
     (المراحل اللي حالتها `done` مش بتتولّد من الأول تاني).

الملف: state/pair_resume.json (صغير — نصوص القصة بس، مفيش ميديا).
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

_REPO = Path(__file__).resolve().parent
STATE = _REPO / "state"
PATH = STATE / "pair_resume.json"
VERSION = 1

STAGES = ("short_ar", "short_en", "long_ar", "long_en")


def _blank() -> Dict[str, Any]:
    return {"version": VERSION, "updated": 0.0, "pairs": {}}


def load() -> Dict[str, Any]:
    try:
        if PATH.exists():
            d = json.loads(PATH.read_text(encoding="utf-8"))
            if isinstance(d, dict):
                d.setdefault("pairs", {})
                return d
    except Exception as e:
        print(f"[!] pair_resume load notice: {e}")
    return _blank()


def save(d: Dict[str, Any]) -> None:
    try:
        STATE.mkdir(parents=True, exist_ok=True)
        d["updated"] = time.time()
        PATH.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as e:
        print(f"[!] pair_resume save notice: {e}")


def _key(pid: Any) -> str:
    return str(pid)


def get_pair(pid: Any) -> Optional[Dict[str, Any]]:
    return load().get("pairs", {}).get(_key(pid))


def blocked_pairs() -> List[Dict[str, Any]]:
    """الأزواج اللي وقفت وكل بيانات الإكمال بتاعتها، مرتبة بالأقدم وقوفًا."""
    d = load()
    out = []
    for pid, info in (d.get("pairs") or {}).items():
        if str(info.get("status") or "") == "blocked_quota":
            out.append({"pair_id": int(pid) if pid.isdigit() else pid, **info})
    out.sort(key=lambda x: float(x.get("blocked_at") or 0.0))
    return out


def block_pair(pid: Any, stage: str, story_short_ar: Optional[dict],
               story_long_ar: Optional[dict], reason: str,
               done: Optional[List[str]] = None, published: Optional[dict] = None) -> None:
    """يسجّل الزوج كواقف بسبب الحصة مع حفظ القصة عشان يكمل منها."""
    d = load()
    k = _key(pid)
    cur = (d.get("pairs") or {}).get(k) or {}
    stages = cur.get("stages") or {}
    for s in STAGES:
        stages.setdefault(s, {"status": "pending"})
    stages[stage] = {"status": "blocked", "reason": reason}
    for s in (done or []):
        if s in stages:
            stages[s]["status"] = "done"
    # القصة: نخزن الأحدث دايمًا ( resumed run ممكن يكون جموده أوسع)
    if story_short_ar:
        cur["story_short_ar"] = story_short_ar
    if story_long_ar:
        cur["story_long_ar"] = story_long_ar
    cur.update({
        "status": "blocked_quota",
        "reason": reason,
        "stage": stage,
        "blocked_at": time.time(),
        "attempts": int(cur.get("attempts") or 0) + 1,
        "stages": stages,
        "published": published or cur.get("published") or {},
    })
    d.setdefault("pairs", {})[k] = cur
    save(d)
    print(f"♻️ [RESUME] الزوج #{pid} اتسجّل كواقف عند مرحلة «{stage}» — هيكمل من نفس القصة أول ما الحصة تتجدّد.")


def mark_stage_done(pid: Any, stage: str, published: Optional[dict] = None) -> None:
    d = load()
    k = _key(pid)
    cur = (d.get("pairs") or {}).get(k)
    if cur is None:
        return
    stages = cur.setdefault("stages", {})
    stages.setdefault(stage, {})
    stages[stage]["status"] = "done"
    stages[stage]["done_at"] = time.time()
    if published:
        cur.setdefault("published", {}).update({stage: published})
    # لو كل المراحل خلصت → نشيل الزوج من قائمة الإكمال
    if all(str((stages.get(s) or {}).get("status")) == "done" for s in STAGES):
        cur["status"] = "done"
        cur["completed_at"] = time.time()
        print(f"✅ [RESUME] الزوج #{pid} اكتمل كله — مش هيبقى في قائمة الإكمال.")
    save(d)


def clear_pair(pid: Any) -> None:
    d = load()
    d.get("pairs", {}).pop(_key(pid), None)
    save(d)


def summarize() -> str:
    b = blocked_pairs()
    if not b:
        return "مفيش أزواج واقفة — كل الأزواج اللي بدأوا اكتملوا."
    lines = []
    for x in b:
        done = [s for s, v in (x.get("stages") or {}).items() if (v or {}).get("status") == "done"]
        lines.append(f"الزوج #{x['pair_id']}: وقف عند «{x.get('stage')}» | محاولات={x.get('attempts')} | خلص: {done or 'ولا مرحلة'}")
    return "\n".join(lines)
