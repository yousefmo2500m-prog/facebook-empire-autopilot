# -*- coding: utf-8 -*-
"""Channel inspiration links and originality policy; links are references, not content feeds."""
import json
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
    1: {  # سرداب الأساطير ← مرجع: هورس (أساطير وحضارات)
        "hook_style": "يبدأ بسؤال وجودي عن حضارة ضاعت، أو بلحظة كشف أثر مستحيل",
        "pacing": "بطيء مهيب في أول 5 ثواني، بعدها تصعيد أسطوري سريع",
        "title_shape": "اسم المكان + المفارقة + تحذير ('سرّ… اللي محدش عارف يفسره')",
        "signature": "ربط الأسطورة بحاجة في عصرنا (نبوءة/لعنة/اكتشاف حديث)",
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
        lines.append("⚠️ خد الشكل والإيقاع بس. المحتوى والقصص والأسماء لازم تكون من عندنا 100%.")
    lines.append("ORIGINALITY REQUIREMENTS: " + ORIGINALITY_RULE)
    return "\n".join(lines)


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
    for k in (str(channel.get("pair_id")), channel.get("slug", ""), url, url.replace("https://www.facebook.com/", "")):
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
        lines.append(f"- سرعة الكلام: {dna['words_per_second']} كلمة/ثانية")
    lines.append("⚠️ دي الشكل والإيقاع. القصص والأسماء لازم تكون من عندنا 100%.")
    return "\n".join(lines)
