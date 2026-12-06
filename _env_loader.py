# -*- coding: utf-8 -*-
import os
from pathlib import Path

def auto_load_env():
    candidates = [
        Path(__file__).resolve().parent / ".env",
        Path("/home/user/.env"),
        Path("/home/user/restored_vault/MASTER_ENV_VAULT.env"),
    ]
    bundle = os.environ.get("MASTER_ENV_BUNDLE", "").strip()
    if bundle:
        for line in bundle.splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                k, v = k.strip(), v.strip().strip("'\"")
                if k and not os.environ.get(k):
                    os.environ[k] = v

    for p in candidates:
        if p.exists():
            for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    k, v = k.strip(), v.strip().strip("'\"")
                    if k and not os.environ.get(k):
                        os.environ[k] = v

auto_load_env()
