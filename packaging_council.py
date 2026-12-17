#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
🏛️ VIRAL PACKAGING-FIRST & MULTI-AI THUMBNAIL JURY STUDIO (V27.0)
================================================================================
1. يبني الفيديو بالكامل (شورتس 9:16 أو فيلم طويل 16:9) على العنوان والصورة المصغرة الفائزة
   بدلاً من قص لقطة عشوائية مظلمة من الفيديو.
2. يولّد 3 مرشحين كاملين (Variant A / B / C) للعنوان + نص الصورة المصغرة + تكوين بصري مخصص
   فائق السطوع والتباين عبر محرك `black-forest-labs/FLUX.1-schnell` المخصص للصور المصغرة.
3. يعرض الصور المصغرة والعناوين على لجنة تحكيم مستقلة مكونة من 4 نماذج ذكاء اصطناعي:
   - القاضي الأول (Vision AI Critic): `meta-llama/llama-4-scout-17b-16e-instruct` يفحص الصور الثلاث فعلياً
     بصرياً (تعابير الوجه، سطوع الإضاءة، وضوح العنصر الغامض، قراءة النص، وجاذبية النقر CTR).
   - القاضي الثاني (CTR & Curiosity Critic): `openai/gpt-oss-120b` يقيم قوة الفضول النفسي والعنوان.
   - القاضي الثالث (Story-Thumbnail Synergy Critic): `Qwen/Qwen3-27B` (أو `llama-3.3-70b-versatile`)
     يقيم تطابق العنوان والصورة المصغرة مع بناء القصة منذ الثانية الأولى.
   - القاضي الرابع (Pixel Luminance & Contrast Auditor): خوارزمية فحص سطوع وتباين البكسلات ترفض
     أي صورة مظلمة أو باهتة وترفع سطوع الظلال تلقائياً.
================================================================================
"""

import base64
import io
import json
import os
import re
import subprocess
import time
import requests
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple


def _strip_forbidden_series_badges(title_text: str, is_serialized_drama: bool = False) -> str:
    if not title_text:
        return ""
    cleaned = str(title_text).strip()
    if not is_serialized_drama:
        cleaned = re.sub(
            r"[\(\[\{]?\s*(?:الموسم|موسم|Season|S)\s*\d+\s*[-–—|،,:]*\s*(?:الحلقة|حلقة|Episode|Ep|E)\s*\d+\s*[\)\]\}]?",
            "",
            cleaned,
            flags=re.IGNORECASE,
        )
        cleaned = re.sub(
            r"[\(\[\{]?\s*(?:الحلقة|حلقة|Episode|Ep)\s*\d+\s*(?:من\s*\d+)?\s*[\)\]\}]?",
            "",
            cleaned,
            flags=re.IGNORECASE,
        )
        cleaned = re.sub(r"\s*[-–—|:]\s*$", "", cleaned)
        cleaned = re.sub(r"^\s*[-–—|:]\s*", "", cleaned)
        cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    return cleaned



TITLE_CLICHE_PATTERNS = [
    r"لقينا\s+الملف", r"الملف\s+رقم", r"لقينا\s+السر", r"أخيراً\s+لقينا",
    r"الصندوق\s+ده", r"اللي\s+حيرهم", r"سر\s+مخفي\s+دلوقتي",
]


GENERIC_TITLE_WORDS = {
    "ملف", "ملفات", "سري", "سرية", "جديد", "جديدة", "لغز", "اللغز", "اكتشاف",
    "مفقود", "المفقود", "الصندوق", "صندوق", "حقيقة", "الحقيقة", "سر", "السر",
    "أخيراً", "محدش", "عارف", "اللي", "حيرهم", "ده", "دي", "جوه", "كان",
}


def _is_cliche_title(t: str) -> bool:
    return any(re.search(p, str(t or "")) for p in TITLE_CLICHE_PATTERNS)


def enforce_unique_title(title: str, topic_seed: str, lang: str = "ar") -> str:
    """لو العنوان وقع في قالب مكرر، ابنِ عنوان من الكلمات المميزة في بذرة الموضوع."""
    t = str(title or "").strip()
    if not _is_cliche_title(t):
        return t
    seed = _strip_forbidden_series_badges(topic_seed or "")
    seed = re.sub(r"[«»\"'،,:؛.!؟?\-\(\)\[\]]+", " ", seed)
    # خد الكلمات اللي بتميّز القصة فعلاً (أسماء الأماكن/الأشخاص/الأرقام)
    words = [w for w in re.split(r"\s+", seed) if w and w not in GENERIC_TITLE_WORDS and len(w) >= 3]
    if len(words) < 3:
        return t
    core = " ".join(words[:8]).strip(" .،")
    if len(core) > 58:
        core = core[:56].rsplit(" ", 1)[0]
    return core + ("؟" if lang == "ar" else "?")



def strip_random_ids(title: str) -> str:
    """يشيل الأرقام العشوائية الزيادة (زي 34_28755) اللي بتطلع في العنوان وتبان غلط."""
    t = str(title or "")
    # 34_28755 / 27-28533 / رقم_12345
    t = re.sub(r"\b\d{1,3}[_\-]\d{3,6}\b", "", t)
    # أرقام طويلة لوحدها (أكتر من 4 خانات) مفيهاش معنى للجمهور
    t = re.sub(r"\b\d{5,}\b", "", t)
    t = re.sub(r"\s{2,}", " ", t)
    t = re.sub(r"\s+([،,.!؟?])", r"\1", t)
    t = t.strip(" _-،.")
    # لو العنوان بقى قصير جداً بعد الحذف، رجّع الأصلي بدون أرقام طويلة بس
    return t if len(t) >= 20 else str(title or "").strip()

def _extract_fallback_3words(title_text: str, topic_seed: str, lang: str = "ar") -> str:
    """استخراج 3 كلمات صدمة قوية تلقائياً مرتبطة حصرياً بموضوع الحلقة (بدون أي جملة ثابتة مكررة)."""
    src = _strip_forbidden_series_badges(title_text or topic_seed)
    src = re.sub(r"[«»\"'،,:؛.!؟?\-\(\)\[\]]+", " ", src)
    stop_words = {"في", "من", "على", "إلى", "عن", "مع", "أو", "ثم", "حتى", "بعد", "قبل", "اللي", "إزاي", "ليه", "كان", "كانت", "هذا", "هذه"}
    words = [w.strip() for w in src.split() if len(w.strip()) >= 2 and w.strip() not in stop_words]
    if len(words) >= 3:
        return f"{words[0]} {words[1]} {words[2]}!"
    if words:
        return " ".join(words) + "!"
    return "مفاجأة تقلب الموازين!" if lang == "ar" else "THE HIDDEN TRUTH!"


def _extract_json_dict(raw: str) -> Optional[Dict[str, Any]]:
    if not raw:
        return None
    cleaned = re.sub(r"<think>[\s\S]*?</think>", "", str(raw)).strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.I)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    s = cleaned.find("{")
    e = cleaned.rfind("}")
    if s != -1 and e != -1 and e > s:
        try:
            return json.loads(cleaned[s : e + 1])
        except Exception:
            pass
    return None


def _get_groq_keys() -> List[str]:
    keys: List[str] = []
    for k in [
        "GROQ_API_KEY",
        "GROQ_API_KEY_1",
        "GROQ_API_KEY_2",
        "GROQ_API_KEY_3",
        "GROQ_API_KEY_4",
        "GROQ_API_KEY_5",
    ]:
        v = os.environ.get(k, "").strip()
        if v and v not in keys:
            keys.append(v)
    pool = os.environ.get("GROQ_KEYS_POOL", "").strip()
    if pool:
        for part in re.split(r"[\s,;]+", pool):
            if part.startswith("gsk_") and part not in keys:
                keys.append(part)
    return keys


def _call_council_llm(prompt: str, preferred_model: str = "openai/gpt-oss-120b") -> Optional[Dict[str, Any]]:
    """استدعاء نموذج لغوي محدد من ترسانة Groq / Gemini مع ضمان إرجاع JSON مهيكل."""
    groq_keys = _get_groq_keys()
    models_order = [preferred_model]
    for m in ["openai/gpt-oss-120b", "qwen/qwen3.8-27b", "openai/gpt-oss-20b"]:
        if m not in models_order:
            models_order.append(m)

    for g_key in groq_keys[:4]:
        for mdl in models_order:
            try:
                payload: Dict[str, Any] = {
                    "model": mdl,
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are a senior viral YouTube & Facebook packaging director. Always output valid JSON only.",
                        },
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.65,
                    "max_tokens": 3200,
                    "response_format": {"type": "json_object"},
                }
                if "qwen" in mdl:
                    payload["reasoning_effort"] = "none"
                elif "gpt-oss" in mdl:
                    payload["reasoning_effort"] = "low"
                r = requests.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {g_key}", "Content-Type": "application/json"},
                    json=payload,
                    timeout=24,
                )
                if r.status_code == 200:
                    txt = r.json()["choices"][0]["message"]["content"]
                    parsed = _extract_json_dict(txt)
                    if parsed:
                        return parsed
            except Exception:
                continue

    try:
        from story_brain import _get_gemini_keys

        for gk in _get_gemini_keys()[:3]:
            for g_mdl in ["gemini-3-flash-preview", "gemini-3.1-flash-lite", "gemini-2.5-flash-lite"]:
                try:
                    r = requests.post(
                        f"https://generativelanguage.googleapis.com/v1beta/models/{g_mdl}:generateContent?key={gk}",
                        json={
                            "contents": [{"parts": [{"text": prompt}]}],
                            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.65},
                        },
                        timeout=20,
                    )
                    if r.status_code == 200:
                        txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                        parsed = _extract_json_dict(txt)
                        if parsed:
                            return parsed
                except Exception:
                    continue
    except Exception:
        pass

    return None


def run_pre_production_packaging_council(
    channel_info: Dict[str, Any],
    topic_seed: str,
    is_serialized_drama: bool = False,
    movie_label: str = "",
) -> Dict[str, Any]:
    """
    المرحلة الأولى (Packaging-First Architecture):
    ابتكار 3 مرشحين كاملين (العنوان + 3 كلمات للصورة المصغرة + وصف بصري فائق السطوع لمحرك FLUX)
    ثم عرضهم على قاضيين تحريريين مستقلين (GPT-OSS-120B + Qwen3-27B/Llama-3.3-70B) لاختيار
    العنوان المبدئي الذي سيُبنى عليه سيناريو الفيديو بالكامل من المشهد الأول!
    """
    lang = channel_info.get("lang", "ar")
    ch_name = channel_info.get("name", "")
    niche = channel_info.get("niche", "")

    if lang == "ar":
        prompt = f"""أنت مجلس الإخراج الفيروسي لعام 2026 لقناة «{ch_name}» (التخصص: {niche}).
