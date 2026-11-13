# -*- coding: utf-8 -*-
"""
عقل القصة والتأليف السينمائي V1.0 (Story Brain)
- يستعين بـ Gemini Flash لكتابة قصص سينمائية بالعامية المصرية لكل قناة حسب تخصصها.
- يستخرج نصوص السرد للراوي + وصف المشاهد بالإنجليزية لتوليدها عبر الذكاء الاصطناعي (AI Video Prompts).
- يولد الشورتس اليومي (ذروة وتشويق خاطف) + الفيديوهات الطويلة (أفلام وثائقية كل 3 أيام).
"""

import json
import os
import re
import requests
from pathlib import Path
from typing import Any, Dict, List
import _env_loader



GEMINI_MODELS = [
    "gemini-2.5-flash",
    "gemini-flash-latest",
    "gemini-2.0-flash-exp"
]

def _get_gemini_keys() -> List[str]:
    keys = []
    for k in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3"):
        v = os.environ.get(k, "").strip()
        if v and v not in keys:
            keys.append(v)
    return keys

def generate_reel_story(channel_info: Dict[str, Any], call_idx: int = 0) -> Dict[str, Any]:
    """يولد اسكريبت ريلز خاطف (45-55 ثانية) بالعامية المصرية أو الإنجليزية مع توجيهات الفيديو."""
    keys = _get_gemini_keys()
    if not keys:
        raise ValueError("No GEMINI_API_KEY found in environment!")

    active_key = keys[call_idx % len(keys)]
    c_name = channel_info.get("name", "أساطير")
    c_theme = channel_info.get("theme") or channel_info.get("tagline", "خيال علمي وأساطير")
    c_style = channel_info.get("voice_style") or channel_info.get("bio", "تشويق وإثارة")
    lang = channel_info.get("lang", "ar")

    if lang == "ar":
        system_prompt = f"""أنت كاتب سيناريو ومخرج أفلام إثارة مصري متخصص لقناة '{c_name}' على فيسبوك ريلز.
التخصص والموضوع: {c_theme}
الأسلوب: {c_style}

المطلوب:
كتابة ريلز/شورتس تشويقي ناري مدته 45 ثانية (حوالي 80 كلمة) بالعامية المصرية القوية.
الريلز يبدأ بصدمة خاطفة في أول ثانيتين، ويتصاعد التوتر، وينتهي بقمة الذروة (Cliffhanger) مع دعوة لمتابعة الحلقة الكاملة.

أنتج النتيجة كـ JSON صارم فقط بالشكل التالي دون أي نص إضافي:
{{
  "hook_title": "عنوان مثير يوقف التمرير",
  "hook_badge": "⚠️ لغز يحبس الأنفاس",
  "narration_text": "النص الصوتي الكامل الذي سينطقه الراوي مباشرة دون توقف",
  "scenes": [
    {{
      "narration_part": "جزء من السرد (حوالي 12 كلمة)",
      "visual_prompt": "Cinematic English prompt for AI video generation, 35mm lens, atmospheric lighting",
      "stock_query": "search query for 4k atmospheric video"
    }}
  ]
}}"""
    else:
        system_prompt = f"""You are an elite cinematic documentary scriptwriter for '{c_name}' on Facebook Reels.
Niche & Theme: {c_theme}
Tone & Style: {c_style}

Task:
Write a viral high-retention 45-second script (around 80 words) in English.
Hook in the first 2 seconds, rising suspense, ending on a mind-blowing cliffhanger.

Output strict JSON only:
{{
  "hook_title": "Viral Clickable Title",
  "hook_badge": "⚠️ CLASSIFIED ENIGMA",
  "narration_text": "Full voiceover script to be read aloud seamlessly",
  "scenes": [
    {{
      "narration_part": "Snippet of narration (around 12 words)",
      "visual_prompt": "Cinematic English prompt for AI video generation, 35mm lens, dramatic 8k",
      "stock_query": "search query for 4k footage"
    }}
  ]
}}"""

    for model in GEMINI_MODELS:
        try:
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={active_key}",
                headers={"Content-Type": "application/json"},
                json={"contents": [{"parts": [{"text": system_prompt}]}]},
                timeout=25
            )
            if r.status_code == 200:
                raw = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                clean = re.sub(r"^```json\s*", "", raw)
                clean = re.sub(r"\s*```$", "", clean).strip()
                data = json.loads(clean)
                if "narration_text" in data and "scenes" in data:
                    return data
        except Exception:
            continue

    # Fallback default
    if lang == "ar":
        return {
            "hook_title": f"لغز مجهول تكشفه {c_name}",
            "hook_badge": "⚠️ أسرار محظورة",
            "narration_text": "في ليلة كانت السماء فيها بلون النحاس، انفتحت بوابة غامضة تحت الرمال.. المشكلة مش في البوابة، المشكلة في الإشارة اللي بدأت تبث من جوة الأرض بتردد مفيش أي كائن حي يقدر يفسره!",
            "scenes": [
                {
                    "narration_part": "في ليلة كانت السماء فيها بلون النحاس",
                    "visual_prompt": "Cinematic dark desert at midnight under deep amber copper sky with stars, intense shadows, 8k",
                    "stock_query": "night desert stars"
                },
                {
                    "narration_part": "انفتحت بوابة غامضة تحت الرمال",
                    "visual_prompt": "Ancient stone stargate portal emerging from shifting desert sand dunes with glowing blue runes",
                    "stock_query": "ancient ruins desert"
                },
                {
                    "narration_part": "المشكلة في الإشارة اللي بدأت تبث من جوة الأرض",
                    "visual_prompt": "Mysterious glowing subterranean energy pulse vibrating through crystalline rocks, volumetric fog",
                    "stock_query": "glowing crystal cave"
                }
            ]
        }
    else:
        return {
            "hook_title": f"Forbidden Anomaly of {c_name}",
            "hook_badge": "⚠️ TOP SECRET",
            "narration_text": "Deep beneath the frozen glaciers, an anomaly was detected pulsing at frequencies never seen in nature. What they found inside was not of human origin, and it just sent its first signal.",
            "scenes": [
                {
                    "narration_part": "Deep beneath the frozen glaciers",
                    "visual_prompt": "Cinematic arctic glacier cavern with blue ice reflections and swirling snow at twilight, 8k",
                    "stock_query": "arctic ice cave"
                },
                {
                    "narration_part": "an anomaly was detected pulsing at frequencies",
                    "visual_prompt": "Mysterious alien monolith embedded in ancient deep blue ice pulsating with cyan light",
                    "stock_query": "glowing mysterious artifact"
                },
                {
                    "narration_part": "What they found inside was not of human origin",
                    "visual_prompt": "Futuristic subterranean exploration chamber discovering extraterrestrial geometric structures, 8k",
                    "stock_query": "sci-fi underground chamber"
                }
            ]
        }
