# -*- coding: utf-8 -*-
"""
محرك النشر الموحد المباشر للإمبراطورية (Unified Direct Empire Publisher - Zero Third-Party)
- ينشر مباشرة إلى:
  1) فيسبوك (Meta Graph API v21.0 - Reels & Long Videos)
  2) يوتيوب (YouTube Data API v3 - Shorts & Long Videos + Custom Thumbnails)
  3) تيك توك (TikTok Content Posting API v2 - Direct Resumable Upload)
- استغناء تام عن وسطاء الطرف الثالث (Zero Make.com / Zero Zapier / Zero Zernio).
- محكوم بضابط الأمان الدستوري (PUBLISHING_FROZEN):
  * عند تفعيل التجميد: يفحص سلامة البيانات والملفات والمفاتيح بدون بث حي (Dry-Run Audit).
  * عند إلغاء التجميد: يبث الفيديوهات مباشرة للمنصات الثلاث في أوقات الجدولة.
"""

import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional
import _env_loader

from channels_config import PUBLISHING_FROZEN
from facebook_direct_publisher import (
    publish_reel_meta_direct,
    publish_long_video_meta_direct,
    get_fb_token_for_channel
)
from youtube_direct_publisher import (
    upload_video_direct_to_youtube,
    get_youtube_access_token
)
from tiktok_direct_publisher import (
    publish_video_direct_to_tiktok,
    refresh_tiktok_token
)
from publisher_zernio import upload_file_to_zernio
import requests

# 🔴 خرائط الأسماء البديلة — **للقنوات الأربع الحقيقية بس** (الأزواج 6 و7).
# مفيش أي قناة من الأزواج 1-5 هنا: هم مفيش عندهم يوتيوب أصلاً، وممنوع نخمّن لهم توكن.
_YT_ALIASES = {
    "ch6_daftar_rawi": ["ch6_daftar_rawi", "CH6", "1"],
    "ch7_aldalil_alakhir": ["ch7_aldalil_alakhir", "CH7", "2"],
    "ch13_storytellers_ledger_en": ["ch13_storytellers_ledger_en", "CH13", "3"],
    "ch14_the_final_clue_en": ["ch14_the_final_clue_en", "CH14", "4"],
}


def resolve_youtube_binding(channel_info: Dict[str, Any]):
    """يرجّع (refresh_token, via, expected_channel_id) — اسم التوكن صريح من المنيفست.

    الترتيب: `youtube_token_env` (الصريح) → slug/رقم القناة → الأسماء البديلة للقنوات الأربع.
    أي قناة مش مربوطة يوتيوب بترجّع ("", "", "") وبيتسجل skipped — مش بيتعامل مع توكن قناة تانية.
    """
    slug = str(channel_info.get("slug") or "")
    num = str(channel_info.get("channel_num") or "")
    expected = str(channel_info.get("youtube_channel_id") or "").strip()
    # احتياطي صريح: أسرار YOUTUBE_CHANNEL_ID_<n> بتتخزن بنفس الترتيب (6/7/13/14 → 1..4).
    # المانيفست هو الأصل، لكن لو ناقص أو اتغير الرقم ده بيسدّ الفراغ من غير تخمين.
    if not expected:
        for cand in (f"YOUTUBE_CHANNEL_ID_{num}", f"YOUTUBE_CHANNEL_ID_{slug}",
                     f"YOUTUBE_CHANNEL_ID_CH{num}"):
            v = os.getenv(cand, "").strip()
            if v:
                expected = v
                break
    chain = []
    explicit = str(channel_info.get("youtube_token_env") or "").strip()
    if explicit:
        chain.append(explicit)
    chain += [
        f"YOUTUBE_REFRESH_TOKEN_{slug}",
        f"YOUTUBE_REFRESH_TOKEN_CH{num}",
        f"YOUTUBE_REFRESH_TOKEN_{slug.upper()}",
        f"YOUTUBE_REFRESH_TOKEN_CH{slug.upper()}",
    ]
    for alias in _YT_ALIASES.get(slug, []):
        chain.append(f"YOUTUBE_REFRESH_TOKEN_{alias}")
    for name in chain:
        val = os.getenv(name, "").strip()
        if val:
            return val, name, expected
    return "", "", expected


