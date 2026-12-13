# -*- coding: utf-8 -*-
"""
محرك الفيديو السينمائي المتحرك الفائق V6.0 (100% Real Moving Video I2V: LTX-Video HD 576x1024 + Wan 2.2 14B I2V + 35mm Live-Action FLUX)
- يلتزم حرفياً بدستور الإنتاج السينمائي الإلزامي (صفر صور ثابتة أو Zoompan Slideshow):
  1) يولد كادرات تصوير سينمائي حي (RAW 35mm Live-Action Egyptian Cinema) بأبعاد 9:16 أو 16:9 أصلية عبر حوض الـ 100 توكن (black-forest-labs/FLUX.1-schnell).
  2) يحرك كل كادر فعلياً (Image-to-Video) بدقة عالية HD (576x1024 عمودي / 1024x576 أفقي) مع الحفاظ التام على النسبة البصرية (ImageOps.fit بدون أي مط أو تشويه للوجوه) عبر:
     - المحرك الأساسي السريع: Lightricks/ltx-video-distilled (بدقة 576x1024 الأصلية و improve_texture_flag=True).
     - المحرك الدرامي الرديف للقطات المقربة: linoyts/wan2-2-i2v-rCM (Wan 2.2 14B I2V).
  3) يرفع الدقة إلى 1080x1920 (أو 1920x1080) عبر فلتر Lanczos + Contrast Adaptive Sharpening (cas=0.65) + Unsharp مع حركة Ping-Pong انسيابية تطابق مدة الصوت بدقة.
"""

import base64
import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import List, Optional
import requests
from PIL import Image, ImageOps
import _env_loader

try:
    import imageio_ffmpeg
    FFMPEG_BIN = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:
    FFMPEG_BIN = shutil.which("ffmpeg") or "ffmpeg"

_HF_ROTATION_IDX = (int(os.environ.get("EMPIRE_PAIR_ID", "1") or "1") - 1) * 14
_EXHAUSTED_FLUX_TOKENS = set()

# ── بوابة الجودة G6 (بصريات): قالب سينمائي إلزامي ──
QUALITY_NEGATIVE = ("cartoon, anime, illustration, painting, 3d render, cgi, plastic skin, "
                    "extra fingers, deformed hands, distorted face, oversaturated neon, spaceship, "
                    "alien, sci-fi hologram, text, watermark, logo, subtitles, numbers, dates, "
                    "sepia, yellow tint, vintage grain, old photo, blurry, low quality")
CULTURAL_ANCHORS = ("modern luxury interior, polished marble, glass reflection, dramatic studio light, "
                    "clean architectural lines, crisp optical focus")

def _quality_cinematic(prompt: str, is_vertical: bool) -> str:
    """يصيغ الوصف كصورة فوتوغرافية وثائقية حقيقية 100% بكاميرا 35mm DSLR بإضاءة طبيعية واقعية بدون أي مظهر كرتوني أو بلاستيكي أو اصفرار."""
    orient = "Vertical 9:16 documentary photograph" if is_vertical else "Wide 16:9 documentary photograph"
    low = prompt.lower()
    has_person = any(w in low for w in ("man", "woman", "person", "architect", "detective", "investigator", "doctor", "boy", "girl", "father", "mother", "police"))
    human_clause = "Authentic lifelike human skin texture and natural expression, " if has_person else ""
    return (
        f"{orient} taken with a full-frame 35mm DSLR camera, 50mm lens, natural realistic lighting: {prompt}. "
        f"{human_clause}true-to-life natural colors, sharp optical focus, real-world textures, "
        "zero CGI, zero plastic look, zero yellow tint, no text, no numbers, no watermark"
    )
_EXHAUSTED_LTX_TOKENS = set()
_FLUX_FAIL_STREAK = 0
_FLUX_HARD_STOP = False

# ══════ بوابة الحصة (G5): توزيع ذكي عبر 100 حساب HuggingFace مستقلة ══════
import threading as _threading
_QUOTA_LOCK = _threading.Lock()
_QUOTA_STATE = {"attempts": 0, "failures": 0, "hard_stop": False}
MAX_ATTEMPTS_PER_SCENE = int(os.environ.get("EQ_MAX_I2V_ATTEMPTS", "20"))
MAX_FAILURES_PER_RUN = int(os.environ.get("EQ_MAX_I2V_FAILURES", "600"))


def _quota_guard(kind: str) -> bool:
    """يسمح بالمحاولة أو يوقفها قبل أن تُحرق حصة المشروع كله."""
    with _QUOTA_LOCK:
        if _QUOTA_STATE["hard_stop"]:
            return False
        _QUOTA_STATE["attempts"] += 1
        if _QUOTA_STATE["failures"] >= MAX_FAILURES_PER_RUN:
            _QUOTA_STATE["hard_stop"] = True
            print(f"[⛔ QUOTA-GUARD] إيقاف محاولات {kind}: تجاوزنا {MAX_FAILURES_PER_RUN} فشل في هذه الدورة "
                  f"→ تحويل باقي المشاهد إلى لقطة سينمائية ساكنة بحركة كاميرا (أفضل من لقطة مشوّهة)")
            return False
        return True


def _quota_note_failure(kind: str):
    with _QUOTA_LOCK:
        _QUOTA_STATE["failures"] += 1

