# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw, ImageEnhance, ImageFont
from pathlib import Path

FONTS_DIR = Path(__file__).resolve().parent / "fonts"
FONT_BOLD = FONTS_DIR / "Cairo-Variable.ttf" # Variable font handles English capitals cleanly with high weight
BRANDING_DIR = Path(__file__).resolve().parent / "branding"

ENGLISH_COVERS = [
    {
        "folder": "06_Mythic_Vault",
        "title": "MYTHIC VAULT",
        "sub": "Ancient Gods • Legendary Sagas • Forgotten Lore",
        "color": (255, 215, 60, 255) # Mythic Gold
    },
    {
        "folder": "07_Between_Worlds",
        "title": "BETWEEN WORLDS",
        "sub": "Parallel Dimensions • Cosmic Horror • Unseen Realms",
        "color": (225, 170, 255, 255) # Ethereal Violet
    },
    {
        "folder": "08_Lost_Epochs",
        "title": "LOST EPOCHS",
        "sub": "Ancient Civilizations • Journey Into The Past • Earth Chronicles",
        "color": (255, 205, 80, 255) # Amber Gold
    },
    {
        "folder": "09_Classified_Files",
        "title": "CLASSIFIED FILES",
        "sub": "Declassified Secrets • Global Conspiracies • Unexplained Phenomena",
        "color": (255, 85, 75, 255) # Classified Crimson
    },
    {
        "folder": "10_Cosmic_Code",
        "title": "COSMIC CODE",
        "sub": "Deep Space Sci-Fi • Wormholes & Quantum Anomalies • Alien Tech",
        "color": (80, 230, 255, 255) # Cyan Sci-Fi
    }
]

for item in ENGLISH_COVERS:
    cov_p = BRANDING_DIR / item["folder"] / "cover_banner.jpg"
    if not cov_p.exists():
        continue
    
    base = Image.open(str(cov_p)).convert("RGBA")
    base = base.resize((1280, 720), Image.Resampling.LANCZOS)
    
    base_rgb = base.convert("RGB")
    base_rgb = ImageEnhance.Contrast(base_rgb).enhance(1.15)
    base_rgb = ImageEnhance.Color(base_rgb).enhance(1.12)
    base = base_rgb.convert("RGBA")

    # Dark atmospheric bottom vignette
    grad = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grad)
    for y in range(360, 720):
        t = (y - 360) / 360.0
        alpha = int(235 * (t ** 1.25))
        g_draw.line([(0, y), (1280, y)], fill=(4, 6, 16, alpha))
    for y in range(120):
        alpha = int(130 * ((1.0 - y / 120.0) ** 1.3))
        g_draw.line([(0, y), (1280, y)], fill=(4, 6, 16, alpha))

    canvas = Image.alpha_composite(base, grad)
    draw = ImageDraw.Draw(canvas)

    f_title = ImageFont.truetype(str(FONT_BOLD), 56)
    f_sub = ImageFont.truetype(str(FONT_BOLD), 22)

    # Title with black drop shadow
    y_title = 565
    for ox in (-3, 3):
        for oy in (-3, 3):
            draw.text((640 + ox, y_title + oy), item["title"], font=f_title, fill=(0, 0, 0, 240), anchor="mm")
    draw.text((640, y_title), item["title"], font=f_title, fill=item["color"], anchor="mm")

    # Subtitle
    y_sub = 635
    for ox in (-2, 2):
        for oy in (-2, 2):
            draw.text((640 + ox, y_sub + oy), item["sub"], font=f_sub, fill=(0, 0, 0, 240), anchor="mm")
    draw.text((640, y_sub), item["sub"], font=f_sub, fill=(230, 240, 255, 245), anchor="mm")

    final = canvas.convert("RGB")
    final.save(str(cov_p), "JPEG", quality=95)
    print(f"✓ English typography added to: {item['folder']}")

print("All English covers completed!")
