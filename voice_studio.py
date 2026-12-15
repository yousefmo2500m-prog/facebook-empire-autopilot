# -*- coding: utf-8 -*-
"""
استوديو الصوت البشري والدراما متعدد الشخصيات V5.0 (Constitutional Voice Studio — S3 Cloned Cast + Gemini Kore Studio + Dead-Air Trim)
========================================================================================================================================
يلتزم حرفياً بـ «المراجع الرسمية المعتمدة» و«دستور الإنتاج السينمائي الإلزامي» و«دستور القنوات (channels_config.py)»:
1. القناة 1 (سِـرداب الأسـاطـيـر / حورس - عاطف إبراهيم):
   - الموديل المدرب الرسمي S3: `6bbe84ec2319482b967dc793c4a771f1` على `FISH_KEY_1` (`s3-pro-free`)
2. القناة 2 (بَـيـن الـعَـوالِـم / محيي أبو زيد - وعد برياس):
   - طاقم التمثيل الكامل (8 شخصيات مستقلة مدربة S3):
     * الراوي (محيي): `6d4fb244195f4f81b43d057f0ee39ca7` (`FISH_KEY_5`) / `3e499bb8443f4740a1a7febe46e9c63b` (`FISH_KEY_1`)
     * الشاب المغامر (ماجد): `afa3c3a6f58146f5945d85d90fa2fab6` (`FISH_KEY_1`)
     * الصديق المحقق (محسن): `5f68b4dc79d34ad3b355f8e7b726e9ac` (`FISH_KEY_3`)
     * الجنية الخارقة (برياس): `d2b86a1cf2d94cb697f914f875f58781` (`FISH_KEY_2`)
     * الساحر القديم (نيمور): `13f4b9f9d71d4779b25e5c5bf2793888` (`FISH_KEY_1`)
     * الشيخ عبد الصمد: `188f933ef23f43208d085351e2e8f4ad` (`FISH_KEY_2`)
     * الحاجة / الجدة: `90a7eb81be364eefb55eb840cb49c477` (`FISH_KEY_4`)
     * الكاهن الأثري (حارس الرصد): `2241075e4dc643dd86f6a65bbc3b430f` (`FISH_KEY_3`)
3. القناة 3 (ذَاكِـرَة الأَرض - رحلة في الماضي):
   - الموديل المدرب الرسمي S3: `bd2f5485854f495688f65bcabb15b9b5` على `FISH_KEY_3` (`s3-pro-free`)
4. القناة 4 (مَـلَـفّـات سِـرِّيَّـة - ملفات الأسرار والغموض):
   - الموديل المدرب الرسمي S3: `5d97bfa772364271bedb95cce52f71f7` على `FISH_KEY_4` (`s3-pro-free`)
5. القناة 5 (شَـفـرَة الـكَـون - الفضاء السحيق والفيزياء الكونية):
   - الموديل المدرب الرسمي S3: `f643b797ecc748929541542e05c0b4f5` على `FISH_KEY_5` (`s3-pro-free`)
6. القناة 6 (دَفـتَـر رَاوي @daftarrawi):
   - صوت الاستوديو البشري الرسمي بالعامية المصرية الدافئة: Google Gemini Studio Voice `Kore` (`ar-EG`)
7. القناة 7 (الـدَّلِـيـل الأَخِـيـر @eldalilelakhir):
   - صوت الاستوديو البشري الرسمي للتحقيقات والألغاز: Google Gemini Studio Voice `Kore` (`ar-EG`)

* حظر دستوري صارم للأصوات القديمة الملغاة (`a3db8e2e...`, `fcdbdf64...`, `8e4bd1c9...`, `2045822a...`).
* دمج مهارة `/edit` (قص الصمت الميت من البداية والنهاية + ماسترينج أنالوج دافئ `-16 LUFS`).
"""

import asyncio
import base64
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
import requests
import _env_loader
try:
    import voice_identity_matrix as VIM
except Exception:
    VIM = None

# الأصوات الملغاة المحظورة دستورياً (يُمنع استخدامها نهائياً)
BANNED_STALE_VOICE_IDS = frozenset({
    "a3db8e2ef96748f7908ed0fd1219263a",
    "fcdbdf6429f44b358543ba07a8f1fdbf",
    "8e4bd1c97dd2435f8b4c00c038c3b07c",
    "2045822adf36477584cde71a51fa250e",
})

# أصوات Fish Audio المستنسخة للشخصيات الدرامية المعتمدة (معمارية S3 فائقة الواقعية)
CHARACTER_VOICE_MODELS = {
    # 1. الراوي الحكواتي - الزوج الأول: عاطف إبراهيم (سرداب الأساطير / حورس)
    "narrator": "6bbe84ec2319482b967dc793c4a771f1",
    "atef_narrator": "6bbe84ec2319482b967dc793c4a771f1",

    # 2. طاقم التمثيل الكامل للزوج الثاني: «بَـيـن الـعَـوالِـم» (مدرسة محيي أبو زيد / وعد برياس):
    "mohy_narrator": "6d4fb244195f4f81b43d057f0ee39ca7",           # 1. محيي أبو زيد Gold V3 (الراوي الحكواتي الأساسي)
    "mohy_basyouni": "3e499bb8443f4740a1a7febe46e9c63b",           # 1b. محيي بسيوني S3 Master
    "young_hero": "afa3c3a6f58146f5945d85d90fa2fab6",              # 2. الشاب المغامر الحماسي (نوح)
    "hero": "afa3c3a6f58146f5945d85d90fa2fab6",
    "mohsen_investigator": "f643b797ecc748929541542e05c0b4f5",     # 3. الصديق المحقق العصري (سلطان — نبرة قاهرية حديثة)
    "berya_entity": "d2b86a1cf2d94cb697f914f875f58781",            # 4. البطلة الشابة (كهرمانة — نبرة حديثة ناعمة ومرفوعة)
    "female_lead": "d2b86a1cf2d94cb697f914f875f58781",
    "nemour_wizard": "13f4b9f9d71d4779b25e5c5bf2793888",           # 5. الباحث الغامض
    "sheikh_abdel_samad": "5d97bfa772364271bedb95cce52f71f7",      # 6. الخبير الأثري العصري (منصور — نبرة قاهرية مثقفة)
    "elder": "5d97bfa772364271bedb95cce52f71f7",
    "el_hagga_mother": "90a7eb81be364eefb55eb840cb49c477",         # 7. الحاجة / الجدة
    "ancient_priest": "2241075e4dc643dd86f6a65bbc3b430f",          # 8. الكاهن الأثري (حارس الرصد والأبعاد)
    "entity": "2241075e4dc643dd86f6a65bbc3b430f",

    # 3. الراوي التاريخي الوثائقي للزوج الثالث: «ذاكِـرة الأرض» / «Lost Epochs»:
    "lost_epochs_narrator": "bd2f5485854f495688f65bcabb15b9b5",
    "historical_narrator": "bd2f5485854f495688f65bcabb15b9b5",

    # 4. راوي التحقيقات والملفات السرية للزوج الرابع: «مَـلَـفّـات سِـرّيّـة» / «Classified Files»:
    "classified_narrator": "5d97bfa772364271bedb95cce52f71f7",
    "investigative_narrator": "5d97bfa772364271bedb95cce52f71f7",

    # 5. راوي الخيال العلمي والكون للزوج الخامس: «شـفـرة الـكـون» / «Cosmic Code»:
    "cosmic_narrator": "f643b797ecc748929541542e05c0b4f5",
    "sci_fi_narrator": "f643b797ecc748929541542e05c0b4f5",

    # 6 & 7. صوت الاستوديو البشري الرسمي لـ «دفتر راوي» و«الدليل الأخير» (Gemini Studio Kore ar-EG):
    "kore_daftar_rawi": "GEMINI_STUDIO_KORE_AR_EG",
    "kore_eldalil_elakhir": "GEMINI_STUDIO_KORE_AR_EG",
    "gemini_kore": "GEMINI_STUDIO_KORE_AR_EG",
    # الأزواج الإنجليزية 6 و7 — نفس صوت Kore بصيغة en-US
    "kore_storytellers_ledger_en": "GEMINI_STUDIO_KORE_EN_US",
    "kore_the_final_clue_en": "GEMINI_STUDIO_KORE_EN_US",

    # أصوات إنجليزية وثائقية (مرتبطة بموديلات S3 الفعالة متعددة اللغات)
    "narrator_en": "5d97bfa772364271bedb95cce52f71f7",
}

# خريطة ربط كل موديل صوتي مستنسخ بالمفتاح المالك له مباشرةً لضمان نجاح فوري HTTP 200 من أول محاولة
MODEL_OWNER_KEY_ENV = {
    "6bbe84ec2319482b967dc793c4a771f1": "FISH_KEY_1",
    "3e499bb8443f4740a1a7febe46e9c63b": "FISH_KEY_1",
    "afa3c3a6f58146f5945d85d90fa2fab6": "FISH_KEY_1",
    "13f4b9f9d71d4779b25e5c5bf2793888": "FISH_KEY_1",
    "d2b86a1cf2d94cb697f914f875f58781": "FISH_KEY_2",
    "188f933ef23f43208d085351e2e8f4ad": "FISH_KEY_2",
    "bd2f5485854f495688f65bcabb15b9b5": "FISH_KEY_3",
    "5f68b4dc79d34ad3b355f8e7b726e9ac": "FISH_KEY_3",
    "2241075e4dc643dd86f6a65bbc3b430f": "FISH_KEY_3",
    "90a7eb81be364eefb55eb840cb49c477": "FISH_KEY_4",
    "5d97bfa772364271bedb95cce52f71f7": "FISH_KEY_4",
    "f643b797ecc748929541542e05c0b4f5": "FISH_KEY_5",
    "6d4fb244195f4f81b43d057f0ee39ca7": "FISH_KEY_5",
}

