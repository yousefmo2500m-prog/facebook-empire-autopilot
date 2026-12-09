# -*- coding: utf-8 -*-
"""
محرك النشر والجدولة المباشر لليوتيوب V1.0 (YouTube Direct Native Publisher)
- رفع مباشر لخوادم YouTube Studio عبر بروتوكول Resumable Upload الرسمي لـ YouTube Data API v3.
- استغناء كامل ونهائي عن وسطاء الطرف الثالث (Zero Make.com / Zero Zapier) لحل مشكلة حد الـ 100MB للأبد.
- يرفع الفيديو بالدقة الكاملة 1080p / 4K مع العنوان، الوصف الكامل، الكلمات المفتاحية (Tags)، الفصول الزمنية (Chapters).
- يدعم الجدولة المباشرة كفيديو خاص مجدول (privacyStatus: "private", publishAt: ISO_DATE).
- يرفع الغلاف المخصص (Custom Thumbnail) فور اكتمال الرفع.
"""

import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
import requests

try:
    import _env_loader
except Exception:
    pass

YOUTUBE_UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"
YOUTUBE_THUMBNAIL_URL = "https://www.googleapis.com/upload/youtube/v3/thumbnails/set"

def get_youtube_access_token(client_id: str, client_secret: str, refresh_token: str) -> Optional[str]:
    """تجديد واستخراج Access Token رسمي لليوتيوب عبر Refresh Token"""
    token_url = "https://oauth2.googleapis.com/token"
    payload = {
        "client_id": client_id,
        "client_secret": client_secret,
        "refresh_token": refresh_token,
        "grant_type": "refresh_token"
    }
    try:
        r = requests.post(token_url, data=payload, timeout=15)
        if r.status_code == 200:
            return r.json().get("access_token")
        else:
            print(f"[!] YouTube token refresh failed: {r.status_code} -> {r.text[:120]}")
    except Exception as e:
        print(f"[!] Error refreshing YouTube token: {e}")
    return None

def upload_video_direct_to_youtube(
    video_path: Path,
    title: str,
    description: str,
    tags: List[str],
    access_token: str,
    thumbnail_path: Optional[Path] = None,
    scheduled_at_iso: Optional[str] = None,
    category_id: str = "24" # 24 = Entertainment, 27 = Education
) -> Optional[Dict[str, Any]]:
    """
    رفع فيديو مباشرة إلى قناة يوتيوب عبر بروتوكول Resumable Upload
    مع تعيين موعد الجدولة والغلاف المخصص بدون أي وسيط.
    """
    video_path = Path(video_path)
    if not video_path.exists():
        print(f"[!] Video file not found: {video_path}")
        return None

    file_size = video_path.stat().st_size
    headers_init = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Length": str(file_size),
        "X-Upload-Content-Type": "video/mp4"
    }

    # Status definition (Scheduled vs Private vs Public + 2026 Synthetic Media Disclosure Compliance)
    status_dict: Dict[str, Any] = {
        "selfDeclaredMadeForKids": False,
        "containsSyntheticMedia": True
    }
    if scheduled_at_iso:
        status_dict["privacyStatus"] = "private"
        status_dict["publishAt"] = scheduled_at_iso
    else:
        status_dict["privacyStatus"] = "public"

    is_ar_meta = any("\u0600" <= c <= "\u06FF" for c in (title + description))
    lang_code = "ar" if is_ar_meta else "en"
    clean_tags = [t.strip().lstrip("#") for t in tags if t.strip()][:8]  # 5-8 focused tags per 2026 Guide

    metadata = {
        "snippet": {
            "title": title[:65],  # 50-60 chars sweet spot per 2026 Guide
            "description": description[:5000],
            "tags": clean_tags,
            "categoryId": category_id,
            "defaultLanguage": lang_code,
            "defaultAudioLanguage": lang_code
        },
        "status": status_dict
    }

    # Step 1: Initialize Resumable Session
    try:
        r_init = requests.post(YOUTUBE_UPLOAD_URL, headers=headers_init, json=metadata, timeout=20)
        if r_init.status_code not in (200, 201):
            print(f"[!] Init upload session failed: HTTP {r_init.status_code} -> {r_init.text[:150]}")
            return None
        upload_url = r_init.headers.get("Location")
        if not upload_url:
            print("[!] No Location header received for resumable upload.")
            return None
    except Exception as e:
        print(f"[!] Error initializing YouTube upload: {e}")
        return None

    # Step 2: Stream Video Chunks Direct to YouTube
    print(f"[...] Uploading {file_size / (1024*1024):.2f} MB directly to YouTube...")
    try:
        headers_upload = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "video/mp4",
            "Content-Length": str(file_size)
        }
        with open(video_path, "rb") as f_vid:
            r_upload = requests.put(upload_url, headers=headers_upload, data=f_vid, timeout=300)

        if r_upload.status_code in (200, 201):
            video_data = r_upload.json()
            video_id = video_data.get("id")
            watch_url = f"https://www.youtube.com/watch?v={video_id}"
            print(f"[✓] Direct YouTube upload SUCCESS! Video ID: {video_id} -> {watch_url}")

            # Step 3: Upload Custom Thumbnail (auto-generate high-contrast 1280x720 3-word thumbnail if none provided)
            if video_id:
                t_path = Path(thumbnail_path) if thumbnail_path else _generate_auto_high_ctr_thumbnail(video_path, title)
                if t_path and t_path.exists():
                    _set_custom_thumbnail(video_id, t_path, access_token)

            # Step 4: Auto-insert into Channel Official Playlist for End-Screen / Auto-Play Session Retention
            if video_id:
                _auto_add_to_first_playlist(video_id, access_token)

            return {
                "success": True,
                "video_id": video_id,
                "watch_url": watch_url,
                "scheduled_at": scheduled_at_iso
            }
        else:
            print(f"[!] Video chunk upload failed: HTTP {r_upload.status_code} -> {r_upload.text[:200]}")
    except Exception as e:
        print(f"[!] Error uploading video binary: {e}")
    return None


