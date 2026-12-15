# -*- coding: utf-8 -*-
"""
إعدادات القنوات العشر لإمبراطورية فيسبوك (Facebook Empire 10 Channels)
- 10 قنوات متخصصة بالعامية المصرية (أساطير، رعب، غموض، تحقيقات، قصص صعيدية).
- فيديو شورتس/ريلز يومياً (45-60 ثانية) + فيديو طويل كامل كل 3 أيام.
- 0% صور، 100% فيديو حقيقي ومتحرك بالذكاء الاصطناعي.
"""

CHANNELS = {
    "fb_ch1_horus_myths": {
        "id": "fb_ch1_horus_myths",
        "name": "أساطير حورس والفراعنة",
        "niche": "egyptian_mythology",
        "description": "أسرار الفراعنة، لعنات المقابر، والآلهة القديمة حورس وأنوبيس",
        "tone": "ملحمي وغامض بالعامية المصرية التاريخية",
        "long_interval_days": 3,
        "tags": ["#أساطير_فرعونية", "#حورس", "#أسرار_الفراعنة", "#تاريخ_مصر", "#غموض"]
    },
    "fb_ch2_saidi_horror": {
        "id": "fb_ch2_saidi_horror",
        "name": "كوابيس الصعيد",
        "niche": "saidi_dark_folklore",
        "description": "قصص رعب حقيقية من قرى ونجوع الصعيد، البيوت المهجورة، والسحر القديم",
        "tone": "رعب صعيدي أصيل يحبس الأنفاس",
        "long_interval_days": 3,
        "tags": ["#رعب_الصعيد", "#قصص_حقيقية", "#بيوت_مهجورة", "#رعب_مصري", "#غموض"]
    },
    "fb_ch3_detective_atef": {
        "id": "fb_ch3_detective_atef",
        "name": "دفاتر المحقق عاطف",
        "niche": "crime_mystery",
        "description": "تحقيقات جرائم وألغاز غامضة لا تصدق تم حلها بأذكى الطرق",
        "tone": "إثارة نفسية وتحقيقات بوليسية ذكية",
        "long_interval_days": 3,
        "tags": ["#المحقق_عاطف", "#جرائم_غامضة", "#تحقيقات", "#ذكاء", "#ألغاز"]
    },
    "fb_ch4_mohy_tales": {
        "id": "fb_ch4_mohy_tales",
        "name": "حكايات راوي الليل",
        "niche": "psychological_thriller",
        "description": "قصص تشويق وغموض نفسي ومفاجآت غير متوقعة تقلب الطاولة",
        "tone": "سرد درامي مشوق على طريقة محيي أبو زيد",
        "long_interval_days": 3,
        "tags": ["#حكايات_الليل", "#غموض_نفسي", "#تشويق", "#قصص_واقعية", "#دراما"]
    },
    "fb_ch5_cursed_relics": {
        "id": "fb_ch5_cursed_relics",
        "name": "كنوز ملعونة",
        "niche": "cursed_treasures",
        "description": "حكايات التنقيب عن الآثار والكنوز المرصودة والتعاويذ السفلية",
        "tone": "تشويق ورعب واقعي من مغامرات تحت الأرض",
        "long_interval_days": 3,
        "tags": ["#آثار_ملعونة", "#كنوز_الفراعنة", "#رصد_المقابر", "#رعب", "#كنوز"]
    },
    "fb_ch6_impossible_cases": {
        "id": "fb_ch6_impossible_cases",
        "name": "ملفات لا تُصدّق",
        "niche": "impossible_mysteries",
        "description": "ظواهر غريبة وحوادث اختفاء حقيقية حيرت العالم ولم يجدوا لها تفسيراً",
        "tone": "وثائقي غامض ومثير للدهشة",
        "long_interval_days": 3,
        "tags": ["#ملفات_غامضة", "#حوادث_اختفاء", "#أسرار_العالم", "#غموض", "#غرائب"]
    },
    "fb_ch7_dark_tales": {
        "id": "fb_ch7_dark_tales",
        "name": "سرداب الذكريات",
        "niche": "dark_drama",
        "description": "قصص انتقام وذكاء وخيانات قلبت موازين العائلات بالعامية المصرية",
        "tone": "دراما اجتماعية مثيرة ونهايات صادمة",
        "long_interval_days": 3,
        "tags": ["#سرداب_الذكريات", "#رد_اعتبار", "#قصص_حقيقية", "#مفاجأة", "#دراما"]
    },
    "fb_ch8_desert_secrets": {
        "id": "fb_ch8_desert_secrets",
        "name": "أسرار الصحراء الغربية",
        "niche": "desert_lore",
        "description": "غموض واحات مصر وبحر الرمال الأعظم وأسرار القوافل القديمة المفقودة",
        "tone": "غموض صحراوي ملحمي وأساطير بدوية",
        "long_interval_days": 3,
        "tags": ["#أسرار_الصحراء", "#بحر_الرمال", "#واحات_مصر", "#غموض", "#أساطير"]
    },
    "fb_ch9_cairo_underworld": {
        "id": "fb_ch9_cairo_underworld",
        "name": "أزقة القاهرة القديمة",
        "niche": "urban_legends",
        "description": "أساطير حواري المعز والدرب الأحمر وحكايات العفاريت في البيوت العتيقة",
        "tone": "فولكلور قاهري عتيق برائحة التاريخ والرعب",
        "long_interval_days": 3,
        "tags": ["#القاهرة_القديمة", "#أساطير_الحواري", "#المعز", "#فولكلور_مصري", "#تاريخ"]
    },
    "fb_ch10_lost_temples": {
        "id": "fb_ch10_lost_temples",
        "name": "معابد مفقودة",
        "niche": "archaeology_mystery",
        "description": "اكتشافات أثرية سرية وغرف مدفونة لم يُسمح بنشر تفاصيلها للعلن",
        "tone": "تحقيق أثري غامض وتفاصيل سرية حابسة للأنفاس",
        "long_interval_days": 3,
        "tags": ["#معابد_مفقودة", "#اكتشافات_أثرية", "#أسرار_ممنوعة", "#فراعنة", "#تاريخ"]
    }
}

# 🔴 مفتاح إيقاف النشر من البيئة (طلب صاحب المشروع 15-12-2026):
# العلم `AUTO_PUBLISH_PAUSED` كان متسجب `'1'` في البيئة والكود **كان بيتجاهله خالص**
# (النشر كان شغال رغم إن صاحب المشروع وقّف النشر). بقينا بنقرأه فعلًا.
# القيم المقبولة للإيقاف: 1 / true / yes / on — أي قيمة تانية = نشر عادي.
# مفيش فرض من الكود: الافتراضي = نشر عادي إلا لو البيئة قالت إيقاف.
import os as _os

try:
    import _env_loader as _env_loader_mod  # يفرّد MASTER_ENV_BUNDLE أولاً
except Exception:  # pragma: no cover
    _env_loader_mod = None

_PAUSE_FLAG = str(_os.environ.get("AUTO_PUBLISH_PAUSED", "")).strip().lower()


def _flag_on(v: str) -> bool:
    return v in ("1", "true", "yes", "on", "paused")


# LIVE AUTONOMOUS PUBLISHING UNLOCKED BY OWNER (V17.3 - 14 CHANNELS / 7 TWIN PAIRS)
PUBLISHING_FROZEN = _flag_on(_PAUSE_FLAG)
