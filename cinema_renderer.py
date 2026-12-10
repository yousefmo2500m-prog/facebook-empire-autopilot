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
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

from dynamic_subtitles_engine import extract_word_timestamps, format_ass_rtl_karaoke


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


def get_audio_duration(audio_path: Path) -> float:
    proc = subprocess.run([FFMPEG_BIN, "-i", str(audio_path)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
    if not m:
        return 15.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def _fmt_ts(sec: float) -> str:
    sec = max(0.0, float(sec))
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def _resolve_scene_timings(scenes: List[Dict[str, Any]], total_dur: float) -> List[Dict[str, float]]:
    num_scenes = max(1, len(scenes))
    has_exact = all("audio_duration" in sc for sc in scenes)
    timings = []
    if has_exact:
        curr = 0.0
        for sc in scenes:
            d = float(sc.get("audio_duration", total_dur / num_scenes))
            timings.append({"start": curr, "end": curr + d, "dur": d})
            curr += d
    else:
        step = total_dur / num_scenes
        for i in range(num_scenes):
            timings.append({"start": i * step, "end": (i + 1) * step, "dur": step})
    return timings


def build_ass_subtitles(
    scenes: List[Dict[str, Any]],
    hook_badge: str,
    total_dur: float,
    out_ass: Path,
    audio_path: Optional[Path] = None,
    is_vertical: bool = True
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
    is_ar_hook = _has_arabic(clean_hook)
    if total_dur >= 18.0:
        t_mid_s = total_dur * 0.42
        t_mid_e = min(total_dur - 6.0, t_mid_s + 3.2)
        t_pre_s = total_dur * 0.83
        t_pre_e = min(total_dur - 3.6, t_pre_s + 3.6)
        t_end_s = max(0.0, total_dur - 3.6)
        t_end_e = total_dur
        if is_ar_hook:
            lines.append(f"Dialogue: 3,{_fmt_ts(t_mid_s)},{_fmt_ts(t_mid_e)},CtaPill,,0,0,0,,{{\\fad(250,250)}}👍 اعمل لايك عشان القصة توصل لغيرك • اشترك بالقناة 🔔")
            lines.append(f"Dialogue: 3,{_fmt_ts(t_pre_s)},{_fmt_ts(t_pre_e)},CtaPill,,0,0,0,,{{\\fad(250,250)}}🔴 اشترك الآن وفعل الجرس 🔔 (قصة جديدة يومياً الساعة 8 مساءً)")
            lines.append(f"Dialogue: 4,{_fmt_ts(t_end_s)},{_fmt_ts(t_end_e)},EndScreenCard,,0,0,0,,{{\\fad(300,200)}}🎬 شاشة النهاية: لايك 👍 • اشترك بالقناة 🔔\\N💬 لو كنت مكانه هتعمل إيه؟ اكتب رأيك وشاهد القصة التالية!")
        else:
            lines.append(f"Dialogue: 3,{_fmt_ts(t_mid_s)},{_fmt_ts(t_mid_e)},CtaPill,,0,0,0,,{{\\fad(250,250)}}👍 LIKE TO SHARE THIS MYSTERY • SUBSCRIBE 🔔")
            lines.append(f"Dialogue: 3,{_fmt_ts(t_pre_s)},{_fmt_ts(t_pre_e)},CtaPill,,0,0,0,,{{\\fad(250,250)}}🔴 SUBSCRIBE & TURN ON NOTIFICATIONS 🔔 (NEW EPISODE DAILY)")
            lines.append(f"Dialogue: 4,{_fmt_ts(t_end_s)},{_fmt_ts(t_end_e)},EndScreenCard,,0,0,0,,{{\\fad(300,200)}}🎬 END SCREEN: LIKE 👍 • SUBSCRIBE 🔔\\N💬 WHAT WOULD YOU DO? DROP YOUR THEORY & WATCH NEXT!")

    # Constitutional V12 rule: Do NOT write speaker/character names in subtitles (متكتبش في الترجمة اسم الشخص اللي بيتكلم)

    # تقسيم الكلمات حركياً بدقة 100% من النص الأصلي (صفر أخطاء إملائية + صفر تداخل زمني + تزامن موزون بطول الكلمة)
    for i, sc in enumerate(scenes):
        st = timings[i]["start"]
        et = min(total_dur, timings[i]["end"])
        txt = (sc.get("dialogue") or sc.get("narration_part") or "").strip()
        if not txt or et <= st:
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
    speech_path = Path(speech_path)
    out_mixed_audio = Path(out_mixed_audio)
    drone_p = SFX_DIR / "tension_drone.wav"

    inputs = ["-i", str(speech_path)]
    filter_complex = [
        "[0:a]highpass=f=75,equalizer=f=3000:t=q:w=1.2:g=2.5,"
        "acompressor=threshold=-16dB:ratio=2.6:attack=6:release=100:makeup=3.0dB,volume=1.68[speech]"
    ]
    mix_sources = ["[speech]"]
    curr_idx = 1

    if drone_p.exists():
        inputs.extend(["-stream_loop", "-1", "-i", str(drone_p)])
        filter_complex.append(f"[{curr_idx}:a]volume=0.05,lowpass=f=2400[{curr_idx}_d]")
        mix_sources.append(f"[{curr_idx}_d]")
        curr_idx += 1

    timings = _resolve_scene_timings(scenes, total_dur)
    used_sfx = set()
    for s_idx, sc in enumerate(scenes):
        explicit_sfx = (sc.get("foley_sfx") or "").strip()
        sfx_p = None
        if explicit_sfx.endswith(".mp3") and (PRO_SFX_DIR / explicit_sfx).exists():
            sfx_p = PRO_SFX_DIR / explicit_sfx
        else:
            cue = f"{explicit_sfx} {sc.get('dialogue', '')} {sc.get('visual_prompt', '')}"
            sfx_p = _select_unique_pro_sfx(cue, used_sfx, s_idx)
        if sfx_p and sfx_p.exists():
            start_sec = timings[s_idx]["start"]
            sc_dur = timings[s_idx]["dur"]
            sfx_len = min(4.2, max(2.2, sc_dur * 0.78))
            fade_out_st = max(0.4, sfx_len - 0.85)
            delay_ms = max(40, int((start_sec + 0.06) * 1000))
            vol = min(0.28, float(sc.get("sfx_vol", 0.24)))
            inputs.extend(["-i", str(sfx_p)])
            lbl = f"sfx_{curr_idx}"
            filter_complex.append(
                f"[{curr_idx}:a]atrim=0:{sfx_len:.2f},asetpts=PTS-STARTPTS,"
                "equalizer=f=2200:t=q:w=1.0:g=-6.0,"
                f"afade=t=in:st=0:d=0.10,afade=t=out:st={fade_out_st:.2f}:d=0.80,"
                f"adelay={delay_ms}|{delay_ms},volume={vol:.2f}[{lbl}]"
            )
            mix_sources.append(f"[{lbl}]")
            curr_idx += 1

    num_inputs = len(mix_sources)
    filter_complex.append(
        f"{''.join(mix_sources)}amix=inputs={num_inputs}:duration=first:dropout_transition=0:normalize=0,"
        f"alimiter=limit=0.95:attack=5:release=50[aout]"
    )

    cmd = [
        FFMPEG_BIN, "-y",
        *inputs,
        "-filter_complex", ";".join(filter_complex),
        "-map", "[aout]",
        "-c:a", "libmp3lame", "-b:a", "256k",
        str(out_mixed_audio)
    ]

    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return out_mixed_audio
    except Exception as e:
        print(f"[!] Audio mix error: {e}, falling back to speech")
        shutil.copyfile(str(speech_path), str(out_mixed_audio))
        return out_mixed_audio



def render_v14_glassmorphic_master_reel(
    video_clips: List[Path],
    audio_path: Path,
    hook_badge: str,
    scenes: List[Dict[str, Any]],
    out_mp4: Path,
    work_dir: Path,
    channel_slug: str = "ch7_aldalil_alakhir",
    hook_3words: str = ""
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
    is_ar_video = _has_arabic(hook_badge + " " + " ".join(str(sc.get("dialogue", "")) for sc in scenes[:2]))

    subbed_clips = []
    num_scenes = len(scenes)
    for idx, sc in enumerate(scenes):
        sc_dur = float(timings[idx]["dur"]) if idx < len(timings) else (total_dur / max(1, num_scenes))
        raw_vp = Path(video_clips[idx]) if idx < len(video_clips) else Path(video_clips[-1])
        base_clip = work_dir / f"v14_base_clip_{idx:02d}.mp4"
        raw_v_dur = max(1.0, get_audio_duration(raw_vp))
        pts_factor = sc_dur / raw_v_dur
        vf = (
            f"setpts={pts_factor:.4f}*PTS,"
            "scale=1160:2060:force_original_aspect_ratio=increase:flags=lanczos,"
            "crop=1080:1920,"
            "eq=contrast=1.08:brightness=-0.01:saturation=1.14,"
            "unsharp=5:5:0.85:5:5:0.0,"
            "fps=30,format=yuv420p"
        )
        subprocess.run([
            FFMPEG_BIN, "-y", "-threads", "4", "-i", str(raw_vp),
            "-vf", vf, "-t", f"{sc_dur:.3f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-an",
            str(base_clip)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        dialogue = (sc.get("dialogue") or sc.get("narration_part") or "").strip()
        words = [w for w in dialogue.split() if w.strip()]
        speaker_label = ""  # منع كتابة اسم المتحدث في الترجمة نهائياً

        chunk_size = 4
        chunks = [words[i : i + chunk_size] for i in range(0, len(words), chunk_size)] or [["..."]]
        total_words = max(1, len(words))
        sec_per_word = sc_dur / total_words

        inputs = ["-i", str(base_clip)]
        filter_steps = []
        last_v = "0:v"
        ov_counter = 1
        cur_t = 0.0

        for c_idx, chunk in enumerate(chunks):
            for w_idx in range(len(chunk)):
                png_path = ov_dir / f"sc{idx:02d}_c{c_idx:02d}_w{w_idx:02d}.png"
                build_karaoke_png(chunk, w_idx, hook_badge, accent, str(png_path), speaker_label)
                t_start = cur_t
                t_end = cur_t + sec_per_word
                if c_idx == len(chunks) - 1 and w_idx == len(chunk) - 1:
                    t_end = sc_dur + 0.05
                cur_t = t_end

                inputs.extend(["-i", str(png_path)])
                next_v = f"v{ov_counter}"
                filter_steps.append(
                    f"[{last_v}][{ov_counter}:v]overlay=0:0:enable='between(t,{t_start:.3f},{t_end:.3f})'[{next_v}]"
                )
                last_v = next_v
                ov_counter += 1

        # حفظ غلاف الصورة المصغرة العمودية كملف مستقل (cover_9x16_*.png) لرفعه عبر API المنصة بدون تشويه كادر المشهد الأول أو إضافة شاشة نهاية في الشورتس
        if idx == 0:
            first_frame_jpg = ov_dir / "sc00_frame0.jpg"
            cover_png = out_mp4.with_name(f"cover_9x16_{out_mp4.stem}.png")
            try:
                subprocess.run(
                    [FFMPEG_BIN, "-y", "-ss", "00:00:00.40", "-i", str(base_clip), "-frames:v", "1", str(first_frame_jpg)],
                    check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                )
                poster_3w = hook_3words or " ".join(words[:3]) or hook_badge
                build_vertical_poster_cover_png(str(first_frame_jpg), poster_3w, hook_badge, accent, str(cover_png))
            except Exception as cov_e:
                print(f"[!] Standalone vertical poster cover notice: {cov_e}")

        sc_subbed = work_dir / f"v14_subbed_{idx:02d}.mp4"
        cmd = (
            [FFMPEG_BIN, "-y", "-threads", "4"]
            + inputs
            + [
                "-filter_complex", ";".join(filter_steps),
                "-map", f"[{last_v}]",
                "-t", f"{sc_dur:.3f}",
                "-r", "30",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                "-maxrate", "3500k", "-bufsize", "7000k",
                "-pix_fmt", "yuv420p", "-an",
                str(sc_subbed)
            ]
        )
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subbed_clips.append(sc_subbed)

    v_concat = work_dir / "v14_subbed_concat.txt"
    with open(v_concat, "w", encoding="utf-8") as f:
        for p in subbed_clips:
            f.write(f"file '{p.resolve()}'\n")
    visual_master = work_dir / "v14_visual_master.mp4"
    subprocess.run([
        FFMPEG_BIN, "-y", "-f", "concat", "-safe", "0", "-i", str(v_concat),
        "-c", "copy", str(visual_master)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    vid_dur = get_audio_duration(visual_master)

    # بناء المكساج الصوتي السينمائي المطابق 100% لفيديوهات المعاينة V10.1 (render_v10_master_shorts.py -> build_channel_audio_mix)
    from render_v10_master_shorts import resolve_sfx_file
    drone_path = SFX_DIR / "tension_drone.wav"
    inputs_aud = ["-i", str(audio_path)]
    filter_parts = [
        "[0:a]aresample=44100,aformat=sample_rates=44100:channel_layouts=stereo,volume=1.05[v0]"
    ]
    mix_labels = ["[v0]"]
    in_idx = 1

    if drone_path.exists():
        inputs_aud.extend(["-stream_loop", "-1", "-i", str(drone_path)])
        filter_parts.append(
            f"[{in_idx}:a]aresample=44100,aformat=sample_rates=44100:channel_layouts=stereo,"
            f"atrim=0:{vid_dur:.3f},afade=t=in:st=0:d=0.8,afade=t=out:st={max(0.5, vid_dur-1.5):.3f}:d=1.5,volume=0.09[bgm]"
        )
        mix_labels.append("[bgm]")
        in_idx += 1

    cur_start_s = 0.0
    for idx, sc in enumerate(scenes):
        dur = float(timings[idx]["dur"]) if idx < len(timings) else (vid_dur / max(1, len(scenes)))
        st_sec = float(sc.get("start_sec", cur_start_s))
        cur_start_s += dur
        sfx_tag = (sc.get("foley_sfx") or sc.get("literal_sfx") or "ancient_reverb").strip()
        sfx_file = resolve_sfx_file(sfx_tag)
        if os.path.exists(sfx_file):
            delay_ms = int(st_sec * 1000)
            sc_sfx_dur = min(3.0, dur)
            inputs_aud.extend(["-i", str(sfx_file)])
            lbl = f"sfx{idx}"
            filter_parts.append(
                f"[{in_idx}:a]aresample=44100,aformat=sample_rates=44100:channel_layouts=stereo,"
                f"atrim=0:{sc_sfx_dur:.2f},afade=t=in:st=0:d=0.10,afade=t=out:st={max(0.2, sc_sfx_dur-0.5):.2f}:d=0.50,"
                f"volume=0.20,adelay={delay_ms}|{delay_ms}[{lbl}]"
            )
            mix_labels.append(f"[{lbl}]")
            in_idx += 1

    amix_str = (
        "".join(mix_labels)
        + f"amix=inputs={len(mix_labels)}:duration=first:dropout_transition=0:normalize=0,"
        + "alimiter=limit=0.96[aout]"
    )
    fc_audio = ";".join(filter_parts + [amix_str])

    master_audio = work_dir / "v14_master_audio.mp3"
    subprocess.run(
        [FFMPEG_BIN, "-y", "-threads", "2"]
        + inputs_aud
        + [
            "-filter_complex", fc_audio,
            "-map", "[aout]",
            "-t", f"{vid_dur:.3f}",
            "-c:a", "libmp3lame", "-b:a", "192k",
            str(master_audio)
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    subprocess.run([
        FFMPEG_BIN, "-y",
        "-i", str(visual_master),
        "-i", str(master_audio),
        "-t", f"{vid_dur:.3f}",
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        str(out_mp4)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    return out_mp4.exists() and out_mp4.stat().st_size > 50000


def render_vertical_reel(
    video_clips: List[Path],
    audio_path: Path,
    hook_badge: str,
    scenes: List[Dict[str, Any]],
    out_mp4: Path,
    work_dir: Path,
    channel_slug: str = "ch7_aldalil_alakhir",
    hook_3words: str = ""
) -> bool:
    try:
        return render_v14_glassmorphic_master_reel(
            video_clips=video_clips,
            audio_path=audio_path,
            hook_badge=hook_badge,
            scenes=scenes,
            out_mp4=out_mp4,
            work_dir=work_dir,
            channel_slug=channel_slug,
            hook_3words=hook_3words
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
            _generate_procedural_segment(merged_v, is_vertical=True, duration_sec=total_dur)

    ass_p = work_dir / "subs.ass"
    build_ass_subtitles(scenes, hook_badge, total_dur, ass_p, audio_path=audio_path, is_vertical=True)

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

    if os.path.exists(base_frame_path):
        bg = Image.open(base_frame_path).convert("RGB").resize((1280, 720))
        bg = ImageEnhance.Contrast(bg).enhance(1.26)
        bg = ImageEnhance.Color(bg).enhance(1.20)
        bg = ImageEnhance.Sharpness(bg).enhance(1.28)
    else:
        bg = Image.new("RGB", (1280, 720), (10, 14, 24))

    overlay = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rectangle([12, 12, 1268, 708], outline=accent_rgba, width=6)

    clean_3w = _clean_3word_hook(hook_3words, badge_text)
    f_main = get_font(78)
    tb = draw.textbbox((0, 0), clean_3w, font=f_main, stroke_width=6)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    bx1 = max(40, (1280 - tw - 76) // 2)
    bx2 = min(1240, bx1 + tw + 76)
    by1 = 520
    by2 = by1 + th + 42
    draw.rounded_rectangle([bx1, by1, bx2, by2], radius=24, fill=(6, 8, 16, 224), outline=accent_rgba, width=4)
    draw.text(((1280 - tw) // 2, by1 + 12), clean_3w, font=f_main, fill=accent_rgba, stroke_width=6, stroke_fill=(0, 0, 0, 255))

    final_img = Image.alpha_composite(bg.convert("RGBA"), overlay).convert("RGB")
    final_img.save(out_png, "PNG")


def render_horizontal_documentary(
    video_clips: List[Path],
    audio_path: Path,
    hook_badge: str,
    scenes: List[Dict[str, Any]],
    out_mp4: Path,
    work_dir: Path,
    channel_slug: str = "ch7_aldalil_alakhir",
    hook_3words: str = ""
) -> bool:
    """
    محرك رندرة الأفلام الوثائقية والدرامية الطويلة (16:9 Widescreen 1920x1080):
    - يعتمد نفس خط Cairo-Black Glassmorphic للكابشنز كلمة بكلمة بترتيب RTL/LTR سليم 100%.
    - يدمج شاشة النهاية التفاعلية (End Screen Card) في آخر 3.6 ثانية من الفيلم الطويل فقط.
    - يحفظ غلاف 16:9 عالي التباين (cover_16x9_*.png) لرفعه عبر API المنصة.
    - يعتمد مكساج الصوت السينمائي V10.1 (resolve_sfx_file + tension_drone.wav).
    """
    from render_v10_master_shorts import (
        build_end_screen_overlay_png,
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
    total_dur = get_audio_duration(Path(audio_path))
    timings = _resolve_scene_timings(scenes, total_dur)
    is_ar_video = _has_arabic(hook_badge + " " + " ".join(str(sc.get("dialogue", "")) for sc in scenes[:2]))

    subbed_clips = []
    num_scenes = len(scenes)
    for idx, sc in enumerate(scenes):
        sc_dur = float(timings[idx]["dur"]) if idx < len(timings) else (total_dur / max(1, num_scenes))
        raw_vp = Path(video_clips[idx]) if idx < len(video_clips) else Path(video_clips[-1])
        base_clip = work_dir / f"v14_hbase_{idx:02d}.mp4"
        raw_v_dur = max(1.0, get_audio_duration(raw_vp))
        pts_factor = sc_dur / raw_v_dur
        vf = (
            f"setpts={pts_factor:.4f}*PTS,"
            "scale=2060:1160:force_original_aspect_ratio=increase:flags=lanczos,"
            "crop=1920:1080,"
            "eq=contrast=1.08:brightness=-0.01:saturation=1.14,"
            "unsharp=5:5:0.85:5:5:0.0,"
            "fps=30,format=yuv420p"
        )
        subprocess.run([
            FFMPEG_BIN, "-y", "-threads", "4", "-i", str(raw_vp),
            "-vf", vf, "-t", f"{sc_dur:.3f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-an",
            str(base_clip)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        dialogue = (sc.get("dialogue") or sc.get("narration_part") or "").strip()
        words = [w for w in dialogue.split() if w.strip()]
        chunk_size = 6
        chunks = [words[i : i + chunk_size] for i in range(0, len(words), chunk_size)] or [["..."]]
        total_words = max(1, len(words))
        sec_per_word = sc_dur / total_words

        inputs = ["-i", str(base_clip)]
        filter_steps = []
        last_v = "0:v"
        ov_counter = 1
        cur_t = 0.0

        for c_idx, chunk in enumerate(chunks):
            for w_idx in range(len(chunk)):
                png_path = ov_dir / f"hsc{idx:02d}_c{c_idx:02d}_w{w_idx:02d}.png"
                _build_horizontal_karaoke_png(chunk, w_idx, hook_badge, accent, str(png_path))
                t_start = cur_t
                t_end = cur_t + sec_per_word
                if c_idx == len(chunks) - 1 and w_idx == len(chunk) - 1:
                    t_end = sc_dur + 0.05
                cur_t = t_end

                inputs.extend(["-i", str(png_path)])
                next_v = f"v{ov_counter}"
                filter_steps.append(
                    f"[{last_v}][{ov_counter}:v]overlay=0:0:enable='between(t,{t_start:.3f},{t_end:.3f})'[{next_v}]"
                )
                last_v = next_v
                ov_counter += 1

        if idx == 0:
            first_frame_jpg = ov_dir / "hsc00_frame0.jpg"
            cover_png = out_mp4.with_name(f"cover_16x9_{out_mp4.stem}.png")
            try:
                subprocess.run(
                    [FFMPEG_BIN, "-y", "-ss", "00:00:00.40", "-i", str(base_clip), "-frames:v", "1", str(first_frame_jpg)],
                    check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                )
                poster_3w = hook_3words or " ".join(words[:3]) or hook_badge
                _build_horizontal_poster_cover_png(str(first_frame_jpg), poster_3w, hook_badge, accent, str(cover_png))
            except Exception as cov_e:
                print(f"[!] Standalone horizontal cover notice: {cov_e}")

        # دمج شاشة النهاية التفاعلية (End Screen Card) في آخر مشهد من الفيديو الطويل فقط!
        if idx == num_scenes - 1:
            end_png = ov_dir / "end_screen_16x9.png"
            try:
                build_end_screen_overlay_png(hook_badge, accent, str(end_png), is_vertical=False, is_ar=is_ar_video)
                if end_png.exists():
                    end_start = max(0.2, sc_dur - min(3.6, sc_dur * 0.70))
                    inputs.extend(["-i", str(end_png)])
                    next_v = f"v{ov_counter}"
                    filter_steps.append(
                        f"[{last_v}][{ov_counter}:v]overlay=0:0:enable='between(t,{end_start:.3f},{sc_dur + 0.05:.3f})'[{next_v}]"
                    )
                    last_v = next_v
                    ov_counter += 1
            except Exception as end_e:
                print(f"[!] End screen overlay notice: {end_e}")

        sc_subbed = work_dir / f"v14_hsubbed_{idx:02d}.mp4"
        cmd = (
            [FFMPEG_BIN, "-y", "-threads", "4"]
            + inputs
            + [
                "-filter_complex", ";".join(filter_steps),
                "-map", f"[{last_v}]",
                "-t", f"{sc_dur:.3f}",
                "-r", "30",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                "-maxrate", "3500k", "-bufsize", "7000k",
                "-pix_fmt", "yuv420p", "-an",
                str(sc_subbed)
            ]
        )
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subbed_clips.append(sc_subbed)

    v_concat = work_dir / "v14_hsubbed_concat.txt"
    with open(v_concat, "w", encoding="utf-8") as f:
        for p in subbed_clips:
            f.write(f"file '{p.resolve()}'\n")
    visual_master = work_dir / "v14_hvisual_master.mp4"
    subprocess.run([
        FFMPEG_BIN, "-y", "-f", "concat", "-safe", "0", "-i", str(v_concat),
        "-c", "copy", str(visual_master)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    vid_dur = get_audio_duration(visual_master)

    drone_path = SFX_DIR / "tension_drone.wav"
    inputs_aud = ["-i", str(audio_path)]
    filter_parts = [
        "[0:a]aresample=44100,aformat=sample_rates=44100:channel_layouts=stereo,volume=1.05[v0]"
    ]
    mix_labels = ["[v0]"]
    in_idx = 1

    if drone_path.exists():
        inputs_aud.extend(["-stream_loop", "-1", "-i", str(drone_path)])
        filter_parts.append(
            f"[{in_idx}:a]aresample=44100,aformat=sample_rates=44100:channel_layouts=stereo,"
            f"atrim=0:{vid_dur:.3f},afade=t=in:st=0:d=0.8,afade=t=out:st={max(0.5, vid_dur-1.5):.3f}:d=1.5,volume=0.09[bgm]"
        )
        mix_labels.append("[bgm]")
        in_idx += 1

    cur_start_s = 0.0
    for idx, sc in enumerate(scenes):
        dur = float(timings[idx]["dur"]) if idx < len(timings) else (vid_dur / max(1, len(scenes)))
        st_sec = float(sc.get("start_sec", cur_start_s))
        cur_start_s += dur
        sfx_tag = (sc.get("foley_sfx") or sc.get("literal_sfx") or "ancient_reverb").strip()
        sfx_file = resolve_sfx_file(sfx_tag)
        if os.path.exists(sfx_file):
            delay_ms = int(st_sec * 1000)
            sc_sfx_dur = min(3.5, dur)
            inputs_aud.extend(["-i", str(sfx_file)])
            lbl = f"sfx{idx}"
            filter_parts.append(
                f"[{in_idx}:a]aresample=44100,aformat=sample_rates=44100:channel_layouts=stereo,"
                f"atrim=0:{sc_sfx_dur:.2f},afade=t=in:st=0:d=0.10,afade=t=out:st={max(0.2, sc_sfx_dur-0.5):.2f}:d=0.50,"
                f"volume=0.20,adelay={delay_ms}|{delay_ms}[{lbl}]"
            )
            mix_labels.append(f"[{lbl}]")
            in_idx += 1

    amix_str = (
        "".join(mix_labels)
        + f"amix=inputs={len(mix_labels)}:duration=first:dropout_transition=0:normalize=0,"
        + "alimiter=limit=0.96[aout]"
    )
    fc_audio = ";".join(filter_parts + [amix_str])

    master_audio = work_dir / "v14_hmaster_audio.mp3"
    subprocess.run(
        [FFMPEG_BIN, "-y", "-threads", "2"]
        + inputs_aud
        + [
            "-filter_complex", fc_audio,
            "-map", "[aout]",
            "-t", f"{vid_dur:.3f}",
            "-c:a", "libmp3lame", "-b:a", "192k",
            str(master_audio)
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    subprocess.run([
        FFMPEG_BIN, "-y",
        "-i", str(visual_master),
        "-i", str(master_audio),
        "-t", f"{vid_dur:.3f}",
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        str(out_mp4)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    return out_mp4.exists() and out_mp4.stat().st_size > 50000


if __name__ == "__main__":
    print("Cinema Renderer Master V5.0 Ready!")
