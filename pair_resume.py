# -*- coding: utf-8 -*-
"""♻️ إكمال الزوج من حيث وقف — طلب صاحب المشروع (14-12-2026).

طلب صاحب المشروع حرفيًا:
«لو الحصص خلصت ومينشرش للزوج ده خالص — بس بشرط اللي يوقف عنده يكمل منه
لما الحصص تتجدّد، عشان ميبقاش الزوج ده بس اللي مش بتنشر له»

عشان كده الزوج اللي يقف بسبب الحصة:
  1) مبيتنشرش خالص — حماية للقناة من فيديو ناقص/رمادي.
  2) بيتسجّل هنا مع **نفس القصة والمشاهد** اللي كانت هتتعمل.
  3) أول run جديد بيبدأ بيه قبل أي زوج تاني، ويكمّل المراحل الناقصة بس
     (المراحل اللي حالتها `done` مش بتتولّد من الأول تاني).

🔴 مهمة — الملف **لكل زوج لوحده**: `state/pair_resume/pair_XX.json`.
الـ 7 أزواج بتشتغل **بالتوازي** على 7 رانر مختلف، وكل رانر عنده checkout
مستقل — لو كلهم كتبوا نفس الملف هيظلّم بعض ويضيع تسجيل الأزواج
(ده اللي حصل فعلًا في run 49508374463).
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

_REPO = Path(__file__).resolve().parent
STATE = _REPO / "state"
DIR = STATE / "pair_resume"          # ← مجلد لكل زوج
LEGACY_PATH = STATE / "pair_resume.json"   # الملف القديم الموحّد (للهجرة)
VERSION = 1

STAGES = ("short_ar", "short_en", "long_ar", "long_en")


def _key(pid: Any) -> str:
    return str(pid)


def path_for(pid: Any) -> Path:
    return DIR / f"pair_{_key(pid)}.json"


# ───────────────────────── هجرة الملف القديم ─────────────────────────
def _migrate_legacy() -> None:
    """يحوّل state/pair_resume.json (القديم) إلى ملفات لكل زوج."""
    if not LEGACY_PATH.exists() or DIR.exists():
        return
    try:
        d = json.loads(LEGACY_PATH.read_text(encoding="utf-8"))
        pairs = d.get("pairs") or {}
        if not pairs:
            return
        DIR.mkdir(parents=True, exist_ok=True)
        for pid, info in pairs.items():
            path_for(pid).write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"♻️ [RESUME] تم تحويل {len(pairs)} زوج من الملف الموحّد إلى ملفات منفصلة.")
    except Exception as e:
        print(f"[!] هجرة pair_resume فشلت: {e}")


def load_pair(pid: Any) -> Optional[Dict[str, Any]]:
    p = path_for(pid)
    if not p.exists():
        return None
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(d, dict):
            d.setdefault("stages", {})
            return d
    except Exception as e:
        print(f"[!] pair_resume load ({pid}) notice: {e}")
    return None


def save_pair(pid: Any, info: Dict[str, Any]) -> None:
    try:
        DIR.mkdir(parents=True, exist_ok=True)
        info["updated"] = time.time()
        path_for(pid).write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as e:
        print(f"[!] pair_resume save ({pid}) notice: {e}")


def _blank(pid: Any) -> Dict[str, Any]:
    return {"version": VERSION, "pair_id": pid, "status": "running", "reason": "",
            "stage": "", "attempts": 0, "stages": {}, "published": {}, "updated": time.time()}


def blocked_pairs() -> List[Dict[str, Any]]:
    """الأزواج الواقفة وكل بيانات الإكمال بتاعتها، مرتبة بالأقدم وقوفًا."""
    _migrate_legacy()
    out = []
    if not DIR.exists():
        return out
    for f in sorted(DIR.glob("pair_*.json")):
        try:
            info = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(info, dict):
            continue
        if str(info.get("status") or "") == "blocked_quota":
            pid = f.stem.replace("pair_", "")
            out.append({"pair_id": int(pid) if pid.isdigit() else pid, **info})
    out.sort(key=lambda x: float(x.get("blocked_at") or 0.0))
    return out


def block_pair(pid: Any, stage: str, story_short_ar: Optional[dict],
               story_long_ar: Optional[dict], reason: str,
               done: Optional[List[str]] = None, published: Optional[dict] = None,
               done_now: Optional[List[str]] = None) -> None:
    """يسجّل الزوج كواقف عند مرحلة مع حفظ القصة عشان يكمل منها."""
    cur = load_pair(pid) or _blank(pid)
    stages = cur.get("stages") or {}
    for s in STAGES:
        stages.setdefault(s, {"status": "pending"})
    for s in (done or []) + list(done_now or []):
        if s in stages:
            stages[s]["status"] = "done"
            stages[s]["done_at"] = time.time()
    stages[stage] = {"status": "blocked", "reason": reason, "at": time.time()}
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
    save_pair(pid, cur)
    print(f"♻️ [RESUME] الزوج #{pid} اتسجّل كواقف عند مرحلة «{stage}» — هيكمل من نفس القصة أول ما الحصة تتجدّد.")


def mark_stage_done(pid: Any, stage: str, published: Optional[dict] = None) -> None:
    """يسجّل مرحلة كمنجزة — ويعمل الملف لو مش موجود."""
    cur = load_pair(pid) or _blank(pid)
    stages = cur.setdefault("stages", {})
    stages.setdefault(stage, {})
    stages[stage]["status"] = "done"
    stages[stage]["done_at"] = time.time()
    if published:
        cur.setdefault("published", {}).update({stage: published})
    if all(str((stages.get(s) or {}).get("status")) == "done" for s in STAGES):
        cur["status"] = "done"
        cur["completed_at"] = time.time()
        print(f"✅ [RESUME] الزوج #{pid} اكتمل كله — مش هيبقى في قائمة الإكمال.")
    save_pair(pid, cur)


def clear_pair(pid: Any) -> None:
    try:
        path_for(pid).unlink(missing_ok=True)
    except Exception:
        pass


def summarize() -> str:
    b = blocked_pairs()
    if not b:
        return "مفيش أزواج واقفة — كل الأزواج اللي بدأوا اكتملوا."
    lines = []
    for x in b:
        done = [s for s, v in (x.get("stages") or {}).items() if (v or {}).get("status") == "done"]
        lines.append(f"الزوج #{x['pair_id']}: وقف عند «{x.get('stage')}» | محاولات={x.get('attempts')} | خلص: {done or 'ولا مرحلة'}")
    return "\n".join(lines)
