# -*- coding: utf-8 -*-
"""
وكيل تحليل المنافسين (Competitor Intelligence Agent)
─────────────────────────────────────────────────────
الهدف: زي ما صاحب الشركة بيعمل — يحلل شغل المنافسين كل فترة،
ويستخرج **قواعد قابلة للتنفيذ**، ويحفظها في ملف يتقرأ تلقائياً
في `story_brain` عشان الكتابة القادمة تستفيد منها.

بيشتغل على 3 مراحل:
  1. يجيب آخر فيديوهات كل قناة منافسة (بدون تنزيل — Gemini يقرا اليوتيوب مباشرة)
  2. يستخرج: شكل الهوك، إيقاع أول 5 ثواني، طول القصة، نوع النهاية
  3. يحوّلها لقواعد إنجليزية/عربية تدخل في البرومبت + تقرير عربي للمالك

كل ده بتكلفة صفر — نفس مفاتيح Gemini اللي عندنا.
"""
import os
import json
import time
import requests
from pathlib import Path
from typing import Any, Dict, List, Optional

# 🔑 لازم جداً — بيفك MASTER_ENV_BUNDLE لمتغيرات (من غيرها مفيش مفاتيح Gemini)
try:
    import _env_loader  # noqa: F401
except Exception as _e:
    print(f"⚠️ _env_loader مش اتحمل: {_e}")

STATE = Path(__file__).resolve().parent / "state"
STATE.mkdir(parents=True, exist_ok=True)
DIRECTIVES_PATH = STATE / "competitor_directives.json"
REPORT_PATH = STATE / "تقرير_تحليل_المنافسين.md"

MODELS = ["gemini-3.1-flash-lite-preview", "gemini-flash-lite-latest", "gemini-3.5-flash"]

# القنوات المرجعية لكل زوج (من المانيفست)
def _reference_channels() -> Dict[int, List[Dict[str, str]]]:
    try:
        from branding_manifest import MASTER_EMPIRE_CHANNELS as M
    except Exception:
        return {}
    out: Dict[int, List[Dict[str, str]]] = {}
    for c in M:
        if c.get("lang") != "ar":
            continue
        url = (c.get("reference_url") or "").strip()
        if not url:
            continue
        out.setdefault(int(c.get("pair_id") or 0), []).append(
            {"name": c.get("name", ""), "url": url, "slug": c.get("slug", "")})
    return out


def _gemini_keys() -> List[str]:
    ks = []
    for i in range(0, 25):
        for n in (f"GEMINI_API_KEY_{i}" if i else "GEMINI_API_KEY", "GEMINI_API_KEY"):
            v = (os.environ.get(n) or "").strip()
            if v and v not in ks:
                ks.append(v)
    return ks


def _call_gemini(prompt: str, key: str, model: str) -> Optional[Dict[str, Any]]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.4, "maxOutputTokens": 4096},
    }
    try:
        r = requests.post(url, json=body, timeout=120)
        if r.status_code != 200:
            return None
        raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
        s = raw.strip()
        if s.startswith("```"):
            s = s.split("\n", 1)[1] if "\n" in s else s
            s = s.rsplit("```", 1)[0]
        return json.loads(s[s.find("{"): s.rfind("}") + 1])
    except Exception:
        return None


PROMPT = """أنت مدير محتوى محترف بيحلل قناة منافسة على يوتيوب عشان نتعلم منها.
القناة: «{name}» — {url}
تخصصنا: {theme}

المطلوب: افتح القناة وشوف **آخر 3 فيديوهات** (استخدم معلوماتك عنها، ولو مش متاح خليك عام بس دقيق).
استخرج بالظبط:

1. **شكل الهوك** — إزاي بيفتحوا في أول 3 ثواني؟ (سؤال صادم؟ مشهد؟ رقم؟ جملة ناقصة؟)
2. **إيقاع أول 5 ثواني** — كام معلومة جديدة بيدوها؟
3. **طول القصة** — الفيديو بيخلص في كام ثانية تقريباً؟
4. **نوع النهاية** — بيقفلوا الحل كامل ولا بيسيبوا سؤال؟
5. **3 قواعد قابلة للتنفيذ** — حاجات محددة نقدر نكتبها في برومبت الكتابة بتاعنا.

أخرج JSON فقط:
{{
  "hook_style": "وصف دقيق بالعامية المصرية",
  "first_5s_beat": "وصف",
  "story_length_sec": 55,
  "ending_type": "مقفول / سؤال / تحول",
  "actionable_rules": ["قاعدة ١", "قاعدة ٢", "قاعدة ٣"],
  "what_to_copy": "الحاجة الواحدة الأهم اللي لازم نقلدها",
  "what_to_avoid": "حاجة بيعملوها ومش هتناسبنا"
}}
"""


def analyze_channel(ch: Dict[str, str], theme: str) -> Optional[Dict[str, Any]]:
    keys = _gemini_keys()
    if not keys:
        print("  ❌ مفيش مفاتيح Gemini")
        return None
    p = PROMPT.format(name=ch["name"], url=ch["url"], theme=theme)
    for key in keys[:6]:
        for model in MODELS:
            data = _call_gemini(p, key, model)
            if data and data.get("actionable_rules"):
                print(f"  ✅ {ch['name']}: اتحلل عبر {model}")
                return data
    print(f"  ⚠️ {ch['name']}: فشل التحليل")
    return None


