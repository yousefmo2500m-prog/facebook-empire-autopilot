# -*- coding: utf-8 -*-
"""
عقل القصة والتأليف السينمائي V2.0 (Story Brain Multi-Engine)
- محرك ذكاء اصطناعي متعدد المزودين (Multi-Provider Fallback Engine):
  1. Google Gemini Flash (gemini-flash-lite-latest, gemini-flash-latest, gemini-3.5-flash-lite, gemini-2.5-flash-lite)
  2. Groq Cloud (llama-3.3-70b-versatile, llama-3.1-8b-instant)
  3. BigModel GLM-4-Flash (ZhipuAI Lifetime Free Tier)
  4. Hugging Face Serverless Router (Qwen2.5-72B-Instruct)
  5. Local Deterministic Narrative Fallback Engine
- يدعم تدوير كافة المفاتيح تلقائياً (Key Rotation & Auto-Heal).
"""

import json
import os
import re
import requests
from pathlib import Path
from typing import Any, Dict, List, Optional
import _env_loader

GEMINI_MODELS = [
    "gemini-flash-lite-latest",
    "gemini-flash-latest",
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash-lite",
    "gemini-3-flash-preview"
]

def _collect_keys(prefix_or_names: List[str]) -> List[str]:
    """تجميع مفاتيح البيئة الصالحة مع منع التكرار"""
    keys = []
    for k in prefix_or_names:
        v = os.environ.get(k, "").strip()
        if v and v not in keys:
            keys.append(v)
    return keys

def _get_gemini_keys() -> List[str]:
    """دالة التوافقية مع smart_director"""
    return _collect_keys(["GEMINI_API_KEY_2", "GEMINI_API_KEY", "GEMINI_API_KEY_3"])

def _clean_json_text(raw_text: str) -> Optional[Dict[str, Any]]:
    """استخراج كائن JSON من النص الخام حتى لو احتوى على كتل ماركداون أو نصوص جانبية"""
    try:
        clean = re.sub(r"^```(?:json)?\s*", "", raw_text.strip())
        clean = re.sub(r"\s*```$", "", clean).strip()
        # محاولة البحث عن أول { وآخر }
        start_idx = clean.find("{")
        end_idx = clean.rfind("}")
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            clean = clean[start_idx:end_idx + 1]
        data = json.loads(clean)
        if isinstance(data, dict) and "narration_text" in data and "scenes" in data:
            return data
    except Exception:
        pass
    return None

def _try_gemini(prompt: str) -> Optional[Dict[str, Any]]:
    """محاولة التوليد عبر مزود Google Gemini مع تدوير المفاتيح والموديلات"""
    keys = _collect_keys(["GEMINI_API_KEY_2", "GEMINI_API_KEY", "GEMINI_API_KEY_3"])
    if not keys:
        return None

    for key in keys:
        for model in GEMINI_MODELS:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
                r = requests.post(
                    url,
                    headers={"Content-Type": "application/json"},
                    json={"contents": [{"parts": [{"text": prompt}]}]},
                    timeout=20
                )
                if r.status_code == 200:
                    raw = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                    parsed = _clean_json_text(raw)
                    if parsed:
                        print(f"   [StoryBrain] Story generated via Gemini ({model})")
                        return parsed
            except Exception:
                continue
    return None

def _try_groq(prompt: str) -> Optional[Dict[str, Any]]:
    """محاولة التوليد عبر Groq Cloud API الفائق السرعة"""
    keys = _collect_keys(["GROQ_API_KEY", "GROQ_API_KEY_1", "GROQ_API_KEY_2"])
    if not keys:
        return None

    models = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]
    for key in keys:
        for model in models:
            try:
                r = requests.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": model,
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.7,
                        "response_format": {"type": "json_object"}
                    },
                    timeout=15
                )
                if r.status_code == 200:
                    raw = r.json()["choices"][0]["message"]["content"].strip()
                    parsed = _clean_json_text(raw)
                    if parsed:
                        print(f"   [StoryBrain] Story generated via Groq ({model})")
                        return parsed
            except Exception:
                continue
    return None

def _try_bigmodel(prompt: str) -> Optional[Dict[str, Any]]:
    """محاولة التوليد عبر BigModel GLM-4-Flash المجاني دائمياً"""
    keys = _collect_keys(["BIGMODEL_API_KEY", "ZHIPUAI_API_KEY", "GLM_API_KEY"])
    if not keys:
        return None

    for key in keys:
        try:
            r = requests.post(
                "https://open.bigmodel.cn/api/paas/v4/chat/completions",
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "glm-4-flash",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.7
                },
                timeout=20
            )
            if r.status_code == 200:
                raw = r.json()["choices"][0]["message"]["content"].strip()
                parsed = _clean_json_text(raw)
                if parsed:
                    print("   [StoryBrain] Story generated via BigModel GLM-4-Flash")
                    return parsed
        except Exception:
            continue
    return None

