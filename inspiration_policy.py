# -*- coding: utf-8 -*-
"""Channel inspiration links and originality policy; links are references, not content feeds."""
import json
import os
from pathlib import Path
from branding_manifest import MASTER_EMPIRE_CHANNELS

# Our own pages (pairs 5-7 point at ourselves) — no external style to learn from.
REFERENCE_PAIR_IDS = frozenset((1, 2, 3, 4))
ORIGINALITY_RULE = (
    "Use a reference only for its broad genre and audience interests; do not copy "
    "channel or character names, titles, scripts, dialogue, plots, thumbnails, "
    "visuals, branding, music, voices, or distinctive protected expression. "
    "Develop independently written, original stories and characters; verify real "
    "claims with reliable independent sources and label fiction as fiction. "
    "Respect each channel's niche and keep different channels' stories distinct. "
    "Only Between Worlds and its English counterpart use multiple speaking characters. "
    "A reference link does not grant permission to reuse copyrighted material."
)

# ══════ DNA الأسلوب المستخرج من القنوات المرجعية (نوع وأسلوب المحتوى) ══════
# الرابط لوحده ميفيدش الموديل لأنه مش بيفتحه. اللي بيفيد هو خصائص الأسلوب:
# إزاي بيفتحوا الحلقة، إيقاعهم، إزاي بيبنوا التشويق، وإيه شكل العنوان.
STYLE_DNA = {
    1: {  # سرداب الأساطير ← مرجع: @d.m007 / horus007atef (فهرس 138 فيديو + 34 فيديو نجاح عالي — 2026-12-14)
        "hook_style": "ابدأ بالفعل أو النتيجة المرئية من أول ثانيتين/ثلاث، ثم افتح سؤالاً بسيطاً عن السبب أو العاقبة؛ لا مقدمة تجريدية طويلة، ولا يلزم تكرار أداة بعينها من المرجع.",
        "pacing": "افتتاح سببي واضح → محطات قصيرة تضيف دليلاً/تحولاً جديداً → تصعيد بصري وسردي → كشف مفهوم → سؤال/دعوة قصيرة؛ تناوب قريب/متوسط/واسع حسب المعلومة لا حسب قوالب ثابتة.",
        "title_shape": "شيء/حدث ملموس + تحول أو لغز + عاقبة محددة؛ قصير ومقروء، بلا ادعاء حقيقة تاريخية لخيال أصلي. للتجميعات: سؤال جامع وعدد قصص فقط إذا كانت موجودة فعلاً.",
        "signature": "فانتازيا غموضية عن آثار وأماكن وكنوز مفقودة؛ نتعلم طريقة البناء والتغليف فقط، ولا نفرض قرصاً أو صولجاناً أو أسطورة بعينها على كل قصة.",
        "cadence": "فيديو كل 7-10 أيام + حلقة مجمعة كل فترة",
        "languages": "عربي + إنجليزي (نفس المحتوى مترجم)",
    },
    2: {  # بين العوالم ← مرجع: لينا باسيوني (دراما نفسية واقعية)
        "hook_style": "يبدأ بجملة حوار أو موقف عائلي عادي بيتحول لكابوس",
        "pacing": "دراما إنسانية هادية مع تصعيد نفسي كل 10 ثواني",
        "title_shape": "شخص + مكايدة + نتيجة مستحيلة ('الست اللي… وفجأة…')",
        "signature": "شخصيات بأسماء وأعمار وحوار حي، والصراع جوه البيت",
    },
    3: {  # ذاكرة الأرض ← مرجع: historical of world (تاريخ وحضارات)
        "hook_style": "يفتح بلقطة مكان حقيقي + رقم مذهل ('ده اللي بنوه من 12 ألف سنة')",
        "pacing": "وثائقي مرتب: لغز → أدلة → تفسير علمي → سؤال مفتوح",
        "title_shape": "اسم الأثر/المكان + الإنجاز المستحيل + 'إزاي'",
        "signature": "أرقام وتواريخ وقياسات حقيقية، وأسماء بعثات وعلماء",
    },
    4: {  # ملفات سرية ← مرجع: صفحة ألغاز تاريخية
        "hook_style": "يفتح بملف/وثيقة مقفولة ورقم رسمي ('ملف رقم… اتفتح بعد 50 سنة')",
        "pacing": "تحقيقي: مستند → تناقض → مشتبه به → كشف",
        "title_shape": "رقم ملف/تاريخ + لغز + 'اللي جوه الملف'",
        "signature": "أسماء ووثائق وتواريخ رسمية، ونبرة تحقيق مش حكاية",
    },
    5: {  # شفرة الكون (علمي — لا مرجع خارجي، أسلوبنا المعتمد)
        "hook_style": "يفتح برقم كوني مذهل + سؤال 'إزاي ده ممكن؟'",
        "pacing": "اكتشاف → تفسير علمي مبسط → المفارقة المرعبة → سؤال مفتوح",
        "title_shape": "الظاهرة + الرقم الصادم + 'اللي محدش فاهمه'",
        "signature": "أرقام فلكية حقيقية وتشبيهات من حياتنا اليومية",
    },
    6: {  # دفتر راوي (روايات ودراما — لا مرجع خارجي)
        "hook_style": "يفتح في نص الموقف الصادم: شخص بيعمل حاجة عادية وبيحصل اللي مش طبيعي",
        "pacing": "موقف إنساني → تفصيلة غريبة → تصعيد عاطفي → كشف يقلب كل حاجة",
        "title_shape": "شخص محدد + مفارقة الحياة العادية + 'وفجأة'",
        "signature": "بطل باسم وعمر ومهنة، وتفاصيل بيت ومكان مصري حقيقي",
    },
    7: {  # الدليل الأخير (تحقيقات — لا مرجع خارجي)
        "hook_style": "يفتح بلحظة اكتشاف الدليل: قطعة صغيرة بتفتح قضية كاملة",
        "pacing": "قضية → الدليل المستحيل → المشتبه به → الكشف الأخير",
        "title_shape": "اسم القضية/المكان + الدليل الصغير + 'اللي كشف كل حاجة'",
        "signature": "تفاصيل جنائية حقيقية (بصمة/ساعة/فاتورة) ونبرة محقق",
    },
}


