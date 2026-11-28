"""Unit tests (mocked APIs only) covering schemas, timeline coverage, alignment, and rules."""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
CONFIG_DIR = ROOT_DIR / "config"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def _load_module(filename: str, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, SRC_DIR / filename)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


def _has_module(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


class TestValidatorsAndSchemas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod_01a = _load_module("01a_global_radar.py", "mod_01a") if _has_module("requests") else None
        cls.mod_01b = _load_module("01b_verify_candidates.py", "mod_01b") if _has_module("requests") else None
        cls.mod_03 = _load_module("03_verify_script.py", "mod_03") if _has_module("requests") else None
        cls.mod_04 = (
            _load_module("04_voice_and_align.py", "mod_04")
            if (_has_module("numpy") and _has_module("onnxruntime") and _has_module("huggingface_hub"))
            else None
        )
        cls.mod_07 = (
            _load_module("07_weekly_analytics.py", "mod_07")
            if _has_module("googleapiclient")
            else None
        )

    def _sample_playbook(self) -> dict:
        return json.loads((CONFIG_DIR / "playbook.json").read_text(encoding="utf-8"))

    def _sample_fact_check(self) -> dict:
        return {
            "project_id": "20261128-europa-plumes",
            "topic_title": "Water plumes erupting from Jupiter's moon Europa",
            "claims": [
                {
                    "claim_id": "c1",
                    "claim": "Europa hides a global salty ocean beneath an ice shell.",
                    "source_url": "https://science.nasa.gov/jupiter/moons/europa/",
                    "published_date": "2026-11-27",
                    "tier": 1,
                    "status": "VERIFIED",
                },
                {
                    "claim_id": "c2",
                    "claim": "Tidal flexing from Jupiter heats Europa's interior.",
                    "source_url": "https://www.reuters.com/science/europa-ocean/",
                    "published_date": "2026-11-27",
                    "tier": 2,
                    "status": "VERIFIED",
                },
                {
                    "claim_id": "c3",
                    "claim": "Hydrothermal vents might exist on Europa's seafloor.",
                    "source_url": "https://science.nasa.gov/jupiter/moons/europa/",
                    "published_date": "2026-11-27",
                    "tier": 1,
                    "status": "HYPOTHESIS",
                },
                {
                    "claim_id": "c4",
                    "claim": "Aliens were already photographed in Europa's ice.",
                    "source_url": "https://invalid.example.com",
                    "published_date": "2026-11-27",
                    "tier": 2,
                    "status": "REJECTED",
                },
            ],
        }

    def _valid_script_and_storyboard(self) -> tuple[dict, dict]:
        # ~94 words (strictly within 85..115)
        segments = [
            {
                "segment_index": 0,
                "text": "This frozen moon holds twice Earth's oceans—and it shouldn't even be liquid.",
                "claim_ids": ["c1"],
                "contains_hypothesis": False,
            },
            {
                "segment_index": 1,
                "text": "Beneath miles of fractured surface ice sits a massive global salty ocean kept liquid in complete darkness far from the Sun.",
                "claim_ids": ["c1"],
                "contains_hypothesis": False,
            },
            {
                "segment_index": 2,
                "text": "Jupiter's immense gravity stretches and compresses Europa's rocky core continuously, generating powerful internal tidal friction heat deep below.",
                "claim_ids": ["c2"],
                "contains_hypothesis": False,
            },
            {
                "segment_index": 3,
                "text": "That trapped thermal energy rises upward, melting ice from below and cracking the brittle frozen crust wide open.",
                "claim_ids": ["c2"],
                "contains_hypothesis": False,
            },
            {
                "segment_index": 4,
                "text": "Researchers hypothesize hydrothermal vents could power chemical reactions on its dark seafloor, though spacecraft have not directly confirmed them yet.",
                "claim_ids": ["c3"],
                "contains_hypothesis": True,
            },
        ]
        script_text = " ".join(s["text"] for s in segments)
        script_draft = {
            "project_id": "20261128-europa-plumes",
            "script_text": script_text,
            "narration_segments": segments,
        }
        storyboard = {
            "project_id": "20261128-europa-plumes",
            "aspect_ratio": "9:16",
            "veo_clips": [
                {
                    "clip_id": f"clip_0{i}",
                    "aspect_ratio": "9:16",
                    "duration_sec": 8,
                    "no_speech": True,
                    "no_text_in_video": True,
                    "audio_rule": "SFX and ambient sound only; zero spoken dialogue",
                    "prompt": f"3D scientific animation shot {i}",
                }
                for i in range(1, 5)
            ],
            "visual_timeline": [
                {"timeline_index": 0, "segment_index": 0, "visual_type": "veo_clip", "source_clip_id": "clip_01"},
                {"timeline_index": 1, "segment_index": 1, "visual_type": "closeup_crop", "source_clip_id": "clip_01", "crop_box": [0.15, 0.2, 0.7, 0.7]},
                {"timeline_index": 2, "segment_index": 2, "visual_type": "animated_diagram", "diagram_spec": {"title": "Tidal Flexing Core Heating", "elements": ["Gravity pull", "Core friction"]}},
                {"timeline_index": 3, "segment_index": 3, "visual_type": "veo_clip", "source_clip_id": "clip_03"},
                {"timeline_index": 4, "segment_index": 4, "visual_type": "kinetic_text", "callout_text": "HYPOTHESIS: SEAFLOOR VENTS"},
            ],
        }
        return script_draft, storyboard

    def test_config_seeds_match_specification(self):
        sources = json.loads((CONFIG_DIR / "sources.json").read_text(encoding="utf-8"))
        self.assertFalse(sources["radar"]["reddit"]["enabled"])
        self.assertEqual(sources["radar"]["google_trends_rss"]["is_boost_only"], True)

        pron = json.loads((CONFIG_DIR / "pronunciation_dict.json").read_text(encoding="utf-8"))
        self.assertEqual(pron["NASA"], "Nassa")
        self.assertEqual(pron["CERN"], "Surn")

        playbook = self._sample_playbook()
        self.assertEqual(playbook["word_count_min"], 75)
        self.assertEqual(playbook["word_count_max"], 120)
        self.assertEqual(playbook["word_count_target_min"], 90)
        self.assertEqual(playbook["word_count_target_max"], 110)
        self.assertEqual(playbook["veo_clip_count"], 4)

    def test_validator_accepts_valid_bundle(self):
        if self.mod_03 is None:
            self.skipTest("requests not installed locally; skipping import-dependent validator test")
        script_draft, storyboard = self._valid_script_and_storyboard()
        errors = self.mod_03.validate_production_bundle(
            self._sample_fact_check(), script_draft, storyboard, self._sample_playbook()
        )
        self.assertEqual(errors, [])

    def test_validator_rejects_consecutive_identical_and_uncovered_timeline(self):
        if self.mod_03 is None:
            self.skipTest("requests not installed locally")
        script_draft, storyboard = self._valid_script_and_storyboard()
        storyboard["visual_timeline"] = [
            {"timeline_index": 0, "segment_index": 0, "visual_type": "veo_clip", "source_clip_id": "clip_01"},
            {"timeline_index": 1, "segment_index": 1, "visual_type": "veo_clip", "source_clip_id": "clip_01"},
            # segments 2, 3, 4 intentionally omitted
        ]
        errors = self.mod_03.validate_production_bundle(
            self._sample_fact_check(), script_draft, storyboard, self._sample_playbook()
        )
        joined = " | ".join(errors)
        self.assertIn("Consecutive identical", joined)
        self.assertIn("unmapped", joined)

    def test_validator_rejects_banned_opener_and_rejected_claim(self):
        if self.mod_03 is None:
            self.skipTest("requests not installed locally")
        script_draft, storyboard = self._valid_script_and_storyboard()
        script_draft["script_text"] = "Did you know " + script_draft["script_text"]
        script_draft["narration_segments"][0]["claim_ids"] = ["c4"]
        errors = self.mod_03.validate_production_bundle(
            self._sample_fact_check(), script_draft, storyboard, self._sample_playbook()
        )
        joined = " | ".join(errors)
        self.assertIn("banned", joined.lower())
        self.assertIn("REJECTED claim", joined)
        self.assertIn("hook_max_words", joined)

    def test_generate_script_one_shot_self_repair(self):
        if self.mod_03 is None:
            self.skipTest("requests not installed locally")
        mod_02 = _load_module("02_generate_script.py", "mod_02")

        valid_draft, valid_sb = self._valid_script_and_storyboard()
        bad_output = {
            "script_text": "Too short script.",
            "narration_segments": [valid_draft["narration_segments"][0]],
            "veo_clips": valid_sb["veo_clips"],
            "visual_timeline": [valid_sb["visual_timeline"][0]],
        }
        repaired_output = {
            "script_text": valid_draft["script_text"],
            "narration_segments": valid_draft["narration_segments"],
            "veo_clips": valid_sb["veo_clips"],
            "visual_timeline": valid_sb["visual_timeline"],
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            work_dir = Path(tmpdir)
            (work_dir / "fact_check.json").write_text(
                json.dumps(self._sample_fact_check()), encoding="utf-8"
            )
            with patch.object(
                mod_02, "call_gemini_json", side_effect=[bad_output, repaired_output]
            ) as gemini_mock:
                repaired_draft, repaired_sb = mod_02.generate_script_and_storyboard(
                    CONFIG_DIR, work_dir
                )

        self.assertEqual(gemini_mock.call_count, 2)
        self.assertIn("outside required range", gemini_mock.call_args_list[1][0][0])
        self.assertEqual(
            self.mod_03.validate_production_bundle(
                self._sample_fact_check(), repaired_draft, repaired_sb, self._sample_playbook()
            ),
            [],
        )

    def test_radar_blocks_boost_only_candidates(self):
        if self.mod_01a is None:
            self.skipTest("requests not installed locally")
        raw = [
            {
                "title": "Random Celebrity Trend",
                "url": "https://trends.google.com/1",
                "summary": "Trending",
                "source_platform": "google_trends_rss",
                "is_boost_only": True,
            },
            {
                "title": "NASA Detects Water Plumes on Europa",
                "url": "https://science.nasa.gov/1",
                "summary": "Space telescope water plume discovery",
                "source_platform": "gdelt",
                "is_boost_only": False,
            },
            {
                "title": "Europa water plumes detected by NASA mission",
                "url": "https://en.wikipedia.org/wiki/Europa",
                "summary": "Europa ocean plumes",
                "source_platform": "wikimedia",
                "is_boost_only": False,
            },
        ]
        ranked = self.mod_01a.cluster_and_rank_candidates(raw, top_n=5)
        self.assertEqual(len(ranked), 1)
        self.assertIn("Europa", ranked[0]["topic_title"])

    def test_syndication_similarity_filter(self):
        if self.mod_01b is None:
            self.skipTest("requests not installed locally")
        press_release = (
            "NASA scientists announced today that high-resolution spectrometer data from the orbital spacecraft "
            "confirmed active saltwater plumes erupting along southern hemisphere fractures on Europa during periapsis."
        )
        sources = json.loads((CONFIG_DIR / "sources.json").read_text(encoding="utf-8"))
        candidate = {
            "topic_title": "NASA Europa plumes",
            "evidence_items": [
                {"url": "https://science.nasa.gov/europa", "title": "Europa Plumes", "summary": press_release},
                {"url": "https://www.reuters.com/europa", "title": "Europa Plumes", "summary": press_release},
            ],
        }
        ev = self.mod_01b.collect_tier_evidence(
            candidate, sources, enable_network_lookups=False
        )
        self.assertEqual(len(ev["tier1"]), 1)
        self.assertEqual(len(ev["tier2"]), 0)  # verbatim syndication rejected

    def test_headline_cleaning_keywords_and_mocked_resolvers(self):
        if self.mod_01a is None or self.mod_01b is None:
            self.skipTest("requests not installed locally")
        cleaned = self.mod_01a.clean_headline(
            "Scientists Discover a Quantum Twist on a 367 - Year - Old Physics Problem M4 . 4"
        )
        self.assertIn("367-Year-Old", cleaned)
        self.assertIn("M4.4", cleaned)
        kws = self.mod_01b.extract_core_keywords(cleaned, max_keywords=6)
        self.assertGreaterEqual(len(kws), 4)
        self.assertLessEqual(len(kws), 6)

        sources = json.loads((CONFIG_DIR / "sources.json").read_text(encoding="utf-8"))
        candidate = {
            "topic_title": "Scientists turn internet cables buried under the sea into an earthquake sensing system",
            "evidence_items": [
                {"url": "https://example-blog.org/subsea-cables", "title": "Subsea cables", "summary": "Test"}
            ],
        }

        html_resp = MagicMock(status_code=200, headers={"Content-Type": "text/html"})
        html_resp.text = (
            '<html><body><a href="https://www.science.org/doi/10.1126/science.test123">Study</a></body></html>'
        )
        gnews_resp = MagicMock(status_code=200)
        gnews_resp.text = (
            "<rss><channel><item>"
            "<title>Subsea internet cables detect earthquakes - BBC News</title>"
            "<link>https://news.google.com/rss/articles/CBMi123</link>"
            '<source url="https://www.bbc.com">BBC</source>'
            "</item></channel></rss>"
        )

        with patch.object(self.mod_01b, "request_with_backoff", side_effect=[html_resp, gnews_resp]):
            ev = self.mod_01b.collect_tier_evidence(
                candidate, sources, enable_network_lookups=True
            )
        self.assertEqual(len(ev["tier1"]), 1)
        self.assertEqual(ev["tier1"][0]["resolver"], "html_outbound")
        self.assertEqual(len(ev["tier2"]), 1)
        self.assertEqual(ev["tier2"][0]["resolver"], "google_news_rss")

    def test_match_cached_rss_with_fetch_rss_entries_shape(self):
        if self.mod_01b is None:
            self.skipTest("requests not installed locally")
        import common

        rss_xml = (
            "<rss><channel>"
            "<item>"
            "<title>Subsea internet cables detect offshore earthquake waves</title>"
            "<link>https://www.nature.com/articles/subsea-quake-test</link>"
            "<description>Fiber optic seafloor cables measure seismic waves.</description>"
            "<pubDate>Sat, 28 Nov 2026 08:00:00 GMT</pubDate>"
            "</item>"
            "<item>"
            "<title>How internet cables on the sea floor sense earthquakes</title>"
            "<link>https://www.bbc.com/news/science-environment-test</link>"
            "<description>Researchers use subsea telecom cables as seismic sensors.</description>"
            "<pubDate>Sat, 28 Nov 2026 09:00:00 GMT</pubDate>"
            "</item>"
            "</channel></rss>"
        )
        mock_resp = MagicMock(status_code=200, text=rss_xml)
        with patch.object(common, "request_with_backoff", return_value=mock_resp):
            entries = common.fetch_rss_entries("https://example.org/feed.xml")

        # Pass raw fetch_rss_entries output directly (contains 'summary', not 'snippet')
        self.assertNotIn("snippet", entries[0])
        sources = json.loads((CONFIG_DIR / "sources.json").read_text(encoding="utf-8"))
        t1_domains = [d for e in sources["tier1_primary"] for d in e["domains"]]
        t2_domains = [d for e in sources["tier2_independent"] for d in e["domains"]]

        t1_hits, t2_hits = self.mod_01b.match_cached_rss(
            ["internet", "cables", "earthquake", "sea"],
            entries,
            t1_domains,
            sources.get("tier1_suffixes", [".edu"]),
            t2_domains,
        )
        self.assertEqual(len(t1_hits), 1)
        self.assertEqual(t1_hits[0]["url"], "https://www.nature.com/articles/subsea-quake-test")
        self.assertEqual(len(t2_hits), 1)
        self.assertEqual(t2_hits[0]["url"], "https://www.bbc.com/news/science-environment-test")

    def test_gemini_model_default_and_env_override(self):
        if self.mod_01b is None:
            self.skipTest("requests not installed locally")
        import common

        self.assertEqual(common.DEFAULT_GEMINI_MODEL, "gemini-3.8-flash")
        mock_resp = MagicMock(status_code=200)
        mock_resp.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}}]
        }

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": ""}, clear=False):
            with patch.object(common, "request_with_backoff", return_value=mock_resp) as req_mock:
                out = common.call_gemini_json("hi", system_instruction="sys", thinking_level="LOW")
                self.assertTrue(out["ok"])
                self.assertIn("/gemini-3.8-flash:generateContent", req_mock.call_args[0][1])
                self.assertEqual(req_mock.call_args[1]["timeout_sec"], 120.0)
                gen_cfg = req_mock.call_args[1]["json"]["generationConfig"]
                self.assertEqual(gen_cfg["thinkingConfig"], {"thinkingLevel": "LOW"})
                for deprecated_key in ("temperature", "topP", "top_p", "topK", "top_k"):
                    self.assertNotIn(deprecated_key, gen_cfg)

        with patch.dict(
            os.environ, {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "gemini-3.9-flash"}, clear=False
        ):
            with patch.object(common, "request_with_backoff", return_value=mock_resp) as req_mock:
                common.call_gemini_json("hi", system_instruction="sys", thinking_level="MEDIUM")
                self.assertIn("/gemini-3.9-flash:generateContent", req_mock.call_args[0][1])

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=False):
            with self.assertRaises(ValueError):
                common.call_gemini_json("hi", system_instruction="sys", thinking_level="MINIMAL")

    def test_gemini_503_failover_chain_and_thinking_compat(self):
        if self.mod_01b is None:
            self.skipTest("requests not installed locally")
        import common

        resp_503 = MagicMock(status_code=503, headers={}, text="high demand")
        resp_200 = MagicMock(status_code=200, headers={})
        resp_200.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": '{"claims": []}'}]}}]
        }

        # Mock HTTP 503 across primary retries (3 requests: initial + 2 retries), then 200 on fallback
        with patch.dict(
            os.environ,
            {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "", "GEMINI_FALLBACK_MODELS": ""},
            clear=False,
        ):
            with patch.object(
                common.requests, "request", side_effect=[resp_503, resp_503, resp_503, resp_200]
            ) as req_mock:
                with patch.object(common.time, "sleep") as sleep_mock:
                    out = common.call_gemini_json("hi", system_instruction="sys", thinking_level="LOW")

        self.assertEqual(out, {"claims": []})
        self.assertEqual(req_mock.call_count, 4)
        # First 3 calls hit gemini-3.8-flash with thinkingConfig; 4th hits gemini-3.5-flash-lite without it
        self.assertIn("/gemini-3.8-flash:generateContent", req_mock.call_args_list[0][0][1])
        self.assertIn("thinkingConfig", req_mock.call_args_list[0][1]["json"]["generationConfig"])
        self.assertIn("/gemini-3.5-flash-lite:generateContent", req_mock.call_args_list[3][0][1])
        self.assertNotIn("thinkingConfig", req_mock.call_args_list[3][1]["json"]["generationConfig"])
        # Verify wider ~5s and ~12s retry sleeps on primary 503s
        sleeps = [c[0][0] for c in sleep_mock.call_args_list]
        self.assertEqual(len(sleeps), 2)
        self.assertGreaterEqual(sleeps[0], 5.0)
        self.assertGreaterEqual(sleeps[1], 12.0)
        self.assertLessEqual(sleeps[1], 15.0)

        # Verify reactive HTTP 400 strip of thinkingConfig on a custom override model
        resp_400 = MagicMock(
            status_code=400, headers={}, text="Unknown name 'thinkingConfig' in generationConfig"
        )
        with patch.dict(
            os.environ,
            {"GEMINI_API_KEY": "test-key", "GEMINI_FALLBACK_MODELS": "gemini-3.6-flash"},
            clear=False,
        ):
            with patch.object(common.requests, "request", side_effect=[resp_400, resp_200]) as req_mock:
                out2 = common.call_gemini_json(
                    "hi", system_instruction="sys", model="custom-3.8-experimental", thinking_level="LOW"
                )
        self.assertEqual(out2, {"claims": []})
        self.assertEqual(req_mock.call_count, 2)
        self.assertIn("thinkingConfig", req_mock.call_args_list[0][1]["json"]["generationConfig"])
        self.assertNotIn("thinkingConfig", req_mock.call_args_list[1][1]["json"]["generationConfig"])

        # Verify 01b and 03 default to gemini-3.5-flash-lite to save 3.8-flash quota, and log HTTP 429 accurately
        resp_429 = MagicMock(status_code=429, headers={}, text="rate limited")
        with patch.dict(
            os.environ,
            {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "", "GEMINI_FALLBACK_MODELS": ""},
            clear=False,
        ):
            with patch.object(
                common.requests, "request", side_effect=[resp_429, resp_429, resp_429, resp_200]
            ) as req_mock:
                with patch.object(common.time, "sleep"):
                    out_429 = common.call_gemini_json(
                        "hi",
                        system_instruction="sys",
                        default_model="gemini-3.5-flash-lite",
                        default_fallbacks=["gemini-3.8-flash", "gemini-3.6-flash"],
                        thinking_level="LOW",
                    )
        self.assertEqual(out_429, {"claims": []})
        self.assertIn("/gemini-3.5-flash-lite:generateContent", req_mock.call_args_list[0][0][1])
        self.assertIn("/gemini-3.8-flash:generateContent", req_mock.call_args_list[3][0][1])

    def test_verify_script_one_shot_auditor_revision(self):
        if self.mod_03 is None:
            self.skipTest("requests not installed locally")

        script_draft, storyboard = self._valid_script_and_storyboard()
        fact_check = self._sample_fact_check()
        revised_segments = list(script_draft["narration_segments"])
        revised_segments[4] = {
            **revised_segments[4],
            "text": "Scientists hypothesize hydrothermal vents might exist on its dark seafloor, though spacecraft have not confirmed them.",
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            work_dir = Path(tmpdir)
            (work_dir / "fact_check.json").write_text(json.dumps(fact_check), encoding="utf-8")
            (work_dir / "script_draft.json").write_text(json.dumps(script_draft), encoding="utf-8")
            (work_dir / "storyboard.json").write_text(json.dumps(storyboard), encoding="utf-8")

            with patch.object(
                self.mod_03,
                "call_gemini_json",
                side_effect=[
                    {"approved": False, "issues": ["Segment 4 overstates"], "unsupported_segments": [4]},
                    {"narration_segments": revised_segments},
                    {"approved": True, "issues": [], "unsupported_segments": []},
                ],
            ) as gemini_mock:
                report = self.mod_03.verify_script_bundle(CONFIG_DIR, work_dir)

            self.assertTrue(report["passed"])
            self.assertTrue(report["revision_attempted"])
            self.assertEqual(gemini_mock.call_count, 3)
            self.assertEqual(gemini_mock.call_args_list[0][1]["default_model"], "gemini-3.5-flash-lite")
            saved_draft = json.loads((work_dir / "script_draft.json").read_text(encoding="utf-8"))
            self.assertIn("might exist", saved_draft["script_text"])

            # Verify fail-closed if second audit still rejects
            with patch.object(
                self.mod_03,
                "call_gemini_json",
                side_effect=[
                    {"approved": False, "issues": ["Still overstated"], "unsupported_segments": [4]},
                    {"narration_segments": revised_segments},
                    {"approved": False, "issues": ["Still overstated after revision"], "unsupported_segments": [4]},
                ],
            ):
                with self.assertRaises(SystemExit) as ctx:
                    self.mod_03.verify_script_bundle(CONFIG_DIR, work_dir)
                self.assertEqual(ctx.exception.code, 1)

    def test_gemini_list_responses_handled_defensively(self):
        if self.mod_01b is None or self.mod_03 is None:
            self.skipTest("requests not installed locally")
        import common

        evidence = {
            "tier1": [{"url": "https://science.nasa.gov/0", "title": "T1", "snippet": "Europa ocean"}],
            "tier2": [{"url": "https://www.bbc.com/0", "title": "T2", "snippet": "Europa news"}],
        }
        top_level_list = [
            {
                "claim_id": "c1",
                "claim": "Europa has a subsurface ocean.",
                "source_url": "https://science.nasa.gov/0",
                "published_date": "2026-11-28",
                "tier": 1,
                "status": "VERIFIED",
            }
        ]
        with patch.object(self.mod_01b, "call_gemini_json", return_value=top_level_list):
            claims = self.mod_01b.extract_claim_ledger({"topic_title": "Europa"}, evidence)
        self.assertEqual(len(claims), 1)
        self.assertEqual(claims[0]["status"], "VERIFIED")

        # Single-element list wrapper unwrapping + invalid schema rejection
        self.assertEqual(common.unwrap_gemini_dict([{"approved": True}]), {"approved": True})
        with self.assertRaises(ValueError):
            common.unwrap_gemini_dict([{"a": 1}, {"b": 2}])
        with self.assertRaises(ValueError):
            common.unwrap_gemini_dict("not-a-dict")

        # Auditor unwraps single-element list wrapper
        with patch.object(
            self.mod_03,
            "call_gemini_json",
            return_value=[{"approved": True, "issues": [], "unsupported_segments": []}],
        ):
            audit = self.mod_03.run_stateless_auditor(
                self._sample_fact_check(), self._valid_script_and_storyboard()[0]
            )
            self.assertTrue(audit["approved"])

    def test_extract_claim_ledger_caps_evidence_and_snippets(self):
        if self.mod_01b is None:
            self.skipTest("requests not installed locally")

        long_text = "A" * 2500
        evidence = {
            "tier1": [
                {"url": f"https://science.nasa.gov/{i}", "title": f"T1-{i}", "snippet": long_text}
                for i in range(5)
            ],
            "tier2": [
                {"url": f"https://www.bbc.com/{i}", "title": f"T2-{i}", "snippet": long_text}
                for i in range(4)
            ],
        }
        with patch.object(
            self.mod_01b,
            "call_gemini_json",
            return_value={
                "claims": [
                    {
                        "claim_id": "c1",
                        "claim": "Test claim",
                        "source_url": "https://science.nasa.gov/0",
                        "published_date": "2026-11-28",
                        "tier": 1,
                        "status": "VERIFIED",
                    }
                ]
            },
        ) as gemini_mock:
            claims = self.mod_01b.extract_claim_ledger({"topic_title": "Europa"}, evidence)

        self.assertEqual(len(claims), 1)
        sent_prompt = gemini_mock.call_args[0][0]
        self.assertEqual(gemini_mock.call_args[1]["thinking_level"], "LOW")
        self.assertIn("https://science.nasa.gov/2", sent_prompt)
        self.assertNotIn("https://science.nasa.gov/3", sent_prompt)
        self.assertIn("https://www.bbc.com/1", sent_prompt)
        self.assertNotIn("https://www.bbc.com/2", sent_prompt)
        self.assertNotIn("A" * 1001, sent_prompt)

    def test_backoff_caps_delay_and_gdelt_circuit_breaker(self):
        if self.mod_01b is None:
            self.skipTest("requests not installed locally")
        import common

        resp_429 = MagicMock(status_code=429, headers={"Retry-After": "120"})
        resp_200 = MagicMock(status_code=200, headers={})
        with patch.object(common.requests, "request", side_effect=[resp_429, resp_200]):
            with patch.object(common.time, "sleep") as sleep_mock:
                out = common.request_with_backoff("GET", "https://example.org", max_retries=2)
                self.assertEqual(out.status_code, 200)
                sleep_mock.assert_called_once()
                self.assertLessEqual(sleep_mock.call_args[0][0], 15.0)

        gdelt_state = {"disabled": False}
        with patch.object(self.mod_01b, "request_with_backoff", return_value=resp_429) as req_mock:
            first = self.mod_01b._query_gdelt_for_domains(
                ["europa", "ocean"], ["nasa.gov"], gdelt_state=gdelt_state
            )
            second = self.mod_01b._query_gdelt_for_domains(
                ["europa", "ocean"], ["reuters.com"], gdelt_state=gdelt_state
            )
        self.assertEqual(first, [])
        self.assertEqual(second, [])
        self.assertTrue(gdelt_state["disabled"])
        self.assertEqual(req_mock.call_count, 1)

    def test_commercial_alignment_guard_and_ctc_viterbi(self):
        if self.mod_04 is None:
            self.skipTest("onnxruntime/numpy/huggingface_hub not installed locally")
        import numpy as np

        with self.assertRaises(RuntimeError):
            self.mod_04.assert_commercial_alignment_model("MMS_FA", "MahmoudAshraf/mms-300m-1130-forced-aligner")
        self.mod_04.assert_commercial_alignment_model(
            "WAV2VEC2_ASR_BASE_960H", "onnx-community/wav2vec2-base-960h-ONNX"
        )

        # Verify pronunciation dictionary only mutates TTS string, not display words
        pron = json.loads((CONFIG_DIR / "pronunciation_dict.json").read_text(encoding="utf-8"))
        self.assertEqual(self.mod_04.apply_pronunciation_dict("NASA and CERN", pron), "Nassa and Surn")

        # Verify CTC Viterbi alignment on synthetic log-probs
        log_probs = np.full((12, 30), -10.0, dtype=np.float64)
        tokens = [7, 8, 9]
        log_probs[0:4, 7] = -0.1
        log_probs[4:8, 8] = -0.1
        log_probs[8:12, 9] = -0.1
        segs = self.mod_04.ctc_viterbi_align(log_probs, tokens, blank_id=0)
        self.assertEqual(len(segs), 3)
        self.assertEqual(segs[0][0], 0)
        self.assertEqual(segs[-1][0], 2)

    def test_analytics_reports_unavailable_without_fabricating(self):
        if self.mod_07 is None:
            self.skipTest("google-api-python-client not installed locally")
        mock_yt_data = MagicMock()
        mock_yt_data.search().list().execute.return_value = {
            "items": [{"id": {"videoId": "vid123"}, "snippet": {"title": "Europa Short", "publishedAt": "2026-11-25"}}]
        }
        mock_yt_analytics = MagicMock()
        # Simulate empty/unpopulated analytics response
        mock_yt_analytics.reports().query().execute.return_value = {"rows": []}

        with tempfile.TemporaryDirectory() as tmpdir:
            report_path = self.mod_07.generate_weekly_report(
                CONFIG_DIR, Path(tmpdir), yt_data=mock_yt_data, yt_analytics=mock_yt_analytics
            )
            content = report_path.read_text(encoding="utf-8")
            self.assertIn("UNAVAILABLE", content)
            self.assertIn("vid123", content)


if __name__ == "__main__":
    unittest.main()
