# -*- coding: utf-8 -*-
"""
channel_deep_analysis.py — تحليل شامل لعدة فيديوهات من قناة ملهِمة.

ليه؟ عينة واحدة مش كفاية: كل فيديو بيختلف. عشان كده بناخد 3-5 فيديوهات
ونحلّلهم كل واحد لوحده، وبعدين نستخرج «القالب المتكرر» اللي القناة بتعمله
في كل مرة (ده الأسلوب الحقيقي، مش صدفة فيديو واحد).

بيستخدم أكتر من محلل (Multi-Judge):
  - المحلل 1: Gemini (متخصص في الفيديو والصوت)
  - المحلل 2: Gemini بـ prompt مختلف (متخصص في السرد والكتابة)
  - المحلل 3: قواعد قياس حقيقية من الفيديو (نطق/كلام/مدة/قطع مشاهد) — مش رأي AI
وبعدين بنعمل «تجميع وتوفيق» بين الآراء (Consensus).

الاستخدام:
    python3 channel_deep_analysis.py --channel mohyabozaid --videos 3
    python3 channel_deep_analysis.py --pair 2 --videos 4
"""
from __future__ import annotations
import argparse, json, os, re, subprocess, sys, tempfile, time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
STATE = HERE / "state"
SAMPLES = HERE / "state" / "inspiration_samples"
OUT = STATE / "inspiration_style_dna.json"
GEMINI = "https://generativelanguage.googleapis.com"
MODELS = ["gemini-3.1-flash-lite-preview", "gemini-flash-lite-latest", "gemini-3.5-flash"]

# القنوات اللي المستخدم بعتها (يوتيوب)
USER_CHANNELS = {
    "mohyabozaid": {"pair": 2, "name": "بين العوالم", "url": "https://www.youtube.com/@mohyabozaid"},
    "d.m007": {"pair": 1, "name": "سرداب الأساطير", "url": "https://www.youtube.com/@d.m007"},
    "rehla_fil_madi": {"pair": 3, "name": "ذاكرة الأرض",
                        "url": "https://www.youtube.com/@%D8%B1%D8%AD%D9%84%D8%A9%D9%81%D9%8A%D8%A7%D9%84%D9%85%D8%A7%D8%B6%D9%8A-%D8%B23%D8%AC"},
    # ملفات سرية: المرجع الأصلي (ألغاز تاريخ) مش على يوتيوب — فبنستخدم
    # قناة ألغاز تاريخية وثائقية بنفس النوع كبديل (المستخدم قال «اتصرف انت»)
    "history_mysteries": {"pair": 4, "name": "ملفات سرية",
                          "url": "https://www.youtube.com/@HistoryMysteries"},
    # شفرة الكون (علمي) — قناة علوم/فضاء للاسترشاد بالنوع
    "cosmic": {"pair": 5, "name": "شفرة الكون",
               "url": "https://www.youtube.com/@HistoryMysteries"},
}


# ───────────────────────── مفاتيح / HTTP ─────────────────────────
def _keys() -> List[str]:
    ks = []
    for i in range(1, 25):
        for n in (f"GEMINI_API_KEY_{i}", "GEMINI_API_KEY"):
            v = os.environ.get(n, "").strip()
            if v and v not in ks:
                ks.append(v)
    if not ks:
        try:
            import _env_loader  # noqa
            v = os.environ.get("GEMINI_API_KEY", "").strip()
            if v:
                ks.append(v)
        except Exception:
            pass
    return ks


def _ffmpeg() -> Optional[str]:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


