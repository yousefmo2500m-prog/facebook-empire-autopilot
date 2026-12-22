# -*- coding: utf-8 -*-
"""خلايا نوتبوك Kaggle لمحرك Wan 2.2 — بتتجمع في `.ipynb` بواسطة `wan22_kaggle.py`.

ليه Kaggle أصلاً؟
  · الـ GPU المجاني (T4 × 16GB) بديل حقيقي عن ZeroGPU — وبيسند 10 حسابات KAGGLE_KEY_1..10.
  · الموديل `Wan-AI/Wan2.2-TI2V-5B` (5B) هو الوحيد من عائلة 2.2 اللي بيدخل في 16GB
    (الـ 14B محتاجين 80GB). بيعطي 720p لدول 5 ثواني — مقاس مشاهدنا بالظبط.

🔴 مهم: النوتبوك بيتحط على سيرة Kaggle مرة واحدة لكل طلب (push = version جديدة).
"""

# خلية 0: الإعدادات — بتتحقن من الـ engine
CONFIG_CELL = '''import base64, json, os
CFG = json.loads(base64.b64decode("__CONFIG_B64__").decode("utf-8"))
OUT = CFG["out_path"]
os.makedirs(os.path.dirname(OUT), exist_ok=True)
print("CONFIG:", {k: (v if k != "image_b64" else f"<{len(v)} chars>") for k, v in CFG.items()})
'''

# خلية 1: التثبيت
INSTALL_CELL = '''import subprocess, sys
pkgs = ["-q", "-U", "diffusers", "transformers", "accelerate", "safetensors",
        "huggingface-hub", "imageio-ffmpeg", "protobuf", "ftfy"]
print("[1/4] installing diffusers stack ...", flush=True)
subprocess.run([sys.executable, "-m", "pip", "install", *pkgs],
               check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
import diffusers, torch, ftfy
print("diffusers", diffusers.__version__, "| ftfy", getattr(ftfy, "__version__", "installed"),
      "| torch", torch.__version__,
      "| cuda", torch.cuda.is_available(), "|", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "no-gpu")
'''

# خلية 2: حفظ الكادر المدخل (base64) — لو موجود
IMAGE_CELL = '''from PIL import Image
import base64, io
if CFG.get("image_b64"):
    _img = Image.open(io.BytesIO(base64.b64decode(CFG["image_b64"]))).convert("RGB")
    _img.save(CFG["image_path"], "JPEG", quality=95)
    print("[2/4] input keyframe:", _img.size, "->", CFG["image_path"])
else:
    print("[2/4] no input image -> text-to-video mode")
'''

# خلية 3: التوليد (مع تراجع في عدد الفريمات عند OOM)
GEN_CELL = '''import gc, time, traceback
import torch
from diffusers import WanImageToVideoPipeline, AutoencoderKLWan
from diffusers.utils import export_to_video
from PIL import Image

MODEL_ID = CFG["model_id"]
dtype = torch.bfloat16
t0 = time.time()
print("[3/4] loading", MODEL_ID, flush=True)
vae = AutoencoderKLWan.from_pretrained(MODEL_ID, subfolder="vae", torch_dtype=torch.float32)
pipe = WanImageToVideoPipeline.from_pretrained(MODEL_ID, vae=vae, torch_dtype=dtype)
try:
    pipe.enable_model_cpu_offload()          # مفتاح دخول الـ 5B في 16GB
    print("     cpu offload: ON")
except Exception as _oe:
    print("     cpu offload skipped:", repr(_oe)[:120])
print(f"     loaded in {time.time()-t0:.0f}s", flush=True)

# معالج الصورة الرسمي (إن وجد) — وإلا نرجّع للحجم المطلوب مباشرة
def _prep(img):
    try:
        from diffusers import ModularPipeline
        proc = ModularPipeline.from_pretrained("YiYiXu/WanImageProcessor", trust_remote_code=True)
        out = proc(image=img, max_area=CFG["width"] * CFG["height"], output="processed_image")
        return out
    except Exception as _pe:
        print("     image processor skipped:", repr(_pe)[:120])
        w, h = CFG["width"], CFG["height"]
        return img.resize((w, h))

img = _prep(Image.open(CFG["image_path"]).convert("RGB")) if CFG.get("image_path") else None
done = False
last = None
for frames in CFG["frames_fallbacks"]:
    try:
        t1 = time.time()
        kw = dict(prompt=CFG["prompt"], negative_prompt=CFG["negative_prompt"],
                  height=CFG["height"], width=CFG["width"], num_frames=frames,
                  guidance_scale=CFG["guidance_scale"], num_inference_steps=CFG["steps"])
        if img is not None:
            kw["image"] = img
        out = pipe(**kw).frames[0]
        export_to_video(out, OUT, fps=24)
        print(f"[OK] frames={frames} -> {OUT} in {time.time()-t1:.0f}s "
              f"({os.path.getsize(OUT)/1024/1024:.1f} MB)", flush=True)
        done = True
        break
    except Exception as e:
        last = e
        print(f"[FAIL] frames={frames}: {repr(e)[:220]}", flush=True)
        gc.collect()
        try:
            torch.cuda.empty_cache()
        except Exception:
            pass
if not done:
    raise SystemExit("WAN22_FAILED: " + repr(last))
'''

