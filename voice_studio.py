# -*- coding: utf-8 -*-
"""
استوديو الصوت البشري والدراما متعدد الشخصيات V4.0 (Multi-Character Cinematic Audio Studio)
- محرك استنساخ الأصوات البشرية الحقيقية المعتمد على Fish Audio (s2.1-pro-free) مجاناً وبلا حدود عبر 10 مفاتيح.
- يدعم جميع شخصيات القنوات الخمس (الراوي الحكواتي، الشاب المغامر، الفتاة، الشيخ الحكيم، الكيان/الكاهن الأثري).
- حظر كامل للأصوات الآلية المتلعثمة (No robotic TTS stutter).
- محرك فولي متكامل (Foley Engine): رياح، احتكاك صخور، صرير أبواب، انفجارات، ضربات Braam، نبضات قلب (75->110 BPM).
"""

import asyncio
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
import requests
import edge_tts
import _env_loader

# أصوات Fish Audio المستنسخة للشخصيات الدرامية المعتمدة (معمارية S3 فائقة الواقعية)
CHARACTER_VOICE_MODELS = {
    # 1. الراوي الحكواتي - الزوج الأول: عاطف إبراهيم (سرداب الأساطير / حورس)
    "narrator": "6bbe84ec2319482b967dc793c4a771f1",
    "atef_narrator": "6bbe84ec2319482b967dc793c4a771f1",
    
    # 2. طاقم التمثيل الكامل للزوج الثاني: «بَـيـن الـعَـوالِـم» (مدرسة محيي أبو زيد / وعد برياس):
    "mohy_narrator": "6d4fb244195f4f81b43d057f0ee39ca7",           # 1. محيي أبو زيد Gold V3 (الراوي الحكواتي الأساسي)
    "young_hero": "afa3c3a6f58146f5945d85d90fa2fab6",              # 2. ماجد (الشاب المغامر الحماسي - Studio V2 Pure)
    "hero": "afa3c3a6f58146f5945d85d90fa2fab6",
    "mohsen_investigator": "5f68b4dc79d34ad3b355f8e7b726e9ac",     # 3. محسن (الصديق المحقق المتشكك)
    "berya_entity": "d2b86a1cf2d94cb697f914f875f58781",            # 4. برياس (الجنية الخارقة صاحبة الوعد)
    "female_lead": "d2b86a1cf2d94cb697f914f875f58781",
    "nemour_wizard": "13f4b9f9d71d4779b25e5c5bf2793888",           # 5. نيمور / الساحر ناير (الجن العاشق والساحر القديم)
    "sheikh_abdel_samad": "188f933ef23f43208d085351e2e8f4ad",      # 6. الشيخ عبد الصمد (الشيخ الروحاني الصعيدي)
    "elder": "188f933ef23f43208d085351e2e8f4ad",
    "el_hagga_mother": "90a7eb81be364eefb55eb840cb49c477",         # 7. الحاجة / الجدة (الأم الكبيرة الخائفة)
    "ancient_priest": "2241075e4dc643dd86f6a65bbc3b430f",          # 8. الكاهن الأثري (حارس الرصد والأبعاد)
    "entity": "2241075e4dc643dd86f6a65bbc3b430f",
    
    # 3. الراوي التاريخي الوثائقي للزوج الثالث: «ذاكِـرة الأرض» / «Lost Epochs» (رحلة في الماضي / Historical of World):
    "lost_epochs_narrator": "bd2f5485854f495688f65bcabb15b9b5",
    "historical_narrator": "bd2f5485854f495688f65bcabb15b9b5",
    
    # 4. راوي التحقيقات والملفات السرية للزوج الرابع: «مَـلَـفّـات سِـرّيّـة» / «Classified Files» (ملفات الأسرار والغموض):
    "classified_narrator": "5d97bfa772364271bedb95cce52f71f7",
    "investigative_narrator": "5d97bfa772364271bedb95cce52f71f7",
    
    # 5. راوي الخيال العلمي والكون للزوج الخامس: «شـفـرة الـكـون» / «Cosmic Code» (الفضاء السحيق والفيزياء الكونية):
    "cosmic_narrator": "f643b797ecc748929541542e05c0b4f5",
    "sci_fi_narrator": "f643b797ecc748929541542e05c0b4f5",
    
    # أصوات إنجليزية وثائقية
    "narrator_en": "e58eb11e2f18413dbfa1202e2124a91a"
}

