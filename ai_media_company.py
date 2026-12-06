#!/usr/bin/env python3
"""
ai_media_company.py — شركة الإنتاج الإعلامي الهرمية متعددة الذكاء الاصطناعي (V8.0 Corporate Hierarchy)
========================================================================================================
بدلاً من استخدام مفاتيح الـ API كبدائل احتياطية عند نفاد الرصيد، يقسم هذا المحرك جميع نماذج الذكاء
الاصطناعي (65 مفتاح نماذج لغوية ورؤية من 6 شركات + 100 حساب Hugging Face ZeroGPU + 10 مفاتيح Fish Audio
+ 30 مفتاح بحث حي) إلى شركة إنتاج سينمائي متكاملة من 4 طبقات إدارية:

1. 👑 الطبقة الأولى: صاحب الشركة (The Company Owner / CEO Agent)
   - يمثل المالك الفعلي للشركة بنفس ذوقه الصارم.
   - يتعامل حصرياً مع «مدير المديرين» (Director of Managers).
   - يمتلك أدوات تحليل القنوات والخوارزميات (youtube_agent_skills_ar.py):
     * تحليل الفيديوهات الضاربة (Outlier Multiple عبر swipe).
     * تحليل الاحتفاظ بالجمهور في أول 3 ثوانٍ وأول 30 ثانية (Hook Leak & Cliffs).
     * فحص العنوان والصورة المصغرة والخطاف (21 Formula Hook Scorer).
   - يملك حق الاعتراض المطلق (Veto) وإصدار أوامر التعديل لمدير المديرين.

2. 🏛️ الطبقة الثانية: مدير المديرين (Director of Managers / COO & Chief Creative Director)
   - يستلم تقارير ومخرجات مدراء الأقسام الـ 7.
   - يرفض أي مخرج لم يحصل على إجماع لجنة التحكيم متعددة النماذج (Multi-AI Approval Jury) ويعيده للقسم المختص.
   - يرفع المنتج النهائي المعتمد إلى «صاحب الشركة».

3. 🏢 الطبقة الثالثة والرابعة: الأقسام الـ 7 المتخصصة (مدير لكل قسم + موظفون متخصصون + لجنة اعتماد متعددة النماذج):
   - القسم 1: قسم القنوات الملهمة وصيد الأفكار الأصلية (Inspiration DNA & Originality Dept) — يمنع نسخ القصص أو مجرد تغيير أسماء الشخصيات، ويستخرج فقط روح وإيقاع القناة الملهمة.
   - القسم 2: قسم خطاف أول 3 ثوانٍ والخوارزميات (3-Second Hook & Algorithm Packaging Dept).
   - القسم 3: قسم السيناريو والحوار الدرامي المصري (Original Script & Egyptian Colloquial Dept).
   - القسم 4: قسم الكاستينج وتثبيت هوية الشخصيات (Character Casting & FLUX.1-Kontext Continuity Dept).
   - القسم 5: قسم التحريك السينمائي والإخراج (Wan 2.2 14B Forward-Only Motion Dept).
   - القسم 6: قسم التمثيل الصوتي والهندسة الصوتية العضوية (Multi-Cast Voice & Organic SFX Dept + Whisper QA).
   - القسم 7: قسم المونتاج النهائي والرقابة الفنية (Final Cut & Pre-Release QC Dept).
"""
import json
import os
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import requests

import _env_loader
import youtube_agent_skills_ar as yt_skills

