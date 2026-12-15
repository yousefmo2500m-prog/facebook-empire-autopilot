# -*- coding: utf-8 -*-
"""يتحقق من مسار النشر لكل القنوات الـ14 — باستخدام نفس الـ resolver الموجود في direct_empire_publisher.

🔴 يوتيوب وتيك توك مربوطين لزوجين بس (الأزواج 6 و7 = 4 قنوات لكل منصة) —
باقي الأزواج فيسبوك فقط. أي قناة ليها `youtube_token_env` في المنيفست هي الوحيدة
اللي المفروض يُتوقع لها يوتيوب.
"""
import os
import _env_loader
from branding_manifest import MASTER_EMPIRE_CHANNELS as M
from direct_empire_publisher import resolve_youtube_binding, verify_youtube_channel, get_youtube_access_token


def tiktok_bound(c):
    return bool(c.get("tiktok_account_id") and c.get("tiktok_zernio_key_env")
                and os.getenv(c.get("tiktok_zernio_key_env", "")))


print(f"{'pair':5}{'lang':6}{'slug':32}{'YT':4}{'via':38}{'TT':4}")
yt_ok = tt_ok = 0
for c in sorted(M, key=lambda x: (x.get("pair_id") or 0, x.get("lang") or "")):
    rt, via, expected = resolve_youtube_binding(c)
    has_yt = bool(os.getenv("YOUTUBE_CLIENT_ID") and os.getenv("YOUTUBE_CLIENT_SECRET") and rt)
    has_tt = tiktok_bound(c)
    yt_ok += has_yt
    tt_ok += has_tt
    print(f"{c.get('pair_id'):<5}{c.get('lang'):<6}{str(c.get('slug'))[:30]:32}"
          f"{'YES' if has_yt else '-':4}{(via or '-')[:36]:38}{'YES' if has_tt else '-':4}")

print(f"\n=== يوتيوب: {yt_ok}/14 قناة | تيك توك: {tt_ok}/14 قناة ===")
print("client_id:", bool(os.getenv('YOUTUBE_CLIENT_ID')), "| secret:", bool(os.getenv('YOUTUBE_CLIENT_SECRET')))

# فحص حي: كل توكن يوتيوب لازم يخص القناة المكتوبة في المنيفست (منع النشر على قناة تانية)
print("\n=== فحص تطابق القناة (حي) ===")
bad = 0
for c in sorted(M, key=lambda x: (x.get("pair_id") or 0, x.get("lang") or "")):
    rt, via, expected = resolve_youtube_binding(c)
    if not rt:
        continue
    at = get_youtube_access_token(os.getenv("YOUTUBE_CLIENT_ID"), os.getenv("YOUTUBE_CLIENT_SECRET"), rt)
    if not at:
        print(f"  {c.get('slug'):32s} ❌ فشل تجديد التوكن")
        bad += 1
        continue
    ok, actual = verify_youtube_channel(at, expected)
    mark = "✅" if ok else ("⚠️" if ok is None else "❌")
    print(f"  {c.get('slug'):32s} {mark} متوقع={expected} فعلي={actual}")
    if ok is False:
        bad += 1
print(f"\n=== قنوات مش مطابقة/معطلة: {bad} ===")
