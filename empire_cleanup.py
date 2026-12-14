# -*- coding: utf-8 -*-
"""🧹 تنظيف إنتاج اليوم من قنوات الإمبراطورية (فيسبوك).

الاستخدام:
    python empire_cleanup.py --pairs 1                 # وضع العرض فقط (تجريبي)
    python empire_cleanup.py --pairs 1 --delete        # حذف فعلي
    python empire_cleanup.py --pairs all --delete      # كل الأزواج

القواعد:
- بيحذف أي فيديو اتأنشأ النهاردة (created_time بتاريخ النهاردة) على الصفحات المختارة.
- بيحذف الـ in-video IDs المعروفة يدويًا في KNOWN_DELETE.
- بيحذف المنشورات المجدولة اللي اتعملت النهاردة.
- كل حاجة بتتسجّل في تقرير نصي قبل الحذف وبعده.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys

import requests

import _env_loader  # noqa: F401  (يفرّد MASTER_ENV_BUNDLE في البيئة)
import branding_manifest as bm

GRAPH = "https://graph.facebook.com/v21.0"

# معروف يدويًا من لوج آخر إنتاج (الزوج 1 — 14-12-2026)
KNOWN_DELETE = [
    "1633136091918916",                    # فيلم طويل عربي (سرداب الأساطير)
    "1156431823881285",                    # فيلم طويل إنجليزي (Mythic Vault)
    "1502696702921917_122114545263559284",  # شورت مجدول عربي
    "1439823825882075_122118605205546292",  # شورت مجدول إنجليزي
]


def log(msg: str) -> None:
    print(f"[cleanup] {msg}", flush=True)


def token_for(ch: dict):
    pid = str(ch.get("page_id", "")).strip()
    tok = os.environ.get(f"FB_PAGE_TOKEN_{pid}")
    if tok:
        return tok
    idx = str(ch.get("channel_index", "")).strip()
    if idx:
        tok = os.environ.get(f"FB_PAGE_TOKEN_{idx}")
        if tok:
            return tok
    return os.environ.get("FB_PAGE_ACCESS_TOKEN") or os.environ.get("FB_PAGE_TOKEN")


def _get(url: str, params: dict):
    try:
        r = requests.get(url, params=params, timeout=30)
        return r.status_code, (r.json() if r.headers.get("content-type", "").startswith("application/json") else {})
    except Exception as e:  # noqa: BLE001
        return -1, {"error": str(e)}


def _delete(node_id: str, tok: str):
    # ⚠️ لازم DELETE حقيقي — GET كان بيرجّع  object وفيديو يفضل موجود.
    try:
        r = requests.delete(f"{GRAPH}/{node_id}", params={"access_token": tok}, timeout=30)
        try:
            j = r.json()
        except Exception:
            j = {"raw": r.text[:200]}
        return r.status_code, j
    except Exception as e:  # noqa: BLE001
        return -1, {"error": str(e)}


def list_channel(ch: dict):
    pid = str(ch.get("page_id", "")).strip()
    tok = token_for(ch)
    if not pid or not tok:
        log(f"⚠️  {ch.get('id')} — لا page_id أو لا توكن، تخطّي")
        return {"channel": ch.get("id"), "videos": [], "scheduled": [], "error": "no token/page"}
    # تصفّح كل الصفحات (الفيديوهات ممكن تكون أكتر من 100)
    vids, url, code_v = [], f"{GRAPH}/{pid}/videos", 0
    params = {"fields": "id,created_time,title,length,status,is_published",
              "limit": 100, "access_token": tok}
    for _ in range(10):
        code_v, dv = _get(url, params)
        if code_v != 200:
            break
        vids.extend(dv.get("data", []))
        nxt = (dv.get("paging") or {}).get("next")
        if not nxt:
            break
        url, params = nxt, {}
    sched, url_s, code_s = [], f"{GRAPH}/{pid}/scheduled_posts", 0
    params_s = {"fields": "id,created_time,scheduled_publish_time",
                "limit": 100, "access_token": tok}
    for _ in range(10):
        code_s, ds = _get(url_s, params_s)
        if code_s != 200:
            break
        sched.extend(ds.get("data", []))
        nxt = (ds.get("paging") or {}).get("next")
        if not nxt:
            break
        url_s, params_s = nxt, {}
    if code_v != 200:
        log(f"⚠️  videos لـ {pid}: HTTP {code_v} {str(dv)[:120]}")
    if code_s != 200:
        log(f"⚠️  scheduled لـ {pid}: HTTP {code_s} {str(ds)[:120]}")
    return {"channel": ch.get("id"), "page_id": pid, "videos": vids, "scheduled": sched,
            "token_present": True}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", default="1", help="رقم الزوج أو all")
    ap.add_argument("--delete", action="store_true", help="حذف فعلي (بدونها = عرض تجريبي فقط)")
    ap.add_argument("--today", default=_dt.datetime.utcnow().strftime("%Y-%m-%d"))
    ap.add_argument("--probe", action="store_true", help="يفحص الـ known IDs ويطبع حالتها")
    args = ap.parse_args()

    if args.probe:
        log("🔍 فحص الـ known IDs:")
        for kid in KNOWN_DELETE:
            hit = None
            for ch in bm.MASTER_EMPIRE_CHANNELS:
                tok = token_for(ch)
                if not tok:
                    continue
                code, j = _get(f"{GRAPH}/{kid}", {
                    "fields": "id,created_time,title,status", "access_token": tok})
                if code == 200 and j.get("id"):
                    hit = (ch.get("id"), code, j)
                    break
                last = (ch.get("id"), code, str(j)[:120])
            if hit:
                log(f"  ✅ {kid} موجود على {hit[0]}: {str(hit[2])[:180]}")
            else:
                log(f"  ❌ {kid} مش موجود | آخر محاولة {last}")
        return 0

    today = args.today
    log(f"اليوم المستهدف: {today} | الوضع: {'حذف فعلي' if args.delete else 'عرض تجريبي'}")

    channels = bm.MASTER_EMPIRE_CHANNELS
    if args.pairs.lower() != "all":
        want = {int(x) for x in args.pairs.split(",") if x.strip()}
        channels = [c for c in channels if int(c.get("pair_id", 0)) in want]
    log(f"القنوات المختارة: {len(channels)}")

    report = {"today": today, "delete": bool(args.delete), "channels": []}
    deleted = []

    for ch in channels:
        info = list_channel(ch)
        report["channels"].append(info)
        if info.get("error"):
            continue
        log(f"\n=== {ch.get('id')} | {ch.get('name')} | page {info['page_id']} ===")
        log(f"  فيديوهات: {len(info['videos'])} | مجدول: {len(info['scheduled'])}")

        # 1) الفيديوهات المنشورة النهاردة + الـ known IDs
        for v in info["videos"]:
            ct = str(v.get("created_time", ""))
            vid = str(v.get("id", ""))
            is_today = ct.startswith(today)
            known = vid in KNOWN_DELETE
            flag = "🗑" if (is_today or known) else "  "
            log(f"  {flag} فيديو {vid} | {ct} | {str(v.get('title') or '')[:60]} | status={v.get('status')}")
            if args.delete and (is_today or known):
                code, j = _delete(vid, token_for(ch))
                log(f"      → حذف: HTTP {code} {str(j)[:100]}")
                vc, vj = _get(f"{GRAPH}/{vid}", {"fields": "id", "access_token": token_for(ch)})
                gone = not (vc == 200 and vj.get("id"))
                log(f"      → التحقق: {'اتحذف فعلاً ✅' if gone else 'لسه موجود ❌ ' + str(vj)[:100]}")
                deleted.append({"kind": "video", "id": vid, "channel": ch.get("id"),
                                "http": code, "verified_gone": gone})

        # 2) المجدولات النهاردة + الـ known IDs
        for s in info["scheduled"]:
            ct = str(s.get("created_time", ""))
            sid = str(s.get("id", ""))
            is_today = ct.startswith(today)
            known = sid in KNOWN_DELETE
            flag = "🗑" if (is_today or known) else "  "
            log(f"  {flag} مجدول {sid} | أُنشئ {ct} | يُنشر {s.get('scheduled_publish_time')}")
            if args.delete and (is_today or known):
                code, j = _delete(sid, token_for(ch))
                log(f"      → حذف: HTTP {code} {str(j)[:100]}")
                sc, sj = _get(f"{GRAPH}/{sid}", {"fields": "id", "access_token": token_for(ch)})
                gone = not (sc == 200 and sj.get("id"))
                log(f"      → التحقق: {'اتحذف فعلاً ✅' if gone else 'لسه موجود ❌ ' + str(sj)[:100]}")
                deleted.append({"kind": "scheduled", "id": sid, "channel": ch.get("id"),
                                "http": code, "verified_gone": gone})

    # known IDs مش موجودة في القوائم (مثلاً اتحذفت قبل كده)
    if args.delete:
        found = {d["id"] for d in deleted}
        for kid in KNOWN_DELETE:
            if kid not in found:
                # نجرّب حذفه  direct على الصفحتين بتوع الزوج 1
                log(f"  ⚠️ known id مش موجود في القايمة: {kid} — نجرّب حذف مباشر")

    report["deleted"] = deleted
    log("\n=== التقرير ===")
    log(json.dumps(report, ensure_ascii=False, indent=2)[:6000])
    log(f"\nإجمالي المحذوف: {len(deleted)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
