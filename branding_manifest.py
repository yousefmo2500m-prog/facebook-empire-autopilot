# -*- coding: utf-8 -*-
"""
خريطة البراندينج والربط المباشر المعتمدة رسمياً لـ 10 صفحات فيسبوك عبر Zernio API
"""

MASTER_EMPIRE_CHANNELS = [
    # ---------- القنوات العربية (5 قنوات) ----------
    {
        "id": "fb_ch1_mythic_lore",
        "folder": "01_سرداب_الأساطير",
        "name": "سِـرداب الأسـاطـيـر",
        "lang": "ar",
        "tagline": "قصص الأولين • ملاحم الآلهة القديمة • أساطير ما وراء الخيال",
        "bio": "قصص وملاحم أسطورية، خوارق الشعوب القديمة، وأسرار ما وراء التاريخ.",
        "voice_style": "egyptian_deep_storyteller",
        "theme": "ancient_myths_and_legends",
        "zernio_key_var": "ZERNIO_KEY_1",
        "account_id": "6afdcf28c567c48b0ad52b99",
        "page_id": "1502696702921917"
    },
    {
        "id": "fb_ch2_between_worlds",
        "folder": "02_بين_العوالم",
        "name": "بَـيـن الـعَـوالِـم",
        "lang": "ar",
        "tagline": "أغرب من الخيال • مفارقات صادمة • وثائقيات دقيقة واحدة",
        "bio": "قصص حقيقية مدهشة، مفارقات صادمة، وأغرب ما حدث في التاريخ والواقع بأسلوب وثائقي سريع ومكثف.",
        "voice_style": "mohy_documentary_fast_pacing",
        "theme": "stranger_than_fiction_and_shocking_paradoxes",
        "zernio_key_var": "ZERNIO_KEY_2",
        "account_id": "6af64c1267d70b3f5a7f1092",
        "page_id": "1566173123242332"
    },
    {
        "id": "fb_ch3_lost_epochs",
        "folder": "03_ذاكرة_الأرض",
        "name": "ذاكِـرة الأرض",
        "lang": "ar",
        "tagline": "رحلة في أعماق الماضي • حكايات التاريخ المنسية • أسرار الحضارات",
        "bio": "رحلة وثائقية في أعماق الماضي، حكايات التاريخ المجهولة، وبناء الحضارات الأولى.",
        "voice_style": "egyptian_documentary_anchor",
        "theme": "journey_into_the_past_and_civilizations",
        "zernio_key_var": "ZERNIO_KEY_3",
        "account_id": "6af64cad70aaae20bcd6cf27",
        "page_id": "1399731836565751"
    },
    {
        "id": "fb_ch4_classified_files",
        "folder": "04_ملفات_سرية",
        "name": "مَـلَـفّـات سِـرّيّـة",
        "lang": "ar",
        "tagline": "وثائق محظورة • حقائق حُجبت عن العالم • ألغاز لا يفسرها منطق",
        "bio": "وثائق محظورة، أسرار العالم الخفية، وظواهر غامضة تتخطى حدود المنطق.",
        "voice_style": "egyptian_dark_investigator",
        "theme": "declassified_mysteries_and_anomalies",
        "zernio_key_var": "ZERNIO_KEY_4",
        "account_id": "6af64d29efd2b6c0405a4142",
        "page_id": "1484436684754611"
    },
    {
        "id": "fb_ch5_cosmic_code",
        "folder": "05_شفرة_الكون",
        "name": "شـفـرة الـكـون",
        "lang": "ar",
        "tagline": "فيزياء الثقوب الدودية • كائنات الأبعاد العليا • أسرار الفضاء السحيق",
        "bio": "رحلة في أعماق الخيال العلمي، بوابات الزمان، وشفرات الكون المجهولة.",
        "voice_style": "egyptian_scifi_cinematic",
        "theme": "deep_space_cosmic_scifi",
        "zernio_key_var": "ZERNIO_KEY_5",
        "account_id": "6af65549147a9f6777bc6b74",
        "page_id": "1528905610296230"
    },

    # ---------- القنوات الإنجليزية (5 قنوات High-RPM Tier-1) ----------
    {
        "id": "fb_ch6_mythic_vault_en",
        "folder": "06_Mythic_Vault",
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
        "folder": "07_Between_Worlds",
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
        "folder": "08_Lost_Epochs",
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
        "folder": "09_Classified_Files",
        "name": "Classified Files",
        "lang": "en",
        "tagline": "Declassified Secrets • Global Conspiracies • Unexplained Phenomena",
        "bio": "Declassified intelligence dossiers, high-strangeness anomalies, and forbidden global enigmas.",
        "voice_style": "english_noir_investigator",
        "theme": "declassified_mysteries_and_anomalies",
        "zernio_key_var": "ZERNIO_KEY_4",
        "account_id": "6af64d28efd2b6c0405a4141",
        "page_id": "1365949939944203"
    },
    {
        "id": "fb_ch10_cosmic_code_en",
        "folder": "10_Cosmic_Code",
        "name": "Cosmic Code",
        "lang": "en",
        "tagline": "Deep Space Sci-Fi • Wormholes & Quantum Anomalies • Alien Tech",
        "bio": "Exploring the boundaries of theoretical physics, extraterrestrial megastructures, and cosmic enigmas.",
        "voice_style": "english_scifi_futuristic",
        "theme": "deep_space_cosmic_scifi",
        "zernio_key_var": "ZERNIO_KEY_5",
        "account_id": "6af65548147a9f6777bc6b73",
        "page_id": "1552746411247223"
    }
]
