"""Shared natural-speed timing contract for Pair 1 media generation and rendering."""

import math
from typing import Any, Dict, List


def _measured_scene_durations(scenes: List[Dict[str, Any]], total_duration: float) -> List[float]:
    """Resolve scene weights to an already-measured master duration without defaults."""
    total = float(total_duration)
    if not math.isfinite(total) or total <= 0.0 or not scenes:
        raise ValueError("Pair-1 shared timing requires non-empty scenes and a valid measured audio duration")
    weights: List[float] = []
    for idx, scene in enumerate(scenes, 1):
        try:
            weight = float(scene["audio_duration"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Pair-1 scene {idx} has no valid measured narration duration") from exc
        if not math.isfinite(weight) or weight <= 0.0:
            raise ValueError(f"Pair-1 scene {idx} has an invalid measured narration duration")
        weights.append(weight)
    weight_total = sum(weights)
    resolved = [weight * total / weight_total for weight in weights]
    resolved[-1] += total - sum(resolved)
    if any(not math.isfinite(duration) or duration <= 0.0 for duration in resolved):
        raise ValueError("Pair-1 measured scene timing resolved to a non-positive duration")
    return resolved


def pair1_shared_scene_durations(
    primary_scenes: List[Dict[str, Any]],
    primary_total_duration: float,
    twin_scenes: List[Dict[str, Any]],
    twin_total_duration: float,
) -> List[float]:
    """Return per-scene motion targets covering the longer measured twin narration."""
    if not primary_scenes or len(primary_scenes) != len(twin_scenes):
        raise ValueError("Pair-1 bilingual timing requires the same non-zero scene count in both languages")
    primary = _measured_scene_durations(primary_scenes, primary_total_duration)
    twin = _measured_scene_durations(twin_scenes, twin_total_duration)
    return [max(a, b) for a, b in zip(primary, twin)]


# LTX is asked for a small natural-motion tail beyond narration coverage. The renderer
# trims each twin to its own measured audio duration; retaining this tail is what lets
# the same generated visual safely cover modest AR/EN TTS timing differences.
PAIR1_I2V_REQUEST_HEADROOM_SEC = 0.4
PAIR1_LTX_MAX_REQUEST_SEC = 8.5
PAIR1_LTX_MAX_COVERAGE_SEC = PAIR1_LTX_MAX_REQUEST_SEC - PAIR1_I2V_REQUEST_HEADROOM_SEC
PAIR1_SCENE_COVERAGE_TOLERANCE_SEC = 0.08
PAIR1_MOTION_CACHE_POLICY = "shared-longer-twin-narration-and-provider-headroom-v3"