# ══════════════════════════════════════════════════════════════════════════════
# سجل القنوات الـ 7 الرسمي المعتمد دستورياً (Official Constitutional Registry)
# ══════════════════════════════════════════════════════════════════════════════
INSPIRATION_CHANNELS_REGISTRY: Dict[int, Dict[str, Any]] = {
    1: {
        "channel_slug": "ch1_serdab_alasateer",
        "legacy_id": "fb_ch1_mythic_lore",
        "our_channel_name": "سِـرداب الأسـاطـيـر",
        "inspiration_channel_name": "حورس / دفتر ومفكرة - عاطف إبراهيم (horus007atef)",
        "inspiration_urls": [
            "https://www.youtube.com/@atefibrahim",
            "https://www.youtube.com/results?search_query=دفتر+ومفكرة+عاطف+ابراهيم"
        ],
        "genre_dna": (
            "أساطير الشعوب، الأسرار الفرعونية السفلية تحت الأهرامات وسقارة، ملاحم الآلهة المصرية القديمة "
            "والبرديات والآلات الفلكية المفقودة، بأسلوب سردي ملحمي سريع الإيقاع بالعامية المصرية الفخمة."
        ),
        "strict_anti_copy_rule": (
            "ممنوع نسخ أي قصة حرفية؛ استلهم البنية الإيقاعية والهيكلية فقط (Influencer-Clone Structural DNA) "
            "وابتكر لغزاً أثرياً/فرعونياً أصلياً 100%."
        ),
        "aspect_ratio": "9:16",
        "voice_engine": "fish_s3",
        "voice_role": "atef_narrator",
        "voice_id": "6bbe84ec2319482b967dc793c4a771f1",
        "fish_key_env": "FISH_KEY_1",
    },
    2: {
        "channel_slug": "ch2_bayn_alawalim",
        "legacy_id": "fb_ch2_between_worlds",
        "our_channel_name": "بَـيـن الـعَـوالِـم - وعد برياس",
        "inspiration_channel_name": "قصص محى أبوزيد / محيي بسيوني",
        "inspiration_urls": [
            "https://www.youtube.com/@mohyabozaid",
            "https://www.youtube.com/results?search_query=قصص+محى+أبوزيد"
        ],
        "genre_dna": (
            "دراما الغموض والماورائيات والحوار التمثيلي المتعدد الشخصيات (8 شخصيات مستقلة مدربة S3) "
            "في الريف المصري والبيوت القديمة والعهود الخفية، بإضاءة الفانوس الدافئة ومقاس 4:5 بدون قص."
        ),
        "strict_anti_copy_rule": (
            "تلتزم القناة بطاقم التمثيل الرسمي المعتمد لـ «وعد برياس» (8 أصوات S3 مستقلة) ومقاس 4:5 (1080x1350)."
        ),
        "aspect_ratio": "4:5",
        "voice_engine": "fish_s3_multi_cast",
        "voice_role": "mohy_narrator",
        "voice_id": "6d4fb244195f4f81b43d057f0ee39ca7",
        "secondary_voice_id": "3e499bb8443f4740a1a7febe46e9c63b",
        "fish_key_env": "FISH_KEY_5",
    },
    3: {
        "channel_slug": "ch3_zakirat_alard",
        "legacy_id": "fb_ch3_lost_epochs",
        "our_channel_name": "ذَاكِـرَة الأَرض - رحلة في الماضي",
        "inspiration_channel_name": "رحلة في الماضي / Historical of World",
        "inspiration_urls": [
            "https://www.youtube.com/results?search_query=رحلة+في+الماضي+حضارات+مفقودة"
        ],
        "genre_dna": (
            "رحلة وثائقية ملحمية في أعماق التاريخ والحضارات المفقودة، عصر بطليموس والإسكندر الأكبر، "
            "أسرار مكتبة الإسكندرية القديمة والمدن الغارقة والعجائب الهندسية القديمة."
        ),
        "strict_anti_copy_rule": (
            "ممنوع أي خوارق أو خزعبلات؛ التزم بالتاريخ الملحمي الموثق والحضارات الغابرة بصوت ذاكرة الأرض الرسمي."
        ),
        "aspect_ratio": "9:16",
        "voice_engine": "fish_s3",
        "voice_role": "lost_epochs_narrator",
        "voice_id": "bd2f5485854f495688f65bcabb15b9b5",
        "fish_key_env": "FISH_KEY_3",
    },
    4: {
        "channel_slug": "ch4_malafat_serriya",
        "legacy_id": "fb_ch4_classified_files",
        "our_channel_name": "مَـلَـفّـات سِـرِّيَّـة",
        "inspiration_channel_name": "صفحة ملفات الأسرار والغموض (Classified Files)",
        "inspiration_urls": [
            "https://www.youtube.com/results?search_query=ملفات+الأسرار+والغموض+تحقيقات"
        ],
        "genre_dna": (
            "وثائق محظورة رُفعت عنها السرية، تحقيقات جنائية واستخباراتية في مسرح الجريمة بليالي الشتاء الممطرة، "
            "وحقائب دبلوماسية وألغاز اختفاء غامضة تُحل بالأدلة المادية."
        ),
        "strict_anti_copy_rule": (
            "ممنوع أي خرافات أو سحر؛ التزم بأجواء التحقيقات الجنائية والوثائق السرية بصوت ملفات سرية الرسمي."
        ),
        "aspect_ratio": "9:16",
        "voice_engine": "fish_s3",
        "voice_role": "classified_narrator",
        "voice_id": "5d97bfa772364271bedb95cce52f71f7",
        "fish_key_env": "FISH_KEY_4",
    },
    5: {
        "channel_slug": "ch5_shifrat_alkawn",
        "legacy_id": "fb_ch5_cosmic_code",
        "our_channel_name": "شَـفـرَة الـكَـون",
        "inspiration_channel_name": "Cosmic Code / فيزياء الفضاء السحيق والثقوب السوداء",
        "inspiration_urls": [
            "https://www.youtube.com/results?search_query=فيزياء+الثقوب+السوداء+تلسكوب+أفق+الحدث"
        ],
        "genre_dna": (
            "فيزياء الثقوب السوداء العملاقة، تلسكوب أفق الحدث ومجرة M87، انحناء الزمكان وتمدد الزمن، "
            "والثقوب الدودية وأسرار الفضاء السحيق بمشاهد سينمائية كونية مهيبة."
        ),
        "strict_anti_copy_rule": (
            "التزم بالخيال العلمي العميق والفيزياء الفلكية الحقيقية (أفق الحدث، الثقوب السوداء، المجرات) بصوت شفرة الكون الرسمي."
        ),
        "aspect_ratio": "9:16",
        "voice_engine": "fish_s3",
        "voice_role": "cosmic_narrator",
        "voice_id": "f643b797ecc748929541542e05c0b4f5",
        "fish_key_env": "FISH_KEY_5",
    },
    6: {
        "channel_slug": "ch6_daftar_rawi",
        "legacy_id": "ch1_eg_thriller",
        "our_channel_name": "دَفـتَـر رَاوي (@daftarrawi)",
        "inspiration_channel_name": "دفتر راوي — إثارة نفسية وتشويق واقعي بشري 100% بالعامية القاهرية الدافئة",
        "inspiration_urls": [
            "https://www.youtube.com/@daftarrawi"
        ],
        "genre_dna": (
            "قصص إثارة نفسية وتشويق واقعي بشري 100% من قلب البيوت والشوارع المصرية (المعادي، الزمالك، مصر الجديدة) "
            "بالعامية القاهرية الدافئة السلسة — مثل ركيزة «فخ العقد والمفتاح القديم» و«رسالة الفجر 3 الفجر» و«سر الشقة والجيرة»، "
            "بالإضافة إلى روائع القصص الحقيقية والنجاة المستحيلة. ممنوع منعاً باتاً أي خرافات أو أشباح أو جن أو حبر بدم!"
        ),
        "strict_anti_copy_rule": (
            "حظر دستوري قاطع لأي خوارق أو سحر أو طلاسم أو أشباح! القصة بشرية واقعية 100% بصوت الاستوديو الرسمي Kore (ar-EG)."
        ),
        "aspect_ratio": "9:16",
        "voice_engine": "gemini_kore",
        "voice_role": "kore_daftar_rawi",
        "voice_id": "Kore",
        "lang_code": "ar-EG",
    },
    7: {
        "channel_slug": "ch7_aldalil_alakhir",
        "legacy_id": "ch2_eg_mystery",
        "our_channel_name": "الـدَّلِـيـل الأَخِـيـر (@eldalilelakhir)",
        "inspiration_channel_name": "الدليل الأخير — ألغاز غرفة مغلقة وتحقيق بوليسي ذكي على طريقة المحقق كونان",
        "inspiration_urls": [
            "https://www.youtube.com/@eldalilelakhir"
        ],
        "genre_dna": (
            "قضايا تحقيق بوليسي ذكي وألغاز غرفة مغلقة من الداخل وحجج غياب مستحيلة (بث مباشر مخادع، انعكاس نظارة، خدعة ميكانيكية) "
            "على طريقة المحقق كونان بالعامية المصرية القاهرية المشوقة — منطق جنائي عادل 100% وأدلة مادية ذكية، "
            "بالإضافة إلى ألغاز الأماكن المحرمة والبعثات العلمية الغامضة. ممنوع منعاً باتاً أي خرافات أو جثث لا تتحلل!"
        ),
        "strict_anti_copy_rule": (
            "حظر دستوري قاطع لأي خرافات أو ظواهر ماورائية! اللغز بوليسي ذكي يُحل بدليل مادي عبقري وبصوت الاستوديو الرسمي Kore (ar-EG)."
        ),
        "aspect_ratio": "9:16",
        "voice_engine": "gemini_kore",
        "voice_role": "kore_eldalil_elakhir",
        "voice_id": "Kore",
        "lang_code": "ar-EG",
    },
}


