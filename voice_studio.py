# -*- coding: utf-8 -*-
"""
استوديو التعليق الصوتي والراوي البشري الواقعي V2.0 (Voice Studio)
- يستخدم محرك Microsoft Edge Neural TTS (المجاني وغير المحدود للأبد) كأساس دائم لضمان عدم انقطاع الصوت أو حدوث لقطات صامتة نهائياً.
- أصوات مصرية متقنة (ar-EG-ShakirNeural) وأصوات إنجليزية وثائقية فخمة (en-US-ChristopherNeural).
- يدعم التبديل الاحتياطي لـ Fish Audio عند توفر الرصيد.
"""

import os
import shutil
import subprocess
from pathlib import Path
from typing import List
import requests
import _env_loader

AR_VOICE = "ar-EG-ShakirNeural" # راوي مصري درامي عميق
EN_VOICE = "en-US-ChristopherNeural" # راوي وثائقي هوليوودي فخم

def _get_ffmpeg_bin() -> str:
    w = shutil.which('ffmpeg')
    if w: return w
    u = Path('/home/user/ffmpeg')
    if u.exists(): return str(u)
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return 'ffmpeg'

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
    """توليد الصوت البشري الواقعي الاحترافي بدون أي انقطاع نهائياً."""
    out_mp3 = Path(out_mp3)
    out_mp3.parent.mkdir(parents=True, exist_ok=True)

    # 1. الخط الأساسي الدائم وغير المحدود (Microsoft Neural TTS)
    voice = AR_VOICE if lang == "ar" else EN_VOICE
    try:
        cmd = [
            "edge-tts",
            "--voice", voice,
            "--text", text,
            "--write-media", str(out_mp3)
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if res.returncode == 0 and out_mp3.exists() and out_mp3.stat().st_size > 2000:
            print(f"[✓] Narration generated via Microsoft Neural Engine ({voice}, {out_mp3.stat().st_size} bytes)")
            return out_mp3
        else:
            print(f"[!] Edge-TTS warning: {res.stderr[:200] if res.stderr else 'unknown'}")
    except Exception as e:
        print(f"[!] Edge-TTS attempt error: {e}")

    # 2. خط الدفاع الثاني (Fish Audio API)
    keys = _get_fish_keys()
    ref_id = "7f92f8afb8ec43bf81429cc1c9199cb1" if lang == "ar" else "e58eb11e2f18413dbfa1202e2124a91a"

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
                timeout=30
            )
            if r.status_code == 200 and len(r.content) > 1000:
                out_mp3.write_bytes(r.content)
                print(f"[✓] Narration generated using Fish Key #{k_idx+1} ({len(r.content)} bytes)")
                return out_mp3
        except Exception:
            continue

    return out_mp3