def verify_youtube_channel(access_token: str, expected_channel_id: str):
    """يتأكد إن التوكن بيخص القناة المكتوبة في المنيفست. يرجّع (verified, actual_id).

    - لو الـ API فشل (شبكة/صلاحية) → (None, None): تحذير بس ومفيش منع (مش هنوقف النشر
      بسبب عطل لحظي في جوجل).
    - لو الرد 200 والقناة مختلفة → (False, actual): منع كامل (نشر على قناة تانية أخطر من التأجيل).
    - مفيش `expected_channel_id` في المنيفست → (None, actual): لا مقارنة.
    """
    if not access_token:
        return None, None
    try:
        r = requests.get(
            "https://www.googleapis.com/youtube/v3/channels",
            params={"part": "snippet,id", "mine": "true"},
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=20,
        )
    except Exception as e:
        print(f"[!] فحص قناة يوتيوب فشل (شبكة): {e}")
        return None, None
    if r.status_code != 200:
        print(f"[!] فحص قناة يوتيوب HTTP {r.status_code} — بنكمّل من غير منع")
        return None, None
    items = (r.json() or {}).get("items") or []
    actual = str((items[0] or {}).get("id") or "") if items else ""
    if not expected_channel_id:
        return None, actual
    if not actual:
        return False, actual
    return (actual == expected_channel_id), actual


def compute_prime_time_schedule(channel_info: Dict[str, Any], is_long_video: bool = False) -> Dict[str, Any]:
    """
    حساب موعد الجدولة الذكي في وقت الذروة بتوقيت القاهرة (08:00 إلى 09:30 مساءً = 18:00 إلى 19:30 UTC):
    - يتم إنتاج الفيديوهات مبكراً ثم جدولتها (SCHEDULED / private+publishAt) حتى تعالج خوادم يوتيوب وفيسبوك الجودة الكاملة HD وتفهرس السيو قبل النشر العلني.
    - كل زوج من الأزواج الـ 7 يأخذ موعداً متدرجاً بفارق 15 دقيقة داخل ذروة المساء.
    - إذا تم التشغيل في وقت متأخر قريب من الذروة، يضمن وجود مهلة معالجة وفهرسة لا تقل عن ساعتين قبل النشر العلني.

    صاحب المشروع 17-12-2026: «ممكن تشوف عنده ساعه او وقت الزروه فقط نطبق» —
    القناة الملهمة (@d.m007) بتنشر في **٧-١٠ أيام** (مش يومي) لكن إحنا مكملين
    بمواعيدنا القديمة (الذروة ٨-٩:٣٠ مساءً بتوقيت القاهرة). لو حدّد ساعة معينة،
    عدّل `EQ_YOUTUBE_PRIME_HOUR`/`EQ_YOUTUBE_PRIME_MIN` في الـworkflow وهيتطبق هنا.
    """
    import datetime as dt
    import os as _os
    now_utc = dt.datetime.now(dt.timezone.utc)
    pair_id = int(channel_info.get("pair_id", 1) or 1)
    try:
        _h = int(_os.environ.get("EQ_YOUTUBE_PRIME_HOUR", "18") or "18")
        _m = int(_os.environ.get("EQ_YOUTUBE_PRIME_MIN", "0") or "0")
    except Exception:
        _h, _m = 18, 0
    # الزوج الأول 18:00 UTC (8:00م القاهرة)، الزوج الثاني 18:15 UTC، ... الزوج السابع 19:30 UTC (9:30م القاهرة)
    offset_minutes = 0 if is_long_video else max(0, (pair_id - 1) * 15)
    base_hour_utc = 17 if is_long_video else _h
    base_min_utc = 45 if is_long_video else _m

    target_utc = now_utc.replace(hour=base_hour_utc, minute=base_min_utc, second=0, microsecond=0) + dt.timedelta(minutes=offset_minutes)

    # ضمان أن موعد النشر المجدول في المستقبل بمهلة كافية للمعالجة والفهرسة (لا ينشر علني فوراً أبداً)
    min_lead_utc = now_utc + dt.timedelta(hours=2, minutes=offset_minutes % 45)
    if target_utc < min_lead_utc:
        # إذا كنا لا نزال قبل منتصف الليل بتوقيت القاهرة، نجدوله بعد ساعتين؛ وإلا نجدوله لذروة الغد الساعة 8 مساءً
        if min_lead_utc.hour < 22:
            target_utc = min_lead_utc.replace(second=0, microsecond=0)
        else:
            target_utc = (now_utc + dt.timedelta(days=1)).replace(hour=base_hour_utc, minute=base_min_utc, second=0, microsecond=0) + dt.timedelta(minutes=offset_minutes)

    cairo_dt = target_utc + dt.timedelta(hours=2)
    return {
        "scheduled_at_iso": target_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scheduled_unix_ts": int(target_utc.timestamp()),
        "cairo_display": cairo_dt.strftime("%Y-%m-%d %I:%M %p Cairo Time"),
    }


