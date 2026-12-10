# -*- coding: utf-8 -*-
"""
EXPORT DASHBOARD STATE — يجعل استوديو الويب يقرأ أرقاماً حقيقية بدل 0/0.

المشكلة: `analytics_loop` يرجّع 0 قنوات بدون refresh tokens (لا توجد مفاتيح بعد)، فتظهر
كل الأرقام صفراً في الاستوديو. الحل هنا: تصدير حالة **الإنتاج الحقيقي** (ما تم إنتاجه فعلاً
وجودته المقاسة) إلى ملف يقرأه الاستوديو، والفرق واضح: production ≠ analytics.

  python3 export_dashboard_state.py            # يكتب corporate_reports/dashboard_state.json
"""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATE = ROOT / "state"
OUT = ROOT / "corporate_reports"
PRODUCER_OUT = Path(os.environ.get("EMPIRE_PRODUCER_OUT", "")).expanduser() or None


def _read(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def _producer_report() -> dict:
    """يقرأ تقرير الـ producer (empire_quality/out/production_report.json) إن وُجد."""
    if PRODUCER_OUT and (PRODUCER_OUT / "production_report.json").exists():
        return _read(PRODUCER_OUT / "production_report.json", {})
    return {}


def build() -> dict:
    qg = _read(STATE / "quality_gate_report.json", {"channels": {}})
    analytics = _read(STATE / "analytics_loop.json", {})
    ledger = _read(STATE / "published_stories_ledger.json", [])
    schedule = _read(STATE / "long_video_schedule.json", [])
    prod = _producer_report()

    channels = {}
    for ch_id, rep in (qg.get("channels") or {}).items():
        channels[ch_id] = {
            "quality": {
                "hook": (rep.get("hook_after") or {}).get("total"),
                "proof_per_10s": rep.get("proof_density"),
                "gates": rep.get("gates"),
                "pass": rep.get("pass"),
                "needs_facts": rep.get("needs_facts"),
                "cast": rep.get("voice_roles"),
                "avg_words": (rep.get("lint") or {}).get("avg_words"),
                "measured_at": rep.get("ts"),
            },
        }
    for slug, info in (prod.get("rendered") or {}).items():
        channels.setdefault(slug, {})["production"] = {
            "video": info.get("out"), "seconds": info.get("seconds"),
            "shots": info.get("shots"), "scenes": info.get("scenes"),
            "voices": info.get("voices"), "state": "rendered_unpublished",
        }
    for slug, err in (prod.get("failed") or {}).items():
        channels.setdefault(slug, {})["production"] = {"state": "failed", "error": err}

    published = analytics.get("channels") or {}
    return {
        "generated_at": int(time.time()),
        "generated_at_cairo": datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M"),
        "mode": "production-only" if not published else "production+analytics",
        "note": ("لا توجد مفاتيح نشر بعد: الأرقام أدناه هي إنتاج وجودة مقاسة، "
                 "وليست مشاهدات. مشاهدات/احتفاظ تظهر تلقائياً بعد ربط المفاتيح."),
        "totals": {
            "channels_tracked": len(channels),
            "videos_rendered": len([c for c in channels.values() if "production" in c and c["production"].get("state") == "rendered_unpublished"]),
            "channels_passing_gate": len([c for c in channels.values() if (c.get("quality") or {}).get("pass")]),
            "published_stories": len(ledger) if isinstance(ledger, list) else len(ledger.get("stories", [])),
            "scheduled_long_videos": len(schedule) if isinstance(schedule, list) else 0,
        },
        "channels": channels,
        "analytics": published,
    }


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    data = build()
    (OUT / "dashboard_state.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[✓] {OUT / 'dashboard_state.json'} — {data['totals']}")
