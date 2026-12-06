# -*- coding: utf-8 -*-
"""
V10.1 Master Scripts & Scene-Locked Audio Synthesizer for All 7 Arabic Channels
- 100% Pure Egyptian Colloquial Storytelling (عامية مصرية صافية تشد من أول ثانية)
- 10 Fast-Paced Scenes per Short (~4.5s - 5.3s per scene = ~48s - 53s Total Short Duration)
- 100% Real-Time 1.0x Moving Video Alignment (Native 5s I2V clips match ~4.8s scene audio with zero slow-mo or freeze!)
- 100% Consistent Human Studio Voices via Fish Audio S3 Trained Models (Zero mid-video voice changes)
"""
import os
import sys
import json
import subprocess
from pathlib import Path

sys.path.insert(0, "/home/user/facebook-empire-autopilot")
import _env_loader
from voice_studio import synthesize_character_speech, _get_mp3_duration, _get_ffmpeg_bin
from youtube_agent_skills_ar import HookScorerEngine, TitlePackagerEngine, ArabicConstitutionalSlopFilter

WORK_DIR = Path("/var/tmp/v10_work")
WORK_DIR.mkdir(parents=True, exist_ok=True)
FFMPEG_BIN = _get_ffmpeg_bin()

CHANNELS_V10 = [
    # =========================================================================
    # 1. سِـرداب الأسـاطـيـر (مستوحاة من «دفتر ومفكرة - عاطف إبراهيم @d.m007»: ما وراء الجدار الجليدي ومدينة العمالقة)
    # =========================================================================
    {
        "channel_num": 1,
        "slug": "ch1_serdab_alasateer",
        "out_name": "ch1_serdab_alasateer_pilot.mp4",
        "channel_id": "fb_ch1_mythic_lore",
        "channel_name": "سِـرداب الأسـاطـيـر",
        "hook_badge": "سِـرداب الأسـاطـيـر • ما وراء الجدار الجليدي",
        "title": "البحّار اللي عدّى الجدار الجليدي سنة 1829 وشاف مدينة العمالقة بعيونه!",
        "default_voice_role": "atef_narrator",
        "scenes": [
            {
                "shot_number": 1,
                "voice_role": "atef_narrator",
                "dialogue": "عارف قصة البحّار اللي عدّى الجدار الجليدي بالمركب وشاف عالم تاني بعيونه؟!",
                "foley_sfx": "wind_storm",
                "visual_prompt": "Epic cinematic 35mm live-action shot of an 1829 wooden Norwegian sailing ship approaching a colossal towering 500-foot glacial ice wall in the Arctic ocean, swirling snow, dramatic golden-blue light, 8k photorealistic"
            },
            {
                "shot_number": 2,
                "voice_role": "atef_narrator",
                "dialogue": "سنة ألف وتمنمية تسعة وعشرين، أولاف يانسن وأبوه دخلوا عاصفة تلج والبوصلة اتجننت!",
                "foley_sfx": "radar_sonar",
                "visual_prompt": "Extreme close-up of a weathered brass nautical compass spinning wildly in the gloved hands of a bearded 19th-century Norwegian sailor on a snow-covered wooden deck, raging blizzard, 35mm film grain"
            },
            {
                "shot_number": 3,
                "voice_role": "atef_narrator",
                "dialogue": "فجأة الجبل الجليدي اتفتح عن ممر دافي، وظهرت فوقهم شمس تانية منورة جوف الأرض!",
                "foley_sfx": "ancient_reverb",
                "visual_prompt": "Breathtaking cinematic wide shot of the wooden sailboat emerging from a giant ice cavern into a lush green subterranean world illuminated by a glowing warm amber smoky inner sun in the sky, volumetric god rays, 8k"
            },
            {
                "shot_number": 4,
                "voice_role": "atef_narrator",
                "dialogue": "أولاف كتب في مذكراته إنهم شافوا غابات شجرها أطول من ناطحات السحاب!",
                "foley_sfx": "echo_steps",
                "visual_prompt": "Cinematic tracking shot from the wooden boat looking up at colossal prehistoric redwood trees towering into golden mist, giant glowing botanical plants along the riverbank, photorealistic live-action 35mm"
            },
            {
                "shot_number": 5,
                "voice_role": "atef_narrator",
                "dialogue": "والصدمة لما قربت منهم سفينة ضخمة، ونزل منها عمالقة طولهم أربعة متر لابسين دهب!",
                "foley_sfx": "bronze_reveal",
                "visual_prompt": "Dramatic low-angle 35mm shot of two 12-foot tall noble bearded giant men in ornate woven gold tunics standing on a massive golden barge, looking down calmly at the tiny Norwegian sailor, hyper-detailed faces"
            },
            {
                "shot_number": 6,
                "voice_role": "atef_narrator",
                "dialogue": "العمالقة خدوهم لمدينتهم الأسطورية أغارثا، قصور كاملة مبنية بسبايك الدهب والمرمر!",
                "foley_sfx": "chimes_treasure",
                "visual_prompt": "Jaw-dropping wide cinematic shot of a magnificent ancient city of gleaming gold domes and white marble colonnades built into green terraced mountains under a warm bronze sky, photorealistic 8k cinema"
            },
            {
                "shot_number": 7,
                "voice_role": "atef_narrator",
                "dialogue": "ملكهم قال لأولاف إنهم بيعيشوا تلتمية سنة، وإنهم سابوا سطح الأرض قبل الطوفان!",
                "foley_sfx": "stone_slide",
                "visual_prompt": "Close-up 85mm portrait of the wise ancient Giant High Priest with piercing golden-amber eyes and white beard holding a glowing crystal tablet inside a grand marble hall, cinematic volumetric lighting"
            },
            {
                "shot_number": 8,
                "voice_role": "atef_narrator",
                "dialogue": "وهما راجعين من فتحة القطب الجنوبي، جبل تلج انهار على المركب وأبوه غرق!",
                "foley_sfx": "rock_collapse",
                "visual_prompt": "Intense action shot of a massive Antarctic iceberg collapsing into dark freezing ocean waves, smashing the wooden sailboat as young Olaf clings to a floating wooden mast in terror, dramatic spray"
            },
            {
                "shot_number": 9,
                "voice_role": "atef_narrator",
                "dialogue": "ولما أولاف رجع وحكى اللي شافه، حبسوه في مستشفى المجانين تمنية وعشرين سنة!",
                "foley_sfx": "portal_slam",
                "visual_prompt": "Cinematic moody shot of an elderly Olaf Jansen sitting inside a dark 19th-century stone asylum cell with iron bars, frantically drawing maps of the inner earth and golden city on aged parchment by candlelight"
            },
            {
                "shot_number": 10,
                "voice_role": "atef_narrator",
                "dialogue": "قبل موته سلّم الخرايط السرية.. تفتكروا فعلاً فيه عالم ورا الجدار الجليدي؟ اشترك دلوقتي!",
                "foley_sfx": "panic_heartbeat",
                "visual_prompt": "Extreme close-up of trembling old hands handing over a leather-bound secret diary and a golden compass with strange runes to a writer across a wooden table, warm dramatic rim lighting, 35mm film"
            }
        ]
    },

    # =========================================================================
    # 2. بَـيـن الـعَـوالِـم (فيلم سينمائي أصلي جديد متعدد الممثلين على مدرسة محيي أبوزيد — ليس تكراراً لوعد برياس!)
    # =========================================================================
    {
        "channel_num": 2,
        "slug": "ch2_bayn_alawalim",
        "out_name": "ch2_bayn_alawalim_waad_beryas_pilot.mp4",
        "channel_id": "fb_ch2_between_worlds",
        "channel_name": "بَـيـن الـعَـوالِـم",
        "hook_badge": "بَـيـن الـعَـوالِـم • فيلم المراية الملعونة",
        "title": "كسروا قفل الأوضة المقفولة من 40 سنة في بيت جدهم.. واللي ظهر في المراية صدمهم!",
        "default_voice_role": "mohy_narrator",
        "scenes": [
            {
                "shot_number": 1,
                "character_name": "الراوي",
                "voice_role": "mohy_narrator",
                "dialogue": "في بيت الجد القديم بالمنيا، أوضة مقفولة بقفل حديد من أربعين سنة والوصية حذرتهم يفتحوها!",
                "foley_sfx": "door_creak",
                "visual_prompt": "RAW 35mm live-action Egyptian cinema shot of a dark eerie hallway in an old Upper Egyptian brick house at night, heavy rusty iron padlock and chains on a carved wooden door, flickering kerosene lantern light"
            },
            {
                "shot_number": 2,
                "character_name": "ماجد",
                "voice_role": "young_hero",
                "dialogue": "وسّع يا محسن هات العتلة! أنا مش مصدق الخرافات دي وهفتح الأوضة الليلة!",
                "foley_sfx": "stone_slide",
                "visual_prompt": "Medium 35mm live-action shot of a determined young Egyptian man Majed in a dark jacket gripping a heavy iron crowbar, prying open the rusty padlock on the old wooden door while sparks and dust fly"
            },
            {
                "shot_number": 3,
                "character_name": "الحاجة",
                "voice_role": "el_hagga_mother",
                "dialogue": "يا ماجد يابني ارجع! عمك دخل الأوضة دي زمان، وسمعنا صرخته واختفى للأبد!",
                "foley_sfx": "panic_heartbeat",
                "visual_prompt": "Close-up 85mm live-action portrait of an elderly terrified Egyptian mother in a black headscarf standing at the top of wooden stairs, tears in her wide eyes, pleading with trembling hands in warm lantern light"
            },
            {
                "shot_number": 4,
                "character_name": "الراوي",
                "voice_role": "mohy_narrator",
                "dialogue": "القفل اتكسر والباب اتفتح.. وفي نص الأوضة لقوا مراية نحاس طويلة متغطية بقماشة سودا!",
                "foley_sfx": "bronze_reveal",
                "visual_prompt": "Cinematic POV tracking shot entering a dusty cobweb-filled room where a tall antique brass-framed standing mirror sits alone in the center, black velvet cloth sliding off the glass in dim amber light"
            },
            {
                "shot_number": 5,
                "character_name": "محسن",
                "voice_role": "mohsen_investigator",
                "dialogue": "استنى يا ماجد متقربش! إحنا واقفين قدام المراية أهو.. ليه خيالنا مش طالع فيها؟!",
                "foley_sfx": "radar_sonar",
                "visual_prompt": "Over-the-shoulder 35mm live-action shot of two shocked young Egyptian men holding a bright lantern in front of the antique brass mirror, but the mirror glass shows an empty dark room with zero reflection of them"
            },
            {
                "shot_number": 6,
                "character_name": "ماجد",
                "voice_role": "young_hero",
                "dialogue": "إيه ده؟! يا محسن فيه دخان إسود جوه الإزاز، وفيه راجل غريب بيبصلنا من جوه!",
                "foley_sfx": "electric_zap",
                "visual_prompt": "Extreme close-up of Majed's terrified sweating face as eerie golden light from the mirror reflects in his wide eyes, dark smoke swirling inside the mirror glass in the foreground"
            },
            {
                "shot_number": 7,
                "character_name": "حارس المراية",
                "voice_role": "entity",
                "dialogue": "أربعين سنة محبوس ورا الإزاز.. طالما فتحتوا الباب، واحد منكم هيدخل مكاني الليلة!",
                "foley_sfx": "ancient_reverb",
                "visual_prompt": "Terrifying 35mm live-action close-up of a sinister ancient sorcerer with glowing amber eyes and carved bronze talisman emerging right up against the inside of the cracked mirror glass, pressing a pale hand on the glass"
            },
            {
                "shot_number": 8,
                "character_name": "الشيخ عبد الصمد",
                "voice_role": "sheikh_abdel_samad",
                "dialogue": "اكسروا الإزاز واخرجوا فوراً! دي مش مراية يا ولاد، ده محبس رصد قديم بيسحب الروح!",
                "foley_sfx": "thunder_rumble",
                "visual_prompt": "Dynamic medium shot of an elderly Upper Egyptian Sheikh in a traditional galabeya and white turban rushing into the doorway holding a glowing brass lantern high, shouting urgently as wind whips the room"
            },
            {
                "shot_number": 9,
                "character_name": "محسن",
                "voice_role": "mohsen_investigator",
                "dialogue": "إلحقني يا شيخ عبد الصمد! إيد ماجد غرقت جوه إزاز المراية ومش عارف أشدها!",
                "foley_sfx": "rock_collapse",
                "visual_prompt": "High-tension dramatic action shot of Majed's hand sinking halfway through the rippling liquid-like glass of the brass mirror while Mohsen grabs his shoulder trying desperately to pull him back, sparks flying"
            },
            {
                "shot_number": 10,
                "character_name": "الراوي",
                "voice_role": "mohy_narrator",
                "dialogue": "وفجأة ماجد اتسحب جوه المراية وبقى بيخبط من ورا الإزاز! اشترك واستنى الجزء التاني!",
                "foley_sfx": "portal_slam",
                "visual_prompt": "Shocking final cliffhanger shot illuminated by a flashlight beam: Majed is trapped inside the mirror glass pounding his hands from the inside while Mohsen and the Sheikh stare in horror, 35mm cinema masterpiece"
            }
        ]
    },

    # =========================================================================
    # 3. ذَاكِـرَة الأَرض (حقائق تاريخية وأثرية موثقة ومؤكدة 100%: كمبيوتر أنتيكيثيرا الغارق من 2000 سنة)
    # =========================================================================
    {
        "channel_num": 3,
        "slug": "ch3_zakirat_alard",
        "out_name": "ch3_zakirat_alard_pilot.mp4",
        "channel_id": "fb_ch3_lost_epochs",
        "channel_name": "ذَاكِـرَة الأَرض",
        "hook_badge": "ذَاكِـرَة الأَرض • أقدم كمبيوتر في التاريخ",
        "title": "غواصين لقوا صندوق متكلس في سفينة غرقانة من 2000 سنة.. ولما صوروه بالأشعة صدم العالم!",
        "default_voice_role": "lost_epochs_narrator",
        "scenes": [
            {
                "shot_number": 1,
                "voice_role": "lost_epochs_narrator",
                "dialogue": "تخيّل إن أقدم كمبيوتر في التاريخ اتصنع من ألفين سنة، وغواصين لقوه في قاع البحر!",
                "foley_sfx": "radar_sonar",
                "visual_prompt": "Stunning 35mm underwater cinematic shot of an ancient Greek bronze geared mechanism glowing faintly among amphora jars in a 2000-year-old sunken Roman shipwreck on the deep blue seabed, sunbeams piercing water"
            },
            {
                "shot_number": 2,
                "voice_role": "lost_epochs_narrator",
                "dialogue": "سنة ألف وتسعمية وواحد، غواصين يونانيين نزلوا عمق خمسين متر ولقوا سفينة رومانية غرقانة!",
                "foley_sfx": "heavy_diesel",
                "visual_prompt": "Authentic historical 1901 underwater shot of a diver in a vintage brass helmet and canvas diving suit walking across the seabed discovering giant marble statues and bronze relics in a sunken galley, 8k"
            },
            {
                "shot_number": 3,
                "voice_role": "lost_epochs_narrator",
                "dialogue": "وسط التماثيل، طلعوا كتلة برونز متكلسة قد صندوق الجزم، وافتكروها مجرد حتة معدن مصدية!",
                "foley_sfx": "stone_slide",
                "visual_prompt": "Close-up cinematic shot on the wooden deck of a ship as wet hands place a heavily corroded green-patina bronze block encrusted with sea shells onto a wooden crate under bright Mediterranean sunlight"
            },
            {
                "shot_number": 4,
                "voice_role": "lost_epochs_narrator",
                "dialogue": "في متحف أثينا، الكتلة اتشققت لوحدها، والعلماء لمحوا جواها تروس برونز بدقة مستحيلة!",
                "foley_sfx": "bronze_reveal",
                "visual_prompt": "Macro 85mm close-up inside the Athens National Museum showing the corroded bronze artifact splitting open to reveal intricate interlocking triangular bronze gear teeth and Greek astronomical inscriptions"
            },
            {
                "shot_number": 5,
                "voice_role": "lost_epochs_narrator",
                "dialogue": "لما فحصوا القطعة بأحدث جهاز أشعة مقطعية تلاتية الأبعاد، القاعة كلها سكتت من الذهول!",
                "foley_sfx": "electric_zap",
                "visual_prompt": "High-tech laboratory scene where archaeologists and physicists watch a glowing 3D X-ray CT scan hologram on a large monitor revealing 30 complex nested bronze gears inside the ancient artifact"
            },
            {
                "shot_number": 6,
                "voice_role": "lost_epochs_narrator",
                "dialogue": "الأشعة كشفت تلاتين ترس برونزي متعشقين بدقة المليمتر، قبل اختراع الساعات بألف وخمسمية سنة!",
                "foley_sfx": "chimes_treasure",
                "visual_prompt": "Hyper-detailed cinematic macro shot of a reconstructed gleaming gold and bronze Antikythera mechanism with 30 interlocking precision gears rotating smoothly in unison, dramatic rim lighting"
            },
            {
                "shot_number": 7,
                "voice_role": "lost_epochs_narrator",
                "dialogue": "الجهاز ده لما تلف إيده، بيحسب مكان الشمس والقمر وبيحدد ساعة الكسوف بالثانية!",
                "foley_sfx": "ancient_reverb",
                "visual_prompt": "Close-up of a hand turning the side crank of the bronze astronomical computer as concentric golden dials and pointers spin to align with a miniature silver moon and golden sun sphere"
            },
            {
                "shot_number": 8,
                "voice_role": "lost_epochs_narrator",
                "dialogue": "الأبحاث التاريخية المؤكدة ربطت المعجزة دي بالعالم العبقري أرشميدس قبل غرق السفينة الرومانية!",
                "foley_sfx": "echo_steps",
                "visual_prompt": "Epic historical 35mm shot of ancient mathematician Archimedes with white beard in a candlelit Syracuse workshop calibrating the gleaming bronze gear mechanism with brass dividers, Roman ships outside window"
            },
            {
                "shot_number": 9,
                "voice_role": "lost_epochs_narrator",
                "dialogue": "تخيّل لو التكنولوجيا دي مضاعتش في البحر، كان زمان البشر وصلوا المريخ من قرون!",
                "foley_sfx": "thunder_rumble",
                "visual_prompt": "Cinematic visual transition from the spinning ancient bronze gears of Antikythera morphing into a giant orbital space station above Earth, breathtaking golden-blue cinematic lighting, 8k"
            },
            {
                "shot_number": 10,
                "voice_role": "lost_epochs_narrator",
                "dialogue": "الآلة الأصلية معروضة النهارده في متحف أثينا.. تفتكر كام سر تاني غرق؟ اشترك في ذاكرة الأرض!",
                "foley_sfx": "portal_slam",
                "visual_prompt": "Dramatic museum showcase shot of the authentic Antikythera fragments glowing under a spotlight inside bulletproof glass in the National Archaeological Museum of Athens, visitors watching in awe"
            }
        ]
    },

    # =========================================================================
    # 4. مَـلَـفّـات سِـرِّيَّـة (أخطر ملف مخابراتي حقيقي في تاريخ الـ FBI: لغز الخاطف الشبح دي بي كوبر)
    # =========================================================================
    {
        "channel_num": 4,
        "slug": "ch4_malafat_serriya",
        "out_name": "ch4_malafat_serriya_pilot.mp4",
        "channel_id": "fb_ch4_classified_files",
        "channel_name": "مَـلَـفّـات سِـرِّيَّـة",
        "hook_badge": "مَـلَـفّـات سِـرِّيَّـة • قضية الـ FBI المستحيلة",
        "title": "الراجل الوحيد اللي خدع المخابرات الأمريكية ونط من طيارة بوينج بـ 200 ألف دولار واختفى للأبد!",
        "default_voice_role": "classified_narrator",
        "scenes": [
            {
                "shot_number": 1,
                "voice_role": "classified_narrator",
                "dialogue": "راجل لابس بدلة شيك ونضارة سودا ركب طيارة بوينج، ونفّذ أجرأ عملية في تاريخ أمريكا!",
                "foley_sfx": "radar_sonar",
                "visual_prompt": "Ultra-sharp 1971 neo-noir 35mm cinema shot of a mysterious calm man in a dark tailored suit, black tie, and dark sunglasses sitting in a Boeing 727 passenger cabin at night, holding a briefcase"
            },
            {
                "shot_number": 2,
                "voice_role": "classified_narrator",
                "dialogue": "في نوفمبر سنة واحد وسبعين، الراكب دان كوبر فتح شنطته وورّى المضيفة أصابع ديناميت!",
                "foley_sfx": "electric_zap",
                "visual_prompt": "Extreme close-up over the shoulder inside the dim airplane cabin as the man opens his black leather briefcase a few inches, revealing red dynamite sticks wired to a battery and a handwritten note"
            },
            {
                "shot_number": 3,
                "voice_role": "classified_narrator",
                "dialogue": "طلب ميتين ألف دولار كاش وأربع براشوتات عشان المباحث متفكرش تديله براشوت بايظ!",
                "foley_sfx": "echo_steps",
                "visual_prompt": "Cinematic night shot on the rain-slicked tarmac of Seattle Airport where FBI agents in trench coats urgently load four military parachutes and a canvas bag of cash bundles toward the Boeing 727"
            },
            {
                "shot_number": 4,
                "voice_role": "classified_narrator",
                "dialogue": "أول ما استلم الفلوس في سياتل، نزّل كل الركاب بسلام وأمر الطيار يطير بسرعة بطيئة!",
                "foley_sfx": "heavy_diesel",
                "visual_prompt": "Dramatic exterior night shot of the Boeing 727 taking off into a violent thunderstorm over forested mountains, red anti-collision lights flashing against wet clouds, 35mm anamorphic lens"
            },
            {
                "shot_number": 5,
                "voice_role": "classified_narrator",
                "dialogue": "فوق جبال واشنطن وفي نص عاصفة رعدية، فتح السلم الخلفي للطيارة ونط في الضلمة!",
                "foley_sfx": "thunder_rumble",
                "visual_prompt": "Jaw-dropping cinematic action shot from inside the open rear ventral airstair of the Boeing 727 in flight: the man in the dark suit and sunglasses leaps backward into howling rain and lightning"
            },
            {
                "shot_number": 6,
                "voice_role": "classified_narrator",
                "dialogue": "طيارتين حربيتين كانوا ورا الطيارة، بس لا شافوه وهو نازل ولا الرادار لقط أثره!",
                "foley_sfx": "wind_storm",
                "visual_prompt": "Cinematic cockpit view from a US Air Force F-106 fighter jet flying through blinding black storm clouds at night, green radar screen pulsing with zero target contact"
            },
            {
                "shot_number": 7,
                "voice_role": "classified_narrator",
                "dialogue": "المباحث الفيدرالية نزلت ألفين جندي يمشطوا الغابة، ومالقوش لا جثة ولا براشوت ولا دولار!",
                "foley_sfx": "stone_slide",
                "visual_prompt": "Wide cinematic morning shot of hundreds of FBI agents and soldiers marching in a line through dense misty pine forests in Washington state, searching the muddy ground with flashlights"
            },
            {
                "shot_number": 8,
                "voice_role": "classified_narrator",
                "dialogue": "بعد تسع سنين، طفل بيحفر على شط نهر كولومبيا لقى تلات رزم من فلوس كوبر!",
                "foley_sfx": "bronze_reveal",
                "visual_prompt": "Close-up 35mm shot on a misty sandy riverbank as a young boy uncovers three weathered rotting bundles of twenty-dollar bills tied with rubber bands buried in wet sand"
            },
            {
                "shot_number": 9,
                "voice_role": "classified_narrator",
                "dialogue": "وعلى الكرافتة اللي سابها في الطيارة، لقوا جزيئات تيتانيوم نادرة من مصانع الطيارات السرية!",
                "foley_sfx": "chimes_treasure",
                "visual_prompt": "Forensic crime lab macro shot of a black clip-on tie under an electron microscope glowing with metallic titanium particles on a high-resolution forensic monitor"
            },
            {
                "shot_number": 10,
                "voice_role": "classified_narrator",
                "dialogue": "الـ FBI قفل الملف بعد خمسة وأربعين سنة فشل.. تفتكروا عاش ولا مات؟ اشترك في ملفات سرية!",
                "foley_sfx": "portal_slam",
                "visual_prompt": "Moody cinematic shot of an FBI agent stamping CLOSED in red ink on a thick aged NORJAK D.B. Cooper classified dossier folder inside a dimly lit archive vault, 8k"
            }
        ]
    },

    # =========================================================================
    # 5. شَـفـرَة الـكَـون (خيال علمي مبهر للعين + معلومات تصدم العقل: ماذا لو اقتربت من كوكب ميلر والثقب الأسود جارجانتوا؟!)
    # =========================================================================
    {
        "channel_num": 5,
        "slug": "ch5_shifrat_alkawn",
        "out_name": "ch5_shifrat_alkawn_pilot.mp4",
        "channel_id": "fb_ch5_cosmic_code",
        "channel_name": "شَـفـرَة الـكَـون",
        "hook_badge": "شَـفـرَة الـكَـون • فخ الزمن في الفضاء",
        "title": "تخيّل لو نزلت على الكوكب ده ساعة واحدة بس.. هترجع الأرض تلاقي كل اللي تعرفهم كبروا 7 سنين!",
        "default_voice_role": "cosmic_narrator",
        "scenes": [
            {
                "shot_number": 1,
                "voice_role": "cosmic_narrator",
                "dialogue": "تخيّل لو نزلت على كوكب ساعة واحدة بس، وترجع الأرض تلاقي سبع سنين عدّت على أهلك!",
                "foley_sfx": "ancient_reverb",
                "visual_prompt": "Jaw-dropping IMAX 70mm sci-fi shot of a sleek white spacecraft hovering above a shimmering water planet while a colossal glowing golden-orange black hole with a warped accretion disk fills the entire sky, 8k"
            },
            {
                "shot_number": 2,
                "voice_role": "cosmic_narrator",
                "dialogue": "ده مش خيال، دي فيزياء أينشتاين: الجاذبية العملاقة جنب الثقوب السودا بتضغط الوقت وتبطأه!",
                "foley_sfx": "radar_sonar",
                "visual_prompt": "Stunning visual spectacle of a glowing neon-blue 3D spacetime grid bending deeply downward beneath a blazing supermassive black hole as floating golden pocket watches slow down near the core"
            },
            {
                "shot_number": 3,
                "voice_role": "cosmic_narrator",
                "dialogue": "لو واقف على كوكب بيلف جنب ثقب أسود عملاق، كل ثانية في ساعتك بتساوي يوم كامل على الأرض!",
                "foley_sfx": "electric_zap",
                "visual_prompt": "Extreme close-up of an astronaut's wrist computer in shallow water ticking one slow second while a holographic projection of Earth in the visor spins rapidly through seasons and years"
            },
            {
                "shot_number": 4,
                "voice_role": "cosmic_narrator",
                "dialogue": "يعني لو قعدت هناك تلات ساعات وبصيت بالتلسكوب، هتشوف واحد وعشرين سنة بتجري على الأرض!",
                "foley_sfx": "wind_storm",
                "visual_prompt": "Astronaut standing knee-deep in mirror-like alien ocean looking through a high-tech binocular visor at a brilliant blue wormhole showing fast-forwarding city lights on Earth"
            },
            {
                "shot_number": 5,
                "voice_role": "cosmic_narrator",
                "dialogue": "والأخطر إن جاذبية الثقب الأسود بتعمل على الكوكب ده أمواج مية أطول من برج خليفة بمرتين!",
                "foley_sfx": "thunder_rumble",
                "visual_prompt": "Colossal 4000-foot high vertical wall of ocean water rising like a mountain range in front of a tiny astronaut and ranger spacecraft under the blazing golden light of the black hole, IMAX 8k"
            },
            {
                "shot_number": 6,
                "voice_role": "cosmic_narrator",
                "dialogue": "ولو قربت بمركبتك ولمست خط اللاعودة اللي اسمه أفق الحدث، الفيزياء كلها بتتكسر فوراً!",
                "foley_sfx": "heavy_diesel",
                "visual_prompt": "POV from inside a spacecraft cockpit diving straight into the blinding golden-white photon ring of a supermassive black hole, starlight stretching into brilliant rainbow streaks"
            },
            {
                "shot_number": 7,
                "voice_role": "cosmic_narrator",
                "dialogue": "اللي بيراقبك من بعيد هيشوف مركبتك اتجمدت على حافة الثقب الأسود لملايين السنين!",
                "foley_sfx": "bronze_reveal",
                "visual_prompt": "Surreal cosmic shot of a spacecraft frozen like a glowing amber hologram right at the curved dark edge of the event horizon while gravitational light rings swirl around it"
            },
            {
                "shot_number": 8,
                "voice_role": "cosmic_narrator",
                "dialogue": "أما إنت لو بصيت وراك، هتشوف مستقبل الكون ومليارات السنين الجاية بتومض في غمضة عين!",
                "foley_sfx": "chimes_treasure",
                "visual_prompt": "Close-up of the astronaut's helmet visor reflecting millions of galaxies colliding, stars exploding into supernovas in a dazzling kaleidoscope of violet and gold light"
            },
            {
                "shot_number": 9,
                "voice_role": "cosmic_narrator",
                "dialogue": "ولما ترجع الأرض وإنت لسه شاب عندك تلاتين سنة، هتلاقي ابنك بقى عجوز عنده تمانين سنة!",
                "foley_sfx": "panic_heartbeat",
                "visual_prompt": "Emotional cinematic 35mm live-action shot of a young 30-year-old astronaut in a dusty flight suit hugging his 80-year-old white-haired son in a sunlit bedroom, tears rolling down their faces"
            },
            {
                "shot_number": 10,
                "voice_role": "cosmic_narrator",
                "dialogue": "قولي بصراحة: لو جاتلك فرصة تركب المركبة دي وتشوف المستقبل.. هتوافق؟ اشترك في شفرة الكون!",
                "foley_sfx": "portal_slam",
                "visual_prompt": "Epic final shot of the lone astronaut standing on a cliff at night looking up at a glowing wormhole portal in the starry sky above Cairo, dramatic cinematic lighting, 8k"
            }
        ]
    },

    # =========================================================================
    # 6. دَفـتَـر رَاوي (@daftarrawi) — تشويق وخيال درامي خاطف على خط آخر شورتس القناة + صوت حكواتي مصري ثابت 100%!
    # =========================================================================
    {
        "channel_num": 6,
        "slug": "ch6_daftar_rawi",
        "out_name": "ch6_daftar_rawi_pilot.mp4",
        "channel_id": "ch6_daftar_rawi",
        "channel_name": "دَفـتَـر رَاوي",
        "hook_badge": "دَفـتَـر رَاوي • لغز مريض الساعة 3 الفجر",
        "title": "دكتور طوارئ استقبل مريض بينزف الساعة 3 الفجر.. ولما كشف وشه لقى نفسه هو اللي على السرير!",
        "default_voice_role": "mohy_basyouni",
        "scenes": [
            {
                "shot_number": 1,
                "voice_role": "mohy_basyouni",
                "dialogue": "الساعة تلاتة الفجر في الطوارئ، الدكتور حسن شال الملاية عن وش مريض بينزف، واتسمر مكانه!",
                "foley_sfx": "panic_heartbeat",
                "visual_prompt": "High-tension 35mm live-action Egyptian thriller shot inside a hospital emergency room at 3 AM, a young Egyptian doctor in green scrubs pulls back a sheet on a gurney and freezes in utter shock, dramatic cyan-amber lighting"
            },
            {
                "shot_number": 2,
                "voice_role": "mohy_basyouni",
                "dialogue": "المريض اللي نايم على التروللي كان هو الدكتور حسن نفسه بالحرف، بنفس ملامحه ونفس البالطو!",
                "foley_sfx": "electric_zap",
                "visual_prompt": "Jaw-dropping split perspective 35mm close-up: Doctor Hassan staring down in terror at his exact identical twin self lying unconscious on the hospital stretcher wearing the exact same bloodstained coat"
            },
            {
                "shot_number": 3,
                "voice_role": "mohy_basyouni",
                "dialogue": "فتّش في جيب المريض بـرعب، فلقى بطاقته هو وتقرير وفاة في حادثة الساعة تلاتة وربع الفجر!",
                "foley_sfx": "radar_sonar",
                "visual_prompt": "Extreme close-up of trembling gloved hands holding a stamped medical death certificate reading 03:15 AM alongside the doctor's own Egyptian ID card under harsh hospital fluorescent light"
            },
            {
                "shot_number": 4,
                "voice_role": "mohy_basyouni",
                "dialogue": "حسن بص في ساعة الحيطة لقاها تلاتة وعشرة بالظبط.. يعني فاضل خمس دقايق على ميعاد موته!",
                "foley_sfx": "echo_steps",
                "visual_prompt": "Dramatic low-angle close-up of a glowing digital hospital wall clock ticking to 03:10 AM while Doctor Hassan stares up at it in cold sweat, blurred emergency lights flashing behind him"
            },
            {
                "shot_number": 5,
                "voice_role": "mohy_basyouni",
                "dialogue": "فجأة المريض فتح عينه ومسك إيده بقوة وقاله: اوعى تركب عربيتك الليلة، الفرامل مقطوعة!",
                "foley_sfx": "bronze_reveal",
                "visual_prompt": "Intense close-up shot of the injured doppelganger on the stretcher suddenly snapping his eyes open and grabbing Doctor Hassan's wrist tightly, whispering a desperate warning"
            },
            {
                "shot_number": 6,
                "voice_role": "mohy_basyouni",
                "dialogue": "وفي نفس الثانية جهاز القلب صفر، ولما الممرضة دخلت لقوا السرير فاضي تماماً والمريض اختفى!",
                "foley_sfx": "thunder_rumble",
                "visual_prompt": "Shocking cinematic wide shot of the emergency room as the heart monitor flatlines with a red light, Doctor Hassan points to the bed in panic, but the stretcher is completely empty with clean white sheets"
            },
            {
                "shot_number": 7,
                "voice_role": "mohy_basyouni",
                "dialogue": "حسن جري على جراج المستشفى ونزل تحت عربيته بالكشاف، فلقى سلك الفرامل مقطوع بمشرط حاد!",
                "foley_sfx": "stone_slide",
                "visual_prompt": "Dark underground hospital parking garage shot: Doctor Hassan kneeling with his smartphone flashlight shining under his black sedan car, revealing a cleanly sliced brake line dripping dark fluid onto concrete"
            },
            {
                "shot_number": 8,
                "voice_role": "mohy_basyouni",
                "dialogue": "وقبل ما يقوم سمع خطوات وراه في الضلمة، ولمح شخص ملثم ماسك مشرط ومستنيه يركب!",
                "foley_sfx": "heavy_diesel",
                "visual_prompt": "Suspenseful 35mm noir shot in the dim concrete parking garage: a shadowy hooded figure holding a glinting surgical scalpel standing behind a concrete pillar as car headlights reflect in the puddle"
            },
            {
                "shot_number": 9,
                "voice_role": "mohy_basyouni",
                "dialogue": "قفل على نفسه أوضة الأمن وبلغ الشرطة، ولما بص في الساعه لقاها عدت تلاتة وربع ونجا!",
                "foley_sfx": "chimes_treasure",
                "visual_prompt": "Cinematic shot through security room glass as red and blue police lights flash in the garage outside while Doctor Hassan looks down at the crumpled paper in his hand at 03:16 AM"
            },
            {
                "shot_number": 10,
                "voice_role": "mohy_basyouni",
                "dialogue": "نسخته رجعت في الزمن خمس دقايق عشان تنقذه من الموت! لو مكانه هتعمل إيه؟ اشترك في دفتر راوي!",
                "foley_sfx": "portal_slam",
                "visual_prompt": "Atmospheric final close-up of Doctor Hassan standing under the hospital entrance rain at night looking at his own reflection in a wet glass door, cinematic 35mm masterpiece"
            }
        ]
    },

    # =========================================================================
    # 7. الـدَّلِـيـل الأَخِـيـر (@eldalilelakhir) — قضية تحقيق جنائي ولغز تاريخي حقيقي موثق + صوت محقق مصري ثابت 100%!
    # =========================================================================
    {
        "channel_num": 7,
        "slug": "ch7_aldalil_alakhir",
        "out_name": "ch7_aldalil_alakhir_pilot.mp4",
        "channel_id": "ch7_aldalil_alakhir",
        "channel_name": "الـدَّلِـيـل الأَخِـيـر",
        "hook_badge": "الـدَّلِـيـل الأَخِـيـر • قضية المنارة الحقيقية",
        "title": "منارة مقفولة من جوه في نص المحيط.. الأكل سخن والساعة وقفت عند 2:15 بس الـ 3 حراس اختفوا!",
        "default_voice_role": "mohsen_investigator",
        "scenes": [
            {
                "shot_number": 1,
                "voice_role": "mohsen_investigator",
                "dialogue": "تخيّل منارة مقفولة من جوه في نص المحيط، الأكل على الترابيزة بس الحراس التلاتة اتبخروا!",
                "foley_sfx": "wind_storm",
                "visual_prompt": "Dramatic 35mm live-action shot of the isolated stone Flannan Isles lighthouse perched on a jagged black cliff surrounded by crashing grey Atlantic ocean waves under ominous storm clouds, 8k"
            },
            {
                "shot_number": 2,
                "voice_role": "mohsen_investigator",
                "dialogue": "دي قضية جزيرة إيلين مور الحقيقية سنة ألف وتسعمية، لما السفن لقت نور المنارة مطفي فجأة!",
                "foley_sfx": "radar_sonar",
                "visual_prompt": "Cinematic night shot from the deck of a 1900 steamship in rough seas looking through brass binoculars at the dark unlit lighthouse tower silhouette on the rocky island"
            },
            {
                "shot_number": 3,
                "voice_role": "mohsen_investigator",
                "dialogue": "سفينة الإمداد وصلت وضربت صفارات الإنذار، بس محدش من الحراس التلاتة طلع يستقبلهم!",
                "foley_sfx": "thunder_rumble",
                "visual_prompt": "Tense cinematic shot of rescue sailors in dark oilskin coats landing a wooden rowboat on wet slippery rocks at the base of the cliff while a red distress flare burns in the grey sky"
            },
            {
                "shot_number": 4,
                "voice_role": "mohsen_investigator",
                "dialogue": "لما كسروا الباب ودخلوا المطبخ، لقوا الأكل جاهز والكرسي مقلوب كأن صاحبه نط فجأة!",
                "foley_sfx": "door_creak",
                "visual_prompt": "Forensic 35mm interior shot of the dim lighthouse kitchen: untouched plates of meat and potatoes on a wooden table, an overturned wooden chair on the stone floor, cold lantern hanging above"
            },
            {
                "shot_number": 5,
                "voice_role": "mohsen_investigator",
                "dialogue": "الدليل الجنائي التاني صدمهم: ساعة الحيطة كانت واقفة عند اتنين وربع بالظبط!",
                "foley_sfx": "echo_steps",
                "visual_prompt": "Extreme close-up of an antique brass pendulum wall clock inside the stone lighthouse stopped dead at 2:15, cobwebs and sea mist in the air, dramatic sidelight"
            },
            {
                "shot_number": 6,
                "voice_role": "mohsen_investigator",
                "dialogue": "وعند الشماعة جنب الباب، لقوا معطف مطر واحد متعلق واتنين مختفيين في البرد القارس!",
                "foley_sfx": "bronze_reveal",
                "visual_prompt": "Close-up investigative shot of three iron wall hooks by the heavy lighthouse door where only a single yellow waterproof oilskin coat hangs alone, two hooks empty"
            },
            {
                "shot_number": 7,
                "voice_role": "mohsen_investigator",
                "dialogue": "يعني الحارس التالت جري في التلج من غير معطفه عشان يلحق زمايله في لحظة مرعبة!",
                "foley_sfx": "panic_heartbeat",
                "visual_prompt": "Dramatic cinematic shot of a lone lighthouse keeper in a white wool sweater without a coat running frantically down steep wet stone cliff steps in howling wind and sea spray"
            },
            {
                "shot_number": 8,
                "voice_role": "mohsen_investigator",
                "dialogue": "في دفتر اليوميات، الحارس كتب إن عاصفة مرعبة مشافوش زيها بتضرب الجزيرة والكل بيبكي!",
                "foley_sfx": "stone_slide",
                "visual_prompt": "Macro close-up of the investigator's gloved hands holding open the leather lighthouse logbook by lantern light, handwritten ink entries trembling on the page"
            },
            {
                "shot_number": 9,
                "voice_role": "mohsen_investigator",
                "dialogue": "بس الصدمة إن سجلات الأرصاد أكدت إن البحر كان هادي تماماً ومكنش فيه أي عاصفة!",
                "foley_sfx": "electric_zap",
                "visual_prompt": "Eerie wide shot of the lighthouse standing under a completely calm mirror-flat ocean and still sky while an ominous localized dark fog bank engulfs only the top of the rock"
            },
            {
                "shot_number": 10,
                "voice_role": "mohsen_investigator",
                "dialogue": "أمال إيه العاصفة اللي شافوها لوحدهم قبل ما يختفوا؟ اكتب تحليلك واشترك في الدليل الأخير!",
                "foley_sfx": "portal_slam",
                "visual_prompt": "Cinematic final shot of the investigator standing on the high iron balcony of the lighthouse looking down at the swirling dark ocean abyss, 35mm mystery film still"
            }
        ]
    }
]

