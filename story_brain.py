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
import time
import requests
from pathlib import Path
from typing import Any, Dict, List, Optional
import _env_loader


import hashlib
import datetime as _dt

LEDGER_FILE = Path(__file__).resolve().parent / "state" / "published_stories_ledger.json"

# بنك المواضيع الفريدة المشوقة لكل قناة بالعامية المصرية الأصيلة 100% (يضمن عدم تكرار أي فكرة أو قصة نهائياً)
CHANNEL_UNIQUE_TOPIC_QUEUES = {
    "ch1_serdab_alasateer": [
        ("babylon_hanging_gardens_secret_tunnel", "النفق السري اللي لقوه تحت جناين بابل المعلقة ولوح نبوخذنصر المرصود اللي محدش قدر يقرأه"),
        ("solomon_brass_vessels_sea_of_darkness", "القدور النحاس المختومة بالرصاص في قاع بحر الظلمات والسر اللي خبوه في طليطلة"),
        ("enoch_watchers_underground_city_cappadocia", "مدينة ديرينكويو اللي محفورة 18 دور تحت الأرض وإزاي عشرين ألف إنسان اختفوا جواها في ليلة واحدة"),
        ("gilgamesh_immortality_flower_dilmun", "رحلة جلجامش لقاع بحر دلمون وسر العشبة اللي خطفتها الحية قبل ما يرجع بابل"),
        ("queen_of_sheba_throne_marib_dam", "عرش بلقيس المدفون تحت رمال مأرب والنقش المسندي اللي حذر أي حد يقرب منه"),
        ("alexander_iron_wall_dhu_alqarnayn", "البعثة اللي دورت على ردم ذي القرنين الحديدي واختفت وسط جبال التلج ومحدش رجع منها"),
    ],
    "ch2_bayn_alawalim": [
        ("old_mill_well_voice_at_midnight", "الساقية المهجورة في طرف النجع والصوت اللي بيطلع من البير الناشف ينده اسم الصغير كل ليلة"),
        ("grandfather_locked_wooden_chest_attic", "الصندوق الخشب المربوط بسلاسل حديد فوق السطح ووصية الجد اللي قال إوعوا تفتحوه قبل الفجر"),
        ("abandoned_train_station_platform_4", "رصيف القطر القديم في الصعيد والراكب اللي بينزل كل ليلة الساعة تلاتة الفجر ومبيخرجش من المحطة"),
        ("mirror_covered_with_black_cloth_bridal_room", "المراية المتغطية بقماش أسود في أوضة الضيوف المقفولة من أربعين سنة واللي شافوه لما شالوا القماش"),
        ("olive_grove_boundary_stone_oath", "حجر الحدود المدفون تحت شجرة الجميز القديمة واللي حصل في النجع لما حاولوا يقلعوه بالليل"),
        ("night_watchman_lantern_in_empty_house", "فانوس الغفير اللي بيولع لوحده في الدور التاني من السرايا المهجورة مع إن البيت مقفول بالشمع"),
    ],
    "ch3_zakirat_alard": [
        ("petra_hidden_water_conduits_treasury_vault", "الأوضة الملكية المختومة تحت خزنة البتراء الوردية وإزاي هندسوا المية في قلب الصخر"),
        ("library_of_alexandria_serapeum_underground", "السراديب الحجرية اللي تحت عمود السواري في إسكندرية وفين اختفت لفائف المكتبة القديمة"),
        ("antikhythera_mechanism_ancient_computer", "الآلة النحاس الغرقانة في بحر إيجة وإزاي عملوا كمبيوتر فلكي بالتروس من ألفين سنة"),
        ("angkor_wat_hydraulic_megacity_lidar", "المدينة المائية العملاقة اللي كشفها الليزر تحت غابات أنغكور وات ومحدش كان شايفها"),
        ("gobekli_tepe_buried_pillars_12000_years", "معبد غوبكلي تيبي اللي بنوه من 12 ألف سنة وبعدين ردموه بإيديهم بالرمل والحجارة"),
        ("qin_shi_huang_mercury_rivers_tomb", "أنهار الزئبق السام اللي بتجري جوه مقبرة إمبراطور الصين الأول وليه العلماء خايفين يفتحوها"),
    ],
    "ch4_malafat_serriya": [
        ("voynich_manuscript_unbreakable_cipher", "مخطوطة فوينيتش المقفولة في خزنة جامعة ييل والرسومات اللي فيها لنباتات مش موجودة على الأرض"),
        ("amber_room_disappearance_konigsberg_1945", "أوضة الكهرمان الملكية المرصعة بالدهب اللي اختفت من قلعة كونيغسبرغ في ليلة قصف سنة 1945"),
        ("flannan_isles_three_lighthouse_keepers", "التلات حراس اللي اختفوا من فنار جزر فلانان في عز العاصفة وليه الساعات كلها وقفت على نفس الدقيقة"),
        ("roanoke_colony_croatoan_vanished_settlers", "مستعمرة روانوك اللي اختفى منها 115 إنسان في ليلة واحدة ومسابوش غير كلمة واحدة محفورة على الشجرة"),
        ("copper_scroll_dead_sea_64_treasure_locations", "لفافة النحاس الوحيدة في كهوف البحر الميت اللي مكتوب فيها أماكن 64 كنز مدفون بالمللي"),
        ("oak_island_money_pit_flood_tunnels", "حفرة جزيرة البلوط العجيبة وأنفاق المية اللي بتغرق أي حفر أول ما يوصل لعمق أربعين متر"),
    ],
    "ch5_shifrat_alkawn": [
        ("wow_signal_72_seconds_sagittarius", "إشارة واو الفضائية اللي لقطها التلسكوب لمدة 72 ثانية من كوكبة القوس ومتكررتش تاني أبداً"),
        ("dyson_sphere_tabbys_star_dimming", "النجم الغريب اللي ضوءه بيختفي بنسبة 22 في المية كأن فيه هيكل عملاق بيلف حواليه"),
        ("rogue_planet_pso_j318_without_sun", "الكوكب التايه اللي بيسبح لوحده في ضلمة الفضاء السحيق من غير شمس ولا نهار"),
        ("quantum_entanglement_faster_than_light_paradox", "لغز التشابك الكمي وإزاي ذرتين بيكلموا بعض في نفس اللحظة لو بينهم مجرة كاملة"),
        ("bootes_void_700_million_light_years_empty", "فراغ العواء العظيم: حتة مضلمة في الكون بعرض 330 مليون سنة ضوئية مفيهاش مجرات خالص تقريباً"),
        ("titan_methane_seas_submarine_mission", "بحار الميثان السايل والمطر اللي بينزل تحت السحاب البرتقالي على قمر تيتان"),
    ],
    "ch6_daftar_rawi": [
        ("hidden_room_behind_new_apartment_wall_cairo", "اشترى شقة فخمة في التجمع.. ولما كسر الحيطة عشان يوسع الريسبشن لقى أوضة سرية مقفولة بباب فولاذ وجواها شاشات مراقبة بتصوره لايف!"),
        ("surgeon_recognizes_impostor_on_operating_table", "جراح كبير دخل غرفة العمليات عشان ينقذ مريض في حادثة.. ولما كشف وشه تحت الكشافات إيده اتشلت لما اكتشف إنه الشخص اللي سرق هويته من سنين!"),
        ("millionaire_fake_bankruptcy_test_at_family_dinner", "الملياردير اللي جمع عيلته في فيلا الشيخ زايد وقالهم إنه أفلس واتحجز على كل أملاكه.. وفي نص العشا الكاميرات المخفية كشفت الصدمة!"),
        ("gps_tracker_inside_luxury_car_gift", "هدية عربية فارهة يوم الفرح.. بس لما العريس وداها التوكيل، المهندس طلع من تحت الكرسي جهاز تتبع مرتبط بشقة مجهولة قلبت حياته!"),
        ("fingerprint_on_sealed_inheritance_safe_shock", "الخزنة الذكية في مكتب رجل الأعمال الراحل: لما المحامي طلب بصمة الصباع عشان تفتح، الجهاز رفض الكل وفتح لبنت الممرضة اللي واقفة في آخر الأوضة!"),
        ("ai_voice_call_at_3am_saved_entire_building", "مكالمة تليفون الساعة ٣ الفجر بصوت ابنه المسافر بتقوله انزل من العمارة فوراً.. وبعد ٥ دقايق حصلت المفاجأة والابن الحقيقي حلف إنه متصلش!"),
    ],
    "ch7_aldalil_alakhir": [
        ("nile_yacht_broken_watch_314am_forensic_case", "جريمة اليخت الغامضة في نص النيل: الساعة السويسرية اللي وقفت عند ٣:١٤ الفجر والبصمة الحرارية اللي كشفت القاتل الحقيقي قدام المحقق في آخر دقيقة!"),
        ("antwerp_diamond_vault_10_laser_layers_forensic", "سرقة القرن في قبو الألماس المصفح: إزاي اخترقوا ١٠ أجهزة ليزر وحراري في الضلمة، والدليل الجنائي الوحيد اللي كشف العقل المدبر!"),
        ("db_cooper_boeing_727_parachute_heist_fbi", "القضية الوحيدة اللي غلبت الـ FBI: إزاي دي بي كوبر نط بـ ٢٠٠ ألف دولار من طيارة بوينغ في عز العاصفة والدليل الوحيد اللي لقوه مدفون في رمل النهر!"),
        ("hatton_garden_london_easter_weekend_vault_drill", "اختراق القبو الفولاذي في لندن: إزاي خرموا حيطة خرسانة سمكها مترين بمثقاب ماسي في ٤٨ ساعة، وكاميرا الشارع الخلفي كشفت المستور!"),
        ("banco_central_fortaleza_tunnel_70m_heist", "نفق الـ ٧٨ متر تحت البنك المركزي: إزاي حفروا نفق مكيف تحت الأرض وسرقوا تلاتة طن ونص فلوس كاش من غير ما يرن جرس إنذار واحد!"),
        ("zodiac_340_cipher_broken_after_51_years", "شفرة الـ ٣٤٠ رمز اللي حيرت المحققين نص قرن وإزاي غلطة حسابية واحدة في السطر الخامس كشفت أخطر لغز جنائي!"),
    ],
    "ch8_mythic_vault_en": [
        ("en_derinkuyu_18_levels_underground_megacity", "The 18-Level Underground City of Derinkuyu and Why 20,000 People Sealed Themselves Inside"),
        ("en_babylon_forbidden_tunnel_under_euphrates", "The Forbidden Tunnel Beneath Ancient Babylon and the Cursed Clay Tablet"),
        ("en_gilgamesh_dilmun_trench_secret", "The Lost Expedition to Dilmun and the Ancient Artifact Pulled from the Sea Floor"),
        ("en_marib_dam_buried_sabaean_vault", "The Sealed Sabaean Vault Discovered Beneath the Desert Sands of Marib"),
        ("en_iron_gate_of_caucasus_expedition", "The Vanished Expedition That Searched for the Ancient Iron Wall in the Frozen Peaks"),
    ],
    "ch9_between_worlds_en": [
        ("en_platform_4_midnight_train_passenger", "The Midnight Passenger at Platform 4 Who Steps Off the Train Every Night and Vanishes"),
        ("en_locked_attic_iron_chest_grandfather_will", "The Chained Iron Chest in the Attic and the Warning in Grandfather's Final Letter"),
        ("en_covered_mirror_in_sealed_guest_room", "Why the Mirror in the Sealed Guest Room Was Covered in Black Velvet for 40 Years"),
        ("en_abandoned_lighthouse_lantern_at_3am", "The Lantern That Lights Up by Itself on the Top Floor of the Abandoned Coastal Manor"),
        ("en_boundary_stone_beneath_ancient_oak", "What They Found Buried Beneath the Ancient Boundary Stone at Midnight"),
    ],
    "ch10_lost_epochs_en": [
        ("en_petra_sealed_royal_chamber_under_treasury", "The Sealed Royal Chamber Beneath Petra's Treasury and Its Impossible Water Engineering"),
        ("en_antikythera_2000_year_old_astronomical_computer", "The Antikythera Mechanism: How Ancient Engineers Built a Bronze Computer 2,000 Years Ago"),
        ("en_gobekli_tepe_deliberately_buried_temple", "Why Stone Age Builders Deliberately Buried Gobekli Tepe 12,000 Years Ago"),
        ("en_angkor_wat_hidden_lidar_hydraulic_empire", "The Massive Hidden Megacity Revealed by LiDAR Lasers Beneath the Angkor Jungle"),
        ("en_first_emperor_tomb_liquid_mercury_rivers", "The Toxic Rivers of Liquid Mercury Inside the Unopened Tomb of China's First Emperor"),
    ],
    "ch11_classified_files_en": [
        ("en_voynich_manuscript_yale_vault_cipher", "The Unbreakable Voynich Manuscript in Yale's Vault and Plants That Don't Exist on Earth"),
        ("en_flannan_isles_three_vanished_keepers", "The Three Lighthouse Keepers of Flannan Isles Who Vanished as Every Clock Stopped"),
        ("en_amber_room_konigsberg_1945_disappearance", "How the Gold-Crusted Amber Room Vanished Without a Trace in 1945"),
        ("en_dead_sea_copper_scroll_64_treasures", "The Dead Sea Copper Scroll That Mapped 64 Hidden Ancient Treasures"),
        ("en_oak_island_engineered_flood_tunnels", "The Engineered Flood Tunnels of Oak Island That Drown Every Excavation at 130 Feet"),
    ],
    "ch12_cosmic_code_en": [
        ("en_wow_signal_72_second_sagittarius_transmission", "The 72-Second Wow! Signal From Sagittarius That Scientists Still Cannot Explain"),
        ("en_tabbys_star_megastructure_dimming_anomaly", "The Mysterious Megastructure Blocking 22% of Light From Star KIC 8462852"),
        ("en_bootes_void_330_million_light_year_dark_zone", "The Bootes Void: A 330-Million-Light-Year Cosmic Dead Zone With Almost No Galaxies"),
        ("en_rogue_planet_drifting_without_a_sun", "The Giant Rogue Planet Drifting Through Deep Interstellar Darkness Without a Sun"),
        ("en_titan_liquid_methane_seas_submarine", "What NASA Discovered Beneath the Orange Clouds in Titan's Liquid Methane Seas"),
    ],
    "ch13_storytellers_ledger_en": [
        ("en_hidden_steel_room_behind_luxury_penthouse_wall", "He Bought a $3M Penthouse and Found a Live Surveillance Control Room Behind the Living Room Wall"),
        ("en_surgeon_recognizes_man_who_stole_his_identity", "The Surgeon Walked Into Operating Room 4 and Froze When He Saw Who Was on the Table"),
        ("en_billionaire_faked_bankruptcy_at_family_dinner", "A Billionaire Told His Family He Lost Everything at Dinner—Hidden Cameras Captured Their True Faces"),
        ("en_gps_tracker_hidden_in_wedding_supercar_gift", "A Mystery Supercar Was Delivered on His Wedding Night—Then Mechanics Found What Was Under the Seat"),
        ("en_biometric_safe_opened_only_for_the_nurses_daughter", "The Tycoon's Biometric Safe Rejected Every Heir—Then Opened for the Quiet Girl in the Back"),
    ],
    "ch14_the_final_clue_en": [
        ("en_db_cooper_boeing_727_parachute_fbi_case", "The Only Skyjacking That Defeated the FBI: How D.B. Cooper Vanished Into a Storm With $200,000"),
        ("en_antwerp_diamond_vault_100_million_heist", "The $100M Antwerp Diamond Heist: How Thieves Bypassed 10 Security Layers Without Breaking a Lock"),
        ("en_alcatraz_1962_escape_secret_fbi_letter", "The Classified 1962 Alcatraz Escape File and the Letter Sent to the FBI 50 Years Later"),
        ("en_hatton_garden_london_concrete_vault_heist", "The Hatton Garden Vault Heist: Drilling Through Two Meters of Reinforced Concrete Over Easter"),
        ("en_fortaleza_central_bank_78_meter_tunnel", "The 78-Meter Tunnel Under the Central Bank: How 3.5 Tons of Cash Vanished Over a Weekend"),
    ],
}

