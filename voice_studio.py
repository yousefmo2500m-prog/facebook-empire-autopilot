# -*- coding: utf-8 -*-
"""
استوديو استنتاج الصوت المصري V1.0 (Voice Studio)
- يستخدم مصفوفة مفاتيح Fish Audio العشرة (FISH_KEY_1 إلى FISH_KEY_10) بنظام التدوير التلقائي.
- يستنتج وينطق بالعامية المصرية السينمائية بنبرة راوي الرعب والغموض بدون روبوتية نهائياً.
"""

import os
import requests
from pathlib import Path
from typing import List, Optional

DEFAULT_NARRATOR_MODEL_ID = "8eb876e1dbbc418e8b847ccc2716de32" # mr egypt theatrical narrator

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
    reference_id: str = DEFAULT_NARRATOR_MODEL_ID,
    call_idx: int = 0
) -> bool:
    """يولد ملف الصوت بالعامية المصرية مع تدوير المفاتيح أوتوماتيكياً."""
    keys = _get_fish_keys()
    if not keys:
        print("[-] No Fish Audio keys found in environment!")
        return False

    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    num_keys = len(keys)

    for i in range(num_keys):
        k_idx = (call_idx + i) % num_keys
        active_key = keys[k_idx]
        try:
            r = requests.post(
                "https://api.fish.audio/v1/tts",
                headers={
                    "Authorization": f"Bearer {active_key}",
                    "Content-Type": "application/json",
                    "model": "s2.1-pro-free"
                },
                json={
                    "text": text,
                    "reference_id": reference_id,
                    "format": "mp3"
                },
                timeout=45
            )
            if r.status_code == 200 and len(r.content) > 1000:
                out_mp3.write_bytes(r.content)
                print(f"[+] Audio generated successfully via Key #{k_idx+1}! ({len(r.content)} bytes)")
                return True
            else:
                print(f"[!] Key #{k_idx+1} returned {r.status_code}: {r.text[:120]}, trying next key...")
        except Exception as e:
            print(f"[!] Error on Key #{k_idx+1}: {e}")
            continue

    return False
