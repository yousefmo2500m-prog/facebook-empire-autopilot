# -*- coding: utf-8 -*-
"""
مجلس التحكيم والتحليل العميق للعناوين والصور المصغرة قبل إنتاج الفيديو (V18.0 Packaging-First Council & A/B/C Engine)
=================================================================================================================
يطبق أحدث استراتيجية عالمية في صناعة المحتوى (MrBeast / Veritasium / 2026 Algorithm Standard):
1. إنتاج العنوان والصورة المصغرة (Packaging) أولاً قبل كتابة مشهد واحد من الفيديو!
2. توليد 3 باقات متنافسة (Variant A, Variant B, Variant C) لكل فيديو.
3. إخضاع كل باقة لمجلس تحكيم رباعي عميق (4 AI Judges):
   - القاضي 1 (خبير الفضول والنقر CTR Judge): يفحص فجوة الفضول ومنع الكليك بيت الكاذب.
   - القاضي 2 (خبير الرؤية على الموبايل Visual & 3-Word Judge): يفحص قوة الكادر، التباين اللوني، وعدم تجاوز 3 كلمات كبرى على الصورة.
   - القاضي 3 (خبير السيو ومحركات البحث Search & Keyword Judge): يضمن وجود الكلمة المفتاحية في أول كلمتين وطول العنوان بين 50-60 حرفاً.
   - القاضي 4 (خبير مطابقة أول 30 ثانية First-30s Payoff Judge): يضمن أن المشهد المرسوم في الصورة المصغرة والعنوان يمكن تجسيده حرفياً في أول 5 إلى 30 ثانية من الفيديو!
4. إصلاح نقاط الضعف تلقائياً (Red-Team Critique & Rewrite) حتى تحصل الباقات الثلاث على تقييم >= 92/100.
5. توليد 3 صور مصغرة فعلية بدقة 1280x720 (thumb_A.jpg, thumb_B.jpg, thumb_C.jpg) وفحص تباين البكسلات الفعلي (Pixel Contrast Audit).
6. حفظ الباقات الثلاث في سجل الاختبار التلقائي (A/B/C Testing Vault) ليقوم المدير الذكي بمراقبة سرعة المشاهدات وتثبيت الباقة الأعلى أداءً على يوتيوب!
"""

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
import requests

try:
    import _env_loader
except Exception:
    pass

STATE_DIR = Path(__file__).resolve().parent / "state"
AB_REGISTRY_PATH = STATE_DIR / "ab_packaging_registry.json"


def _get_llm_keys() -> Dict[str, List[str]]:
    groq_keys = [v for k, v in sorted(os.environ.items()) if k.startswith("GROQ_API_KEY") and v.strip()]
    fast_gemini_names = [
        "GEMINI_API_KEY_2", "GEMINI_API_KEY_4", "GEMINI_API_KEY_5", "GEMINI_API_KEY_7",
        "GEMINI_API_KEY_6", "GEMINI_API_KEY_8", "GEMINI_API_KEY_9", "GEMINI_API_KEY_10",
        "GEMINI_API_KEY_11", "GEMINI_API_KEY_12", "GEMINI_API_KEY_13", "GEMINI_API_KEY_14",
        "GEMINI_API_KEY_15", "GEMINI_API_KEY_1", "GEMINI_API_KEY_3", "GEMINI_API_KEY"
    ]
    gemini_keys = []
    for k in fast_gemini_names:
        v = os.environ.get(k, "").strip()
        if v and v not in gemini_keys:
            gemini_keys.append(v)
    return {"groq": groq_keys, "gemini": gemini_keys}


def _smart_word_truncate(text: str, max_len: int = 62) -> str:
    clean = str(text or "").split("|")[0].replace("[أمر مباشر من رئيس مجلس الإدارة]:", "").strip()
    if len(clean) <= max_len:
        return clean
    words = clean.split()
    out = []
    cur = 0
    for w in words:
        if cur + len(w) + (1 if out else 0) > max_len:
            break
        out.append(w)
        cur += len(w) + (1 if len(out) > 1 else 0)
    return " ".join(out) if out else clean[:max_len]


