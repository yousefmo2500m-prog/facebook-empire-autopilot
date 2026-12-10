# -*- coding: utf-8 -*-
"""
Empire Quality Engine — Cinematic Renderer v2.0
- لقطات سينمائية حقيقية (assets/plates) بدل الخلفيات المولدة بالكود
- كاميرا: push / pull / pan / parallax + قطع سريع 2–3.4 ثانية
- كابشن عربي صحيح (PIL-Raqm + direction=rtl) بتشكيل حروف وحركة كلمة/كلمة
- صوت: حكاية مسجلة (إن وجدت) + جو + نبض + مؤثرات + برام الكشف + sidechain
- ميكساج -16 LUFS تقريبي
"""
from __future__ import annotations
import json, math, os, random, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "assets", "fonts", "Cairo-VF.ttf")
PLATES = os.path.join(ROOT, "assets", "plates")
RES = os.environ.get("EQ_RES", "720x1280")
W, H = (int(x) for x in RES.split("x"))
FPS, SR = 24, 44100
PRESET = os.environ.get("EQ_PRESET", "veryfast")
CRF = os.environ.get("EQ_CRF", "21")

PLATE_MAP_DIR = os.path.join(ROOT, "assets", "plates")
PLATE_MAP = {
    "train_night": "p1_train_night.png",
    "station": "p2_station.png",
    "guard": "p3_guard.png",
    "corridor": "p4_corridor.png",
    "suitcase": "p5_suitcase.png",
    "tickets": "p6_tickets.png",
    # الدليل الأخير
    "aircraft": "d1_aircraft.png",
    "radio": "d2_radio.png",
    "glacier": "d3_glacier.png",
    "newspaper": "d4_newspaper.png",
    "cockpit": "d5_cockpit.png",
    "wreck": "d6_wreck.png",
}


# ───────────────────────── النص العربي ─────────────────────────
def font(size: int, weight="Black"):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def caption(text: str, size=76, weight="Black", accent=None, pad=30):
    """كابشن عربي صحيح — رسم على كانفس كبير ثم قصّه حسبalpha bbox."""
    fill = accent or (255, 252, 245, 255)
    for try_size in (size, int(size * 0.86), int(size * 0.74), int(size * 0.62)):
        f = font(try_size, weight)
        canvas = Image.new("RGBA", (W - 24, try_size * 4), (0, 0, 0, 0))
        d = ImageDraw.Draw(canvas)
        d.text((canvas.width // 2, try_size), text, font=f, fill=fill,
               anchor="ma", direction="rtl")
        bb = canvas.getbbox()
        if not bb:
            return Image.new("RGBA", (10, 10), (0, 0, 0, 0))
        if bb[2] - bb[0] <= W * 0.9:
            break
    txt = canvas.crop((bb[0], bb[1], bb[2], bb[3]))
    w_, h_ = txt.width + pad * 2, txt.height + pad * 2
    img = Image.new("RGBA", (w_, h_), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w_ - 1, h_ - 1], radius=22, fill=(6, 8, 12, 172))
    sh = Image.new("RGBA", txt.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 235), (0, 0), txt.split()[3])
    img.alpha_composite(sh, (pad + 3, pad + 4))
    img.alpha_composite(txt, (pad, pad))
    return img


NUMBER_ACCENT = (255, 196, 92, 255)


# ───────────────────────── كشف الكلمات ─────────────────────────
def phrase_chunks(vo: str, max_words=3):
    """تقسيم الجملة لكروت كابشن (كلمة–٣ كلمات) مع احترام الوقفات."""
    import re
    parts = re.split(r"(?<=[،…؟.!])\s*", vo)
    chunks = []
    for p in parts:
        ws = p.split()
        cur = []
        for w_ in ws:
            cur.append(w_)
            if len(cur) >= max_words or re.search(r"[،…؟.!]$", w_):
                chunks.append(" ".join(cur)); cur = []
        if cur:
            chunks.append(" ".join(cur))
    return [c for c in chunks if c.strip()]