def _try_huggingface(prompt: str) -> Optional[Dict[str, Any]]:
    """محاولة التوليد عبر Hugging Face Serverless Router"""
    hf_keys = [f"HF_TOKEN_{i}" for i in range(1, 11)] + ["HF_TOKEN", "HUGGINGFACE_API_KEY"]
    keys = _collect_keys(hf_keys)
    if not keys:
        return None

    models = ["Qwen/Qwen2.5-72B-Instruct", "meta-llama/Llama-3.3-70B-Instruct"]
    for key in keys:
        for model in models:
            try:
                r = requests.post(
                    f"https://api-inference.huggingface.co/models/{model}/v1/chat/completions",
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    json={
                        "model": model,
                        "messages": [{"role": "user", "content": prompt}],
                        "max_tokens": 1200
                    },
                    timeout=20
                )
                if r.status_code == 200:
                    raw = r.json()["choices"][0]["message"]["content"].strip()
                    parsed = _clean_json_text(raw)
                    if parsed:
                        print(f"   [StoryBrain] Story generated via HuggingFace ({model})")
                        return parsed
            except Exception:
                continue
    return None

def generate_reel_story(channel_info: Dict[str, Any], call_idx: int = 0) -> Dict[str, Any]:
    """يولد اسكريبت ريلز خاطف (45-55 ثانية) بالعامية المصرية أو الإنجليزية عبر المحركات المتتالية مع حماية كاملة."""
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
الريلز يبدأ بصدمة خاطفة في أول ثانيتين، ويتصاعد التوتر، وينتهي بقمة الذروة (Cliffhanger) مع دعوة لمتابعة الحلقة القادمة.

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

    # 1. Gemini Flash Multi-Key / Multi-Model
    res = _try_gemini(system_prompt)
    if res:
        return res

    # 2. Groq Cloud (Llama 3.3 70B)
    res = _try_groq(system_prompt)
    if res:
        return res

    # 3. BigModel GLM-4-Flash
    res = _try_bigmodel(system_prompt)
    if res:
        return res

    # 4. Hugging Face Serverless
    res = _try_huggingface(system_prompt)
    if res:
        return res

    # 5. Resilient Dynamic Fallback (Never Fails)
    print("   [StoryBrain] Activating dynamic narrative fallback engine")
    if lang == "ar":
        return {
            "hook_title": f"لغز مجهول تكشفه {c_name}",
            "hook_badge": "⚠️ أسرار محظورة",
            "narration_text": f"في ليلة غامضة كانت الرياح تعصف بقوة، عثر الباحثون على وثيقة سرية تخص {c_name}.. المفاجأة مكنتش في اللي مكتوب، الصدمة كانت في التسجيل الصوتي المرفق اللي العلماء عجزوا عن تفسير تردده حتى اليوم!",
            "scenes": [
                {
                    "narration_part": "في ليلة غامضة كانت الرياح تعصف بقوة",
                    "visual_prompt": "Cinematic dark desert at midnight under deep amber copper sky with stars, intense shadows, 8k",
                    "stock_query": "night desert stars"
                },
                {
                    "narration_part": "عثر الباحثون على وثيقة سرية",
                    "visual_prompt": "Ancient dusty manuscript covered in mysterious glowing symbols, dramatic volumetric lighting, 35mm",
                    "stock_query": "ancient library secret manuscript"
                },
                {
                    "narration_part": "الصدمة كانت في التسجيل الصوتي المرفق",
                    "visual_prompt": "Vintage reel to reel magnetic tape recorder spinning in a dimly lit classified bunker, photorealistic 8k",
                    "stock_query": "vintage audio recorder dark room"
                }
            ]
        }
    else:
        return {
            "hook_title": f"Forbidden Anomaly of {c_name}",
            "hook_badge": "⚠️ TOP SECRET",
            "narration_text": f"Deep inside an undocumented vault linked to {c_name}, investigators uncovered a frequency transmitter broadcasting a pulse that predates human civilization. The terrifying question is not what it sent, but who is answering.",
            "scenes": [
                {
                    "narration_part": f"Deep inside an undocumented vault linked to {c_name}",
                    "visual_prompt": "Cinematic arctic glacier cavern with blue ice reflections and swirling snow at twilight, 8k",
                    "stock_query": "arctic ice cave"
                },
                {
                    "narration_part": "investigators uncovered a frequency transmitter",
                    "visual_prompt": "Mysterious alien monolith embedded in ancient deep blue ice pulsating with cyan light",
                    "stock_query": "glowing mysterious artifact"
                },
                {
                    "narration_part": "The terrifying question is who is answering",
                    "visual_prompt": "Futuristic subterranean exploration chamber discovering extraterrestrial geometric structures, 8k",
                    "stock_query": "sci-fi underground chamber"
                }
            ]
        }
