# -*- coding: utf-8 -*-
"""
محرك المونتاج والإخراج السينمائي V5.0 (Cinema Renderer Master — RTL Cairo Black Karaoke + Pro Foley + Multi-Cast)
- إخراج سينمائي 1080p عالي الفخامة للريلز 9:16 (1080x1920) والأفلام 16:9 (1920x1080).
- يصلح مشكلة انعكاس ترتيب الكلمات العربية في مكتبة libass عند استخدام أوسمة التلوين الحركي (RTL Karaoke Run Ordering).
- يعتمد خط Cairo Black (وزن 900 فائق السماكة) بحجم 88px مع حدود سوداء سميكة وظل سينمائي واضح.
- يطبق دستور الهندسة الصوتية الإلزامي (SOUND_DESIGN_CONSTITUTION.md):
  * مؤثرات فولي عضوية حقيقية من sound_fx_vault/pro_sfx/*.mp3 مطابقة لحدث كل مشهد بدون تكرار.
  * دمج تراك التوتر السينمائي (Tension Drone) مع ماسترينج إذاعي (loudnorm -16 LUFS).
"""

import os
import re
import math
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

from dynamic_subtitles_engine import extract_word_timestamps, format_ass_rtl_karaoke
from language_gate import has_arabic, choice_comment, choice_question
from pair1_timing import PAIR1_SCENE_COVERAGE_TOLERANCE_SEC


def _has_arabic(text: str) -> bool:
    """يكشف العربية بما فيها أشكال العرض المشكّلة (U+FE70–U+FEFF).

    كان الفحص القديم `\u0600 <= c <= \u06FF` يفشل بعد `arabic_reshaper` (النص يتحول
    إلى presentation forms) فتُرسم الجُمل العربية من اليسار لليمين → ترتيب كلمات مقلوب.
    """
    for c in str(text):
        o = ord(c)
        if 0x0600 <= o <= 0x06FF or 0xFB50 <= o <= 0xFDFF or 0xFE70 <= o <= 0xFEFF:
            return True
    return False


FONTS_DIR = Path(__file__).resolve().parent / "fonts"
FONT_AR_VAR = FONTS_DIR / "Cairo-Variable.ttf"
FONT_AR_BLACK = FONTS_DIR / "Cairo-Black.ttf"
SFX_DIR = Path(__file__).resolve().parent / "sound_fx_vault"
PRO_SFX_DIR = SFX_DIR / "literal_sfx" if (SFX_DIR / "literal_sfx").exists() else (SFX_DIR / "pro_sfx")

try:
    import imageio_ffmpeg
    FFMPEG_BIN = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:
    FFMPEG_BIN = shutil.which("ffmpeg") or "ffmpeg"


def _ensure_cairo_black_font() -> str:
    """ضمان وجود نسخة ثابتة بوزن 900 (Cairo Black) من خط Cairo-Variable.ttf لقراءة مثالية في libass."""
    if FONT_AR_BLACK.exists() and FONT_AR_BLACK.stat().st_size > 100000:
        return "Cairo Black"
    if FONT_AR_VAR.exists():
        try:
            from fontTools.ttLib import TTFont
            from fontTools.varLib.instancer import instantiateVariableFont
            var_font = TTFont(str(FONT_AR_VAR))
            black_font = instantiateVariableFont(var_font, {"wght": 900})
            for rec in black_font["name"].names:
                if rec.nameID in (1, 4, 6):
                    rec.string = "Cairo Black".encode("utf-16-be") if rec.isUnicode() else b"Cairo Black"
                elif rec.nameID == 2:
                    rec.string = "Regular".encode("utf-16-be") if rec.isUnicode() else b"Regular"
            black_font.save(str(FONT_AR_BLACK))
            return "Cairo Black"
        except Exception:
            pass
    return "Cairo"


PRO_SFX_POOL = [
    ("ocean", "ocean_waves.mp3"),
    ("sea", "ocean_waves.mp3"),
    ("wave", "ocean_waves.mp3"),
    ("بحر", "ocean_waves.mp3"),
    ("موج", "ocean_waves.mp3"),
    ("محيط", "ocean_waves.mp3"),
    ("underwater", "underwater_dive.mp3"),
    ("dive", "underwater_dive.mp3"),
    ("submerge", "underwater_dive.mp3"),
    ("أعماق", "underwater_dive.mp3"),
    ("غوص", "underwater_dive.mp3"),
    ("thunder", "thunder_crack.mp3"),
    ("storm", "thunder_crack.mp3"),
    ("lightning", "thunder_crack.mp3"),
    ("رعد", "thunder_crack.mp3"),
    ("برق", "thunder_crack.mp3"),
    ("عاصفة", "thunder_crack.mp3"),
    ("wind", "desert_wind.mp3"),
    ("desert", "desert_wind.mp3"),
    ("رياح", "desert_wind.mp3"),
    ("صحراء", "desert_wind.mp3"),
    ("siren", "police_siren.mp3"),
    ("police", "police_siren.mp3"),
    ("ambulance", "police_siren.mp3"),
    ("شرطة", "police_siren.mp3"),
    ("إسعاف", "police_siren.mp3"),
    ("مباحث", "police_siren.mp3"),
    ("hospital", "hospital_flatline.mp3"),
    ("monitor", "hospital_flatline.mp3"),
    ("doctor", "hospital_flatline.mp3"),
    ("مستشفى", "hospital_flatline.mp3"),
    ("طوارئ", "hospital_flatline.mp3"),
    ("طبيب", "hospital_flatline.mp3"),
    ("clock", "clock_ticking.mp3"),
    ("tick", "clock_ticking.mp3"),
    ("time", "clock_ticking.mp3"),
    ("ساعة", "clock_ticking.mp3"),
    ("ثانية", "clock_ticking.mp3"),
    ("توقيت", "clock_ticking.mp3"),
    ("page", "page_turn.mp3"),
    ("book", "page_turn.mp3"),
    ("paper", "page_turn.mp3"),
    ("ملف", "page_turn.mp3"),
    ("ورق", "page_turn.mp3"),
    ("مخطوطة", "page_turn.mp3"),
    ("دفتر", "page_turn.mp3"),
    ("glass", "glass_shatter.mp3"),
    ("cup", "glass_shatter.mp3"),
    ("shatter", "glass_shatter.mp3"),
    ("كوباية", "glass_shatter.mp3"),
    ("زجاج", "glass_shatter.mp3"),
    ("lock", "door_padlock.mp3"),
    ("padlock", "door_padlock.mp3"),
    ("door", "door_padlock.mp3"),
    ("key", "door_padlock.mp3"),
    ("قفل", "door_padlock.mp3"),
    ("باب", "door_padlock.mp3"),
    ("مفتاح", "door_padlock.mp3"),
    ("بوابة", "door_padlock.mp3"),
    ("step", "footsteps_stone.mp3"),
    ("foot", "footsteps_stone.mp3"),
    ("walk", "footsteps_stone.mp3"),
    ("خطوات", "footsteps_stone.mp3"),
    ("سلالم", "footsteps_stone.mp3"),
    ("stone", "stone_slide.mp3"),
    ("slab", "stone_slide.mp3"),
    ("حجر", "stone_slide.mp3"),
    ("بلاطة", "stone_slide.mp3"),
    ("rock", "rock_collapse.mp3"),
    ("collapse", "rock_collapse.mp3"),
    ("earthquake", "rock_collapse.mp3"),
    ("انهيار", "rock_collapse.mp3"),
    ("صخور", "rock_collapse.mp3"),
    ("gear", "mechanical_gears.mp3"),
    ("machine", "mechanical_gears.mp3"),
    ("engine", "mechanical_gears.mp3"),
    ("تروس", "mechanical_gears.mp3"),
    ("ماكينة", "mechanical_gears.mp3"),
    ("تكييف", "mechanical_gears.mp3"),
    ("space", "spacecraft_thruster.mp3"),
    ("cosmic", "spacecraft_thruster.mp3"),
    ("radar", "spacecraft_thruster.mp3"),
    ("فضاء", "spacecraft_thruster.mp3"),
    ("مركبة", "spacecraft_thruster.mp3"),
    ("كوكب", "spacecraft_thruster.mp3"),
    ("electric", "electric_spark.mp3"),
    ("spark", "electric_spark.mp3"),
    ("wire", "electric_spark.mp3"),
    ("كهربا", "electric_spark.mp3"),
    ("ماس", "electric_spark.mp3"),
    ("سلك", "electric_spark.mp3"),
    ("heart", "heartbeat_pounding.mp3"),
    ("panic", "heartbeat_pounding.mp3"),
    ("قلب", "heartbeat_pounding.mp3"),
    ("نبض", "heartbeat_pounding.mp3"),
    ("رعب", "heartbeat_pounding.mp3"),
    ("slam", "portal_slam.mp3"),
    ("portal", "portal_slam.mp3"),
    ("صدمة", "portal_slam.mp3"),
]

ORDERED_PRO_SFX_FILES = [
    "thunder_crack.mp3",
    "ocean_waves.mp3",
    "footsteps_stone.mp3",
    "door_padlock.mp3",
    "clock_ticking.mp3",
    "heartbeat_pounding.mp3",
    "page_turn.mp3",
    "electric_spark.mp3",
    "rock_collapse.mp3",
    "police_siren.mp3",
    "mechanical_gears.mp3",
    "spacecraft_thruster.mp3",
    "underwater_dive.mp3",
    "stone_slide.mp3",
    "glass_shatter.mp3",
    "hospital_flatline.mp3",
    "desert_wind.mp3",
    "portal_slam.mp3",
]


