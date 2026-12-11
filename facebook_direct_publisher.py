# -*- coding: utf-8 -*-
"""
محرك النشر المباشر لفيسبوك (Meta Graph API v21.0 - Zero Third-Party)
- مستقل 100% وبدون أي وسيط خارجي.
- يدعم نشر الريلز الرأسي 9:16 (Facebook Reels) عبر POST /{page_id}/video_reels
- يدعم نشر الفيديوهات الطويلة الأفقية 16:9 (Facebook Watch) عبر POST /{page_id}/videos
- يرفع الفيديو بالدقة الكاملة 1080p مباشرة لخوادم فيسبوك.
- يثبت أول تعليق تلقائياً لزيادة التفاعل والخوارزميات.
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
    """استرجاع توكن فيسبوك المخصص للصفحة بالـ Page ID أولاً ثم رقم القناة"""
    env_map = _load_env_map()
    page_id = str(channel_info.get("page_id", "")).strip()
    if page_id:
        tok = env_map.get(f"FB_PAGE_TOKEN_{page_id}")
        if tok:
            return tok

    ch_id = channel_info.get("id", "")
    idx = channel_info.get("channel_index", "")
    if idx:
        tok = env_map.get(f"FB_PAGE_TOKEN_{idx}")
        if tok:
            return tok

    tok = env_map.get(f"FB_PAGE_TOKEN_{ch_id.upper()}")
    if tok:
        return tok

    return env_map.get("FB_PAGE_ACCESS_TOKEN") or env_map.get("FB_ACCESS_TOKEN") or os.getenv("FB_PAGE_ACCESS_TOKEN")

def publish_reel_meta_direct(
    page_id: str,
    video_path: Path,
    caption: str,
    access_token: str,
    first_comment: str = "",
    scheduled_unix_ts: Optional[int] = None,
    thumbnail_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """نشر أو جدولة مقطع ريلز رأسي 9:16 مباشرة عبر Meta Reels API الرسمي"""
    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"ملف الفيديو غير موجود: {video_path}")

    file_size = video_path.stat().st_size
    mode_lbl = f"SCHEDULED ({scheduled_unix_ts})" if scheduled_unix_ts else "PUBLISHED"
    print(f"\n🚀 [META REEL DIRECT - {mode_lbl}] Page ID: {page_id} | File: {video_path.name} ({file_size / 1024 / 1024:.2f} MB)")

    # 1. تهيئة جلسة الرفع
    start_url = f"{GRAPH_BASE_URL}/{page_id}/video_reels"
    start_payload = {
        "upload_phase": "start",
        "access_token": access_token,
    }
    r_start = requests.post(start_url, data=start_payload, timeout=30)
    if r_start.status_code != 200:
        return {"status": "error", "step": "start", "code": r_start.status_code, "response": r_start.text}

    start_data = r_start.json()
    video_id = start_data.get("video_id")
    upload_url = start_data.get("upload_url")
    if not video_id or not upload_url:
        return {"status": "error", "message": "لم يتم استرجاع video_id أو upload_url"}

    # 2. رفع تدفق الفيديو الثنائي
    upload_headers = {
        "Authorization": f"OAuth {access_token}",
        "offset": "0",
        "file_size": str(file_size),
    }
    with video_path.open("rb") as f:
        r_upload = requests.post(upload_url, headers=upload_headers, data=f, timeout=300)

    if r_upload.status_code not in (200, 201):
        return {"status": "error", "step": "upload", "code": r_upload.status_code, "response": r_upload.text}

    # 3. إتمام الجدولة (SCHEDULED) أو النشر وفق التوقيت المحدد
    finish_url = f"{GRAPH_BASE_URL}/{page_id}/video_reels"
    if scheduled_unix_ts and int(scheduled_unix_ts) > int(time.time()) + 900:
        finish_payload = {
            "upload_phase": "finish",
            "access_token": access_token,
            "video_id": video_id,
            "video_state": "SCHEDULED",
            "scheduled_publish_time": str(int(scheduled_unix_ts)),
            "description": caption,
        }
    else:
        finish_payload = {
            "upload_phase": "finish",
            "access_token": access_token,
            "video_id": video_id,
            "video_state": "PUBLISHED",
            "description": caption,
        }
    r_finish = requests.post(finish_url, data=finish_payload, timeout=45)
    if r_finish.status_code not in (200, 201):
        return {"status": "error", "step": "finish", "code": r_finish.status_code, "response": r_finish.text}

    # 3-ب. رفع الصورة المصغرة المخصصة (Thumbnail) إلى الفيديو عبر Graph API مع إعادة المحاولة لحين انتهاء المعالجة الأولية
    cov_jpg = video_path.with_name(f"cover_9x16_{video_path.stem}.jpg")
    cov_png = video_path.with_name(f"cover_9x16_{video_path.stem}.png")
    eff_thumb = (
        (Path(thumbnail_path) if (thumbnail_path and Path(thumbnail_path).exists()) else None)
        or (cov_jpg if cov_jpg.exists() else None)
        or (cov_png if cov_png.exists() else None)
    )
    if eff_thumb and eff_thumb.exists():
        jpg_thumb = eff_thumb.with_name(f"_fb_reel_{eff_thumb.stem}.jpg")
        try:
            from PIL import Image
            Image.open(eff_thumb).convert("RGB").save(jpg_thumb, "JPEG", quality=92)
            eff_thumb = jpg_thumb
        except Exception:
            pass
        for th_attempt in range(3):
            time.sleep(4 if th_attempt == 0 else 6)
            try:
                mime_t = "image/png" if eff_thumb.suffix.lower() == ".png" else "image/jpeg"
                with eff_thumb.open("rb") as tf:
                    r_th = requests.post(
                        f"{GRAPH_BASE_URL}/{video_id}/thumbnails",
                        data={"access_token": access_token, "is_preferred": "true"},
                        files={"source": (eff_thumb.name, tf, mime_t)},
                        timeout=30,
                    )
                with eff_thumb.open("rb") as tf2:
                    requests.post(
                        f"{GRAPH_BASE_URL}/{video_id}",
                        data={"access_token": access_token},
                        files={"thumb": (eff_thumb.name, tf2, mime_t)},
                        timeout=25,
                    )
                if r_th.status_code in (200, 201):
                    print(f"  [✓] تم تطبيق الصورة المصغرة المخصصة بنجاح على الريلز ({eff_thumb.name})")
                    break
                else:
                    print(f"  [!] محاولة رفع الصورة المصغرة #{th_attempt+1}: HTTP {r_th.status_code} ({r_th.text[:120]})")
            except Exception as th_e:
                print(f"  [!] تحذير رفع الصورة المصغرة #{th_attempt+1}: {th_e}")

    # 4. نشر التعليق الأول المثبت
    comment_id = None
    if first_comment:
        time.sleep(3)
        try:
            cmt_url = f"{GRAPH_BASE_URL}/{video_id}/comments"
            r_cmt = requests.post(cmt_url, data={"message": first_comment, "access_token": access_token}, timeout=20)
            if r_cmt.status_code in (200, 201):
                comment_id = r_cmt.json().get("id")
        except Exception:
            pass

    return {
        "status": "scheduled" if (scheduled_unix_ts and int(scheduled_unix_ts) > int(time.time()) + 900) else "success",
        "video_id": video_id,
        "scheduled_unix_ts": scheduled_unix_ts,
        "comment_id": comment_id,
        "direct_url": f"https://www.facebook.com/reel/{video_id}",
    }

def publish_long_video_meta_direct(
    page_id: str,
    video_path: Path,
    title: str,
    description: str,
    access_token: str,
    first_comment: str = "",
    scheduled_unix_ts: Optional[int] = None,
    thumbnail_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """نشر أو جدولة فيديو وثائقي طويل 16:9 مباشرة عبر Meta Graph Video API"""
    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"ملف الفيديو غير موجود: {video_path}")

    file_size = video_path.stat().st_size
    mode_lbl = f"SCHEDULED ({scheduled_unix_ts})" if scheduled_unix_ts else "PUBLISHED"
    print(f"\n🚀 [META LONG VIDEO DIRECT - {mode_lbl}] Page ID: {page_id} | Title: {title} ({file_size / 1024 / 1024:.2f} MB)")

    # استخراج أحدث فيديو سابق على الصفحة لوضعه كـ "رابط الفيديو التالي" + زر متابعة/اشتراك الصفحة في إعدادات الفيديو والتعليق المثبت
    next_fb_video_url = ""
    page_subscribe_url = f"https://www.facebook.com/{page_id}"
    try:
        r_prev = requests.get(
            f"{GRAPH_BASE_URL}/{page_id}/videos",
            params={"fields": "id,title", "limit": 4, "access_token": access_token},
            timeout=12,
        )
        if r_prev.status_code == 200:
            for pv in r_prev.json().get("data", []):
                if pv.get("id"):
                    next_fb_video_url = f"https://www.facebook.com/watch/?v={pv['id']}"
                    break
    except Exception:
        pass

    is_ar_desc = any("\u0600" <= c <= "\u06FF" for c in (title + description))
    if is_ar_desc:
        end_cta_lines = []
        if next_fb_video_url:
            end_cta_lines.append(f"🎬 شاهد الفيلم الوثائقي التالي مباشرة: {next_fb_video_url}")
        end_cta_lines.append(f"🔔 اشترك وتابع الصفحة الرسمية ليصلك كل جديد: {page_subscribe_url}")
    else:
        end_cta_lines = []
        if next_fb_video_url:
            end_cta_lines.append(f"🎬 Watch the Next Documentary Here: {next_fb_video_url}")
        end_cta_lines.append(f"🔔 Follow & Subscribe to the Official Page: {page_subscribe_url}")
    end_cta_block = "\n".join(end_cta_lines)
    if end_cta_block and page_subscribe_url not in description:
        description = f"{description.strip()}\n\n━━━━━━━━━━━━━━━━━━━━\n{end_cta_block}"

    cov_jpg = video_path.with_name(f"cover_16x9_{video_path.stem}.jpg")
    cov_png = video_path.with_name(f"cover_16x9_{video_path.stem}.png")
    eff_thumb = (
        (Path(thumbnail_path) if (thumbnail_path and Path(thumbnail_path).exists()) else None)
        or (cov_jpg if cov_jpg.exists() else None)
        or (cov_png if cov_png.exists() else None)
    )
    if eff_thumb and eff_thumb.exists():
        jpg_t = eff_thumb.with_name(f"_fb_long_{eff_thumb.stem}.jpg")
        try:
            from PIL import Image
            Image.open(eff_thumb).convert("RGB").save(jpg_t, "JPEG", quality=92)
            eff_thumb = jpg_t
        except Exception:
            pass

    url = f"{GRAPH_VIDEO_BASE_URL}/{page_id}/videos"
    data = {
        "title": title[:255],
        "description": description,
        "access_token": access_token,
    }
    if scheduled_unix_ts and int(scheduled_unix_ts) > int(time.time()) + 900:
        data["published"] = "false"
        data["scheduled_publish_time"] = str(int(scheduled_unix_ts))

    with open(video_path, "rb") as f_vid:
        files = {"source": (video_path.name, f_vid, "video/mp4")}
        thumb_fh = None
        if eff_thumb and eff_thumb.exists():
            thumb_fh = open(eff_thumb, "rb")
            files["thumb"] = (eff_thumb.name, thumb_fh, "image/png" if eff_thumb.suffix.lower() == ".png" else "image/jpeg")
        try:
            r = requests.post(url, data=data, files=files, timeout=600)
        finally:
            if thumb_fh:
                thumb_fh.close()

    if r.status_code in (200, 201):
        resp_data = r.json()
        video_id = resp_data.get("id")
        print(f"  [✓] تم رفع ونشر الفيديو الطويل بنجاح! Video ID: {video_id}")
        if eff_thumb and eff_thumb.exists() and video_id:
            for th_attempt in range(3):
                time.sleep(3 if th_attempt == 0 else 5)
                try:
                    with eff_thumb.open("rb") as tf:
                        r_th = requests.post(
                            f"{GRAPH_BASE_URL}/{video_id}/thumbnails",
                            data={"access_token": access_token, "is_preferred": "true"},
                            files={"source": (eff_thumb.name, tf, "image/png" if eff_thumb.suffix.lower() == ".png" else "image/jpeg")},
                            timeout=30,
                        )
                    if r_th.status_code in (200, 201):
                        print(f"  [✓] تم تثبيت الصورة المصغرة المخصصة للفيديو الطويل ({eff_thumb.name})")
                        break
                except Exception:
                    pass
        
        # التعليق الأول التفاعلي شاملاً رابط الفيديو التالي وزر الاشتراك
        comment_id = None
        full_first_comment = first_comment.strip()
        if end_cta_block and next_fb_video_url and next_fb_video_url not in full_first_comment:
            full_first_comment = f"{full_first_comment}\n\n{end_cta_block}".strip()
        if full_first_comment and video_id:
            time.sleep(4)
            try:
                cmt_url = f"{GRAPH_BASE_URL}/{video_id}/comments"
                r_cmt = requests.post(cmt_url, data={"message": full_first_comment, "access_token": access_token}, timeout=20)
                if r_cmt.status_code in (200, 201):
                    comment_id = r_cmt.json().get("id")
            except Exception:
                pass

        return {
            "status": "success",
            "video_id": video_id,
            "comment_id": comment_id,
            "direct_url": f"https://www.facebook.com/watch/?v={video_id}",
        }
    else:
        print(f"  [!] فشل رفع الفيديو الطويل: HTTP {r.status_code} -> {r.text[:200]}")
        return {"status": "error", "code": r.status_code, "response": r.text}

if __name__ == "__main__":
    print("Meta Facebook Direct Publisher (Reels & Long Video) Ready!")
