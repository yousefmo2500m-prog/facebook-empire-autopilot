# -*- coding: utf-8 -*-
"""
منسق الإنتاج والنشر التلقائي لإمبراطورية فيسبوك (Facebook Empire Autopilot Orchestrator)
"""

import sys
import argparse
from pathlib import Path

from branding_manifest import MASTER_EMPIRE_CHANNELS
from story_brain import generate_reel_story
from voice_studio import synthesize_narration_audio
from visual_engine import generate_ai_video_clip, fetch_real_stock_video_clip
from cinema_renderer import render_vertical_reel
from publisher_zernio import publish_facebook_reel, list_connected_accounts

OUTPUT_DIR = Path(__file__).resolve().parent / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def execute_channel_pipeline(channel: dict, publish: bool = True) -> dict:
    ch_id = channel["id"]
    ch_name = channel["name"]
    lang = channel["lang"]
    print(f"\n{'='*60}")
    print(f"🎬 [START PIPELINE] Channel: {ch_name} ({ch_id}) | Lang: {lang.upper()}")
    print(f"{'='*60}")

    # 1. Brain: Script & Prompts
    story = generate_reel_story(channel)
    print(f"[✓] Script generated: {story['hook_title']}")

    # 2. Voice Studio
    audio_path = synthesize_narration_audio(story["narration_text"], ch_id, lang=lang)
    print(f"[✓] Narration voice synthesized: {audio_path}")

    # 3. Visual Engine (Real moving video clips)
    video_clips = []
    scenes = story.get("scenes", [])
    temp_dir = OUTPUT_DIR / f"temp_{ch_id}"
    temp_dir.mkdir(parents=True, exist_ok=True)

    for idx, sc in enumerate(scenes):
        print(f"[*] Generating Visual Scene {idx+1}/{len(scenes)}: {sc['visual_prompt'][:50]}...")
        clip_p = temp_dir / f"clip_{idx}.mp4"
        ok = generate_ai_video_clip(sc["visual_prompt"], clip_p, token_index=idx)
        if not ok:
            fetch_real_stock_video_clip(sc["visual_prompt"], clip_p)
        video_clips.append(clip_p)

    # 4. Cinema Renderer: Vertical Reel
    reel_path = render_vertical_reel(
        audio_path=audio_path,
        video_clips=video_clips,
        story=story,
        channel_id=ch_id
    )
    print(f"[✓] Master Reel Rendered: {reel_path}")

    # 5. Publisher (Optional / If connected via Zernio)
    pub_result = None
    if publish:
        accounts = list_connected_accounts()
        target_acc = None
        for acc in accounts:
            acc_name = acc.get("name", "").strip().lower()
            if ch_name.strip().lower() in acc_name or ch_id.lower() in acc_name:
                target_acc = acc
                break
        if target_acc:
            caption = f"{story['hook_title']}\n\n{story['narration_text'][:150]}...\n\n#ريلز #وثائقي #{ch_name.replace(' ', '_')}"
            first_comm = f"🔥 شاهد القصة الكاملة والمصادر في أول تعليق! شاركنا رأيك."
            pub_result = publish_facebook_reel(target_acc["_id"], str(reel_path), caption, first_comm)
        else:
            print(f"[*] Page '{ch_name}' not yet mapped in Zernio accounts. Video saved locally.")

    return {
        "channel": ch_name,
        "reel": str(reel_path),
        "publish_result": pub_result
    }

def main():
    parser = argparse.ArgumentParser(description="Facebook Empire Autopilot Runner")
    parser.add_argument("--channel", type=str, default="01", help="Channel number (01-10) or 'all'")
    parser.add_argument("--no-publish", action="store_true", help="Render video only without publishing")
    args = parser.parse_args()

    channels_to_run = []
    if args.channel.lower() == "all":
        channels_to_run = MASTER_EMPIRE_CHANNELS
    else:
        try:
            idx = int(args.channel) - 1
            if 0 <= idx < len(MASTER_EMPIRE_CHANNELS):
                channels_to_run = [MASTER_EMPIRE_CHANNELS[idx]]
            else:
                print(f"[!] Invalid channel index. Choose 1-{len(MASTER_EMPIRE_CHANNELS)}")
                sys.exit(1)
        except ValueError:
            for ch in MASTER_EMPIRE_CHANNELS:
                if args.channel.lower() in ch["id"].lower() or args.channel in ch["name"]:
                    channels_to_run.append(ch)
            if not channels_to_run:
                print(f"[!] Channel '{args.channel}' not found.")
                sys.exit(1)

    print(f"🚀 Running pipeline for {len(channels_to_run)} channels...")
    for ch in channels_to_run:
        res = execute_channel_pipeline(ch, publish=not args.no_publish)
        print(f"[✓] Finished: {res['channel']}")

if __name__ == "__main__":
    main()
