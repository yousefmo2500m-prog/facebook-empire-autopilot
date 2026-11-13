# -*- coding: utf-8 -*-
"""
مولد الهويات البصرية والأغلفة والبروفايل للقنوات العشر V1.0 (Channel Assets Generator)
ينشئ لكل قناة من القنوات العشر:
1) profile_avatar.jpg (800x800) كشعار وبروفايل أيقوني فائق الهيبة.
2) cover_banner.jpg (1280x720) كغلاف سينمائي عريض يحمل اسم القناة والشعار بأسلوب هوليوودي.
3) README.md خاص بالقناة يحتوي على: الاسم الرسمي، البايو (Bio)، الفئات، والهاشتاجات.
"""

import os
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from branding_manifest import CHANNELS_BRANDING

FONTS_DIR = Path(__file__).resolve().parent / "fonts"
FONT_AR = FONTS_DIR / "Cairo-Variable.ttf"
BRANDING_DIR = Path(__file__).resolve().parent / "branding"

def _load_bold_font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_AR), size)

def fetch_pollinations_image(prompt: str, w: int, h: int, out_p: Path, seed: int = 42) -> bool:
    out_p.parent.mkdir(parents=True, exist_ok=True)
    if out_p.exists() and out_p.stat().st_size > 20000:
        return True
    try:
        url = f"https://image.pollinations.ai/prompt/{requests.utils.quote(prompt)}?width={w}&height={h}&nologo=true&seed={seed}&model=flux"
        r = requests.get(url, timeout=45)
        if r.status_code == 200 and len(r.content) > 15000:
            out_p.write_bytes(r.content)
            return True
    except Exception as e:
        print(f"[!] Fetch error: {e}")
    return False

def build_channel_avatar(item: dict, base_dir: Path) -> Path:
    avatar_p = base_dir / "profile_avatar.jpg"
    fetch_pollinations_image(item["avatar_prompt"], 800, 800, avatar_p, seed=123)
    return avatar_p

def build_channel_cover(item: dict, base_dir: Path) -> Path:
    cover_p = base_dir / "cover_banner.jpg"
    raw_bg = base_dir / "_raw_cover_bg.jpg"
    
    ok = fetch_pollinations_image(item["cover_prompt"], 1280, 720, raw_bg, seed=456)
    if ok and raw_bg.exists():
        base = Image.open(str(raw_bg)).convert("RGB")
    else:
        base = Image.new("RGB", (1280, 720), (10, 12, 24))
    raw_bg.unlink(missing_ok=True)

    base = base.resize((1280, 720), Image.Resampling.LANCZOS)
    base = ImageEnhance.Contrast(base).enhance(1.22)
    base = ImageEnhance.Color(base).enhance(1.18)
    base = ImageEnhance.Sharpness(base).enhance(1.25)
    canvas = base.convert("RGBA")

    # Dark cinematic gradient on left/bottom
    grad = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grad)
    for y in range(320, 720):
        t = (y - 320) / 400.0
        alpha = int(235 * (t ** 1.15))
        g_draw.line([(0, y), (1280, y)], fill=(4, 6, 16, alpha))
    for y in range(120):
        alpha = int(140 * ((1.0 - y / 120.0) ** 1.3))
        g_draw.line([(0, y), (1280, y)], fill=(4, 6, 16, alpha))

    canvas = Image.alpha_composite(canvas, grad)
    draw = ImageDraw.Draw(canvas)

    # Channel Title (Centered or Bottom Centered)
    name = item["name"]
    tagline = item["tagline"]

    f_title = _load_bold_font(48)
    f_sub = _load_bold_font(22)

    # Title with black drop shadow
    y_title = 570
    for ox in (-3, 3):
        for oy in (-3, 3):
            draw.text((640 + ox, y_title + oy), name, font=f_title, fill=(0, 0, 0, 240), anchor="mm")
    draw.text((640, y_title), name, font=f_title, fill=(255, 225, 45, 255), anchor="mm")

    # Subtitle
    y_sub = 635
    for ox in (-2, 2):
        for oy in (-2, 2):
            draw.text((640 + ox, y_sub + oy), tagline, font=f_sub, fill=(0, 0, 0, 240), anchor="mm")
    draw.text((640, y_sub), tagline, font=f_sub, fill=(235, 240, 255, 245), anchor="mm")

    final_img = canvas.convert("RGB")
    final_img.save(str(cover_p), "JPEG", quality=95)
    return cover_p

def process_channel(item: dict) -> str:
    ch_dir = BRANDING_DIR / item["folder"]
    ch_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"[*] Processing {item['name']}...")
    build_channel_avatar(item, ch_dir)
    build_channel_cover(item, ch_dir)

    # Write Channel Guide
    guide = f"""# {item['name']} ({item['handle']})

- **اللغة:** {'العربية (مصر / الشرق الأوسط)' if item['lang'] == 'ar' else 'English (High-RPM Tier 1)'}
- **الوصف المختصر (Page Bio):**
  > {item['tagline']}

- **الفئة (Page Category):** منشئ محتوى فيديو (Video Creator) / خيال علمي وتاريخ (Sci-Fi & History)
- **ملفات الهوية البصرية الجاهزة للرفع:**
  1. `profile_avatar.jpg`: الصورة الشخصية (800x800).
  2. `cover_banner.jpg`: غلاف الصفحة السينمائي (1280x720).
"""
    (ch_dir / "معلومات_الصفحة.md").write_text(guide, encoding="utf-8")
    return item["name"]

if __name__ == "__main__":
    print(f"🚀 Generating Visual Assets for all {len(CHANNELS_BRANDING)} Channels...")
    with ThreadPoolExecutor(max_workers=3) as ex:
        futures = [ex.submit(process_channel, item) for item in CHANNELS_BRANDING]
        for f in as_completed(futures):
            res = f.result()
            print(f"[✓] Finished: {res}")
    print("\n🎉 All 10 Channels Assets Ready in: /home/user/facebook-empire-autopilot/branding/")