def get_audio_duration(audio_path: Path, *, strict: bool = False) -> float:
    """Measure media duration; strict callers must not receive a guessed 15s fallback."""
    audio_path = Path(audio_path)
    if strict and not audio_path.exists():
        raise RuntimeError(f"Cannot measure missing media duration: {audio_path}")
    proc = subprocess.run([FFMPEG_BIN, "-i", str(audio_path)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr or "")
    if not m:
        if strict:
            raise RuntimeError(f"FFmpeg could not measure media duration: {audio_path}")
        return 15.0
    duration = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    if strict and (not math.isfinite(duration) or duration <= 0.0):
        raise RuntimeError(f"FFmpeg returned an invalid media duration ({duration!r}): {audio_path}")
    return duration


def _fmt_ts(sec: float) -> str:
    sec = max(0.0, float(sec))
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def _resolve_scene_timings(scenes: List[Dict[str, Any]], total_dur: float) -> List[Dict[str, float]]:
    """Resolve every scene against measured master audio, for either-sign timing drift.

    Per-scene durations are weights from measured voice files; the master is the
    authority. Scale the weights for both positive and negative drift, then absorb
    floating-point remainder into the final scene so the timeline ends exactly at
    the measured audio end. This does not retime audio or video.
    """
    num_scenes = max(1, len(scenes))
    raw = []
    for sc in scenes:
        try:
            raw.append(max(0.0, float(sc.get("audio_duration", 0) or 0)))
        except (TypeError, ValueError, AttributeError):
            raw.append(0.0)
    if not raw:
        raw = [1.0]
    total_raw = sum(raw)
    try:
        measured_total = float(total_dur)
    except (TypeError, ValueError):
        measured_total = 0.0

    if measured_total > 0.1 and total_raw > 0.1:
        drift = total_raw - measured_total
        if abs(drift) > 0.30:
            print(
                f"[SCENE TIMING] Scene weights total {total_raw:.2f}s; measured master "
                f"is {measured_total:.2f}s (drift {drift:+.2f}s). Reconcile proportionally; "
                "audio/video playback speed remains 1.00x."
            )
        scale = measured_total / total_raw
        durations = [max(0.0, d * scale) for d in raw]
        durations[-1] = max(0.0, measured_total - sum(durations[:-1]))
    else:
        fallback_total = total_raw if total_raw > 0.1 else num_scenes * 4.0
        durations = [d if total_raw > 0.1 else fallback_total / num_scenes for d in raw]

    timings, curr = [], 0.0
    for d in durations:
        end = curr + d
        timings.append({"start": curr, "end": end, "dur": d})
        curr = end
    return timings


def build_ass_subtitles(
    scenes: List[Dict[str, Any]],
    hook_badge: str,
    total_dur: float,
    out_ass: Path,
    audio_path: Optional[Path] = None,
    is_vertical: bool = True,
    lang: str = "",
    channel_title: str = "",
    include_cta: bool = True,
) -> Path:
    """
    توليد ملف ترجمة حركي احترافي (.ass) بخط Cairo Black (wght=900) وترتيب RTL صحيح 100%:
    1) الهوك العلوي الدائم (HookTop) بلون ذهبي على خلفية داكنة أنيقة.
    2) شارة اسم الشخصية المتحدثة (SpeakerBadge) فوق سطر الترجمة.
    3) التظليل الذهبي الحركي بالكلمة (Karaoke Word-by-Word Pop) بدون انعكاس الكلمات العربية أو اختفائها بين الوقفات.
    """
    font_family = _ensure_cairo_black_font()
    res_x = 1080 if is_vertical else 1920
    res_y = 1920 if is_vertical else 1080
    sub_size = 62 if is_vertical else 54
    hook_size = 42 if is_vertical else 36
    spk_size = 40 if is_vertical else 34
    margin_v = 135 if is_vertical else 95
    spk_margin_v = 235 if is_vertical else 165

    # ⚠️ الشارة العلوية كانت تُطبَع من hook_title (نص + أرقام عربية مقلوبة).
    # الصح: شارة قصيرة = اسم القناة فقط. نُبقي hook_badge كاسم قناة إن مرّره المستدعي،
    # ونقطعه على أول كلمتين لضمان عدم ظهور أي جملة/أرقام في الشريط العلوي.
    _badge_src = re.sub(r"[^\w\s\u0600-\u06FF\-]", " ", str(hook_badge)).strip()
    _badge_words = [w for w in _badge_src.split() if not re.search(r"[0-9\u0660-\u0669]", w)]
    clean_hook = " ".join(_badge_words[:2]).strip() or "بين العوالم"
    # 🛡️ بوابة اللغة: لو القناة إنجليزية والشارة فيها عربي (أو العكس) نغيّرها
    if lang:
        _want_ar = str(lang).lower().startswith("ar")
        if _want_ar and not has_arabic(clean_hook) and channel_title and has_arabic(channel_title):
            clean_hook = str(channel_title).strip().split("\n")[0][:40]
        elif not _want_ar and has_arabic(clean_hook):
            _en_alt = str(channel_title or "").strip()
            clean_hook = _en_alt.split("\n")[0][:40] if _en_alt and not has_arabic(_en_alt) else "MYSTERY"

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {res_x}
PlayResY: {res_y}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: HookTop,{font_family},{hook_size},&H0028DFFF,&H000000FF,&HB8080A14,&HB8080A14,-1,0,0,0,100,100,0,0,3,11,0,8,45,45,58,1
Style: SpeakerBadge,{font_family},{spk_size},&H0066D9FF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,3.5,2.0,2,60,60,{spk_margin_v},1
Style: KineticLead,{font_family},{sub_size},&H00FFFFFF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,5.0,2.8,2,65,65,{margin_v},1
Style: CtaPill,{font_family},{spk_size},&H00FFFFFF,&H000000FF,&HD00018B8,&HD00018B8,-1,0,0,0,100,100,0,0,3,12,0,8,45,45,145,1
Style: EndScreenCard,{font_family},{hook_size},&H0045E6FF,&H000000FF,&HD8060A18,&HD8060A18,-1,0,0,0,100,100,0,0,3,14,0,5,50,50,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 1,0:00:00.00,{_fmt_ts(total_dur)},HookTop,,0,0,0,,{clean_hook}
"""
    lines = [header]
    timings = _resolve_scene_timings(scenes, total_dur)

    # 2026 Algorithm Retention & Conversion Overlays:
    # 1) Mid-Video Like & Subscribe Micro-Prompt (at 42% runtime for 3.2s)
    # 2) Pre-Climax 84% Subscribe & Bell Prompt (right before final reveal for 3.8s)
    # 3) Final 3.6s Interactive End-Screen Card (Like + Subscribe + Comment 'Part 2' + Watch Next)
    # 🔴 (15-12-2026) لغة الـCTA لازم تجي من القناة نفسها، مش من فحص النص:
    # الكود القديم كان بيمسح hook_badge + أول مشهدين، فلو الشارة فيها عربي
    # كان بيطلّع آخر الفيديو **بالعربي** حتى لو الصوت والقناة إنجليزي.
    if lang:
        is_ar_hook = (str(lang).lower().startswith("ar"))
    else:
        is_ar_hook = _has_arabic(clean_hook)
    if include_cta and total_dur >= 18.0:
        t_mid_s = total_dur * 0.42
        t_mid_e = min(total_dur - 6.0, t_mid_s + 3.2)
        t_pre_s = total_dur * 0.83
        t_pre_e = min(total_dur - 3.6, t_pre_s + 3.6)
        t_end_s = max(0.0, total_dur - 3.6)
        t_end_e = total_dur
        _ar = "ar" if is_ar_hook else "en"
        _q = choice_question(_ar)
        if is_ar_hook:
            lines.append(f"Dialogue: 3,{_fmt_ts(t_mid_s)},{_fmt_ts(t_mid_e)},CtaPill,,0,0,0,,{{\\fad(250,250)}}👍 اعمل لايك عشان القصة توصل لغيرك • اشترك بالقناة 🔔")
            lines.append(f"Dialogue: 3,{_fmt_ts(t_pre_s)},{_fmt_ts(t_pre_e)},CtaPill,,0,0,0,,{{\\fad(250,250)}}🔴 اشترك الآن وفعل الجرس 🔔 (قصة جديدة يومياً الساعة 8 مساءً)")
            lines.append(f"Dialogue: 4,{_fmt_ts(t_end_s)},{_fmt_ts(t_end_e)},EndScreenCard,,0,0,0,,{{\\fad(300,200)}}🎬 شاشة النهاية: لايك 👍 • اشترك بالقناة 🔔\\N💬 {_q}")
        else:
            lines.append(f"Dialogue: 3,{_fmt_ts(t_mid_s)},{_fmt_ts(t_mid_e)},CtaPill,,0,0,0,,{{\\fad(250,250)}}👍 LIKE TO SHARE THIS MYSTERY • SUBSCRIBE 🔔")
            lines.append(f"Dialogue: 3,{_fmt_ts(t_pre_s)},{_fmt_ts(t_pre_e)},CtaPill,,0,0,0,,{{\\fad(250,250)}}🔴 SUBSCRIBE & TURN ON NOTIFICATIONS 🔔 (NEW EPISODE DAILY)")
            lines.append(f"Dialogue: 4,{_fmt_ts(t_end_s)},{_fmt_ts(t_end_e)},EndScreenCard,,0,0,0,,{{\\fad(300,200)}}🎬 END SCREEN: LIKE 👍 • SUBSCRIBE 🔔\\N💬 {_q}")

    # Constitutional V12 rule: Do NOT write speaker/character names in subtitles (متكتبش في الترجمة اسم الشخص اللي بيتكلم)

    # تقسيم الكلمات حركياً بدقة 100% من النص الأصلي (صفر أخطاء إملائية + صفر تداخل زمني + تزامن موزون بطول الكلمة)
    for i, sc in enumerate(scenes):
        st = timings[i]["start"]
        et = min(total_dur, timings[i]["end"])
        txt = (
            sc.get("dialogue")
            or sc.get("narration_part")
            or sc.get("narration")
            or sc.get("voiceover")
            or sc.get("subtitle")
            or sc.get("caption")
            or sc.get("text")
            or ""
        ).strip()
        if not txt or txt == "..." or et <= st:
            continue
        raw_words = [
            re.sub(r"[^\w\s\u0600-\u06FF\?\!؟]", "", w).strip() or w.strip()
            for w in txt.split() if w.strip()
        ]
        if not raw_words:
            continue

        # توزيع زمن المشهد على الكلمات نسبياً حسب طول كل كلمة لضمان تزامن صوتي طبيعي بدون أي تداخل
        weights = [max(2, len(w)) for w in raw_words]
        total_weight = sum(weights)
        scene_dur = max(0.4, et - st)
        word_spans = []
        cursor = st
        for idx_w, w_weight in enumerate(weights):
            w_dur = scene_dur * (w_weight / total_weight)
            w_end = et if idx_w == len(weights) - 1 else (cursor + w_dur)
            word_spans.append((cursor, w_end))
            cursor = w_end

        chunk_size = 4 if is_vertical else 5
        for c_start in range(0, len(raw_words), chunk_size):
            chunk = raw_words[c_start:c_start + chunk_size]
            for w_idx in range(len(chunk)):
                abs_idx = c_start + w_idx
                w_st, w_et = word_spans[abs_idx]
                # Ensure strict non-overlapping centisecond timestamps in ASS
                ts_st = _fmt_ts(w_st)
                ts_et = _fmt_ts(w_et)
                if ts_st == ts_et:
                    continue
                line_text = format_ass_rtl_karaoke(chunk, w_idx)
                lines.append(f"Dialogue: 2,{ts_st},{ts_et},KineticLead,,0,0,0,,{line_text}")

    out_ass.write_text("\n".join(lines), encoding="utf-8")
    return out_ass


def _generate_procedural_segment(seg_path: Path, is_vertical: bool, duration_sec: float) -> bool:
    # 🔴 بند 2/4 (صاحب المشروع 14-12-2026): ممنوع مقاطع إجرائية رمادية (cellauto) —
    # دي كانت بتطلع كمقاطع رمادية/سوداء باهتة. بقت معطّلة افتراضياً.
    if os.environ.get("EQ_NO_PROCEDURAL_FALLBACK", "1").strip() not in ("0", "false", "False"):
        print("[✗] Procedural grey/cellauto fallback is FORBIDDEN by owner policy — skipping.")
        return False
    res = "1080x1920" if is_vertical else "1920x1080"
    dur = max(2.0, min(20.0, float(duration_sec)))
    try:
        subprocess.run([
            FFMPEG_BIN, "-y", "-f", "lavfi",
            "-i", f"cellauto=s={res}:p=0.4:r=25,eq=contrast=1.3:brightness=-0.1:saturation=1.5,vignette=PI/4,hue=s=0.7",
            "-t", f"{dur:.2f}",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-an", str(seg_path)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return seg_path.exists() and seg_path.stat().st_size > 5000
    except Exception:
        return False


def _select_unique_pro_sfx(foley_cue: str, used_files: set, fallback_idx: int) -> Optional[Path]:
    cue = (foley_cue or "").lower()
    for kw, fname in PRO_SFX_POOL:
        if kw in cue and fname not in used_files:
            p = PRO_SFX_DIR / fname
            if p.exists():
                used_files.add(fname)
                return p

    for offset in range(len(ORDERED_PRO_SFX_FILES)):
        fname = ORDERED_PRO_SFX_FILES[(fallback_idx + offset) % len(ORDERED_PRO_SFX_FILES)]
        if fname not in used_files:
            p = PRO_SFX_DIR / fname
            if p.exists():
                used_files.add(fname)
                return p
    return None


def build_cinema_audio_mix(
    speech_path: Path,
    total_dur: float,
    scenes: List[Dict[str, Any]],
    out_mixed_audio: Path
) -> Path:
    """
    المكساج الصوتي النقي V15.1 (بدون tension_drone.wav نهائياً):
    يدمج مؤثر فولي قصير غير متكرر (1.8 ثانية فقط) بفلتر lowpass=f=850,afftdn=nf=-28 مع صوت بشري نقي 100%.
    """
    speech_path = Path(speech_path)
    out_mixed_audio = Path(out_mixed_audio)
    from render_v10_master_shorts import resolve_sfx_file

    timings = _resolve_scene_timings(scenes, total_dur)
    work_dir = out_mixed_audio.parent
    sfx_seg_files = []
    for s_idx, sc in enumerate(scenes):
        dur = float(timings[s_idx]["dur"])
        sfx_tag = (sc.get("foley_sfx") or sc.get("literal_sfx") or "ancient_reverb").strip()
        sfx_file = resolve_sfx_file(sfx_tag)
        seg_sfx = work_dir / f"_cmix_sfx_{s_idx:02d}.mp3"
        active_sfx_len = min(dur, 1.8)
        fade_out_st = max(0.25, active_sfx_len - 0.75)
        if os.path.exists(sfx_file):
            subprocess.run([
                FFMPEG_BIN, "-y", "-i", str(sfx_file), "-t", f"{active_sfx_len:.3f}",
                "-af", (
                    f"aresample=44100,aformat=sample_rates=44100:channel_layouts=stereo,"
                    f"highpass=f=45,lowpass=f=850,afftdn=nf=-28,"
                    f"afade=t=in:st=0:d=0.10,afade=t=out:st={fade_out_st:.2f}:d=0.75,"
                    f"apad=whole_dur={dur:.3f},volume=0.12"
                ),
                "-c:a", "libmp3lame", "-b:a", "192k", str(seg_sfx)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.run([
                FFMPEG_BIN, "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                "-t", f"{dur:.3f}", "-c:a", "libmp3lame", "-b:a", "192k", str(seg_sfx)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        sfx_seg_files.append(seg_sfx)

    sfx_concat_txt = work_dir / "_cmix_sfx_concat.txt"
    with open(sfx_concat_txt, "w", encoding="utf-8") as f:
        for p in sfx_seg_files:
            f.write(f"file '{p.resolve()}'\n")
    sfx_timeline = work_dir / "_cmix_sfx_timeline.mp3"
    subprocess.run([
        FFMPEG_BIN, "-y", "-f", "concat", "-safe", "0", "-i", str(sfx_concat_txt),
        "-c", "copy", str(sfx_timeline)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    fc_audio = (
        "[0:a]aresample=44100,aformat=sample_rates=44100:channel_layouts=stereo,"
        "highpass=f=75,afftdn=nf=-28,equalizer=f=3000:t=q:w=1.2:g=2.4,"
        "acompressor=threshold=-16dB:ratio=2.4:attack=8:release=120:makeup=2.2dB,volume=1.55[voice];"
        "[1:a]aresample=44100,aformat=sample_rates=44100:channel_layouts=stereo,volume=0.08[sfx];"
        "[voice][sfx]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
        "alimiter=limit=0.96[aout]"
    )
    try:
        subprocess.run([
            FFMPEG_BIN, "-y", "-i", str(speech_path), "-i", str(sfx_timeline),
            "-filter_complex", fc_audio, "-map", "[aout]",
            "-c:a", "libmp3lame", "-b:a", "256k", str(out_mixed_audio)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return out_mixed_audio
    except Exception as e:
        print(f"[!] Audio mix error: {e}, falling back to speech")
        shutil.copyfile(str(speech_path), str(out_mixed_audio))
        return out_mixed_audio



def _build_interactive_cta_badge_png(
    cta_mode: str,
    is_vertical: bool,
    is_ar: bool,
    accent_rgba: tuple,
    out_png: str,
) -> None:
    """بناء شارة تفاعل سينمائية أنيقة (لايك + اشتراك + تعليق) في ذروة الاحتفاظ بدون أي إيموجي مكسور."""
    from PIL import Image, ImageDraw
    from render_v10_master_shorts import get_font, shape_ar

    w_canvas, h_canvas = (1080, 1920) if is_vertical else (1920, 1080)
    img = Image.new("RGBA", (w_canvas, h_canvas), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    if is_ar:
        if cta_mode == "like_subscribe":
            txt_raw = "لو القصة شدتك.. اضغط لايك واشترك في القناة الآن!"
        elif cta_mode == "comment_debate":
            txt_raw = "تهرب 🏃 ولا تواجه 👀؟ اكتب (هروب) أو (مواجهة)"
        else:
            txt_raw = "لايك + اشتراك 🔔 واكتب جوابك: (هروب) أو (مواجهة) 👇"
    else:
        if cta_mode == "like_subscribe":
            txt_raw = "ENJOYING THIS MYSTERY? HIT LIKE & SUBSCRIBE NOW!"
        elif cta_mode == "comment_debate":
            txt_raw = "RUN 🏃 or FIGHT 👀? DROP 'RUN' OR 'FIGHT' BELOW!"
        else:
            txt_raw = "LIKE + SUBSCRIBE 🔔 AND DROP YOUR PICK: 'RUN' OR 'FIGHT' 👇"

    f_cta = get_font(34 if is_vertical else 30)
    shaped = shape_ar(txt_raw) if is_ar else txt_raw
    tb = draw.textbbox((0, 0), shaped, font=f_cta, stroke_width=3)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]

    pad_x, pad_y = 36, 16
    bw = min(w_canvas - 80, tw + pad_x * 2)
    bh = th + pad_y * 2
    bx1 = (w_canvas - bw) // 2
    bx2 = bx1 + bw
    by1 = 195 if is_vertical else 118
    by2 = by1 + bh

    draw.rounded_rectangle(
        [bx1, by1, bx2, by2],
        radius=22,
        fill=(185, 16, 28, 232),
        outline=accent_rgba,
        width=4,
    )
    tx = (w_canvas - tw) // 2 - tb[0]
    ty = by1 + pad_y - tb[1]
    draw.text((tx, ty), shaped, font=f_cta, fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))
    img.save(out_png, "PNG")



def _safe_retime(src, dst, vf, dur, loop: bool = False) -> bool:
    """يعيد توقيت/تحجيم كليب. يرجّع False بدل ما يرمي استثناء يقفل الرندر كله.

    المشكلة اللي بيحلها: setpts على كليب ناقص/تالف كان بيرجّع ffmpeg exit 254
    ويرمي CalledProcessError → الجوب كله يفشل والفيديو يتضيع بعد ما اتعمل رندر كامل.

    🔴 (صاحب المشروع 15-12-2026) **سرعة طبيعية 100%**: `loop=True` بيكرّر الكليب
    بدل ما يبطّأه (slow-motion). الكود القديم كان بيستخدم setpts=1.08 و1.10 —
    وده اللي كان بيطلّع المشاهد بطيئة.
    """
    try:
        loop_args = ["-stream_loop", "-1"] if loop else []
        r = subprocess.run(
            [FFMPEG_BIN, "-y", "-threads", "4", *loop_args, "-i", str(src),
             "-vf", vf, "-t", f"{float(dur):.3f}",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-an", str(dst)],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=600)
        if r.returncode == 0 and Path(dst).exists() and Path(dst).stat().st_size > 1024:
            return True
        tail = (r.stderr or b"").decode("utf-8", "ignore").strip().splitlines()[-3:]
        print(f"[!] retime failed rc={r.returncode} {Path(src).name}: {' | '.join(tail)}")
    except Exception as e:
        print(f"[!] retime exception {Path(src).name}: {e}")
    return False


def render_v14_glassmorphic_master_reel(
    video_clips: List[Path],
    audio_path: Path,
    hook_badge: str,
    scenes: List[Dict[str, Any]],
    out_mp4: Path,
    work_dir: Path,
    channel_slug: str = "ch7_aldalil_alakhir",
    hook_3words: str = "",
    lang: str = "",
    channel_title: str = "",
) -> bool:
    """
    محرك الرندرة السينمائي المعتمد V18.5 (Glassmorphic RTL/LTR Cairo-Black Word-by-Word Karaoke + Poster Cover + End Screen + Scene-Locked Literal SFX):
    - يدمج غلاف الصورة المصغرة العمودية عالية التباين (build_vertical_poster_cover_png) في أول 0.28 ثانية لضمان ظهور الغلاف على فيسبوك ريلز ويوتيوب شورتس وتيك توك.
    - يدمج كابشنز الزجاج الداكن (build_karaoke_png) كلمة بكلمة بترتيب عربي RTL أو إنجليزي LTR سليم 100% وبدون أي اسم متحدث (speaker_label="").
    - يدمج بطاقة شاشة النهاية التفاعلية الكاملة (build_end_screen_overlay_png) في آخر 3.6 ثانية من الفيديو.
    - يضبط جودة الصورة على 1080p HD الحقيقية (-crf 18 -maxrate 8500k).
    """
    from render_v10_master_shorts import (
        build_karaoke_png,
        build_end_screen_overlay_png,
        build_vertical_poster_cover_png,
        CHANNEL_ACCENT_COLORS,
    )

    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    ov_dir = work_dir / "v14_karaoke_overlays"
    ov_dir.mkdir(parents=True, exist_ok=True)

    accent = CHANNEL_ACCENT_COLORS.get(channel_slug, (255, 215, 0, 255))
    total_dur = get_audio_duration(Path(audio_path))
    timings = _resolve_scene_timings(scenes, total_dur)
    # 🔴 لغة الفيديو من القناة (15-12-2026) — مفيش تخمين من النص
    if lang:
        is_ar_video = str(lang).lower().startswith("ar")
    else:
        is_ar_video = _has_arabic(hook_badge + " " + " ".join(str(sc.get("dialogue", "")) for sc in scenes[:2]))

    subbed_clips = []
    num_scenes = len(scenes)
    for idx, sc in enumerate(scenes):
        sc_dur = float(timings[idx]["dur"]) if idx < len(timings) else (total_dur / max(1, num_scenes))
        raw_vp = Path(video_clips[idx]) if idx < len(video_clips) else Path(video_clips[-1])
        base_clip = work_dir / f"v14_base_clip_{idx:02d}.mp4"
        raw_v_dur = max(1.0, get_audio_duration(raw_vp))
        # V28.0: إذا كان المشهد أطول من الكادر المتحرك الخام، نعمل تقطيع كاميرا سينمائي مزدوج (Wide -> Close-Up) بسرعة طبيعية 100% لمنع أي بطء Slow-Motion
        if sc_dur > raw_v_dur * 1.25:
            d1 = round(sc_dur * 0.52, 3)
            d2 = round(max(0.8, sc_dur - d1), 3)
            vsub1 = work_dir / f"v14_vsub1_{idx:02d}.mp4"
            vsub2 = work_dir / f"v14_vsub2_{idx:02d}.mp4"
            vf1 = "setpts=PTS,scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,fps=30,format=yuv420p"
            vf2 = "setpts=PTS,scale=1320:2346:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920:120:180,fps=30,format=yuv420p"
            for sp, vd, vff in ((vsub1, d1, vf1), (vsub2, d2, vf2)):
                _ok = _safe_retime(raw_vp, sp, vff, vd, loop=True)
                if not _ok:
                    # لو حتى الفلتر البسيط فشل، استخدم نسخة بدون setpts
                    _ok = _safe_retime(raw_vp, sp,
                                       "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,"
                                       "crop=1080:1920,fps=30,format=yuv420p", vd, loop=True)
                if not _ok:
                    raise RuntimeError(f"تعذّر تجهيز الكادر {raw_vp.name} (حتى بدون setpts) — الملف الخام تالف")
            vsub_list = work_dir / f"v14_vsub_list_{idx:02d}.txt"
            vsub_list.write_text(f"file '{vsub1.resolve()}'\nfile '{vsub2.resolve()}'\n", encoding="utf-8")
            subprocess.run([
                FFMPEG_BIN, "-y", "-f", "concat", "-safe", "0", "-i", str(vsub_list),
                "-c", "copy", str(base_clip)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            # 🔴 سرعة طبيعية 100% (صاحب المشروع 15-12-2026): مفيش slow-motion خالص.
            # لو المشهد أطول من الكليب الخام، بنكرّر الكليب بدل ما نبطّأه.
            vf = (
                "setpts=PTS,"
                "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,"
                "crop=1080:1920,"
                "fps=30,format=yuv420p"
            )
            _need_loop = sc_dur > raw_v_dur + 0.05
            _ok = _safe_retime(raw_vp, base_clip, vf, sc_dur, loop=_need_loop)
            if not _ok:
                _ok = _safe_retime(raw_vp, base_clip,
                                   "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,"
                                   "crop=1080:1920,fps=30,format=yuv420p", sc_dur, loop=_need_loop)
            if not _ok:
                raise RuntimeError(f"تعذّر تجهيز الكادر {raw_vp.name} (حتى بدون setpts) — الملف الخام تالف")

        dialogue = (
            sc.get("dialogue")
            or sc.get("narration_part")
            or sc.get("narration")
            or sc.get("voiceover")
            or sc.get("subtitle")
            or sc.get("caption")
            or sc.get("text")
            or ""
        ).strip()
        words = [w for w in dialogue.split() if w.strip() and w.strip(".… ") != ""]
        speaker_label = ""  # منع كتابة اسم المتحدث في الترجمة نهائياً

        chunk_size = 4
        chunks = [words[i : i + chunk_size] for i in range(0, len(words), chunk_size)]
        total_words = max(1, len(words))
        word_timings = sc.get("word_timings") or []

        # إذا لم تتوفر توقيتات Whisper الكاملة، استخدم توزيع وزن الحروف والوقفات الطبيعية
        if len(word_timings) != len(words):
            char_weights = [max(2.0, len(re.sub(r"[^\w\u0600-\u06FF]", "", w)) + (1.8 if any(p in w for p in ("،", ".", "!", "؟", "..")) else 0.0)) for w in words] or [1.0]
            sum_cw = sum(char_weights)
            word_timings = []
            acc_t = 0.0
            for cw in char_weights:
                wd = sc_dur * (cw / sum_cw)
                word_timings.append([round(acc_t, 3), round(acc_t + wd, 3)])
                acc_t += wd

        inputs = ["-i", str(base_clip)]
        filter_steps = []
        last_v = "0:v"
        ov_counter = 1
        global_w_idx = 0

        for c_idx, chunk in enumerate(chunks):
            for w_idx in range(len(chunk)):
                png_path = ov_dir / f"sc{idx:02d}_c{c_idx:02d}_w{w_idx:02d}.png"
                build_karaoke_png(chunk, w_idx, hook_badge, accent, str(png_path), speaker_label)
                if global_w_idx < len(word_timings):
                    t_start = float(word_timings[global_w_idx][0])
                    t_end = float(word_timings[global_w_idx][1])
                else:
                    sec_per_word = sc_dur / total_words
                    t_start = global_w_idx * sec_per_word
                    t_end = t_start + sec_per_word
                if c_idx == len(chunks) - 1 and w_idx == len(chunk) - 1:
                    t_end = sc_dur + 0.05
                global_w_idx += 1

                inputs.extend(["-loop", "1", "-i", str(png_path)])
                next_v = f"v{ov_counter}"
                filter_steps.append(
                    f"[{last_v}][{ov_counter}:v]overlay=0:0:enable='between(t,{t_start:.3f},{t_end:.3f})'[{next_v}]"
                )
                last_v = next_v
                ov_counter += 1

        # استخدام غلاف لجنة التحكيم الرباعية بالذكاء الاصطناعي (4-AI Vision Jury Winner) إذا كان جاهزاً، أو توليده من الكادر الخام النظيف
        if idx == 0:
            first_frame_jpg = out_mp4.with_name(f"raw_frame_{out_mp4.stem}.jpg")
            cover_png = out_mp4.with_name(f"cover_9x16_{out_mp4.stem}.png")
            cover_jpg = out_mp4.with_name(f"cover_9x16_{out_mp4.stem}.jpg")
            cover_16x9_jpg = out_mp4.with_name(f"cover_16x9_{out_mp4.stem}.jpg")
            try:
                subprocess.run(
                    [FFMPEG_BIN, "-y", "-ss", "00:00:00.40", "-i", str(base_clip), "-frames:v", "1", str(first_frame_jpg)],
                    check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                )
                poster_3w = hook_3words or " ".join(words[:3]) or hook_badge
                if not cover_png.exists() or cover_png.stat().st_size < 15000:
                    build_vertical_poster_cover_png(str(first_frame_jpg), poster_3w, hook_badge, accent, str(cover_png))
                if cover_png.exists():
                    from PIL import Image
                    if not cover_jpg.exists():
                        Image.open(cover_png).convert("RGB").save(cover_jpg, "JPEG", quality=93)
                    if not cover_16x9_jpg.exists():
                        _build_horizontal_poster_cover_png(str(first_frame_jpg), poster_3w, hook_badge, accent, str(cover_16x9_jpg))
                    inputs.extend(["-i", str(cover_png)])
                    next_v = f"v{ov_counter}"
                    filter_steps.append(
                        f"[{last_v}][{ov_counter}:v]overlay=0:0:enable='between(t,0.00,0.04)'[{next_v}]"
                    )
                    last_v = next_v
                    ov_counter += 1
            except Exception as cov_e:
                print(f"[!] Standalone vertical poster cover notice: {cov_e}")

        # V28.0: إظهار شارة التفاعل البصرية (لايك + اشتراك + تعليق) في التوقيت النفسي المثالي (المشهد 9 والمشهد الأخير)
        cta_mode = str(sc.get("cta_overlay") or ("like_subscribe" if idx == 8 else ("comment_subscribe" if idx == num_scenes - 1 else ""))).strip()
        if cta_mode:
            cta_png = ov_dir / f"cta_v_{idx:02d}.png"
            _build_interactive_cta_badge_png(cta_mode, True, is_ar_video, accent, str(cta_png))
            inputs.extend(["-i", str(cta_png)])
            next_v = f"v{ov_counter}"
            c_start = max(0.15, sc_dur * 0.20)
            c_end = max(c_start + 1.5, sc_dur - 0.10)
            filter_steps.append(
                f"[{last_v}][{ov_counter}:v]overlay=0:0:enable='between(t,{c_start:.3f},{c_end:.3f})'[{next_v}]"
            )
            last_v = next_v
            ov_counter += 1

        sc_subbed = work_dir / f"v14_subbed_{idx:02d}.mp4"
        cmd = (
            [FFMPEG_BIN, "-y", "-threads", "4"]
            + inputs
            + [
                "-filter_complex", ";".join(filter_steps),
                "-map", f"[{last_v}]",
                "-t", f"{sc_dur:.3f}",
                "-r", "30",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
                "-maxrate", "10000k", "-bufsize", "20000k",
                "-pix_fmt", "yuv420p", "-an",
                str(sc_subbed)
            ]
        )
        _r = subprocess.run(cmd, capture_output=True, text=True)
        if _r.returncode != 0 or not sc_subbed.exists() or sc_subbed.stat().st_size < 20000:
            _e = (_r.stderr or "").strip().splitlines()
            print(f"   [!] تراكب النص فشل للمشهد {idx}: {_e[-1] if _e else 'unknown'}")
            # بدل ما نرمي الزوج كله: استخدم الكادر الأساسي بدون تراكب نص
            try:
                import shutil as _sh
                _sh.copyfile(base_clip, sc_subbed)
                print(f"   [i] استُخدم الكادر بدون نص للمشهد {idx}")
            except Exception as _e2:
                print(f"   [x] فشل نسخ الكادر: {_e2}")
        subbed_clips.append(sc_subbed)

    v_concat = work_dir / "v14_subbed_concat.txt"
    with open(v_concat, "w", encoding="utf-8") as f:
        for p in subbed_clips:
            f.write(f"file '{p.resolve()}'\n")
    visual_master = work_dir / "v14_visual_master.mp4"
    # concat بالنسخ بيفشل لو المشاهد مش متطابقة في الترميز/الدقة،
    # وده كان بيرمي الفيلم الطويل كله. لو فشل نعيد الترميز الموحّد.
    _cat = subprocess.run([
        FFMPEG_BIN, "-y", "-f", "concat", "-safe", "0", "-i", str(v_concat),
        "-c", "copy", str(visual_master)
    ], capture_output=True, text=True)
    if _cat.returncode != 0 or not visual_master.exists() or visual_master.stat().st_size < 50000:
        print(f"   [i] concat بالنسخ فشل — إعادة ترميز موحّدة لـ {len(subbed_clips)} مشهد")
        _cat2 = subprocess.run([
            FFMPEG_BIN, "-y", "-f", "concat", "-safe", "0", "-i", str(v_concat),
            "-vf", "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,"
                   "crop=1920:1080,fps=30,setsar=1,format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-an",
            str(visual_master)
        ], capture_output=True, text=True)
        if _cat2.returncode != 0 or not visual_master.exists():
            _ee = (_cat2.stderr or "").strip().splitlines()
            print(f"   [!] concat الموحّد فشل كمان: {_ee[-1] if _ee else 'unknown'}")
    vid_dur = get_audio_duration(visual_master)
    voice_dur = get_audio_duration(Path(audio_path))
    if voice_dur <= 0 or vid_dur + 0.20 < voice_dur:
        raise RuntimeError(f"Visual timeline ends before narration ({vid_dur:.2f}s vs {voice_dur:.2f}s)")

    # المكساج الصوتي السينمائي النقي V15.1 (بدون tension_drone.wav وبدون أي تشويش خلفية مستمر):
    # مؤثر فولي قصير غير متكرر (1.8 ثانية فقط) بفلتر lowpass=f=850,afftdn=nf=-28 وصوت بشري نقي 100%
    from render_v10_master_shorts import resolve_sfx_file
    sfx_seg_files = []
    for idx, sc in enumerate(scenes):
        dur = float(timings[idx]["dur"]) if idx < len(timings) else (vid_dur / max(1, len(scenes)))
        sfx_tag = (sc.get("foley_sfx") or sc.get("literal_sfx") or "ancient_reverb").strip()
        sfx_file = resolve_sfx_file(sfx_tag)
        seg_sfx = work_dir / f"v14_sfx_seg_{idx:02d}.mp3"
        active_sfx_len = min(dur, 1.8)
        fade_out_st = max(0.25, active_sfx_len - 0.75)
        if os.path.exists(sfx_file):
            subprocess.run([
                FFMPEG_BIN, "-y",
                "-i", str(sfx_file),
                "-t", f"{active_sfx_len:.3f}",
                "-af", (
                    f"aresample=44100,aformat=sample_rates=44100:channel_layouts=stereo,"
                    f"highpass=f=45,lowpass=f=850,afftdn=nf=-28,"
                    f"afade=t=in:st=0:d=0.10,afade=t=out:st={fade_out_st:.2f}:d=0.75,"
                    f"apad=whole_dur={dur:.3f},volume=0.12"
                ),
                "-c:a", "libmp3lame", "-b:a", "192k",
                str(seg_sfx)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.run([
                FFMPEG_BIN, "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                "-t", f"{dur:.3f}", "-c:a", "libmp3lame", "-b:a", "192k", str(seg_sfx)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        sfx_seg_files.append(seg_sfx)

    sfx_concat_txt = work_dir / "v14_sfx_concat.txt"
    with open(sfx_concat_txt, "w", encoding="utf-8") as f:
        for p in sfx_seg_files:
            f.write(f"file '{p.resolve()}'\n")
    sfx_timeline = work_dir / "v14_sfx_timeline.mp3"
    subprocess.run([
        FFMPEG_BIN, "-y", "-f", "concat", "-safe", "0", "-i", str(sfx_concat_txt),
        "-c", "copy", str(sfx_timeline)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    master_audio = work_dir / "v14_master_audio.mp3"
    fc_audio = (
        "[0:a]aresample=44100,aformat=sample_rates=44100:channel_layouts=stereo,"
        "highpass=f=75,afftdn=nf=-28,equalizer=f=3000:t=q:w=1.2:g=2.4,"
        "acompressor=threshold=-16dB:ratio=2.4:attack=8:release=120:makeup=2.2dB,volume=1.55[voice];"
        "[1:a]aresample=44100,aformat=sample_rates=44100:channel_layouts=stereo,volume=0.08[sfx];"
        "[voice][sfx]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
        "alimiter=limit=0.96[aout]"
    )
    subprocess.run([
        FFMPEG_BIN, "-y", "-threads", "2",
        "-i", str(audio_path),
        "-i", str(sfx_timeline),
        "-filter_complex", fc_audio,
        "-map", "[aout]",
        "-t", f"{vid_dur:.3f}",
        "-c:a", "libmp3lame", "-b:a", "192k",
        str(master_audio)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # ⚠️ المدة النهائية = مدة الراوي (+0.35 ثانية ذيل) مش مجموع الكادرات.
    # قبل كده كان بياخد vid_dur (المجموع) فالفيديو يخرج 64-66ث بينما الكلام 60ث
    # والبوابة ترفضه. ده مش قص للكلام — ده منع الفيديو إنه يفضل واقف بعد آخر كلمة.
    out_dur = min(vid_dur, voice_dur + 0.35)
    subprocess.run([
        FFMPEG_BIN, "-y",
        "-i", str(visual_master),
        "-i", str(master_audio),
        "-t", f"{out_dur:.3f}",
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        str(out_mp4)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"[✓] مدة الماستر {out_dur:.2f}ث (كلام {voice_dur:.2f}ث | تايم لاين بصري {vid_dur:.2f}ث)")

    return out_mp4.exists() and out_mp4.stat().st_size > 50000


def _sanitize_clip_list(clips, fallbacks=()):
    """يرجّع قائمة ملفات موجودة فعلاً. أي مشهد ناقص نستعير له أقرب مقطع صالح
    بدل ما نكتب مسار مش موجود فيسبب فشل concat بـ 254."""
    good = [p for p in clips if p is not None and Path(p).exists() and Path(p).stat().st_size > 10000]
    if not good:
        good = [Path(p) for p in fallbacks if p is not None and Path(p).exists()]
    if not good:
        return []
    out = []
    for p in clips:
        if p is not None and Path(p).exists() and Path(p).stat().st_size > 10000:
            out.append(Path(p))
        else:
            out.append(good[-1])
    return out


def _is_pair1_visual_channel(channel_slug: str) -> bool:
    return str(channel_slug or "").lower() in {
        "ch1_serdab_alasateer", "ch8_mythic_vault_en",
        "fb_ch1_mythic_lore", "fb_ch6_mythic_vault_en",
    }


def _source_loop_args(pair1: bool) -> list[str]:
    """Pair 1 must never loop a motion clip to hide an audio/visual time gap."""
    return [] if pair1 else ["-stream_loop", "-1"]


def _pair1_short_duration_ok(duration_sec: float, final_render: bool = False) -> bool:
    """No story-time cap for Pair 1; only require a positive, naturally rendered runtime."""
    minimum = float(os.environ.get("EQ_PAIR1_SHORT_MIN_SEC", "1.0"))
    raw_maximum = os.environ.get("EQ_PAIR1_SHORT_MAX_SEC", "").strip()
    maximum = float(raw_maximum) if raw_maximum else float("inf")
    tolerance = float(os.environ.get("EQ_PAIR1_RENDER_TOL_SEC", "0.5")) if final_render else 0.0
    try:
        duration = float(duration_sec)
    except (TypeError, ValueError):
        return False
    return minimum <= duration <= maximum + tolerance


def _pair1_motion_coverage_report(
    video_clips: List[Path],
    scenes: List[Dict[str, Any]],
    total_dur: float,
    duration_reader=None,
    tolerance_sec: float = PAIR1_SCENE_COVERAGE_TOLERANCE_SEC,
) -> tuple[list[Dict[str, float]], list[float], list[str]]:
    """Measure every source clip against the exact master-audio scene timeline."""
    if len(video_clips) != len(scenes) or not scenes:
        raise RuntimeError("Pair-1 coverage audit requires exactly one motion clip per scene")
    normalized_paths = [str(Path(path).resolve()) for path in video_clips]
    if len(set(normalized_paths)) != len(normalized_paths):
        raise RuntimeError("Pair-1 motion coverage forbids reusing one source clip across scenes")
    measured_total = float(total_dur)
    tolerance = float(tolerance_sec)
    if not math.isfinite(measured_total) or measured_total <= 0.0:
        raise RuntimeError("Pair-1 coverage audit requires a valid measured master-audio duration")
    if not math.isfinite(tolerance) or tolerance < 0.0:
        raise RuntimeError("Pair-1 coverage tolerance must be a finite non-negative value")
    for idx, scene in enumerate(scenes, 1):
        try:
            weight = float(scene["audio_duration"])
        except (KeyError, TypeError, ValueError) as exc:
            raise RuntimeError(f"Pair-1 scene {idx} has no valid measured narration duration") from exc
        if not math.isfinite(weight) or weight <= 0.0:
            raise RuntimeError(f"Pair-1 scene {idx} has an invalid measured narration duration")
    reader = duration_reader or (lambda path: get_audio_duration(Path(path), strict=True))
    timings = _resolve_scene_timings(scenes, measured_total)
    available_durations: list[float] = []
    problems: list[str] = []
    for idx, (raw, timing) in enumerate(zip(video_clips, timings)):
        available = float(reader(Path(raw)))
        if not math.isfinite(available) or available <= 0.0:
            raise RuntimeError(f"Pair-1 motion scene {idx + 1} has an invalid measured duration: {available!r}")
        available_durations.append(available)
        required = float(timing["dur"])
        if available + tolerance < required:
            gap = required - available
            problems.append(
                f"scene {idx + 1}: motion {available:.2f}s / narration {required:.2f}s "
                f"(short by {gap:.2f}s)"
            )
    return timings, available_durations, problems


def _require_complete_motion_clips(video_clips: List[Path], scenes: List[Dict[str, Any]], kind: str) -> None:
    """Fail before retime/concat if any required real I2V segment is absent."""
    expected = len(scenes)
    if expected <= 0 or len(video_clips) < expected:
        raise RuntimeError(f"{kind}: expected {expected} moving clips, received {len(video_clips)}")
    for idx in range(expected):
        raw = video_clips[idx]
        path = Path(raw) if raw is not None else None
        if path is None or not path.exists() or path.stat().st_size < 50_000:
            name = str(path) if path is not None else "<missing path>"
            raise RuntimeError(f"{kind}: scene {idx + 1}/{expected} has no valid real-motion clip ({name}); aborting before mux")


def _pair1_blur_panel_filter() -> str:
    """Pair-1 full-screen 9:16 frame; no horizontal inset or blurred filler."""
    return (
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,"
        "crop=1080:1920,fps=30,setsar=1,format=yuv420p[v]"
    )


def _build_pair1_short_overlays(work_dir: Path, lang: str) -> tuple[Path, Path]:
    """Small channel mark and quiet end CTA; no opening poster/still frame."""
    from PIL import Image, ImageDraw
    from render_v10_master_shorts import get_font, shape_ar

    badge_path = work_dir / "pair1_badge_overlay.png"
    cta_path = work_dir / "pair1_cta_overlay.png"
    canvas = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    source = Path(__file__).resolve().parent / "branding" / "pair_1_presenter_badge.png"
    if source.exists():
        badge = Image.open(source).convert("RGBA")
        badge.thumbnail((104, 104), Image.Resampling.LANCZOS)
        canvas.alpha_composite(badge, (1080 - badge.width - 34, 34))
    canvas.save(badge_path, "PNG")

    cta = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(cta)
    text = "الحلقة الكاملة على القناة" if str(lang).lower().startswith("ar") else "WATCH THE FULL EPISODE"
    shaped = shape_ar(text) if str(lang).lower().startswith("ar") else text
    font = get_font(48 if str(lang).lower().startswith("ar") else 44)
    box = draw.textbbox((0, 0), shaped, font=font, stroke_width=1)
    tw, th = box[2] - box[0], box[3] - box[1]
    pad_x, pad_y = 38, 22
    x1 = (1080 - tw - pad_x * 2) // 2
    y1 = 1630
    draw.rounded_rectangle(
        (x1, y1, x1 + tw + pad_x * 2, y1 + th + pad_y * 2),
        radius=26, fill=(12, 12, 10, 190), outline=(204, 171, 104, 220), width=2
    )
    draw.text(((1080 - tw) // 2, y1 + pad_y - box[1]), shaped, font=font,
              fill=(250, 247, 238, 255), stroke_width=1, stroke_fill=(20, 18, 14, 220))
    cta.save(cta_path, "PNG")
    return badge_path, cta_path


def _render_pair1_reference_style_reel(
    video_clips: List[Path], audio_path: Path, scenes: List[Dict[str, Any]],
    out_mp4: Path, work_dir: Path, lang: str,
) -> bool:
    """Render Pair-1 as native full-frame 9:16 without retiming or looping clips."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    total_dur = get_audio_duration(Path(audio_path), strict=True)
    if not _pair1_short_duration_ok(total_dur):
        raise RuntimeError(f"Pair-1 story narration has invalid duration {total_dur:.2f}s")
    if len(video_clips) != len(scenes) or not scenes:
        raise RuntimeError("Pair-1 Shorts need one generated motion clip per scene; no duplicate/fallback plates")
    _require_complete_motion_clips(video_clips, scenes, "pair-1 native-vertical Shorts")
    timings, available_durations, coverage_problems = _pair1_motion_coverage_report(
        video_clips, scenes, total_dur
    )
    if coverage_problems:
        raise RuntimeError(
            "Pair-1 natural-speed motion coverage failed before mux: "
            + "; ".join(coverage_problems)
            + ". Refusing looping or slow motion."
        )
    segments: list[Path] = []
    graph = _pair1_blur_panel_filter()
    for idx, raw in enumerate(video_clips):
        raw = Path(raw)
        target_dur = float(timings[idx]["dur"])
        available = available_durations[idx]
        if available + PAIR1_SCENE_COVERAGE_TOLERANCE_SEC < target_dur:
            raise RuntimeError(
                f"Pair-1 Shorts scene {idx+1} has {available:.2f}s motion for {target_dur:.2f}s narration; "
                "refuse looping or slow motion."
            )
        seg = work_dir / f"pair1_blur_panel_{idx:02d}.mp4"
        subprocess.run([
            FFMPEG_BIN, "-y", "-i", str(raw), "-t", f"{target_dur:.3f}",
            "-filter_complex", graph, "-map", "[v]", "-an", "-r", "30",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
            "-pix_fmt", "yuv420p", str(seg)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not seg.exists() or seg.stat().st_size < 20_000:
            raise RuntimeError(f"Pair-1 Shorts scene {idx+1}: vertical blur-panel render failed")
        segments.append(seg)

    concat_list = work_dir / "pair1_blur_panel_concat.txt"
    concat_list.write_text("".join(f"file '{x.resolve()}'\n" for x in segments), encoding="utf-8")
    visual = work_dir / "pair1_blur_panel_visual.mp4"
    subprocess.run([
        FFMPEG_BIN, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-c", "copy", str(visual)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    mixed = work_dir / "pair1_short_mixed_audio.mp3"
    build_cinema_audio_mix(Path(audio_path), total_dur, scenes, mixed)
    badge, cta = _build_pair1_short_overlays(work_dir, lang)
    cta_start = max(0.0, total_dur - 4.0)
    filter_complex = (
        "[0:v][2:v]overlay=0:0[tmp];"
        f"[tmp][3:v]overlay=0:0:enable='between(t,{cta_start:.3f},{total_dur:.3f})'[v]"
    )
    subprocess.run([
        FFMPEG_BIN, "-y", "-i", str(visual), "-i", str(mixed),
        "-loop", "1", "-i", str(badge), "-loop", "1", "-i", str(cta),
        "-filter_complex", filter_complex, "-map", "[v]", "-map", "1:a:0",
        "-t", f"{total_dur:.3f}", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "19", "-maxrate", "7000k", "-bufsize", "14000k",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", str(out_mp4)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    final_dur = get_audio_duration(out_mp4, strict=True)
    if not _pair1_short_duration_ok(final_dur, final_render=True):
        raise RuntimeError(f"Pair-1 Shorts final duration {final_dur:.2f}s is invalid")
    return out_mp4.exists() and out_mp4.stat().st_size > 50_000


def render_vertical_reel(
    video_clips: List[Path],
    audio_path: Path,
    hook_badge: str,
    scenes: List[Dict[str, Any]],
    out_mp4: Path,
    work_dir: Path,
    channel_slug: str = "ch7_aldalil_alakhir",
    hook_3words: str = "",
    lang: str = "",
    channel_title: str = "",
) -> bool:
    if _is_pair1_visual_channel(channel_slug):
        _require_complete_motion_clips(video_clips, scenes, "pair-1 vertical reel")
        return _render_pair1_reference_style_reel(
            video_clips=video_clips,
            audio_path=audio_path,
            scenes=scenes,
            out_mp4=out_mp4,
            work_dir=work_dir,
            lang=lang,
        )
    try:
        return render_v14_glassmorphic_master_reel(
            video_clips=video_clips,
            audio_path=audio_path,
            hook_badge=hook_badge,
            scenes=scenes,
            out_mp4=out_mp4,
            work_dir=work_dir,
            channel_slug=channel_slug,
            hook_3words=hook_3words,
            lang=lang,
            channel_title=channel_title,
        )
    except Exception as _v14_err:
        print(f"[!] V14 glassmorphic renderer fallback notice: {_v14_err}")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    total_dur = get_audio_duration(audio_path)

    if not video_clips:
        return False

    timings = _resolve_scene_timings(scenes, total_dur)
    seg_paths = []

    for i, vp in enumerate(video_clips):
        seg = work_dir / f"seg_{i}.mp4"
        vp = Path(vp)
        clip_dur = timings[i]["dur"] if i < len(timings) else (total_dur / len(video_clips))
        if not vp.exists() or vp.stat().st_size < 10000:
            # 🔴 بند 2: ممنوع مقاطع إجرائية/لوحة ثابتة — نكرّر أقرب مشهد ناجح بدل أي بديل رمادي
            _rep = None
            for _c in video_clips:
                if Path(_c).exists() and Path(_c).stat().st_size >= 10000:
                    _rep = Path(_c)
                    break
            if _rep is not None:
                try:
                    import shutil as _sh0
                    _sh0.copyfile(_rep, seg)
                except Exception:
                    pass
            else:
                _generate_procedural_segment(seg, is_vertical=True, duration_sec=clip_dur)
            seg_paths.append(seg)
            continue

        vf = (
            "scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,"
            "eq=contrast=1.10:brightness=-0.01:saturation=1.16"
        )
        try:
            subprocess.run([
                FFMPEG_BIN, "-y", "-stream_loop", "-1", "-i", str(vp), "-t", f"{clip_dur:.2f}",
                "-vf", vf, "-r", "30", "-c:v", "libx264", "-preset", "ultrafast", "-threads", "1", "-crf", "20",
                "-pix_fmt", "yuv420p", "-an", str(seg)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            _generate_procedural_segment(seg, is_vertical=True, duration_sec=clip_dur)
        seg_paths.append(seg)

    concat_txt = work_dir / "concat.txt"
    with open(concat_txt, "w", encoding="utf-8") as f:
        for sf in seg_paths:
            f.write(f"file '{sf.resolve()}'\n")

    merged_v = work_dir / "merged.mp4"
    try:
        subprocess.run([
            FFMPEG_BIN, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-c", "copy", str(merged_v)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        if seg_paths and seg_paths[0].exists():
            shutil.copy(seg_paths[0], merged_v)
        else:
            # 🔴 بند 2: ممنوع الإجراء الرمادي — لو مفيش أي مقطع، سيب الملف ناقص
            # (البوابة النهائية هترفض النشر بدل ما تنشر فيديو رمادي).
            print("[!] No visual segments available and procedural fallback is forbidden.")

    ass_p = work_dir / "subs.ass"
    build_ass_subtitles(scenes, hook_badge, total_dur, ass_p, audio_path=audio_path,
                        is_vertical=True, lang=lang, channel_title=channel_title)

    mixed_a = work_dir / "cinema_mixed_audio.mp3"
    build_cinema_audio_mix(audio_path, total_dur, scenes, mixed_a)

    vf_final = f"subtitles='{ass_p}':fontsdir='{FONTS_DIR}'"
    has_audio = mixed_a.exists() and mixed_a.stat().st_size > 1000

    cmd = [FFMPEG_BIN, "-y", "-i", str(merged_v)]
    if has_audio:
        cmd.extend(["-i", str(mixed_a)])
    cmd.extend([
        "-vf", vf_final,
        "-c:v", "libx264", "-preset", "ultrafast", "-threads", "1", "-crf", "24",
        "-maxrate", "2500k", "-bufsize", "5000k",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart"
    ])
    if has_audio:
        cmd.extend(["-c:a", "aac", "-b:a", "192k", "-shortest"])
    cmd.append(str(out_mp4))

    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        print(f"[!] Encode with subtitles failed ({e}), rendering fallback stream...")
        shutil.copy(merged_v, out_mp4)

    return out_mp4.exists() and out_mp4.stat().st_size > 50000


def _build_horizontal_karaoke_png(
    words: list,
    active_idx: int,
    badge_text: str,
    accent_rgba: tuple,
    out_png: str,
):
    from PIL import Image, ImageDraw
    from render_v10_master_shorts import get_font, shape_ar

    img = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 1. Top-Right Glassmorphic Channel Badge (1920x1080)
    badge_font = get_font(28)
    shaped_badge = shape_ar(badge_text)
    bb = draw.textbbox((0, 0), shaped_badge, font=badge_font)
    bw = bb[2] - bb[0]
    bh = bb[3] - bb[1]
    bx2 = 1860
    bx1 = bx2 - bw - 44
    by1 = 44
    by2 = by1 + bh + 26
    draw.rounded_rectangle([bx1, by1, bx2, by2], radius=20, fill=(10, 12, 18, 185), outline=accent_rgba, width=2)
    draw.text((bx1 + 22, by1 + 9), shaped_badge, font=badge_font, fill=(255, 255, 255, 255))

    # 2. Karaoke Word-by-Word Subtitle Box at bottom (y=885)
    sub_font = get_font(48)
    shaped_words = [shape_ar(w) for w in words]
    space_w = 18
    word_metrics = []
    for sw in shaped_words:
        wb = draw.textbbox((0, 0), sw, font=sub_font, stroke_width=4)
        word_metrics.append((sw, wb[2] - wb[0], wb[3] - wb[1]))

    total_w = sum(m[1] for m in word_metrics) + space_w * max(0, len(word_metrics) - 1)
    max_h = max((m[2] for m in word_metrics), default=58)

    pad_x, pad_y = 36, 20
    box_w = min(1720, total_w + pad_x * 2)
    box_h = max_h + pad_y * 2
    box_x1 = (1920 - box_w) // 2
    box_y1 = 885
    box_x2 = box_x1 + box_w
    box_y2 = box_y1 + box_h

    draw.rounded_rectangle(
        [box_x1, box_y1, box_x2, box_y2],
        radius=24,
        fill=(8, 10, 16, 195),
        outline=(255, 255, 255, 55),
        width=2,
    )

    is_rtl = _has_arabic(" ".join(shaped_words))
    text_y = box_y1 + pad_y - 5
    if is_rtl:
        cur_right = (1920 + total_w) // 2
        for w_idx, (sw, ww, wh) in enumerate(word_metrics):
            wx = cur_right - ww
            is_active = w_idx == active_idx
            fill_col = accent_rgba if is_active else (255, 255, 255, 255)
            if is_active:
                draw.rounded_rectangle(
                    [wx - 9, box_y1 + 8, wx + ww + 9, box_y2 - 8],
                    radius=12,
                    fill=(accent_rgba[0], accent_rgba[1], accent_rgba[2], 48),
                )
            draw.text((wx, text_y), sw, font=sub_font, fill=fill_col, stroke_width=4, stroke_fill=(0, 0, 0, 255))
            cur_right = wx - space_w
    else:
        cur_left = (1920 - total_w) // 2
        for w_idx, (sw, ww, wh) in enumerate(word_metrics):
            wx = cur_left
            is_active = w_idx == active_idx
            fill_col = accent_rgba if is_active else (255, 255, 255, 255)
            if is_active:
                draw.rounded_rectangle(
                    [wx - 9, box_y1 + 8, wx + ww + 9, box_y2 - 8],
                    radius=12,
                    fill=(accent_rgba[0], accent_rgba[1], accent_rgba[2], 48),
                )
            draw.text((wx, text_y), sw, font=sub_font, fill=fill_col, stroke_width=4, stroke_fill=(0, 0, 0, 255))
            cur_left = wx + ww + space_w

    img.save(out_png, "PNG")


def _build_horizontal_poster_cover_png(
    base_frame_path: str,
    hook_3words: str,
    badge_text: str,
    accent_rgba: tuple,
    out_png: str,
):
    from PIL import Image, ImageDraw, ImageEnhance
    from render_v10_master_shorts import get_font, shape_ar, _clean_3word_hook

    # منع الرسم فوق غلاف يحتوي مسبقاً على نصوص (استخدام الكادر الخام النظيف دائماً)
    bp = Path(base_frame_path)
    if bp.name.startswith(("cover_9x16_", "cover_16x9_", "thumb_")):
        stem_clean = re.sub(r"^(cover_9x16_|cover_16x9_|thumb_)", "", bp.stem)
        raw_cand = bp.with_name(f"raw_frame_{stem_clean}.jpg")
        if raw_cand.exists():
            base_frame_path = str(raw_cand)

    if os.path.exists(base_frame_path):
        src_img = Image.open(base_frame_path).convert("RGB")
        sw, sh = src_img.size
        # إذا كان المصدر صورة غلاف قديمة فيها نصوص في الأعلى والأسفل، نقص المنطقة الوسطى النظيفة فقط (بدون أي نصوص سابقة)
        if Path(base_frame_path).name.startswith(("cover_", "thumb_")):
            src_img = src_img.crop((int(sw * 0.04), int(sh * 0.14), int(sw * 0.96), int(sh * 0.60)))
            sw, sh = src_img.size
        # تحويل ذكي بأبعاد 1280x720 (Crop-to-Fill من المنتصف بدون مطّ الصورة)
        target_ratio = 1280.0 / 720.0
        cur_ratio = sw / max(1.0, float(sh))
        if cur_ratio < target_ratio:
            new_h = int(sw / target_ratio)
            y0 = max(0, int((sh - new_h) * 0.35))
            src_img = src_img.crop((0, y0, sw, min(sh, y0 + new_h)))
        bg = src_img.resize((1280, 720))
        bg = ImageEnhance.Contrast(bg).enhance(1.26)
        bg = ImageEnhance.Color(bg).enhance(1.20)
        bg = ImageEnhance.Sharpness(bg).enhance(1.28)
    else:
        bg = Image.new("RGB", (1280, 720), (10, 14, 24))

    overlay = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rectangle([12, 12, 1268, 708], outline=accent_rgba, width=6)

    # شارة القناة العلوية الموحدة (صندوق علوي نظيف واحد فقط)
    if badge_text:
        b_font = get_font(30)
        sh_badge = shape_ar(badge_text)
        bb = draw.textbbox((0, 0), sh_badge, font=b_font)
        bw, bh = bb[2] - bb[0], bb[3] - bb[1]
        bx_top1 = (1280 - bw - 52) // 2
        bx_top2 = bx_top1 + bw + 52
        draw.rounded_rectangle([bx_top1, 32, bx_top2, 32 + bh + 24], radius=18, fill=(8, 10, 18, 228), outline=accent_rgba, width=3)
        draw.text((bx_top1 + 26, 40), sh_badge, font=b_font, fill=(255, 255, 255, 255))

    # عنوان الصدمة السفلي الموحد (صندوق سفلي واحد فقط بدون أي تداخل)
    clean_3w = _clean_3word_hook(hook_3words, badge_text)
    f_main = get_font(74)
    tb = draw.textbbox((0, 0), clean_3w, font=f_main, stroke_width=6)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    if tw > 1100:
        f_main = get_font(58)
        tb = draw.textbbox((0, 0), clean_3w, font=f_main, stroke_width=5)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
    bx1 = max(40, (1280 - tw - 76) // 2)
    bx2 = min(1240, bx1 + tw + 76)
    by1 = 520
    by2 = by1 + th + 42
    draw.rounded_rectangle([bx1, by1, bx2, by2], radius=24, fill=(6, 8, 16, 232), outline=accent_rgba, width=4)
    draw.text(((1280 - tw) // 2, by1 + 12), clean_3w, font=f_main, fill=accent_rgba, stroke_width=6, stroke_fill=(0, 0, 0, 255))

    final_img = Image.alpha_composite(bg.convert("RGBA"), overlay).convert("RGB")
    if str(out_png).lower().endswith((".jpg", ".jpeg")):
        final_img.save(out_png, "JPEG", quality=93)
    else:
        final_img.save(out_png, "PNG")



def render_pair1_vertical_documentary(
    video_clips: List[Path],
    audio_path: Path,
    hook_badge: str,
    scenes: List[Dict[str, Any]],
    out_mp4: Path,
    work_dir: Path,
    lang: str = "",
    channel_title: str = "",
) -> bool:
    """Render Pair-1 long story as native full-screen 9:16, with scene-locked captions/SFX.

    No landscape inset, blurred fill, still fallback, looping, or slow motion is allowed.
    """
    out_mp4 = Path(out_mp4)
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    if len(video_clips) != len(scenes) or not scenes:
        raise RuntimeError("Pair-1 vertical long render requires exactly one assembled motion clip per scene")
    _require_complete_motion_clips(video_clips, scenes, "pair-1 vertical long-form")

    total_dur = get_audio_duration(Path(audio_path))
    min_dur = float(os.environ.get("EQ_PAIR1_LONG_MIN_SEC", "1200"))
    max_dur = float(os.environ.get("EQ_PAIR1_LONG_MAX_SEC", "1500"))
    if not min_dur <= total_dur <= max_dur:
        raise RuntimeError(f"Pair-1 long narration {total_dur:.2f}s is outside {min_dur:.0f}–{max_dur:.0f}s")

    timings = _resolve_scene_timings(scenes, total_dur)
    segments: List[Path] = []
    video_filter = (
        "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,"
        "crop=1080:1920,fps=30,setsar=1,format=yuv420p"
    )
    for idx, raw in enumerate(video_clips):
        raw = Path(raw)
        target_dur = float(timings[idx]["dur"])
        available = get_audio_duration(raw)
        if available + 0.08 < target_dur:
            raise RuntimeError(
                f"Pair-1 long scene {idx+1} has {available:.2f}s motion for {target_dur:.2f}s narration; "
                "refusing to loop, freeze, or slow down."
            )
        seg = work_dir / f"pair1_long_vertical_{idx:03d}.mp4"
        proc = subprocess.run([
            FFMPEG_BIN, "-y", "-i", str(raw), "-t", f"{target_dur:.3f}",
            "-vf", video_filter, "-an", "-r", "30", "-c:v", "libx264",
            "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", str(seg)
        ], capture_output=True, text=True)
        if proc.returncode != 0 or not seg.exists() or seg.stat().st_size < 20_000:
            tail = (proc.stderr or "").strip().splitlines()[-3:]
            raise RuntimeError(f"Pair-1 long vertical scene {idx+1} encode failed: {' | '.join(tail)}")
        segments.append(seg)

    concat_list = work_dir / "pair1_long_vertical_concat.txt"
    concat_list.write_text("".join(f"file '{x.resolve()}'\n" for x in segments), encoding="utf-8")
    visual = work_dir / "pair1_long_vertical_visual.mp4"
    subprocess.run([
        FFMPEG_BIN, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-c", "copy", str(visual)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    mixed_audio = work_dir / "pair1_long_vertical_mix.mp3"
    build_cinema_audio_mix(Path(audio_path), total_dur, scenes, mixed_audio)
    ass_path = work_dir / "pair1_long_vertical.ass"
    build_ass_subtitles(
        scenes, hook_badge, total_dur, ass_path, audio_path=Path(audio_path),
        is_vertical=True, lang=lang, channel_title=channel_title, include_cta=False,
    )
    ass_filter_path = str(ass_path.resolve()).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    out = subprocess.run([
        FFMPEG_BIN, "-y", "-i", str(visual), "-i", str(mixed_audio),
        "-vf", f"ass='{ass_filter_path}'", "-map", "0:v:0", "-map", "1:a:0",
        "-t", f"{total_dur:.3f}", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "19", "-maxrate", "7000k", "-bufsize", "14000k",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(out_mp4)
    ], capture_output=True, text=True)
    if out.returncode != 0 or not out_mp4.exists() or out_mp4.stat().st_size < 100_000:
        tail = (out.stderr or "").strip().splitlines()[-5:]
        raise RuntimeError(f"Pair-1 long vertical mux failed: {' | '.join(tail)}")
    final_dur = get_audio_duration(out_mp4)
    if not min_dur <= final_dur <= max_dur:
        raise RuntimeError(f"Pair-1 long final mux duration {final_dur:.2f}s is outside {min_dur:.0f}–{max_dur:.0f}s")
    print(f"[PAIR1 VERTICAL LONG] Rendered full-frame 1080x1920 MP4 ({final_dur/60:.2f} min)")
    return True

def render_horizontal_documentary(
    video_clips: List[Path],
    audio_path: Path,
    hook_badge: str,
    scenes: List[Dict[str, Any]],
    out_mp4: Path,
    work_dir: Path,
    channel_slug: str = "ch7_aldalil_alakhir",
    hook_3words: str = "",
    lang: str = "",
    channel_title: str = "",
) -> bool:
    """
    محرك رندرة الأفلام الوثائقية والدرامية الطويلة (16:9 Widescreen 1920x1080 — 5.5 إلى 6.5+ دقائق):
    - يعتمد التقطيع السينمائي متعدد الزوايا (Multi-Angle Cinema Sub-Cuts: Wide -> Close-Up -> Tracking) بسرعة حركة بشرية طبيعية 100% بدون أي بطء (Slow-Motion).
    - يعتمد توقيتات Groq Whisper كلمة بكلمة للكاريوكي بدقة 20ms.
    - يحفظ غلاف 16:9 عالي التباين (cover_16x9_*.jpg/.png) ويثبته في الإطار 0 (0.04ث) ويرفعه عبر API المنصة.
    - لا يرسم شاشة نهاية وهمية داخل المشهد الأخير (لأن شاشة النهاية تُضبط برمجياً في إعدادات المنصة).
    """
    is_pair1_source = _is_pair1_visual_channel(channel_slug)
    if is_pair1_source:
        _require_complete_motion_clips(video_clips, scenes, "pair-1 horizontal documentary")
    from render_v10_master_shorts import (
        CHANNEL_ACCENT_COLORS,
        resolve_sfx_file,
    )

    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    ov_dir = work_dir / "v14_h_overlays"
    ov_dir.mkdir(parents=True, exist_ok=True)

    accent = CHANNEL_ACCENT_COLORS.get(channel_slug, (255, 215, 0, 255))
    total_dur = get_audio_duration(Path(audio_path), strict=is_pair1_source)
    timings = _resolve_scene_timings(scenes, total_dur)
    pair1_available_durations: Optional[List[float]] = None
    if is_pair1_source:
        timings, pair1_available_durations, coverage_problems = _pair1_motion_coverage_report(
            video_clips, scenes, total_dur, tolerance_sec=0.0,
        )
        if coverage_problems:
            raise RuntimeError(
                "Pair-1 long-form motion coverage failed before mux: "
                + "; ".join(coverage_problems)
                + ". Refusing visual looping or slow motion."
            )

    subbed_clips = []
    num_scenes = len(scenes)
    for idx, sc in enumerate(scenes):
        sc_dur = float(timings[idx]["dur"]) if idx < len(timings) else (total_dur / max(1, num_scenes))
        raw_vp = Path(video_clips[idx]) if idx < len(video_clips) else Path(video_clips[-1])
        base_clip = work_dir / f"v14_hbase_{idx:02d}.mp4"
        if is_pair1_source and pair1_available_durations is not None:
            raw_v_dur = pair1_available_durations[idx]
        else:
            raw_v_dur = max(1.0, get_audio_duration(raw_vp))

        # Pair 1 arrives pre-segmented at natural speed. Never loop or create
        # additional synthetic angles to cover a timing shortfall.
        if (not is_pair1_source and sc_dur > raw_v_dur * 1.38
                and os.environ.get("EQ_LONG_MULTI_ANGLE", "0").strip() == "1"):
            d1 = round(sc_dur * 0.36, 3)
            d2 = round(sc_dur * 0.34, 3)
            d3 = round(max(1.0, sc_dur - d1 - d2), 3)
            sub1 = work_dir / f"v14_hsub1_{idx:02d}.mp4"
            sub2 = work_dir / f"v14_hsub2_{idx:02d}.mp4"
            sub3 = work_dir / f"v14_hsub3_{idx:02d}.mp4"
            vf_s1 = "setpts=PTS,scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,fps=30,format=yuv420p"
            vf_s2 = "setpts=PTS,scale=2440:1372:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080:260:120,fps=30,format=yuv420p"
            vf_s3 = "setpts=PTS,scale=2200:1238:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080:140:75,fps=30,format=yuv420p"
            _multi_ok = True
            for sp, vd, vff in ((sub1, d1, vf_s1), (sub2, d2, vf_s2), (sub3, d3, vf_s3)):
                _rr = subprocess.run([
                    FFMPEG_BIN, "-y", "-threads", "2", "-stream_loop", "-1", "-i", str(raw_vp),
                    "-t", f"{vd:.3f}", "-vf", vff,
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-an", str(sp)
                ], capture_output=True, text=True)
                if _rr.returncode != 0 or not sp.exists() or sp.stat().st_size < 10000:
                    _ee = (_rr.stderr or "").strip().splitlines()
                    print(f"   [!] زاوية متعددة فشلت ({sp.name}): {_ee[-1] if _ee else 'unknown'}")
                    _multi_ok = False
                    break
            if not _multi_ok:
                # ارجع للمسار البسيط بدل ما نرمي الزوج
                subprocess.run([
                    FFMPEG_BIN, "-y", "-threads", "4", "-stream_loop", "-1", "-i", str(raw_vp),
                    "-t", f"{sc_dur:.3f}",
                    "-vf", "setpts=PTS,scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,fps=30,format=yuv420p",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-an", str(base_clip)
                ], capture_output=True, text=True)
                print(f"   [i] مشهد {idx}: مسار بسيط بدل الزوايا المتعددة")
                continue
            sub_list = work_dir / f"v14_hsub_list_{idx:02d}.txt"
            sub_list.write_text(f"file '{sub1.resolve()}'\nfile '{sub2.resolve()}'\nfile '{sub3.resolve()}'\n", encoding="utf-8")
            subprocess.run([
                FFMPEG_BIN, "-y", "-f", "concat", "-safe", "0", "-i", str(sub_list),
                "-c", "copy", str(base_clip)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            # Pair 1 uses already-segmented real motion. Other pairs retain their
            # legacy loop fallback; Pair 1 must fail rather than repeat a clip.
            vf = (
                "setpts=PTS,"
                "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,"
                "crop=1920:1080,"
                "fps=30,format=yuv420p"
            )
            loop_args = _source_loop_args(is_pair1_source)
            _r = subprocess.run([
                FFMPEG_BIN, "-y", "-threads", "4", *loop_args, "-i", str(raw_vp),
                "-vf", vf, "-t", f"{sc_dur:.3f}",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-an",
                str(base_clip)
            ], capture_output=True, text=True)
            if _r.returncode != 0 or not base_clip.exists() or base_clip.stat().st_size < 20000:
                _err = (_r.stderr or "").strip().splitlines()
                print(f"   [!] تقطيع 16:9 فشل للمشهد {idx} — {_err[-1] if _err else 'reason unknown'}")
                if is_pair1_source:
                    raise RuntimeError(
                        f"Pair-1 scene {idx + 1}: natural-speed trim failed; no loop/static fallback is allowed."
                    )
                # Other pairs retain their legacy recovery behavior.
                try:
                    import shutil as _sh
                    _sh.copyfile(raw_vp, base_clip)
                    print(f"   [i] استُخدم المقطع الخام للمشهد {idx}")
                except Exception as _e2:
                    print(f"   [x] نسخ خام فشل: {_e2}")

        dialogue = (
            sc.get("dialogue")
            or sc.get("narration_part")
            or sc.get("narration")
            or sc.get("voiceover")
            or sc.get("subtitle")
            or sc.get("caption")
            or sc.get("text")
            or ""
        ).strip()
        words = [w for w in dialogue.split() if w.strip() and w.strip(".… ") != ""]
        chunk_size = 6
        chunks = [words[i : i + chunk_size] for i in range(0, len(words), chunk_size)]
        total_words = max(1, len(words))
        word_timings = sc.get("word_timings") or []
        if len(word_timings) != len(words):
            char_weights = [max(2.0, len(re.sub(r"[^\w\u0600-\u06FF]", "", w)) + (1.8 if any(p in w for p in ("،", ".", "!", "؟", "..")) else 0.0)) for w in words] or [1.0]
            sum_cw = sum(char_weights)
            word_timings = []
            acc_t = 0.0
            for cw in char_weights:
                wd = sc_dur * (cw / sum_cw)
                word_timings.append([round(acc_t, 3), round(acc_t + wd, 3)])
                acc_t += wd

        inputs = ["-i", str(base_clip)]
        filter_steps = []
        last_v = "0:v"
        ov_counter = 1
        global_w_idx = 0

        # تسريع الرندر: كلمة-كلمة (PNG لكل كلمة + overlay لكل كلمة) كان بياخد 24+ دقيقة
        # في فيلم طويل. الطويل (>16 مشهد) بقى كتلة-كتلة: PNG واحد لكل 6 كلمات وoverlay
        # واحد للكتلة — نفس النص المقروء على الشاشة، بسرعة أضعاف. الشورتس يفضل كلمة-كلمة.
        _per_word = os.environ.get("EQ_KARAOKE_PER_WORD", "0" if num_scenes > 16 else "1") == "1"
        for c_idx, chunk in enumerate(chunks):
            if _per_word:
                for w_idx in range(len(chunk)):
                    png_path = ov_dir / f"hsc{idx:02d}_c{c_idx:02d}_w{w_idx:02d}.png"
                    _build_horizontal_karaoke_png(chunk, w_idx, hook_badge, accent, str(png_path))
                    if global_w_idx < len(word_timings):
                        t_start = float(word_timings[global_w_idx][0])
                        t_end = float(word_timings[global_w_idx][1])
                    else:
                        sec_per_word = sc_dur / total_words
                        t_start = global_w_idx * sec_per_word
                        t_end = t_start + sec_per_word
                    if c_idx == len(chunks) - 1 and w_idx == len(chunk) - 1:
                        t_end = sc_dur + 0.05
                    global_w_idx += 1

                    inputs.extend(["-loop", "1", "-i", str(png_path)])
                    next_v = f"v{ov_counter}"
                    filter_steps.append(
                        f"[{last_v}][{ov_counter}:v]overlay=0:0:enable='between(t,{t_start:.3f},{t_end:.3f})'[{next_v}]"
                    )
                    last_v = next_v
                    ov_counter += 1
            else:
                png_path = ov_dir / f"hsc{idx:02d}_c{c_idx:02d}_chunk.png"
                _build_horizontal_karaoke_png(chunk, -1, hook_badge, accent, str(png_path))
                _wi0 = global_w_idx
                _wi1 = min(global_w_idx + len(chunk) - 1, len(word_timings) - 1)
                if 0 <= _wi0 < len(word_timings) and _wi1 >= _wi0:
                    t_start = float(word_timings[_wi0][0])
                    t_end = float(word_timings[_wi1][1])
                else:
                    t_start = sc_dur * _wi0 / max(1, total_words)
                    t_end = sc_dur * (_wi0 + len(chunk)) / max(1, total_words)
                if c_idx == len(chunks) - 1:
                    t_end = sc_dur + 0.05
                global_w_idx += len(chunk)

                inputs.extend(["-loop", "1", "-i", str(png_path)])
                next_v = f"v{ov_counter}"
                filter_steps.append(
                    f"[{last_v}][{ov_counter}:v]overlay=0:0:enable='between(t,{t_start:.3f},{t_end:.3f})'[{next_v}]"
                )
                last_v = next_v
                ov_counter += 1

        if idx == 0:
            first_frame_jpg = ov_dir / "hsc00_frame0.jpg"
            cover_png = out_mp4.with_name(f"cover_16x9_{out_mp4.stem}.png")
            cover_jpg = out_mp4.with_name(f"cover_16x9_{out_mp4.stem}.jpg")
            cover_1080p = ov_dir / "cover_1920x1080.png"
            try:
                subprocess.run(
                    [FFMPEG_BIN, "-y", "-ss", "00:00:00.40", "-i", str(base_clip), "-frames:v", "1", str(first_frame_jpg)],
                    check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                )
                poster_3w = hook_3words or " ".join(words[:3]) or hook_badge
                if not cover_png.exists() or cover_png.stat().st_size < 15000:
                    _build_horizontal_poster_cover_png(str(first_frame_jpg), poster_3w, hook_badge, accent, str(cover_png))
                if not cover_jpg.exists() or cover_jpg.stat().st_size < 15000:
                    _build_horizontal_poster_cover_png(str(first_frame_jpg), poster_3w, hook_badge, accent, str(cover_jpg))
                if cover_png.exists():
                    from PIL import Image
                    Image.open(cover_png).convert("RGBA").resize((1920, 1080)).save(cover_1080p, "PNG")
                    inputs.extend(["-loop", "1", "-i", str(cover_1080p)])
                    next_v = f"v{ov_counter}"
                    filter_steps.append(
                        f"[{last_v}][{ov_counter}:v]overlay=0:0:enable='between(t,0.00,0.04)'[{next_v}]"
                    )
                    last_v = next_v
                    ov_counter += 1
            except Exception as cov_e:
                print(f"[!] Standalone horizontal cover notice: {cov_e}")

        # V28.0: شارة التفاعل البصرية في الأفلام الطويلة (المشهد 5 بعد الهوك الذهبي، المشهد 19 في منتصف الفيلم، والمشهد 36 في الخاتمة)
        # 🔴 لغة شارة التفاعل من القناة نفسها (15-12-2026)
        if lang:
            is_ar_h = str(lang).lower().startswith("ar")
        else:
            is_ar_h = _has_arabic(hook_badge + " " + dialogue)
        cta_h_mode = str(sc.get("cta_overlay") or ("like_subscribe" if idx == 4 else ("comment_debate" if idx == 18 else ("comment_subscribe" if idx == num_scenes - 1 else "")))).strip()
        if cta_h_mode:
            cta_h_png = ov_dir / f"cta_h_{idx:02d}.png"
            _build_interactive_cta_badge_png(cta_h_mode, False, is_ar_h, accent, str(cta_h_png))
            inputs.extend(["-i", str(cta_h_png)])
            next_v = f"v{ov_counter}"
            ch_start = max(0.30, sc_dur * 0.25)
            ch_end = max(ch_start + 2.5, sc_dur - 0.15)
            filter_steps.append(
                f"[{last_v}][{ov_counter}:v]overlay=0:0:enable='between(t,{ch_start:.3f},{ch_end:.3f})'[{next_v}]"
            )
            last_v = next_v
            ov_counter += 1

        sc_subbed = work_dir / f"v14_hsubbed_{idx:02d}.mp4"
        cmd = (
            [FFMPEG_BIN, "-y", "-threads", "4"]
            + inputs
            + [
                "-filter_complex", ";".join(filter_steps),
                "-map", f"[{last_v}]",
                "-t", f"{sc_dur:.3f}",
                "-r", "30",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
                "-maxrate", "10000k", "-bufsize", "20000k",
                "-pix_fmt", "yuv420p", "-an",
                str(sc_subbed)
            ]
        )
        _r = subprocess.run(cmd, capture_output=True, text=True)
        if _r.returncode != 0 or not sc_subbed.exists() or sc_subbed.stat().st_size < 20000:
            _e = (_r.stderr or "").strip().splitlines()
            print(f"   [!] تراكب النص فشل للمشهد {idx}: {_e[-1] if _e else 'unknown'}")
            try:
                import shutil as _sh
                _sh.copyfile(base_clip, sc_subbed)
                print(f"   [i] استُخدم الكادر بدون نص للمشهد {idx}")
            except Exception as _e2:
                print(f"   [x] فشل نسخ الكادر: {_e2}")
        subbed_clips.append(sc_subbed)

    if is_pair1_source:
        subbed_clips = [Path(p) for p in subbed_clips if p is not None and Path(p).exists() and Path(p).stat().st_size > 10000]
        if len(subbed_clips) != len(scenes):
            raise RuntimeError(
                "Pair-1 long-form overlay output is incomplete; refusing to duplicate/reuse motion clips across scenes."
            )
    else:
        subbed_clips = _sanitize_clip_list(subbed_clips, fallbacks=video_clips)
        if not subbed_clips:
            # Legacy non-Pair-1 recovery path: reuse any valid local scene if every overlay failed.
            print("[!] كل مقاطع الفيديو الطويل ناقصة — إعادة استخدام أي مقطع ناجح (ممنوع مقاطع رمادية)")
            subbed_clips = []
            _any = None
            for _c in video_clips:
                if _c is not None and Path(_c).exists() and Path(_c).stat().st_size > 10000:
                    _any = Path(_c)
                    break
            if _any is not None:
                subbed_clips = [_any for _ in range(len(scenes))]
            else:
                print("[✗] No valid long-form visual clip exists — refusing to render a grey procedural film.")
    print(f"[i] مشاهد مدمجة: {len(subbed_clips)}")
    v_concat = work_dir / "v14_hsubbed_concat.txt"
    with open(v_concat, "w", encoding="utf-8") as f:
        for p in subbed_clips:
            f.write(f"file '{p.resolve()}'\n")
    visual_master = work_dir / "v14_hvisual_master.mp4"
    # concat بالنسخ المباشر محتاج كل المشاهد متطابقة تماماً في الترميز والدقة.
    # أي اختلاف بيرجّع 254 ويرمي الفيلم الطويل كله. الحل: إعادة ترميز موحّدة.
    _cat = subprocess.run([
        FFMPEG_BIN, "-y", "-f", "concat", "-safe", "0", "-i", str(v_concat),
        "-c", "copy", str(visual_master)
    ], capture_output=True, text=True)
    if _cat.returncode != 0 or not visual_master.exists() or visual_master.stat().st_size < 50000:
        _ee = (_cat.stderr or "").strip().splitlines()
        print(f"   [i] concat بالنسخ فشل ({_ee[-1] if _ee else 'unknown'}) — إعادة ترميز موحّدة")
        _cat2 = subprocess.run([
            FFMPEG_BIN, "-y", "-f", "concat", "-safe", "0", "-i", str(v_concat),
            "-vf", "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,"
                   "crop=1920:1080,fps=30,setsar=1,format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-an",
            str(visual_master)
        ], capture_output=True, text=True)
        if _cat2.returncode != 0 or not visual_master.exists() or visual_master.stat().st_size < 50000:
            _ee2 = (_cat2.stderr or "").strip().splitlines()
            raise RuntimeError(f"concat failed after re-encode: {_ee2[-1] if _ee2 else 'unknown'}")
    vid_dur = get_audio_duration(visual_master, strict=is_pair1_source)
    voice_dur = get_audio_duration(Path(audio_path), strict=is_pair1_source)
    if voice_dur <= 0 or vid_dur + 0.20 < voice_dur:
        raise RuntimeError(f"Visual timeline ends before narration ({vid_dur:.2f}s vs {voice_dur:.2f}s)")

    master_audio = work_dir / "v14_hmaster_audio.mp3"
    build_cinema_audio_mix(Path(audio_path), vid_dur, scenes, master_audio)

    subprocess.run([
        FFMPEG_BIN, "-y",
        "-i", str(visual_master),
        "-i", str(master_audio),
        "-t", f"{min(vid_dur, voice_dur + 0.35):.3f}",
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        str(out_mp4)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    return out_mp4.exists() and out_mp4.stat().st_size > 50000


if __name__ == "__main__":
    print("Cinema Renderer Master V5.0 Ready!")
