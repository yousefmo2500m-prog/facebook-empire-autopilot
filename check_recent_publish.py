import os, requests, datetime
import _env_loader
CID, CSEC = os.environ.get("YOUTUBE_CLIENT_ID",""), os.environ.get("YOUTUBE_CLIENT_SECRET","")
CH=[("دفتر راوي","YOUTUBE_REFRESH_TOKEN_1"),("الدليل الأخير","YOUTUBE_REFRESH_TOKEN_2")]
now=datetime.datetime.now(datetime.timezone.utc)
for name,key in CH:
    r=requests.post("https://oauth2.googleapis.com/token",data={"client_id":CID,"client_secret":CSEC,
        "refresh_token":os.environ.get(key,""),"grant_type":"refresh_token"},timeout=30)
    at=r.json().get("access_token")
    if not at: continue
    h={"Authorization":f"Bearer {at}"}
    up=requests.get("https://www.googleapis.com/youtube/v3/channels",params={"part":"contentDetails","mine":"true"},headers=h,timeout=30).json()["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    items=requests.get("https://www.googleapis.com/youtube/v3/playlistItems",params={"part":"snippet,contentDetails","playlistId":up,"maxResults":2},headers=h,timeout=30).json().get("items",[])
    print(f"\n=== {name} ===")
    for it in items:
        pub=it["contentDetails"].get("videoPublishedAt","")
        if pub:
            d=(now-datetime.datetime.fromisoformat(pub.replace("Z","+00:00")))
            print(f"  {pub[:16]} | منذ {d}")
            print(f"  {it['snippet']['title'][:60]}")