# خريطة ربط كل موديل صوتي مستنسخ بالمفتاح المالك له مباشرةً لضمان نجاح فوري HTTP 200 من أول محاولة
MODEL_OWNER_KEY_ENV = {
    "c65b34b16cbb4aaba7ad306aebbff3a2": "FISH_KEY_1",
    "afa3c3a6f58146f5945d85d90fa2fab6": "FISH_KEY_1",
    "a3db8e2ef96748f7908ed0fd1219263a": "FISH_KEY_1",
    "6bbe84ec2319482b967dc793c4a771f1": "FISH_KEY_1",
    "3e499bb8443f4740a1a7febe46e9c63b": "FISH_KEY_1",
    "13f4b9f9d71d4779b25e5c5bf2793888": "FISH_KEY_1",
    "e2220b5870024b729ffedc626891cf47": "FISH_KEY_2",
    "d2b86a1cf2d94cb697f914f875f58781": "FISH_KEY_2",
    "188f933ef23f43208d085351e2e8f4ad": "FISH_KEY_2",
    "bd2f5485854f495688f65bcabb15b9b5": "FISH_KEY_3",
    "88058f42a5794418b7d1c9d26f60cdde": "FISH_KEY_3",
    "5f68b4dc79d34ad3b355f8e7b726e9ac": "FISH_KEY_3",
    "2241075e4dc643dd86f6a65bbc3b430f": "FISH_KEY_3",
    "90a7eb81be364eefb55eb840cb49c477": "FISH_KEY_4",
    "5d97bfa772364271bedb95cce52f71f7": "FISH_KEY_4",
    "f643b797ecc748929541542e05c0b4f5": "FISH_KEY_5",
    "6d4fb244195f4f81b43d057f0ee39ca7": "FISH_KEY_5",
}

def _get_ffmpeg_bin() -> str:
    for candidate in ['/home/user/ffmpeg', '/home/user/.local/bin/ffmpeg', 'ffmpeg']:
        w = shutil.which(candidate)
        if w: return w
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return 'ffmpeg'