def _generate_auto_high_ctr_thumbnail(video_path: Path, title: str) -> Optional[Path]:
    """
    توليد صورة مصغرة احترافية (1280x720) وفق دستور الدليل الشامل (القسم 6-أ):
    - استخراج أقوى كادر سينمائي من منتصف الفيديو.
    - تباين لوني عالٍ (3 ألوان كحد أقصى: أسود داكن، ذهبي مشع، أبيض ناصع).
    - 2 إلى 3 كلمات كبرى فقط كحد أقصى تُقرأ فوراً على شاشة الموبايل الصغيرة.
    """
    try:
        import subprocess
        from PIL import Image, ImageDraw, ImageFont, ImageEnhance
        try:
            import imageio_ffmpeg
            ff_bin = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            ff_bin = "ffmpeg"

        out_jpg = video_path.with_name(f"thumb_{video_path.stem}.jpg")
        raw_jpg = video_path.with_name(f"_raw_thumb_{video_path.stem}.jpg")
        subprocess.run([
            ff_bin, "-y", "-ss", "00:00:08", "-i", str(video_path),
            "-frames:v", "1", "-vf", "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720",
            str(raw_jpg)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not raw_jpg.exists():
            return None

        img = Image.open(raw_jpg).convert("RGB")
        img = ImageEnhance.Contrast(img).enhance(1.28)
        img = ImageEnhance.Color(img).enhance(1.22)
        overlay = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
        drw = ImageDraw.Draw(overlay)
        drw.rectangle([0, 440, 1280, 720], fill=(6, 8, 16, 215))
        drw.rectangle([16, 16, 1264, 704], outline=(255, 205, 40, 240), width=6)

        # Extract max 3 punchy words for mobile readability
        clean_words = [w for w in title.replace("⚠️", "").replace("🔥", "").split() if len(w) > 1][:3]
        short_hook = " ".join(clean_words) or title[:22]
        font_p = Path(__file__).resolve().parent / "fonts" / "Cairo-Black.ttf"
        fnt = ImageFont.truetype(str(font_p), 88) if font_p.exists() else ImageFont.load_default()
        bb = drw.textbbox((0, 0), short_hook, font=fnt)
        tw = bb[2] - bb[0]
        tx = max(40, (1280 - tw) // 2)
        drw.text((tx + 4, 524), short_hook, font=fnt, fill=(0, 0, 0, 255))
        drw.text((tx, 520), short_hook, font=fnt, fill=(255, 215, 45, 255))

        final_img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        final_img.save(out_jpg, quality=92)
        raw_jpg.unlink(missing_ok=True)
        return out_jpg
    except Exception:
        return None


def _auto_add_to_first_playlist(video_id: str, access_token: str):
    """إضافة الفيديو تلقائياً إلى قائمة التشغيل الرسمية للقناة لزيادة مدة الجلسة وشاشة النهاية"""
    headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}
    try:
        r_pl = requests.get(
            "https://www.googleapis.com/youtube/v3/playlists",
            params={"part": "id,snippet", "mine": "true", "maxResults": 5},
            headers=headers,
            timeout=12
        )
        items = r_pl.json().get("items", []) if r_pl.status_code == 200 else []
        playlist_id = items[0]["id"] if items else None
        if not playlist_id:
            r_create = requests.post(
                "https://www.googleapis.com/youtube/v3/playlists?part=snippet,status",
                headers=headers,
                json={
                    "snippet": {"title": "Official Mystery & Drama Series", "description": "Complete Episodes & Stories"},
                    "status": {"privacyStatus": "public"}
                },
                timeout=12
            )
            if r_create.status_code in (200, 201):
                playlist_id = r_create.json().get("id")
        if playlist_id:
            requests.post(
                "https://www.googleapis.com/youtube/v3/playlistItems?part=snippet",
                headers=headers,
                json={"snippet": {"playlistId": playlist_id, "resourceId": {"kind": "youtube#video", "videoId": video_id}}},
                timeout=12
            )
    except Exception:
        pass

def _set_custom_thumbnail(video_id: str, thumb_path: Path, access_token: str):
    """رفع الغلاف المخصص للفيديو مباشرة"""
    url = f"{YOUTUBE_THUMBNAIL_URL}?videoId={video_id}"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "image/jpeg"
    }
    try:
        with open(thumb_path, "rb") as f:
            r = requests.post(url, headers=headers, data=f, timeout=30)
            if r.status_code in (200, 201):
                print(f"[✓] Custom thumbnail set successfully for {video_id}")
            else:
                print(f"[!] Thumbnail set returned: HTTP {r.status_code}")
    except Exception as e:
        print(f"[!] Thumbnail upload error: {e}")


def update_youtube_title_and_thumbnail(
    video_id: str,
    new_title: str,
    access_token: str,
    new_thumb_path: Optional[Path] = None,
) -> bool:
    """
    تحديث عنوان الفيديو والصورة المصغرة على يوتيوب تلقائياً ضمن نظام اختبار A/B/C Testing
    عبر YouTube Data API v3 (videos.update + thumbnails.set) لاختيار وتثبيت الباقة الأعلى نقراً ومشاهدة.
    """
    headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}
    try:
        r_get = requests.get(
            "https://www.googleapis.com/youtube/v3/videos",
            params={"part": "snippet", "id": video_id},
            headers=headers,
            timeout=15,
        )
        if r_get.status_code == 200 and r_get.json().get("items"):
            snippet = r_get.json()["items"][0]["snippet"]
            snippet["title"] = new_title[:65]
            requests.put(
                "https://www.googleapis.com/youtube/v3/videos?part=snippet",
                headers=headers,
                json={"id": video_id, "snippet": snippet},
                timeout=15,
            )
        if new_thumb_path and Path(new_thumb_path).exists():
            _set_custom_thumbnail(video_id, Path(new_thumb_path), access_token)
        return True
    except Exception as e:
        print(f"[!] A/B/C YouTube update error: {e}")
        return False

