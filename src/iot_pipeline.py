"""
NutriAgent - Wearable IoT Adapter (Google Fit Auto-Sync) & Metabolic Energy Pipeline
Module: src/iot_pipeline.py
Description: Implements Algorithm 1 Lines 02-07 from the updated NutriAgent Proposal:
- Google Fit REST API OAuth 2.0 integration (`fitness.googleapis.com` aggregate endpoint)
- Automatic activity level classification (sedentary / moderate / high_active) from live steps, calories, and HR
- Timeout/unlinked fallback with LOW_CONF flag
- Cross-sensor plausibility check (steps vs. heart rate to filter vehicle vibration artifacts)
- Mifflin-St Jeor BMR + 0.65 damped activity calories + 900 kcal single-meal cap
"""

import os
import json
import urllib.request
import urllib.error
from typing import Dict, Any, Optional, Tuple
from datetime import datetime


class IoTPipeline:
    """
    IoT Adapter and Dynamic Metabolic Budget Calculator.
    Connects to Google Fit REST API (via OAuth 2.0 Bearer access token) to automatically
    read today's step count, active calories, and average heart rate, and automatically
    classifies the user's activity level without manual selection.
    """

    SINGLE_MEAL_MAX_CAP_KCAL = 900.0  # Algorithm 1 Line 07: Physiological single-meal absorption cap
    GOOGLE_FIT_AGGREGATE_URL = "https://www.googleapis.com/fitness/v1/users/me/dataset:aggregate"

    def __init__(self, damping_factor: float = 0.65):
        # Damping factor (0.65) mitigates wearable energy expenditure MAPE (>30%)
        self.damping_factor = damping_factor

    @staticmethod
    def classify_activity_level(
        step_count: int,
        active_calories_kcal: float,
        heart_rate_avg_bpm: float
    ) -> Tuple[str, str]:
        """
        Automatically classify wearable telemetry into activity tiers without manual user dropdowns.
        Returns (activity_level_code, human_readable_label).
        """
        if step_count >= 10000 or active_calories_kcal >= 500.0 or heart_rate_avg_bpm >= 105.0:
            return "high_active", "🏃 高強度運動 / 訓練 (Auto-Detected)"
        if step_count >= 4000 or active_calories_kcal >= 220.0:
            return "moderate", "🚶 一般通勤步行 (Auto-Detected)"
        return "sedentary", "🪑 久坐少動 (Auto-Detected)"

    def static_estimate(self, user_profile: Dict[str, Any]) -> Dict[str, Any]:
        """
        Algorithm 1 Line 03: Fallback static estimate when Google Fit is unlinked, timed out, or denied.
        Flags LOW_CONF (low_confidence = True) without interrupting pipeline execution.
        """
        steps = 3000
        active_kcal = 150.0
        hr = 72
        level, label = self.classify_activity_level(steps, active_kcal, hr)
        return {
            "step_count": steps,
            "active_calories_kcal": active_kcal,
            "heart_rate_avg_bpm": hr,
            "activity_duration_min": 20,
            "activity_level": level,
            "status_label": f"{label} · 未連結 Google Fit 靜態備援",
            "source": "static_fallback",
            "fit_connected": False,
            "low_confidence": True,
            "plausibility_passed": True,
            "timestamp": datetime.now().isoformat()
        }

    def plausibility_check(self, telemetry: Dict[str, Any]) -> Dict[str, Any]:
        """
        Algorithm 1 Line 04: Cross-sensor plausibility check (steps vs. heart rate).
        Detects vehicle vibration artifacts (e.g., >10,000 steps while heart rate stays at resting <=70 bpm).
        """
        checked = telemetry.copy()
        steps = int(checked.get("step_count", 0))
        hr = float(checked.get("heart_rate_avg_bpm", 75))

        # If high step volume occurs with resting heart rate (<= 70 bpm), flag artifact
        if steps > 10000 and hr <= 70.0:
            checked["plausibility_passed"] = False
            checked["artifact_warning"] = "偵測到步數激增但心率維持靜止 (疑似行車震動偽訊號)，已自動校正活動熱量"
            checked["raw_step_count"] = steps
            checked["step_count"] = 2500
            checked["active_calories_kcal"] = min(float(checked.get("active_calories_kcal", 120)), 140.0)
            checked["low_confidence"] = True
        else:
            checked.setdefault("plausibility_passed", True)
            checked.setdefault("low_confidence", False)

        # Always compute automatic activity classification after plausibility filtering
        level, label = self.classify_activity_level(
            int(checked.get("step_count", 0)),
            float(checked.get("active_calories_kcal", 0)),
            float(checked.get("heart_rate_avg_bpm", 75))
        )
        checked["activity_level"] = level
        if not checked.get("status_label") or "Auto-Detected" in str(checked.get("status_label", "")):
            checked["status_label"] = label
        return checked

    def fetch_google_fit_today(
        self,
        access_token: str,
        user_profile: Optional[Dict[str, Any]] = None
    ) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        """
        Query Google Fit REST API (`dataset:aggregate`) for today's cumulative steps,
        expended calories, and average heart rate, then auto-classify activity level.
        Returns (telemetry_dict, error_message).
        """
        token = (access_token or "").strip()
        if not token:
            return None, "尚未提供 Google Fit Access Token"

        now = datetime.now()
        start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
        start_ms = int(start_of_day.timestamp() * 1000)
        end_ms = int(now.timestamp() * 1000)
        if end_ms <= start_ms:
            end_ms = start_ms + 60000

        payload = {
            "aggregateBy": [
                {"dataTypeName": "com.google.step_count.delta"},
                {"dataTypeName": "com.google.calories.expended"},
                {"dataTypeName": "com.google.heart_rate.bpm"},
            ],
            "bucketByTime": {"durationMillis": max(60000, end_ms - start_ms)},
            "startTimeMillis": start_ms,
            "endTimeMillis": end_ms,
        }

        try:
            req = urllib.request.Request(
                self.GOOGLE_FIT_AGGREGATE_URL,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))

            total_steps = 0
            total_expended_kcal = 0.0
            hr_values = []

            for bucket in data.get("bucket", []):
                for dataset in bucket.get("dataset", []):
                    source_id = dataset.get("dataSourceId", "").lower()
                    for point in dataset.get("point", []):
                        dtype = point.get("dataTypeName", "").lower()
                        vals = point.get("value", [])
                        if not vals:
                            continue
                        if "step_count" in dtype or "step_count" in source_id:
                            total_steps += int(vals[0].get("intVal", 0))
                        elif "calories" in dtype or "calories" in source_id:
                            total_expended_kcal += float(vals[0].get("fpVal", 0.0))
                        elif "heart_rate" in dtype or "heart_rate" in source_id:
                            hr_v = float(vals[0].get("fpVal", 0.0))
                            if hr_v > 0:
                                hr_values.append(hr_v)

            avg_hr = round(sum(hr_values) / len(hr_values), 1) if hr_values else 76.0

            # Google Fit calories.expended includes BMR elapsed so far today.
            # Estimate active calories by subtracting elapsed BMR (bounded safely by step-based estimate).
            elapsed_hours = max(0.5, (now - start_of_day).total_seconds() / 3600.0)
            bmr_day = 1600.0
            if user_profile:
                bmr_day = self.calculate_bmr(
                    user_profile.get("gender", "male"),
                    float(user_profile.get("weight_kg", 70.0)),
                    float(user_profile.get("height_cm", 170.0)),
                    int(user_profile.get("age", 30)),
                )
            elapsed_bmr = bmr_day * (elapsed_hours / 24.0)
            est_from_steps = round(total_steps * 0.045, 1)
            if total_expended_kcal > elapsed_bmr:
                active_kcal = round(max(est_from_steps, total_expended_kcal - elapsed_bmr), 1)
            else:
                active_kcal = est_from_steps

            level, label = self.classify_activity_level(total_steps, active_kcal, avg_hr)
            raw_tele = {
                "step_count": total_steps,
                "active_calories_kcal": active_kcal,
                "total_fit_calories_kcal": round(total_expended_kcal, 1),
                "heart_rate_avg_bpm": avg_hr,
                "activity_duration_min": max(1, int(round(total_steps / 100.0))),
                "activity_level": level,
                "status_label": f"{label} · Google Fit 即時同步",
                "source": "google_fit_api",
                "fit_connected": True,
                "low_confidence": False,
                "timestamp": datetime.now().isoformat(),
            }
            return self.plausibility_check(raw_tele), None
        except urllib.error.HTTPError as e:
            err_body = ""
            try:
                err_body = e.read().decode("utf-8", errors="ignore")[:180]
            except Exception:
                pass
            if e.code == 401:
                return None, "Google Fit 授權已過期或 Token 無效 (HTTP 401)，請重新連結 Google Fit"
            if e.code == 403:
                return None, "Google Fit API 權限不足 (HTTP 403)，請確認已啟用 Fitness API 並授予活動/心率讀取權限"
            return None, f"Google Fit API 回傳錯誤 (HTTP {e.code}): {err_body}"
        except Exception as e:
            return None, f"無法連線至 Google Fit API: {e}"

    def auto_resolve_telemetry(
        self,
        user_profile: Dict[str, Any],
        fit_access_token: Optional[str] = None,
        live_telemetry: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Automatically resolve wearable telemetry in priority order:
        1. Live Google Fit REST API call (using session or env token)
        2. Pre-synced live telemetry payload (verified through plausibility_check & classifier)
        3. Algorithm 1 Line 03 static fallback (LOW_CONF)
        """
        token = (fit_access_token or os.environ.get("GOOGLE_FIT_ACCESS_TOKEN", "")).strip()
        if token:
            tele, _ = self.fetch_google_fit_today(token, user_profile=user_profile)
            if tele is not None:
                return tele

        if isinstance(live_telemetry, dict) and "step_count" in live_telemetry:
            tele_copy = live_telemetry.copy()
            tele_copy.setdefault("timestamp", datetime.now().isoformat())
            return self.plausibility_check(tele_copy)

        return self.static_estimate(user_profile)

    def fetch_user_telemetry(self, user_profile: Dict[str, Any], mock_preset: str = "moderate") -> Dict[str, Any]:
        """
        Algorithm 1 Lines 02-04: Fetch wearable telemetry via IoTAdapter, handle fallback,
        and run cross-sensor plausibility verification.
        """
        presets = {
            "sedentary": {
                "step_count": 1850,
                "active_calories_kcal": 110,
                "heart_rate_avg_bpm": 68,
                "activity_duration_min": 15,
                "status_label": "久坐少動 (Sedentary / Desk Work)",
                "source": "health_connect_simulator"
            },
            "moderate": {
                "step_count": 6800,
                "active_calories_kcal": 320,
                "heart_rate_avg_bpm": 78,
                "activity_duration_min": 55,
                "status_label": "一般通勤步行 (Moderate Active)",
                "source": "health_connect_simulator"
            },
            "high_active": {
                "step_count": 14200,
                "active_calories_kcal": 680,
                "heart_rate_avg_bpm": 115,
                "activity_duration_min": 110,
                "status_label": "高強度運動/訓練 (High Athletic Training)",
                "source": "health_connect_simulator"
            },
            "vibration_artifact": {
                "step_count": 15000,
                "active_calories_kcal": 720,
                "heart_rate_avg_bpm": 66,
                "activity_duration_min": 60,
                "status_label": "異常震動測試 (Vehicle Vibration Artifact)",
                "source": "health_connect_simulator"
            }
        }

        if mock_preset == "offline_timeout":
            return self.static_estimate(user_profile)
        if mock_preset == "google_fit_auto":
            return self.auto_resolve_telemetry(user_profile)

        telemetry = presets.get(mock_preset, presets["moderate"]).copy()
        telemetry["timestamp"] = datetime.now().isoformat()
        telemetry["low_confidence"] = False
        return self.plausibility_check(telemetry)

    def calculate_bmr(self, gender: str, weight_kg: float, height_cm: float, age: int) -> float:
        """Algorithm 1 Line 05: Calculate Basal Metabolic Rate using Mifflin-St Jeor formula [22]."""
        if gender.lower() == "male":
            return (10.0 * weight_kg) + (6.25 * height_cm) - (5.0 * age) + 5.0
        else:
            return (10.0 * weight_kg) + (6.25 * height_cm) - (5.0 * age) - 161.0

    def calculate_dynamic_budget(
        self,
        user_profile: Dict[str, Any],
        telemetry: Dict[str, Any],
        meal_type: str = "lunch"
    ) -> Dict[str, Any]:
        """
        Algorithm 1 Lines 05-07:
        BMR <- MifflinStJeor(U.sex, U.weight, U.height, U.age)
        TDEE <- BMR + 0.65 * telemetry.active_kcal
        budget <- min(TDEE * ratio[t], 900); macros <- split(budget, H)
        """
        gender = user_profile.get("gender", "male")
        weight = float(user_profile.get("weight_kg", 70.0))
        height = float(user_profile.get("height_cm", 172.0))
        age = int(user_profile.get("age", 30))

        bmr = self.calculate_bmr(gender, weight, height, age)
        active_kcal = float(telemetry.get("active_calories_kcal", 200.0))

        # Dynamic TDEE with 0.65 safety damping factor
        dynamic_tdee = bmr + (active_kcal * self.damping_factor)

        # Meal allocation ratios
        meal_ratios = {
            "breakfast": 0.25,
            "lunch": 0.40,
            "dinner": 0.35
        }
        ratio = meal_ratios.get(meal_type.lower(), 0.35)
        raw_meal_calories = dynamic_tdee * ratio
        capped = raw_meal_calories > self.SINGLE_MEAL_MAX_CAP_KCAL
        target_meal_calories = round(min(raw_meal_calories, self.SINGLE_MEAL_MAX_CAP_KCAL), 1)

        # Determine target macronutrients based on clinical conditions & auto-classified activity level
        clinical_conditions = user_profile.get("clinical_conditions", [])
        metrics = user_profile.get("metrics", {})
        fg = metrics.get("fasting_glucose_mg_dl", 90)
        activity_level = telemetry.get("activity_level", "moderate")

        if "Athletic_Hyperactive" in clinical_conditions or (activity_level == "high_active" and fg < 100):
            # 40% Carb, 35% Protein, 25% Fat
            carb_ratio, prot_ratio, fat_ratio = 0.40, 0.35, 0.25
        elif "Pre_Diabetes" in clinical_conditions or "Insulin_Resistance" in clinical_conditions or fg >= 100:
            # ADA 2026 mild low-carb pattern: 35% Carb, 35% Protein, 30% Fat
            carb_ratio, prot_ratio, fat_ratio = 0.35, 0.35, 0.30
        else:
            # Balanced DASH standard: 50% Carb, 25% Protein, 25% Fat
            carb_ratio, prot_ratio, fat_ratio = 0.50, 0.25, 0.25

        target_carb_g = round((target_meal_calories * carb_ratio) / 4.0, 1)
        target_protein_g = round((target_meal_calories * prot_ratio) / 4.0, 1)
        target_fat_g = round((target_meal_calories * fat_ratio) / 9.0, 1)

        return {
            "bmr_kcal": round(bmr, 1),
            "dynamic_tdee_kcal": round(dynamic_tdee, 1),
            "raw_meal_calories": round(raw_meal_calories, 1),
            "single_meal_cap_applied": capped,
            "target_meal_calories": target_meal_calories,
            "target_carb_g": target_carb_g,
            "target_protein_g": target_protein_g,
            "target_fat_g": target_fat_g,
            "meal_type": meal_type,
            "steps": telemetry.get("step_count", 0),
            "active_calories_kcal": active_kcal,
            "activity_level": activity_level,
            "low_confidence": telemetry.get("low_confidence", False)
        }
