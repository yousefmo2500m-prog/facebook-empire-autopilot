# -*- coding: utf-8 -*-
"""
style_fidelity.py — يقارن سكربتاتنا بالقناة الملهِمة ويقول «قريب ولا بعيد».

ليه محتاجين ده؟
لأن الرابط لوحده (facebook.com/...) مش بيتقرا: فيسبوك بيقفل الصفحة على
أي حد مش مسجل دخول. فاللي بنعمله بدل الرابط:
1) بناخد «عينة حقيقية» من القناة الملهِمة (ريل/فيديو/سكرين/نص السكربت).
2) نطلّع منها «بصمة أسلوب» حقيقية (من أول كلمة لآخر كلمة).
3) نحفظها في state/inspiration_style_dna.json — والكود بيقراها تلقائياً.
4) بعد كده أي سكربت بنكتبه بيتقاس عليها وياخد درجة 0-100.

الاستخدام:
    python3 style_fidelity.py --sample reel.mp4 --channel daftar.rawi
    python3 style_fidelity.py --sample transcription.txt --channel horus007atef
    python3 style_fidelity.py --judge script.json --channel horus007atef
"""
from __future__ import annotations
import argparse, json, os, sys, time
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
DNA_FILE = HERE / "state" / "inspiration_style_dna.json"
GEMINI_BASE = "https://generativelanguage.googleapis.com"
MODELS = ["gemini-3.1-flash-lite-preview", "gemini-flash-lite-latest", "gemini-3.5-flash"]


# ────────────────────────── مفاتيح ──────────────────────────
def _keys() -> List[str]:
    ks: List[str] = []
    for i in range(1, 25):
        for name in (f"GEMINI_API_KEY_{i}", "GEMINI_API_KEY"):
            v = os.environ.get(name, "").strip()
            if v and v not in ks:
                ks.append(v)
    if not ks:
        try:
            import _env_loader  # noqa: F401
            for name in ("GEMINI_API_KEY",):
                v = os.environ.get(name, "").strip()
                if v:
                    ks.append(v)
        except Exception:
            pass
    return ks


def _post(path: str, key: str, payload: dict, timeout: int = 180) -> dict:
    import requests
    r = requests.post(f"{GEMINI_BASE}{path}", headers={"Content-Type": "application/json"},
                      params={"key": key}, json=payload, timeout=timeout)
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
    return r.json()


