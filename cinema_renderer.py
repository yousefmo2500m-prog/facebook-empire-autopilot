# -*- coding: utf-8 -*-
"""
محرك المونتاج والإخراج السينمائي V1.0 (Cinema Renderer)
- يجمع لقطات الفيديو الـ AI والفيديوهات الحقيقية بسلاسة بدون أي صور ثابتة.
- يقص ويعدل الأبعاد إلى 9:16 (1080x1920) لريلز فيسبوك، أو 16:9 (1920x1080) للأفلام الكاملة.
- يركب شريط العنوان الخاطف (HookTop) والترجمة الحركية الملونة بالخط العربي العريض (Cairo-Variable.ttf).
- يدمج الموسيقى التصويرية التوترية في الخلفية.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

FONTS_DIR = Path(__file__).resolve().parent / "fonts"
FONT_AR = FONTS_DIR / "Cairo-Variable.ttf"

def get_ffmpeg_bin() -> str:
    which_ff = shutil.which("ffmpeg")
    if which_ff:
        return which_ff
    user_ff = Path("/home/user/ffmpeg")
    if user_ff.exists() and os.access(user_ff, os.X_OK):
        return str(user_ff)
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"

FFMPEG_BIN = get_ffmpeg_bin()

def get_audio_duration(audio_path: Path) -> float:
    proc = subprocess.run([FFMPEG_BIN, "-i", str(audio_path)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
    if not m:
        return 15.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))

def build_ass_subtitles(
    scenes: List[Dict[str, Any]],
    hook_badge: str,
    total_dur: float,
    out_ass: Path
) -> Path:
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: HookTop,Cairo,52,&H00FFFFFF,&H000000FF,&H001210C5,&HD80E0C98,-1,0,0,0,100,100,0,0,3,14,0,8,40,40,65,1
Style: SubYellow,Cairo,58,&H0000E5FF,&H00FFFFFF,&H00080812,&HB4000000,-1,0,0,0,100,100,0,0,1,5.5,2.0,2,60,60,260,1
Style: SubWhite,Cairo,58,&H00FFFFFF,&H0000D7FF,&H00080812,&HB4000000,-1,0,0,0,100,100,0,0,1,5.5,2.0,2,60,60,260,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 1,0:00:00.00,{_fmt_ts(total_dur)},HookTop,,0,0,0,,{hook_badge}
"""
    lines = [header]
    num_scenes = max(1, len(scenes))
    step = total_dur / num_scenes

    for i, sc in enumerate(scenes):
        st = i * step
        et = min(total_dur, (i + 1) * step)
        txt = sc.get("narration_part", "").strip()
        if txt:
            style = "SubYellow" if (i % 2 == 0) else "SubWhite"
            lines.append(f"Dialogue: 2,{_fmt_ts(st)},{_fmt_ts(et)},{style},,0,0,0,,{txt}")

    out_ass.write_text("\n".join(lines), encoding="utf-8")
    return out_ass

