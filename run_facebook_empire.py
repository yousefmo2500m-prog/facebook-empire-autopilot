# -*- coding: utf-8 -*-
"""
منسق الإنتاج والنشر والمدير الذكي التلقائي V1.0 (Facebook Empire Autopilot Master Runner)
- ينفذ مهام المدير الذكي (الرد على التعليقات + فحص صحة القنوات + تحديث لوحة التحكم).
- يتحقق من استحقاق الفيديو الطويل الوثائقي (16:9) كل 3 أيام بدءاً من اليوم وينتجه وينشره تلقائياً.
- ينتج وينشر الريلز اليومي (9:16) مع تدوير الحسابات والتوكنز.
"""

import sys
import argparse
from pathlib import Path

from branding_manifest import MASTER_EMPIRE_CHANNELS
from story_brain import generate_reel_story
from voice_studio import synthesize_narration_audio
from visual_engine import generate_ai_video_clip, fetch_real_stock_video_clip
from cinema_renderer import render_vertical_reel, render_horizontal_documentary
from publisher_zernio import publish_channel_reel
from facebook_direct_publisher import publish_channel_reel_direct, get_fb_token_for_channel
from smart_director import SmartEmpireDirector

OUTPUT_DIR = Path(__file__).resolve().parent / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def produce_long_documentary(channel: dict, publish: bool = True) -> dict:
    """إنتاج ونشر فيلم وثائقي طويل (16:9) كل 3 أيام مع غلاف استوديو مخصص"""
    ch_id = channel["id"]
    ch_name = channel["name"]
    lang = channel["lang"]

    print(f"\n{'#'*65}")
    print(f"🎬 [3-DAY CADENCE: LONG DOCUMENTARY] Channel: {ch_name} ({ch_id})")
    print(f"{'#'*65}")

    # 1. إعداد القصة المعمقة
    story = generate_reel_story(channel) # يستدعي الهيكل السينمائي المعمق
    doc_title = f"وثائقي: {story['hook_title']}"
    print(f"[✓] Documentary Script Ready: {doc_title}")

    # 2. المشاهد البصرية 16:9
    temp_dir = OUTPUT_DIR / f"temp_{ch_id}_doc"
    temp_dir.mkdir(parents=True, exist_ok=True)

    audio_p = synthesize_narration_audio(story["narration_text"], temp_dir / "doc_audio.mp3", lang=lang)
    print(f"[✓] Narration Synthesized: {audio_p}")
    video_clips = []
    scenes = story.get("scenes", [])
    for idx, sc in enumerate(scenes):
        clip_p = temp_dir / f"hclip_{idx}.mp4"
        ok = generate_ai_video_clip(sc["visual_prompt"], clip_p, is_vertical=False, call_idx=idx)
        if not ok:
            fetch_real_stock_video_clip(sc.get("stock_query", sc["visual_prompt"]), clip_p, is_vertical=False)
        video_clips.append(clip_p)

    # 4. الرندرة العريضة 16:9
    out_mp4 = OUTPUT_DIR / f"{ch_id}_documentary_16x9.mp4"
    render_horizontal_documentary(
        video_clips=video_clips,
        audio_path=audio_p,
        hook_badge=f"وثائقي حصري • {ch_name}",
        scenes=scenes,
        out_mp4=out_mp4,
        work_dir=temp_dir
    )
    print(f"[✓] Master Documentary (16:9) Rendered: {out_mp4}")

    # 5. النشر كفيديو فيسبوك طويل
    pub_res = None
    if publish:
        caption = f"🎬 {doc_title}\n\n{story['narration_text'][:200]}...\n\n#وثائقيات #{ch_name.replace(' ', '_')} #أسرار_العالم"
        pub_res = publish_channel_reel(channel, str(out_mp4), caption)

    return {"status": "success", "file": str(out_mp4), "publish": pub_res}