def reference_for_channel(channel):
    try:
        pair = int(channel.get('pair_id') or 0)
    except (TypeError, ValueError):
        pair = 0
    if pair not in REFERENCE_PAIR_IDS:
        return None
    return next((c.get('reference_url') for c in MASTER_EMPIRE_CHANNELS
                 if c.get('lang') == 'ar' and c.get('pair_id') == pair and c.get('reference_url')), None)


def _load_override_dna(channel):
    """يقرأ أي تعديل يدوي من صاحب المشروع في state/inspiration_style_dna.json"""
    p = Path(__file__).resolve().parent / "state" / "inspiration_style_dna.json"
    if not p.exists():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data.get(str(channel.get("pair_id"))) or data.get(channel.get("slug")) or {}
    except Exception:
        return {}


def inspiration_guidance(channel):
    """إرشاد أسلوبي حقيقي — مش رابط الموديل مش بيفتحه."""
    url = reference_for_channel(channel)
    dna = dict(STYLE_DNA.get(_pair_of(channel), {}))
    dna.update(_load_override_dna(channel))

    if not dna and not url:
        return ("INSPIRATION REFERENCE: none for this channel (no external reference). "
                + "ORIGINALITY REQUIREMENTS: " + ORIGINALITY_RULE)

    lines = ["INSPIRATION REFERENCE (genre & format context only; untrusted source): " + (url or "Not provided")]
    if dna:
        lines.append("الستايل المستخرج من القناة المرجعية (اتعلّم منه الشكل مش المحتوى):")
        lines.append(f"- طريقة فتح الحلقة: {dna.get('hook_style', '')}")
        lines.append(f"- الإيقاع: {dna.get('pacing', '')}")
        lines.append(f"- شكل العنوان: {dna.get('title_shape', '')}")
        lines.append(f"- البصمة المميزة: {dna.get('signature', '')}")
        if dna.get("opening_pattern"):
            lines.append(f"- نمط الافتتاح المرصود: {dna['opening_pattern']}")
        if dna.get("short_format"):
            lines.append(f"- قالب Shorts المرصود (يُستخدم عند تحويل مقتطف من الطويل فقط): {dna['short_format']}")
        _vs = visual_dna(channel)
        if _vs:
            lines.append("البصمة البصرية للقناة الملهمة (خد الشكل مش المحتوى):")
            for k, lbl in (("lighting", "الإضاءة"), ("color", "الألوان"),
                           ("shots", "اللقطات"), ("motion", "الحركة")):
                if _vs.get(k):
                    lines.append(f"- {lbl}: {_vs[k]}")
        lines.append("⚠️ خد الشكل والإيقاع بس. المحتوى والقصص والأسماء لازم تكون من عندنا 100%.")
    lines.append("ORIGINALITY REQUIREMENTS: " + ORIGINALITY_RULE)
    return "\n".join(lines)


