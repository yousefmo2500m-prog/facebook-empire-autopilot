from __future__ import annotations

import base64
import io
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import quota_guard
import visual_engine


class Pair1QuotaRotationTests(unittest.TestCase):
    def setUp(self):
        self._env = {
            key: os.environ.get(key)
            for key in ("EQ_PAIR_NUM", "EMPIRE_PAIR_ID", "EQ_IMAGE_ORDER", "EQ_FLUX_MAX_TRY", "EQ_ANON_HF_FALLBACK", "EQ_PAIR1_LTX_QUOTA_CANDIDATES", "CF_ACCOUNT_ID", "CF_API_TOKEN")
        }
        os.environ["EQ_PAIR_NUM"] = "01"
        os.environ["EMPIRE_PAIR_ID"] = "1"
        os.environ["EQ_IMAGE_ORDER"] = "hf"
        os.environ["EQ_FLUX_MAX_TRY"] = "2"
        os.environ["EQ_ANON_HF_FALLBACK"] = "0"
        os.environ.pop("CF_ACCOUNT_ID", None)
        os.environ.pop("CF_API_TOKEN", None)
        self._old_exhausted = set(visual_engine._EXHAUSTED_FLUX_TOKENS)
        self._old_ltx_exhausted = set(visual_engine._EXHAUSTED_LTX_TOKENS)
        self._old_pair1_ltx_used = set(visual_engine._PAIR1_USED_LTX_TOKENS)
        self._old_fail_streak = visual_engine._FLUX_FAIL_STREAK
        self._old_rotation_idx = visual_engine._HF_ROTATION_IDX
        self._old_quota_state = dict(visual_engine._QUOTA_STATE)
        self._state_tmp = tempfile.TemporaryDirectory()
        self._flag_path_patch = patch.object(
            quota_guard, "_FLAG_PATH", Path(self._state_tmp.name) / "quota_exhausted.flag"
        )
        self._flag_path_patch.start()
        visual_engine._EXHAUSTED_FLUX_TOKENS.clear()
        visual_engine._EXHAUSTED_LTX_TOKENS.clear()
        visual_engine._PAIR1_USED_LTX_TOKENS.clear()
        visual_engine._FLUX_FAIL_STREAK = 0
        visual_engine._QUOTA_STATE.update(attempts=0, failures=0, hard_stop=False)
        quota_guard.reset()

    def tearDown(self):
        for key, value in self._env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        visual_engine._EXHAUSTED_FLUX_TOKENS.clear()
        visual_engine._EXHAUSTED_FLUX_TOKENS.update(self._old_exhausted)
        visual_engine._EXHAUSTED_LTX_TOKENS.clear()
        visual_engine._EXHAUSTED_LTX_TOKENS.update(self._old_ltx_exhausted)
        visual_engine._PAIR1_USED_LTX_TOKENS.clear()
        visual_engine._PAIR1_USED_LTX_TOKENS.update(self._old_pair1_ltx_used)
        visual_engine._FLUX_FAIL_STREAK = self._old_fail_streak
        visual_engine._HF_ROTATION_IDX = self._old_rotation_idx
        visual_engine._QUOTA_STATE.update(self._old_quota_state)
        quota_guard.reset()
        self._flag_path_patch.stop()
        self._state_tmp.cleanup()

    def test_default_quota_failure_limit_scales_with_pool_for_pair1(self):
        with patch.dict(os.environ, {"EQ_PAIR_NUM": "01", "EMPIRE_PAIR_ID": "1"}):
            self.assertEqual(visual_engine._default_quota_failure_limit(0), 4)
            self.assertEqual(visual_engine._default_quota_failure_limit(8), 4)
            self.assertEqual(visual_engine._default_quota_failure_limit(9), 8)
            self.assertEqual(visual_engine._default_quota_failure_limit(200), 50)

    def test_pair1_transient_flux_error_does_not_block_first_ltx_request(self):
        class Job:
            def result(self, timeout):
                raise RuntimeError("temporary DNS timeout")

        class Client:
            def __init__(self, space, token, verbose=False):
                pass

            def submit(self, **kwargs):
                return Job()

        fake_module = types.ModuleType("gradio_client")
        fake_module.Client = Client

        with tempfile.TemporaryDirectory() as td:
            output = Path(td) / "frame.jpg"
            with patch.dict(os.environ, {
                    "EQ_PAIR_NUM": "01",
                    "EMPIRE_PAIR_ID": "1",
                    "EQ_IMAGE_ORDER": "hf",
                    "EQ_FLUX_MAX_TRY": "1",
                    "EQ_ANON_HF_FALLBACK": "0",
                }), \
                    patch.dict(sys.modules, {"gradio_client": fake_module}), \
                    patch.object(visual_engine, "_get_hf_tokens", return_value=["token-A"]), \
                    patch.object(visual_engine, "_try_cloudflare_flux_image", return_value=False), \
                    patch.object(visual_engine, "MAX_FAILURES_PER_RUN", 1), \
                    patch.object(visual_engine.time, "sleep", return_value=None):
                result = visual_engine.generate_flux_image("A physical documentary scene", output)
                ltx_allowed = visual_engine._quota_guard("LTX-Video")

        self.assertFalse(result)
        self.assertEqual(visual_engine._QUOTA_STATE["failures"], 0)
        self.assertTrue(ltx_allowed)
        self.assertFalse(quota_guard.is_exhausted())

    def test_quota_refusal_excludes_account_and_tries_next_candidate(self):
        calls = []
        tokens = ["token-A", "token-B"]

        class Job:
            def __init__(self, token):
                self.token = token

            def result(self, timeout):
                if self.token == "token-A":
                    raise RuntimeError("ZeroGPU quota refusal: 112s requested vs 96s left")
                return (str(image_path),)

        class Client:
            def __init__(self, space, token, verbose=False):
                self.token = token

            def submit(self, **kwargs):
                calls.append(self.token)
                return Job(self.token)

        fake_module = types.ModuleType("gradio_client")
        fake_module.Client = Client

        def next_token(offset=0, excluded=None, want_sec=30.0):
            return next((token for token in tokens if token not in (excluded or set())), None)

        with tempfile.TemporaryDirectory() as td:
            image_path = Path(td) / "candidate.png"
            Image.effect_noise((768, 1344), 100).convert("RGB").save(image_path)
            output = Path(td) / "frame.jpg"
            with patch.dict(sys.modules, {"gradio_client": fake_module}), \
                    patch.object(visual_engine, "_get_hf_tokens", return_value=tokens), \
                    patch.object(visual_engine, "_next_hf_token", side_effect=next_token):
                result = visual_engine.generate_flux_image("A natural documentary scene", output)

        self.assertTrue(result)
        self.assertEqual(calls, ["token-A", "token-B"])
        self.assertIn("token-A", visual_engine._EXHAUSTED_FLUX_TOKENS)
        self.assertFalse(quota_guard.is_exhausted())

    def test_pair1_rotation_switches_to_fast_flux_after_first_candidate(self):
        self.assertEqual(visual_engine._flux_space_for_attempt(0, pair1=True), "black-forest-labs/FLUX.1-dev")
        for attempt in (1, 2, 4):
            self.assertEqual(visual_engine._flux_space_for_attempt(attempt, pair1=True), "black-forest-labs/FLUX.1-schnell")
        self.assertEqual(visual_engine._flux_space_for_attempt(4, pair1=False), "black-forest-labs/FLUX.1-dev")
        self.assertEqual(visual_engine._flux_space_for_attempt(60, pair1=False), "black-forest-labs/FLUX.1-schnell")

    def test_pair1_ltx_request_uses_supported_duration_headroom_without_changing_other_pairs(self):
        self.assertEqual(visual_engine._ltx_request_duration(7.12, pair1=True), 7.5)
        self.assertEqual(visual_engine._ltx_request_duration(7.12, pair1=False), 7.0)
        self.assertEqual(visual_engine._ltx_request_duration(3.8, pair1=True), 5.0)

    def test_pair1_ltx_quota_rotation_reserves_distinct_accounts_with_fixed_cap(self):
        tokens = ["ltx-A", "ltx-B", "ltx-C"]
        visual_engine._HF_ROTATION_IDX = 0
        with patch.dict(os.environ, {"EQ_PAIR1_LTX_QUOTA_CANDIDATES": "5"}), \
                patch.object(
                    visual_engine,
                    "_get_hf_tokens",
                    side_effect=lambda excluded=None: [t for t in tokens if t not in (excluded or set())],
                ):
            first = visual_engine._next_pair1_ltx_token(offset=0)
            visual_engine._EXHAUSTED_LTX_TOKENS.add(first)
            second = visual_engine._next_pair1_ltx_token(offset=1)
            third = visual_engine._next_pair1_ltx_token(offset=2)

        self.assertEqual(visual_engine._pair1_ltx_candidate_limit(30), 5)
        self.assertEqual(visual_engine._pair1_ltx_candidate_limit(2), 2)
        self.assertEqual(len({first, second, third}), 3)
        self.assertEqual(visual_engine._PAIR1_USED_LTX_TOKENS, {first, second, third})

    def test_pair1_ltx_rejects_only_exhausted_accounts_then_uses_available_quota(self):
        tokens = ["ltx-A", "ltx-B", "ltx-C"]
        calls = []

        class Job:
            def __init__(self, call_number, video_path):
                self.call_number = call_number
                self.video_path = video_path

            def result(self, timeout):
                if self.call_number < 3:
                    raise RuntimeError("ZeroGPU quota refusal: 120s requested vs -60s left")
                return (str(self.video_path),)

        class Client:
            def __init__(self, space, token, verbose=False):
                self.token = token

            def submit(self, **kwargs):
                calls.append(self.token)
                return Job(len(calls), source_video)

        fake_module = types.ModuleType("gradio_client")
        fake_module.Client = Client
        fake_module.handle_file = lambda path: path

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            image_path = root / "input.jpg"
            Image.effect_noise((256, 256), 90).convert("RGB").save(image_path, quality=95)
            source_video = root / "source.mp4"
            source_video.write_bytes(b"v" * 60_000)
            output = root / "output.mp4"

            def fake_ffmpeg(args, **kwargs):
                Path(args[-1]).write_bytes(b"o" * 30_000)
                return types.SimpleNamespace(returncode=0, stderr="")

            with patch.dict(os.environ, {"EQ_PAIR1_LTX_QUOTA_CANDIDATES": "3", "EQ_MAX_I2V_ATTEMPTS": "1"}), \
                    patch.dict(sys.modules, {"gradio_client": fake_module}), \
                    patch.object(
                        visual_engine, "_get_hf_tokens",
                        side_effect=lambda excluded=None: [t for t in tokens if t not in (excluded or set())],
                    ), \
                    patch.object(visual_engine, "_quota_guard", return_value=True), \
                    patch.object(visual_engine, "_hf_note_spend"), \
                    patch.object(visual_engine, "_probe_video_duration", return_value=5.0), \
                    patch.object(visual_engine.subprocess, "run", side_effect=fake_ffmpeg):
                result = visual_engine.animate_image_to_hd_video(
                    image_path, "Animate the artifact naturally", output,
                    is_vertical=False, duration_sec=5.0, call_idx=0,
                )
                output_size = output.stat().st_size if output.exists() else 0

        self.assertTrue(result)
        self.assertEqual(len(calls), 3)
        self.assertEqual(len(set(calls)), 3)
        self.assertFalse(quota_guard.is_exhausted())
        self.assertGreater(output_size, 20_000)

    def test_pair1_uses_one_kaggle_i2v_fallback_after_bounded_hf_quota_refusals(self):
        tokens = ["ltx-A", "ltx-B"]
        hf_calls = []
        kaggle_calls = []

        class Job:
            def result(self, timeout):
                raise RuntimeError("ZeroGPU quota refusal: 120s requested vs -60s left")

        class Client:
            def __init__(self, space, token, verbose=False):
                self.token = token

            def submit(self, **kwargs):
                hf_calls.append(self.token)
                return Job()

        def generate_kaggle(**kwargs):
            kaggle_calls.append(kwargs)
            Path(kwargs["out_mp4"]).write_bytes(b"k" * 60_000)
            return {"success": True, "seconds": 5.0}

        fake_gradio = types.ModuleType("gradio_client")
        fake_gradio.Client = Client
        fake_gradio.handle_file = lambda path: path
        fake_kaggle = types.ModuleType("wan22_kaggle")
        fake_kaggle.enabled = lambda: True
        fake_kaggle.generate_wan22_clip = generate_kaggle

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            image_path = root / "input.jpg"
            Image.effect_noise((256, 256), 90).convert("RGB").save(image_path, quality=95)
            output = root / "output.mp4"

            def fake_ffmpeg(args, **kwargs):
                Path(args[-1]).write_bytes(b"o" * 30_000)
                return types.SimpleNamespace(returncode=0, stderr="")

            with patch.dict(os.environ, {
                    "EQ_PAIR1_LTX_QUOTA_CANDIDATES": "2",
                    "EQ_MAX_I2V_ATTEMPTS": "1",
                    "EQ_WAN22_ENABLED": "1",
                }), \
                    patch.dict(sys.modules, {"gradio_client": fake_gradio, "wan22_kaggle": fake_kaggle}), \
                    patch.object(
                        visual_engine, "_get_hf_tokens",
                        side_effect=lambda excluded=None: [t for t in tokens if t not in (excluded or set())],
                    ), \
                    patch.object(visual_engine, "_quota_guard", return_value=True), \
                    patch.object(visual_engine, "_hf_note_spend"), \
                    patch.object(visual_engine, "_probe_video_duration", return_value=5.0), \
                    patch.object(visual_engine.subprocess, "run", side_effect=fake_ffmpeg):
                result = visual_engine.animate_image_to_hd_video(
                    image_path, "Animate the artifact naturally", output,
                    is_vertical=False, duration_sec=5.0, call_idx=1,
                )
                output_size = output.stat().st_size if output.exists() else 0

        self.assertTrue(result)
        self.assertEqual(len(hf_calls), 2)
        self.assertEqual(len(set(hf_calls)), 2)
        self.assertEqual(len(kaggle_calls), 1)
        self.assertFalse(quota_guard.is_exhausted())
        self.assertGreater(output_size, 20_000)

    def _run_pair1_nonquota_ltx_failure_with_kaggle(self, kaggle_success: bool):
        hf_calls = []
        kaggle_calls = []

        class Job:
            def result(self, timeout):
                # Mirrors Run #185's empty Gradio exception string.
                raise RuntimeError()

        class Client:
            def __init__(self, space, token, verbose=False):
                self.space = space
                self.token = token

            def submit(self, **kwargs):
                hf_calls.append((self.space, self.token))
                return Job()

        def generate_kaggle(**kwargs):
            kaggle_calls.append(kwargs)
            if kaggle_success:
                Path(kwargs["out_mp4"]).write_bytes(b"k" * 60_000)
                return {"success": True, "seconds": 5.0}
            return {"success": False, "reason": "simulated Kaggle failure"}

        fake_gradio = types.ModuleType("gradio_client")
        fake_gradio.Client = Client
        fake_gradio.handle_file = lambda path: path
        fake_kaggle = types.ModuleType("wan22_kaggle")
        fake_kaggle.enabled = lambda: True
        fake_kaggle.generate_wan22_clip = generate_kaggle

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            image_path = root / "input.jpg"
            Image.effect_noise((256, 256), 90).convert("RGB").save(image_path, quality=95)
            output = root / "output.mp4"

            def fake_ffmpeg(args, **kwargs):
                Path(args[-1]).write_bytes(b"o" * 30_000)
                return types.SimpleNamespace(returncode=0, stderr="")

            with patch.dict(os.environ, {
                    "EQ_PAIR1_LTX_QUOTA_CANDIDATES": "5",
                    "EQ_MAX_I2V_ATTEMPTS": "1",
                    "EQ_WAN22_ENABLED": "1",
                    "EQ_ANON_HF_FALLBACK": "0",
                }), \
                    patch.dict(sys.modules, {"gradio_client": fake_gradio, "wan22_kaggle": fake_kaggle}), \
                    patch.object(visual_engine, "_get_hf_tokens", return_value=["ltx-A"]), \
                    patch.object(visual_engine, "_quota_guard", return_value=True), \
                    patch.object(visual_engine, "_hf_note_spend"), \
                    patch.object(visual_engine, "_probe_video_duration", return_value=5.0), \
                    patch.object(visual_engine.subprocess, "run", side_effect=fake_ffmpeg):
                result = visual_engine.animate_image_to_hd_video(
                    image_path, "Animate the artifact naturally", output,
                    is_vertical=False, duration_sec=5.0, call_idx=11,
                )
                output_size = output.stat().st_size if output.exists() else 0

        return result, hf_calls, kaggle_calls, output_size

    def test_pair1_nonquota_ltx_error_uses_one_independent_kaggle_fallback(self):
        result, hf_calls, kaggle_calls, output_size = self._run_pair1_nonquota_ltx_failure_with_kaggle(
            kaggle_success=True
        )
        self.assertTrue(result)
        self.assertEqual(hf_calls, [("Lightricks/ltx-video-distilled", "ltx-A")])
        self.assertEqual(len(kaggle_calls), 1)
        self.assertGreater(output_size, 20_000)
        self.assertFalse(quota_guard.is_exhausted())

    def test_pair1_nonquota_ltx_and_kaggle_failure_still_fails_closed(self):
        result, hf_calls, kaggle_calls, output_size = self._run_pair1_nonquota_ltx_failure_with_kaggle(
            kaggle_success=False
        )
        self.assertFalse(result)
        self.assertEqual(hf_calls, [("Lightricks/ltx-video-distilled", "ltx-A")])
        self.assertEqual(len(kaggle_calls), 1)
        self.assertEqual(output_size, 0)
        self.assertFalse(quota_guard.is_exhausted())

    def test_pair1_uses_cloudflare_before_zero_gpu_candidates(self):
        client_calls = []

        class Client:
            def __init__(self, *args, **kwargs):
                client_calls.append(args)
                raise AssertionError("Pair-1 should not consume HF ZeroGPU when Cloudflare succeeds")

        class Response:
            status_code = 200

            def json(self):
                return {"result": {"image": encoded_image}}

        fake_module = types.ModuleType("gradio_client")
        fake_module.Client = Client

        with tempfile.TemporaryDirectory() as td:
            image_path = Path(td) / "candidate.png"
            Image.effect_noise((768, 1344), 100).convert("RGB").save(image_path)
            image_bytes = io.BytesIO()
            Image.open(image_path).save(image_bytes, format="JPEG", quality=96)
            encoded_image = base64.b64encode(image_bytes.getvalue()).decode("ascii")
            output = Path(td) / "frame.jpg"
            with patch.dict(os.environ, {"CF_ACCOUNT_ID": "test-account", "CF_API_TOKEN": "test-token"}), \
                    patch.dict(sys.modules, {"gradio_client": fake_module}), \
                    patch.object(visual_engine.requests, "post", return_value=Response()) as cf_post:
                result = visual_engine.generate_flux_image("A natural documentary scene", output)
                output_size = output.stat().st_size if output.exists() else 0

        self.assertTrue(result)
        self.assertEqual(client_calls, [])
        cf_post.assert_called_once()
        self.assertFalse(quota_guard.is_exhausted())
        self.assertGreater(output_size, 15000)

    def test_quota_diagnostic_keeps_reason_but_redacts_credentials(self):
        dummy_token = "hf_abcdefghijklmnopqrstuv"
        excerpt = visual_engine._safe_quota_error_excerpt(
            f"ZeroGPU quota exhausted after 120s; token={dummy_token}; Authorization: Bearer abc123",
            token_value=dummy_token,
        )
        self.assertIn("ZeroGPU quota exhausted", excerpt)
        self.assertNotIn(dummy_token, excerpt)
        self.assertNotIn("abc123", excerpt)
        self.assertIn("REDACTED", excerpt)

    def test_rotation_stops_at_configured_limit_and_marks_pair1_exhausted(self):
        calls = []
        tokens = ["token-A", "token-B", "token-C"]

        class Job:
            def __init__(self, token):
                self.token = token

            def result(self, timeout):
                raise RuntimeError("ZeroGPU quota refusal: insufficient remaining seconds")

        class Client:
            def __init__(self, space, token, verbose=False):
                self.token = token

            def submit(self, **kwargs):
                calls.append(self.token)
                return Job(self.token)

        fake_module = types.ModuleType("gradio_client")
        fake_module.Client = Client

        def next_token(offset=0, excluded=None, want_sec=30.0):
            return next((token for token in tokens if token not in (excluded or set())), None)

        with patch.dict(sys.modules, {"gradio_client": fake_module}), \
                patch.object(visual_engine, "_get_hf_tokens", return_value=tokens), \
                patch.object(visual_engine, "_next_hf_token", side_effect=next_token):
            result = visual_engine.generate_flux_image("A natural documentary scene", Path("unused-frame.jpg"))

        self.assertFalse(result)
        self.assertEqual(calls, ["token-A", "token-B"])
        self.assertTrue(quota_guard.is_exhausted())


if __name__ == "__main__":
    unittest.main()
