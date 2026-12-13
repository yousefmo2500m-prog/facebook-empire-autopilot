# -*- coding: utf-8 -*-
"""يطبع أسماء المتغيرات المتعلقة بيوتيوب + وجود القيمة (بدون كشف القيمة)"""
import os
try:
    import _env_loader  # noqa
except Exception as e:
    print("loader err", e)

def mask(v): return f"len={len(v)} prefix={v[:6]}..." if v else "EMPTY"

print("=== MASTER_ENV_BUNDLE present? ===")
b = os.environ.get("MASTER_ENV_BUNDLE", "")
print("  raw len:", len(b), "| lines:", len(b.splitlines()))
if b:
    keys = []
    for line in b.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            keys.append(line.split("=", 1)[0].strip())
    yt = [k for k in keys if "YOUTUBE" in k.upper() or k.upper().startswith("YT")]
    print("  keys in bundle:", len(keys))
    print("  YouTube keys in bundle:", yt)
    for k in yt[:16]:
        val = ""
        for line in b.splitlines():
            if line.strip().startswith(k + "="):
                val = line.split("=", 1)[1].strip().strip("'\"")
                break
        print(f"    {k}: {mask(val)}")

print("\n=== YouTube vars visible in os.environ ===")
found = sorted(k for k in os.environ if "YOUTUBE" in k.upper() or k.upper().startswith("YT"))
print("  count:", len(found))
for k in found:
    print(f"    {k}: {mask(os.environ.get(k, ''))}")
