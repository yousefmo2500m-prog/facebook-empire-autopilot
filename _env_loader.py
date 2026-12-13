# -*- coding: utf-8 -*-
import os
import re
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


def expand_hf_bulk():
    """توسيع سر واحد HF_TOKENS_BULK فيه كل توكنات HuggingFace (سطر أو فاصلة بين كل توكن).

    GitHub بيسمح بـ100 سر في المستودع فقط، فبدل ما نحرق 100 سر على التوكنات،
    بنحطها كلها في سر واحد ونفردها هنا إلى HF_TOKEN_1..HF_TOKEN_N.
    """
    bulk = os.environ.get("HF_TOKENS_BULK", "").strip()
    if not bulk:
        return 0
    parts = [t.strip() for t in re.split(r"[\s,;]+", bulk) if t.strip().startswith("hf_")]
    for i, tok in enumerate(parts, start=1):
        if not os.environ.get(f"HF_TOKEN_{i}"):
            os.environ[f"HF_TOKEN_{i}"] = tok
    if parts and not os.environ.get("HF_TOKEN"):
        os.environ["HF_TOKEN"] = parts[0]
    os.environ["_HF_BULK_COUNT"] = str(len(parts))
    return len(parts)


auto_load_env()
expand_hf_bulk()
