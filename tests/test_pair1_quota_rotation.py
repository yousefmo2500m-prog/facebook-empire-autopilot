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
            for key in ("EQ_PAIR_NUM", "EMPIRE_PAIR_ID", "EQ_IMAGE_ORDER", "EQ_FLUX_MAX_TRY", "EQ_ANON_HF_FALLBACK", "CF_ACCOUNT_ID", "CF_API_TOKEN")
        }
        os.environ["EQ_PAIR_NUM"] = "01"
        os.environ["EMPIRE_PAIR_ID"] = "1"
        os.environ["EQ_IMAGE_ORDER"] = "hf"
        os.environ["EQ_FLUX_MAX_TRY"] = "2"
        os.environ["EQ_ANON_HF_FALLBACK"] = "0"
        os.environ.pop("CF_ACCOUNT_ID", None)
        os.environ.pop("CF_API_TOKEN", None)
        self._old_exhausted = set(visual_engine._EXHAUSTED_FLUX_TOKENS)
        self._old_fail_streak = visual_engine._FLUX_FAIL_STREAK
        self._state_tmp = tempfile.TemporaryDirectory()
        self._flag_path_patch = patch.object(
            quota_guard, "_FLAG_PATH", Path(self._state_tmp.name) / "quota_exhausted.flag"
        )
        self._flag_path_patch.start()
        visual_engine._EXHAUSTED_FLUX_TOKENS.clear()
        visual_engine._FLUX_FAIL_STREAK = 0
        quota_guard.reset()

    def tearDown(self):
        for key, value in self._env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        visual_engine._EXHAUSTED_FLUX_TOKENS.clear()
        visual_engine._EXHAUSTED_FLUX_TOKENS.update(self._old_exhausted)
        visual_engine._FLUX_FAIL_STREAK = self._old_fail_streak
        quota_guard.reset()
        self._flag_path_patch.stop()
        self._state_tmp.cleanup()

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
