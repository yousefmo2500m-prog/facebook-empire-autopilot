"""Pair-1-only natural-speed long-form scene segmentation helpers."""
from __future__ import annotations

import math
import subprocess
from pathlib import Path
from typing import Callable


def generate_scene_as_distinct_motion_segments(
    *,
    scene_index: int,
    scene: dict,
    target_clip: Path,
    temp_dir: Path,
    channel_id: str,
    generator: Callable[..., bool],
    segment_seconds: float = 5.0,
) -> Path:
    """Build one long scene from distinct AI motion clips; never loop or slow a still.

    This is intentionally opt-in from the pair-1 no-publish workflow. Each distinct
    segment must be a valid generated MP4; any missing segment aborts the scene.
    """
    duration = float(scene.get("audio_duration") or 0)
    prompt = str(scene.get("visual_prompt") or "").strip()
    if duration <= 0 or not prompt:
        raise RuntimeError(f"Pair-1 long scene {scene_index + 1}: missing audio duration or visual prompt")
    if segment_seconds < 4.5 or segment_seconds > 6.0:
        raise ValueError("Pair-1 motion segment duration must stay within the I2V model's 4.5–6.0s limit")
    count = max(1, int(math.ceil(duration / segment_seconds)))
    if count > 12:
        raise RuntimeError(f"Pair-1 long scene {scene_index + 1}: {count} segments exceeds safe cap 12")

    segments: list[Path] = []
    for part in range(count):
        part_path = temp_dir / f"hclip_{scene_index:02d}_motion_{part + 1:02d}.mp4"
        if part_path.exists():
            part_path.unlink()
        variant = (
            "wide establishing move" if part == 0 else
            "close macro material detail" if part % 3 == 1 else
            "lateral tracking reveal" if part % 3 == 2 else
            "overhead orbit revealing a new physical state"
        )
        part_prompt = (
            f"{prompt}; pair-1 object/place-only visual, no humans, no faces, no hands. "
            f"Distinct continuous-action segment {part + 1} of {count}: {variant}; "
            "continue the same physical event from the preceding moment, natural-speed motion, "
            "deep midnight blue and emerald-teal grade, copper highlights localized only."
        )
        piece_duration = min(6.0, max(4.5, duration / count))
        ok = generator(
            part_prompt,
            part_path,
            is_vertical=False,
            duration_sec=piece_duration,
            call_idx=scene_index * 20 + part,
            channel_id=channel_id,
            dialogue=scene.get("dialogue", ""),
        )
        if not ok or not part_path.exists() or part_path.stat().st_size < 20_000:
            raise RuntimeError(
                f"Pair-1 long scene {scene_index + 1}: real-motion segment {part + 1}/{count} failed; aborting, no freeze/stock fallback"
            )
        segments.append(part_path)

    concat_list = temp_dir / f"hclip_{scene_index:02d}_motion_concat.txt"
    concat_list.write_text("".join(f"file '{p.resolve()}'\n" for p in segments), encoding="utf-8")
    try:
        from cinema_renderer import FFMPEG_BIN
        ffmpeg = FFMPEG_BIN
    except Exception:
        from imageio_ffmpeg import get_ffmpeg_exe
        ffmpeg = get_ffmpeg_exe()
    if target_clip.exists():
        target_clip.unlink()
    result = subprocess.run(
        [ffmpeg, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat_list),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(target_clip)],
        capture_output=True, text=True, timeout=max(180, int(duration * 2)),
    )
    if result.returncode or not target_clip.exists() or target_clip.stat().st_size < 50_000:
        raise RuntimeError(f"Pair-1 long scene {scene_index + 1}: distinct motion-segment concat failed: {result.stderr[-600:]}")
    return target_clip
