# -*- coding: utf-8 -*-
"""
محرك النشر التلقائي عبر Zernio REST API (Facebook Reels Publisher Engine)
يدعم الحسابات المتعددة، الرفع السريع عبر Cloudflare R2 Presigned URLs، والنشر كـ Reels مع التعليق الأول.
"""

import os
import requests
from pathlib import Path

ENV_PATH = Path(__file__).resolve().parent / ".env"

def _load_env_map():
    env_map = {}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env_map[k.strip()] = v.strip().strip("'\"")
    return env_map

def upload_file_to_zernio(file_path: Path, api_key: str, content_type: str = "video/mp4") -> str:
    """رفع الفيديو بسرعة فائقة إلى سيرفرات التخزين السحابي والحصول على الرابط العام"""
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    file_size = file_path.stat().st_size
    filename = file_path.name

    # 1. طلب Presigned URL
    presign_url = "https://zernio.com/api/v1/media/presign"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "filename": filename,
        "contentType": content_type,
        "size": file_size
    }

    print(f"[*] Requesting presigned upload URL for {filename} ({file_size / 1024 / 1024:.2f} MB)...")
    r = requests.post(presign_url, headers=headers, json=payload, timeout=20)
    if r.status_code != 200:
        raise RuntimeError(f"Presign request failed ({r.status_code}): {r.text}")

    data = r.json()
    upload_url = data["uploadUrl"]
    public_url = data["publicUrl"]

    # 2. رفع الملف إلى S3/R2 مباشرة
    print(f"[*] Uploading video stream directly to Cloud Storage...")
    with open(file_path, "rb") as f:
        put_headers = {"Content-Type": content_type}
        put_r = requests.put(upload_url, data=f, headers=put_headers, timeout=180)
        if put_r.status_code not in (200, 201):
            raise RuntimeError(f"Direct stream upload failed ({put_r.status_code}): {put_r.text}")

    print(f"[✓] Media uploaded successfully! CDN URL: {public_url}")
    return public_url

def publish_channel_reel(channel_info: dict, video_path: str, caption: str, first_comment: str = "") -> dict:
    """نشر Reel للصفحة المحددة باستخدام مفتاح Zernio المناسب لها وتثبيت أول تعليق"""
    env_map = _load_env_map()
    key_var = channel_info.get("zernio_key_var", "ZERNIO_KEY_1")
    api_key = env_map.get(key_var) or os.getenv(key_var)

    if not api_key:
        # ── احتياطي بتكلفة صفر: النشر المباشر عبر Meta Graph API ──
        # القنوات 6 و7 معندهاش مفاتيح Zernio، لكن عندها توكن صفحة فيسبوك شغّال.
        # النشر المباشر مجاني تماماً ومش محتاج أي وسيط.
        print(f"[!] {key_var} مش موجود — بنحوّل للنشر المباشر على Meta Graph API")
        try:
            from facebook_direct_publisher import (get_fb_token_for_channel,
                                                   publish_reel_meta_direct)
            _tok = get_fb_token_for_channel(channel_info)
            _pid = str(channel_info.get("page_id") or "").strip()
            if _tok and _pid:
                _r = publish_reel_meta_direct(
                    page_id=_pid,
                    video_path=Path(video_path),
                    caption=caption,
                    access_token=_tok,
                    first_comment=first_comment,
                )
                _r = dict(_r or {})
                _r.setdefault("status", "success")
                _r["via"] = "meta_direct_fallback"
                print(f"[✓] اتنشر مباشرة على فيسبوك (بدون Zernio): {_r.get('status')}")
                return _r
            print("[!] مفيش توكن صفحة أو page_id — مش هينفع النشر المباشر كمان")
        except Exception as e:
            print(f"[!] النشر المباشر فشل: {e}")
        return {"status": "error", "error": f"Missing {key_var}",
                "hint": "ضيف ZERNIO_KEY للقناة دي، أو اتأكد من FB_PAGE_TOKEN_<page_id>"}

    account_id = channel_info.get("account_id")
    if not account_id:
        print(f"[!] No account_id defined for {channel_info['name']}")
        return {"status": "error", "error": "Missing account_id"}

    print(f"\n🚀 [PUBLISHING REEL] To Page: '{channel_info['name']}' (Account: {account_id})")
    
    # 1. رفع الفيديو
    v_path = Path(video_path)
    public_media_url = upload_file_to_zernio(v_path, api_key, content_type="video/mp4")

    # 2. إرسال أمر النشر كـ Reel
    post_payload = {
        "content": caption,
        "mediaItems": [
            {
                "type": "video",
                "url": public_media_url
            }
        ],
        "platforms": [
            {
                "platform": "facebook",
                "accountId": account_id,
                "platformSpecificData": {
                    "isReel": True
                }
            }
        ],
        "publishNow": True
    }

    post_url = "https://zernio.com/api/v1/posts"
    post_headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    print(f"[*] Calling Zernio Publish API...")
    res = requests.post(post_url, headers=post_headers, json=post_payload, timeout=40)
    
    if res.status_code in (200, 201):
        res_data = res.json()
        post_id = res_data.get("post", {}).get("_id")
        print(f"[🎉] Reel published successfully! Post ID: {post_id}")
        return {"status": "success", "post_id": post_id, "response": res_data}
    else:
        print(f"[!] Publish failed ({res.status_code}): {res.text}")
        return {"status": "error", "code": res.status_code, "response": res.text}

if __name__ == "__main__":
    from branding_manifest import MASTER_EMPIRE_CHANNELS
    print(f"Publisher ready for {len(MASTER_EMPIRE_CHANNELS)} mapped channels!")