# خلية 4: تحقّق نهائي
CHECK_CELL = '''import os
print("[4/4] exists:", os.path.exists(OUT), "| bytes:", os.path.getsize(OUT) if os.path.exists(OUT) else 0)
assert os.path.exists(OUT) and os.path.getsize(OUT) > 200_000, "output missing/too small"
print("WAN22_DONE", OUT)
'''

# خلية 0.5: فحص مسبقة سريع — لو مفيش GPU أو مفيش اتصال نوقف فورًا (بدل ما نضيع 25 دقيقة)
PREFLIGHT_CELL = """import os, socket, subprocess, sys, time
t0 = time.time()
try:
    import torch
    has_gpu = bool(torch.cuda.is_available())
    gpu_name = torch.cuda.get_device_name(0) if has_gpu else "no-gpu"
    torch_ver = torch.__version__
except Exception as e:
    has_gpu, gpu_name, torch_ver = False, f"torch-error:{type(e).__name__}", "?"
print(f"[PREFLIGHT] torch={torch_ver} gpu={has_gpu} ({gpu_name})", flush=True)
if not has_gpu:
    print("[PREFLIGHT] لا يوجد GPU في الجلسة — Kaggle بيطلب تحقق الهاتف للـGPU. أوقف فورًا.", flush=True)
    raise SystemExit("WAN22_NO_GPU")
_net = False
for cmd in (["curl", "-sS", "-o", "/dev/null", "-w", "%{http_code}", "--max-time", "20",
             "https://huggingface.co/api/models/Wan-AI/Wan2.2-TI2V-5B-Diffusers"],
            [sys.executable, "-m", "pip", "download", "-q", "--no-deps", "-d", "/tmp/_netprobe", "six"]):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if r.returncode == 0:
            _net = True
            break
    except Exception:
        pass
print("[PREFLIGHT] internet:", "ON" if _net else "OFF", flush=True)
if not _net:
    print("[PREFLIGHT] مفيش اتصال — Kaggle بيطلب تحقق الهاتف للإنترنت. أوقف فورًا.", flush=True)
    raise SystemExit("WAN22_NO_NET")
print(f"[PREFLIGHT] البيئة جاهزة ({time.time()-t0:.0f}s)", flush=True)
"""

CELLS = [CONFIG_CELL, PREFLIGHT_CELL, INSTALL_CELL, IMAGE_CELL, GEN_CELL, CHECK_CELL]

# خلية تشخيص خفيفة — بتحدد: الـGPU، الاتصال، والـDNS
DIAG_CELL = '''import os, socket, subprocess, sys
print("== DIAG ==", flush=True)
try:
    import torch
    print("torch:", torch.__version__, "| cuda:", torch.cuda.is_available(),
          "|", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "no-gpu", flush=True)
except Exception as e:
    print("torch import failed:", repr(e)[:200], flush=True)
for host in ("huggingface.co", "pypi.org", "www.kaggle.com", "cdn-lfs.huggingface.co"):
    try:
        print("dns", host, "->", socket.gethostbyname(host), flush=True)
    except Exception as e:
        print("dns", host, "FAILED", repr(e)[:120], flush=True)
try:
    out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                         capture_output=True, text=True, timeout=30)
    print("nvidia-smi:", (out.stdout or out.stderr).strip()[:200], flush=True)
except Exception as e:
    print("nvidia-smi failed:", repr(e)[:160], flush=True)
try:
    out = subprocess.run([sys.executable, "-c",
                          "import urllib.request;print(urllib.request.urlopen('https://huggingface.co/api/models/Wan-AI/Wan2.2-TI2V-5B-Diffusers',timeout=30).status)"],
                         capture_output=True, text=True, timeout=60)
    print("hf-http:", (out.stdout or out.stderr).strip()[:200], flush=True)
except Exception as e:
    print("hf-http failed:", repr(e)[:160], flush=True)
try:
    out = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "six"],
                         capture_output=True, text=True, timeout=120)
    print("pip-six rc:", out.returncode, "|", (out.stdout or out.stderr).strip()[:200], flush=True)
except Exception as e:
    print("pip-six failed:", repr(e)[:160], flush=True)
print("env proxy:", {k: v for k, v in os.environ.items() if "proxy" in k.lower()}, flush=True)
for cmd in (["curl", "-sS", "-o", "/dev/null", "-w", "%{http_code}", "--max-time", "30",
             "https://huggingface.co/api/models/Wan-AI/Wan2.2-TI2V-5B-Diffusers"],
            ["python3", "-c",
             "import requests;print(requests.get('https://huggingface.co/api/models/Wan-AI/Wan2.2-TI2V-5B-Diffusers',timeout=30).status_code)"]):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        print("net-test", cmd[0], "rc:", out.returncode, "|", (out.stdout or out.stderr).strip()[:200], flush=True)
    except Exception as e:
        print("net-test failed:", repr(e)[:160], flush=True)
try:
    out = subprocess.run(["pip", "config", "list"], capture_output=True, text=True, timeout=30)
    print("pip config:", (out.stdout or out.stderr).strip()[:300], flush=True)
except Exception as e:
    print("pip config failed:", repr(e)[:120], flush=True)
print("== DIAG DONE ==", flush=True)
'''
