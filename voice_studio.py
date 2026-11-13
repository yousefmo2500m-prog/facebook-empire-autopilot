
def _get_ffmpeg_bin() -> str:
    import shutil
    w = shutil.which('ffmpeg')
    if w: return w
    u = Path('/home/user/ffmpeg')
    if u.exists(): return str(u)
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return 'ffmpeg'

# -*- coding: utf-8 -*-
"""
استوديو التعليق الصوتي والراوي المصري/الإنجليزي V1.0 (Voice Studio)
- يستعين بـ Fish Audio Voice Inference بنبرات مخصصة (Egyptian Cloned Storyteller + English Deep Epic).
- يدير مصفوفة من 10 مفاتيح API (FISH_KEY_1 -> FISH_KEY_10) بالتناوب التلقائي لحصص مجانية لا تنتهي.
"""

import os
import requests
from pathlib import Path
from typing import List
import _env_loader

AR_NARRATOR_MODEL_ID = "7f92f8afb8ec43bf81429cc1c9199cb1" # Egyptian Deep Mystery Voice
EN_NARRATOR_MODEL_ID = "e58eb11e2f18413dbfa1202e2124a91a" # English Deep Documentary Voice

def _get_fish_keys() -> List[str]:
    keys = []
    for i in range(1, 11):
        v = os.environ.get(f"FISH_KEY_{i}", "").strip()
        if v and v not in keys:
            keys.append(v)
    return keys

def synthesize_narration_audio(
    text: str,
    out_mp3: Path,
    lang: str = "ar",
    call_idx: int = 0
) -> Path:
    """توليد الصوت البشري الواقعي بالذكاء الاصطناعي مع تدوير المفاتيح العشرة."""
    out_mp3 = Path(out_mp3)
    out_mp3.parent.mkdir(parents=True, exist_ok=True)

    keys = _get_fish_keys()
    if not keys:
        raise ValueError("No FISH_KEY_* found in environment!")

    ref_id = AR_NARRATOR_MODEL_ID if lang == "ar" else EN_NARRATOR_MODEL_ID

    for i in range(len(keys)):
        k_idx = (call_idx + i) % len(keys)
        active_key = keys[k_idx]
        headers = {
            "Authorization": f"Bearer {active_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "text": text,
            "reference_id": ref_id,
            "format": "mp3",
            "latency": "normal"
        }
        try:
            r = requests.post(
                "https://api.fish.audio/v1/tts",
                headers=headers,
                json=payload,
                timeout=40
            )
            if r.status_code == 200 and len(r.content) > 1000:
                out_mp3.write_bytes(r.content)
                print(f"[✓] Narration generated using Fish Key #{k_idx+1} ({len(r.content)} bytes)")
                return out_mp3
        except Exception:
            continue

    # Fallback to local silent tone if remote fails
    import subprocess
    cmd = [
        _get_ffmpeg_bin(), "-y", "-f", "lavfi",
        "-i", "anullsrc=r=44100:cl=mono", "-t", "12",
        "-c:a", "libmp3lame", "-b:a", "128k",
        str(out_mp3)
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_mp3
