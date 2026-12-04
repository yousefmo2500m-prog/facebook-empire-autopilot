# -*- coding: utf-8 -*-
"""
محرك المؤثرات الصوتية الدائم والفولي السينمائي V1.0 (Permanent SFX & Foley Engine)
- مكتبة دائمة ومؤرشفة من المؤثرات الصوتية الهوليوودية (SFX Vault).
- يدمج طبقات الفولي (Tactile + Atmospheric + Cinematic Drone + Braam Drops) تلقائياً تحت صوت الراوي.
- متطابق 100% مع دستور الإنتاج السينمائي الإلزامي ودستور V6.0 للدراما الشعبية.
"""

import os
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple

VAULT_DIR = Path(__file__).resolve().parent

SFX_CATALOG = {
    "braam": VAULT_DIR / "sub_bass_braam.wav",
    "hit": VAULT_DIR / "sub_bass_hit.wav",
    "heartbeat_slow": VAULT_DIR / "heartbeat_slow.wav",
    "heartbeat_fast": VAULT_DIR / "heartbeat_fast.wav",
    "wind": VAULT_DIR / "desert_wind.wav",
    "stone": VAULT_DIR / "stone_grind.wav",
    "creak": VAULT_DIR / "door_creak.wav",
    "radio": VAULT_DIR / "radio_static.wav",
    "drone": VAULT_DIR / "tension_drone.wav",
    "sting": VAULT_DIR / "horror_sting.wav"
}

def get_sfx_path(cue: str) -> Optional[Path]:
    """استرجاع مسار المؤثر الصوتي المطابق للكلمة الدلالية"""
    cue_lower = cue.lower()
    for key, path in SFX_CATALOG.items():
        if key in cue_lower and path.exists():
            return path
    if any(w in cue_lower for w in ["صدمة", "انفجار", "خطر", "مفاجأة"]):
        return SFX_CATALOG["braam"]
    if any(w in cue_lower for w in ["رعب", "خوف", "نبض", "توتر"]):
        return SFX_CATALOG["heartbeat_fast"]
    if any(w in cue_lower for w in ["سرداب", "مقبرة", "حجر", "باب", "صخر"]):
        return SFX_CATALOG["stone"]
    if any(w in cue_lower for w in ["صحراء", "ليل", "رياح", "عاصفة"]):
        return SFX_CATALOG["wind"]
    return SFX_CATALOG["drone"]

def build_multitrack_audio_mix(
    speech_mp3: Path,
    cues_with_timestamps: List[Tuple[float, str]],
    out_mixed_audio: Path,
    drone_volume: float = 0.22,
    sfx_volume: float = 0.65,
    ffmpeg_bin: str = "ffmpeg"
) -> Path:
    """
    دمج صوت الراوي مع تراك التوتر السينمائي والمؤثرات الصوتية المحددة بالثواني
    في ملف صوتي واحد ماستر بجودة 192k Stereo.
    """
    speech_mp3 = Path(speech_mp3)
    out_mixed_audio = Path(out_mixed_audio)
    out_mixed_audio.parent.mkdir(parents=True, exist_ok=True)

    inputs = ["-i", str(speech_mp3)]
    filter_complex = ["[0:a]volume=1.0[speech]"]
    mix_sources = ["[speech]"]
    current_input_idx = 1

    # 1. Background tension drone (looped or stretched to match speech)
    drone_path = SFX_CATALOG["drone"]
    if drone_path.exists():
        inputs.extend(["-stream_loop", "-1", "-i", str(drone_path)])
        filter_complex.append(f"[{current_input_idx}:a]volume={drone_volume}[drone]")
        mix_sources.append("[drone]")
        current_input_idx += 1

    # 2. Add timed SFX hits
    for ts_sec, cue in cues_with_timestamps:
        sfx_p = get_sfx_path(cue)
        if sfx_p and sfx_p.exists():
            delay_ms = int(max(0, ts_sec) * 1000)
            inputs.extend(["-i", str(sfx_p)])
            lbl = f"sfx_{current_input_idx}"
            filter_complex.append(f"[{current_input_idx}:a]adelay={delay_ms}|{delay_ms},volume={sfx_volume}[{lbl}]")
            mix_sources.append(f"[{lbl}]")
            current_input_idx += 1

    # Mix all audio sources
    num_inputs = len(mix_sources)
    filter_complex.append(f"{''.join(mix_sources)}amix=inputs={num_inputs}:duration=first:dropout_transition=2[mixed]")

    cmd = [
        ffmpeg_bin, "-y",
        *inputs,
        "-filter_complex", ";".join(filter_complex),
        "-map", "[mixed]",
        "-c:a", "libmp3lame", "-b:a", "192k",
        str(out_mixed_audio)
    ]

    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return out_mixed_audio
    except Exception as e:
        print(f"[!] Multitrack mix error: {e}, falling back to speech copy")
        import shutil
        shutil.copyfile(str(speech_mp3), str(out_mixed_audio))
        return out_mixed_audio