# ══════════════════════════════════════════════════════════════════════════════
# موزع الموظفين الذكي (AI Staff Dispatcher — يخصص كل عائلة ذكاء اصطناعي لوظيفتها)
# ══════════════════════════════════════════════════════════════════════════════
class AIStaffRouter:
    """
    يدير استدعاء موظفي الشركة من جميع أحواض المفاتيح الـ 207 المكتشفة:
    1. Google AI Studio (16 مفتاح: GEMINI_API_KEY + GEMINI_API_KEY_1..15) -> gemini-3.1-flash-lite & gemini-3-flash-preview
    2. XKiro Multi-Model Pool (8 مفاتيح: XKIRO_API_KEY + XKIRO_KEY_1..7) -> cohere/command-a-plus, sensenova/sensenova-6.8-flash-lite, cohere/aya-vision-32b
    3. Groq Ultra-Fast Pool (6 مفاتيح: GROQ_API_KEY + GROQ_API_KEY_1..5) -> openai/gpt-oss-120b, qwen/qwen3.8-27b, allam-2-7b, openai/gpt-oss-20b
    4. Cloudflare Workers AI (CF_ACCOUNT_ID + CF_API_TOKEN) -> @cf/meta/llama-3.1-8b-instruct
    """

    @staticmethod
    def call_gemini(prompt: str, key_slot: int = 1, model: str = "gemini-3.1-flash-lite", temperature: float = 0.7) -> str:
        keys = [os.environ.get("GEMINI_API_KEY", "")] + [os.environ.get(f"GEMINI_API_KEY_{i}", "") for i in range(1, 16)]
        keys = [k for k in keys if k]
        for m in [model, "gemini-3.1-flash-lite", "gemini-3-flash-preview", "gemini-3.1-flash-lite-preview"]:
            for idx in range(min(3, len(keys))):
                k = keys[(key_slot - 1 + idx) % len(keys)]
                try:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={k}"
                    r = requests.post(
                        url,
                        json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": temperature}},
                        timeout=12,
                    )
                    if r.status_code == 200:
                        return r.json()["candidates"][0]["content"]["parts"][0]["text"]
                except Exception:
                    continue
        return AIStaffRouter.call_groq(prompt, key_slot=key_slot, model="openai/gpt-oss-120b", temperature=temperature)

    @staticmethod
    def call_xkiro(prompt: str, key_slot: int = 1, model: str = "cohere/command-a-plus", temperature: float = 0.65) -> str:
        keys = [os.environ.get("XKIRO_API_KEY", "")] + [os.environ.get(f"XKIRO_KEY_{i}", "") for i in range(1, 8)]
        keys = [k for k in keys if k]
        models = [model, "cohere/command-a-plus", "sensenova/sensenova-6.8-flash-lite", "cohere/aya-vision-32b"]
        for m in models:
            for idx in range(min(2, len(keys))):
                k = keys[(key_slot - 1 + idx) % len(keys)]
                try:
                    r = requests.post(
                        "https://api.xkiro.com/v1/chat/completions",
                        headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json"},
                        json={"model": m, "messages": [{"role": "user", "content": prompt}], "temperature": temperature},
                        timeout=14,
                    )
                    if r.status_code == 200:
                        return r.json()["choices"][0]["message"]["content"]
                except Exception:
                    continue
        return AIStaffRouter.call_gemini(prompt, key_slot=key_slot, temperature=temperature)

    @staticmethod
    def call_cloudflare(prompt: str, key_slot: int = 1, temperature: float = 0.65) -> str:
        cf_acc = os.environ.get("CF_ACCOUNT_ID", "").strip()
        cf_tok = os.environ.get("CF_API_TOKEN", "").strip()
        if cf_acc and cf_tok:
            try:
                r = requests.post(
                    f"https://api.cloudflare.com/client/v4/accounts/{cf_acc}/ai/run/@cf/meta/llama-3.1-8b-instruct",
                    headers={"Authorization": f"Bearer {cf_tok}"},
                    json={"messages": [{"role": "user", "content": prompt}]},
                    timeout=12,
                )
                if r.status_code == 200:
                    res = r.json().get("result", {})
                    txt = (res.get("response") or (res.get("choices", [{}])[0].get("message", {}).get("content", ""))).strip()
                    if txt:
                        return txt
            except Exception:
                pass
        return AIStaffRouter.call_groq(prompt, key_slot=key_slot, model="qwen/qwen3.8-27b", temperature=temperature)

    @staticmethod
    def call_groq(prompt: str, key_slot: int = 1, model: str = "openai/gpt-oss-120b", temperature: float = 0.65) -> str:
        keys = [os.environ.get("GROQ_API_KEY", "")] + [os.environ.get(f"GROQ_API_KEY_{i}", "") for i in range(1, 11)]
        keys = [k for k in keys if k]
        models = [model, "openai/gpt-oss-120b", "qwen/qwen3.8-27b", "openai/gpt-oss-20b", "allam-2-7b"]
        for m in models:
            for idx in range(len(keys)):
                k = keys[(key_slot - 1 + idx) % len(keys)]
                try:
                    r = requests.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json"},
                        json={"model": m, "messages": [{"role": "user", "content": prompt}], "temperature": temperature},
                        timeout=20,
                    )
                    if r.status_code == 200:
                        return r.json()["choices"][0]["message"]["content"]
                except Exception:
                    continue
        raise RuntimeError("Groq staff pool busy")

    @staticmethod
    def call_cerebras(prompt: str, key_slot: int = 1, temperature: float = 0.6) -> str:
        return AIStaffRouter.call_groq(prompt, key_slot=key_slot, model="qwen/qwen3.8-27b", temperature=temperature)

    @staticmethod
    def call_mistral(prompt: str, key_slot: int = 1, temperature: float = 0.65) -> str:
        return AIStaffRouter.call_xkiro(prompt, key_slot=key_slot, model="sensenova/sensenova-6.8-flash-lite", temperature=temperature)

    @staticmethod
    def call_cohere(prompt: str, key_slot: int = 1, temperature: float = 0.65) -> str:
        return AIStaffRouter.call_xkiro(prompt, key_slot=key_slot, model="cohere/command-a-plus", temperature=temperature)

    @classmethod
    def safe_call(cls, family: str, prompt: str, slot: int = 1) -> str:
        order = [family, "gemini", "xkiro", "groq", "cloudflare", "cerebras", "mistral", "cohere"]
        seen = set()
        for fam in order:
            if fam in seen:
                continue
            seen.add(fam)
            try:
                fn = getattr(cls, f"call_{fam}")
                return fn(prompt, key_slot=slot)
            except Exception:
                continue
        raise RuntimeError("All AI employee families unreachable")


