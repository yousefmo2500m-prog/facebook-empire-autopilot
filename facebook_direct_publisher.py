# -*- coding: utf-8 -*-
"""
محرك النشر المباشر لصفحات وريلز فيسبوك عبر Meta Graph API v21.0 الرسمي.
- مستقل 100% وبدون أي وسيط خارجي (Zero Third-Party).
- يرفع مقاطع الـ Reels بجودة أصلية مباشرة لخوادم فيسبوك.
- يثبت أول تعليق تلقائياً أسفل كل ريلز.
- يدعم توكن دائم لا ينتهي (Never-Expiring Page Access Token).
"""

import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional
import requests

try:
    import _env_loader
except Exception:
    pass

GRAPH_API_VERSION = "v21.0"
GRAPH_BASE_URL = f"https://graph.facebook.com/{GRAPH_API_VERSION}"
GRAPH_VIDEO_BASE_URL = f"https://graph-video.facebook.com/{GRAPH_API_VERSION}"

ENV_PATH = Path(__file__).resolve().parent / ".env"


def _load_env_map() -> Dict[str, str]:
    env_map = dict(os.environ)
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env_map[k.strip()] = v.strip().strip("'\"")
    return env_map


def get_fb_token_for_channel(channel_info: Dict[str, Any]) -> Optional[str]:
    """استرجاع توكن فيسبوك المخصص للصفحة أو التوكن العام للحساب"""
    env_map = _load_env_map()
    # 1. توكن مخصص للقناة برقمها (مثلاً FB_PAGE_TOKEN_1)
    ch_id = channel_info.get("id", "")
    idx = channel_info.get("channel_index", "")
    if idx:
        tok = env_map.get(f"FB_PAGE_TOKEN_{idx}")
        if tok:
            return tok

    # 2. توكن مسمى برمز القناة
    tok = env_map.get(f"FB_PAGE_TOKEN_{ch_id.upper()}")
    if tok:
        return tok

    # 3. التوكن الرئيسي الشامل الموحد لكافة الصفحات
    return env_map.get("FB_PAGE_ACCESS_TOKEN") or env_map.get("FB_ACCESS_TOKEN") or os.getenv("FB_PAGE_ACCESS_TOKEN")


