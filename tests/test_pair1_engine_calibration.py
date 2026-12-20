from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import inspiration_policy
import pair1_long_motion
import visual_engine
import cinema_renderer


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

    def test_pair1_short_filter_matches_reference_framing_and_never_retimes(self):
        filt = cinema_renderer._pair1_blur_panel_filter().lower()
        self.assertIn("boxblur", filt)
        self.assertIn("1080:608", filt)
        self.assertIn("1080:1920", filt)
        self.assertNotIn("setpts", filt)
        self.assertNotIn("stream_loop", filt)

    def test_pair1_renderer_accepts_75_second_narration_and_stops_at_90(self):
        with patch.dict(os.environ, {"EQ_SHORT_MIN_SEC": "50.0", "EQ_PAIR1_SHORT_MAX_SEC": "90.0"}):
            self.assertTrue(cinema_renderer._pair1_short_duration_ok(75.43))
            self.assertTrue(cinema_renderer._pair1_short_duration_ok(90.0))
            self.assertFalse(cinema_renderer._pair1_short_duration_ok(90.01))
            self.assertTrue(cinema_renderer._pair1_short_duration_ok(90.5, final_render=True))
            self.assertFalse(cinema_renderer._pair1_short_duration_ok(90.51, final_render=True))

    def test_pair1_long_motion_rejects_audio_that_cannot_be_covered_at_natural_speed(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            calls = []
            with self.assertRaisesRegex(RuntimeError, "cannot be covered"):
                pair1_long_motion.generate_scene_as_distinct_motion_segments(
                    scene_index=0,
                    scene={"audio_duration": 7.0, "visual_prompt": "A physical action"},
                    target_clip=root / "scene.mp4",
                    temp_dir=root,
                    channel_id="test",
                    generator=lambda *args, **kwargs: calls.append(args) or True,
                    segment_seconds=6.0,
                )
            self.assertEqual(calls, [])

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

    def test_pair1_short_scene_over_single_clip_cap_uses_chained_segments(self):
        self.assertFalse(pair1_long_motion.pair1_short_scene_needs_segments(8.5))
        self.assertTrue(pair1_long_motion.pair1_short_scene_needs_segments(8.51))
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
                )

            self.assertEqual(result, target)
            self.assertEqual(len(seen), 2)
            self.assertAlmostEqual(seen[0]["duration_sec"], 4.51, places=2)
            self.assertAlmostEqual(seen[1]["duration_sec"], 4.51, places=2)
            self.assertIsNone(seen[0].get("existing_img"))
            self.assertTrue(Path(seen[1]["existing_img"]).exists())
            self.assertTrue(target.exists())
            self.assertEqual(len(ffmpeg_calls), 1)
            self.assertIn("9.020", ffmpeg_calls[0])
            self.assertNotIn("setpts", ffmpeg_calls[0])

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


if __name__ == "__main__":
    unittest.main(verbosity=2)
