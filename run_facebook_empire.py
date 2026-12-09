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
from voice_studio import synthesize_narration_audio, synthesize_story_scenes_audio
from visual_engine import generate_ai_video_clip, fetch_real_stock_video_clip
from cinema_renderer import render_vertical_reel, render_horizontal_documentary
from direct_empire_publisher import publish_empire_content_direct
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

    # 2. التمثيل الصوتي المتعدد الشخصيات والمشاهد البصرية 16:9
    temp_dir = OUTPUT_DIR / f"temp_{ch_id}_doc"
    temp_dir.mkdir(parents=True, exist_ok=True)
    scenes = story.get("scenes", [])

    audio_p = synthesize_story_scenes_audio(scenes, temp_dir, temp_dir / "doc_audio.mp3", lang=lang, channel_id=ch_id)
    print(f"[✓] Multi-Character Narration Synthesized: {audio_p}")
    video_clips = []
    for idx, sc in enumerate(scenes):
        clip_p = temp_dir / f"hclip_{idx}.mp4"
        sc_dur = float(sc.get("audio_duration", 4.5))
        ok = generate_ai_video_clip(sc["visual_prompt"], clip_p, is_vertical=False, duration_sec=sc_dur, call_idx=idx)
        if not ok:
            fetch_real_stock_video_clip(sc.get("stock_query", sc["visual_prompt"]), clip_p, is_vertical=False, duration_sec=sc_dur, call_idx=idx)
        video_clips.append(clip_p)

    # 4. الرندرة العريضة 16:9
    out_mp4 = OUTPUT_DIR / f"{ch_id}_documentary_16x9.mp4"
    render_horizontal_documentary(
        video_clips=video_clips,
        audio_path=audio_p,
        hook_badge=f"وثائقي حصري • {ch_name}",
        scenes=scenes,
        out_mp4=out_mp4,
        work_dir=temp_dir,
        channel_slug=channel.get('slug', 'ch7_aldalil_alakhir')
    )
    print(f"[✓] Master Documentary (16:9) Rendered: {out_mp4}")

    # 5. النشر المباشر الموحد للوثائقي الطويل (16:9) بدون وسيط خارجي
    pub_res = None
    if publish:
        best_doc_thumb = None
        try:
            from packaging_council import render_ab_thumbnail_candidates
            pkg_b = story.get("packaging_bundle") or {}
            cands = render_ab_thumbnail_candidates(out_mp4, pkg_b, temp_dir)
            if cands:
                best_doc_thumb = Path(cands[0]["thumbnail_path"])
        except Exception:
            pass
        desc = f"{story['narration_text'][:300]}...\n\n#وثائقيات #{ch_name.replace(' ', '_')} #أسرار_العالم"
        tags = ["documentary", "history", "mystery", ch_name.replace(' ', '_')]
        pub_res = publish_empire_content_direct(
            channel_info=channel,
            video_path=out_mp4,
            title=doc_title,
            description=desc,
            tags=tags,
            is_long_video=True,
            thumbnail_path=best_doc_thumb,
            first_comment=f"🔥 اكتب رأيك في التعليقات واشترك بالقناة لمتابعة السلسلة الوثائقية القادمة!"
        )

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
    scenes = story.get("scenes", [])
    audio_path = synthesize_story_scenes_audio(scenes, temp_dir, temp_dir / "audio.mp3", lang=lang, channel_id=ch_id)

    from concurrent.futures import ThreadPoolExecutor

    def _gen_one_scene_clip(idx_sc):
        idx, sc = idx_sc
        clip_p = temp_dir / f"clip_{idx:02d}.mp4"
        sc_dur = float(sc.get("audio_duration", 4.8))
        ok = generate_ai_video_clip(sc["visual_prompt"], clip_p, is_vertical=True, duration_sec=sc_dur, call_idx=idx)
        if not ok:
            fetch_real_stock_video_clip(sc.get("stock_query", sc["visual_prompt"]), clip_p, is_vertical=True, duration_sec=sc_dur, call_idx=idx)
        return idx, clip_p

    clip_map = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for idx, clip_p in pool.map(_gen_one_scene_clip, list(enumerate(scenes))):
            clip_map[idx] = clip_p
    video_clips = [clip_map[i] for i in range(len(scenes))]

    out_mp4 = OUTPUT_DIR / f"{ch_id}_reel.mp4"
    pkg_bundle_pre = story.get("packaging_bundle") or {}
    hook_3w_pre = str(pkg_bundle_pre.get("winner_thumb_3words") or story.get("hook_title", "")[:22]).strip()
    render_vertical_reel(
        video_clips=video_clips,
        audio_path=audio_path,
        hook_badge=story.get("hook_badge", f"⚠️ {ch_name}"),
        scenes=scenes,
        out_mp4=out_mp4,
        work_dir=temp_dir,
        channel_slug=channel.get('slug', 'ch7_aldalil_alakhir'),
        hook_3words=hook_3w_pre
    )
    print(f"[✓] Master Reel Rendered: {out_mp4}")

    pub_result = None
    if publish:
        # بوابة فحص الجودة الإلزامية قبل النشر (Pre-Publish Quality Gate)
        if not out_mp4.exists() or out_mp4.stat().st_size < 2_000_000:
            raise RuntimeError(f"[QUALITY GATE BLOCKED] Video {out_mp4} failed size check (<2MB); aborting publish.")

        # تحديث سجل الحلقات في الخلفية بدون إجبار الفيديوهات المستقلة على كتابة (الموسم 1 • الحلقة 1) في العنوان
        import json
        reg_path = Path(__file__).resolve().parent / "corporate_reports" / "seasons_partitions_playlists_registry.json"
        is_en = (lang.lower() == "en")
        ch_slug = channel.get("slug", ch_id)
        is_serialized_drama = ch_slug in ("ch2_bayn_alawalim", "ch9_between_worlds_en")
        playlist_name = (channel.get("playlists") or (["Official Series"] if is_en else ["السلسلة الرسمية"]))[0]
        partition_name = (channel.get("partitions") or (["Main Vault"] if is_en else ["القسم الرئيسي"]))[0]
        e_num = 1
        if reg_path.exists():
            try:
                reg_data = json.loads(reg_path.read_text(encoding="utf-8"))
                ch_reg = reg_data.get("channels", {}).get(ch_slug, {})
                e_num = int(ch_reg.get("current_episode_number", 1))
                ch_reg["current_episode_number"] = e_num + 1
                reg_data.setdefault("channels", {})[ch_slug] = ch_reg
                reg_path.write_text(json.dumps(reg_data, ensure_ascii=False, indent=2), encoding="utf-8")
            except Exception as e:
                print(f"[!] Season registry update warning: {e}")

        # القنوات الـ 12 المستقلة تنشر كل فيديو كقصة مستقلة كاملة بدون "الموسم 1 الحلقة 1" حتى لا ينفر المشاهد الجديد في الخوارزمية
        clean_title = story['hook_title']
        full_narration = " ".join(str(s.get("dialogue", "")).strip() for s in scenes if s.get("dialogue"))
        # بناء فصول زمنية تلقائية (Chapters 00:00) لوصف اليوتيوب وفق القسم 8-هـ من الدليل الشامل
        t_cursor = 0
        chapters_lines = []
        for s_idx, sc in enumerate(scenes[:5]):
            mm = int(t_cursor) // 60
            ss = int(t_cursor) % 60
            ch_label = str(sc.get("caption", sc.get("speaker", f"Part {s_idx+1}"))).strip()[:38]
            chapters_lines.append(f"{mm:02d}:{ss:02d} {ch_label}")
            t_cursor += float(sc.get("audio_duration", 8.0))
        chapters_block = "\n".join(chapters_lines) if chapters_lines else "00:00 البداية والصدمة الأولى"

        if is_en:
            cliff = story.get("cliffhanger_hook", "If this mystery gripped you, hit Like so it reaches others and Subscribe for a new case every night at 8 PM!")
            pinned = story.get("pinned_comment", "🔥 Team A or Team B: If you were in their shoes at that exact moment, would you open that door and face the truth or walk away? Write your full analysis below 👇")
            caption = f"{clean_title}\n\n{cliff}\n\n#Reels #Mystery #{ch_name.replace(' ', '_')}"
            yt_seo_desc = (
                f"{clean_title} — {cliff}\n\n"
                f"In this episode of {ch_name}, we uncover the full story and hidden details behind one of the most gripping mysteries: "
                f"{full_narration[:650]}...\n\n"
                f"⏱️ Chapters & Key Moments:\n{chapters_block}\n\n"
                f"🔔 If you found this story intriguing, hit LIKE so the algorithm shares it with fellow mystery lovers, and SUBSCRIBE to {ch_name} for a brand-new investigation every day at 8:00 PM!\n\n"
                f"#Shorts #Mystery #{ch_name.replace(' ', '_')}"
            )
            tags = [
                ch_name, "mystery stories", "true crime", "unsolved mysteries",
                "plot twist", "documentary shorts", "storytime"
            ]
        else:
            cliff = story.get("cliffhanger_hook", "لو القصة شدتك اعمل لايك عشان توصل لغيرك واشترك في القناة لأن عندنا قضية وسر جديد كل يوم الساعة 8 مساءً!")
            pinned = story.get("pinned_comment", "🔥 إنت مع الفريق الأول ولا التاني؟ لو كنت مكانه في اللحظة دي.. كنت هتفتح الباب وتواجه الحقيقة ولا تبلغ وتنسحب؟ اكتب تحليلك الكامل في التعليقات 👇")
            caption = f"{clean_title}\n\n{cliff}\n\n#ريلز #غموض #{ch_name.replace(' ', '_')}"
            yt_seo_desc = (
                f"{clean_title} — {cliff}\n\n"
                f"في هذه الحلقة الحصرية من قناة «{ch_name}» نكشف تفاصيل القصة الكاملة والأسرار الخفية وراء هذا اللغز المثير: "
                f"{full_narration[:650]}...\n\n"
                f"⏱️ الفصول ومحطات القصة:\n{chapters_block}\n\n"
                f"🔔 لو القصة عجبتك اضغط إعجاب (لايك) عشان خوارزمية يوتيوب توصل الفيديو لغيرك، واشترك في قناة «{ch_name}» لأننا ننشر قصة وتحقيقاً جديداً كل يوم الساعة 8:00 مساءً بتوقيت مصر!\n\n"
                f"#Shorts #غموض #{ch_name.replace(' ', '_')}"
            )
            tags = [
                ch_name, "قصص غموض", "قصص واقعية", "تحقيقات",
                "ألغاز محيرة", "وثائقي قصير", "أسرار خفية"
            ]
        first_comm = pinned

        # توليد وفحص الـ 3 صور مصغرة المتنافسة (Variant A, B, C) من أول 30 ثانية في الفيديو واختيار الأعلى تبايناً ووضوحاً
        best_thumb_path = None
        ab_candidates = []
        try:
            from packaging_council import render_ab_thumbnail_candidates, register_ab_experiment
            pkg_bundle = story.get("packaging_bundle") or {}
            ab_candidates = render_ab_thumbnail_candidates(out_mp4, pkg_bundle, temp_dir)
            if ab_candidates:
                best_thumb_path = Path(ab_candidates[0]["thumbnail_path"])
        except Exception as e:
            print(f"[!] A/B/C Thumbnail Lab warning: {e}")

        # النشر والجدولة الموحدة لفيسبوك، يوتيوب، وتيك توك بدون أي وسيط خارجي
        pub_result = publish_empire_content_direct(
            channel_info=channel,
            video_path=out_mp4,
            title=clean_title,
            description=caption,
            tags=tags,
            is_long_video=False,
            thumbnail_path=best_thumb_path,
            first_comment=first_comm,
            youtube_seo_description=yt_seo_desc
        )

        try:
            from packaging_council import register_ab_experiment
            yt_vid_id = ((pub_result or {}).get("platforms", {}).get("youtube") or {}).get("video_id")
            register_ab_experiment(channel, yt_vid_id, story.get("packaging_bundle") or {}, ab_candidates)
        except Exception:
            pass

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

    # 1. تشغيل المدير الذكي (الرد التلقائي على التعليقات + معالجة التعديلات الجراحية + تحليل المنافسين والفيديوهات وتحديث القديم والمجدول والجديد)
    director = SmartEmpireDirector()
    director.auto_reply_to_comments()
    try:
        from autonomous_studio_intelligence import run_autonomous_owner_intelligence_cycle
        run_autonomous_owner_intelligence_cycle()
    except Exception as e:
        print(f"[!] Autonomous intelligence cycle warning: {e}")
    try:
        from video_editor_engine import process_pending_video_edits
        process_pending_video_edits()
    except Exception as e:
        print(f"[!] Video edit queue check warning: {e}")

    # 2. إنتاج الريلز اليومي للـ 14 قناة بالكامل بنظام الأزواج المتزامنة (7 أزواج = كل جوز عربي + إنجليزي مع بعض)
    ar_channels = [c for c in MASTER_EMPIRE_CHANNELS if c.get("lang") == "ar"]
    en_by_pair = {c.get("pair_id"): c for c in MASTER_EMPIRE_CHANNELS if c.get("lang") == "en"}

    pairs_to_run = []
    if args.channel.lower() in ("all", "all_14", "pairs"):
        for ar_ch in ar_channels:
            pid = ar_ch.get("pair_id")
            en_ch = en_by_pair.get(pid)
            pairs_to_run.append((pid, ar_ch, en_ch))
    else:
        # إذا تم تحديد رقم قناة أو زوج معين، يتم تشغيل الزوج الكامل (العربي + الإنجليزي معاً)
        target_ch = None
        try:
            idx = int(args.channel) - 1
            if 0 <= idx < len(MASTER_EMPIRE_CHANNELS):
                target_ch = MASTER_EMPIRE_CHANNELS[idx]
        except ValueError:
            for ch in MASTER_EMPIRE_CHANNELS:
                if args.channel.lower() in ch["id"].lower() or args.channel.lower() in ch.get("slug", "").lower() or args.channel in ch["name"]:
                    target_ch = ch
                    break
        if target_ch:
            pid = target_ch.get("pair_id", 1)
            ar_ch = next((c for c in ar_channels if c.get("pair_id") == pid), target_ch)
            en_ch = en_by_pair.get(pid)
            pairs_to_run.append((pid, ar_ch, en_ch))

    print(f"\n🚀 Running Synchronized 14-Channel Twin-Pair Pipeline ({len(pairs_to_run)} Twin Pairs = {len(pairs_to_run)*2} Channels)...")
    for pid, ar_ch, en_ch in pairs_to_run:
        print(f"\n{'*'*70}")
        print(f"🔗 [TWIN PAIR #{pid}] {ar_ch['name']} (AR)  <===>  {en_ch['name'] if en_ch else 'N/A'} (EN)")
        print(f"{'*'*70}")
        try:
            res_ar = execute_channel_pipeline(ar_ch, publish=not args.no_publish)
            print(f"[✓] Finished Pair #{pid} (Arabic): {res_ar['channel']}")
        except Exception as e:
            print(f"[!] Error in Pair #{pid} (Arabic {ar_ch['name']}): {e}")
        if en_ch:
            try:
                res_en = execute_channel_pipeline(en_ch, publish=not args.no_publish)
                print(f"[✓] Finished Pair #{pid} (English): {res_en['channel']}")
            except Exception as e:
                print(f"[!] Error in Pair #{pid} (English {en_ch['name']}): {e}")

    # 3. فحص استحقاق الفيديو الطويل الإضافي (كل 3 أيام) بعد انتهاء الأزواج اليومية
    try:
        is_doc_due, doc_target_ch = director.check_is_long_video_due()
        if is_doc_due and not args.no_publish and str(args.channel).lower() in ("all", "01", "1"):
            print(f"\n🚀 [CADENCE TRIGGER] Producing 3-day Long Documentary for {doc_target_ch['name']}...")
            produce_long_documentary(doc_target_ch, publish=not args.no_publish)
            director.record_long_video_published()
    except Exception as e:
        print(f"[!] Long documentary cadence warning: {e}")

    # 4. تحديث التقرير النهائي
    director.generate_dashboard_report()

if __name__ == "__main__":
    main()
