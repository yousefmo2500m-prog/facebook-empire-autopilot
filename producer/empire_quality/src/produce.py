# -*- coding: utf-8 -*-
"""
PRODUCER v1.0 — خط إنتاج كامل لقناة واحدة (صوت حقيقي + لقطات + رندر + حزمة نشر)
لا يحتاج أي مفتاح API: يستخدم edge-tts (مجاني) للأصوات + لقطات سينمائية محلية.

الاستخدام:
  python3 src/produce.py <channel_id> <story.json> <out.mp4> [max_seconds]

ما يفعله:
  1) يقرأ هوية القناة (طاقم الأصوات/السرعة/الطبقة/الـEQ/اللقطات) من config/channels.json
  2) يقسّم كل مشهد إلى أصوات حسب cast_order (متعدد الشخصيات تلقائياً)
  3) يولّد ملف صوت واحد بترتيب المشاهد + وقفات درامية
  4) يطبّق بصمة صوت القناة (pitch + EQ + loudnorm)
  5) يجلب المدة الحقيقية لكل مشهد → يبني التايم لاين (قطع 2–3.4ث)
  6) يرندر الفيديو بكابشن عربي صحيح ومتزامن مع الصوت
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import render_engine as RE  # noqa: E402

CFG = json.loads((ROOT / "config" / "channels.json").read_text(encoding="utf-8"))
WORK = ROOT / "out" / "work"
SR = 44100


# ───────────────────────── صوت ─────────────────────────
def _ff() -> str:
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


async def _tts(text: str, voice: str, rate: str, pitch: str, out: Path, tries: int = 4):
    import edge_tts
    for i in range(tries):
        try:
            c = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
            await c.save(str(out))
            if out.exists() and out.stat().st_size > 1200:
                return True
        except Exception:
            await asyncio.sleep(1.2 + i)
    return False


def dur_of(path: Path) -> float:
    p = subprocess.run([_ff(), "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.?\d*)", p.stderr)
    return (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) if m else 0.0


def make_voice_track(ch: Dict[str, Any], story: Dict[str, Any], log=None) -> Path:
    log = log or (lambda *a: print(*a, flush=True))
    """يولّد صوت الحلقة كاملة بأدوار متعددة ويُعيد مسار wav + مدة كل مشهد."""
    WORK.mkdir(parents=True, exist_ok=True)
    cast, order = ch["cast"], ch["cast_order"]
    parts: List[Path] = []
    durs: List[float] = []

    for i, sc in enumerate(story["scenes"]):
        alias = {"elder_guard": "elder", "child": "hero", "narrator": "narrator"}
        role = alias.get(str(sc.get("speaker")), sc.get("speaker")) or order[i % len(order)]
        if role not in cast:
            role = "narrator"
        vc = cast[role]
        out = WORK / f"{story['id']}_s{i:02d}_{role}.mp3"
        ok = asyncio.run(_tts(sc["vo"], vc["voice"], vc.get("rate", "+0%"),
                              vc.get("pitch", "+0Hz"), out))
        if not ok:
            log(f"    [!] فشل صوت مشهد {i+1} — إعادة محاولة بصوت الراوي")
            ok = asyncio.run(_tts(sc["vo"], cast["narrator"]["voice"], "+0%", "+0Hz", out))
        d = dur_of(out)
        durs.append(round(d, 2))
        log(f"    · مشهد {i+1:02d} [{role:8s}] {d:5.2f}s  {sc['vo'][:42]}…")
        parts.append(out)

    # تجميع: وقفة 0.35s بين المشاهد، و0.8s قبل الكشف
    silence = WORK / "_gap.mp3"
    subprocess.run([_ff(), "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                    "-t", "0.35", "-c:a", "libmp3lame", str(silence)],
                   capture_output=True)
    lst = WORK / f"{story['id']}_concat.txt"
    with open(lst, "w", encoding="utf-8") as f:
        for p in parts:
            f.write(f"file '{p}'\nfile '{silence}'\n")
    raw = WORK / f"{story['id']}_vo_raw.mp3"
    subprocess.run([_ff(), "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c:a", "libmp3lame", "-b:a", "192k", str(raw)], capture_output=True)

    # بصمة صوت القناة
    mix = ch.get("mix", {})
    eq = CFG["mix_presets"].get(mix.get("eq", ""), "")
    p = float(mix.get("pitch_hz", 0))
    ratio = 1.0 + p / 400.0
    chain = "aresample=44100"
    if abs(ratio - 1) > 0.001:
        chain += f",asetrate=44100*{ratio:.4f},aresample=44100,atempo={1/ratio:.4f}"
    if eq:
        chain += "," + eq
    chain += ",acompressor=threshold=-18dB:ratio=2.4:attack=12:release=170,loudnorm=I=-16:TP=-1.5:LRA=9"
    vo_wav = WORK / f"{story['id']}_vo.wav"
    subprocess.run([_ff(), "-y", "-i", str(raw), "-af", chain, "-ar", "44100", "-ac", "1", str(vo_wav)],
                   capture_output=True)
    total = dur_of(vo_wav)
    log(f"    [✓] الصوت: {total:.1f}s · {len(parts)} مشهد · "
        f"{len({s.get('speaker') or order[i % len(order)] for i, s in enumerate(story['scenes'])})} صوت")
    return vo_wav, durs


# ───────────────────────── تايم لاين ─────────────────────────
def build_timeline(ch: Dict[str, Any], story: Dict[str, Any], durs: List[float]):
    """يحوّل كل مشهد إلى لقطات 2–3.4 ثانية بكابشن مقسّم، متزامنة مع مدة الصوت الفعلية."""
    plates = ch["plates"]
    shots: List[Dict[str, Any]] = []
    t = 0.0
    for i, (sc, d) in enumerate(zip(story["scenes"], durs)):
        d = max(2.5, d + 0.35)
        chunks = RE.phrase_chunks(sc["vo"], max_words=sc.get("chunk", 3))
        n = max(1, len(chunks))
        per = max(2.0, min(3.4, d / n))
        pl = sc.get("plates") or [plates[i % len(plates)]]
        for k, c in enumerate(chunks):
            shots.append({
                "plate": pl[k % len(pl)],
                "cam": ["push", "drift", "pan_r", "pull", "pan_l"][(i + k) % 5],
                "dur": per, "cap": c, "start": t,
                "flash": k == 0,
                "reveal_shake": bool(sc.get("reveal")) and k == 0,
            })
            t += per
    return shots, t


# ───────────────────────── رندر ─────────────────────────
def produce(channel_id: str, story_path: str, out_path: str, vo: str | None = None,
            log=None) -> Dict[str, Any]:
    log = log or (lambda *a: print(*a, flush=True))
    ch = CFG["channels"][channel_id]
    story = json.loads(Path(story_path).read_text(encoding="utf-8"))

    log(f"\n{'='*62}\n🎬 {ch['name']} — {story['hook']}\n{'='*62}")
    log("[1] توليد الأصوات (متعدد الشخصيات)")
    vo_wav, durs = make_voice_track(ch, story, log)

    log("[2] بناء التايم لاين")
    shots, total = build_timeline(ch, story, durs)
    log(f"    {len(shots)} لقطة · {total:.1f}s · متوسط {total/len(shots):.2f}s")

    log("[3] الرندر")
    out = RE.render_timeline(ch, shots, total, str(vo_wav), out_path, log=log)
    return {"channel": ch["name"], "out": out, "seconds": round(total, 1),
            "shots": len(shots), "scenes": len(story["scenes"]),
            "voices": sorted({s.get("speaker") or "narrator" for s in story["scenes"]})}


if __name__ == "__main__":
    cid = sys.argv[1]
    sp = sys.argv[2]
    op = sys.argv[3]
    info = produce(cid, sp, op)
    print(json.dumps(info, ensure_ascii=False, indent=2))
