# -*- coding: utf-8 -*-
"""
وكيل التعلّم الحقيقي (Performance Learner)
──────────────────────────────────────────
بدل تخمين شغل المنافسين — بيتعلم من **أرقامنا الحقيقية**:
بيقيس أداء كل فيديو نشرناه على يوتيوب، ويطلّع مين اللي نجح
وفوق المتوسط بتاع قناته، ويحوّل ده لقواعد كتابة الجلسة الجاية.

المبدأ: الفيديو اللي جاب 3× متوسط قناته = فكرة ناجحة، مش قناة كبيرة.
"""
import os, json, re, time, statistics, requests
from pathlib import Path

try:
    import _env_loader  # يوسّع MASTER_ENV_BUNDLE
except Exception:
    pass

STATE = Path(__file__).resolve().parent / "state"
STATE.mkdir(parents=True, exist_ok=True)
OUT = STATE / "learned_patterns.json"
REPORT = STATE / "تقرير-التعلم-من-الأرقام.md"

CHANNELS = [
    (6, "ar", "دفتر راوي", "YOUTUBE_REFRESH_TOKEN_1"),
    (7, "ar", "الدليل الأخير", "YOUTUBE_REFRESH_TOKEN_2"),
    (6, "en", "Velvet Tales", "YOUTUBE_REFRESH_TOKEN_3"),
    (7, "en", "Mindlock", "YOUTUBE_REFRESH_TOKEN_4"),
]

def _refresh(rt, cid, csec):
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": cid, "client_secret": csec,
        "refresh_token": rt, "grant_type": "refresh_token"}, timeout=30)
    return r.json().get("access_token") if r.status_code == 200 else None

def fetch_videos(at, max_n=50):
    """آخر فيديوهات القناة + مشاهدات/لايكات/كومنتات."""
    out, page = [], None
    while len(out) < max_n:
        p = {"part": "snippet,statistics", "mine": "true",
             "maxResults": min(50, max_n - len(out)), "order": "date"}
        if page: p["pageToken"] = page
        r = requests.get("https://www.googleapis.com/youtube/v3/search", params=p,
                         headers={"Authorization": f"Bearer {at}"}, timeout=30)
        if r.status_code != 200: break
        j = r.json()
        ids = [i["id"]["videoId"] for i in j.get("items", []) if i.get("id", {}).get("videoId")]
        if not ids: break
        r2 = requests.get("https://www.googleapis.com/youtube/v3/videos",
                          params={"part": "snippet,statistics,contentDetails", "id": ",".join(ids)},
                          headers={"Authorization": f"Bearer {at}"}, timeout=30)
        if r2.status_code == 200:
            for it in r2.json().get("items", []):
                st = it.get("statistics", {})
                out.append({
                    "id": it["id"],
                    "title": it.get("snippet", {}).get("title", ""),
                    "published": it.get("snippet", {}).get("publishedAt", ""),
                    "views": int(st.get("viewCount", 0) or 0),
                    "likes": int(st.get("likeCount", 0) or 0),
                    "comments": int(st.get("commentCount", 0) or 0),
                    "duration": it.get("contentDetails", {}).get("duration", ""),
                })
        page = j.get("nextPageToken")
        if not page: break
    return out


HOOK_MARKERS = {
    "سؤال مباشر": r"^(ليه|إزاي|مين|إيه|هل|كام|فين|امتى)\b|[؟?]\s*$",
    "جملة صادمة": r"^(لما|لأن|بسبب|وقتها|فجأة|في يوم)",
    "رقم/مدة": r"\d+",
    "نفي/تصحيح": r"^(مش|مفيش|ماكانش|محدش)",
    "خسارة/خطر": r"(مات|قتل|ضاع|سرق|اختف|كسر|انتهى|خسر)",
}

def classify(title):
    for name, rx in HOOK_MARKERS.items():
        if re.search(rx, title):
            return name
    return "غير مصنّف"

