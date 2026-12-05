# -*- coding: utf-8 -*-
"""
محرك المونتاج والإخراج السينمائي V4.0 (Cinema Renderer Master — Pro Foley + Kinetic Karaoke + Multi-Cast)
- إخراج سينمائي 1080p عالي الفخامة للريلز 9:16 (1080x1920) والأفلام 16:9 (1920x1080).
- يطبق دستور الهندسة الصوتية الإلزامي (SOUND_DESIGN_CONSTITUTION.md):
  * مؤثرات فولي عضوية حقيقية من sound_fx_vault/pro_sfx/*.mp3 مطابقة لحدث كل مشهد.
  * حظر تكرار أي مؤثر صوتي مرتين في نفس الفيديو (Zero Audio Recycling).
  * دمج تراك التوتر السينمائي (Tension Drone) مع ماسترينج إذاعي (loudnorm -16 LUFS).
- يطبق نظام الترجمة الحركية الذهبية بالكلمة (Karaoke Word-by-Word Highlight عبر Groq Whisper-Large-v3)
  مع شارات المتحدثين المتعددة والهوك العلوي بخط Cairo العريض.
- يطابق مدة كل مشهد بصري بالمللي ثانية مع مدة حوار الشخصية الناطقة به.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

from dynamic_subtitles_engine import extract_word_timestamps

FONTS_DIR = Path(__file__).resolve().parent / "fonts"
FONT_AR = FONTS_DIR / "Cairo-Variable.ttf"
SFX_DIR = Path(__file__).resolve().parent / "sound_fx_vault"
PRO_SFX_DIR = SFX_DIR / "pro_sfx"

FFMPEG_BIN = "ffmpeg"

# خريطة مطابقة المؤثرات الصوتية العضوية من مكتبة pro_sfx بدون أي تكرار
PRO_SFX_POOL = [
    ("wind", "thunder_rumble.mp3"),
    ("thunder", "thunder_rumble.mp3"),
    ("storm", "thunder_rumble.mp3"),
    ("radar", "radar_sonar.mp3"),
    ("sonar", "radar_sonar.mp3"),
    ("signal", "radar_sonar.mp3"),
    ("diesel", "heavy_diesel.mp3"),
    ("machine", "heavy_diesel.mp3"),
    ("step", "echo_steps.mp3"),
    ("foot", "echo_steps.mp3"),
    ("walk", "echo_steps.mp3"),
    ("bronze", "bronze_reveal.mp3"),
    ("door", "bronze_reveal.mp3"),
    ("creak", "bronze_reveal.mp3"),
    ("stone", "stone_slide.mp3"),
    ("friction", "stone_slide.mp3"),
    ("slide", "stone_slide.mp3"),
    ("reverb", "ancient_reverb.mp3"),
    ("braam", "ancient_reverb.mp3"),
    ("tomb", "ancient_reverb.mp3"),
    ("treasure", "chimes_treasure.mp3"),
    ("gold", "chimes_treasure.mp3"),
    ("glow", "chimes_treasure.mp3"),
    ("zap", "electric_zap.mp3"),
    ("electric", "electric_zap.mp3"),
    ("light", "electric_zap.mp3"),
    ("heart", "panic_heartbeat.mp3"),
    ("panic", "panic_heartbeat.mp3"),
    ("rock", "rock_collapse.mp3"),
    ("collapse", "rock_collapse.mp3"),
    ("explosion", "rock_collapse.mp3"),
    ("slam", "portal_slam.mp3"),
    ("drop", "portal_slam.mp3"),
    ("hit", "portal_slam.mp3"),
]

ORDERED_PRO_SFX_FILES = [
    "thunder_rumble.mp3",
    "radar_sonar.mp3",
    "echo_steps.mp3",
    "stone_slide.mp3",
    "bronze_reveal.mp3",
    "ancient_reverb.mp3",
    "chimes_treasure.mp3",
    "panic_heartbeat.mp3",
    "electric_zap.mp3",
    "rock_collapse.mp3",
    "portal_slam.mp3",
    "heavy_diesel.mp3",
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
    """استخراج توقيت بداية ونهاية كل مشهد بدقة بالمللي ثانية"""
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
    توليد ملف ترجمة حركي احترافي (.ass) يجمع بين:
    1) الهوك العلوي الدائم (HookTop).
    2) شارة اسم الشخصية المتحدثة (SpeakerBadge) عند تعدد الشخصيات.
    3) التظليل الذهبي الحركي بالكلمة (Karaoke Word-by-Word Pop) عبر Groq Whisper-Large-v3،
       مع بديل ذكي مقسم للكلمات في حال عدم توفر Whisper.
    """
    res_x = 1080 if is_vertical else 1920
    res_y = 1920 if is_vertical else 1080
    sub_size = 64 if is_vertical else 52
    hook_size = 44 if is_vertical else 36
    spk_size = 40 if is_vertical else 34
    margin_v = 260 if is_vertical else 120
    spk_margin_v = 360 if is_vertical else 195

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {res_x}
PlayResY: {res_y}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: HookTop,Cairo,{hook_size},&H00FFFFFF,&H000000FF,&H00101018,&HD0080812,-1,0,0,0,100,100,0,0,3,12,0,8,40,40,70,1
Style: SpeakerBadge,Cairo,{spk_size},&H0000D7FF,&H000000FF,&H00000000,&HB0000000,-1,0,0,0,100,100,0,0,1,3.5,0,2,60,60,{spk_margin_v},1
Style: KineticLead,Cairo,{sub_size},&H00FFFFFF,&H000000FF,&H0005050C,&HE0000000,-1,0,0,0,100,100,0,0,1,5.0,2.5,2,50,50,{margin_v},1
Style: SubYellow,Cairo,{sub_size},&H0000E5FF,&H00FFFFFF,&H0005050C,&HE0000000,-1,0,0,0,100,100,0,0,1,5.5,2.8,2,50,50,{margin_v},1
Style: SubWhite,Cairo,{sub_size},&H00FFFFFF,&H0000E5FF,&H0005050C,&HE0000000,-1,0,0,0,100,100,0,0,1,5.5,2.8,2,50,50,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 1,0:00:00.00,{_fmt_ts(total_dur)},HookTop,,0,0,0,,{hook_badge}
"""
    lines = [header]
    timings = _resolve_scene_timings(scenes, total_dur)

    # إضافة شارات المتحدثين لكل مشهد
    for i, sc in enumerate(scenes):
        st = timings[i]["start"]
        et = min(total_dur, timings[i]["end"])
        char_name = (sc.get("character_name") or "").strip()
        if char_name and char_name not in ("Narrator", "الراوي"):
            lines.append(f"Dialogue: 1,{_fmt_ts(st)},{_fmt_ts(et)},SpeakerBadge,,0,0,0,,【 {char_name} 】")

    # محاولة استخراج توقيت الكلمات الدقيق عبر Groq Whisper-Large-v3
    whisper_words = []
    if audio_path and Path(audio_path).exists():
        whisper_words = extract_word_timestamps(Path(audio_path))

    if whisper_words and len(whisper_words) >= 4:
        chunk_size = 4 if is_vertical else 5
        for i in range(0, len(whisper_words), chunk_size):
            chunk = whisper_words[i:i + chunk_size]
            for w_idx, active_word in enumerate(chunk):
                w_start = float(active_word.get("start", 0.0))
                w_end = float(active_word.get("end", w_start + 0.3))
                if w_end <= w_start:
                    w_end = w_start + 0.25
                parts = []
                for other_idx, other_word in enumerate(chunk):
                    raw_text = str(other_word.get("word", "")).strip()
                    clean_text = re.sub(r"[^\w\s\u0600-\u06FF\?\!؟]", "", raw_text) or raw_text
                    if other_idx == w_idx:
                        parts.append(r"{\c&H0000E5FF&\fscx112\fscy112}" + clean_text + r"{\r}")
                    else:
                        parts.append(r"{\c&H00FFFFFF&}" + clean_text)
                line_text = " ".join(parts)
                lines.append(f"Dialogue: 2,{_fmt_ts(w_start)},{_fmt_ts(w_end)},KineticLead,,0,0,0,,{line_text}")
    else:
        # تقسيم الكلمات حركياً بناءً على توقيت كل مشهد (Word-by-Word Deterministic Karaoke)
        for i, sc in enumerate(scenes):
            st = timings[i]["start"]
            et = min(total_dur, timings[i]["end"])
            txt = (sc.get("dialogue") or sc.get("narration_part") or "").strip()
            if not txt:
                continue
            words = txt.split()
            if not words:
                continue
            word_dur = max(0.15, (et - st) / len(words))
            chunk_size = 4 if is_vertical else 5
            for c_start in range(0, len(words), chunk_size):
                chunk = words[c_start:c_start + chunk_size]
                for w_idx in range(len(chunk)):
                    abs_idx = c_start + w_idx
                    w_st = st + abs_idx * word_dur
                    w_et = min(et, w_st + word_dur)
                    parts = []
                    for o_idx, w_str in enumerate(chunk):
                        if o_idx == w_idx:
                            parts.append(r"{\c&H0000E5FF&\fscx112\fscy112}" + w_str + r"{\r}")
                        else:
                            parts.append(r"{\c&H00FFFFFF&}" + w_str)
                    lines.append(f"Dialogue: 2,{_fmt_ts(w_st)},{_fmt_ts(w_et)},KineticLead,,0,0,0,,{' '.join(parts)}")

    out_ass.write_text("\n".join(lines), encoding="utf-8")
    return out_ass


def _generate_procedural_segment(seg_path: Path, is_vertical: bool, duration_sec: float) -> bool:
    """توليد خلفية سينمائية متحركة ذات إضاءة ديناميكية لمنع أي شاشات سوداء تماماً"""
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


def _select_unique_pro_sfx(cue: str, used_files: set, fallback_idx: int) -> Optional[Path]:
    """
    اختيار مؤثر صوتي عضوي من pro_sfx يطابق وصف المشهد مع منع التكرار نهائياً
    طبقاً للمادة 1 من دستور الهندسة الصوتية (Zero Audio Recycling).
    """
    if not PRO_SFX_DIR.exists():
        return None

    cue_low = (cue or "").lower()
    for kw, fname in PRO_SFX_POOL:
        if kw in cue_low and fname not in used_files:
            p = PRO_SFX_DIR / fname
            if p.exists():
                used_files.add(fname)
                return p

    # إذا لم يطابق أو تم استخدامه، نختار مؤثراً فريداً لم يُستخدم بعد حسب التدرج الدرامي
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
    دمج تراك التوتر السينمائي (Tension Drone) + مؤثرات الفولي العضوية الحقيقية من pro_sfx
    المتزامنة مع بداية كل مشهد دون أي تكرار، مع ماسترينج إذاعي (loudnorm -16 LUFS).
    """
    speech_path = Path(speech_path)
    out_mixed_audio = Path(out_mixed_audio)
    drone_p = SFX_DIR / "tension_drone.wav"

    inputs = ["-i", str(speech_path)]
    filter_complex = ["[0:a]volume=1.35[speech]"]
    mix_sources = ["[speech]"]
    curr_idx = 1

    # 1. أرضية التوتر السينمائي الهادئة (Tension Drone 18%)
    if drone_p.exists():
        inputs.extend(["-stream_loop", "-1", "-i", str(drone_p)])
        filter_complex.append(f"[{curr_idx}:a]volume=0.18,lowpass=f=2400[{curr_idx}_d]")
        mix_sources.append(f"[{curr_idx}_d]")
        curr_idx += 1

    # 2. مؤثرات الفولي العضوية الحقيقية لكل مشهد بدون أي تكرار
    timings = _resolve_scene_timings(scenes, total_dur)
    used_sfx = set()
    for s_idx, sc in enumerate(scenes):
        cue = f"{sc.get('foley_sfx', '')} {sc.get('visual_prompt', '')}"
        sfx_p = _select_unique_pro_sfx(cue, used_sfx, s_idx)
        if sfx_p and sfx_p.exists():
            start_sec = timings[s_idx]["start"]
            delay_ms = max(50, int(start_sec * 1000))
            # تصاعد درامي تدريجي في مستوى المؤثرات من المشهد الأول للأخير
            vol = min(0.55, 0.32 + (s_idx * 0.04))
            inputs.extend(["-i", str(sfx_p)])
            lbl = f"sfx_{curr_idx}"
            filter_complex.append(
                f"[{curr_idx}:a]atrim=0:4.0,afade=t=in:st=0:d=0.08,afade=t=out:st=3.2:d=0.8,"
                f"adelay={delay_ms}|{delay_ms},volume={vol:.2f}[{lbl}]"
            )
            mix_sources.append(f"[{lbl}]")
            curr_idx += 1

    num_inputs = len(mix_sources)
    filter_complex.append(
        f"{''.join(mix_sources)}amix=inputs={num_inputs}:duration=first:dropout_transition=2,"
        f"loudnorm=I=-16:TP=-1.5:LRA=11[aout]"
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


def render_vertical_reel(
    video_clips: List[Path],
    audio_path: Path,
    hook_badge: str,
    scenes: List[Dict[str, Any]],
    out_mp4: Path,
    work_dir: Path
) -> bool:
    """رندرة ريلز رأسي 1080x1920 بمونتاج سينمائي وفولي عضوي وكاريوكي حركي."""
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
            "eq=contrast=1.14:brightness=-0.02:saturation=1.18,"
            "vignette=PI/4.5"
        )
        try:
            subprocess.run([
                FFMPEG_BIN, "-y", "-stream_loop", "-1", "-i", str(vp), "-t", f"{clip_dur:.2f}",
                "-vf", vf, "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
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
        "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart"
    ])
    if has_audio:
        cmd.extend(["-c:a", "aac", "-b:a", "256k", "-shortest"])
    cmd.append(str(out_mp4))

    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        print(f"[!] Encode with subtitles failed ({e}), rendering fallback stream...")
        shutil.copy(merged_v, out_mp4)

    return out_mp4.exists() and out_mp4.stat().st_size > 50000