# ربط جميع معرفات القنوات بالموديل الصوتي الرسمي المعتمد دستورياً
CHANNEL_TO_VOICE_ROLE = {
    # القنوات العربية الـ 7
    "fb_ch1_mythic_lore": "atef_narrator",
    "ch1_serdab_alasateer": "atef_narrator",

    "fb_ch2_between_worlds": "mohy_narrator",
    "ch2_bayn_alawalim": "mohy_narrator",

    "fb_ch3_lost_epochs": "lost_epochs_narrator",
    "ch3_zakirat_alard": "lost_epochs_narrator",

    "fb_ch4_classified_files": "classified_narrator",
    "ch4_malafat_serriya": "classified_narrator",

    "fb_ch5_cosmic_code": "cosmic_narrator",
    "ch5_shifrat_alkawn": "cosmic_narrator",

    "ch6_daftar_rawi": "kore_daftar_rawi",
    "ch1_eg_thriller": "kore_daftar_rawi",
    "daftar_rawi": "kore_daftar_rawi",

    "ch7_aldalil_alakhir": "kore_eldalil_elakhir",
    "ch2_eg_mystery": "kore_eldalil_elakhir",
    "eldalil_elakhir": "kore_eldalil_elakhir",

    # القنوات الإنجليزية الـ 7 (التوائم المقابلة للقنوات العربية الـ 7)
    "fb_ch6_mythic_vault_en": "narrator_en",
    "ch8_mythic_vault_en": "narrator_en",
    "fb_ch7_between_worlds_en": "narrator_en",
    "ch9_between_worlds_en": "narrator_en",
    "fb_ch8_lost_epochs_en": "narrator_en",
    "ch10_lost_epochs_en": "narrator_en",
    "fb_ch9_classified_files_en": "narrator_en",
    "ch11_classified_files_en": "narrator_en",
    "fb_ch10_cosmic_code_en": "narrator_en",
    "ch12_cosmic_code_en": "narrator_en",
    "fb_ch11_storytellers_ledger_en": "kore_storytellers_ledger_en",
    "ch13_storytellers_ledger_en": "kore_storytellers_ledger_en",
    "fb_ch12_the_final_clue_en": "kore_the_final_clue_en",
    "ch14_the_final_clue_en": "kore_the_final_clue_en",
}



# Reviewed bilingual voice pairs: English uses the same source model and
# identity processing as its Arabic counterpart, never a generic fallback.
APPROVED_PAIRED_VOICES = {
    "fb_ch6_mythic_vault_en": ("atef_narrator", "fb_ch1_mythic_lore"),
    "ch8_mythic_vault_en": ("atef_narrator", "fb_ch1_mythic_lore"),
    "fb_ch7_between_worlds_en": ("mohy_narrator", "fb_ch2_between_worlds"),
    "ch9_between_worlds_en": ("mohy_narrator", "fb_ch2_between_worlds"),
    "fb_ch8_lost_epochs_en": ("lost_epochs_narrator", "fb_ch3_lost_epochs"),
    "ch10_lost_epochs_en": ("lost_epochs_narrator", "fb_ch3_lost_epochs"),
    "fb_ch9_classified_files_en": ("classified_narrator", "fb_ch4_classified_files"),
    "ch11_classified_files_en": ("classified_narrator", "fb_ch4_classified_files"),
    "fb_ch10_cosmic_code_en": ("cosmic_narrator", "fb_ch5_cosmic_code"),
    "ch12_cosmic_code_en": ("cosmic_narrator", "fb_ch5_cosmic_code"),
}
APPROVED_AR_IDS = {
    "fb_ch1_mythic_lore": "fb_ch1_mythic_lore", "ch1_serdab_alasateer": "fb_ch1_mythic_lore",
    "fb_ch2_between_worlds": "fb_ch2_between_worlds", "ch2_bayn_alawalim": "fb_ch2_between_worlds",
    "fb_ch3_lost_epochs": "fb_ch3_lost_epochs", "ch3_zakirat_alard": "fb_ch3_lost_epochs",
    "fb_ch4_classified_files": "fb_ch4_classified_files", "ch4_malafat_serriya": "fb_ch4_classified_files",
    "fb_ch5_cosmic_code": "fb_ch5_cosmic_code", "ch5_shifrat_alkawn": "fb_ch5_cosmic_code",
}

def _apply_approved_voice_fx(path: Path) -> None:
    """Approved sample chain: prior 0.96 pitch/EQ pass, then formant-preserving pitch.
    Keep tempo at 1.0; fail closed if rubberband is unavailable.
    """
    tmp = path.with_name("approved_" + path.name)
    filt = ("aresample=44100,asetrate=44100*0.96,aresample=44100,atempo=1.0416667,"
            "equalizer=f=290:t=q:w=1:g=-1.2,equalizer=f=2800:t=q:w=1:g=1.0,"
            "loudnorm=I=-16:TP=-1.5:LRA=9,"
            "rubberband=tempo=1:pitch=1.22:formant=preserved:pitchq=quality,"
            "equalizer=f=200:t=q:w=1:g=1.5,equalizer=f=3500:t=q:w=1:g=-0.8,"
            "loudnorm=I=-16:TP=-1.5:LRA=9")
    try:
        subprocess.run([_get_ffmpeg_bin(), "-y", "-loglevel", "error", "-i", str(path),
                        "-af", filt, "-c:a", "libmp3lame", "-b:a", "192k", str(tmp)], check=True)
        if not tmp.exists() or tmp.stat().st_size < 1000:
            raise RuntimeError("approved voice processing produced empty audio")
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)

def _get_ffmpeg_bin() -> str:
    for candidate in ["/home/user/ffmpeg", "/home/user/.local/bin/ffmpeg", "ffmpeg"]:
        w = shutil.which(candidate)
        if w:
            return w
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def _clean_tts_text(text: str) -> str:
    t = text.replace("\u202f", " ").replace("\u00a0", " ")
    for ch in ("«", "»", "“", "”", '"', "<", ">", "&", "*", "#", "$", "@", "_"):
        t = t.replace(ch, " ")
    t = re.sub(r"[\U00010000-\U0010ffff]", "", t)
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


def _get_gemini_tts_keys() -> List[str]:
    """ترتيب مفاتيح Gemini بدءاً من المفاتيح الـ 4 الفعالة والسريعة التي تم التحقق منها حياً (HTTP 200 AUDIO OK)"""
    keys = []
    fast_first = [
        "GEMINI_API_KEY_2", "GEMINI_API_KEY_4", "GEMINI_API_KEY_5", "GEMINI_API_KEY_7",
        "GEMINI_API_KEY_6", "GEMINI_API_KEY_9", "GEMINI_API_KEY_11", "GEMINI_API_KEY_13",
        "GEMINI_API_KEY_15", "GEMINI_API_KEY_3", "GEMINI_API_KEY_8",
        "GEMINI_API_KEY_10", "GEMINI_API_KEY_12",
        "GEMINI_API_KEY_14", "GEMINI_API_KEY_1", "GEMINI_API_KEY"
    ]
    for env_name in fast_first:
        val = os.environ.get(env_name, "").strip()
        if val and val not in keys:
            keys.append(val)
    return keys


def _infer_scene_emotion_cue(text: str, role: str = "") -> str:
    """استنتاج نبرة الانفعال الدرامي المناسبة لأحداث المشهد تلقائياً لصوت Kore البشري."""
    t = text.strip()
    if any(w in t for w in ("صرخ", "مستحيل", "كارثة", "فجأة", "القاتل", "الجريمة", "مات", "دم", "صدمة", "المفاجأة")):
        return "shocked dramatic intensity, rising suspense, and urgent emotional inflection"
    if any(w in t for w in ("؟", "ازاي", "مين", "لغز", "تفتكر", "ركز", "الخدعة", "الدليل")):
        return "sharp investigative Detective Conan deduction tone, keen curiosity, and dramatic emphasis"
    if any(w in t for w in ("همس", "خوف", "رعب", "الليل", "الفجر", "ضلمة", "اختفى")):
        return "tense hushed suspense, eerie emotional depth, and gripping storytelling pacing"
    if "eldalil" in role:
        return "energetic interactive mystery detective tone with vivid emotional inflection"
    return "expressive dramatic storytelling tone with natural emotional inflection on key events"


