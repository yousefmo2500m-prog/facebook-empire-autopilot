# -*- coding: utf-8 -*-
import os
from pathlib import Path

def auto_load_env():
    env_p = Path(__file__).resolve().parent / ".env"

    # 1. فك حزمة المفاتيح الشاملة السحابية (MASTER_ENV_BUNDLE) في GitHub Actions لتجاوز سقف الـ 100 سر
    bundle = os.environ.get("MASTER_ENV_BUNDLE", "").strip()
    if bundle:
        valid_lines = []
        for line in bundle.splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip("'\"")
                if k:
                    if not os.environ.get(k):
                        os.environ[k] = v
                    valid_lines.append(f"{k}={v}")
        if valid_lines and not env_p.exists():
            try:
                env_p.write_text("\n".join(valid_lines) + "\n", encoding="utf-8")
            except Exception:
                pass

    # 2. قراءة ملف .env المحلي
    if env_p.exists():
        for line in env_p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip("'\"")
                if k and not os.environ.get(k):
                    os.environ[k] = v

auto_load_env()
