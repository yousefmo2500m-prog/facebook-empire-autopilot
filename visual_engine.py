from pathlib import Path

import _env_loader

# -*- coding: utf-8 -*-
"""
محرك الفيديو الحقيقي والذكاء الاصطناعي V1.0 (Visual Engine)
- 0% صور ثابتة! 100% فيديوهات MP4 متحركة.
- يولد مشاهد الشخصيات الخارقة والأساطير بـ AI عبر مصفوفة الـ 10 توكنز لـ HuggingFace ZeroGPU (LTX-Video / Wan 2.1).
- يجلب مشاهد الأجواء الحقيقية 4K من Pixabay Video API بكلمات مفتاحية ذكية.
"""

import os
import requests
import time
from pathlib import Path
from typing import List, Optional

def _get_hf_tokens() -> List[str]:
    tokens = []
    for i in range(1, 11):
        t = os.environ.get(f"HF_TOKEN_{i}", "").strip()
        if t and t not in tokens:
            tokens.append(t)
    return tokens

def generate_ai_video_clip(
    prompt: str,
    out_mp4: Path,
    is_vertical: bool = True,
    duration_sec: float = 3.5,
    call_idx: int = 0
) -> bool:
    """يولد كليب AI فيديو متحرك عبر ZeroGPU مع تدوير الـ 10 حسابات."""
    try:
        from gradio_client import Client
    except ImportError:
        return False

    tokens = _get_hf_tokens()
    if not tokens:
        return False

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    w_ui, h_ui = (512, 704) if is_vertical else (704, 512)
    dur = max(2.5, min(5.0, float(duration_sec)))
    neg_prompt = "worst quality, blurry, jittery, distorted, extra limbs, watermark, text"

    num_tokens = len(tokens)
    for i in range(num_tokens):
        t_idx = (call_idx + i) % num_tokens
        active_token = tokens[t_idx]
        try:
            client = Client("Lightricks/ltx-video-distilled", token=active_token)
            res = client.predict(
                prompt=f"Cinematic 35mm film motion, {prompt[:240]}",
                negative_prompt=neg_prompt,
                input_image_filepath=None,
                input_video_filepath=None,
                height_ui=h_ui,
                width_ui=w_ui,
                mode="text-to-video",
                duration_ui=int(round(dur)),
                ui_frames_to_use=9,
                seed_ui=42,
                randomize_seed=True,
                ui_guidance_scale=1.0,
                improve_texture_flag=True,
                api_name="/text_to_video"
            )
            if res and isinstance(res, (tuple, list)) and len(res) > 0:
                v_data = res[0]
                src_p = v_data.get("video") if isinstance(v_data, dict) else v_data
                if src_p and os.path.exists(src_p):
                    out_mp4.write_bytes(Path(src_p).read_bytes())
                    print(f"[+] AI Video Clip generated via Token #{t_idx+1}! ({out_mp4.stat().st_size} bytes)")
                    return True
        except Exception as e:
            print(f"[!] HF Token #{t_idx+1} skipped: {str(e)[:80]}")
            continue

    return False

def fetch_real_stock_video_clip(
    query: str,
    out_mp4: Path,
    is_vertical: bool = True
) -> bool:
    """يجلب كليب فيديو حقيقي 4K/HD من Pixabay API بناءً على الكلمات المفتاحية."""
    pix_key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not pix_key:
        return False

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    clean_q = query.replace(",", " ").strip()
    try:
        url = f"https://pixabay.com/api/videos/?key={pix_key}&q={requests.utils.quote(clean_q)}&per_page=6"
        r = requests.get(url, timeout=12)
        if r.status_code == 200:
            hits = r.json().get("hits", [])
            if hits:
                v_url = hits[0]["videos"].get("medium", {}).get("url") or hits[0]["videos"].get("small", {}).get("url")
                if v_url:
                    v_bytes = requests.get(v_url, timeout=30).content
                    out_mp4.write_bytes(v_bytes)
                    print(f"[+] Real Stock Video fetched for '{clean_q}': {len(v_bytes)} bytes")
                    return True
    except Exception as e:
        print(f"[!] Stock fetch error: {e}")

    return False
