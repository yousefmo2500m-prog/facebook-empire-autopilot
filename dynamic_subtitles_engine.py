# -*- coding: utf-8 -*-
"""
محرك الترجمة الحركية الذهبية V2.0 (Dynamic Kinetic Word-by-Word RTL Subtitles Engine)
- يستخرج توقيت الكلمات بالمللي ثانية عبر نموذج Whisper-Large-v3 (Groq API فائقة السرعة < 0.5s).
- يعالج مشكلة انعكاس الكلمات العربية في مكتبة libass عند استخدام أوسمة التغيير الحركي (\fscx114\fscy114).
- الكلمة المنطوقة حالياً تضيء باللون الأصفر الذهبي الفلوري مع تكبير حركي 114% (Pop effect)،
  بينما باقي الكلمات باللون الأبيض الكريستالي بخط Cairo Black (وزن 900).
"""

import os
import re
import requests
from pathlib import Path
from typing import Any, Dict, List

import _env_loader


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



def _ts_to_ass(seconds: float) -> str:
    seconds = max(0.0, float(seconds))
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    sec = seconds % 60
    return f"{h}:{m:02d}:{sec:05.2f}"


def format_ass_rtl_karaoke(chunk: List[str], active_idx: int) -> str:
    """
    بناء سطر الترجمة الحركية (Karaoke) مع تصحيح ترتيب العرض في مكتبة libass للغة العربية (RTL):
    في libass، المقاطع المفصولة بأوسمة تحجيم (\fscx114 مقابل \fscx100) تُرتب من اليسار لليمين،
    بينما الكلمات داخل الوسم الواحد تُرتب من اليمين لليسار بواسطة FriBidi.
    لذلك في النص العربي:
      - المقطع الأيسر = الكلمات التالية (after_words)
      - المقطع الأوسط = الكلمة النشطة الذهبية (active_word)
      - المقطع الأيمن = الكلمات السابقة (before_words)
    """
    if not chunk:
        return ""
    is_ar = _has_arabic(" ".join(str(x) for x in chunk))
    if not is_ar:
        parts = []
        for idx, w in enumerate(chunk):
            if idx == active_idx:
                parts.append(r"{\1c&H0000E5FF&\fscx114\fscy114}" + str(w))
            else:
                parts.append(r"{\1c&H00FFFFFF&\fscx100\fscy100}" + str(w))
        return " ".join(parts)

    before_words = " ".join(str(w) for w in chunk[:active_idx]).strip()
    active_word = str(chunk[active_idx]).strip()
    after_words = " ".join(str(w) for w in chunk[active_idx + 1:]).strip()

    runs = []
    if after_words:
        runs.append(r"{\1c&H00FFFFFF&\fscx100\fscy100}" + after_words)
    if active_word:
        runs.append(r"{\1c&H0000E5FF&\fscx114\fscy114}" + active_word)
    if before_words:
        runs.append(r"{\1c&H00FFFFFF&\fscx100\fscy100}" + before_words)
    return " ".join(runs)


def extract_word_timestamps(audio_path: Path) -> List[Dict[str, Any]]:
    """استخراج مصفوفة الكلمات وتوقيتاتها بالمللي ثانية عبر Groq Whisper API مع تناوب المفاتيح"""
    groq_keys = []
    for k_name in ("GROQ_API_KEY", "GROQ_API_KEY_1", "GROQ_API_KEY_2", "GROQ_API_KEY_3", "GROQ_API_KEY_4", "GROQ_API_KEY_5"):
        val = os.environ.get(k_name, "").strip()
        if val and val not in groq_keys:
            groq_keys.append(val)

    if not groq_keys:
        return []

    url = "https://api.groq.com/openai/v1/audio/transcriptions"
    for g_key in groq_keys:
        headers = {"Authorization": f"Bearer {g_key}"}
        try:
            with open(audio_path, "rb") as f:
                files = {"file": (audio_path.name, f, "audio/mp3")}
                data = {
                    "model": "whisper-large-v3",
                    "response_format": "verbose_json",
                    "timestamp_granularities[]": "word"
                }
                r = requests.post(url, headers=headers, files=files, data=data, timeout=20)
                if r.status_code == 200:
                    words = r.json().get("words", [])
                    if words:
                        return words
        except Exception:
            continue
    return []


def build_kinetic_ass_subtitles(
    words: List[Dict[str, Any]],
    out_ass_path: Path,
    video_width: int = 1080,
    video_height: int = 1920,
    chunk_size: int = 4,
    font_name: str = "Cairo Black",
    font_size: int = 86,
    margin_v: int = 330
) -> Path:
    out_ass_path = Path(out_ass_path)
    out_ass_path.parent.mkdir(parents=True, exist_ok=True)

    header = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {video_width}",
        f"PlayResY: {video_height}",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: KineticLead,{font_name},{font_size},&H00FFFFFF,&H000000FF,&H00000000,&HE0000000,-1,0,0,0,100,100,0,0,1,7.5,4.0,2,50,50,{margin_v},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"
    ]

    events = []
    total_words = len(words)

    for i in range(0, total_words, chunk_size):
        chunk = words[i:i + chunk_size]
        clean_tokens = [
            re.sub(r"[^\w\s\u0600-\u06FF\?\!؟]", "", str(w.get("word", "")).strip()) or str(w.get("word", "")).strip()
            for w in chunk
        ]
        for w_idx, active_word in enumerate(chunk):
            abs_idx = i + w_idx
            w_start = float(active_word.get("start", 0.0))
            raw_end = float(active_word.get("end", w_start + 0.3))
            if abs_idx + 1 < total_words:
                next_start = float(words[abs_idx + 1].get("start", raw_end))
                w_end = max(raw_end, min(next_start, raw_end + 0.65))
            else:
                w_end = max(raw_end, w_start + 0.35)

            line_text = format_ass_rtl_karaoke(clean_tokens, w_idx)
            events.append(f"Dialogue: 0,{_ts_to_ass(w_start)},{_ts_to_ass(w_end)},KineticLead,,0,0,0,,{line_text}")

    full_content = "\n".join(header + events) + "\n"
    out_ass_path.write_text(full_content, encoding="utf-8")
    return out_ass_path


def generate_motion_subtitles_for_audio(
    audio_path: Path,
    out_ass_path: Path,
    is_vertical: bool = True
) -> Path:
    words = extract_word_timestamps(audio_path)
    if is_vertical:
        return build_kinetic_ass_subtitles(
            words=words,
            out_ass_path=out_ass_path,
            video_width=1080,
            video_height=1920,
            chunk_size=4,
            font_size=86,
            margin_v=330
        )
    else:
        return build_kinetic_ass_subtitles(
            words=words,
            out_ass_path=out_ass_path,
            video_width=1920,
            video_height=1080,
            chunk_size=5,
            font_size=64,
            margin_v=135
        )
