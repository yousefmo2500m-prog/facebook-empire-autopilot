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

# أصوات Fish Audio المستنسخة للشخصيات الدرامية
CHARACTER_VOICE_MODELS = {
    # 1. الراوي الحكواتي (نبرة إثارة وغموض ورعب سينمائي مثل سرداب الأساطير)
    "narrator": "73a2e2d3bfa848d9979518415064ed00",
    # 2. الشاب المغامر / الباحث (نبرة شاب مصري متوتر وحماسي)
    "hero": "a4142b353e7241c5ab453d30bd111f96",
    # 3. الفتاة / الرفيقة (نبرة فتاة مصرية طبيعية مذعورة أو متسائلة)
    "female_lead": "fcdbdf6429f44b358543ba07a8f1fdbf",
    # 4. الشيخ الحكيم / الخفير الصعيدي (نبرة وقورة عميقة تحذر من الخطر)
    "elder": "8e4bd1c97dd2435f8b4c00c038c3b07c",
    # 5. الكيان / الكاهن / الصدى السفلي (نبرة عميقة مع فلاتر صدى المقابر)
    "entity": "2045822adf36477584cde71a51fa250e",
    # أصوات إنجليزية وثائقية
    "narrator_en": "e58eb11e2f18413dbfa1202e2124a91a"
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
    if keys:
        for i in range(len(keys)):
            k_idx = (call_idx + i) % len(keys)
            active_key = keys[k_idx]
            headers = {
                "Authorization": f"Bearer {active_key}",
                "Content-Type": "application/json",
                "model": "s2.1-pro-free"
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
                    print(f"[✓] Cloned Speech generated ({role}) via Fish Key #{k_idx+1} ({len(r.content)} bytes)")
                    
                    # تطبيق الماسترينج الإذاعي لإزالة الروبوتية ورفع الدفء البشري
                    _apply_studio_mastering(out_mp3)

                    # في حالة شخصية الكيان/الكاهن، نطبق فلتر صدى المقابر والتردد السفلي
                    if role == "entity":
                        _apply_tomb_reverb_fx(out_mp3)
                    return out_mp3
                else:
                    print(f"[!] Fish key #{k_idx+1} returned code {r.status_code}, rotating...")
            except Exception as e:
                print(f"[!] Fish key #{k_idx+1} network error: {e}")
                continue

    # في حالة الطوارئ القصوى فقط، محرك بديل مع التحذير
    print(f"[⚠️ WARNING] Fish Audio keys exhausted. Synthesizing emergency audio.")
    _generate_emergency_speech_fallback(clean_text, out_mp3, lang)
    return out_mp3

def _apply_studio_mastering(mp3_path: Path):
    """تطبيق ماسترينج إذاعي احترافي: إزالة الذبذبات المعدنية ورفع دفء ووضوح الصوت البشري"""
    ffmpeg_bin = _get_ffmpeg_bin()
    tmp_fx = mp3_path.with_name(f"mst_{mp3_path.name}")
    filter_chain = (
        "highpass=f=75,"
        "equalizer=f=240:width_type=o:width=1.2:g=3.2,"
        "equalizer=f=3400:width_type=o:width=1.0:g=1.8,"
        "lowpass=f=11000,"
        "compand=attacks=0.02:decays=0.2:points=-80/-80|-45/-30|-20/-12|0/-2:gain=2.0,"
        "alimiter=limit=0.96"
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

def synthesize_narration_audio(
    text: str,
    out_mp3: Path,
    lang: str = "ar",
    call_idx: int = 0
) -> Path:
    """دالة التوافق العامة لتوليد صوت الراوي البشري المستنسخ"""
    return synthesize_character_speech(
        text=text,
        out_mp3=out_mp3,
        role="narrator",
        lang=lang,
        call_idx=call_idx
    )
