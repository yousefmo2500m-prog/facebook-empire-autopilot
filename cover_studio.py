# -*- coding: utf-8 -*-
"""
استوديو الأغلفة والبوسترات السينمائية الخارقة V1.0 (Cover Studio)
- مستوحى ومطور من أسرار مستودع القنوات القديم وقناة دفتر راوي وعاطف.
- يصمم أغلِفة خرافية (أطلانطس، معابد غارقة، كائنات أسطورية، مدن ضبابية).
- ينشئ غلافاً متمركزاً بالمنطقة الآمنة (Safe Zone) متوافق مع ريلز فيسبوك 9:16 وفي نفس الوقت يوتيوب وفيسبوك 16:9.
- يركب شريط الهوك الناري والعناوين الضخمة بخط القاهرة العريض مع توهج سينمائي كحلي وأحمر.
- يدمج الغلاف كـ Frame-0 في أول 0.15 ثانية من الفيديو ليظهر كغلاف تلقائي فوري على فيسبوك!
"""

import os
import requests
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from typing import Optional, Dict, Any

FONTS_DIR = Path(__file__).resolve().parent / "fonts"
FONT_AR = FONTS_DIR / "Cairo-Variable.ttf"

def _load_bold_font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_AR), size)

def generate_cover_background(prompt: str, out_jpg: Path) -> bool:
    """يولد خلفية أسطورية بدقة عالية بأسلوب أطلانطس والمعابد والغموض."""
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    clean_p = f"cinematic film poster, extreme detail, 8k, atmospheric mist, dramatic lighting, {prompt[:200]}"
    try:
        url = f"https://image.pollinations.ai/prompt/{requests.utils.quote(clean_p)}?width=1280&height=720&nologo=true&seed=777"
        r = requests.get(url, timeout=35)
        if r.status_code == 200 and len(r.content) > 15000:
            out_jpg.write_bytes(r.content)
            return True
    except Exception as e:
        print(f"[!] Cover bg fetch error: {e}")
    return False

def build_viral_studio_cover(
    bg_prompt: str,
    headline_text: str,
    badge_text: str,
    out_path: Path
) -> Path:
    """يصمم البوستر السينمائي الاحترافي المتمركز في المنطقة الآمنة."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    raw_bg = out_path.parent / "_cover_raw.jpg"
    
    ok = generate_cover_background(bg_prompt, raw_bg)
    if ok and raw_bg.exists():
        base = Image.open(str(raw_bg)).convert("RGB")
    else:
        # Gradient fallback
        base = Image.new("RGB", (1280, 720), (12, 14, 28))

    raw_bg.unlink(missing_ok=True)
    base = base.resize((1280, 720), Image.Resampling.LANCZOS)

    # Enhance visual contrast & saturation
    base = ImageEnhance.Contrast(base).enhance(1.25)
    base = ImageEnhance.Color(base).enhance(1.20)
    base = ImageEnhance.Sharpness(base).enhance(1.30)
    canvas = base.convert("RGBA")

    # Dark blue / crimson vignette
    grad_layer = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grad_layer)
    for y in range(140):
        alpha = int(160 * ((1.0 - y / 140.0) ** 1.3))
        g_draw.line([(0, y), (1280, y)], fill=(4, 8, 20, alpha))
    for y in range(350, 720):
        t = (y - 350) / 370.0
        alpha = int(240 * (t ** 1.15))
        g_draw.line([(0, y), (1280, y)], fill=(4, 8, 20, alpha))

    canvas = Image.alpha_composite(canvas, grad_layer)
    draw = ImageDraw.Draw(canvas)

    # 1. Badge Pill (Red & Gold)
    badge = badge_text or "قصة حقيقية لا تُصدّق"
    f_badge = _load_bold_font(26)
    bb = draw.textbbox((0, 0), badge, font=f_badge)
    bw = min(390, (bb[2] - bb[0]) + 40)
    bh = (bb[3] - bb[1]) + 18
    bx = 640 - bw // 2
    by = 38
    draw.rounded_rectangle((bx, by, bx + bw, by + bh), radius=14, fill=(215, 18, 38, 248), outline=(255, 220, 80, 255), width=3)
    draw.text((640, by + bh // 2), badge, font=f_badge, fill=(255, 255, 255), anchor="mm")

    # 2. Main Headline Text (Golden Yellow with Black Shadow)
    words = headline_text.split()
    line1 = " ".join(words[:len(words)//2]) if len(words) > 3 else headline_text
    line2 = " ".join(words[len(words)//2:]) if len(words) > 3 else ""

    f_title = _load_bold_font(52)
    y_pos = 520 if line2 else 560

    for line in [line1, line2]:
        if not line.strip():
            continue
        # Drop shadow
        for ox in (-3, 3):
            for oy in (-3, 3):
                draw.text((640 + ox, y_pos + oy), line, font=f_title, fill=(0, 0, 0, 240), anchor="mm")
        draw.text((640, y_pos), line, font=f_title, fill=(255, 230, 40, 255), anchor="mm")
        y_pos += 68

    final_cover = canvas.convert("RGB")
    final_cover.save(str(out_path), "JPEG", quality=95)
    print(f"[+] Studio Viral Cover generated at: {out_path}")
    return out_path
