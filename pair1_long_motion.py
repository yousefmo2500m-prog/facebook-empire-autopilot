"""Pair-1-only natural-speed long-form scene segmentation helpers."""
from __future__ import annotations

import math
import subprocess
from pathlib import Path
from typing import Callable


def _extract_last_frame(video_path: Path, frame_path: Path) -> Path:
    """Extract the last decodable frame to seed the next I2V segment.

    This keeps adjacent generated pieces on the same visual state instead of
    restarting every segment from a newly invented image. It is a transient
    generation input, never a substitute/static shot in the finished video.
    """
    try:
        from cinema_renderer import FFMPEG_BIN
        ffmpeg = FFMPEG_BIN
    except Exception:
        from imageio_ffmpeg import get_ffmpeg_exe
        ffmpeg = get_ffmpeg_exe()
    frame_path.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-sseof", "-0.08",
         "-i", str(video_path), "-frames:v", "1", "-q:v", "2", str(frame_path)],
        capture_output=True, text=True, timeout=90,
    )
    if result.returncode or not frame_path.exists() or frame_path.stat().st_size < 12_000:
        frame_path.unlink(missing_ok=True)
        raise RuntimeError(f"Could not extract a valid continuation frame from {video_path.name}: {result.stderr[-400:]}")
    return frame_path


PAIR1_SHORT_SINGLE_CLIP_MAX_SEC = 8.5


def pair1_short_scene_needs_segments(duration_sec: float) -> bool:
    """Pair-1 LTX accepts at most 8.5s per request; longer short-scenes need real segments."""
    try:
        return float(duration_sec) > PAIR1_SHORT_SINGLE_CLIP_MAX_SEC
    except (TypeError, ValueError):
        return False


def generate_scene_as_distinct_motion_segments(
    *,
    scene_index: int,
    scene: dict,
    target_clip: Path,
    temp_dir: Path,
    channel_id: str,
    generator: Callable[..., bool],
    segment_seconds: float = 6.0,
    minimum_segment_seconds: float = 4.5,
    frame_extractor: Callable[[Path, Path], Path] = _extract_last_frame,
) -> Path:
    """Build one Pair-1 scene from chained AI motion clips; never loop or slow a still.

    Used for long-form scenes and short-form scenes that exceed the single-request
    duration limit. Each piece continues from the prior final frame; any missing
    piece or continuation frame aborts the scene.
    """
    duration = float(scene.get("audio_duration") or 0)
    prompt = str(scene.get("visual_prompt") or "").strip()
    if duration <= 0 or not prompt:
        raise RuntimeError(f"Pair-1 scene {scene_index + 1}: missing audio duration or visual prompt")
    minimum_segment_seconds = float(minimum_segment_seconds)
    if segment_seconds < 4.5 or segment_seconds > 6.0:
        raise ValueError("Pair-1 motion segment target must stay within 4.5–6.0s")
    # Short-form splits may target down to 4.0s because generate_ai_video_clip
    # clamps the LTX request to its 5.0s minimum; every returned clip still has
    # to pass the measured natural-speed coverage guard before concatenation.
    if minimum_segment_seconds < 4.0 or minimum_segment_seconds > 4.5:
        raise ValueError("Pair-1 segment coverage minimum must stay within 4.0–4.5s")

    # Only accept audio durations that can be covered at real time with model-
    # supported clip lengths. Never compensate for a gap with freeze/slow motion.
    min_count = max(1, int(math.ceil(duration / 6.0)))
    max_count = int(math.floor(duration / minimum_segment_seconds))
    if max_count < min_count:
        raise RuntimeError(
            f"Pair-1 scene {scene_index + 1}: {duration:.2f}s cannot be covered "
            f"by {minimum_segment_seconds:.1f}–6.0s motion segments without retiming; "
            "revise scene timing before I2V."
        )
    ideal_count = max(1, int(round(duration / segment_seconds)))
    count = max(min_count, min(max_count, ideal_count))
    if count > 12:
        raise RuntimeError(f"Pair-1 scene {scene_index + 1}: {count} segments exceeds safe cap 12")
    piece_duration = duration / count

    segments: list[Path] = []
    continuation_frame: Path | None = None
    for part in range(count):
        part_path = temp_dir / f"hclip_{scene_index:02d}_motion_{part + 1:02d}.mp4"
        part_path.unlink(missing_ok=True)
        if part == 0:
            action_phase = "establish the same location and begin the narrated physical action"
        elif part == count - 1:
            action_phase = "continue from the supplied previous frame and resolve the action into its reveal"
        else:
            action_phase = "continue from the supplied previous frame as the same physical change progresses"
        part_prompt = (
            f"{prompt}; object/place-only visual, no humans, no faces, no hands. "
            f"Continuous action segment {part + 1} of {count}: {action_phase}. "
            "Preserve the same subject, materials, geography, and natural color balance from the previous frame; "
            "camera movement must follow the narrated action, realistic physics, real-time speed, "
            "scene-motivated light, moderate contrast, no global blue/cyan or orange cast, "
            "no oversaturation, no HDR, no unrelated cutaway."
        )
        kwargs = {
            "is_vertical": False,
            "duration_sec": piece_duration,
            "call_idx": scene_index * 20 + part,
            "channel_id": channel_id,
            "dialogue": scene.get("dialogue", ""),
        }
        if continuation_frame is not None:
            kwargs["existing_img"] = continuation_frame
        ok = generator(part_prompt, part_path, **kwargs)
        if not ok or not part_path.exists() or part_path.stat().st_size < 20_000:
            raise RuntimeError(
                f"Pair-1 scene {scene_index + 1}: real-motion segment {part + 1}/{count} failed; aborting, no freeze/stock fallback"
            )
        segments.append(part_path)
        if part < count - 1:
            continuation_frame = frame_extractor(
                part_path, temp_dir / f"hclip_{scene_index:02d}_motion_{part + 1:02d}_end.jpg"
            )

    concat_list = temp_dir / f"hclip_{scene_index:02d}_motion_concat.txt"
    concat_list.write_text("".join(f"file '{p.resolve()}'\n" for p in segments), encoding="utf-8")
    try:
        from cinema_renderer import FFMPEG_BIN
        ffmpeg = FFMPEG_BIN
    except Exception:
        from imageio_ffmpeg import get_ffmpeg_exe
        ffmpeg = get_ffmpeg_exe()
    target_clip.parent.mkdir(parents=True, exist_ok=True)
    target_clip.unlink(missing_ok=True)
    result = subprocess.run(
        [ffmpeg, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat_list),
         "-t", f"{duration:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
         "-pix_fmt", "yuv420p", "-an", str(target_clip)],
        capture_output=True, text=True, timeout=max(180, int(duration * 2)),
    )
    if result.returncode or not target_clip.exists() or target_clip.stat().st_size < 50_000:
        raise RuntimeError(f"Pair-1 scene {scene_index + 1}: chained motion concat failed: {result.stderr[-600:]}")
    return target_clip
