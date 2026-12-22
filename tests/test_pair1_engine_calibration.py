from __future__ import annotations

import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import inspiration_policy
import pair1_long_motion
import visual_engine
import cinema_renderer
import pair1_timing
import story_brain


class Pair1StyleCalibrationTests(unittest.TestCase):
    def setUp(self):
        self.old = {k: os.environ.get(k) for k in ("EQ_PAIR_NUM", "EMPIRE_PAIR_ID")}
        os.environ["EQ_PAIR_NUM"] = "01"
        os.environ["EMPIRE_PAIR_ID"] = "1"

    def tearDown(self):
        for key, value in self.old.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def test_pair1_twins_share_natural_style_anchor(self):
        ar = visual_engine.default_style_anchor("ch1_serdab_alasateer", "topic", "ar")
        en = visual_engine.default_style_anchor("ch8_mythic_vault_en", "topic", "en")
        self.assertEqual(ar, en)
        self.assertIn("true-to-life", ar)
        self.assertIn("moderate natural contrast", ar)
        self.assertNotIn("midnight-blue", ar.lower())
        self.assertNotIn("emerald-teal", ar.lower())
        self.assertIn("no global cyan/blue", ar.lower())

    def test_unverified_camera_recipe_is_not_injected(self):
        channel = {"pair_id": 1, "slug": "ch1_serdab_alasateer", "name": "سرداب الأساطير"}
        self.assertEqual(inspiration_policy.shot_recipe_text(channel), "")
        visual = inspiration_policy.visual_terms(channel)
        self.assertIn("طبيعي", visual.lower())
        self.assertNotIn("dolly", visual.lower())
        self.assertNotIn("orbit", visual.lower())
        self.assertNotIn("midnight-blue", visual.lower())

    def test_opening_pattern_uses_observation_without_hardcoding_artifact(self):
        channel = {"pair_id": 1, "slug": "ch1_serdab_alasateer", "name": "سرداب الأساطير"}
        guidance = inspiration_policy.inspiration_guidance(channel)
        self.assertIn("أول ثانيتين/ثلاث", guidance)
        self.assertIn("مقتطف", guidance)
        self.assertIn("لا نفرض قرصاً", guidance)
        self.assertNotIn("حوّل القرص", guidance)

    def test_capacity_refusals_are_detected_but_network_timeout_is_not(self):
        self.assertTrue(visual_engine._is_quota_refusal("No GPU was available"))
        self.assertTrue(visual_engine._is_quota_refusal("HTTP 429 Too Many Requests"))
        self.assertTrue(visual_engine._is_quota_refusal("ZeroGPU quota exceeded"))
        self.assertFalse(visual_engine._is_quota_refusal("temporary DNS timeout"))

    def test_pair1_short_filter_is_native_full_frame_vertical_and_never_retimes(self):
        filt = cinema_renderer._pair1_blur_panel_filter().lower()
        self.assertIn("1080:1920", filt)
        self.assertNotIn("boxblur", filt)
        self.assertNotIn("1080:608", filt)
        self.assertNotIn("setpts", filt)
        self.assertNotIn("stream_loop", filt)
        self.assertEqual(cinema_renderer._source_loop_args(pair1=True), [])
        self.assertEqual(cinema_renderer._source_loop_args(pair1=False), ["-stream_loop", "-1"])

    def test_pair1_renderer_has_no_default_story_time_cap(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("EQ_PAIR1_SHORT_MAX_SEC", None)
            os.environ.pop("EQ_PAIR1_SHORT_MIN_SEC", None)
            self.assertTrue(cinema_renderer._pair1_short_duration_ok(75.43))
            self.assertTrue(cinema_renderer._pair1_short_duration_ok(90.01))
            self.assertTrue(cinema_renderer._pair1_short_duration_ok(240.0, final_render=True))
        with patch.dict(os.environ, {"EQ_PAIR1_SHORT_MIN_SEC": "1.0", "EQ_PAIR1_SHORT_MAX_SEC": "90.0"}):
            self.assertFalse(cinema_renderer._pair1_short_duration_ok(90.01))

    def test_scene_timing_resolves_both_positive_and_negative_drift_to_master(self):
        scenes = [{"audio_duration": 4.23}, {"audio_duration": 5.17}, {"audio_duration": 6.1}]
        for total in (15.75, 14.5):
            timings = cinema_renderer._resolve_scene_timings(scenes, total)
            self.assertAlmostEqual(sum(item["dur"] for item in timings), total, places=6)
            self.assertAlmostEqual(timings[-1]["end"], total, places=6)
            self.assertAlmostEqual(timings[0]["start"], 0.0, places=6)

    def test_pair1_coverage_report_lists_all_short_clips_against_exact_audio_timing(self):
        clips = [Path("scene_01.mp4"), Path("scene_02.mp4")]
        scenes = [{"audio_duration": 4.43}, {"audio_duration": 5.10}]
        timings, available, problems = cinema_renderer._pair1_motion_coverage_report(
            clips, scenes, total_dur=9.53,
            duration_reader=lambda path: {"scene_01.mp4": 4.23, "scene_02.mp4": 4.90}[path.name],
        )
        self.assertEqual(len(timings), 2)
        self.assertEqual(available, [4.23, 4.90])
        self.assertEqual(len(problems), 2)
        self.assertIn("scene 1: motion 4.23s / narration 4.43s", problems[0])
        self.assertIn("scene 2: motion 4.90s / narration 5.10s", problems[1])

    def test_pair1_shared_motion_targets_cover_longer_measured_twin_scene_and_both_renders(self):
        ar_scenes = [{"audio_duration": 4.0}, {"audio_duration": 6.0}]
        en_scenes = [{"audio_duration": 8.0}, {"audio_duration": 3.0}]
        targets = pair1_timing.pair1_shared_scene_durations(
            ar_scenes, 10.0, en_scenes, 12.0,
        )
        self.assertAlmostEqual(targets[0], 8.0 * 12.0 / 11.0, places=6)
        self.assertAlmostEqual(targets[1], 6.0, places=6)

        clips = [Path("shared_01.mp4"), Path("shared_02.mp4")]
        measured_clips = {clips[0].name: targets[0] + 0.4, clips[1].name: targets[1] + 0.4}
        for scenes, total in ((ar_scenes, 10.0), (en_scenes, 12.0)):
            timings, _, problems = cinema_renderer._pair1_motion_coverage_report(
                clips, scenes, total,
                duration_reader=lambda path: measured_clips[path.name],
                tolerance_sec=0.0,
            )
            self.assertEqual(problems, [])
            self.assertTrue(all(measured_clips[p.name] >= t["dur"] for p, t in zip(clips, timings)))

    def test_pair1_shared_motion_timing_rejects_invalid_audio_instead_of_guessing(self):
        with self.assertRaisesRegex(ValueError, "same non-zero scene count"):
            pair1_timing.pair1_shared_scene_durations([{"audio_duration": 1.0}], 1.0, [], 1.0)
        with self.assertRaisesRegex(ValueError, "invalid measured narration"):
            pair1_timing.pair1_shared_scene_durations(
                [{"audio_duration": float("nan")}], 1.0,
                [{"audio_duration": 1.0}], 1.0,
            )
        with self.assertRaisesRegex(RuntimeError, "invalid measured duration"):
            cinema_renderer._pair1_motion_coverage_report(
                [Path("bad.mp4")], [{"audio_duration": 1.0}], 1.0,
                duration_reader=lambda _path: float("nan"),
            )
        with self.assertRaisesRegex(RuntimeError, "forbids reusing"):
            cinema_renderer._pair1_motion_coverage_report(
                [Path("same.mp4"), Path("same.mp4")],
                [{"audio_duration": 1.0}, {"audio_duration": 1.0}], 2.0,
                duration_reader=lambda _path: 1.0,
            )

    def test_pair1_provider_processing_retains_requested_motion_headroom_without_retiming(self):
        kept = visual_engine._processed_motion_output_duration(
            raw_duration=4.63, target_duration=4.23, requested_duration=5.0, pair1=True,
        )
        self.assertEqual(kept, 4.63)
        self.assertEqual(
            visual_engine._processed_motion_output_duration(4.63, 4.23, 5.0, pair1=False),
            4.23,
        )
        # Never claim a duration longer than the provider actually returned/requested.
        self.assertEqual(
            visual_engine._processed_motion_output_duration(6.0, 4.23, 5.0, pair1=True),
            5.0,
        )
        with self.assertRaisesRegex(ValueError, "finite positive measurement"):
            visual_engine._processed_motion_output_duration(0.0, 4.23, 5.0, pair1=True)

    def test_pair1_duration_probe_does_not_invent_a_fallback(self):
        fake = SimpleNamespace(stderr="Duration: N/A", returncode=1)
        with patch.object(visual_engine.subprocess, "run", return_value=fake):
            self.assertEqual(visual_engine._probe_video_duration(Path("bad.mp4"), strict=True), 0.0)
            self.assertEqual(visual_engine._probe_video_duration(Path("bad.mp4")), 3.5)

    def test_strict_media_duration_probe_fails_closed_instead_of_claiming_15_seconds(self):
        fake = SimpleNamespace(stderr="Duration: N/A", returncode=1)
        with tempfile.TemporaryDirectory() as td:
            media = Path(td) / "unreadable.mp4"
            media.write_bytes(b"not-media")
            with patch.object(cinema_renderer.subprocess, "run", return_value=fake):
                self.assertEqual(cinema_renderer.get_audio_duration(media), 15.0)
                with self.assertRaisesRegex(RuntimeError, "could not measure"):
                    cinema_renderer.get_audio_duration(media, strict=True)

    def test_pair1_long_scene_rejects_unmeasured_or_nonfinite_audio_before_provider(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            calls = []
            with self.assertRaisesRegex(RuntimeError, "invalid audio duration"):
                pair1_long_motion.generate_scene_as_distinct_motion_segments(
                    scene_index=0,
                    scene={"audio_duration": float("nan"), "visual_prompt": "A physical action"},
                    target_clip=root / "scene.mp4",
                    temp_dir=root,
                    channel_id="test",
                    generator=lambda *args, **kwargs: calls.append(args) or True,
                )
            self.assertEqual(calls, [])

    def test_pair1_long_scene_above_safe_segment_cap_fails_before_provider(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            calls = []
            with self.assertRaisesRegex(RuntimeError, "exceeds safe cap 12"):
                pair1_long_motion.generate_scene_as_distinct_motion_segments(
                    scene_index=0,
                    scene={"audio_duration": 100.0, "visual_prompt": "A physical action"},
                    target_clip=root / "scene.mp4",
                    temp_dir=root,
                    channel_id="test",
                    generator=lambda *args, **kwargs: calls.append(args) or True,
                    segment_seconds=6.0,
                )
            self.assertEqual(calls, [])

    def test_pair1_long_scene_under_provider_cap_uses_one_natural_motion_request(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            calls = []
            ffmpeg_calls = []

            def fake_generator(prompt, out_mp4, **kwargs):
                calls.append(kwargs)
                Path(out_mp4).write_bytes(b"m" * 30_000)
                return True

            def fake_run(args, **kwargs):
                ffmpeg_calls.append(args)
                Path(args[-1]).write_bytes(b"c" * 60_000)
                return SimpleNamespace(returncode=0, stderr="")

            target = root / "scene_07.mp4"
            with patch.object(pair1_long_motion.subprocess, "run", side_effect=fake_run):
                result = pair1_long_motion.generate_scene_as_distinct_motion_segments(
                    scene_index=6,
                    scene={"audio_duration": 7.0, "visual_prompt": "A continuous physical action"},
                    target_clip=target,
                    temp_dir=root,
                    channel_id="long_ar",
                    generator=fake_generator,
                    duration_probe=lambda _path: 7.4,
                )
            self.assertEqual(result, target)
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0]["duration_sec"], 7.0)
            self.assertNotIn("-t", ffmpeg_calls[0])
            self.assertNotIn("setpts", ffmpeg_calls[0])

    def test_pair1_long_motion_stops_on_first_failed_segment(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            calls = []

            def failing_generator(prompt, out_mp4, **kwargs):
                calls.append(kwargs)
                if len(calls) == 1:
                    Path(out_mp4).write_bytes(b"m" * 30_000)
                    return True
                return False

            def fake_extractor(video, frame):
                Path(frame).write_bytes(b"f" * 13_000)
                return Path(frame)

            with patch.object(pair1_long_motion.subprocess, "run"):
                with self.assertRaisesRegex(RuntimeError, "segment 2/3 failed"):
                    pair1_long_motion.generate_scene_as_distinct_motion_segments(
                        scene_index=0,
                        scene={"audio_duration": 15.4, "visual_prompt": "A physical action"},
                        target_clip=root / "scene.mp4",
                        temp_dir=root,
                        channel_id="test",
                        generator=failing_generator,
                        segment_seconds=6.0,
                        frame_extractor=fake_extractor,
                    )
            self.assertEqual(len(calls), 2)

    def test_pair1_pipeline_does_not_retry_failed_i2v_request(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            img = Image.effect_noise((256, 256), 90).convert("RGB")
            img_path = root / "keyframe.jpg"
            img.save(img_path, quality=96)
            with patch.object(visual_engine, "animate_image_to_hd_video", return_value=False), \
                 patch.object(visual_engine, "_ai_motion_retry") as retry:
                ok = visual_engine.generate_flux_motion_clip(
                    prompt="A physical material transformation",
                    out_mp4=root / "scene.mp4",
                    is_vertical=False,
                    duration_sec=5.0,
                    call_idx=0,
                    existing_img=img_path,
                )
            self.assertFalse(ok)
            retry.assert_not_called()

    def test_pair1_short_scene_splits_before_provider_cap_to_keep_headroom(self):
        self.assertFalse(pair1_long_motion.pair1_short_scene_needs_segments(8.1))
        self.assertTrue(pair1_long_motion.pair1_short_scene_needs_segments(8.11))
        self.assertTrue(pair1_long_motion.pair1_short_scene_needs_segments(8.5))
        self.assertTrue(pair1_long_motion.pair1_short_scene_needs_segments(9.02))
        self.assertFalse(pair1_long_motion.pair1_short_scene_needs_segments("invalid"))

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            seen = []
            ffmpeg_calls = []

            def fake_generator(prompt, out_mp4, **kwargs):
                seen.append(kwargs)
                Path(out_mp4).write_bytes(b"m" * 30_000)
                return True

            def fake_extractor(video, frame):
                Path(frame).write_bytes(b"f" * 13_000)
                return Path(frame)

            def fake_run(args, **kwargs):
                ffmpeg_calls.append(args)
                Path(args[-1]).write_bytes(b"c" * 60_000)
                return SimpleNamespace(returncode=0, stderr="")

            target = root / "short_scene_14.mp4"
            with patch.object(pair1_long_motion.subprocess, "run", side_effect=fake_run):
                result = pair1_long_motion.generate_scene_as_distinct_motion_segments(
                    scene_index=13,
                    scene={
                        "audio_duration": 9.02,
                        "visual_prompt": "A sealed stone engraving opens into a hidden chamber",
                        "dialogue": "The engraving reveals the chamber.",
                    },
                    target_clip=target,
                    temp_dir=root,
                    channel_id="short_ar",
                    generator=fake_generator,
                    segment_seconds=5.0,
                    minimum_segment_seconds=4.0,
                    frame_extractor=fake_extractor,
                    duration_probe=lambda _path: 9.42,
                )

            self.assertEqual(result, target)
            self.assertEqual(len(seen), 2)
            self.assertAlmostEqual(seen[0]["duration_sec"], 4.51, places=2)
            self.assertAlmostEqual(seen[1]["duration_sec"], 4.51, places=2)
            self.assertIsNone(seen[0].get("existing_img"))
            self.assertTrue(Path(seen[1]["existing_img"]).exists())
            self.assertTrue(target.exists())
            self.assertEqual(len(ffmpeg_calls), 1)
            self.assertNotIn("-t", ffmpeg_calls[0])  # keep provider-generated headroom
            self.assertNotIn("setpts", ffmpeg_calls[0])  # never change playback speed

    def test_pair1_long_segments_chain_previous_end_frames_and_minimize_requests(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            seen = []

            def fake_generator(prompt, out_mp4, **kwargs):
                seen.append(kwargs)
                Path(out_mp4).write_bytes(b"m" * 30_000)
                return True

            def fake_extractor(video, frame):
                Path(frame).write_bytes(b"f" * 13_000)
                return Path(frame)

            target = root / "scene.mp4"
            original_run = pair1_long_motion.subprocess.run

            def fake_run(args, **kwargs):
                Path(args[-1]).write_bytes(b"c" * 60_000)
                return SimpleNamespace(returncode=0, stderr="")

            try:
                with patch.object(pair1_long_motion.subprocess, "run", side_effect=fake_run):
                    result = pair1_long_motion.generate_scene_as_distinct_motion_segments(
                        scene_index=0,
                        scene={"audio_duration": 15.4, "visual_prompt": "A clear physical action on stone", "dialogue": "action"},
                        target_clip=target,
                        temp_dir=root,
                        channel_id="test",
                        generator=fake_generator,
                        segment_seconds=6.0,
                        frame_extractor=fake_extractor,
                        duration_probe=lambda _path: 16.6,
                    )
            finally:
                pair1_long_motion.subprocess.run = original_run

            self.assertEqual(result, target)
            self.assertTrue(target.exists())
            self.assertEqual(len(seen), 3)  # 15.4s / 6s maximum; no unnecessary fourth request.
            self.assertIsNone(seen[0].get("existing_img"))
            self.assertTrue(Path(seen[1]["existing_img"]).exists())
            self.assertTrue(Path(seen[2]["existing_img"]).exists())
            self.assertAlmostEqual(sum(x["duration_sec"] for x in seen), 15.4, places=5)
            self.assertTrue(all(4.5 <= x["duration_sec"] <= 6.0 for x in seen))

    def test_pair1_short_prompt_formats_14_scenes_without_long_only_variables(self):
        fake_packaging = types.ModuleType("packaging_council")
        fake_packaging.run_pre_production_packaging_council = lambda **_kwargs: None
        prompts = []

        def capture(prompt):
            prompts.append(prompt)
            return None

        channel = {
            "pair_id": 1,
            "id": "test_pair1_short_prompt",
            "name": "سرداب الأساطير",
            "slug": "ch1_serdab_alasateer",
            "lang": "ar",
            "theme": "fiction",
        }
        with patch.dict(sys.modules, {"packaging_council": fake_packaging}), \
             patch.object(story_brain, "_load_story_ledger", return_value={"published_stories": []}), \
             patch.object(story_brain, "_pick_next_unused_topic", return_value=("topic-test", "original mystery")), \
             patch.object(story_brain, "_build_clean_constitutional_learning_hint", return_value=""), \
             patch.object(story_brain, "_try_gemini", side_effect=capture), \
             patch.object(story_brain, "_try_groq", side_effect=capture), \
             patch.object(story_brain, "_try_xkiro", side_effect=capture), \
             patch.object(story_brain, "_try_bigmodel", side_effect=capture), \
             patch.object(story_brain, "_try_huggingface", side_effect=capture):
            result = story_brain.generate_reel_story(channel, video_format="short")

        self.assertEqual(len(prompts), 5)
        self.assertIn('"shot_number": 13', prompts[0])
        self.assertIn('"shot_number": 14', prompts[0])
        self.assertNotIn("_part_size", prompts[0])
        self.assertEqual(len(result.get("scenes", [])), 5)  # mocked providers activate local fallback only


if __name__ == "__main__":
    unittest.main(verbosity=2)
