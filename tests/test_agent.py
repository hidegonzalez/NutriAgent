"""
NutriAgent - Automated Test & Clinical Verification Suite
Module: tests/test_agent.py
Description: Validates clinical safety zero-violation (CVR=0%), TFDA-11 food allergen
isolation (AVR=0%), never-relax empty pool handling, dynamic TDEE & plausibility checks,
geospatial LBS accuracy, online preference adaptation, and ChatGPT-style conversational agent.
"""

import unittest
import json
from pathlib import Path
import numpy as np

from src.agent import NutriAgent
from src.clinical_rules import ClinicalRulesEngine
from src.iot_pipeline import IoTPipeline
from src.spatial_lbs import SpatialLBSEngine
from src.recommender import GeminiRecommender, DRLRecommender

BASE_DIR = Path(__file__).resolve().parent.parent
PROFILES_PATH = BASE_DIR / "data" / "sample_health_reports.json"


class TestNutriAgent(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        with open(PROFILES_PATH, "r", encoding="utf-8") as f:
            cls.profiles = {p["profile_id"]: p for p in json.load(f)}
        cls.agent = NutriAgent()

    def test_01_clinical_zero_violation_hypertension(self):
        """Verify that Stage-1 Hypertension profile NEVER receives high-sodium (>700mg) or deep-fried meals."""
        p_hyp = self.profiles["P_001_HYPERTENSION"]
        res = self.agent.run_recommendation(
            user_profile=p_hyp,
            user_lat=25.0135,
            user_lon=121.5342,
            activity_preset="moderate"
        )
        self.assertEqual(res["status"], "success")
        for meal in res["recommendations"]:
            self.assertLessEqual(
                meal["sodium_mg"], 700,
                f"Clinical Violation: Meal {meal['dish_name']} has sodium {meal['sodium_mg']} > 700mg!"
            )
            self.assertFalse(
                meal["is_deep_fried"],
                f"Clinical Violation: Meal {meal['dish_name']} is deep fried!"
            )
            self.assertTrue(meal.get("numerical_consistency_verified", False))

    def test_02_clinical_zero_violation_gout(self):
        """Verify that Hyperuricemia/Gout profile NEVER receives high purine or rich broth meals."""
        p_gout = self.profiles["P_003_GOUT_HYPERURICEMIA"]
        res = self.agent.run_recommendation(
            user_profile=p_gout,
            user_lat=25.0135,
            user_lon=121.5342,
            activity_preset="moderate"
        )
        for meal in res["recommendations"]:
            self.assertNotEqual(
                meal.get("purine_level"), "High",
                f"Clinical Violation: High Purine meal recommended to gout patient: {meal['dish_name']}"
            )

    def test_03_dynamic_tdee_and_plausibility_check(self):
        """Verify dynamic TDEE scaling, 900 kcal single-meal cap, and vibration artifact filtering."""
        p_ath = self.profiles["P_004_FITNESS_ATHLETE"]
        pipeline = IoTPipeline(damping_factor=0.65)

        tele_sedentary = pipeline.fetch_user_telemetry(p_ath, mock_preset="sedentary")
        budget_sedentary = pipeline.calculate_dynamic_budget(p_ath, tele_sedentary, meal_type="lunch")

        tele_active = pipeline.fetch_user_telemetry(p_ath, mock_preset="high_active")
        budget_active = pipeline.calculate_dynamic_budget(p_ath, tele_active, meal_type="lunch")

        self.assertGreater(budget_active["dynamic_tdee_kcal"], budget_sedentary["dynamic_tdee_kcal"])
        self.assertLessEqual(budget_active["target_meal_calories"], 900.0)

        # Verify vehicle vibration artifact detection (15,000 steps with 66 bpm resting HR)
        tele_vib = pipeline.fetch_user_telemetry(p_ath, mock_preset="vibration_artifact")
        self.assertFalse(tele_vib["plausibility_passed"])
        self.assertTrue(tele_vib["low_confidence"])
        self.assertLess(tele_vib["step_count"], 15000)

    def test_04_spatial_lbs_radius_filtering(self):
        """Verify spatial retrieval computes non-negative distances and sorts properly."""
        lbs = SpatialLBSEngine()
        meals = lbs.retrieve_nearby_meals(user_lat=25.0135, user_lon=121.5342, radius_km=1.2)
        self.assertGreater(len(meals), 0)
        for m in meals:
            self.assertIn("distance_km", m)
            self.assertIn("walking_time_min", m)
            self.assertLessEqual(m["distance_km"], 2.5)

    def test_05_online_preference_feedback(self):
        """Verify that user negative feedback ('too_oily') penalizes savory weights and boosts clean weights."""
        p_healthy = self.profiles["P_005_HEALTHY_SEDENTARY"]
        init_savory = float(self.agent.drl.user_flavor_weights[1])

        res = self.agent.run_recommendation(
            user_profile=p_healthy,
            user_lat=25.0135,
            user_lon=121.5342
        )
        rec_id = res["recommendations"][0]["meal_id"]

        self.agent.handle_user_feedback(rec_id, "too_oily")
        fb_res = self.agent.handle_user_feedback(rec_id, "too_oily")

        self.assertEqual(fb_res["status"], "success")
        updated_savory = float(self.agent.drl.user_flavor_weights[1])
        self.assertLess(
            updated_savory, init_savory,
            "Savory weight must decrease after 'too_oily' feedback"
        )

    def test_06_food_allergen_zero_violation_seafood_and_tfda11(self):
        """Verify that user with seafood/TFDA-11 allergy NEVER receives conflicting meals."""
        p_hyp = self.profiles["P_001_HYPERTENSION"]  # Has "seafood" allergy
        res = self.agent.run_recommendation(
            user_profile=p_hyp,
            user_lat=25.0135,
            user_lon=121.5342
        )
        self.assertEqual(res["status"], "success")
        for meal in res["recommendations"]:
            meal_allergens = meal.get("allergens", [])
            for forbidden in ["seafood", "fish", "shellfish", "crustacean"]:
                self.assertNotIn(
                    forbidden, meal_allergens,
                    f"Allergen Violation: Meal {meal['dish_name']} contains allergen {forbidden}!"
                )

    def test_07_food_allergen_custom_input_peanuts(self):
        """Verify that passing dynamic custom allergen 'peanuts' strictly prunes peanut noodle meals."""
        p_athlete = self.profiles["P_004_FITNESS_ATHLETE"]
        res = self.agent.run_recommendation(
            user_profile=p_athlete,
            user_lat=25.0135,
            user_lon=121.5342,
            custom_allergens=["peanuts"]
        )
        self.assertEqual(res["status"], "success")
        for meal in res["recommendations"]:
            meal_allergens = meal.get("allergens", [])
            self.assertNotIn("peanuts", meal_allergens)
            self.assertNotEqual(meal["meal_id"], "NOO_001")

    def test_08_never_relax_rules_on_empty_safe_pool(self):
        """Verify Proposal Section 5.7 fix: when SafePool is empty, NEVER relax clinical rules."""
        extreme_profile = self.profiles["P_001_HYPERTENSION"].copy()
        extreme_profile["metrics"] = {
            "blood_pressure_systolic": 160,
            "blood_pressure_diastolic": 100,
            "fasting_glucose_mg_dl": 140,
            "ldl_c_mg_dl": 160,
            "uric_acid_mg_dl": 9.0
        }
        # Pass an artificial candidate list where every item violates hypertension sodium > 700mg
        unsafe_catalog = [
            {
                "meal_id": "UNSAFE_1",
                "store_name": "測試店",
                "dish_name": "高鈉非油炸湯麵",
                "coordinates": {"lat": 25.0135, "lon": 121.5342},
                "calories_kcal": 500,
                "protein_g": 20,
                "fat_g": 10,
                "saturated_fat_g": 2.0,
                "sodium_mg": 1400,
                "is_deep_fried": False,
                "allergens": [],
                "price_twd": 100
            }
        ]
        safe_pool = self.agent.clinical_rules.filter_safe_candidates(unsafe_catalog, extreme_profile)
        self.assertEqual(len(safe_pool), 0)
        tips = self.agent.clinical_rules.generate_order_tips(unsafe_catalog, extreme_profile)
        self.assertGreater(len(tips), 0)

    def test_09_conversational_chat_agent(self):
        """Verify ChatGPT-style multi-turn chat() workflow returns grounded reply, trace, and Top-3 cards."""
        p_hyp = self.profiles["P_001_HYPERTENSION"]
        chat_res = self.agent.chat(
            user_message="中午在公館附近，幫我推薦適合高血壓且不含海鮮的清淡午餐！",
            user_profile=p_hyp,
            user_lat=25.0135,
            user_lon=121.5342
        )
        self.assertEqual(chat_res["status"], "success")
        self.assertTrue(len(chat_res["reply"]) > 20)
        self.assertGreaterEqual(len(chat_res["reasoning_trace"]), 3)
        self.assertGreater(len(chat_res["recommendations"]), 0)

    def test_10_far_coordinates_no_recursion_error(self):
        """Verify coordinates outside 2.5km radius expand once without RecursionError and return no_compliant_meal."""
        p_hyp = self.profiles["P_001_HYPERTENSION"]
        res = self.agent.run_recommendation(
            user_profile=p_hyp,
            user_lat=24.1500,
            user_lon=120.6700,
            activity_preset="moderate"
        )
        self.assertEqual(res["status"], "no_compliant_meal")
        self.assertEqual(len(res["recommendations"]), 0)
        self.assertGreater(len(res["order_tips"]), 0)

    def test_11_google_fit_auto_activity_classification(self):
        """Verify automatic activity classification from wearable metrics without manual dropdowns."""
        pipe = IoTPipeline()
        self.assertEqual(pipe.classify_activity_level(1500, 90, 68)[0], "sedentary")
        self.assertEqual(pipe.classify_activity_level(6500, 300, 82)[0], "moderate")
        self.assertEqual(pipe.classify_activity_level(12500, 620, 112)[0], "high_active")

        p = self.profiles["P_004_FITNESS_ATHLETE"]
        auto_tele = pipe.auto_resolve_telemetry(
            p,
            live_telemetry={"step_count": 13000, "active_calories_kcal": 610, "heart_rate_avg_bpm": 118, "fit_connected": True}
        )
        self.assertEqual(auto_tele["activity_level"], "high_active")
        self.assertTrue(auto_tele["plausibility_passed"])

    def test_12_transport_mode_and_radius_eta(self):
        """Verify transport mode ETA calculation (scooter faster than walking) and custom radius."""
        lbs = SpatialLBSEngine()
        walk_meals = lbs.retrieve_nearby_meals(25.0135, 121.5342, radius_km=2.5, transport_mode="walking")
        scooter_meals = lbs.retrieve_nearby_meals(25.0135, 121.5342, radius_km=5.0, transport_mode="scooter")
        self.assertGreater(len(walk_meals), 0)
        self.assertGreater(len(scooter_meals), 0)
        # Find a meal ~0.9 km away (FM_001) to compare walking vs scooter ETA
        w_fm = next(m for m in walk_meals if m["meal_id"] == "FM_001")
        s_fm = next(m for m in scooter_meals if m["meal_id"] == "FM_001")
        self.assertEqual(s_fm["transport_label"], "機車")
        self.assertLess(s_fm["travel_time_min"], w_fm["travel_time_min"])

    def test_13_multi_platform_wearable_hub(self):
        """Verify all 6 mainstream wearable providers are registered and device webhooks auto-classify."""
        pipe = IoTPipeline()
        for key in ("google_fit", "apple_health", "health_connect", "fitbit", "strava", "oura"):
            self.assertIn(key, pipe.SUPPORTED_PROVIDERS)

        # Apple Health iOS Shortcut push
        ah = pipe.parse_device_push_payload(
            {"provider": "apple_health", "steps": 11800, "active_kcal": 540, "heart_rate": 112}
        )
        self.assertEqual(ah["provider"], "apple_health")
        self.assertEqual(ah["activity_level"], "high_active")
        self.assertTrue(ah["fit_connected"])

        # Android Health Connect vibration artifact push (14,000 steps at resting 65 bpm)
        hc = pipe.parse_device_push_payload(
            {"provider": "health_connect", "steps": 14000, "active_kcal": 620, "heart_rate": 65}
        )
        self.assertFalse(hc["plausibility_passed"])
        self.assertEqual(hc["activity_level"], "sedentary")

    def test_14_user_friendly_manual_wearable_sync(self):
        """Verify 3-second manual watch steps input auto-estimates calories and classifies activity level."""
        pipe = IoTPipeline()
        # User only enters steps=8800 (calories & HR omitted -> auto-estimated)
        m1 = pipe.parse_device_push_payload({"steps": 8800, "active_kcal": None, "heart_rate": None})
        self.assertEqual(m1["step_count"], 8800)
        self.assertGreater(m1["active_calories_kcal"], 300.0)
        self.assertEqual(m1["activity_level"], "moderate")

        # User enters high workout steps & HR
        m2 = pipe.parse_device_push_payload({"steps": 12800, "active_kcal": 580, "heart_rate": 116})
        self.assertEqual(m2["activity_level"], "high_active")
        self.assertTrue(m2["plausibility_passed"])

    def test_15_exclude_convenience_stores_and_diversity(self):
        """Verify '不要超商' deterministically excludes all convenience stores and persists across turns."""
        fresh_agent = NutriAgent()
        p_healthy = self.profiles["P_005_HEALTHY_SEDENTARY"]

        # Turn 1: User says '不要超商'
        res1 = fresh_agent.chat(
            user_message="不要超商，想吃低碳低油高蛋白",
            user_profile=p_healthy,
            user_lat=25.0135,
            user_lon=121.5342
        )
        self.assertEqual(res1["status"], "success")
        self.assertIn("便利商店", res1["intent_info"]["excluded_categories"])
        self.assertNotIn("便利商店", res1["intent_info"]["included_categories"])
        self.assertGreater(len(res1["recommendations"]), 0)
        for meal in res1["recommendations"]:
            self.assertNotEqual(meal["store_category"], "便利商店")
            self.assertTrue(meal.get("maps_url", "").startswith("https://www.google.com/maps/"))

        # Turn 2: Follow-up message still remembers '不要超商'
        res2 = fresh_agent.chat(
            user_message="換別家看看",
            user_profile=p_healthy,
            user_lat=25.0135,
            user_lon=121.5342
        )
        self.assertGreater(len(res2["recommendations"]), 0)
        for meal in res2["recommendations"]:
            self.assertNotEqual(meal["store_category"], "便利商店")

        # Default session without explicit convenience request caps convenience stores to <= 1 in Top-3
        default_agent = NutriAgent()
        res_def = default_agent.run_recommendation(
            user_profile=p_healthy,
            user_lat=25.0135,
            user_lon=121.5342
        )
        conv_count = sum(1 for m in res_def["recommendations"] if m.get("store_category") == "便利商店")
        self.assertLessEqual(conv_count, 1)

    def test_16_accept_meal_returns_selected_without_rerecommendation(self):
        """Verify selecting a recommended meal confirms it with a Maps URL and does NOT re-recommend."""
        fresh_agent = NutriAgent()
        p_healthy = self.profiles["P_005_HEALTHY_SEDENTARY"]
        res1 = fresh_agent.chat(
            user_message="推薦附近餐廳",
            user_profile=p_healthy,
            user_lat=25.0135,
            user_lon=121.5342
        )
        chosen_dish = res1["recommendations"][0]["dish_name"]
        res2 = fresh_agent.chat(
            user_message=f"就吃【{chosen_dish}】",
            user_profile=p_healthy,
            user_lat=25.0135,
            user_lon=121.5342
        )
        self.assertEqual(res2["status"], "success")
        self.assertEqual(res2.get("action"), "meal_selected")
        self.assertEqual(res2["selected_meal"]["dish_name"], chosen_dish)
        self.assertTrue(res2["selected_meal"]["maps_url"].startswith("https://www.google.com/maps/"))
        self.assertEqual(len(res2["recommendations"]), 0)

    def test_17_google_maps_links_exact_vs_area_fallback(self):
        """Verify exact coordinates generate maps/dir links while area fallback generates maps/search links."""
        exact_links = SpatialLBSEngine.build_maps_links(
            {"store_name": "能量小姐 台大店", "lbs_source": "local_catalog", "coordinates": {"lat": 25.015, "lon": 121.536}},
            transport_mode="walking"
        )
        self.assertIn("google.com/maps/dir/?api=1&destination=25.015,121.536&travelmode=walking", exact_links["maps_url"])

        area_links = SpatialLBSEngine.build_maps_links(
            {"store_name": "健康輕食餐盒 (新竹縣竹北市周邊)", "store_category": "健康餐盒", "lbs_source": "chain_standard_nearby", "coordinates": {"lat": 24.83, "lon": 121.01}},
            transport_mode="walking",
            area_name="新竹縣竹北市",
            maps_keyword="健康餐盒"
        )
        self.assertIn("google.com/maps/search/?api=1&query=", area_links["maps_url"])
        self.assertNotIn("24.83,121.01", area_links["maps_url"])

    def test_18_google_places_live_mapping(self):
        """Verify Google Places live store links prefer direct googleMapsUri and map restaurant types."""
        lbs = SpatialLBSEngine()
        direct = SpatialLBSEngine.build_maps_links(
            {
                "store_name": "這一鍋 竹北光明殿",
                "lbs_source": "google_places_live",
                "google_maps_uri": "https://maps.google.com/?cid=11447231364037503928",
                "coordinates": {"lat": 24.831, "lon": 121.012}
            },
            transport_mode="walking"
        )
        self.assertEqual(direct["maps_url"], "https://maps.google.com/?cid=11447231364037503928")
        self.assertEqual(lbs._match_google_place_prefix({"name": "這一鍋 竹北光明殿", "cuisine": "hot_pot_restaurant"}), "HOT_")
        self.assertEqual(lbs._match_google_place_prefix({"name": "Starbucks星巴克", "cuisine": "cafe"}), "CAFE_")
        self.assertEqual(lbs._match_google_place_prefix({"name": "野餐，日-健康餐盒（新竹竹北店）", "cuisine": "restaurant"}), "FIT_")
        self.assertIsNone(lbs._match_google_place_prefix({"name": "麥當勞-竹北中華餐廳", "cuisine": "fast_food_restaurant"}))
        self.assertIsNone(lbs._match_google_place_prefix({"name": "(郎)港式鮮肉包 - 竹北店", "cuisine": "restaurant"}))
        self.assertIsNone(lbs._match_google_place_prefix({"name": "永和豆漿", "cuisine": "breakfast_restaurant"}))

    def test_19_health_report_ocr_parsing_and_endpoint(self):
        """Verify health checkup OCR sanitizer clamps/parses biomarkers & allergens and /api/health/ocr works."""
        sanitized = GeminiRecommender._sanitize_health_ocr_payload({
            "gender": "男",
            "age": "34 歲",
            "height_cm": "173.5 cm",
            "weight_kg": "74 kg",
            "blood_pressure": "142/92 mmHg",
            "fasting_glucose_mg_dl": "112 mg/dL",
            "uric_acid_mg_dl": "7.6",
            "ldl_c_mg_dl": "145",
            "egfr_ml_min": ">88",
            "allergens": ["花生", "海鮮", "牛奶"]
        })
        self.assertEqual(sanitized["gender"], "male")
        self.assertEqual(sanitized["age"], 34)
        self.assertEqual(sanitized["height_cm"], 173.5)
        self.assertEqual(sanitized["weight_kg"], 74.0)
        self.assertEqual(sanitized["blood_pressure_systolic"], 142)
        self.assertEqual(sanitized["blood_pressure_diastolic"], 92)
        self.assertEqual(sanitized["fasting_glucose_mg_dl"], 112.0)
        self.assertEqual(sanitized["uric_acid_mg_dl"], 7.6)
        self.assertEqual(sanitized["ldl_c_mg_dl"], 145.0)
        self.assertEqual(sanitized["egfr_ml_min"], 88.0)
        self.assertEqual(set(sanitized["allergens"]), {"peanuts", "seafood", "dairy"})

        # Out-of-bounds garbage numbers must be dropped safely
        bad = GeminiRecommender._sanitize_health_ocr_payload({
            "blood_pressure_systolic": 9999,
            "uric_acid_mg_dl": -5,
            "age": 3
        })
        self.assertEqual(bad, {})

        # Verify Flask /api/health/ocr endpoint validation & mocked extraction
        from unittest.mock import patch
        from app import app as flask_app, agent as app_agent

        client = flask_app.test_client()
        r_empty = client.post("/api/health/ocr", json={})
        self.assertEqual(r_empty.status_code, 400)

        with patch.object(app_agent.drl, "extract_health_report_from_image", return_value=(sanitized, None)):
            r_ok = client.post("/api/health/ocr", json={"image_base64": "ZmFrZQ==", "mime_type": "image/jpeg"})
            self.assertEqual(r_ok.status_code, 200)
            payload = r_ok.get_json()
            self.assertEqual(payload["status"], "success")
            self.assertEqual(payload["extracted"]["blood_pressure_systolic"], 142)
            self.assertGreaterEqual(payload["recognized_count"], 10)


    def test_20_presentation_tour_examples(self):
        """v2.7: the tour renders, and every example question in the gallery behaves as advertised offline."""
        import os
        from unittest.mock import patch
        from app import app as flask_app, agent as app_agent, TOUR_EXAMPLE_PROMPTS, TOUR_DEMO_PERSONA

        persona = TOUR_DEMO_PERSONA
        payload = {
            "custom_profile": {
                "age": persona["age"], "gender": persona["gender"],
                "height_cm": persona["height_cm"], "weight_kg": persona["weight_kg"],
                "metrics": {
                    "blood_pressure_systolic": persona["sbp"], "blood_pressure_diastolic": persona["dbp"],
                    "fasting_glucose_mg_dl": persona["glucose"], "uric_acid_mg_dl": persona["uric"],
                    "ldl_c_mg_dl": persona["ldl"], "egfr_ml_min": persona["egfr"],
                },
            },
            "allergens": persona["allergens"],
            "lat": persona["lat"], "lon": persona["lon"],
            "radius_km": 1.2, "transport_mode": "walking", "meal_type": "lunch",
        }

        def ask(client, text):
            r = client.post("/api/chat", json=dict(payload, message=text))
            self.assertEqual(r.status_code, 200, text)
            data = r.get_json()
            self.assertEqual(data["status"], "success", text)
            return data

        saved_key = app_agent.drl.api_key
        app_agent.drl.api_key = ""
        try:
            with patch.dict(os.environ, {"GEMINI_API_KEY": "", "GOOGLE_MAPS_API_KEY": ""}):
                # 1. The index page carries the tour button, the engine, and the same prompt list
                html = flask_app.test_client().get("/").get_data(as_text=True)
                self.assertIn('id="btnTour"', html)
                self.assertIn("function startTour()", html)
                start = html.index("const TOUR_PROMPTS = ") + len("const TOUR_PROMPTS = ")
                rendered = json.loads(html[start:html.index(";\n", start)])
                self.assertEqual(rendered, TOUR_EXAMPLE_PROMPTS)
                self.assertEqual({p["group"] for p in TOUR_EXAMPLE_PROMPTS}, {"common", "unexpected", "followup"})

                # 2. Every question returns its declared behaviour
                for item in TOUR_EXAMPLE_PROMPTS:
                    client = flask_app.test_client()
                    expect = item["expect"]
                    if item["group"] == "followup":
                        first = ask(client, "中午在公館，想吃清爽的便當")
                        self.assertGreater(len(first["recommendations"]), 0)
                    data = ask(client, item["text"])
                    info = data.get("intent_info") or {}
                    recs = data.get("recommendations") or []
                    if expect == "recommend":
                        self.assertGreater(len(recs), 0)
                    elif expect == "high_active":
                        self.assertEqual(info.get("activity_preset"), "high_active")
                        self.assertGreater(len(recs), 0)
                    elif expect == "sedentary":
                        self.assertEqual(info.get("activity_preset"), "sedentary")
                        self.assertGreater(len(recs), 0)
                    elif expect == "exclude_convenience":
                        self.assertIn("便利商店", info.get("excluded_categories", []))
                        self.assertGreater(len(recs), 0)
                        for meal in recs:
                            self.assertNotEqual(meal.get("store_category"), "便利商店")
                    elif expect == "location":
                        self.assertEqual(info.get("location_label"), "信義微風商圈")
                        self.assertGreater(len(recs), 0)
                    elif expect == "explain":
                        self.assertEqual(info.get("intent"), "explain_violation")
                        self.assertIn("攔截原因", data["reply"])
                    elif expect == "many_allergens":
                        self.assertTrue({"seafood", "dairy", "soy", "gluten", "sesame"} <= set(info.get("detected_allergens", [])))
                        self.assertGreater(len(recs), 0)
                    elif expect in ("too_oily", "skip"):
                        self.assertEqual(info.get("feedback_type"), expect)
                        self.assertIsNotNone(data.get("feedback_update"))
                        self.assertGreater(len(recs), 0)
                    elif expect == "accept":
                        self.assertEqual(data.get("action"), "meal_selected")
                        self.assertTrue(data["selected_meal"]["maps_url"].startswith("https://www.google.com/maps/"))
                    else:
                        self.fail(f"unknown expectation {expect!r} for {item['text']}")
        finally:
            app_agent.drl.api_key = saved_key

    def test_21_no_duplicate_stores_within_same_conversation(self):
        """Verify the same conversation does not repeat already-recommended stores across turns."""
        fresh_agent = NutriAgent()
        p_healthy = self.profiles["P_005_HEALTHY_SEDENTARY"]

        r1 = fresh_agent.chat(
            user_message="推薦公館附近適合我的午餐",
            user_profile=p_healthy,
            user_lat=25.0135,
            user_lon=121.5342
        )
        stores_t1 = {m["store_name"] for m in r1["recommendations"]}
        self.assertEqual(len(stores_t1), len(r1["recommendations"]))
        self.assertGreaterEqual(len(stores_t1), 3)

        r2 = fresh_agent.chat(
            user_message="換別家看看",
            user_profile=p_healthy,
            user_lat=25.0135,
            user_lon=121.5342
        )
        stores_t2 = {m["store_name"] for m in r2["recommendations"]}
        self.assertGreater(len(stores_t2), 0)
        self.assertTrue(
            stores_t1.isdisjoint(stores_t2),
            f"Repeated stores across turns: {stores_t1 & stores_t2}"
        )

        # Resetting conversation clears shown-store memory
        fresh_agent.clear_conversation()
        self.assertEqual(len(fresh_agent.session_recommended_stores), 0)

        # Verify Flask /api/chat session cookie also prevents repeats across turns
        from app import app as flask_app, agent as app_agent
        saved_key = app_agent.drl.api_key
        app_agent.drl.api_key = ""
        try:
            client = flask_app.test_client()
            resp1 = client.post("/api/chat", json={"message": "推薦公館午餐", "lat": 25.0135, "lon": 121.5342}).get_json()
            resp2 = client.post("/api/chat", json={"message": "換別家看看", "lat": 25.0135, "lon": 121.5342}).get_json()
            s1 = {m["store_name"] for m in resp1.get("recommendations", [])}
            s2 = {m["store_name"] for m in resp2.get("recommendations", [])}
            self.assertGreater(len(s1), 0)
            self.assertGreater(len(s2), 0)
            self.assertTrue(s1.isdisjoint(s2), f"API session repeated stores: {s1 & s2}")
        finally:
            app_agent.drl.api_key = saved_key

    def test_22_prompt_expand_radius_when_stores_exhausted(self):
        """Verify exhausting all unseen stores in current radius prompts to expand search radius."""
        fresh_agent = NutriAgent()
        p_healthy = self.profiles["P_005_HEALTHY_SEDENTARY"]

        # Exhaust all unseen stores within 0.5 km (Gongguan has ~10 safe stores within 0.5 km)
        prompted = None
        for _ in range(10):
            res = fresh_agent.chat(
                user_message="換別家看看",
                user_profile=p_healthy,
                user_lat=25.0135,
                user_lon=121.5342,
                radius_km=0.5
            )
            if res.get("action") == "ask_expand_radius":
                prompted = res
                break

        self.assertIsNotNone(prompted, "Expected ask_expand_radius prompt once all stores in 0.5km are shown")
        self.assertEqual(prompted["suggested_radius_km"], 1.2)
        self.assertEqual(len(prompted["recommendations"]), 0)
        self.assertIn("1.2 km", prompted["reply"])

        # Expanding radius to 1.2 km finds additional unseen stores (e.g., FM_001/FM_003 at ~0.9 km)
        expanded = fresh_agent.chat(
            user_message="擴大搜尋範圍到 1.2 km",
            user_profile=p_healthy,
            user_lat=25.0135,
            user_lon=121.5342,
            radius_km=1.2
        )
        self.assertGreater(len(expanded["recommendations"]), 0)

        # allow_repeat_stores=True lets user re-view the current radius explicitly
        repeated = fresh_agent.chat(
            user_message="重新看一次目前範圍",
            user_profile=p_healthy,
            user_lat=25.0135,
            user_lon=121.5342,
            radius_km=0.5,
            allow_repeat_stores=True
        )
        self.assertGreater(len(repeated["recommendations"]), 0)


if __name__ == "__main__":
    unittest.main()
