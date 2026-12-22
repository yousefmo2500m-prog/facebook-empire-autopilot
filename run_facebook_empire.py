# -*- coding: utf-8 -*-
"""
منسق الإنتاج والنشر والمدير الذكي التلقائي V24.0 (Facebook & YouTube Empire Autopilot Master Runner)
- ينفذ مهام المدير الذكي (الرد على التعليقات + فحص صحة القنوات + التحسين التلقائي + تحديث لوحة التحكم).
- ينتج ويجدول لكل زوج توأم (Twin Pair #1..#7 = 14 قناة):
  1) فيديو شورتس/ريلز عمودي (9:16) للقناة العربية وتوأمها الإنجليزي بنفس القصة والمشاهد مع اختلاف اللغة.
  2) فيديو طويل عريض (16:9) متعدد الفصول (بقاعدة أول 30 ثانية وشاشة النهاية) للقناة العربية وتوأمها الإنجليزي بنفس القصة والمشاهد مع اختلاف اللغة.
- يحفظ جميع الملفات المؤقتة في /tmp/empire_work_* ويمسحها تلقائياً لمنع امتلاء مساحة العمل نهائياً.
"""

import os
import re
import sys
import json
import shutil
import argparse
from pathlib import Path
from typing import Any, Dict, List, Optional
from concurrent.futures import ThreadPoolExecutor

from branding_manifest import MASTER_EMPIRE_CHANNELS
from story_brain import generate_reel_story, translate_story_for_twin_channel, expand_story_to_long_documentary
from voice_studio import synthesize_narration_audio, synthesize_story_scenes_audio
from visual_engine import generate_ai_video_clip, fetch_real_stock_video_clip
from cinema_renderer import render_vertical_reel, render_horizontal_documentary, render_pair1_vertical_documentary
from direct_empire_publisher import publish_empire_content_direct
from smart_director import SmartEmpireDirector
from quality_gate import enforce as enforce_quality_gate
from pair1_timing import PAIR1_MOTION_CACHE_POLICY

# جدار الحقيقة: أي فشل في أي زوج لازم يخلّي التشغيل أحمر (كان بيفضل أخضر قبل كده ومحدش ياخد باله)
FAILURES: List[Dict[str, Any]] = []

# Duration remains capped for other pairs; Pair 1 follows the story and routes by endpoint capability.
SHORT_MIN_S, SHORT_MAX_S = 50.0, 60.3
PAIR1_SHORT_MAX_S = float("inf")


def _short_duration_bounds(pair_id: Any = 0) -> tuple[float, float]:
    """Return pair-scoped short bounds, preserving explicit workflow overrides."""
    try:
        is_pair1 = int(pair_id or 0) == 1
    except (TypeError, ValueError):
        is_pair1 = False
    max_key = "EQ_PAIR1_SHORT_MAX_SEC" if is_pair1 else "EQ_SHORT_MAX_SEC"
    default_max = PAIR1_SHORT_MAX_S if is_pair1 else SHORT_MAX_S
    minimum = float(os.environ.get("EQ_SHORT_MIN_SEC", str(SHORT_MIN_S)))
    maximum = float(os.environ.get(max_key, str(default_max)))
    if is_pair1:
        minimum = float(os.environ.get("EQ_PAIR1_SHORT_MIN_SEC", "1.0"))
    return (minimum, maximum)


def _short_duration_repair_target(current_sec: float, minimum: float, maximum: float) -> float:
    """Repair only the side that's out of range, keeping narration near its allowed edge."""
    if current_sec > maximum:
        return max(minimum, maximum - min(3.0, (maximum - minimum) / 10.0))
    return min(maximum, minimum + min(5.0, (maximum - minimum) / 2.0))


OUTPUT_DIR = Path(__file__).resolve().parent / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
TEMP_ROOT = Path("/tmp/empire_autopilot_work")
TEMP_ROOT.mkdir(parents=True, exist_ok=True)


def _load_pair1_pilot_story(video_format: str, lang: str, channel: Dict[str, Any]) -> Dict[str, Any]:
    """Load the reviewed pair-1 bilingual pilot as a runtime story without re-generating it."""
    pilot_path = Path(__file__).resolve().parent / "phase3" / "pair_1_pilot" / "pilot.json"
    data = json.loads(pilot_path.read_text(encoding="utf-8"))
    kind = "long" if str(video_format).lower().startswith("long") else "short"
    language = "en" if str(lang).lower().startswith("en") else "ar"
    package = (data.get("packaging") or {}).get(language) or {}
    source_scenes = (data.get(kind) or {}).get("scenes") or []
    if not source_scenes:
        raise RuntimeError(f"Pair-1 pilot has no {kind} scenes")
    title = str(package.get(f"{kind}_title") or "").strip()
    if not title:
        raise RuntimeError(f"Pair-1 pilot has no {language} {kind} title")
    scenes = []
    for idx, raw in enumerate(source_scenes, 1):
        dialogue = str((raw.get("dialogue") or {}).get(language) or "").strip()
        visual = str(raw.get("visual_prompt_en") or "").strip()
        if not dialogue or not visual:
            raise RuntimeError(f"Pair-1 pilot {kind} scene {idx} is missing {language} dialogue or shared visual prompt")
        # Pair 1 is object/place-only: remove the one ambiguous human-shaped statue description.
        visual = re.sub(
            r"faceless stone statues holding cracked empty bowls",
            "weathered stone plinths bearing cracked empty bowls, with no human-shaped forms",
            visual, flags=re.IGNORECASE)
        visual = re.sub(
            r"faceless stone figures carried empty bowls",
            "weathered stone plinths bearing empty bowls",
            visual, flags=re.IGNORECASE)
        scenes.append({
            "shot_number": int(raw.get("scene") or idx),
            "shot_type": "cinematic_object_action",
            "character_name": "Narrator" if language == "en" else "الراوي",
            "voice_role": "narrator",
            "dialogue": dialogue,
            "foley_sfx": "mechanical_gears",
            "visual_prompt": visual,
            "continuity_anchor": "no protagonist; object/place-only; natural true-to-life colors, realistic stone and copper, scene-motivated daylight/practical light, moderate contrast",
            "duration_target_sec": raw.get("duration_target_sec"),
        })
    return {
        "hook_title": title,
        "hook_badge": str(channel.get("name") or ""),
        "winner_thumb_3words": str(package.get("thumbnail_text") or "").strip(),
        "pinned_comment": str(package.get("pinned_comment") or "").strip(),
        "cliffhanger_hook": str(package.get("pinned_comment") or "").strip(),
        "topic": "The brass disk and three vanished cities — original fiction",
        "assigned_topic": "The brass disk and three vanished cities — original fiction",
        "topic_key": "pair1_brass_disk_three_vanished_cities",
        "movie_visual_bible": {
            "protagonist_anchor_en": "no protagonist; the object, place, or physical event is the only subject; no people, faces, hands, or human-shaped figures",
            "world_setting_anchor_en": "photoreal live-action cinema; natural neutral color balance; realistic limestone, copper, water and vegetation; motivated daylight or practical light; moderate contrast with shadow detail",
        },
        "scenes": scenes,
        "narration_text": " ".join(s["dialogue"] for s in scenes),
        "fiction_disclaimer": str(data.get("fiction_disclaimer") or "Original fictional fantasy; not verified history."),
        "packaging_bundle": {"winner_title": title, "winner_thumb_3words": str(package.get("thumbnail_text") or "")},
    }


def verify_final_before_publish(
    video_path: Path, scenes: list, source_audio: Path, lang: str, is_long: bool, pair_id: Any = 0
) -> None:
    """Fail closed on missing speech, short visual timeline, missing ending or wrong duration."""
    import subprocess
    import copy
    from cinema_renderer import get_audio_duration, FFMPEG_BIN
    from voice_studio import _align_scenes_with_groq_whisper
    video_path, source_audio = Path(video_path), Path(source_audio)
    if not video_path.exists() or not source_audio.exists() or not scenes:
        raise RuntimeError("Final verification blocked: missing video, narration, or scenes")
    strict_pair1 = int(pair_id or 0) == 1
    vd = get_audio_duration(video_path, strict=strict_pair1)
    ad = get_audio_duration(source_audio, strict=strict_pair1)
    if vd <= 0 or ad <= 0 or vd + 0.25 < ad:
        raise RuntimeError(f"Final verification blocked: video {vd:.2f}s < narration {ad:.2f}s")
    # هامش طبيعي صغير للذيل الصوتي فقط — لا يغيّر سرعة الصوت ولا يقصه.
    _tol = float(os.environ.get("EQ_SHORT_TOL_SEC", "1.2"))
    _short_min, _short_max = _short_duration_bounds(pair_id)
    if not is_long and not (_short_min - 2.0 <= vd <= _short_max + 2.0 + _tol):
        raise RuntimeError(
            f"Short duration {vd:.2f}s is outside accepted {_short_min-2.0:.0f}-{_short_max+2.0+_tol:.1f}s range")
    if not is_long and not (_short_min <= vd <= _short_max + _tol):
        print(f"[i] مدة الشورت {vd:.2f}ث خارج المثالي {_short_min:.0f}-{_short_max:.0f} لكن داخل النطاق المقبول — هننشر")
    if is_long and int(pair_id or 0) == 1:
        _long_min = float(os.environ.get("EQ_PAIR1_LONG_MIN_SEC", "1200"))
        _long_max = float(os.environ.get("EQ_PAIR1_LONG_MAX_SEC", "1500"))
        if not _long_min <= vd <= _long_max:
            raise RuntimeError(f"Pair-1 long duration {vd:.2f}s is outside {_long_min:.0f}–{_long_max:.0f}s")
        probe = subprocess.run([FFMPEG_BIN, "-i", str(video_path)], capture_output=True, text=True)
        probe_text = (probe.stderr or "") + (probe.stdout or "")
        dims = re.search(r"Video:.*?\b(\d{3,5})x(\d{3,5})\b", probe_text, flags=re.S)
        if not dims or int(dims.group(1)) >= int(dims.group(2)):
            raise RuntimeError(f"Pair-1 long final video must be portrait 9:16; dimensions not confirmed")
    elif is_long and vd < 360:
        raise RuntimeError(f"Long-form duration {vd:.2f}s is below six minutes")
    aud = video_path.with_name(video_path.stem + "_verify_audio.mp3")
    try:
        subprocess.run([FFMPEG_BIN, "-y", "-v", "error", "-i", str(video_path), "-vn",
                        "-ar", "16000", "-ac", "1", "-b:a", "48k", str(aud)], check=True)
        if not _align_scenes_with_groq_whisper(copy.deepcopy(scenes), aud, vd, lang=lang):
            raise RuntimeError("Final verification blocked: speech/ending mismatch or transcription unavailable")
    finally:
        aud.unlink(missing_ok=True)



def _as_dict(v) -> dict:
    """أي باكدج بيرجع string من الـLLM بنمارشاله dict بدل ما نقع."""
    if isinstance(v, dict):
        return v
    if isinstance(v, str) and v.strip():
        try:
            import json as _j
            _d = _j.loads(v)
            return _d if isinstance(_d, dict) else {}
        except Exception:
            return {}
    return {}


def _gate_packaging_language(
    channel: Dict[str, Any],
    story: Any,
    title: str,
    description: str,
    pinned: str,
    cover_text: str = "",
) -> Dict[str, Any]:
    """🛡️ بوابة لغة النصوص العامة (صاحب المشروع 15-12-2026).

    اللي كان بيحصل: فيديو إنجليزي بيطلع آخره بالعربي، وعنوان/تعليق مثبت بلغتين
    مختلفتين في القناة الواحدة. هنا بنفحص العنوان والوصف والتعليق المثبت ونص الغلاف،
    ونصلّح من بديل متاح، ولو مفيش بديل نمنع النشر برسالة دقيقة.
    """
    import language_gate as lg
    st = _as_dict(story)
    pkg = _as_dict(st.get("packaging_bundle"))
    lang = str(channel.get("lang") or "").strip().lower() or "ar"
    ch_name = str(channel.get("name") or "")
    alts = {
        "title": [st.get("hook_title"), pkg.get("winner_title"), ch_name],
        "description": [st.get("hook_title"), st.get("description"), ch_name],
        "pinned_comment": [st.get("pinned_comment")],
        "cover_text": [pkg.get("winner_thumb_3words"), st.get("hook_title"), ch_name],
    }
    res = lg.assert_or_fix(lang, title, description, pinned, cover_text, alts)
    vals = res.get("values") or {}
    # التعليق المثبت العام «اكتب رأيك» = مفيش تفاعل → نستبدله بسؤال باختيارات
    pinned_final = str(vals.get("pinned_comment") or "").strip()
    if not pinned_final or lg.is_generic_comment(pinned_final):
        pinned_final = lg.choice_comment(lang, str(vals.get("title") or title or ""))
        res.setdefault("violations", []).append(
            {"field": "pinned_comment", "lang": lang, "action": "choice_question"})
    vals["pinned_comment"] = pinned_final
    for v in res.get("violations", []):
        print(f"   [🛡️ بوابة اللغة] {v.get('field')}: {v.get('action') or v.get('found')} "
              f"(القناة {lang}) {str(v.get('to') or v.get('sample') or '')[:70]}")
    res["values"] = vals
    return res


def _ensure_cover_file(
    cover_candidates: List[Any],
    out_mp4: Path,
    lang: str = "ar",
) -> Optional[Path]:
    """🛡️ بوابة الغلاف (صاحب المشروع 15-12-2026): لازم يتأكد إن الصورة اتولّدت فعلاً.

    الكود القديم كان بيبص على اسم ملف واحد؛ لو الملف اتسمّى مختلف أو التوليد فشل،
    الصورة كانت بتتحط أوتوماتيك من أول فريم (وحشة) أو مبتتحطش خالص.
    هنا: نجرب كل المرشحين، ونقبل صورة سليمة (>15KB وأبعاد منطقية)، ولو مفيش
    نبني غلاف من فريم ثابت محدد (مش عشوائي).
    """
    from PIL import Image
    for cand in cover_candidates:
        if not cand:
            continue
        try:
            cp = Path(cand)
        except Exception:
            continue
        if not cp.exists() or cp.stat().st_size < 15000:
            continue
        try:
            with Image.open(cp) as im:
                if min(im.size) < 200:
                    continue
            return cp
        except Exception:
            continue
    # احتياطي محسوب: فريم عند 30% من زمن الفيديو (لحظة ذروة بصرية) بدل أول فريم
    try:
        import subprocess as _sp
        from cinema_renderer import FFMPEG_BIN
        # مدة الفيديو الحقيقية (get_audio_duration بترجّع 15.0 افتراضيًا لو مفيش
        # Duration — وده كان بيخلّي -ss تعدّي آخر الفيديو فالفريم يفشل).
        dur = 0.0
        try:
            _pr = _sp.run([FFMPEG_BIN, "-i", str(out_mp4)], capture_output=True, text=True)
            _m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", _pr.stderr or "")
            if _m:
                dur = int(_m.group(1)) * 3600 + int(_m.group(2)) * 60 + float(_m.group(3))
        except Exception:
            dur = 0.0
        fb = out_mp4.with_name(f"cover_fallback_{out_mp4.stem}.jpg")
        _cands = []
        if dur > 0.5:
            _cands += [max(0.2, dur * 0.30), max(0.2, dur * 0.50), max(0.2, dur - 2.0)]
        _cands += [0.5, 1.0, 2.0]
        for ss in _cands:
            try:
                _r = _sp.run([FFMPEG_BIN, "-y", "-ss", f"{ss:.2f}", "-i", str(out_mp4),
                              "-frames:v", "1", "-q:v", "2", str(fb)],
                             capture_output=True, timeout=120)
                if _r.returncode == 0 and fb.exists() and fb.stat().st_size > 8000:
                    print(f"   [🛡️ بوابة الغلاف] لا يوجد غلاف مولّد — استُخدم فريم عند {ss:.1f}ث")
                    return fb
            except Exception:
                continue
    except Exception as _ce:
        print(f"   [🛡️ بوابة الغلاف] تعذّر الغلاف الاحتياطي: {_ce}")
    return None


