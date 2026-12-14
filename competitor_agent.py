# -*- coding: utf-8 -*-
"""
وكيل تحليل المنافسين — نسخة حقيقية (RSS، صفر تكلفة، بدون مفاتيح)
──────────────────────────────────────────────────────────────────
بيقرا آخر فيديوهات القنوات المنافسة من YouTube RSS (بيانات حقيقية:
العنوان + تاريخ النشر + عدد المشاهدات)، ويستخرج:
  • إيقاع النشر (كام فيديو في الأسبوع)
  • أقوى العناوين (بالنسبة لمتوسط القناة نفسها — مش حجمها)
  • أنواع الافتتاحيات اللي بتنجح
  • طول العنوان الأمثل
ويحوّلها لقواعد تدخل في برومبت الكتابة تلقائياً.

بيتقرا في story_brain عبر directives_for().
"""
import json, re, statistics, time, sys
from pathlib import Path

try:
    import requests
except Exception:
    requests = None

import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
STATE = HERE / "state"
STATE.mkdir(parents=True, exist_ok=True)
OUT = STATE / "competitor_directives.json"
REPORT = STATE / "تقرير-تحليل-المنافسين.md"

NS = {"a": "http://www.w3.org/2005/Atom",
      "m": "http://search.yahoo.com/mrss/",
      "yt": "http://www.youtube.com/xml/schemas/2015"}

# قنوات المنافسة الحقيقية لكل زوج — تم التحقق من وجودها وبياناتها فعلاً
# ⚠️ ممنوع نستخدم قنواتنا أنفسها (دفتر راوي / الدليل الأخير) كمنافس
OUR_CHANNEL_IDS = {"UCqvfe94d1DRzi-sUJ8hw-CA", "UCDfm3uIqu4I2l73tzcEGOfg",
                   "UCEWuB_e71JFYPVXzWbvZfVw", "UCHTZVuCmJOPGzGBGV9Jlx_g"}

COMPETITORS = {
    1: ["@d.m007"],              # عاطف إبراهيم — أساطير وكنوز (وسيط ~5k)
    2: ["@mohyabozaid"],         # قصص محى أبوزيد — قصص شعبية/جنى (وسيط ~18k)
    3: ["@tarikh_arabi"],        # خفايا التاريخ — تاريخ
    4: ["@elqadiya", "@SamerStories"],   # ملف القضية — ألغاز تحقيق
    5: ["@alam_alghomoud"],      # عالم الغموض — علوم/فضاء/كوارث
    6: ["@SamerStories", "@elhekayat"],  # قصص واقعية وسرد
    7: ["@elqadiya"],            # ملف القضية — جرائم حقيقية (أقرب نوع)
}

HOOK_RX = {
    "سؤال":        r"(هل|ليه|إزاي|مين|إيه|كام|فين|امتى|كيف|لماذا)\b.*[؟?]",
    "رقم/تعداد":   r"(\d+|٣ قصص|3 قصص|قصتين|حلقة)",
    "نفي/تصحيح":   r"^(مش|مفيش|محدش|لم يصل|لن)",
    "خطر/خسارة":   r"(اختطف|مات|قتل|اختف|سرق|ضاع|كسر|انتهى|حير|مرعب|خطير|لعنة)",
    "كشف/سر":      r"(سر|أسرار|كنز|كنوز|مفقود|مفقودة|مخفي|مخفية|الحقيقة)",
    "تشويق مباشر": r"(فجأة|بعدها|وقتها|لما|بسبب)",
}


