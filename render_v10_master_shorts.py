#!/usr/bin/env python3
"""
V10.1 Master Cinema Renderer for all 7 Arabic Channels
======================================================
- Concatenates 100% I2V HD clips (10 scenes per Short, 0% static images)
- Scene-locked Foley SFX triggered at exact scene start_sec + subtle -19dB cinema drone
- Word-by-Word RTL Cairo Black Karaoke Subtitles locked to each scene's exact audio_duration
- Outputs final 1080x1920 @ 30fps MP4s to /home/user/pilot_shorts_7_arabic_channels/
"""
import os
import re
import sys
import json
import math
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageEnhance


def _has_arabic(text: str) -> bool:
    """يكشف العربية بما فيها أشكال العرض المشكّلة (U+FE70–U+FEFF).

    كان الفحص القديم `\u0600 <= c <= \u06FF` يفشل بعد `arabic_reshaper` (النص يتحول
    إلى presentation forms) فتُرسم الجُمل العربية من اليسار لليمين → ترتيب كلمات مقلوب.
    """
    for c in str(text):
        o = ord(c)
        if 0x0600 <= o <= 0x06FF or 0xFB50 <= o <= 0xFDFF or 0xFE70 <= o <= 0xFEFF:
            return True
    return False

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
except Exception:
    arabic_reshaper = None
    get_display = None

BASE_DIR = Path(__file__).resolve().parent
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
MANIFEST_PATH = "/var/tmp/v10_work/v10_channels_timed_manifest.json"
OUT_DIR = "/home/user/pilot_shorts_7_arabic_channels"
SFX_VAULT = str(BASE_DIR / "sound_fx_vault")
PRO_SFX = str(BASE_DIR / "sound_fx_vault" / "pro_sfx")

