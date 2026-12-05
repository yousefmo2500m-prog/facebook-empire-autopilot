# -*- coding: utf-8 -*-
"""
مولد الهويات الرسمية والشعارات والأغلفة للقنوات العشر V2.0
- ينشئ لكل قناة من القنوات العشر:
  1) profile_avatar.jpg (800x800) شعار أيقوني فخم.
  2) cover_banner.jpg (1280x720) غلاف سينمائي عريض مع خط كايرو بولد.
  3) معلومات_القناة.md (الاسم، البايو، التاجز، كود الموديل المستنسخ).
"""

import os
import requests
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFont
from branding_manifest import MASTER_EMPIRE_CHANNELS

FONTS_DIR = Path(__file__).resolve().parent / "fonts"
FONT_AR = FONTS_DIR / "Cairo-Variable.ttf"
BRANDING_DIR = Path(__file__).resolve().parent / "branding"
BRANDING_DIR.mkdir(parents=True, exist_ok=True)

CHANNELS_VISUAL_SPECS = {
    "fb_ch1_mythic_lore": {
        "avatar_prompt": "Cinematic golden pharaoh mask with glowing amber eyes and anubis silhouette, dark dramatic lighting, 8k, icon logo",
        "cover_prompt": "Epic ancient Egyptian temple at night, towering stone statues of horus, glowing golden hieroglyphs, desert sandstorm, cinematic 8k"
    },
    "fb_ch2_between_worlds": {
        "avatar_prompt": "Glowing cosmic dimensional portal opening between two worlds, surreal fantasy silhouette, 8k, icon logo",
        "cover_prompt": "A dimensional rift in a misty ancient desert, mysterious supernatural portal connecting reality and parallel dimension, cinematic lighting"
    },
    "fb_ch3_lost_epochs": {
        "avatar_prompt": "Ancient library of alexandria scroll and golden armillary sphere, historical relic, cinematic 8k, icon logo",
        "cover_prompt": "The Great Library of Alexandria in its ancient glory, massive marble pillars, parchment scrolls, dramatic sunset light rays, photorealistic"
    },
    "fb_ch4_classified_files": {
        "avatar_prompt": "Top secret red stamp on a dark leather dossier file, magnifying glass, noir detective aesthetic, 8k, icon logo",
        "cover_prompt": "A dimly lit detective investigation room at midnight, corkboard with classified documents, vintage desk lamp, volumetric shadows, cinematic"
    },
    "fb_ch5_cosmic_code": {
        "avatar_prompt": "Glowing supermassive black hole with accretion disk and quantum circuit lines, deep cosmic space, 8k, icon logo",
        "cover_prompt": "Majestic interstellar cosmic void, glowing event horizon of a black hole, wormhole warping spacetime, vibrant nebula, 8k wallpaper"
    },
    "fb_ch6_mythic_vault_en": {
        "avatar_prompt": "Golden mythical griffin and ancient runic emblem, dark epic fantasy, 8k icon logo",
        "cover_prompt": "Ancient mythical citadel above clouds, towering stone monoliths, dramatic storm lightning, epic cinematic concept art, 8k"
    },
    "fb_ch7_between_worlds_en": {
        "avatar_prompt": "Shattered mirror reflecting alternate realities, neon cyan and magenta glow, surreal portal, 8k icon logo",
        "cover_prompt": "Surreal landscape where two parallel universes collide, futuristic cityscape blending with mystical ancient ruins, volumetric fog, 8k"
    },
    "fb_ch8_lost_epochs_en": {
        "avatar_prompt": "Megalithic stone sundial and golden compass over ancient map, historical archaeology icon, 8k",
        "cover_prompt": "Epic panorama of lost ancient civilizations, monolithic pyramids emerging from dense jungle twilight, cinematic lighting, 8k"
    },
    "fb_ch9_classified_files_en": {
        "avatar_prompt": "Redacted classified file badge with glowing golden seal, dark noir thriller aesthetic, 8k icon logo",
        "cover_prompt": "Underground covert intelligence bunker, glowing surveillance monitors, classified archive shelves, moody cinematic lighting, 8k"
    },
    "fb_ch10_cosmic_code_en": {
        "avatar_prompt": "Quantum singularity sphere pulsing with deep blue and violet starlight, deep tech cosmic icon, 8k",
        "cover_prompt": "Deep space observatory viewing a colossal spiral galaxy, glowing relativistic jets, futuristic interstellar voyage, 8k"
    }
}