def resolve_channel_id(handle: str):
    if requests is None:
        return None
    url = f"https://www.youtube.com/{handle}" if handle.startswith("@") else handle
    try:
        r = requests.get(url, timeout=25, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return None
        m = re.search(r'"(?:channelId|externalId)":"(UC[\w-]{22})"', r.text)
        return m.group(1) if m else None
    except Exception:
        return None


def fetch_feed(cid: str):
    if requests is None:
        return None, []
    try:
        r = requests.get(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}",
                         timeout=25, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return None, []
        root = ET.fromstring(r.text)
        name = (root.find("a:title", NS).text or "").strip()
        rows = []
        for e in root.findall("a:entry", NS):
            st = e.find("m:group/m:community/m:statistics", NS)
            views = st.get("views") if st is not None else "0"
            try:
                views = int(views)
            except Exception:
                views = 0
            rows.append({
                "title": (e.find("a:title", NS).text or "").strip(),
                "published": (e.find("a:published", NS).text or "")[:10],
                "views": views,
                "rating": 0,
            })
        return name, rows
    except Exception:
        return None, []


def classify(title: str):
    for name, rx in HOOK_RX.items():
        if re.search(rx, title):
            return name
    return "غير مصنّف"


def analyze_pair(pair: int, handles):
    out = {"channels": [], "videos": []}
    for h in handles[:2]:
        cid = resolve_channel_id(h)
        if not cid:
            print(f"   ⚠️ {h}: معرفتش ألاقي القناة")
            continue
        if cid in OUR_CHANNEL_IDS:
            print(f"   ⛔ {h}: دي قناتنا — مستبعدة")
            continue
        name, rows = fetch_feed(cid)
        if not rows:
            print(f"   ⚠️ {h}: الفيد RSS فاضي")
            continue
        views = [r["views"] for r in rows]
        med = statistics.median(views)
        for r in rows:
            r["multiple"] = round(r["views"] / med, 2) if med else 0
            r["hook"] = classify(r["title"])
        dates = sorted([r["published"] for r in rows if r["published"]], reverse=True)
        cadence = 0.0
        if len(dates) >= 2:
            try:
                from datetime import date
                d0 = date.fromisoformat(dates[0]); d1 = date.fromisoformat(dates[-1])
                span = (d0 - d1).days
                # لو الفترة أقل من أسبوع، الإيقاع مش قابل للقياس بدقة
                cadence = round(len(dates) / (span / 7.0), 1) if span >= 7 else 0.0
            except Exception:
                pass
        print(f"   ✅ {name}: {len(rows)} فيديو | وسيط {int(med)} مشاهدة | ~{cadence}/أسبوع")
        out["channels"].append({"handle": h, "name": name, "median_views": int(med),
                                "videos_per_week": cadence})
        out["videos"].extend(rows)
    return out


def build_directives(results):
    d = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "pairs": {}}
    for pair, data in results.items():
        vids = data.get("videos") or []
        if not vids:
            continue
        med = statistics.median([v["views"] for v in vids]) or 1
        top = sorted(vids, key=lambda v: -v["multiple"])[:5]
        by_hook = {}
        for v in vids:
            by_hook.setdefault(v["hook"], []).append(v["multiple"])
        # «غير مصنّف» مش قاعدة — بنستبعدها من التوصيات
        hook_rank = sorted(((h, round(statistics.median(m), 2), len(m)) for h, m in by_hook.items()),
                           key=lambda x: -x[1])
        hook_rank_c = [r for r in hook_rank if r[0] != "غير مصنّف"] or hook_rank
        title_len = statistics.median([len(v["title"]) for v in top])
        ch = data.get("channels") or [{}]
        d["pairs"][str(pair)] = {
            "channels": ch,
            "best_hook": hook_rank_c[0][0] if hook_rank_c else "",
            "hook_ranking": [{"hook": h, "multiple": m, "n": n} for h, m, n in hook_rank],
            "top_titles": [{"title": v["title"], "multiple": v["multiple"],
                            "hook": v["hook"], "views": v["views"]} for v in top],
            "ideal_title_len": int(title_len),
            "competitor_cadence_per_week": ch[0].get("videos_per_week", 0) if ch else 0,
            "rules_ar": [],
        }
        rules = d["pairs"][str(pair)]["rules_ar"]
        if hook_rank_c and hook_rank_c[0][1] >= 1.05:
            best = hook_rank_c[0]
            rules.append(f"أنجح افتتاحية عند المنافس: «{best[0]}» ({best[1]}× متوسطه) — ابدأ بها.")
        elif hook_rank_c:
            rules.append("كل أنواع افتتاحيتهم متقاربة — يعني الهوك مش سرّهم، النجاح في جسم القصة نفسها.")
        if hook_rank_c:
            weak = [r for r in hook_rank_c if r[1] < 0.9]
            if weak:
                rules.append(f"افتتاحيات ضعيفة عندهم: {'، '.join(w[0] for w in weak[:2])} — أقل من المتوسط.")
        if top:
            t = top[0]
            rules.append(f"عنوانهم الأقوى ({t['multiple']}×): «{t['title'][:60]}» — نفس التركيبة: "
                         f"{t['hook']} + تفاصيل حسية.")
        if title_len:
            rules.append(f"طول العنوان الأمثل ~{int(title_len)} حرف.")
        if ch and ch[0].get("videos_per_week"):
            rules.append(f"إيقاع المنافس ~{ch[0]['videos_per_week']} فيديو/أسبوع — لازم نغطي عليهم بالجودة مش الكمية.")
    return d