FONT_PATHS = [
    str(BASE_DIR / "fonts" / "Cairo-Black.ttf"),
    str(BASE_DIR / "fonts" / "Cairo-Bold.ttf"),
    "/home/user/facebook-empire-autopilot/fonts/Cairo-Black.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]

CHANNEL_ACCENT_COLORS = {
    "ch1_serdab_alasateer": (255, 210, 60, 255),     # Ancient Gold
    "ch2_bayn_alawalim": (255, 95, 70, 255),         # Dramatic Amber-Red
    "ch3_zakirat_alard": (255, 200, 80, 255),        # Bronze-Gold
    "ch4_malafat_serriya": (255, 75, 75, 255),       # Classified Crimson
    "ch5_shifrat_alkawn": (0, 240, 255, 255),        # Cosmic Cyan
    "ch6_daftar_rawi": (255, 215, 0, 255),           # Hakawati Gold
    "ch7_aldalil_alakhir": (255, 195, 50, 255),      # Forensic Amber
    "ch8_mythic_vault_en": (255, 210, 60, 255),
    "ch9_between_worlds_en": (255, 95, 70, 255),
    "ch10_lost_epochs_en": (255, 200, 80, 255),
    "ch11_classified_files_en": (255, 75, 75, 255),
    "ch12_cosmic_code_en": (0, 240, 255, 255),
    "ch13_storytellers_ledger_en": (255, 215, 0, 255),
    "ch14_the_final_clue_en": (255, 195, 50, 255),
}


def get_font(size: int) -> ImageFont.FreeTypeFont:
    for fp in FONT_PATHS:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def shape_ar(text: str) -> str:
    if not text:
        return ""
    # Strip emojis (Cairo-Black.ttf does not contain color emoji glyphs)
    # and pass raw Unicode directly to Pillow's native HarfBuzz/Raqm shaper!
    cleaned = re.sub(r"[^\w\s\u0600-\u06FF•:\-\!\؟\?\.\،\"\'0-9a-zA-Z%]", "", text).strip()
    return re.sub(r"\s+", " ", cleaned)


def probe_duration(path: str) -> float:
    res = subprocess.run([FFMPEG, "-i", path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", res.stderr)
    if m:
        return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    return 0.0


def resolve_sfx_file(tag: str) -> str:
    candidates = [
        f"{PRO_SFX}/{tag}.mp3",
        f"{SFX_VAULT}/{tag}.wav",
        f"{SFX_VAULT}/{tag}.mp3",
    ]
    if tag == "wind_storm":
        candidates.append(f"{SFX_VAULT}/desert_wind.wav")
    if tag == "door_creak":
        candidates.append(f"{SFX_VAULT}/door_creak.wav")
    for c in candidates:
        if os.path.exists(c):
            return c
    return f"{PRO_SFX}/ancient_reverb.mp3"


def build_karaoke_png(
    words: list,
    active_idx: int,
    badge_text: str,
    accent_rgba: tuple,
    out_png: str,
    speaker_label: str = "",
):
    img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 1. Top-Right Glassmorphic Channel Badge
    badge_font = get_font(30)
    shaped_badge = shape_ar(badge_text)
    bb = draw.textbbox((0, 0), shaped_badge, font=badge_font)
    bw = bb[2] - bb[0]
    bh = bb[3] - bb[1]
    bx2 = 1030
    bx1 = bx2 - bw - 44
    by1 = 72
    by2 = by1 + bh + 28
    draw.rounded_rectangle([bx1, by1, bx2, by2], radius=22, fill=(10, 12, 18, 185), outline=accent_rgba, width=2)
    draw.text((bx1 + 22, by1 + 10), shaped_badge, font=badge_font, fill=(255, 255, 255, 255))

    # 2. Optional Speaker Pill for Multi-Actor CH2
    if speaker_label:
        spk_font = get_font(28)
        shaped_spk = shape_ar(speaker_label)
        sb = draw.textbbox((0, 0), shaped_spk, font=spk_font)
        sw = sb[2] - sb[0]
        sh = sb[3] - sb[1]
        sx1 = (1080 - sw - 40) // 2
        sx2 = sx1 + sw + 40
        sy1 = 1325
        sy2 = sy1 + sh + 20
        draw.rounded_rectangle([sx1, sy1, sx2, sy2], radius=16, fill=(20, 15, 25, 210), outline=accent_rgba, width=2)
        draw.text((sx1 + 20, sy1 + 7), shaped_spk, font=spk_font, fill=accent_rgba)

    # 3. Karaoke Word-by-Word RTL Subtitle Box at y=1410
    clean_words = [str(w).strip() for w in words if str(w).strip() and str(w).strip(".… ") != ""]
    if not clean_words:
        img.save(out_png, "PNG")
        return
    words = clean_words
    shaped_words = [shape_ar(w) for w in words]
    space_w = 20
    pad_x, pad_y = 38, 24
    # تصغير تلقائي: كان السطر الطويل يفيض خارج الصندوق ويُقطع عند حدود الشاشة
    sub_font = get_font(54)
    for _size in (54, 48, 44, 40, 36, 32):
        sub_font = get_font(_size)
        word_metrics = []
        for sw in shaped_words:
            wb = draw.textbbox((0, 0), sw, font=sub_font, stroke_width=5)
            word_metrics.append((sw, wb[2] - wb[0], wb[3] - wb[1]))
        total_w = sum(m[1] for m in word_metrics) + space_w * max(0, len(word_metrics) - 1)
        if total_w + pad_x * 2 <= 1000:
            break
    max_h = max((m[2] for m in word_metrics), default=64)

    box_w = min(1000, total_w + pad_x * 2)
    box_h = max_h + pad_y * 2
    box_x1 = (1080 - box_w) // 2
    box_y1 = 1410
    box_x2 = box_x1 + box_w
    box_y2 = box_y1 + box_h

    draw.rounded_rectangle(
        [box_x1, box_y1, box_x2, box_y2],
        radius=28,
        fill=(8, 10, 16, 195),
        outline=(255, 255, 255, 55),
        width=2,
    )

    is_rtl = _has_arabic(" ".join(shaped_words))
    text_y = box_y1 + pad_y - 6
    if is_rtl:
        # Draw words right-to-left (word 0 on the right, last word on the left)
        cur_right = (1080 + total_w) // 2
        for w_idx, (sw, ww, wh) in enumerate(word_metrics):
            wx = cur_right - ww
            is_active = w_idx == active_idx
            fill_col = accent_rgba if is_active else (255, 255, 255, 255)
            if is_active:
                draw.rounded_rectangle(
                    [wx - 10, box_y1 + 10, wx + ww + 10, box_y2 - 10],
                    radius=14,
                    fill=(accent_rgba[0], accent_rgba[1], accent_rgba[2], 48),
                )
            draw.text(
                (wx, text_y),
                sw,
                font=sub_font,
                fill=fill_col,
                stroke_width=5,
                stroke_fill=(0, 0, 0, 255),
            )
            cur_right = wx - space_w
    else:
        # Draw words left-to-right for English channels
        cur_left = (1080 - total_w) // 2
        for w_idx, (sw, ww, wh) in enumerate(word_metrics):
            wx = cur_left
            is_active = w_idx == active_idx
            fill_col = accent_rgba if is_active else (255, 255, 255, 255)
            if is_active:
                draw.rounded_rectangle(
                    [wx - 10, box_y1 + 10, wx + ww + 10, box_y2 - 10],
                    radius=14,
                    fill=(accent_rgba[0], accent_rgba[1], accent_rgba[2], 48),
                )
            draw.text(
                (wx, text_y),
                sw,
                font=sub_font,
                fill=fill_col,
                stroke_width=5,
                stroke_fill=(0, 0, 0, 255),
            )
            cur_left = wx + ww + space_w

    img.save(out_png, "PNG")


def build_end_screen_overlay_png(
    badge_text: str,
    accent_rgba: tuple,
    out_png: str,
    is_vertical: bool = True,
    is_ar: bool = True,
):
    """
    بناء بطاقة شاشة النهاية التفاعلية السينمائية (End Screen Card)
    تظهر في آخر 3.6 ثانية من كل فيديو (شورتس أو وثائقي طويل) لتحقيق شرط شاشة النهاية الدستوري 100%.
    """
    res_w = 1080 if is_vertical else 1920
    res_h = 1920 if is_vertical else 1080
    img = Image.new("RGBA", (res_w, res_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    title_font = get_font(42 if is_vertical else 40)
    btn_font = get_font(29 if is_vertical else 30)
    sub_font = get_font(26 if is_vertical else 26)

    card_w = 1004 if is_vertical else 1280
    card_h = 560 if is_vertical else 480
    cx1 = (res_w - card_w) // 2
    cy1 = 440 if is_vertical else 180
    cx2 = cx1 + card_w
    cy2 = cy1 + card_h

    # Outer Glassmorphic Cinema Card
    draw.rounded_rectangle(
        [cx1, cy1, cx2, cy2],
        radius=36,
        fill=(6, 9, 18, 232),
        outline=accent_rgba,
        width=4,
    )

    clean_ch = shape_ar(badge_text) or ("الدليل الأخير" if is_ar else "MYSTERY VAULT")
    if is_ar:
        hdr_txt = f"شاشة النهاية • {clean_ch}"
        cta_btn_txt = "اضغط لايك لدعم القصة • اشترك بالقناة وفعل الجرس"
        sched_txt = "موعدنا يومياً الساعة 8:00 مساءً بتوقيت القاهرة مع سر جديد!"
        q_txt = "سؤال الحلقة: لو كنت مكانه.. هتفتح الباب ولا تنسحب؟"
        next_txt = "شاهد القصة التالية على القناة الآن"
    else:
        hdr_txt = f"END SCREEN • {clean_ch}"
        cta_btn_txt = "HIT LIKE TO SUPPORT • SUBSCRIBE & TURN ON NOTIFICATIONS"
        sched_txt = "New Exclusive Mystery Every Night at 8:00 PM!"
        q_txt = "QUESTION: Would you open that door or walk away?"
        next_txt = "WATCH NEXT EPISODE ON CHANNEL NOW"

    # 1. Header
    hb = draw.textbbox((0, 0), hdr_txt, font=title_font)
    hw = hb[2] - hb[0]
    draw.text(((res_w - hw) // 2, cy1 + 34), hdr_txt, font=title_font, fill=accent_rgba, stroke_width=3, stroke_fill=(0, 0, 0, 255))

    # 2. Primary CTA Button (Crimson/Gold Pill)
    bx1, by1, bx2, by2 = cx1 + 36, cy1 + 128, cx2 - 36, cy1 + 216
    draw.rounded_rectangle([bx1, by1, bx2, by2], radius=24, fill=(185, 20, 35, 240), outline=(255, 255, 255, 190), width=3)
    cb = draw.textbbox((0, 0), cta_btn_txt, font=btn_font)
    cw = cb[2] - cb[0]
    draw.text(((res_w - cw) // 2, by1 + 24), cta_btn_txt, font=btn_font, fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))

    # 3. Daily Schedule Line
    sb = draw.textbbox((0, 0), sched_txt, font=sub_font)
    sw = sb[2] - sb[0]
    draw.text(((res_w - sw) // 2, cy1 + 248), sched_txt, font=sub_font, fill=(255, 225, 110, 255))

    # 4. Debate Question Box
    qx1, qy1, qx2, qy2 = cx1 + 36, cy1 + 320, cx2 - 36, cy1 + 408
    draw.rounded_rectangle([qx1, qy1, qx2, qy2], radius=20, fill=(16, 22, 38, 235), outline=(255, 255, 255, 70), width=2)
    qb = draw.textbbox((0, 0), q_txt, font=sub_font)
    qw = qb[2] - qb[0]
    draw.text(((res_w - qw) // 2, qy1 + 25), q_txt, font=sub_font, fill=(255, 255, 255, 255))

    # 5. Watch Next Pill
    nx1, ny1, nx2, ny2 = cx1 + 90, cy1 + 438, cx2 - 90, cy1 + 522
    draw.rounded_rectangle([nx1, ny1, nx2, ny2], radius=22, fill=(accent_rgba[0], accent_rgba[1], accent_rgba[2], 45), outline=accent_rgba, width=3)
    nb = draw.textbbox((0, 0), next_txt, font=btn_font)
    nw = nb[2] - nb[0]
    draw.text(((res_w - nw) // 2, ny1 + 22), next_txt, font=btn_font, fill=accent_rgba, stroke_width=2, stroke_fill=(0, 0, 0, 255))

    img.save(out_png, "PNG")


_AR_STOP_TAILS = frozenset({"إلى", "في", "من", "على", "عن", "مع", "تحت", "فوق", "بين", "أن", "إن", "الذي", "التي", "حتى", "قبل", "بعد", "عند", "كل", "هذا", "هذه", "كيف", "لماذا", "أين", "وما", "ومن", "وفي", "وإلى"})


def _clean_3word_hook(raw_text: str, fallback: str = "") -> str:
    cleaned = shape_ar(raw_text) or shape_ar(fallback)
    words = [w for w in cleaned.split() if len(w) > 1]
    if not words:
        return "سر الغرفة المغلقة!"
    picked = words[:3]
    if len(picked) == 3 and picked[-1] in _AR_STOP_TAILS and len(words) >= 4:
        picked = words[:4]
    while len(picked) > 2 and picked[-1] in _AR_STOP_TAILS:
        picked.pop()
    return " ".join(picked)


def build_vertical_poster_cover_png(
    base_frame_path: str,
    hook_3words: str,
    badge_text: str,
    accent_rgba: tuple,
    out_png: str,
):
    """
    بناء غلاف الصورة المصغرة العمودية عالية التباين (1080x1920) لدمجها في أول 0.25 ثانية من الريلز والشورتس
    حتى تظهر كصورة غلاف احترافية على شبكة فيسبوك ريلز وتيك توك ويوتيوب شورتس تلقائياً.
    """
    if os.path.exists(base_frame_path):
        bg = Image.open(base_frame_path).convert("RGB").resize((1080, 1920))
        bg = ImageEnhance.Contrast(bg).enhance(1.28)
        bg = ImageEnhance.Color(bg).enhance(1.22)
        bg = ImageEnhance.Sharpness(bg).enhance(1.30)
    else:
        bg = Image.new("RGB", (1080, 1920), (10, 14, 24))

    overlay = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Outer Cinema Frame
    draw.rectangle([16, 16, 1064, 1904], outline=accent_rgba, width=8)

    # Top Channel Badge
    badge_font = get_font(36)
    shaped_badge = shape_ar(badge_text)
    bb = draw.textbbox((0, 0), shaped_badge, font=badge_font)
    bw = bb[2] - bb[0]
    bh = bb[3] - bb[1]
    bx1 = (1080 - bw - 60) // 2
    bx2 = bx1 + bw + 60
    draw.rounded_rectangle([bx1, 88, bx2, 88 + bh + 32], radius=24, fill=(8, 10, 18, 225), outline=accent_rgba, width=3)
    draw.text((bx1 + 30, 100), shaped_badge, font=badge_font, fill=(255, 255, 255, 255))

    # Center-Bottom High-CTR 3-Word Hook Banner
    short_hook = _clean_3word_hook(hook_3words, shaped_badge)

    hook_font = get_font(80)
    hb = draw.textbbox((0, 0), short_hook, font=hook_font, stroke_width=6)
    hw = hb[2] - hb[0]
    if hw > 920:
        hook_font = get_font(62)
        hb = draw.textbbox((0, 0), short_hook, font=hook_font, stroke_width=5)
        hw = hb[2] - hb[0]

    px1, py1, px2, py2 = 44, 1220, 1036, 1450
    draw.rounded_rectangle([px1, py1, px2, py2], radius=34, fill=(6, 8, 16, 232), outline=accent_rgba, width=5)
    hx = max(56, (1080 - hw) // 2)
    hy = py1 + 54
    draw.text((hx + 5, hy + 6), short_hook, font=hook_font, fill=(0, 0, 0, 255))
    draw.text((hx, hy), short_hook, font=hook_font, fill=accent_rgba, stroke_width=5, stroke_fill=(0, 0, 0, 255))

    final_img = Image.alpha_composite(bg.convert("RGBA"), overlay)
    final_img.save(out_png, "PNG")



SPEAKER_AR_NAMES = {
    "mohy_narrator": "الراوي • محي",
    "young_hero": "ماجد",
    "el_hagga_mother": "الحاجة",
    "mohsen_investigator": "محسن",
    "entity": "حارس المرآة",
    "sheikh_abdel_samad": "الحاج منصور",
}


def build_channel_audio_mix(ch: dict, ch_dir: str) -> str:
    master_voice = ch["master_voice_path"]
    total_dur = float(ch["total_audio_duration"])
    out_audio = f"{ch_dir}/master_cinema_mix.mp3"

    drone_path = f"{SFX_VAULT}/tension_drone.wav"
    inputs = ["-i", master_voice, "-stream_loop", "-1", "-i", drone_path]
    filter_parts = [
        f"[0:a]aresample=44100,aformat=sample_rates=44100:channel_layouts=stereo,volume=1.05[v0]",
        f"[1:a]aresample=44100,aformat=sample_rates=44100:channel_layouts=stereo,atrim=0:{total_dur:.3f},afade=t=in:st=0:d=0.8,afade=t=out:st={max(0.5, total_dur-1.5):.3f}:d=1.5,volume=0.10[bgm]",
    ]
    mix_labels = ["[v0]", "[bgm]"]

    in_idx = 2
    for sc_idx, sc in enumerate(ch["scenes"]):
        sfx_tag = sc.get("foley_sfx", "ancient_reverb")
        sfx_file = resolve_sfx_file(sfx_tag)
        delay_ms = int(float(sc["start_sec"]) * 1000)
        sc_dur = min(3.0, float(sc["audio_duration"]))
        inputs.extend(["-i", sfx_file])
        lbl = f"sfx{sc_idx}"
        filter_parts.append(
            f"[{in_idx}:a]aresample=44100,aformat=sample_rates=44100:channel_layouts=stereo,"
            f"atrim=0:{sc_dur:.2f},afade=t=in:st=0:d=0.10,afade=t=out:st={max(0.2, sc_dur-0.5):.2f}:d=0.50,"
            f"volume=0.22,adelay={delay_ms}|{delay_ms}[{lbl}]"
        )
        mix_labels.append(f"[{lbl}]")
        in_idx += 1

    amix_str = (
        "".join(mix_labels)
        + f"amix=inputs={len(mix_labels)}:duration=first:dropout_transition=0:normalize=0,"
        + "alimiter=limit=0.96[aout]"
    )
    filter_complex = ";".join(filter_parts + [amix_str])

    cmd = (
        [FFMPEG, "-y"]
        + inputs
        + [
            "-filter_complex",
            filter_complex,
            "-map",
            "[aout]",
            "-t",
            f"{total_dur:.3f}",
            "-ar",
            "44100",
            "-ac",
            "2",
            "-b:a",
            "192k",
            out_audio,
        ]
    )
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_audio


def render_single_channel(ch: dict) -> str:
    slug = ch["slug"]
    out_name = ch["out_name"]
    ch_dir = f"/var/tmp/v10_work/{slug}"
    ov_dir = f"{ch_dir}/overlays_v10"
    os.makedirs(ov_dir, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)

    accent = CHANNEL_ACCENT_COLORS.get(slug, (255, 215, 0, 255))
    badge_text = ch["hook_badge"]
    is_multi_actor = slug == "ch2_bayn_alawalim"

    # 1. Verify and render each scene clip with burned-in word-by-word Karaoke overlays
    rendered_scene_Paths = []
    for idx, sc in enumerate(ch["scenes"]):
        base_clip = sc.get("scene_clip_path") or f"{ch_dir}/scene_clip_{idx:02d}.mp4"
        sc_dur = float(sc["audio_duration"])
        dialogue = sc["dialogue"].strip()
        words = [w for w in dialogue.split() if w.strip()]
        speaker_label = ""  # V12 Constitutional rule: never write speaker name in subtitles

        # Group into chunks of max 4 words
        chunk_size = 4
        chunks = [words[i : i + chunk_size] for i in range(0, len(words), chunk_size)]
        total_words = max(1, len(words))
        sec_per_word = sc_dur / total_words

        inputs = ["-i", base_clip]
        filter_steps = []
        last_v = "0:v"
        ov_counter = 1
        cur_t = 0.0

        for c_idx, chunk in enumerate(chunks):
            for w_idx in range(len(chunk)):
                png_path = f"{ov_dir}/sc{idx:02d}_c{c_idx:02d}_w{w_idx:02d}.png"
                build_karaoke_png(chunk, w_idx, badge_text, accent, png_path, speaker_label)
                t_start = cur_t
                t_end = cur_t + sec_per_word
                if c_idx == len(chunks) - 1 and w_idx == len(chunk) - 1:
                    t_end = sc_dur + 0.05
                cur_t = t_end

                inputs.extend(["-i", png_path])
                next_v = f"v{ov_counter}"
                filter_steps.append(
                    f"[{last_v}][{ov_counter}:v]overlay=0:0:enable='between(t,{t_start:.3f},{t_end:.3f})'[{next_v}]"
                )
                last_v = next_v
                ov_counter += 1

        sc_subbed_mp4 = f"{ch_dir}/scene_subbed_v3_{idx:02d}.mp4"
        if not (os.path.exists(sc_subbed_mp4) and os.path.getsize(sc_subbed_mp4) > 80000):
            cmd = (
                [FFMPEG, "-y", "-threads", "2"]
                + inputs
                + [
                    "-filter_complex",
                    ";".join(filter_steps),
                    "-map",
                    f"[{last_v}]",
                    "-t",
                    f"{sc_dur:.3f}",
                    "-r",
                    "30",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-crf",
                    "23",
                    "-maxrate",
                    "1850k",
                    "-bufsize",
                    "3700k",
                    "-pix_fmt",
                    "yuv420p",
                    sc_subbed_mp4,
                ]
            )
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        rendered_scene_Paths.append(sc_subbed_mp4)

    # 2. Concatenate the 10 subbed HD I2V scenes
    concat_txt = f"{ch_dir}/scenes_subbed_concat.txt"
    with open(concat_txt, "w", encoding="utf-8") as lf:
        for p in rendered_scene_Paths:
            lf.write(f"file '{p}'\n")

    concat_vid = f"{ch_dir}/concat_subbed_1080p.mp4"
    subprocess.run(
        [
            FFMPEG,
            "-y",
            "-threads",
            "2",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            concat_txt,
            "-c",
            "copy",
            concat_vid,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # 3. Mix Voice + Scene-Locked Foley SFX + Atmospheric Drone
    mixed_audio = build_channel_audio_mix(ch, ch_dir)

    # 4. Mux final Master MP4 into /home/user/pilot_shorts_7_arabic_channels/ (0.2s stream copy!)
    final_mp4 = os.path.join(OUT_DIR, out_name)
    total_dur = float(ch["total_audio_duration"])
    subprocess.run(
        [
            FFMPEG,
            "-y",
            "-threads",
            "2",
            "-i",
            concat_vid,
            "-i",
            mixed_audio,
            "-t",
            f"{total_dur:.3f}",
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            final_mp4,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    sz_mb = os.path.getsize(final_mp4) / (1024 * 1024)
    dur_final = probe_duration(final_mp4)
    print(f"🎬 [MASTER READY] {out_name:32s} | Duration={dur_final:5.2f}s | Size={sz_mb:5.2f} MB | 100% I2V + Egyptian Voice + RTL Karaoke", flush=True)
    return final_mp4


def main():
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    print("🎬 Rendering all 7 Master Shorts with Word-by-Word RTL Karaoke & Scene-Locked Foley SFX...")
    with ThreadPoolExecutor(max_workers=2) as ex:
        futs = [ex.submit(render_single_channel, ch) for ch in manifest]
        for fut in as_completed(futs):
            fut.result()

    print("✅ ALL 7 MASTER PILOT SHORTS RENDERED IN /home/user/pilot_shorts_7_arabic_channels/ !")


if __name__ == "__main__":
    main()