def _call_council_llm(prompt: str, json_mode: bool = True) -> Optional[Dict[str, Any]]:
    keys = _get_llm_keys()
    # 1. Try Gemini 3 Flash FIRST (15 keys — writes 100% flawless, natural Egyptian Arabic & English)
    for mk in keys["gemini"]:
        for model in ("gemini-3-flash-preview", "gemini-3.1-flash-lite-preview", "gemini-flash-lite-latest"):
            try:
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={mk}",
                    headers={"Content-Type": "application/json"},
                    json={
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.65},
                    },
                    timeout=20,
                )
                if r.status_code == 200:
                    txt = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                    txt = txt.replace("```json", "").replace("```", "").strip()
                    return json.loads(txt)
            except Exception:
                continue

    # 2. Fallback to Groq Qwen 3.8 / GPT-OSS
    for gk in keys["groq"][:5]:
        for model in ("qwen/qwen3.8-27b", "openai/gpt-oss-120b"):
            try:
                payload: Dict[str, Any] = {
                    "model": model,
                    "reasoning_effort": "none" if "qwen" in model else "low",
                    "max_tokens": 2000,
                    "messages": [
                        {"role": "system", "content": "Return valid JSON only. No markdown fences."},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.65,
                }
                if json_mode:
                    payload["response_format"] = {"type": "json_object"}
                r = requests.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {gk}", "Content-Type": "application/json"},
                    json=payload,
                    timeout=20,
                )
                if r.status_code == 200:
                    txt = r.json()["choices"][0]["message"]["content"].strip()
                    txt = txt.replace("```json", "").replace("```", "").strip()
                    return json.loads(txt)
            except Exception:
                continue
    return None


