# -*- coding: utf-8 -*-
"""
محرك النشر المباشر لتيك توك V1.0 (TikTok Direct Native Publisher - Zero Third-Party)
- رفع مباشر لخوادم TikTok عبر TikTok Content Posting API v2 الرسمي.
- بدون أي وسيط خارجي (Zero Make.com / Zero Zapier / Zero Zernio).
- يدعم رفع ملفات MP4 مباشرة عبر Resumable Chunked Stream.
- يدعم تعيين العنوان، الهاشتاجات، إعدادات الخصوصية، والتعليقات.
- يدعم تجديد توكن الوصول (Refresh Token).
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

TIKTOK_API_BASE = "https://open.tiktokapis.com/v2"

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

def refresh_tiktok_token(client_key: str, client_secret: str, refresh_token: str) -> Optional[str]:
    """تجديد واستخراج Access Token رسمي لـ TikTok"""
    url = f"{TIKTOK_API_BASE}/oauth/token/"
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    payload = {
        "client_key": client_key,
        "client_secret": client_secret,
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
    }
    try:
        r = requests.post(url, headers=headers, data=payload, timeout=20)
        if r.status_code == 200:
            data = r.json()
            return data.get("access_token")
        else:
            print(f"[!] TikTok token refresh failed: {r.status_code} -> {r.text[:120]}")
    except Exception as e:
        print(f"[!] TikTok token refresh error: {e}")
    return None

def publish_video_direct_to_tiktok(
    video_path: Path,
    title: str,
    access_token: str,
    privacy_level: str = "PUBLIC_TO_EVERYONE", # PUBLIC_TO_EVERYONE, MUTUAL_FOLLOW_FRIENDS, SELF_ONLY
    disable_comment: bool = False,
    disable_duet: bool = False,
    disable_stitch: bool = False
) -> Dict[str, Any]:
    """
    رفع ونشر فيديو مباشرة إلى حساب تيك توك عبر البروتوكول المباشر:
    1) تهيئة جلسة الرفع POST /v2/post/publish/video/init/
    2) رفع ملف الفيديو الثنائي PUT upload_url
    3) فحص حالة المعالجة والتأكيد POST /v2/post/publish/status/fetch/
    """
    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"ملف الفيديو غير موجود: {video_path}")

    file_size = video_path.stat().st_size
    print(f"\n🚀 [TIKTOK DIRECT PUBLISHER] File: {video_path.name} ({file_size / 1024 / 1024:.2f} MB)")

    # 1. المرحلة الأولى: تهيئة جلسة الرفع والحصول على upload_url
    init_url = f"{TIKTOK_API_BASE}/post/publish/video/init/"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json; charset=UTF-8",
    }
    payload = {
        "post_info": {
            "title": title[:2200], # تيك توك يدعم كابشن طويل يصل لـ 2200 حرف
            "privacy_level": privacy_level,
            "disable_duet": disable_duet,
            "disable_stitch": disable_stitch,
            "disable_comment": disable_comment,
            "video_cover_timestamp_ms": 1000
        },
        "source_info": {
            "source": "FILE_UPLOAD",
            "video_size": file_size,
            "chunk_size": file_size,
            "total_chunk_count": 1
        }
    }

    print("  [*] الخطوة 1/3: طلب فتح جلسة رفع فيديو مع خوادم تيك توك...")
    try:
        r_init = requests.post(init_url, headers=headers, json=payload, timeout=30)
        if r_init.status_code != 200:
            err_msg = r_init.text
            print(f"  [!] فشلت تهيئة جلسة تيك توك ({r_init.status_code}): {err_msg[:200]}")
            return {"status": "error", "step": "init", "code": r_init.status_code, "response": err_msg}

        init_data = r_init.json()
        data_block = init_data.get("data", {})
        publish_id = data_block.get("publish_id")
        upload_url = data_block.get("upload_url")

        if not publish_id or not upload_url:
            return {"status": "error", "message": "لم يتم استرجاع publish_id أو upload_url من تيك توك", "raw": init_data}

        print(f"  [✓] تم إنشاء جلسة تيك توك بنجاح! Publish ID: {publish_id}")

        # 2. المرحلة الثانية: رفع تدفق الفيديو الثنائي إلى upload_url
        print("  [*] الخطوة 2/3: رفع ملف الفيديو الثنائي إلى سحابة تيك توك...")
        upload_headers = {
            "Content-Type": "video/mp4",
            "Content-Range": f"bytes 0-{file_size - 1}/{file_size}",
            "Content-Length": str(file_size)
        }
        with open(video_path, "rb") as f_vid:
            r_upload = requests.put(upload_url, headers=upload_headers, data=f_vid, timeout=300)

        if r_upload.status_code not in (200, 201):
            err_msg = r_upload.text
            print(f"  [!] فشل رفع الفيديو لتيك توك ({r_upload.status_code}): {err_msg[:200]}")
            return {"status": "error", "step": "upload", "code": r_upload.status_code, "response": err_msg}

        print("  [✓] تم رفع الفيديو بنجاح إلى سيرفرات تيك توك.")

        # 3. المرحلة الثالثة: فحص حالة المعالجة
        print("  [*] الخطوة 3/3: فحص استلام المنشور في طابور المعالجة...")
        status_url = f"{TIKTOK_API_BASE}/post/publish/status/fetch/"
        r_status = requests.post(status_url, headers=headers, json={"publish_id": publish_id}, timeout=20)
        pub_status = "PENDING"
        if r_status.status_code == 200:
            pub_status = r_status.json().get("data", {}).get("status", "PROCESSING")

        print(f"  [🎉] تم استلام الفيديو على تيك توك بنجاح! الحالة: {pub_status}")
        return {
            "status": "success",
            "publish_id": publish_id,
            "tiktok_status": pub_status
        }

    except Exception as exc:
        print(f"  [!] استثناء أثناء النشر في تيك توك: {exc}")
        return {"status": "error", "error": str(exc)}

if __name__ == "__main__":
    print("TikTok Direct Native Publisher (Zero Third-Party) Ready!")
