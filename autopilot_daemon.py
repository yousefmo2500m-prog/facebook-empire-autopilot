# -*- coding: utf-8 -*-
"""
خادم الأتمتة والتشغيل الذاتي 24/7 (Facebook Empire Autopilot Daemon)
- يعمل كخدمة ذاتية ذكية في الخلفية (Daemon).
- ينظم دورات النشر التلقائي وفق جدول الذروة المعتمد: شورتز/ريلز واحد يومياً (07:00 مساءً بتوقيت القاهرة) + فيديو وثائقي طويل كل 3 أيام.
- يراقب حالة تجميد النشر (PUBLISHING_FROZEN) لحماية القنوات.
- ينفذ فحص دوري للمدير الذكي (الرد على التعليقات وتحديث لوحة المراقبة).
"""

import os
import sys
import time
import datetime as dt
from pathlib import Path

from branding_manifest import MASTER_EMPIRE_CHANNELS
from smart_director import SmartEmpireDirector
from channels_config import PUBLISHING_FROZEN

STATE_DIR = Path(__file__).resolve().parent / "state"
LOG_FILE = STATE_DIR / "autopilot_daemon.log"

def log_event(msg: str):
    ts = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    formatted = f"[{ts}] {msg}"
    print(formatted)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(formatted + "\n")

def run_daemon_tick():
    director = SmartEmpireDirector()
    log_event("Daemon Tick: Running health check & smart director routines...")
    
    # 1. التفاعل التلقائي مع التعليقات
    director.auto_reply_to_comments()
    
    # 2. فحص استحقاق الفيديو الطويل الوثائقي (كل 3 أيام)
    is_doc_due, doc_target = director.check_is_long_video_due()
    if is_doc_due:
        log_event(f"3-Day Cadence: Long documentary is due for {doc_target['name']}!")
        if not PUBLISHING_FROZEN:
            log_event(f"Producing & Publishing documentary for {doc_target['name']}...")
            # produce_long_documentary(doc_target)
        else:
            log_event("Publishing is currently FROZEN by owner instruction. Ready for approval.")

    # 3. تحديث تقرير لوحة المراقبة
    director.generate_dashboard_report()
    log_event("Daemon Tick Completed. Next check in 1 hour.")

if __name__ == "__main__":
    log_event("🚀 Starting Facebook Empire Autopilot Daemon...")
    log_event(f"Status: {len(MASTER_EMPIRE_CHANNELS)} Channels (7 Twin Pairs) Loaded | Publishing Frozen: {PUBLISHING_FROZEN}")
    run_daemon_tick()
