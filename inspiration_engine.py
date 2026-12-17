# -*- coding: utf-8 -*-
"""محرك الإلهام — بيقرأ تحليل قناة الإلهام لكل زوج ويحقنه في الإنتاج.

صاحب المشروع 17-12-2026:
  1) تحليل كل فيديوهات القناة الملهمة + القناة نفسها → بصمة أسلوب.
  2) التحليل يتحط في المحرك عشان يطلع زيه دايماً.
الملفات: `inspiration_style/pair_<n>.json`
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
STYLE_DIR = HERE / "inspiration_style"


def style_file(pair_id: Any) -> Path:
    return STYLE_DIR / f"pair_{int(pair_id)}.json"


def load(pair_id: Any) -> Dict[str, Any]:
    try:
        return json.loads(style_file(pair_id).read_text(encoding="utf-8"))
    except Exception:
        return {}


def current_pair_id() -> int:
    """الزوج اللي بيتنفّذ دلوقتي (نفس المتغير اللي بيستعمله توزيع التوكنات)."""
    try:
        return int(os.environ.get("EMPIRE_PAIR_ID", "1") or "1")
    except Exception:
        return 1


def pair_of_channel(channel: Any) -> int:
    try:
        return int((channel or {}).get("pair_id") or 0)
    except (TypeError, ValueError):
        return 0


# ─── حقن في السكربت ────────────────────────────────────────────────
def story_directive(channel: Any, lang: str = "ar") -> str:
    """توجيه أسلوبي بيتتحقن في توليد القصة (العنوان/السكربت)."""
    fp = load(pair_of_channel(channel) or current_pair_id())
    if not fp:
        return ""
    ch = fp.get("channel") or {}
    name = ch.get("ar") if str(lang).lower().startswith("ar") else ch.get("en")
    themes = fp.get("recurring_themes") or []
    tf = (fp.get("title_formula") or {}).get("ar" if str(lang).lower().startswith("ar") else "en") or []
    lanes = fp.get("channel", {}).get("lane") or ""
    parts = [f"📌 قناة الإلهام المعتمدة لهذه القناة: «{name}» — التخصص: {lanes}"]
    if themes:
        parts.append("المحاور المتكررة في القناة الملهمة (استخدم منها أو اطرق منها 新): "
                     + "، ".join(themes[:8]))
    if tf:
        parts.append("قوالب العناوين الملهمة: " + " | ".join(tf[:4]))
    return "\n".join(parts)


# ─── حقن بصري ──────────────────────────────────────────────────────
def visual_terms(pair_id: Any = None) -> str:
    """بصمة بصرية بتتحقن في كل برومبت (إضاءة/ألوان/لقطات/حركة)."""
    fp = load(pair_id if pair_id is not None else current_pair_id())
    vs = (fp.get("visual_style") or {}) if fp else {}
    if not vs:
        return ""
    bits = []
    for k in ("lighting", "color", "shots", "motion"):
        v = str(vs.get(k) or "").strip()
        if v:
            bits.append(v)
    return ". ".join(bits)


def visual_negative(pair_id: Any = None) -> str:
    fp = load(pair_id if pair_id is not None else current_pair_id())
    return ", ".join((fp.get("visual_style") or {}).get("avoid") or [])


def audio_terms(pair_id: Any = None) -> str:
    fp = load(pair_id if pair_id is not None else current_pair_id())
    au = (fp.get("audio_style") or {}) if fp else {}
    return " ".join(str(au.get(k) or "") for k in ("voice", "music", "sfx")).strip()


def cta_text(channel: Any, lang: str = "ar") -> str:
    fp = load(pair_of_channel(channel) or current_pair_id())
    cta = (fp.get("cta_style") or {}) if fp else {}
    if str(lang).lower().startswith("ar"):
        return str(cta.get("ar") or "")
    return str(cta.get("en") or "")


def summary(pair_id: Any = None) -> str:
    fp = load(pair_id if pair_id is not None else current_pair_id())
    if not fp:
        return "مفيش تحليل إلهام للزوج ده."
    ch = fp.get("channel") or {}
    st = fp.get("catalog_stats") or {}
    return (f"الإلهام: {fp.get('inspiration', {}).get('youtube', '-')} | "
            f"فيديوهات متحللة: {st.get('videos_seen', '-')} | "
            f"القناة: {ch.get('ar', '')} / {ch.get('en', '')}")
