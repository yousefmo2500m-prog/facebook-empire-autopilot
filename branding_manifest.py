# -*- coding: utf-8 -*-
"""
خريطة البراندينج والربط المباشر المعتمدة رسمياً لإمبراطورية الـ 14 قناة (7 أزواج متطابقة: 7 قنوات عربية + 7 قنوات إنجليزية)
كل زوج (Pair 1..7) يتكون من قناة عربية وتوأمها الإنجليزي ويتم إنتاجهما ونشرهما معاً:
- الزوج 1: سِـرداب الأسـاطـيـر (1502696702921917) <-> Mythic Vault (1439823825882075)
- الزوج 2: بَـيـن الـعَـوالِـم (1566173123242332) <-> Between Worlds (1490712510790092)
- الزوج 3: ذَاكِـرَة الأَرض (1399731836565751) <-> Lost Epochs (1371258942748210)
- الزوج 4: مَـلَـفّـات سِـرِّيَّـة (1484436684754611) <-> Classified Files (1365949939944203)
- الزوج 5: شَـفـرَة الـكَـون (1528905610296230) <-> Cosmic Code (1552746411247223)
- الزوج 6: دَفـتَـر رَاوي (1514538728400958) <-> Velvet Tales (1436197439584796)
- الزوج 7: الـدَّلِـيـل الأَخِـيـر (1401932096345522) <-> Mindlock (1557116124142151)
"""

