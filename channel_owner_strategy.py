# -*- coding: utf-8 -*-
"""
استقلالية صاحب الشركة لكل قناة (Per-Channel Owner Strategy)
─────────────────────────────────────────────────────────────
كل قناة من الـ14 عندها ملف استراتيجية خاص بيها. صاحبها بيغيّره
بناءً على بيانات حقيقية (تحليل المنافس + أداء قناته هي نفسها)،
مش إعدادات موحدة للكل.

الملف: state/channel_strategy/<slug>.json
{
  "hook_preference": ["كشف/سر","خطر/خسارة"],
  "title_len_target": 60,
  "scenes_target": 8,
  "owner_notes_ar": "...",
  "auto_tuned_at": "..."
}

بيتقرا في story_brain عبر strategy_block(channel).
"""
import json, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = HERE / "state"
SDIR = STATE / "channel_strategy"
SDIR.mkdir(parents=True, exist_ok=True)
COMP = STATE / "competitor_directives.json"

DEFAULTS = {
    "hook_preference": [],
    "title_len_target": 62,
    "scenes_target": 8,
    "pace": "سريع — معلومة جديدة كل 4 ثواني",
    "owner_notes_ar": "",
    "auto_tuned_at": "",
}

# قواعد عامة ثابتة (من هيئة المحتوى) — مش قابلة للتغيير من صاحب القناة
LOCKED_RULES_AR = [
    "النهاية مقفولة تماماً — ممنوع cliffhanger أو وعد بحلقة قادمة.",
    "ممنوع مقدمة ترحيبية أو تعريف بالقناة — ادخل في الحدث فوراً.",
    "الالتزام الصارم بمساحة القناة (lane) — لا تخرج عنها لجذب مشاهدات.",
]


def _path(slug: str) -> Path:
    return SDIR / f"{slug}.json"


def load(slug: str) -> dict:
    p = _path(slug)
    if p.exists():
        try:
            return {**DEFAULTS, **json.loads(p.read_text(encoding="utf-8"))}
        except Exception:
            pass
    return dict(DEFAULTS)


def save(slug: str, data: dict) -> None:
    _path(slug).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def auto_tune(slug: str, pair_id: int, our_stats: dict = None) -> dict:
    """
    يحدّث استراتيجية القناة من بيانات المنافس + أداء القناة نفسها.
    our_stats: {"winning_hook": str, "median_views": int, "n": int} أو None
    """
    s = load(slug)

    # 1) من تحليل المنافس
    try:
        if COMP.exists():
            d = json.loads(COMP.read_text(encoding="utf-8"))
            row = (d.get("pairs") or {}).get(str(pair_id)) or {}
            if row.get("best_hook"):
                s["hook_preference"] = [row["best_hook"]] + [
                    h["hook"] for h in (row.get("hook_ranking") or [])
                    if h["hook"] not in (row["best_hook"], "غير مصنّف")][:2]
            if row.get("ideal_title_len"):
                s["title_len_target"] = int(row["ideal_title_len"])
    except Exception:
        pass

    # 2) من أداء قناتنا هي — لو عنا بيانات كافية، رأينا أهم من رأي المنافس
    if our_stats and our_stats.get("n", 0) >= 4:
        wh = our_stats.get("winning_hook")
        if wh and wh != "غير مصنّف":
            # نرفع اللي بينجح عندنا لفوق القائمة (تجربتنا أهم)
            prefs = [wh] + [h for h in s.get("hook_preference", []) if h != wh]
            s["hook_preference"] = prefs[:3]
            s["owner_notes_ar"] = f"قناتنا نجحت مع «{wh}» — بنقدّمه على رأي المنافس."

    s["auto_tuned_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    save(slug, s)
    return s


def strategy_block(channel) -> str:
    """بلوك جاهز يتحقن في برومبت الكتابة."""
    slug = channel.get("slug") or channel.get("channel_slug") or ""
    if not slug:
        return ""
    s = load(slug)
    if not s.get("hook_preference"):
        return ""
    lines = ["\n🏢 **استراتيجية قناتك (صاحب الشركة حدّدها من بيانات حقيقية):**",
             f"- نوع الافتتاحية المفضّل: {' ثم '.join(s['hook_preference'][:3])}"]
    if s.get("title_len_target"):
        lines.append(f"- طول العنوان المستهدف: ~{s['title_len_target']} حرف")
    if s.get("pace"):
        lines.append(f"- الإيقاع: {s['pace']}")
    if s.get("owner_notes_ar"):
        lines.append(f"- ملاحظة المالك: {s['owner_notes_ar']}")
    lines.append("\n⛔ **قواعد ثابتة لا تُخترق:**")
    lines += [f"- {r}" for r in LOCKED_RULES_AR]
    return "\n".join(lines)


def tune_all(pair_ids=None) -> int:
    """يشغّل التحديث لكل القنوات العربية."""
    try:
        from branding_manifest import MASTER_EMPIRE_CHANNELS as M
    except Exception:
        return 0
    n = 0
    for c in M:
        slug = c.get("slug") or ""
        if not slug:
            continue
        pid = int(c.get("pair_id") or 0)
        if pair_ids and pid not in pair_ids:
            continue
        auto_tune(slug, pid)
        n += 1
    return n


if __name__ == "__main__":
    n = tune_all()
    print(f"✅ اتحدّثت استراتيجية {n} قناة")