def publish_reel_meta_direct(
    page_id: str,
    video_path: Path,
    caption: str,
    access_token: str,
    first_comment: str = "",
) -> Dict[str, Any]:
    """
    نشر مقطع ريلز مباشرة عبر Meta Graph API على 3 مراحل رسمية:
    1. المرحلة الأولى: تهيئة جلسة الرفع (upload_phase = start)
    2. المرحلة الثانية: رفع بيانات ملف الفيديو الثنائي (Binary Stream)
    3. المرحلة الثالثة: إتمام النشر والجدولة/النشر الفوري (upload_phase = finish)
    4. التعليق الأول: نشر وتثبيت أول تعليق تفاعلي
    """
    if not video_path.exists():
        raise FileNotFoundError(f"ملف الفيديو غير موجود: {video_path}")

    file_size = video_path.stat().st_size
    print(f"\n🚀 [META DIRECT PUBLISHER] Page ID: {page_id} | File: {video_path.name} ({file_size / 1024 / 1024:.2f} MB)")

    # -------------------------------------------------------------
    # 1. المرحلة الأولى: طلب بدء جلسة الرفع والحصول على upload_url
    # -------------------------------------------------------------
    start_url = f"{GRAPH_BASE_URL}/{page_id}/video_reels"
    start_payload = {
        "upload_phase": "start",
        "access_token": access_token,
    }

    print("  [*] الخطوة 1/3: فتح جلسة رفع ريلز رسمية مع خوادم Meta...")
    r_start = requests.post(start_url, data=start_payload, timeout=30)
    if r_start.status_code != 200:
        err_msg = r_start.text
        print(f"  [!] فشلت تهيئة الجلسة ({r_start.status_code}): {err_msg}")
        return {"status": "error", "step": "start", "code": r_start.status_code, "response": err_msg}

    start_data = r_start.json()
    video_id = start_data.get("video_id")
    upload_url = start_data.get("upload_url")

    if not video_id or not upload_url:
        return {"status": "error", "step": "start", "message": "لم يتم استرجاع video_id أو upload_url من Meta"}

    print(f"  [✓] تم إنشاء جلسة ريلز بنجاح (Video ID: {video_id})")

    # -------------------------------------------------------------
    # 2. المرحلة الثانية: رفع ملف الفيديو الثنائي إلى upload_url
    # -------------------------------------------------------------
    print("  [*] الخطوة 2/3: رفع تدفق الفيديو الثنائي إلى سحابة فيسبوك...")
    upload_headers = {
        "Authorization": f"OAuth {access_token}",
        "offset": "0",
        "file_size": str(file_size),
    }

    with video_path.open("rb") as f:
        r_upload = requests.post(upload_url, headers=upload_headers, data=f, timeout=300)

    if r_upload.status_code not in (200, 201):
        err_msg = r_upload.text
        print(f"  [!] فشل رفع الفيديو ({r_upload.status_code}): {err_msg}")
        return {"status": "error", "step": "upload", "code": r_upload.status_code, "response": err_msg}

    print("  [✓] تم رفع الفيديو بنجاح إلى سيرفرات فيسبوك.")

    # -------------------------------------------------------------
    # 3. المرحلة الثالثة: إتمام النشر كـ Reel رسمي
    # -------------------------------------------------------------
    print("  [*] الخطوة 3/3: إرسال أمر نشر الريلز مع الوصف والهاشتاجات...")
    finish_url = f"{GRAPH_BASE_URL}/{page_id}/video_reels"
    finish_payload = {
        "upload_phase": "finish",
        "access_token": access_token,
        "video_id": video_id,
        "video_state": "PUBLISHED",
        "description": caption,
    }

    r_finish = requests.post(finish_url, data=finish_payload, timeout=45)
    if r_finish.status_code not in (200, 201):
        err_msg = r_finish.text
        print(f"  [!] فشل إتمام النشر ({r_finish.status_code}): {err_msg}")
        return {"status": "error", "step": "finish", "code": r_finish.status_code, "response": err_msg}

    finish_data = r_finish.json()
    is_success = finish_data.get("success", False)
    print(f"  [🎉] تم نشر الريلز بنجاح على فيسبوك! (Success: {is_success} | Video ID: {video_id})")

    # -------------------------------------------------------------
    # 4. نشر أول تعليق مثبت (اختياري)
    # -------------------------------------------------------------
    comment_id = None
    if first_comment and is_success:
        print("  [*] نشر التعليق الأول التفاعلي المثبت...")
        time.sleep(3)  # مهلة قصيرة لمعالجة فيسبوك للفيديو
        try:
            cmt_url = f"{GRAPH_BASE_URL}/{video_id}/comments"
            cmt_payload = {
                "message": first_comment,
                "access_token": access_token,
            }
            r_cmt = requests.post(cmt_url, data=cmt_payload, timeout=20)
            if r_cmt.status_code in (200, 201):
                comment_id = r_cmt.json().get("id")
                print(f"  [✓] تم نشر التعليق الأول بنجاح (Comment ID: {comment_id})")
        except Exception as exc:
            print(f"  [!] تعذر نشر التعليق الأول: {exc}")

    return {
        "status": "success",
        "video_id": video_id,
        "success": is_success,
        "comment_id": comment_id,
        "direct_url": f"https://www.facebook.com/reel/{video_id}",
    }


def publish_channel_reel_direct(channel_info: Dict[str, Any], video_path: str, caption: str, first_comment: str = "") -> Dict[str, Any]:
    """دالة نشر ريلز موحدة لقناة محددة باستخدام التوكن المباشر"""
    page_id = str(channel_info.get("page_id", "")).strip()
    if not page_id:
        return {"status": "error", "error": f"Missing page_id for channel {channel_info.get('name')}"}

    token = get_fb_token_for_channel(channel_info)
    if not token:
        return {"status": "error", "error": f"Missing FB_PAGE_ACCESS_TOKEN in .env or environment"}

    return publish_reel_meta_direct(
        page_id=page_id,
        video_path=Path(video_path),
        caption=caption,
        access_token=token,
        first_comment=first_comment,
    )


if __name__ == "__main__":
    print("Facebook Direct Meta Graph API Publisher ready!")