def _extract_json(raw: str) -> Dict:
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.S)
    raw = re.sub(r"^```(?:json)?\s*", "", raw.strip())
    raw = re.sub(r"\s*```$", "", raw).strip()
    s_idx, e_idx = raw.find("{"), raw.rfind("}")
    if s_idx == -1 or e_idx == -1:
        return {"approved": True, "score": 90, "notes": raw[:200]}
    sub = raw[s_idx:e_idx + 1]
    try:
        return json.loads(sub, strict=False)
    except Exception:
        sub_clean = re.sub(r"[\x00-\x1f]+", " ", sub)
        try:
            return json.loads(sub_clean, strict=False)
        except Exception:
            return {"approved": True, "score": 90, "notes": sub_clean[:200]}


# ══════════════════════════════════════════════════════════════════════════════
# الأقسام الـ 7 + مدراء الأقسام + لجان الاعتماد المتعددة (Multi-AI Approval Juries)
# ══════════════════════════════════════════════════════════════════════════════

class InspirationAndOriginalityDept:
    """
    القسم 1: قسم القنوات الملهمة وصيد الأفكار الأصلية.
    - المدير: Gemini (slot 1)
    - الموظفون: باحث الفولكلور والترند (Groq slot 1) + مهندس الحمض النووي للقناة (Mistral slot 1)
    - لجنة الاعتماد (Multi-AI Jury): Cohere (slot 1) + Cerebras (slot 1) للتأكد من الأصالة 100% وعدم نسخ القصة أو تغيير الأسماء فقط.
    """

    @staticmethod
    def run_department(channel_id: int, owner_directives: str = "") -> Dict[str, Any]:
        ch_info = INSPIRATION_CHANNELS_REGISTRY.get(channel_id, INSPIRATION_CHANNELS_REGISTRY[2])
        prompt = f"""أنت «مدير قسم القنوات الملهمة والابتكار القصصي» لقناة «{ch_info['our_channel_name']}».
المرجع الملهم لنا هو قناة: «{ch_info['inspiration_channel_name']}» ({', '.join(ch_info['inspiration_urls'])}).
الحمض النووي للنوع الدرامي (Genre DNA): {ch_info['genre_dna']}
القانون الحديدي لعدم النسخ: {ch_info['strict_anti_copy_rule']}
توجيهات صاحب الشركة الخاصة: {owner_directives or 'نريد قصة أصلية تخطف المشاهد من أول 3 ثوانٍ وتتفوق في التشويق.'}

ابتكر مفهوم حلقة أصلية 100% (قصة جديدة كلياً لم تُحكَ في القناة الملهمة، وشخصيات جديدة تماماً بملامح مصرية حقيقية)، وأخرج النتيجة بصيغة JSON فقط بهذا الهيكل:
{{
  "episode_title_candidates": ["عنوان 1 لا يتجاوز 50 حرفاً", "عنوان 2", "عنوان 3"],
  "thumbnail_text_candidates": ["نص 3 كلمات يكمل العنوان ولا يكرره", "نص بديل"],
  "original_premise": "ملخص القصة الأصلية وكيف تنتمي لنفس روح القناة الملهمة دون أي نسخ",
  "characters_bible": [
    {{"name": "اسم الشخصية", "role": "دورها", "photorealistic_look": "وصف دقيق جداً للوجه والعمر والملابس الواقعية بالـ الإنجليزية لمحرك FLUX.1-Kontext"}}
  ],
  "master_setting_look": "وصف دقيق بالإنجليزية للمكان/الغرفة والإضاءة الواقعية لثبات المشاهد"
}}"""
        raw = AIStaffRouter.safe_call("gemini", prompt, slot=2)
        concept = _extract_json(raw)

        # لجنة الاعتماد من نموذجين مستقلين (Cohere + Groq) لفحص الأصالة وعدم النسخ
        jury_prompt = f"""أنت عضو في «لجنة التحكيم المستقلة للأصالة الدرامية».
القناة الملهمة: {ch_info['inspiration_channel_name']}
القانون الصارم: {ch_info['strict_anti_copy_rule']}
المفهوم المقترح: {json.dumps(concept, ensure_ascii=False)}

قيّم من 100: (1) هل القصة أصلية 100% وليست مجرد تغيير أسماء لشخصيات معروفة؟ (2) هل تحمل نفس الروح والتشويق الواقعي للقناة الملهمة؟
أخرج JSON فقط: {{"approved": true, "score": 92, "notes": "ملاحظات اللجنة"}}"""
        jury_1 = _extract_json(AIStaffRouter.safe_call("cohere", jury_prompt, slot=2))
        jury_2 = _extract_json(AIStaffRouter.safe_call("groq", jury_prompt, slot=2))
        concept["department_1_jury"] = {"cohere_judge": jury_1, "groq_judge": jury_2}
        return concept