def execute_channel_pipeline(channel: dict, publish: bool = True) -> dict:
    ch_id = channel["id"]
    ch_name = channel["name"]
    lang = channel["lang"]

    print(f"\n{'='*60}")
    print(f"🎬 [DAILY REEL PIPELINE] Channel: {ch_name} ({ch_id}) | Lang: {lang.upper()}")
    print(f"{'='*60}")

    story = generate_reel_story(channel)
    temp_dir = OUTPUT_DIR / f"temp_{ch_id}"
    temp_dir.mkdir(parents=True, exist_ok=True)
    audio_path = synthesize_narration_audio(story["narration_text"], temp_dir / "audio.mp3", lang=lang)

    video_clips = []
    scenes = story.get("scenes", [])

    for idx, sc in enumerate(scenes):
        clip_p = temp_dir / f"clip_{idx}.mp4"
        ok = generate_ai_video_clip(sc["visual_prompt"], clip_p, is_vertical=False, call_idx=idx)
        if not ok:
            fetch_real_stock_video_clip(sc.get("stock_query", sc["visual_prompt"]), clip_p, is_vertical=False)
        video_clips.append(clip_p)

    out_mp4 = OUTPUT_DIR / f"{ch_id}_reel.mp4"
    render_vertical_reel(
        video_clips=video_clips,
        audio_path=audio_path,
        hook_badge=story.get("hook_badge", f"⚠️ {ch_name}"),
        scenes=scenes,
        out_mp4=out_mp4,
        work_dir=temp_dir
    )
    print(f"[✓] Master Reel Rendered: {out_mp4}")

    pub_result = None
    if publish:
        cliff = story.get("cliffhanger_hook", "تابع القناة ليصلك الجزء القادم فوراً!")
        pinned = story.get("pinned_comment", f"🔥 برأيك لو كنت في الموقف ده.. كنت هتتصرف إزاي؟ اكتب لنا في الكومنتات 👇")
        caption = f"⚠️ {story['hook_title']}\n\n{cliff}\n\n#ريلز #غموض #قصص_واقعية #{ch_name.replace(' ', '_')}"
        first_comm = pinned
        
        # الأولوية الأولى: النشر المباشر عبر Meta Graph API بدون أي وسيط
        if get_fb_token_for_channel(channel):
            print(f"[*] Publishing via Direct Meta Graph API (Official Zero-Intermediary)...")
            pub_result = publish_channel_reel_direct(channel, str(out_mp4), caption, first_comm)
        else:
            print(f"[*] Fallback to Zernio API Publisher...")
            pub_result = publish_channel_reel(channel, str(out_mp4), caption, first_comm)

    return {
        "channel": ch_name,
        "reel": str(out_mp4),
        "publish_result": pub_result
    }

def main():
    parser = argparse.ArgumentParser(description="Facebook Empire Autopilot Runner")
    parser.add_argument("--channel", type=str, default="01", help="Channel number (01-10) or 'all'")
    parser.add_argument("--no-publish", action="store_true", help="Render video only without publishing")
    args = parser.parse_args()

    # 1. تشغيل المدير الذكي (الرد التلقائي على التعليقات + تحديث التقارير)
    director = SmartEmpireDirector()
    director.auto_reply_to_comments()

    # 2. فحص استحقاق الفيديو الطويل (كل 3 أيام بدءاً من اليوم)
    is_doc_due, doc_target_ch = director.check_is_long_video_due()
    if is_doc_due and not args.no_publish:
        print(f"\n🚀 [CADENCE TRIGGER] Producing 3-day Long Documentary for {doc_target_ch['name']}...")
        produce_long_documentary(doc_target_ch, publish=not args.no_publish)
        director.record_long_video_published()

    # 3. إنتاج الريلز اليومي للقنوات المطلوبة
    channels_to_run = []
    if args.channel.lower() == "all":
        channels_to_run = MASTER_EMPIRE_CHANNELS
    else:
        try:
            idx = int(args.channel) - 1
            if 0 <= idx < len(MASTER_EMPIRE_CHANNELS):
                channels_to_run = [MASTER_EMPIRE_CHANNELS[idx]]
            else:
                channels_to_run = [MASTER_EMPIRE_CHANNELS[0]]
        except ValueError:
            for ch in MASTER_EMPIRE_CHANNELS:
                if args.channel.lower() in ch["id"].lower() or args.channel in ch["name"]:
                    channels_to_run.append(ch)

    print(f"\n🚀 Running daily reels pipeline for {len(channels_to_run)} channels...")
    for ch in channels_to_run:
        res = execute_channel_pipeline(ch, publish=not args.no_publish)
        print(f"[✓] Finished daily reel: {res['channel']}")

    # 4. تحديث التقرير النهائي
    director.generate_dashboard_report()

if __name__ == "__main__":
    main()
