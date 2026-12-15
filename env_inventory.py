# -*- coding: utf-8 -*-
"""🔑 جرد كل مفاتيح البيئة المتاحة على الرانر — بعد فرد `MASTER_ENV_BUNDLE`.

ليه الملف ده؟
GitHub بيسمح بـ**100 سر في المستودع بس**، والمشروع عنده 96 — فالباقي كله
مربوط جوه حزمة واحدة (`MASTER_ENV_BUNDLE`) بتُفرد هنا. يعني قائمة الأسرار
في GitHub مش كافية لمعرفة كل إمكانياتنا.

الملف دا بيحفظ في `state/env_key_inventory.json` **أسماء المفاتيح وأطوالها فقط**
(من غير أي قيم — أمانًا)، عشان نعرف:
  · إيه اللي متاح فعلاً على الرانر.
  · إيه اللي الكود بيستخدمه وإيه اللي مهجور.

تشغيل: python -u env_inventory.py
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _env_loader  # noqa: F401  ← بيفرد MASTER_ENV_BUNDLE و HF_TOKENS_BULK

REPO = Path(__file__).resolve().parent
STATE = REPO / "state"

# عائلات Known — أي حاجة بره بتتصنف OTHER
FAMILIES = (
    "HF_TOKEN", "GEMINI", "GROQ", "FISH", "ZERNIO", "XKIRO", "KAGGLE",
    "YOUTUBE", "TIKTOK", "FB_PAGE", "CF_", "MUSE", "PIXABAY", "EQ_",
    "EMPIRE", "MASTER", "GH_", "GITHUB",
)

KEY_RE = re.compile(r"^[A-Z][A-Z0-9_]{2,}$")

# أعلام غير سرية — نسجّل قيمها لأنها بتحدد سلوك النظام
SAFE_FLAGS = ("AUTO_PUBLISH_PAUSED", "HCA_CLOUD_PROVIDER", "EQ_IMAGE_ORDER")


def main() -> int:
    keys = sorted(k for k in os.environ if KEY_RE.match(k))
    fams: dict = {}
    for k in keys:
        fam = next((f for f in FAMILIES if k.startswith(f)), "OTHER")
        fams.setdefault(fam, []).append(k)

    out = {
        "updated": int(time.time()),
        "total_keys": len(keys),
        "hf_tokens_expanded": len([k for k in keys if re.match(r"^HF_TOKEN(_\d+)?$", k)]),
        "hf_bulk_raw_len": len(str(os.environ.get("HF_TOKENS_BULK") or "")),
        "families": {
            fam: [{"name": k, "len": len(str(os.environ.get(k) or ""))} for k in ks]
            for fam, ks in sorted(fams.items())
        },
        "all_names": keys,
    }
    STATE.mkdir(parents=True, exist_ok=True)
    (STATE / "env_key_inventory.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print("🔑 جرد مفاتيح البيئة (بعد فرد الحزمة) — أسماء فقط")
    print(f"   إجمالي المفاتيح: {out['total_keys']} | توكنات HF المفردة: {out['hf_tokens_expanded']}")
    for fam, ks in sorted(fams.items()):
        print(f"   • {fam:12s} = {len(ks)}")
    print("\n🔑 أعلام السلوك (قيم):")
    for f in SAFE_FLAGS:
        print(f"   • {f:24s} = {os.environ.get(f, '<غير موجود>')!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
