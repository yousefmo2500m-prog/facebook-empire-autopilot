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


import hashlib
import datetime as _dt

LEDGER_FILE = Path(__file__).resolve().parent / "state" / "published_stories_ledger.json"

# بنك المواضيع الفريدة المشوقة لكل قناة (يضمن عدم تكرار أي فكرة أو قصة نهائياً)
CHANNEL_UNIQUE_TOPIC_QUEUES = {
    "ch1_serdab_alasateer": [
        ("babylon_hanging_gardens_secret_tunnel", "النفق السري المفقود تحت حدائق بابل المعلقة ولوح نبوخذنصر الملعون"),
        ("solomon_brass_vessels_sea_of_darkness", "الأوعية النحاسية المختومة في بحر الظلمات ومخطوطة طليطلة السرية"),
        ("enoch_watchers_underground_city_cappadocia", "مدينة ديرينكويو الجوفاء ذات الـ 18 طابقاً تحت الأرض ومن بناها قبل الطوفان"),
        ("gilgamesh_immortality_flower_dilmun", "رحلة جلجامش إلى قاع بحر دلمون وسر العشبة التي سرقتها الأفعى"),
        ("queen_of_sheba_throne_marib_dam", "عرش بلقيس المفقود تحت رمال مأرب والكتابة المسندية المحظورة"),
        ("alexander_iron_wall_dhu_alqarnayn", "البعثة التي حاولت الوصول إلى ردم ذي القرنين الحديدي واختفت في الجبال الجليدية"),
    ],
    "ch2_bayn_alawalim": [
        ("old_mill_well_voice_at_midnight", "الساقية المهجورة في طرف النجع والنداء الذي يخرج من البئر الجاف باسم الابن الأصغر"),
        ("grandfather_locked_wooden_chest_attic", "الصندوق الخشبي المربوط بسلاسل حديد في سطح البيت القديم ووصية الجد قبل الفجر"),
        ("abandoned_train_station_platform_4", "رصيف القطار القديم في قرية الصعيد والراكب الذي ينزل كل ليلة ولا يغادر المحطة"),
        ("mirror_covered_with_black_cloth_bridal_room", "المراية المتغطية بقماش أسود في أوضة الضيوف المقفولة من أربعين سنة"),
        ("olive_grove_boundary_stone_oath", "حجر الحدود المدفون تحت شجرة الجميز العتيقة واللي حصل لما حاولوا يقلعوه بالليل"),
        ("night_watchman_lantern_in_empty_house", "فانوس الغفير اللي بيولع لوحده في الدور التاني من السرايا المهجورة"),
    ],
    "ch3_zakirat_alard": [
        ("petra_hidden_water_conduits_treasury_vault", "الحجرة الملكية المختومة تحت خزنة البتراء الوردية وهندسة المياه المستحيلة"),
        ("library_of_alexandria_serapeum_underground", "السراديب الحجرية تحت عمود السواري بالإسكندرية وأين اختفت لفائف المكتبة القديمة"),
        ("antikhythera_mechanism_ancient_computer", "آلة أنتيكيثيرا الغارقة في بحر إيجة وكيف صنعوا حاسوباً فلكياً قبل ألفي عام"),
        ("angkor_wat_hydraulic_megacity_lidar", "المدينة المائية العملاقة التي كشفها الليزر تحت غابات أنغكور وات"),
        ("gobekli_tepe_buried_pillars_12000_years", "معبد غوبكلي تيبي الذي دفنه بناة العصر الحجري عمداً قبل 12 ألف سنة"),
        ("qin_shi_huang_mercury_rivers_tomb", "أنهار الزئبق السامة داخل هرم إمبراطور الصين الأول الذي لم يجرؤ العلماء على فتحه"),
    ],
    "ch4_malafat_serriya": [
        ("voynich_manuscript_unbreakable_cipher", "مخطوطة فوينيتش المحفوظة في خزنة جامعة ييل والنباتات التي لا تنتمي لكوكب الأرض"),
        ("amber_room_disappearance_konigsberg_1945", "اختفاء غرفة الكهرمان الملكية المرصعة بالذهب في قلعة كونيغسبرغ عام 1945"),
        ("flannan_isles_three_lighthouse_keepers", "اختفاء حراس منارة جزر فلانان الثلاثة وتوقف الساعات عند الدقيقة نفسها"),
        ("roanoke_colony_croatoan_vanished_settlers", "مستعمرة روانوك التي اختفى جميع سكانها الـ 115 في ليلة واحدة بلا أثر معركة"),
        ("copper_scroll_dead_sea_64_treasure_locations", "لفافة النحاس الوحيدة في البحر الميت التي حددت أماكن 64 كنزاً مفقوداً"),
        ("oak_island_money_pit_flood_tunnels", "بئر جزيرة البلوط الهندسي وأنفاق المياه التي تغرق أي حفر عند عمق 40 متراً"),
    ],
    "ch5_shifrat_alkawn": [
        ("wow_signal_72_seconds_sagittarius", "إشارة واو الفضائية التي استمرت 72 ثانية من كوكبة القوس ولم تتكرر أبداً"),
        ("dyson_sphere_tabbys_star_dimming", "النجم KIC 8462852 الذي يحجب ضوءه هيكل عملاق مجهول بنسبة 22 بالمئة"),
        ("rogue_planet_pso_j318_without_sun", "الكوكب الشارد الذي يسبح في ظلام الفضاء السحيق بلا شمس ولا نهار"),
        ("quantum_entanglement_faster_than_light_paradox", "التشابك الكمي المذهل وكيف تتواصل ذرتان عبر أطراف المجرة في اللحظة نفسها"),
        ("bootes_void_700_million_light_years_empty", "فراغ العواء العظيم: فجوة كونية مظلمة بعرض 330 مليون سنة ضوئية شبه خالية من المجرات"),
        ("titan_methane_seas_submarine_mission", "بحار الميثان السائل والأمطار الهيدروكربونية تحت الغلاف البرتقالي لقمر تيتان"),
    ],
    "ch6_daftar_rawi": [
        ("last_night_train_to_assiut_empty_carriage", "العربية رقم أربعة في قطر الصعيد المتأخر والشنطة اللي نسيها راكب محدش شافه يركب"),
        ("antique_watchmaker_khan_el_khalili_stopped_watch", "ساعاتي خان الخليلي العجوز والساعة الدهب اللي رجعت تشتغل بعد موت صاحبها بعشرين سنة"),
        ("lighthouse_keeper_alexandria_winter_storm", "ليلة النوة الكبيرة في فنار إسكندرية والرسالة اللي وصلت في إزازة مقفولة بالشمع الأحمر"),
        ("old_post_office_undelivered_letter_1984", "جواب متسجل في بوسطة العتبة من سنة 1984 ولما فتحوه لقوا جواه مفتاح شقة وعنوان"),
        ("night_pharmacist_rainy_friday_prescription", "صيدلية نص الليل في شارع شبرا والروشتة اللي جابها طفل في عز المطر لدوا اتمنع من سنين"),
        ("forgotten_hotel_room_309_downtown_cairo", "أوضة رقم 309 في لوكاندة وسط البلد القديمة والتليفون الأرضي اللي بيرن مع إن السلك مقطوع"),
    ],
    "ch7_aldalil_alakhir": [
        ("db_cooper_boeing_727_parachute_heist_fbi", "القضية الوحيدة التي هزمت الـ FBI: كيف قفز دي بي كوبر بـ 200 ألف دولار من طائرة بوينغ في العاصفة واختفى للأبد؟"),
        ("antwerp_diamond_center_100m_vault_heist", "سرقة العصر في أنتويرب: كيف اخترق اللصوص 10 طبقات حماية وأفرغوا 123 خزنة ألماس بمئة مليون دولار دون كسر قفل واحد؟"),
        ("alcatraz_1962_escape_raincoat_raft_fbi_files", "ملف الـ FBI السري لهروب سجن ألكاتراز 1962: الملاعق المعدنية والرؤوس المزيفة والرسالة التي وصلت بعد 50 سنة!"),
        ("zodiac_340_cipher_broken_after_51_years", "شفرة الـ 340 رمزاً التي عجز عنها الـ FBI نصف قرن وكيف كشف فك الشفرة اللغز الأخطر!"),
        ("hatton_garden_london_easter_weekend_vault_drill", "سرقة خزنة هاتون غاردن في لندن: كيف حفر رجال مسنون جداراً خرسانياً بسمك مترين وسرقوا 200 مليون جنيه إسترليني؟"),
        ("banco_central_fortaleza_tunnel_70m_heist", "نفق الـ 78 متراً تحت البنك المركزي البرازيلي: سرقة 3.5 طن من الأوراق النقدية غير المتسلسلة في عطلة نهاية الأسبوع!"),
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
        ("en_car_number_4_on_the_last_night_train", "Carriage Number 4 on the Midnight Express and the Leather Briefcase Left Behind"),
        ("en_stopped_gold_pocket_watch_that_ticked_again", "The Old Watchmaker and the Gold Pocket Watch That Started Ticking 20 Years Later"),
        ("en_undelivered_1984_registered_letter_apartment_key", "The Registered Letter From 1984 That Contained a Brass Key to a Sealed Apartment"),
        ("en_room_309_disconnected_rotary_phone_ringing", "Room 309 at the Grand Downtown Hotel Where the Unplugged Rotary Phone Still Rings"),
        ("en_midnight_pharmacy_rainstorm_prescription", "The Midnight Pharmacy and the Rain-Soaked Prescription From Thirty Years Ago"),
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
    ledger.setdefault("published_stories", []).append({
        "channel_id": channel_info.get("id", ""),
        "slug": channel_info.get("slug", ""),
        "topic_key": topic_key or f"auto_{fp}",
        "title": title,
        "core_entities": words,
        "fingerprint": fp,
        "created_at": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    })
    _save_story_ledger(ledger)

def _pick_next_unused_topic(channel_info: Dict[str, Any], attempt_offset: int = 0):
    ledger = _load_story_ledger()
    used_keys = {e.get("topic_key") for e in ledger.get("published_stories", [])}
    used_titles_blob = " ".join(_normalize_ar_en(e.get("title", "")) for e in ledger.get("published_stories", []))
    slug = channel_info.get("slug", "")
    queue = CHANNEL_UNIQUE_TOPIC_QUEUES.get(slug, [])
    unused = []
    for t_key, t_desc in queue:
        if t_key not in used_keys and _normalize_ar_en(t_desc[:25]) not in used_titles_blob:
            unused.append((t_key, t_desc))
    if unused:
        return unused[attempt_offset % len(unused)]
    if queue:
        return queue[(len(used_keys) + attempt_offset) % len(queue)]
    if channel_info.get("lang") == "en":
        return (f"unique_{slug}_{len(used_keys) + attempt_offset + 1}", f"The Classified Mystery File of {channel_info.get('name', 'Vault')} Case #{len(used_keys) + attempt_offset + 1}")
    return (f"unique_{slug}_{len(used_keys) + attempt_offset + 1}", f"قصة حصرية جديدة غير مسبوقة لقناة {channel_info.get('name', '')} رقم {len(used_keys) + attempt_offset + 1}")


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
    """دالة التوافقية مع smart_director - تدوير كافة الـ 15 مفتاح Gemini"""
    names = ["GEMINI_API_KEY"] + [f"GEMINI_API_KEY_{i}" for i in range(1, 16)]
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
        if isinstance(data, dict) and ("scenes" in data or "narration_text" in data):
            if "narration_text" not in data and "scenes" in data:
                data["narration_text"] = " ".join(
                    sc.get("dialogue", sc.get("narration_part", "")) for sc in data["scenes"]
                ).strip()
            return data
    except Exception:
        pass
    return None

def _try_gemini(prompt: str) -> Optional[Dict[str, Any]]:
    """محاولة التوليد عبر مزود Google Gemini مع تدوير كافة الـ 15 مفتاح والموديلات"""
    keys = _get_gemini_keys()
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
    groq_keys = [f"GROQ_API_KEY_{i}" for i in range(1, 11)] + ["GROQ_API_KEY", "GROQ_KEY"]
    keys = _collect_keys(groq_keys)
    if not keys:
        return None

    models = [
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b",
        "qwen/qwen3.8-27b",
        "allam-2-7b"
    ]
    for key in keys:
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
                if "gpt-oss" in model:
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

def _finalize_story(
    res: Dict[str, Any],
    channel_info: Optional[Dict[str, Any]] = None,
    topic_key: str = "",
    topic_desc: str = "",
    packaging_bundle: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    if not res:
        return res
    lang = (channel_info or {}).get("lang", "ar")
    scenes = res.get("scenes") or []

    # تطبيق نتائج مجلس تحكيم العنوان والصورة المصغرة + معادلة أول 30 ثانية الثلاثية (0-5ث هوك الصورة + 5-18ث إشباع الحدث + 18-30ث القنبلة التشويقية الثانية)
    if packaging_bundle:
        res["packaging_bundle"] = packaging_bundle
        if packaging_bundle.get("winner_title"):
            res["hook_title"] = packaging_bundle["winner_title"]
        if scenes:
            if packaging_bundle.get("first_scene_visual_prompt_en"):
                sc0_vp = str(scenes[0].get("visual_prompt", "")).strip()
                thumb_vp = str(packaging_bundle["first_scene_visual_prompt_en"]).strip()
                if thumb_vp and thumb_vp[:35] not in sc0_vp:
                    scenes[0]["visual_prompt"] = f"{thumb_vp} — {sc0_vp}" if sc0_vp else thumb_vp
            hook_0_5 = str(packaging_bundle.get("hook_0_to_5s_sentence", "")).strip()
            if hook_0_5 and len(scenes[0].get("dialogue", "")) < 22:
                scenes[0]["dialogue"] = f"{hook_0_5}.. {scenes[0].get('dialogue', '')}".strip()
            rehook_18_30 = str(packaging_bundle.get("rehook_18_to_30s_twist", "")).strip()
            if rehook_18_30 and len(scenes) >= 4:
                d_sc3 = str(scenes[2].get("dialogue", "")).strip()
                if rehook_18_30[:18] not in d_sc3:
                    scenes[2]["dialogue"] = f"{d_sc3}.. {rehook_18_30}".strip()

    # تنظيف أي تعليمات إخراجية قد تكتبها بعض النماذج بالخطأ داخل الحوار المنطوق (مثل "الفيديو ينتهي...")
    for sc in scenes:
        d_raw = str(sc.get("dialogue", "")).strip()
        d_clean = re.sub(r"^(الفيديو ينتهي|ينتهي الفيديو|تنتهي اللقطة|اللقطة تنتهي|مشهد \d+\s*:)\s*[^.،!؟]*[.،]?\s*", "", d_raw).strip()
        d_clean = re.sub(r"(الفيديو ينتهي بفتح البوابة[،.]?)", "وفجأة فُتحت البوابة الحجرية على مصراعيها،", d_clean).strip()
        sc["dialogue"] = d_clean or d_raw

    # 2026 Guide Rule (Sec 7 & 12): Justify the Like/Subscribe with value & promise + Open Two-Side Debate Question (Zero Engagement Bait)
    if len(scenes) >= 3:
        pre_climax_sc = scenes[-2]
        final_sc = scenes[-1]
        d_pre = str(pre_climax_sc.get("dialogue", "")).strip()
        d_fin = str(final_sc.get("dialogue", "")).strip()
        if lang == "ar":
            if "لايك" not in d_pre and "اشترك" not in d_pre:
                pre_climax_sc["dialogue"] = f"{d_pre}.. ولو القصة شدتك اعمل لايك عشان توصل لغيرك واشترك في القناة لأن عندنا سر جديد كل يوم الساعة تمانية!"
            if "كومنت" not in d_fin and "تعليق" not in d_fin and "شاشة النهاية" not in d_fin:
                final_sc["dialogue"] = f"{d_fin}.. قولنا في التعليقات: لو كنت مكانه هتتراجع ولا تكمل للنهاية؟ وشوف القصة التانية على شاشة النهاية!"
        else:
            if "like" not in d_pre.lower() and "subscribe" not in d_pre.lower():
                pre_climax_sc["dialogue"] = f"{d_pre} — If this mystery gripped you, hit Like so it reaches more people and Subscribe for a new case every night!"
            if "comment" not in d_fin.lower() and "end screen" not in d_fin.lower():
                final_sc["dialogue"] = f"{d_fin} — Tell us in the comments: would you walk away or open that door? And watch the next mystery on the end screen!"

    if res and channel_info:
        res["topic_key"] = topic_key
        _record_story_in_ledger(res, channel_info, topic_key, topic_desc)
    """فحص العنوان والهوك الافتتاحي وترقيتهما تلقائياً عبر محرك youtube_intelligence V2.0"""
    try:
        from youtube_intelligence import enforce_viral_hook_and_title, generate_video_chapters
        is_ar = any("\u0600" <= c <= "\u06FF" for c in str(res.get("hook_title", "")))
        if not packaging_bundle:
            res = enforce_viral_hook_and_title(res, lang="ar" if is_ar else "en")
        if "scenes" in res and res["scenes"]:
            res["chapters"] = generate_video_chapters(res["scenes"], is_ar=is_ar)
    except Exception:
        pass
    return res

def generate_reel_story(channel_info: Dict[str, Any], call_idx: int = 0, video_format: str = "short") -> Dict[str, Any]:
    """
    يولد اسكريبت سينمائي احترافي (شورتس 50-60 ثانية أو فيديو طويل متعدد الفصول) بالعامية المصرية أو الإنجليزية:
    - القناة 2 (بين العوالم): أسلوب فيلم/دراما واقعية بشخصيات متكلمة ومواقف تتفاعل وتتحرك وحوارات مباشرة (Character-Driven Live-Action Drama Film) للشورتس والفيديوهات الطويلة (ممنوع B-Roll عشوائي).
    - القناة 7 (الدليل الأخير): أسلوب وثائقي تحقيقي مشوق وسينمائي داكن وواقعي (ألغاز تاريخية، جرائم، تحقيقات FBI، وسرقات ضخمة) مع هوك في أول 3 ثوانٍ للشورتس أو فصول واضحة للفيديوهات الطويلة، ومشاهد ملفات وأدلة وخرائط وإضاءة خافتة (ممنوع الكرتون أو الأنمي نهائياً).
    - القناة 6 (دفتر راوي): راوٍ واحد ثابت الهوية الصوتية 100% طوال الفيديو مع ارتفاع وتغير نبرة الصوت والانفعال حسب الموقف.
    """
    c_name = channel_info.get("name", "أساطير")
    c_slug = channel_info.get("slug", "")
    ledger = _load_story_ledger()
    topic_key, assigned_unique_topic = _pick_next_unused_topic(channel_info, attempt_offset=call_idx)
    # قراءة الحمض النووي للفيديوهات الناجحة ومنافسين السوق (state/winning_dna_directives.json)
    try:
        dna_path = Path(__file__).resolve().parent / "state" / "winning_dna_directives.json"
        if dna_path.exists():
            dna_obj = json.loads(dna_path.read_text(encoding="utf-8"))
            pair_rule = (dna_obj.get("by_pair") or {}).get(str(channel_info.get("pair_id", 1)), "")
            if pair_rule:
                assigned_unique_topic = f"{assigned_unique_topic} | [قاعدة النجاح المستخلصة من رادار المنافسين]: {pair_rule}"
    except Exception:
        pass
    # قراءة ذاكرة التعلم المستمر من تعديلات المشاهد والاحتفاظ بالجمهور (state/continuous_learning_memory.json)
    try:
        learn_path = Path(__file__).resolve().parent / "state" / "continuous_learning_memory.json"
        if learn_path.exists():
            learn_obj = json.loads(learn_path.read_text(encoding="utf-8"))
            learned_rules = [r.get("rule_ar", "") for r in (learn_obj.get("learned_winning_rules") or [])[:4] if r.get("rule_ar")]
            avoid_list = (learn_obj.get("avoid_patterns") or [])[:4]
            if learned_rules:
                assigned_unique_topic += f" | [قواعد التعلم المستمر من تعديلات المشاهد الناجحة]: {' ؛ '.join(learned_rules)}"
            if avoid_list:
                assigned_unique_topic += f" | [أخطاء مشاهد سابقة ممنوع تكرارها]: {' ؛ '.join(avoid_list)}"
    except Exception:
        pass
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
    packaging_bundle: Optional[Dict[str, Any]] = None
    packaging_mandate_str = ""
    try:
        from packaging_council import run_pre_production_packaging_council
        is_ser_drama = c_slug in ("ch2_bayn_alawalim", "ch9_between_worlds_en") or "بين العوالم" in c_name
        packaging_bundle = run_pre_production_packaging_council(
            channel=channel_info,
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
            f_scene_vp = packaging_bundle.get("first_scene_visual_prompt_en", "")
            if lang == "ar":
                packaging_mandate_str = f"""
🎯 قرار مجلس تحكيم العنوان والصورة المصغرة + معادلة أول 30 ثانية الثلاثية (إلزامي التنفيذ 100%):
- العنوان المعتمد بعد التحليل: «{w_title}»
- نص الصورة المصغرة المعتمدة: «{w_3w}»
- هندسة أول 30 ثانية (مقسمة إلى 3 مراحل متتابعة):
  1) من الثانية 0 إلى 5 (المشهد 1): يظهر كادر الصورة المصغرة نفسه ({f_scene_vp}) مع جملة حماسية خاطفة تؤكد الصورة المصغرة فوراً: «{h_0_5 or f30_mandate}».
  2) من الثانية 5 إلى 18 (المشهد 2): شرح وتجسيد اللحظة المحمسة التي دخل المشاهد الفيديو لأجلها بدون حرق النهاية: «{p_5_18}».
  3) من الثانية 18 إلى 30 (المشهد 3): رمي القنبلة التشويقية الثانية التي تقلب التوقعات وتجبر المشاهد على البقاء لنهاية الفيديو: «{r_18_30}».
"""
            else:
                packaging_mandate_str = f"""
🎯 PACKAGING COUNCIL MANDATE & 3-STAGE FIRST-30-SECOND FORMULA (100% STRICT):
- Approved Winner Title: "{w_title}"
- Approved Thumbnail 3-Word Hook: "{w_3w}"
- 3-Stage Opening 30 Seconds:
  1) 0s-5s (Scene 1): Visually show the exact thumbnail frame ({f_scene_vp}) + explosive hook sentence confirming the thumbnail: "{h_0_5 or f30_mandate}".
  2) 5s-18s (Scene 2): Deliver the thrilling moment/context promised by the thumbnail without spoiling the final ending: "{p_5_18}".
  3) 18s-30s (Scene 3): Drop the second deeper twist/re-hook sentence that locks the viewer until the end: "{r_18_30}".
"""
    except Exception as e:
        print(f"   [PackagingCouncil] Warning: {e}")

    is_multi_actor = c_slug in ("ch2_bayn_alawalim", "ch9_between_worlds_en") or c_id in ("fb_ch2_between_worlds", "fb_ch7_between_worlds_en") or "بين العوالم" in c_name
    actor_mode_rule_ar = (
        "2. تعدد الشخصيات الحوارية (خاص بقناة بين العوالم): حوار درامي حي بالعامية المصرية يضم الراوي والأبطال (hero, female_lead, elder)."
        if is_multi_actor
        else "2. سرد حكواتي/وثائقي متصل بصوت راوٍ واحد فقط (voice_role='narrator' في جميع المشاهد الثمانية) بالعامية المصرية المشوقة والرصينة بدون اختلاق حوارات جانبية أو أسماء مثل يوسف ومريم."
    )
    actor_mode_rule_en = (
        "2. Multi-character dramatic dialogue (narrator, hero, female_lead) with rising tension."
        if is_multi_actor
        else "2. Single-narrator gripping documentary/storytelling narration (voice_role='narrator' across all 8 scenes) with zero filler."
    )

    if lang == "ar":
        system_prompt = f"""أنت مخرج ومؤلف سينمائي مصري عبقري متخصص في إنتاج دراما الغموض والوثائقيات الفيروسية لقناة '{c_name}' (صيغة الفيديو: {video_format}).
التخصص والموضوع: {c_theme}
الهوية والأسلوب: {c_style}
{channel_specific_rules}
{packaging_mandate_str}
الموضوع الحصري المطلوب كتابته في هذه الحلقة (جديد كلياً): {assigned_unique_topic}
ممنوع نهائياً تكرار أو الاقتراب من أي من هذه القصص التي تم نشرها سابقاً في الشبكة: [{forbidden_str}]

قواعد الإخراج الإلزامية (8 مشاهد متصلة ومشوقة تماماً، كل مشهد من 14 إلى 18 كلمة):
1. ليست مشاهد عشوائية؛ بل قصة سينمائية/وثائقية متكاملة ومتصلة الأحداث من المشهد 1 إلى المشهد 8.
{actor_mode_rule_ar}
3. تدرج سينمائي في الـ 8 مشاهد:
   - المشهد 1 (0-5ث): كادر الصورة المصغرة نفسه + جملة الهوك النارية الخاطفة.
   - المشهد 2 و3 (5-18ث): تفاصيل الحدث المثير الذي دخل المشاهد لأجله.
   - المشهد 4 و5 (18-32ث): القنبلة التشويقية الثانية وتصاعد الأدلة واللغز.
   - المشهد 6 و7 (32-46ث): ذروة الكشف والمواجهة الحاسمة + تذكير ذكي باللايك والاشتراك في المشهد 7.
   - المشهد 8 (46-54ث): القفلة الصادمة وسؤال التفاعل مع الإشارة لشاشة النهاية.
4. تحديد مؤثر الفولي الصوتي لكل لقطة: (wind_howl, stone_friction, wooden_creak, parchment_turn, heartbeat_ramp, braam_hit, sub_bass_drop).
5. صياغة التعليق المثبت التفاعلي (Pinned Comment) الذي يشعل النقاش في الكومنتات.

أنتج النتيجة كـ JSON صارم فقط يحتوي على 8 مشاهد كاملة (shot_number 1 إلى 8) دون أي نص إضافي:
{{
  "hook_title": "عنوان درامي صادم ومكتمل المعنى (50-60 حرفاً بدون قطع الكلمات)",
  "hook_badge": "⚠️ {c_name}",
  "pinned_comment": "سؤال جدلي ناري للمشاهدين يُثبت في أول التعليقات لإشعال النقاش",
  "cliffhanger_hook": "جملة قفلة صادمة تدعو للاشتراك ومتابعة القصة",
  "scenes": [
    {{"shot_number": 1, "shot_type": "establishing_wide", "character_name": "الراوي", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "wind_howl", "visual_prompt": "Cinematic 35mm live-action shot..."}},
    {{"shot_number": 2, "shot_type": "medium_action", "character_name": "الراوي", "voice_role": "{'hero' if is_multi_actor else 'narrator'}", "dialogue": "...", "foley_sfx": "heartbeat_ramp", "visual_prompt": "Cinematic 35mm live-action shot..."}},
    {{"shot_number": 3, "shot_type": "pov_discovery", "character_name": "الراوي", "voice_role": "{'female_lead' if is_multi_actor else 'narrator'}", "dialogue": "...", "foley_sfx": "stone_friction", "visual_prompt": "Cinematic 35mm live-action shot..."}},
    {{"shot_number": 4, "shot_type": "close_up_evidence", "character_name": "الراوي", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "parchment_turn", "visual_prompt": "Cinematic 35mm live-action shot..."}},
    {{"shot_number": 5, "shot_type": "rising_tension", "character_name": "الراوي", "voice_role": "{'hero' if is_multi_actor else 'narrator'}", "dialogue": "...", "foley_sfx": "wooden_creak", "visual_prompt": "Cinematic 35mm live-action shot..."}},
    {{"shot_number": 6, "shot_type": "extreme_close_up", "character_name": "الراوي", "voice_role": "{'entity' if is_multi_actor else 'narrator'}", "dialogue": "...", "foley_sfx": "braam_hit", "visual_prompt": "Cinematic 35mm live-action shot..."}},
    {{"shot_number": 7, "shot_type": "pre_climax_cta", "character_name": "الراوي", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "heartbeat_ramp", "visual_prompt": "Cinematic 35mm live-action shot..."}},
    {{"shot_number": 8, "shot_type": "climax_endscreen", "character_name": "الراوي", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "sub_bass_drop", "visual_prompt": "Cinematic 35mm live-action shot..."}}
  ]
}}"""
    else:
        system_prompt = f"""You are an elite cinematic mystery director and scriptwriter for '{c_name}'.
Niche & Theme: {c_theme}
Tone & Style: {c_style}
{packaging_mandate_str}
Exclusive Topic to Write Today: {assigned_unique_topic}

Directing Directives (Strictly 8 Connected Scenes, 15-20 words per scene):
1. Not disjointed random stock footage; a continuous, connected 8-scene cinematic investigation/story.
{actor_mode_rule_en}
3. 8-Scene Progression:
   - Scene 1 (0-5s): Exact thumbnail visual + explosive opening hook sentence.
   - Scenes 2-3 (5-18s): Immediate payoff of the thumbnail event.
   - Scenes 4-5 (18-32s): Second deeper twist/re-hook and rising evidence.
   - Scenes 6-7 (32-46s): Climax reveal + organic Like & Subscribe reminder in Scene 7.
   - Scene 8 (46-54s): Final twist + debate question pointing to the End Screen.
4. Foley SFX cues (wind_howl, stone_friction, wooden_creak, parchment_turn, heartbeat_ramp, braam_hit, sub_bass_drop).

Output strict JSON only with exactly 8 scenes (shot_number 1 to 8):
{{
  "hook_title": "Complete Uncut Viral Title (50-60 chars)",
  "hook_badge": "⚠️ {c_name.upper()}",
  "pinned_comment": "Provocative two-sided debate question for viewers in the comments",
  "cliffhanger_hook": "Shocking final hook & subscribe reminder",
  "scenes": [
    {{"shot_number": 1, "shot_type": "establishing_wide", "character_name": "Narrator", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "wind_howl", "visual_prompt": "Cinematic 35mm live-action shot..."}},
    {{"shot_number": 2, "shot_type": "medium_action", "character_name": "Narrator", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "heartbeat_ramp", "visual_prompt": "Cinematic 35mm live-action shot..."}},
    {{"shot_number": 3, "shot_type": "pov_discovery", "character_name": "Narrator", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "stone_friction", "visual_prompt": "Cinematic 35mm live-action shot..."}},
    {{"shot_number": 4, "shot_type": "close_up_evidence", "character_name": "Narrator", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "parchment_turn", "visual_prompt": "Cinematic 35mm live-action shot..."}},
    {{"shot_number": 5, "shot_type": "rising_tension", "character_name": "Narrator", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "wooden_creak", "visual_prompt": "Cinematic 35mm live-action shot..."}},
    {{"shot_number": 6, "shot_type": "extreme_close_up", "character_name": "Narrator", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "braam_hit", "visual_prompt": "Cinematic 35mm live-action shot..."}},
    {{"shot_number": 7, "shot_type": "pre_climax_cta", "character_name": "Narrator", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "heartbeat_ramp", "visual_prompt": "Cinematic 35mm live-action shot..."}},
    {{"shot_number": 8, "shot_type": "climax_endscreen", "character_name": "Narrator", "voice_role": "narrator", "dialogue": "...", "foley_sfx": "sub_bass_drop", "visual_prompt": "Cinematic 35mm live-action shot..."}}
  ]
}}"""

    # 1. Groq Cloud (72,000 requests/day - Instant response in 0.5s)
    res = _try_groq(system_prompt)
    if res:
        return _finalize_story(res, channel_info, topic_key, assigned_unique_topic, packaging_bundle)

    # 2. XKiro API Pool (7 keys - Millions of daily reset tokens)
    res = _try_xkiro(system_prompt)
    if res:
        return _finalize_story(res, channel_info, topic_key, assigned_unique_topic, packaging_bundle)

    # 3. Gemini Flash Multi-Key / Multi-Model
    res = _try_gemini(system_prompt)
    if res:
        return _finalize_story(res, channel_info, topic_key, assigned_unique_topic, packaging_bundle)

    # 3. BigModel GLM-4-Flash
    res = _try_bigmodel(system_prompt)
    if res:
        return _finalize_story(res, channel_info, topic_key, assigned_unique_topic, packaging_bundle)

    # 4. Hugging Face Serverless
    res = _try_huggingface(system_prompt)
    if res:
        return _finalize_story(res, channel_info, topic_key, assigned_unique_topic, packaging_bundle)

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