def _normalize_ar_en(text: str) -> str:
    t = str(text or "").lower().strip()
    t = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", t)
    t = re.sub(r"[أإآ]", "ا", t)
    t = t.replace("ة", "ه").replace("ى", "ي")
    t = re.sub(r"[^\w\s\u0600-\u06FF]", " ", t)
    return re.sub(r"\s+", " ", t).strip()

def _load_story_ledger() -> Dict[str, Any]:
    LEDGER_FILE.parent.mkdir(parents=True, exist_ok=True)
    if LEDGER_FILE.exists():
        try:
            return json.loads(LEDGER_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"version": "14.0", "published_stories": []}

def _save_story_ledger(ledger: Dict[str, Any]) -> None:
    LEDGER_FILE.parent.mkdir(parents=True, exist_ok=True)
    LEDGER_FILE.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")

def _is_duplicate_story(candidate: Dict[str, Any], ledger: Dict[str, Any]) -> bool:
    """فحص ثلاثي الطبقات لمنع تكرار أي قصة أو موضوع في نفس القناة أو أي قناة أخرى"""
    cand_title = _normalize_ar_en(candidate.get("hook_title", ""))
    cand_scenes = " ".join(sc.get("dialogue", "") for sc in candidate.get("scenes", []))
    cand_full = _normalize_ar_en(f"{cand_title} {cand_scenes}")
    cand_tokens = {w for w in cand_full.split() if len(w) >= 4}
    cand_topic_key = str(candidate.get("topic_key", "")).strip()

    for entry in ledger.get("published_stories", []):
        if cand_topic_key and cand_topic_key == entry.get("topic_key"):
            return True
        old_title = _normalize_ar_en(entry.get("title", ""))
        if old_title and cand_title and (old_title in cand_title or cand_title in old_title):
            return True
        # فحص الكلمات المفتاحية والكيانات الأساسية
        old_entities = [_normalize_ar_en(e) for e in entry.get("core_entities", []) if e]
        matched_entities = sum(1 for e in old_entities if e and e in cand_full)
        if len(old_entities) >= 2 and matched_entities >= 2:
            return True
        # فحص تشابه جاكارد للكلمات
        old_tokens = {w for w in _normalize_ar_en(f"{old_title} {' '.join(old_entities)}").split() if len(w) >= 4}
        if old_tokens and cand_tokens:
            overlap = len(cand_tokens & old_tokens) / max(1, len(old_tokens))
            if overlap >= 0.45:
                return True
    return False

def _record_story_in_ledger(candidate: Dict[str, Any], channel_info: Dict[str, Any], topic_key: str, topic_desc: str) -> None:
    ledger = _load_story_ledger()
    title = candidate.get("hook_title", topic_desc)
    dialogue_blob = " ".join(sc.get("dialogue", "") for sc in candidate.get("scenes", []))
    fp = hashlib.sha256(_normalize_ar_en(f"{title} {dialogue_blob}").encode("utf-8")).hexdigest()[:16]
    words = [w for w in _normalize_ar_en(f"{title} {topic_desc}").split() if len(w) >= 4][:8]
    slug = channel_info.get("slug", "")

    # ── منع التكرار: نفس الـ fingerprint أو نفس الـ topic_key = مرفوض (مش بيتسجل أصلاً) ──
    for e in ledger.get("published_stories", []):
        if e.get("fingerprint") == fp:
            print(f"   [Ledger] ⏭️ نفس القصة اتسجلت قبل كده ({fp}) — مش هتتسجل تاني")
            return
        if topic_key and e.get("topic_key") == topic_key and e.get("slug") == slug:
            print(f"   [Ledger] ⏭️ نفس الموضوع اتسجل قبل كده على نفس القناة ({topic_key})")
            return

    # ── تنظيف فوري: التكرار الحرفي في السجل القديم بيتشال ──
    seen_fp, seen_titles, clean = set(), set(), []
    for e in ledger.get("published_stories", []):
        f = e.get("fingerprint") or ""
        t = _normalize_ar_en(str(e.get("title", "")))[:60]
        if (f and f in seen_fp) or (t and t in seen_titles):
            continue
        if f:
            seen_fp.add(f)
        if t:
            seen_titles.add(t)
        clean.append(e)
    ledger["published_stories"] = clean

    ledger.setdefault("published_stories", []).append({
        "channel_id": channel_info.get("id", ""),
        "slug": channel_info.get("slug", ""),
        "topic_key": topic_key or f"auto_{fp}",
        "title": title,
        "core_entities": words,
        "fingerprint": fp,
        "created_at": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    })
    # عدّاد لكل قناة — بيمنع قناة واحدة تبلع كل القصص (والمولّد بيقرأه)
    cnt = ledger.setdefault("per_channel_counts", {})
    cnt[slug] = cnt.get(slug, 0) + 1
    _save_story_ledger(ledger)

from inspiration_policy import content_mode_for, inspiration_guidance, mode_rules_for, style_brief_for_channel



# ══════ محرك التنويع السردي (يمنع إن كل الحلقات تبقى نفس الشكل) ══════
STORY_FORMS = [
    "جريمة سرقة محكمة الخطة (خطة → تنفيذ → غلطة صغيرة → كشف)",
    "اختفاء جماعي غامض (ناس موجودين في مكان مقفول ومسابوش أثر)",
    "اكتشاف أثري ممنوع (بعثة بتلاقي حاجة كان لازم تفضل مدفونة)",
    "محاكمة أو مواجهة أخيرة (متهم واقف قصاد دليل ما يقدرش ينكره)",
    "رحلة استكشافية ضاعت (بعثة خرجت ومحدش رجع)",
    "خيانة من أقرب شخص (الشخص اللي وثق فيه كان هو السبب)",
    "وثيقة سرية بتتكشف بعد سنين (ملف مقفول بيتفتح بالصدفة)",
    "لغز هندسي مستحيل (بناية/آلة اتعملت بطريقة مستحيلة على زمانها)",
    "صفقة تجسس وانقلاب (عميل مزدوج ولعبة مصالح)",
    "كارثة طبيعية غيّرت مسار تاريخ (مدينة/جيش اتبلع)",
    "اكتشاف طبي أو علمي مرعب (تجربة خرجت عن السيطرة)",
    "قضية جنائية حقيقية محلولة بأدلة صغيرة (شعرة/بصمة/فاتورة)",
]
ERA_BUCKETS = [
    "ما قبل التاريخ والفجر الأول للحضارات",
    "مصر القديمة والفراعنة",
    "الإمبراطوريات القديمة (رومانية/فارسية/إغريقية)",
    "العصور الوسطى والحملات الصليبية",
    "القرن 19 والاستكشافات الكبرى",
    "الحرب العالمية الأولى والثانية",
    "الحرب الباردة والتجسس (1945-1991)",
    "السنوات الأخيرة 1990-2025",
]
GEO_BUCKETS = [
    "مصر (القاهرة، الصعيد، الإسكندرية، سيوة، الصحرا الغربية)",
    "الشرق الأوسط (العراق، الشام، الجزيرة العربية، تركيا)",
    "أوروبا (بريطانيا، فرنسا، إيطاليا، ألمانيا، الشرق الأوروبي)",
    "آسيا (الصين، الهند، اليابان، جنوب شرق آسيا)",
    "أفريقيا جنوب الصحرا",
    "الأمريكتين (أمريكا الشمالية واللاتينية)",
    "أماكن نائية (جزر، أعالي جبال، أعماق بحار، صحاري)",
    "الفضاء وما بعد الغلاف الجوي (للقنوات العلمية)",
]


def _pick_variety_slots(channel_info: Dict[str, Any], ledger: Dict[str, Any]) -> tuple[str, str, str]:
    """يختار شكل قصة + حقبة + جغرافيا لم تتكرر في آخر 6 حلقات للقناة."""
    slug = channel_info.get("slug", "")
    published = [e for e in ledger.get("published_stories", []) if e.get("slug") == slug]
    n = len(published)
    used_forms = {(e.get("story_form") or "") for e in published[-6:]}
    used_eras = {(e.get("era") or "") for e in published[-6:]}
    used_geos = {(e.get("geo") or "") for e in published[-6:]}

    def _pick(pool, used, offset):
        start = (n + offset) % len(pool)
        for i in range(len(pool)):
            cand = pool[(start + i) % len(pool)]
            if cand not in used:
                return cand
        return pool[start]

    form = _pick(STORY_FORMS, used_forms, 0)
    era = _pick(ERA_BUCKETS, used_eras, 3)
    geo = _pick(GEO_BUCKETS, used_geos, 5)
    return form, era, geo


def _generate_infinite_non_repeating_topic_seed(
    channel_info: Dict[str, Any],
    ledger: Dict[str, Any],
    attempt_offset: int = 0,
) -> tuple[str, str]:
    """
    مولّد بذور أصلية غير متكررة؛ يلتزم بنمط القناة (خيال أو وثائقي) ولا يختلق
    حقائق أو مصادر. عند انتهاء القائمة، يبتكر بذرة مناسبة بعد فحص سجل النشر.
    """
    slug = channel_info.get("slug", "channel")
    c_id = channel_info.get("id", "")
    c_name = channel_info.get("name", "")
    c_theme = channel_info.get("theme") or channel_info.get("tagline", "")
    lang = channel_info.get("lang", "ar")
    published = ledger.get("published_stories", [])

    ch_past_titles = [
        str(e.get("title", "")).strip()
        for e in published
        if (e.get("slug") == slug or e.get("channel_id") == c_id) and e.get("title")
    ]
    all_past_titles = [str(e.get("title", "")).strip() for e in published if e.get("title")]
    used_keys = {str(e.get("topic_key", "")).strip() for e in published}

    queue_examples = [desc for _, desc in CHANNEL_UNIQUE_TOPIC_QUEUES.get(slug, [])[:4]]
    examples_str = "\n".join(f"- {ex}" for ex in queue_examples) if queue_examples else f"- {c_theme}"
    forbidden_blob = " | ".join((ch_past_titles[-30:] + all_past_titles[-20:])) or "None"

    _v_form, _v_era, _v_geo = _pick_variety_slots(channel_info, ledger)

    _fiction_seed = content_mode_for(channel_info) == "fiction"
    if lang == "ar":
        if _fiction_seed:
            seed_prompt = f"""أنت مؤلف قصص خيالية أصلية لقناة «{c_name}» (التخصص: {c_theme}).
ابتكر 3 بذور لحكايات خيالية جديدة بالكامل؛ الأمثلة التالية لتوضيح الجو والنوع فقط، وليست وقائع أو موضوعات مفروضة:
{examples_str}

⛔ تجنب تكرار القصص السابقة أو تقليد تفاصيلها وأماكنها:
[{forbidden_blob}]

الشروط:
1. عامية مصرية طبيعية، وبذور محددة فيها حدث ملموس وسبب/عقبة وتحول ونتيجة محتملة.
2. يجوز ابتكار أسماء أماكن وأزمنة خيالية؛ لا تطلب تاريخًا أو رقمًا أو مكانًا حقيقيًا، ولا تزعم وجود مصادر أو وثائق أو واقعة موثقة.
3. التزم بتخصص القناة، ولا تحول الحكاية إلى تحقيق مخابرات أو تقرير وثائقي.
4. لا تفرض قطعة أثرية أو عنوانًا أو موضوعًا ثابتًا؛ اختر فكرة أصلية مختلفة.

أخرج JSON فقط بهذا الشكل:
{{"candidates": ["وصف الحكاية الخيالية الأولى...", "وصف الحكاية الخيالية الثانية...", "وصف الحكاية الخيالية الثالثة..."]}}"""
        else:
            seed_prompt = f"""أنت كبير الباحثين والمؤلفين في قناة «{c_name}» (التخصص: {c_theme}).
ابتكر 3 بذور وثائقية جديدة تستند إلى وقائع قابلة للتحقق، مع اسم مكان حقيقي وتاريخ/رقم ومصادر يمكن التثبت منها:
{examples_str}

⛔ ممنوع تكرار القصص أو الاقتراب من موضوعاتها وأماكنها السابقة:
[{forbidden_blob}]

اكتب بالعامية المصرية، ولا تخترع حقائق أو مصادر. أخرج JSON فقط:
{{"candidates": ["البذرة الأولى مع تفاصيل قابلة للتحقق...", "البذرة الثانية...", "البذرة الثالثة..."]}}"""
    else:
        if _fiction_seed:
            seed_prompt = f"""You are an original fiction seed writer for '{c_name}' (Niche: {c_theme}).
Create three original fictional premises. The examples show broad genre only; they are not factual claims or required topics:
{examples_str}

Avoid repeating prior stories or their distinctive settings:
[{forbidden_blob}]
Use concrete actions, an obstacle, a turn, and a possible resolution. Invented places and times are allowed; do not claim real sources, verified documents, or historical facts. Stay in the channel's lane and do not lock the engine to one artifact or title.
Return strict JSON only: {{"candidates": ["Fiction premise 1...", "Fiction premise 2...", "Fiction premise 3..."]}}"""
        else:
            seed_prompt = f"""You are a documentary story researcher for '{c_name}' (Niche: {c_theme}).
Create three original, verifiable documentary leads with real places, dates, figures, and independent sources. Do not invent facts or citations.
Reference examples: {examples_str}
Forbidden past subjects/settings: [{forbidden_blob}]
Return strict JSON only: {{"candidates": ["Verifiable lead 1...", "Verifiable lead 2...", "Verifiable lead 3..."]}}"""

    seed_prompt += "\n\n" + inspiration_guidance(channel_info)
    for llm_fn in (_try_gemini, _try_groq, _try_xkiro, _try_bigmodel, _try_huggingface):
        try:
            data = llm_fn(seed_prompt)
            cands = (data or {}).get("candidates") or []
            if isinstance(cands, list):
                for idx_c, raw_cand in enumerate(cands):
                    desc = str(raw_cand or "").strip()
                    if len(desc) < 25:
                        continue
                    if lang == "ar":
                        desc = _enforce_pure_egyptian_colloquial(desc)
                    fp = hashlib.sha1(_normalize_ar_en(desc).encode("utf-8")).hexdigest()[:10]
                    t_key = f"{slug}_inf_{fp}"
                    if t_key in used_keys:
                        continue
                    if not _is_duplicate_story({"hook_title": desc, "scenes": [{"dialogue": desc}], "topic_key": t_key}, ledger):
                        print(f"   ✨ [InfiniteTopicEngine] Generated brand-new verified topic seed for {c_name}: {t_key}")
                        return (t_key, desc)
        except Exception:
            continue

    epoch_tag = f"{len(published) + attempt_offset + 1}_{int(time.time()) % 100000}"
    if lang == "en":
        fallback = (
            f"Original fictional premise for {c_name}, seed {epoch_tag} ({c_theme}); "
            "invented story only, not a verified event."
            if _fiction_seed else
            f"Unverified documentary research lead for {c_name}, seed {epoch_tag} ({c_theme}); "
            "requires independent source verification before factual writing."
        )
        return (f"{slug}_inf_{epoch_tag}", fallback)
    fallback = (
        f"حكاية خيالية أصلية لقناة {c_name}، بذرة {epoch_tag} عن {c_theme}، من التأليف وليست واقعة موثقة"
        if _fiction_seed else
        f"موضوع وثائقي لقناة {c_name}، بذرة {epoch_tag} عن {c_theme}، يحتاج تحقق مستقل قبل كتابة أي حقيقة"
    )
    return (f"{slug}_inf_{epoch_tag}", fallback)


