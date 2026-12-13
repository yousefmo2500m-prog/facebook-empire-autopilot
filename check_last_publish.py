# -*- coding: utf-8 -*-
"""إمتى آخر فيديو اتنشر على كل قناة يوتيوب — عشان نعرف إحنا واقفين من إمتى"""
import os, requests, datetime
import _env_loader
CID, CSEC = os.environ.get("YOUTUBE_CLIENT_ID",""), os.environ.get("YOUTUBE_CLIENT_SECRET","")
CH = [("دفتر راوي","YOUTUBE_REFRESH_TOKEN_1"),
      ("الدليل الأخير","YOUTUBE_REFRESH_TOKEN_2"),
      ("Velvet Tales","YOUTUBE_REFRESH_TOKEN_3"),
      ("Mindlock","YOUTUBE_REFRESH_TOKEN_4")]
now = datetime.datetime.now(datetime.timezone.utc)
for name,key in CH:
    r=requests.post("https://oauth2.googleapis.com/token",data={"client_id":CID,"client_secret":CSEC,
        "refresh_token":os.environ.get(key,""),"grant_type":"refresh_token"},timeout=30)
    at=r.json().get("access_token")
    if not at: print(f"{name}: refresh fail"); continue
    h={"Authorization":f"Bearer {at}"}
    # قائمة الرفع = آخر الفيديوهات
    pl=requests.get("https://www.googleapis.com/youtube/v3/channels",params={"part":"contentDetails","mine":"true"},headers=h,timeout=30).json()
    up=pl["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    items=requests.get("https://www.googleapis.com/youtube/v3/playlistItems",params={"part":"snippet,contentDetails","playlistId":up,"maxResults":3},headers=h,timeout=30).json().get("items",[])
    print(f"\n=== {name} ===")
    for it in items:
        pub=it["contentDetails"].get("videoPublishedAt","")
        title=it["snippet"]["title"][:55]
        if pub:
            d=(now-datetime.datetime.fromisoformat(pub.replace("Z","+00:00"))).days
            print(f"  {pub[:10]} (من {d} يوم) — {title}")
        else:
            print(f"  — {title}")