def render_horizontal_documentary(
    video_clips: List[Path],
    audio_path: Path,
    hook_badge: str,
    scenes: List[Dict[str, Any]],
    out_mp4: Path,
    work_dir: Path
) -> bool:
    """رندرة فيلم وثائقي عريض 16:9 (1920x1080) بجودة هوليوودية."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    total_dur = get_audio_duration(audio_path)

    if not video_clips:
        return False

    timings = _resolve_scene_timings(scenes, total_dur)
    seg_paths = []

    for i, vp in enumerate(video_clips):
        seg = work_dir / f"hseg_{i}.mp4"
        vp = Path(vp)
        clip_dur = timings[i]["dur"] if i < len(timings) else (total_dur / len(video_clips))
        if not vp.exists() or vp.stat().st_size < 10000:
            _generate_procedural_segment(seg, is_vertical=False, duration_sec=clip_dur)
            seg_paths.append(seg)
            continue

        vf = (
            "scale=1920:1080:force_original_aspect_ratio=increase,"
            "crop=1920:1080,"
            "eq=contrast=1.14:brightness=-0.01:saturation=1.18,"
            "vignette=PI/4.8"
        )
        try:
            subprocess.run([
                FFMPEG_BIN, "-y", "-stream_loop", "-1", "-i", str(vp), "-t", f"{clip_dur:.2f}",
                "-vf", vf, "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                "-pix_fmt", "yuv420p", "-an", str(seg)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            _generate_procedural_segment(seg, is_vertical=False, duration_sec=clip_dur)
        seg_paths.append(seg)

    concat_txt = work_dir / "hconcat.txt"
    with open(concat_txt, "w", encoding="utf-8") as f:
        for sf in seg_paths:
            f.write(f"file '{sf.resolve()}'\n")

    merged_v = work_dir / "hmerged.mp4"
    try:
        subprocess.run([
            FFMPEG_BIN, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-c", "copy", str(merged_v)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        if seg_paths and seg_paths[0].exists():
            shutil.copy(seg_paths[0], merged_v)
        else:
            _generate_procedural_segment(merged_v, is_vertical=False, duration_sec=total_dur)

    ass_p = work_dir / "hsubs.ass"
    build_ass_subtitles(scenes, hook_badge, total_dur, ass_p, audio_path=audio_path, is_vertical=False)

    mixed_a = work_dir / "cinema_h_mixed.mp3"
    build_cinema_audio_mix(audio_path, total_dur, scenes, mixed_a)

    vf_final = f"subtitles='{ass_p}':fontsdir='{FONTS_DIR}'"
    has_audio = mixed_a.exists() and mixed_a.stat().st_size > 1000

    cmd = [FFMPEG_BIN, "-y", "-i", str(merged_v)]
    if has_audio:
        cmd.extend(["-i", str(mixed_a)])
    cmd.extend([
        "-vf", vf_final,
        "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart"
    ])
    if has_audio:
        cmd.extend(["-c:a", "aac", "-b:a", "256k", "-shortest"])
    cmd.append(str(out_mp4))

    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        print(f"[!] Horizontal encode failed ({e}), fallback stream...")
        shutil.copy(merged_v, out_mp4)

    return out_mp4.exists() and out_mp4.stat().st_size > 50000


if __name__ == "__main__":
    print("Cinema Renderer Master V4.0 Ready!")