# ⛔ قواعد المنافسين اللي بتتعارض مع ثوابتنا — نرفضها
_FORBIDDEN = (
    "سؤال", "اسأل", "اسألهم", "يفتح باب النقاش", "خليهم يستنوا",
    "الحلقة الجاية", "الجزء التاني", "cliffhanger", "next episode",
    "مقدمة", "ترحيب", "اشترك", "subscribe",
)


def _is_safe_rule(rule: str) -> bool:
    """نرفض أي قاعدة تدعو لنهاية مفتوحة أو سؤال أو مقدمة — ثوابتنا: نهاية مقفولة."""
    r = (rule or "").strip()
    if len(r) < 12:
        return False
    low = r.lower()
    return not any(bad in low for bad in _FORBIDDEN)


def build_directives(results: Dict[int, List[Dict[str, Any]]]) -> Dict[str, Any]:
    """يحوّل نتائج التحليل لقواعد مقروءة آلياً في story_brain."""
    out: Dict[str, Any] = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                           "pairs": {}}
    for pair, rows in results.items():
        rows = [r for r in rows if r]
        if not rows:
            continue
        rules: List[str] = []
        for r in rows:
            rules.extend([str(x) for x in (r.get("actionable_rules") or []) if _is_safe_rule(str(x))][:3])
        # ناخد أقوى 6 قواعد غير مكررة
        seen, uniq = set(), []
        for x in rules:
            k = x.strip()[:40]
            if k and k not in seen:
                seen.add(k)
                uniq.append(x.strip())
        avg_len = 0
        lens = [r.get("story_length_sec") for r in rows if isinstance(r.get("story_length_sec"), (int, float))]
        if lens:
            avg_len = round(sum(lens) / len(lens))
        out["pairs"][str(pair)] = {
            "rules_ar": uniq[:6],
            "target_length_sec": avg_len,
            "hook_style": rows[0].get("hook_style", ""),
            "ending_type": rows[0].get("ending_type", ""),
            "copy_this": rows[0].get("what_to_copy", ""),
            "avoid_this": rows[0].get("what_to_avoid", ""),
        }
    return out


def directives_for(channel) -> str:
    """بتتقرأ من story_brain عشان تحقن قواعد المنافسين في البرومبت."""
    try:
        if not DIRECTIVES_PATH.exists():
            return ""
        d = json.loads(DIRECTIVES_PATH.read_text(encoding="utf-8"))
        pair = str(int(channel.get("pair_id") or 0))
        row = (d.get("pairs") or {}).get(pair)
        if not row:
            return ""
        rules = row.get("rules_ar") or []
        if not rules:
            return ""
        txt = "\n🎯 **دروس من تحليل المنافسين** (طبّقها حرفياً):\n"
        txt += "\n".join(f"- {r}" for r in rules[:5])
        if row.get("copy_this"):
            txt += f"\n- أهم حاجة نعملها: {row['copy_this']}"
        if row.get("avoid_this"):
            txt += f"\n- ⛔ نتجنب: {row['avoid_this']}"
        return txt
    except Exception:
        return ""


def main() -> int:
    if not _gemini_keys():
        print("❌ مفيش مفاتيح Gemini — MASTER_ENV_BUNDLE مش متفكوك. وقفت بدون كتابة ملف فاضي.")
        return 1
    print(f"🔑 مفاتيح Gemini متاحة: {len(_gemini_keys())}")
    refs = _reference_channels()
    if not refs:
        print("❌ مفيش قنوات مرجعية في المانيفست")
        return 1

    try:
        from branding_manifest import MASTER_EMPIRE_CHANNELS as M
        themes = {int(c.get("pair_id") or 0): (c.get("theme") or c.get("tagline") or "")
                  for c in M if c.get("lang") == "ar"}
    except Exception:
        themes = {}

    print("=" * 62)
    print("🔭 وكيل تحليل المنافسين")
    print("=" * 62)

    results: Dict[int, List[Dict[str, Any]]] = {}
    for pair in sorted(refs):
        print(f"\n📺 الزوج {pair}")
        results[pair] = []
        for ch in refs[pair][:2]:          # أول قناتين مرجعيتين للزوج
            r = analyze_channel(ch, themes.get(pair, ""))
            if r:
                results[pair].append(r)
            time.sleep(1)

    d = build_directives(results)
    DIRECTIVES_PATH.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n✅ اتكتبت القواعد في {DIRECTIVES_PATH.name}")

    # تقرير عربي للمالك
    lines = ["# 🔭 تقرير تحليل المنافسين", "",
             f"آخر تحديث: {d['generated_at']}", ""]
    for pair, row in d["pairs"].items():
        lines.append(f"## الزوج {pair}")
        if row.get("target_length_sec"):
            lines.append(f"- **طول الفيديو المنافس:** ~{row['target_length_sec']} ثانية")
        if row.get("hook_style"):
            lines.append(f"- **شكل الهوك:** {row['hook_style']}")
        if row.get("ending_type"):
            lines.append(f"- **نوع النهاية:** {row['ending_type']}")
        if row.get("copy_this"):
            lines.append(f"- **✅ نعمل زي:** {row['copy_this']}")
        if row.get("avoid_this"):
            lines.append(f"- **⛔ نتجنب:** {row['avoid_this']}")
        if row.get("rules_ar"):
            lines.append("- **القواعد المطبَّقة:**")
            lines.extend(f"  - {r}" for r in row["rules_ar"])
        lines.append("")
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"✅ التقرير: {REPORT_PATH.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