def accentize(chunk: str):
    """أرقام = لون ذهبي (نقطة انتباه بصرية)."""
    return (255, 196, 92, 255) if any(c in chunk for c in "٠١٢٣٤٥٦٧٨٩") else (255, 252, 245, 255)


# ───────────────────────── اللقطات ─────────────────────────
def _plate_path(name):
    fn = PLATE_MAP[name]
    p = os.path.join(PLATES, fn)
    if not os.path.exists(p):
        p = os.path.join(PLATES, fn.replace(".png", ".jpg"))
    return p


def load_plate(name):
    im = Image.open(_plate_path(name)).convert("RGB")
    # تكبير 1.35× لمساحة حركة الكاميرا
    tw, th = int(W * 1.38), int(H * 1.38)
    im = im.resize((tw, th), Image.LANCZOS)
    if SURFACE is not None:
        # ⚠️ كان هنا خطأ فادح: `im = SURFACE.resize(...)` كان يستبدل اللقطة بقماشة الحبيبات
        # فصارت كل لقطات الحلقة صورة واحدة. الصح: نأخذ الحبيبات فقط ونضيفها فوق اللقطة.
        g = np.asarray(SURFACE.resize(im.size, Image.LANCZOS), dtype=np.float32)
        g -= g.mean(axis=(0, 1), keepdims=True)
        arr = np.asarray(im, dtype=np.float32) + 0.30 * g
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    return np.asarray(im).astype(np.float32)


