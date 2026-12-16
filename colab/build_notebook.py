# -*- coding: utf-8 -*-
"""بنّاء نوتبوك Google Colab لمحرك Wan 2.2 (بديل GPU مجاني بلا تحقّق موبايل).

ليه نوتبوك يدوي وليس أتمتة؟
Google Colab المجاني **مفيهوش API رسمي للتشغيل التلقائي** — التشغيل بيحصل من
المتصفح بعد تسجيل دخول بحساب Google. فالنوتبوك ده «نقرة واحدة»:
1. ارفع الملف على colab.research.google.com
2. Runtime → Change runtime type → T4 GPU → Save
3. Runtime → Run all
4. الفيديو يطلع في `/content/out.mp4` ومنسوخ لـ Google Drive.

الاستخدام:
    python colab/build_notebook.py --prompt "..." --vertical --duration 5
    python colab/build_notebook.py --prompt "..." --config-json cfg.json
"""

import argparse
import base64
import json
import sys
from pathlib import Path
from typing import Any, Dict

HERE = Path(__file__).resolve().parent
DEFAULT_OUT = HERE / "wan22_colab.ipynb"

# نفس قائمة المنع بتاعة المشروع (ممنوع عري/جنس + ممنوع أي إنسان)
SAFETY_NEGATIVE = (
    "worst quality, inconsistent motion, blurry, jittery, distorted, static image, "
    "text, watermark, logo, extra fingers, deformed limbs, nudity, nude, naked, topless, "
    "bare skin, exposed skin, cleavage, underwear, lingerie, bikini, swimsuit, see-through, "
    "sheer, nsfw, porn, erotic, sexual, suggestive, provocative, revealing, shower, bathtub, "
    "no people, no person, no human, no face, no body"
)

CELL_INSTALL = r'''
# @title 1) التثبيت (مرة واحدة لكل جلسة)
!pip -q install --upgrade diffusers transformers accelerate safetensors huggingface_hub
!pip -q install -U "huggingface_hub[hf_transfer]" && export HF_HUB_ENABLE_HF_TRANSFER=1
print("✓ التثبيت خلص")
'''

CELL_CONFIG = r'''
# @title 2) الإعدادات (اتحقن أوتوماتيكياً)
import base64, json
CFG = json.loads(base64.b64decode("__CONFIG_B64__").decode("utf-8"))
print(CFG)
'''

CELL_RUN = r'''
# @title 3) التوليد — Runtime → Run all
import torch, time
from diffusers import AutoencoderKLWan, WanImageToVideoPipeline
from PIL import Image
from huggingface_hub import hf_hub_download

MODEL_ID = CFG.get("model_id", "Wan-AI/Wan2.2-TI2V-5B-Diffusers")
t0 = time.time()
pipe = WanImageToVideoPipeline.from_pretrained(MODEL_ID, torch_dtype=torch.bfloat16)
pipe.enable_model_cpu_offload()
vae = AutoencoderKLWan.from_pretrained(MODEL_ID, subfolder="vae", torch_dtype=torch.bfloat16)
pipe.vae = vae

w, h = CFG["size"]
img = Image.new("RGB", (w, h), (8, 10, 14))
img_path = "/content/in.png"
img.save(img_path)

frames = CFG["frames"]              # لازم يكون 4n+1 (17, 49, 81, 113)
out = pipe(
    image=img,
    prompt=CFG["prompt"],
    negative_prompt=CFG.get("negative_prompt", ""),
    height=h, width=w,
    num_frames=frames,
    num_inference_steps=CFG.get("steps", 30),
    guidance_scale=CFG.get("guidance_scale", 5.0),
).frames[0]
from diffusers.utils import export_to_video
export_to_video(out, "/content/out.mp4", fps=CFG.get("fps", 16))
print(f"✓ اتولّد في {time.time()-t0:.0f} ثانية → /content/out.mp4")

# نسخ لـ Google Drive (اختياري — لو  Drive متوصل)
try:
    from google.colab import drive
    drive.mount("/content/drive")
    import shutil, os
    os.makedirs("/content/drive/MyDrive/wan22", exist_ok=True)
    shutil.copy("/content/out.mp4", f"/content/drive/MyDrive/wan22/out_{int(time.time())}.mp4")
    print("✓ اتنسخ لـ Google Drive/wan22")
except Exception as e:
    print(f"~ تعذّر النسخ لـ Drive: {e}")
'''


def build(cfg: Dict[str, Any], out_path: Path = DEFAULT_OUT) -> Path:
    cfg_b64 = base64.b64encode(json.dumps(cfg, ensure_ascii=False).encode("utf-8")).decode("ascii")
    cells = [
        {"cell_type": "markdown", "metadata": {},
         "source": ["# Wan 2.2 على Google Colab (GPU مجاني T4)\n",
                    "Runtime → Change runtime type → T4 GPU → Save → Runtime → Run all"]},
        {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
         "source": CELL_INSTALL.strip().splitlines(keepends=True)},
        {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
         "source": CELL_CONFIG.replace("__CONFIG_B64__", cfg_b64).strip().splitlines(keepends=True)},
        {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
         "source": CELL_RUN.strip().splitlines(keepends=True)},
    ]
    nb = {"cells": cells,
          "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                       "language_info": {"name": "python", "version": "3.11"}},
          "nbformat": 4, "nbformat_minor": 5}
    out_path.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", default="A dusty stone chamber under an ancient temple, cinematic light through a small opening, no people")
    ap.add_argument("--negative", default=SAFETY_NEGATIVE)
    ap.add_argument("--vertical", action="store_true")
    ap.add_argument("--duration", type=float, default=5.0)
    ap.add_argument("--frames", type=int, default=0)
    ap.add_argument("--steps", type=int, default=30)
    ap.add_argument("--guidance", type=float, default=5.0)
    ap.add_argument("--model", default="Wan-AI/Wan2.2-TI2V-5B-Diffusers")
    ap.add_argument("--config-json", default="")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    a = ap.parse_args()

    cfg: Dict[str, Any] = {}
    if a.config_json:
        cfg = json.loads(Path(a.config_json).read_text(encoding="utf-8"))
    frames = a.frames or max(17, min(121, int(round(a.duration * 24)) | 1))
    cfg.setdefault("prompt", a.prompt)
    cfg.setdefault("negative_prompt", a.negative)
    cfg.setdefault("model_id", a.model)
    cfg.setdefault("steps", a.steps)
    cfg.setdefault("guidance_scale", a.guidance)
    cfg.setdefault("fps", 16)
    cfg["frames"] = frames
    cfg["size"] = [704, 1280] if a.vertical else [1280, 704]
    p = build(cfg, Path(a.out))
    print(f"✓ اتبنى النوتبوك: {p}")
    print("الخطوات: ارفعه على colab.research.google.com → Runtime → T4 GPU → Run all")


if __name__ == "__main__":
    main()