def directives_for(channel) -> str:
    """تُحقن في برومبت الكتابة."""
    try:
        if not OUT.exists():
            return ""
        d = json.loads(OUT.read_text(encoding="utf-8"))
        pair = str(int(channel.get("pair_id") or 0))
        row = (d.get("pairs") or {}).get(pair)
        if not row:
            return ""
        rules = row.get("rules_ar") or []
        if not rules:
            return ""
        txt = "\n🎯 **قواعد مستخرجة من تحليل منافسين حقيقي** (طبّقها):\n"
        txt += "\n".join(f"- {r}" for r in rules[:5])
        tops = row.get("top_titles") or []
        if tops:
            txt += f"\n- مثال ناجح عندهم لاحظه: «{tops[0]['title'][:55]}» — لكن **ممنوع** نسخ العنوان أو القصة."
        return txt
    except Exception:
        return ""


def main() -> int:
    print("=" * 62)
    print("🔭 تحليل المنافسين — بيانات يوتيوب حقيقية (RSS)")
    print("=" * 62)
    results = {}
    for pair in sorted(COMPETITORS):
        print(f"\n📺 الزوج {pair}")
        results[pair] = analyze_pair(pair, COMPETITORS[pair])

    d = build_directives(results)
    OUT.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")

    L = ["# 🔭 تقرير تحليل المنافسين (بيانات حقيقية)", "",
         f"آخر تحديث: {d['generated_at']}", "",
         "> المصدر: YouTube RSS — عناوين وتواريخ ومشاهدات فعلية. صفر تكلفة."]
    for pair, row in d["pairs"].items():
        L += ["", f"## الزوج {pair}"]
        for c in row.get("channels") or []:
            L.append(f"- **{c['name']}** ({c['handle']}): وسيط {c['median_views']} مشاهدة | "
                     f"~{c['videos_per_week']} فيديو/أسبوع")
        if row.get("top_titles"):
            L.append("- **أقوى عناوينهم (نسبة لمتوسطهم):**")
            for t in row["top_titles"][:4]:
                L.append(f"  - {t['multiple']}× ({t['views']} مشاهدة) — {t['title']}  _[{t['hook']}]_")
        if row.get("hook_ranking"):
            L.append("- **ترتيب الافتتاحيات:** " +
                     " · ".join(f"{h['hook']} {h['multiple']}×" for h in row["hook_ranking"]))
        if row.get("rules_ar"):
            L.append("- **القواعد المطبَّقة على كتابتنا:**")
            L.extend(f"  - {r}" for r in row["rules_ar"])
    REPORT.write_text("\n".join(L), encoding="utf-8")
    print(f"\n✅ {OUT.name}\n✅ {REPORT.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
