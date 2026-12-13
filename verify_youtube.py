# -*- coding: utf-8 -*-
"""يتأكد إن توكنات يوتيوب الأربعة بتشتغل فعلاً + عندها صلاحية رفع (بدون كشف أي توكن)"""
import os, json, requests
import _env_loader  # يوسّع MASTER_ENV_BUNDLE

CID = os.environ.get("YOUTUBE_CLIENT_ID", "")
CSEC = os.environ.get("YOUTUBE_CLIENT_SECRET", "")
print("client_id set:", bool(CID), "| client_secret set:", bool(CSEC))

PAIRS = [
    (6, "ar", "ch6_daftar_rawi", "دفتر راوي", "YOUTUBE_REFRESH_TOKEN_1", "UCqvfe94d1DRzi-sUJ8hw-CA"),
    (7, "ar", "ch7_aldalil_alakhir", "الدليل الأخير", "YOUTUBE_REFRESH_TOKEN_2", "UCDfm3uIqu4I2l73tzcEGOfg"),
    (6, "en", "ch13_storytellers_ledger_en", "Velvet Tales", "YOUTUBE_REFRESH_TOKEN_3", "UCEWuB_e71JFYPVXzWbvZfVw"),
    (7, "en", "ch14_the_final_clue_en", "Mindlock", "YOUTUBE_REFRESH_TOKEN_4", "UCHTZVuCmJOPGzGBGV9Jlx_g"),
]

def refresh(rt):
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": CID, "client_secret": CSEC,
        "refresh_token": rt, "grant_type": "refresh_token"}, timeout=30)
    return r.status_code, (r.json() if r.headers.get("content-type","").startswith("application/json") else {})

ok_all = True
for pid, lang, slug, name, key, expect_cid in PAIRS:
    rt = os.environ.get(key) or os.environ.get(f"YOUTUBE_REFRESH_TOKEN_{slug}") or ""
    print(f"\n--- زوج {pid}/{lang} «{name}» | {key} len={len(rt)}")
    if not rt:
        print("   ❌ التوكن مش موجود"); ok_all = False; continue
    code, j = refresh(rt)
    if code != 200:
        print(f"   ❌ refresh فشل HTTP {code}: {str(j)[:150]}"); ok_all = False; continue
    at = j.get("access_token")
    scopes = j.get("scope", "")
    print(f"   ✅ refresh 200 | scopes: {scopes[:110]}")
    # القناة الحقيقية اللي التوكن بيخصها
    r = requests.get("https://www.googleapis.com/youtube/v3/channels",
                     params={"part": "snippet,statistics,contentDetails", "mine": "true"},
                     headers={"Authorization": f"Bearer {at}"}, timeout=30)
    if r.status_code == 200:
        it = (r.json().get("items") or [{}])[0]
        cid = it.get("id"); title = it.get("snippet", {}).get("title")
        st = it.get("statistics", {})
        match = "✅ مطابق" if cid == expect_cid else "⚠️ مختلف"
        print(f"   📺 القناة: {title} | id={cid} ({match}) | مشتركين={st.get('subscriberCount')} | فيديوهات={st.get('videoCount')}")
        if cid != expect_cid:
            print(f"      المتوقع: {expect_cid}")
    else:
        print(f"   ❌ channels.list HTTP {r.status_code}: {r.text[:150]}")
    has_upload = "youtube.upload" in scopes
    print(f"   صلاحية الرفع: {'✅ موجودة' if has_upload else '❌ ناقصة'}")

print("\n=== النتيجة النهائية:", "كل القنوات ✅" if ok_all else "فيه مشاكل ❌", "===")
