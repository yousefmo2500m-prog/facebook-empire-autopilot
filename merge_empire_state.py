#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
merge_empire_state.py — V25.0 Lossless Parallel State & Story Ledger Merger
===========================================================================
يمنع ضياع أي قصة من سجل منع التكرار (`state/published_stories_ledger.json`) أو سجلات الجدولة والتعلم الذاتي
عند عمل 7 مسارات متوازية (Matrix Jobs 01..07) في GitHub Actions في نفس اللحظة.
"""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent
STATE_DIR = ROOT / "state"


def _load_json_bytes(raw: str, default: Any) -> Any:
    try:
        return json.loads(raw)
    except Exception:
        return default


def _load_local_json(path: Path, default: Any) -> Any:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return default


def _load_remote_json(rel_path: str, default: Any) -> Any:
    try:
        r = subprocess.run(
            ["git", "show", f"origin/main:{rel_path}"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=10,
        )
        if r.returncode == 0 and r.stdout.strip():
            return json.loads(r.stdout)
    except Exception:
        pass
    return default


def merge_published_stories_ledger() -> int:
    rel = "state/published_stories_ledger.json"
    local_p = ROOT / rel
    local_data = _load_local_json(local_p, {"version": "25.0", "published_stories": []})
    remote_data = _load_remote_json(rel, {"version": "25.0", "published_stories": []})

    merged_list: List[Dict[str, Any]] = []
    seen_keys = set()

    for item in (remote_data.get("published_stories") or []) + (local_data.get("published_stories") or []):
        if not isinstance(item, dict):
            continue
        t_key = str(item.get("topic_key") or "").strip()
        fp = str(item.get("fingerprint") or "").strip()
        title = str(item.get("title") or "").strip()
        ch_id = str(item.get("channel_id") or item.get("slug") or "").strip()
        dedup_id = f"{ch_id}::{t_key}::{fp or title}"
        if dedup_id in seen_keys:
            continue
        seen_keys.add(dedup_id)
        merged_list.append(item)

    out = {
        "version": "25.0",
        "published_stories": merged_list,
    }
    local_p.parent.mkdir(parents=True, exist_ok=True)
    local_p.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return len(merged_list)


def merge_long_video_schedule() -> None:
    rel = "state/long_video_schedule.json"
    local_p = ROOT / rel
    local_data = _load_local_json(local_p, {})
    remote_data = _load_remote_json(rel, {})
    if not isinstance(local_data, dict) or not isinstance(remote_data, dict):
        return
    merged = dict(remote_data)
    merged.update(local_data)
    rem_runs = remote_data.get("pair_last_long_run") or {}
    loc_runs = local_data.get("pair_last_long_run") or {}
    if isinstance(rem_runs, dict) and isinstance(loc_runs, dict):
        combined_runs = dict(rem_runs)
        for k, v in loc_runs.items():
            if not combined_runs.get(k) or str(v) >= str(combined_runs.get(k)):
                combined_runs[k] = v
        merged["pair_last_long_run"] = combined_runs
    local_p.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")


def merge_ab_packaging_registry() -> None:
    rel = "state/ab_packaging_registry.json"
    local_p = ROOT / rel
    local_data = _load_local_json(local_p, {})
    remote_data = _load_remote_json(rel, {})
    if not isinstance(local_data, dict) or not isinstance(remote_data, dict):
        return
    merged = dict(remote_data)
    for k, v in local_data.items():
        if k == "experiments" and isinstance(v, list) and isinstance(remote_data.get("experiments"), list):
            seen = set()
            comb = []
            for exp in remote_data["experiments"] + v:
                if isinstance(exp, dict):
                    eid = f"{exp.get('channel_id')}::{exp.get('created_at')}::{exp.get('winner_title')}"
                    if eid not in seen:
                        seen.add(eid)
                        comb.append(exp)
            merged["experiments"] = comb[-120:]
        elif isinstance(v, dict) and isinstance(merged.get(k), dict):
            sub = dict(merged[k])
            sub.update(v)
            merged[k] = sub
        else:
            merged[k] = v
    local_p.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")


def merge_continuous_learning_memory() -> None:
    rel = "state/continuous_learning_memory.json"
    local_p = ROOT / rel
    local_data = _load_local_json(local_p, {})
    remote_data = _load_remote_json(rel, {})
    if not isinstance(local_data, dict) or not isinstance(remote_data, dict):
        return
    merged = dict(remote_data)
    merged.update(local_data)

    # Merge channel_specific_rules
    rem_ch = remote_data.get("channel_specific_rules") or {}
    loc_ch = local_data.get("channel_specific_rules") or {}
    if isinstance(rem_ch, dict) and isinstance(loc_ch, dict):
        comb_ch = dict(rem_ch)
        for cid, rules in loc_ch.items():
            existing = list(comb_ch.get(cid) or [])
            for r in (rules or []):
                if r not in existing:
                    existing.append(r)
            comb_ch[cid] = existing[-8:]
        merged["channel_specific_rules"] = comb_ch

    # Merge learned_winning_rules
    rem_rules = remote_data.get("learned_winning_rules") or []
    loc_rules = local_data.get("learned_winning_rules") or []
    if isinstance(rem_rules, list) and isinstance(loc_rules, list):
        seen_r = set()
        comb_r = []
        for r in loc_rules + rem_rules:
            if isinstance(r, dict):
                rid = str(r.get("id") or r.get("rule_ar") or "")
                if rid and rid not in seen_r:
                    seen_r.add(rid)
                    comb_r.append(r)
        merged["learned_winning_rules"] = comb_r[:25]

    local_p.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")


def merge_director_state() -> None:
    rel = "state/director_state.json"
    local_p = ROOT / rel
    local_data = _load_local_json(local_p, {})
    remote_data = _load_remote_json(rel, {})
    if not isinstance(local_data, dict) or not isinstance(remote_data, dict):
        return
    merged = dict(remote_data)
    merged.update(local_data)
    rem_replied = list(remote_data.get("replied_comment_ids") or [])
    loc_replied = list(local_data.get("replied_comment_ids") or [])
    merged["replied_comment_ids"] = list(dict.fromkeys(rem_replied + loc_replied))[-2000:]
    local_p.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    total_stories = merge_published_stories_ledger()
    merge_long_video_schedule()
    merge_ab_packaging_registry()
    merge_continuous_learning_memory()
    merge_director_state()
    print(f"[✓] merge_empire_state: Synchronized parallel state with origin/main ({total_stories} unique stories in ledger).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