_EXHAUSTED_WAN_TOKENS = set()
_SEEN_STOCK_URLS = set()
_POLLINATIONS_LOCK = threading.Lock()
_HF_ZEROGPU_SEM = threading.Semaphore(2)

# الكلمات الكرتونية/الخيالية/القديمة المحظورة التي تسبب مظهر الرسم أو الاصفرار في FLUX
_FORBIDDEN_STYLE_TERMS = (
    "talismanic markings", "jinn queen", "pharaonic embroidery", "comic", "anime",
    "illustration", "painting", "cartoon", "3d render", "cgi", "neon", "cyberpunk",
    "white turban", "turban", "wool cloak", "sepia", "yellowed", "vintage 1980s",
    "vintage 1984", "1984", "1973", "old photograph", "tungsten", "kerosene lantern"
)


def _get_hf_tokens(excluded: Optional[set] = None) -> List[str]:
    excl = excluded or set()
    tokens = []
    for i in range(1, 101):
        t = os.environ.get(f"HF_TOKEN_{i}", "").strip()
        if t and t not in tokens and t not in excl:
            tokens.append(t)
    main_t = os.environ.get("HF_TOKEN", "").strip()
    if main_t and main_t not in tokens and main_t not in excl:
        tokens.insert(0, main_t)
    return tokens


try:  # إدارة الحصة عبر الحسابات (100 حساب = 100 حصة ZeroGPU مستقلة)
    import hf_fabric as _HF_FABRIC
except Exception:  # pragma: no cover
    _HF_FABRIC = None


def _next_hf_token(offset: int = 0, excluded: Optional[set] = None, want_sec: float = 30.0) -> Optional[str]:
    """يوزع الطلبات بالتوازي الفعلي عبر 100 حساب HuggingFace مستقل بدون تصادم."""
    global _HF_ROTATION_IDX
    tokens = _get_hf_tokens(excluded=excluded)
    if not tokens:
        return None
    with _QUOTA_LOCK:
        idx = (_HF_ROTATION_IDX + offset * 7) % len(tokens)
        _HF_ROTATION_IDX = (_HF_ROTATION_IDX + 1) % len(tokens)
        return tokens[idx]


def _hf_note_spend(token_value: str, sec: float, failed: bool = False, exhausted: bool = False):
    """يُسجّل استهلاك ZeroGPU/الفشل في السجل الدائم (state/hf_quota_ledger.json)."""
    if _HF_FABRIC is None:
        return
    try:
        names = {f"HF_TOKEN_{i}": t for i, t in enumerate(_get_hf_tokens(), start=1)}
        name = next((n for n, v in names.items() if v == token_value), "HF_TOKEN_unmapped")
        _HF_FABRIC.QuotaLedger().spend(name, sec=sec, failed=failed, exhausted=exhausted)
    except Exception:
        pass


def _enrich_cinematic_prompt(raw_prompt: str, is_vertical: bool = True, angle_variant: str = "main") -> str:
    """
    الصياغة السينمائية المعتمدة V13.0/V10.1:
    - تحقيقات الدليل الأخير (FBI / Forensic / Heist): تصوير وثائقي تحقيقي داكن وواقعي 100% (Chiaroscuro، ملفات وأدلة وخرائط، 0% كرتون).
    - دراما وتشويق (دفتر راوي / بين العوالم): تصوير سينمائي مصري واقعي حي 35mm ARRI Alexa.
    - باقي القنوات: 8K IMAX Photorealistic 35mm.
    """
    base = raw_prompt.strip()
    for bad in _FORBIDDEN_STYLE_TERMS:
        base = re.sub(re.escape(bad), "", base, flags=re.IGNORECASE)

    aspect_lbl = "Vertical 9:16" if is_vertical else "Horizontal 16:9"
    low = base.lower()
    if any(k in low for k in ("fbi", "forensic", "evidence", "heist", "crime scene", "dossier", "investigative", "vault", "scalpel", "vhs", "blueprint", "map", "police", "museum", "parachut", "boeing", "prison", "alcatraz", "cipher")):
        prefix = (
            f"{aspect_lbl} realistic investigative documentary photograph taken with a 35mm DSLR camera, "
            "natural indoor and forensic lighting, authentic physical crime scene evidence, sharp optical focus: "
        )
    elif any(k in low for k in ("two-shot", "over-the-shoulder", "shot-reverse-shot", "reaction close-up", "egyptian", "cairo", "train", "carriage", "hospital", "doctor", "station", "apartment")):
        prefix = (
            f"{aspect_lbl} realistic live-action documentary photograph taken with a 35mm DSLR camera, "
            "natural lifelike human skin texture, natural daylight and indoor lighting, sharp focus: "
        )
    else:
        prefix = (
            f"{aspect_lbl} realistic documentary photograph taken with a 35mm DSLR camera, "
            "true-to-life natural colors, natural lighting, sharp focus: "
        )
    return f"{prefix}{base}. Zero cartoon, zero CGI, zero plastic skin, zero yellow tint, no text, no letters, no numbers, no watermark, no logos."


