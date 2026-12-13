# -*- coding: utf-8 -*-
"""يحاكي بالظبط resolver النشر في direct_empire_publisher على الـ14 قناة"""
import os
import _env_loader
from branding_manifest import MASTER_EMPIRE_CHANNELS as M

_YT_ALIASES = {
    "ch6_daftar_rawi": ["ch6_daftar_rawi", "CH6", "1"],
    "ch7_aldalil_alakhir": ["ch7_aldalil_alakhir", "CH7", "2"],
    "ch13_storytellers_ledger_en": ["ch13_storytellers_ledger_en", "CH13", "3"],
    "ch14_the_final_clue_en": ["ch14_the_final_clue_en", "CH14", "4"],
}

def resolve(c):
    slug = c.get("slug", ""); num = c.get("channel_num", "")
    at = os.getenv(f"YOUTUBE_ACCESS_TOKEN_{slug}")
    cid, csec = os.getenv("YOUTUBE_CLIENT_ID"), os.getenv("YOUTUBE_CLIENT_SECRET")
    rt = (os.getenv(f"YOUTUBE_REFRESH_TOKEN_{slug}")
          or os.getenv(f"YOUTUBE_REFRESH_TOKEN_CH{num}")
          or os.getenv(f"YOUTUBE_REFRESH_TOKEN_{str(slug).upper()}")
          or os.getenv(f"YOUTUBE_REFRESH_TOKEN_CH{str(slug).upper()}"))
    if not rt:
        for a in _YT_ALIASES.get(str(slug), []):
            rt = os.getenv(f"YOUTUBE_REFRESH_TOKEN_{a}")
            if rt: break
    via = "-"
    if at: via = "ACCESS"
    elif rt:
        for cand in [str(slug), f"CH{num}", str(slug).upper()] + _YT_ALIASES.get(str(slug), []):
            if os.getenv(f"YOUTUBE_REFRESH_TOKEN_{cand}"):
                via = f"RT_{cand}"; break
    return bool(at or (cid and csec and rt)), via

print(f"{'pair':5}{'lang':6}{'slug':32}{'token':7}{'via'}")
found = 0
for c in sorted(M, key=lambda x: (x.get("pair_id") or 0, x.get("lang"))):
    ok, via = resolve(c)
    found += ok
    print(f"{c.get('pair_id'):<5}{c.get('lang'):<6}{str(c.get('slug'))[:30]:32}{'YES' if ok else '-':7}{via}")
print(f"\n=== {found}/14 قناة عندها توكن يوتيوب ===")
print("client_id:", bool(os.getenv('YOUTUBE_CLIENT_ID')), "| secret:", bool(os.getenv('YOUTUBE_CLIENT_SECRET')))
