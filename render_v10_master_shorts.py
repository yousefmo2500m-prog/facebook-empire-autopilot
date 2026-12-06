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
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
MANIFEST_PATH = "/var/tmp/v10_work/v10_channels_timed_manifest.json"
OUT_DIR = "/home/user/pilot_shorts_7_arabic_channels"
SFX_VAULT = "/home/user/facebook-empire-autopilot/sound_fx_vault"
PRO_SFX = "/home/user/facebook-empire-autopilot/sound_fx_vault/pro_sfx"

FONT_PATHS = [
    "/home/user/facebook-empire-autopilot/fonts/Cairo-Black.ttf",
    "/home/user/facebook-empire-autopilot/fonts/Cairo-Bold.ttf",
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
    sub_font = get_font(54)
    shaped_words = [shape_ar(w) for w in words]
    space_w = 20
    word_metrics = []
    for sw in shaped_words:
        wb = draw.textbbox((0, 0), sw, font=sub_font, stroke_width=5)
        word_metrics.append((sw, wb[2] - wb[0], wb[3] - wb[1]))

    total_w = sum(m[1] for m in word_metrics) + space_w * max(0, len(word_metrics) - 1)
    max_h = max((m[2] for m in word_metrics), default=64)

    pad_x, pad_y = 38, 24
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

    # Draw words right-to-left (word 0 on the right, last word on the left)
    cur_right = (1080 + total_w) // 2
    text_y = box_y1 + pad_y - 6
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

    img.save(out_png, "PNG")


SPEAKER_AR_NAMES = {
    "mohy_narrator": "الراوي • محي",
    "young_hero": "ماجد",
    "el_hagga_mother": "الحاجة",
    "mohsen_investigator": "محسن",
    "entity": "حارس المرآة",
    "sheikh_abdel_samad": "الشيخ عبد الصمد",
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
        speaker_label = SPEAKER_AR_NAMES.get(sc.get("voice_role", ""), "") if is_multi_actor else ""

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