def _load_font(size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(str(FONT_AR), size)
    except Exception:
        return ImageFont.load_default()

def fetch_image(prompt: str, w: int, h: int, out_p: Path, seed: int = 101) -> bool:
    out_p.parent.mkdir(parents=True, exist_ok=True)
    if out_p.exists() and out_p.stat().st_size > 10000:
        return True
    try:
        url = f"https://image.pollinations.ai/prompt/{requests.utils.quote(prompt)}?width={w}&height={h}&nologo=true&seed={seed}&model=flux"
        r = requests.get(url, timeout=40)
        if r.status_code == 200 and len(r.content) > 10000:
            out_p.write_bytes(r.content)
            return True
    except Exception as e:
        print(f"[!] Image fetch error: {e}")
    return False

def render_channel_branding(ch: dict):
    ch_id = ch["id"]
    folder = ch["folder"]
    ch_dir = BRANDING_DIR / folder
    ch_dir.mkdir(parents=True, exist_ok=True)
    specs = CHANNELS_VISUAL_SPECS.get(ch_id, {})

    avatar_path = ch_dir / "profile_avatar.jpg"
    cover_path = ch_dir / "cover_banner.jpg"

    print(f"[*] Rendering branding for: {ch['name']} ({ch_id})...")

    # 1. Profile Avatar (800x800)
    av_prompt = specs.get("avatar_prompt", f"Cinematic icon logo for {ch['name']}, 8k, dark dramatic lighting")
    fetch_image(av_prompt, 800, 800, avatar_path, seed=202)

    # 2. Cover Banner (1280x720)
    cov_prompt = specs.get("cover_prompt", f"Cinematic wide background wallpaper for {ch['name']}, 8k, moody lighting")
    raw_bg = ch_dir / "_temp_bg.jpg"
    ok = fetch_image(cov_prompt, 1280, 720, raw_bg, seed=303)
    
    if ok and raw_bg.exists():
        base = Image.open(str(raw_bg)).convert("RGB")
    else:
        base = Image.new("RGB", (1280, 720), (12, 16, 28))
    raw_bg.unlink(missing_ok=True)

    base = base.resize((1280, 720), Image.Resampling.LANCZOS)
    base = ImageEnhance.Contrast(base).enhance(1.15)
    base = ImageEnhance.Color(base).enhance(1.12)
    canvas = base.convert("RGBA")

    # Dark gradient overlay for text readability
    grad = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grad)
    for y in range(350, 720):
        t = (y - 350) / 370.0
        alpha = int(225 * (t ** 1.2))
        g_draw.line([(0, y), (1280, y)], fill=(6, 10, 20, alpha))
    for y in range(100):
        alpha = int(120 * ((1.0 - y / 100.0) ** 1.2))
        g_draw.line([(0, y), (1280, y)], fill=(6, 10, 20, alpha))

    canvas = Image.alpha_composite(canvas, grad)
    draw = ImageDraw.Draw(canvas)

    f_title = _load_font(46)
    f_sub = _load_font(20)

    # Draw Title with Shadow
    y_title = 575
    title_text = ch["name"]
    tagline_text = ch["tagline"]

    for ox in (-2, 2):
        for oy in (-2, 2):
            draw.text((640 + ox, y_title + oy), title_text, font=f_title, fill=(0, 0, 0, 240), anchor="mm")
    draw.text((640, y_title), title_text, font=f_title, fill=(255, 220, 60, 255), anchor="mm")

    y_sub = 635
    for ox in (-1, 1):
        for oy in (-1, 1):
            draw.text((640 + ox, y_sub + oy), tagline_text, font=f_sub, fill=(0, 0, 0, 240), anchor="mm")
    draw.text((640, y_sub), tagline_text, font=f_sub, fill=(230, 235, 245, 240), anchor="mm")

    final_cover = canvas.convert("RGB")
    final_cover.save(str(cover_path), "JPEG", quality=85, optimize=True)

    # 3. Channel Guide
    guide_txt = f"""# بطاقة الهوية الرسمية: {ch['name']}

- **معرف القناة الداخلي:** `{ch_id}`
- **اللغة:** `{'العربية (مصر والشرق الأوسط)' if ch['lang'] == 'ar' else 'English (Tier 1 Global)'}`
- **التخصص والنيش:** {ch['theme']}
- **الوصف المعتمد (Bio):**
  > {ch['bio']}
- **الشعار التعريفي (Tagline):**
  > {ch['tagline']}
- **ملفات التصميم الجاهزة:**
  * `profile_avatar.jpg`: بروفايل أيقوني فخم بدقة 800×800.
  * `cover_banner.jpg`: بانر سينمائي عريض بدقة 1280×720.
"""
    (ch_dir / "معلومات_القناة.md").write_text(guide_txt, encoding="utf-8")
    print(f"[✓] {ch['name']} branding completed!")

if __name__ == "__main__":
    print(f"🚀 Generating Branding Assets for all {len(MASTER_EMPIRE_CHANNELS)} channels...")
    for item in MASTER_EMPIRE_CHANNELS:
        render_channel_branding(item)
    print("\n🎉 ALL 10 CHANNELS BRANDING GENERATED AND SAVED!")