def generate_flux_image(
    prompt: str,
    out_img: Path,
    is_vertical: bool = True,
    call_idx: int = 0,
    angle_variant: str = "main"
) -> bool:
    """توليد كادر تصوير سينمائي حي 35mm بدقة 768x1344 (9:16) أو 1344x768 (16:9) عبر black-forest-labs/FLUX.1-schnell بدون أي علامات مائية."""
    out_img = Path(out_img)
    out_img.parent.mkdir(parents=True, exist_ok=True)
    enriched_prompt = _quality_cinematic(_enrich_cinematic_prompt(prompt, is_vertical=is_vertical, angle_variant=angle_variant), is_vertical)
    target_w, target_h = (768, 1344) if is_vertical else (1344, 768)

    # 1.5 Cloudflare Workers AI (كاحتياط ثانوي فقط بعد FLUX.1-dev الأصلي)
    if False:
        try:
            import io
            cf_url = f"https://api.cloudflare.com/client/v4/accounts/{cf_acc}/ai/run/@cf/black-forest-labs/flux-1-schnell"
            r = requests.post(
                cf_url,
                headers={"Authorization": f"Bearer {cf_tok}"},
                json={"prompt": enriched_prompt, "negative_prompt": QUALITY_NEGATIVE, "steps": 6},
                timeout=30
            )
            if r.status_code == 200:
                b64 = r.json().get("result", {}).get("image")
                if b64:
                    img_bytes = base64.b64decode(b64)
                    if len(img_bytes) > 15000:
                        with Image.open(io.BytesIO(img_bytes)) as im:
                            ImageOps.fit(im.convert("RGB"), (target_w, target_h), method=Image.Resampling.LANCZOS).save(str(out_img), "JPEG", quality=96)
                        print(f"[✓] Cloudflare FLUX.1-schnell Keyframe ({target_w}x{target_h}) generated ({out_img.stat().st_size // 1024} KB)")
                        return True
        except Exception as e:
            print(f"[!] Cloudflare FLUX notice: {e}")

    # 2. Pollinations FLUX — معطّل نهائياً بقرار الجودة (كان يولّد لقطات رسم/كرتونية)
    try:
        if os.environ.get("ALLOW_POLLINATIONS", "0") != "1":
            raise RuntimeError("disabled_by_quality_gate")
        import io
        import urllib.parse
        short_clean_p = f"8k IMAX photorealistic cinematic 35mm film frame, dramatic lighting: {prompt[:210]}. No text, no watermark."
        q_enc = urllib.parse.quote(short_clean_p)
        for p_try in range(6):
            seed_val = 2026 + call_idx * 17 + p_try * 101
            mdl = "flux" if p_try < 4 else "turbo"
            p_url = f"https://image.pollinations.ai/prompt/{q_enc}?width={target_w}&height={target_h}&model={mdl}&nologo=true&seed={seed_val}"
            with _POLLINATIONS_LOCK:
                try:
                    rp = requests.get(p_url, timeout=40)
                    if rp.status_code == 200 and len(rp.content) > 15000:
                        with Image.open(io.BytesIO(rp.content)) as im:
                            rgb_im = im.convert("RGB")
                            # Crop outer 6% margin to eliminate any corner provider badge before Lanczos fit
                            cw, ch = rgb_im.size
                            cropped = rgb_im.crop((int(cw * 0.03), int(ch * 0.03), int(cw * 0.94), int(ch * 0.94)))
                            ImageOps.fit(cropped, (target_w, target_h), method=Image.Resampling.LANCZOS).save(str(out_img), "JPEG", quality=96)
                        print(f"[✓] Pollinations FLUX Keyframe ({target_w}x{target_h}) generated ({out_img.stat().st_size // 1024} KB)")
                        time.sleep(0.6)
                        return True
                except Exception:
                    pass
                time.sleep(1.0)
    except Exception as e:
        print(f"[!] Pollinations FLUX notice: {e}")

    # 1. HuggingFace ZeroGPU Pool (100 tokens): المحرك الأساسي الفائق black-forest-labs/FLUX.1-dev (24 خطوة واقعية كاملة) ثم FLUX.1-schnell
    global _FLUX_HARD_STOP, _FLUX_FAIL_STREAK
    hf_tokens = _get_hf_tokens(excluded=_EXHAUSTED_FLUX_TOKENS)
    if not hf_tokens:
        _EXHAUSTED_FLUX_TOKENS.clear()
        hf_tokens = _get_hf_tokens()
    # مهم جداً: لما الحصة تكون خلصت على كل الحسابات، مفيش فايدة نعيد المحاولة
    # 1752 مرة على كل مشهد (ده اللي كان بيعلّق التشغيل ساعات).
    # بعد 40 فشل متتالي في نفس التشغيل، بنروح للمحركات البديلة على طول.
    if hf_tokens and _FLUX_FAIL_STREAK < 40:
        try:
            from gradio_client import Client
            for attempt in range(min(20, len(hf_tokens))):
                tok = _next_hf_token(call_idx * 7 + attempt * 3 + 11, excluded=_EXHAUSTED_FLUX_TOKENS)
                if not tok:
                    break
                sp_kf = "black-forest-labs/FLUX.1-dev" if attempt < 12 else "black-forest-labs/FLUX.1-schnell"
                try:
                    with _HF_ZEROGPU_SEM:
                        client = Client(sp_kf, token=tok, verbose=False)
                        if sp_kf == "black-forest-labs/FLUX.1-dev":
                            job = client.submit(
                                prompt=enriched_prompt,
                                seed=2026 + call_idx * 29 + attempt,
                                randomize_seed=False,
                                width=target_w,
                                height=target_h,
                                guidance_scale=3.5,
                                num_inference_steps=24,
                                api_name="/infer"
                            )
                        else:
                            job = client.submit(
                                prompt=enriched_prompt,
                                seed=2026 + call_idx * 29 + attempt,
                                randomize_seed=False,
                                width=target_w,
                                height=target_h,
                                num_inference_steps=4,
                                api_name="/infer"
                            )
                        res = job.result(timeout=42)
                    img_path = res[0] if isinstance(res, (tuple, list)) else res
                    if isinstance(img_path, list) and img_path:
                        img_path = img_path[0]
                    if isinstance(img_path, dict):
                        img_path = (img_path.get("image") or {}).get("path") if isinstance(img_path.get("image"), dict) else (img_path.get("path") or img_path.get("url"))
                    if img_path and os.path.exists(img_path):
                        with Image.open(img_path) as im:
                            ImageOps.fit(im.convert("RGB"), (target_w, target_h), method=Image.Resampling.LANCZOS).save(str(out_img), "JPEG", quality=97)
                        if out_img.exists() and out_img.stat().st_size > 15000:
                            print(f"[✓] Native 35mm DSLR Keyframe ({target_w}x{target_h}) generated via {sp_kf} [scene #{call_idx+1}] ({out_img.stat().st_size // 1024} KB)")
                            _FLUX_FAIL_STREAK = 0
                            return True
                except Exception as e:
                    err_s = str(e)
                    m_left = re.search(r"vs\.\s*(-?\d+)s\s*left", err_s)
                    if "runs limit" in err_s.lower() or (m_left and int(m_left.group(1)) < 8):
                        _EXHAUSTED_FLUX_TOKENS.add(tok)
                    _FLUX_FAIL_STREAK += 1
                    if _FLUX_FAIL_STREAK in (10, 25, 40):
                        print(f"[!] حصة FLUX خلصت على {_FLUX_FAIL_STREAK} محاولة — بنحوّل للمحركات البديلة")
                    if _FLUX_FAIL_STREAK < 40:
                        print(f"[!] HF {sp_kf} retry #{attempt+1} ({err_s[:70]})")
                    time.sleep(0.2)
        except Exception:
            pass

    # 2. Cloudflare Workers AI (@cf/black-forest-labs/flux-1-schnell) مع قفل تزامن لمنع التصادم
    cf_acc = os.environ.get("CF_ACCOUNT_ID", "").strip()
    cf_tok = os.environ.get("CF_API_TOKEN", "").strip()
    if cf_acc and cf_tok:
        with _POLLINATIONS_LOCK:
            for cf_try in range(3):
                try:
                    import io
                    cf_url = f"https://api.cloudflare.com/client/v4/accounts/{cf_acc}/ai/run/@cf/black-forest-labs/flux-1-schnell"
                    r = requests.post(
                        cf_url,
                        headers={"Authorization": f"Bearer {cf_tok}"},
                        json={"prompt": enriched_prompt, "steps": 4},
                        timeout=30
                    )
                    if r.status_code == 200:
                        b64 = r.json().get("result", {}).get("image")
                        if b64:
                            img_bytes = base64.b64decode(b64)
                            if len(img_bytes) > 15000:
                                with Image.open(io.BytesIO(img_bytes)) as im:
                                    ImageOps.fit(im.convert("RGB"), (target_w, target_h), method=Image.Resampling.LANCZOS).save(str(out_img), "JPEG", quality=96)
                                print(f"[✓] Cloudflare FLUX.1-schnell Keyframe ({target_w}x{target_h}) generated [scene #{call_idx+1}] ({out_img.stat().st_size // 1024} KB)")
                                return True
                    time.sleep(0.5)
                except Exception as e:
                    print(f"[!] Cloudflare FLUX notice: {e}")
                    time.sleep(0.5)

    return False


