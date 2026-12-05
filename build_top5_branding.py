# -*- coding: utf-8 -*-
"""
صانع الهوية البصرية الرسمية لأول 5 قنوات (أسماء من كلمتين + غلاف مخصص + بروفايل مخصص)
"""

import os
import requests
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

FONTS_DIR = Path(__file__).resolve().parent / "fonts"
FONT_AR = FONTS_DIR / "Cairo-Variable.ttf"
BRANDING_DIR = Path(__file__).resolve().parent / "branding"

PIXABAY_KEY = os.environ.get("PIXABAY_API_KEY", "")

TOP_5_CHANNELS = [
    {
        "id": "ch1_shifrat_alkawn",
        "folder": "01_شفرة_الكون",
        "name": "شفرة الكون",
        "tagline": "أسرار ما وراء النجوم والفيزياء المحرمة",
        "bio": "رحلة في أعماق الخيال العلمي، بوابات الزمان، وشفرات الكون المجهولة.",
        "avatar_query": "cosmic portal stargate glowing nebula",
        "cover_query": "deep space stargate galaxy black hole nebula"
    },
    {
        "id": "ch2_al_bawaba_al_moharama",
        "folder": "02_البوابة_المحرمة",
        "name": "البوابة المحرمة",
        "tagline": "حضارات ما قبل الطوفان والآثار المفقودة",
        "bio": "كشف الأسرار التي حذفتها كتب التاريخ.. ما قبل الطوفان وأعظم ألغاز الأرض.",
        "avatar_query": "ancient glowing monolith stone relic hieroglyph",
        "cover_query": "ancient forbidden temple ruins glowing gate dramatic"
    },
    {
        "id": "ch3_merath_al_zelal",
        "folder": "03_ميراث_الظلال",
        "name": "ميراث الظلال",
        "tagline": "أساطير العوالم الموازية والرعب الكوني",
        "bio": "أساطير ملحمية ورعب كوني يأخذك إلى عوالم موازية لم تطأها قدم بشر.",
        "avatar_query": "dark fantasy hooded figure glowing eyes cosmos",
        "cover_query": "epic dark fantasy castle parallel dimension lightning"
    },
    {
        "id": "ch4_atlantis_al_akheera",
        "folder": "04_أطلانطس_الأخيرة",
        "name": "أطلانطس الأخيرة",
        "tagline": "أسرار القارة الغارقة والتكنولوجيا القديمة",
        "bio": "توثيق حضارة أطلانطس الغارقة، المدن البلورية تحت المحيط، والعلوم المفقودة.",
        "avatar_query": "underwater glowing crystal artifact ocean temple",
        "cover_query": "underwater sunken city ruins atlantis glowing bioluminescent"
    },
    {
        "id": "ch5_al_arsheef_al_maghool",
        "folder": "05_الأرشيف_المجهول",
        "name": "الأرشيف المجهول",
        "tagline": "ملفات سرية وتحقيقات خارج نطاق العقل",
        "bio": "ملفات سرية، ظواهر غامضة، وحقائق لا يجرؤ أحد على الحديث عنها.",
        "avatar_query": "classified top secret glowing eye mystery puzzle",
        "cover_query": "dark secret laboratory classified archives monolith glowing"
    }
]

def fetch_pixabay_image(query: str, out_p: Path) -> bool:
    try:
        url = f"https://pixabay.com/api/?key={PIXABAY_KEY}&q={requests.utils.quote(query)}&image_type=illustration&per_page=5"
        r = requests.get(url, timeout=15)
        if r.status_code == 200:
            hits = r.json().get("hits", [])
            if hits:
                img_url = hits[0].get("largeImageURL") or hits[0].get("webformatURL")
                img_data = requests.get(img_url, timeout=25).content
                out_p.write_bytes(img_data)
                return True
    except Exception as e:
        print(f"[!] Fetch failed for {query}: {e}")
    return False