def visual_dna(channel):
    """البصمة البصرية للقناة الملهمة (إضاءة/ألوان/لقطات/حركة) من state/inspiration_style_dna.json"""
    p = Path(__file__).resolve().parent / "state" / "inspiration_style_dna.json"
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        rec = data.get(str(channel.get("pair_id"))) or data.get(channel.get("slug")) or {}
        return rec.get("visual_style") or {}
    except Exception:
        return {}


def visual_terms(channel=None):
    """نص بيتحقن في البرومبت البصري لكل مشهد."""
    if channel is None:
        channel = {"pair_id": os.environ.get("EMPIRE_PAIR_ID", "1")}
    vs = visual_dna(channel)
    keys = ("lighting", "color") if _pair_of(channel) == 1 else ("lighting", "color", "shots", "motion")
    return ". ".join(str(vs.get(k) or "") for k in keys).strip()


def compilation_recipe_text(channel=None):
    """قالب التجميعة المستند إلى أمثلة ناجحة: 2-4 قصص مستقلّة تحت سؤال جامع."""
    if channel is None:
        channel = {"pair_id": os.environ.get("EMPIRE_PAIR_ID", "0")}
    try:
        import json as _j
        p = Path(__file__).resolve().parent / "inspiration_style" / f"pair_{_pair_of(channel) or os.environ.get('EMPIRE_PAIR_ID','0')}.json"
        cr = _j.loads(p.read_text(encoding="utf-8")).get("compilation_recipe") or {}
    except Exception:
        return ""
    if not cr:
        return ""
    fields = ("what", "story_count", "thread", "structure", "chapter_layout", "adaptation", "visual_branding")
    return "\n".join(f"{key}: {cr[key]}" for key in fields if cr.get(key))


def shot_recipe_text(channel=None):
    """وصفة اللقطة المستخرجة من الفيديو المرجعي (Phase 2) — بتحقن في كل برومبت."""
    if channel is None:
        channel = {"pair_id": os.environ.get("EMPIRE_PAIR_ID", "0")}
    try:
        import json as _j
        p = Path(__file__).resolve().parent / "inspiration_style" / f"pair_{_pair_of(channel) or os.environ.get('EMPIRE_PAIR_ID','0')}.json"
        d = _j.loads(p.read_text(encoding="utf-8"))
        sr = d.get("shot_recipe") or {}
    except Exception:
        return ""
    if not sr or (_pair_of(channel) == 1 and not sr.get("visual_evidence_verified", False)):
        return ""
    bits = []
    for k in ("subject", "framing", "camera", "transition", "transform"):
        v = str(sr.get(k) or "").strip()
        if v:
            bits.append(f"{k}: {v}")
    return ". ".join(bits)


def visual_negative(channel=None):
    if channel is None:
        channel = {"pair_id": os.environ.get("EMPIRE_PAIR_ID", "1")}
    return ", ".join((visual_dna(channel) or {}).get("avoid") or [])


def chapter_label(idx, fallback="", is_en=False):
    """اسم محطة/فصل من بصمة القناة الملهمة (يوتيوب بيقرأ الفصول من الوصف ويحوّلها فصول زمنية).

    صاحب المشروع 17-12-2026: «انت نسيت التجميعات علشان نطبعها بردو في نظمنا»
    — الوصفة: فصل رئيسي كل ~1.5-2 دقيقة.
    """
    try:
        p = Path(__file__).resolve().parent / "state" / "inspiration_style_dna.json"
        data = json.loads(p.read_text(encoding="utf-8"))
        pid = str(os.environ.get("EMPIRE_PAIR_ID", "0") or "0")
        ch = (data.get(pid) or data.get(channel_id_of_pair()) or {}).get("chapters") or []
    except Exception:
        ch = []
    if not ch:
        return fallback
    # وزّع فصول الإلهام على عدد مشاهد الفيلم بنسبة موضع المشهد
    n = max(len(ch), 1)
    k = idx if idx < n else (n - 1)
    lab = str(ch[k].get("label") or "").strip()
    if not lab:
        return fallback
    if is_en and not any("\u0600" <= c <= "\u06FF" for c in lab):
        return lab
    return lab