def _pick_next_unused_topic(channel_info: Dict[str, Any], attempt_offset: int = 0):
    ledger = _load_story_ledger()
    published = ledger.get("published_stories", [])
    used_keys = {e.get("topic_key") for e in published if e.get("topic_key")}
    used_titles_blob = " ".join(_normalize_ar_en(e.get("title", "")) for e in published)
    slug = channel_info.get("slug", "")
    queue = CHANNEL_UNIQUE_TOPIC_QUEUES.get(slug, [])
    unused = []
    for t_key, t_desc in queue:
        norm_desc = _normalize_ar_en(t_desc[:30])
        if (
            t_key not in used_keys
            and norm_desc not in used_titles_blob
            and not _is_duplicate_story({"hook_title": t_desc, "scenes": [{"dialogue": t_desc}], "topic_key": t_key}, ledger)
        ):
            unused.append((t_key, t_desc))
    if unused and attempt_offset < len(unused):
        return unused[attempt_offset]
    return _generate_infinite_non_repeating_topic_seed(channel_info, ledger, attempt_offset=attempt_offset)


def _build_clean_constitutional_learning_hint(channel_info: Dict[str, Any]) -> str:
    """
    قراءة قواعد التطوير الذاتي المستمر (`state/continuous_learning_memory.json`) الخاصة بنفس القناة فقط
    مع فلترة دستورية صارمة تمنع تسرب أي كلمة فصحى أو موضوع خارج تخصص القناة.
    """
    try:
        mem_path = Path(__file__).resolve().parent / "state" / "continuous_learning_memory.json"
        if not mem_path.exists():
            return ""
        mem = json.loads(mem_path.read_text(encoding="utf-8"))
        c_id = channel_info.get("id", "")
        c_slug = channel_info.get("slug", "")
        lang = channel_info.get("lang", "ar")
        ch_rules = (mem.get("channel_specific_rules") or {}).get(c_id) or (mem.get("channel_specific_rules") or {}).get(c_slug) or []
        if not isinstance(ch_rules, list) or not ch_rules:
            return ""
        clean_rules = []
        for r in ch_rules[-3:]:
            txt = str(r or "").strip()
            if not txt:
                continue
            if lang == "ar":
                txt = _enforce_pure_egyptian_colloquial(txt)
            clean_rules.append(f"- {txt}")
        if not clean_rules:
            return ""
        if lang == "ar":
            return "\n📈 توصيات التطوير الذاتي المستخلصة من تفاعل الجمهور على الحلقات السابقة:\n" + "\n".join(clean_rules) + "\n"
        return "\n📈 Autonomous Audience Retention Insights for This Channel:\n" + "\n".join(clean_rules) + "\n"
    except Exception:
        return ""