def main():
    cid = os.environ.get("YOUTUBE_CLIENT_ID", "")
    csec = os.environ.get("YOUTUBE_CLIENT_SECRET", "")
    if not (cid and csec):
        print("⚠️ مفيش YOUTUBE_CLIENT_ID/SECRET — تخطي (مش خطأ، المفاتيح بتتقرا من MASTER_ENV_BUNDLE)")
        return 0

    print("=" * 62); print("🧠 وكيل التعلّم من الأرقام الحقيقية"); print("=" * 62)

    all_rows, per_channel = [], {}
    for pair, lang, name, key in CHANNELS:
        rt = os.environ.get(key, "").strip()
        if not rt:
            print(f"⚠️ {name}: مفيش توكن ({key})"); continue
        at = _refresh(rt, cid, csec)
        if not at:
            print(f"❌ {name}: فشل refresh"); continue
        vids = fetch_videos(at)
        if not vids:
            print(f"⚠️ {name}: مفيش فيديوهات"); continue
        views = [v["views"] for v in vids]
        med = statistics.median(views)
        print(f"\n📺 {name} ({lang}) — {len(vids)} فيديو | متوسط {int(med)} مشاهدة")
        for v in vids:
            v["multiple"] = round(v["views"] / med, 2) if med else 0
            v["hook_type"] = classify(v["title"])
            v["channel"], v["pair"], v["lang"] = name, pair, lang
        vids.sort(key=lambda v: -v["multiple"])
        for v in vids[:3]:
            print(f"   {v['multiple']:5.2f}× {v['views']:>7} — {v['title'][:58]}  [{v['hook_type']}]")
        per_channel[name] = {"median_views": int(med), "count": len(vids)}
        all_rows.extend(vids)

    if not all_rows:
        print("\n❌ مفيش بيانات"); return 1

    # إيه نوع الهوك اللي بيجيب أعلى مضاعف؟
    by_hook = {}
    for v in all_rows:
        by_hook.setdefault(v["hook_type"], []).append(v["multiple"])
    ranked = sorted(((h, round(statistics.median(m), 2), len(m)) for h, m in by_hook.items()),
                    key=lambda x: -x[1])
    print("\n" + "=" * 62); print("📊 أنواع الهوك مرتبة بالمضاعف (الوسيط)"); print("=" * 62)
    for h, m, n in ranked:
        print(f"   {m:5.2f}×  ×{n:<3} {h}")

    winners = [v for v in all_rows if v["multiple"] >= 1.5]
    winners.sort(key=lambda v: -v["multiple"])

    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "channels": per_channel,
        "hook_ranking": [{"hook": h, "median_multiple": m, "n": n} for h, m, n in ranked],
        "top_titles": [{"title": v["title"], "multiple": v["multiple"],
                        "hook_type": v["hook_type"], "channel": v["channel"]} for v in winners[:12]],
        "learned_rules_ar": [],
    }

    if ranked and ranked[0][1] > 1.0:
        best_hook = ranked[0][0]
        worst = [r for r in ranked if r[1] < 0.8]
        payload["learned_rules_ar"].append(
            f"أنجح نوع افتتاحية عندنا «{best_hook}» — {{m}}× الوسيط. استخدمه كخيار أول.")
        if worst:
            payload["learned_rules_ar"].append(
                f"افتتاحيات «{'، '.join(w[0] for w in worst)}» جابت أقل من المتوسط — تجنبها.")
    if winners:
        payload["learned_rules_ar"].append(
            f"أعلى فيديو عندنا {winners[0]['multiple']}× المتوسط: «{winners[0]['title'][:45]}» — نفس التركيبة.")

    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    L = ["# 🧠 تقرير التعلّم من الأرقام الحقيقية", "",
         f"آخر تحديث: {payload['generated_at']}", ""]
    L.append("## متوسط المشاهدات لكل قناة")
    for n, d in per_channel.items():
        L.append(f"- **{n}**: {d['count']} فيديو | وسيط {d['median_views']} مشاهدة")
    L.append("\n## أنواع الافتتاحية مرتبة")
    L.append("| الافتتاحية | مضاعف الوسيط | عدد |")
    L.append("|---|---|---|")
    for h, m, n in ranked:
        L.append(f"| {h} | {m}× | {n} |")
    if winners:
        L += ["\n## 🏆 أعلى الفيديوهات أداءً (نسبة لمتوسط قناتها)"]
        for v in winners[:10]:
            L.append(f"- **{v['multiple']}×** ({v['views']} مشاهدة) — {v['title']}  \n  _{v['channel']} · {v['hook_type']}_")
    L += ["\n## ✅ القواعد المستخرجة"]
    L += [f"- {r}" for r in payload["learned_rules_ar"]] or ["- (تحتاج بيانات أكتر)"]
    REPORT.write_text("\n".join(L), encoding="utf-8")
    print(f"\n✅ {OUT.name} + {REPORT.name}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
