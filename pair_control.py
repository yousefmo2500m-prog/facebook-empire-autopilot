# -*- coding: utf-8 -*-
"""مفتاح تشغيل/إيقاف الأزواج (صاحب المشروع 15-12-2026: إلغاء الزوج الأول).

الملف: `state/disabled_pairs.json` — قائمة أرقام الأزواج الملغاة.
الزوج الملغى **مبيتنتجش خالص ومبيتنشرش خالص** — لكن قنواته نفسها تبقى موجودة
كما هي في المنيفست (قابل للرجوع في أي وقت بحذف رقمه من الملف).
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Set

STATE_DIR = Path(__file__).resolve().parent / "state"
DISABLED_FILE = STATE_DIR / "disabled_pairs.json"


def _read() -> Dict[str, Any]:
    try:
        if DISABLED_FILE.exists():
            d = json.loads(DISABLED_FILE.read_text(encoding="utf-8"))
            if isinstance(d, dict):
                return d
    except Exception:
        pass
    return {"pairs": []}


def disabled_pairs() -> Set[int]:
    out: Set[int] = set()
    try:
        for v in (_read().get("pairs") or []):
            out.add(int(v))
    except (TypeError, ValueError):
        pass
    # احتياطي: متغيّر بيئة مباشر (EQ_DISABLED_PAIRS=1,2)
    import os
    for v in str(os.environ.get("EQ_DISABLED_PAIRS", "") or "").replace(";", ",").split(","):
        v = v.strip()
        if v.isdigit():
            out.add(int(v))
    return out


def is_disabled(pair_id: Any) -> bool:
    try:
        return int(pair_id) in disabled_pairs()
    except (TypeError, ValueError):
        return False


def set_disabled(pairs: List[Any]) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    vals = sorted({int(p) for p in pairs if str(p).strip().lstrip("-").isdigit()})
    DISABLED_FILE.write_text(
        json.dumps({"pairs": vals, "note": "الأزواج الملغاة — مفيش إنتاج ولا نشر"},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def enable(pair_ids: List[Any]) -> None:
    cur = disabled_pairs()
    for p in pair_ids:
        try:
            cur.discard(int(p))
        except (TypeError, ValueError):
            pass
    set_disabled(sorted(cur))


def summary() -> str:
    d = disabled_pairs()
    if not d:
        return "مفيش أزواج ملغاة — كل الأزواج شغّالة."
    return "الأزواج الملغاة (مفيش إنتاج ولا نشر فيها): " + ", ".join(f"#{p:02d}" for p in sorted(d))