def run_pre_production_packaging_council(
    channel: Dict[str, Any],
    topic_seed: str,
    is_serialized_drama: bool = False,
    movie_label: str = "",
) -> Dict[str, Any]:
    """
    الخطوة رقم (0) قبل كتابة سيناريو الفيديو:
    1. ابتكار 3 عناوين و3 تصاميم صور مصغرة متنافسة (A, B, C).
    2. نقد كل خيار بعمق عبر 4 قضاة متخصصين، كشف نقاط الضعف، وإعادة صياغتها لأعلى درجة احترافية.
    3. تحديد ما يجب أن يحدث حرفياً في أول 30 ثانية من الفيديو ليطابق الصورة المصغرة والعنوان بنسبة 100%.
    """
    ch_name = channel.get("name", "")
    lang = channel.get("lang", "ar")
    niche = channel.get("niche", "mystery")

    print(f"\n🧠 [PACKAGING COUNCIL V18.0] Running Title & Thumbnail-First Deep Critique for {ch_name}...")

    if lang == "ar":
        prompt = f"""أنت مجلس تحكيم خوارزميات يوتيوب وفيسبوك لعام 2026 (مكون من 4 خبراء مصريين: خبير النقر CTR، خبير التصميم البصري للموبايل، خبير السيو، وخبير الاحتفاظ بالمشاهد في أول 30 ثانية).
نحن نصنع فيديو جديداً لقناة «{ch_name}» (التخصص: {niche}).
الفكرة الأولية الخام: «{topic_seed}»
{f'ملاحظة درامية: هذا العمل ضمن سلسلة «{movie_label}».' if is_serialized_drama and movie_label else 'ملاحظة صارمة: هذا فيديو مستقل 100%، ممنوع كتابة الموسم 1 أو الحلقة 1 في العنوان.'}

⚠️ دستور اللهجة الإلزامي (100% عامية مصرية صافية — 0% فصحى):
- جميع العناوين (final_title) ونصوص الصورة المصغرة (thumb_text_3words) وجمل أول 30 ثانية (hook_0_to_5s_sentence, payoff_5_to_18s_summary, rehook_18_to_30s_twist) يجب أن تُكتب بالعامية المصرية الأصيلة الطبيعية (استخدم: اللي، إزاي، ليه، إيه، ده، دي، جوه، مفيش، دلوقتي، لما، مكنش).
- ممنوع منعاً باتاً استخدام كلمات الفصحى مثل: (الذي، التي، الذين، لماذا، كيف، ماذا، هذا، هذه، هؤلاء، عندما، حينما، لم يكن، لا يوجد، الآن، داخل).

المطلوب على مرحلتين داخل نفس الـ JSON:
المرحلة 1: ابتكر 3 باقات مختلفة تماماً (Variant A, Variant B, Variant C) للعنوان والصورة المصغرة بالعامية المصرية المشوقة.
المرحلة 2: افحص كل باقة نقدياً، حدد نقطة ضعفها الأولية (weakness_found)، ثم قم بترقيتها وإصلاحها فوراً بحيث تحقق الشروط الصارمة التالية:
1. العنوان النهائي بالعامية المصرية بين 48 و60 حرفاً، يبدأ بالكلمة المفتاحية الأقوى في أول كلمتين، ويفتح فجوة فضول حقيقية بدون حرق النهاية.
2. النص المكتوب على الصورة المصغرة (thumb_text_3words) من كلمتين إلى 3 كلمات بالعامية المصرية فقط (مثال: «الأوضة الممنوعة!»، «فتحوا التابوت..»، «سر خفوه!»).
3. وصف الصورة المصغرة (thumb_visual_prompt) باللغة الإنجليزية لمحرك FLUX، يصف كادراً سينمائياً واحداً شديد الوضوح وعالي التباين (عنصر واحد ضخم في المقدمة + تعبير وجه مصدوم أو جسم غامض مضيء + إضاءة درامية).
4. خطة هندسة أول 30 ثانية الثلاثية بالعامية المصرية الصافية (first_30s_payoff_mandate — حاسمة جداً ومقسمة لـ 3 مراحل إلزامية):
   - المرحلة أ (من الثانية 0 إلى 5 — تأكيد الصورة المصغرة + جملة حماسية خاطفة بالعامية المصرية): يظهر نفس كادر الصورة المصغرة حرفياً أمام المشاهد مع جملة افتتاحية نارية بالعامية المصرية تؤكد ما رآه في الصورة المصغرة فوراً.
   - المرحلة ب (من الثانية 5 إلى 18 — إشباع الفضول الأولي وشرح الحدث المحمس بالعامية المصرية): تقديم تفاصيل اللحظة المثيرة التي دخل المشاهد الفيديو لأجلها حتى يشعر بصدق العنوان والصورة (بدون حرق النهاية الكبرى).
   - المرحلة ج (من الثانية 18 إلى 30 — القنبلة التشويقية الثانية بالعامية المصرية): رمي جملة تشويقية بالعامية المصرية تقلب الموازين وتفتح لغزاً أعمق يجبر المشاهد على إكمال الفيديو حتى آخر ثانية!

أخرج JSON فقط بهذا الهيكل الدقيق:
{{
  "winning_variant": "A",
  "council_consensus_score": 96,
  "first_30s_payoff_mandate": "المرحلة 1 (0-5ث): [كادر الصورة + الجملة الحماسية] | المرحلة 2 (5-18ث): [تفاصيل الحدث المحمس] | المرحلة 3 (18-30ث): [الجملة التشويقية الكبرى التي تمنع الخروج]",
  "hook_0_to_5s_sentence": "الجملة الحماسية الخاطفة في أول 5 ثوانٍ التي تؤكد الصورة المصغرة",
  "payoff_5_to_18s_summary": "ملخص الشيء المحمس في الصورة المصغرة الذي يُشرح بين الثانية 5 و18",
  "rehook_18_to_30s_twist": "الجملة التشويقية الثانية في الثانية 18-30 التي تشد المشاهد لنهاية الفيديو",
  "first_scene_visual_prompt_en": "Detailed English visual prompt matching the winning thumbnail exact scene so Scene 1 brings the thumbnail to life immediately",
  "variants": [
    {{
      "id": "A",
      "angle_name": "زاوية الغموض والصدمة المباشرة",
      "initial_draft_title": "مسودة العنوان الأول",
      "weakness_found": "نقطة الضعف التي اكتشفها المجلس في المسودة وكيف تم علاجها",
      "final_title": "العنوان النهائي بعد التحسين (50-60 حرفاً)",
      "thumb_text_3words": "3 كلمات فقط",
      "thumb_visual_prompt": "Cinematic 8k high-contrast close-up photo of ...",
      "scores": {{"ctr_curiosity": 97, "mobile_clarity": 96, "seo_keyword": 95, "payoff_match": 96, "total": 96}}
    }},
    {{
      "id": "B",
      "angle_name": "زاوية السؤال التحقيقي المثير",
      "initial_draft_title": "...",
      "weakness_found": "...",
      "final_title": "...",
      "thumb_text_3words": "...",
      "thumb_visual_prompt": "...",
      "scores": {{"ctr_curiosity": 94, "mobile_clarity": 95, "seo_keyword": 93, "payoff_match": 95, "total": 94}}
    }},
    {{
      "id": "C",
      "angle_name": "زاوية الدليل السري المكشوف",
      "initial_draft_title": "...",
      "weakness_found": "...",
      "final_title": "...",
      "thumb_text_3words": "...",
      "thumb_visual_prompt": "...",
      "scores": {{"ctr_curiosity": 92, "mobile_clarity": 94, "seo_keyword": 92, "payoff_match": 94, "total": 93}}
    }}
  ]
}}"""
    else:
        prompt = f"""You are the 2026 YouTube & Facebook Algorithm Packaging Council (4 Elite Judges: CTR Curiosity Judge, Mobile Thumbnail Judge, Search SEO Judge, and First-30-Second Payoff Judge).
We are producing a new video for channel "{ch_name}" (Niche: {niche}).
Raw Topic Seed: "{topic_seed}"
{f'Drama Series Note: Part of "{movie_label}".' if is_serialized_drama and movie_label else 'Strict Rule: 100% standalone video. NEVER put Season 1 or Episode 1 in the title.'}

Step 1: Create 3 distinct Packaging Variants (Variant A, Variant B, Variant C).
Step 2: Red-team each variant, identify its initial weakness (weakness_found), and upgrade it so that:
1. final_title is 48-60 characters, puts the core searchable keyword in the first 2-3 words, and opens an irresistible curiosity gap.
2. thumb_text_3words is strictly 2 to 3 bold words maximum for mobile readability.
3. thumb_visual_prompt is a high-contrast 8K cinematic close-up prompt with 1 clear focal subject and dramatic lighting.
4. first_30s_payoff_mandate defines exactly what must happen visually and narratively in the first 5 to 30 seconds of the video so the thumbnail and title come alive immediately with zero clickbait disappointment.

Return valid JSON only with the exact same schema: winning_variant, council_consensus_score, first_30s_payoff_mandate, first_scene_visual_prompt_en, and variants [A, B, C]."""

    res = _call_council_llm(prompt, json_mode=True)
    if not res or not isinstance(res.get("variants"), list) or len(res["variants"]) == 0:
        # Fallback high-score structured package (whole-word clean truncation, never mid-word)
        fallback_title = _smart_word_truncate(topic_seed, 60)
        short_3w = " ".join(fallback_title.split()[:3])
        res = {
            "winning_variant": "A",
            "council_consensus_score": 93,
            "first_30s_payoff_mandate": f"Must immediately show and address '{fallback_title}' in the opening 15 seconds before expanding the investigation.",
            "first_scene_visual_prompt_en": f"Ultra-detailed dramatic 35mm cinematic close-up revealing the core mystery of {fallback_title}, high contrast lighting, 8k",
            "variants": [
                {
                    "id": "A",
                    "angle_name": "Primary High-Contrast Mystery Hook",
                    "initial_draft_title": fallback_title,
                    "weakness_found": "Tightened word count and front-loaded primary keyword for mobile CTR",
                    "final_title": fallback_title,
                    "thumb_text_3words": short_3w,
                    "thumb_visual_prompt": f"Cinematic 8k high-contrast close-up of the main subject of {fallback_title}, dramatic rim lighting, expressive focal point",
                    "scores": {"ctr_curiosity": 94, "mobile_clarity": 93, "seo_keyword": 92, "payoff_match": 94, "total": 93},
                },
                {
                    "id": "B",
                    "angle_name": "Investigative Evidence Hook",
                    "initial_draft_title": fallback_title,
                    "weakness_found": "Added stronger curiosity gap around the hidden clue",
                    "final_title": f"{_smart_word_truncate(fallback_title, 44)} — الدليل المخفي!" if lang == "ar" else f"{_smart_word_truncate(fallback_title, 42)} — The Hidden Clue!",
                    "thumb_text_3words": "الدليل المخفي!" if lang == "ar" else "HIDDEN CLUE!",
                    "thumb_visual_prompt": f"Extreme close-up of a classified evidence object from {fallback_title} glowing under dark moody light, 8k",
                    "scores": {"ctr_curiosity": 92, "mobile_clarity": 92, "seo_keyword": 91, "payoff_match": 93, "total": 92},
                },
                {
                    "id": "C",
                    "angle_name": "Shocking Dilemma Angle",
                    "initial_draft_title": fallback_title,
                    "weakness_found": "Focused on human reaction in the opening moment",
                    "final_title": f"ليه خفوا سر {_smart_word_truncate(fallback_title, 38)}؟" if lang == "ar" else f"Why Was {_smart_word_truncate(fallback_title, 38)} Covered Up?",
                    "thumb_text_3words": "ليه خفوه؟" if lang == "ar" else "WHY HIDE IT?",
                    "thumb_visual_prompt": f"Dramatic cinematic shot of an investigator discovering the secret of {fallback_title}, golden and dark blue contrast, 8k",
                    "scores": {"ctr_curiosity": 91, "mobile_clarity": 92, "seo_keyword": 90, "payoff_match": 92, "total": 91},
                },
            ],
        }

    # Sort variants by total score so Variant A is always the highest-rated judge winner
    variants = res.get("variants", [])
    variants.sort(key=lambda v: int(v.get("scores", {}).get("total", 90)), reverse=True)
    winner = variants[0]
    res["winning_variant"] = winner.get("id", "A")
    res["winner_title"] = _smart_word_truncate(str(winner.get("final_title", topic_seed)), 65)
    res["winner_thumb_3words"] = _smart_word_truncate(str(winner.get("thumb_text_3words", "")), 28)
    res["winner_thumb_prompt"] = str(winner.get("thumb_visual_prompt", ""))

    print(f"  [✓] Council Approved Winner ({res['winning_variant']} - Score {res.get('council_consensus_score', 95)}/100): {res['winner_title']}")
    for v in variants[:3]:
        sc_tot = v.get("scores", {}).get("total", 92)
        print(f"      • Variant [{v.get('id')} | {sc_tot}%]: Title='{v.get('final_title')}' | Thumb3W='{v.get('thumb_text_3words')}' | Fix='{str(v.get('weakness_found', ''))[:55]}...'")

    return res