def run_v10_scripts_and_voices():
    from voice_studio import CHARACTER_VOICE_MODELS, MODEL_OWNER_KEY_ENV
    CHARACTER_VOICE_MODELS["mohy_basyouni"] = "3e499bb8443f4740a1a7febe46e9c63b"
    MODEL_OWNER_KEY_ENV["3e499bb8443f4740a1a7febe46e9c63b"] = "FISH_KEY_1"

    for ch in CHANNELS_V10:
        slug = ch["slug"]
        ch_dir = WORK_DIR / slug
        ch_dir.mkdir(parents=True, exist_ok=True)
        # Remove old long voice files from V10.0
        for old_f in ch_dir.glob("*.mp3"):
            old_f.unlink(missing_ok=True)

        print(f"\n=======================================================")
        print(f"🎙️ [{ch['channel_num']}/7] Synthesizing Tight Scene-Locked Voices: {ch['channel_name']} ({slug})")
        print(f"=======================================================")

        first_hook = ch["scenes"][0]["dialogue"]
        hook_res = HookScorerEngine.score_hook(first_hook, channel_id=slug)
        title_res = TitlePackagerEngine.package_titles(ch["title"], ch["channel_name"], ch["hook_badge"])
        full_text = " ".join(s["dialogue"] for s in ch["scenes"])
        qa_res = ArabicConstitutionalSlopFilter.audit_script(slug, full_text)
        ch["skills_audit"] = {
            "hook_score": hook_res,
            "title_audit": title_res,
            "script_qa": qa_res
        }
        print(f"  [Skills Audit] Hook={hook_res.get('grade')} ({hook_res.get('total_score')}/100) | Title={title_res.get('winner_score')}/100 | QA={qa_res.get('passed')}")

        scene_mp3s = []
        curr_time = 0.0
        pause_sec = 0.08
        silence_p = ch_dir / "_pause_80ms.mp3"
        subprocess.run([
            FFMPEG_BIN, "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
            "-t", f"{pause_sec}", "-c:a", "libmp3lame", "-b:a", "192k", str(silence_p)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        for idx, sc in enumerate(ch["scenes"]):
            role = sc.get("voice_role") or ch["default_voice_role"]
            raw_mp3 = ch_dir / f"scene_voice_{idx:02d}_{role}_raw.mp3"
            clean_mp3 = ch_dir / f"scene_voice_{idx:02d}_{role}.mp3"

            synthesize_character_speech(
                text=sc["dialogue"],
                out_mp3=raw_mp3,
                role=role,
                lang="ar",
                call_idx=idx
            )
            # Apply yt-edit/deadair skill + crisp natural 1.08x storytelling tempo
            subprocess.run([
                FFMPEG_BIN, "-y", "-i", str(raw_mp3),
                "-af", "silenceremove=start_periods=1:start_duration=0.03:start_threshold=-35dB:stop_periods=-1:stop_duration=0.14:stop_threshold=-35dB,atempo=1.08",
                "-c:a", "libmp3lame", "-b:a", "192k", str(clean_mp3)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            raw_mp3.unlink(missing_ok=True)

            dur = _get_mp3_duration(clean_mp3)
            extra = pause_sec if idx < len(ch["scenes"]) - 1 else 0.0
            sc["audio_duration"] = round(dur + extra, 3)
            sc["start_sec"] = round(curr_time, 3)
            sc["end_sec"] = round(curr_time + dur + extra, 3)
            curr_time += dur + extra
            scene_mp3s.append(clean_mp3)
            print(f"  ✓ Scene {idx+1:02d} [{role}]: {sc['audio_duration']:.2f}s ({sc['start_sec']:.2f}s -> {sc['end_sec']:.2f}s)")

        concat_txt = ch_dir / "voice_concat.txt"
        with open(concat_txt, "w", encoding="utf-8") as f:
            for idx, p in enumerate(scene_mp3s):
                f.write(f"file '{p.resolve()}'\n")
                if idx < len(scene_mp3s) - 1:
                    f.write(f"file '{silence_p.resolve()}'\n")

        master_voice = ch_dir / f"{slug}_master_speech.mp3"
        subprocess.run([
            FFMPEG_BIN, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-c:a", "libmp3lame", "-b:a", "192k", str(master_voice)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        total_dur = _get_mp3_duration(master_voice)
        ch["total_audio_duration"] = round(total_dur, 2)
        ch["master_voice_path"] = str(master_voice)
        print(f"🎯 [{slug}] Total Master Voice Duration: {total_dur:.2f}s across 10 scenes (avg {total_dur/10:.2f}s/cut)!")

    out_json = WORK_DIR / "v10_channels_timed_manifest.json"
    out_json.write_text(json.dumps(CHANNELS_V10, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n✅ Saved V10.1 Timed Manifest to {out_json}")

if __name__ == "__main__":
    run_v10_scripts_and_voices()