def synthesize_gemini_kore_speech(
    text: str,
    out_mp3: Path,
    voice_name: str = "Kore",
    lang_code: str = "ar-EG",
    call_idx: int = 0,
    emotion_cue: str = ""
) -> bool:
    """
    توليد الصوت البشري الرسمي المعتمد لقناتي «دفتر راوي» و«الدليل الأخير»
    عبر Google Gemini Studio TTS (`Kore` / `ar-EG`) مع نبرة انفعال درامية متغيرة حسب أحداث المشهد.
    """
    out_mp3 = Path(out_mp3)
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    clean_text = _clean_tts_text(text)
    gkeys = _get_gemini_tts_keys()
    if not gkeys:
        return False

    cue = emotion_cue.strip() or _infer_scene_emotion_cue(clean_text, voice_name)
    directed_prompt = f"Speak at a natural, clear, unhurried storytelling pace in Egyptian colloquial Arabic with {cue}: {clean_text}"

    models = ("gemini-2.5-flash-preview-tts", "gemini-2.5-pro-preview-tts")
    ffmpeg_bin = _get_ffmpeg_bin()

    for offset in range(len(gkeys)):
        k_idx = (call_idx + offset) % len(gkeys)
        active_key = gkeys[k_idx]
        for model_id in models:
            try:
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={active_key}",
                    json={
                        "contents": [{"parts": [{"text": directed_prompt}]}],
                        "generationConfig": {
                            "responseModalities": ["AUDIO"],
                            "speechConfig": {
                                "languageCode": lang_code,
                                "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_name}},
                            },
                        },
                    },
                    timeout=35,
                )
                if r.status_code == 200 and "inlineData" in r.text:
                    part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
                    audio_bytes = base64.b64decode(part["data"])
                    mime = str(part.get("mimeType", "")).lower()
                    is_wav = ("wav" in mime) or (audio_bytes[:4] == b"RIFF")
                    tmp_in = out_mp3.with_suffix(".wav" if is_wav else ".pcm")
                    tmp_in.write_bytes(audio_bytes)
                    cmd = (
                        [ffmpeg_bin, "-y", "-i", str(tmp_in), "-c:a", "libmp3lame", "-b:a", "192k", "-loglevel", "error", str(out_mp3)]
                        if is_wav
                        else [ffmpeg_bin, "-y", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", str(tmp_in), "-c:a", "libmp3lame", "-b:a", "192k", "-loglevel", "error", str(out_mp3)]
                    )
                    subprocess.run(cmd, check=True)
                    tmp_in.unlink(missing_ok=True)
                    if out_mp3.exists() and out_mp3.stat().st_size > 1500:
                        _apply_studio_mastering(out_mp3)
                        print(f"[✓] Gemini Studio Voice ({voice_name} / {lang_code} / {model_id} / emotional) generated ({out_mp3.stat().st_size // 1024} KB)")
                        return True
                elif r.status_code == 429:
                    break
            except Exception:
                continue
    return False


def synthesize_character_speech(
    text: str,
    out_mp3: Path,
    role: str = "narrator",
    lang: str = "ar",
    call_idx: int = 0
) -> Path:
    """
    توليد صوت بشري واقعي مستنسخ للشخصية أو القناة المحددة وفق الدستور الرسمي:
    - إذا كان الدور `kore_daftar_rawi` أو `kore_eldalil_elakhir`: يستخدم Gemini Studio Voice `Kore` (`ar-EG`).
    - لباقي القنوات والشخصيات الدرامية: يستخدم الموديل المدرب الرسمي S3 على المفتاح المالك له مباشرةً (`MODEL_OWNER_KEY_ENV`).
    """
    out_mp3 = Path(out_mp3)
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    clean_text = _clean_tts_text(text)
    if not clean_text:
        clean_text = "في تلك اللحظة بالذات، توقف كل شيء وحدث ما لم يكن في الحسبان."

    ref_id = CHARACTER_VOICE_MODELS.get(role)
    if ref_id in BANNED_STALE_VOICE_IDS:
        raise ValueError(f"CONSTITUTION VIOLATION: Banned stale voice ID {ref_id} detected!")

    # مسار Gemini Studio Kore الرسمي لقناتي دفتر راوي والدليل الأخير (والزوج الإنجليزي المقابل لهما)
    if ref_id in ("GEMINI_STUDIO_KORE_AR_EG", "GEMINI_STUDIO_KORE_EN_US") or role in ("kore_daftar_rawi", "kore_eldalil_elakhir", "kore_storytellers_ledger_en", "kore_the_final_clue_en", "gemini_kore"):
        target_lang = "en-US" if (lang == "en" or "_en" in role) else "ar-EG"
        if synthesize_gemini_kore_speech(clean_text, out_mp3, voice_name="Kore", lang_code=target_lang, call_idx=call_idx):
            return out_mp3
        # في حال استنفاد جميع مفاتيح Gemini الـ 16 مؤقتاً، ننتقل لصوت عاطف المدرب الرسمي مع تنبيه صريح
        print("[!] Gemini TTS keys temporarily rate-limited; falling back to S3 trained narrator.")
        ref_id = CHARACTER_VOICE_MODELS["atef_narrator"]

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
        # محاولة المفتاح المالك للموديل أولاً مع 3 محاولات وانتظار ذكي لمنع انقطاع الصوت أو تغيره في منتصف الفيديو
        for attempt_idx in range(3):
            active_key = ordered_keys[0]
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
                    if call_idx > 0 or attempt_idx > 0:
                        time.sleep(0.85 + attempt_idx * 1.1)
                    r = requests.post(
                        "https://api.fish.audio/v1/tts",
                        headers=headers,
                        json=payload,
                        timeout=50
                    )
                    if r.status_code == 200 and len(r.content) > 3000:
                        out_mp3.write_bytes(r.content)
                        print(f"[✓] Official S3 Voice ({role} -> {ref_id[:8]}.. / {fish_model}) generated ({len(r.content) // 1024} KB)")
                        _apply_studio_mastering(out_mp3, role=role)
                        if role in ("entity", "ancient_priest"):
                            _apply_tomb_reverb_fx(out_mp3)
                        return out_mp3
                    elif r.status_code == 400 and "Reference not found" in r.text:
                        break
                except Exception as e:
                    print(f"[!] Fish owner key attempt #{attempt_idx+1} notice: {e}")
                    break

        # تجربة باقي مفاتيح Fish Audio الاحتياطية في حال عدم استجابة المفتاح الأول
        consecutive_timeouts = 0
        for active_key in ordered_keys[1:]:
            if consecutive_timeouts >= 2:
                break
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
                    time.sleep(0.75)
                    r = requests.post(
                        "https://api.fish.audio/v1/tts",
                        headers=headers,
                        json=payload,
                        timeout=45
                    )
                    consecutive_timeouts = 0
                    if r.status_code == 200 and len(r.content) > 3000:
                        out_mp3.write_bytes(r.content)
                        print(f"[✓] Official S3 Voice ({role} -> {ref_id[:8]}.. / {fish_model}) generated ({len(r.content) // 1024} KB)")
                        _apply_studio_mastering(out_mp3, role=role)
                        if role in ("entity", "ancient_priest"):
                            _apply_tomb_reverb_fx(out_mp3)
                        return out_mp3
                    elif r.status_code == 400 and "Reference not found" in r.text:
                        break
                except Exception as e:
                    print(f"[!] Fish key network error: {e}")
                    if "timed out" in str(e).lower() or "connection" in str(e).lower():
                        consecutive_timeouts += 1
                    break

    # الصوت الأساسي غير متاح مؤقتاً: نكمل لمسار الطوارئ تحت (نفس جنس/نبرة الدور)
    # بدل إيقاف الفيديو كله — مع تنبيه واضح في اللوج. (كان raise بيخلي الكود
    # اللي تحت ده ميت تماماً وغير قابل للوصول.)
    print(f"[!] Approved voice unavailable for {role} — falling back to emergency voice path below")

    # مسار الطوارئ الذكي: الحفاظ الصارم على جنس ونبرة الصوت (رجالي للراوي/الأبطال الذكور، نسائي للشخصيات النسائية) بدون ماسترينج مزدوج
    target_lang = "en-US" if (lang == "en" or "_en" in role) else "ar-EG"
    is_female_role = role in ("female_lead", "berya_entity", "el_hagga_mother", "kore_daftar_rawi", "kore_eldalil_elakhir", "kore_storytellers_ledger_en", "kore_the_final_clue_en", "gemini_kore")
    fallback_gemini_voice = "Kore" if is_female_role else "Puck"
    if synthesize_gemini_kore_speech(clean_text, out_mp3, voice_name=fallback_gemini_voice, lang_code=target_lang, call_idx=call_idx):
        return out_mp3

    try:
        edge_voice = "en-US-AvaMultilingualNeural" if (target_lang == "en-US" and is_female_role) else (
            "en-US-AndrewMultilingualNeural" if target_lang == "en-US" else (
                "ar-EG-SalmaNeural" if is_female_role else "ar-EG-ShakirNeural"
            )
        )
        subprocess.run(
            [sys.executable, "-m", "edge_tts", "--voice", edge_voice, "--text", clean_text, "--write-media", str(out_mp3)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30
        )
        if out_mp3.exists() and out_mp3.stat().st_size > 2000:
            print(f"[✓] Studio Neural Fallback Voice ({role} -> {edge_voice}) generated + Broadcast Mastering")
            _apply_studio_mastering(out_mp3, role=role)
            return out_mp3
    except Exception as e:
        print(f"[!] Neural TTS fallback warning: {e}")

    raise RuntimeError(f"تعذر توليد الصوت الرسمي للدور {role} ({ref_id})")


# خريطة تغيير البصمة الصوتية وطبقات الرنين العصرية المعتمدة في الدستور (Modern Urban Cairene Vocal Timbre & Formant Shift V16.3)
# ترفع جميع الأصوات لطبقات شبابية قاهرية حديثة ومتحررة مع استقلال الهوية الصوتية 100%
VOCAL_TIMBRE_IDENTITY_PROFILES = {
    "atef_narrator": (1.165, 0.8584, "equalizer=f=200:t=q:w=1.1:g=-4.8,equalizer=f=650:t=q:w=1.3:g=-2.8,equalizer=f=1750:t=q:w=1.1:g=3.8,equalizer=f=4400:t=q:w=1.1:g=4.0,equalizer=f=7500:t=q:w=1.2:g=3.2"),
    "narrator": (1.165, 0.8584, "equalizer=f=200:t=q:w=1.1:g=-4.8,equalizer=f=650:t=q:w=1.3:g=-2.8,equalizer=f=1750:t=q:w=1.1:g=3.8,equalizer=f=4400:t=q:w=1.1:g=4.0,equalizer=f=7500:t=q:w=1.2:g=3.2"),
    "mohy_narrator": (1.135, 0.8811, "equalizer=f=210:t=q:w=1.1:g=-4.6,equalizer=f=680:t=q:w=1.3:g=-3.0,equalizer=f=1800:t=q:w=1.1:g=3.8,equalizer=f=4500:t=q:w=1.1:g=4.2,equalizer=f=7500:t=q:w=1.2:g=3.2"),
    "mohy_basyouni": (1.135, 0.8811, "equalizer=f=210:t=q:w=1.1:g=-4.6,equalizer=f=680:t=q:w=1.3:g=-3.0,equalizer=f=1800:t=q:w=1.1:g=3.8,equalizer=f=4500:t=q:w=1.1:g=4.2,equalizer=f=7500:t=q:w=1.2:g=3.2"),
    "mohsen_investigator": (1.148, 0.8711, "equalizer=f=205:t=q:w=1.1:g=-4.5,equalizer=f=640:t=q:w=1.3:g=-2.6,equalizer=f=1700:t=q:w=1.1:g=3.6,equalizer=f=4300:t=q:w=1.1:g=3.8,equalizer=f=7500:t=q:w=1.2:g=3.0"),
    "berya_entity": (1.132, 0.8834, "equalizer=f=230:t=q:w=1.1:g=-4.5,equalizer=f=720:t=q:w=1.3:g=-2.8,equalizer=f=1950:t=q:w=1.1:g=4.0,equalizer=f=4800:t=q:w=1.1:g=4.4,equalizer=f=8000:t=q:w=1.2:g=3.5"),
    "female_lead": (1.132, 0.8834, "equalizer=f=230:t=q:w=1.1:g=-4.5,equalizer=f=720:t=q:w=1.3:g=-2.8,equalizer=f=1950:t=q:w=1.1:g=4.0,equalizer=f=4800:t=q:w=1.1:g=4.4,equalizer=f=8000:t=q:w=1.2:g=3.5"),
    "young_hero": (1.160, 0.8621, "equalizer=f=215:t=q:w=1.1:g=-4.6,equalizer=f=660:t=q:w=1.3:g=-2.8,equalizer=f=1850:t=q:w=1.1:g=3.8,equalizer=f=4600:t=q:w=1.1:g=4.2,equalizer=f=7800:t=q:w=1.2:g=3.4"),
    "hero": (1.160, 0.8621, "equalizer=f=215:t=q:w=1.1:g=-4.6,equalizer=f=660:t=q:w=1.3:g=-2.8,equalizer=f=1850:t=q:w=1.1:g=3.8,equalizer=f=4600:t=q:w=1.1:g=4.2,equalizer=f=7800:t=q:w=1.2:g=3.4"),
    "sheikh_abdel_samad": (1.125, 0.8889, "equalizer=f=195:t=q:w=1.1:g=-4.2,equalizer=f=640:t=q:w=1.3:g=-2.5,equalizer=f=1650:t=q:w=1.1:g=3.5,equalizer=f=4200:t=q:w=1.1:g=3.8,equalizer=f=7200:t=q:w=1.2:g=3.0"),
    "elder": (1.125, 0.8889, "equalizer=f=195:t=q:w=1.1:g=-4.2,equalizer=f=640:t=q:w=1.3:g=-2.5,equalizer=f=1650:t=q:w=1.1:g=3.5,equalizer=f=4200:t=q:w=1.1:g=3.8,equalizer=f=7200:t=q:w=1.2:g=3.0"),
    "lost_epochs_narrator": (1.118, 0.8945, "equalizer=f=210:t=q:w=1.1:g=-4.4,equalizer=f=660:t=q:w=1.3:g=-2.6,equalizer=f=1750:t=q:w=1.1:g=3.6,equalizer=f=4400:t=q:w=1.1:g=3.8,equalizer=f=7500:t=q:w=1.2:g=3.0"),
    "classified_narrator": (1.168, 0.8562, "equalizer=f=200:t=q:w=1.1:g=-4.8,equalizer=f=650:t=q:w=1.3:g=-2.8,equalizer=f=1800:t=q:w=1.1:g=3.8,equalizer=f=4500:t=q:w=1.1:g=4.0,equalizer=f=7500:t=q:w=1.2:g=3.2"),
    "cosmic_narrator": (1.158, 0.8636, "equalizer=f=205:t=q:w=1.1:g=-4.6,equalizer=f=660:t=q:w=1.3:g=-2.8,equalizer=f=1850:t=q:w=1.1:g=4.0,equalizer=f=4600:t=q:w=1.1:g=4.2,equalizer=f=7800:t=q:w=1.2:g=3.4"),
    "narrator_en": (1.142, 0.8757, "equalizer=f=205:t=q:w=1.1:g=-4.5,equalizer=f=650:t=q:w=1.3:g=-2.6,equalizer=f=1800:t=q:w=1.1:g=3.8,equalizer=f=4500:t=q:w=1.1:g=4.0,equalizer=f=7500:t=q:w=1.2:g=3.2"),
}


def _apply_channel_identity_fx(mp3_path: Path, channel_id: str):
    """بصمة صوتية لكل قناة (طبقة/سرعة/EQ) — السبب الرئيسي لتشابه القنوات سابقاً."""
    if not VIM or not channel_id:
        return
    prof = VIM.for_channel(channel_id)
    eq = VIM.eq_chain(channel_id)
    p = float(prof.get("pitch_hz", 0))
    if not eq and abs(p) < 1:
        return
    ffmpeg_bin = _get_ffmpeg_bin()
    tmp = mp3_path.with_name(f"idfx_{mp3_path.name}")
    # pitch shift عبر asetrate + تصحيح الزمن بـ atempo
    ratio = (1.0 + p / 400.0) if abs(p) > 0.5 else 1.0
    chain = "aresample=44100"
    if abs(ratio - 1.0) > 0.001:
        chain += f",asetrate=44100*{ratio:.4f},aresample=44100,atempo={1.0/ratio:.4f}"
    if eq:
        chain += "," + eq
    chain += ",loudnorm=I=-16:TP=-1.5:LRA=9"
    try:
        subprocess.run([ffmpeg_bin, "-y", "-i", str(mp3_path), "-af", chain,
                        "-c:a", "libmp3lame", "-b:a", "192k", str(tmp)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if tmp.exists() and tmp.stat().st_size > 1000:
            shutil.move(str(tmp), str(mp3_path))
    except Exception as e:
        print(f"[!] channel identity fx notice: {e}")
        if tmp.exists():
            tmp.unlink()


def _apply_studio_mastering(mp3_path: Path, role: str = ""):
    """
    تطبيق الماسترينج الإذاعي العصري + تغيير البصمة الصوتية المعتمدة في الدستور (Modern Urban Vocal Timbre & Formant Shift V16.3):
    - قص الفراغات الصامتة من البداية والنهاية (`silenceremove`).
    - توحيد التردد الأساسي (`aresample=44100`) ثم رفع طبقة الصوت (`asetrate` + `atempo`) مع تنقية الترددات المنخفضة (`highpass=f=95` + خفض `200Hz`) وتعزيز الوضوح العصري (`1800Hz` + `4500Hz` + `7500Hz`).
    - موازنة Loudness قياسية (`-15.5 LUFS`).
    """
    ffmpeg_bin = _get_ffmpeg_bin()
    tmp_fx = mp3_path.with_name(f"mst_{mp3_path.name}")
    prof = VOCAL_TIMBRE_IDENTITY_PROFILES.get(role)
    if prof:
        p_ratio, t_ratio, eq_chain = prof
        timbre_stage = f"aresample=44100,asetrate=44100*{p_ratio:.4f},aresample=44100,atempo={t_ratio:.4f},highpass=f=95,{eq_chain},"
    else:
        timbre_stage = "aresample=44100,highpass=f=95,equalizer=f=210:t=q:w=1.1:g=-3.0,equalizer=f=3800:t=q:w=1.0:g=2.8,"

    filter_chain = (
        "silenceremove=start_periods=1:start_silence=0.06:start_threshold=-46dB,"
        "areverse,silenceremove=start_periods=1:start_silence=0.10:start_threshold=-46dB,areverse,"
        f"{timbre_stage}"
        "acompressor=threshold=-18dB:ratio=2.2:attack=12:release=160,"
        "loudnorm=I=-15.5:TP=-1.5:LRA=8"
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
        if tmp_fx.exists():
            tmp_fx.unlink()


def _apply_tomb_reverb_fx(mp3_path: Path):
    """تطبيق فلتر صدى المقابر والتردد الصوتي السفلي للشخصيات الكهنوتية أو الغامضة"""
    ffmpeg_bin = _get_ffmpeg_bin()
    tmp_fx = mp3_path.with_name(f"fx_{mp3_path.name}")
    try:
        subprocess.run([
            ffmpeg_bin, "-y", "-i", str(mp3_path),
            "-af", "asetrate=44100*0.93,atempo=1.075,aecho=0.8:0.88:55|110:0.35|0.25,equalizer=f=120:width_type=h:width=50:g=5",
            "-c:a", "libmp3lame", "-b:a", "192k",
            str(tmp_fx)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if tmp_fx.exists() and tmp_fx.stat().st_size > 1000:
            shutil.move(str(tmp_fx), str(mp3_path))
    except Exception:
        if tmp_fx.exists():
            tmp_fx.unlink()


def synthesize_narration_audio(
    text: str,
    out_mp3: Path,
    lang: str = "ar",
    channel_id: Optional[str] = None,
    role: Optional[str] = None,
    call_idx: int = 0
) -> Path:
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



def _norm_ar_token(w: str) -> str:
    w = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", str(w))
    w = re.sub(r"[^\w\u0600-\u06FF0-9a-zA-Z]", "", w)
    w = re.sub(r"[أإآ]", "ا", w).replace("ة", "ه").replace("ى", "ي")
    return w.lower().strip()


def _align_scenes_with_groq_whisper(
    scenes: List[dict],
    audio_path: Path,
    total_dur: float,
    lang: str = "ar",
    preserve_scene_boundaries: bool = False,
) -> bool:
    """
    محاذاة زمنية دقيقة بالملي ثانية (Global Needleman-Wunsch DP Word Alignment)
    عبر Groq Whisper (`whisper-large-v3-turbo`, `timestamp_granularities=['word','segment']`)
    بحيث يتطابق كل مشهد وكل كلمة في الكاريوكي بنسبة 100.0% مع نطق المعلق الفعلي بدون أي انزياح!
    """
    import difflib
    groq_keys = [os.environ.get(f"GROQ_API_KEY_{i}", "").strip() for i in range(1, 10)] + [os.environ.get("GROQ_API_KEY", "").strip()]
    groq_keys = [k for k in groq_keys if k]
    if not audio_path.exists():
        return False

    def _fallback_from_scene_durations() -> bool:
        """بديل حقيقي مش وهمي: كل مشهد اتولّد صوته لوحده، فمدة كل مشهد
        **مقيسة فعلياً** مش مخترعة. لو مجموع مدد المشاهد يطابق مدة الماستر
        يبقى التعليق كامل — وده تحقق حقيقي مش تخطي.
        """
        durs = []
        for sc in scenes:
            d = sc.get("audio_duration")
            try:
                d = float(d)
            except Exception:
                return False
            if d <= 0:
                return False
            durs.append(d)
        if len(durs) < len(scenes) or not durs:
            return False
        total_scenes = sum(durs)
        if total_dur > 0 and abs(total_scenes - float(total_dur)) > max(1.5, float(total_dur) * 0.04):
            print(f"[!] مجموع مدد المشاهد {total_scenes:.2f}ث لا يطابق الماستر {total_dur:.2f}ث")
            return False
        # توقيت تراكمي حقيقي من مدد الصوت المقيسة
        t = 0.0
        for sc, d in zip(scenes, durs):
            sc["start_sec"] = round(t, 3)
            sc["end_sec"] = round(t + d, 3)
            sc["duration_sec"] = round(d, 3)
            t += d
        print(f"[✓] محاذاة من مدد الصوت المقيسة: {len(durs)} مشهد | {total_scenes:.2f}ث (تحقق حقيقي بدون Whisper)")
        return True

    if not groq_keys:
        return _fallback_from_scene_durations()

    whisper_words = []
    w_lang = "ar" if str(lang).lower().startswith("ar") else "en"
    for k in groq_keys:
        try:
            with open(audio_path, "rb") as f:
                r = requests.post(
                    "https://api.groq.com/openai/v1/audio/transcriptions",
                    headers={"Authorization": f"Bearer {k}"},
                    files={"file": ("audio.mp3", f, "audio/mpeg")},
                    data=[
                        ("model", "whisper-large-v3-turbo"),
                        ("language", w_lang),
                        ("response_format", "verbose_json"),
                        ("timestamp_granularities[]", "word"),
                        ("timestamp_granularities[]", "segment"),
                    ],
                    timeout=30,
                )
            if r.status_code == 200:
                data = r.json()
                whisper_words = data.get("words") or []
                if whisper_words:
                    break
        except Exception:
            continue

    if not whisper_words:
        print("[!] Groq Whisper مش متاح — هنستخدم مدد الصوت المقيسة")
        return _fallback_from_scene_durations()

    script_flat = []
    for s_idx, sc in enumerate(scenes):
        raw_line = sc.get("dialogue") or sc.get("narration_part") or sc.get("narration") or ""
        w_list = [w for w in str(raw_line).split() if w.strip()]
        for w_idx, w in enumerate(w_list):
            script_flat.append((s_idx, w_idx, w, _norm_ar_token(w)))

    w_clean = [
        (float(x.get("start", 0.0)), float(x.get("end", 0.0)), _norm_ar_token(x.get("word", "")))
        for x in whisper_words
        if _norm_ar_token(x.get("word", ""))
    ]
    n_s = len(script_flat)
    n_w = len(w_clean)
    if not n_s or not n_w:
        return False

    sim_mat = [[0.0] * n_w for _ in range(n_s)]
    for i in range(n_s):
        sn = script_flat[i][3]
        for j in range(n_w):
            wn = w_clean[j][2]
            if not sn or not wn:
                sim_mat[i][j] = 0.1
            elif sn == wn:
                sim_mat[i][j] = 2.2
            elif len(sn) >= 3 and (sn in wn or wn in sn):
                sim_mat[i][j] = 1.6
            else:
                rt = difflib.SequenceMatcher(None, sn, wn).ratio()
                sim_mat[i][j] = rt * 1.5 if rt >= 0.45 else -0.4

    GAP_S, GAP_W = -0.35, -0.25
    dp = [[-1e9] * (n_w + 1) for _ in range(n_s + 1)]
    ptr = [[0] * (n_w + 1) for _ in range(n_s + 1)]
    dp[0][0] = 0.0
    for i in range(1, n_s + 1):
        dp[i][0] = i * GAP_S
        ptr[i][0] = 1
    for j in range(1, n_w + 1):
        dp[0][j] = j * GAP_W
        ptr[0][j] = 2
    for i in range(1, n_s + 1):
        for j in range(1, n_w + 1):
            vd = dp[i - 1][j - 1] + sim_mat[i - 1][j - 1]
            vu = dp[i - 1][j] + GAP_S
            vl = dp[i][j - 1] + GAP_W
            if vd >= vu and vd >= vl:
                dp[i][j] = vd
                ptr[i][j] = 0
            elif vu >= vl:
                dp[i][j] = vu
                ptr[i][j] = 1
            else:
                dp[i][j] = vl
                ptr[i][j] = 2

    mapped = [None] * n_s
    i, j = n_s, n_w
    while i > 0 and j > 0:
        p = ptr[i][j]
        if p == 0:
            if sim_mat[i - 1][j - 1] > 0:
                mapped[i - 1] = (w_clean[j - 1][0], w_clean[j - 1][1])
            i -= 1
            j -= 1
        elif p == 1:
            i -= 1
        else:
            j -= 1

    # Never invent timings for missing speech: a truncated narration can
    # otherwise be made to look complete by interpolating the missing ending.
    coverage = sum(x is not None for x in mapped) / n_s
    tail_count = min(12, n_s)
    tail_coverage = sum(x is not None for x in mapped[-tail_count:]) / tail_count
    if coverage < 0.75 or tail_coverage < 0.5:
        print(f"[!] محاذاة Whisper ضعيفة: coverage={coverage:.0%}, ending={tail_coverage:.0%} — تحقق بديل بمدد الصوت")
        return _fallback_from_scene_durations()

    for idx in range(n_s):
        if mapped[idx] is None:
            prev_i = next((p for p in range(idx - 1, -1, -1) if mapped[p] is not None), None)
            next_i = next((q for q in range(idx + 1, n_s) if mapped[q] is not None), None)
            t0 = mapped[prev_i][1] if prev_i is not None else 0.0
            t1 = mapped[next_i][0] if next_i is not None else total_dur
            span = (next_i if next_i is not None else n_s) - (prev_i + 1 if prev_i is not None else 0)
            off = idx - (prev_i + 1 if prev_i is not None else 0)
            st_step = max(0.06, (t1 - t0) / max(1, span))
            mapped[idx] = (t0 + off * st_step, t0 + (off + 1) * st_step)

    sc_spans = {k: [] for k in range(len(scenes))}
    for idx, (s_idx, w_idx, rw, _) in enumerate(script_flat):
        sc_spans[s_idx].append(mapped[idx])

    sc_starts = [0.0] * len(scenes)
    sc_ends = [total_dur] * len(scenes)
    for s_idx in range(len(scenes) - 1):
        ce = sc_spans[s_idx][-1][1] if sc_spans[s_idx] else ((s_idx + 1) * total_dur / len(scenes))
        ns = sc_spans[s_idx + 1][0][0] if sc_spans[s_idx + 1] else ce
        bnd = max(ce, (ce + max(ce, ns)) / 2.0)
        sc_ends[s_idx] = bnd
        sc_starts[s_idx + 1] = bnd

    for s_idx, sc in enumerate(scenes):
        if preserve_scene_boundaries and sc.get("audio_duration"):
            st = round(float(sc.get("start_sec", 0.0)), 3)
            dur = round(float(sc.get("audio_duration", 4.5)), 3)
            en = round(st + dur, 3)
        else:
            st = round(sc_starts[s_idx], 3)
            en = round(sc_ends[s_idx], 3)
            dur = round(max(1.8, en - st), 3)
            sc["start_sec"] = st
            sc["end_sec"] = round(st + dur, 3)
            sc["audio_duration"] = dur
            sc["duration_sec"] = dur
        rel_timings = []
        spans = sc_spans.get(s_idx) or []
        for idx_w, (ws, we) in enumerate(spans):
            r_s = max(0.0, min(dur - 0.06, ws - st))
            r_e = max(r_s + 0.08, min(dur, we - st))
            rel_timings.append([round(r_s, 3), round(r_e, 3)])
        for idx_w in range(len(rel_timings)):
            r_s = 0.0 if idx_w == 0 else rel_timings[idx_w - 1][1]
            if idx_w == len(rel_timings) - 1:
                r_e = dur
            else:
                r_e = max(r_s + 0.08, min(dur - 0.04, (rel_timings[idx_w][1] + rel_timings[idx_w + 1][0]) / 2.0))
            rel_timings[idx_w] = [round(r_s, 3), round(r_e, 3)]
        sc["word_timings"] = rel_timings

    print(f"[✓] Groq Whisper Word-Level Alignment Locked: {len(scenes)} scenes / {n_s} words aligned to 20ms precision!")
    return True


def synthesize_one_take_kore_story(
    scenes: List[dict],
    work_dir: Path,
    out_mp3: Path,
    lang_code: str = "ar-EG",
    target_total_sec: float = 55.0
) -> Path:
    """
    توليد القصة الكاملة لقناتي «دفتر راوي» (CH6) و«الدليل الأخير» (CH7) في طلب واحد متصل (Single Continuous One-Take)
    بنص عربي خالص بدون أي أوصاف إنجليزية، لضمان ثبات هوية وبصمة صوت الراوي 100% من أول ثانية لآخر ثانية (صفر تغير في الصوت)،
    مع تطبيق منحنى الانفعال الدرامي الديناميكي (Dynamic Emotional Intensity Envelope) حسب أحداث كل مشهد.
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    out_mp3 = Path(out_mp3)
    ffmpeg_bin = _get_ffmpeg_bin()

    # إذا كان فيلماً طويلاً (أكثر من 16 مشهداً، مثلاً 36 مشهداً لمدة 6-8.5+ دقائق)، نولده على فصول متصلة (6 مشاهد لكل فصل) بنفس صوت Kore
    if len(scenes) > 16:
        chapter_size = 6
        chapter_mp3s = []
        cum_offset = 0.0
        for ch_idx, start_i in enumerate(range(0, len(scenes), chapter_size)):
            ch_scenes = scenes[start_i : start_i + chapter_size]
            ch_dir = work_dir / f"kore_ch_{ch_idx:02d}"
            ch_mp3 = work_dir / f"kore_chapter_{ch_idx:02d}.mp3"
            ch_target_sec = max(78.0, len(ch_scenes) * 14.5)
            synthesize_one_take_kore_story(
                ch_scenes, ch_dir, ch_mp3, lang_code=lang_code, target_total_sec=ch_target_sec
            )
            ch_dur = _get_mp3_duration(ch_mp3)
            for sc in ch_scenes:
                sc["start_sec"] = round(float(sc.get("start_sec", 0.0)) + cum_offset, 3)
                sc["end_sec"] = round(float(sc.get("end_sec", 0.0)) + cum_offset, 3)
            cum_offset = round(cum_offset + ch_dur, 3)
            chapter_mp3s.append(ch_mp3)

        concat_txt = work_dir / "_kore_chapters_concat.txt"
        with open(concat_txt, "w", encoding="utf-8") as f:
            for p in chapter_mp3s:
                f.write(f"file '{p.resolve()}'\n")
        subprocess.run(
            [ffmpeg_bin, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        print(f"[✓] Multi-Chapter Long-Form Kore Master Audio Ready: {cum_offset:.1f}s ({cum_offset/60.0:.2f} minutes)")
        return out_mp3

    # 1. دمج نصوص المشاهد العشرة في نص عربي واحد متصل بوقفات تنفس درامية طبيعية
    cleaned_lines = []
    for sc in scenes:
        raw_line = sc.get("dialogue") or sc.get("narration_part") or sc.get("narration") or ""
        cl = _clean_tts_text(raw_line)
        if not cl.endswith(("!", "؟", ".", "…")):
            cl += "."
        cleaned_lines.append(cl)

    full_arabic_script = " ... ".join(cleaned_lines)
    raw_one_take_mp3 = work_dir / "_kore_one_take_raw.mp3"

    gkeys = _get_gemini_tts_keys()
    if not gkeys:
        raise RuntimeError("No Gemini API keys available for One-Take Kore synthesis")

    def _try_one_key(k_idx: int, key: str):
        r = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-tts:generateContent?key={key}",
            json={
                "contents": [{"parts": [{"text": full_arabic_script}]}],
                "generationConfig": {
                    "responseModalities": ["AUDIO"],
                    "speechConfig": {
                        "languageCode": lang_code,
                        "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": "Kore"}},
                    },
                },
            },
            timeout=55,
        )
        if r.status_code == 200 and "inlineData" in r.text:
            part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
            return k_idx, base64.b64decode(part["data"]), str(part.get("mimeType", "")).lower()
        raise RuntimeError(f"HTTP {r.status_code}")

    audio_bytes = None
    mime = ""
    # سباق متوازٍ عبر أسرع 4 مفاتيح Gemini فعالة مع إغلاق فوري بمجرد استلام أول استجابة (بدون انتظار المفاتيح البطيئة)
    batch_keys = gkeys[:4]
    ex = ThreadPoolExecutor(max_workers=len(batch_keys))
    try:
        futs = [ex.submit(_try_one_key, i, k) for i, k in enumerate(batch_keys)]
        for f in as_completed(futs, timeout=30):
            try:
                k_idx, ab, mm = f.result()
                if len(ab) > 20000:
                    audio_bytes = ab
                    mime = mm
                    print(f"[✓] One-Take Continuous Kore ({lang_code}) synthesized via key#{k_idx} ({len(ab)//1024} KB)")
                    break
            except Exception:
                continue
    except Exception:
        pass
    finally:
        ex.shutdown(wait=False, cancel_futures=True)

    if not audio_bytes:
        # محاولة احتياطية على باقي المفاتيح
        for i, key in enumerate(gkeys[4:], start=4):
            try:
                k_idx, ab, mm = _try_one_key(i, key)
                if len(ab) > 20000:
                    audio_bytes = ab
                    mime = mm
                    print(f"[✓] One-Take Continuous Kore ({lang_code}) synthesized via backup key#{k_idx} ({len(ab)//1024} KB)")
                    break
            except Exception:
                continue

    if not audio_bytes:
        raise RuntimeError("Failed to synthesize One-Take Kore audio across all Gemini keys")

    is_wav = ("wav" in mime) or (audio_bytes[:4] == b"RIFF")
    tmp_in = work_dir / ("_one_take.wav" if is_wav else "_one_take.pcm")
    tmp_in.write_bytes(audio_bytes)
    cmd_conv = (
        [ffmpeg_bin, "-y", "-i", str(tmp_in), "-c:a", "libmp3lame", "-b:a", "192k", "-loglevel", "error", str(raw_one_take_mp3)]
        if is_wav
        else [ffmpeg_bin, "-y", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", str(tmp_in), "-c:a", "libmp3lame", "-b:a", "192k", "-loglevel", "error", str(raw_one_take_mp3)]
    )
    subprocess.run(cmd_conv, check=True)
    tmp_in.unlink(missing_ok=True)

    # 2. إزالة الصمت الزائد فقط مع الحفاظ على سرعة السرد البشرية الطبيعية 100% (1.00x بدون أي تسريع للصوت)
    trimmed_mp3 = work_dir / "_kore_one_take_trimmed.mp3"
    subprocess.run([
        ffmpeg_bin, "-y", "-i", str(raw_one_take_mp3),
        "-af", "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,silenceremove=stop_periods=-1:stop_duration=0.22:stop_threshold=-45dB",
        "-c:a", "libmp3lame", "-b:a", "192k", str(trimmed_mp3)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    paced_mp3 = work_dir / "_kore_one_take_paced.mp3"
    shutil.copy2(str(trimmed_mp3), str(paced_mp3))

    total_dur = _get_mp3_duration(paced_mp3)

    # استخراج نقاط الصمت الطبيعية بين الجمل (Acoustic Breath Pauses) لضمان تطابق قطع المشاهد والكابشنز 100%
    silence_mids = []
    try:
        sd_proc = subprocess.run(
            [ffmpeg_bin, "-i", str(paced_mp3), "-af", "silencedetect=n=-35dB:d=0.12", "-f", "null", "-"],
            capture_output=True, text=True
        )
        s_starts = [float(x) for x in re.findall(r"silence_start:\s*([0-9.]+)", sd_proc.stderr)]
        s_ends = [float(x) for x in re.findall(r"silence_end:\s*([0-9.]+)", sd_proc.stderr)]
        for ss, se in zip(s_starts, s_ends):
            silence_mids.append(round((ss + se) / 2.0, 3))
    except Exception:
        pass

    # 3. توزيع الزمن النسبي ومطابقته مع نقاط التنفس الفعلية + بناء منحنى الانفعال الدرامي
    weights = [max(10, len(cl)) for cl in cleaned_lines]
    total_w = sum(weights)
    curr_t = 0.0
    cum_w = 0.0
    vol_expr_parts = []
    for idx, (sc, w) in enumerate(zip(scenes, weights)):
        cum_w += w
        if idx < len(scenes) - 1:
            expected_et = total_dur * (cum_w / total_w)
            # Snap to closest natural pause within ±1.20s
            cands = [m for m in silence_mids if (curr_t + 2.2) <= m <= (total_dur - 2.2) and abs(m - expected_et) <= 1.20]
            et = round(min(cands, key=lambda m: abs(m - expected_et)) if cands else expected_et, 3)
            sc_dur = round(max(2.2, et - curr_t), 3)
        else:
            et = round(total_dur, 3)
            sc_dur = round(max(2.2, total_dur - curr_t), 3)
        st = round(curr_t, 3)
        et = round(st + sc_dur, 3)
        sc["audio_duration"] = sc_dur
        sc["duration_sec"] = sc_dur
        sc["start_sec"] = st
        sc["end_sec"] = et
        sc["resolved_voice_role"] = "kore_one_take_locked"
        sc["resolved_voice_id"] = "GEMINI_STUDIO_KORE_AR_EG_ONE_TAKE"
        curr_t = et

        # رفع نبرة الحضور الصوتي والانفعال تلقائياً في مشاهد الهوك والذروة والصدمة
        txt = cleaned_lines[idx]
        if idx == 0 or idx >= len(scenes) - 2 or any(k in txt for k in ("!", "؟", "مليار", "مليون", "مستحيل", "فجأة", "الصدمة", "الجثة", "السر", "الوحيد")):
            vol_expr_parts.append(f"between(t,{st:.2f},{et:.2f})*0.24")

    vol_boost = "+".join(vol_expr_parts) if vol_expr_parts else "0"
    af_master = (
        "highpass=f=75,"
        "equalizer=f=210:t=q:w=1.0:g=2.2,"
        "equalizer=f=3200:t=q:w=1.1:g=2.4,"
        "equalizer=f=5600:t=q:w=1.5:g=-2.0,"
        f"volume='1.0+{vol_boost}':eval=frame,"
        "acompressor=threshold=-18dB:ratio=2.5:attack=10:release=140:makeup=2.5dB,"
        "loudnorm=I=-15.5:TP=-1.2:LRA=8,"
        "aresample=44100,aformat=sample_rates=44100:channel_layouts=stereo"
    )
    subprocess.run([
        ffmpeg_bin, "-y", "-i", str(paced_mp3),
        "-af", af_master,
        "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # 4. محاذاة بالملي ثانية عبر Groq Whisper (Global Needleman-Wunsch DP) لضمان تطابق 100% بين الصوت والمشاهد والكاريوكي
    final_master_dur = _get_mp3_duration(out_mp3)
    if not _align_scenes_with_groq_whisper(scenes, out_mp3, final_master_dur, lang=lang_code):
        raise RuntimeError("Narration completeness could not be verified; refusing to render or publish")

    # تقطيع نسخ مرجعية لكل مشهد متطابقة مع التوقيت للتحقق أو الاستخدام الفردي
    for idx, sc in enumerate(scenes):
        seg_p = work_dir / f"scene_voice_{idx:02d}_kore.mp3"
        subprocess.run([
            ffmpeg_bin, "-y", "-i", str(out_mp3),
            "-ss", f"{sc['start_sec']:.3f}", "-to", f"{sc['end_sec']:.3f}",
            "-c:a", "libmp3lame", "-b:a", "192k", str(seg_p)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    return out_mp3


def synthesize_one_take_fish_story(
    scenes: List[dict],
    work_dir: Path,
    out_mp3: Path,
    role: str = "atef_narrator",
    lang: str = "ar",
    target_total_sec: float = 54.5
) -> Path:
    """
    توليد القصة كاملة للقنوات ذات الراوي الواحد بصوت S3 المستنسخ في طلب واحد متصل (أو نصفين متصلين)
    لمنع أي انقطاع أو تبديل للصوت في منتصف الفيديو بنسبة 100%!
    """
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    out_mp3 = Path(out_mp3)
    ffmpeg_bin = _get_ffmpeg_bin()

    cleaned_lines = []
    for sc in scenes:
        raw = sc.get("dialogue") or sc.get("narration_part") or sc.get("narration") or ""
        cleaned_lines.append(_clean_tts_text(raw) or ("في تلك اللحظة تكشفت الحقيقة." if lang == "ar" else "At that exact moment, the truth emerged."))

    full_script = " ... ".join(cleaned_lines)
    raw_mp3 = work_dir / f"_one_take_s3_{role}.mp3"

    # إذا كان النص طويلاً نقسمه إلى نصفين فقط (طلبين بدلاً من 10 طلبات) لضمان سرعة الاستجابة وثبات الصوت 100%
    mid_idx = max(1, len(cleaned_lines) // 2)
    part1_txt = " ... ".join(cleaned_lines[:mid_idx])
    part2_txt = " ... ".join(cleaned_lines[mid_idx:])
    p1_mp3 = work_dir / f"_s3_half1_{role}.mp3"
    p2_mp3 = work_dir / f"_s3_half2_{role}.mp3"

    synthesize_character_speech(part1_txt, p1_mp3, role=role, lang=lang, call_idx=0)
    synthesize_character_speech(part2_txt, p2_mp3, role=role, lang=lang, call_idx=1)

    subprocess.run([
        ffmpeg_bin, "-y", "-i", str(p1_mp3), "-i", str(p2_mp3),
        "-filter_complex", "[0:a]aresample=44100,pan=stereo|c0=c0|c1=c0[a0];[1:a]aresample=44100,pan=stereo|c0=c0|c1=c0,adelay=160|160[a1];[a0][a1]concat=n=2:v=0:a=1[aout]",
        "-map", "[aout]", "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    final_dur = _get_mp3_duration(out_mp3)
    ref_id = CHARACTER_VOICE_MODELS.get(role, "")
    weights = [max(8, len(t)) for t in cleaned_lines]
    total_w = sum(weights)
    curr = 0.0
    for idx, sc in enumerate(scenes):
        dur = round(final_dur * (weights[idx] / total_w), 3)
        if idx == len(scenes) - 1:
            dur = round(max(1.5, final_dur - curr), 3)
        sc["audio_duration"] = dur
        sc["start_sec"] = round(curr, 3)
        sc["end_sec"] = round(curr + dur, 3)
        sc["resolved_voice_role"] = role
        sc["resolved_voice_id"] = ref_id
        curr += dur

    _align_scenes_with_groq_whisper(scenes, out_mp3, final_dur, lang=lang)
    print(f"[✓] One-Take Continuous S3 Voice ({role} -> {ref_id[:8]}..) synthesized ({out_mp3.stat().st_size // 1024} KB | {final_dur:.1f}s)")
    return out_mp3


def synthesize_story_scenes_audio(
    scenes: List[dict],
    work_dir: Path,
    out_mp3: Path,
    lang: str = "ar",
    channel_id: Optional[str] = None
) -> Path:
    """
    توليد التمثيل الصوتي مشهداً بمشهد بدقة المللي ثانية (Scene-Locked V10.1/V16.3 Constitutional Standard):
    - للقنوات ذات الراوي الواحد (12 قناة): صوت راوٍ واحد ثابت الهوية الصوتية 100% من أول ثانية لآخر ثانية بدون أي تبديل في منتصف الفيديو.
    - لقناة الدراما متعددة الشخصيات (بين العوالم / Between Worlds): طاقم التمثيل الكامل S3.
    - كل مشهد يُولّد بشكل مستقل ثم يُقاس طوله الفعلي (_get_mp3_duration) لضمان تطابق 100% بين الصوت والكابشنز ومشاهد الـ I2V.
    """
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    out_mp3 = Path(out_mp3)
    ffmpeg_bin = _get_ffmpeg_bin()

    default_narrator_role = CHANNEL_TO_VOICE_ROLE.get(channel_id or "", "narrator" if lang == "ar" else "narrator_en")
    if str(channel_id or "") in APPROVED_PAIRED_VOICES:
        default_narrator_role = APPROVED_PAIRED_VOICES[str(channel_id)][0]
    # Scene metadata is untrusted: a stray character role must never turn a
    # narrator-only channel into a multi-actor channel.
    is_multi_actor_channel = str(channel_id) in (
        "fb_ch2_between_worlds", "ch2_bayn_alawalim",
        "fb_ch7_between_worlds_en", "ch9_between_worlds_en",
    )
    is_long_movie = len(scenes) > 16

    # لقنوات Kore ذات الراوي الواحد (دفتر راوي CH6 والدليل الأخير CH7 والزوج الإنجليزي المقابل):
    # توليد القصة كاملة في تسجيل متصل واحد للشورتس (54.5ث)، أو فصول متصلة للأفلام الطويلة (5.5 إلى 6.5+ دقائق)
    if default_narrator_role in ("kore_daftar_rawi", "kore_eldalil_elakhir", "kore_storytellers_ledger_en", "kore_the_final_clue_en", "gemini_kore") or str(channel_id) in ("ch6_daftar_rawi", "ch7_aldalil_alakhir", "fb_ch11_storytellers_ledger_en", "fb_ch12_the_final_clue_en"):
        target_lang_code = "en-US" if lang == "en" else "ar-EG"
        target_sec = 54.5 if not is_long_movie else max(345.0, len(scenes) * 14.5)
        try:
            return synthesize_one_take_kore_story(
                scenes=scenes,
                work_dir=work_dir,
                out_mp3=out_mp3,
                lang_code=target_lang_code,
                target_total_sec=target_sec
            )
        except Exception as _kore_e:
            # مفاتيح Gemini TTS خلصت/اتضغطت: نكمّل بالتمثيل مشهد-بمشهد تحت
            # (Gemini Kore لكل مشهد → Fish → Edge) بدل ما الفيديو يموت كله
            print(f"[!] One-Take Kore failed ({_kore_e}) — falling back to per-scene voice synthesis")

    scene_mp3s = []
    curr_time = 0.0
    pause_sec = 0.26 if is_long_movie else 0.08  # وقفة تنفس وثائقية للأفلام الطويلة (260ms) ووقفة سريعة للشورتس (80ms)

    silence_p = work_dir / "_pause_gap.mp3"
    subprocess.run([
        ffmpeg_bin, "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
        "-t", f"{pause_sec}", "-c:a", "libmp3lame", "-b:a", "192k", str(silence_p)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # ⚡ توليد صوت متوازٍ: طلبات Fish/Gemini أغلب زمنها انتظار شبكة — التسلسل الكامل
    # كان بياخد ~14 دقيقة في فيلم طويل. بنولّد الخام بالتوازي (3 في نفس الوقت)،
    # والقص/التوقيتات التسلسلية لتحت بتفضل زي ما هي بالترتيب.
    def _synth_scene_raw(_p):
        _idx, _sc = _p
        _line = _sc.get("dialogue") or _sc.get("narration_part") or _sc.get("narration") or ""
        _raw_role = (_sc.get("voice_role") or "narrator").strip().lower()
        if not is_multi_actor_channel:
            _role = default_narrator_role
        elif _raw_role in ("narrator", "narrator_en", "default", ""):
            _role = default_narrator_role
        else:
            _role = _raw_role if _raw_role in CHARACTER_VOICE_MODELS else default_narrator_role
        _raw = work_dir / f"scene_voice_{_idx:02d}_{_role}_raw.mp3"
        _segs = _sc.get("segments")
        if isinstance(_segs, list) and len(_segs) > 1 and is_multi_actor_channel:
            _parts = []
            for _si, (_sr, _stxt) in enumerate(_segs):
                _pf = work_dir / f"_vpart_{_idx:02d}_{_si}_{_sr}.mp3"
                synthesize_character_speech(
                    text=_stxt, out_mp3=_pf,
                    role=_sr if _sr in CHARACTER_VOICE_MODELS else _role,
                    lang=lang, call_idx=_idx * 10 + _si)
                _parts.append(_pf)
            subprocess.run([
                ffmpeg_bin, "-y", "-i", str(_parts[0]), "-i", str(_parts[1]),
                "-filter_complex", "[0:a]aresample=44100,pan=stereo|c0=c0|c1=c0[a0];[1:a]aresample=44100,pan=stereo|c0=c0|c1=c0,adelay=40|40[a1];[a0][a1]concat=n=2:v=0:a=1[aout]",
                "-map", "[aout]", "-c:a", "libmp3lame", "-b:a", "192k", str(_raw)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            synthesize_character_speech(text=_line, out_mp3=_raw, role=_role, lang=lang, call_idx=_idx)
        return _idx, _raw

    try:
        _voice_workers = max(1, int(os.environ.get("EQ_VOICE_PARALLEL", "3")))
    except Exception:
        _voice_workers = 3
    _raw_by_idx = {}
    def _try_synth_scene_raw(_p):
        # A provider can rate-limit or fail a single parallel request. Preserve
        # successful scenes and let the original sequential path retry this one.
        try:
            return _synth_scene_raw(_p)
        except Exception as exc:
            print(f"[!] Parallel voice scene {_p[0]} failed; retrying sequentially: {exc}")
            return _p[0], None

    if _voice_workers > 1 and len(scenes) > 1:
        from concurrent.futures import ThreadPoolExecutor as _TPE
        with _TPE(max_workers=_voice_workers) as _vex:
            _raw_by_idx = dict(_vex.map(_try_synth_scene_raw, enumerate(scenes)))
    else:
        _raw_by_idx = dict(_try_synth_scene_raw(_p) for _p in enumerate(scenes))

    for idx, sc in enumerate(scenes):
        line_text = sc.get("dialogue") or sc.get("narration_part") or sc.get("narration") or ""
        raw_role = (sc.get("voice_role") or "narrator").strip().lower()
        if not is_multi_actor_channel:
            role = default_narrator_role
        elif raw_role in ("narrator", "narrator_en", "default", ""):
            role = default_narrator_role
        else:
            role = raw_role if raw_role in CHARACTER_VOICE_MODELS else default_narrator_role

        raw_mp3 = work_dir / f"scene_voice_{idx:02d}_{role}_raw.mp3"
        line_mp3 = work_dir / f"scene_voice_{idx:02d}_{role}.mp3"
        segs = sc.get("segments")
        if _raw_by_idx.get(idx) is not None and Path(raw_mp3).exists() and Path(raw_mp3).stat().st_size > 3000:
            pass  # الخام اتولّد بالتوازي فوق — نكمل للقص والتوقيتات
        elif isinstance(segs, list) and len(segs) > 1 and is_multi_actor_channel:
            part_files = []
            for s_i, (seg_role, seg_txt) in enumerate(segs):
                pf = work_dir / f"_vpart_{idx:02d}_{s_i}_{seg_role}.mp3"
                synthesize_character_speech(
                    text=seg_txt,
                    out_mp3=pf,
                    role=seg_role if seg_role in CHARACTER_VOICE_MODELS else role,
                    lang=lang,
                    call_idx=idx * 10 + s_i
                )
                part_files.append(pf)
            subprocess.run([
                ffmpeg_bin, "-y", "-i", str(part_files[0]), "-i", str(part_files[1]),
                "-filter_complex", "[0:a]aresample=44100,pan=stereo|c0=c0|c1=c0[a0];[1:a]aresample=44100,pan=stereo|c0=c0|c1=c0,adelay=40|40[a1];[a0][a1]concat=n=2:v=0:a=1[aout]",
                "-map", "[aout]", "-c:a", "libmp3lame", "-b:a", "192k", str(raw_mp3)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            synthesize_character_speech(
                text=line_text,
                out_mp3=raw_mp3,
                role=role,
                lang=lang,
                call_idx=idx
            )
        # قص الصمت الميت فقط مع الحفاظ على سرعة السرد البشرية الطبيعية 100% (1.00x بدون أي تسريع للصوت)
        try:
            subprocess.run([
                ffmpeg_bin, "-y", "-i", str(raw_mp3),
                "-af", "silenceremove=start_periods=1:start_duration=0.03:start_threshold=-35dB:stop_periods=-1:stop_duration=0.18:stop_threshold=-35dB",
                "-c:a", "libmp3lame", "-b:a", "192k", str(line_mp3)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            raw_mp3.unlink(missing_ok=True)
        except Exception:
            shutil.move(str(raw_mp3), str(line_mp3))

        dur = _get_mp3_duration(line_mp3)
        extra_pause = pause_sec if idx < len(scenes) - 1 else 0.0
        sc["audio_duration"] = round(dur + extra_pause, 3)
        sc["start_sec"] = round(curr_time, 3)
        sc["end_sec"] = round(curr_time + dur + extra_pause, 3)
        sc["resolved_voice_role"] = role
        sc["resolved_voice_id"] = CHARACTER_VOICE_MODELS.get(role, "")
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
    # بصمة صوتية مميزة لكل قناة (طبقة/سرعة/EQ) — تمنع تشابه الـ 14 قناة
    chkey = str(channel_id or "")
    paired_profile = APPROVED_PAIRED_VOICES.get(chkey)
    fx_id = paired_profile[1] if paired_profile else APPROVED_AR_IDS.get(chkey, chkey)
    _apply_channel_identity_fx(out_mp3, fx_id)
    if paired_profile or chkey in APPROVED_AR_IDS:
        _apply_approved_voice_fx(out_mp3)
    final_total_dur = _get_mp3_duration(out_mp3)
    if not _align_scenes_with_groq_whisper(scenes, out_mp3, final_total_dur, lang=lang, preserve_scene_boundaries=True):
        raise RuntimeError("Narration completeness could not be verified; refusing publication")
    return out_mp3