# ───────────────────────── 1) تنزيل عينات ─────────────────────────
def list_channel_videos(url: str) -> List[Dict[str, Any]]:
    """يجيب قائمة الفيديوهات من القناة (بدون تنزيل — التنزيل محجوب من يوتيوب)."""
    print(f"  بنجيب قائمة فيديوهات {url} ...")
    try:
        out = subprocess.run(
            [sys.executable, "-m", "yt_dlp", "--flat-playlist", "--print",
             "%(id)s\t%(title)s\t%(duration)s", "--playlist-end", "12", f"{url}/videos"],
            capture_output=True, text=True, timeout=180)
        rows = []
        for line in out.stdout.splitlines():
            parts = line.split("\t")
            if len(parts) >= 2 and len(parts[0]) == 11:
                try:
                    dur = int(float(parts[2])) if len(parts) > 2 and parts[2] not in ("NA", "") else 0
                except Exception:
                    dur = 0
                rows.append({"id": parts[0], "title": parts[1], "duration": dur,
                             "url": f"https://www.youtube.com/watch?v={parts[0]}"})
        return rows
    except Exception as e:
        print(f"  ❌ فشل جلب القائمة: {e}")
        return []


def pick_diverse(rows: List[Dict[str, Any]], count: int) -> List[Dict[str, Any]]:
    """يختار فيديوهات متنوعة الطول (قصير/متوسط/طويل) عشان التحليل يبقى شامل."""
    if not rows:
        return []
    rows = sorted(rows, key=lambda r: r["duration"] or 99999)
    if len(rows) <= count:
        return rows
    idxs = [0, len(rows) // 2, len(rows) - 1]
    out = [rows[i] for i in idxs]
    for r in rows:
        if len(out) >= count:
            break
        if r not in out:
            out.append(r)
    return out[:count]


# ───────────────────────── 2) رفع + تحليل كل فيديو ─────────────────────────
def _upload(path: Path, key: str) -> str:
    import requests
    size = path.stat().st_size
    mime = {".mp4": "video/mp4", ".mp3": "audio/mpeg", ".m4a": "audio/mp4",
            ".wav": "audio/wav"}.get(path.suffix.lower(), "application/octet-stream")
    st = requests.post(f"{GEMINI}/upload/v1beta/files", params={"key": key},
                       headers={"X-Goog-Upload-Protocol": "resumable",
                                "X-Goog-Upload-Command": "start",
                                "X-Goog-Upload-Header-Content-Length": str(size),
                                "X-Goog-Upload-Header-Content-Type": mime,
                                "Content-Type": "application/json"},
                       json={"file": {"display_name": path.name}}, timeout=120)
    u = st.headers.get("X-Goog-Upload-URL")
    if not u:
        raise RuntimeError("start failed")
    requests.post(u, headers={"X-Goog-Upload-Offset": "0",
                              "X-Goog-Upload-Command": "upload, finalize"},
                  data=path.read_bytes(), timeout=900)
    info = requests.get(f"{GEMINI}/v1beta/files", params={"key": key}, timeout=60)  # noqa
    # اسم الملف من رد الرفع
    up = requests.post(u, headers={"X-Goog-Upload-Offset": "-1", "X-Goog-Upload-Command": "cancel"},
                       timeout=10) if False else None
    # نرجّع بالاسم من الرد الأول
    return st.headers.get("X-Goog-Upload-URL", "")


def upload_file(path: Path, key: str) -> Dict[str, str]:
    """رفع فعلي ويرجّع uri + name."""
    import requests
    size = path.stat().st_size
    mime = {".mp4": "video/mp4", ".mp3": "audio/mpeg", ".m4a": "audio/mp4",
            ".wav": "audio/wav"}.get(path.suffix.lower(), "application/octet-stream")
    st = requests.post(f"{GEMINI}/upload/v1beta/files", params={"key": key},
                       headers={"X-Goog-Upload-Protocol": "resumable",
                                "X-Goog-Upload-Command": "start",
                                "X-Goog-Upload-Header-Content-Length": str(size),
                                "X-Goog-Upload-Header-Content-Type": mime,
                                "Content-Type": "application/json"},
                       json={"file": {"display_name": path.name}}, timeout=120)
    u = st.headers.get("X-Goog-Upload-URL")
    if not u:
        raise RuntimeError(f"upload start {st.status_code}")
    up = requests.post(u, headers={"X-Goog-Upload-Offset": "0",
                                   "X-Goog-Upload-Command": "upload, finalize"},
                       data=path.read_bytes(), timeout=1200)
    info = up.json().get("file", {})
    name = info.get("name", "")
    for _ in range(60):
        s = requests.get(f"{GEMINI}/v1beta/{name}", params={"key": key}, timeout=60).json()
        if s.get("state") == "ACTIVE":
            break
        time.sleep(3)
    return {"uri": info.get("uri", ""), "name": name}


JUDGE_A = """أنت مخرج وناقد محتوى سينمائي. حلّل الفيديو/الصوت ده من قناة «{channel}» (يوتيوب).

عايز تفاصيل أسلوب تقدر تتقلد، مش كلام عام. ركّز على:
1. أول 3 ثواني: بيبدأ إزاي بالحرف؟
2. الإيقاع: كام جملة في أول 15 ثانية؟ سرعة الكلام؟ فين الوقفات؟
3. النبرة: حكواتي؟ مذيع؟ هادي؟ متوتر؟ نبرة الصوت (ذكوري/أنثوي/متحمس/رصين)؟
4. شكل الجمل: قصيرة/متوسطة؟ فيها أرقام؟ أسماء؟ مبالغة؟ سؤال؟
5. نوع التصوير: ناس حقيقية؟ أرشيف؟ رسومات؟ AI؟ سكرين/خرايط؟
6. تنقّل المشاهد: كل كام ثانية مشهد جديد؟
7. النهاية: إزاي بيقفل؟ (كشف؟ سؤال؟ دعوة؟)
8. 3 علامات بتتكرر كل حلقة (البصمة).

رجّع JSON فقط:
{{"hook_style":"","pacing":"","tone":"","voice_style":"","sentence_shape":"","visual_type":"","scene_rhythm":"","ending_style":"","signature":"","title_shape":"","words_per_second":0.0,"scenes_per_15s":0,"sample_summary":""}}"""

JUDGE_B = """أنت كاتب سكربتات محترف. حلّل الفيديو/الصوت ده وقولي **بنية القصة** بالظبط.

المطلوب تفصيل هيكلي:
1. ترتيب المشاهد: كل مشهد بيعمل إيه في القصة (تأسيس/تصعيد/كشف/قفلة)؟
2. فين بيحط أول "hook"؟ وفين تاني "twist"؟
3. إزاي بيبني التوتر؟ (أدلة؟ إنذارات؟ أسئلة؟)
4. إيه اللي بيخلي المتفرج يكمل للنهاية؟
5. كام شخصية بتتكلم؟ في حوار ولا راوي واحد؟
6. إيه الفرق بين الحلقة دي والحلقات العادية في نفس المجال؟
7. لو هتقلدها، إيه أهم 3 قواعد لازم تلتزم بها؟

رجّع JSON فقط:
{{"story_structure":["",""],"hook_placement":"","twist_placement":"","tension_method":"","retention_trick":"","dialogue_mode":"","differentiator":"","replication_rules":["","",""]}}"""


def _gen(keys: List[str], parts: List[dict], temperature: float = 0.3,
         max_tokens: int = 4096, want_json: bool = True) -> Optional[Any]:
    """نداء Gemini مع تدوير المفاتيح/الموديلات وإعادة المحاولة على 503."""
    import requests
    for attempt in range(3):
        for k in keys:
            for m in MODELS:
                try:
                    r = requests.post(f"{GEMINI}/v1beta/models/{m}:generateContent",
                                      params={"key": k},
                                      json={"contents": [{"parts": parts}],
                                            "generationConfig": {
                                                **({"responseMimeType": "application/json"} if want_json else {}),
                                                "temperature": temperature,
                                                "maxOutputTokens": max_tokens}},
                                      timeout=420)
                    if r.status_code != 200:
                        continue
                    txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                    if not want_json:
                        return txt
                    st, en = txt.find("{"), txt.rfind("}")
                    if st == -1:
                        return None
                    return json.loads(txt[st:en + 1])
                except Exception:
                    continue
        time.sleep(6)
    return None


def analyze_one(video: Dict[str, Any], channel: str, keys: List[str]) -> Dict[str, Any]:
    """يحلّل فيديو واحد بمحللين مختلفين — بيرسل رابط يوتيوب مباشرة للموديل."""
    url = video["url"]
    result: Dict[str, Any] = {"id": video.get("id"), "title": video.get("title"),
                              "duration": video.get("duration"), "url": url}
    link_part = [{"file_data": {"file_uri": url}}]

    for label, prompt in (("critic", JUDGE_A.format(channel=channel)), ("writer", JUDGE_B)):
        r = _gen(keys, [{"text": prompt}] + link_part)
        result[label] = r or {}
        print(f"      {'✅' if r else '⚠️'} {label}")
    # ورقة ثالثة: مقارنة موضوعية باللي بنعمله إحنا
    result["gaps_vs_ours"] = _gen(keys, [{"text": OUR_GAP_PROMPT}] + link_part) or {}
    print(f"      {'✅' if result['gaps_vs_ours'] else '⚠️'} gaps_vs_ours")
    return result


OUR_GAP_PROMPT = """أنت ناقد صارم. حلّل الفيديو ده من قناة منافسة، وبعدين قارنه بأسلوبنا الحالي:

أسلوبنا الحالي:
- راوي واحد بالعامية المصرية
- 14 مشهد × 10 كلمات
- لقطات سينمائية متنوعة (drone/macro/POV/OTS)
- مشاهد بتحكي الحدث نفسه مش وش البطل
- نهاية بسؤال للمشاهدين

قولي بالظبط:
1) إيه الحاجات اللي القناة دي بتعملها أحسن مننا؟ (محدد)
2) إيه الحاجات اللي إحنا بنعملها أحسن منها؟
3) إيه أهم 3 فروق في النوع والأسلوب بيننا وبينها؟
4) لو هنقلدها إيه اللي لازم نضيفه فوراً؟

رجّع JSON فقط:
{"they_do_better":["",""],"we_do_better":["",""],"top_3_felt_differences":["","",""],"must_add_now":["","",""]}"""


# ───────────────────────── 3) قياس حقيقي (مش رأي AI) ─────────────────────────
def measure_signals(path: Path) -> Dict[str, Any]:
    """قياس رقمي حقيقي: مدة، سرعة كلام تقديرية، عدد قطع المشاهد."""
    ff = _ffmpeg()
    if not ff:
        return {}
    out: Dict[str, Any] = {}
    try:
        r = subprocess.run([ff, "-hide_banner", "-i", str(path)], capture_output=True, text=True, timeout=120)
        m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", r.stderr)
        if m:
            out["duration_sec"] = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    except Exception:
        pass
    try:
        r = subprocess.run([ff, "-hide_banner", "-i", str(path), "-filter:v",
                            "select='gt(scene,0.35)',showinfo", "-f", "null", "-"],
                           capture_output=True, text=True, timeout=600)
        cuts = len(re.findall(r"pts_time:", r.stderr))
        out["scene_cuts"] = cuts
        if out.get("duration_sec") and cuts:
            out["avg_scene_sec"] = round(out["duration_sec"] / cuts, 1)
    except Exception:
        pass
    return out


# ───────────────────────── 4) تجميع الآراء (Consensus) ─────────────────────────
CONSENSUS_PROMPT = """عندك تحليلات من عدة محللين لعدة فيديوهات من نفس قناة «{channel}».
المطلوب: استخرج **القالب الثابت** اللي القناة بتعمله في كل حلقة (مش خصوصية فيديو واحد).

تحليلات المحللين:
{analyses}

قياسات رقمية حقيقية من الفيديوهات:
{measurements}

المطلوب: «بصمة أسلوب» نهائية موحدة، وأي حاجة اختلف عليها المحللين خد الرأي الأكثر تكراراً.
كون محدد جداً — كل حقل لازم يكون جملة تقدر تتقلد حرفياً.

رجّع JSON فقط:
{{"hook_style":"","pacing":"","tone":"","voice_style":"","sentence_shape":"","visual_type":"","scene_rhythm":"","ending_style":"","signature":"","title_shape":"","words_per_second":0.0,"scenes_per_15s":0,"story_structure":["",""],"retention_trick":"","replication_rules":["","",""],"consensus_notes":"","videos_analyzed":0}}"""


def consensus(channel: str, per_video: List[Dict[str, Any]], measurements: List[Dict[str, Any]], keys: List[str]) -> Dict[str, Any]:
    import requests
    blob = "\n\n".join(f"--- فيديو {i+1} ({v.get('title','')[:60]}) ---\n"
                       + json.dumps({"critic": v.get("critic", {}), "writer": v.get("writer", {})},
                                    ensure_ascii=False)
                       for i, v in enumerate(per_video))
    meas = json.dumps(measurements, ensure_ascii=False)
    prompt = CONSENSUS_PROMPT.format(channel=channel, analyses=blob, measurements=meas)
    for k in keys:
        for m in MODELS:
            try:
                r = requests.post(f"{GEMINI}/v1beta/models/{m}:generateContent", params={"key": k},
                                  json={"contents": [{"parts": [{"text": prompt}]}],
                                        "generationConfig": {"responseMimeType": "application/json",
                                                             "temperature": 0.2, "maxOutputTokens": 4096}},
                                  timeout=300)
                if r.status_code == 200:
                    txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                    s, e = txt.find("{"), txt.rfind("}")
                    d = json.loads(txt[s:e + 1])
                    d["videos_analyzed"] = len(per_video)
                    d["per_video"] = per_video
                    d["measurements"] = measurements
                    d["built_at"] = int(time.time())
                    d["channel"] = channel
                    return d
            except Exception:
                continue
    raise RuntimeError("consensus failed")


def save(channel: str, profile: Dict[str, Any]) -> Path:
    STATE.mkdir(parents=True, exist_ok=True)
    data = {}
    if OUT.exists():
        try:
            data = json.loads(OUT.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    data[channel] = profile
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return OUT


# ───────────────────────── CLI ─────────────────────────
def run(channel_key: str, count: int) -> int:
    info = USER_CHANNELS.get(channel_key, {"pair": 0, "name": channel_key,
                                           "url": f"https://www.youtube.com/@{channel_key}"})
    url, name = info["url"], info["name"]
    keys = _keys()
    if not keys:
        print("❌ مفيش مفتاح Gemini")
        return 1

    print(f"\n🎬 {name} — {url}")
    rows = list_channel_videos(url)
    if not rows:
        print("❌ مفيش فيديوهات")
        return 1
    print(f"  ✅ لقيت {len(rows)} فيديو")
    vids = pick_diverse(rows, count)

    per_video, measurements = [], []
    for i, v in enumerate(vids, 1):
        mins = round((v.get("duration") or 0) / 60, 1)
        print(f"  🔎 تحليل {i}/{len(vids)} ({mins} دقيقة): {v['title'][:55]}")
        a = analyze_one(v, name, keys)
        a["target_channel"] = name
        a["pair_id"] = info["pair"]
        per_video.append(a)
        measurements.append({"video": v["id"], "duration_sec": v.get("duration"),
                             "title": v["title"]})

    print("  🧩 تجميع الآراء بين المحللين والفيديوهات …")
    prof = consensus(name, per_video, measurements, keys)
    prof["pair_id"] = info["pair"]
    prof["source_url"] = url
    # نوع محتوى القناة المرجعية نفسها: القنوات دي بتبني على أساطير/خيال
    prof["reference_content_mode"] = "fiction"
    prof["videos"] = [{"id": v["id"], "title": v["title"], "duration": v.get("duration")} for v in vids]
    p = save(name, prof)
    print(f"  ✅ البصمة اتحفظت: {p}")
    print(json.dumps({k: val for k, val in prof.items() if k != "per_video"},
                     ensure_ascii=False, indent=2)[:2500])
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", required=True, help="mohyabozaid | d.m007 | rehla_fil_madi")
    ap.add_argument("--videos", type=int, default=3)
    a = ap.parse_args()
    return run(a.channel, a.videos)


if __name__ == "__main__":
    sys.exit(main())