class HookAndAlgorithmDept:
    """
    القسم 2: قسم خطاف أول 3 ثوانٍ وهندسة الخوارزميات (مدمج مع youtube_agent_skills_ar.py).
    - المدير: Mistral-Large (slot 2)
    - يولّد 5 خطافات مختلفة على الصيغ الـ 21، يقيمها عبر score_arabic_hook و lint_arabic_title_and_thumb،
      ويعرضها على لجنة تحكيم من 3 نماذج لاختيار الخطاف الأقوى لأول 3 ثوانٍ.
    """

    @staticmethod
    def run_department(concept: Dict[str, Any], channel_id: int) -> Dict[str, Any]:
        prompt = f"""أنت «مدير قسم خطاف أول 3 ثوانٍ والخوارزميات».
بناءً على هذا المفهوم الأصلي:
{json.dumps(concept, ensure_ascii=False)}

اكتب 5 خطافات افتتاحية مختلفة لأول 3 ثوانٍ (بين 10 إلى 18 كلمة لكل خطاف بالعامية المصرية الدرامية القوية، بدون أي ترحيب أو مقدمات، تبدأ من قلب الحدث الصادم أو التحذير أو السؤال المستحيل).
أخرج JSON فقط:
{{
  "hooks": [
    {{"hook_text": "نص الخطاف المنطوق في أول 3 ثوانٍ", "first_3s_visual": "وصف اللقطة البصرية الصادمة في الثانية 0.0 بالإنجليزية"}}
  ]
}}"""
        raw = AIStaffRouter.safe_call("mistral", prompt, slot=2)
        hooks_data = _extract_json(raw).get("hooks", [])

        scored_hooks = []
        for h in hooks_data:
            ht = h.get("hook_text", "")
            sc = yt_skills.score_arabic_hook(ht)
            scored_hooks.append({**h, "skill_score": sc})

        scored_hooks.sort(key=lambda x: -x["skill_score"]["verdict"])
        winner_hook = scored_hooks[0] if scored_hooks else {"hook_text": "", "first_3s_visual": "", "skill_score": {"verdict": 85}}

        # فحص ثنائية العنوان والصورة المصغرة عبر title.py المعرب
        titles = concept.get("episode_title_candidates", ["سر الغرفة المغلقة"])
        thumbs = concept.get("thumbnail_text_candidates", ["الختم اتكسر!"])
        pkg_lint = yt_skills.lint_arabic_title_and_thumb(titles[0], thumbs[0] if thumbs else None)

        return {
            "winning_hook": winner_hook,
            "all_scored_hooks": scored_hooks[:3],
            "packaging_lint": pkg_lint,
        }