# 🔴 حدود المنصات (مؤكّد من صاحب المشروع 15-12-2026):
#   • يوتيوب: زوجان فقط = الأزواج 6 و7 (4 قنوات: ch6/ch7/ch13/ch14).
#   • تيك توك: زوجان فقط = الأزواج 6 و7 (4 قنوات، عبر CH1..CH4_TIKTOK_ZERNIO_KEY).
#   • باقي الأزواج (1-5) فيسبوك فقط — مفيش توكن يوتيوب/تيك توك لهم ولا لازم يت Invent.
# كل قناة مربوطة باسم توكن **صريح** في المنيفست (youtube_token_env /
# tiktok_zernio_key_env) — مفيش خريطة أسماء بديلة بتخمّن على قنوات ليست بتاعتها.
MASTER_EMPIRE_CHANNELS = [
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
        "account_id": "6afdcf28c567c48b0ad52b99",
        "page_id": "1502696702921917",
        "seasons": [
            {
                "season_id": "S01",
                "title": "الموسم الأول: ممالك ما قبل الطوفان",
                "episodes_count": 30
            },
            {
                "season_id": "S02",
                "title": "الموسم الثاني: لعنات المعابد القديمة",
                "episodes_count": 30
            }
        ],
        "partitions": [
            "أساطير الحضارات المفقودة",
            "ملاحم الآلهة والملوك",
            "أسرار البرديات المحظورة"
        ],
        "playlists": [
            "سلسلة إرم ذات العماد وأطلانتس",
            "سلسلة أسرار الفراعنة والكهنة",
            "سلسلة كائنات الأساطير القديمة"
        ],
        "pair_id": 1,
        "twin_slug": "ch8_mythic_vault_en",
        "twin_channel_id": "fb_ch6_mythic_vault_en",
        "fb_page_name": "سرداب الأساطير"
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
        "supported_formats": [
            "shorts_vertical_9_16",
            "longform_horizontal_16_9"
        ],
        "camera_blocking_rules": [
            "Two-Shot dialogue framing showing speaking and reacting characters together",
            "Over-The-Shoulder (OTS) and Shot-Reverse-Shot cuts during heated exchanges",
            "Tight Reaction Close-Ups capturing fear, hesitation, and emotional tension",
            "Continuous spatial and actor continuity across every shot (zero random B-Roll)"
        ],
        "visual_style": "100_percent_photorealistic_live_action_character_driven_egyptian_drama_film_no_broll_no_cartoon",
        "theme": "character_driven_live_action_egyptian_paranormal_and_psychological_drama_film",
        "account_id": "6af64c1267d70b3f5a7f1092",
        "page_id": "1566173123242332",
        "seasons": [
            {
                "season_id": "S01",
                "title": "الموسم الأول: عهد السرداب وأسرار الفيلا (دراما حوارية عصرية)",
                "episodes_count": 30
            },
            {
                "season_id": "S02",
                "title": "الموسم الثاني: شفرات القصور القديمة والغرف المغلقة (أفلام قصيرة وطويلة)",
                "episodes_count": 30
            }
        ],
        "partitions": [
            "دراما الأبواب المغلقة وعهد السرداب",
            "حكايات الفيلات والقصور الأثرية التمثيلية",
            "تحقيقات الدكتور منصور ويحيى الحوارية"
        ],
        "playlists": [
            "ملحمة عهد السرداب الدرامية الكاملة (الأجزاء 1-15)",
            "سلسلة أفلام بين العوالم الواقعية",
            "سلسلة ليالي الغموض الدرامي الحي"
        ],
        "pair_id": 2,
        "twin_slug": "ch9_between_worlds_en",
        "twin_channel_id": "fb_ch7_between_worlds_en",
        "fb_page_name": "بين العوالم"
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
        "account_id": "6af64cad70aaae20bcd6cf27",
        "page_id": "1399731836565751",
        "seasons": [
            {
                "season_id": "S01",
                "title": "الموسم الأول: المدن الغارقة وآثار ما تحت البحر",
                "episodes_count": 30
            },
            {
                "season_id": "S02",
                "title": "الموسم الثاني: ألغاز الهندسة القديمة",
                "episodes_count": 30
            }
        ],
        "partitions": [
            "مدن غارقة تحت البحر",
            "ألغاز الهندسة والآثار",
            "سجلات التاريخ المنسي"
        ],
        "playlists": [
            "سلسلة مدينة هيراكليون وأسرار أبي قير",
            "سلسلة عجائب العالم القديم",
            "سلسلة الاكتشافات الأثرية المحظورة"
        ],
        "pair_id": 3,
        "twin_slug": "ch10_lost_epochs_en",
        "twin_channel_id": "fb_ch8_lost_epochs_en",
        "fb_page_name": "ذاكِـرة الأرض"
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
        "account_id": "6af64d29efd2b6c0405a4142",
        "page_id": "1484436684754611",
        "seasons": [
            {
                "season_id": "S01",
                "title": "الموسم الأول: أعظم ألغاز التاريخ والجيوش المفقودة",
                "episodes_count": 30
            },
            {
                "season_id": "S02",
                "title": "الموسم الثاني: المخطوطات المحظورة والأسرار التاريخية",
                "episodes_count": 30
            }
        ],
        "partitions": [
            "ألغاز التاريخ القديم والجيوش المفقودة",
            "المخطوطات السرية والآثار المحيرة",
            "وقائع تاريخية غامضة بلا تفسير"
        ],
        "playlists": [
            "سلسلة ألغاز التاريخ المحيرة (ملفات 1-30)",
            "سلسلة الجيوش والكنوز المفقودة عبر التاريخ",
            "سلسلة أسرار المخطوطات القديمة"
        ],
        "pair_id": 4,
        "twin_slug": "ch11_classified_files_en",
        "twin_channel_id": "fb_ch9_classified_files_en",
        "fb_page_name": "مَـلَـفّـات سِـرّيّـة"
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
        "account_id": "6af65549147a9f6777bc6b74",
        "page_id": "1528905610296230",
        "seasons": [
            {
                "season_id": "S01",
                "title": "الموسم الأول: مفارقات الزمن والفضاء السحيق",
                "episodes_count": 30
            },
            {
                "season_id": "S02",
                "title": "الموسم الثاني: مستقبل البشرية والأكوان الموازية",
                "episodes_count": 30
            }
        ],
        "partitions": [
            "الفضاء السحيق والكواكب الغريبة",
            "مفارقات السفر عبر الزمن",
            "الذكاء الاصطناعي والمستقبل البعيد"
        ],
        "playlists": [
            "سلسلة كوكب المحيط وتمدد الزمن",
            "سلسلة إشارات الفضاء الغامضة",
            "سلسلة الخيال العلمي الملحمي"
        ],
        "pair_id": 5,
        "twin_slug": "ch12_cosmic_code_en",
        "twin_channel_id": "fb_ch10_cosmic_code_en",
        "fb_page_name": "شـفـرة الـكـون"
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
        "account_id": "daftar_rawi_account",
        "page_id": "1514538728400958",
        "seasons": [
            {
                "season_id": "S01",
                "title": "الموسم الأول: روايات منتصف الليل والقصص الواقعية",
                "episodes_count": 30
            },
            {
                "season_id": "S02",
                "title": "الموسم الثاني: روائع القصص الخيالية والنفسية",
                "episodes_count": 30
            }
        ],
        "partitions": [
            "روايات واقعية مؤثرة",
            "قصص تشويق وغموض نفسي",
            "روايات خيالية ودرامية"
        ],
        "playlists": [
            "سلسلة نبطشية الفجر والقصص الواقعية",
            "سلسلة روايات دفتر راوي القصيرة",
            "سلسلة النهايات الصادمة"
        ],
        "pair_id": 6,
        "twin_slug": "ch13_storytellers_ledger_en",
        "twin_channel_id": "fb_ch11_storytellers_ledger_en",
        "fb_page_name": "دفتر راوي",
        "youtube_channel_id": "UCqvfe94d1DRzi-sUJ8hw-CA",
        "youtube_token_env": "YOUTUBE_REFRESH_TOKEN_CH6",
        "youtube_handle": "@daftarrawi",
        "tiktok_account_id": "6b0109d545f3a06044979b84",
        "tiktok_username": "@daftarrawi",
        "tiktok_zernio_key_env": "CH1_TIKTOK_ZERNIO_KEY"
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
        "supported_formats": [
            "shorts_vertical_9_16",
            "longform_horizontal_16_9"
        ],
        "visual_style": "100_percent_dark_realistic_investigative_documentary_fbi_files_forensic_evidence_maps_low_key_no_cartoon",
        "theme": "investigative_documentary_historical_mysteries_crimes_fbi_investigations_and_massive_heists",
        "account_id": "aldalil_alakhir_account",
        "page_id": "1401932096345522",
        "seasons": [
            {
                "season_id": "S01",
                "title": "الموسم الأول: تحقيقات الـ FBI السرية وأكبر السرقات في التاريخ",
                "episodes_count": 30
            },
            {
                "season_id": "S02",
                "title": "الموسم الثاني: ملفات الجرائم المستحيلة والألغاز التاريخية المحظورة",
                "episodes_count": 30
            }
        ],
        "partitions": [
            "تحقيقات FBI والسرقات الكبرى",
            "ملفات الجرائم والأدلة الجنائية",
            "ألغاز تاريخية ووثائق سرية"
        ],
        "playlists": [
            "سلسلة سرقة متحف بوسطن وأعظم السرقات (حلقات 1-30)",
            "سلسلة ملفات الـ FBI المفتوحة",
            "سلسلة الدليل الأخير الوثائقية"
        ],
        "pair_id": 7,
        "twin_slug": "ch14_the_final_clue_en",
        "twin_channel_id": "fb_ch12_the_final_clue_en",
        "fb_page_name": "الدليل الأخير",
        "youtube_channel_id": "UCDfm3uIqu4I2l73tzcEGOfg",
        "youtube_token_env": "YOUTUBE_REFRESH_TOKEN_CH7",
        "youtube_handle": "@eldalilelakhir",
        "tiktok_account_id": "6b010a62a3ec26568132acb5",
        "tiktok_username": "@eldalilelakheer",
        "tiktok_zernio_key_env": "CH2_TIKTOK_ZERNIO_KEY"
    },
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
        "account_id": "6afdcf28c567c48b0ad52b98",
        "page_id": "1439823825882075",
        "pair_id": 1,
        "twin_slug": "ch1_serdab_alasateer",
        "twin_channel_id": "fb_ch1_mythic_lore",
        "seasons": [
            {
                "season_id": "S01",
                "title": "Season 1: Kingdoms Before the Flood",
                "episodes_count": 30
            },
            {
                "season_id": "S02",
                "title": "Season 2: Curses of the Ancient Temples",
                "episodes_count": 30
            }
        ],
        "partitions": [
            "Myths of Lost Civilizations",
            "Epics of Gods & Kings",
            "Forbidden Ancient Scrolls"
        ],
        "playlists": [
            "Atlantis & The Pillars of Iram Series",
            "Secrets of the Pharaohs & High Priests",
            "Mythological Creatures Anthology"
        ],
        "fb_page_name": "Mythic Vault"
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
        "account_id": "6af64c1267d70b3f5a7f1091",
        "page_id": "1490712510790092",
        "pair_id": 2,
        "twin_slug": "ch2_bayn_alawalim",
        "twin_channel_id": "fb_ch2_between_worlds",
        "seasons": [
            {
                "season_id": "S01",
                "title": "Season 1: The Vault Covenant & Villa Mysteries (Live-Action Drama)",
                "episodes_count": 30
            },
            {
                "season_id": "S02",
                "title": "Season 2: Ciphers of the Old Mansions (Dramatic Series)",
                "episodes_count": 30
            }
        ],
        "partitions": [
            "The Vault Covenant Drama Series",
            "Mansion & Underground Mystery Films",
            "Interactive Character Investigations"
        ],
        "playlists": [
            "The Vault Covenant Full Drama Saga (Parts 1-15)",
            "Between Worlds Live-Action Short Films",
            "Midnight Paranormal Drama Series"
        ],
        "fb_page_name": "Between Worlds"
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
        "account_id": "6af64cac70aaae20bcd6cf26",
        "page_id": "1371258942748210",
        "pair_id": 3,
        "twin_slug": "ch3_zakirat_alard",
        "twin_channel_id": "fb_ch3_lost_epochs",
        "seasons": [
            {
                "season_id": "S01",
                "title": "Season 1: Sunken Cities & Underwater Relics",
                "episodes_count": 30
            },
            {
                "season_id": "S02",
                "title": "Season 2: Enigmas of Ancient Megalithic Engineering",
                "episodes_count": 30
            }
        ],
        "partitions": [
            "Sunken Underwater Cities",
            "Ancient Engineering Enigmas",
            "Chronicles of Forgotten History"
        ],
        "playlists": [
            "Heracleion & Sunken Metropolises Series",
            "Wonders of the Ancient World",
            "Forbidden Archaeological Discoveries"
        ],
        "fb_page_name": "Lost Epochs"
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
        "account_id": "6af64d28efd2b6c0405a4141",
        "page_id": "1365949939944203",
        "pair_id": 4,
        "twin_slug": "ch4_malafat_serriya",
        "twin_channel_id": "fb_ch4_classified_files",
        "seasons": [
            {
                "season_id": "S01",
                "title": "Season 1: Greatest Historical Enigmas & Vanished Armies",
                "episodes_count": 30
            },
            {
                "season_id": "S02",
                "title": "Season 2: Forbidden Manuscripts & Secret Dossiers",
                "episodes_count": 30
            }
        ],
        "partitions": [
            "Vanished Armies & Ancient Enigmas",
            "Classified Manuscripts & Baffling Relics",
            "Unexplained Historical Events"
        ],
        "playlists": [
            "Baffling Historical Mysteries (Files 1-30)",
            "Vanished Armies & Lost Treasures",
            "Secrets of Ancient Manuscripts"
        ],
        "fb_page_name": "Classified Files"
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
        "account_id": "6af65548147a9f6777bc6b73",
        "page_id": "1552746411247223",
        "pair_id": 5,
        "twin_slug": "ch5_shifrat_alkawn",
        "twin_channel_id": "fb_ch5_cosmic_code",
        "seasons": [
            {
                "season_id": "S01",
                "title": "Season 1: Time Paradoxes & Deep Space Anomalies",
                "episodes_count": 30
            },
            {
                "season_id": "S02",
                "title": "Season 2: Parallel Universes & The Future of Humanity",
                "episodes_count": 30
            }
        ],
        "partitions": [
            "Deep Space & Exoplanets",
            "Time Dilation & Paradoxes",
            "AI & Far-Future Civilizations"
        ],
        "playlists": [
            "Ocean Planets & Time Dilation Series",
            "Mysterious Deep Space Signals",
            "Epic Sci-Fi Anthology"
        ],
        "fb_page_name": "Cosmic Code"
    },
    {
        "id": "fb_ch11_storytellers_ledger_en",
        "channel_num": 13,
        "pair_id": 6,
        "twin_channel_id": "ch6_daftar_rawi",
        "slug": "ch13_storytellers_ledger_en",
        "folder": "13_Storytellers_Ledger",
        "name": "Velvet Tales",
        "lang": "en",
        "tagline": "Gripping Stories • Real & Fictional • Single-Narrator Dramatic Arc",
        "bio": "Captivating real and fictional stories across all genres told by a single consistent human narrator with dynamic emotional intensity.",
        "voice_style": "english_storyteller_dynamic_arc",
        "voice_model_id": "GEMINI_STUDIO_KORE_EN_US",
        "single_speaker_lock": True,
        "dynamic_emotion_envelope": True,
        "visual_style": "35mm_cinematic_novels_and_stories_all_genres",
        "theme": "novels_and_stories_real_and_fictional_all_genres",
        "account_id": "storytellers_ledger_account",
        "page_id": "1436197439584796",
        "seasons": [
            {
                "season_id": "S01",
                "title": "Season 1: Midnight Chronicles & True Stories",
                "episodes_count": 30
            },
            {
                "season_id": "S02",
                "title": "Season 2: Psychological Twists & Dramatic Tales",
                "episodes_count": 30
            }
        ],
        "partitions": [
            "True Emotional Chronicles",
            "Psychological Suspense Tales",
            "Dramatic Short Fiction"
        ],
        "playlists": [
            "The Dawn Shift & True Chronicles",
            "Storyteller's Ledger Short Films",
            "Shocking Endings Anthology"
        ],
        "twin_slug": "ch6_daftar_rawi",
        "fb_page_name": "Velvet Tales",
        "youtube_channel_id": "UCEWuB_e71JFYPVXzWbvZfVw",
        "youtube_token_env": "YOUTUBE_REFRESH_TOKEN_CH13",
        "youtube_handle": "@velvettalesclub",
        "tiktok_account_id": "6b010e0906a30b0ea8c82957",
        "tiktok_username": "@velvettalesclub",
        "tiktok_zernio_key_env": "CH3_TIKTOK_ZERNIO_KEY"
    },
    {
        "id": "fb_ch12_the_final_clue_en",
        "channel_num": 14,
        "pair_id": 7,
        "twin_channel_id": "ch7_aldalil_alakhir",
        "slug": "ch14_the_final_clue_en",
        "folder": "14_The_Final_Clue",
        "name": "Mindlock",
        "lang": "en",
        "tagline": "Dark Investigative Documentary • FBI Dossiers & Massive Heists • Unsolved Mysteries",
        "bio": "Dark realistic investigative documentaries covering FBI cold cases, impossible museum heists, forensic breakthroughs, and historical mysteries.",
        "voice_style": "english_investigative_detective_doc",
        "voice_model_id": "GEMINI_STUDIO_KORE_EN_US",
        "directing_mode": "DARK_REALISTIC_INVESTIGATIVE_DOCUMENTARY",
        "supported_formats": [
            "shorts_vertical_9_16",
            "longform_horizontal_16_9"
        ],
        "visual_style": "100_percent_dark_realistic_investigative_documentary_fbi_files_forensic_evidence_maps_low_key_no_cartoon",
        "theme": "investigative_documentary_historical_mysteries_crimes_fbi_investigations_and_massive_heists",
        "account_id": "the_final_clue_account",
        "page_id": "1557116124142151",
        "seasons": [
            {
                "season_id": "S01",
                "title": "Season 1: Classified FBI Dossiers & The Greatest Heists in History",
                "episodes_count": 30
            },
            {
                "season_id": "S02",
                "title": "Season 2: Impossible Forensic Cases & Locked Room Mysteries",
                "episodes_count": 30
            }
        ],
        "partitions": [
            "FBI Files & Mastermind Heists",
            "Forensic Evidence & Crime Scenes",
            "Historical Enigmas & Classified Documents"
        ],
        "playlists": [
            "The Boston Museum Heist & Iconic Robberies (Ep 1-30)",
            "Declassified FBI Cold Cases",
            "The Final Clue Documentary Series"
        ],
        "twin_slug": "ch7_aldalil_alakhir",
        "fb_page_name": "Mindlock",
        "youtube_channel_id": "UCHTZVuCmJOPGzGBGV9Jlx_g",
        "youtube_token_env": "YOUTUBE_REFRESH_TOKEN_CH14",
        "youtube_handle": "@mindlockcases",
        "tiktok_account_id": "6b010d8569dec8bf7030cd4a",
        "tiktok_username": "@mindlockcases",
        "tiktok_zernio_key_env": "CH4_TIKTOK_ZERNIO_KEY"
    }
]
