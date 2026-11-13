# -*- coding: utf-8 -*-
"""
عقل القصة والتأليف السينمائي V1.0 (Story Brain)
- يستعين بـ Gemini Flash لكتابة قصص سينمائية بالعامية المصرية لكل قناة حسب تخصصها.
- يستخرج نصوص السرد للراوي + وصف المشاهد بالإنجليزية لتوليدها عبر الذكاء الاصطناعي (AI Video Prompts).
- يولد الشورتس اليومي (ذروة وتشويق خاطف) + الفيديوهات الطويلة (أفلام متكاملة كل 3 أيام).
"""

import json
import os
import re
import requests
from typing import Any, Dict, List

GEMINI_MODELS = [
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash",
    "gemini-flash-latest"
]

def _get_gemini_keys() -> List[str]:
    keys = []
    for k in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3"):
        v = os.environ.get(k, "").strip()
        if v and v not in keys:
            keys.append(v)
    return keys

def generate_reel_story(channel_info: Dict[str, Any], call_idx: int = 0) -> Dict[str, Any]:
    """يولد اسكريبت ريلز خاطف (45-55 ثانية) بالعامية المصرية مع توجيهات الفيديو."""
    keys = _get_gemini_keys()
    if not keys:
        raise ValueError("No GEMINI_API_KEY found in environment!")

    active_key = keys[call_idx % len(keys)]
    c_name = channel_info["name"]
    c_niche = channel_info["niche"]
    c_tone = channel_info["tone"]

    system_prompt = f"""أنت كاتب سيناريو ومخرج أفلام إثارة مصري متخصص لقناة '{c_name}' على فيسبوك ريلز.
التخصص: {c_niche}
النبرة: {c_tone}

المطلوب:
كتابة ريلز/شورتس تشويقي ناري مدته 45 ثانية (حوالي 85 كلمة) بالعامية المصرية القوية.
الريلز يبدأ بصدمة خاطفة في أول ثانيتين، ويتصاعد التوتر، وينتهي بقمة الذروة (Cliffhanger) مع دعوة لمتابعة الحلقة الكاملة في أول تعليق.

أنتج النتيجة كـ JSON صارم فقط بالشكل التالي دون أي نص إضافي:
{{
  "title": "عنوان مثير يوقف التمرير",
  "hook_badge": "شريط عنوان أحمر خاطف فوق الشاشة",
  "full_narration": "النص الصوتي الكامل الذي سينطقه الراوي مباشرة دون توقف",
  "scenes": [
    {{
      "narration_part": "جزء من السرد (حوالي 12 كلمة)",
      "visual_prompt": "Cinematic English prompt for AI video generation, 35mm lens, atmospheric lighting",
      "stock_query": "search query for 4k atmospheric video"
    }}
  ]
}}"""

    for model in GEMINI_MODELS:
        try:
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={active_key}",
                headers={"Content-Type": "application/json"},
                json={"contents": [{"parts": [{"text": system_prompt}]}]},
                timeout=30
            )
            if r.status_code == 200:
                raw = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                # Clean code blocks
                clean = re.sub(r"^```json\s*", "", raw)
                clean = re.sub(r"\s*```$", "", clean).strip()
                data = json.loads(clean)
                return data
        except Exception:
            continue

    # Fallback default structure
    return {
        "title": f"لغز غامض من {c_name}",
        "hook_badge": "⚠️ قصة حقيقية تحبس الأنفاس",
        "full_narration": "في ليلة كانت السماء فيها بلون الدم، الباب الخشبي القديم كان بيخبط بصوت منتظم.. المشكلة مش في الخبط، المشكلة إن البيت ده مهجور من خمسين سنة ومفيش حد ساكن فيه غير الكيان اللي صحي النهاردة!",
        "scenes": [
            {
                "narration_part": "في ليلة كانت السماء فيها بلون الدم",
                "visual_prompt": "Cinematic dark abandoned Egyptian village house under red blood moon sky, intense shadows, 8k",
                "stock_query": "spooky night abandoned house"
            },
            {
                "narration_part": "الباب الخشبي القديم كان بيخبط بصوت منتظم",
                "visual_prompt": "Close-up antique weathered wooden door rattling in pitch black hallway, ancient hieroglyphs carved",
                "stock_query": "creepy dark door night"
            },
            {
                "narration_part": "البيت ده مهجور من خمسين سنة ومفيش حد ساكن فيه",
                "visual_prompt": "Cinematic glowing eyes emerging from deep darkness inside an old Egyptian tomb room, atmospheric mist",
                "stock_query": "dark hallway shadow"
            }
        ]
    }