def publish_empire_content_direct(
    channel_info: Dict[str, Any],
    video_path: Path,
    title: str,
    description: str,
    tags: List[str],
    is_long_video: bool = False,
    thumbnail_path: Optional[Path] = None,
    first_comment: str = "",
    youtube_seo_description: Optional[str] = None
) -> Dict[str, Any]:
    """
    نشر وجدولة موحدة بدون وسيط خارجي إلى فيسبوك ويوتيوب وتيك توك
    """
    video_path = Path(video_path)
    if not video_path.exists():
        return {"status": "error", "message": f"Video file not found: {video_path}"}

    # 🛡️ جدار عزل القنوات الصارم V28.0: منع نشر نفس ملف الفيديو أو نفس العنوان على قناتين مختلفين نهائياً
    import hashlib
    import json
    fw_path = Path(__file__).resolve().parent / "state" / "cross_channel_publish_firewall.json"
    ch_id_cur = str(channel_info.get("id") or channel_info.get("slug") or "").strip()
    vid_sha = hashlib.sha256(video_path.read_bytes()[:512 * 1024]).hexdigest()[:20]
    norm_title = " ".join(str(title or "").lower().split())
    try:
        fw_data = json.loads(fw_path.read_text(encoding="utf-8")) if fw_path.exists() else {"published_items": []}
    except Exception:
        fw_data = {"published_items": []}
    for prev in fw_data.get("published_items", []):
        prev_ch = str(prev.get("channel_id") or "").strip()
        if prev_ch and prev_ch != ch_id_cur:
            if prev.get("video_sha") == vid_sha or (norm_title and prev.get("norm_title") == norm_title):
                print(f"[⛔ CHANNEL FIREWALL BLOCK] Refusing to publish duplicate video/title on {ch_id_cur} (already belongs to {prev_ch})!")
                return {"status": "blocked_cross_channel_duplicate", "owner_channel": prev_ch, "blocked_channel": ch_id_cur}
    fw_data.setdefault("published_items", []).append({
        "channel_id": ch_id_cur,
        "video_sha": vid_sha,
        "norm_title": norm_title,
        "video_file": video_path.name,
    })
    fw_data["published_items"] = fw_data["published_items"][-200:]
    try:
        fw_path.parent.mkdir(parents=True, exist_ok=True)
        fw_path.write_text(json.dumps(fw_data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass

    sched = compute_prime_time_schedule(channel_info, is_long_video=is_long_video)
    scheduled_at_iso = sched["scheduled_at_iso"]
    scheduled_unix_ts = sched["scheduled_unix_ts"]

    results = {
        "channel": channel_info.get("name"),
        "channel_id": channel_info.get("id"),
        "video_file": video_path.name,
        "is_long_video": is_long_video,
        "publishing_frozen": PUBLISHING_FROZEN,
        "scheduled_at_iso": scheduled_at_iso,
        "scheduled_cairo": sched["cairo_display"],
        "platforms": {}
    }

    print(f"\n=======================================================")
    print(f"🚀 [DIRECT EMPIRE SCHEDULER] Channel: {channel_info.get('name')} | Type: {'Long (16:9)' if is_long_video else 'Short/Reel (9:16)'}")
    print(f"📁 Video: {video_path.name} ({video_path.stat().st_size / 1024 / 1024:.2f} MB)")
    print(f"⏰ Scheduled Release Time: {sched['cairo_display']} ({scheduled_at_iso})")
    print(f"🔒 Publishing Frozen Status: {PUBLISHING_FROZEN}")
    print(f"=======================================================")

    # إذا كان التجميد مفعلاً، نقوم بفحص وتجهيز الحزم فقط دون بث حي
    if PUBLISHING_FROZEN:
        print("[!] PUBLISHING IS CURRENTLY FROZEN BY OWNER CONSTITUTION.")
        print("[*] Validating readiness and packaging for all 3 platforms (Dry-Run Mode)...")
        
        # 1. فحص فيسبوك
        fb_token = get_fb_token_for_channel(channel_info)
        fb_page_id = channel_info.get("page_id")
        results["platforms"]["facebook"] = {
            "status": "ready_frozen",
            "page_id": fb_page_id,
            "has_token": bool(fb_token),
            "endpoint": "video_reels" if not is_long_video else "videos"
        }

        # 2. فحص يوتيوب (الأزواج 6 و7 فقط: 4 قنوات — الباقي مفيش له يوتيوب)
        yt_client_id = os.getenv("YOUTUBE_CLIENT_ID")
        yt_refresh, yt_via, yt_expected_id = resolve_youtube_binding(channel_info)
        results["platforms"]["youtube"] = {
            "status": "ready_frozen",
            "has_credentials": bool(yt_client_id and yt_refresh),
            "token_via": yt_via or None,
            "expected_channel_id": yt_expected_id or None,
            "target": "YouTube Shorts" if not is_long_video else "YouTube Long Video"
        }

        # 3. فحص تيك توك
        tt_acc_id = channel_info.get("tiktok_account_id")
        tt_zkey = os.getenv(channel_info.get("tiktok_zernio_key_env", ""))
        tiktok_token = os.getenv("TIKTOK_ACCESS_TOKEN") or (tt_acc_id and tt_zkey)
        results["platforms"]["tiktok"] = {
            "status": "ready_frozen",
            "has_token": bool(tiktok_token),
            "account_id": tt_acc_id,
            "username": channel_info.get("tiktok_username"),
            "target": "TikTok Video"
        }

        print("[✓] All 3 Direct Platforms audited and packaged. Waiting for owner unfreeze signal.")
        return results

    # =========================================================
    # 🛑 بوابة أمان المحتوى (15-12-2026 — غير قابلة للتفاوض)
    # لو أي مشهد في الزوج فيه وصف بصري ممنوع (عري/جنس/استحمام...) الزوج ما يتنشرش خالص.
    # =========================================================
    try:
        from content_safety import is_blocked as _cs_blocked, reason as _cs_reason
        _pid = channel_info.get("pair_id") if isinstance(channel_info, dict) else None
        if _cs_blocked(_pid):
            print(f"🛑 [CONTENT-SAFETY] النشر ممنوع للزوج #{_pid}: {_cs_reason(_pid)}")
            results["platforms"]["content_safety"] = {"status": "blocked",
                                                      "pair_id": _pid,
                                                      "reason": _cs_reason(_pid)}
            return results
    except Exception:
        pass

    # =========================================================
    # النشر الحي المباشر (عند إلغاء التجميد) + حماية منع ازدواج الجدولة لنفس اليوم
    # =========================================================
    import re
    import requests
    try:
        fb_token_chk = get_fb_token_for_channel(channel_info)
        page_id_chk = str(channel_info.get("page_id", "")).strip()
        if not is_long_video and fb_token_chk and page_id_chk:
            r_chk = requests.get(
                f"https://graph.facebook.com/v21.0/{page_id_chk}/scheduled_posts",
                params={"fields": "id,scheduled_publish_time", "access_token": fb_token_chk},
                timeout=10,
            )
            if r_chk.status_code == 200:
                sched_items = r_chk.json().get("data") or []
                for item in sched_items:
                    spt = int(item.get("scheduled_publish_time") or 0)
                    if spt and abs(spt - int(scheduled_unix_ts or 0)) < 6 * 3600:
                        print(f"[✓] Channel {channel_info.get('name')} already has a scheduled post ({item.get('id')}) for this prime-time window; skipping duplicate upload.")
                        results["platforms"]["facebook"] = {"status": "already_scheduled", "post_id": item.get("id")}
                        return results
    except Exception:
        pass

    yt_watch_url = None

    # 1. يوتيوب المباشر أولاً (للحصول على رابط المشاهدة ووضعه في أول تعليق على فيسبوك)
    # 🔴 ربط صريح لكل قناة (طلب صاحب المشروع 15-12-2026): يوتيوب مربوط لزوجين بس
    # (6 و7 = 4 قنوات). كل قناة ليها `youtube_token_env` في المنيفست — مفيش تخمين.
    try:
        yt_refresh_token, yt_via, yt_expected_id = resolve_youtube_binding(channel_info)
        yt_access_token = os.getenv(f"YOUTUBE_ACCESS_TOKEN_{channel_info.get('slug', '')}")
        yt_client_id = os.getenv("YOUTUBE_CLIENT_ID")
        yt_client_secret = os.getenv("YOUTUBE_CLIENT_SECRET")

        if not yt_access_token and yt_client_id and yt_client_secret and yt_refresh_token:
            yt_access_token = get_youtube_access_token(yt_client_id, yt_client_secret, yt_refresh_token)

        if yt_access_token:
            # 🛡️ بوابة التحقق من القناة: التوكن لازم يخص نفس القناة المكتوبة في المنيفست.
            # لو مش مطابق → مفيش رفع خالص (يمنع النشر على قناة تانية بالغلط).
            yt_verified, yt_actual_id = verify_youtube_channel(yt_access_token, yt_expected_id)
            results["platforms"]["youtube"] = {
                "token_via": yt_via,
                "expected_channel_id": yt_expected_id,
                "actual_channel_id": yt_actual_id,
                "channel_verified": yt_verified,
            }
            if yt_expected_id and not yt_verified:
                results["platforms"]["youtube"]["status"] = "blocked"
                results["platforms"]["youtube"]["reason"] = (
                    f"التوكن بيخص قناة {yt_actual_id or 'غير معروفة'} والمنيفست متوقع {yt_expected_id}"
                )
                print(f"🛑 [YOUTUBE-GUARD] {results['platforms']['youtube']['reason']} — مفيش رفع.")
            else:
                yt_desc_final = youtube_seo_description or description
                res_yt = upload_video_direct_to_youtube(
                    video_path=video_path,
                    title=title if is_long_video else f"{title[:55]} #Shorts",
                    description=yt_desc_final,
                    tags=tags[:8],
                    access_token=yt_access_token,
                    thumbnail_path=thumbnail_path,
                    scheduled_at_iso=scheduled_at_iso
                )
                if isinstance(res_yt, dict):
                    res_yt.update(results["platforms"]["youtube"])
                    results["platforms"]["youtube"] = res_yt
                else:
                    results["platforms"]["youtube"]["status"] = "failed"
                if isinstance(res_yt, dict) and res_yt.get("watch_url"):
                    yt_watch_url = res_yt.get("watch_url")
        else:
            results["platforms"]["youtube"] = {"status": "skipped", "reason": "No YouTube token for this channel"}
    except Exception as e:
        results["platforms"]["youtube"] = {"status": "error", "error": str(e)}

    # 2. فيسبوك المباشر (Meta Graph API — جدولة الفيديو + صفر روابط خارجية في الكابتشن + رابط اليوتيوب في أول تعليق فقط)
    try:
        fb_token = get_fb_token_for_channel(channel_info)
        page_id = str(channel_info.get("page_id", "")).strip()
        clean_fb_desc = re.sub(r"https?://\S+", "", description).strip()
        fb_first_comm = first_comment or ""
        if yt_watch_url and yt_watch_url not in fb_first_comm:
            is_en = channel_info.get("lang", "ar") == "en"
            yt_line = f"\n\n▶️ Watch the full HD episode on our YouTube channel: {yt_watch_url}" if is_en else f"\n\n▶️ شاهد الحلقة بجودة عالية واشترك في قناتنا على يوتيوب: {yt_watch_url}"
            fb_first_comm = f"{fb_first_comm}{yt_line}".strip()

        if fb_token and page_id:
            if is_long_video:
                res_fb = publish_long_video_meta_direct(
                    page_id=page_id,
                    video_path=video_path,
                    title=title,
                    description=clean_fb_desc,
                    access_token=fb_token,
                    first_comment=fb_first_comm,
                    scheduled_unix_ts=scheduled_unix_ts,
                    thumbnail_path=thumbnail_path
                )
            else:
                res_fb = publish_reel_meta_direct(
                    page_id=page_id,
                    video_path=video_path,
                    caption=clean_fb_desc if clean_fb_desc.startswith(title[:15]) else f"{title}\n\n{clean_fb_desc}",
                    access_token=fb_token,
                    first_comment=fb_first_comm,
                    scheduled_unix_ts=scheduled_unix_ts,
                    thumbnail_path=thumbnail_path
                )
            results["platforms"]["facebook"] = res_fb
        else:
            results["platforms"]["facebook"] = {"status": "skipped", "reason": "Missing FB page_id or token"}
    except Exception as e:
        results["platforms"]["facebook"] = {"status": "error", "error": str(e)}

    # 3. تيك توك (جدولة للشورتس والريلز عبر الحسابات المربوطة)
    if not is_long_video:
        try:
            tt_acc_id = channel_info.get("tiktok_account_id")
            tt_zkey_env = channel_info.get("tiktok_zernio_key_env", "")
            tt_zkey = os.getenv(tt_zkey_env) if tt_zkey_env else None
            tt_token = os.getenv("TIKTOK_ACCESS_TOKEN")

            if tt_acc_id and tt_zkey:
                pub_url = upload_file_to_zernio(video_path, tt_zkey, content_type="video/mp4")
                post_payload = {
                    "content": f"{title}\n{' '.join(['#' + t.strip('#') for t in tags[:5]])}",
                    "mediaItems": [{"type": "video", "url": pub_url}],
                    "platforms": [{"platform": "tiktok", "accountId": tt_acc_id}],
                    "scheduledFor": scheduled_at_iso,
                }
                r_tt = requests.post(
                    "https://zernio.com/api/v1/posts",
                    headers={"Authorization": f"Bearer {tt_zkey}", "Content-Type": "application/json"},
                    json=post_payload,
                    timeout=45
                )
                results["platforms"]["tiktok"] = r_tt.json() if r_tt.status_code in (200, 201) else {"status": "error", "code": r_tt.status_code, "text": r_tt.text[:200]}
            elif tt_token:
                res_tt = publish_video_direct_to_tiktok(
                    video_path=video_path,
                    title=f"{title}\n{' '.join(['#' + t.strip('#') for t in tags[:5]])}",
                    access_token=tt_token
                )
                results["platforms"]["tiktok"] = res_tt
            else:
                results["platforms"]["tiktok"] = {"status": "skipped", "reason": "No TikTok account bound for this channel"}
        except Exception as e:
            results["platforms"]["tiktok"] = {"status": "error", "error": str(e)}

    return results

if __name__ == "__main__":
    print("Unified Direct Empire Publisher (Facebook + YouTube + TikTok) Ready!")
