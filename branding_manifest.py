# -*- coding: utf-8 -*-
"""
خريطة البراندينج والربط المباشر المعتمدة رسمياً لإمبراطورية القنوات (7 قنوات عربية + 5 قنوات إنجليزية)
تشمل:
- الهوية البصرية والمحتوى المعتمد لكل قناة وفق المراجع الرسمية الـ 4 + قنوات 5 و6 و7.
- الموديل الصوتي المعتمد لكل قناة (Fish S3 Cloned Voices + Google Gemini Studio Kore ar-EG مع نبرة الانفعال).
- هيكلة المواسم (Seasons)، الأقسام التصنيفية (Partitions)، وقوائم التشغيل المتسلسلة (Playlists).
"""

MASTER_EMPIRE_CHANNELS = [
    # ==================== القنوات العربية الـ 7 المعتمدة ====================
    {
        "id": "fb_ch1_mythic_lore",
        "channel_num": 1,
        "slug": "ch1_serdab_alasateer",
        "folder": "01_سرداب_الأساطير",
        "name": "سِـرداب الأسـاطـيـر",
        "lang": "ar",
        "reference_url": "https://www.facebook.com/horus007atef",
        "tagline": "قصص الأولين • ملاحم الحضارات المفقودة • أساطير ما وراء الخيال",
        "bio": "قصص وملاحم أسطورية، خوارق الشعوب القديمة، وأسرار ما قبل الطوفان بالعامية المصرية الدرامية.",
        "voice_style": "atef_narrator",
        "voice_model_id": "6bbe84ec2319482b967dc793c4a771f1",
        "voice_key_env": "FISH_KEY_1",
        "visual_style": "35mm_mythic_epic_live_action",
        "theme": "ancient_myths_and_legends",
        "zernio_key_var": "ZERNIO_KEY_1",
        "account_id": "6afdcf28c567c48b0ad52b99",
        "page_id": "1502696702921917",
        "seasons": [
            {"season_id": "S01", "title": "الموسم الأول: ممالك ما قبل الطوفان", "episodes_count": 30},
            {"season_id": "S02", "title": "الموسم الثاني: لعنات المعابد القديمة", "episodes_count": 30}
        ],
        "partitions": ["أساطير الحضارات المفقودة", "ملاحم الآلهة والملوك", "أسرار البرديات المحظورة"],
        "playlists": ["سلسلة إرم ذات العماد وأطلانتس", "سلسلة أسرار الفراعنة والكهنة", "سلسلة كائنات الأساطير القديمة"]
    },
    {
        "id": "fb_ch2_between_worlds",
        "channel_num": 2,
        "slug": "ch2_bayn_alawalim",
        "folder": "02_بين_العوالم",
        "name": "بَـيـن الـعَـوالِـم",
        "lang": "ar",
        "reference_url": "https://www.facebook.com/lina.basyouni.3",
        "tagline": "دراما الواقع الغامض • شخصيات حية وحوارات متفاعلة • تشويق يتفوق على المرجع",
        "bio": "فيلم درامي واقعي حي (Character-Driven Live-Action Dramatic Film) بشخصيات حاضرة تتكلم وتتفاعل وتتحرك داخل المشهد وحوارات مصرية طبيعية مشحونة بالمشاعر والتوتر (للشورتس والفيديوهات الطويلة) — ممنوع أسلوب اللقطات العشوائية (B-Roll) أو الكرتون نهائياً.",
        "voice_style": "mohy_multi_character_cast",
        "voice_model_id": "d2b86a1cf2d94cb697f914f875f58781",
        "voice_key_env": "FISH_KEY_2",
        "directing_mode": "CHARACTER_DRIVEN_LIVE_ACTION_DRAMA_FILM",
        "supported_formats": ["shorts_vertical_9_16", "longform_horizontal_16_9"],
        "camera_blocking_rules": [
            "Two-Shot dialogue framing showing speaking and reacting characters together",
            "Over-The-Shoulder (OTS) and Shot-Reverse-Shot cuts during heated exchanges",
            "Tight Reaction Close-Ups capturing fear, hesitation, and emotional tension",
            "Continuous spatial and actor continuity across every shot (zero random B-Roll)"
        ],
        "visual_style": "100_percent_photorealistic_live_action_character_driven_egyptian_drama_film_no_broll_no_cartoon",
        "theme": "character_driven_live_action_egyptian_paranormal_and_psychological_drama_film",
        "zernio_key_var": "ZERNIO_KEY_2",
        "account_id": "6af64c1267d70b3f5a7f1092",
        "page_id": "1566173123242332",
        "seasons": [
            {"season_id": "S01", "title": "الموسم الأول: عهد السرداب وأسرار الفيلا (دراما حوارية عصرية)", "episodes_count": 30},
            {"season_id": "S02", "title": "الموسم الثاني: شفرات القصور القديمة والغرف المغلقة (أفلام قصيرة وطويلة)", "episodes_count": 30}
        ],
        "partitions": ["دراما الأبواب المغلقة وعهد السرداب", "حكايات الفيلات والقصور الأثرية التمثيلية", "تحقيقات الدكتور منصور ويحيى الحوارية"],
        "playlists": ["ملحمة عهد السرداب الدرامية الكاملة (الأجزاء 1-15)", "سلسلة أفلام بين العوالم الواقعية", "سلسلة ليالي الغموض الدرامي الحي"]
    },
    {
        "id": "fb_ch3_lost_epochs",
        "channel_num": 3,
        "slug": "ch3_zakirat_alard",
        "folder": "03_ذاكرة_الأرض",
        "name": "ذَاكِـرَة الأَرض",
        "lang": "ar",
        "reference_url": "https://www.facebook.com/historicalofworld4",
        "tagline": "رحلة في أعماق الماضي • حكايات التاريخ المنسية • أسرار الحضارات",
        "bio": "رحلة وثائقية سينمائية في أعماق الماضي، المدن الغارقة، والاكتشافات التاريخية المذهلة بالعامية المصرية.",
        "voice_style": "lost_epochs_narrator",
        "voice_model_id": "bd2f5485854f495688f65bcabb15b9b5",
        "voice_key_env": "FISH_KEY_3",
        "visual_style": "35mm_historical_archaeological_documentary",
        "theme": "journey_into_the_past_and_civilizations",
        "zernio_key_var": "ZERNIO_KEY_3",
        "account_id": "6af64cad70aaae20bcd6cf27",
        "page_id": "1399731836565751",
        "seasons": [
            {"season_id": "S01", "title": "الموسم الأول: المدن الغارقة وآثار ما تحت البحر", "episodes_count": 30},
            {"season_id": "S02", "title": "الموسم الثاني: ألغاز الهندسة القديمة", "episodes_count": 30}
        ],
        "partitions": ["مدن غارقة تحت البحر", "ألغاز الهندسة والآثار", "سجلات التاريخ المنسي"],
        "playlists": ["سلسلة مدينة هيراكليون وأسرار أبي قير", "سلسلة عجائب العالم القديم", "سلسلة الاكتشافات الأثرية المحظورة"]
    },
    {
        "id": "fb_ch4_classified_files",
        "channel_num": 4,
        "slug": "ch4_malafat_serriya",
        "folder": "04_ملفات_سرية",
        "name": "مَـلَـفّـات سِـرِّيَّـة",
        "lang": "ar",
        "reference_url": "https://www.facebook.com/profile.php?id=61571810680923&sk=reels_tab",
        "tagline": "ألغاز التاريخ الغامضة • الجيوش والمخطوطات المفقودة • أسرار عجز عنها العلم",
        "bio": "أعظم ألغاز التاريخ المحيرة، الجيوش المفقودة، المخطوطات السرية، والوقائع التاريخية التي عجز العلماء عن تفسيرها لقرون.",
        "voice_style": "classified_narrator",
        "voice_model_id": "5d97bfa772364271bedb95cce52f71f7",
        "voice_key_env": "FISH_KEY_4",
        "visual_style": "100_percent_photorealistic_live_action_historical_mysteries_35mm",
        "theme": "baffling_historical_mysteries_and_lost_history_enigmas",
        "zernio_key_var": "ZERNIO_KEY_4",
        "account_id": "6af64d29efd2b6c0405a4142",
        "page_id": "1484436684754611",
        "seasons": [
            {"season_id": "S01", "title": "الموسم الأول: أعظم ألغاز التاريخ والجيوش المفقودة", "episodes_count": 30},
            {"season_id": "S02", "title": "الموسم الثاني: المخطوطات المحظورة والأسرار التاريخية", "episodes_count": 30}
        ],
        "partitions": ["ألغاز التاريخ القديم والجيوش المفقودة", "المخطوطات السرية والآثار المحيرة", "وقائع تاريخية غامضة بلا تفسير"],
        "playlists": ["سلسلة ألغاز التاريخ المحيرة (ملفات 1-30)", "سلسلة الجيوش والكنوز المفقودة عبر التاريخ", "سلسلة أسرار المخطوطات القديمة"]
    },
    {
        "id": "fb_ch5_cosmic_code",
        "channel_num": 5,
        "slug": "ch5_shifrat_alkawn",
        "folder": "05_شفرة_الكون",
        "name": "شَـفـرَة الـكَـون",
        "lang": "ar",
        "reference_url": "https://www.facebook.com/1528905610296230",
        "tagline": "الخيال العلمي بكل أنواعه • السفر عبر الزمن • أسرار الفضاء والمستقبل",
        "bio": "الخيال العلمي بكل أنواعه: الفضاء السحيق، السفر عبر الزمن، الأكوان الموازية، الذكاء الاصطناعي، والحضارات الفضائية.",
        "voice_style": "cosmic_narrator",
        "voice_model_id": "f643b797ecc748929541542e05c0b4f5",
        "voice_key_env": "FISH_KEY_5",
        "visual_style": "35mm_imax_scifi_all_subgenres",
        "theme": "all_types_of_science_fiction_and_cosmic_mysteries",
        "zernio_key_var": "ZERNIO_KEY_5",
        "account_id": "6af65549147a9f6777bc6b74",
        "page_id": "1528905610296230",
        "seasons": [
            {"season_id": "S01", "title": "الموسم الأول: مفارقات الزمن والفضاء السحيق", "episodes_count": 30},
            {"season_id": "S02", "title": "الموسم الثاني: مستقبل البشرية والأكوان الموازية", "episodes_count": 30}
        ],
        "partitions": ["الفضاء السحيق والكواكب الغريبة", "مفارقات السفر عبر الزمن", "الذكاء الاصطناعي والمستقبل البعيد"],
        "playlists": ["سلسلة كوكب المحيط وتمدد الزمن", "سلسلة إشارات الفضاء الغامضة", "سلسلة الخيال العلمي الملحمي"]
    },
    {
        "id": "ch6_daftar_rawi",
        "channel_num": 6,
        "slug": "ch6_daftar_rawi",
        "folder": "06_دفتر_راوي",
        "name": "دَفـتَـر رَاوي",
        "lang": "ar",
        "reference_url": "https://www.facebook.com/daftar.rawi",
        "tagline": "روايات وقصص بكل أنواعها • واقعية وخيالية • دراما وتشويق",
        "bio": "روايات وقصص مشوقة بكل أنواعها، واقعية وخيالية، بصوت راوٍ واحد ثابت الهوية 100% طوال الفيديو مع ارتفاع وتغير نبرة الصوت والانفعال الدرامي طبيعياً حسب الموقف (بدون تغيير الصوت نفسه).",
        "voice_style": "kore_daftar_rawi_single_voice_dynamic_arc",
        "voice_model_id": "GEMINI_STUDIO_KORE_AR_EG",
        "voice_key_env": "GEMINI_API_KEY_6",
        "single_speaker_lock": True,
        "dynamic_emotion_envelope": True,
        "visual_style": "35mm_cinematic_novels_and_stories_all_genres",
        "theme": "novels_and_stories_real_and_fictional_all_genres",
        "zernio_key_var": "ZERNIO_KEY_6",
        "account_id": "daftar_rawi_account",
        "page_id": "daftar_rawi_page",
        "seasons": [
            {"season_id": "S01", "title": "الموسم الأول: روايات منتصف الليل والقصص الواقعية", "episodes_count": 30},
            {"season_id": "S02", "title": "الموسم الثاني: روائع القصص الخيالية والنفسية", "episodes_count": 30}
        ],
        "partitions": ["روايات واقعية مؤثرة", "قصص تشويق وغموض نفسي", "روايات خيالية ودرامية"],
        "playlists": ["سلسلة نبطشية الفجر والقصص الواقعية", "سلسلة روايات دفتر راوي القصيرة", "سلسلة النهايات الصادمة"]
    },
    {
        "id": "ch7_aldalil_alakhir",
        "channel_num": 7,
        "slug": "ch7_aldalil_alakhir",
        "folder": "07_الدليل_الأخير",
        "name": "الـدَّلِـيـل الأَخِـيـر",
        "lang": "ar",
        "reference_url": "https://www.facebook.com/aldalil.alakhir",
        "tagline": "وثائقي تحقيقي مشوق • تحقيقات FBI وسرقات ضخمة • ألغاز تاريخية وجرائم غامضة",
        "bio": "وثائقي تحقيقي مشوق وسينمائي داكن وواقعي (Dark Realistic Investigative Documentary): ألغاز تاريخية، جرائم معقدة، تحقيقات FBI، وسرقات ضخمة، بهوك صادم في أول 3 ثوانٍ للشورتس أو فصول تحقيقية مشوقة للفيديوهات الطويلة، مع مشاهد ملفات وأدلة وخرائط وإضاءة خافتة وواقعية تحقيقية 100% (ممنوع الكرتون أو الأنمي أو الرسومات الطفولية نهائياً).",
        "voice_style": "kore_eldalil_elakhir_investigative_doc",
        "voice_model_id": "GEMINI_STUDIO_KORE_AR_EG",
        "voice_key_env": "GEMINI_API_KEY_11",
        "directing_mode": "DARK_REALISTIC_INVESTIGATIVE_DOCUMENTARY",
        "supported_formats": ["shorts_vertical_9_16", "longform_horizontal_16_9"],
        "visual_style": "100_percent_dark_realistic_investigative_documentary_fbi_files_forensic_evidence_maps_low_key_no_cartoon",
        "theme": "investigative_documentary_historical_mysteries_crimes_fbi_investigations_and_massive_heists",
        "zernio_key_var": "ZERNIO_KEY_7",
        "account_id": "aldalil_alakhir_account",
        "page_id": "aldalil_alakhir_page",
        "seasons": [
            {"season_id": "S01", "title": "الموسم الأول: تحقيقات الـ FBI السرية وأكبر السرقات في التاريخ", "episodes_count": 30},
            {"season_id": "S02", "title": "الموسم الثاني: ملفات الجرائم المستحيلة والألغاز التاريخية المحظورة", "episodes_count": 30}
        ],
        "partitions": ["تحقيقات FBI والسرقات الكبرى", "ملفات الجرائم والأدلة الجنائية", "ألغاز تاريخية ووثائق سرية"],
        "playlists": ["سلسلة سرقة متحف بوسطن وأعظم السرقات (حلقات 1-30)", "سلسلة ملفات الـ FBI المفتوحة", "سلسلة الدليل الأخير الوثائقية"]
    },

    # ==================== القنوات الإنجليزية (5 قنوات High-RPM Tier-1) ====================
    {
        "id": "fb_ch6_mythic_vault_en",
        "channel_num": 8,
        "slug": "ch8_mythic_vault_en",
        "folder": "08_Mythic_Vault",
        "name": "Mythic Vault",
        "lang": "en",
        "tagline": "Ancient Gods • Legendary Sagas • Forgotten Lore",
        "bio": "Unraveling the deepest myths, ancient deities, and legendary sagas of forgotten civilizations.",
        "voice_style": "english_deep_epic_narrator",
        "theme": "ancient_myths_and_legends",
        "zernio_key_var": "ZERNIO_KEY_1",
        "account_id": "6afdcf28c567c48b0ad52b98",
        "page_id": "1439823825882075"
    },
    {
        "id": "fb_ch7_between_worlds_en",
        "channel_num": 9,
        "slug": "ch9_between_worlds_en",
        "folder": "09_Between_Worlds",
        "name": "Between Worlds",
        "lang": "en",
        "tagline": "Stranger Than Fiction • Shocking Paradoxes • 60-Second Documentaries",
        "bio": "Astonishing true stories, bizarre anomalies, and mind-bending paradoxes in 60 seconds.",
        "voice_style": "english_fast_curious_narrator",
        "theme": "stranger_than_fiction_and_shocking_paradoxes",
        "zernio_key_var": "ZERNIO_KEY_2",
        "account_id": "6af64c1267d70b3f5a7f1091",
        "page_id": "1490712510790092"
    },
    {
        "id": "fb_ch8_lost_epochs_en",
        "channel_num": 10,
        "slug": "ch10_lost_epochs_en",
        "folder": "10_Lost_Epochs",
        "name": "Lost Epochs",
        "lang": "en",
        "tagline": "Ancient Civilizations • Journey Into The Past • Earth Chronicles",
        "bio": "A cinematic journey into human history, forgotten megalithic empires, and lost ancient civilizations.",
        "voice_style": "english_history_documentary",
        "theme": "journey_into_the_past_and_civilizations",
        "zernio_key_var": "ZERNIO_KEY_3",
        "account_id": "6af64cac70aaae20bcd6cf26",
        "page_id": "1371258942748210"
    },
    {
        "id": "fb_ch9_classified_files_en",
        "channel_num": 11,
        "slug": "ch11_classified_files_en",
        "folder": "11_Classified_Files",
        "name": "Classified Files",
        "lang": "en",
        "tagline": "Forensic Dossiers • True Crime Investigations • Unexplained Cases",
        "bio": "Smart forensic criminal investigations, baffling crime scenes, and decisive scientific clues.",
        "voice_style": "english_noir_investigator",
        "theme": "smart_criminal_investigation_and_forensic_dossiers",
        "zernio_key_var": "ZERNIO_KEY_4",
        "account_id": "6af64d28efd2b6c0405a4141",
        "page_id": "1365949939944203"
    },
    {
        "id": "fb_ch10_cosmic_code_en",
        "channel_num": 12,
        "slug": "ch12_cosmic_code_en",
        "folder": "12_Cosmic_Code",
        "name": "Cosmic Code",
        "lang": "en",
        "tagline": "All Sci-Fi Subgenres • Time Paradoxes • Deep Space Enigmas",
        "bio": "Exploring all realms of science fiction, time dilation, extraterrestrial megastructures, and cosmic enigmas.",
        "voice_style": "english_scifi_futuristic",
        "theme": "all_types_of_science_fiction_and_cosmic_mysteries",
        "zernio_key_var": "ZERNIO_KEY_5",
        "account_id": "6af65548147a9f6777bc6b73",
        "page_id": "1552746411247223"
    }
]