GEMINI_MODELS = [
    "gemini-3-flash-preview",
    "gemini-3.1-flash-lite-preview",
    "gemini-flash-lite-latest",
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
    """دالة التوافقية مع smart_director - البدء بالمفاتيح الـ 4 الفعالة والسريعة فوراً"""
    names = [
        "GEMINI_API_KEY_2", "GEMINI_API_KEY_4", "GEMINI_API_KEY_5", "GEMINI_API_KEY_7",
        "GEMINI_API_KEY_6", "GEMINI_API_KEY_8", "GEMINI_API_KEY_9", "GEMINI_API_KEY_10",
        "GEMINI_API_KEY_11", "GEMINI_API_KEY_12", "GEMINI_API_KEY_13", "GEMINI_API_KEY_14",
        "GEMINI_API_KEY_15", "GEMINI_API_KEY_1", "GEMINI_API_KEY_3", "GEMINI_API_KEY"
    ]
    return _collect_keys(names)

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
        if isinstance(data, dict) and any(
            k in data for k in ("scenes", "scenes_part1", "scenes_part2", "scenes_part3", "narration_text", "translated_dialogues")
        ):
            if "narration_text" not in data and "scenes" in data:
                data["narration_text"] = " ".join(
                    sc.get("dialogue", sc.get("narration_part", "")) for sc in data["scenes"]
                ).strip()
            return data
    except Exception:
        pass
    return None

def _try_gemini(prompt: str) -> Optional[Dict[str, Any]]:
    """محاولة التوليد عبر مزود Google Gemini (مع تعطيل التفكير المطول لتوليد فوري خلال 3 ثوانٍ)"""
    keys = _get_gemini_keys()
    if not keys:
        return None

    # ملاحظة: سكربت 14 مشهد = رد كبير، فالمهلة 14 ثانية كانت بتفشل بصمت
    # وترمي الخط الإنتاج كله على القالب الاحتياطي. المهلة بقت 90 ثانية،
    # وthinkingBudget بيتشال تلقائياً لو الموديل رفضه.
    for key in keys[:2]:
        for model in GEMINI_MODELS:   # كان [:1] — يعني لو الموديل الأول مزدحم (429) الخط كله يفشل
            for use_thinking_flag in (True, False):
                try:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
                    cfg = {
                        "responseMimeType": "application/json",
                        "temperature": 0.7,
                        "maxOutputTokens": 8192,
                    }
                    if use_thinking_flag:
                        cfg["thinkingConfig"] = {"thinkingBudget": 0}
                    r = requests.post(
                        url,
                        headers={"Content-Type": "application/json"},
                        json={"contents": [{"parts": [{"text": prompt}]}],
                              "generationConfig": cfg},
                        timeout=90,
                    )
                    if r.status_code == 200:
                        raw = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                        parsed = _clean_json_text(raw)
                        if parsed:
                            print(f"   [StoryBrain] Story generated via Gemini ({model})")
                            return parsed
                    elif r.status_code == 400 and use_thinking_flag:
                        continue  # الموديل رفض الإعداد — جرّب من غيره
                except Exception:
                    continue
    return None

# موديلات Groq المعتمدة — مصدر حقيقة واحد ( quota_audit بيقرأه من هنا )
_GROQ_MODELS = [
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
]


def _try_groq(prompt: str) -> Optional[Dict[str, Any]]:
    """محاولة التوليد عبر Groq Cloud API الفائق السرعة"""
    groq_keys = [f"GROQ_API_KEY_{i}" for i in range(1, 11)] + ["GROQ_API_KEY", "GROQ_KEY"]
    keys = _collect_keys(groq_keys)
    if not keys:
        return None

    models = list(_GROQ_MODELS)
    for key in keys[:3]:
        for model in models:
            try:
                payload: Dict[str, Any] = {
                    "model": model,
                    "messages": [
                        {"role": "system", "content": "Return valid JSON only. Never write stage directions like 'الفيديو ينتهي' inside dialogue."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.7,
                    "max_tokens": 3500,
                    "response_format": {"type": "json_object"}
                }
                if "qwen" in model:
                    payload["reasoning_effort"] = "none"
                elif "gpt-oss" in model:
                    payload["reasoning_effort"] = "low"
                r = requests.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {key}",
                        "Content-Type": "application/json"
                    },
                    json=payload,
                    timeout=20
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

def _try_xkiro(prompt: str) -> Optional[Dict[str, Any]]:
    """محاولة التوليد عبر XKiro API Pool المتجدد يومياً بـ 7 مفاتيح"""
    keys = _collect_keys([f"XKIRO_KEY_{i}" for i in range(1, 11)] + ["XKIRO_API_KEY"])
    if not keys:
        return None

    models = [
        "mistralai/ministral-14b",
        "sensenova/sensenova-6.8-flash-lite",
        "cohere/aya-vision-32b",
        "mistralai/ministral-3b"
    ]
    for key in keys:
        for model in models:
            try:
                r = requests.post(
                    "https://api.xkiro.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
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
                        print(f"   [StoryBrain] Story generated via XKiro ({model})")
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
    """محاولة التوليد عبر Hugging Face Serverless Router (100 توكن)"""
    hf_keys = [f"HF_TOKEN_{i}" for i in range(1, 101)] + ["HF_TOKEN", "HUGGINGFACE_API_KEY"]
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

def _enforce_pure_egyptian_colloquial(text: str) -> str:
    """
    مصفاة الدستور للهجة العامية المصرية الصافية (100% Pure Egyptian Colloquial Enforcer):
    - تحول أي تراكيب أو موصولات فصحى متسربة (الذي، التي، لماذا، كيف، ماذا، عندما، لم يكن...) إلى العامية المصرية الطبيعية.
    - تطبق فلتر الكليشيهات الدستوري (ArabicConstitutionalSlopFilter).
    """
    if not text:
        return ""
    t = str(text).strip()
    fusha_to_masri = [
        (r"\b(الذي|التي|الذين|اللواتي|اللاتي|اللذين|اللتين)\b", "اللي"),
        (r"\bلماذا\b", "ليه"),
        (r"\bكيف\b", "إزاي"),
        (r"\bماذا\b", "إيه"),
        (r"\bهذا\b", "ده"),
        (r"\bهذه\b", "دي"),
        (r"\bهؤلاء\b", "دول"),
        (r"\b(عندما|حينما|بينما)\b", "لما"),
        (r"\bلم يكن\b", "مكنش"),
        (r"\bلم تكن\b", "مكنتش"),
        (r"\b(لا يوجد|لا توجد)\b", "مفيش"),
        (r"\bالآن\b", "دلوقتي"),
        (r"\bأين\b", "فين"),
        (r"\bداخل\b", "جوه"),
        (r"\bربما\b", "يمكن"),
        (r"\bأيضاً\b", "كمان"),
        (r"\bفقط\b", "بس"),
        (r"\bنحن\b", "إحنا"),
        (r"\bأنتم\b", "إنتو"),
        (r"\bسوف\s+", "هـ"),
        (r"\bذات الـ\s*", "اللي من "),
    ]
    for pat, rep in fusha_to_masri:
        t = re.sub(pat, rep, t)
    # إزالة أي جمل ميتا عن "الصورة المصغرة" أو "الشاشة" لو كتبها النموذج بالخطأ
    t = re.sub(r"^(شوفوا الصورة اللي على الشاشة|شوف الصورة اللي قدامك|زي ما شفت في الصورة|في الصورة دي)[،.:\s]*", "", t).strip()
    try:
        from constitutional_compliance_engine import ArabicConstitutionalSlopFilter
        t = ArabicConstitutionalSlopFilter.filter_arabic_script(t)
    except Exception:
        pass
    return re.sub(r"\s{2,}", " ", t).strip()


def _finalize_story(
    res: Dict[str, Any],
    channel_info: Optional[Dict[str, Any]] = None,
    topic_key: str = "",
    topic_desc: str = "",
    packaging_bundle: Optional[Dict[str, Any]] = None,
    video_format: str = "short",
) -> Dict[str, Any]:
    if not res:
        return res
    lang = (channel_info or {}).get("lang", "ar")
    scenes = res.get("scenes") or []
    is_long = str(video_format).lower().startswith("long")

    # تطبيق نتائج مجلس تحكيم العنوان والصورة المصغرة (قاعدة أول 30 ثانية ومطابقة كادر المشهد الأول مخصصة للفيديوهات الطويلة فقط)
    if packaging_bundle:
        if lang == "ar":
            for k in ("winner_title", "winner_thumb_3words", "hook_0_to_5s_sentence", "payoff_5_to_18s_summary", "rehook_18_to_30s_twist"):
                if packaging_bundle.get(k):
                    packaging_bundle[k] = _enforce_pure_egyptian_colloquial(str(packaging_bundle[k]))
        res["packaging_bundle"] = packaging_bundle
        if packaging_bundle.get("winner_title"):
            res["hook_title"] = packaging_bundle["winner_title"]
        if scenes and packaging_bundle.get("first_scene_visual_prompt_en"):
            sc0_vp = str(scenes[0].get("visual_prompt", "")).strip()
            thumb_vp = str(packaging_bundle["first_scene_visual_prompt_en"]).strip()
            if thumb_vp and thumb_vp[:35] not in sc0_vp:
                scenes[0]["visual_prompt"] = f"{thumb_vp} — {sc0_vp}" if sc0_vp else thumb_vp

    # العنوان لازم يكون من قلب القصة (اسم البطل/المكان/المفارقة) مش من قالب
    if lang == "ar":
        _core = res.get("story_core") or {}
        _cur = str(res.get("hook_title", ""))
        _is_template = any(b in _cur for b in ("ملف سري", "ملف جديد", "الاكتشاف المفقود", "لغز رقم"))
        if _core and (_is_template or len(_cur) < 25):
            _p = str(_core.get("protagonist", "")).split("،")[0].split(",")[0].strip()
            _turn = str(_core.get("turn", "")).strip().rstrip(".!؟ ")
            _want = str(_core.get("want", "")).strip().rstrip(".!؟ ")
            _cands = []
            if _turn and len(_turn) > 15:
                _cands.append(_turn[:65])
            if _p and _want:
                _cands.append(f"{_p} {_want}"[:65])
            for _c in _cands:
                if len(_c) >= 20:
                    res["hook_title"] = _c + ("؟" if not _c.endswith(("؟", "!")) else "")
                    break

    if lang == "ar" and res.get("hook_title"):
        res["hook_title"] = _enforce_pure_egyptian_colloquial(str(res["hook_title"]))
        # شيل قوالب العنوان المكررة وأي أرقام عشوائية زي 40_32056
        import re as _re
        _t = re.sub(r"\b\d{1,3}[_\-]\d{3,6}\b", "", str(res["hook_title"]))
        _t = re.sub(r"\b\d{5,}\b", "", _t)
        _t = _re.sub(r"\s{2,}", " ", _t).strip(" _-:،.")
        for _bad in ("ملف سري جديد في", "ملف جديد في", "لغز الاكتشاف المفقود"):
            if _bad in _t:
                _t = _re.sub(r"^[^:]*ملف سري جديد في [^:]+:\s*", "", _t)
                _t = _t.replace("لغز الاكتشاف المفقود", "").strip(" :،.")
                break
        if len(_t) >= 20:
            res["hook_title"] = _t
    if lang == "ar" and res.get("pinned_comment"):
        res["pinned_comment"] = _enforce_pure_egyptian_colloquial(str(res["pinned_comment"]))

    # تنظيف أي تعليمات إخراجية وإلزام العامية المصرية الصافية 100% + تنويع مؤثرات الفولي وعدم تكرار اللقطات
    used_sfx = set()
    literal_sfx_pool = [
        ("ساعة", "clock_ticking"), ("توقيت", "clock_ticking"), ("دقيقة", "clock_ticking"), ("clock", "clock_ticking"),
        ("قفل", "door_padlock"), ("باب", "door_padlock"), ("خزنة", "door_padlock"), ("مفتاح", "door_padlock"), ("vault", "door_padlock"), ("lock", "door_padlock"),
        ("خطوات", "footsteps_stone"), ("ممر", "footsteps_stone"), ("نزل", "footsteps_stone"), ("سلالم", "footsteps_stone"), ("walk", "footsteps_stone"), ("corridor", "footsteps_stone"),
        ("ورق", "page_turn"), ("دفتر", "page_turn"), ("ملف", "page_turn"), ("جواب", "page_turn"), ("رسالة", "page_turn"), ("وصية", "page_turn"), (" عقد", "page_turn"), ("file", "page_turn"), ("ledger", "page_turn"),
        ("زجاج", "glass_shatter"), ("كسر", "glass_shatter"), ("فنجان", "glass_shatter"), ("شباك", "glass_shatter"), ("glass", "glass_shatter"),
        ("شرطة", "police_siren"), ("مباحث", "police_siren"), ("إف بي آي", "police_siren"), ("fbi", "police_siren"), ("police", "police_siren"),
        ("رعد", "thunder_crack"), ("عاصفة", "thunder_crack"), ("مطر", "thunder_crack"), ("storm", "thunder_crack"), ("rain", "thunder_crack"),
        ("كهربا", "electric_spark"), ("إنذار", "electric_spark"), ("أشعة", "electric_spark"), ("كاميرا", "electric_spark"), ("laser", "electric_spark"), ("sensor", "electric_spark"),
        ("صخر", "rock_collapse"), ("نفق", "rock_collapse"), ("حفر", "rock_collapse"), ("خرسانة", "rock_collapse"), ("drill", "rock_collapse"), ("tunnel", "rock_collapse"),
        ("بلاطة", "stone_slide"), ("حجر", "stone_slide"), ("جدار", "stone_slide"), ("حيطة", "stone_slide"), ("stone", "stone_slide"),
        ("تروس", "mechanical_gears"), ("ماكينة", "mechanical_gears"), ("كاسيت", "mechanical_gears"), ("شريط", "mechanical_gears"), ("tape", "mechanical_gears"),
        ("نبض", "heartbeat_pounding"), ("قلب", "heartbeat_pounding"), ("خوف", "heartbeat_pounding"), ("تفتكر", "heartbeat_pounding"),
        ("صدمة", "portal_slam"), ("انقفل", "portal_slam"), ("المفاجأة", "portal_slam"), ("الدليل", "portal_slam"),
    ]
    fallback_sfx_cycle = [
        "door_padlock", "footsteps_stone", "page_turn", "clock_ticking",
        "electric_spark", "stone_slide", "police_siren", "mechanical_gears",
        "thunder_crack", "portal_slam", "heartbeat_pounding", "rock_collapse"
    ]
    # استخراج أو بناء دستور الاتصال السينمائي للفيلم (Movie Visual Continuity Bible) لضمان ترابط جميع المشاهد كفيلم واحد متصل
    vb = res.get("movie_visual_bible") or {}
    protag_anchor = str(vb.get("protagonist_anchor_en") or "Egyptian lead investigator in a dark charcoal coat with realistic expressive facial features").strip()
    world_anchor = str(vb.get("world_setting_anchor_en") or "modern 8K Sony VENICE 2 live-action cinema set with neutral 5600K daylight white balance and vibrant true-to-life colors").strip()
    res["movie_visual_bible"] = {
        "protagonist_anchor_en": protag_anchor,
        "world_setting_anchor_en": world_anchor,
    }
    # 🎥 صاحب المشروع (14-12-2026): مفيش بطل/ملامح — دستور الاتصال البصري يبقى «الشيء/الموقف»
    try:
        res["movie_visual_bible"]["subject_anchor_en"] = (
            "the OBJECT / ARTEFACT / PLACE itself as the only subject — never a person's face, "
            "never hands, never a human silhouette"
        )
        protag_anchor = "no protagonist — the subject is the object/event itself"
        res["movie_visual_bible"]["protagonist_anchor_en"] = protag_anchor
    except Exception:
        pass

    for idx, sc in enumerate(scenes):
        d_raw = str(sc.get("dialogue", "")).strip()
        d_clean = re.sub(r"^(الفيديو ينتهي|ينتهي الفيديو|تنتهي اللقطة|اللقطة تنتهي|مشهد \d+\s*:)\s*[^.،!؟]*[.،]?\s*", "", d_raw).strip()
        d_clean = re.sub(r"(وشوف القصة التانية على شاشة النهاية!?|اضغط دلوقتي على القصة اللي ظهرت قدامك على شاشة النهاية[^.،!؟]*|And watch the next mystery on the end screen!?)", "", d_clean).strip()
        if lang == "ar":
            d_clean = _enforce_pure_egyptian_colloquial(d_clean or d_raw)
        sc["dialogue"] = d_clean or d_raw

        # ضمان وصف بصري متصل كفيلم سينمائي واحد يترجم الحدث المنطوق حرفياً أمام المشاهد بدون مشاهد عابرة عشوائية
        vp = str(sc.get("visual_prompt", "")).strip()
        if "no protagonist" in protag_anchor.lower():
            # 🎥 اتجاه صاحب المشروع: مفيش بطل — الحدث/الشيء هو _subject_
            vp = ("Cinematic situational shot of the event/object itself, "
                  "NO people, NO faces, NO hands, NO human silhouette. ") + vp
        elif protag_anchor[:24].lower() not in vp.lower() and "same protagonist" not in vp.lower():
            vp = f"Continuous 35mm movie scene featuring {protag_anchor} inside {world_anchor}: {vp}"
        if "no text" not in vp.lower():
            vp = f"{vp}, realistic live-action actors and motion, zero text, no letters, no numbers, no watermark"
        try:
            from visual_directive import sanitize_visual_prompt as _sanitize
            vp = _sanitize(vp, channel_info)
        except Exception:
            pass
        sc["visual_prompt"] = vp
        sc["continuity_anchor"] = f"{protag_anchor}, {world_anchor}"

        # تخصيص مؤثر فولي حرفي فريد غير مكرر لكل مشهد
        blob = f"{sc.get('dialogue', '')} {vp}".lower()
        chosen_sfx = None
        for kw, sfx_name in literal_sfx_pool:
            if kw in blob and sfx_name not in used_sfx:
                chosen_sfx = sfx_name
                break
        if not chosen_sfx:
            cur_sfx = str(sc.get("foley_sfx", "")).replace(".mp3", "").strip()
            if cur_sfx and cur_sfx not in used_sfx:
                chosen_sfx = cur_sfx
            else:
                for fb_s in fallback_sfx_cycle:
                    if fb_s not in used_sfx:
                        chosen_sfx = fb_s
                        break
        chosen_sfx = chosen_sfx or fallback_sfx_cycle[idx % len(fallback_sfx_cycle)]
        used_sfx.add(chosen_sfx)
        sc["foley_sfx"] = chosen_sfx

        # V28.0: حقن نداء التفاعل الذكي (اللايك والاشتراك والتعليق) في التوقيت النفسي المثالي للشورتس (المشهد 9 والمشهد الأخير)
        if not is_long:
            if idx == 8:
                sc["cta_overlay"] = "like_subscribe"
                if lang == "ar" and "لايك" not in sc["dialogue"] and "اشترك" not in sc["dialogue"]:
                    sc["dialogue"] = _enforce_pure_egyptian_colloquial(
                        f"{sc['dialogue'].rstrip('.!؟ ')}.. اعمل لايك واشترك!"
                    )
                elif lang != "ar" and "like" not in sc["dialogue"].lower():
                    sc["dialogue"] = f"{sc['dialogue'].rstrip('.!? ')} — like and subscribe!"
            elif idx == len(scenes) - 1:
                sc["cta_overlay"] = "comment_subscribe"
                if lang == "ar" and "تعليقات" not in sc["dialogue"] and "اشترك" not in sc["dialogue"]:
                    sc["dialogue"] = _enforce_pure_egyptian_colloquial(
                        f"{sc['dialogue'].rstrip('.!؟ ')}.. رأيك إيه؟ اكتب تعليق!"
                    )
                elif lang != "ar" and "comment" not in sc["dialogue"].lower():
                    sc["dialogue"] = f"{sc['dialogue'].rstrip('.!? ')} — what would you do? Comment!"

    if res and channel_info:
        res["topic_key"] = topic_key
        _record_story_in_ledger(res, channel_info, topic_key, topic_desc)
    """فحص العنوان والهوك الافتتاحي وترقيتهما تلقائياً عبر محرك youtube_intelligence V2.0"""
    try:
        from youtube_intelligence import enforce_viral_hook_and_title, generate_video_chapters
        is_ar = any("\u0600" <= c <= "\u06FF" for c in str(res.get("hook_title", "")))
        if not packaging_bundle:
            res = enforce_viral_hook_and_title(res, lang="ar" if is_ar else "en")
        if is_long and "scenes" in res and res["scenes"]:
            res["chapters"] = generate_video_chapters(res["scenes"], is_ar=is_ar)
    except Exception:
        pass
    return res


def translate_story_for_twin_channel(
    ar_story: Dict[str, Any],
    en_channel: Dict[str, Any],
    video_format: str = "short",
) -> Dict[str, Any]:
    """
    ترجمة وتطويع نفس القصة والمشاهد المعتمدة للنسخة الإنجليزية التوأم (Twin Pair Synchronization 100%):
    - يحتفظ بنفس القصة، نفس تسلسل المشاهد، نفس الـ visual_prompt، ونفس الـ foley_sfx بنسبة 100%.
    - يترجم العنوان، نص الـ 3 كلمات للصورة المصغرة، شارة القناة، التعليق المثبت، والحوار السردي لكل مشهد إلى الإنجليزية السردية المشوقة.
    """
    import copy
    en_name = en_channel.get("name", "Mythic Vault")
    ar_scenes = ar_story.get("scenes") or []
    ar_dialogues = [str(s.get("dialogue", "")).strip() for s in ar_scenes]
    ar_title = str(ar_story.get("hook_title", "")).strip()
    ar_badge = str(ar_story.get("hook_badge", "")).strip()
    ar_pinned = str(ar_story.get("pinned_comment", "")).strip()
    ar_cliff = str(ar_story.get("cliffhanger_hook", "")).strip()
    pkg_ar = ar_story.get("packaging_bundle") or {}
    ar_3w = str(pkg_ar.get("winner_thumb_3words") or "").strip()

    is_long = str(video_format).lower().startswith("long") or len(ar_dialogues) >= 18
    try:
        _pair_id = int(en_channel.get("pair_id") or 0)
    except (TypeError, ValueError):
        _pair_id = 0
    _pair1_long = is_long and _pair_id == 1
    en_mode = content_mode_for(en_channel)
    _adaptation_rule = (
        "Keep every fictional event fictional; do not add real-world dates, sources, or documentary claims. Preserve the approved plot and add no new plot facts."
        if en_mode == "fiction" else
        "Preserve the exact verified facts, names, dates, numbers, and scene-by-scene progression; add no unsupported factual claims."
    )
    word_budget_rule = (
        "Each translated long-form scene dialogue MUST be 58 to 72 substantive English words for Pair 1 (20–25 minute target), with no filler."
        if _pair1_long else
        "Each translated long-form scene dialogue MUST be 20 to 28 substantive English words, with no filler."
        if is_long else
        "Each translated short-form scene dialogue MUST be 12 to 14 punchy, fast-paced English words."
    )

    en_story = copy.deepcopy(ar_story)
    # The copied Arabic seed metadata must not survive translation; downstream hook repair
    # and language gates must evaluate the English twin as English.
    en_story["lang"] = str(en_channel.get("lang") or "en")
    t_dialogs: List[str] = []
    translated_meta: Dict[str, Any] = {}

    # Translate long-form scenes in batches while preserving the full 20–25 minute story budget.
    batch_size = 12 if is_long else len(ar_dialogues)
    for b_start in range(0, len(ar_dialogues), max(1, batch_size)):
        b_slice = ar_dialogues[b_start : b_start + batch_size]
        prompt = f"""You are the Lead English Showrunner for '{en_name}', the official English twin channel of our Arabic studio.
Translate and adapt the following approved Arabic screenplay scenes into gripping, theatrical American English while preserving the same scene-by-scene progression.
{_adaptation_rule}
{word_budget_rule}
Must contain ZERO Arabic characters in the translated fields.

Arabic Episode Data:
- Title: {ar_title}
- Badge: {ar_badge}
- Thumbnail 3 Words: {ar_3w}
- Pinned Comment: {ar_pinned}
- Cliffhanger / CTA: {ar_cliff}
- Scene Dialogues Batch ({len(b_slice)} scenes, starting at scene #{b_start+1}):
{json.dumps(b_slice, ensure_ascii=False, indent=2)}

Return strict JSON only with this exact schema:
{{
  "hook_title": "Compelling English viral title (48-60 chars)",
  "hook_badge": "{en_name} • 2-3 word subtitle",
  "winner_thumb_3words": "2-3 BOLD WORDS",
  "pinned_comment": "Engaging English debate question for the comments 👇",
  "cliffhanger_hook": "Gripping final hook & subscribe reminder",
  "translated_dialogues": ["Scene English dialogue...", "..."]
}}"""
        part_res = _try_gemini(prompt) or _try_groq(prompt) or _try_xkiro(prompt) or _try_bigmodel(prompt) or {}
        if b_start == 0:
            translated_meta = part_res
        part_dialogs = part_res.get("translated_dialogues") or []
        for idx_local in range(len(b_slice)):
            if idx_local < len(part_dialogs) and str(part_dialogs[idx_local]).strip():
                t_dialogs.append(str(part_dialogs[idx_local]).strip())
            else:
                raise RuntimeError(
                    f"English twin translation missing scene {b_start + idx_local + 1}; "
                    "stopping before audio or media rather than inserting invented filler."
                )

    if _pair1_long:
        _en_counts = [len(str(d).split()) for d in t_dialogs]
        _en_total = sum(_en_counts)
        if (len(_en_counts) != 45 or any(n < 58 or n > 72 for n in _en_counts)
                or not 2610 <= _en_total <= 3240):
            raise RuntimeError(
                "Pair-1 English long screenplay rejected before media generation: "
                f"expected 45 scenes, 58–72 words each, and 2610–3240 total words; "
                f"got {len(_en_counts)} scenes, total={_en_total}, "
                f"min={min(_en_counts) if _en_counts else 0}, max={max(_en_counts) if _en_counts else 0}."
            )
    en_story["hook_title"] = str(translated_meta.get("hook_title") or f"The Hidden Secret of {en_name}").strip()
    en_story["hook_badge"] = str(translated_meta.get("hook_badge") or f"{en_name}").strip()
    en_story["pinned_comment"] = str(translated_meta.get("pinned_comment") or "🔥 What do you think really happened here? Share your theory in the comments below 👇").strip()
    en_story["cliffhanger_hook"] = str(translated_meta.get("cliffhanger_hook") or f"If this mystery gripped you, hit Like and Subscribe to {en_name} for a new investigation every night!").strip()

    for idx, sc in enumerate(en_story.get("scenes", [])):
        if idx < len(t_dialogs) and str(t_dialogs[idx]).strip():
            sc["dialogue"] = str(t_dialogs[idx]).strip()
        if sc.get("character_name") == "الراوي":
            sc["character_name"] = "Narrator"

    en_story["narration_text"] = " ".join(sc.get("dialogue", "") for sc in en_story.get("scenes", [])).strip()
    if en_story.get("packaging_bundle"):
        en_story["packaging_bundle"]["winner_title"] = en_story["hook_title"]
        en_story["packaging_bundle"]["winner_thumb_3words"] = str(translated_meta.get("winner_thumb_3words") or "SECRET REVEALED!").strip()
        for v in en_story["packaging_bundle"].get("variants", []):
            v["final_title"] = en_story["hook_title"]
            v["thumb_text_3words"] = en_story["packaging_bundle"]["winner_thumb_3words"]

    en_tkey = f"{ar_story.get('topic_key', 'twin')}_en"
    en_story["topic_key"] = en_tkey
    try:
        _record_story_in_ledger(en_story, en_channel, en_tkey, en_story.get("hook_title", ""))
    except Exception:
        pass

    return en_story


def _scene_as_dict(sc: Any) -> Dict[str, Any]:
    """الـ LLM أحياناً بيرجّع المشهد كنص بدل dict — نطبّعه بدل ما نوقع
    بـ 'str' object has no attribute 'get' (كان بيوقع الفيديو الطويل كله)."""
    if isinstance(sc, dict):
        return sc
    if isinstance(sc, str) and sc.strip():
        return {"dialogue": sc.strip(), "visual_prompt": "", "foley_sfx": "door_padlock", "voice_role": "narrator"}
    return {"dialogue": "", "visual_prompt": "", "foley_sfx": "door_padlock", "voice_role": "narrator"}


def expand_story_to_long_documentary(
    short_story: Dict[str, Any],
    channel_info: Dict[str, Any],
) -> Dict[str, Any]:
    """
    بناء فيلم مستقل وفق نسبة الإطار المحددة للزوج. Pair 1 يستهدف 20–25 دقيقة؛
    الأزواج الأخرى تحتفظ بإعداداتها. بلا حشو أو ادعاء توثيق لعمل خيالي، ولا طلبات وسائط هنا.
    """
    import copy
    c_name = channel_info.get("name", "")
    c_slug = channel_info.get("slug", "")
    try:
        _pair_id = int(channel_info.get("pair_id") or 0)
    except (TypeError, ValueError):
        _pair_id = 0
    _pair1 = _pair_id == 1
    # Pair 1 long is independent and targets 20–25 minutes at natural narration speed.
    _scene_count = 45 if _pair1 else 36
    _part_size = _scene_count // 3
    _long_word_min, _long_word_max = (58, 72) if _pair1 else (27, 33)
    _third_part_word_min, _third_part_word_max = (_long_word_min, _long_word_max) if _pair1 else (24, 32)
    _long_target_minutes = "20–25 دقيقة" if _pair1 else "نحو 6–8 دقائق"
    _frame_spec = "9:16 full-frame vertical" if _pair1 else "16:9 widescreen"
    _long_mode_rules = mode_rules_for(channel_info, lang="ar")
    _long_content_detail = (
        "استخدم تفاصيل حسية ملموسة وأفعالًا وعقبات وتحولات داخل العالم الخيالي؛ لا تخترع تواريخ أو مصادر حقيقية ولا تصف الحكاية كواقعة موثقة."
        if content_mode_for(channel_info) == "fiction" else
        "اذكر فقط تفاصيل موثقة يمكن التحقق منها، ولا تخترع أسماء أو تواريخ أو أرقامًا أو مصادر."
    )
    short_scenes = [_scene_as_dict(s) for s in (short_story.get("scenes") or [])]
    short_dialogs = [str(s.get("dialogue", "")).strip() for s in short_scenes]
    short_title = str(short_story.get("hook_title", "")).strip()
    vb = short_story.get("movie_visual_bible") or {}
    protag_anchor = str(vb.get("protagonist_anchor_en") or "Egyptian lead investigator in a dark charcoal coat with expressive realistic face").strip()
    world_anchor = str(vb.get("world_setting_anchor_en") or "modern 8K Sony VENICE 2 live-action cinema set with neutral 5600K daylight white balance and vibrant true-to-life colors").strip()

    # 🎥 صاحب المشروع (14-12-2026): مفيش بطل/ملامح — كل مشهد موقف/شيء مبهر
    try:
        from visual_directive import visual_directive as _vd_long
        _long_visual_ar = _vd_long(channel_info, "ar")
        _long_visual_en = _vd_long(channel_info, "en")
        protag_anchor = ("no protagonist, no human face, no hands — the subject is the object, "
                         "the place or the event itself")
    except Exception:
        _long_visual_ar = ""
        _long_visual_en = ""
    if _pair1:
        protag_anchor = "no protagonist; only artifacts, architecture, landscapes, and physical events; absolutely no humans, faces, hands, silhouettes, statues, or human-shaped forms"
        _long_visual_ar += "\nقيد الزوج 1: أماكن وأشياء وأحداث مادية فقط؛ ممنوع البشر والتماثيل والظلال أو الأشكال الشبيهة بالبشر والوجوه والأيدي."
        _long_visual_en += "\nPair-1 visual lock: artifacts, architecture, landscapes and physical events only; absolutely no people, statues, human silhouettes, faces, or hands."

    # 🔴 بند 3: راوٍ واحد لكل القنوات — ممنوع بطل/ملامح
    is_multi_actor = False

    # توليد فيلم طويل مستقل؛ Pair 1 يستهدف 20–25 دقيقة، وبقية الأزواج تحتفظ بإعداداتها.
    prompt_part1 = f"""أنت مؤلف ومخرج الفيلم الطويل ({_frame_spec}) لقناة «{c_name}».
لدينا قصة أساسية بعنوان: «{short_title}» وملخص أحداثها:
{json.dumps(short_dialogs, ensure_ascii=False, indent=2)}

المطلوب كتابة **الجزء الأول (المشاهد من 1 إلى {_part_size})** من الفيلم الطويل «{_long_target_minutes}» (إجمالي الفيلم {_scene_count} مشهداً متصلاً كقصة واحدة مكتملة):
⚠️ قواعد الاسكريبت والاتصال السينمائي الصارمة:
1. طول كل مشهد: **من {_long_word_min} إلى {_long_word_max} كلمة كاملة** بالعامية المصرية الصافية؛ سرعة السرد طبيعية 1.00x ولا تمديد أو تكرار لملء الزمن.
2. حبكة تشد المشاهد للنهاية: تفاصيل مادية/سردية محددة، عقبة، تحول، ونتيجة؛ {_long_content_detail}
{_long_mode_rules}
{_long_visual_ar}
3. ترابط المشاهد كفيلم سينمائي متصل (`Movie Visual Continuity`):
   - البطل/المحقق الثابت في كل المشاهد: `{protag_anchor}`
   - بيئة وإضاءة الفيلم الثابتة: `{world_anchor}`
   - كل `visual_prompt` يجب أن يصور **الموقف والشيء المادي نفسه** (مش وش بطل) وهو ينفذ الحدث الذي يُحكى في جملة المشهد حرفياً أمام الكاميرا، بلقطة متحركة متصلة باللقطة اللي قبلها (ممنوع زوم ثابت على صورة).
4. ممنوع الفصحى نهائياً (الذي، التي، لماذا، كيف، هذا، هذه، عندما، لم يكن، الآن، داخل).

أخرج JSON صارم فقط يحتوي على {_part_size} مشهداً (المشاهد 1 إلى {_part_size}):
{{
  "hook_title": "عنوان الفيلم الطويل بالعامية المصرية (50-65 حرفاً)",
  "hook_badge": "{c_name}",
  "winner_thumb_3words": "3 كلمات نارية للغلاف",
  "protagonist_anchor_en": "{protag_anchor}",
  "world_setting_anchor_en": "{world_anchor}",
  "scenes_part1": [
    {{"shot_number": 1, "dialogue": "فقرة سردية مشوقة بالعامية المصرية من {_long_word_min} إلى {_long_word_max} كلمة تبدأ في قلب الحدث فوراً...", "foley_sfx": "door_padlock", "visual_prompt": "Continuous {_frame_spec} 35mm movie shot of {protag_anchor} in {world_anchor} performing the exact opening discovery..."}},
    {{"shot_number": 2, "dialogue": "فقرة سردية متصلة من {_long_word_min} إلى {_long_word_max} كلمة...", "foley_sfx": "footsteps_stone", "visual_prompt": "Continuous {_frame_spec} 35mm movie tracking shot..."}},
    "... حتى المشهد {_part_size}"
  ]
}}"""

    res_p1 = _try_groq(prompt_part1) or _try_gemini(prompt_part1) or _try_xkiro(prompt_part1) or _try_bigmodel(prompt_part1) or {}
    p1_scenes = [_scene_as_dict(s) for s in (res_p1.get("scenes_part1") or [])]
    protag_anchor = str(res_p1.get("protagonist_anchor_en") or protag_anchor).strip()
    world_anchor = str(res_p1.get("world_setting_anchor_en") or world_anchor).strip()

    p1_summary = [str(s.get("dialogue", "")).strip() for s in p1_scenes[-4:]] if p1_scenes else short_dialogs[:5]

    prompt_part2 = f"""أنت مؤلف ومخرج الفيلم الطويل ({_frame_spec}) لقناة «{c_name}».
نحن نكمل الآن **الجزء الثاني (المشاهد من {_part_size + 1} إلى {_part_size * 2} — تصعيد، عقبات، وكشف متدرج)** للفيلم الطويل «{res_p1.get('hook_title') or short_title}».
آخر ما وصلت إليه الأحداث في المشهد {_part_size}:
{json.dumps(p1_summary, ensure_ascii=False, indent=2)}

⚠️ القواعد الإلزامية للمشاهد من {_part_size + 1} إلى {_part_size * 2}:
1. طول كل مشهد: **من {_long_word_min} إلى {_long_word_max} كلمة كاملة** بالعامية المصرية الصافية، مع تفاصيل فعلية لا تكرارًا لملء المدة.
2. صعّد الحبكة عبر عقبة وتحول وذروة وحل واضح داخل الحلقة؛ لا تؤجل الحل لحلقة قادمة.
3. نمط المحتوى: {_long_content_detail}
{_long_mode_rules}
3. ثبات الهوية البصرية كفيلم سينمائي متصل: جميع اللقطات تصور **الموقف/الشيء** (`{protag_anchor}`) في نفس العالم (`{world_anchor}`) وهو يتحول خطوة بخطوة بحركة كاميرا حقيقية.

أخرج JSON صارم فقط يحتوي على {_part_size} مشهداً (المشاهد {_part_size + 1} إلى {_part_size * 2}):
{{
  "pinned_comment": "سؤال تحليلي عميق بالعامية المصرية للتعليق الأول المثبت 👇",
  "cliffhanger_hook": "جملة ختامية قوية بالعامية المصرية تدعو للإعجاب والاشتراك في القناة",
  "scenes_part2": [
    {{"shot_number": {_part_size + 1}, "dialogue": "فقرة سردية مشوقة بالعامية المصرية من {_long_word_min} إلى {_long_word_max} كلمة...", "foley_sfx": "page_turn", "visual_prompt": "Continuous {_frame_spec} 35mm movie shot of {protag_anchor} in {world_anchor}..."}},
    "... حتى المشهد {_part_size * 2}"
  ]
}}"""

    res_p2 = _try_groq(prompt_part2) or _try_gemini(prompt_part2) or _try_xkiro(prompt_part2) or _try_bigmodel(prompt_part2) or {}
    p2_scenes = [_scene_as_dict(s) for s in (res_p2.get("scenes_part2") or [])]
    p2_summary = [str(s.get("dialogue", "")).strip() for s in p2_scenes[-4:]] if p2_scenes else p1_summary

    prompt_part3 = f"""أنت مؤلف ومخرج الفيلم الطويل ({_frame_spec}) لقناة «{c_name}».
نحن نكمل الآن **الجزء الثالث والأخير (المشاهد من {_part_size * 2 + 1} إلى {_scene_count} — الذروة والحل والخاتمة)** للفيلم الطويل «{res_p1.get('hook_title') or short_title}».
آخر ما وصلت إليه الأحداث في المشهد {_part_size * 2}:
{json.dumps(p2_summary, ensure_ascii=False, indent=2)}

⚠️ القواعد الإلزامية للمشاهد من {_part_size * 2 + 1} إلى {_scene_count}:
1. طول كل مشهد: **من {_third_part_word_min} إلى {_third_part_word_max} كلمة كاملة** بالعامية المصرية الصافية وبسرعة نطق طبيعية 100%؛ لا تكرر شرحًا سابقًا لملء الزمن.
2. نمط المحتوى: {_long_content_detail}
{_long_mode_rules}
2. ثبات الهوية البصرية كفيلم سينمائي متصل: جميع اللقطات الـ 12 تصور **الموقف/الشيء** (`{protag_anchor}`) في نفس العالم (`{world_anchor}`) وهو يتحول خطوة بخطوة بزاوية تصوير وحركة كاميرا جديدة لكل مشهد.

أخرج JSON صارم فقط يحتوي على {_part_size} مشهداً (المشاهد {_part_size * 2 + 1} إلى {_scene_count}):
{{
  "pinned_comment": "سؤال تحليلي عميق بالعامية المصرية للتعليق الأول المثبت 👇",
  "cliffhanger_hook": "جملة ختامية قوية بالعامية المصرية تدعو للإعجاب والاشتراك في القناة",
  "scenes_part3": [
    {{"shot_number": {_part_size * 2 + 1}, "dialogue": "فقرة سردية مشوقة بالعامية المصرية من {_third_part_word_min} إلى {_third_part_word_max} كلمة...", "foley_sfx": "electric_spark", "visual_prompt": "Continuous {_frame_spec} 35mm movie shot of {protag_anchor} in {world_anchor}..."}},
    "... حتى المشهد {_scene_count}"
  ]
}}"""

    res_p3 = _try_groq(prompt_part3) or _try_gemini(prompt_part3) or _try_xkiro(prompt_part3) or _try_bigmodel(prompt_part3) or {}
    p3_scenes = [_scene_as_dict(s) for s in (res_p3.get("scenes_part3") or [])]

    combined_raw = list(p1_scenes)[:_part_size] + list(p2_scenes)[:_part_size] + list(p3_scenes)[:_part_size]
    if _pair1:
        _counts = [len(str(_scene_as_dict(s).get("dialogue") or "").split()) for s in combined_raw]
        _total = sum(_counts)
        _min_words, _max_words, _min_total, _max_total = (58, 72, 2610, 3240) if _pair1 else (20, 40, 710, 1040)
        if (len(_counts) != _scene_count or any(n < _min_words or n > _max_words for n in _counts)
                or not _min_total <= _total <= _max_total):
            raise RuntimeError(
                f"Long screenplay rejected before media generation: expected {_scene_count} scenes, "
                f"{_min_words}–{_max_words} words each and {_min_total}–{_max_total} total; got {len(_counts)} scenes, "
                f"total={_total}, min={min(_counts) if _counts else 0}, "
                f"max={max(_counts) if _counts else 0}."
            )
    fallback_sfx_cycle = [
        "door_padlock", "footsteps_stone", "page_turn", "clock_ticking",
        "electric_spark", "stone_slide", "police_siren", "mechanical_gears",
        "thunder_crack", "portal_slam", "glass_shatter", "heartbeat_pounding",
        "rock_collapse", "wind_storm"
    ]
    shot_angles_cycle = [
        "establishing_wide", "medium_tracking", "closeup_evidence", "over_the_shoulder",
        "low_angle_reveal", "cinematic_two_shot", "extreme_closeup_detail", "dolly_push_in"
    ]

    # بناء مشاهد بصرية متصلة ومستقلة للفيلم الطويل (بسرعة صوت طبيعية 100% بدون أي تسريع)
    final_36_scenes: List[Dict[str, Any]] = []
    chapter_bridges_ar = [
        "وفي اللحظة دي بالذات، بدأت تظهر تفاصيل مكنش حد واخد باله منها في الأول، لأن كل علامة في المكان كانت بتحكي جزء من الحقيقة اللي اتدفنت سنين طويلة.",
        "بس لما دققوا في الورق القديم والأدلة اللي كانت متشالة بعيد عن العيون، اكتشفوا إن الموضوع أكبر بكتير من مجرد صدفة، وإن كل خطوة كانت متخططة بدقة.",
        "وهنا حصلت المفاجأة اللي قلبت الموازين كلها، لأن الخيط الصغير اللي الكل استهون بيه في البداية طلع هو المفتاح الوحيد اللي فك شفرة اللغز وكشف المستور.",
        "ولما ربطوا الأحداث ببعضها بالثانية والدقيقة، اتضح إزاي الخطة دي اتنفذت في هدوء تام، وإزاي غلطة واحدة بسيطة جداً في آخر لحظة هي اللي سابت الأثر.",
    ]

    for idx in range(_scene_count):
        src_sc = _scene_as_dict(combined_raw[idx] if idx < len(combined_raw) else (short_scenes[idx % max(1, len(short_scenes))] if short_scenes else {}))
        raw_d = str(src_sc.get("dialogue") or "").strip()
        clean_d = _enforce_pure_egyptian_colloquial(raw_d)
        clean_d = re.sub(r"(وشوف القصة التانية على شاشة النهاية!?|اضغط دلوقتي على القصة اللي ظهرت قدامك على شاشة النهاية[^.،!؟]*)", "", clean_d).strip()

        words_now = clean_d.split()
        if len(words_now) < 22:
            bridge = chapter_bridges_ar[idx % len(chapter_bridges_ar)]
            clean_d = _enforce_pure_egyptian_colloquial(f"{clean_d} .. {bridge}").strip()

        # V28.0: هندسة منطقة الـ 45 ثانية الذهبية الأولى (المشاهد 1-5) + طلب التفاعل واللايك والاشتراك في الذروة النفسية (المشهد 5، المشهد 19، والمشهد 36)
        cta_type = ""
        if idx == 4 and not _pair1:
            cta_type = "like_subscribe"
            if "لايك" not in clean_d and "اشترك" not in clean_d:
                clean_d = _enforce_pure_egyptian_colloquial(
                    f"{clean_d.rstrip('.!؟ ')}.. وقبل ما نفتح الفصل الأول ونكشف أول خيط في الحكاية، اضغط لايك للفيديو واشترك في القناة وفعل الجرس عشان متفوتكش أفلامنا الجاية!"
                )
        elif idx == 18 and not _pair1:
            cta_type = "comment_debate"
            if "تعليقات" not in clean_d:
                clean_d = _enforce_pure_egyptian_colloquial(
                    f"{clean_d.rstrip('.!؟ ')}.. تفتكروا مين اللي كان بيحرك الخيوط دي كلها في الضلمة؟ اكتب توقعك في التعليقات دلوقتي قبل ما نكشف الدليل القاطع!"
                )
        elif idx == (_scene_count - 1) and not _pair1:
            cta_type = "comment_subscribe"
            if "اشترك" not in clean_d and "تعليقات" not in clean_d:
                clean_d = _enforce_pure_egyptian_colloquial(
                    f"{clean_d.rstrip('.!؟ ')}.. لو الفيلم ده شدك للآخر متنساش تضغط لايك وتشترك في القناة وتكتبلي في التعليقات إيه أكتر تفصيلة صدمتك!"
                )

        raw_vp = str(src_sc.get("visual_prompt") or "").strip()
        shot_angle = shot_angles_cycle[idx % len(shot_angles_cycle)]
        if not raw_vp or len(raw_vp) < 25:
            raw_vp = f"{shot_angle.replace('_', ' ')} showing {protag_anchor} actively investigating and uncovering the physical clue of scene {idx+1} inside {world_anchor}"
        elif protag_anchor[:22].lower() not in raw_vp.lower():
            raw_vp = f"Continuous {_frame_spec} 35mm movie {shot_angle.replace('_', ' ')} featuring {protag_anchor} in {world_anchor}: {raw_vp}"
        if "no text" not in raw_vp.lower():
            raw_vp = f"{raw_vp}, lifelike cinematic motion, zero text, no letters, no numbers, no watermark"

        role = src_sc.get("voice_role") if is_multi_actor else "narrator"
        final_36_scenes.append({
            "shot_number": idx + 1,
            "shot_type": shot_angle,
            "character_name": src_sc.get("character_name") or "الراوي",
            "voice_role": role or "narrator",
            "dialogue": clean_d,
            "foley_sfx": fallback_sfx_cycle[idx % len(fallback_sfx_cycle)],
            "visual_prompt": raw_vp,
            "continuity_anchor": f"{protag_anchor}, {world_anchor}",
            "cta_overlay": cta_type,
        })

    long_story = copy.deepcopy(short_story)
    long_story["hook_title"] = _enforce_pure_egyptian_colloquial(str(res_p1.get("hook_title") or short_title).strip())
    long_story["hook_badge"] = str(res_p1.get("hook_badge") or c_name).strip()
    long_story["pinned_comment"] = _enforce_pure_egyptian_colloquial(str(res_p3.get("pinned_comment") or res_p2.get("pinned_comment") or short_story.get("pinned_comment", "")).strip())
    long_story["cliffhanger_hook"] = _enforce_pure_egyptian_colloquial(str(res_p3.get("cliffhanger_hook") or res_p2.get("cliffhanger_hook") or short_story.get("cliffhanger_hook", "")).strip())
    long_story["movie_visual_bible"] = {
        "protagonist_anchor_en": protag_anchor,
        "world_setting_anchor_en": world_anchor,
    }
    long_story["scenes"] = final_36_scenes
    long_story["narration_text"] = " ".join(sc.get("dialogue", "") for sc in final_36_scenes).strip()
    total_w_count = len(long_story["narration_text"].split())
    if _pair1 and not 2610 <= total_w_count <= 3240:
        raise RuntimeError(
            f"Pair-1 standalone long screenplay rejected before audio/media: {total_w_count} words; expected 2610–3240 words for 20–25 minutes."
        )
    print(f"   🎬 [LongFormMovieEngine] Built Connected Movie Script: {total_w_count} words (~{total_w_count / 2.15 / 60:.1f} minutes at natural 1.00x voice speed)")
    if long_story.get("packaging_bundle"):
        long_story["packaging_bundle"]["winner_title"] = long_story["hook_title"]
        if res_p1.get("winner_thumb_3words"):
            long_story["packaging_bundle"]["winner_thumb_3words"] = _enforce_pure_egyptian_colloquial(str(res_p1["winner_thumb_3words"]).strip())
    return long_story

def generate_reel_story(channel_info: Dict[str, Any], call_idx: int = 0, video_format: str = "short",
                        gate_feedback: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    يولد اسكريبت سينمائي احترافي بالعامية المصرية أو الإنجليزية؛ قيود عدد المشاهد والمدة تُحدد حسب الزوج ونوع الفيديو:
    - جميع المشاهد مترابطة كفيلم سينمائي واحد متصل (Movie Visual Continuity) يترجم الكلام المنطوق إلى أحداث حقيقية تجري أمام المشاهد.
    """
    c_name = channel_info.get("name", "أساطير")
    c_slug = channel_info.get("slug", "")
    ledger = _load_story_ledger()
    topic_key, assigned_unique_topic = _pick_next_unused_topic(channel_info, attempt_offset=call_idx)
    # فحص أوامر المالك المباشرة القادمة من موقع التحكم على Vercel (state/ceo_orders.json)
    try:
        ceo_path = Path(__file__).resolve().parent / "state" / "ceo_orders.json"
        if ceo_path.exists():
            ceo_data = json.loads(ceo_path.read_text(encoding="utf-8"))
            orders = ceo_data.get("pending_orders", [])
            for ord_item in orders:
                target_p = str(ord_item.get("pair_id", "all"))
                target_c = str(ord_item.get("channel_id", "all"))
                if not ord_item.get("executed") and (
                    target_p == "all"
                    or target_p == str(channel_info.get("pair_id"))
                    or target_c == channel_info.get("id")
                    or target_c == c_slug
                ):
                    custom_directive = str(ord_item.get("directive", "")).strip()
                    if custom_directive:
                        assigned_unique_topic = f"[أمر مباشر من رئيس مجلس الإدارة]: {custom_directive}"
                        topic_key = f"ceo_order_{int(time.time())}"
                        ord_item["executed"] = True
                        ceo_path.write_text(json.dumps(ceo_data, ensure_ascii=False, indent=2), encoding="utf-8")
                        print(f"   👑 [CEO DIRECT ORDER APPLIED] {assigned_unique_topic}")
                        break
    except Exception:
        pass
    forbidden_past_titles = [e.get("title", "") for e in ledger.get("published_stories", []) if e.get("title")]
    forbidden_str = " | ".join(forbidden_past_titles[-20:]) if forbidden_past_titles else "لا يوجد"
    c_id = channel_info.get("id", "")
    c_theme = channel_info.get("theme") or channel_info.get("tagline", "خيال علمي وأساطير")
    c_style = channel_info.get("voice_style") or channel_info.get("bio", "تشويق وإثارة")
    lang = channel_info.get("lang", "ar")

    channel_specific_rules = ""
    if c_slug in ("ch2_bayn_alawalim", "ch9_between_worlds_en") or c_id in ("fb_ch2_between_worlds", "fb_ch7_between_worlds_en") or "بين العوالم" in c_name:
        # نظام الأفلام والمسلسلات المتعددة المتجددة (Multi-Movie & Hit-Driven Sequel Studio):
        # 1) يفحص ما إذا كان هناك فيلم أو مسلسل سابق ضرب في التفاعل وطلب الجمهور منه (الجزء الثاني / الموسم الثاني)
        # 2) إذا لم يكن هناك طلب لجزء ثانٍ، يبتكر فيلماً أو مسلسلاً جديداً كلياً بفكرة جديدة وأسماء وشخصيات جديدة تماماً!
        cast_rosters = [
            "الطاقم أ (فيلم/مسلسل جديد): آدم (البطل)، سلمى (البطلة)، طارق (الصديق)، د. شريف (الخبير)",
            "الطاقم ب (فيلم/مسلسل جديد): كريم (البطل)، دليلة (البطلة)، فريد (الصديق)، الكابتن حازم",
            "الطاقم ج (فيلم/مسلسل جديد): زين (البطل)، ملك (البطلة)، عمر (الصديق)، الباحث رائد",
            "الطاقم د (فيلم/مسلسل جديد): مروان (البطل)، ليلى (البطلة)، نديم (الصديق)، د. هالة",
            "الطاقم هـ (فيلم/مسلسل جديد): يحيى (البطل)، كهرمانة (البطلة)، سلطان (الصديق)، د. منصور",
            "الطاقم و (فيلم/مسلسل جديد): تامر (البطل)، يارا (البطلة)، سيف (الصديق)، المستشار نبيل",
        ]
        roster_idx = len(ledger.get("published_stories", [])) % len(cast_rosters)
        selected_roster = cast_rosters[roster_idx]
        sequel_directive = f"ابتكر فيلماً أو مسلسلاً قصيراً جديداً كلياً بفكرة جديدة وعنوان جديد واستخدم هذا الطاقم الحصري من الأسماء: ({selected_roster}). ممنوع تكرار أسماء الأفلام السابقة."
        try:
            st_path = Path(__file__).resolve().parent / "state" / "director_state.json"
            if st_path.exists():
                st_data = json.loads(st_path.read_text(encoding="utf-8"))
                hit_q = st_data.get("hit_sequel_queue", {}).get(c_slug)
                if hit_q and ledger.get("published_stories"):
                    last_ch_stories = [s for s in ledger["published_stories"] if s.get("channel_slug") == c_slug]
                    if last_ch_stories:
                        hit_title = last_ch_stories[-1].get("title", "")
                        sequel_directive = f"🔥 الجمهور تفاعل بقوة وطلب تكملة الفيلم/المسلسل السابق ({hit_title})! اكتب الآن (الجزء الثاني / الموسم الثاني) المكمل مباشرة لأحداث ({hit_title}) بنفس أبطاله وشخصياته مع تصعيد درامي أكبر!"
        except Exception:
            pass

        channel_specific_rules = f"""
قواعد إخراجية خاصة وإلزامية لقناة «بَـيـن الـعَـوالِـم / Between Worlds» (Multi-Movie & Hit-Series Live-Action Studio):
- نظام الأفلام والمسلسلات المتعددة: القناة تنتج أفلاماً ومسلسلات قصيرة متعددة، كل فيلم أو مسلسل جديد له فكرة مختلفة وعنوان مختلف وأسماء وشخصيات مختلفة تماماً، وإذا أعجب فيلم أو مسلسل الجمهور بقوة يُنتج منه الجزء الثاني أو الموسم الثاني.
- التوجيه الحالي لهذه الحلقة: {sequel_directive}
- حظر صارم لتقليد أسماء القنوات المرجعية: يُمنع منعاً باتاً استخدام أسماء مثل (وعد برياس، برياس، محسن، ماجد، نيمور، محيي، شمهور).
- الترابط الدرامي الكامل (Scene Linking): جميع المشاهد العشرة تدور في مكان واحد متصل مع ثبات ملابس وملامح الأبطال في كل لقطة.
- الربط السردي والحواري: الراوي البطل بضمير المتكلم يربط الحدث بجملة سريعة ثم يدخل الأبطال فوراً في حوار مصري عامي عصري تفاعلي سريع وجهاً لوجه.
- التفاعل البصري وحركة الشفاه الإلزامية: كل كادر يجب أن يجمع شخصيتين أو ثلاث معاً في نفس الكادر (Two-Shot / Three-Shot / Over-The-Shoulder) وهم يتبادلون النظرات وحركة اليدين وحركة الشفاه والفم الواضحة أثناء الكلام (speaking passionately in Arabic with clear open-and-close mouth and lip movements, expressive hand gestures, turning head toward companion).
"""
    elif c_slug == "ch7_aldalil_alakhir" or c_id == "ch7_aldalil_alakhir" or "الدليل الأخير" in c_name:
        channel_specific_rules = """
قواعد إخراجية خاصة وإلزامية لقناة «الـدَّلِـيـل الأَخِـيـر» (Dark Realistic Investigative Documentary - للشورتس والفيديوهات الطويلة):
- اسكريبت وأسلوب سرد وثائقي تحقيقي مشوق يناسب اسم «الدليل الأخير» (ألغاز تاريخية، جرائم معقدة، تحقيقات FBI، وسرقات ضخمة)، مع هوك قوي وصادم في أول 3 ثوانٍ (إذا كان شورتس) أو فصول تحقيقية واضحة ومشوقة (إذا كان فيديو طويل).
- المشاهد واللقطات بأسلوب وثائقي سينمائي داكن وواقعي: (ملفات FBI سرية، أدلة جنائية، خرائط ومخططات، خزائن وأرشيف، إضاءة خافتة Chiaroscuro، وواقعية تحقيقية 100%).
- يُمنع تماماً أي أسلوب كرتوني أو أنمي أو رسومات طفولية.
"""
    elif c_slug == "ch6_daftar_rawi" or c_id == "ch6_daftar_rawi" or "دفتر راوي" in c_name:
        channel_specific_rules = """
قواعد إخراجية خاصة وإلزامية لقناة «دَفـتَـر رَاوي» (Single-Narrator Dynamic Emotional Arc):
- السرد بالكامل بصوت راوٍ واحد ثابت الهوية الصوتية 100% طوال الفيديو (بدون تغيير الصوت نفسه)، مع ارتفاع وتغير نبرة الصوت والانفعال الدرامي طبيعياً حسب الموقف والحدث.
"""

    # الخطوة (0): تشغيل مجلس التحكيم والتحليل العميق للعناوين والصور المصغرة أولاً قبل كتابة الفيديو (Packaging-First Council V18.0)
    is_long_format = str(video_format).lower().startswith("long")
    packaging_bundle: Optional[Dict[str, Any]] = None
    packaging_mandate_str = ""
    try:
        from packaging_council import run_pre_production_packaging_council
        is_ser_drama = c_slug in ("ch2_bayn_alawalim", "ch9_between_worlds_en") or "بين العوالم" in c_name
        packaging_bundle = run_pre_production_packaging_council(
            channel_info=channel_info,
            topic_seed=assigned_unique_topic,
            is_serialized_drama=is_ser_drama,
        )
        if packaging_bundle:
            w_title = packaging_bundle.get("winner_title", "")
            w_3w = packaging_bundle.get("winner_thumb_3words", "")
            f30_mandate = packaging_bundle.get("first_30s_payoff_mandate", "")
            h_0_5 = packaging_bundle.get("hook_0_to_5s_sentence", "")
            p_5_18 = packaging_bundle.get("payoff_5_to_18s_summary", "")
            r_18_30 = packaging_bundle.get("rehook_18_to_30s_twist", "")
            if is_long_format:
                # قاعدة أول 30 ثانية مخصصة للفيديوهات الطويلة (16:9) فقط!
                if lang == "ar":
                    packaging_mandate_str = f"""
🎯 توجيه الإخراج السردي لأول 30 ثانية (مخصص للفيديوهات الطويلة فقط — بأسلوب الحكواتي المصري المشوق مباشرة في صلب الحدث):
- العنوان المعتمد: «{w_title}»
- ممنوع منعاً باتاً قول عبارات مثل (شوفوا الصورة، على الشاشة، في هذا الفيديو، أهلاً بكم). ادخل فوراً في اللحظة الحاسمة للقصة من أول ثانية!
- المشهد 1 (0-5ث): ابدأ مباشرة بلحظة الاكتشاف أو الحدث الصادم بالعامية المصرية الأصيلة الذي يؤكد العنوان والصورة المصغرة: «{h_0_5}».
- المشهد 2 و3 (5-18ث): إشباع الفضول الأولي وشرح تفاصيل الإعجاز أو اللغز: «{p_5_18}».
- المشهد 4 و5 (18-30ث): القنبلة التشويقية الثانية التي تفتح الفصل الأعمق وتمنع المشاهد من الخروج: «{r_18_30}».
- المشاهد 6 إلى 11: تعميق التحقيق/الدراما عبر فصول متصاعدة بالأدلة والتفاصيل.
- المشهد 12 (النهاية): كشف السر الأخير + دعوة المشاهد لمشاهدة القصة التالية الظاهرة على شاشة النهاية (End Screen).
"""
                else:
                    packaging_mandate_str = f"""
🎯 FIRST-30-SECOND LONG-FORM STORYTELLING MANDATE (FOR LONG-FORM VIDEOS ONLY):
- Approved Winner Title: "{w_title}"
- NEVER say meta-phrases like "Look at the image on screen" or "In this video". Start directly inside the gripping event in second 0!
- Scene 1 (0-5s): Open immediately with the shocking discovery or moment ("{h_0_5 or f30_mandate}").
- Scenes 2-3 (5-18s): Deliver the thrilling initial payoff ("{p_5_18}").
- Scenes 4-5 (18-30s): Drop the deeper twist that locks the viewer into the full investigation ("{r_18_30}").
- Scenes 6-11: Deep multi-chapter progression with concrete evidence and escalating stakes.
- Scene 12 (Finale): Final twist + invite viewer to click the next mystery on the End Screen.
"""
            else:
                # في الشورتس (9:16): نبني الـ 14 مشهداً بالكامل على العنوان والصورة المصغرة الفائزة من مجلس التحكيم!
                w_vp = packaging_bundle.get("first_scene_visual_prompt_en", "")
                if lang == "ar":
                    packaging_mandate_str = f"""
🎯 توجيه بناء الفيديو بالكامل على العنوان والصورة المصغرة الفائزة (Packaging-First 14-Scene Blueprint):
- العنوان الفائز من مجلس التحكيم: «{w_title}»
- نص الصورة المصغرة الفائز: «{w_3w}»
- كادر الصورة المصغرة الفائز: `{w_vp}`
- المشهد 1 (أول 3 ثوانٍ): يجب أن يجسد نفس كادر الصورة المصغرة حرفياً أمام المشاهد ويبدأ بالجملة النارية: «{h_0_5}».
- المشاهد 2 إلى 5: كشف وتفسير الشيء الصادم الذي رآه المشاهد في الصورة المصغرة والعنوان («{p_5_18}»).
- المشاهد 6 إلى 13: تصعيد درامي وتحقيقي متلاحق ({r_18_30}) حيث كل مشهد يكشف تفصيلة جديدة ولقطة بصرية متصلة.
- المشهد 14: القفلة الصادمة وسؤال التفاعل في التعليقات.
"""
                else:
                    packaging_mandate_str = f"""
🎯 PACKAGING-FIRST 14-SCENE BLUEPRINT (BUILD THE ENTIRE SHORT AROUND THE WINNING TITLE & THUMBNAIL):
- Approved Winner Title: "{w_title}"
- Winning Thumbnail Hook: "{w_3w}"
- Winning Thumbnail Visual Scene: "{w_vp}"
- Scene 1 (0-3s): Must visually enact the exact Winning Thumbnail scene and open with: "{h_0_5}".
- Scenes 2-5: Deliver the immediate payoff promised by the Thumbnail and Title ("{p_5_18}").
- Scenes 6-13: Rapid-fire connected movie escalation ("{r_18_30}").
- Scene 14: Shocking final twist + open question for comments.
"""
    except Exception as e:
        print(f"   [PackagingCouncil] Warning: {e}")

    # 🔴 بند 3 من ملاحظات صاحب المشروع (14-12-2026): ممنوع «بطل» ولا ملامح —
    # الراوي واحد لكل القنوات (حتى بين العوالم): المشاهد للموقف مش لشخص.
    is_multi_actor = False
    actor_mode_rule_ar = (
        "2. تعدد الشخصيات الحوارية (خاص بقناة بين العوالم): حوار درامي حي بالعامية المصرية يضم الراوي والأبطال (hero, female_lead, elder)."
        if is_multi_actor
        else "2. سرد حكواتي/وثائقي سينمائي متصل بصوت راوٍ واحد فقط (voice_role='narrator' في جميع المشاهد) بالعامية المصرية الأصيلة المشوقة والرصينة بدون أي كلمة فصحى وبدون اختلاق حوارات جانبية."
    )
    actor_mode_rule_en = (
        "2. Multi-character dramatic dialogue (narrator, hero, female_lead) with rising tension."
        if is_multi_actor
        else "2. Single-narrator gripping documentary/storytelling narration (voice_role='narrator' across all scenes) with zero filler."
    )

    num_target_scenes = 14
    try:
        pair1_extended_short = int(channel_info.get("pair_id") or 0) == 1 and not is_long_format
    except (TypeError, ValueError):
        pair1_extended_short = False
    if pair1_extended_short:
        words_per_scene_ar = "من 11 إلى 18 كلمة ذات معنى في كل واحد من 14 مشهداً؛ المدة تتبع اكتمال الحبكة ولا تُحشر في حد زمني ثابت"
        duration_rule_ar = (
            "2. طول الشورت مرن حسب القصة: اكتب 154-252 كلمة موزعة على 14 مشهداً مترابطاً، "
            "من غير حشو، ولا تقصير/تسريع لبلوغ مدة منصة. يجب أن تكون الحكاية مستقلة ومكتملة: "
            "هوك، هدف/لغز، عقبة، تصعيد، كشف، ثم نهاية واضحة وسؤال خفيف."
        )
        duration_rule_en = (
            "2. Pair 1 Short length is story-led: write 154-252 meaningful words across 14 connected scenes. "
            "No filler, truncation, or speed-up to fit a platform cap. Deliver a standalone complete story "
            "with hook, goal/mystery, obstacle, escalation, reveal, and clear ending."
        )
        english_scene_length = "11-18 meaningful words per scene"
    else:
        words_per_scene_ar = "من **8 إلى 9 كلمات** بالعامية المصرية الأصيلة المشوقة وبسرعة نطق طبيعية 100% (بحيث يتكون الشورت من 14 مشهداً بصرياً مستقلاً ومتصلاً مدة كل مشهد 3.6-4.2 ثانية وإجمالي الحلقة 118-134 كلمة = 50-60 ثانية)"
        duration_rule_ar = (
            "2. ⏱️ ميزانية الطول (حرجة): إجمالي كلام الحلقة كلها من 118 إلى 134 كلمة بالظبط "
            "(14 مشهد × 8-9 كلمات). أقل من 118 = الحلقة قصيرة، وأكتر من 134 = الحلقة طويلة ومرفوضة. "
            "أي نص أطول من 134 كلمة يُرفض ويُعاد توليده."
        )
        duration_rule_en = ""
        english_scene_length = "6-8 words per scene"
    end_screen_rule_ar = "3. ممنوع منعاً باتاً ذكر شاشة النهاية كمشهد داخل الحوار أو قول عبارات ميتا مثل 'شوفوا الصورة اللي على الشاشة'، وممنوع طرح سؤال الخاتمة (تفتكروا...) قبل المشهد الأخير."

    learning_hint = _build_clean_constitutional_learning_hint(channel_info)

    # 🎥 توجيه الأسلوب البصري لصاحب المشروع (14-12-2026): مفيش بطل/ملامح — مشاهد أشياء ومواقف مبهرة
    try:
        from visual_directive import visual_directive as _vd
        _visual_rule_ar = _vd(channel_info, "ar")
        _visual_rule_en = _vd(channel_info, "en")
    except Exception as _vd_e:
        print(f"   [!] visual_directive notice: {_vd_e}")
        _visual_rule_ar = ""
        _visual_rule_en = ""

    # نوع المحتوى: وثائقي حقيقي أم خيال — بيتحدد لكل قناة على حدة
    from inspiration_policy import mode_rules_for as _mode_rules
    mode_rules_ar = _mode_rules(channel_info, lang=lang)

    # ملاحظات محاولة فاشلة سابقة — بنرجّعها للموديل عشان يصلّح نفسه
    feedback_block = ""
    if gate_feedback:
        feedback_block = (
            "\n❌ محاولة سابقة اترفضت بسبب:\n"
            + "\n".join(f"   - {x}" for x in gate_feedback)
            + "\nلازم تصلّح النقاط دي بالظبط في النسخة الجديدة، وإلا هترفض تاني.\n"
        )

    # شرائح التنويع بتوصل لبرومبت الكتابة نفسه (شكل القصة/الحقبة/المكان)
    try:
        _vf, _ve, _vg = _pick_variety_slots(channel_info, _load_story_ledger())
    except Exception:
        _vf, _ve, _vg = "", "", ""
    variety_directive_ar = (
        f"\n⚖️ قيود تنويع إلزامية لهذه الحلقة (عشان الجمهور ميفرقش بين الحلقات):\n"
        f"- شكل القصة: {_vf}\n- الحقبة الزمنية: {_ve}\n- المنطقة الجغرافية: {_vg}\n"
        f"احترم التلاتة دول في القصة والعنوان والأماكن."
    ) if _vf else ""
    variety_directive_en = (
        f"\nVARIETY LOCK (avoid sameness): story form = {_vf}; era = {_ve}; geography = {_vg}."
    ) if _vf else ""

    if lang == "ar":
        system_prompt = f"""أنت مخرج ومؤلف سينمائي مصري عبقري متخصص في كتابة القصص والوثائقيات الفيروسية التي تحبس الأنفاس لقناة '{c_name}'.
{_visual_rule_ar}
التخصص والموضوع: {c_theme}
الهوية والأسلوب: {c_style}
{channel_specific_rules}
{inspiration_guidance(channel_info)}
{packaging_mandate_str}{learning_hint}
{style_brief_for_channel(channel_info)}
{feedback_block}الموضوع الحصري المطلوب كتابته في هذه الحلقة (جديد كلياً): {assigned_unique_topic}{variety_directive_ar}
ممنوع نهائياً تكرار أو الاقتراب من أي من هذه القصص التي تم نشرها سابقاً في الشبكة: [{forbidden_str}]

🔥 دستور قوه الحبكة وترابط المشاهد كفيلم سينمائي متصل (Master Screenplay & Movie Continuity Standard V28.0):
0. 🔴🔴 أهم قاعدة — نوع المحتوى (اقراها الأول):
{mode_rules_ar}

1. قاعدة أول 3 ثوانٍ النارية (Zero-Boredom Cold Open — In Media Res):
   - ممنوع منعاً باتاً البداية البطيئة أو التمهيد التقليدي (مثل: 'في سنة كذا وصل المحقق...' أو 'في يوم من الأيام...').
   - المشهد رقم 1 (أول 3 ثوانٍ) لازم يبدأ في قلب الصدمة والذروة فوراً بجملة خاطفة (8-11 كلمة) تكشف الدليل المستحيل أو المفاجأة مباشرة (مثال: 'البالطو القديم ده لما فتحوا بطانته لقوا جواه دبلة دهب واعتراف خطير!' أو 'الساعة دي وقفت عند ٣:١٤ الفجر وهي اللي كشفت القاتل الحقيقي!').
   - المشهد 2 و3 (من الثانية 4 إلى 12): اكشف فوراً التناقض المستحيل اللي يخلي عقل المشاهد مستحيل يسيب الفيديو!
   - نهاية كل مشهد لازم تفتح فضول المشهد اللي بعده كحلقة متصلة (Open Loop) تخلي المشاهد مشدود لآخر ثانية.
   - **ممنوع طلب لايك/اشتراك/تعليق في أي مشهد من 1 إلى 13.** الطلب مرة واحدة بس في المشهد 14 (النهاية) وبأسلوب طبيعي مدمج، لأن الطلب المتكرر بيقطع القصة وبيقلل الاحتراف.
{duration_rule_ar}
2ب. العامية المصرية الصافية 100%: كل جملة في الـ {num_target_scenes} مشهداً يجب أن تكون {words_per_scene_ar}، ويُحظر تماماً الفصحى (الذي، التي، الذين، لماذا، كيف، ماذا، هذا، هذه، هؤلاء، عندما، حينما، لم يكن، لا يوجد، الآن، داخل، ذات).
{end_screen_rule_ar}
4. ⛔ أخطر قاعدة — الفرق بين «قصة» و«فهرس أحداث» (اقراها كويس):
   النسخ القديمة كانت بتطلع **ملخص أحداث مش قصة**: «راجل وقف قدام الحصن / راقب الكاميرات / دخل / خد الألماس / خرج».
   ده فهرس، والمتفرج بيسمع تعليق بيوصف حاجة، مش بيعيش حكاية. **ده مرفوض تماماً.**

   ✅ القصة الكاملة لازم يكون فيها الأركان الأربعة:
   - **بداية (مشهد 1-3):** بطل محدد بالاسم والملامح في موقف محدد. المتفرج يفهم في 10 ثواني: مين البطل، عايز إيه، وإيه اللي بيمنعه.
   - **وسط (مشهد 4-9):** الخطة بتتحرك خطوة خطوة، وبعدها **حاجة تتعقد** — مش كل حاجة تمشي زي ما هي عايزة. لازم لحظة "الغلطة" أو العقبة أو الخطر.
   - **ذروة (مشهد 10-12):** لحظة القرار/المواجهة/الكشف. أعلى نقطة توتر.
   - **نهاية (مشهد 13-14):** النتيجة الحقيقية + السؤال اللي يفضل في دماغ المتفرج.
   وقاعدة إلزامية: **لو شلت أي مشهد من الـ14، القصة تبقى ناقصة.** لو مشهد ينفع يتمسح من غير ما القصة تضر → ده مشهد ملخص ومرفوض.
   - ممنوع التلخيص: «بعدين حصل كذا» — لأ، احكي المشهد نفسه كإنك واقف فيه.

5. 🎥 الإخراج البصري — الحدث مش وش البطل (أهم تعديل):
   المشكلة الكبرى في النسخ القديمة: **كل مشهد كان وش البطل في كادر قريب**. المتفرج مش عايز يشوف راجل 14 مرة، عايز يشوف الحكاية بتحصل قصاده.
   - **تنويع إجباري في حجم اللقطة**: wide establishing / medium action / close on OBJECT / hands detail / over-the-shoulder / POV / low angle / drone / macro insert.
   - **ممنوع أكتر من مشهدين فيهم وش البطل قريب** في الـ{num_target_scenes} كلهم.
   - كل مشهد لازم يورّي **الحدث نفسه** مش اللي بيحكي عنه:
     لو الحكاية «فتحوا الخزنة» → اللقطة **عن الخزنة والتروس وهي بتتحرك**، مش وش الراجل وهو ماسك حاجة.
     لو الحكاية «المية كانت بتغرق النفق» → اللقطة **عن المية جوه النفق**.
     لو الحكاية «الكاميرا صورت الرقم» → اللقطة **عن شاشة الكاميرا**.
   - حط في الكادر التفاصيل اللي بتثبت الحكاية: الأجهزة، الأدوات، الشاشات، اللوحات، الخرايط، الملفات، البيئة الحقيقية للمكان.
   - البيئة والمكان يتغيروا مع تغيّر الحدث (بره، جوه، نفق، غرفة تحكم) — مش نفس اللوكيشن لكل حاجة.
   - ممنوع أي نصوص أو حروف أو أرقام في الصورة (no text, no letters, no numbers).
   - حدد في `movie_visual_bible` وصفاً ثابتاً بالإنجليزية للبطل (`protagonist_anchor_en`) ولبيئة الفيلم (`world_setting_anchor_en`) حتى يبقى البطل ثابت الملامح **لو** ظهر.
{actor_mode_rule_ar}
5. تحديد مؤثر فولي صوتي حرفي مختلف لكل لقطة بدون تكرار: (door_padlock, footsteps_stone, page_turn, clock_ticking, electric_spark, stone_slide, police_siren, mechanical_gears, thunder_crack, portal_slam, glass_shatter, heartbeat_pounding, rock_collapse, wind_storm).

أنتج النتيجة كـ JSON صارم فقط يحتوي على `movie_visual_bible` و{num_target_scenes} مشهداً متصلاً (shot_number 1 إلى {num_target_scenes}) دون أي نص إضافي:
{{
  "hook_title": "عنوان بالعامية المصرية صادم ومكتمل المعنى (50-60 حرفاً)",
  "hook_badge": "{c_name}",
  "pinned_comment": "سؤال جدلي ذكي بالعامية المصرية للمشاهدين يُثبت في أول التعليقات",
  "cliffhanger_hook": "جملة قفلة صادمة بالعامية المصرية تدعو للاشتراك والمتابعة",
  "movie_visual_bible": {{
    "protagonist_anchor_en": "38-year-old Egyptian protagonist with expressive realistic facial features",
    "world_setting_anchor_en": "modern 8K Sony VENICE 2 live-action cinema set with neutral 5600K white balance and vibrant true-to-life colors"
  }},
  "story_core": {{
    "protagonist": "اسم البطل + عمره + شكل واحد ثابت له",
    "want": "عايز إيه بالظبط",
    "obstacle": "إيه اللي واقف في طريقه",
    "turn": "اللحظة اللي الحكاية اتقلبت فيها",
    "ending": "الحكاية انتهت بإيه"
  }},
  "scenes": [
    {{"shot_number": 1, "beat": "opening", "shot_type": "wide_establishing", "camera": "drone_wide_or_dolly_in", "subject": "المكان/الحدث اللي بيفتح الحكاية (مش وش البطل)", "character_name": "الراوي", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "wind_storm", "visual_prompt": "English: wide establishing shot of [the real location and what is happening there], [specific physical details], [camera move], cinematic 35mm lighting, no faces, no text"}},
    {{"shot_number": 2, "beat": "setup", "shot_type": "medium_action", "camera": "tracking_follow", "subject": "البطل بيعمل الحاجة الأولى", "character_name": "الراوي", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "footsteps_stone", "visual_prompt": "English: tracking shot of the protagonist [doing the specific action from the dialogue], environment [location], motion, no text"}},
    {{"shot_number": 3, "beat": "setup", "shot_type": "close_on_object", "camera": "slow_push_in", "subject": "شيء مادي مهم للحكاية (جهاز/خريطة/وثيقة/باب)", "character_name": "الراوي", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "page_turn", "visual_prompt": "English: close shot of [the specific object/tool from the dialogue] with [texture details], hands only if needed, no faces, no text"}},
    {{"shot_number": 4, "beat": "plan", "shot_type": "low_angle_action", "camera": "handheld_low_angle", "subject": "خطوة من الخطة بتتنفذ", "character_name": "الراوي", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "electric_spark", "visual_prompt": "English: low-angle shot of [the plan step actually happening], [equipment/setting], dynamic motion, no text"}},
    {{"shot_number": 5, "beat": "plan", "shot_type": "macro_detail", "camera": "macro", "subject": "تفصيلة صغيرة بتقلب الموازين", "character_name": "الراوي", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "mechanical_gears", "visual_prompt": "English: extreme macro shot of [small decisive detail], shallow depth of field, no text"}},
    {{"shot_number": 6, "beat": "plan", "shot_type": "pov_shot", "camera": "pov", "subject": "اللي البطل شايفه بعينه", "character_name": "الراوي", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "stone_slide", "visual_prompt": "English: POV shot of what the protagonist sees — [the view/scene], no faces, no text"}},
    {{"shot_number": 7, "beat": "complication", "shot_type": "over_the_shoulder", "camera": "ots_tracking", "subject": "أول عقبة بتظهر", "character_name": "الراوي", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "clock_ticking", "visual_prompt": "English: over-the-shoulder shot of [the obstacle appearing], [environment details], rising tension, no text"}},
    {{"shot_number": 8, "beat": "complication", "shot_type": "hands_detail", "camera": "close_hands", "subject": "إيد بتعمل حاجة حرجة", "character_name": "الراوي", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "door_padlock", "visual_prompt": "English: tight shot of hands [performing the critical action], [object details], tension, no faces, no text"}},
    {{"shot_number": 9, "beat": "escalation", "shot_type": "wide_action", "camera": "crane_or_drone", "subject": "الخطر بيكبر", "character_name": "الراوي", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "rock_collapse", "visual_prompt": "English: wide dramatic shot of [the danger escalating across the location], scale and motion, no text"}},
    {{"shot_number": 10, "beat": "climax", "shot_type": "moment_of_truth", "camera": "fast_push_in", "subject": "لحظة الحقيقة/الكشف", "character_name": "الراوي", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "glass_shatter", "visual_prompt": "English: dramatic shot of the decisive moment — [the reveal happening physically in frame], no text"}},
    {{"shot_number": 11, "beat": "climax", "shot_type": "aftermath_action", "camera": "slow_dolly", "subject": "نتيجة الذروة", "character_name": "الراوي", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "police_siren", "visual_prompt": "English: aftermath shot of [the consequence in the physical world], moody lighting, no text"}},
    {{"shot_number": 12, "beat": "resolution", "shot_type": "evidence_insert", "camera": "insert_macro", "subject": "الدليل المادي اللي فضل", "character_name": "الراوي", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "page_turn", "visual_prompt": "English: insert shot of [the surviving physical evidence/object], forensic realism, no text"}},
    {{"shot_number": {num_target_scenes - 1}, "beat": "ending", "shot_type": "wide_epilogue", "camera": "wide_static_or_slow_pan", "subject": "المكان بعد ما كل حاجة خلصت", "character_name": "الراوي", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "heartbeat_pounding", "visual_prompt": "English: wide epilogue shot of [the place now, after everything], quiet and haunting, no text"}},
    {{"shot_number": 14, "beat": "question", "shot_type": "symbolic_final", "camera": "slow_pull_out", "subject": "الرمز اللي يخلي المتفرج يفكر", "character_name": "الراوي", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "portal_slam", "visual_prompt": "English: final symbolic shot of [the lingering object/place that carries the question], cinematic pull-out, no text"}}
  ]
}}"""
    else:
        system_prompt = f"""You are an elite theatrical mystery director and master screenwriter for '{c_name}'.
{_visual_rule_en}
Niche & Theme: {c_theme}
Tone & Style: {c_style}
{inspiration_guidance(channel_info)}
{packaging_mandate_str}
{feedback_block}Exclusive Topic to Write Today: {assigned_unique_topic}{variety_directive_en}

Master Screenplay & Connected Movie Directives (Strictly {num_target_scenes} Connected Movie Scenes, {english_scene_length}):
{duration_rule_en}
1. Gripping True-to-Life Storytelling: Build the script on concrete facts, specific names, dates, a baffling physical clue, a false lead, and a jaw-dropping reveal. Zero generic filler.
2. Connected Movie Continuity (`movie_visual_bible`): Define a consistent `protagonist_anchor_en` and `world_setting_anchor_en`. Every scene's `visual_prompt` must show the SAME protagonist in the SAME world physically enacting what is narrated in that sentence like a continuous 35mm live-action movie.
{actor_mode_rule_en}
4. Distinct Foley SFX per scene (door_padlock, footsteps_stone, page_turn, clock_ticking, electric_spark, stone_slide, police_siren, mechanical_gears, thunder_crack, portal_slam, glass_shatter, heartbeat_pounding).

Output strict JSON only with `movie_visual_bible` and {num_target_scenes} scenes:
{{
  "hook_title": "Complete Uncut Viral Title (50-60 chars)",
  "hook_badge": "{c_name}",
  "pinned_comment": "Provocative two-sided debate question for viewers in the comments",
  "cliffhanger_hook": "Shocking final hook & subscribe reminder",
  "movie_visual_bible": {{
    "protagonist_anchor_en": "lead investigator in a dark charcoal coat with realistic expressive features",
    "world_setting_anchor_en": "modern 8K Sony VENICE 2 live-action cinema set with neutral 5600K white balance and vibrant true-to-life colors"
  }},
  "scenes": [
    {{"shot_number": 1, "shot_type": "establishing_wide", "character_name": "Narrator", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "door_padlock", "visual_prompt": "Continuous 35mm movie wide shot of..."}},
    {{"shot_number": 2, "shot_type": "medium_tracking", "character_name": "Narrator", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "footsteps_stone", "visual_prompt": "Continuous 35mm movie tracking shot of..."}},
    {{"shot_number": 3, "shot_type": "closeup_action", "character_name": "Narrator", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "page_turn", "visual_prompt": "Continuous 35mm movie close-up shot of..."}},
    {{"shot_number": 4, "shot_type": "over_the_shoulder", "character_name": "Narrator", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "clock_ticking", "visual_prompt": "Continuous 35mm movie over-the-shoulder shot of..."}},
    {{"shot_number": 5, "shot_type": "low_angle_discovery", "character_name": "Narrator", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "mechanical_gears", "visual_prompt": "Continuous 35mm movie low-angle shot of..."}},
    {{"shot_number": 6, "shot_type": "wide_revelation", "character_name": "Narrator", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "electric_spark", "visual_prompt": "Continuous 35mm movie wide shot of..."}},
    {{"shot_number": 7, "shot_type": "closeup_evidence", "character_name": "Narrator", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "stone_slide", "visual_prompt": "Continuous 35mm movie 85mm close-up shot of..."}},
    {{"shot_number": 8, "shot_type": "action_climax", "character_name": "Narrator", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "thunder_crack", "visual_prompt": "Continuous 35mm movie intense action shot of..."}},
    {{"shot_number": 9, "shot_type": "moody_aftermath", "character_name": "Narrator", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "portal_slam", "visual_prompt": "Continuous 35mm movie shot of..."}},
    {{"shot_number": 10, "shot_type": "closeup_final_relic", "character_name": "Narrator", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "heartbeat_pounding", "visual_prompt": "Continuous 35mm movie final shot of..."}}
  ]
}}"""

    for llm_fn in (_try_gemini, _try_groq, _try_xkiro, _try_bigmodel, _try_huggingface):
        res = llm_fn(system_prompt)
        if res:
            base_final = _finalize_story(res, channel_info, topic_key, assigned_unique_topic, packaging_bundle, video_format="short")
            if is_long_format:
                return expand_story_to_long_documentary(base_final, channel_info)
            return base_final

    # 5. Resilient Dynamic Fallback (Never Fails)
    print("   [StoryBrain] Activating dynamic narrative fallback engine")
    if lang == "ar":
        return {
            "hook_title": f"سراديب محرمة تكشفها {c_name}",
            "hook_badge": "⚠️ تحقيق سري",
            "pinned_comment": "لو كنت مكان يوسف ولقيت الباب الصخري ده.. كنت هتدخل السرداب ولا هتهرب فوراً؟ مستني رأيكم تحت 👇",
            "cliffhanger_hook": "وفي اللحظة دي.. انقفل الباب تماماً! تابعوا الجزء الثاني لمعرفة المصير!",
            "scenes": [
                {
                    "shot_number": 1,
                    "shot_type": "establishing_wide",
                    "character_name": "الراوي",
                    "voice_role": "narrator",
                    "dialogue": f"في ليلة شديدة الرياح بالقرب من مقبرة قديمة تخص {c_name}.. وقف يوسف ومريم قدام مدخل سرداب مهجور بقاله آلاف السنين!",
                    "foley_sfx": "wind_howl",
                    "visual_prompt": "Cinematic wide establishing shot of an ancient sandstone tomb entrance at midnight, swirling desert sandstorm, flickering volumetric amber torches, 35mm film grain, 8k"
                },
                {
                    "shot_number": 2,
                    "shot_type": "medium_dialogue",
                    "character_name": "يوسف",
                    "voice_role": "hero",
                    "dialogue": "يا مريم الرياح دي مش طبيعية، والنقش اللي على الحجر بيحذر من لمس البوابة.. خلينا نرجع فوراً!",
                    "foley_sfx": "heartbeat_ramp",
                    "visual_prompt": "Cinematic medium two-shot of a young anxious Egyptian explorer holding a torch, glancing nervously at an ancient inscribed stone doorway, photorealistic 8k"
                },
                {
                    "shot_number": 3,
                    "shot_type": "pov_discovery",
                    "character_name": "مريم",
                    "voice_role": "female_lead",
                    "dialogue": "بص ورا الحجر ده يا يوسف.. النقوش الهيروغليفية بدأت تتوهج بلون أزرق غريب والحجر بيتحرك لوحده!",
                    "foley_sfx": "stone_friction",
                    "visual_prompt": "Over-the-shoulder POV shot looking closely at glowing ancient hieroglyphic stone cracks sliding open, dust crumbling down, cinematic volumetric lighting"
                },
                {
                    "shot_number": 4,
                    "shot_type": "extreme_close_up",
                    "character_name": "الكاهن الأثري",
                    "voice_role": "entity",
                    "dialogue": "من تجرأ على إيقاظ حارس السرداب؟ لن يخرج أحد من هنا على قيد الحياة!",
                    "foley_sfx": "braam_hit",
                    "visual_prompt": "Cinematic extreme close-up of a dark ancient shadowy entity with piercing glowing cyan eyes stepping from darkness, dramatic rim lighting, 8k"
                },
                {
                    "shot_number": 5,
                    "shot_type": "climax_cliffhanger",
                    "character_name": "الراوي",
                    "voice_role": "narrator",
                    "dialogue": "وهنا وبضغطة واحدة، انقفل الباب الصخري ورانا تماماً! تابعوا الجزء الثاني لمعرفة ما حدث!",
                    "foley_sfx": "sub_bass_drop",
                    "visual_prompt": "Cinematic dramatic slam of a massive stone vault door sealing shut in darkness, dust explosion shockwave, high-contrast shadows, 8k"
                }
            ]
        }
    else:
        return {
            "hook_title": f"Forbidden Vault of {c_name}",
            "hook_badge": "⚠️ TOP SECRET",
            "pinned_comment": "If you stood before this locked vault in the dark, would you turn the key or run? Comment below 👇",
            "cliffhanger_hook": "And then the iron door sealed shut behind them! Follow for Part 2!",
            "scenes": [
                {
                    "shot_number": 1,
                    "shot_type": "establishing_wide",
                    "character_name": "Narrator",
                    "voice_role": "narrator",
                    "dialogue": f"Deep inside the perimeter linked to {c_name}, investigators breached a sealed subterranean chamber lost for centuries.",
                    "foley_sfx": "wind_howl",
                    "visual_prompt": "Cinematic wide shot of a frozen military bunker entrance during a blizzarding arctic twilight, cinematic lighting, 35mm lens, 8k"
                },
                {
                    "shot_number": 2,
                    "shot_type": "medium_dialogue",
                    "character_name": "Investigator",
                    "voice_role": "hero",
                    "dialogue": "The frequency emitter is spiking off the charts. We should not be opening this chamber!",
                    "foley_sfx": "heartbeat_ramp",
                    "visual_prompt": "Cinematic medium shot of two researchers with flashlights staring at an anomalous glowing steel bulkhead, volumetric atmospheric fog"
                },
                {
                    "shot_number": 3,
                    "shot_type": "pov_discovery",
                    "character_name": "Scientist",
                    "voice_role": "female_lead",
                    "dialogue": "Look at the seal... the locking gears are rotating by themselves from the inside!",
                    "foley_sfx": "stone_friction",
                    "visual_prompt": "Over the shoulder shot inspecting heavy mechanical vault locking pins sliding open in darkness, sparks and steam"
                },
                {
                    "shot_number": 4,
                    "shot_type": "extreme_close_up",
                    "character_name": "The Anomaly",
                    "voice_role": "entity",
                    "dialogue": "You have broken the cycle. The quarantine has ended.",
                    "foley_sfx": "braam_hit",
                    "visual_prompt": "Cinematic extreme close-up of a glowing biomechanical monolith awakening in deep darkness, pulsing blue plasma rays, 8k"
                },
                {
                    "shot_number": 5,
                    "shot_type": "climax_cliffhanger",
                    "character_name": "Narrator",
                    "voice_role": "narrator",
                    "dialogue": "Within seconds, the blast doors locked permanently. Watch Part 2 to see what happens next!",
                    "foley_sfx": "sub_bass_drop",
                    "visual_prompt": "Dramatic heavy vault door slamming shut, emergency red strobe light, smoke billows, 35mm film still"
                }
            ]
        }
