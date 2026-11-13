# -*- coding: utf-8 -*-
"""
إضافة التايبوغرافي السينمائي الاحترافي لأغلفة القنوات الخمس الأولى
مع حماية مناطق الأمان (Safe Zones) للفيسبوك
"""

from PIL import Image, ImageDraw, ImageEnhance, ImageFont
from pathlib import Path

FONTS_DIR = Path(__file__).resolve().parent / "fonts"
FONT_AR = FONTS_DIR / "Cairo-Variable.ttf"
BRANDING_DIR = Path(__file__).resolve().parent / "branding"

COVERS_DATA = [
    {
        "folder": "01_بوابة_النجوم",
        "title": "بـوابـة الـنـجـوم",
        "sub": "أسرار الحضارات القديمة • بوابات الأبعاد • علوم الفراعنة المفقودة",
        "color": (255, 220, 50, 255) # Gold
    },
    {
        "folder": "02_ميراث_الظلال",
        "title": "مـيـراث الـظـلال",
        "sub": "أساطير العوالم الموازية • الرعب الكوني • أبعاد ما وراء الإدراك",
        "color": (220, 160, 255, 255) # Amethyst Violet
    },
    {
        "folder": "03_التاريخ_المحرم",
        "title": "الـتـاريـخ الـمـحـرم",
        "sub": "حضارات ما قبل الطوفان • أطلانطس الغارقة • المخطوطات المحذوفة",
        "color": (255, 215, 60, 255) # Ancient Gold
    },
    {
        "folder": "04_الملف_المجهول",
        "title": "الـمـلـف الـمـجـهـول",
        "sub": "وثائق سرية • ظواهر غامضة • تحقيقات خارج نطاق العقل",
        "color": (255, 95, 80, 255) # Crimson Red / Amber
    },
    {
        "folder": "05_شفرة_الكون",
        "title": "شـفـرة الـكـون",
        "sub": "فيزياء الثقوب الدودية • كائنات الأبعاد العليا • أسرار الفضاء السحيق",
        "color": (80, 225, 255, 255) # Cyan Cosmic
    }
]

for item in COVERS_DATA:
    cov_p = BRANDING_DIR / item["folder"] / "cover_banner.jpg"
    if not cov_p.exists():
        print(f"Missing {cov_p}")
        continue
    
    base = Image.open(str(cov_p)).convert("RGBA")
    base = base.resize((1280, 720), Image.Resampling.LANCZOS)
    
    # Cinematic contrast & sharpness boost
    base_rgb = base.convert("RGB")
    base_rgb = ImageEnhance.Contrast(base_rgb).enhance(1.15)
    base_rgb = ImageEnhance.Color(base_rgb).enhance(1.12)
    base = base_rgb.convert("RGBA")

    # Dark atmospheric gradient for bottom 45% (where text sits)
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

    f_title = ImageFont.truetype(str(FONT_AR), 52)
    f_sub = ImageFont.truetype(str(FONT_AR), 23)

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
    print(f"✓ Typography added to: {item['folder']}")

print("All 5 covers completed!")