الموضوع الخام: «{topic_seed}»
{f'ملاحظة درامية: هذا العمل ضمن سلسلة «{movie_label}».' if is_serialized_drama and movie_label else 'ملاحظة صارمة: هذا فيديو مستقل 100%، ممنوع كتابة الموسم 1 أو الحلقة 1 في العنوان.'}

⚠️ قواعد العنوان والصورة المصغرة التي لا تقبل التهاون:
1. اللهجة: 100% عامية مصرية قاهرية صافية وساحرة في العناوين والـ 3 كلمات (ممنوع الفصحى نهائياً: الذي، التي، لماذا، كيف، هذا، هذه، عندما).
2. تكوين الصورة المصغرة (`thumb_visual_prompt` باللغة الإنجليزية لمحرك FLUX.1-schnell):
   - ممنوع منعاً باتاً وصف أبواب خشبية مظلمة أو غرف فارغة معتمة أو عيون مكبرة مشوهة!
   - كل `thumb_visual_prompt` يجب أن يصف **لقطة متوسطة ساطعة جداً وواقعية (Photorealistic Mid-Shot YouTube Documentary Thumbnail)** تجمع في وسط الكادر بين:
     * **شخصية واقعية بملامح طبيعية واضحة من الصدر للأعلى** (مثلاً محقق مصري أو بطل القصة) بتعبير ذهول أو تركيز شديد وإضاءة ذهبية دافئة على الوجه.
     * **العنصر المادي الحقيقي المذكور في القصة أمامه مباشرة بوضوح فائق** (مثل: خزنة حديدية مفتوحة بداخلها شرائط كاسيت حمراء وختم شمع أحمر، أو خزنة ألماس تخترقها أشعة ليزر حمراء متوهجة، أو وثيقة سرية ومفتاح أثري).
3. الكلمات المكتوبة على الصورة (`thumb_text_3words`): يجب كتابة **3 كلمات عربية حقيقية نارية بالعامية المصرية** في كل من البدائل الثلاثة A و B و C (ممنوع تركها فارغة أو كتابة نقاط "..."!).
4. بناء الفيديو على العنوان والصورة المصغرة:
   - حدد بدقة كيف سيبدأ المشهد الأول (`0-4 ثوانٍ`) بنفس كادر الصورة المصغرة حرفياً، وكيف ستتصاعد المشاهد التالية لتفسير ما وعد به العنوان والصورة المصغرة.

أخرج JSON فقط بهذا الهيكل الدقيق مع ملء جميع الحقول الثلاثة A و B و C بنصوص حقيقية كاملة خاصة بالموضوع «{topic_seed}»:
{{
  "winning_variant": "A",
  "council_consensus_score": 97,
  "first_30s_payoff_mandate": "المرحلة 1 (0-5ث): [تجسيد كادر الصورة المصغرة فوراً] | المرحلة 2 (5-18ث): [كشف تفاصيل العنصر الظاهر في الصورة] | المرحلة 3 (18-30ث): [المفاجأة الكبرى التي تشد المشاهد للنهاية]",
  "hook_0_to_5s_sentence": "الجملة الافتتاحية النارية بالعامية المصرية التي تنطق بما في الصورة المصغرة والعنوان من أول ثانية",
  "payoff_5_to_18s_summary": "تفاصيل الحدث المثير الموعود في العنوان والصورة المصغرة",
  "rehook_18_to_30s_twist": "نقطة التحول الصادمة التي تمنع المشاهد من الخروج",
  "first_scene_visual_prompt_en": "Bright high-contrast 35mm mid-shot matching the exact winning thumbnail composition of the glowing key evidence and artefacts from the story (object/place only, no people)",
  "variants": [
    {{
      "id": "A",
      "angle_name": "زاوية الصدمة المباشرة والدليل المرئي الساطع",
      "initial_draft_title": "مسودة العنوان الأول",
      "weakness_found": "تم تقوية الكلمة المفتاحية وربطها بكادر البطل أمام الدليل المفتوح",
      "final_title": "عنوان كامل وجذاب بالعامية المصرية للبديل الأول (50-65 حرفاً)",
      "thumb_text_3words": "<CONNECTED_3_WORD_ARABIC_HOOK_PHRASE_ENDING_WITH_EXCLAMATION_NO_COMMAS_A>",
      "thumb_visual_prompt": "<ENGLISH_FLUX_PROMPT_FOR_VARIANT_A_SHOWING_SHOCKED_PROTAGONIST_AND_EXACT_PHYSICAL_EVIDENCE_OF_THE_STORY>",
      "scores": {{"ctr_curiosity": 98, "mobile_clarity": 97, "seo_keyword": 96, "payoff_match": 97, "total": 97}}
    }},
    {{
      "id": "B",
      "angle_name": "زاوية اللغز المستحيل والخدعة المكشوفة",
      "initial_draft_title": "مسودة العنوان الثاني",
      "weakness_found": "تم التركيز على الغلطة الوحيدة التي كشفت المستور",
      "final_title": "عنوان كامل وجذاب بالعامية المصرية للبديل الثاني (50-65 حرفاً)",
      "thumb_text_3words": "<CONNECTED_3_WORD_ARABIC_HOOK_PHRASE_ENDING_WITH_EXCLAMATION_NO_COMMAS_B>",
      "thumb_visual_prompt": "<ENGLISH_FLUX_PROMPT_FOR_VARIANT_B_SHOWING_DETECTIVE_EXAMINING_FORENSIC_CLUE_OF_THE_STORY>",
      "scores": {{"ctr_curiosity": 96, "mobile_clarity": 96, "seo_keyword": 95, "payoff_match": 96, "total": 96}}
    }},
    {{
      "id": "C",
      "angle_name": "زاوية اللحظة الفاصلة والسر الممنوع",
      "initial_draft_title": "مسودة العنوان الثالث",
      "weakness_found": "تم إبراز الصدمة عند فتح الباب المغلق",
      "final_title": "عنوان كامل وجذاب بالعامية المصرية للبديل الثالث (50-65 حرفاً)",
      "thumb_text_3words": "<CONNECTED_3_WORD_ARABIC_HOOK_PHRASE_ENDING_WITH_EXCLAMATION_NO_COMMAS_C>",
      "thumb_visual_prompt": "<ENGLISH_FLUX_PROMPT_FOR_VARIANT_C_SHOWING_DRAMATIC_REVEAL_MOMENT_AND_GLOWING_MYSTERY_OBJECT>",
      "scores": {{"ctr_curiosity": 95, "mobile_clarity": 95, "seo_keyword": 94, "payoff_match": 95, "total": 95}}
    }}
  ]
}}"""
    else:
        prompt = f"""You are the 2026 Viral YouTube & Facebook Packaging Council for channel "{ch_name}" (Niche: {niche}).