def make_avatar(src_img: Path, out_avatar: Path) -> Path:
    im = Image.open(src_img).convert("RGB")
    # Center crop square
    w, h = im.size
    min_dim = min(w, h)
    left = (w - min_dim) // 2
    top = (h - min_dim) // 2
    im = im.crop((left, top, left + min_dim, top + min_dim))
    im = im.resize((800, 800), Image.Resampling.LANCZOS)
    im = ImageEnhance.Contrast(im).enhance(1.25)
    im = ImageEnhance.Color(im).enhance(1.20)
    im.save(str(out_avatar), "JPEG", quality=95)
    return out_avatar

def make_cover(src_img: Path, title: str, tagline: str, out_cover: Path) -> Path:
    im = Image.open(src_img).convert("RGB")
    im = im.resize((1280, 720), Image.Resampling.LANCZOS)
    im = ImageEnhance.Contrast(im).enhance(1.22)
    im = ImageEnhance.Color(im).enhance(1.18)
    canvas = im.convert("RGBA")

    # Dark gradient at bottom
    grad = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grad)
    for y in range(340, 720):
        t = (y - 340) / 380.0
        alpha = int(235 * (t ** 1.15))
        g_draw.line([(0, y), (1280, y)], fill=(4, 8, 20, alpha))
    for y in range(130):
        alpha = int(140 * ((1.0 - y / 130.0) ** 1.3))
        g_draw.line([(0, y), (1280, y)], fill=(4, 8, 20, alpha))

    canvas = Image.alpha_composite(canvas, grad)
    draw = ImageDraw.Draw(canvas)

    f_title = ImageFont.truetype(str(FONT_AR), 54)
    f_sub = ImageFont.truetype(str(FONT_AR), 24)

    y_title = 560
    for ox in (-3, 3):
        for oy in (-3, 3):
            draw.text((640 + ox, y_title + oy), title, font=f_title, fill=(0, 0, 0, 240), anchor="mm")
    draw.text((640, y_title), title, font=f_title, fill=(255, 225, 45, 255), anchor="mm")

    y_sub = 635
    for ox in (-2, 2):
        for oy in (-2, 2):
            draw.text((640 + ox, y_sub + oy), tagline, font=f_sub, fill=(0, 0, 0, 240), anchor="mm")
    draw.text((640, y_sub), tagline, font=f_sub, fill=(235, 240, 255, 240), anchor="mm")

    final = canvas.convert("RGB")
    final.save(str(out_cover), "JPEG", quality=95)
    return out_cover

def run_all():
    for item in TOP_5_CHANNELS:
        folder = BRANDING_DIR / item["folder"]
        folder.mkdir(parents=True, exist_ok=True)
        print(f"\n🎨 Creating assets for: {item['name']}...")

        # 1. Avatar
        raw_av = folder / "_raw_av.jpg"
        fetch_pixabay_image(item["avatar_query"], raw_av)
        if raw_av.exists():
            make_avatar(raw_av, folder / "profile_avatar.jpg")
            raw_av.unlink(missing_ok=True)
            print(f"  ✓ Avatar created (800x800)")

        # 2. Cover
        raw_cov = folder / "_raw_cov.jpg"
        fetch_pixabay_image(item["cover_query"], raw_cov)
        if raw_cov.exists():
            make_cover(raw_cov, item["name"], item["tagline"], folder / "cover_banner.jpg")
            raw_cov.unlink(missing_ok=True)
            print(f"  ✓ Cover created (1280x720)")

        # 3. Channel Info Guide
        md = f"""# {item['name']}

- **نوع القناة:** خيال علمي • أسرار كبرى • ألغاز مجهولة
- **الوصف المعتمد (Page Bio):**
  > {item['bio']}

- **الفئة (Category):** منشئ محتوى فيديو (Video Creator)
- **ملفات الهوية البصرية الجاهزة للرفع فوراً:**
  1. `profile_avatar.jpg`: الصورة الشخصية (800x800).
  2. `cover_banner.jpg`: غلاف الصفحة السينمائي (1280x720).
"""
        (folder / "معلومات_الصفحة.md").write_text(md, encoding="utf-8")

if __name__ == "__main__":
    run_all()
    print("\n🎉 TOP 5 CHANNELS FULLY BRANDED!")