def _probe_video_duration(video_path: Path) -> float:
    try:
        out = subprocess.run([FFMPEG_BIN, "-i", str(video_path)], capture_output=True, text=True).stderr
        m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", out)
        if m:
            return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    except Exception:
        pass
    return 3.5


def animate_image_to_hd_video(
    img_path: Path,
    motion_prompt: str,
    out_mp4: Path,
    is_vertical: bool = True,
    duration_sec: float = 5.5,
    call_idx: int = 0,
    prefer_wan: bool = False,
    driving_audio_path: Optional[Path] = None
) -> bool:
    """
    تحريك الكادر السينمائي فعلياً (Image-to-Video) بدقة HD عبر:
    1) محركات Wan 2.2 14B (linoyts/wan2-2-i2v-rCM & zerogpu-aoti/wan2-2-fp8da-aoti-faster & Upsampler/wan-2-2-14b-image-to-video & r3gm/wan2-2-fp8da-aoti-preview2)
       لإنتاج حركة سينمائية حية طبيعية 100% بدون أي تشويه أو جزيئات عائشوائية.
    2) المحرك الرديف السريع Lightricks/ltx-video-distilled بدقة 576x1024 HD.
    ثم رفعه إلى 1080p بفلتر Lanczos + CAS=0.70 ومطابقة زمن الصوت بدقة.
    """
    from gradio_client import Client, handle_file

    img_path = Path(img_path)
    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    i2v_w, i2v_h = (576, 1024) if is_vertical else (1024, 576)
    final_w, final_h = (1080, 1920) if is_vertical else (1920, 1080)
    prep_img = out_mp4.parent / f"_prep_{call_idx:02d}_{i2v_w}x{i2v_h}.jpg"
    raw_i2v = out_mp4.parent / f"_raw_i2v_{call_idx:02d}.mp4"

    with Image.open(img_path) as im:
        fitted = ImageOps.fit(im.convert("RGB"), (i2v_w, i2v_h), method=Image.Resampling.LANCZOS)
        fitted.save(str(prep_img), "JPEG", quality=98)

    camera_choreography_styles = [
        "fast dramatic dolly push-in toward the protagonist's shocked eyes and the physical evidence, expressive facial reaction and hand movement",
        "smooth 3D orbital parallax camera pan with volumetric dust motes and natural human head turn and breathing",
        "cinematic macro rack-focus reveal onto the crucial evidence held in trembling hands, dramatic rim lighting shift",
        "low-angle suspense tracking shot following the protagonist's decisive movement through dramatic shadows and warm key light",
        "over-the-shoulder cinema reveal with natural actor gestures, flickering atmospheric light, and realistic physics",
        "intense close-up dramatic reaction shot with blinking eyes, subtle head nod, and dynamic camera push-in",
    ]
    cam_style = camera_choreography_styles[call_idx % len(camera_choreography_styles)]
    clean_motion = (
        f"IMAX 70mm live-action cinema shot, {cam_style}, lifelike human motion, crisp optical clarity: {motion_prompt}."
    )

    animated_ok = False

    def _extract_vp(res_obj):
        if isinstance(res_obj, str):
            return res_obj
        if isinstance(res_obj, dict):
            return res_obj.get("video") or res_obj.get("path")
        if isinstance(res_obj, (list, tuple)):
            for item in res_obj:
                p = _extract_vp(item)
                if p and isinstance(p, str):
                    return p
        return None

    # 1. المحرك الأول: Lightricks/ltx-video-distilled بدقة 576x1024 HD (إذا لم تكن حصة الـ 120 ثانية مستهلكة)
    req_dur = max(5.0, min(7.0, round(float(duration_sec) + 0.4, 1)))
    ltx_tries = min(24, MAX_ATTEMPTS_PER_SCENE) if not prefer_wan else 0
    for attempt in range(ltx_tries):
        tok = _next_hf_token(call_idx * 7 + attempt + 11, excluded=_EXHAUSTED_LTX_TOKENS)
        if not tok:
            break
        try:
            c_ltx = Client("Lightricks/ltx-video-distilled", token=tok, verbose=False)
            job_ltx = c_ltx.submit(
                prompt=clean_motion,
                negative_prompt="worst quality, inconsistent motion, blurry, jittery, distorted, static image, text, watermark, logo",
                input_image_filepath=handle_file(str(prep_img)),
                input_video_filepath=None,
                height_ui=i2v_h,
                width_ui=i2v_w,
                mode="image-to-video",
                duration_ui=req_dur,
                ui_frames_to_use=9,
                seed_ui=200 + call_idx * 19 + attempt,
                randomize_seed=True,
                ui_guidance_scale=1.0,
                improve_texture_flag=True,
                api_name="/image_to_video"
            )
            res_ltx = job_ltx.result(timeout=65)
            vp = _extract_vp(res_ltx)
            if vp and os.path.exists(vp) and os.path.getsize(vp) > 50000:
                shutil.copy2(vp, raw_i2v)
                animated_ok = True
                print(f"[✓] LTX-Video HD ({i2v_w}x{i2v_h}) animated scene #{call_idx+1} ({raw_i2v.stat().st_size // 1024} KB)")
                break
        except Exception as e:
            err_s = str(e)
            if "ZeroGPU" in err_s or "quota" in err_s.lower() or "limit" in err_s.lower():
                _EXHAUSTED_LTX_TOKENS.add(tok)
                _hf_note_spend(tok, req_dur, failed=True, exhausted=True)
            print(f"[!] LTX-Video HD retry #{attempt+1} ({err_s[:70]})")
            time.sleep(0.2)

    # 2. المحرك الرئيسي السريع والموزع على 3 خوادم Wan 2.2 14B I2V مستقلة (يستهلك 23-30 ثانية فقط من كوتة ZeroGPU ويمنع طوابير الانتظار)
    if not animated_ok:
        wan_cluster = [
            "linoyts/wan2-2-i2v-rCM",
            "zerogpu-aoti/wan2-2-fp8da-aoti-faster",
            "Upsampler/wan-2-2-14b-image-to-video",
            "r3gm/wan2-2-fp8da-aoti-preview2",
        ]
        for attempt in range(min(75, MAX_ATTEMPTS_PER_SCENE)):
            if not _quota_guard("Wan 2.2"):
                break
            tok = _next_hf_token(call_idx * 9 + attempt * 2 + 3, excluded=_EXHAUSTED_WAN_TOKENS)
            if not tok:
                _EXHAUSTED_WAN_TOKENS.clear()
                tok = _next_hf_token(call_idx * 5 + attempt)
                if not tok:
                    break
            sp_name = wan_cluster[(call_idx + attempt) % len(wan_cluster)]
            dur_w = 3.5 if attempt < 20 else 3.0
            steps_w = 4
            neg_w = "low quality, static, blurry, distorted, watermark, text, floating particles, green smoke, cartoon, anime"
            try:
                c_wan = Client(sp_name, token=tok, verbose=False)
                if sp_name in ("linoyts/wan2-2-i2v-rCM", "zerogpu-aoti/wan2-2-fp8da-aoti-faster"):
                    job_wan = c_wan.submit(
                        input_image=handle_file(str(prep_img)),
                        prompt=clean_motion,
                        steps=steps_w,
                        negative_prompt=neg_w,
                        duration_seconds=dur_w,
                        guidance_scale=1.0,
                        guidance_scale_2=1.0,
                        seed=2026 + call_idx * 17 + attempt,
                        randomize_seed=False,
                        api_name="/generate_video"
                    )
                elif sp_name == "Upsampler/wan-2-2-14b-image-to-video":
                    job_wan = c_wan.submit(
                        input_image=handle_file(str(prep_img)),
                        prompt=clean_motion,
                        steps=steps_w,
                        negative_prompt=neg_w,
                        duration_seconds=dur_w,
                        guidance_scale=1.0,
                        guidance_scale_2=1.0,
                        seed=2026 + call_idx * 17 + attempt,
                        randomize_seed=False,
                        end_image=None,
                        api_name="/generate_video"
                    )
                else:
                    job_wan = c_wan.submit(
                        input_image=handle_file(str(prep_img)),
                        last_image=None,
                        prompt=clean_motion,
                        steps=steps_w,
                        negative_prompt=neg_w,
                        duration_seconds=dur_w,
                        guidance_scale=1.0,
                        guidance_scale_2=1.0,
                        seed=2026 + call_idx * 17 + attempt,
                        randomize_seed=False,
                        quality=6,
                        scheduler="UniPCMultistep",
                        flow_shift=3.0,
                        frame_multiplier=16,
                        upscale_model="2xNomosUni_compact_otf_medium",
                        upscale_factor=1.0,
                        video_component=True,
                        safe_mode=True,
                        enable_safety_checker=True,
                        api_name="/generate_video"
                    )
                res_wan = job_wan.result(timeout=65)
                vp = _extract_vp(res_wan)
                if vp and os.path.exists(vp) and os.path.getsize(vp) > 50000:
                    shutil.copy2(vp, raw_i2v)
                    animated_ok = True
                    _hf_note_spend(tok, dur_w)
                    print(f"[✓] Wan 2.2 14B ({sp_name}) animated scene #{call_idx+1} ({raw_i2v.stat().st_size // 1024} KB)")
                    break
            except Exception as e:
                err_s = str(e)
                m_left = re.search(r"vs\.\s*(-?\d+)s\s*left", err_s)
                if "runs limit" in err_s.lower() or (m_left and int(m_left.group(1)) < 15):
                    _EXHAUSTED_WAN_TOKENS.add(tok)
                    _hf_note_spend(tok, dur_w, failed=True, exhausted=True)
                print(f"[!] Wan 2.2 ({sp_name}) retry #{attempt+1} ({err_s[:70]})")
                time.sleep(0.2)

    # 2. المحرك الرديف السريع: Lightricks/ltx-video-distilled بدقة 576x1024 HD
    if not animated_ok:
        req_dur = max(4.5, min(6.0, round(float(duration_sec), 1)))
        for attempt in range(15):
            tok = _next_hf_token(call_idx * 7 + attempt + 55, excluded=_EXHAUSTED_LTX_TOKENS)
            if not tok:
                _EXHAUSTED_LTX_TOKENS.clear()
                tok = _next_hf_token(call_idx * 7 + attempt)
                if not tok:
                    break
            try:
                c_ltx = Client("Lightricks/ltx-video-distilled", token=tok, verbose=False)
                job_ltx = c_ltx.submit(
                    prompt=clean_motion,
                    negative_prompt="worst quality, inconsistent motion, blurry, jittery, distorted, static image, text, watermark, logo, floating particles, green smoke",
                    input_image_filepath=handle_file(str(prep_img)),
                    input_video_filepath=None,
                    height_ui=i2v_h,
                    width_ui=i2v_w,
                    mode="image-to-video",
                    duration_ui=req_dur,
                    ui_frames_to_use=9,
                    seed_ui=200 + call_idx * 19 + attempt,
                    randomize_seed=False,
                    ui_guidance_scale=2.5,
                    improve_texture_flag=True,
                    api_name="/image_to_video"
                )
                res_ltx = job_ltx.result(timeout=65)
                vp = _extract_vp(res_ltx)
                if vp and os.path.exists(vp) and os.path.getsize(vp) > 50000:
                    shutil.copy2(vp, raw_i2v)
                    animated_ok = True
                    print(f"[✓] LTX-Video HD ({i2v_w}x{i2v_h}) animated scene #{call_idx+1} ({raw_i2v.stat().st_size // 1024} KB)")
                    break
            except Exception as e:
                err_s = str(e)
                m_left = re.search(r"vs\.\s*(-?\d+)s\s*left", err_s)
                if "runs limit" in err_s.lower() or (m_left and int(m_left.group(1)) < 10):
                    _EXHAUSTED_LTX_TOKENS.add(tok)
                print(f"[!] LTX-Video HD retry #{attempt+1} ({err_s[:70]})")
                time.sleep(0.2)

    prep_img.unlink(missing_ok=True)
    target_dur = max(2.5, float(duration_sec))

    if not animated_ok or not raw_i2v.exists():
        # Do not silently turn an image into a pseudo-moving clip.
        # Missing I2V capacity must halt production rather than publishing stills.
        out_mp4.unlink(missing_ok=True)
        raise RuntimeError(f"Real I2V unavailable for scene #{call_idx+1}; refusing static fallback")

    # 3. رفع الدقة إلى 1080p عبر Lanczos + CAS=0.32 نقي بدون أي اصفرار أو تشويه لوني
    raw_dur = max(1.5, _probe_video_duration(raw_i2v))
    pts_factor = round((target_dur + 0.08) / raw_dur, 4) if raw_dur < target_dur else 1.0
    vf_chain = (
        f"setpts={pts_factor}*PTS,"
        f"scale={final_w}:{final_h}:force_original_aspect_ratio=increase:flags=lanczos,"
        f"crop={final_w}:{final_h},"
        f"cas=0.32,"
        f"fps=30,"
        f"format=yuv420p"
    )
    try:
        subprocess.run([
            FFMPEG_BIN, "-y", "-threads", "2", "-i", str(raw_i2v),
            "-t", f"{target_dur:.3f}",
            "-vf", vf_chain,
            "-an",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
            str(out_mp4)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        raw_i2v.unlink(missing_ok=True)
        return out_mp4.exists() and out_mp4.stat().st_size > 20000
    except Exception as e:
        print(f"[!] HD Upscale error: {e}")
        raw_i2v.unlink(missing_ok=True)
        return False



# ══════════════════════════════════════════════════════════════════
# احتياطي حقيقي مجاني: Pixabay (فيديو + صورة)
# المشكلة اللي بيحلها: لما حصة FLUX ZeroGPU تخلص، كان الكود بيرجع لنفس
# دالة FLUX تاني (fetch_real_stock_video_clip → generate_flux_motion_clip)
# فمفيش أي احتياطي فعلي، والكليب مبيتولدش والرندر بيخرج تالف.
# ══════════════════════════════════════════════════════════════════

def _pixabay_key() -> str:
    return (os.environ.get("PIXABAY_API_KEY") or "").strip()


def _stock_query_from_prompt(prompt: str) -> str:
    """يحوّل برومبت سينمائي طويل لاستعلام بحث قصير تنفع في Pixabay."""
    import re as _re
    p = str(prompt or "")
    # شيل أي كلام عن الكاميرا/الجودة/الإضاءة — مش مفيد في البحث
    for junk in ("35mm", "cinematic", "photorealistic", "8k", "4k", "imax", "bokeh",
                 "depth of field", "lens", "lighting", "rim light", "shot", "footage",
                 "ultra", "hyper", "detailed", "high contrast", "dramatic"):
        p = _re.sub(junk, " ", p, flags=_re.I)
    p = _re.sub(r"[^\w\s\u0600-\u06FF]", " ", p)
    words = [w for w in p.split() if len(w) > 2]
    # خد أهم 6 كلمات إنجليزي/عربي — الأسماء بتوصل الأول
    return " ".join(words[:6]) if words else "cinematic landscape"


def fetch_pixabay_video(query: str, out_mp4: Path, is_vertical: bool = True,
                        duration_sec: float = 5.0, call_idx: int = 0) -> bool:
    """ينزّل فيديو HD حقيقي مجاني من Pixabay ويقصّه للمدة المطلوبة بالبعد الصح."""
    key = _pixabay_key()
    if not key:
        return False
    try:
        import requests as _rq
        q = _stock_query_from_prompt(query)
        res = _rq.get("https://pixabay.com/api/videos/",
                      params={"key": key, "q": q, "per_page": 12, "safesearch": "true"},
                      timeout=30)
        if res.status_code != 200:
            print(f"[!] Pixabay video HTTP {res.status_code}")
            return False
        hits = (res.json() or {}).get("hits") or []
        if not hits:
            print(f"[!] Pixabay: مفيش نتايج لـ '{q}'")
            return False
        src = None
        for h in hits:
            vids = h.get("videos") or {}
            for qn in ("large", "medium", "small"):
                v = vids.get(qn) or {}
                if v.get("url"):
                    src = v["url"]; break
            if src:
                break
        if not src:
            return False
        out_mp4 = Path(out_mp4); out_mp4.parent.mkdir(parents=True, exist_ok=True)
        raw = out_mp4.parent / f"_px_raw_{call_idx:02d}.mp4"
        with _rq.get(src, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(raw, "wb") as f:
                for chunk in r.iter_content(262144):
                    if chunk:
                        f.write(chunk)
        if not raw.exists() or raw.stat().st_size < 30000:
            return False
        from cinema_renderer import FFMPEG_BIN
        import subprocess as _sp
        W, H = (1080, 1920) if is_vertical else (1920, 1080)
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
              f"crop={W}:{H},fps=30,format=yuv420p")
        rc = _sp.run([FFMPEG_BIN, "-y", "-stream_loop", "-1", "-i", str(raw),
                      "-t", f"{float(duration_sec):.2f}", "-vf", vf,
                      "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-an",
                      str(out_mp4)],
                     stdout=_sp.DEVNULL, stderr=_sp.DEVNULL, timeout=600).returncode
        raw.unlink(missing_ok=True)
        if rc == 0 and out_mp4.exists() and out_mp4.stat().st_size > 30000:
            print(f"[✓] Pixabay video fallback ok ({q})")
            return True
    except Exception as e:
        print(f"[!] Pixabay video fallback error: {e}")
    return False


def fetch_pixabay_image(query: str, out_jpg: Path, is_vertical: bool = True,
                        call_idx: int = 0) -> bool:
    """ينزّل صورة HD مجانية من Pixabay (تُستخدم ككادر لما الصور التوليدية تفشل)."""
    key = _pixabay_key()
    if not key:
        return False
    try:
        import requests as _rq
        q = _stock_query_from_prompt(query)
        res = _rq.get("https://pixabay.com/api/",
                      params={"key": key, "q": q, "per_page": 12,
                              "image_type": "photo", "orientation": "vertical" if is_vertical else "horizontal",
                              "safesearch": "true"},
                      timeout=30)
        hits = (res.json() or {}).get("hits") or [] if res.status_code == 200 else []
        if not hits:
            res = _rq.get("https://pixabay.com/api/",
                          params={"key": key, "q": q, "per_page": 12, "safesearch": "true"}, timeout=30)
            hits = (res.json() or {}).get("hits") or [] if res.status_code == 200 else []
        for h in hits:
            url = h.get("largeImageURL") or h.get("webformatURL")
            if not url:
                continue
            out_jpg = Path(out_jpg); out_jpg.parent.mkdir(parents=True, exist_ok=True)
            with _rq.get(url, timeout=60) as r:
                if r.status_code == 200 and len(r.content) > 15000:
                    out_jpg.write_bytes(r.content)
                    print(f"[✓] Pixabay image fallback ok ({q})")
                    return True
    except Exception as e:
        print(f"[!] Pixabay image fallback error: {e}")
    return False


def generate_flux_motion_clip(
    prompt: str,
    out_mp4: Path,
    is_vertical: bool = True,
    duration_sec: float = 5.0,
    call_idx: int = 0,
    existing_img: Optional[Path] = None,
    prefer_wan: bool = False
) -> bool:
    """توليد كادر سينمائي 35mm وتحريكه بالكامل عبر I2V (Wan 2.2 14B + LTX-Video HD 576x1024)."""
    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    img_a = existing_img if (existing_img and existing_img.exists()) else (out_mp4.parent / f"_kf_{call_idx:02d}.jpg")
    if not img_a.exists() or img_a.stat().st_size < 12000:
        generate_flux_image(prompt, img_a, is_vertical=is_vertical, call_idx=call_idx, angle_variant="main")

    # احتياطي ١: صورة مجانية حقيقية من Pixabay (لما حصة FLUX تخلص)
    if not img_a.exists() or img_a.stat().st_size < 12000:
        fetch_pixabay_image(prompt, img_a, is_vertical=is_vertical, call_idx=call_idx)

    if not img_a.exists() or img_a.stat().st_size < 12000:
        return False

    ok = False
    try:
        ok = animate_image_to_hd_video(
            img_path=img_a,
            motion_prompt=prompt,
            out_mp4=out_mp4,
            is_vertical=is_vertical,
            duration_sec=duration_sec,
            call_idx=call_idx,
            prefer_wan=prefer_wan
        )
    except Exception as e:
        print(f"[!] I2V failed idx={call_idx}: {e}")

    # احتياطي ٢: فيديو HD حقيقي مجاني من Pixabay — بدل ما الكليب يفضل ناقص
    if not ok or not Path(out_mp4).exists() or Path(out_mp4).stat().st_size < 30000:
        ok = fetch_pixabay_video(prompt, out_mp4, is_vertical=is_vertical,
                                 duration_sec=duration_sec, call_idx=call_idx)
    return ok


def generate_ai_video_clip(
    prompt: str,
    out_mp4: Path,
    is_vertical: bool = True,
    duration_sec: float = 5.0,
    call_idx: int = 0,
    **kwargs
) -> bool:
    return generate_flux_motion_clip(
        prompt=prompt,
        out_mp4=out_mp4,
        is_vertical=is_vertical,
        duration_sec=duration_sec,
        call_idx=call_idx
    )


def fetch_real_stock_video_clip(
    query: str,
    out_mp4: Path,
    is_vertical: bool = True,
    duration_sec: float = 5.0,
    call_idx: int = 0,
    **kwargs
) -> bool:
    """فيديو ستوك حقيقي (Pixabay) — **مش** FLUX تاني.

    قبل كده الدالة دي كانت بتنادي generate_flux_motion_clip، يعني "الاحتياطي"
    كان بيرجع لنفس المحرك اللي فشل → مفيش احتياطي فعلي خالص.
    """
    if fetch_pixabay_video(query, out_mp4, is_vertical=is_vertical,
                           duration_sec=duration_sec, call_idx=call_idx):
        return True
    return generate_flux_motion_clip(
        prompt=query, out_mp4=out_mp4, is_vertical=is_vertical,
        duration_sec=duration_sec, call_idx=call_idx)


if __name__ == "__main__":
    print(f"Visual Engine V6.0 (100% Real I2V HD) Ready — {len(_get_hf_tokens())} HuggingFace Tokens Loaded!")