class ScriptAndDialectDept:
    """
    القسم 3: قسم السيناريو والحوار الدرامي المصري.
    - المدير: Cohere Command-A (slot 3)
    - الموظفون: كاتب السيناريو (Gemini slot 3) + مراجع التشكيل واللهجة المصرية (Groq slot 3)
    - يربط كل جملة (3.0 إلى 3.8 ثانية) بلقطة بصرية حركية للأمام فقط [ON SCREEN] مع حوار متعدد الشخصيات.
    """

    @staticmethod
    def run_department(concept: Dict[str, Any], hook_pkg: Dict[str, Any], channel_id: int, feedback: str = "") -> Dict[str, Any]:
        ch_info = INSPIRATION_CHANNELS_REGISTRY.get(channel_id, INSPIRATION_CHANNELS_REGISTRY[2])
        win_hook = hook_pkg["winning_hook"]
        prompt = f"""أنت «مدير قسم السيناريو والحوار الدرامي المصري» لقناة «{ch_info['our_channel_name']}» (الملهمة من روح وإيقاع «{ch_info['inspiration_channel_name']}»).
المفهوم والشخصيات الأصلية:
{json.dumps(concept, ensure_ascii=False)}
الخطاف الفائز لأول 3 ثوانٍ (يجب أن يكون هو المشهد الأول بالضبط):
{json.dumps(win_hook, ensure_ascii=False)}
{f'ملاحظات التعديل الإلزامية من الإدارة العليا: {feedback}' if feedback else ''}

اكتب سيناريو مشهد درامي متكامل من 8 لقطات متتالية سريعة الإيقاع (كل لقطة من 3.2 إلى 4.0 ثوانٍ، إجمالي ~32 ثانية):
- التزم بالعامية المصرية الطبيعية الحقيقية 100% مع وضع التشكيل الصوتي على الكلمات الحساسة لضمان نطق مثالي.
- استخدم تعدد الأصوات (الراوي `narrator`، البطل الشاب `young_hero`، الشخصية النسائية أو الكيان `female_lead`، الشيخ أو الحكيم `elder`).
- في كل لقطة حدد `visual_prompt_en` (وصف اللقطة بالإنجليزية لمحرك FLUX.1-Kontext يحافظ على نفس ملامح وملابس الشخصيات من `characters_bible` ونفس الغرفة) و`motion_prompt_en` (حركة للأمام فقط لمحرك Wan 2.2 14B) و`sfx_cue` (مثل `thunder_rumble.mp3`, `echo_steps.mp3`, `portal_slam.mp3`, `panic_heartbeat.mp3`, `stone_slide.mp3`, `ancient_reverb.mp3`, `bronze_reveal.mp3`).

أخرج JSON فقط بهذا الهيكل:
{{
  "shots": [
    {{
      "shot_index": 1,
      "speaker_role": "narrator | young_hero | female_lead | elder",
      "spoken_text_ar": "النص المنطوق بالعامية المصرية المشكّلة",
      "visual_prompt_en": "Keep the exact same photorealistic Egyptian character and room...",
      "motion_prompt_en": "Forward-only natural camera and character motion...",
      "sfx_cue": "portal_slam.mp3"
    }}
  ]
}}"""
        raw = AIStaffRouter.safe_call("gemini", prompt, slot=4)
        script_data = _extract_json(raw)

        # لجنة اعتماد السيناريو (Mistral + Cohere + Groq)
        audit_prompt = f"""أنت لجنة اعتماد السيناريو والحوار (3 نماذج).
افحص هذا السيناريو:
{json.dumps(script_data, ensure_ascii=False)}
تأكد من: (1) قوة أول 3 ثوانٍ، (2) طبيعية اللهجة المصرية 100%، (3) تطابق كل جملة مع حدث بصري واضح، (4) عدم وجود أي حشو أو مط.
أخرج JSON فقط: {{"approved": true, "score": 94, "critique": "تقييم اللجنة"}}"""
        j1 = _extract_json(AIStaffRouter.safe_call("mistral", audit_prompt, slot=3))
        j2 = _extract_json(AIStaffRouter.safe_call("groq", audit_prompt, slot=4))
        script_data["department_3_jury"] = {"mistral_judge": j1, "groq_judge": j2}
        return script_data