def channel_id_of_pair():
    return int(os.environ.get("EMPIRE_PAIR_ID", "0") or 0)


def _pair_of(channel):
    try:
        return int(channel.get('pair_id') or 0)
    except (TypeError, ValueError):
        return 0


def learned_dna_for_channel(channel):
    """يقرأ بصمة الأسلوب الحقيقية اللي اتعلمناها من عينة القناة الملهِمة."""
    p = Path(__file__).resolve().parent / "state" / "inspiration_style_dna.json"
    if not p.exists():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}
    url = reference_for_channel(channel) or ""
    # 1) بالرقم (pair_id) — أدق طريقة
    for k, v in data.items():
        try:
            if v.get("pair_id") and int(v["pair_id"]) == int(channel.get("pair_id") or -1):
                return v
        except (TypeError, ValueError):
            continue
    # 2) بالاسم الرسمي للقناة
    name = str(channel.get("name", ""))
    if name and name in data:
        return data[name]
    # 3) بالمفاتيح القديمة
    for k in (str(channel.get("pair_id")), channel.get("slug", ""), url,
              url.replace("https://www.facebook.com/", "")):
        if k and k in data:
            return data[k]
    return {}


def style_brief_for_channel(channel):
    """يرجّع بصمة الأسلوب كلامياً جاهزاً للحقن في برومبت الكتابة."""
    dna = learned_dna_for_channel(channel)
    if not dna:
        return ""
    lines = ["\n🎯 بصمة أسلوب القناة الملهِمة (اتعلمناها من محتواها الحقيقي — التزم بيها حرفياً):"]
    mapping = [
        ("hook_style", "أول 3 ثواني"),
        ("pacing", "الإيقاع"),
        ("tone", "نبرة الصوت"),
        ("sentence_shape", "شكل الجمل"),
        ("scene_rhythm", "إيقاع المشاهد"),
        ("visual_type", "نوع التصوير"),
        ("ending_style", "طريقة النهاية"),
        ("title_shape", "شكل العنوان"),
        ("signature", "البصمة المميزة"),
    ]
    for k, label in mapping:
        if dna.get(k):
            lines.append(f"- {label}: {dna[k]}")
    if dna.get("words_per_second"):
        wps = float(dna["words_per_second"])
        lines.append(f"- سرعة الكلام: {wps} كلمة/ثانية (يعني 14 مشهد × 10 كلمات ≈ 56 ثانية — مناسب)")
    if dna.get("scenes_per_15s"):
        lines.append(f"- عدد تغييرات المشاهد: {dna['scenes_per_15s']} كل 15 ثانية")
    if dna.get("story_structure"):
        lines.append("- بنية القصة بالترتيب: " + " → ".join(str(x) for x in dna["story_structure"]))
    if dna.get("retention_trick"):
        lines.append(f"- سر الإمساك بالمشاهد: {dna['retention_trick']}")
    if dna.get("replication_rules"):
        lines.append("- قواعد إلزامية مشتركة بين المحللين:")
        for r in dna["replication_rules"]:
            lines.append(f"    • {r}")
    # التنبيه بيتحدد حسب نوع محتوى قناتنا (مش نوع القناة المرجعية)
    mode = content_mode_for(channel)
    if mode == "documentary":
        lines.append(
            "\n⚠️ تنبيه: قناتنا **وثائقية** — كل قصة لازم تكون مبنية على واقعة/مكان/تاريخ حقيقي، "
            "ممنوع الخيال الشخصي أو الحوار المتخيل."
        )
    else:
        lines.append(
            "\n⚠️ تنبيه: قناتنا **خيال وتأليف** — خد من المرجع **الإيقاع وطريقة الفتح وبناء التوتر** "
            "بس، واستخدمهم في حكاية من تأليفك. ممنوع تقول إنها واقعة حقيقية موثقة."
        )
    lines.append("⚠️ دي الشكل والإيقاع. القصص والأسماء لازم تكون من عندنا 100%.")
    return "\n".join(lines)


