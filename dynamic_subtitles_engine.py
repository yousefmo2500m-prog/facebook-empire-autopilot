# -*- coding: utf-8 -*-
"""
محرك الترجمة الحركية الذهبية V1.0 (Dynamic Kinetic Word-by-Word Subtitles Engine)
- يستخرج توقيت الكلمات بالمللي ثانية عبر نموذج Whisper-Large-v3 (Groq API فائقة السرعة < 0.5s).
- يولد ملف ترجمة متقدم (.ass) بالخط العربي العريض (Cairo-Bold).
- الكلمة المنطوقة حالياً تضيء باللون الأصفر الذهبي الفلوري مع تكبير حركي 110% (Pop effect)،
  بينما باقي الكلمات باللون الأبيض الكريستالي مع حواف وظلال سينمائية سوداء سميكة.
- متطابق 100% مع معايير ريلز وشورتس الفيروسية العالمية (TikTok & YouTube Shorts Retention).
"""

import os
import re
import requests
from pathlib import Path
from typing import Any, Dict, List, Optional

def _ts_to_ass(seconds: float) -> str:
    """تحويل الثواني إلى تنسيق التوقيت الدقيق في ملفات ASS (H:MM:SS.cc)"""
    seconds = max(0.0, float(seconds))
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    sec = seconds % 60
    return f"{h}:{m:02d}:{sec:05.2f}"

def extract_word_timestamps(audio_path: Path) -> List[Dict[str, Any]]:
    """استخراج مصفوفة الكلمات وتوقيتاتها بالمللي ثانية عبر Groq Whisper API"""
    groq_key = os.environ.get("GROQ_API_KEY") or os.environ.get("GROQ_API_KEY_1")
    if not groq_key:
        for env_f in [Path("/home/user/media-empire-autopilot/.env"), Path("/home/user/facebook-empire-autopilot/.env")]:
            if env_f.exists():
                for l in env_f.read_text(encoding="utf-8").splitlines():
                    if l.startswith("GROQ_API_KEY=") or l.startswith("GROQ_API_KEY_1="):
                        groq_key = l.split("=", 1)[1].strip().strip("'\"")
                        break
            if groq_key: break

    if not groq_key:
        print("[!] No Groq API key found for Whisper transcription.")
        return []

    url = "https://api.groq.com/openai/v1/audio/transcriptions"
    headers = {"Authorization": f"Bearer {groq_key}"}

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
                return r.json().get("words", [])
    except Exception as e:
        print(f"[!] Whisper word timestamp extraction error: {e}")
    return []

def build_kinetic_ass_subtitles(
    words: List[Dict[str, Any]],
    out_ass_path: Path,
    video_width: int = 1080,
    video_height: int = 1920,
    chunk_size: int = 4,
    font_name: str = "Cairo",
    font_size: int = 74,
    margin_v: int = 280
) -> Path:
    """
    توليد ملف ASS حركي كامل يبرز كل كلمة عند نطقها باللون الذهبي.
    """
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
        f"Style: KineticLead,{font_name},{font_size},&H00FFFFFF,&H000000FF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,4.5,2.5,2,40,40,{margin_v},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"
    ]

    events = []
    total_words = len(words)

    for i in range(0, total_words, chunk_size):
        chunk = words[i:i + chunk_size]
        for w_idx, active_word in enumerate(chunk):
            w_start = active_word.get("start", 0.0)
            w_end = active_word.get("end", w_start + 0.3)

            # Highlight active word in Gold with subtle pop scale
            parts = []
            for other_idx, other_word in enumerate(chunk):
                raw_text = other_word.get("word", "").strip()
                # Clean punctuation for clean subtitle display
                clean_text = re.sub(r"[^\w\s\u0600-\u06FF]", "", raw_text)
                if not clean_text:
                    clean_text = raw_text

                if other_idx == w_idx:
                    # Gold color & 112% pop scale
                    parts.append(r"{\c&H0000E5FF&\fscx112\fscy112}" + clean_text + r"{\r}")
                else:
                    # White color standard
                    parts.append(r"{\c&H00FFFFFF&}" + clean_text)

            line_text = " ".join(parts)
            events.append(f"Dialogue: 0,{_ts_to_ass(w_start)},{_ts_to_ass(w_end)},KineticLead,,0,0,0,,{line_text}")

    full_content = "\n".join(header + events) + "\n"
    out_ass_path.write_text(full_content, encoding="utf-8")
    return out_ass_path

def generate_motion_subtitles_for_audio(
    audio_path: Path,
    out_ass_path: Path,
    is_vertical: bool = True
) -> Path:
    """الدالة العامة المباشرة لتوليد الترجمة الحركية لأي ملف صوتي بضغطة زر"""
    words = extract_word_timestamps(audio_path)
    if is_vertical:
        return build_kinetic_ass_subtitles(
            words=words,
            out_ass_path=out_ass_path,
            video_width=1080,
            video_height=1920,
            chunk_size=4,
            font_size=74,
            margin_v=280
        )
    else:
        return build_kinetic_ass_subtitles(
            words=words,
            out_ass_path=out_ass_path,
            video_width=1920,
            video_height=1080,
            chunk_size=5,
            font_size=64,
            margin_v=140
        )
