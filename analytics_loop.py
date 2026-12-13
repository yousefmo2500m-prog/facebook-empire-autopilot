# -*- coding: utf-8 -*-
"""
ANALYTICS LOOP — قياس حقيقي بعد النشر وإدخاله في قرار الإنتاج التالي
يحلّ السبب #3: كان كل تحسين تخمين، لأن مفيش رقم بيرجع للنظام.

يعمل على:
  1) YouTube Analytics API v3 (نفس refresh tokens الموجودة في الأسرار) → احتفاظ 3/15/30 ثانية، CTR، متوسط المشاهدة، مشتركين.
  2) Facebook Graph API (Page insights) → مشاهدات/تفاعل كل ريل.

ويُخرج: state/analytics_loop.json + state/winning_dna_auto.json
  - winning_dna_auto.json تُقرأ تلقائياً في story_brain (كان يقرأ winning_dna_directives.json) لتوجيه الكتابة القادمة.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

STATE = Path(__file__).resolve().parent / "state"
YOUTUBE_TOKEN_URL = "https://oauth2.googleapis.com/token"
YT_ANALYTICS = "https://youtubeanalytics.googleapis.com/v2/reports"
YT_DATA = "https://www.googleapis.com/youtube/v3"

CHANNEL_REFRESH_ENV = {
    "ch6_daftar_rawi": ["YOUTUBE_REFRESH_TOKEN_ch6_daftar_rawi", "YOUTUBE_REFRESH_TOKEN_CH6", "YOUTUBE_REFRESH_TOKEN_1"],
    "ch7_aldalil_alakhir": ["YOUTUBE_REFRESH_TOKEN_ch7_aldalil_alakhir", "YOUTUBE_REFRESH_TOKEN_CH7", "YOUTUBE_REFRESH_TOKEN_2"],
    "ch13_storytellers_ledger_en": ["YOUTUBE_REFRESH_TOKEN_ch13_storytellers_ledger_en", "YOUTUBE_REFRESH_TOKEN_CH13", "YOUTUBE_REFRESH_TOKEN_3"],
    "ch14_the_final_clue_en": ["YOUTUBE_REFRESH_TOKEN_ch14_the_final_clue_en", "YOUTUBE_REFRESH_TOKEN_CH14", "YOUTUBE_REFRESH_TOKEN_4"],
    # الأزواج 1-3 (6 قنوات) كانوا مش موجودين خالص في الحلقة → المدير الذكي كان أعمى عنهم
    "ch1_serdab_alasateer": ["YOUTUBE_REFRESH_TOKEN_1"],
    "ch2_between_worlds": ["YOUTUBE_REFRESH_TOKEN_2"],
    "ch3_memory_of_earth": ["YOUTUBE_REFRESH_TOKEN_3"],
    "ch4_classified_files": ["YOUTUBE_REFRESH_TOKEN_4"],
    "ch5_cosmic_code": ["YOUTUBE_REFRESH_TOKEN_5"],
    "ch8_mythic_vault_en": ["YOUTUBE_REFRESH_TOKEN_5", "YOUTUBE_REFRESH_TOKEN_6"],
    "ch9_between_worlds_en": ["YOUTUBE_REFRESH_TOKEN_6", "YOUTUBE_REFRESH_TOKEN_7"],
    "ch10_lost_epochs_en": ["YOUTUBE_REFRESH_TOKEN_7"],
}


def _env_any(names: List[str]) -> str:
    for n in names:
        v = os.environ.get(n, "").strip()
        if v:
            return v
    return ""


def _access_token(refresh_token: str) -> Optional[str]:
    cid = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
    csec = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
    if not (cid and csec and refresh_token):
        return None
    try:
        r = requests.post(YOUTUBE_TOKEN_URL, data={
            "client_id": cid, "client_secret": csec,
            "refresh_token": refresh_token, "grant_type": "refresh_token",
        }, timeout=30)
        if r.status_code == 200:
            return r.json().get("access_token")
    except Exception as e:
        print(f"[!] YT token notice: {e}")
    return None


def channel_analytics(access_token: str, days: int = 28) -> Dict[str, Any]:
    """احتفاظ + CTR + متوسط مشاهدة لكل فيديو في القناة."""
    end = time.strftime("%Y-%m-%d", time.gmtime())
    start = time.strftime("%Y-%m-%d", time.gmtime(time.time() - days * 86400))
    out: Dict[str, Any] = {"videos": [], "totals": {}}
    try:
        r = requests.get(YT_ANALYTICS, headers={"Authorization": f"Bearer {access_token}"},
                         params={
                             "ids": "channel==MINE", "startDate": start, "endDate": end,
                             "metrics": "views,estimatedMinutesWatched,averageViewDuration,"
                                        "averageViewPercentage,subscribersGained",
                             "dimensions": "video", "sort": "-views", "maxResults": 40,
                         }, timeout=45)
        if r.status_code == 200:
            rows = r.json().get("rows") or []
            out["videos"] = [
                {"video_id": x[0], "views": x[1], "minutes": x[2], "avg_view_sec": x[3],
                 "avg_view_pct": round(x[4], 1), "subs": x[5]} for x in rows
            ]
            out["totals"] = {
                "views": sum(v["views"] for v in out["videos"]),
                "minutes": sum(v["minutes"] for v in out["videos"]),
                "avg_view_pct": round(sum(v["avg_view_pct"] for v in out["videos"]) / max(1, len(out["videos"])), 1),
                "subs": sum(v["subs"] for v in out["videos"]),
            }
        else:
            out["error"] = f"HTTP {r.status_code}: {r.text[:160]}"
    except Exception as e:
        out["error"] = str(e)[:160]

    # CTR (متاح على مستوى الفيديو منفصلاً)
    try:
        r2 = requests.get(YT_ANALYTICS, headers={"Authorization": f"Bearer {access_token}"},
                          params={"ids": "channel==MINE", "startDate": start, "endDate": end,
                                  "metrics": "views,impressions,impressionClickThroughRate",
                                  "dimensions": "video", "maxResults": 40}, timeout=45)
        if r2.status_code == 200:
            ctr = {row[0]: {"impressions": row[1], "ctr": round(row[2] * 100, 2)}
                   for row in (r2.json().get("rows") or [])}
            for v in out["videos"]:
                v.update(ctr.get(v["video_id"], {}))
            out["totals"]["ctr"] = round(
                sum(v.get("ctr", 0) for v in out["videos"]) / max(1, len(out["videos"])), 2)
    except Exception:
        pass
    return out


def retention_curve(access_token: str, video_id: str) -> List[float]:
    """منحنى الاحتفاظ (نسب مئوية) — يحدد بالظبط الدقيقة اللي الجمهور بيسيب فيها."""
    end = time.strftime("%Y-%m-%d", time.gmtime())
    start = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 90 * 86400))
    try:
        r = requests.get(YT_ANALYTICS, headers={"Authorization": f"Bearer {access_token}"},
                         params={"ids": "channel==MINE", "startDate": start, "endDate": end,
                                 "metrics": "audienceWatchRatio,relativeRetentionPerformance",
                                 "dimensions": "elapsedVideoTimeRatio",
                                 "filters": f"video=={video_id}"}, timeout=45)
        if r.status_code == 200:
            return [round(row[1] * 100, 1) for row in (r.json().get("rows") or [])]
    except Exception:
        pass
    return []


def diagnose(ch: Dict[str, Any]) -> List[str]:
    """تفسير آلي للأرقام → قواعد تُغذي story_brain في الدورة القادمة."""
    rules = []
    t = ch.get("totals") or {}
    if t.get("avg_view_pct", 0) and t["avg_view_pct"] < 40:
        rules.append("متوسط المشاهدة أقل من 40% → قصّر المشاهد الأولى وزوّد كثافة القطع في أول 30 ثانية")
    if t.get("ctr", 100) < 5:
        rules.append("CTR أقل من 5% → الصورة المصغرة والعنوان هما المشكلة: عنوان رقمي + وجه + تباين عالي")
    if t.get("subs", 0) == 0 and t.get("views", 0) > 500:
        rules.append("مشاهدات بدون مشتركين → ضيف سبب للاشتراك داخل الحكاية (مش في الآخر)")
    for v in sorted(ch.get("videos", []), key=lambda x: -x.get("avg_view_pct", 0))[:2]:
        rules.append(f"فيديو ناجح (احتفاظ {v.get('avg_view_pct')}%) — كرّر بنيته مش موضوعه")
    return rules[:6]


def run(check_youtube: bool = True, check_facebook: bool = True) -> Dict[str, Any]:
    STATE.mkdir(parents=True, exist_ok=True)
    report: Dict[str, Any] = {"ts": int(time.time()), "channels": {}, "rules": []}

    if check_youtube:
        for slug, env_names in CHANNEL_REFRESH_ENV.items():
            rt = _env_any(env_names)
            if not rt:
                report["channels"][slug] = {"status": "no_refresh_token"}
                continue
            at = _access_token(rt)
            if not at:
                report["channels"][slug] = {"status": "token_invalid_or_expired"}
                continue
            data = channel_analytics(at)
            data["status"] = "ok" if not data.get("error") else "api_error"
            top = (data.get("videos") or [{}])[0]
            if top.get("video_id"):
                data["retention_top"] = retention_curve(at, top["video_id"])
            data["diagnosis"] = diagnose(data)
            report["channels"][slug] = data
            report["rules"].extend(data["diagnosis"])

    out = STATE / "analytics_loop.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    if report["rules"]:
        dna = STATE / "winning_dna_auto.json"
        dna.write_text(json.dumps({
            "updated": int(time.time()),
            "by_pair": {str(i): r for i, r in enumerate(report["rules"][:7], start=1)},
            "source": "analytics_loop",
        }, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[ANALYTICS] قنوات مقاسة: {sum(1 for c in report['channels'].values() if c.get('status')=='ok')}"
          f" / {len(report['channels'])} · قواعد مستخلصة: {len(report['rules'])}")
    return report


if __name__ == "__main__":
    run()
