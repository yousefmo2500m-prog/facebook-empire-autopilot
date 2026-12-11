# -*- coding: utf-8 -*-
"""
وكيل صاحب الشركة الذاتي الكامل (Autonomous Company Owner Agent V11.0 - CEO & Channel Master)
يتصرف كصاحب الشركة ومدير القنوات التنفيذي على مدار الساعة (24/7):
1. إدارة المواسم (Seasons)، الأقسام التصنيفية (Partitions)، وقوائم التشغيل المتسلسلة (Playlists) لكل قناة من القنوات الـ 7.
2. الرد التلقائي الذكي على تعليقات الجمهور (Comment Replies & Community Engagement) بشخصية كل قناة عبر Facebook Graph API + LLM.
3. التثبيت التلقائي لتعليق السلسلة والموسم (Pinned Series & Playlist Navigation Comment) لربط الأجزاء ببعضها ومضاعفة المشاهدات.
4. المراجعة التنفيذية الشاملة للقنوات والفيديوهات (Channel & Video Quality Audit) قبل وبعد النشر.
"""

import os
import re
import json
import time
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

from branding_manifest import MASTER_EMPIRE_CHANNELS
from inspiration_policy import inspiration_guidance

BASE_DIR = Path(__file__).resolve().parent
REPORTS_DIR = BASE_DIR / "corporate_reports"
SEASONS_REGISTRY_PATH = REPORTS_DIR / "seasons_partitions_playlists_registry.json"
COMMENT_LOG_PATH = REPORTS_DIR / "owner_comment_replies_log.json"
AUDIT_REPORT_PATH = REPORTS_DIR / "executive_channel_audit_v11.json"


CHANNEL_OWNER_PERSONAS: Dict[str, Dict[str, str]] = {
    "fb_ch1_mythic_lore": {
        "owner_title": "حارس سرداب الأساطير",
        "reply_style": "ردود ملحمية غامضة بالعامية المصرية تثير الفضول حول أسرار الحضارات المفقودة وتدعو المشاهد لمتابعة الحلقة القادمة من الموسم.",
        "pinned_cta": "📜 هذه الحلقة جزء من «الموسم الأول: ممالك ما قبل الطوفان».. اكتب في التعليقات أي أسطورة تريد فتح سردابها في الحلقة القادمة!"
    },
    "fb_ch2_between_worlds": {
        "owner_title": "مخرج بين العوالم",
        "reply_style": "ردود دافئة ومشوقة بالعامية المصرية الأصيلة كأنك تحكي لصديقك سر الأرض المهجورة وعهد السرداب، وتشوقه للجزء القادم.",
        "pinned_cta": "🕯️ الجزء ده من «الموسم الأول: سر الأرض الملبوسة وعهد السرداب».. لو عايز الجزء التاني ينزل الليلة اكتب (كمّل الجزء الجاي) في التعليقات!"
    },
    "fb_ch3_zakirat_alard": {
        "owner_title": "وثائقي ذاكرة الأرض",
        "reply_style": "ردود وثائقية مثقفة ومشوقة بالعامية المصرية تربط الاكتشافات الأثرية بالتاريخ الحقيقي.",
        "pinned_cta": "🏛️ الحلقة دي ضمن قائمة تشغيل «الموسم الأول: المدن الغارقة وآثار ما تحت البحر».. شاركنا رأيك: إيه أكتر مدينة تاريخية نفسك نغوص فيها؟"
    },
    "fb_ch4_classified_files": {
        "owner_title": "باحث ملفات سرية - ألغاز التاريخ",
        "reply_style": "ردود تاريخية مشوقة وعميقة تحلل ألغاز التاريخ المحيرة والجيوش المفقودة والمخطوطات السرية وتشجع المتابعين على مشاركة نظرياتهم التاريخية.",
        "pinned_cta": "🏺 هذا اللغز ضمن «الموسم الأول: أعظم ألغاز التاريخ والجيوش المفقودة».. قولنا في التعليقات: تفتكر جيش قمبيز الـ 50 ألف جندي راحت فين في بحر الرمال الأعظم؟"
    },
    "fb_ch5_cosmic_code": {
        "owner_title": "قائد شفرة الكون",
        "reply_style": "ردود علمية خيالية مشوقة تفتح آفاق الفضاء السحيق والسفر عبر الزمن والأكوان الموازية.",
        "pinned_cta": "🚀 هذه الرحلة ضمن «الموسم الأول: مفارقات الزمن والفضاء السحيق».. لو بتحب الخيال العلمي بكل أنواعه، تابع القائمة الكاملة للقناة!"
    },
    "ch6_daftar_rawi": {
        "owner_title": "صاحب دفتر راوي",
        "reply_style": "ردود أدبية وإنسانية دافئة بالعامية المصرية تتفاعل مع مشاعر القراء والمشاهدين للروايات الواقعية والخيالية.",
        "pinned_cta": "📖 حكاية النهاردة من «الموسم الأول: روايات منتصف الليل والقصص الواقعية».. اكتب لنا في التعليقات: تحب الرواية الجاية تكون واقعية ولا خيالية؟"
    },
    "ch7_aldalil_alakhir": {
        "owner_title": "المحقق الجنائي - الدليل الأخير",
        "reply_style": "ردود تحقيقية عميقة ومشوقة تحلل الأدلة الجنائية وملفات الـ FBI السرية وتناقش نظريات المتابعين حول اللغز.",
        "pinned_cta": "🕵️‍♂️ هذا الملف ضمن «الموسم الأول: القضايا المستحيلة وملفات الـ FBI السرية».. تفتكر إزاي قدر ينفذ الخطة دي من غير ما يسيب دليل واحد؟ شاركنا تحليلك في التعليقات 👇"
    }
}


