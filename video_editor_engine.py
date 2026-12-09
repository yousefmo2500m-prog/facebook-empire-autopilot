# -*- coding: utf-8 -*-
"""
محرك التعديل الجراحي على المشاهد والمقدم والفيديوهات المنشورة والمجدولة (Surgical Scene & Presenter Video Editor Engine V23.0)
=============================================================================================================================
ينفذ التعديلات الفورية والجراحية تلقائياً (سواء بطلب المالك أو تلقائياً من محرك الذكاء المستمر عند توقف الفيديو عن التوسع):
1. تعديل فوري (Instant Live API Edit):
   - تحديث العنوان والسطر الأول من الوصف والصورة المصغرة على فيسبوك ويوتيوب فوراً.
2. تعديل جراحي للمشاهد والمقدم (Surgical Scene & Presenter Re-Edit):
   - عندما يكتشف النظام خروج المشاهدين في ثانية معينة (مثلاً الثانية 4 أو الثانية 19)، يعيد كتابة المشهد الضعيف وهوك المقدم،
     ويعيد توليد الصوت والمونتاج للمشاهد المعدلة، ويرفع النسخة المحسنة تلقائياً.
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
    يفحص طابور التعديلات (state/video_edit_queue.json) وينفذ التعديلات الجراحية للمشاهد والمقدم أو تحديثات البيانات.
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
        status = item.get("status", "pending")
        if status in ("completed", "applied_live"):
            continue

        edit_mode = item.get("edit_mode") or item.get("edit_type") or "instant_metadata"
        ch_id = item.get("channel_id", "")
        video_id = str(item.get("video_id", "")).strip()
        new_title = str(item.get("new_title", "")).strip()
        new_desc = str(item.get("new_description") or item.get("new_caption") or "").strip()
        surgical_note = str(item.get("surgical_note") or item.get("instruction") or "").strip()
        dropoff_sec = item.get("dropoff_sec", 4)
        presenter_fix = str(item.get("presenter_fix", "")).strip()

        ch_info = next((c for c in MASTER_EMPIRE_CHANNELS if c["id"] == ch_id or c.get("slug") == ch_id), None)
        if not ch_info:
            ch_info = MASTER_EMPIRE_CHANNELS[0]

        print(f"\n🛠️ [VIDEO EDITOR V23.0] Processing Edit on {ch_info['name']} (Video={video_id}, Mode={edit_mode})...")

        # 1. تحديث العنوان والوصف على المنصة مباشرة
        if video_id and not video_id.startswith("sched_") and (new_title or new_desc):
            fb_tok = get_fb_token_for_channel(ch_info)
            if fb_tok:
                final_desc = new_desc
                if new_title and not final_desc.startswith(new_title):
                    lines = [ln for ln in final_desc.splitlines() if ln.strip()]
                    body_rest = "\n".join(lines[1:]) if len(lines) > 1 else final_desc
                    final_desc = f"{new_title}\n\n{body_rest}".strip()
                payload = {"access_token": fb_tok}
                if new_title:
                    payload["title"] = new_title
                if final_desc:
                    payload["description"] = final_desc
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

        # 2. التعديل الجراحي للمشاهد والمقدم (Surgical Scene & Presenter Re-Render)
        if edit_mode in ("surgical_rerender", "replace_completely", "replace_video", "scene_dropoff_fix"):
            ceo_path = STATE_DIR / "ceo_orders.json"
            ceo_data = {"pending_orders": []}
            if ceo_path.exists():
                try:
                    ceo_data = json.loads(ceo_path.read_text(encoding="utf-8"))
                except Exception:
                    pass
            directive_text = (
                f"[تعديل جراحي للمشاهد والمقدم للفيديو {video_id} — نقطة خروج المشاهدين: الثانية {dropoff_sec}]: "
                f"{surgical_note or presenter_fix or new_title}. "
                f"اجعل المقدم يدخل في ذروة الدليل المادي خلال أول ثانيتين بدون أي مقدمة، وعدّل المشهد عند الثانية {dropoff_sec} بإيقاع بصري سريع ومفاجأة درامية تمنع الخروج."
            )
            ceo_data.setdefault("pending_orders", []).insert(
                0,
                {
                    "id": f"scene_edit_{int(time.time())}",
                    "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "pair_id": str(ch_info.get("pair_id", 1)),
                    "channel_id": ch_info.get("id"),
                    "directive": directive_text,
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