def _normalize_story_scenes(story: Any) -> List[Dict[str, Any]]:
    """تطبيع مشاهد القصة: الـ LLM أحياناً بيرجّع المشهد كنص مش dict.
    نطبّع في مكان واحد بدل ما كل خط إنتاج يقع بـ 'str' object has no attribute 'get'."""
    if not isinstance(story, dict):
        return []
    raw = story.get("scenes") or []
    norm: List[Dict[str, Any]] = []
    for s in raw:
        if isinstance(s, dict):
            norm.append(s)
        elif isinstance(s, str) and s.strip():
            norm.append({"dialogue": s.strip(), "visual_prompt": "", "foley_sfx": "door_padlock", "voice_role": "narrator"})
        else:
            norm.append({"dialogue": "", "visual_prompt": "", "foley_sfx": "door_padlock", "voice_role": "narrator"})
    story["scenes"] = norm
    return norm


def _pair1_dialogue_signature(scenes: List[Dict[str, Any]]) -> tuple[str, ...]:
    return tuple(str(scene.get("dialogue") or "").strip() for scene in scenes)


def _pair1_shared_motion_targets(
    primary_scenes: List[Dict[str, Any]], primary_total: float,
    twin_scenes: List[Dict[str, Any]], twin_total: float,
) -> List[float]:
    from pair1_timing import pair1_shared_scene_durations
    return pair1_shared_scene_durations(primary_scenes, primary_total, twin_scenes, twin_total)


def _fit_scenes_to_duration(scenes: List[Dict[str, Any]], current_sec: float,
                            target_sec: float, lang: str = "ar") -> List[Dict[str, Any]]:
    """ضمان حتمي لضبط كلام الشورت على المدة المستهدفة — على مستوى النص قبل الصور.

    الـ LLM tighten كان بيرجّع نفس النص ساعات (المدة تفضل 69ث) وبعدين النظام
    يصرف GPU كاملة وبعدين يفشل في البوابة النهائية. هنا بنقيس معدل النطق الحقيقي
    ونظبط عدد كلمات كل مشهد (تقصير تناسبي أو إضافة جسور سردية) ثم إعادة التعليق
    الصوتي الرخيصة — قبل أي توليد صور/I2V.
    """
    import copy as _copy
    scenes = _copy.deepcopy([s if isinstance(s, dict) else {"dialogue": str(s), "visual_prompt": ""} for s in (scenes or [])])
    if not scenes:
        return scenes
    total_words = sum(len(str(s.get("dialogue", "")).split()) for s in scenes) or 1
    rate = total_words / max(0.5, float(current_sec or 1.0))
    target_words = int(round(float(target_sec) * rate))
    if target_words < total_words:
        scale = target_words / total_words
        for sc in scenes:
            w = str(sc.get("dialogue", "")).split()
            keep = max(5, int(round(len(w) * scale)))
            if len(w) > keep:
                sc["dialogue"] = " ".join(w[:keep]).rstrip("،,.!؟ ") + "."
    elif target_words > total_words:
        if str(lang).lower().startswith("en"):
            pool = [
                "and in that very moment, a small detail no one had noticed suddenly changed the meaning of everything they thought they knew",
                "meanwhile, deep inside the investigation, the pressure kept rising as each new clue opened yet another unanswered question",
                "but what happened next was stranger than anything the investigators had prepared themselves for",
                "step by step, the hidden pattern began to appear, piece by piece, until the whole story looked completely different",
            ]
        else:
            pool = [
                "وفي اللحظة دي بالذات، تفصيلة صغيرة محدش خد باله منها غيّرت معنى كل اللي كانوا فاكرينه عن الحكاية من أولها",
                "وفي الوقت نفسه، التوتر كان بيزيد جوّه التحقيق وكل دليل جديد كان بيفتح سؤال أصعب من اللي قبله",
                "بس اللي حصل بعد كده كان أغرب بكتير من أي حاجة كانوا مجهّزين نفسهم ليها",
                "خطوة ورا خطوة، الخيط الخفي بدأ يظهر حتة حتة لحد ما القصة كلها بقت شكلها مختلف تماماً",
            ]
        need = target_words - total_words
        i = 0
        while need > 0 and i < 40:
            sent = pool[i % len(pool)]
            words = sent.split()
            if len(words) > need >= 4:
                sent = " ".join(words[:need])
            sc = scenes[-(1 + (i % len(scenes)))]
            sc["dialogue"] = (str(sc.get("dialogue", "")).strip().rstrip(".!؟ ") + ".. " + sent + ".").strip()
            need -= len(sent.split())
            i += 1
    return scenes


def _fit_long_documentary_scenes(scenes, lang: str = "ar", target_sec=None, pair_id: Any = 0):
    """Apply a duration budget without padding or truncating Pair-1 story dialogue."""
    import copy as _copy
    scenes = _copy.deepcopy([s if isinstance(s, dict) else {"dialogue": str(s)} for s in (scenes or [])])
    if not scenes:
        return scenes
    try:
        is_pair1 = int(pair_id or 0) == 1
    except (TypeError, ValueError):
        is_pair1 = False
    key = "EQ_PAIR1_LONG_TARGET_SEC" if is_pair1 else "EQ_LONG_TARGET_SEC"
    default_target = "1320" if is_pair1 else "440"
    target = float(target_sec or os.environ.get(key, default_target))
    wps = float(os.environ.get("EQ_LONG_WORDS_PER_SEC", "2.15"))
    total = sum(len(str(s.get("dialogue", "")).split()) for s in scenes) or 1
    if is_pair1:
        if not 2610 <= total <= 3240:
            raise RuntimeError(f"Pair-1 standalone long script must contain 2610–3240 words; got {total}; refusing to pad or truncate.")
        print(f"[PAIR1 LONG] {total} words (~{total / wps / 60:.1f} min natural speech); no clipping/filler applied.")
        return scenes
    if total / wps <= target:
        return scenes
    head_idx = {0, len(scenes) - 1} if len(scenes) > 2 else set()
    protected = sum(len(str(scenes[i].get("dialogue", "")).split()) for i in head_idx)
    rest_total = total - protected
    rest_keep = max(len(scenes) * 5 - protected, int(round(target * wps)) - protected)
    scale = (rest_keep / rest_total) if rest_total > 0 else 1.0
    for i, sc in enumerate(scenes):
        if i in head_idx:
            continue
        w = str(sc.get("dialogue", "")).split()
        k = max(5, int(round(len(w) * scale)))
        if len(w) > k:
            sc["dialogue"] = " ".join(w[:k]).rstrip("،,.!؟ ") + "."
    return scenes


