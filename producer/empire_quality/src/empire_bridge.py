# -*- coding: utf-8 -*-
"""
EMPIRE BRIDGE — يربط الـ producer (الرندر الحقيقي) بخط الأتمتة في المستودع.

لماذا هذا الملف:
  خط `run_facebook_empire.py` كان ينتج كل القنوات بمقاس واحد وتايم لاين واحد (لقطة ثابتة
  لكل مشهد)، والـ producer الجديد (`produce.py`) يعرف يعمل صوتاً متعدد الشخصيات + تايم لاين
  سينمائي. هنا نوحّد الاثنين:

  1) `CHANNEL_MAP` — هوية كل قناة من الـ 14 (القنوات الـ7 × لغتين) بصيغة producer:
     طاقم أصوات + مِكس + لوحة ألوان + لقطات. العربية والإنجليزية لكل زوج تأخذ **بصمة مختلفة**
     (سرعة/طبقة/مزاج صوتي/لقطات) حتى لا يكون التوأم الإنجليزي نسخة مترجمة.
  2) `story_from_empire()` — يحوّل قصة `story_brain` (scenes/dialogue) إلى صيغة producer
     (vo/plates/speaker) دون فقدان أي نص.
  3) `run_channels()` — يشغّل الـ producer لعدد من القنوات بالتوازي/التتابع ويكتب تقريراً.

لا يحتاج أي مفتاح: edge-tts + لقطات محلية + ffmpeg.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

CFG_PATH = ROOT / "config" / "channels.json"

# مِكس صوتي إنجليزي: أنظف وأسرع قليلاً وأقل دفئاً من العربي (نفس رموز PPL المصرية لكن بنبرة مختلفة)
MIX_PRESETS = {
    "warm_folk": "highpass=f=75,equalizer=f=220:t=q:w=1.1:g=2.4,equalizer=f=3200:t=q:w=1.4:g=1.6",
    "cold_archive": "highpass=f=110,equalizer=f=2800:t=q:w=1.2:g=2.5,equalizer=f=120:t=q:w=1.0:g=-1.5",
    "warm_folk_en": "highpass=f=85,equalizer=f=250:t=q:w=1.0:g=1.8,equalizer=f=4000:t=q:w=1.4:g=1.2",
    "cold_archive_en": "highpass=f=120,equalizer=f=3100:t=q:w=1.2:g=2.2,equalizer=f=140:t=q:w=1.0:g=-1.2",
}

EN_VOICE_M = "en-US-GuyNeural"
EN_VOICE_F = "en-US-AriaNeural"

# ── بصمة كل قناة: (صوت/سرعة/طبقة) لكل دور + مِكس + لوحة ألوان + لقطات ──
CHANNEL_MAP: Dict[str, Dict[str, Any]] = {
    # 1) سرداب الأساطير — أسطوري، أصوات عميقة، نحاسي
    "ch1_serdab_alasateer": {
        "name": "سِـرداب الأسـاطـيـر", "lang": "ar-EG", "niche": "أساطير وخوارق الحضارات القديمة",
        "brand_line": "سرداب الأساطير",
        "cast": {
            "narrator": {"voice": "ar-EG-ShakirNeural", "rate": "-8%", "pitch": "-12Hz", "label": "الراوي"},
            "hero": {"voice": "ar-EG-ShakirNeural", "rate": "+4%", "pitch": "+10Hz", "label": "البطل"},
            "elder": {"voice": "ar-EG-ShakirNeural", "rate": "-16%", "pitch": "-30Hz", "label": "الشيخ"},
            "female": {"voice": "ar-EG-SalmaNeural", "rate": "-4%", "pitch": "-8Hz", "label": "الكاهنة"},
        },
        "cast_order": ["narrator", "elder", "narrator", "hero", "narrator", "female", "narrator", "elder"],
        "mix": {"pitch_hz": -18, "eq": "warm_folk", "tempo": 1.0},
        "palette": ["#0b0a08", "#d4a12a"],
        "plates": ["station", "corridor", "tickets", "train_night", "suitcase", "guard"],
    },
    # 2) بين العوالم — درامي، تبادل سريع، بنفسجي
    "ch2_bayn_alawalim": {
        "name": "بَـيـن الـعَـوالِـم", "lang": "ar-EG", "niche": "حكايات ما بين الحياة والموت",
        "brand_line": "بين العوالم",
        "cast": {
            "narrator": {"voice": "ar-EG-ShakirNeural", "rate": "-2%", "pitch": "-6Hz", "label": "الراوي"},
            "hero": {"voice": "ar-EG-ShakirNeural", "rate": "+8%", "pitch": "+22Hz", "label": "الشاب"},
            "elder": {"voice": "ar-EG-ShakirNeural", "rate": "-14%", "pitch": "-24Hz", "label": "العجوز"},
            "female": {"voice": "ar-EG-SalmaNeural", "rate": "+4%", "pitch": "+8Hz", "label": "البنت"},
        },
        "cast_order": ["narrator", "hero", "female", "hero", "narrator", "elder", "female", "hero"],
        "mix": {"pitch_hz": -6, "eq": "cold_archive", "tempo": 1.02},
        "palette": ["#0a0812", "#9b7be0"],
        "plates": ["corridor", "guard", "suitcase", "station", "tickets", "train_night"],
    },
    # 3) ذاكرة الأرض — وثائقي أرضي، إيقاع بطيء، أخضر ترابي
    "ch3_zakirat_alard": {
        "name": "ذَاكِـرَة الأَرض", "lang": "ar-EG", "niche": "تاريخ وأماكن وأحداث منسية",
        "brand_line": "ذاكرة الأرض",
        "cast": {
            "narrator": {"voice": "ar-EG-ShakirNeural", "rate": "-10%", "pitch": "-14Hz", "label": "الراوي"},
            "hero": {"voice": "ar-EG-ShakirNeural", "rate": "+2%", "pitch": "+6Hz", "label": "الشاهد"},
            "elder": {"voice": "ar-EG-ShakirNeural", "rate": "-18%", "pitch": "-32Hz", "label": "القفال"},
            "female": {"voice": "ar-EG-SalmaNeural", "rate": "-6%", "pitch": "-10Hz", "label": "الأم"},
        },
        "cast_order": ["narrator", "narrator", "hero", "narrator", "elder", "narrator", "female", "narrator"],
        "mix": {"pitch_hz": -12, "eq": "warm_folk", "tempo": 0.98},
        "palette": ["#0a0f0b", "#8fae5a"],
        "plates": ["station", "train_night", "suitcase", "guard", "corridor", "tickets"],
    },
    # 4) ملفات سرية — محقق جاف، إيقاع سريع، أحمر
    "ch4_malafat_serriya": {
        "name": "مَـلَـفّـات سِـرِّيَّـة", "lang": "ar-EG", "niche": "ملفات وتحقيقات ومحاضر رسمية",
        "brand_line": "ملفات سرية",
        "cast": {
            "narrator": {"voice": "ar-EG-ShakirNeural", "rate": "+2%", "pitch": "-10Hz", "label": "المحقق"},
            "hero": {"voice": "ar-EG-ShakirNeural", "rate": "+10%", "pitch": "+16Hz", "label": "المخبر"},
            "elder": {"voice": "ar-EG-ShakirNeural", "rate": "-10%", "pitch": "-26Hz", "label": "المصدر"},
            "female": {"voice": "ar-EG-SalmaNeural", "rate": "+6%", "pitch": "+4Hz", "label": "المحققة"},
        },
        "cast_order": ["narrator", "hero", "narrator", "female", "narrator", "elder", "hero", "narrator"],
        "mix": {"pitch_hz": -10, "eq": "cold_archive", "tempo": 1.04},
        "palette": ["#0d0708", "#d9534f"],
        "plates": ["newspaper", "guard", "radio", "corridor", "tickets", "suitcase"],
    },
    # 5) شفرة الكون — علمي، نبرة هادئة واسعة، أزرق سماوي
    "ch5_shifrat_alkawn": {
        "name": "شَـفـرَة الـكَـون", "lang": "ar-EG", "niche": "علم وأسرار كونية",
        "brand_line": "شفرة الكون",
        "cast": {
            "narrator": {"voice": "ar-EG-ShakirNeural", "rate": "-6%", "pitch": "-4Hz", "label": "الراوي"},
            "hero": {"voice": "ar-EG-ShakirNeural", "rate": "+4%", "pitch": "+12Hz", "label": "العالم"},
            "elder": {"voice": "ar-EG-ShakirNeural", "rate": "-14%", "pitch": "-22Hz", "label": "البروفيسور"},
            "female": {"voice": "ar-EG-SalmaNeural", "rate": "+2%", "pitch": "+6Hz", "label": "الباحثة"},
        },
        "cast_order": ["narrator", "hero", "narrator", "female", "narrator", "elder", "narrator", "hero"],
        "mix": {"pitch_hz": -8, "eq": "cold_archive", "tempo": 0.97},
        "palette": ["#050a12", "#4aa3ff"],
        "plates": ["glacier", "aircraft", "radio", "wreck", "cockpit", "newspaper"],
    },
    # 6) دفتر راوي — حكايات شعبية، دافئ (منفّذ ومختبر)
    "ch6_daftar_rawi": {
        "name": "دَفـتَـر رَاوي", "lang": "ar-EG", "niche": "حكايات شعبية مصرية متواترة",
        "brand_line": "دفتر راوي",
        "cast": {
            "narrator": {"voice": "ar-EG-ShakirNeural", "rate": "-4%", "pitch": "+0Hz", "label": "الراوي"},
            "hero": {"voice": "ar-EG-ShakirNeural", "rate": "+6%", "pitch": "+20Hz", "label": "الشاب"},
            "elder": {"voice": "ar-EG-ShakirNeural", "rate": "-12%", "pitch": "-25Hz", "label": "القفال"},
            "female": {"voice": "ar-EG-SalmaNeural", "rate": "+2%", "pitch": "+0Hz", "label": "الست"},
        },
        "cast_order": ["narrator", "narrator", "elder", "narrator", "hero", "narrator", "female", "narrator"],
        "mix": {"pitch_hz": -10, "eq": "warm_folk", "tempo": 1.0},
        "palette": ["#0a0f12", "#e0a040"],
        "plates": ["train_night", "station", "guard", "corridor", "suitcase", "tickets"],
    },
    # 7) الدليل الأخير — تحقيق وثائقي بارد (منفّذ ومختبر)
    "ch7_aldalil_alakhir": {
        "name": "الـدَّلِـيـل الأَخِـيـر", "lang": "ar-EG", "niche": "تحقيقات وثائقية وألغاز حقيقية",
        "brand_line": "الدليل الأخير",
        "cast": {
            "narrator": {"voice": "ar-EG-ShakirNeural", "rate": "+0%", "pitch": "-14Hz", "label": "المحقق"},
            "hero": {"voice": "ar-EG-ShakirNeural", "rate": "+8%", "pitch": "+14Hz", "label": "الطيار"},
            "elder": {"voice": "ar-EG-ShakirNeural", "rate": "-14%", "pitch": "-30Hz", "label": "المصدر"},
            "female": {"voice": "ar-EG-SalmaNeural", "rate": "-2%", "pitch": "-6Hz", "label": "المراسلة"},
        },
        "cast_order": ["narrator", "hero", "narrator", "elder", "narrator", "female", "narrator", "hero"],
        "mix": {"pitch_hz": -14, "eq": "cold_archive", "tempo": 1.0},
        "palette": ["#060b0f", "#7fb6cf"],
        "plates": ["aircraft", "radio", "glacier", "newspaper", "cockpit", "wreck"],
    },
    # ── التوائم الإنجليزية: محتوى أصلي بنبرة مختلفة + مِكس إنجليزي + لقطات مختلفة الترتيب ──
    "ch8_mythic_vault_en": {
        "name": "Mythic Vault", "lang": "en-US", "niche": "ancient myths & lost civilisations",
        "brand_line": "MYTHIC VAULT",
        "cast": {
            "narrator": {"voice": EN_VOICE_M, "rate": "-6%", "pitch": "-10Hz", "label": "Narrator"},
            "hero": {"voice": EN_VOICE_M, "rate": "+6%", "pitch": "+14Hz", "label": "Witness"},
            "elder": {"voice": EN_VOICE_M, "rate": "-14%", "pitch": "-28Hz", "label": "Keeper"},
            "female": {"voice": EN_VOICE_F, "rate": "+2%", "pitch": "+6Hz", "label": "Oracle"},
        },
        "cast_order": ["narrator", "elder", "narrator", "hero", "narrator", "female", "narrator", "hero"],
        "mix": {"pitch_hz": -8, "eq": "warm_folk_en", "tempo": 1.0},
        "palette": ["#0b0a08", "#c9a227"],
        "plates": ["corridor", "station", "tickets", "suitcase", "train_night", "guard"],
    },
    "ch9_between_worlds_en": {
        "name": "Between Worlds", "lang": "en-US", "niche": "stories from the edge of life and death",
        "brand_line": "BETWEEN WORLDS",
        "cast": {
            "narrator": {"voice": EN_VOICE_M, "rate": "-2%", "pitch": "-5Hz", "label": "Narrator"},
            "hero": {"voice": EN_VOICE_M, "rate": "+9%", "pitch": "+20Hz", "label": "Hero"},
            "elder": {"voice": EN_VOICE_M, "rate": "-13%", "pitch": "-22Hz", "label": "Old Man"},
            "female": {"voice": EN_VOICE_F, "rate": "+5%", "pitch": "+10Hz", "label": "Girl"},
        },
        "cast_order": ["narrator", "hero", "female", "hero", "narrator", "elder", "narrator", "hero"],
        "mix": {"pitch_hz": -4, "eq": "cold_archive_en", "tempo": 1.02},
        "palette": ["#0a0812", "#a98bea"],
        "plates": ["guard", "corridor", "tickets", "station", "suitcase", "train_night"],
    },
    "ch10_lost_epochs_en": {
        "name": "Lost Epochs", "lang": "en-US", "niche": "forgotten history and places",
        "brand_line": "LOST EPOCHS",
        "cast": {
            "narrator": {"voice": EN_VOICE_M, "rate": "-9%", "pitch": "-12Hz", "label": "Narrator"},
            "hero": {"voice": EN_VOICE_M, "rate": "+3%", "pitch": "+8Hz", "label": "Witness"},
            "elder": {"voice": EN_VOICE_M, "rate": "-17%", "pitch": "-30Hz", "label": "Keeper"},
            "female": {"voice": EN_VOICE_F, "rate": "-5%", "pitch": "-8Hz", "label": "Mother"},
        },
        "cast_order": ["narrator", "narrator", "hero", "narrator", "elder", "narrator", "female", "narrator"],
        "mix": {"pitch_hz": -10, "eq": "warm_folk_en", "tempo": 0.98},
        "palette": ["#0a0f0b", "#93b25e"],
        "plates": ["train_night", "station", "guard", "suitcase", "corridor", "tickets"],
    },
    "ch11_classified_files_en": {
        "name": "Classified Files", "lang": "en-US", "niche": "case files and official records",
        "brand_line": "CLASSIFIED FILES",
        "cast": {
            "narrator": {"voice": EN_VOICE_M, "rate": "+3%", "pitch": "-9Hz", "label": "Investigator"},
            "hero": {"voice": EN_VOICE_M, "rate": "+11%", "pitch": "+16Hz", "label": "Agent"},
            "elder": {"voice": EN_VOICE_M, "rate": "-10%", "pitch": "-25Hz", "label": "Source"},
            "female": {"voice": EN_VOICE_F, "rate": "+7%", "pitch": "+5Hz", "label": "Analyst"},
        },
        "cast_order": ["narrator", "hero", "narrator", "female", "narrator", "elder", "hero", "narrator"],
        "mix": {"pitch_hz": -9, "eq": "cold_archive_en", "tempo": 1.04},
        "palette": ["#0d0708", "#e05a56"],
        "plates": ["newspaper", "radio", "guard", "corridor", "tickets", "suitcase"],
    },
    "ch12_cosmic_code_en": {
        "name": "Cosmic Code", "lang": "en-US", "niche": "science and cosmic mysteries",
        "brand_line": "COSMIC CODE",
        "cast": {
            "narrator": {"voice": EN_VOICE_M, "rate": "-5%", "pitch": "-3Hz", "label": "Narrator"},
            "hero": {"voice": EN_VOICE_M, "rate": "+5%", "pitch": "+12Hz", "label": "Scientist"},
            "elder": {"voice": EN_VOICE_M, "rate": "-13%", "pitch": "-20Hz", "label": "Professor"},
            "female": {"voice": EN_VOICE_F, "rate": "+3%", "pitch": "+7Hz", "label": "Researcher"},
        },
        "cast_order": ["narrator", "hero", "narrator", "female", "narrator", "elder", "narrator", "hero"],
        "mix": {"pitch_hz": -6, "eq": "cold_archive_en", "tempo": 0.97},
        "palette": ["#050a12", "#5bb0ff"],
        "plates": ["glacier", "cockpit", "radio", "wreck", "aircraft", "newspaper"],
    },
    "ch13_storytellers_ledger_en": {
        "name": "Velvet Tales", "lang": "en-US", "niche": "folk tales and handed-down stories",
        "brand_line": "VELVET TALES",
        "cast": {
            "narrator": {"voice": EN_VOICE_M, "rate": "-4%", "pitch": "+1Hz", "label": "Storyteller"},
            "hero": {"voice": EN_VOICE_M, "rate": "+7%", "pitch": "+18Hz", "label": "Young Man"},
            "elder": {"voice": EN_VOICE_M, "rate": "-12%", "pitch": "-24Hz", "label": "Lock Keeper"},
            "female": {"voice": EN_VOICE_F, "rate": "+3%", "pitch": "+2Hz", "label": "The Woman"},
        },
        "cast_order": ["narrator", "narrator", "elder", "narrator", "hero", "narrator", "female", "narrator"],
        "mix": {"pitch_hz": -8, "eq": "warm_folk_en", "tempo": 1.0},
        "palette": ["#0a0f12", "#d8a95a"],
        "plates": ["station", "suitcase", "train_night", "tickets", "guard", "corridor"],
    },
    "ch14_the_final_clue_en": {
        "name": "Mindlock", "lang": "en-US", "niche": "documentary investigations and real puzzles",
        "brand_line": "MINDLOCK",
        "cast": {
            "narrator": {"voice": EN_VOICE_M, "rate": "+1%", "pitch": "-13Hz", "label": "Investigator"},
            "hero": {"voice": EN_VOICE_M, "rate": "+9%", "pitch": "+13Hz", "label": "Pilot"},
            "elder": {"voice": EN_VOICE_M, "rate": "-15%", "pitch": "-28Hz", "label": "Source"},
            "female": {"voice": EN_VOICE_F, "rate": "-1%", "pitch": "-6Hz", "label": "Correspondent"},
        },
        "cast_order": ["narrator", "hero", "narrator", "elder", "narrator", "female", "narrator", "hero"],
        "mix": {"pitch_hz": -13, "eq": "cold_archive_en", "tempo": 1.01},
        "palette": ["#060b0f", "#8cc3da"],
        "plates": ["cockpit", "wreck", "aircraft", "glacier", "newspaper", "radio"],
    },
}


def load_config() -> Dict[str, Any]:
    """config/channels.json + القنوات الـ14 المضافة (بلا تكرار)."""
    cfg = json.loads(CFG_PATH.read_text(encoding="utf-8"))
    cfg.setdefault("channels", {})
    cfg.setdefault("mix_presets", {}).update(MIX_PRESETS)
    for slug, data in CHANNEL_MAP.items():
        cfg["channels"].setdefault(slug, data)
    return cfg


def save_config() -> Path:
    cfg = load_config()
    CFG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    return CFG_PATH


def story_from_empire(story: Dict[str, Any], channel_slug: str, story_id: str = "") -> Dict[str, Any]:
    """يحوّل قصة story_brain → صيغة producer. لا يختلق نصاً: كل مشهد = dialogue الأصلي."""
    ch = load_config()["channels"][channel_slug]
    plates = ch["plates"]
    scenes_in = story.get("scenes") or []
    scenes: List[Dict[str, Any]] = []
    for i, sc in enumerate(scenes_in):
        txt = str(sc.get("dialogue") or sc.get("text") or sc.get("vo") or "").strip()
        if not txt:
            continue
        role = str(sc.get("voice_role") or "").strip() or None
        alias = {"narrator_en": "narrator", "hero_en": "hero", "elder_guard": "elder", "child": "hero"}
        role = alias.get(role, role)
        # نص طويل → 2-3 كلمات للكابشن (نفس قاعدة جودة الكابشن: لا قطع داخل كلمة)
        words = len(txt.split())
        chunk = 3 if words <= 9 else 4
        scenes.append({
            "n": i + 1,
            "speaker": role,
            "vo": txt,
            "plates": [plates[(i + k) % len(plates)] for k in range(2)],
            "chunk": chunk,
            "reveal": bool(sc.get("reveal") or i == len(scenes_in) - 1),
        })
    if not scenes:
        raise ValueError("القصة لا تحتوي مشاهد قابلة للإنتاج (dialogue فاضي)")
    return {
        "id": story_id or str(story.get("story_id") or story.get("id") or channel_slug),
        "channel": channel_slug,
        "lang": ch["lang"],
        "title": story.get("hook_title") or story.get("topic") or "",
        "hook": story.get("hook_title") or story.get("topic") or "",
        "scenes": scenes,
        "source": "empire_pipeline",
    }


def run_channels(channel_slugs: List[str], stories: Dict[str, Dict[str, Any]],
                 out_dir: Optional[Path] = None, log=print) -> Dict[str, Any]:
    """يشغّل الـ producer لكل قناة (قصتها الخاصة) ويكتب تقريراً بالإنتاج."""
    import produce as P
    out_dir = Path(out_dir or (ROOT / "out"))
    out_dir.mkdir(parents=True, exist_ok=True)
    src_cfg = json.loads(CFG_PATH.read_text(encoding="utf-8"))
    report: Dict[str, Any] = {"ts": int(time.time()), "rendered": {}, "failed": {}}
    for slug in channel_slugs:
        story = stories.get(slug)
        if not story:
            report["failed"][slug] = "no_story"
            continue
        try:
            story_path = out_dir / "work" / f"{slug}_story.json"
            story_path.parent.mkdir(parents=True, exist_ok=True)
            story_json = story_from_empire(story, slug)
            story_path.write_text(json.dumps(story_json, ensure_ascii=False, indent=2), encoding="utf-8")
            out_mp4 = out_dir / f"{slug}_ep01_720.mp4"
            log(f"\n▶ {slug} → {out_mp4.name}")
            P.CFG = load_config()
            info = P.produce(slug, str(story_path), str(out_mp4), log=log)
            report["rendered"][slug] = info
        except Exception as e:
            report["failed"][slug] = f"{type(e).__name__}: {e}"
            log(f"[!] {slug}: {type(e).__name__}: {e}")
    (ROOT / "out" / "production_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    # python3 src/empire_bridge.py --sync      → يكتب القنوات الـ14 في config
    # python3 src/empire_bridge.py --list      → يعرض الخريطة
    if "--sync" in sys.argv:
        print("✓", save_config())
    cfg = load_config()["channels"]
    print(f"{len(cfg)} قناة في الخريطة:")
    for slug, c in cfg.items():
        print(f"  {slug:28s} {c['lang']:7s} {c['name']:22s} مِكس={c['mix']['eq']:14s} لقطات={len(c['plates'])}")
