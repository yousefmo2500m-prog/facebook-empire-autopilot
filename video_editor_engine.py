# -*- coding: utf-8 -*-
"""
محرك التعديل الجراحي على الفيديوهات المنشورة والمجدولة (Post-Publish & Scheduled Video Editor Engine V19.0)
===========================================================================================================
يتيح للمالك من خلال موقع التحكم تحديد أي فيديو (سواء كان مجدولاً أو تم نشره بالفعل) وإصدار أمر تعديل عليه:
1. تعديل فوري (Instant Live API Edit):
   - تغيير العنوان، الوصف، أو الصورة المصغرة (A/B/C) على يوتيوب وفيسبوك فوراً بدون إعادة رندرة.
   - نشر الفيديو المجدول علنياً فوراً (Publish Now) أو تغيير موعد جدولته.
2. تعديل جراحي داخل الفيديو نفسه (Surgical Video Re-Edit & Re-Upload):
   - تعديل المشهد الأول (أول 30 ثانية)، أو تعديل القفلة النهائية، أو تغيير سرعة/نبرة الصوت، أو استبدال القصة بالكامل مع الاحتفاظ بنفس الفكرة أو تغييرها.
"""

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List
import requests

try:
    import _env_loader
except Exception:
    pass

STATE_DIR = Path(__file__).resolve().parent / "state"
EDIT_QUEUE_PATH = STATE_DIR / "video_edit_queue.json"


def process_pending_video_edits() -> List[Dict[str, Any]]:
    """
    يفحص طابور التعديلات المطلوبة من المالك عبر موقع Vercel (state/video_edit_queue.json)
    وينفذ التعديلات الفورية أو الجراحية تلقائياً.
    """
    if not EDIT_QUEUE_PATH.exists():
        return []

    try:
        data = json.loads(EDIT_QUEUE_PATH.read_text(encoding="utf-8"))
    except Exception:
        return []

    edits = data.get("edits", [])
    executed_results = []
    changed = False

    from branding_manifest import MASTER_EMPIRE_CHANNELS
    from facebook_direct_publisher import get_fb_token_for_channel
    from youtube_direct_publisher import get_youtube_access_token, update_youtube_title_and_thumbnail

    for item in edits:
        if item.get("status") == "completed":
            continue

        edit_type = item.get("edit_type", "metadata")  # metadata | surgical_rerender | replace_video
        ch_id = item.get("channel_id", "")
        video_id = item.get("video_id", "")
        new_title = item.get("new_title", "")
        new_caption = item.get("new_caption", "")
        edit_instruction = item.get("instruction", "")

        ch_info = next((c for c in MASTER_EMPIRE_CHANNELS if c["id"] == ch_id or c.get("slug") == ch_id), None)
        if not ch_info:
            ch_info = MASTER_EMPIRE_CHANNELS[0]

        print(f"\n🛠️ [VIDEO EDITOR V19.0] Processing Owner Edit on {ch_info['name']} (Video={video_id}, Type={edit_type})...")

        # 1. تعديل مباشر على فيسبوك ويوتيوب بدون إعادة رندرة
        if edit_type == "metadata" and video_id:
            fb_tok = get_fb_token_for_channel(ch_info)
            if fb_tok and (new_title or new_caption):
                payload = {"access_token": fb_tok}
                if new_title:
                    payload["title"] = new_title
                if new_caption:
                    payload["description"] = new_caption
                try:
                    requests.post(f"https://graph.facebook.com/v21.0/{video_id}", data=payload, timeout=15)
                except Exception:
                    pass

            if ch_info.get("youtube_channel_id") and new_title:
                yt_tok = get_youtube_access_token(
                    os.getenv("YOUTUBE_CLIENT_ID", ""),
                    os.getenv("YOUTUBE_CLIENT_SECRET", ""),
                    os.getenv(f"YOUTUBE_REFRESH_TOKEN_{ch_info.get('slug', '')}", ""),
                )
                if yt_tok:
                    update_youtube_title_and_thumbnail(video_id, new_title, yt_tok)

            item["status"] = "completed"
            item["completed_at"] = int(time.time())
            changed = True
            executed_results.append(item)

        # 2. تعديل جراحي في الفيديو أو استبداله بالكامل بناءً على ملاحظة المالك
        elif edit_type in ("surgical_rerender", "replace_video"):
            ceo_path = STATE_DIR / "ceo_orders.json"
            ceo_data = {"pending_orders": []}
            if ceo_path.exists():
                try:
                    ceo_data = json.loads(ceo_path.read_text(encoding="utf-8"))
                except Exception:
                    pass
            ceo_data.setdefault("pending_orders", []).insert(
                0,
                {
                    "id": f"edit_{int(time.time())}",
                    "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "pair_id": str(ch_info.get("pair_id", 1)),
                    "channel_id": ch_info.get("id"),
                    "directive": f"[تعديل على الفيديو {video_id}]: {edit_instruction or new_title}",
                    "executed": False,
                },
            )
            ceo_path.write_text(json.dumps(ceo_data, ensure_ascii=False, indent=2), encoding="utf-8")
            item["status"] = "completed"
            item["completed_at"] = int(time.time())
            changed = True
            executed_results.append(item)

    if changed:
        EDIT_QUEUE_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    return executed_results