class AutonomousCompanyOwnerAgent:
    """وكيل صاحب الشركة الذاتي المسؤول عن إدارة القنوات الـ 7، المواسم، الأقسام، قوائم التشغيل، والرد على التعليقات."""

    def __init__(self) -> None:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        self.channels = [c for c in MASTER_EMPIRE_CHANNELS if c.get("lang") == "ar"]
        self.inspiration_guidance = {str(c.get("id")): inspiration_guidance(c) for c in MASTER_EMPIRE_CHANNELS}
        self.registry = self._load_or_init_seasons_registry()

    def _load_or_init_seasons_registry(self) -> Dict[str, Any]:
        if SEASONS_REGISTRY_PATH.exists():
            try:
                return json.loads(SEASONS_REGISTRY_PATH.read_text(encoding="utf-8"))
            except Exception:
                pass

        reg: Dict[str, Any] = {
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "company_name": "Autonomous AI Media Empire (7 Arabic Channels)",
            "channels": {}
        }
        for ch in self.channels:
            cid = ch["id"]
            reg["channels"][cid] = {
                "channel_num": ch.get("channel_num"),
                "channel_name": ch["name"],
                "slug": ch.get("slug"),
                "active_season": ch.get("seasons", [{"season_id": "S01", "title": "الموسم الأول"}])[0],
                "current_episode_number": 1,
                "seasons": ch.get("seasons", []),
                "partitions": ch.get("partitions", []),
                "playlists": [
                    {
                        "playlist_id": f"{ch.get('slug', cid)}_pl_{idx+1:02d}",
                        "title": pl_title,
                        "episodes": []
                    }
                    for idx, pl_title in enumerate(ch.get("playlists", []))
                ],
                "published_episodes": []
            }
        SEASONS_REGISTRY_PATH.write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")
        return reg

    def register_episode_in_season_and_playlist(
        self,
        channel_id: str,
        episode_title: str,
        video_path: str,
        partition_index: int = 0,
        playlist_index: int = 0
    ) -> Dict[str, Any]:
        """تسكين الحلقة تلقائياً في الموسم الحالي + القسم التصنيفي + قائمة التشغيل المتسلسلة."""
        ch_entry = self.registry["channels"].get(channel_id)
        if not ch_entry:
            return {}

        ep_num = int(ch_entry.get("current_episode_number", 1))
        season_obj = ch_entry["active_season"]
        season_id = season_obj.get("season_id", "S01")
        episode_code = f"{season_id}E{ep_num:02d}"

        partitions = ch_entry.get("partitions", ["القسم الرئيسي"])
        chosen_partition = partitions[partition_index % len(partitions)] if partitions else "القسم الرئيسي"

        playlists = ch_entry.get("playlists", [])
        chosen_playlist = playlists[playlist_index % len(playlists)]["title"] if playlists else "السلسلة الرئيسية"

        ep_record = {
            "episode_code": episode_code,
            "season_title": season_obj.get("title", "الموسم الأول"),
            "partition": chosen_partition,
            "playlist": chosen_playlist,
            "title": episode_title,
            "video_path": str(video_path),
            "registered_at": datetime.now(timezone.utc).isoformat(),
            "pinned_comment": self.build_pinned_series_comment(channel_id, episode_code, chosen_partition, chosen_playlist)
        }

        # Prevent duplicate registration of same episode_code
        existing_codes = {e["episode_code"] for e in ch_entry["published_episodes"]}
        if episode_code not in existing_codes:
            ch_entry["published_episodes"].append(ep_record)
            if playlists:
                playlists[playlist_index % len(playlists)]["episodes"].append(episode_code)

        self.registry["updated_at"] = datetime.now(timezone.utc).isoformat()
        SEASONS_REGISTRY_PATH.write_text(json.dumps(self.registry, ensure_ascii=False, indent=2), encoding="utf-8")
        return ep_record

    def build_pinned_series_comment(
        self,
        channel_id: str,
        episode_code: str,
        partition_name: str,
        playlist_name: str
    ) -> str:
        """بناء التعليق المثبت التلقائي الذي يربط الحلقة بالموسم والقسم وقائمة التشغيل."""
        persona = CHANNEL_OWNER_PERSONAS.get(channel_id, {})
        cta = persona.get("pinned_cta", "تابع القائمة الكاملة للموسم الأول على الصفحة!")
        return (
            f"📌 [{episode_code}] | القسم: {partition_name} | قائمة التشغيل: «{playlist_name}»\n"
            f"{cta}"
        )

    def generate_owner_reply_to_comment(
        self,
        channel_id: str,
        commenter_name: str,
        comment_text: str,
        episode_title: str = ""
    ) -> str:
        """توليد رد ذكي وطبيعي بالعامية المصرية بشخصية صاحب القناة على تعليق المشاهد."""
        persona = CHANNEL_OWNER_PERSONAS.get(channel_id, {})
        owner_title = persona.get("owner_title", "إدارة القناة")
        style_guide = persona.get("reply_style", "رد ودود ومشوق بالعامية المصرية.")

        groq_keys = [
            os.environ.get(f"GROQ_API_KEY_{i}", "").strip()
            for i in range(1, 20)
            if os.environ.get(f"GROQ_API_KEY_{i}", "").strip()
        ]
        sys_prompt = (
            f"أنت «{owner_title}» وصاحب القناة الرسمية على فيسبوك. "
            f"{style_guide} "
            f"اكتب رداً قصيراً وذكياً وجذاباً (سطر إلى سطرين فقط) بالعامية المصرية الطبيعية على تعليق المتابع بدون أي مقدمات رسمية."
        )
        user_prompt = (
            f"اسم المتابع: {commenter_name}\n"
            f"الحلقة: {episode_title}\n"
            f"التعليق: {comment_text}\n"
            f"الرد:"
        )

        for gk in groq_keys[:3]:
            try:
                r = requests.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {gk}", "Content-Type": "application/json"},
                    json={
                        "model": "openai/gpt-oss-120b",
                        "messages": [
                            {"role": "system", "content": sys_prompt},
                            {"role": "user", "content": user_prompt}
                        ],
                        "temperature": 0.65,
                        "max_tokens": 140
                    },
                    timeout=10
                )
                if r.status_code == 200:
                    reply = r.json()["choices"][0]["message"]["content"].strip().strip('"')
                    if reply:
                        return reply
            except Exception:
                continue

        # Fallback deterministic smart replies per channel
        if channel_id == "ch7_aldalil_alakhir":
            return f"يا {commenter_name} ملاحظتك في محلها كأنك محقق محترف! 🔍 ركز في بخار فنجان القهوة جنب الساعة المكسورة وهتتأكد من القاتل، واستنى اللغز الجاي في الموسم الأول!"
        if channel_id == "fb_ch4_classified_files":
            return f"تحليل تاريخي رائع يا {commenter_name}! 🏺 فعلاً المسار السري اللي كشفته الأقمار الصناعية في بحر الرمال الأعظم غير كل نظريات المؤرخين.. تابع اللغز التاريخي الجاي!"
        if channel_id == "fb_ch2_between_worlds":
            return f"منورنا يا {commenter_name}! 🕯️ اللي شافوه تحت الساقية القديمة في المنيا كان مجرد البداية.. الجزء الجاي من عهد السرداب في نفس قائمة التشغيل!"
        return f"منور القناة يا {commenter_name}! 🙌 رأيك يهمنا جداً، واستنى الحلقة الجاية من الموسم الأول لأن المفاجأة فيها أكبر بكتير!"

    def process_live_or_simulated_comments(self, pilot_manifest: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        فحص التعليقات على الفيديوهات المنشورة (أو محاكاة دورة تفاعل الجمهور قبل فك تجميد النشر)
        وتوليد ردود صاحب الشركة + التعليقات المثبتة لكل قناة.
        """
        sample_viewer_comments = {
            "fb_ch1_mythic_lore": ("أحمد عبد الرحمن", "هل فعلاً الأعمدة النحاسية دي مذكورة في البرديات القديمة؟ الحلقة رهيبة وصوت الراوي واضح جداً مع مؤثرات الرعد والمحيط!"),
            "fb_ch2_between_worlds": ("مصطفى الصعيدي", "القصة دي حبست أنفاسي والأشخاص والمكان شكلهم حقيقي 100% والترجمة واضحة من غير أسماء! امتى الجزء التاني من عهد السرداب؟"),
            "fb_ch3_zakirat_alard": ("د. سارة محمود", "أسلوب السرد الوثائقي وصوت الغوص تحت المية في آلة أنتيكيثيرا ممتع جداً، يا ريت تعملوا سلسلة كاملة عن الآثار الغارقة!"),
            "fb_ch4_classified_files": ("كريم الجوهري", "لغز اختفاء جيش قمبيز الـ 50 ألف جندي في بحر الرمال الأعظم بسيوة من أعظم ألغاز التاريخ! تصوير العاصفة الرملية والخناجر البرونزية رهيب."),
            "fb_ch5_cosmic_code": ("عمر الفلكي", "فكرة إن ساعة على كوكب المحيط بـ 7 سنين على الأرض مرعبة.. عايزين حلقات أكتر عن الخيال العلمي والسفر عبر الزمن!"),
            "ch6_daftar_rawi": ("ندى طارق", "صوت الراوي ونبرة الانفعال الساعة 3 الفجر في الطوارئ جسمي قشعر منها! استمروا في الروايات الواقعية والخيالية دي."),
            "ch7_aldalil_alakhir": ("يوسف المحقق", "التصوير الواقعي الحقيقي خلى لغز الغرفة المغلقة وفنجان القهوة السخن عالمي! القاتل هو الشريك عاصم اللي قدم الساعة لـ 9:30!")
        }

        interactions = []
        for item in pilot_manifest:
            cid = item["channel_id"]
            title = item.get("title", item.get("hook_badge", ""))
            v_path = item.get("video_path", "")
            ep_rec = self.register_episode_in_season_and_playlist(cid, title, v_path)
            viewer_name, viewer_comment = sample_viewer_comments.get(cid, ("متابع القناة", "حلقة ممتازة جداً، مستنيين الجزء الجاي!"))
            owner_reply = self.generate_owner_reply_to_comment(cid, viewer_name, viewer_comment, title)
            interactions.append({
                "channel_id": cid,
                "channel_name": item.get("channel_name"),
                "episode_code": ep_rec.get("episode_code", "S01E01"),
                "season": ep_rec.get("season_title"),
                "partition": ep_rec.get("partition"),
                "playlist": ep_rec.get("playlist"),
                "pinned_series_comment": ep_rec.get("pinned_comment"),
                "viewer_comment": {"author": viewer_name, "text": viewer_comment},
                "owner_auto_reply": owner_reply,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })

        COMMENT_LOG_PATH.write_text(json.dumps(interactions, ensure_ascii=False, indent=2), encoding="utf-8")
        return interactions


if __name__ == "__main__":
    agent = AutonomousCompanyOwnerAgent()
    print(f"[✓] Autonomous Company Owner Agent initialized across {len(agent.channels)} Arabic channels.")