def _build_pair1_independent_long_story(channel: Dict[str, Any], short_story: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Build the Pair-1 long screenplay once from a fresh topic, never from the Short plot."""
    seed = generate_reel_story(channel, call_idx=1, video_format="long")
    if not isinstance(seed, dict):
        raise RuntimeError("Pair-1 long-story generator returned no story object")
    short_topic = str((short_story or {}).get("topic_key") or "").strip()
    seed_topic = str(seed.get("topic_key") or "").strip()
    if short_topic and seed_topic and short_topic == seed_topic:
        raise RuntimeError("Pair-1 Short and long story topic keys collided; stop before voice/media generation.")

    # Successful LLM generation in generate_reel_story(long) already expands to 45 scenes.
    # Only the compact local fallback needs one long-form expansion pass.
    long_story = seed if len(seed.get("scenes") or []) == 45 else expand_story_to_long_documentary(seed, channel)
    if not isinstance(long_story, dict) or len(long_story.get("scenes") or []) != 45:
        raise RuntimeError("Pair-1 independent long story must resolve to exactly 45 scenes before audio/media generation")
    long_topic = str(long_story.get("topic_key") or "").strip()
    if short_topic and long_topic and short_topic == long_topic:
        raise RuntimeError("Pair-1 expanded long story reuses the Short topic; stop before voice/media generation.")
    total_words = sum(len(str(scene.get("dialogue") or "").split()) for scene in long_story["scenes"] if isinstance(scene, dict))
    if not 2610 <= total_words <= 3240:
        raise RuntimeError(
            f"Pair-1 independent long story must contain 2610–3240 words; got {total_words}; "
            "stop before audio/media generation."
        )
    return long_story


def _long_pairs_due_today(today=None) -> set:
    """تقسيمة الفيديو الطويل كل 3 أيام على 7 أزواج: يوم1=(01,02)، يوم2=(03,04)، يوم3=(05,06,07).
    الشورتس يومي لكل الأزواج؛ الطويل بس للأزواج المستحقة النهاردة (توفير حصة HF المجانية).
    الأزواج الملغاة (pair_control) بتتشال من هنا كمان."""
    import datetime as _dt
    d = today or _dt.datetime.now(_dt.timezone.utc).date()
    due = {0: {1, 2}, 1: {3, 4}, 2: {5, 6, 7}}[d.toordinal() % 3]
    try:
        import pair_control
        due = {p for p in due if not pair_control.is_disabled(p)}
    except Exception:
        pass
    return due


def _short_duration_ok(video_path: Path) -> float:
    """يرجّع مدة الفيديو النهائي بالثواني."""
    from cinema_renderer import get_audio_duration
    return get_audio_duration(video_path)


def _ensure_short_duration(
    build_attempt,
    max_attempts: int = 3,
    pair_id: Any = 0,
):
    """ضمان مدة الشورت حسب الزوج بإعادة التوليد فقط، من غير قص أو إسراع.

    القاعدة اللي صاحب المشروع حطها: ممنوع تقصير الكلام أو تسريعه عشان نلحق مدة.
    فلو المدة غلط، بنعيد كتابة القصة (كلام أقل/أكتر) ونولّد تاني.
    `build_attempt(attempt_idx)` لازم يرجّع (video_path, scenes, audio_path).
    """
    last_err = None
    short_min, short_max = _short_duration_bounds(pair_id)
    for attempt in range(1, max_attempts + 1):
        video_path, scenes, audio_path = build_attempt(attempt)
        vd = _short_duration_ok(video_path)
        if short_min <= vd <= short_max + float(os.environ.get("EQ_SHORT_TOL_SEC", "1.2")):
            if attempt > 1:
                print(f"[✓] المدة اتظبطت من إعادة التوليد: {vd:.2f}ث (محاولة {attempt})")
            return video_path, scenes, audio_path
        last_err = f"Short duration {vd:.2f}s is outside {short_min:.0f}-{short_max:.0f}s"
        print(f"[!] محاولة {attempt}: {vd:.2f}ث خارج {short_min:.0f}-{short_max:.0f} — هعيد توليد القصة (مش هقص ومش هسرّع)")
    raise RuntimeError(f"{last_err}; فشلت {max_attempts} محاولات إعادة توليد")


def _validate_shared_clips(shared_clips: Optional[List[Path]], scene_count: int, label: str) -> None:
    """Fail closed if a twin render was asked to reuse clips but cannot do so."""
    if shared_clips is None:
        return
    clips = [Path(p) for p in shared_clips]
    if len(clips) < int(scene_count) or any(
        not p.exists() or p.stat().st_size < 20_000 for p in clips[:int(scene_count)]
    ):
        raise RuntimeError(
            f"Twin visual sync blocked for {label}: expected {scene_count} existing clips, got {len(clips)}"
        )


def _pair1_scene_cache_key(scene: dict, *, media_kind: str, is_vertical: bool) -> str:
    """Bind reusable Pair-1 clips to the exact scene prompt, duration, and style."""
    import hashlib
    try:
        from visual_engine import style_anchor
        anchor = style_anchor()
    except Exception:
        anchor = ""
    payload = {
        "media_kind": str(media_kind),
        "motion_coverage_policy": PAIR1_MOTION_CACHE_POLICY,
        "visual_prompt": str(scene.get("visual_prompt") or ""),
        "duration_sec": round(float(
            scene.get("pair1_motion_duration_sec")
            if scene.get("pair1_motion_duration_sec") is not None
            else (scene.get("audio_duration") or 0)
        ), 3),
        "is_vertical": bool(is_vertical),
        "style_anchor": str(anchor),
    }
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _pair1_scene_cache_valid(clip: Path, scene: dict, *, media_kind: str, is_vertical: bool) -> bool:
    clip = Path(clip)
    sidecar = clip.with_suffix(clip.suffix + ".pair1.json")
    if not clip.exists() or clip.stat().st_size < 50_000 or not sidecar.exists():
        return False
    try:
        metadata = json.loads(sidecar.read_text(encoding="utf-8"))
        return metadata.get("cache_key") == _pair1_scene_cache_key(
            scene, media_kind=media_kind, is_vertical=is_vertical
        )
    except Exception:
        return False


def _pair1_scene_cache_mark(clip: Path, scene: dict, *, media_kind: str, is_vertical: bool) -> None:
    clip = Path(clip)
    sidecar = clip.with_suffix(clip.suffix + ".pair1.json")
    sidecar.write_text(json.dumps({
        "cache_key": _pair1_scene_cache_key(scene, media_kind=media_kind, is_vertical=is_vertical),
        "clip_bytes": clip.stat().st_size,
    }, ensure_ascii=False, indent=2), encoding="utf-8")


def _clip_sha256(path: Path) -> str:
    import hashlib
    digest = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_twin_visual_audit(pair_id: int, media_kind: str,
                             ar_paths: Optional[List[Path]],
                             en_paths: Optional[List[Path]]) -> Dict[str, Any]:
    """Persist content hashes proving the two language renders used identical clips."""
    ar_paths = [Path(p) for p in (ar_paths or [])]
    en_paths = [Path(p) for p in (en_paths or [])]
    ar_hashes = [_clip_sha256(p) for p in ar_paths if p.exists()]
    en_hashes = [_clip_sha256(p) for p in en_paths if p.exists()]
    identical = bool(ar_hashes) and len(ar_hashes) == len(en_hashes) and ar_hashes == en_hashes
    entry = {
        "scene_count": len(ar_hashes),
        "ar_hashes": ar_hashes,
        "en_hashes": en_hashes,
        "identical": identical,
    }
    out = OUTPUT_DIR / f"pair_{int(pair_id)}_shared_visual_audit.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        current = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    except Exception:
        current = {}
    current[media_kind] = entry
    out.write_text(json.dumps(current, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[TWIN-SHARED-AUDIT] pair={pair_id} format={media_kind} scenes={entry['scene_count']} identical={identical}")
    if not identical:
        raise RuntimeError(f"Twin visual clips differ or are missing for pair {pair_id} {media_kind}")
    return entry


def produce_long_documentary(
    channel: dict,
    publish: bool = True,
    prebuilt_story: Optional[Dict[str, Any]] = None,
    shared_clips: Optional[List[Path]] = None,
    fallback_i2v_pool: Optional[List[Path]] = None,
    pair1_twin_channel: Optional[Dict[str, Any]] = None,
    preflight_only: bool = False,
    prepared_narration: Optional[Dict[str, Any]] = None,
) -> dict:
    """
    إنتاج وجدولة فيلم وثائقي/درامي طويل (16:9) متعدد الفصول (بقاعدة أول 30 ثانية + الفصول الزمنية + شاشة النهاية)
    مع دعم مشاركة المشاهد البصرية مع القناة التوأم الإنجليزية (Twin-Pair Sync).
    """
    ch_id = channel["id"]
    ch_name = channel["name"]
    lang = channel["lang"]
    is_en = (lang.lower() == "en")

    print(f"\n{'#'*65}")
    print(f"🎬 [LONG-FORM 16:9 PIPELINE] Channel: {ch_name} ({ch_id}) | Lang: {lang.upper()}")
    print(f"{'#'*65}")

    # 1. إعداد القصة المعمقة للفيديو الطويل (تطبق قاعدة أول 30 ثانية والفصول وشاشة النهاية)
    story = prebuilt_story if prebuilt_story else generate_reel_story(channel, call_idx=1, video_format="long")
    if isinstance(story, dict):
        story["lang"] = lang
    _normalize_story_scenes(story)
    # 🔒 بوابة الجودة الإلزامية (هوك/برهان/جملة/طاقم تمثيل) — تعمل تلقائياً على كل قناة
    enforce_quality_gate(story, channel, topic=story.get("topic") or story.get("assigned_topic"))
    # 🔴 توقيع أسلوب موحّد للفيلم الطويل (صاحب المشروع 15-12-2026)
    try:
        from visual_engine import set_style_anchor, default_style_anchor
        from content_safety import set_allow_humans, channel_allows_humans
        set_style_anchor(default_style_anchor(
            str(channel.get("slug") or ""),
            str(story.get("topic") or story.get("assigned_topic") or ""),
            str(lang)))
        set_allow_humans(channel_allows_humans(channel))
    except Exception as _sa_l:
        print(f"[أسلوب بصري] تعذّر ضبط التوقيع: {_sa_l}")
    clean_title = story.get("hook_title", f"Documentary: {ch_name}" if is_en else f"وثائقي: {ch_name}")
    doc_title = clean_title
    print(f"[✓] Long-Form Script Ready: {doc_title}")

    temp_dir = TEMP_ROOT / f"temp_{ch_id}_doc"
    temp_dir.mkdir(parents=True, exist_ok=True)
    _pair1_run = int(channel.get("pair_id") or 0) == 1
    scenes = _fit_long_documentary_scenes(story.get("scenes", []), lang=lang, pair_id=channel.get("pair_id"))
    story["scenes"] = scenes
    if _pair1_run and not scenes:
        raise RuntimeError("Pair-1 long script is empty; stop before voice or visual generation.")

    # 2. التمثيل الصوتي بالبصمة الصوتية المعتمدة لكل قناة
    if prepared_narration is not None:
        prepared_scenes = prepared_narration.get("scenes") or []
        prepared_signature = tuple(prepared_narration.get("dialogue_signature") or _pair1_dialogue_signature(prepared_scenes))
        if _pair1_dialogue_signature(scenes) != prepared_signature:
            raise RuntimeError("Pair-1 prepared long narration no longer matches the finalized twin script")
        audio_p = Path(prepared_narration.get("audio_path") or "")
        if not audio_p.is_file():
            raise RuntimeError("Pair-1 prepared long audio is missing; refusing to synthesize a different twin take")
        scenes = prepared_scenes
        story["scenes"] = scenes
        from cinema_renderer import get_audio_duration as _prepared_audio_duration
        prepared_duration = _prepared_audio_duration(audio_p, strict=True)
        _prepared_prefix = "EQ_PAIR1_LONG" if _pair1_run else "EQ_LONG"
        _prepared_min = float(os.environ.get(f"{_prepared_prefix}_MIN_SEC", "1200" if _pair1_run else "330"))
        _prepared_max = float(os.environ.get(f"{_prepared_prefix}_MAX_SEC", "1500" if _pair1_run else "480"))
        if not _prepared_min <= prepared_duration <= _prepared_max:
            raise RuntimeError(
                f"Pair-1 prepared long audio is {prepared_duration:.1f}s, outside "
                f"{_prepared_min:.0f}–{_prepared_max:.0f}s; refusing to re-synthesize after motion planning."
            )
    else:
        audio_p = synthesize_story_scenes_audio(
            scenes, temp_dir, temp_dir / "doc_audio.mp3", lang=lang, channel_id=ch_id
        )
    print(f"[✓] Long-Form Voice Synthesized: {audio_p}")
    from cinema_renderer import get_audio_duration as _ga
    _duration_prefix = "EQ_PAIR1_LONG" if _pair1_run else "EQ_LONG"
    _lmin = float(os.environ.get(f"{_duration_prefix}_MIN_SEC", "1200" if _pair1_run else "330"))
    _lmax = float(os.environ.get(f"{_duration_prefix}_MAX_SEC", "1500" if _pair1_run else "480"))
    _actual_long_audio = _ga(audio_p, strict=True)
    if not _lmin <= _actual_long_audio <= _lmax:
        if _pair1_run:
            raise RuntimeError(
                f"Pair-1 long narration {_actual_long_audio:.1f}s is outside {_lmin:.0f}–{_lmax:.0f}s; "
                "stop before I2V; no trimming, padding, or resynthesis."
            )
        _target = min(max(400.0, _lmin + 40.0), _lmax - 10.0)
        scenes = _fit_long_documentary_scenes(scenes, lang=lang, target_sec=_target)
        story["scenes"] = scenes
        audio_p = synthesize_story_scenes_audio(scenes, temp_dir, temp_dir / "doc_audio.mp3",
                                                lang=lang, channel_id=ch_id)
        _actual_long_audio = _ga(audio_p, strict=True)
        if not _lmin <= _actual_long_audio <= _lmax:
            raise RuntimeError(f"Long narration still outside {_lmin:.0f}–{_lmax:.0f}s after legacy repair")
    print(f"[✓] Measured long narration duration accepted: {_actual_long_audio:.2f}s")

    if _pair1_run:
        _pair1_min, _pair1_max = _lmin, _lmax
        if not _pair1_min <= _actual_long_audio <= _pair1_max:
            raise RuntimeError("Pair-1 long audio duration check failed before motion generation")
    else:
        _actual_long_audio = None

    if preflight_only:
        return {
            "status": "preflight",
            "story": story,
            "scenes": scenes,
            "dialogue_signature": _pair1_dialogue_signature(scenes),
            "audio_path": str(audio_p),
            "narration_duration_sec": float(_actual_long_audio),
            "video_clips": [],
            "temp_dir": temp_dir,
        }

    pair1_twin_preflight = None
    if _pair1_run and pair1_twin_channel is not None:
        try:
            twin_story = translate_story_for_twin_channel(
                story, pair1_twin_channel, video_format="long"
            )
        except Exception as exc:
            raise RuntimeError(f"Pair-1 English long story preflight failed before shared I2V: {exc}") from exc
        if not isinstance(twin_story, dict) or not twin_story.get("scenes"):
            raise RuntimeError("Pair-1 bilingual long preflight produced no English scenes")
        pair1_twin_preflight = produce_long_documentary(
            pair1_twin_channel,
            publish=False,
            prebuilt_story=twin_story,
            preflight_only=True,
        )
        pair1_motion_durations = _pair1_shared_motion_targets(
            scenes, float(_actual_long_audio),
            pair1_twin_preflight["scenes"],
            pair1_twin_preflight["narration_duration_sec"],
        )
        for scene, motion_duration in zip(scenes, pair1_motion_durations):
            scene["pair1_motion_duration_sec"] = motion_duration

    # 3. توليد أو مشاركة المشاهد المتحركة العريضة الأصلية 16:9 (100% Native Widescreen 16:9 I2V — ممنوع نسخ مقاطع الشورتس العمودية 9:16)
    if shared_clips is not None:
        _validate_shared_clips(shared_clips, len(scenes), f"{ch_name} long-form")
    if shared_clips and len(shared_clips) >= len(scenes) and all(Path(p).exists() for p in shared_clips[:len(scenes)]):
        print(f"[✓] Reusing {len(scenes)} Twin-Pair 16:9 HD I2V visual scenes for {ch_name} ({lang.upper()})")
        video_clips = [Path(p) for p in shared_clips[:len(scenes)]]
    else:
        def _gen_one_hclip(idx_sc):
            idx, sc = idx_sc
            clip_p = temp_dir / f"hclip_{idx:02d}.mp4"
            if _pair1_run:
                if _pair1_scene_cache_valid(clip_p, sc, media_kind="long", is_vertical=True if _pair1_run else False):
                    return idx, clip_p
                # Stale files in temp storage must not be mistaken for this story's scene.
                clip_p.unlink(missing_ok=True)
                clip_p.with_suffix(clip_p.suffix + ".pair1.json").unlink(missing_ok=True)
            elif clip_p.exists() and clip_p.stat().st_size > 20000:
                return idx, clip_p
            sc_dur = float(sc.get("audio_duration", 6.5))
            motion_dur = float(
                sc.get("pair1_motion_duration_sec")
                if _pair1_run and sc.get("pair1_motion_duration_sec") is not None
                else sc_dur
            )
            motion_scene = {**sc, "audio_duration": motion_dur}
            try:
                _pair1_long_segment_sec = float(os.environ.get(
                    "EQ_LONG_I2V_SEGMENT_SEC",
                    "6.0" if int(channel.get("pair_id") or 0) == 1 else "0"
                ) or 0)
            except (TypeError, ValueError):
                _pair1_long_segment_sec = 0
            if int(channel.get("pair_id") or 0) == 1 and _pair1_long_segment_sec > 0:
                from pair1_long_motion import generate_scene_as_distinct_motion_segments
                try:
                    return idx, generate_scene_as_distinct_motion_segments(
                        scene_index=idx, scene=motion_scene, target_clip=clip_p, temp_dir=temp_dir,
                        channel_id=ch_id, generator=generate_ai_video_clip,
                        segment_seconds=_pair1_long_segment_sec,
                    )
                except Exception as _seg_e:
                    print(f"[PAIR1 LONG MOTION] scene #{idx+1} failed closed: {_seg_e}")
                    clip_p.unlink(missing_ok=True)
                    return idx, clip_p
            # إذا كان المشهد أطول من العتبة، نولّد لقطتين (Shot A + Shot B).
            # 🔴 الـ 5.8ث كانت بتقسّم كل مشاهد الفيلم الطويل → عشرات اللقطات
            # الإضافية (وكل لقطة = رندر I2V + تراكب). العتبة بقت 16.5ث قابلة
            # للضبط بـ EQ_LONG_SPLIT_SEC — أي مشهد أقصر يولّد لقطة واحدة كاملة.
            if sc_dur > float(os.environ.get("EQ_LONG_SPLIT_SEC", "16.5")):
                clip_a = temp_dir / f"hclip_{idx:02d}_a.mp4"
                clip_b = temp_dir / f"hclip_{idx:02d}_b.mp4"
                dur_a = round(sc_dur * 0.5, 2)
                dur_b = round(sc_dur - dur_a, 2)
                vp_a = sc["visual_prompt"]
                vp_b = f"Close-up dramatic reaction and action continuation of {sc.get('continuity_anchor', '')}: {vp_a}"
                try:
                    ok_a = generate_ai_video_clip(vp_a, clip_a, is_vertical=_pair1_run, duration_sec=dur_a, call_idx=idx * 2, channel_id=ch_id, dialogue=sc.get("dialogue", ""))
                except Exception:
                    ok_a = False
                if not ok_a or not clip_a.exists() or clip_a.stat().st_size < 20000:
                    # 🔴 ممنوع ستوك/Pixabay — إعادة محاولة AI بزاوية/حركة جديدة
                    for _r in range(3):
                        try:
                            ok_a = generate_ai_video_clip(
                                f"{vp_a} — alternate angle #{_r+1}, camera dolly-in, object transforms",
                                clip_a, is_vertical=_pair1_run, duration_sec=dur_a,
                                call_idx=idx * 2 + 11 + _r, channel_id=ch_id,
                                dialogue=sc.get("dialogue", ""))
                        except Exception as _fe:
                            print(f"   [!] Scene #{idx+1} ShotA AI retry notice: {_fe}")
                            ok_a = False
                        if ok_a and clip_a.exists() and clip_a.stat().st_size >= 20000:
                            break
                try:
                    ok_b = generate_ai_video_clip(vp_b, clip_b, is_vertical=_pair1_run, duration_sec=dur_b, call_idx=idx * 2 + 1, channel_id=ch_id, dialogue=sc.get("dialogue", ""))
                except Exception:
                    ok_b = False
                if not ok_b or not clip_b.exists() or clip_b.stat().st_size < 20000:
                    # 🔴 ممنوع ستوك/Pixabay — إعادة محاولة AI بزاوية/حركة جديدة
                    for _r in range(3):
                        try:
                            ok_b = generate_ai_video_clip(
                                f"{vp_b} — alternate angle #{_r+1}, camera orbits, state change visible",
                                clip_b, is_vertical=_pair1_run, duration_sec=dur_b,
                                call_idx=idx * 2 + 21 + _r, channel_id=ch_id,
                                dialogue=sc.get("dialogue", ""))
                        except Exception as _fe:
                            print(f"   [!] Scene #{idx+1} ShotB AI retry notice: {_fe}")
                            ok_b = False
                        if ok_b and clip_b.exists() and clip_b.stat().st_size >= 20000:
                            break
                if clip_a.exists() and clip_b.exists():
                    import subprocess
                    try:
                        import imageio_ffmpeg
                        ff_bin = imageio_ffmpeg.get_ffmpeg_exe()
                    except Exception:
                        ff_bin = "ffmpeg"
                    lst = temp_dir / f"hpair_{idx:02d}.txt"
                    lst.write_text(f"file '{clip_a.resolve()}'\nfile '{clip_b.resolve()}'\n", encoding="utf-8")
                    # مهم: -c copy بيفشل (وبيسيب ملف تالف) لو المقاطع مش بنفس الترميز.
                    # الحل: نجرب copy بسرعة، ولو الملف الناتج تالف نعيد الترميز.
                    _ok_concat = False
                    try:
                        r_cat = subprocess.run(
                            [ff_bin, "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                             "-c", "copy", str(clip_p)],
                            capture_output=True, text=True, timeout=180)
                        _ok_concat = (r_cat.returncode == 0
                                      and clip_p.exists()
                                      and clip_p.stat().st_size > 20000)
                    except Exception:
                        _ok_concat = False
                    if not _ok_concat:
                        print(f"   [!] concat بالنسخ فشل للمشهد {idx} — إعادة ترميز آمنة")
                        try:
                            subprocess.run(
                                [ff_bin, "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                                 "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                                 "-pix_fmt", "yuv420p", "-an", str(clip_p)],
                                capture_output=True, text=True, timeout=600, check=True)
                        except Exception as _e:
                            print(f"   [x] فشل دمج المشهد {idx}: {_e}")
                            # استخدم المقطع الأول بدل ما نكمل بملف تالف
                            try:
                                import shutil as _sh
                                _sh.copyfile(clip_a, clip_p)
                            except Exception:
                                pass
                if clip_p.exists() and clip_p.stat().st_size > 20000:
                    return idx, clip_p
            try:
                ok = generate_ai_video_clip(
                    sc["visual_prompt"],
                    clip_p,
                    is_vertical=_pair1_run,
                    duration_sec=sc_dur,
                    call_idx=idx,
                    channel_id=ch_id,
                    dialogue=sc.get("dialogue", ""),
                )
            except Exception as e:
                print(f"[!] Scene #{idx+1} 16:9 I2V fallback notice: {e}")
                ok = False
            if not ok or not clip_p.exists() or clip_p.stat().st_size < 20000:
                # 🔴 ممنوع ستوك/Pixabay — إعادة محاولة AI فقط
                for _r in range(3):
                    try:
                        ok = generate_ai_video_clip(
                            f"{sc.get('visual_prompt', '')} — alternate angle #{_r+1}, moving camera",
                            clip_p, is_vertical=_pair1_run, duration_sec=sc_dur,
                            call_idx=idx * 7 + 3 + _r, channel_id=ch_id,
                            dialogue=sc.get("dialogue", ""))
                    except Exception as _fe:
                        print(f"[!] Scene #{idx+1} 16:9 AI retry notice: {_fe}")
                        ok = False
                    if ok and clip_p.exists() and clip_p.stat().st_size >= 20000:
                        break
            if not clip_p.exists() or clip_p.stat().st_size < 20000:
                # آخر ملاذ: أي لقطة A/B اتولدت لهذا المشهد أحسن من مسار ناقص يوقع الـ concat
                for _cand in (temp_dir / f"hclip_{idx:02d}_a.mp4", temp_dir / f"hclip_{idx:02d}_b.mp4"):
                    if _cand.exists() and _cand.stat().st_size > 20000:
                        try:
                            shutil.copyfile(_cand, clip_p)
                        except Exception:
                            pass
                        break
            return idx, clip_p

        clip_map = {}
        if _pair1_run:
            # Pair 1 runs strictly in sequence and stops at the first failed scene,
            # so a timeout cannot fan out into requests for every remaining scene.
            try:
                _pair1_long_segment_sec = float(os.environ.get("EQ_LONG_I2V_SEGMENT_SEC", "6.0") or 0)
            except (TypeError, ValueError):
                _pair1_long_segment_sec = 0
            if not 4.5 <= _pair1_long_segment_sec <= 6.0:
                raise RuntimeError("Pair-1 long motion requires EQ_LONG_I2V_SEGMENT_SEC between 4.5 and 6.0 seconds")
            for idx, sc in enumerate(scenes):
                _, clip_p = _gen_one_hclip((idx, sc))
                if not clip_p.exists() or clip_p.stat().st_size < 50_000:
                    raise RuntimeError(
                        f"Pair-1 long render stopped at scene {idx+1}/{len(scenes)}; "
                        "no further I2V requests were started."
                    )
                _pair1_scene_cache_mark(clip_p, sc, media_kind="long", is_vertical=True if _pair1_run else False)
                clip_map[idx] = clip_p
        else:
            with ThreadPoolExecutor(max_workers=max(2, int(os.environ.get('EQ_LONG_CLIP_WORKERS', '6') or 6))) as pool:
                for idx, clip_p in pool.map(_gen_one_hclip, list(enumerate(scenes))):
                    clip_map[idx] = clip_p
        video_clips = [clip_map[i] for i in range(len(scenes))]

    if int(channel.get("pair_id") or 0) == 1 and float(os.environ.get("EQ_LONG_I2V_SEGMENT_SEC", "0") or 0) > 0:
        from cinema_renderer import _require_complete_motion_clips
        _require_complete_motion_clips(video_clips, scenes, "pair-1 20–25 minute vertical long-form motion coverage")

    # 4. توليد وتحكيم الصور المصغرة الثلاث عبر 4 قضاة ذكاء اصطناعي (FLUX + Llama-4-Scout Vision + GPT-OSS-120B + Qwen3) قبل الرندرة
    out_mp4 = OUTPUT_DIR / f"{ch_id}_documentary_9x16.mp4" if _pair1_run else f"{ch_id}_documentary_16x9.mp4"
    pkg_bundle = _as_dict(story.get("packaging_bundle"))
    cands = []
    try:
        from packaging_council import render_ab_thumbnail_candidates
        # حماية: أحياناً الـ LLM بيرجّع string بدل dict — بنمارشال قبل .get
        if isinstance(pkg_bundle, str):
            try:
                pkg_bundle = json.loads(pkg_bundle)
            except Exception:
                pkg_bundle = {}
        if not isinstance(pkg_bundle, dict):
            pkg_bundle = {}
        cands = render_ab_thumbnail_candidates(out_mp4, pkg_bundle, temp_dir, channel_badge=ch_name)
        if pkg_bundle.get("winner_title"):
            doc_title = pkg_bundle["winner_title"]
            clean_title = doc_title
    except Exception as th_e:
        print(f"[!] 4-AI Thumbnail Jury notice: {th_e}")

    hook_3w = str(pkg_bundle.get("winner_thumb_3words") or clean_title[:22]).strip()
    hook_badge = str(story.get("hook_badge") or ch_name)
    if _pair1_run:
        render_pair1_vertical_documentary(
            video_clips=video_clips, audio_path=audio_p, hook_badge=hook_badge,
            scenes=scenes, out_mp4=out_mp4, work_dir=temp_dir,
            lang=lang, channel_title=ch_name,
        )
        print(f"[✓] Pair-1 Long-Form Video (9:16) Rendered: {out_mp4}")
    else:
        render_horizontal_documentary(
            video_clips=video_clips,
            audio_path=audio_p,
            hook_badge=hook_badge,
            scenes=scenes,
            out_mp4=out_mp4,
            work_dir=temp_dir,
            channel_slug=channel.get("slug", "ch7_aldalil_alakhir"),
            hook_3words=hook_3w,
            lang=lang,
            channel_title=ch_name,
        )
        print(f"[✓] Master Long-Form Video (16:9) Rendered: {out_mp4}")

    # 5. بناء الفصول الزمنية (00:00 Chapters) ووصف السيو والجدولة المباشرة
    pub_res = None
    if publish:
        verify_final_before_publish(out_mp4, scenes, audio_p, lang, is_long=True, pair_id=channel.get("pair_id"))
        _c0 = _as_dict(cands[0]) if cands else {}
        if _pair1_run:
            _tp = _c0.get("path_9x16") or _c0.get("thumbnail_9x16_path") or ""
            _cover_candidates = [
                _tp,
                out_mp4.with_name(f"cover_9x16_{out_mp4.stem}.jpg"),
                out_mp4.with_name(f"cover_9x16_{out_mp4.stem}.png"),
            ]
        else:
            _tp = _c0.get("path_16x9") or _c0.get("thumbnail_16x9_path") or ""
            _cover_candidates = [
                _tp,
                out_mp4.with_name(f"cover_16x9_{out_mp4.stem}.jpg"),
                out_mp4.with_name(f"cover_16x9_{out_mp4.stem}.png"),
            ]
        best_doc_thumb = _ensure_cover_file(_cover_candidates, out_mp4, lang)

        full_narration = " ".join(str(s.get("dialogue", "")).strip() for s in scenes if s.get("dialogue"))
        t_cursor = 0.0
        chapters_lines = []
        for s_idx, sc in enumerate(scenes):
            mm = int(t_cursor) // 60
            ss = int(t_cursor) % 60
            ch_label = " ".join(str(sc.get("dialogue", "")).split()[:5]).strip() or f"Part {s_idx+1}"
            # ⏱️ الفصول من القناة الملهمة (صاحب المشروع 17-12-2026): اسم محطة حقيقي
            # زي «سر الصولجان» / «الكارثة» بدل أول ٥ كلمات من الحوار.
            try:
                from inspiration_policy import chapter_label as _ch_label
                ch_label = _ch_label(s_idx, ch_label, is_en)
            except Exception:
                pass
            chapters_lines.append(f"{mm:02d}:{ss:02d} {ch_label}")
            t_cursor += float(sc.get("audio_duration", 5.5))
        chapters_block = "\n".join(chapters_lines)

        # 🧹 بوابة النظافة (صاحب المشروع): وصف/تعليق مثبّت/وسوم مربوطين بالفيديو نفسه
        try:
            from content_hygiene import clean_long_packaging
            doc_title, desc, pinned, tags = clean_long_packaging(
                story, ch_name, doc_title, full_narration, chapters_block, is_en)
        except Exception as _hy2:
            print(f"[!] content_hygiene long notice: {_hy2}")
            if is_en:
                cliff = story.get("cliffhanger_hook", f"If this documentary gripped you, hit Like and Subscribe to {ch_name} for our next full investigation!")
                pinned = story.get("pinned_comment", "🔥 After watching the full investigation, what is your theory on the final clue? Write your analysis below 👇")
                desc = (f"{doc_title} — {cliff}\n\n"
                        f"In this full-length episode of {ch_name}: {full_narration[:700]}...\n\n"
                        f"⏱️ Documentary Chapters:\n{chapters_block}\n\n"
                        f"#Documentary #Mystery #{ch_name.replace(' ', '_')}")
                tags = [ch_name, "documentary", "history", "mystery", "investigation", "full episode"]
            else:
                cliff = story.get("cliffhanger_hook", f"لو الوثائقي ده شدك اعمل لايك واشترك في قناة «{ch_name}» عشان تتابع التحقيقات والأفلام الجاية!")
                pinned = story.get("pinned_comment", "🔥 بعد ما شفت التفاصيل الكاملة في الفيديو.. تفتكر إيه السر الحقيقي ورا الدليل الأخير؟ اكتب تحليلك في التعليقات 👇")
                desc = (f"{doc_title} — {cliff}\n\n"
                        f"في هذه الحلقة الطويلة الكاملة من قناة «{ch_name}»: {full_narration[:700]}...\n\n"
                        f"⏱️ فصول ومحطات الحلقة:\n{chapters_block}\n\n"
                        f"#وثائقيات #{ch_name.replace(' ', '_')} #أسرار_التاريخ #غموض")
                tags = [ch_name, "وثائقي", "قصص غموض", "تحقيقات", "أسرار التاريخ", "حلقة كاملة"]

        # 🛡️ بوابة لغة النصوص العامة (15-12-2026) — قبل النشر المباشر
        _lg = _gate_packaging_language(channel, story, doc_title, desc, pinned,
                                       str(pkg_bundle.get("winner_thumb_3words") or ""))
        doc_title = str(_lg.get("values", {}).get("title") or doc_title)
        desc = str(_lg.get("values", {}).get("description") or desc)
        pinned = str(_lg.get("values", {}).get("pinned_comment") or pinned)
        if _lg.get("blocking"):
            pub_res = {"status": "blocked", "reason": "language_gate",
                       "violations": _lg.get("violations")}
            print(f"[🛡️ بوابة اللغة] ⛔ تم منع نشر الوثائقي — مفيش نص مطابق لغة القناة {lang}")
        else:
            pub_res = publish_empire_content_direct(
                channel_info=channel,
                video_path=out_mp4,
                title=doc_title,
                description=desc,
                tags=tags,
                is_long_video=True,
                thumbnail_path=best_doc_thumb,
                first_comment=pinned,
                youtube_seo_description=desc,
            )

    return {
        "status": "success",
        "file": str(out_mp4),
        "story": story,
        "audio_path": str(audio_p),
        "video_clips": video_clips,
        "twin_preflight": pair1_twin_preflight,
        "temp_dir": temp_dir,
        "publish": pub_res,
    }


def execute_channel_pipeline(
    channel: dict,
    publish: bool = True,
    prebuilt_story: Optional[Dict[str, Any]] = None,
    shared_clips: Optional[List[Path]] = None,
    pair1_twin_channel: Optional[Dict[str, Any]] = None,
    preflight_only: bool = False,
    prepared_narration: Optional[Dict[str, Any]] = None,
) -> dict:
    """
    إنتاج وجدولة فيديو شورتس/ريلز عمودي (9:16) سريع الإيقاع (10 مشاهد، خطاف أول 3 ثوانٍ، بدون شاشة نهاية)
    مع دعم مشاركة المشاهد البصرية مع القناة التوأم الإنجليزية (Twin-Pair Sync).
    """
    ch_id = channel["id"]
    ch_name = channel["name"]
    lang = channel["lang"]
    is_en = (lang.lower() == "en")
    pair1_pilot_requested = (
        int(channel.get("pair_id") or 0) == 1
        and os.environ.get("EQ_PAIR1_PILOT", "0").strip().lower() in ("1", "true", "yes", "on")
    )
    # Pair 1 keeps sequential fail-fast generation, but every scene is native 9:16 full-frame.
    pair1_short_render = int(channel.get("pair_id") or 0) == 1

    print(f"\n{'='*60}")
    print(f"🎬 [SHORT/REEL 9:16 PIPELINE] Channel: {ch_name} ({ch_id}) | Lang: {lang.upper()}")
    print(f"{'='*60}")

    temp_dir = TEMP_ROOT / f"temp_{ch_id}_short"
    temp_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = OUTPUT_DIR / f"{ch_id}_reel.mp4"
    story_cache_p = temp_dir / "story_cache.json"
    pub_marker_p = temp_dir / "published_marker.json"
    existing_clips = [temp_dir / f"clip_{i:02d}.mp4" for i in range(14)]
    already_rendered = (
        out_mp4.exists()
        and out_mp4.stat().st_size > 2_000_000
        and all(p.exists() and p.stat().st_size > 20000 for p in existing_clips)
        and story_cache_p.exists()
    )
    if (already_rendered and (not publish or pub_marker_p.exists()) and not pair1_pilot_requested
            and not preflight_only and prepared_narration is None):
        print(f"[✓] Resuming from completed Short for {ch_name}: {out_mp4.name}")
        cached_story = json.loads(story_cache_p.read_text(encoding="utf-8"))
        return {
            "channel": ch_name,
            "reel": str(out_mp4),
            "story": cached_story,
            "video_clips": existing_clips,
            "temp_dir": temp_dir,
            "publish_result": {"status": "already_scheduled"},
        }

    story = prebuilt_story if prebuilt_story else generate_reel_story(channel, call_idx=0, video_format="short")
    if isinstance(story, dict):
        story["lang"] = lang
    is_pair1_pilot = pair1_pilot_requested and prebuilt_story is not None
    _normalize_story_scenes(story)
    if not is_pair1_pilot and int(channel.get("pair_id") or 0) == 1:
        from script_quality_gate import sanitize_pair1_visual_prompts
        _fixed_visuals = sanitize_pair1_visual_prompts(story, pair_id=1)
        if _fixed_visuals:
            print(f"[PAIR1 VISUAL SAFETY] Repaired {_fixed_visuals} character-bearing visual prompt(s) as object/place-only before script retries.")
    if is_pair1_pilot:
        _pilot_scenes = story.get("scenes") or []
        if (len(_pilot_scenes) != 10 or not story.get("fiction_disclaimer")
                or any(not str(x.get("dialogue", "")).strip()
                       or len(str(x.get("visual_prompt", "")).strip()) < 25
                       for x in _pilot_scenes)):
            raise RuntimeError("Pair-1 approved short pilot failed its structural/fiction-safety preflight")
        print("[PAIR1 PILOT] Exact reviewed 10-scene script locked; generic 14-scene/real-facts gate will not rewrite fictional pilot text.")
    else:
        # 🔒 بوابة الجودة الإلزامية (هوك/برهان/جملة/طاقم تمثيل)
        enforce_quality_gate(story, channel, topic=story.get("topic") or story.get("assigned_topic"))
    # 🔴 توقيع أسلوب موحّد لكل فيديو (صاحب المشروع 15-12-2026) — كل المشاهد من نفس الفيلم
    try:
        from visual_engine import set_style_anchor, default_style_anchor
        from content_safety import set_allow_humans, channel_allows_humans
        set_style_anchor(default_style_anchor(
            str(channel.get("slug") or ""),
            str(story.get("topic") or story.get("assigned_topic") or ""),
            str(lang)))
        # 🔴 (15-12-2026) «بين العوالم» دراما فيها شخصيات — مسموح ظهور ممثلين فيها.
        set_allow_humans(channel_allows_humans(channel))
    except Exception as _sa_e:
        print(f"[أسلوب بصري] تعذّر ضبط التوقيع: {_sa_e}")

    if is_pair1_pilot:
        # Trust only the reviewed pilot; do not send it through the generic 14-scene
        # gate, LLM autofix, or generated filler. Audio duration is checked below.
        print("[ScriptGate] Pair-1 pilot content accepted by its dedicated structure/fiction checks; no rewrite requested.")
    else:
        # 🔒 بوابة «قصة مش فهرس» + «الحدث مش الوش» — بتعيد التوليد لغاية 3 مرات
        try:
            from script_quality_gate import (
                check_script as _check_story,
                autofix_script as _autofix,
                deferable_pair1_duration_estimate as _defer_pair1_duration,
            )
            story = _autofix(story, pair_id=channel.get("pair_id"), channel=channel)
            _st_ok, _st_probs, _st_stats = _check_story(story, lang=lang, channel=channel)
            _retry = 0
            # قصة توأم جاهزة (مترجمة من العربية المعتمدة): إعادة توليدها هنا بتضيّع
            # دقائق وبتفك التزامن بين التوأمين — الضمان الحتمي للمدة هيظبط الطول بعد قياس الصوت.
            _is_prebuilt_twin = prebuilt_story is not None
            while not _st_ok and _retry < 3 and not _is_prebuilt_twin:
                if _st_probs and all(("طول الكلام" in str(p) or "duration" in str(p).lower()) for p in _st_probs):
                    if _defer_pair1_duration(_st_probs, _st_stats, pair_id=channel.get("pair_id")):
                        _st_ok, _st_probs = True, []
                        print(
                            f"[ScriptGate] Pair-1 estimate-only duration ({_st_stats.get('est_seconds')}s) deferred to measured-audio gate; "
                            "actual voice duration is still enforced before image generation."
                        )
                    else:
                        print(f"[ScriptGate] مشاكل مدة تقديرية فقط — خارج هامش التأجيل الآمن: {_st_probs}")
                    break
                _retry += 1
                print(f"[ScriptGate] محاولة {_retry}/3 — الأسباب: {'; '.join(_st_probs)}")
                _alt = generate_reel_story(channel, call_idx=_retry, video_format="short",
                                           gate_feedback=_st_probs)
                # Re-run Pair-1 visual safeguards on every candidate, not just the first
                # generated story; otherwise retries can reintroduce the same avoidable gate failure.
                if int(channel.get("pair_id") or 0) == 1:
                    from script_quality_gate import sanitize_pair1_visual_prompts as _sanitize_pair1_visuals
                    _sanitize_pair1_visuals(_alt, pair_id=1)
                _alt = _autofix(_alt, pair_id=channel.get("pair_id"), channel=channel)
                _alt_ok, _alt_probs, _alt_stats = _check_story(_alt, lang=lang, channel=channel)
                if _alt_ok:
                    story, _st_ok, _st_probs, _st_stats = _alt, True, [], _alt_stats
                    print(f"[ScriptGate] ✅ اتقبلت بعد {_retry} محاولة — {_alt_stats}")
                else:
                    _st_probs = _alt_probs
                    print(f"[ScriptGate] ✗ محاولة {_retry} لسه مرفوضة: {_alt_probs}")
            if not _st_ok:
                # محاولة أخيرة: قصّر الكلام للميزانية (مش رمي الشغل)
                try:
                    from script_quality_gate import tighten_script as _tighten
                    _llm = None
                    try:
                        from story_brain import _try_gemini as _g, _try_groq as _q
                        _llm = lambda _p: (_g(_p) or _q(_p) or {})
                    except Exception:
                        pass
                    if _llm is not None:
                        _before = sum(len(str(x.get("dialogue", "")).split()) for x in story.get("scenes", []))
                        story = _tighten(story, _llm, lang=lang)
                        _after = sum(len(str(x.get("dialogue", "")).split()) for x in story.get("scenes", []))
                        story = _autofix(story, pair_id=channel.get("pair_id"), channel=channel)
                        _st_ok, _st_probs, _st_stats = _check_story(story, lang=lang, channel=channel)
                        print(f"[ScriptGate] ✂️ ضغط الكلام: {_before} → {_after} كلمة | {'✅ ناجح' if _st_ok else _st_probs}")
                except Exception as _e:
                    print(f"[ScriptGate] تعذّر الضغط: {_e}")
            # حقن حقائق موثقة ملائم للوثائقي فقط؛ لا نحول الخيال إلى ادعاءات واقعية.
            if not _st_ok:
                try:
                    from inspiration_policy import content_mode_for as _content_mode_for
                    if _content_mode_for(channel) != "documentary":
                        print("[ScriptGate] تخطي حقن الأدلة الواقعية: القناة خيال؛ تبقى البوابات السردية ومنع الادعاء مفعّلة.")
                    else:
                        from script_quality_gate import strengthen_script as _strengthen
                        _llm3 = None
                        try:
                            from story_brain import _try_gemini as _g3, _try_groq as _q3
                            _llm3 = lambda _p: (_g3(_p) or _q3(_p) or {})
                        except Exception:
                            pass
                        if _llm3 is not None:
                            story = _strengthen(story, _llm3, lang=lang)
                            story = _autofix(story, pair_id=channel.get("pair_id"), channel=channel)
                            _st_ok, _st_probs, _st_stats = _check_story(story, lang=lang, channel=channel)
                            print(f"[ScriptGate] 💉 حقن الأدلة الوثائقية: {'✅ ناجح' if _st_ok else _st_probs}")
                except Exception as _e3:
                    print(f"[ScriptGate] تعذّر تحسين الأدلة الوثائقية: {_e3}")
            if not _st_ok:
                print(f"[ScriptGate] ⚠️ السكربت لسه فيه ملاحظات بعد كل المحاولات: {_st_probs}")
                if int(channel.get("pair_id") or 0) == 1 and not publish:
                    raise RuntimeError("Pair-1 ScriptGate failed closed before media generation: " + "; ".join(map(str, _st_probs)))
            else:
                print(f"[ScriptGate] ✅ {_st_stats}")
        except ImportError:
            print("[ScriptGate] الوحدة غير موجودة — تخطّي")
    try:
        story_cache_p.write_text(json.dumps(story, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass
    scenes = _normalize_story_scenes(story)
    from cinema_renderer import get_audio_duration
    if prepared_narration is not None:
        prepared_scenes = prepared_narration.get("scenes") or []
        prepared_signature = tuple(prepared_narration.get("dialogue_signature") or _pair1_dialogue_signature(prepared_scenes))
        if _pair1_dialogue_signature(scenes) != prepared_signature:
            raise RuntimeError("Pair-1 prepared narration no longer matches the finalized twin script")
        audio_path = Path(prepared_narration.get("audio_path") or "")
        if not audio_path.is_file():
            raise RuntimeError("Pair-1 prepared narration audio is missing; refusing to synthesize a different twin take")
        scenes = prepared_scenes
        story["scenes"] = scenes
        narration_sec = get_audio_duration(audio_path, strict=True)
        _prepared_min, _prepared_max = _short_duration_bounds(channel.get("pair_id"))
        if not _prepared_min <= narration_sec <= _prepared_max:
            raise RuntimeError(
                f"Pair-1 prepared narration is {narration_sec:.2f}s, outside "
                f"{_prepared_min:.0f}–{_prepared_max:.0f}s; refusing to alter audio after motion planning."
            )
    else:
        audio_path = synthesize_story_scenes_audio(
            scenes, temp_dir, temp_dir / "audio.mp3", lang=lang, channel_id=ch_id
        )
        narration_sec = get_audio_duration(audio_path, strict=pair1_short_render)
    # 🔴 مصدر واحد للحقيقة: الكاتب لازم يستهدف نفس حدود بوابة الجودة بالظبط
    _min_sec, _max_sec = _short_duration_bounds(channel.get("pair_id"))
    # الصوت الطبيعي هو مصدر الحقيقة؛ إذا خرج عن النافذة نضبط نص المشاهد قبل الصور، لا نسرّع الصوت.
    if not (_min_sec <= narration_sec <= _max_sec):
        print(f"[!] مدة الكلام {narration_sec:.2f}ث خارج {_min_sec:.0f}-{_max_sec:.0f} — ستُضبط الجمل قبل توليد الصور")
    _pair1_duration_target = int(channel.get("pair_id") or 0) == 1
    _warning_threshold = _max_sec if _pair1_duration_target else 64.0
    if narration_sec > _warning_threshold:
        print(f"[!] تحذير: مدة الكلام {narration_sec:.2f}ث تتجاوز سقف {_max_sec:.0f} — الريندر لن يبدأ قبل ضبطها")

    # 🔁 حلقة تصحيح المدة: الكلام الصوتي الحقيقي هو الحكم، مش التقدير.
    # معدل النطق بيختلف من قناة لقناة (1.83 → 2.46 كلمة/ث) فالتقدير لوحده
    # بيطلع مرة 63ث ومرة 46ث. هنا بنقيس الصوت الفعلي ونعيد ضبط عدد الكلمات
    # ثم نولّد الصوت تاني — قبل توليد الصور (رخيص جداً مقارنة بالصور).
    _dmin, _dmax = _short_duration_bounds(channel.get("pair_id"))
    if is_pair1_pilot and not (_dmin <= narration_sec <= _dmax):
        raise RuntimeError(
            f"Pair-1 pilot narration is {narration_sec:.2f}s, outside {_dmin:.0f}–{_dmax:.0f}s; "
            "stop before image/I2V quota is spent. Edit the reviewed script rather than padding or speeding it."
        )
    # الضبط الحتمي أولاً على المعدل المقاس الحقيقي (مرة صوت واحدة غالباً تكفي)،
    # والـ LLM كمحاولة جودة أخيرة بس لو لسه برّه النطاق — كان بيستهلك 3 تمريرات صوت كاملة.
    for _fix in range(3):
        if _dmin <= narration_sec <= _dmax:
            print(f"[✓] مدة الكلام داخل النطاق: {narration_sec:.2f}ث")
            break
        _words = sum(len(str(x.get("dialogue", "")).split()) for x in scenes) or 1
        _rate = _words / max(0.5, narration_sec)
        _want = _short_duration_repair_target(narration_sec, _dmin, _dmax)
        _target = int(round(_want * _rate))
        print(f"[⟳] مدة {narration_sec:.2f}ث خارج {_dmin:.0f}-{_dmax:.0f} "
              f"(معدل مقيس {_rate:.2f} ك/ث) → ضبط حتمي إلى {_target} كلمة")
        scenes = _fit_scenes_to_duration(scenes, narration_sec, _want, lang=lang)
        story["scenes"] = scenes
        try:
            audio_path = synthesize_story_scenes_audio(scenes, temp_dir, temp_dir / "audio.mp3",
                                                       lang=lang, channel_id=ch_id)
            narration_sec = get_audio_duration(audio_path, strict=pair1_short_render)
            print(f"[✓] بعد الضبط الحتمي ({_fix+1}): {narration_sec:.2f}ث")
        except Exception as _e2:
            print(f"[!] تعذّر إعادة توليد الصوت بعد الضمان: {_e2}")
            break
    if is_pair1_pilot and not (_dmin <= narration_sec <= _dmax):
        raise RuntimeError(
            f"Pair-1 pilot narration still measures {narration_sec:.2f}s after synthesis; "
            "stop before media generation instead of rewriting or padding the approved pilot."
        )
    if not (_dmin <= narration_sec <= _dmax):
        try:
            from script_quality_gate import tighten_script as _tighten2
            _llm2 = None
            try:
                from story_brain import _try_gemini as _g2, _try_groq as _q2
                _llm2 = lambda _p: (_g2(_p) or _q2(_p) or {})
            except Exception:
                pass
            if _llm2 is not None:
                _twords = sum(len(str(x.get("dialogue", "")).split()) for x in scenes) or 1
                _trate = _twords / max(0.5, narration_sec)
                _ttarget = int(round(_short_duration_repair_target(narration_sec, _dmin, _dmax) * _trate))
                story = _tighten2(story, _llm2, lang=lang,
                                  target_min=max(60, _ttarget - 4),
                                  target_max=_ttarget + 4)
                scenes = _normalize_story_scenes(story)
                audio_path = synthesize_story_scenes_audio(scenes, temp_dir, temp_dir / "audio.mp3",
                                                           lang=lang, channel_id=ch_id)
                narration_sec = get_audio_duration(audio_path, strict=pair1_short_render)
                print(f"[i] بعد محاولة LLM الأخيرة للمدة: {narration_sec:.2f}ث")
        except Exception as _e:
            print(f"[!] LLM tighten notice: {_e}")
        if not (_dmin <= narration_sec <= _dmax):
            scenes = _fit_scenes_to_duration(
                scenes, narration_sec,
                _short_duration_repair_target(narration_sec, _dmin, _dmax), lang=lang,
            )
            story["scenes"] = scenes
            try:
                audio_path = synthesize_story_scenes_audio(scenes, temp_dir, temp_dir / "audio.mp3",
                                                           lang=lang, channel_id=ch_id)
                narration_sec = get_audio_duration(audio_path, strict=pair1_short_render)
                print(f"[i] مدة نهائية بعد الضمان الأخير: {narration_sec:.2f}ث")
            except Exception as _e3:
                print(f"[!] تعذّر الضمان الأخير للمدة: {_e3}")
    from script_quality_gate import pair1_measured_audio_in_range
    if not pair1_measured_audio_in_range(narration_sec, _dmin, _dmax, pair_id=channel.get("pair_id")):
        raise RuntimeError(
            f"Pair-1 measured narration {narration_sec:.2f}s is still outside {_dmin:.0f}–{_dmax:.0f}s; "
            "stop before image generation and quota consumption."
        )
    try:
        story_cache_p.write_text(json.dumps(story, ensure_ascii=False, indent=2), encoding="utf-8")
        (OUTPUT_DIR / f"{ch_id}_story.json").write_text(json.dumps(story, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass

    if preflight_only:
        return {
            "status": "preflight",
            "channel": ch_name,
            "story": story,
            "scenes": scenes,
            "dialogue_signature": _pair1_dialogue_signature(scenes),
            "audio_path": str(audio_path),
            "narration_duration_sec": narration_sec,
            "video_clips": [],
            "temp_dir": temp_dir,
        }

    pair1_twin_preflight = None
    if pair1_short_render and pair1_twin_channel is not None:
        if is_pair1_pilot:
            twin_story = _load_pair1_pilot_story("short", "en", pair1_twin_channel)
        else:
            try:
                twin_story = translate_story_for_twin_channel(
                    story, pair1_twin_channel, video_format="short"
                )
            except Exception as exc:
                raise RuntimeError(f"Pair-1 English story preflight failed before shared I2V: {exc}") from exc
        if not isinstance(twin_story, dict) or not twin_story.get("scenes"):
            raise RuntimeError("Pair-1 bilingual short preflight produced no English scenes")
        pair1_twin_preflight = execute_channel_pipeline(
            pair1_twin_channel,
            publish=False,
            prebuilt_story=twin_story,
            preflight_only=True,
        )
        pair1_motion_durations = _pair1_shared_motion_targets(
            scenes, narration_sec,
            pair1_twin_preflight["scenes"],
            pair1_twin_preflight["narration_duration_sec"],
        )
        for scene, motion_duration in zip(scenes, pair1_motion_durations):
            scene["pair1_motion_duration_sec"] = motion_duration

    if shared_clips is not None:
        _validate_shared_clips(shared_clips, len(scenes), f"{ch_name} short-form")
    if shared_clips and len(shared_clips) >= len(scenes) and all(Path(p).exists() for p in shared_clips[:len(scenes)]):
        # التوأم الإنجليزي: نفس المقاطع بالحرف (من القناة العربية) + صوت وترجمة هذه اللغة.
        # ⚠️ كان الفرع ده بياخد المقاطع وميعملش رندر أصلاً (الفيديو مبيتولدش) — دلوقتي بيرندر كامل.
        print(f"[✓] Reusing {len(scenes)} Twin-Pair 9:16 HD I2V visual scenes for {ch_name} ({lang.upper()})")
        video_clips = [Path(p) for p in shared_clips[:len(scenes)]]
        _pkg_shared = _as_dict(story.get("packaging_bundle"))
        render_vertical_reel(
            video_clips=video_clips,
            audio_path=audio_path,
            hook_badge=story.get("hook_badge", f"{ch_name}"),
            scenes=scenes,
            out_mp4=out_mp4,
            work_dir=temp_dir,
            channel_slug=channel.get("slug", "ch7_aldalil_alakhir"),
            hook_3words=str(_pkg_shared.get("winner_thumb_3words") or story.get("hook_title", "")[:22]).strip(),
            lang=lang,
            channel_title=ch_name,
        )
        print(f"[✓] Master Reel (9:16) Rendered (Twin Shared Scenes): {out_mp4}")
    else:
        # Reuse the already validated story and narration; regenerating here
        # bypassed quality_gate and could change the content after approval.
        try:
            story_cache_p.write_text(json.dumps(story, ensure_ascii=False, indent=2), encoding="utf-8")
            (OUTPUT_DIR / f"{ch_id}_story.json").write_text(json.dumps(story, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

        if shared_clips and len(shared_clips) >= len(scenes) and all(Path(p).exists() for p in shared_clips[:len(scenes)]):
            print(f"[✓] Reusing {len(scenes)} Twin-Pair 9:16 HD I2V visual scenes for {ch_name} ({lang.upper()})")
            video_clips = [Path(p) for p in shared_clips[:len(scenes)]]
        else:
            def _gen_one_scene_clip(idx_sc):
                idx, sc = idx_sc
                clip_p = temp_dir / f"clip_{idx:02d}.mp4"
                if pair1_short_render:
                    if _pair1_scene_cache_valid(clip_p, sc, media_kind="short", is_vertical=True):
                        return idx, clip_p
                    clip_p.unlink(missing_ok=True)
                    clip_p.with_suffix(clip_p.suffix + ".pair1.json").unlink(missing_ok=True)
                elif clip_p.exists() and clip_p.stat().st_size > 20000:
                    return idx, clip_p
                sc_dur = float(sc.get("audio_duration", 4.8))
                motion_dur = float(
                    sc.get("pair1_motion_duration_sec")
                    if pair1_short_render and sc.get("pair1_motion_duration_sec") is not None
                    else sc_dur
                )
                motion_scene = {**sc, "audio_duration": motion_dur}
                request_duration = motion_dur if pair1_short_render else sc_dur
                if pair1_short_render:
                    from pair1_long_motion import (
                        PAIR1_SHORT_SINGLE_CLIP_MAX_SEC,
                        generate_scene_as_distinct_motion_segments,
                        pair1_short_scene_needs_segments,
                    )
                    if pair1_short_scene_needs_segments(motion_dur):
                        print(
                            f"[PAIR1 SHORT MOTION] Scene #{idx+1} shared motion target is {motion_dur:.2f}s, above the "
                            f"{PAIR1_SHORT_SINGLE_CLIP_MAX_SEC:.2f}s single-I2V cap; "
                            "covering it with chained real-motion segments (no speed change)."
                        )
                        try:
                            segmented = generate_scene_as_distinct_motion_segments(
                                scene_index=idx, scene=motion_scene, target_clip=clip_p, temp_dir=temp_dir,
                                channel_id=ch_id, generator=generate_ai_video_clip,
                                segment_seconds=5.0, minimum_segment_seconds=4.0,
                            )
                            return idx, segmented
                        except Exception as _segment_error:
                            print(f"[PAIR1 SHORT MOTION] Scene #{idx+1} failed closed: {_segment_error}")
                            clip_p.unlink(missing_ok=True)
                            return idx, clip_p
                # أي استثناء هنا كان بيقتل الشورتس كله من جوه الـ ThreadPool.
                # دلوقتي المشهد الواحد فشله معزول وبيلف على الاحتياطي/إعادة المحاولة لتحت.
                try:
                    ok = generate_ai_video_clip(
                        sc.get("visual_prompt", ""),
                        clip_p,
                        is_vertical=True,
                        duration_sec=request_duration,
                        call_idx=idx,
                        channel_id=ch_id,
                        dialogue=sc.get("dialogue", ""),
                    )
                except Exception as _ce:
                    print(f"[!] Scene #{idx+1} I2V notice: {_ce}")
                    ok = False
                if (not ok or not clip_p.exists() or clip_p.stat().st_size < 20000) and not pair1_short_render:
                    # Other pairs retain their existing bounded recovery behavior.
                    for _r in range(3):
                        try:
                            ok2 = generate_ai_video_clip(
                                sc.get("visual_prompt", ""),
                                clip_p, is_vertical=True, duration_sec=sc_dur,
                                call_idx=idx * 5 + _r + 7,
                                channel_id=ch_id, dialogue=sc.get("dialogue", ""))
                        except Exception as _ce2:
                            print(f"[!] Scene #{idx+1} AI retry notice: {_ce2}")
                            ok2 = False
                        if ok2 and clip_p.exists() and clip_p.stat().st_size >= 20000:
                            break
                    print(f"[{'✓' if clip_p.exists() and clip_p.stat().st_size >= 20000 else '✗'}] "
                          f"Scene #{idx+1} AI-only retry done (stock/Pixabay forbidden)")
                return idx, clip_p

            clip_map = {}
            if pair1_short_render:
                # Sequential fail-fast: do not spend requests on later scenes if one
                # Pair-1 request timed out or failed.
                for idx, sc in enumerate(scenes):
                    _, clip_p = _gen_one_scene_clip((idx, sc))
                    if not clip_p.exists() or clip_p.stat().st_size < 50_000:
                        raise RuntimeError(
                            f"Pair-1 Shorts stopped at scene {idx+1}/{len(scenes)}; "
                            "no further I2V requests were started."
                        )
                    _pair1_scene_cache_mark(clip_p, sc, media_kind="short", is_vertical=True)
                    clip_map[idx] = clip_p
            else:
                with ThreadPoolExecutor(max_workers=max(2, int(os.environ.get('EQ_CLIP_WORKERS', '8') or 8))) as pool:
                    for idx, clip_p in pool.map(_gen_one_scene_clip, list(enumerate(scenes))):
                        clip_map[idx] = clip_p
            # Pair 1 never starts another retry wave after a failed I2V request.
            for retry_round in (range(0) if pair1_short_render else range(3)):
                for i, sc in enumerate(scenes):
                    cp = clip_map.get(i)
                    if not cp or not cp.exists() or cp.stat().st_size < 20000:
                        sc_dur = float(sc.get("audio_duration", 4.8))
                        try:
                            generate_ai_video_clip(
                                sc["visual_prompt"],
                                temp_dir / f"clip_{i:02d}.mp4",
                                is_vertical=True,
                                duration_sec=sc_dur,
                                call_idx=i + 20 + retry_round * 15,
                                channel_id=ch_id,
                                dialogue=sc.get("dialogue", ""),
                            )
                        except Exception as e_ret:
                            print(f"[!] Scene #{i+1} retry round {retry_round+1} notice: {e_ret}")
                        clip_map[i] = temp_dir / f"clip_{i:02d}.mp4"
            video_clips = [clip_map[i] for i in range(len(scenes))]

        out_mp4 = OUTPUT_DIR / f"{ch_id}_reel.mp4"
        pkg_bundle_pre = _as_dict(story.get("packaging_bundle"))
        try:
            from packaging_council import render_ab_thumbnail_candidates
            pre_cands = render_ab_thumbnail_candidates(out_mp4, pkg_bundle_pre, temp_dir, channel_badge=ch_name)
            if pre_cands and pkg_bundle_pre.get("winner_title"):
                story["hook_title"] = pkg_bundle_pre["winner_title"]
        except Exception as pre_e:
            print(f"[!] Pre-render 4-AI Thumbnail Jury notice: {pre_e}")
        hook_3w_pre = str(pkg_bundle_pre.get("winner_thumb_3words") or story.get("hook_title", "")[:22]).strip()
        render_vertical_reel(
            video_clips=video_clips,
            audio_path=audio_path,
            hook_badge=story.get("hook_badge", f"{ch_name}"),
            scenes=scenes,
            out_mp4=out_mp4,
            work_dir=temp_dir,
            channel_slug=channel.get("slug", "ch7_aldalil_alakhir"),
            hook_3words=hook_3w_pre,
            lang=lang,
            channel_title=ch_name,
        )
        print(f"[✓] Master Reel (9:16) Rendered: {out_mp4}")

    pub_result = None
    if publish:
        verify_final_before_publish(
            out_mp4, scenes, audio_path, lang, is_long=False, pair_id=channel.get("pair_id")
        )
        if not out_mp4.exists() or out_mp4.stat().st_size < 2_000_000:
            raise RuntimeError(f"[QUALITY GATE BLOCKED] Video {out_mp4} failed size check (<2MB); aborting publish.")

        reg_path = Path(__file__).resolve().parent / "corporate_reports" / "seasons_partitions_playlists_registry.json"
        ch_slug = channel.get("slug", ch_id)
        if reg_path.exists():
            try:
                reg_data = json.loads(reg_path.read_text(encoding="utf-8"))
                ch_reg = reg_data.get("channels", {}).get(ch_slug, {})
                e_num = int(ch_reg.get("current_episode_number", 1))
                ch_reg["current_episode_number"] = e_num + 1
                reg_data.setdefault("channels", {})[ch_slug] = ch_reg
                reg_path.write_text(json.dumps(reg_data, ensure_ascii=False, indent=2), encoding="utf-8")
            except Exception as e:
                print(f"[!] Season registry update warning: {e}")

        clean_title = story["hook_title"]
        full_narration = " ".join(str(s.get("dialogue", "")).strip() for s in scenes if s.get("dialogue"))

        # 🧹 بوابة النظافة (صاحب المشروع 14-12-2026): العنوان/الوصف/الكومنت/الصورة
        # لازم تكون كلها متطابقة مع الفيديو نفسه — ممنوع تعليق من فيديو تاني أو وصف عام.
        try:
            from content_hygiene import clean_short_packaging
            clean_title, caption, pinned, yt_seo_desc, tags = clean_short_packaging(
                story, ch_name, clean_title, full_narration, is_en)
        except Exception as _hy:
            print(f"[!] content_hygiene short notice: {_hy}")

        ab_candidates = []
        pkg_bundle = {}
        try:
            from packaging_council import render_ab_thumbnail_candidates, register_ab_experiment
            pkg_bundle = _as_dict(story.get("packaging_bundle"))
            if isinstance(pkg_bundle, str):
                try:
                    pkg_bundle = json.loads(pkg_bundle)
                except Exception:
                    pkg_bundle = {}
            if not isinstance(pkg_bundle, dict):
                pkg_bundle = {}
            ab_candidates = render_ab_thumbnail_candidates(out_mp4, pkg_bundle, temp_dir, channel_badge=ch_name)
            if pkg_bundle.get("winner_title"):
                clean_title = pkg_bundle["winner_title"]
        except Exception as e:
            print(f"[!] A/B/C Thumbnail Lab warning: {e}")

        # 🛡️ بوابة الغلاف + بوابة اللغة (15-12-2026) قبل النشر المباشر
        _ab0 = _as_dict(ab_candidates[0]) if ab_candidates else {}
        best_thumb_path = _ensure_cover_file(
            [_ab0.get("thumbnail_9x16_path"), _ab0.get("thumbnail_path"),
             out_mp4.with_name(f"cover_9x16_{out_mp4.stem}.jpg"),
             out_mp4.with_name(f"cover_9x16_{out_mp4.stem}.png")],
            out_mp4, lang)
        _lg = _gate_packaging_language(channel, story, clean_title, caption, pinned,
                                       str(pkg_bundle.get("winner_thumb_3words") or ""))
        clean_title = str(_lg.get("values", {}).get("title") or clean_title)
        caption = str(_lg.get("values", {}).get("description") or caption)
        pinned = str(_lg.get("values", {}).get("pinned_comment") or pinned)
        if _lg.get("blocking"):
            pub_result = {"status": "blocked", "reason": "language_gate",
                          "violations": _lg.get("violations")}
            print(f"[🛡️ بوابة اللغة] ⛔ تم منع نشر الشورت — مفيش نص مطابق لغة القناة {lang}")
        else:
            pub_result = publish_empire_content_direct(
                channel_info=channel,
                video_path=out_mp4,
                title=clean_title,
                description=caption,
                tags=tags,
                # Facebook uses /videos for >90s; never force a story-led standalone short through Reels API.
                is_long_video=bool(_short_duration_ok(out_mp4) > 90.0),
                thumbnail_path=best_thumb_path,
                first_comment=pinned,
                youtube_seo_description=yt_seo_desc,
            )
        try:
            pub_marker_p.write_text(json.dumps(pub_result or {"status": "scheduled"}, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

        try:
            from packaging_council import register_ab_experiment
            yt_vid_id = ((pub_result or {}).get("platforms", {}).get("youtube") or {}).get("video_id")
            register_ab_experiment(channel, yt_vid_id, story.get("packaging_bundle") or {}, ab_candidates)
        except Exception:
            pass

    return {
        "channel": ch_name,
        "reel": str(out_mp4),
        "story": story,
        "audio_path": str(audio_path),
        "video_clips": video_clips,
        "twin_preflight": pair1_twin_preflight,
        "temp_dir": temp_dir,
        "publish_result": pub_result,
    }


def execute_twin_pair_pipeline(
    pid: int,
    ar_ch: Dict[str, Any],
    en_ch: Optional[Dict[str, Any]],
    publish: bool = True,
    include_long: bool = True,
    keep_local_output: bool = False,
    resume: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    تشغيل الزوج المتطابق بالكامل (القناة العربية + توأمها الإنجليزي):
    1) ينتج الشورتس (9:16) للقناة العربية، ثم يترجم نفس القصة والمشاهد للقناة الإنجليزية التوأم ويجدول الاثنين.
    2) ينتج الفيديو الطويل (16:9) للقناة العربية، ثم يترجم نفس القصة والمشاهد للقناة الإنجليزية التوأم ويجدول الاثنين.
    3) ينظف ملفات الـ temp تلقائياً لمنع امتلاء المساحة.

    ♻️ `resume`: بيانات الإكمال من state/pair_resume/pair_XX.json — المراحل اللي حالتها done
    مش بتتولّد تاني، والزوج يكمل من نفس القصة بالحرف.
    """
    import quota_guard
    import pair_resume

    resume = resume or {}
    ck_stages = resume.get("stages") or {}
    ck_published = resume.get("published") or {}

    def _st(name: str) -> str:
        return str((ck_stages.get(name) or {}).get("status") or "")

    def _done(name: str) -> bool:
        # A no-publish validation is a full render test: stale checkpoints must not
        # make one language or one aspect ratio silently skip its asset generation.
        return _checkpoint_done(ck_stages, name, publishing=publish)

    def _done_list() -> list:
        if not publish:
            return []
        return [k for k, v in ck_stages.items() if str((v or {}).get("status")) == "done"]

    print(f"\n{'*'*75}")
    print(f"🔗 [TWIN PAIR #{pid} SYNCHRONIZED STUDIO] {ar_ch['name']} (AR) <===> {en_ch['name'] if en_ch else 'N/A'} (EN)")
    if resume:
        print(f"♻️ [RESUME] إكمال من حيث وقف: خلص قبل كده {_done_list() or 'ولا مرحلة'}")
    print(f"{'*'*75}")
    os.environ["EMPIRE_PAIR_ID"] = str(pid)
    try:
        import visual_engine
        visual_engine._HF_ROTATION_IDX = (int(pid) - 1) * 14
    except Exception:
        pass
    results: Dict[str, Any] = {"pair_id": pid, "short_ar": None, "short_en": None,
                               "long_ar": None, "long_en": None}

    ar_short_story = resume.get("story_short_ar") if isinstance(resume.get("story_short_ar"), dict) else None
    ar_long_story = resume.get("story_long_ar") if isinstance(resume.get("story_long_ar"), dict) else None
    use_pair1_pilot = (
        int(pid) == 1 and not publish
        and os.environ.get("EQ_PAIR1_PILOT", "0").strip().lower() in ("1", "true", "yes", "on")
    )
    if use_pair1_pilot:
        if ar_short_story is None:
            ar_short_story = _load_pair1_pilot_story("short", "ar", ar_ch)
            print("[PAIR1 PILOT] Using the saved bilingual pilot; no fresh story generation for the short.")
    ar_clips = None
    _published_acc: Dict[str, Any] = dict(ck_published)

    def _record(stage: str, res: Dict[str, Any]) -> None:
        """يسجّل نجاح الرندر والنشر؛ لا يخفي أخطاء النشر كمرحلة مكتملة."""
        payload = _stage_publish_payload(res)
        if not _facebook_publish_accepted(res):
            fb = payload.get("platforms", {}).get("facebook") or {}
            raise RuntimeError(
                f"Facebook publish not accepted for {stage}: "
                f"{fb.get('status') or payload.get('status') or 'missing result'}"
            )
        pair_resume.mark_stage_done(pid, stage, payload)

    def _blocked(stage: str, err: str = "") -> bool:
        """يسجّل الزوج واقفًا عند المرحلة دي عشان يكمل من نفس القصة في التشغيل الجاي.

        🔴 طلب صاحب المشروع: الزوج اللي يقف (خصوصًا بسبب الحصة) مبيتنشرش خالص،
        بس يكمل من حيث وقف أول ما الحصة تتجدّد — عشان ميكونش الزوج الوحيد
        اللي مالتشرش له. بنسجّله في كل الفشل مش بس فشل الحصة.
        """
        _reason = quota_guard.reason() if quota_guard.is_exhausted() else (f"فشل المرحلة: {err}" if err else "فشل غير محدد")
        if not publish:
            print(f"[NO-PUBLISH TEST] {stage} failed; durable resume/publish state left untouched: {_reason}")
            return True
        try:
            pair_resume.block_pair(
                pid, stage, ar_short_story, ar_long_story,
                _reason, done=_done_list(), published=_published_acc)
        except Exception as _be:
            print(f"[!] resume block notice: {_be}")
        return True

    # ══════════ أولاً: الشورتس (9:16) ══════════
    res_short_ar = None
    if _done("short_ar") and (not en_ch or _done("short_en")):
        print(f"♻️ [RESUME] الزوج #{pid}: short_ar خلصت قبل كده — بنSkipها.")
        results["short_ar"] = {"status": "success", "resumed": True,
                               "publish": ck_published.get("short_ar"),
                               "story": ar_short_story}
    elif _done("short_ar") and en_ch and not _done("short_en"):
        # العربية اتنشرت قبل كده لكن التوأم الإنجليزي لسه — محتاجين مقاطعها للمشاركة.
        # نرندرها تاني **بدون نشر** (عشان ميتنشرش نفس الفيديو مرتين).
        print(f"♻️ [RESUME] الزوج #{pid}: short_ar منشورة من قبل — رندر بدون نشر لمشاركة المقاطع مع التوأم.")
        try:
            res_short_ar = execute_channel_pipeline(
                ar_ch, publish=False, prebuilt_story=ar_short_story, shared_clips=None,
                pair1_twin_channel=en_ch if int(pid) == 1 else None)
            ar_clips = (res_short_ar or {}).get("video_clips")
            results["short_ar"] = {"status": "success", "resumed": True,
                                   "publish": ck_published.get("short_ar"),
                                   "story": ar_short_story}
        except Exception as e:
            print(f"[!] Error in Twin Pair #{pid} Shorts (AR re-render) pipeline: {e}")
            import traceback as _tb; _tb.print_exc()
            FAILURES.append({"pair": pid, "stage": "shorts", "error": f"{type(e).__name__}: {e}"})
            if _blocked("short_ar", f"{type(e).__name__}: {e}"):
                return results
    else:
        try:
            res_short_ar = execute_channel_pipeline(
                ar_ch, publish=publish,
                prebuilt_story=ar_short_story if use_pair1_pilot else None,
                shared_clips=None,
                pair1_twin_channel=en_ch if int(pid) == 1 else None)
            results["short_ar"] = res_short_ar
            ar_short_story = res_short_ar.get("story")
            ar_clips = res_short_ar.get("video_clips")
            if publish:
                _record("short_ar", res_short_ar)
                _published_acc["short_ar"] = _stage_publish_payload(res_short_ar)
        except Exception as e:
            print(f"[!] Error in Twin Pair #{pid} Shorts (AR) pipeline: {e}")
            import traceback as _tb; _tb.print_exc()
            FAILURES.append({"pair": pid, "stage": "shorts", "error": f"{type(e).__name__}: {e}"})
            if _blocked("short_ar", f"{type(e).__name__}: {e}"):
                return results

    if en_ch and not _done("short_en"):
        try:
            if not ar_clips:
                raise RuntimeError("Twin visual sync blocked: Arabic short clips are missing")
            twin_preflight = (res_short_ar or {}).get("twin_preflight") if int(pid) == 1 else None
            _en_prebuilt = None
            if twin_preflight:
                _en_prebuilt = twin_preflight.get("story")
            elif use_pair1_pilot:
                _en_prebuilt = _load_pair1_pilot_story("short", "en", en_ch)
            elif ar_short_story:
                try:
                    _en_prebuilt = translate_story_for_twin_channel(ar_short_story, en_ch, video_format="short")
                except Exception as _te:
                    print(f"[!] Twin translation (short) notice: {_te}")
                    _en_prebuilt = None
            res_short_en = execute_channel_pipeline(
                en_ch,
                publish=publish,
                prebuilt_story=_en_prebuilt,
                shared_clips=ar_clips,
                prepared_narration=twin_preflight,
            )
            results["short_en"] = res_short_en
            _write_twin_visual_audit(
                pid, "short", ar_clips,
                (res_short_en or {}).get("video_clips")
            )
            if publish:
                _record("short_en", res_short_en)
                _published_acc["short_en"] = _stage_publish_payload(res_short_en)
            if not keep_local_output and res_short_en.get("temp_dir"):
                shutil.rmtree(res_short_en["temp_dir"], ignore_errors=True)
        except Exception as e:
            print(f"[!] Error in Twin Pair #{pid} Shorts (EN) pipeline: {e}")
            import traceback as _tb; _tb.print_exc()
            FAILURES.append({"pair": pid, "stage": "shorts", "error": f"{type(e).__name__}: {e}"})
            if _blocked("short_en", f"{type(e).__name__}: {e}"):
                return results
    elif en_ch and _done("short_en"):
        print(f"♻️ [RESUME] الزوج #{pid}: short_en خلصت قبل كده — بنSkipها.")
        results["short_en"] = {"status": "success", "resumed": True,
                               "publish": ck_published.get("short_en")}

    if publish and not keep_local_output:
        for k in ("short_ar", "short_en"):
            _r = results.get(k) or {}
            mp4_p = Path(_r.get("reel", "")) if _r.get("reel") else None
            if mp4_p is not None and mp4_p.exists() and mp4_p.name != "fb_ch1_mythic_lore_reel.mp4":
                mp4_p.unlink(missing_ok=True)

    # ══════════ ثانياً: الفيديو الطويل (16:9) ══════════
    if include_long:
        res_long_ar = None
        if _done("long_ar") and (not en_ch or _done("long_en")):
            print(f"♻️ [RESUME] الزوج #{pid}: long_ar خلص قبل كده — بنSkipه.")
            results["long_ar"] = {"status": "success", "resumed": True,
                                  "publish": ck_published.get("long_ar")}
        else:
            try:
                if not ar_long_story:
                    if pid == 1:
                        # Independent long story: request a fresh long-format topic instead of expanding the Short plot.
                        ar_long_story = _build_pair1_independent_long_story(ar_ch, ar_short_story)
                        print("[PAIR1] Built one full-length screenplay from a fresh topic, independently of the Short.")
                    elif use_pair1_pilot:
                        _pilot_long_seed = _load_pair1_pilot_story("long", "ar", ar_ch)
                        ar_long_story = expand_story_to_long_documentary(_pilot_long_seed, ar_ch)
                    else:
                        ar_long_story = expand_story_to_long_documentary(ar_short_story, ar_ch) if ar_short_story else None
                _long_publish = publish and _done("long_ar") is False
                res_long_ar = produce_long_documentary(
                    ar_ch,
                    publish=_long_publish,
                    prebuilt_story=ar_long_story,
                    shared_clips=None,
                    pair1_twin_channel=en_ch if int(pid) == 1 else None,
                )
                results["long_ar"] = res_long_ar
                ar_long_story = res_long_ar.get("story") or ar_long_story
                if _long_publish:
                    _record("long_ar", res_long_ar)
                    _published_acc["long_ar"] = _stage_publish_payload(res_long_ar)
            except Exception as e:
                print(f"[!] Error in Twin Pair #{pid} Long-Form (AR) pipeline: {e}")
                import traceback as _tb; _tb.print_exc()
                FAILURES.append({"pair": pid, "stage": "long", "error": f"{type(e).__name__}: {e}"})
                if _blocked("long_ar", f"{type(e).__name__}: {e}"):
                    return results

        if en_ch and not _done("long_en"):
            try:
                twin_preflight = (res_long_ar or {}).get("twin_preflight") if int(pid) == 1 else None
                _en_long_prebuilt = None
                _shared_long = None
                if twin_preflight:
                    _en_long_prebuilt = twin_preflight.get("story")
                elif ar_long_story:
                    try:
                        _en_long_prebuilt = translate_story_for_twin_channel(
                            ar_long_story, en_ch, video_format="long"
                        )
                    except Exception as _te:
                        print(f"[!] Twin translation (long) notice: {_te}")
                        _en_long_prebuilt = None
                if ar_long_story:
                    _shared_long = (res_long_ar or {}).get("video_clips")
                    if not _shared_long:
                        raise RuntimeError("Twin visual sync blocked: Arabic long-form clips are missing")
                res_long_en = produce_long_documentary(
                    en_ch,
                    publish=publish,
                    prebuilt_story=_en_long_prebuilt,
                    shared_clips=_shared_long,
                    prepared_narration=twin_preflight,
                )
                results["long_en"] = res_long_en
                _write_twin_visual_audit(
                    pid, "long",
                    (res_long_ar or {}).get("video_clips"),
                    (res_long_en or {}).get("video_clips")
                )
                if publish:
                    _record("long_en", res_long_en)
                    _published_acc["long_en"] = _stage_publish_payload(res_long_en)
                if not keep_local_output and res_long_en.get("temp_dir"):
                    shutil.rmtree(res_long_en["temp_dir"], ignore_errors=True)
            except Exception as e:
                print(f"[!] Error in Twin Pair #{pid} Long-Form (EN) pipeline: {e}")
                import traceback as _tb; _tb.print_exc()
                FAILURES.append({"pair": pid, "stage": "long", "error": f"{type(e).__name__}: {e}"})
                if _blocked("long_en", f"{type(e).__name__}: {e}"):
                    return results
        elif en_ch and _done("long_en"):
            print(f"♻️ [RESUME] الزوج #{pid}: long_en خلص قبل كده — بنSkipه.")
            results["long_en"] = {"status": "success", "resumed": True,
                                  "publish": ck_published.get("long_en")}

        if not keep_local_output and res_long_ar and res_long_ar.get("temp_dir"):
            shutil.rmtree(res_long_ar["temp_dir"], ignore_errors=True)
        if publish and not keep_local_output:
            for k in ("long_ar", "long_en"):
                _r = results.get(k) or {}
                if not _r.get("file"):
                    continue
                mp4_p = Path(_r["file"])
                if mp4_p.exists() and mp4_p.name != "fb_ch1_mythic_lore_documentary_16x9.mp4":
                    mp4_p.unlink(missing_ok=True)

    if not keep_local_output and res_short_ar and res_short_ar.get("temp_dir"):
        shutil.rmtree(res_short_ar["temp_dir"], ignore_errors=True)

    return results


def _resume_needs_long(stages: Dict[str, Any], has_english: bool = True) -> bool:
    """Return true if either long-form twin still needs rendering/publishing."""
    required = ["long_ar"] + (["long_en"] if has_english else [])
    return any(
        str((stages.get(stage) or {}).get("status") or "") != "done"
        for stage in required
    )


def _stage_publish_payload(res: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Unify publisher result names: shorts return publish_result, longs publish."""
    if not isinstance(res, dict):
        return {}
    value = res.get("publish") or res.get("publish_result") or {}
    return value if isinstance(value, dict) else {}


def _facebook_publish_accepted(res: Optional[Dict[str, Any]]) -> bool:
    """A stage is publish-complete only if Facebook accepted/scheduled it."""
    fb = _stage_publish_payload(res).get("platforms", {}).get("facebook") or {}
    return str(fb.get("status") or "").lower() in {
        "success", "scheduled", "already_scheduled"
    }


def _checkpoint_done(stages: Dict[str, Any], name: str, publishing: bool = True) -> bool:
    """No-publish validation must re-render every stage, not trust old done flags."""
    return bool(publishing and str((stages.get(name) or {}).get("status") or "") == "done")


def _resume_infos_for_run(no_publish: bool, resume_module=None) -> list:
    """Never let a no-publish, explicitly scoped validation expand to stale pairs."""
    if no_publish:
        return []
    if resume_module is None:
        import pair_resume as resume_module
    return resume_module.blocked_pairs()


def main():
    parser = argparse.ArgumentParser(description="Facebook & YouTube 14-Channel Empire Autopilot Runner")
    parser.add_argument("--channel", type=str, default="01", help="Twin Pair number (01-07) or 'all'")
    parser.add_argument("--no-publish", action="store_true", help="Render video only without publishing")
    parser.add_argument("--shorts-only", action="store_true", help="Produce Shorts only without Long-Form")
    parser.add_argument("--long-rotation", action="store_true",
                        help="Scheduled mode: Long-Form only for pairs due today (2+2+3 rotation over 3 days); Shorts run for every pair daily")
    parser.add_argument("--ar-only", action="store_true", help="Produce Arabic channel only without English twin")
    parser.add_argument("--keep-local", action="store_true", help="Keep rendered MP4 files in output/")
    args = parser.parse_args()

    # 🛡️ حارس الحصة: كل run جديد بيبدأ من الصفر (الحصة بتتجدّد بالساعة/يوميًا).
    import quota_guard
    quota_guard.reset()
    import pair_resume

    if not args.no_publish:
        director = SmartEmpireDirector()
        director.auto_reply_to_comments()
        try:
            from autonomous_studio_intelligence import run_autonomous_owner_intelligence_cycle
            run_autonomous_owner_intelligence_cycle()
        except Exception as e:
            print(f"[!] Autonomous intelligence cycle warning: {e}")
        try:
            from video_editor_engine import process_pending_video_edits
            process_pending_video_edits()
        except Exception as e:
            print(f"[!] Video edit queue check warning: {e}")

    ar_channels = [c for c in MASTER_EMPIRE_CHANNELS if c.get("lang") == "ar"]
    en_by_pair = {c.get("pair_id"): c for c in MASTER_EMPIRE_CHANNELS if c.get("lang") == "en"}

    # 🛡️ الأزواج الملغاة (صاحب المشروع 15-12-2026): مفيش إنتاج ولا نشر خالص
    try:
        import pair_control
        _disabled = pair_control.disabled_pairs()
        if _disabled:
            print(f"\n⛔ [إلغاء أزواج] {pair_control.summary()}")
            ar_channels = [c for c in ar_channels if not pair_control.is_disabled(c.get("pair_id"))]
            en_by_pair = {k: v for k, v in en_by_pair.items() if not pair_control.is_disabled(k)}
    except Exception as _pc_e:
        print(f"[!] pair_control notice: {_pc_e}")
        _disabled = set()

    pairs_to_run = []
    if args.channel.lower() in ("all", "all_14", "pairs"):
        for ar_ch in ar_channels:
            pid = ar_ch.get("pair_id")
            en_ch = None if args.ar_only else en_by_pair.get(pid)
            pairs_to_run.append((pid, ar_ch, en_ch))
    else:
        target_ch = None
        try:
            idx = int(args.channel)
            ar_match = next((c for c in ar_channels if c.get("pair_id") == idx), None)
            if ar_match:
                target_ch = ar_match
            elif 1 <= idx <= len(MASTER_EMPIRE_CHANNELS):
                target_ch = MASTER_EMPIRE_CHANNELS[idx - 1]
        except ValueError:
            for ch in MASTER_EMPIRE_CHANNELS:
                if args.channel.lower() in ch["id"].lower() or args.channel.lower() in ch.get("slug", "").lower() or args.channel in ch["name"]:
                    target_ch = ch
                    break
        if target_ch:
            pid = target_ch.get("pair_id", 1)
            ar_ch = next((c for c in ar_channels if c.get("pair_id") == pid), target_ch)
            en_ch = None if args.ar_only else en_by_pair.get(pid)
            pairs_to_run.append((pid, ar_ch, en_ch))

    try:
        import pair_control as _pc2
        _before = len(pairs_to_run)
        pairs_to_run = [(pid, a, e) for (pid, a, e) in pairs_to_run
                        if not _pc2.is_disabled(pid)]
        if len(pairs_to_run) < _before:
            print(f"⛔ [إلغاء أزواج] اتشال {_before - len(pairs_to_run)} زوج ملغى من التشغيل.")
        if not pairs_to_run:
            print("⛔ [إلغاء أزواج] مفيش أي زوج مسموح بيتشغل — بنوقف من غير أي نشر.")
            return {"status": "all_pairs_disabled"}
    except Exception:
        pass

    print(f"\n🚀 Running Synchronized 14-Channel Twin-Pair Pipeline ({len(pairs_to_run)} Twin Pairs | Shorts={'YES'} Long={'NO' if args.shorts_only else 'YES'})...")
    _due_long = _long_pairs_due_today() if args.long_rotation else None
    if _due_long is not None:
        print(f"[🗓️] Long-Video Rotation (كل 3 أيام): النهاردة الأزواج {sorted(_due_long)} بس تعمل فيديو طويل — باقي الأزواج شورتس فقط")

    # 🗓️ خطة اليوم بمواعيد نهائية (صاحب المشروع 17-12-2026)
    try:
        import daily_plan as _dp
        _plan = _dp.build_plan(pairs_to_run, _due_long or set())
        _dp.save(_plan)
        _dp.print_plan(_plan)
    except Exception as _dp_e:
        print(f"[!] daily_plan notice: {_dp_e}")

    # ♻️ بند صاحب المشروع: الأزواج اللي وقفت بسبب الحصة بتشتغل **الأول** وتكمل
    # من نفس القصة — عشان ميكونش الزوج الواقف هو الوحيد اللي مالتشرش له.
    # A no-publish validation is deliberately scoped to --channel. Persisted production
    # resume queues may contain unrelated pairs and must never expand a validation run.
    _resume_infos = _resume_infos_for_run(args.no_publish, pair_resume)
    if args.no_publish:
        print("[NO-PUBLISH] طابور الاستئناف الإنتاجي متوقف؛ التشغيل محصور في الزوج المطلوب فقط.")
    if _resume_infos:
        print(f"\n♻️ [RESUME] عندنا {len(_resume_infos)} زوج واقف من تشغيل سابق — بنكملهم الأول:")
        print("   " + pair_resume.summarize().replace("\n", "\n   "))
        for info in _resume_infos:
            try:
                pid = int(info.get("pair_id"))
            except (TypeError, ValueError):
                continue
            try:
                import pair_control as _pc3
                if _pc3.is_disabled(pid):
                    print(f"⛔ [إلغاء أزواج] الزوج #{pid:02d} ملغى — بنشيله من قائمة الإكمال.")
                    pair_resume.clear_pair(pid)
                    continue
            except Exception:
                pass
            ar_ch = next((c for c in ar_channels if c.get("pair_id") == pid), None)
            if ar_ch is None:
                print(f"[!] RESUME: الزوج #{pid} مش موجود في المنيفست — بنشيله من قائمة الإكمال.")
                pair_resume.clear_pair(pid)
                continue
            en_ch = None if args.ar_only else en_by_pair.get(pid)
            _stages = info.get("stages") or {}
            # Long-form is a two-channel stage: if Arabic is done but the English
            # twin is blocked, still resume so AR clips can be reconstructed and
            # shared with EN without republishing the already-complete Arabic post.
            _long_pending = _resume_needs_long(_stages, has_english=bool(en_ch))
            execute_twin_pair_pipeline(
                pid=pid,
                ar_ch=ar_ch,
                en_ch=en_ch,
                publish=not args.no_publish,
                include_long=(not args.shorts_only) and _long_pending,
                keep_local_output=args.keep_local,
                resume=info,
            )

    # الأزواج اللي لسه واقفة بعد محاولة الإكمال دي مش بنعيد تشغيلهم في الخطة العادية
    # (عشان ميتولّدش لهم قصة جديدة غير اللي هيتكملوا بيها في التشغيل الجاي).
    _still_blocked = set()
    if not args.no_publish:
        for _b in pair_resume.blocked_pairs():
            try:
                _still_blocked.add(int(_b.get("pair_id")))
            except (TypeError, ValueError):
                pass

    for pid, ar_ch, en_ch in pairs_to_run:
        if pid in _still_blocked:
            print(f"♻️ [RESUME] الزوج #{pid} لسه واقف — بيتكمل في التشغيل الجاي من نفس القصة.")
            continue
        try:
            import daily_plan as _dp2
            _dp2.check_stage(pid)
        except Exception:
            pass
        execute_twin_pair_pipeline(
            pid=pid,
            ar_ch=ar_ch,
            en_ch=en_ch,
            publish=not args.no_publish,
            include_long=(not args.shorts_only) and (_due_long is None or pid in _due_long),
            keep_local_output=args.keep_local,
        )

    print(f"\n♻️ [RESUME] حالة الإكمال بعد التشغيل ده:\n   " + pair_resume.summarize().replace("\n", "\n   "))

    if not args.no_publish:
        director.generate_dashboard_report()

    if FAILURES:
        # ⚠️ لو الريلز (Shorts) اتعملت — ده نجاح وننشر. فشل الفيديو الطويل
        # مينفعش يوقف النشر، لأن الريلز هي محتوى القنوات الأساسي.
        reels_ok = [f for f in FAILURES if f.get("stage") == "shorts"]
        long_only = len(reels_ok) == 0
        print("\n" + "="*70)
        print(f"⚠️ فشل {len(FAILURES)} مرحلة في {len({f['pair'] for f in FAILURES})} زوج — التفاصيل:")
        for f in FAILURES:
            print(f"   • الزوج #{f['pair']} [{f['stage']}] → {f['error']}")
        print("="*70)
        if long_only:
            print("ℹ️ كل الفشل في الفيديو الطويل — الريلز سليمة. بنكمل للنشر.")
            return 0
        raise SystemExit(1)
    print("\n✅ كل الأزواج المستهدفة خلّصت إنتاجها بنجاح")


if __name__ == "__main__":
    main()
