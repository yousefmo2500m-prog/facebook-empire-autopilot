# -*- coding: utf-8 -*-
"""
مسبار حقيقي لكل التوكنات — بدون تخمين
─────────────────────────────────────
بيصنّف كل حساب:
  RUNS_LIMIT  = خلصت الـ3 مرات بتوعه النهاردة (بيرجع بكرة)
  SECS:n      = عنده n ثانية فاضلة
  OK          = بيشتغل فعلاً الآن
"""
import os, re, json, time
from concurrent.futures import ThreadPoolExecutor

import _env_loader  # يوسّع MASTER_ENV_BUNDLE

OUT = "state/token_probe.json"
SPACE = "black-forest-labs/FLUX.1-dev"


def all_tokens():
    toks = {}
    # نقرا كل HF_TOKEN_* اللي موجودة فعلاً (مهما كان الرقم)
    for k, v in sorted(os.environ.items()):
        if k.startswith("HF_TOKEN") and v and v.strip().startswith("hf_"):
            toks[k] = v.strip()
    return toks


def probe(item):
    name, tok = item
    try:
        from gradio_client import Client
        c = Client(SPACE, token=tok, verbose=False)
        job = c.submit(prompt="test", seed=1, randomize_seed=False,
                       width=576, height=1024, guidance_scale=3.5,
                       num_inference_steps=12, api_name="/infer")
        try:
            job.result(timeout=8)
            return (name, "OK", 0, "")
        except Exception as e:
            m = str(e)
            if "runs limit" in m.lower():
                return (name, "RUNS_LIMIT", 0, m[:90])
            mr = re.search(r"vs\.\s*(-?\d+)s\s*left", m)
            if mr:
                return (name, "SECS", int(mr.group(1)), m[:90])
            if "quota" in m.lower():
                return (name, "QUOTA_OTHER", 0, m[:90])
            return (name, "OTHER", 0, m[:90])
    except Exception as e:
        return (name, "CONN", 0, str(e)[:90])


def main():
    toks = all_tokens()
    print(f"🔍 عدد التوكنات الظاهرة للكود: {len(toks)}")
    if not toks:
        print("❌ مفيش توكنات"); return 1

    res = []
    with ThreadPoolExecutor(max_workers=12) as ex:
        for r in ex.map(probe, list(toks.items())):
            res.append(r)

    from collections import Counter
    c = Counter(x[1] for x in res)
    print("\n" + "="*54)
    print("📊 نتيجة الفحص الحقيقي")
    print("="*54)
    for k, v in c.most_common():
        print(f"  {k:12} : {v}")

    secs = [x[2] for x in res if x[1] == "SECS"]
    ok = c.get("OK", 0)
    fit60 = len([s for s in secs if s >= 60])
    fit112 = len([s for s in secs if s >= 112])
    print(f"\n  يقدر يعمل صورة الآن (112ث) : {ok + fit112}")
    print(f"  يقدر لو طلبنا 60ث بس        : {ok + fit60}")
    if secs:
        print(f"  توزيع الثواني الفاضلة: min={min(secs)} max={max(secs)}")

    json.dump({"total": len(toks),
               "summary": dict(c),
               "usable_112": ok + fit112,
               "usable_60": ok + fit60,
               "secs": sorted(secs, reverse=True)[:40],
               "detail": [{"token": n, "state": s, "secs": v} for n, s, v, _ in res]},
              open(OUT, "w"), ensure_ascii=False, indent=1)
    print(f"\n✅ اتكتب {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