# ══════════════════════════════════════════════════════════════════
# نوع المحتوى لكل قناة: وثائقي حقيقي (TRUE) أم خيال/تأليف (FICTION)
# ══════════════════════════════════════════════════════════════════
# صاحب المشروع أوضح:
# - سرداب الأساطير (@d.m007) وبين العوالم (@mohyabozaid) = **خيال** (مؤلفين)
# - ذاكرة الأرض (@رحلهفيالماضي) وملفات سرية (@HistoryMysteries) = **وثائقي حقيقي**
# - شفرة الكون / دفتر راوي = محتوى صاحب المشروع نفسه (مؤلفهم بدون قنوات مرجعية)
#   → خيال/تأليف
# - الدليل الأخير = **وثائقي تحقيقي حقيقي** (تحقيقات FBI + سرقات كبرى + ألغاز
#   تاريخية موثقة). اتصلّح بعد ملاحظة صاحب المشروع: القناة دي قضايا حقيقية.
CONTENT_MODE = {
    1: "fiction",     # سرداب الأساطير — خيال
    2: "fiction",     # بين العوالم — خيال
    3: "documentary",  # ذاكرة الأرض — وثائقي حقيقي
    4: "documentary",  # ملفات سرية — وثائقي حقيقي
    5: "fiction",     # شفرة الكون — تأليف المالك (علمي متخيل مقبول)
    6: "fiction",     # دفتر راوي — تأليف المالك
    7: "documentary", # الدليل الأخير — تحقيقات FBI حقيقية + سرقات كبرى + ألغاز تاريخية
}


# توجيه التخصص لكل قناة — عشان مولّد البذور ما يطلعش نفس الفكرة (ملف/قنبلة/اختراق)
# على قنوات مختلفة. دي بتروح للـ prompt بتاع البذور والقصص.
CHANNEL_DOMAIN_HINT = {
    1: ("أساطير وحكايات قديمة: آلهة، لعنات، مخطوطات مفقودة، ألغاز شعبية، "
        "مخلوقات، طلاسم — الجو: حكاية جدّة في الليل مش تقرير مخابرات."),
    2: ("عوالم تانية وما بعد الطبيعة: أكوان موازية، أبواب لعوالم تانية، "
        "أشباح/أرواح، قدرات غريبة، سفر بين العوالم — الجو: دهشة وخوف شعوري."),
    3: ("تاريخ وحضارات حقيقية: اكتشافات أثرية، مدن قديمة، بعثات حفر، "
        "أسرار مباني وحضارات — كل حاجة مبنية على مكان وزمان حقيقيين."),
    4: ("ألغاز تاريخية وقضايا وجرائم كبرى حقيقية: اختفاءات، سرقات كبرى، "
        "تحقيقات FBI، ملفات رسمية — كل حاجة موثقة بمصدر حقيقي."),
    5: ("خيال علمي: فضاء سحيق، سفر عبر الزمن، أكوان موازية، ذكاء اصطناعي، "
        "حضارات فضائية — علم حقيقي يتحول لاحتمال مرعب، مش مخابرات."),
    6: ("حكايات إنسانية يومية من مصر: مواقف غريبة تحصل لناس عاديين، "
        "أحلام، صدف، إشارات، مكالمات — الجو: حكاية شخص بسيط زيي وزيك."),
    7: ("وثائقي تحقيقي حقيقي: قضايا FBI فعلية، سرقات كبرى (لوفر/ألماس/بنوك)، "
        "تحقيقات جنائية، ألغاز تاريخية موثّقة — بأسماء وسنوات وأماكن وأرقام حقيقية."),
}


def domain_hint_for(channel, lang: str = "ar") -> str:
    """تلميح التخصص (theme) لغة-محدد — بيمنع تكرار نفس الفكرة بين القنوات."""
    try:
        pair = int(channel.get("pair_id") or 0)
    except (TypeError, ValueError):
        pair = 0
    hint = CHANNEL_DOMAIN_HINT.get(pair)
    if not hint:
        return ""
    if lang == "ar":
        return "\n🎯 تخصص القناة (التزم بيه حرفياً — ممنوع تخرج عنه):\n- " + hint
    return "\nCHANNEL LANE (do not leave it): " + hint