def _text_of(resp: dict) -> str:
    try:
        return resp["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        return ""


def _json_of(resp: dict) -> Optional[dict]:
    txt = _text_of(resp).strip()
    s, e = txt.find("{"), txt.rfind("}")
    if s == -1 or e == -1:
        return None
    try:
        return json.loads(txt[s:e + 1])
    except Exception:
        return None


# ────────────────────────── رفع الملفات الكبيرة (Files API) ──────────────────────────
def _upload(path: Path, key: str) -> str:
    import requests
    size = path.stat().st_size
    mime = {
        ".mp4": "video/mp4", ".mov": "video/quicktime", ".m4a": "audio/mp4",
        ".mp3": "audio/mpeg", ".wav": "audio/wav", ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg", ".png": "image/png",
    }.get(path.suffix.lower(), "application/octet-stream")
    start = requests.post(f"{GEMINI_BASE}/upload/v1beta/files",
                          headers={"X-Goog-Upload-Protocol": "resumable",
                                   "X-Goog-Upload-Command": "start",
                                   "X-Goog-Upload-Header-Content-Length": str(size),
                                   "X-Goog-Upload-Header-Content-Type": mime,
                                   "Content-Type": "application/json"},
                          params={"key": key},
                          json={"file": {"display_name": path.name}}, timeout=120)
    url = start.headers.get("X-Goog-Upload-URL")
    if not url:
        raise RuntimeError("فشل بدء الرفع")
    up = requests.post(url, headers={"X-Goog-Upload-Offset": "0",
                                     "X-Goog-Upload-Command": "upload, finalize"},
                       data=path.read_bytes(), timeout=600)
    info = up.json().get("file", {})
    name = info.get("name", "")
    # استنى لحد ما يبقى ACTIVE
    for _ in range(40):
        st = requests.get(f"{GEMINI_BASE}/v1beta/{name}", params={"key": key}, timeout=60).json()
        if st.get("state") == "ACTIVE":
            break
        time.sleep(2)
    return name


# ────────────────────────── 1) بناء بصمة الأسلوب من عينة حقيقية ──────────────────────────
PROFILE_PROMPT = """أنت خبير تحليل محتوى سينمائي واجتماعي. هبعتلك عينة حقيقية (فيديو/صوت/نص) من قناة منافسة على فيسبوك اسمها «{channel}».

مطلوب: استخرج «بصمة الأسلوب» بتاعتها بدقة، من غير أي كلام عام. عايز تفاصيل تقدر تتقلد كشكل (مش كموضوع):

1. أول 3 ثواني: بيبدأ إزاي بالظبط؟ (جملة حوار؟ سؤال؟ صوت انفجار؟ لقطة إيه؟)
2. الإيقاع: عدد الجمل في أول 15 ثانية، سرعة الكلام، فين بيحط الوقفة.
3. نبرة الصوت: حكواتي؟ مذيع؟ هادي؟ متوتر؟ (وصف دقيق)
4. شكل الجمل: قصيرة جداً؟ متوسطة؟ فيها مبالغة؟ فيها أرقام؟ فيها كلام عامي سوقي ولا فصيح؟
5. تنقّل المشاهد: كل كام ثانية مشهد جديد؟ كل مشهد بيحصل فيه إيه؟
6. نوع التصوير: ناس حقيقية؟ أرشيف؟ رسومات؟ سكرين؟ أنيميشن؟
7. إزاي بينهي الحلقة؟ (كشف؟ سؤال؟ دعوة؟ صمت؟)
8. علامات مميزة: كلمات بتتكرر، طريقة كتابة العنوان، طريقة الترقيم.

رجّع JSON فقط بالشكل ده:
{{"hook_style":"...","pacing":"...","tone":"...","sentence_shape":"...","scene_rhythm":"...","visual_type":"...","ending_style":"...","signature":"...","title_shape":"...","words_per_second":0.0,"scenes_per_15s":0,"sample_summary":"ملخص 3 سطور للي شوفته"}}"""


def build_profile(sample: Optional[Path], channel: str, text: Optional[str] = None) -> Dict[str, Any]:
    """يبني بصمة الأسلوب من فيديو/صوت/صورة/نص."""
    keys = _keys()
    if not keys:
        raise RuntimeError("مفيش مفتاح GEMINI_API_KEY")
    prompt = PROFILE_PROMPT.format(channel=channel)

    parts: List[dict] = [{"text": prompt}]
    if sample is not None:
        suffix = sample.suffix.lower()
        if suffix in (".txt", ".md", ".json"):
            body = text or sample.read_text(encoding="utf-8", errors="ignore")
            parts[0]["text"] = prompt + "\n\nالنص/السكربت العينة:\n" + body[:20000]
        else:
            for k in keys:
                try:
                    name = _upload(sample, k)
                    parts.append({"file_data": {"file_uri": f"{GEMINI_BASE}/{name}".replace(
                        GEMINI_BASE + "/", "https://generativelanguage.googleapis.com/"), "mime_type": ""}})
                    break
                except Exception as e:
                    print(f"  رفع فشل بمفتاح: {str(e)[:80]}", file=sys.stderr)
                    parts = [{"text": prompt}]
    elif text:
        parts[0]["text"] = prompt + "\n\nالنص/السكربت العينة:\n" + text[:20000]

    last = None
    for k in keys:
        for model in MODELS:
            try:
                resp = _post(f"/v1beta/models/{model}:generateContent", k, {
                    "contents": [{"parts": parts}],
                    "generationConfig": {"responseMimeType": "application/json",
                                         "temperature": 0.3, "maxOutputTokens": 4096},
                })
                prof = _json_of(resp)
                if prof:
                    prof["channel"] = channel
                    prof["built_at"] = int(time.time())
                    return prof
            except Exception as e:
                last = e
                continue
    raise RuntimeError(f"كل الموديلات فشلت: {last}")


def save_profile(channel: str, profile: Dict[str, Any]) -> Path:
    DNA_FILE.parent.mkdir(parents=True, exist_ok=True)
    data = {}
    if DNA_FILE.exists():
        try:
            data = json.loads(DNA_FILE.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    data[channel] = profile
    DNA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return DNA_FILE


# ────────────────────────── 2) الحكم على سكربت: قريب ولا بعيد ──────────────────────────
JUDGE_PROMPT = """أنت مخرج تنفيذي صارم. عندك «بصمة أسلوب» قناة منافسة ناجحة، وعندك سكربت بنكتبه.

المطلوب: قيّم: هل سكربتنا ده قريب من روح القناة الملهِمة، ولا بعيد وغبي؟

بصمة الأسلوب:
{profile}

سكربتنا:
{script}

قيّم كل بند من 0 لـ 10 (10 = مطابق تماماً):
- hook_match: أول 3 ثواني بتعمل نفس اللي المرجع بيعمله؟
- pacing_match: إيقاع الجمل والتحولات قريب؟
- tone_match: نبرة الكلام والحكاية قريبة؟
- sentence_match: شكل الجمل واللهجة قريب؟
- visual_match: نوع المشاهد والتصوير قريب؟
- ending_match: طريقة النهاية قريبة؟

وكمان:
- verdict: "قريب" أو "مقبول" أو "بعيد"
- score: متوسط نهائي من 100
- gaps: قائمة بأخطر الفروق (كل بند جملة واحدة محددة، مش كلام عام)
- fixes: لكل فرق، إزاي نصلحه بكلام محد**

رجّع JSON فقط:
{{"hook_match":0,"pacing_match":0,"tone_match":0,"sentence_match":0,"visual_match":0,"ending_match":0,
  "score":0,"verdict":"","gaps":["..."],"fixes":["..."]}}"""


def judge(script: Dict[str, Any], channel: str) -> Dict[str, Any]:
    if not DNA_FILE.exists():
        raise RuntimeError(f"مفيش بصمة أسلوب ({DNA_FILE}) — ابنها الأول بـ --sample")
    data = json.loads(DNA_FILE.read_text(encoding="utf-8"))
    prof = data.get(channel) or data.get(channel.replace("www.facebook.com/", ""))
    if not prof:
        # قناة ملهاش مرجع خارجي (محتواها من تأليف صاحب المشروع) —
        # مينفعش نحاسبها على "قرب من قناة ملهِمة" لأن مفيش قناة أصلاً.
        return {
            "score": None,
            "verdict": "مفيش قناة ملهِمة — القناة دي تأليف خاص",
            "gaps": [],
            "fixes": [],
            "note": (f"مفيش بصمة أسلوب محفوظة لـ '{channel}'. القنوات 5/6/7 محتواها "
                     f"من تأليف صاحب المشروع، فالتقييم بيتحول لفحص الجودة الداخلي "
                     f"(قصة/إيقاع/إخراج) بدل مقارنة بقناة مرجعية."),
        }

    scenes = script.get("scenes") or []
    script_txt = "العنوان: " + str(script.get("hook_title", "")) + "\n" + "\n".join(
        f"{i+1}. {s.get('dialogue','')}" for i, s in enumerate(scenes))
    prompt = JUDGE_PROMPT.format(profile=json.dumps(prof, ensure_ascii=False, indent=2),
                                 script=script_txt)
    keys = _keys()
    last = None
    for k in keys:
        for model in MODELS:
            try:
                resp = _post(f"/v1beta/models/{model}:generateContent", k, {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json",
                                         "temperature": 0.2, "maxOutputTokens": 4096},
                })
                out = _json_of(resp)
                if out:
                    return out
            except Exception as e:
                last = e
    raise RuntimeError(f"الحكم فشل: {last}")


# ────────────────────────── CLI ──────────────────────────
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", help="ملف العينة (mp4/mp3/jpg/txt)")
    ap.add_argument("--channel", help="اسم القناة الملهِمة زي ما هو في inspiration_policy")
    ap.add_argument("--judge", help="ملف سكربت JSON للحكم عليه")
    a = ap.parse_args()

    if a.sample and a.channel:
        p = Path(a.sample)
        if not p.exists():
            print("❌ الملف مش موجود"); return 1
        print(f"ببني بصمة أسلوب لـ {a.channel} من {p.name} ...")
        prof = build_profile(p, a.channel)
        out = save_profile(a.channel, prof)
        print(f"✅ اتحفظت في {out}")
        print(json.dumps(prof, ensure_ascii=False, indent=2)[:1500])
        return 0

    if a.judge:
        sc = json.loads(Path(a.judge).read_text(encoding="utf-8"))
        r = judge(sc, a.channel)
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 0

    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