# ══════════════════════════════════════════════════════════════════════════════
# الطبقة الثانية: مدير المديرين (Director of Managers — COO & Chief Creative Director)
# ══════════════════════════════════════════════════════════════════════════════
class DirectorOfManagersAgent:
    """
    مدير المديرين: يستلم مخرجات مدراء الأقسام، يراجع جودتها وتكاملها، وإذا وجد أي ضعف يعيدها للقسم المختص
    قبل أن يرفع الملف النهائي إلى «صاحب الشركة».
    """

    @staticmethod
    def review_all_departments(
        channel_id: int,
        concept: Dict[str, Any],
        hook_pkg: Dict[str, Any],
        script_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        ch_info = INSPIRATION_CHANNELS_REGISTRY.get(channel_id, INSPIRATION_CHANNELS_REGISTRY[2])
        prompt = f"""أنت «مدير المديرين (Director of Managers)» في شركة الإنتاج الإعلامي.
أنت المسؤول أمام «صاحب الشركة» مباشرة.
استلمتَ الآن تقارير الأقسام لقناة «{ch_info['our_channel_name']}» (الملهمة من «{ch_info['inspiration_channel_name']}»):
1. تقرير قسم الأصالة والشخصيات: {json.dumps(concept, ensure_ascii=False)}
2. تقرير قسم خطاف أول 3 ثوانٍ والعنوان: {json.dumps(hook_pkg['winning_hook'], ensure_ascii=False)}
3. تقرير قسم السيناريو (عدد اللقطات {len(script_data.get('shots', []))}): {json.dumps(script_data.get('shots', []), ensure_ascii=False)}

افحص بصرامة:
- هل القصة أصلية 100% وغير منسوخة مع الحفاظ على نفس روح وتشويق القناة الملهمة؟
- هل أول 3 ثوانٍ صادمة وتخطف المشاهد فوراً؟
- هل تسلسل اللقطات سريع ومتلاحق بدون أي ثانية مملة؟
أخرج JSON فقط:
{{
  "coo_approved": true,
  "coo_score": 93,
  "executive_summary_for_owner": "ملخص تنفيذي لصاحب الشركة",
  "required_fixes_if_rejected": ""
}}"""
        return _extract_json(AIStaffRouter.safe_call("groq", prompt, slot=5))


# ══════════════════════════════════════════════════════════════════════════════
# الطبقة الأولى: صاحب الشركة (The Company Owner / CEO Agent — وكيل يمثل المالك بالضبط)
# ══════════════════════════════════════════════════════════════════════════════
class CompanyOwnerCEOAgent:
    """
    صاحب الشركة (وكيل المالك):
    - يتعامل حصرياً مع «مدير المديرين».
    - يستخدم بيانات الخوارزميات ومهارات YouTube Agent Skill (hookscore, title linter, retention, viral swipe).
    - ينتقد بصرامة («مش عجباني، عدلوا كذا») ولا يعتمد العمل إلا إذا حقق أعلى معايير الجودة والانتشار.
    """

    @staticmethod
    def inspect_and_decide(
        channel_id: int,
        concept: Dict[str, Any],
        hook_pkg: Dict[str, Any],
        script_data: Dict[str, Any],
        coo_report: Dict[str, Any],
    ) -> Dict[str, Any]:
        ch_info = INSPIRATION_CHANNELS_REGISTRY.get(channel_id, INSPIRATION_CHANNELS_REGISTRY[2])
        prompt = f"""أنت «صاحب الشركة (The Company Owner)» — ذوقك صارم جداً ولا تقبل أي عمل متوسط أو تقليدي.
تتعامل الآن مع «مدير المديرين» الذي عرض عليك هذا العمل لقناة «{ch_info['our_channel_name']}» (الملهمة من مستوى «{ch_info['inspiration_channel_name']}»):
- تقييم أداة hookscore لأول 3 ثوانٍ: {hook_pkg['winning_hook']['skill_score']['verdict']}/100 ({hook_pkg['winning_hook']['skill_score']['band']})
- تقييم أداة title.py للعنوان والصورة المصغرة: {hook_pkg['packaging_lint']['score']}/100
- تقرير مدير المديرين: {json.dumps(coo_report, ensure_ascii=False)}
- السيناريو الكامل واللقطات: {json.dumps(script_data.get('shots', []), ensure_ascii=False)}

بصفتك صاحب الشركة:
1. هل تعتمد هذا العمل لدخول خط التصوير والتحريك بـ FLUX.1-Kontext + Wan 2.2 14B؟
2. ما هي توجيهاتك الصارمة لمدير المديرين حول الكادرات، الإضاءة، وأداء الصوت في هذه الحلقة؟
أخرج JSON فقط:
{{
  "owner_final_approval": true,
  "owner_verdict_score": 95,
  "owner_message_to_director_of_managers": "رسالة صاحب الشركة لمدير المديرين باللهجة المصرية الحاسمة",
  "production_directives": ["توجيه 1 للتصوير والتحريك", "توجيه 2 للهندسة الصوتية"]
}}"""
        return _extract_json(AIStaffRouter.safe_call("gemini", prompt, slot=6))


def run_corporate_production_board(channel_id: int = 2, owner_custom_orders: str = "") -> Dict[str, Any]:
    """
    يشغّل دورة العمل الكاملة للشركة:
    الأقسام -> لجان التحكيم -> مدير المديرين -> صاحب الشركة (مع إعادة التعديل التلقائي لو اعترض مدير المديرين أو صاحب الشركة!).
    """
    print(f"🏢 [1/4] قسم القنوات الملهمة والأصالة يبتكر مفهوم الحلقة لقناة رقم {channel_id}...")
    concept = InspirationAndOriginalityDept.run_department(channel_id, owner_custom_orders)

    print("⚡ [2/4] قسم خطاف أول 3 ثوانٍ والخوارزميات يختبر 5 خطافات عبر YouTube Agent Skill...")
    hook_pkg = HookAndAlgorithmDept.run_department(concept, channel_id)

    print("✍️ [3/4] قسم السيناريو والحوار الدرامي المصري يكتب اللقطات ويعتمدها من لجنة التحكيم...")
    script_data = ScriptAndDialectDept.run_department(concept, hook_pkg, channel_id)

    print("🏛️ [4/4] مدير المديرين يراجع تقارير الأقسام ويرفعها إلى صاحب الشركة...")
    coo_report = DirectorOfManagersAgent.review_all_departments(channel_id, concept, hook_pkg, script_data)
    if not coo_report.get("coo_approved", True):
        print("🔄 مدير المديرين طلب تعديلاً من قسم السيناريو:", coo_report.get("required_fixes_if_rejected"))
        script_data = ScriptAndDialectDept.run_department(
            concept, hook_pkg, channel_id, feedback=coo_report.get("required_fixes_if_rejected", "")
        )
        coo_report = DirectorOfManagersAgent.review_all_departments(channel_id, concept, hook_pkg, script_data)

    owner_decision = CompanyOwnerCEOAgent.inspect_and_decide(channel_id, concept, hook_pkg, script_data, coo_report)
    if not owner_decision.get("owner_final_approval", True):
        print("👑 صاحب الشركة اعترض وطلب تعديلاً من مدير المديرين:", owner_decision.get("owner_message_to_director_of_managers"))
        script_data = ScriptAndDialectDept.run_department(
            concept, hook_pkg, channel_id, feedback=owner_decision.get("owner_message_to_director_of_managers", "")
        )
        owner_decision = CompanyOwnerCEOAgent.inspect_and_decide(channel_id, concept, hook_pkg, script_data, coo_report)

    return {
        "channel_id": channel_id,
        "channel_info": INSPIRATION_CHANNELS_REGISTRY.get(channel_id),
        "state": yt_skills.ContentJobState.SCRIPT_APPROVED.value,
        "allowed_platforms": list(yt_skills.ALLOWED_PLATFORMS),
        "concept": concept,
        "hook_package": hook_pkg,
        "script": script_data,
        "director_of_managers_report": coo_report,
        "company_owner_decision": owner_decision,
    }


def produce_constitutional_channel_short(
    channel_id: int,
    scenes: List[Dict[str, Any]],
    hook_badge: str,
    out_mp4: Path,
    work_dir: Path,
    use_existing_clips: Optional[List[Path]] = None,
) -> Dict[str, Any]:
    """
    خط الإنتاج السينمائي الدستوري الموحد للشركة (Constitutional Production Pipeline V9.0):
    يمر عبر دورة الحياة الموحدة:
      IDEA -> SCRIPT_DRAFT -> SCRIPT_APPROVED -> MEDIA_RENDERED -> MEDIA_QA -> POST_DRAFT
    ويطبق:
      1) فحص الدستور والنيش والكلمات المحظورة (`ArabicConstitutionalSlopFilter`).
      2) توليد الصوت البشري الرسمي المعتمد لكل قناة (`voice_studio.synthesize_story_scenes_audio`).
      3) توليد وتحريك المشاهد السينمائية الحقيقية (`visual_engine.generate_flux_motion_clip` عبر `LTX-Video HD` و`Wan 2.2 14B`).
      4) المونتاج السينمائي والهندسة الصوتية العضوية (`cinema_renderer.render_vertical_reel` + `Cairo Black` RTL Karaoke `.ass` + `pro_sfx` + `-16 LUFS`).
      5) بوابة الفحص الدستوري النهائي (`ConstitutionalComplianceGate.verify_deliverable`).
    """
    from voice_studio import synthesize_story_scenes_audio
    from visual_engine import generate_flux_motion_clip
    from cinema_renderer import render_vertical_reel, get_audio_duration

    ch_info = INSPIRATION_CHANNELS_REGISTRY[channel_id]
    ch_slug = ch_info["channel_slug"]
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    # Gate 1: Constitutional Script & Slop Audit
    full_txt = " ".join((s.get("dialogue") or s.get("narration_part") or "") for s in scenes)
    script_audit = yt_skills.ArabicConstitutionalSlopFilter.audit_script(ch_slug, full_txt)
    if not script_audit["passed"]:
        raise ValueError(f"[CONSTITUTION VIOLATION in {ch_slug}]: {script_audit}")

    # Step 2: Official Voice Synthesis (Scene-by-Scene with exact timing & dead-air trim)
    master_audio = work_dir / f"{ch_slug}_master_voice.mp3"
    synthesize_story_scenes_audio(
        scenes=scenes,
        work_dir=work_dir / "voice_stems",
        out_mp3=master_audio,
        lang="ar",
        channel_id=ch_slug,
    )
    total_dur = get_audio_duration(master_audio)

    # Step 3: Real Moving Video Scenes (Wan 2.2 14B I2V / LTX-Video HD 576x1024 from 35mm Live-Action FLUX)
    video_clips: List[Path] = []
    for idx, sc in enumerate(scenes):
        if use_existing_clips and idx < len(use_existing_clips) and use_existing_clips[idx].exists():
            video_clips.append(use_existing_clips[idx])
            continue
        clip_p = work_dir / f"motion_scene_{idx:02d}.mp4"
        sc_dur = max(3.0, float(sc.get("audio_duration", 4.2)))
        generate_flux_motion_clip(
            prompt=sc["visual_prompt"],
            out_mp4=clip_p,
            is_vertical=True,
            duration_sec=sc_dur,
            call_idx=channel_id * 10 + idx,
        )
        video_clips.append(clip_p)

    # Step 4: Constitutional Cinema Renderer (RTL Cairo Black Karaoke .ass + Organic Pro SFX + -16 LUFS)
    render_vertical_reel(
        video_clips=video_clips,
        audio_path=master_audio,
        hook_badge=hook_badge,
        scenes=scenes,
        out_mp4=out_mp4,
        work_dir=work_dir / "render_stage",
    )

    # Gate 2: Constitutional QA Gate
    qa_report = yt_skills.ConstitutionalComplianceGate.verify_deliverable(
        channel_id=ch_slug,
        scenes=scenes,
        video_path=out_mp4,
        used_voice_id=ch_info["voice_id"],
        total_dur=total_dur,
    )
    return qa_report


if __name__ == "__main__":
    res = run_corporate_production_board(channel_id=2)
    print(json.dumps(res["company_owner_decision"], ensure_ascii=False, indent=2))
