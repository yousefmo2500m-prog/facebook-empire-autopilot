from __future__ import annotations

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import quality_gate
from quality_gate import score_fiction_hook, score_hook
from script_quality_gate import (
    check_script,
    sanitize_pair1_visual_prompts,
    _estimated_gate_max_sec,
    deferable_pair1_duration_estimate,
    pair1_measured_audio_in_range,
    autofix_script,
    fit_pair1_short_duration,
    trim_words,
)


class Pair1ScriptGateTests(unittest.TestCase):
    def make_story(self, fictional_claim: bool = False):
        lines = [
            "الجرس القديم دق لوحده جوه القبو المقفول فجأة.",
            "صوت الرنة طلع من صندوق خشب تحت البلاط.",
            "كل ما يقربوا الباب يرجع القفل يقفل من تاني.",
            "بصمة الرماد ظهرت حوالين المفتاح من غير نار.",
            "ريحة المطر دخلت المكان رغم إن السقف سليم.",
            "المرآة عكست ممر تاني مش موجود ورا الحيطة.",
            "صوت الخطوات وقف لما النور انطفى مرة واحدة.",
            "المفتاح اتحرك لوحده ناحية الدرج الحجري القديم.",
            "الدرج فتح غرفة ضيقة مليانة مرايات مكسورة.",
            "كل مرآة ورّت نفس الجرس من زاوية مختلفة.",
            "صندوق الخشب اتفتح وطلع منه مفتاح من نور.",
            "الباب اتحرك أخيراً لما المفتاح لمس القفل.",
            "الصوت اختفى والممر رجع شكله الطبيعي تاني.",
            "الجرس اتكسر والباب اتفتح واختفى الصوت للأبد.",
        ]
        if fictional_claim:
            lines[0] += " وظهرت وثيقة رسمية أكدت الحكاية."
        scenes = []
        for i, dialogue in enumerate(lines):
            scenes.append({
                "dialogue": dialogue,
                "visual_prompt": (
                    f"Cinematic shot {i + 1} of the fictional bell, stone room, and physical event; "
                    "no people, no faces, no hands, no text."
                ),
                "camera": f"camera_style_{i % 7}",
                "shot_type": "wide_object_view",
                "subject": "the physical object or event",
            })
        scenes[-1]["dialogue"] += "\nتفتكروا مين حرك الجرس؟\nاكتب رأيك في التعليقات واشترك في القناة."
        return {
            "hook_title": "الجرس دق من جوه القبر المقفول",
            "story_core": {
                "protagonist": "الراوي",
                "want": "يفهم مصدر الرنة",
                "obstacle": "القفل بيتحرك لوحده",
                "turn": "المراية بتكشف ممر تاني",
                "ending": "الباب اتفتح والصوت اختفى",
            },
            "scenes": scenes,
        }

    def test_fiction_hook_recognizes_treasure_dome_reveal_from_run_172(self):
        hook = "الكنز المخفي في القبة القديمة يفضح سر الأساطير الممنوع!"
        score = score_fiction_hook(hook)
        self.assertEqual(score["specificity"], 100)
        self.assertGreaterEqual(score["total"], 62)

    def test_fiction_hook_recognizes_a_concrete_cup_anomaly_from_run_170(self):
        hook = "فتحت الفنجان القديم ده وشفت حاجة مستحيل تكون موجودة جواه"
        score = score_fiction_hook(hook)
        self.assertEqual(score["specificity"], 100)
        self.assertGreaterEqual(score["total"], 62)

    def test_fiction_hook_uses_story_specificity_not_documentary_facts(self):
        hook = "الجرس دق من جوه القبر المقفول"
        fiction_score = score_fiction_hook(hook)["total"]
        documentary_score = score_hook(hook)["total"]
        self.assertGreaterEqual(fiction_score, 62)
        self.assertLess(documentary_score, 62)

    def test_pair1_weak_fiction_hook_is_rebuilt_from_opening_scene(self):
        story = self.make_story()
        story["hook_title"] = "سر الحكاية"
        rebuilt = quality_gate.rebuild_fiction_hook(story, lang="ar")
        self.assertTrue(rebuilt)
        self.assertGreaterEqual(score_fiction_hook(rebuilt)["total"], 62)
        self.assertIn("جرس", rebuilt)

        story["hook_title"] = "سر الحكاية"
        with TemporaryDirectory() as td, patch.object(quality_gate, "STATE_DIR", Path(td)):
            report = quality_gate.enforce(
                story,
                {"pair_id": 1, "name": "سرداب الأساطير", "lang": "ar"},
                verbose=False,
            )
        self.assertIn("rebuilt_pair1_fiction_hook_from_opening_scene", report["fixes"])
        self.assertGreaterEqual(report["hook_after"]["total"], 62)
        _, problems, _ = check_script(
            story, lang="ar", channel={"pair_id": 1, "name": "سرداب الأساطير"}
        )
        self.assertFalse(any("قوة الخطّاف" in p for p in problems))

        retry_story = self.make_story()
        retry_story["hook_title"] = "سر الحكاية"
        autofix_script(
            retry_story, pair_id=1,
            channel={"pair_id": 1, "name": "سرداب الأساطير", "lang": "ar"},
        )
        self.assertGreaterEqual(score_fiction_hook(retry_story["hook_title"])["total"], 62)

    def test_pair1_weak_fiction_hook_rebuild_supports_english_sources(self):
        story = {
            "hook_title": "The old secret",
            "scenes": [{"dialogue": "The copper disk rotated by itself inside the temple."}],
        }
        rebuilt = quality_gate.rebuild_fiction_hook(story, lang="en")
        self.assertTrue(rebuilt)
        self.assertIn("by itself", rebuilt.lower())
        self.assertGreaterEqual(score_fiction_hook(rebuilt)["total"], 62)

    def test_pair1_english_49_2_fiction_hook_rebuilds_from_opening_action(self):
        story = {
            "hook_title": "The Forgotten Vault of the Ice Gods",
            "lang": "en",
            "scenes": [{
                "dialogue": "The forgotten vault was sealed beneath the ancient dome, but the map showed nothing there."
            }],
        }
        channel = {"pair_id": 1, "name": "Mythic Vault", "lang": "en"}
        with patch.dict(os.environ, {"EQ_MIN_HOOK_SCORE": "62"}):
            self.assertEqual(score_fiction_hook(story["hook_title"])["total"], 49.2)
            self.assertEqual(quality_gate.hook_score_min(), 62.0)
            report_story = {
                "hook_title": story["hook_title"],
                "lang": "en",
                "scenes": [dict(story["scenes"][0])],
            }
            with TemporaryDirectory() as td, patch.object(quality_gate, "STATE_DIR", Path(td)):
                report = quality_gate.enforce(report_story, channel, verbose=False)
            self.assertEqual(report["hook_before"]["total"], 49.2)
            self.assertGreaterEqual(report["hook_after"]["total"], 62.0)
            self.assertIn("rebuilt_pair1_fiction_hook_from_opening_scene", report["fixes"])

            autofix_script(story, pair_id=1, channel=channel)
            rebuilt = story["hook_title"]
            self.assertIn("vault", rebuilt.lower())
            self.assertIn("sealed", rebuilt.lower())
            self.assertGreaterEqual(score_fiction_hook(rebuilt)["total"], 62.0)
            _, problems, stats = check_script(story, lang="en", channel=channel)
        self.assertEqual(stats["hook_score_basis"], "fiction_narrative")
        self.assertGreaterEqual(stats["hook_score"], 62.0)
        self.assertFalse(any("قوة الخطّاف" in problem for problem in problems))

    def test_english_showed_is_not_mistaken_for_the_question_word_how(self):
        score = score_fiction_hook("The hidden relic showed the answer.")
        self.assertEqual(score["curiosity"], 0)

    def test_pair1_generic_opening_still_fails_closed_below_hook_minimum(self):
        story = self.make_story()
        story["hook_title"] = "سر الحكاية"
        story["scenes"][0]["dialogue"] = "كان المساء هادئاً فوق الطريق القديم."
        self.assertEqual(quality_gate.rebuild_fiction_hook(story, lang="ar"), "")
        self.assertFalse(quality_gate.repair_fiction_hook(story, lang="ar"))
        self.assertEqual(story["hook_title"], "سر الحكاية")
        self.assertEqual(quality_gate.hook_score_min(), 62.0)
        ok, problems, stats = check_script(
            story, lang="ar", channel={"pair_id": 1, "name": "سرداب الأساطير"}
        )
        self.assertFalse(ok)
        self.assertTrue(any("قوة الخطّاف" in problem for problem in problems))
        self.assertLess(stats["hook_score"], 62)

        english_generic = {
            "hook_title": "The forgotten mystery",
            "scenes": [{"dialogue": "The evening was quiet above the road."}],
        }
        self.assertEqual(quality_gate.rebuild_fiction_hook(english_generic, lang="en"), "")
        self.assertFalse(quality_gate.repair_fiction_hook(english_generic, lang="en"))
        self.assertEqual(english_generic["hook_title"], "The forgotten mystery")

        noun_only_seal = {
            "hook_title": "A hidden seal",
            "scenes": [{"dialogue": "A hidden seal beneath the ancient temple."}],
        }
        self.assertEqual(quality_gate.rebuild_fiction_hook(noun_only_seal, lang="en"), "")

    def test_fiction_gate_does_not_require_real_dates_or_proof_density(self):
        ok, problems, stats = check_script(
            self.make_story(), lang="ar", channel={"pair_id": 1, "name": "سرداب الأساطير"}
        )
        self.assertEqual(stats["content_mode"], "fiction")
        self.assertEqual(stats["proof_density"], None)
        self.assertEqual(stats["proof_requirement"], "not_applicable_to_fiction")
        self.assertEqual(stats["hook_score_basis"], "fiction_narrative")
        self.assertFalse(any("كثافة الأدلة" in p for p in problems))
        self.assertFalse(any("قوة الخطّاف" in p for p in problems))

    def test_fiction_gate_still_rejects_claims_of_real_documentation(self):
        _, problems, _ = check_script(
            self.make_story(fictional_claim=True), lang="ar",
            channel={"pair_id": 1, "name": "سرداب الأساطير"}
        )
        self.assertTrue(any("قناة خيال بس السكربت بيدّعي توثيق" in p for p in problems))

    def test_quality_report_does_not_label_fiction_as_missing_real_facts(self):
        with TemporaryDirectory() as td, patch.object(quality_gate, "STATE_DIR", Path(td)):
            report = quality_gate.enforce(
                self.make_story(),
                {"pair_id": 1, "name": "سرداب الأساطير", "lang": "ar"},
                verbose=False,
            )
        self.assertEqual(report["content_mode"], "fiction")
        self.assertIsNone(report["proof_density"])
        self.assertEqual(report["proof_requirement"], "not_applicable_to_fiction")
        self.assertTrue(report["gates"]["G2_proof"])

    def test_documentary_gate_keeps_proof_density_and_documentary_hook_checks(self):
        _, problems, stats = check_script(
            self.make_story(), lang="ar", channel={"pair_id": 3, "name": "ذاكرة الأرض"}
        )
        self.assertEqual(stats["hook_score_basis"], "documentary")
        self.assertIsNotNone(stats["proof_density"])
        self.assertTrue(any("كثافة الأدلة" in p for p in problems))
        self.assertTrue(any("مش وثائقي كفاية" in p for p in problems))

    def test_pair1_estimate_limit_is_90_seconds_and_other_pairs_unchanged(self):
        self.assertEqual(_estimated_gate_max_sec({"pair_id": 1}, 63.0), 90.0)
        self.assertEqual(_estimated_gate_max_sec({"pair_id": 1}, 64.0), 90.0)
        self.assertEqual(_estimated_gate_max_sec({"pair_id": 3}, 63.0), 63.0)

    def test_measured_pair1_audio_allows_natural_narration_up_to_90_seconds(self):
        self.assertTrue(pair1_measured_audio_in_range(58.5, 50.0, 90.0, pair_id=1))
        self.assertTrue(pair1_measured_audio_in_range(89.5, 50.0, 90.0, pair_id=1))
        self.assertFalse(pair1_measured_audio_in_range(90.1, 50.0, 90.0, pair_id=1))
        self.assertTrue(pair1_measured_audio_in_range(64.0, 50.0, 90.0, pair_id=3))

    def test_pair1_short_window_is_pair_scoped_and_repairs_near_the_90s_limit(self):
        from run_facebook_empire import _short_duration_bounds, _short_duration_repair_target
        with patch.dict(os.environ, {"EQ_SHORT_MAX_SEC": "60.3", "EQ_PAIR1_SHORT_MAX_SEC": "90.0"}):
            self.assertEqual(_short_duration_bounds(1), (50.0, 90.0))
            self.assertEqual(_short_duration_bounds(3), (50.0, 60.3))
        self.assertEqual(_short_duration_repair_target(91.0, 50.0, 90.0), 87.0)
        self.assertEqual(_short_duration_repair_target(48.0, 50.0, 90.0), 55.0)

    def test_pair1_autofix_does_not_truncate_extended_narration(self):
        long_dialogue = "كلمة " * 12
        from script_quality_gate import autofix_script
        pair1_result = autofix_script({"scenes": [{"dialogue": long_dialogue.strip()} for _ in range(14)]}, pair_id=1)
        other_result = autofix_script({"scenes": [{"dialogue": long_dialogue.strip()} for _ in range(14)]}, pair_id=3)
        pair1_words = sum(len(s["dialogue"].split()) for s in pair1_result["scenes"])
        other_words = sum(len(s["dialogue"].split()) for s in other_result["scenes"])
        self.assertGreaterEqual(pair1_words, 160)
        self.assertLess(other_words, pair1_words)

    def test_pair1_small_english_duration_overrun_is_trimmed_in_production_autofix(self):
        from script_quality_gate import autofix_script
        line = "The ancient copper disk moved beneath the silent temple stones without warning again tonight"
        self.assertEqual(len(line.split()), 14)
        story = {"lang": "en", "scenes": [{"dialogue": line} for _ in range(14)]}
        before = sum(len(scene["dialogue"].split()) for scene in story["scenes"])
        self.assertEqual(before, 196)  # 90.7 seconds at the gate's 2.16 words/second estimate
        with patch.dict(os.environ, {
            "EQ_WORDS_PER_SEC": "2.16",
            "EQ_GATE_MAX_SEC": "63.0",
            "EQ_PAIR1_GATE_MAX_SEC": "90.0",
        }), patch("script_quality_gate.finalize_endings", side_effect=lambda value: value), \
             patch("script_quality_gate.fit_pair1_short_duration", wraps=fit_pair1_short_duration) as fit:
            autofix_script(story, pair_id=1, content_mode="documentary")
            self.assertEqual(fit.call_count, 1)
        after = sum(len(scene["dialogue"].split()) for scene in story["scenes"])
        self.assertEqual(after, 192)
        self.assertEqual(len(story["scenes"][0]["dialogue"].split()), 14)
        self.assertEqual(len(story["scenes"][-1]["dialogue"].split()), 14)
        self.assertEqual(len(story["scenes"][1]["dialogue"].split()), 10)
        _, problems, stats = check_script(
            story, lang="en", channel={"pair_id": 1, "name": "Mythic Vault", "lang": "en"}
        )
        self.assertLessEqual(stats["est_seconds"], 90.0)
        self.assertFalse(any("طول الكلام التقديري" in problem for problem in problems))

    def test_pair1_duration_fit_only_trims_small_pair1_overruns_and_preserves_english_clauses(self):
        line = "The ancient copper disk moved beneath the silent temple stones without warning again tonight"
        extra = "before sunrise after the distant bell rang three times"
        with patch.dict(os.environ, {
            "EQ_WORDS_PER_SEC": "2.16",
            "EQ_GATE_MAX_SEC": "63.0",
            "EQ_PAIR1_GATE_MAX_SEC": "90.0",
        }):
            small = {"scenes": [{"dialogue": line} for _ in range(14)]}
            self.assertEqual(fit_pair1_short_duration(small, pair_id=1, lang="en"), 4)
            self.assertEqual(sum(len(x["dialogue"].split()) for x in small["scenes"]), 192)
            self.assertEqual(fit_pair1_short_duration(small, pair_id=1, lang="en"), 0)

            large = {"scenes": [{"dialogue": line} for _ in range(14)]}
            large["scenes"][1]["dialogue"] += " " + extra
            large_before = [x["dialogue"] for x in large["scenes"]]
            self.assertEqual(fit_pair1_short_duration(large, pair_id=1, lang="en"), 0)
            self.assertEqual([x["dialogue"] for x in large["scenes"]], large_before)

            other_pair = {"scenes": [{"dialogue": "The ancient disk moved beneath the old stone at midnight"} for _ in range(14)]}
            other_before = [x["dialogue"] for x in other_pair["scenes"]]
            self.assertEqual(fit_pair1_short_duration(other_pair, pair_id=3, lang="en"), 0)
            self.assertEqual([x["dialogue"] for x in other_pair["scenes"]], other_before)

        self.assertEqual(
            trim_words("The copper disk was hidden beneath the ancient stone wall and the", 10, lang="en"),
            "The copper disk was hidden beneath the ancient stone wall.",
        )

    def test_pair1_duration_only_failure_is_deferred_only_within_safe_margin(self):
        duration_problem = ["طول الكلام التقديري 66 ثانية خارج نطاق 50-90"]
        self.assertTrue(deferable_pair1_duration_estimate(duration_problem, {"est_seconds":66}, pair_id=1))
        self.assertTrue(deferable_pair1_duration_estimate(duration_problem, {"est_seconds":75}, pair_id=1))
        self.assertFalse(deferable_pair1_duration_estimate(duration_problem, {"est_seconds":91}, pair_id=1))
        self.assertFalse(deferable_pair1_duration_estimate(duration_problem, {"est_seconds":66}, pair_id=3))
        self.assertFalse(deferable_pair1_duration_estimate(
            duration_problem + ["قوة الخطّاف أقل من الحد"], {"est_seconds":66}, pair_id=1
        ))

    def test_pair1_short_gate_tolerates_small_estimate_overrun_only(self):
        dialogue = "جرس قديم دق داخل قبر مغلق وظهر سر جديد فجأة"
        story = {
            "hook_title": "الجرس دق من جوه القبر المقفول",
            "story_core": {"protagonist":"الراوي", "want":"يفهم الصوت", "obstacle":"الباب مغلق", "turn":"ظهر سر", "ending":"انتهى الصوت"},
            "scenes": [{
                "dialogue": dialogue,
                "visual_prompt": "Photorealistic brass bell in a limestone tomb, empty object-only frame.",
                "camera": f"camera_{i}",
                "shot_type": "wide_object_view",
            } for i in range(14)],
        }
        with patch.dict(os.environ, {"EQ_WORDS_PER_SEC":"2.16", "EQ_GATE_MAX_SEC":"63.0"}):
            _, pair1_problems, pair1_stats = check_script(story, lang="ar", channel={"pair_id":1, "name":"سرداب الأساطير"})
            _, other_problems, _ = check_script(story, lang="ar", channel={"pair_id":3, "name":"ذاكرة الأرض"})
        self.assertGreater(pair1_stats["est_seconds"], 63.0)
        self.assertFalse(any("طول الكلام التقديري" in p for p in pair1_problems))
        self.assertTrue(any("طول الكلام التقديري" in p for p in other_problems))

    def test_pair1_visual_prompt_sanitizer_preserves_object_action_and_removes_character(self):
        story = {"scenes": [{
            "dialogue": "المفتاح الذهبي اتحرك فوق الحجر.",
            "visual_prompt": "Close-up of the protagonist's face beside a brass key, the brass key rests on cracked limestone.",
        }]}
        repaired = sanitize_pair1_visual_prompts(story, pair_id=1)
        prompt = story["scenes"][0]["visual_prompt"].lower()
        self.assertEqual(repaired, 1)
        self.assertIn("brass key", prompt)
        self.assertIn("limestone", prompt)
        self.assertNotIn("protagonist", prompt)
        self.assertNotIn("face", prompt)
        self.assertIn("object/place-only", prompt)

    def test_other_pairs_are_not_changed_by_pair1_visual_sanitizer(self):
        story = {"scenes": [{"visual_prompt": "The protagonist's face beside a brass key."}]}
        original = story["scenes"][0]["visual_prompt"]
        self.assertEqual(sanitize_pair1_visual_prompts(story, pair_id=2), 0)
        self.assertEqual(story["scenes"][0]["visual_prompt"], original)

    def test_production_workflow_has_no_push_trigger(self):
        workflow = Path(__file__).resolve().parents[1] / ".github/workflows/facebook_empire.yml"
        text = workflow.read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:", text)
        self.assertNotIn("  push:\n", text)
        self.assertIn("github.event_name == 'workflow_dispatch'", text)
        self.assertIn("github.event.inputs.enable_pair1_render == 'true'", text)
        self.assertIn('EQ_FLUX_MAX_TRY: "5"', text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
