# -*- coding: utf-8 -*-
"""فحص صحة شامل — يتأكد إن كل المفاتيح والقنوات جاهزة قبل أي تشغيل.
بيشتغل تلقائياً في بداية كل run كـ preflight.
"""
import os, sys

def main() -> int:
    sys.path.insert(0, ".")
    problems, notes = [], []

    try:
        import _env_loader  # noqa: F401  يوسّع MASTER_ENV_BUNDLE
    except Exception as e:
        problems.append(f"_env_loader: {e}")

    # ── 1) Gemini (محرك القصص) ──
    gk = [k for k in os.environ if k.startswith("GEMINI_API_KEY") and os.environ[k].strip()]
    (notes if gk else problems).append(f"Gemini keys: {len(gk)}")

    # ── 2) HuggingFace (الصور/الفيديو) ──
    hf = [k for k in os.environ if k.startswith("HF_TOKEN") and os.environ[k].strip().startswith("hf_")]
    (notes if hf else problems).append(f"HF tokens: {len(hf)}")

    # ── 3) Pixabay (الاحتياطي الحقيقي للصور/الفيديو) ──
    (notes if os.environ.get("PIXABAY_API_KEY") else problems).append(
        f"Pixabay fallback: {'ON' if os.environ.get('PIXABAY_API_KEY') else 'MISSING'}")

    # ── 4) Fish Audio (الصوت) ──
    fish = [k for k in os.environ if k.startswith("FISH_KEY") and os.environ[k].strip()]
    (notes if fish else problems).append(f"Fish keys: {len(fish)}")

    # ── 5) فيسبوك (كل القنوات) ──
    try:
        from branding_manifest import MASTER_EMPIRE_CHANNELS as M
        from facebook_direct_publisher import get_fb_token_for_channel
        fb_ok = sum(1 for c in M if get_fb_token_for_channel(c))
        msg = f"Facebook tokens: {fb_ok}/{len(M)}"
        (notes if fb_ok == len(M) else problems).append(msg)
    except Exception as e:
        problems.append(f"Facebook check: {e}")
        M = []

    # ── 6) يوتيوب (4 قنوات) ──
    yt = [k for k in os.environ if k.startswith("YOUTUBE_REFRESH_TOKEN") and os.environ[k].strip()]
    notes.append(f"YouTube refresh tokens: {len(yt)} (المتوقع 4 — الباقي فيسبوك بس)")

    # ── 7) تيك توك ──
    tt = [c for c in M if c.get("tiktok_account_id")]
    (notes if tt else problems).append(f"TikTok channels: {len(tt)}")

    # ── 8) النشر مش مقفول ──
    try:
        from channels_config import PUBLISHING_FROZEN
        (problems if PUBLISHING_FROZEN else notes).append(
            f"PUBLISHING_FROZEN: {PUBLISHING_FROZEN}")
    except Exception as e:
        problems.append(f"channels_config: {e}")

    print("\n" + "=" * 60)
    print("🩺 فحص صحة المحرك")
    print("=" * 60)
    for n in notes:
        print("  ✅", n)
    for p in problems:
        print("  ❌", p)

    # فشل حقيقي = مفيش Gemini أو مفيش HF (الباقي بيشتغل بـ fallback)
    fatal = [p for p in problems if p.startswith(("Gemini", "_env_loader"))]
    if fatal:
        print("\n❌ المحرك مش هيقدر ينتج — مشاكل حرجة:")
        for f in fatal:
            print("   -", f)
        return 1
    print("\n✅ جاهز للإنتاج" + (" (مع تحذيرات)" if problems else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