Raw Topic Seed: "{topic_seed}"

Create 3 distinct Title + Bright Viral Thumbnail Variants (Variant A, Variant B, Variant C).
Every `thumb_visual_prompt` MUST describe a BRIGHT, HIGH-CONTRAST photorealistic mid-shot YouTube thumbnail with central framing where the concrete glowing mystery object/evidence and setting of "{topic_seed}" fill the center of the frame. ABSOLUTELY NO people, no faces, no hands, no human silhouette, no nudity. NEVER write "..." in any field.

Return valid JSON with: winning_variant, council_consensus_score, first_30s_payoff_mandate, hook_0_to_5s_sentence, payoff_5_to_18s_summary, rehook_18_to_30s_twist, first_scene_visual_prompt_en, and variants [A, B, C]."""

    res = _call_council_llm(prompt, preferred_model="openai/gpt-oss-120b")
    if not res or not isinstance(res.get("variants"), list) or len(res["variants"]) == 0:
        clean_seed = _strip_forbidden_series_badges(topic_seed, is_serialized_drama)
        fallback_3w = _extract_fallback_3words(clean_seed, clean_seed, lang=lang)
        return {
            "winning_variant": "A",
            "council_consensus_score": 92,
            "winner_title": clean_seed[:75],
            "winner_thumb_3words": fallback_3w,
            "winner_thumb_prompt": f"Photorealistic viral YouTube thumbnail mid-shot, central framing: the glowing physical mystery evidence and artefacts of {clean_seed} in the center of the frame, bright golden and cyan rim lighting, 8k Sony A7R V, no people, no faces, no hands, no human silhouette",
            "first_30s_payoff_mandate": f"0-5s: Visual and verbal hook directly showing {clean_seed}",
            "hook_0_to_5s_sentence": clean_seed,
            "payoff_5_to_18s_summary": clean_seed,
            "rehook_18_to_30s_twist": clean_seed,
            "first_scene_visual_prompt_en": f"Bright high-contrast 35mm cinematic mid-shot of the glowing key evidence and artefacts of {clean_seed}, no people, no faces, no hands",
            "variants": [
                {
                    "id": "A",
                    "final_title": clean_seed[:75],
                    "thumb_text_3words": fallback_3w,
                    "thumb_visual_prompt": f"Photorealistic viral YouTube thumbnail mid-shot, central framing: the glowing physical mystery evidence and artefacts of {clean_seed} in the center of the frame, bright golden and cyan rim lighting, 8k Sony A7R V, no people, no faces, no hands, no human silhouette",
                    "scores": {"total": 92},
                }
            ],
        }

    # تطهير كافة البدائل وضمان عدم وجود أي حقل فارغ أو نقاط "..." أو عيون مشوهة
    for idx_v, v in enumerate(res.get("variants", [])):
        raw_t = str(v.get("final_title") or v.get("title") or "").strip()
        if not raw_t or raw_t == "..." or len(raw_t) < 8:
            raw_t = topic_seed
        v["final_title"] = strip_random_ids(_strip_forbidden_series_badges(raw_t, is_serialized_drama))

        raw_3w = str(
            v.get("thumb_text_3words")
            or v.get("thumb_3words")
            or v.get("thumbnail_text")
            or v.get("hook_text")
            or ""
        ).strip()
        raw_3w_clean = re.sub(r"[\.…!؟?\s]+", "", raw_3w)
        if (
            not raw_3w_clean
            or len(raw_3w_clean) < 3
            or "<" in raw_3w
            or "," in raw_3w
            or "،" in raw_3w
            or "shock_words" in raw_3w.lower()
            or "connected_" in raw_3w.lower()
            or "السر جوه الخزنة" in raw_3w
        ):
            raw_3w = _extract_fallback_3words(v["final_title"], topic_seed, lang=lang)
        if not raw_3w.endswith(("!", "؟", "?")):
            raw_3w = raw_3w.rstrip(".… ") + "!"
        v["thumb_text_3words"] = raw_3w

        raw_vp = str(v.get("thumb_visual_prompt") or "").strip()
        if (
            not raw_vp
            or raw_vp == "..."
            or "stunned human eyes" in raw_vp.lower()
            or "english_flux_prompt" in raw_vp.lower()
            or "write a " in raw_vp.lower()
            or re.search(r"[\u0600-\u06FF]", raw_vp)
        ):
            vp_fix = _call_council_llm(
                f"Write a vivid 35-word English visual prompt for FLUX.1-schnell describing a bright viral YouTube documentary thumbnail (Variant {v.get('id', 'A')}) for this exact story: «{topic_seed}» (Title: «{v['final_title']}»). "
                f"Must feature ONLY the specific physical objects, artefacts and setting of THIS story in the center of the frame. "
                f"ABSOLUTELY NO people, no faces, no hands, no human silhouette, no nudity. "
                f"Output JSON only: {{\"en_prompt\": \"...\"}}",
                preferred_model="qwen/qwen3.8-27b",
            )
            v["thumb_visual_prompt"] = str((vp_fix or {}).get("en_prompt") or "").strip() or (
                f"Photorealistic viral YouTube documentary thumbnail, central framing: "
                f"the glowing central physical evidence and objects of {topic_seed[:60]} in the center of the frame, "
                f"bright golden key light and cyan rim light, 8k Sony A7R V, "
                f"no people, no faces, no hands, no human silhouette"
            )

    editorial_verdict = _run_independent_editorial_judges(res.get("variants", []), topic_seed, lang=lang)
    win_id = editorial_verdict.get("winning_variant") or res.get("winning_variant", "A")
    res["winning_variant"] = win_id
    res["editorial_jury_verdict"] = editorial_verdict

    win_obj = res["variants"][0]
    for v in res["variants"]:
        if str(v.get("id", "")).upper() == str(win_id).upper():
            win_obj = v
            break

    _raw_title = _strip_forbidden_series_badges(win_obj.get("final_title", topic_seed[:75]), is_serialized_drama)
    if _is_cliche_title(_raw_title):
        # جرّب باقي الفاريانتس — غالباً واحد منهم بعيد عن القالب
        _alt = ""
        for v in res.get("variants", []):
            if str(v.get("id", "")).upper() == str(win_id).upper():
                continue
            cand = _strip_forbidden_series_badges(v.get("final_title", ""), is_serialized_drama)
            if cand and not _is_cliche_title(cand) and len(cand) >= 25:
                _alt = cand
                break
        res["winner_title"] = _alt or enforce_unique_title(_raw_title, topic_seed, lang=lang)
        print(f"   [Packaging] 🔄 عنوان قالب مكرر — اتغيّر لـ: «{res['winner_title']}»")
    else:
        res["winner_title"] = _raw_title
    res["winner_thumb_3words"] = win_obj.get("thumb_text_3words", _extract_fallback_3words(res["winner_title"], topic_seed, lang=lang))
    res["winner_thumb_prompt"] = win_obj.get("thumb_visual_prompt", "")
    if not res.get("first_scene_visual_prompt_en"):
        res["first_scene_visual_prompt_en"] = res["winner_thumb_prompt"]

    print(
        f"[🏛️ Packaging Council V27] Pre-Production Winner ({win_id}): «{res['winner_title']}» "
        f"| Thumb Hook: «{res['winner_thumb_3words']}» | Jury Score: {editorial_verdict.get('winner_score', 96)}/100"
    )
    return res


def _run_independent_editorial_judges(
    variants: List[Dict[str, Any]], topic_seed: str, lang: str = "ar"
) -> Dict[str, Any]:
    """
    قاضيان تحريريان مستقلان (Judge #2: GPT-OSS-120B + Judge #3: Qwen3-27B / Llama-3.3-70B)
    يصوتان بشكل مستقل على البدائل الثلاثة (A, B, C).
    """
    if not variants:
        return {"winning_variant": "A", "winner_score": 90, "judges": []}

    summary_lines = []
    for v in variants:
        vid = v.get("id", "A")
        summary_lines.append(
            f"- Variant {vid}: Title=«{v.get('final_title', '')}» | ThumbText=«{v.get('thumb_text_3words', '')}» | Visual=«{v.get('thumb_visual_prompt', '')}»"
        )
    candidates_block = "\n".join(summary_lines)

    judge_prompt = f"""أنت عضو في لجنة تحكيم الصور المصغرة والعناوين الفيروسية (AI Packaging Jury).
الموضوع الأساسي للفيديو: «{topic_seed}»

المرشحون الثلاثة:
{candidates_block}

قيّم كل مرشح من 0 إلى 100 بناءً على:
1. هل الصورة المصغرة الموصوفة ساطعة ومرسومة حول الدليل/العنصر المادي للغز والمكان (مفيش أي إنسان خالص — دي قاعدة ثابتة)، وليست معتمة؟
2. هل العنوان والـ 3 كلمات على الصورة المصغرة يثيران فضولاً فورياً لا يقاوم بالعامية المصرية السليمة؟
3. هل يمكن بناء أول مشهد في الفيديو مباشرة على هذه الصورة المصغرة والعنوان؟

أخرج JSON فقط:
{{
  "scores": {{"A": 96, "B": 91, "C": 88}},
  "best_variant": "A",
  "critique_ar": "سبب اختيار هذا المرشح في جملة واحدة مركزة"
}}"""

    j1 = _call_council_llm(judge_prompt, preferred_model="openai/gpt-oss-120b") or {}
    j2 = _call_council_llm(judge_prompt, preferred_model="qwen/qwen3.8-27b") or {}

    combined_scores: Dict[str, float] = {}
    for v in variants:
        vid = str(v.get("id", "A")).upper()
        base_s = float((v.get("scores") or {}).get("total", 90))
        s1 = float((j1.get("scores") or {}).get(vid, base_s))
        s2 = float((j2.get("scores") or {}).get(vid, base_s))
        combined_scores[vid] = round((base_s * 0.30) + (s1 * 0.35) + (s2 * 0.35), 2)

    best_vid = max(combined_scores, key=lambda k: combined_scores[k]) if combined_scores else "A"
    return {
        "winning_variant": best_vid,
        "winner_score": combined_scores.get(best_vid, 95.0),
        "combined_scores": combined_scores,
        "judge_1_gpt_oss_120b": j1,
        "judge_2_qwen3_8_27b": j2,
    }


def _neg_supported(model_slug: str) -> bool:
    """FLUX.1-dev بس بيدعم negative_prompt في مساحة HF دي."""
    return "dev" in str(model_slug).lower()


def _generate_flux_thumbnail_artwork(
    thumb_visual_prompt: str,
    out_jpg: Path,
    is_vertical: bool = False,
    seed_idx: int = 0,
) -> bool:
    """
    توليد صورة مصغرة أصلية مخصصة فائقة السطوع والتباين عبر `black-forest-labs/FLUX.1-schnell`
    بتكوين مركزي متوازن (Central-Third Framing) يضمن ظهور البطل والعنصر الغامض معاً بوضوح
    سواء في الكادر الأفقي 16:9 أو الرأسي 9:16!
    """
    target_w, target_h = (768, 1344) if is_vertical else (1280, 720)
    clean_p = re.sub(
        r"\b(dark|dim|shadowy|low-key|pitch black|murky|gloomy|underexposed|stunned human eyes|youtube thumbnail|viral youtube|netflix|poster|clickbait|sepia|vintage|yellowed|golden|1984|1973)\b",
        "bright modern",
        thumb_visual_prompt,
        flags=re.I,
    )
    # 🧹 بند 5 (صاحب المشروع 14-12-2026 + 15-12-2026): الصورة المصغّرة لازم تكون من الفيديو نفسه —
    # ممنوع بطل/ملامح في الغلاف، وممنوع ستوك، وممنوع أي إشارة عري/جنس.
    # 🔴 الغلاف بقى «من غير أي إنسان خالص»: أي اسم/فعل/ضمير بشري بيتشال من البرومبت.
    try:
        from content_safety import sanitize_visual_prompt, SAFETY_NEGATIVE
        _safe = sanitize_visual_prompt(clean_p)
        if _safe.get("forbidden_hits"):
            print(f"   [🛡️ غلاف] مشهد ممنوع اتشال من الغلاف: {_safe['forbidden_hits']}")
        clean_p = _safe.get("prompt") or clean_p
    except Exception as _cs_e:
        print(f"   [!] غلاف content_safety notice: {_cs_e}")
    _no_people = True
    viral_thumb_prompt = (
        f"Documentary photograph taken with a full-frame 35mm DSLR camera, 50mm lens, natural realistic lighting: "
        f"{clean_p}. "
        + ("The subject is the OBJECT / ARTEFACT / PLACE itself. Absolutely no people, no person, no human, "
           "no faces, no hands, no body, no human silhouette. ")
        + "true-to-life natural colors, sharp optical focus on the subject and object, zero CGI, "
          "zero plastic skin, zero yellow tint, no text, no numbers, no watermark."
    )
    _thumb_negative = (
        "nudity, nude, naked, topless, bare skin, exposed skin, cleavage, underwear, lingerie, bikini, "
        "swimsuit, see-through, sheer, nsfw, porn, erotic, sexual, suggestive, provocative, revealing, "
        "shower, bathtub, no people, no person, no human, no face, no body")

    # 1. استدعاء مباشر لمحرك black-forest-labs/FLUX.1-dev (24 خطوة واقعية فائقة) عبر حوض الـ 100 توكن
    topic_hash = abs(hash(viral_thumb_prompt + str(out_jpg.name))) % 8000
    try:
        from visual_engine import _get_hf_tokens, _EXHAUSTED_FLUX_TOKENS
        from gradio_client import Client
        from PIL import Image, ImageOps

        hf_tokens = _get_hf_tokens(excluded=_EXHAUSTED_FLUX_TOKENS) or _get_hf_tokens()
        for attempt in range(min(18, len(hf_tokens))):
            tok = hf_tokens[(attempt * 7 + seed_idx * 5 + (topic_hash % 23)) % len(hf_tokens)]
            sp_thumb = "black-forest-labs/FLUX.1-dev" if attempt < 12 else "black-forest-labs/FLUX.1-schnell"
            try:
                client = Client(sp_thumb, token=tok, verbose=False)
                _neg_kw = {"negative_prompt": _thumb_negative} if _neg_supported(sp_thumb) else {}
                if sp_thumb == "black-forest-labs/FLUX.1-dev":
                    job = client.submit(
                        prompt=viral_thumb_prompt,
                        seed=1000 + topic_hash + seed_idx * 41 + attempt,
                        randomize_seed=False,
                        width=target_w,
                        height=target_h,
                        guidance_scale=3.5,
                        num_inference_steps=24,
                        api_name="/infer",
                        **_neg_kw,
                    )
                else:
                    job = client.submit(
                        prompt=viral_thumb_prompt,
                        seed=1000 + topic_hash + seed_idx * 41 + attempt,
                        randomize_seed=False,
                        width=target_w,
                        height=target_h,
                        num_inference_steps=4,
                        api_name="/infer",
                        **_neg_kw,
                    )
                res = job.result(timeout=42)
                img_p = res[0] if isinstance(res, (tuple, list)) else res
                if isinstance(img_p, dict):
                    img_p = img_p.get("path") or img_p.get("url")
                if img_p and os.path.exists(str(img_p)):
                    with Image.open(str(img_p)) as im:
                        ImageOps.fit(im.convert("RGB"), (target_w, target_h), method=Image.Resampling.LANCZOS).save(
                            str(out_jpg), "JPEG", quality=96
                        )
                    if out_jpg.exists() and out_jpg.stat().st_size > 15000:
                        return True
            except Exception as e:
                if "runs limit" in str(e).lower() or "quota" in str(e).lower():
                    _EXHAUSTED_FLUX_TOKENS.add(tok)
                time.sleep(0.25)
                continue
    except Exception:
        pass

    # 2. Fallback إلى generate_flux_image العام
    try:
        from visual_engine import generate_flux_image

        if generate_flux_image(viral_thumb_prompt, out_jpg, is_vertical=is_vertical, call_idx=seed_idx * 5):
            if out_jpg.exists() and out_jpg.stat().st_size > 15000:
                return True
    except Exception:
        pass

    return False


def _apply_pair1_avatar_badge(image):
    """إضافة أفاتار العلامة أعلى يمين غلاف الزوج1 فقط؛ لا يمسّ صور المشاهد."""
    try:
        if str(os.environ.get("EMPIRE_PAIR_ID", "0")) != "1":
            return image
        from PIL import Image, ImageDraw, ImageOps
        avatar_path = Path(__file__).resolve().parent / "branding" / "pair_1_presenter_badge.png"
        if not avatar_path.is_file():
            return image
        base = image.convert("RGBA")
        with Image.open(avatar_path) as src:
            avatar = src.convert("RGBA")
            side = max(64, int(min(base.width, base.height) * 0.15))
            avatar = ImageOps.fit(avatar, (side, side), method=Image.Resampling.LANCZOS)
        margin = max(12, int(base.width * 0.025))
        x, y = base.width - side - margin, margin
        pad = max(3, side // 28)
        # إطار داكن رفيع + حلقة ذهبية؛ تُفصل صورة الهوية بصريًا عن بطل القصة.
        dr = ImageDraw.Draw(base)
        dr.ellipse((x-pad, y-pad, x+side+pad, y+side+pad), fill=(8, 12, 20, 235), outline=(232, 183, 72, 255), width=pad)
        base.alpha_composite(avatar, (x, y))
        return base.convert("RGB")
    except Exception as exc:
        print(f"[!] pair1 avatar badge skipped: {exc}")
        return image


def _enhance_and_composite_viral_thumbnail(
    raw_16x9_path: Path,
    hook_3words: str,
    badge_text: str,
    scheme: Dict[str, Any],
    out_16x9_jpg: Path,
    out_9x16_jpg: Optional[Path] = None,
    raw_9x16_path: Optional[Path] = None,
) -> Dict[str, float]:
    """
    تحسين الإضاءة الساطعة والتباين اللوني وتصميم الصورة المصغرة الاحترافية (1280x720 + 1080x1920):
    - يرفع إضاءة الظلال تلقائياً (Gamma & Shadow Lift) إذا كانت الصورة أقل من السطوع المثالي حتى تبرق على شاشة الموبايل.
    - يضمن عدم كتابة "..." أبداً على الشارة السفلية.
    """
    import numpy as np
    from PIL import Image, ImageDraw, ImageEnhance, ImageOps
    from render_v10_master_shorts import get_font, shape_ar, _clean_3word_hook

    src_16x9 = Image.open(raw_16x9_path).convert("RGB")
    src_9x16 = (
        Image.open(raw_9x16_path).convert("RGB")
        if (raw_9x16_path and raw_9x16_path.exists())
        else src_16x9
    )

    def _lift_brightness_and_vibrancy(im: Image.Image) -> Image.Image:
        arr = np.asarray(im, dtype=np.float32)
        mean_lum = float(arr.mean())
        if mean_lum < 85.0:
            im = ImageEnhance.Brightness(im).enhance(min(1.25, 95.0 / max(mean_lum, 40.0)))
        im = ImageEnhance.Contrast(im).enhance(1.06)
        im = ImageEnhance.Color(im).enhance(1.06)
        return im

    clean_3w = _clean_3word_hook(hook_3words, badge_text)
    if not clean_3w or clean_3w.strip(".…!؟? ") == "":
        clean_3w = "السر المكشوف!"
    sh_badge = shape_ar(badge_text) if badge_text else ""
    sh_3w = shape_ar(clean_3w)

    # 1. بناء النسخة الأفقية 16:9 (1280x720)
    bg_16x9 = _lift_brightness_and_vibrancy(ImageOps.fit(src_16x9, (1280, 720), method=Image.Resampling.LANCZOS))
    ov = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    drw = ImageDraw.Draw(ov)

    for y in range(470, 720):
        alpha = int(min(230, ((y - 470) / 250.0) * 225))
        drw.line([(0, y), (1280, y)], fill=(4, 6, 14, alpha))

    drw.rectangle([10, 10, 1270, 710], outline=scheme["border"], width=8)
    drw.rectangle([18, 18, 1262, 702], outline=(255, 255, 255, 90), width=2)

    if sh_badge:
        b_font = get_font(32)
        bb = drw.textbbox((0, 0), sh_badge, font=b_font)
        bw, bh = bb[2] - bb[0], bb[3] - bb[1]
        bx1 = (1280 - bw) // 2 - 28
        bx2 = (1280 + bw) // 2 + 28
        drw.rounded_rectangle([bx1, 26, bx2, 26 + bh + 24], radius=18, fill=(8, 12, 22, 235), outline=scheme["border"], width=3)
        drw.text(((1280 - bw) // 2 - bb[0], 36 - bb[1]), sh_badge, font=b_font, fill=(255, 255, 255, 255))

    t_font = get_font(86)
    tb = drw.textbbox((0, 0), sh_3w, font=t_font)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    if tw > 1140:
        t_font = get_font(68)
        tb = drw.textbbox((0, 0), sh_3w, font=t_font)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]

    tx = (1280 - tw) // 2 - tb[0]
    ty = 575 - th // 2 - tb[1]
    pad_x, pad_y = 42, 20
    drw.rounded_rectangle(
        [(1280 - tw) // 2 - pad_x, 575 - th // 2 - pad_y, (1280 + tw) // 2 + pad_x, 575 + th // 2 + pad_y],
        radius=26,
        fill=(6, 10, 20, 230),
        outline=scheme["border"],
        width=4,
    )
    for ox in range(-6, 7, 3):
        for oy in range(-6, 7, 3):
            if ox != 0 or oy != 0:
                drw.text((tx + ox, ty + oy), sh_3w, font=t_font, fill=(0, 0, 0, 255))
    drw.text((tx, ty), sh_3w, font=t_font, fill=scheme["hook_fill"])

    final_16x9 = Image.alpha_composite(bg_16x9.convert("RGBA"), ov).convert("RGB")
    final_16x9 = _apply_pair1_avatar_badge(final_16x9)
    final_16x9.save(str(out_16x9_jpg), "JPEG", quality=96)

    # 2. بناء النسخة الرأسية 9:16 (1080x1920)
    if out_9x16_jpg:
        bg_9x16 = _lift_brightness_and_vibrancy(ImageOps.fit(src_9x16, (1080, 1920), method=Image.Resampling.LANCZOS))
        ov_v = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
        drw_v = ImageDraw.Draw(ov_v)
        for y in range(1180, 1600):
            alpha = int(min(225, ((y - 1180) / 420.0) * 215))
            drw_v.line([(0, y), (1080, y)], fill=(4, 6, 14, alpha))
        drw_v.rectangle([14, 14, 1066, 1906], outline=scheme["border"], width=8)
        if sh_badge:
            b_font_v = get_font(40)
            bb_v = drw_v.textbbox((0, 0), sh_badge, font=b_font_v)
            bw_v, bh_v = bb_v[2] - bb_v[0], bb_v[3] - bb_v[1]
            drw_v.rounded_rectangle(
                [(1080 - bw_v) // 2 - 32, 86, (1080 + bw_v) // 2 + 32, 86 + bh_v + 28],
                radius=20,
                fill=(8, 12, 22, 235),
                outline=scheme["border"],
                width=3,
            )
            drw_v.text(((1080 - bw_v) // 2 - bb_v[0], 98 - bb_v[1]), sh_badge, font=b_font_v, fill=(255, 255, 255, 255))

        v_font = get_font(84)
        vb = drw_v.textbbox((0, 0), sh_3w, font=v_font)
        vw, vh = vb[2] - vb[0], vb[3] - vb[1]
        if vw > 940:
            v_font = get_font(66)
            vb = drw_v.textbbox((0, 0), sh_3w, font=v_font)
            vw, vh = vb[2] - vb[0], vb[3] - vb[1]
        vx = (1080 - vw) // 2 - vb[0]
        vy = 1350 - vh // 2 - vb[1]
        drw_v.rounded_rectangle(
            [(1080 - vw) // 2 - 40, 1350 - vh // 2 - 24, (1080 + vw) // 2 + 40, 1350 + vh // 2 + 24],
            radius=28,
            fill=(6, 10, 20, 232),
            outline=scheme["border"],
            width=4,
        )
        for ox in range(-6, 7, 3):
            for oy in range(-6, 7, 3):
                if ox != 0 or oy != 0:
                    drw_v.text((vx + ox, vy + oy), sh_3w, font=v_font, fill=(0, 0, 0, 255))
        drw_v.text((vx, vy), sh_3w, font=v_font, fill=scheme["hook_fill"])

        final_9x16 = Image.alpha_composite(bg_9x16.convert("RGBA"), ov_v).convert("RGB")
        final_9x16 = _apply_pair1_avatar_badge(final_9x16)
        final_9x16.save(str(out_9x16_jpg), "JPEG", quality=96)

    arr_f = np.asarray(final_16x9, dtype=np.float32)
    lum = (0.299 * arr_f[:, :, 0]) + (0.587 * arr_f[:, :, 1]) + (0.114 * arr_f[:, :, 2])
    mean_l = float(lum.mean())
    std_l = float(lum.std())
    pixel_score = round(min(99.5, (min(mean_l, 155.0) / 155.0) * 48.0 + (min(std_l, 78.0) / 78.0) * 51.5), 2)
    return {"mean_luminance": round(mean_l, 1), "contrast_std": round(std_l, 1), "pixel_score": pixel_score}


def _run_multimodal_vision_judge_on_thumbnails(
    candidate_images: List[Tuple[str, Path, str, str]],
    topic_seed: str,
) -> Dict[str, Any]:
    """
    لجنة القضاة البصريين (Dual Multimodal Vision AI Judges):
    يرسل الصور المصغرة الثلاث الفعليّة المولّدة (`thumb_candidate_A/B/C_16x9.jpg` بعد إضافة النص والإطار)
    إلى قاضيين بصريين مستقلين:
    1. القاضي البصري الأول: `qwen/qwen3.8-27b` (Groq Multimodal Vision)
    2. القاضي البصري الثاني: `gemini-3-flash-preview` (Google Gemini Multimodal Vision)
    ليشاهدا الصور الثلاث بأعينهما ويحكما على السطوع، تعابير الوجه، وضوح اللغز، وصحة النص العربي!
    """
    if not candidate_images:
        return {}

    prompt_txt = (
        f"أنت خبير عالمي في تصميم الصور المصغرة الفيروسية على يوتيوب وفيسبوك (YouTube & Facebook CTR Vision Judge).\n"
        f"موضوع الفيديو: «{topic_seed}»\n"
        f"أمامك 3 صور مصغرة مرشحة (Variant A, Variant B, Variant C) بنفس الترتيب.\n"
        f"افحص كل صورة بصرياً بدقة شديدة:\n"
        f"1. السطوع والوضوح الفوري: هل الصورة ساطعة ومشعة وتخطف العين في أقل من 0.3 ثانية على الموبايل أم معتمة؟\n"
        f"2. التكوين البصري: هل الدليل/العنصر الغامض للقصة واضح ومكبر في مركز الكادر بجانب المكان؟ (يُرفض أي شخص/وجه/يد داخل مشهد القصة؛ يُسمح فقط بأفاتار العلامة الدائري الصغير في أعلى اليمين للزوج1، ولا يُحسب بطلًا للمشهد).\n"
        f"3. النص المكتوب على الصورة: هل النص العربي المكتوب داخل الإطار السفلي واضح وكامل وليس مجرد نقاط '...'؟ (أعطِ درجة 0 لأي صورة مكتوب عليها '...' فقط!).\n"
        f"أخرج JSON فقط بهذا الشكل:\n"
        f'{{"vision_scores": {{"A": 96, "B": 89, "C": 92}}, "vision_winner": "A", "vision_critique_ar": "تحليل بصري دقيق لسبب تفوق الصورة الفائزة وما يميزها"}}'
    )

    content_blocks: List[Dict[str, Any]] = [{"type": "text", "text": prompt_txt}]
    gemini_parts: List[Dict[str, Any]] = [{"text": prompt_txt}]

    for vid, img_p, title_txt, hook_txt in candidate_images:
        if not img_p.exists():
            continue
        try:
            from PIL import Image

            with Image.open(img_p) as im:
                im_small = im.convert("RGB").resize((640, 360))
                buf = io.BytesIO()
                im_small.save(buf, format="JPEG", quality=82)
                b64_str = base64.b64encode(buf.getvalue()).decode("utf-8")
            label_line = f"--- Candidate Variant {vid} (Title: {title_txt} | Hook Text: {hook_txt}) ---"
            content_blocks.append({"type": "text", "text": label_line})
            content_blocks.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_str}"}})
            gemini_parts.append({"text": label_line})
            gemini_parts.append({"inlineData": {"mimeType": "image/jpeg", "data": b64_str}})
        except Exception:
            continue

    qwen_vision_res: Dict[str, Any] = {}
    gemini_vision_res: Dict[str, Any] = {}

    # 1. القاضي البصري الأول: Groq Qwen3.8-27B Vision
    for g_key in _get_groq_keys()[:3]:
        try:
            r = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {g_key}", "Content-Type": "application/json"},
                json={
                    "model": "qwen/qwen3.8-27b",
                    "messages": [{"role": "user", "content": content_blocks}],
                    "temperature": 0.25,
                    "max_tokens": 900,
                    "reasoning_effort": "none",
                    "response_format": {"type": "json_object"},
                },
                timeout=28,
            )
            if r.status_code == 200:
                txt = r.json()["choices"][0]["message"]["content"]
                parsed = _extract_json_dict(txt)
                if parsed and isinstance(parsed.get("vision_scores"), dict):
                    qwen_vision_res = parsed
                    break
        except Exception:
            continue

    # 2. القاضي البصري الثاني: Google Gemini-3-Flash Vision
    try:
        from story_brain import _get_gemini_keys

        for gk in _get_gemini_keys()[:2]:
            for g_mdl in ["gemini-3-flash-preview", "gemini-3.1-flash-lite"]:
                try:
                    r_g = requests.post(
                        f"https://generativelanguage.googleapis.com/v1beta/models/{g_mdl}:generateContent?key={gk}",
                        json={
                            "contents": [{"parts": gemini_parts}],
                            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.25},
                        },
                        timeout=22,
                    )
                    if r_g.status_code == 200:
                        txt_g = r_g.json()["candidates"][0]["content"]["parts"][0]["text"]
                        parsed_g = _extract_json_dict(txt_g)
                        if parsed_g and isinstance(parsed_g.get("vision_scores"), dict):
                            gemini_vision_res = parsed_g
                            break
                except Exception:
                    continue
            if gemini_vision_res:
                break
    except Exception:
        pass

    merged_scores: Dict[str, float] = {}
    q_scores = qwen_vision_res.get("vision_scores", {}) if isinstance(qwen_vision_res, dict) else {}
    g_scores = gemini_vision_res.get("vision_scores", {}) if isinstance(gemini_vision_res, dict) else {}

    for vid, _, _, _ in candidate_images:
        qs = float(q_scores.get(vid, 0))
        gs = float(g_scores.get(vid, 0))
        if qs > 0 and gs > 0:
            merged_scores[vid] = round((qs + gs) / 2.0, 2)
        elif qs > 0:
            merged_scores[vid] = round(qs, 2)
        elif gs > 0:
            merged_scores[vid] = round(gs, 2)
        else:
            merged_scores[vid] = 92.0

    critiques = []
    if qwen_vision_res.get("vision_critique_ar"):
        critiques.append(f"[Qwen3.8-27B Vision]: {qwen_vision_res['vision_critique_ar']}")
    if gemini_vision_res.get("vision_critique_ar"):
        critiques.append(f"[Gemini-3-Flash Vision]: {gemini_vision_res['vision_critique_ar']}")

    best_v = max(merged_scores, key=lambda k: merged_scores[k]) if merged_scores else "A"
    return {
        "vision_scores": merged_scores,
        "vision_winner": best_v,
        "vision_critique_ar": " | ".join(critiques),
        "qwen_vision_judge": qwen_vision_res,
        "gemini_vision_judge": gemini_vision_res,
    }


def render_ab_thumbnail_candidates(
    video_path: Path,
    packaging_result: Dict[str, Any],
    work_dir: Path,
    channel_badge: str = "",
) -> List[Dict[str, Any]]:
    """
    المرحلة الثانية (Multi-AI Thumbnail Studio & 4-Judge Jury):
    1. يولّد 3 لوحات بصرية أصلية مخصصة عالية السطوع عبر `FLUX.1-schnell` لكل من البدائل (A, B, C).
    2. يركّب الإضاءة، التوهج، والـ 3 كلمات على كل مرشح.
    3. يعرض الصور الثلاث المولّدة على القاضي البصري `Llama-4-Scout-17B Vision` + القاضيين التحريريين
       (`GPT-OSS-120B` + `Llama-3.3-70B`) + مدقق السطوع الرقمي لاختيار الصورة المصغرة رقم #1!
    4. يعتمد الصورة الفائزة كغلاف رسمي (`cover_16x9_*` و `cover_9x16_*`) ويحدّث العنوان الفائز.
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    variants = packaging_result.get("variants", [])
    if not variants:
        return []

    color_schemes = [
        {"border": (255, 210, 0, 255), "hook_fill": (255, 230, 0, 255)},    # Variant A: Cyber Gold
        {"border": (255, 65, 55, 255), "hook_fill": (255, 245, 210, 255)},  # Variant B: Crimson Alert
        {"border": (0, 230, 255, 255), "hook_fill": (255, 225, 0, 255)},    # Variant C: Electric Cyan & Gold
    ]

    candidates_out: List[Dict[str, Any]] = []
    vision_inputs: List[Tuple[str, Path, str, str]] = []
    editorial_scores = (packaging_result.get("editorial_jury_verdict") or {}).get("combined_scores", {})
    topic_seed = packaging_result.get("winner_title", "")

    # توليد اللوحات الـ 3 الأفقية (A, B, C) عبر FLUX.1-schnell الأصلي لعرضها على لجنة القضاة الخمسة
    for idx, v in enumerate(variants[:3]):
        vid = str(v.get("id", chr(65 + idx))).upper()
        scheme = color_schemes[idx % len(color_schemes)]

        raw_hook = str(
            v.get("thumb_text_3words")
            or v.get("thumb_3words")
            or packaging_result.get("winner_thumb_3words")
            or ""
        ).strip()
        if not raw_hook or raw_hook.strip(".…!؟? ") == "" or "<" in raw_hook or "السر جوه الخزنة" in raw_hook:
            raw_hook = _extract_fallback_3words(v.get("final_title", ""), topic_seed)
        words = raw_hook.split()
        hook_text = " ".join(words[:4]) if words else _extract_fallback_3words(v.get("final_title", ""), topic_seed)

        t_prompt = str(v.get("thumb_visual_prompt") or packaging_result.get("winner_thumb_prompt") or topic_seed).strip()
        flux_16x9_jpg = work_dir / f"_flux_thumb_16x9_{vid}.jpg"

        if not flux_16x9_jpg.exists():
            _generate_flux_thumbnail_artwork(t_prompt, flux_16x9_jpg, is_vertical=False, seed_idx=idx + 1)

        # 🧹 بند 5: الصورة المصغّرة لازم تكون **من كادر الفيديو نفسه** — لو توليد الغلاف
        # فشل، نأخذ لقطة حقيقية من الفيديو بدل أي بديل من خارج الفيديو.
        if not flux_16x9_jpg.exists() and video_path and video_path.exists():
            subprocess.run(
                ["ffmpeg", "-y", "-ss", "0.5", "-i", str(video_path), "-frames:v", "1", "-q:v", "2", str(flux_16x9_jpg)],
                capture_output=True,
            )

        if not flux_16x9_jpg.exists():
            continue

        cand_16x9 = work_dir / f"thumb_candidate_{vid}_16x9.jpg"
        cand_9x16 = work_dir / f"thumb_candidate_{vid}_9x16.jpg"
        pix_metrics = _enhance_and_composite_viral_thumbnail(
            raw_16x9_path=flux_16x9_jpg,
            hook_3words=hook_text,
            badge_text=channel_badge,
            scheme=scheme,
            out_16x9_jpg=cand_16x9,
            out_9x16_jpg=cand_9x16,
            raw_9x16_path=flux_16x9_jpg,
        )

        # أرسل الصورة النهائية المركبة (مع النص والإطار) للقاضيين البصريين ليتحققا من جودة النص والصورة معاً!
        vision_inputs.append((vid, cand_16x9, v.get("final_title", ""), hook_text))
        ed_score = float(editorial_scores.get(vid, (v.get("scores") or {}).get("total", 92)))

        candidates_out.append(
            {
                "variant_id": vid,
                "idx": idx,
                "scheme": scheme,
                "title": v.get("final_title", ""),
                "thumb_text_3words": hook_text,
                "thumb_visual_prompt": t_prompt,
                "flux_16x9_jpg": str(flux_16x9_jpg),
                "path": str(cand_16x9),
                "path_16x9": str(cand_16x9),
                "path_9x16": str(cand_9x16),
                "editorial_score": ed_score,
                "pixel_score": pix_metrics["pixel_score"],
                "mean_luminance": pix_metrics["mean_luminance"],
                "contrast_std": pix_metrics["contrast_std"],
            }
        )

    # استدعاء لجنة القضاة البصريين (Qwen3.8-27B Vision + Gemini-3-Flash Vision) لفحص الصور الثلاث المركّبة فعلياً!
    vision_verdict = _run_multimodal_vision_judge_on_thumbnails(vision_inputs, topic_seed)
    vision_scores = vision_verdict.get("vision_scores", {}) if isinstance(vision_verdict, dict) else {}
    vision_critique = vision_verdict.get("vision_critique_ar", "") if isinstance(vision_verdict, dict) else ""

    for c in candidates_out:
        vid = c["variant_id"]
        v_score = float(vision_scores.get(vid, 92.0))
        c["vision_judge_score"] = v_score
        c["combined_score"] = round(
            (v_score * 0.45) + (c["editorial_score"] * 0.35) + (c["pixel_score"] * 0.20),
            2,
        )

    candidates_out.sort(key=lambda x: x["combined_score"], reverse=True)

    if candidates_out:
        best = candidates_out[0]
        win_vid = best["variant_id"]
        # توليد لوحة رأسية أصلية 9:16 (768x1344) مخصصة للفائز الأول عبر FLUX.1-schnell لضمان عدم اقتصاص الوجه أو الدليل!
        flux_win_9x16 = work_dir / f"_flux_thumb_9x16_{win_vid}.jpg"
        if not flux_win_9x16.exists():
            _generate_flux_thumbnail_artwork(
                best["thumb_visual_prompt"],
                flux_win_9x16,
                is_vertical=True,
                seed_idx=best.get("idx", 0) + 11,
            )
        if flux_win_9x16.exists():
            _enhance_and_composite_viral_thumbnail(
                raw_16x9_path=Path(best["flux_16x9_jpg"]),
                hook_3words=best["thumb_text_3words"],
                badge_text=channel_badge,
                scheme=best["scheme"],
                out_16x9_jpg=Path(best["path_16x9"]),
                out_9x16_jpg=Path(best["path_9x16"]),
                raw_9x16_path=flux_win_9x16,
            )
        packaging_result["winning_variant"] = best["variant_id"]
        if best.get("title"):
            packaging_result["winner_title"] = best["title"]
        if best.get("thumb_text_3words"):
            packaging_result["winner_thumb_3words"] = best["thumb_text_3words"]
        if best.get("thumb_visual_prompt"):
            packaging_result["winner_thumb_prompt"] = best["thumb_visual_prompt"]
            packaging_result["first_scene_visual_prompt_en"] = best["thumb_visual_prompt"]
        packaging_result["vision_jury_verdict"] = {
            "winning_variant": best["variant_id"],
            "combined_score": best["combined_score"],
            "vision_judge_score": best.get("vision_judge_score"),
            "editorial_score": best.get("editorial_score"),
            "pixel_score": best.get("pixel_score"),
            "mean_luminance": best.get("mean_luminance"),
            "vision_judge_summary_ar": vision_critique,
        }

        print(
            f"[👁️ 4-AI Thumbnail Jury Verdict] Winner={best['variant_id']} "
            f"(Combined={best['combined_score']} | Vision={best.get('vision_judge_score')} "
            f"| Editorial={best.get('editorial_score')} | Brightness={best.get('mean_luminance')}) "
            f"| Critique: {vision_critique[:140]}"
        )

        # حفظ الصورة المصغرة الفائزة كغلاف رسمي للفيديو (16:9 و 9:16)
        if video_path:
            import shutil

            out_dir = video_path.parent
            stem = video_path.stem
            cov_16x9_jpg = out_dir / f"cover_16x9_{stem}.jpg"
            cov_16x9_png = out_dir / f"cover_16x9_{stem}.png"
            cov_9x16_jpg = out_dir / f"cover_9x16_{stem}.jpg"
            cov_9x16_png = out_dir / f"cover_9x16_{stem}.png"
            try:
                shutil.copyfile(best["path_16x9"], str(cov_16x9_jpg))
                shutil.copyfile(best["path_16x9"], str(cov_16x9_png))
                shutil.copyfile(best["path_9x16"], str(cov_9x16_jpg))
                shutil.copyfile(best["path_9x16"], str(cov_9x16_png))
            except Exception:
                pass

    return candidates_out


# ══════════════════════════ تسجيل تجارب الأغلفة A/B ══════════════════════════
_AB_REGISTRY = Path(__file__).resolve().parent / "state" / "ab_packaging_registry.json"


def register_ab_experiment(channel: Dict[str, Any], video_id: str,
                           packaging_bundle: Dict[str, Any],
                           candidates: List[Dict[str, Any]]) -> bool:
    """يسجّل نتيجة تحكيم الأغلفة في state/ab_packaging_registry.json.

    كان الكود بينادي على الدالة دي من غير ما تكون موجودة → كان بيطلع
    ImportError وكل تسجيل التجارب كان بيضيع. هنا بقت موجودة فعلاً.
    """
    try:
        _AB_REGISTRY.parent.mkdir(parents=True, exist_ok=True)
        data = {"experiments": []}
        if _AB_REGISTRY.exists():
            try:
                _prev = json.loads(_AB_REGISTRY.read_text(encoding="utf-8"))
                if isinstance(_prev, dict) and isinstance(_prev.get("experiments"), list):
                    data = _prev
            except Exception:
                pass
        winner = ""
        if candidates:
            _w = candidates[0] or {}
            winner = str(_w.get("id") or _w.get("variant") or "A").upper()
        data["experiments"].append({
            "timestamp": int(time.time()),
            "channel_id": str(channel.get("id") or ""),
            "channel_name": str(channel.get("name") or ""),
            "channel_slug": str(channel.get("slug") or ""),
            "youtube_video_id": str(video_id or ""),
            "active_variant": winner,
            "rotation_step": len(data["experiments"]) % 3,
            "winner_title": str((packaging_bundle or {}).get("winner_title") or ""),
            "thumb_3words": str((packaging_bundle or {}).get("winner_thumb_3words") or ""),
            "candidates_count": len(candidates or []),
        })
        # حد أقصى 2000 تجربة عشان الملف مايكبيرش
        data["experiments"] = data["experiments"][-2000:]
        _AB_REGISTRY.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[AB-Lab] تم تسجيل تجربة الغلاف للقناة {channel.get('name')} — الفائز {winner}")
        return True
    except Exception as e:
        print(f"[!] تسجيل تجربة الغلاف فشل: {type(e).__name__}: {e}")
        return False