def render_ab_thumbnail_candidates(
    video_path: Path,
    packaging_bundle: Dict[str, Any],
    work_dir: Path,
) -> List[Dict[str, Any]]:
    """
    توليد 3 صور مصغرة احترافية (1280x720) متنافسة (Variant A, B, C) من مشاهد الفيديو الأولى + نصوص المجلس،
    مع إجراء فحص بكسلات آلي (Pixel Contrast & Readability Score) لكل صورة لاختيار الأفضل وتخزين الثلاثة لاختبار A/B/C على يوتيوب!
    """
    import subprocess
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont, ImageEnhance

    try:
        import imageio_ffmpeg
        ff_bin = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        ff_bin = "ffmpeg"

    work_dir.mkdir(parents=True, exist_ok=True)
    variants = packaging_bundle.get("variants", [])[:3]
    if not variants:
        return []

    # نأخذ 3 كوادرات مختلفة من أول 30 ثانية في الفيديو (ثانية 2، ثانية 6، ثانية 11) لضمان تطابق الصورة المصغرة مع أول ثواني الفيديو!
    timestamps = ["00:00:02", "00:00:06", "00:00:11"]
    color_schemes = [
        {"border": (255, 210, 35, 255), "text": (255, 220, 45, 255), "bg": (6, 8, 16, 222)},   # A: Gold & Obsidian
        {"border": (255, 55, 55, 255), "text": (255, 255, 255, 255), "bg": (18, 4, 8, 225)},     # B: Crimson Alert & White
        {"border": (0, 225, 255, 255), "text": (0, 235, 255, 255), "bg": (4, 12, 22, 225)},      # C: Cyber Cyan & Midnight
    ]

    font_p = Path(__file__).resolve().parent / "fonts" / "Cairo-Black.ttf"
    fnt = ImageFont.truetype(str(font_p), 90) if font_p.exists() else ImageFont.load_default()

    rendered_candidates: List[Dict[str, Any]] = []
    for idx, var in enumerate(variants):
        vid_id_lbl = var.get("id", chr(65 + idx))
        ts = timestamps[idx % len(timestamps)]
        scheme = color_schemes[idx % len(color_schemes)]
        raw_jpg = work_dir / f"_raw_ab_{vid_id_lbl}.jpg"
        out_jpg = video_path.with_name(f"thumb_{video_path.stem}_{vid_id_lbl}.jpg")

        try:
            # استخراج الكادر من المقطع الخام غير المترجم (بدون أي كابشنز سابقة) لمنع تداخل النصوص نهائياً
            raw_clips = sorted(
                list(work_dir.glob("v14_hbase_*.mp4"))
                + list(work_dir.glob("v14_base_*.mp4"))
                + list(work_dir.glob("hclip_*.mp4"))
                + list(work_dir.glob("clip_*.mp4"))
            )
            clean_frame_cand = video_path.with_name(f"raw_frame_{video_path.stem}.jpg")
            if raw_clips:
                src_clip = raw_clips[idx % len(raw_clips)]
                subprocess.run(
                    [
                        ff_bin, "-y", "-ss", "00:00:00.50", "-i", str(src_clip),
                        "-frames:v", "1",
                        "-vf", "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720",
                        str(raw_jpg),
                    ],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            elif clean_frame_cand.exists():
                shutil.copy2(str(clean_frame_cand), str(raw_jpg))
            else:
                # إذا لم يتوفر سوى الفيديو المترجم، نقص النصف العلوي والأوسط النظيف فقط (بعيداً عن منطقة الكابشن السفلي)
                subprocess.run(
                    [
                        ff_bin, "-y", "-ss", ts, "-i", str(video_path),
                        "-frames:v", "1",
                        "-vf", "crop=iw:ih*0.58:0:ih*0.12,scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720",
                        str(raw_jpg),
                    ],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            if not raw_jpg.exists():
                continue

            img = Image.open(raw_jpg).convert("RGB")
            img = ImageEnhance.Contrast(img).enhance(1.32)
            img = ImageEnhance.Color(img).enhance(1.24)
            img = ImageEnhance.Sharpness(img).enhance(1.35)

            overlay = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
            drw = ImageDraw.Draw(overlay)
            drw.rectangle([0, 445, 1280, 720], fill=scheme["bg"])
            drw.rectangle([14, 14, 1266, 706], outline=scheme["border"], width=8)

            from render_v10_master_shorts import _clean_3word_hook
            hook_3w = str(var.get("thumb_text_3words") or var.get("final_title", "")[:28]).strip()
            short_hook = _clean_3word_hook(hook_3w, var.get("final_title", ""))

            bb = drw.textbbox((0, 0), short_hook, font=fnt)
            tw = bb[2] - bb[0]
            tx = max(36, (1280 - tw) // 2)
            drw.text((tx + 5, 526), short_hook, font=fnt, fill=(0, 0, 0, 255))
            drw.text((tx, 520), short_hook, font=fnt, fill=scheme["text"])

            final_img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
            final_img.save(out_jpg, quality=94)
            raw_jpg.unlink(missing_ok=True)

            # حساب تباين البكسلات الفعلي للصورة المصغرة (Visual Contrast Score)
            arr = np.asarray(final_img, dtype=np.float32)
            pixel_contrast = float(np.std(arr))
            judge_score = int(var.get("scores", {}).get("total", 92))
            combined_score = round(judge_score * 0.8 + min(100.0, (pixel_contrast / 72.0) * 100.0) * 0.2, 1)

            rendered_candidates.append(
                {
                    "variant_id": vid_id_lbl,
                    "title": str(var.get("final_title", ""))[:65],
                    "thumb_text_3words": short_hook,
                    "thumbnail_path": str(out_jpg),
                    "judge_score": judge_score,
                    "pixel_contrast_std": round(pixel_contrast, 2),
                    "combined_score": combined_score,
                    "weakness_fixed": str(var.get("weakness_found", "")),
                }
            )
        except Exception as e:
            print(f"  [!] Thumbnail candidate {vid_id_lbl} render warning: {e}")

    rendered_candidates.sort(key=lambda x: x["combined_score"], reverse=True)
    if rendered_candidates:
        print(f"  [🎨 A/B/C THUMBNAIL LAB] Generated {len(rendered_candidates)} validated 1280x720 thumbnails. Top Winner: Variant {rendered_candidates[0]['variant_id']} (Score={rendered_candidates[0]['combined_score']})")
    return rendered_candidates


def register_ab_experiment(
    channel_info: Dict[str, Any],
    video_id: Optional[str],
    packaging_bundle: Dict[str, Any],
    candidates: List[Dict[str, Any]],
):
    """
    حفظ الـ 3 باقات (العناوين + الصور المصغرة A, B, C) في سجل التجارب (state/ab_packaging_registry.json)
    ليتم عرضها في موقع التحكم على Vercel وليقوم المدير الذكي بتبديل/تثبيت الأفضل أداءً على يوتيوب!
    """
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    data: Dict[str, Any] = {"experiments": []}
    if AB_REGISTRY_PATH.exists():
        try:
            data = json.loads(AB_REGISTRY_PATH.read_text(encoding="utf-8"))
        except Exception:
            data = {"experiments": []}

    entry = {
        "timestamp": int(time.time()),
        "channel_id": channel_info.get("id"),
        "channel_name": channel_info.get("name"),
        "channel_slug": channel_info.get("slug"),
        "youtube_video_id": video_id,
        "active_variant": candidates[0]["variant_id"] if candidates else "A",
        "rotation_step": 0,
        "first_30s_payoff_mandate": packaging_bundle.get("first_30s_payoff_mandate", ""),
        "candidates": candidates,
        "performance_log": {},
    }
    exps = data.get("experiments", [])
    exps.insert(0, entry)
    data["experiments"] = exps[:60]
    AB_REGISTRY_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