def _glyph_surface(w=768, h=1376, seed=1947):
    """قماشة حبيبات **إجرائية** (بلا أي صورة أساس): ضجيج ناعم متعدد المقاييس فقط.

    ⚠️ النسخة الأولى كانت تُبنى من لقطة `station`، فبقايا «نخيل/حيطة» كانت تُضاف فوق
    كل اللقطات (شوهدت أشباحاً في CH07). الآن القماشة ضجيج خالص بعد طرح المتوسط.
    """
    rng = np.random.default_rng(seed)
    fine = rng.normal(0, 5.0, (h, w))
    mid = np.asarray(Image.fromarray((rng.normal(0, 1, (h // 8 + 1, w // 8 + 1)) * 40 + 128)
                                     .clip(0, 255).astype(np.uint8)).resize((w, h), Image.BILINEAR),
                     dtype=np.float32) - 128.0
    cosc = np.cos(np.mgrid[0:h, 0:w][1] / 7.0) * 1.6  # نمط خفيف جداً يمنع «التسطيح»
    g = (fine + 0.45 * mid + cosc)
    g -= g.mean()
    img = np.clip(128 + g, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([img] * 3))


SURFACE = None
SHARP = None


def _init_surface():
    """يهيّئ قماشة الجدّة مرة واحدة (تُستدعى عند بداية الرندر)."""
    global SURFACE, SHARP
    if SURFACE is None:
        SURFACE = _glyph_surface()
        SHARP = ImageFilter.UnsharpMask(radius=2.0, percent=105, threshold=2)
    return SURFACE


def camera(plate, t, mode):
    ph, pw, _ = plate.shape
    z = {"push": 1.0 + 0.14 * t, "pull": 1.16 - 0.14 * t,
         "pan_r": 1.09, "pan_l": 1.09, "drift": 1.10}[mode]
    cw, ch = pw / z, ph / z
    pxs = ({"pan_r": 1, "pan_l": -1}.get(mode, 0)) * (pw - cw) * 0.5 * (t * 2 - 1)
    pys = (ch * 0.045 * (t * 2 - 1)) if mode == "drift" else 0
    px = (pw - cw) / 2 + pxs
    py = (ph - ch) / 2 + pys
    px = float(np.clip(px, 0, pw - cw)); py = float(np.clip(py, 0, ph - ch))
    crop = plate[int(py):int(py) + int(ch), int(px):int(px) + int(cw)]
    return np.asarray(Image.fromarray(crop.astype(np.uint8)).resize((W, H), Image.LANCZOS)).astype(np.float32)


def grain_and_grade(arr, seed, t):
    h, w, _ = arr.shape
    rng = np.random.default_rng(seed + int(t * FPS) * 7)
    gh, gw = max(1, h // 4), max(1, w // 4)
    n = rng.normal(0, 7.0, (gh, gw, 1)).astype(np.float32)
    n = np.asarray(Image.fromarray(n[:, :, 0]).resize((w, h), Image.BILINEAR))[:, :, None]
    out = arr + n
    lum = out.mean(axis=2, keepdims=True) / 255.0
    out[:, :, 0] += (lum[:, :, 0] - 0.5) * 12
    out[:, :, 2] += (0.5 - lum[:, :, 0]) * 16
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((x - w / 2) ** 2 + (y - h * 0.45) ** 2) / (w * 0.85)
    out *= np.clip(1.10 - d ** 1.8, 0.38, 1.12)[:, :, None]
    out *= 1.0 + 0.018 * math.sin(t * 9.1)
    return np.clip(out, 0, 255)


# ───────────────────────── الصوت ─────────────────────────
def _env(n, a=0.01, d=0.08, s=0.75, r=0.25):
    an, dn, rn = int(a * n), int(d * n), int(r * n)
    sn = max(0, n - an - dn - rn)
    e = np.concatenate([np.linspace(0, 1, max(1, an)), np.linspace(1, s, max(1, dn)),
                        np.full(sn, s), np.linspace(s, 0, max(1, rn))])
    return e[:n] if len(e) >= n else np.pad(e, (0, n - len(e)))


def tone(freq, dur, wave="sine", gain=0.2):
    n = int(dur * SR); t = np.arange(n) / SR
    x = {"sine": np.sin(2 * np.pi * freq * t),
         "saw": 2 * ((t * freq) % 1) - 1,
         "tri": 2 * np.abs(2 * ((t * freq) % 1) - 1) - 1}[wave]
    return (x * _env(n) * gain).astype(np.float32)


def noise_hit(dur, lp=1200, gain=0.12, decay=5.0):
    n = int(dur * SR)
    x = np.random.default_rng(11).normal(0, 1, n).astype(np.float32)
    a = math.exp(-2 * math.pi * lp / SR)
    y = np.empty_like(x); prev = 0.0
    for i in range(n):
        prev = a * prev + (1 - a) * x[i]; y[i] = prev
    return (y * np.exp(-np.linspace(0, decay, n)) * gain).astype(np.float32)


def bed(dur, root=48.0, gain=0.13):
    n = int(dur * SR); t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * root * t) * 0.55 +
         np.sin(2 * np.pi * root * 1.5 * t) * 0.22 +
         np.sin(2 * np.pi * root * 2.01 * t) * 0.12 +
         np.sin(2 * np.pi * root * 0.5 * t) * 0.18)
    lfo = 0.7 + 0.3 * np.sin(2 * np.pi * 0.07 * t)
    # تنفّس ضوضاء خفيف (هواء)
    air = noise_hit(dur, lp=900, gain=0.06, decay=0.2)
    return ((x / 1.07 * lfo * gain) + air).astype(np.float32)


def heartbeat(dur, bpm=62, gain=0.30):
    n = int(dur * SR); out = np.zeros(n, dtype=np.float32)
    period = int(60 / bpm * SR)
    for st in range(0, n - 3, period):
        for off, amp in ((0, 1.0), (int(0.17 * SR), 0.55)):
            idx = st + off
            seg = tone(54, 0.14, "sine", gain * amp)
            if idx + len(seg) < n:
                out[idx:idx + len(seg)] += seg
    return out


def reverb(x, decay=0.42, mix=0.22):
    n = int(0.55 * SR)
    ir = np.random.default_rng(5).normal(0, 1, n).astype(np.float32)
    ir *= np.exp(-np.linspace(0, 1, n) / decay)
    ir /= np.max(np.abs(ir)) + 1e-9
    return ((1 - mix) * x + mix * np.convolve(x, ir)[:len(x)]).astype(np.float32)


def build_audio(total, cut_times, reveal_times, vo_path=None, vo_gain=1.0, out="out/audio.wav"):
    n = int(total * SR)
    mix = bed(total) * 0.9
    mix[:] += heartbeat(total, 64, 0.10)

    for ct in cut_times:
        i = int(ct * SR)
        w = noise_hit(0.5, lp=1600, gain=0.055, decay=6.0)
        th = tone(46, 0.45, "sine", 0.10)
        seg = w.copy(); seg[:len(th)] += th
        e = min(n, i + len(seg)); mix[i:e] += seg[:e - i]

    for rt in reveal_times:
        i = int(rt * SR)
        br = tone(36, 3.2, "saw", 0.16) * np.exp(-np.linspace(0, 2.4, int(3.2 * SR)))
        e = min(n, i + len(br)); mix[i:e] += br[:e - i]

    if vo_path and os.path.exists(vo_path):
        import wave as _w
        with _w.open(vo_path) as f:
            sr2 = f.getframerate(); ch = f.getnchannels()
            raw = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        if ch > 1:
            raw = raw.reshape(-1, ch).mean(axis=1)
        if sr2 != SR:
            idx = np.linspace(0, len(raw) - 1, int(len(raw) * SR / sr2))
            raw = np.interp(idx, np.arange(len(raw)), raw).astype(np.float32)
        vo = raw * vo_gain
        # sidechain: نخفض الجو أثناء الكلام
        env = np.abs(vo)
        k = int(0.15 * SR)
        env = np.convolve(env, np.ones(k) / k, mode="same")
        env = env / (np.max(env) + 1e-6)
        duck = 1.0 - 0.55 * np.clip(env * 3, 0, 1)
        out_n = max(len(mix), len(vo))
        mix = np.pad(mix, (0, out_n - len(mix)))
        duck = np.pad(duck, (0, out_n - len(duck)), constant_values=1)
        vo = np.pad(vo, (0, out_n - len(vo)))
        mix = mix * duck + vo
    mix = reverb(mix, mix=0.16)
    mix = np.tanh(mix * 1.15)
    peak = float(np.max(np.abs(mix))) or 1.0
    mix = mix / peak * 0.82
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with wave.open(out, "w") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
    return out


# ───────────────────────── الجدولة ─────────────────────────
CAMERA_BY_ROLE = {
    "hook": ["push", "push"], "guard": ["push", "drift"], "empty": ["pan_r", "pull"],
    "object": ["push", "pan_l"], "reveal": ["push"], "close": ["pull", "drift"],
}


def build_timeline(story):
    shots = []
    rng = random.Random(7)
    for sc in story["scenes"]:
        chunks = phrase_chunks(sc["vo"], max_words=sc.get("chunk", 2))
        plates = sc["plates"]
        cam = CAMERA_BY_ROLE.get(sc.get("role", "close"), ["push", "drift"])
        n = len(chunks)
        per = max(2.0, min(3.4, sc.get("seconds", n * 2.2) / max(1, n)))
        for i, c in enumerate(chunks):
            shots.append({"plate": plates[i % len(plates)],
                          "cam": cam[i % len(cam)],
                          "dur": per, "cap": c,
                          "flash": i == 0, "reveal_shake": sc.get("reveal", False) and i == 0})
    t = 0.0
    for s in shots:
        s["start"] = t; t += s["dur"]
    return shots, t


# ───────────────────────── الرندر ─────────────────────────
def render(story_path, out_path, max_s=60.0, vo_path=None, log=None):
    log = log or (lambda *a: print(*a, flush=True))
    story = json.load(open(story_path, encoding="utf-8"))
    shots, total = build_timeline(story)
    total = min(total, max_s)
    keep, acc = [], 0.0
    for s in shots:
        if acc + s["dur"] > total:
            break
        keep.append(s); acc += s["dur"]
    shots, total = keep, acc

    log(f"[i] {len(shots)} لقطة / {total:.1f}s — متوسط طول اللقطة "
        f"{total/max(1,len(shots)):.2f}s")

    _init_surface()
    plates = {k: load_plate(k) for k in {s["plate"] for s in shots}}
    caps = {}
    for s in shots:
        if s["cap"] not in caps:
            caps[s["cap"]] = caption(s["cap"], size=76, accent=accentize(s["cap"]))

    audio = build_audio(total, [s["start"] for s in shots],
                        [s["start"] for s in shots if s["reveal_shake"]], vo_path, 1.0,
                        "out/audio.wav")
    ff = _ffmpeg()
    cmd = [ff, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", audio, "-af", "alimiter=limit=0.891:level=false",
           "-c:v", "libx264", "-preset", PRESET, "-crf", CRF,
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
           "-movflags", "+faststart", out_path]
    # stderr → ملف لا أنبوب: أنبوب 64KB كان يمتلئ فيوقف ffmpeg (deadlock) عند الرندر الطويل
    errf = open(out_path + ".fflog", "w+")
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                         stderr=errf)
    # طبقة ثابتة (أشرطة + شارة القناة) تُحسب مرة واحدة
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay, "RGBA")
    od.rectangle([0, 0, W, 92], fill=(0, 0, 0, 58))
    od.rectangle([0, H - 118, W, H], fill=(0, 0, 0, 80))
    band = caption("دفتر راوي", size=34, weight="Bold", pad=16)
    overlay.alpha_composite(band, (int(W * 0.5 - band.width / 2), 30))
    oa = overlay.split()[3]

    for si, s in enumerate(shots):
        plate = plates[s["plate"]]
        nf = int(round(s["dur"] * FPS))
        cap_img = caps[s["cap"]]
        for f in range(nf):
            t = f / max(1, nf - 1)
            arr = camera(plate, t, s["cam"])
            arr = grain_and_grade(arr, si * 131, s["start"] + f / FPS)
            if s["flash"] and f < 3:
                arr *= (0.25, 0.55, 0.95)[f]
            if s["reveal_shake"] and f < 6:
                dx = int(math.sin(f * 2.4) * (6 - f) * 2.2)
                arr = np.roll(arr, dx, axis=1)

            img = Image.fromarray(arr.astype(np.uint8)).convert("RGB")
            k = min(1.0, (f + 1) / 4.0)
            sc_ = 0.9 + 0.1 * k
            cc = cap_img.resize((int(cap_img.width * sc_), int(cap_img.height * sc_)), Image.BILINEAR)
            alpha = int(255 * min(1.0, (f + 1) / 2.5))
            m = cc.split()[3].point(lambda a: a * alpha // 255)
            img.paste(cc.convert("RGB"), (max(0, (W - cc.width) // 2), int(H * 0.745)), m)
            img.paste(overlay.convert("RGB"), (0, 0), oa)
            try:
                p.stdin.write(img.tobytes())
            except BrokenPipeError:
                break  # نُنهي الحلقة ونحكم من returncode (كان يرمي خطأً زائفاً بعد ترميز ناجح)
        if si % 6 == 0:
            log(f"    · {si+1}/{len(shots)} {s['plate']}")
    p.stdin.close()
    rc = p.wait()
    errf.close()
    if rc != 0:
        raise RuntimeError(f"ffmpeg rc={rc}: " + _tail(open(out_path + '.fflog'), 1200))
    _rm(out_path + '.fflog')
    size = os.path.getsize(out_path) / 1e6
    log(f"[✓] {out_path} — {size:.1f} MB")
    return out_path, total


def render_timeline(ch: dict, shots: list, total: float, vo_wav: str, out_path: str, log=print):
    """رندر من تايم لاين جاهز (يستخدمه produce.py) — صوت حقيقي + مزاج القناة."""
    plates_needed = {s["plate"] for s in shots}
    _init_surface()
    plates = {k: load_plate(k) for k in plates_needed}
    caps = {}
    for s in shots:
        if s["cap"] not in caps:
            caps[s["cap"]] = caption(s["cap"], size=76, accent=accentize(s["cap"]))

    audio = build_audio(total, [s["start"] for s in shots],
                        [s["start"] for s in shots if s.get("reveal_shake")],
                        vo_wav, 1.0, str(Path(out_path).with_name("audio.wav")))

    ff = _ffmpeg()
    cmd = [ff, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", audio, "-af", "alimiter=limit=0.891:level=false",
           "-c:v", "libx264", "-preset", PRESET, "-crf", CRF,
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
           "-movflags", "+faststart", out_path]
    # stderr → ملف لا أنبوب: أنبوب 64KB كان يمتلئ فيوقف ffmpeg (deadlock) عند الرندر الطويل
    errf = open(out_path + ".fflog", "w+")
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                         stderr=errf)

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay, "RGBA")
    od.rectangle([0, 0, W, 92], fill=(0, 0, 0, 58))
    od.rectangle([0, H - 118, W, H], fill=(0, 0, 0, 80))
    band = caption(ch.get("brand_line", ""), size=34, weight="Bold", pad=16)
    overlay.alpha_composite(band, (int(W * 0.5 - band.width / 2), 30))
    oa = overlay.split()[3]
    accent = tuple(int(ch.get("palette", ["#000", "#e0a040"])[1][i:i+2], 16) for i in (1, 3, 5))
    tl = ImageDraw.Draw(overlay)
    tl.line([(W * 0.42, 108), (W * 0.58, 108)], fill=accent + (170,), width=3)

    for si, s in enumerate(shots):
        plate = plates[s["plate"]]
        nf = int(round(s["dur"] * FPS))
        cap_img = caps[s["cap"]]
        for f in range(nf):
            t = f / max(1, nf - 1)
            arr = camera(plate, t, s["cam"])
            arr = grain_and_grade(arr, si * 131, s["start"] + f / FPS)
            if s.get("flash") and f < 3:
                arr *= (0.25, 0.55, 0.95)[f]
            if s.get("reveal_shake") and f < 6:
                arr = np.roll(arr, int(math.sin(f * 2.4) * (6 - f) * 2.2), axis=1)
            img = Image.fromarray(arr.astype(np.uint8)).convert("RGB")
            k = min(1.0, (f + 1) / 4.0)
            sc_ = 0.9 + 0.1 * k
            cc = cap_img.resize((int(cap_img.width * sc_), int(cap_img.height * sc_)), Image.BILINEAR)
            alpha = int(255 * min(1.0, (f + 1) / 2.5))
            m = cc.split()[3].point(lambda a: a * alpha // 255)
            img.paste(cc.convert("RGB"), (max(0, (W - cc.width) // 2), int(H * 0.745)), m)
            img.paste(overlay.convert("RGB"), (0, 0), oa)
            try:
                p.stdin.write(img.tobytes())
            except BrokenPipeError:
                # ffmpeg أغلق الأنبوب (انتهى أو فشل) — نُكمل للفحص النهائي على returncode
                break
        if si % 8 == 0:
            log(f"    · {si+1}/{len(shots)} {s['plate']}")
    p.stdin.close()
    rc = p.wait()
    errf.close()
    if rc != 0:
        raise RuntimeError(f"ffmpeg rc={rc}: " + _tail(open(out_path + '.fflog'), 1200))
    _rm(out_path + '.fflog')
    log(f"[✓] {out_path} — {os.path.getsize(out_path)/1e6:.1f} MB")
    return out_path


def _tail(fh, n=1200):
    """آخر n حرف من ملف لوج (بدل قراءة أنبوب قد يعلّق)."""
    try:
        if hasattr(fh, "seek"):
            fh.flush(); fh.seek(0)
        return fh.read()[-n:]
    except Exception:
        return ""


def _rm(path):
    try:
        os.remove(path)
    except OSError:
        pass


def _ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


if __name__ == "__main__":
    story = sys.argv[1]
    out = sys.argv[2]
    mx = float(sys.argv[3]) if len(sys.argv) > 3 else 60
    vo = sys.argv[4] if len(sys.argv) > 4 else None
    render(story, out, mx, vo)
