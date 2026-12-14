# -*- coding: utf-8 -*-
"""يفحص آخر تشغيل ناجح للمحرك، ولو قديم بيشغّله تاني. صفر تكلفة."""
import json, os, sys, datetime, urllib.request

REPO = os.environ.get("GITHUB_REPOSITORY", "yousefmo2500m-prog/facebook-empire-autopilot")
TOKEN = os.environ.get("GH_TOKEN", "")
MAX_AGE_H = float(os.environ.get("MAX_AGE_H", "8"))


def _req(method, path, body=None):
    url = f"https://api.github.com/repos/{REPO}{path}"
    data = json.dumps(body).encode() if body else None
    r = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": f"token {TOKEN}",
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(r, timeout=60) as resp:
        return resp.status, resp.read().decode()


def last_success_age_hours():
    _, txt = _req("GET", "/actions/workflows/facebook_empire.yml/runs?per_page=20")
    now = datetime.datetime.now(datetime.timezone.utc)
    best = None
    for run in json.loads(txt).get("workflow_runs", []):
        if run.get("conclusion") != "success":
            continue
        if run.get("event") == "workflow_dispatch":
            continue
        t = datetime.datetime.fromisoformat(run["created_at"].replace("Z", "+00:00"))
        age = (now - t).total_seconds() / 3600
        best = age if best is None else min(best, age)
    return best


def main():
    if not TOKEN:
        print("❌ مفيش GH_TOKEN")
        return 1
    age = last_success_age_hours()
    if age is None:
        print("⚠️ مفيش أي تشغيل مجدول ناجح — هنشغّل")
        age = 999.0
    else:
        print(f"⏱️ آخر تشغيل مجدول ناجح: منذ {age:.1f} ساعة")

    if age <= MAX_AGE_H:
        print("✅ المحرك شغال عادي — مش محتاج تدخل")
        return 0

    print("🚑 مفيش تشغيل ناجح حديث — بنشغّل المحرك دلوقتي")
    code, _ = _req("POST", "/actions/workflows/facebook_empire.yml/dispatches",
                   {"ref": "main", "inputs": {"channel_id": "all", "no_publish": "false"}})
    print(f"رد جيتها: HTTP {code}")
    if code != 204:
        print("❌ فشل التشغيل")
        return 1
    print("✅ اتشغّل")
    return 0


if __name__ == "__main__":
    sys.exit(main())