def _fmt_ts(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def _generate_procedural_segment(seg_path: Path, is_vertical: bool, duration_sec: float) -> bool:
    """توليد مقطع فيديو إجرائي بديل صالح 100% في حال كان الفيديو المصدري معطوباً أو فارغاً"""
    res = "1080x1920" if is_vertical else "1920x1080"
    dur = max(2.0, min(20.0, float(duration_sec)))
    try:
        subprocess.run([
            FFMPEG_BIN, "-y", "-f", "lavfi",
            "-i", f"color=c=0x0a0c10:s={res}:d={dur:.2f},drawgrid=w=140:h=140:t=1:c=white@0.04",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-an", str(seg_path)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return seg_path.exists() and seg_path.stat().st_size > 5000
    except Exception:
        return False

def render_vertical_reel(
    video_clips: List[Path],
    audio_path: Path,
    hook_badge: str,
    scenes: List[Dict[str, Any]],
    out_mp4: Path,
    work_dir: Path
) -> bool:
    """يدمج الكليبات ويقصها لـ 9:16 عمودي ويركب الصوت والترجمة الملونة."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    total_dur = get_audio_duration(audio_path)

    if not video_clips:
        return False

    clip_dur = total_dur / len(video_clips)
    seg_paths = []

    # 1. Scale/crop each video segment with zero-crash procedural fallback
    for i, vp in enumerate(video_clips):
        seg = work_dir / f"seg_{i}.mp4"
        vp = Path(vp)
        if not vp.exists() or vp.stat().st_size < 10000:
            print(f"[!] Clip {i} is missing or corrupted ({vp}), generating procedural replacement...")
            _generate_procedural_segment(seg, is_vertical=True, duration_sec=clip_dur)
            seg_paths.append(seg)
            continue

        vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,unsharp=5:5:0.8:5:5:0.0"
        try:
            subprocess.run([
                FFMPEG_BIN, "-y", "-i", str(vp), "-t", f"{clip_dur:.2f}",
                "-vf", vf, "-r", "30", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "22",
                "-an", str(seg)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            print(f"[!] Scaling failed for clip {i}, using procedural fallback...")
            _generate_procedural_segment(seg, is_vertical=True, duration_sec=clip_dur)
        seg_paths.append(seg)

    # 2. Concat video
    concat_txt = work_dir / "concat.txt"
    with open(concat_txt, "w") as f:
        for sf in seg_paths:
            f.write(f"file '{sf}'\n")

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

    # 3. Build Subtitles
    ass_p = work_dir / "subs.ass"
    build_ass_subtitles(scenes, hook_badge, total_dur, ass_p)

    # 4. Tension drone sound
    audio_path = Path(audio_path)
    if not audio_path.exists() or audio_path.stat().st_size < 1000:
        print("[!] Audio path invalid or missing, generating synthetic audio...")
        emergency_a = work_dir / "emergency_audio.mp3"
        try:
            subprocess.run([
                FFMPEG_BIN, "-y", "-f", "lavfi",
                "-i", f"sine=frequency=75:duration={int(total_dur)+2},volume=0.25",
                "-c:a", "libmp3lame", str(emergency_a)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            audio_path = emergency_a
        except Exception:
            pass

    drone_wav = work_dir / "drone.wav"
    try:
        subprocess.run([
            FFMPEG_BIN, "-y", "-f", "lavfi",
            "-i", f"sine=frequency=55:duration={total_dur+2},volume=0.20[a1];sine=frequency=82:duration={total_dur+2},volume=0.12[a2];[a1][a2]amix=inputs=2,aecho=0.8:0.88:1000:0.4",
            str(drone_wav)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        drone_wav = None

    mixed_a = work_dir / "mixed_a.mp3"
    if drone_wav and drone_wav.exists() and audio_path.exists():
        try:
            subprocess.run([
                FFMPEG_BIN, "-y",
                "-i", str(audio_path),
                "-i", str(drone_wav),
                "-filter_complex", "[0:a]volume=1.35[v];[1:a]volume=0.25[d];[v][d]amix=inputs=2:duration=first[aout]",
                "-map", "[aout]",
                "-c:a", "libmp3lame", "-b:a", "192k",
                str(mixed_a)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            mixed_a = audio_path
    else:
        mixed_a = audio_path

    # 5. Burn subtitles & finalize
    vf_final = f"subtitles='{ass_p}':fontsdir='{FONTS_DIR}'"
    has_audio = mixed_a.exists() and mixed_a.stat().st_size > 1000
    try:
        cmd = [
            FFMPEG_BIN, "-y",
            "-i", str(merged_v)
        ]
        if has_audio:
            cmd.extend(["-i", str(mixed_a)])
        cmd.extend([
            "-vf", vf_final,
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20"
        ])
        if has_audio:
            cmd.extend(["-c:a", "aac", "-b:a", "192k", "-shortest"])
        cmd.append(str(out_mp4))
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        print(f"[!] Subtitle burn failed ({e}), attempting fallback encode...")
        try:
            cmd = [FFMPEG_BIN, "-y", "-i", str(merged_v)]
            if has_audio:
                cmd.extend(["-i", str(mixed_a)])
            cmd.extend(["-c:v", "libx264", "-preset", "ultrafast"])
            if has_audio:
                cmd.extend(["-c:a", "aac", "-b:a", "192k", "-shortest"])
            cmd.append(str(out_mp4))
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as e2:
            print(f"[!] Direct encode failed ({e2}), falling back to direct video stream...")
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
    """يدمج الكليبات ويقصها لـ 16:9 سينمائي عريض (1920x1080) للفيلم الوثائقي الطويل."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    total_dur = get_audio_duration(audio_path)

    if not video_clips:
        return False

    clip_dur = total_dur / len(video_clips)
    seg_paths = []

    # 1. Scale/crop to 16:9 with zero-crash procedural fallback
    for i, vp in enumerate(video_clips):
        seg = work_dir / f"hseg_{i}.mp4"
        vp = Path(vp)
        if not vp.exists() or vp.stat().st_size < 10000:
            print(f"[!] Documentary clip {i} is missing or corrupted ({vp}), generating procedural replacement...")
            _generate_procedural_segment(seg, is_vertical=False, duration_sec=clip_dur)
            seg_paths.append(seg)
            continue

        vf = "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,unsharp=5:5:0.8:5:5:0.0"
        try:
            subprocess.run([
                FFMPEG_BIN, "-y", "-i", str(vp), "-t", f"{clip_dur:.2f}",
                "-vf", vf, "-r", "30", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "22",
                "-an", str(seg)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            print(f"[!] Documentary scaling failed for clip {i}, using procedural fallback...")
            _generate_procedural_segment(seg, is_vertical=False, duration_sec=clip_dur)
        seg_paths.append(seg)

    # 2. Concat
    concat_txt = work_dir / "hconcat.txt"
    with open(concat_txt, "w") as f:
        for sf in seg_paths:
            f.write(f"file '{sf}'\n")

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

    # 3. Subtitles for 16:9
    ass_p = work_dir / "hsubs.ass"
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: HookTop,Cairo,42,&H00FFFFFF,&H000000FF,&H001210C5,&HD80E0C98,-1,0,0,0,100,100,0,0,3,10,0,8,40,40,45,1
Style: SubYellow,Cairo,48,&H0000E5FF,&H00FFFFFF,&H00080812,&HB4000000,-1,0,0,0,100,100,0,0,1,4.5,2.0,2,80,80,120,1
Style: SubWhite,Cairo,48,&H00FFFFFF,&H0000D7FF,&H00080812,&HB4000000,-1,0,0,0,100,100,0,0,1,4.5,2.0,2,80,80,120,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 1,0:00:00.00,{_fmt_ts(total_dur)},HookTop,,0,0,0,,{hook_badge}
"""
    lines = [header]
    num_scenes = max(1, len(scenes))
    step = total_dur / num_scenes
    for i, sc in enumerate(scenes):
        st = i * step
        et = min(total_dur, (i + 1) * step)
        txt = sc.get("narration_part", "").strip()
        if txt:
            style = "SubYellow" if (i % 2 == 0) else "SubWhite"
            lines.append(f"Dialogue: 2,{_fmt_ts(st)},{_fmt_ts(et)},{style},,0,0,0,,{txt}")
    ass_p.write_text("\n".join(lines), encoding="utf-8")

    # 4. Drone mix
    audio_path = Path(audio_path)
    if not audio_path.exists() or audio_path.stat().st_size < 1000:
        print("[!] Documentary audio path invalid or missing, generating synthetic audio...")
        emergency_a = work_dir / "emergency_haudio.mp3"
        try:
            subprocess.run([
                FFMPEG_BIN, "-y", "-f", "lavfi",
                "-i", f"sine=frequency=75:duration={int(total_dur)+2},volume=0.25",
                "-c:a", "libmp3lame", str(emergency_a)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            audio_path = emergency_a
        except Exception:
            pass

    drone_wav = work_dir / "hdrone.wav"
    try:
        subprocess.run([
            FFMPEG_BIN, "-y", "-f", "lavfi",
            "-i", f"sine=frequency=55:duration={total_dur+2},volume=0.20[a1];sine=frequency=82:duration={total_dur+2},volume=0.12[a2];[a1][a2]amix=inputs=2,aecho=0.8:0.88:1000:0.4",
            str(drone_wav)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        drone_wav = None

    mixed_a = work_dir / "hmixed_a.mp3"
    if drone_wav and drone_wav.exists() and audio_path.exists():
        try:
            subprocess.run([
                FFMPEG_BIN, "-y",
                "-i", str(audio_path),
                "-i", str(drone_wav),
                "-filter_complex", "[0:a]volume=1.35[v];[1:a]volume=0.25[d];[v][d]amix=inputs=2:duration=first[aout]",
                "-map", "[aout]",
                "-c:a", "libmp3lame", "-b:a", "192k",
                str(mixed_a)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            mixed_a = audio_path
    else:
        mixed_a = audio_path

    # 5. Burn & encode
    vf_final = f"subtitles='{ass_p}':fontsdir='{FONTS_DIR}'"
    has_audio = mixed_a.exists() and mixed_a.stat().st_size > 1000
    try:
        cmd = [
            FFMPEG_BIN, "-y",
            "-i", str(merged_v)
        ]
        if has_audio:
            cmd.extend(["-i", str(mixed_a)])
        cmd.extend([
            "-vf", vf_final,
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20"
        ])
        if has_audio:
            cmd.extend(["-c:a", "aac", "-b:a", "192k", "-shortest"])
        cmd.append(str(out_mp4))
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        print(f"[!] Documentary subtitle burn failed ({e}), attempting fallback encode...")
        try:
            cmd = [FFMPEG_BIN, "-y", "-i", str(merged_v)]
            if has_audio:
                cmd.extend(["-i", str(mixed_a)])
            cmd.extend(["-c:v", "libx264", "-preset", "ultrafast"])
            if has_audio:
                cmd.extend(["-c:a", "aac", "-b:a", "192k", "-shortest"])
            cmd.append(str(out_mp4))
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as e2:
            print(f"[!] Direct encode failed ({e2}), copying raw video...")
            shutil.copy(merged_v, out_mp4)

    return out_mp4.exists() and out_mp4.stat().st_size > 50000