def _clean_tts_text(text: str) -> str:
    """تنظيف النص مع الحفاظ على علامات الترقيم الدرامية (علامات الاستفهام والتعجب)"""
    t = text.replace("\u202f", " ").replace("\u00a0", " ")
    for ch in ("«", "»", "“", "”", '"', "<", ">", "&", "*", "#", "$", "@", "_"):
        t = t.replace(ch, " ")
    t = re.sub(r"[\U00010000-\U0010ffff]", "", t) # إزالة الإيموجي
    t = re.sub(r"\.{3,}", "..", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t

def _get_fish_keys() -> List[str]:
    keys = []
    for i in range(1, 11):
        v = os.environ.get(f"FISH_KEY_{i}", "").strip()
        if v and v not in keys:
            keys.append(v)
    return keys

def synthesize_character_speech(
    text: str,
    out_mp3: Path,
    role: str = "narrator",
    lang: str = "ar",
    call_idx: int = 0
) -> Path:
    """
    توليد صوت بشري واقعي مستنسخ للشخصية المحددة عبر مصفوفة الـ 10 مفاتيح.
    الأولوية الأولى والأساسية هي Fish Audio عبر موديل s2.1-pro-free المجاني الدائم.
    """
    out_mp3 = Path(out_mp3)
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    clean_text = _clean_tts_text(text)
    if not clean_text:
        clean_text = "في تلك اللحظة بالذات، توقف كل شيء وحدث ما لم يكن في الحسبان."

    ref_id = CHARACTER_VOICE_MODELS.get(role)
    if not ref_id:
        ref_id = CHARACTER_VOICE_MODELS["narrator"] if lang == "ar" else CHARACTER_VOICE_MODELS["narrator_en"]

    keys = _get_fish_keys()
    owner_env = MODEL_OWNER_KEY_ENV.get(ref_id)
    owner_key = os.environ.get(owner_env, "").strip() if owner_env else ""
    ordered_keys = []
    if owner_key:
        ordered_keys.append(owner_key)
    for k in keys:
        if k not in ordered_keys:
            ordered_keys.append(k)

    if ordered_keys:
        for k_idx, active_key in enumerate(ordered_keys):
            for fish_model in ("s3-pro-free", "s2.1-pro-free"):
                headers = {
                    "Authorization": f"Bearer {active_key}",
                    "Content-Type": "application/json",
                    "model": fish_model
                }
                payload = {
                    "text": clean_text,
                    "reference_id": ref_id,
                    "format": "mp3",
                    "latency": "normal"
                }
                try:
                    r = requests.post(
                        "https://api.fish.audio/v1/tts",
                        headers=headers,
                        json=payload,
                        timeout=25
                    )
                    if r.status_code == 200 and len(r.content) > 3000:
                        out_mp3.write_bytes(r.content)
                        print(f"[✓] Cloned Speech generated ({role} / {fish_model}) via Fish Key ({len(r.content)} bytes)")
                        _apply_studio_mastering(out_mp3)
                        if role == "entity":
                            _apply_tomb_reverb_fx(out_mp3)
                        return out_mp3
                    elif r.status_code == 400 and "Reference not found" in r.text:
                        break  # Try next key that owns this reference_id
                except Exception as e:
                    print(f"[!] Fish key network error: {e}")
                    break

    # في حالة الطوارئ القصوى فقط، محرك بديل مع التحذير
    print(f"[⚠️ WARNING] Fish Audio keys exhausted. Synthesizing emergency audio.")
    _generate_emergency_speech_fallback(clean_text, out_mp3, lang)
    return out_mp3

def _apply_studio_mastering(mp3_path: Path):
    """تطبيق ماسترينج إذاعي احترافي نقي: الحفاظ على ترددات الوضوح البشري (3.2kHz) وإزالة الكتمة"""
    ffmpeg_bin = _get_ffmpeg_bin()
    tmp_fx = mp3_path.with_name(f"mst_{mp3_path.name}")
    filter_chain = (
        "highpass=f=75,"
        "equalizer=f=180:width_type=o:width=1.0:g=1.5,"
        "equalizer=f=3200:width_type=o:width=1.0:g=2.0,"
        "acompressor=threshold=-18dB:ratio=2.5:attack=15:release=180,"
        "loudnorm=I=-16:TP=-1.5:LRA=8"
    )
    try:
        subprocess.run([
            ffmpeg_bin, "-y", "-i", str(mp3_path),
            "-af", filter_chain,
            "-c:a", "libmp3lame", "-b:a", "192k",
            str(tmp_fx)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if tmp_fx.exists() and tmp_fx.stat().st_size > 1000:
            shutil.move(str(tmp_fx), str(mp3_path))
    except Exception as e:
        print(f"[!] Studio mastering error: {e}")
        if tmp_fx.exists(): tmp_fx.unlink()

def _apply_tomb_reverb_fx(mp3_path: Path):
    """تطبيق فلتر صدى المقابر والتردد الصوتي السفلي للشخصيات الكهنوتية أو الغامضة"""
    ffmpeg_bin = _get_ffmpeg_bin()
    tmp_fx = mp3_path.with_name(f"fx_{mp3_path.name}")
    try:
        subprocess.run([
            ffmpeg_bin, "-y", "-i", str(mp3_path),
            "-af", "asetrate=44100*0.92,atempo=1.08,aecho=0.8:0.88:60|120:0.4|0.3,equalizer=f=120:width_type=h:width=50:g=6",
            "-c:a", "libmp3lame", "-b:a", "192k",
            str(tmp_fx)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if tmp_fx.exists() and tmp_fx.stat().st_size > 1000:
            shutil.move(str(tmp_fx), str(mp3_path))
    except Exception as e:
        print(f"[!] FX processing error: {e}")
        if tmp_fx.exists(): tmp_fx.unlink()

def _generate_emergency_speech_fallback(text: str, out_mp3: Path, lang: str):
    """محرك طوارئ لتفادي توقف الرندرة"""
    try:
        import edge_tts
        voice = "ar-EG-SalmaNeural" if lang == "ar" else "en-US-ChristopherNeural"
        asyncio.run(edge_tts.Communicate(text, voice).save(str(out_mp3)))
    except Exception:
        _generate_ambient_emergency_audio(out_mp3, 10)

def _generate_ambient_emergency_audio(out_mp3: Path, duration_sec: int = 15) -> Path:
    ffmpeg_bin = _get_ffmpeg_bin()
    try:
        subprocess.run([
            ffmpeg_bin, "-y", "-f", "lavfi",
            "-i", f"sine=frequency=55:duration={duration_sec},volume=0.3[a1];anoisesrc=d={duration_sec}:c=pink,lowpass=f=300,volume=0.2[a2];[a1][a2]amix=inputs=2",
            "-c:a", "libmp3lame", "-b:a", "192k",
            str(out_mp3)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass
    return out_mp3

def generate_foley_sfx(cue: str, out_wav: Path, duration: float = 3.0) -> Path:
    """
    توليد مؤثرات فولي صوتية سينمائية هوليوودية (رياح، احتكاك صخور، صرير أبواب، انفجارات، نبضات قلب)
    """
    out_wav = Path(out_wav)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg_bin = _get_ffmpeg_bin()
    cue = cue.lower()

    if "wind" in cue or "رياح" in cue:
        filt = f"anoisesrc=d={duration}:c=pink:r=44100,lowpass=f=400,volume=0.45,afade=t=in:st=0:d=0.5,afade=t=out:st={duration-0.5}:d=0.5"
    elif "stone" in cue or "حجر" in cue or "صخر" in cue or "احتكاك" in cue:
        filt = f"anoisesrc=d={duration}:c=brown:r=44100,bandpass=f=260:width_type=h:w=140,volume=0.85,afade=t=in:st=0:d=0.2,afade=t=out:st={duration-0.3}:d=0.3"
    elif "wood" in cue or "creak" in cue or "باب" in cue:
        filt = f"sine=f=120:d={duration},volume=0.6,aecho=0.8:0.7:40:0.5,afade=t=in:st=0:d=0.1,afade=t=out:st={duration-0.4}:d=0.4"
    elif "heart" in cue or "نبض" in cue:
        filt = f"sine=f=65:d={duration},volume=1.0,aecho=0.8:0.9:500:0.6"
    elif "braam" in cue or "hit" in cue or "صدمة" in cue:
        filt = f"sine=f=55:d={duration},volume=1.3,afade=t=out:st=0.8:d={duration-0.8}"
    elif "explosion" in cue or "انفجار" in cue:
        filt = f"anoisesrc=d={duration}:c=brown:r=44100,lowpass=f=200,volume=1.5,afade=t=out:st=0.4:d={duration-0.4}"
    else:
        filt = f"anoisesrc=d={duration}:c=pink:r=44100,lowpass=f=350,volume=0.3"

    try:
        subprocess.run([
            ffmpeg_bin, "-y", "-f", "lavfi", "-i", filt,
            "-c:a", "pcm_s16le", str(out_wav)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        print(f"[!] Foley generation failed ({cue}): {e}")
    return out_wav

# ربط القنوات العشر بالموديل الصوتي المستنسخ المعتمد الخاص بكل قناة
CHANNEL_TO_VOICE_ROLE = {
    "fb_ch1_mythic_lore": "atef_narrator",
    "fb_ch2_between_worlds": "mohy_narrator",
    "fb_ch3_lost_epochs": "lost_epochs_narrator",
    "fb_ch4_classified_files": "classified_narrator",
    "fb_ch5_cosmic_code": "cosmic_narrator",
    "fb_ch6_mythic_vault_en": "narrator_en",
    "fb_ch7_between_worlds_en": "narrator_en",
    "fb_ch8_lost_epochs_en": "narrator_en",
    "fb_ch9_classified_files_en": "narrator_en",
    "fb_ch10_cosmic_code_en": "narrator_en",
}

def synthesize_narration_audio(
    text: str,
    out_mp3: Path,
    lang: str = "ar",
    channel_id: Optional[str] = None,
    role: Optional[str] = None,
    call_idx: int = 0
) -> Path:
    """دالة التوافق العامة لتوليد صوت الراوي البشري المستنسخ بدقة للقناة المحددة"""
    selected_role = role
    if not selected_role and channel_id:
        selected_role = CHANNEL_TO_VOICE_ROLE.get(channel_id)
    if not selected_role:
        selected_role = "narrator" if lang == "ar" else "narrator_en"

    return synthesize_character_speech(
        text=text,
        out_mp3=out_mp3,
        role=selected_role,
        lang=lang,
        call_idx=call_idx
    )

def _get_mp3_duration(mp3_path: Path) -> float:
    ffmpeg_bin = _get_ffmpeg_bin()
    proc = subprocess.run([ffmpeg_bin, "-i", str(mp3_path)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
    if not m:
        return 4.5
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))

def synthesize_story_scenes_audio(
    scenes: List[dict],
    work_dir: Path,
    out_mp3: Path,
    lang: str = "ar",
    channel_id: Optional[str] = None
) -> Path:
    """
    توليد التمثيل الصوتي المتعدد الشخصيات مشهداً بمشهد (Multi-Character Radio Cinema)
    مع حساب التوقيت الدقيق بالمللي ثانية لكل مشهد ودمجها في ملف صوتي ماستر موحد.
    """
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    out_mp3 = Path(out_mp3)
    ffmpeg_bin = _get_ffmpeg_bin()

    default_narrator_role = CHANNEL_TO_VOICE_ROLE.get(channel_id or "", "narrator" if lang == "ar" else "narrator_en")
    scene_mp3s = []
    curr_time = 0.0
    pause_sec = 0.20

    silence_p = work_dir / "_pause_200ms.mp3"
    subprocess.run([
        ffmpeg_bin, "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
        "-t", f"{pause_sec}", "-c:a", "libmp3lame", "-b:a", "192k", str(silence_p)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    for idx, sc in enumerate(scenes):
        line_text = sc.get("dialogue") or sc.get("narration_part") or ""
        raw_role = (sc.get("voice_role") or "narrator").strip().lower()
        if lang != "ar":
            role = "narrator_en"
        elif raw_role in ("narrator", "default", ""):
            role = default_narrator_role
        else:
            role = raw_role if raw_role in CHARACTER_VOICE_MODELS else default_narrator_role

        line_mp3 = work_dir / f"scene_voice_{idx:02d}_{role}.mp3"
        synthesize_character_speech(
            text=line_text,
            out_mp3=line_mp3,
            role=role,
            lang=lang,
            call_idx=idx
        )
        dur = _get_mp3_duration(line_mp3)
        extra_pause = pause_sec if idx < len(scenes) - 1 else 0.0
        sc["audio_duration"] = round(dur + extra_pause, 3)
        sc["start_sec"] = round(curr_time, 3)
        sc["end_sec"] = round(curr_time + dur + extra_pause, 3)
        sc["resolved_voice_role"] = role
        curr_time += dur + extra_pause
        scene_mp3s.append(line_mp3)

    if not scene_mp3s:
        return synthesize_narration_audio("قصة غامضة", out_mp3, lang=lang, channel_id=channel_id)

    concat_list = work_dir / "_scenes_voice_concat.txt"
    with open(concat_list, "w", encoding="utf-8") as f:
        for idx, p in enumerate(scene_mp3s):
            f.write(f"file '{p.resolve()}'\n")
            if idx < len(scene_mp3s) - 1 and silence_p.exists():
                f.write(f"file '{silence_p.resolve()}'\n")

    subprocess.run([
        ffmpeg_bin, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_mp3