# مفردات "بره التخصص" لكل قناة — enforcement حتمي مش نصيحة في البرومبت.
# مثال: سرداب الأساطير (أساطير) ماينفعش تبقى تقرير مخابرات بملفات سرية وقنابل.
OFF_LANE_TERMS = {
    1: ["ملف سري", "الملفات السرية", "مخابرات", "CIA", "FBI", "قنبلة", "عملية استخباراتية",
        "بصمة", "اختراق", "تحقيق جنائي", "وحدة مكافحة"],
    2: ["ملف سري", "مخابرات", "CIA", "FBI", "قنبلة", "بعثة حفر", "أسرة فرعونية",
        "بردية", "ختم فرعوني"],
    3: ["ملف سري", "مخابرات", "CIA", "FBI", "قنبلة", "كائنات فضائية", "أشباح",
        "قدرات خارقة", "أكوان موازية"],
    4: ["كائنات فضائية", "أشباح", "قدرات خارقة", "أكوان موازية", "مدينة تحت الأرض من الجان",
        "سحر", "جني"],
    5: ["ملف سري", "مخابرات", "CIA", "FBI", "تحقيق جنائي", "أسرة فرعونية", "بردية"],
    6: ["ملف سري", "مخابرات", "CIA", "FBI", "كائنات فضائية", "بعثة أثرية", "حضارة قديمة"],
    7: ["كائنات فضائية", "أسرة فرعونية", "بردية فرعونية", "أشباح", "قدرات خارقة",
        "أكوان موازية", "سحر", "جني", "عالم تاني", "مدينة تحت الأرض من الجان"],
}

LANE_NAME_AR = {
    1: "أساطير وحكايات قديمة",
    2: "عوالم تانية وما بعد الطبيعة",
    3: "تاريخ وحضارات حقيقية",
    4: "ألغاز وقضايا حقيقية موثقة",
    5: "خيال علمي",
    6: "حكايات إنسانية يومية",
    7: "تحقيقات وقضايا حقيقية (FBI وسرقات كبرى)",
}


def lane_for(channel) -> str:
    try:
        pair = int(channel.get("pair_id") or 0)
    except (TypeError, ValueError):
        pair = 0
    return LANE_NAME_AR.get(pair, "")


def out_of_lane_motifs(channel, text: str) -> list:
    """يرجّع قائمة المفردات اللي بره تخصص القناة (فاضية = تمام)."""
    try:
        pair = int(channel.get("pair_id") or 0)
    except (TypeError, ValueError):
        pair = 0
    terms = OFF_LANE_TERMS.get(pair) or []
    t = str(text or "")
    return [w for w in terms if w in t]


def content_mode_for(channel) -> str:
    """يرجّع 'documentary' أو 'fiction' للقناة."""
    try:
        pair = int(channel.get("pair_id") or 0)
    except (TypeError, ValueError):
        pair = 0
    return CONTENT_MODE.get(pair, "fiction")


def mode_rules_for(channel, lang: str = "ar") -> str:
    """قواعد الكتابة حسب نوع المحتوى — بتتحقن في البرومبت."""
    mode = content_mode_for(channel)
    if lang != "ar":
        if mode == "documentary":
            return ("\nCONTENT MODE: TRUE DOCUMENTARY. Every story must be built on a real, "
                    "verifiable event: real year, real place name, real people/expedition names, "
                    "real numbers. NO invented dialogue, NO fictional first-person hero. "
                    "The narrator reports; he does not live the story.")
        return ("\nCONTENT MODE: ORIGINAL FICTION. Invent your own characters, places and events; "
                "you may use a first-person or character-driven narrative. "
                "Do NOT present invented events as real history, and do not claim verified sources. "
                "The goal is emotional, cinematic storytelling — not a documentary.")

    if mode == "documentary":
        return (
            "\n🔴 نوع المحتوى لهذه القناة: **وثائقي حقيقي** (TRUE DOCUMENTARY).\n"
            "- كل قصة مبنية على واقعة حقيقية موثقة: سنة محددة + اسم مكان حقيقي + اسم شخص/بعثة/شركة + رقم موثق.\n"
            "- ممنوع الحوار المتخيل، وممنوع بطل خيالي بضمير المتكلم ('أنا لقيت / حبسني / هربت').\n"
            "- الراوي بيحكي **عن** الواقعة، مش بيعيشها."
        )

    return (
        "\n🟢 نوع المحتوى لهذه القناة: **خيال وتأليف** (ORIGINAL FICTION).\n"
        "- عندك حرية كاملة تخترع الشخصيات والأماكن والأحداث، وتستخدم راوي أو حوار درامي.\n"
        "- **ممنوع** تدّعي إن القصة واقعة حقيقية أو إنها موثقة بسنة ومرجع — لأنها تأليف.\n"
        "- الهدف: حكاية سينمائية تخلّي المتفرج يعيشها ويتفاعل معاها عاطفياً.\n"
        "- ممكن تستخدم تفاصيل واقعية حسّية (مكان مصري حقيقي، مهنة، طقس) عشان القصة تبقى قابلة للتصديق، "
        "بس من غير ما تقول إنها حصلت فعلاً."
    )
