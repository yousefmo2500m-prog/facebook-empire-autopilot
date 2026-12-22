from __future__ import annotations

import os
import sys
import tempfile
from contextlib import ExitStack
import types
import unittest
from collections import defaultdict
from pathlib import Path
from unittest.mock import patch

import cinema_renderer
import pair1_long_motion
import run_facebook_empire
import story_brain


class Pair1TwinTimingIntegrationTests(unittest.TestCase):
    """Local mocked end-to-end checks; no TTS, image, or video provider is contacted."""

    @staticmethod
    def _story(count: int, language: str = "ar") -> dict:
        return {
            "hook_title": "Pair-1 timing integration",
            "topic": "timing test",
            "scenes": [
                {
                    "dialogue": f"{language} scene {idx + 1} describes one clear physical event.",
                    "visual_prompt": f"A brass object changes state in scene {idx + 1}, with clear physical motion.",
                    "continuity_anchor": "same brass object and stone chamber",
                    "voice_role": "narrator",
                }
                for idx in range(count)
            ],
        }

    @staticmethod
    def _twin_story(_story: dict, _channel: dict, video_format: str = "short") -> dict:
        out = Pair1TwinTimingIntegrationTests._story(
            len(_story["scenes"]), language="en"
        )
        out["topic"] = _story.get("topic", "timing test")
        out["video_format"] = video_format
        return out

    def _patch_workspace(self, root: Path):
        temp_root = root / "tmp"
        output_dir = root / "output"
        temp_root.mkdir(parents=True, exist_ok=True)
        output_dir.mkdir(parents=True, exist_ok=True)
        return (
            patch.object(run_facebook_empire, "TEMP_ROOT", temp_root),
            patch.object(run_facebook_empire, "OUTPUT_DIR", output_dir),
        )

    def _patch_story_gates(self):
        return (
            patch.object(run_facebook_empire, "enforce_quality_gate", return_value=None),
            patch("script_quality_gate.sanitize_pair1_visual_prompts", return_value=0),
            patch("script_quality_gate.autofix_script", side_effect=lambda story, **_kw: story),
            patch("script_quality_gate.check_script", return_value=(True, [], {"est_seconds": 60})),
            patch("script_quality_gate.pair1_measured_audio_in_range", return_value=True),
        )

    @staticmethod
    def _fake_audio_factory(durations_by_channel: dict[str, list[float]]):
        def synthesize(scenes, work_dir, out_mp3, *, lang="ar", channel_id=None):
            durations = durations_by_channel[str(channel_id)]
            if len(scenes) != len(durations):
                raise AssertionError("mock narration durations must match the scene count")
            for scene, duration in zip(scenes, durations):
                scene["audio_duration"] = duration
            out_mp3 = Path(out_mp3)
            out_mp3.parent.mkdir(parents=True, exist_ok=True)
            out_mp3.write_bytes(b"mock narration; no provider request")
            return out_mp3
        return synthesize

    @staticmethod
    def _fake_i2v(_prompt, out_mp4, **kwargs):
        out_mp4 = Path(out_mp4)
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        out_mp4.write_bytes(b"m" * 60_000)
        return True

    def test_short_twin_preflight_finishes_before_motion_and_requests_per_scene_maximum(self):
        ar_durations = [5.0] * 12
        en_durations = [6.0, 4.0] + [5.0] * 10
        duration_by_channel = {"test_pair1_ar": ar_durations, "test_pair1_en": en_durations}
        ar_channel = {
            "id": "test_pair1_ar", "name": "Pair-1 AR test", "lang": "ar",
            "pair_id": 1, "slug": "ch1_serdab_alasateer",
        }
        en_channel = {
            "id": "test_pair1_en", "name": "Pair-1 EN test", "lang": "en",
            "pair_id": 1, "slug": "ch8_mythic_vault_en",
        }
        story = self._story(12, "ar")
        i2v_calls = []
        audio_calls = []
        fake_audio = self._fake_audio_factory(duration_by_channel)
        fake_packaging = types.ModuleType("packaging_council")
        fake_packaging.render_ab_thumbnail_candidates = lambda *_a, **_k: []

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            workspace_patches = self._patch_workspace(root)
            with ExitStack() as stack:
                for context in (
                    patch.dict(os.environ, {
                        "EQ_PAIR1_PILOT": "0",
                        "EQ_SHORT_MIN_SEC": "50",
                        "EQ_PAIR1_SHORT_MAX_SEC": "90",
                    }),
                    *workspace_patches,
                    patch.dict(sys.modules, {"packaging_council": fake_packaging}),
                    patch.object(run_facebook_empire, "translate_story_for_twin_channel", side_effect=self._twin_story),
                    patch.object(run_facebook_empire, "_fit_long_documentary_scenes", side_effect=lambda scenes, **_kw: scenes),
                    patch.object(run_facebook_empire, "synthesize_story_scenes_audio",
                                 side_effect=lambda scenes, work_dir, out_mp3, **kw: (
                                     audio_calls.append(kw.get("channel_id"))
                                     or fake_audio(scenes, work_dir, out_mp3, **kw)
                                 )),
                    patch.object(run_facebook_empire, "generate_ai_video_clip",
                                 side_effect=lambda prompt, path, **kw: i2v_calls.append(kw) or self._fake_i2v(prompt, path, **kw)),
                    patch.object(run_facebook_empire, "render_vertical_reel", return_value=True),
                    patch.object(cinema_renderer, "get_audio_duration", return_value=60.0),
                    *self._patch_story_gates(),
                ):
                    stack.enter_context(context)
                result = run_facebook_empire.execute_channel_pipeline(
                    ar_channel,
                    publish=False,
                    prebuilt_story=story,
                    pair1_twin_channel=en_channel,
                )
                english_result = run_facebook_empire.execute_channel_pipeline(
                    en_channel,
                    publish=False,
                    prebuilt_story=result["twin_preflight"]["story"],
                    shared_clips=result["video_clips"],
                    prepared_narration=result["twin_preflight"],
                )

        self.assertIsNotNone(result["twin_preflight"])
        self.assertEqual(result["twin_preflight"]["status"], "preflight")
        self.assertEqual(audio_calls, ["test_pair1_ar", "test_pair1_en"])
        self.assertEqual(english_result["audio_path"], result["twin_preflight"]["audio_path"])
        self.assertEqual(len(i2v_calls), 12)
        requested = [call["duration_sec"] for call in i2v_calls]
        self.assertEqual(requested, [6.0, 5.0] + [5.0] * 10)

    def test_long_twin_preflight_uses_longer_measured_scene_and_keeps_real_time_segments(self):
        ar_durations = [45.0] * 8
        en_durations = [60.0, 30.0] + [45.0] * 6
        duration_by_channel = {"test_pair1_long_ar": ar_durations, "test_pair1_long_en": en_durations}
        ar_channel = {
            "id": "test_pair1_long_ar", "name": "Pair-1 long AR test", "lang": "ar",
            "pair_id": 1, "slug": "ch1_serdab_alasateer",
        }
        en_channel = {
            "id": "test_pair1_long_en", "name": "Pair-1 long EN test", "lang": "en",
            "pair_id": 1, "slug": "ch8_mythic_vault_en",
        }
        story = self._story(8, "ar")
        calls_by_scene: dict[int, list[float]] = defaultdict(list)
        audio_calls = []
        fake_audio = self._fake_audio_factory(duration_by_channel)
        concat_calls = []
        fake_packaging = types.ModuleType("packaging_council")
        fake_packaging.render_ab_thumbnail_candidates = lambda *_a, **_k: []

        def fake_segment_generator(_prompt, out_mp4, **kwargs):
            out_mp4 = Path(out_mp4)
            out_mp4.parent.mkdir(parents=True, exist_ok=True)
            out_mp4.write_bytes(b"m" * 30_000)
            calls_by_scene[int(kwargs["call_idx"]) // 20].append(float(kwargs["duration_sec"]))
            return True

        def fake_extract(_video, frame):
            frame = Path(frame)
            frame.parent.mkdir(parents=True, exist_ok=True)
            frame.write_bytes(b"f" * 5_000)
            return frame

        def fake_concat(args, **_kwargs):
            concat_calls.append(args)
            Path(args[-1]).write_bytes(b"c" * 60_000)
            return types.SimpleNamespace(returncode=0, stderr="")

        def fake_probe(path):
            idx = int(Path(path).stem.split("_")[1])
            return (60.0 if idx == 0 else 45.0) + 0.4

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            workspace_patches = self._patch_workspace(root)
            with ExitStack() as stack:
                for context in (
                    patch.dict(os.environ, {"EQ_LONG_I2V_SEGMENT_SEC": "6.0", "EQ_PAIR1_LONG_MIN_SEC": "350", "EQ_PAIR1_LONG_MAX_SEC": "400"}),
                    *workspace_patches,
                    patch.dict(sys.modules, {"packaging_council": fake_packaging}),
                    patch.object(run_facebook_empire, "translate_story_for_twin_channel", side_effect=self._twin_story),
                    patch.object(run_facebook_empire, "_fit_long_documentary_scenes", side_effect=lambda scenes, **_kw: scenes),
                    patch.object(run_facebook_empire, "synthesize_story_scenes_audio",
                                 side_effect=lambda scenes, work_dir, out_mp3, **kw: (
                                     audio_calls.append(kw.get("channel_id"))
                                     or fake_audio(scenes, work_dir, out_mp3, **kw)
                                 )),
                    patch.object(run_facebook_empire, "generate_ai_video_clip", side_effect=fake_segment_generator),
                    patch.object(run_facebook_empire, "render_pair1_vertical_documentary", return_value=True),
                    patch.object(cinema_renderer, "get_audio_duration", return_value=360.0),
                    patch.object(pair1_long_motion, "_extract_last_frame", side_effect=fake_extract),
                    patch.object(pair1_long_motion, "_probe_video_duration", side_effect=fake_probe),
                    patch.object(pair1_long_motion.subprocess, "run", side_effect=fake_concat),
                    patch.object(run_facebook_empire, "enforce_quality_gate", return_value=None),
                ):
                    stack.enter_context(context)
                result = run_facebook_empire.produce_long_documentary(
                    ar_channel,
                    publish=False,
                    prebuilt_story=story,
                    pair1_twin_channel=en_channel,
                )
                english_result = run_facebook_empire.produce_long_documentary(
                    en_channel,
                    publish=False,
                    prebuilt_story=result["twin_preflight"]["story"],
                    shared_clips=result["video_clips"],
                    prepared_narration=result["twin_preflight"],
                )

        self.assertIsNotNone(result["twin_preflight"])
        self.assertEqual(result["twin_preflight"]["status"], "preflight")
        self.assertEqual(audio_calls, ["test_pair1_long_ar", "test_pair1_long_en"])
        self.assertEqual(english_result["audio_path"], result["twin_preflight"]["audio_path"])
        self.assertEqual(len(calls_by_scene), 8)
        for scene_idx, values in calls_by_scene.items():
            expected = 60.0 if scene_idx == 0 else 45.0
            self.assertAlmostEqual(sum(values), expected, places=5)
        self.assertTrue(all("-t" not in args for args in concat_calls))
        self.assertTrue(all("setpts" not in " ".join(args).lower() for args in concat_calls))

    def test_english_twin_translation_overwrites_inherited_arabic_language_metadata(self):
        ar_story = {
            "lang": "ar",
            "topic_key": "pair1-test-topic",
            "hook_title": "المفتاح اتحرك لوحده",
            "scenes": [{"dialogue": f"المشهد {i+1} فيه حدث واضح."} for i in range(14)],
        }
        en_channel = {"pair_id": 1, "id": "test_en", "name": "Mythic Vault", "lang": "en"}
        translated = {
            "hook_title": "The key moved inside the locked vault… how?",
            "hook_badge": "MYTHIC VAULT",
            "winner_thumb_3words": "KEY MOVED",
            "pinned_comment": "What happened here?",
            "cliffhanger_hook": "The mystery ends here.",
            "translated_dialogues": [
                f"Scene {i+1}: a sealed stone key moves by itself inside the vault."
                for i in range(14)
            ],
        }
        with patch.object(story_brain, "_try_gemini", return_value=translated), \
             patch.object(story_brain, "_record_story_in_ledger", return_value=None):
            result = story_brain.translate_story_for_twin_channel(ar_story, en_channel, video_format="short")
        self.assertEqual(result["lang"], "en")
        self.assertEqual(result["topic_key"], "pair1-test-topic_en")

    def test_pair1_long_story_does_not_expand_a_long_format_result_twice(self):
        scenes = [{"dialogue": " ".join([f"word{idx}" for idx in range(58)])} for _ in range(45)]
        long_story = {"topic_key": "fresh-long-topic", "scenes": scenes}
        with patch.object(run_facebook_empire, "generate_reel_story", return_value=long_story), \
             patch.object(run_facebook_empire, "expand_story_to_long_documentary") as expand:
            result = run_facebook_empire._build_pair1_independent_long_story(
                {"pair_id": 1}, {"topic_key": "different-short-topic"}
            )
        self.assertIs(result, long_story)
        expand.assert_not_called()

    def test_pair1_compact_fallback_is_expanded_once_and_topic_checked(self):
        seed = {"topic_key": "fresh-long-topic", "scenes": [{"dialogue": "short seed"}]}
        full = {
            "topic_key": "fresh-long-topic",
            "scenes": [{"dialogue": " ".join([f"word{idx}" for idx in range(58)])} for _ in range(45)],
        }
        with patch.object(run_facebook_empire, "generate_reel_story", return_value=seed), \
             patch.object(run_facebook_empire, "expand_story_to_long_documentary", return_value=full) as expand:
            result = run_facebook_empire._build_pair1_independent_long_story(
                {"pair_id": 1}, {"topic_key": "different-short-topic"}
            )
        self.assertIs(result, full)
        expand.assert_called_once_with(seed, {"pair_id": 1})


if __name__ == "__main__":
    unittest.main(verbosity=2)
