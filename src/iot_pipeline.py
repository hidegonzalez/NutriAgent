"""
NutriAgent - Multi-Platform Wearable IoT Adapter Hub & Metabolic Energy Pipeline
Module: src/iot_pipeline.py
Description: Implements Algorithm 1 Lines 02-07 with unified adapters for major
wearable & health ecosystems:
  - Cloud REST APIs (OAuth 2.0 / Bearer Token): Google Fit, Fitbit, Strava, Oura Ring
  - On-Device Health Hubs (Webhook / JSON / Export): Apple Health (iOS Shortcuts), Android Health Connect
All streams pass through cross-sensor plausibility_check() and automatic activity classification.
"""

import os
import json
import urllib.request
import urllib.error
from typing import Dict, Any, Optional, Tuple
from datetime import datetime


class IoTPipeline:
    """
    Unified Multi-Platform Wearable IoT Adapter & Dynamic Metabolic Budget Calculator.
    Automatically ingests steps, active calories, and heart rate from major wearable platforms
    and classifies the user's activity tier without manual dropdowns.
    """

    SINGLE_MEAL_MAX_CAP_KCAL = 900.0  # Algorithm 1 Line 07: Physiological single-meal absorption cap

    # Registry of supported mainstream wearable ecosystems
    SUPPORTED_PROVIDERS: Dict[str, Dict[str, Any]] = {
        "google_fit": {
            "name": "Google Fit",
            "mode": "cloud_oauth",
            "auth_url": "https://accounts.google.com/o/oauth2/v2/auth",
            "token_url": "https://oauth2.googleapis.com/token",
            "scope": "https://www.googleapis.com/auth/fitness.activity.read https://www.googleapis.com/auth/fitness.heart_rate.read",
            "client_id_env": "GOOGLE_FIT_CLIENT_ID",
            "client_secret_env": "GOOGLE_FIT_CLIENT_SECRET",
            "access_token_env": "GOOGLE_FIT_ACCESS_TOKEN",
            "token_placeholder": "ya29.a0... (Google Fit OAuth Token)",
        },
        "fitbit": {
            "name": "Fitbit",
            "mode": "cloud_oauth",
            "auth_url": "https://www.fitbit.com/oauth2/authorize",
            "token_url": "https://api.fitbit.com/oauth2/token",
            "scope": "activity heartrate",
            "client_id_env": "FITBIT_CLIENT_ID",
            "client_secret_env": "FITBIT_CLIENT_SECRET",
            "access_token_env": "FITBIT_ACCESS_TOKEN",
            "token_placeholder": "eyJhbGciOi... (Fitbit OAuth Token)",
        },
        "strava": {
            "name": "Strava",
            "mode": "cloud_oauth",
            "auth_url": "https://www.strava.com/oauth/authorize",
            "token_url": "https://www.strava.com/oauth/token",
            "scope": "activity:read_all",
            "client_id_env": "STRAVA_CLIENT_ID",
            "client_secret_env": "STRAVA_CLIENT_SECRET",
            "access_token_env": "STRAVA_ACCESS_TOKEN",
            "token_placeholder": "Strava Bearer Access Token",
        },
        "oura": {
            "name": "Oura Ring",
            "mode": "cloud_oauth",
            "auth_url": "https://cloud.ouraring.com/oauth/authorize",
            "token_url": "https://api.ouraring.com/oauth/token",
            "scope": "daily heartrate",
            "client_id_env": "OURA_CLIENT_ID",
            "client_secret_env": "OURA_CLIENT_SECRET",
            "access_token_env": "OURA_ACCESS_TOKEN",
            "token_placeholder": "Oura Personal / OAuth Access Token",
        },
        "apple_health": {
            "name": "Apple Health (Apple Watch)",
            "mode": "device_webhook",
            "description": "透過 iOS 捷徑 (Shortcuts) 一鍵推送今日步數、活動熱量與心率",
        },
        "health_connect": {
            "name": "Android Health Connect (Galaxy / Garmin / 小米)",
            "mode": "device_webhook",
            "description": "透過 Android Health Connect 同步工具 / Tasker 推送裝置端健康資料",
        },
    }

    GOOGLE_FIT_AGGREGATE_URL = "https://www.googleapis.com/fitness/v1/users/me/dataset:aggregate"

    def __init__(self, damping_factor: float = 0.65):
        self.damping_factor = damping_factor

    @staticmethod
    def classify_activity_level(
        step_count: int,
        active_calories_kcal: float,
        heart_rate_avg_bpm: float
    ) -> Tuple[str, str]:
        """Automatically classify wearable telemetry into activity tiers."""
        if step_count >= 10000 or active_calories_kcal >= 500.0 or heart_rate_avg_bpm >= 105.0:
            return "high_active", "🏃 高強度運動 / 訓練 (Auto-Detected)"
        if step_count >= 4000 or active_calories_kcal >= 220.0:
            return "moderate", "🚶 一般通勤步行 (Auto-Detected)"
        return "sedentary", "🪑 久坐少動 (Auto-Detected)"

    def static_estimate(self, user_profile: Dict[str, Any], provider: str = "google_fit") -> Dict[str, Any]:
        """Algorithm 1 Line 03: Fallback static estimate when wearable is unlinked or offline (LOW_CONF)."""
        steps = 3000
        active_kcal = 150.0
        hr = 72
        level, label = self.classify_activity_level(steps, active_kcal, hr)
        p_name = self.SUPPORTED_PROVIDERS.get(provider, {}).get("name", provider)
        return {
            "step_count": steps,
            "active_calories_kcal": active_kcal,
            "heart_rate_avg_bpm": hr,
            "activity_duration_min": 20,
            "activity_level": level,
            "status_label": f"{label} · 尚未連結 {p_name} (靜態備援)",
            "provider": provider,
            "provider_name": p_name,
            "source": "static_fallback",
            "fit_connected": False,
            "low_confidence": True,
            "plausibility_passed": True,
            "timestamp": datetime.now().isoformat()
        }

    def plausibility_check(self, telemetry: Dict[str, Any]) -> Dict[str, Any]:
        """
        Algorithm 1 Line 04: Cross-sensor plausibility check (steps vs. heart rate).
        Filters vehicle vibration artifacts (>10,000 steps while HR <= 70 bpm).
        """
        checked = telemetry.copy()
        steps = int(checked.get("step_count", 0))
        hr = float(checked.get("heart_rate_avg_bpm", 75))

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

        level, label = self.classify_activity_level(
            int(checked.get("step_count", 0)),
            float(checked.get("active_calories_kcal", 0)),
            float(checked.get("heart_rate_avg_bpm", 75))
        )
        checked["activity_level"] = level
        if not checked.get("status_label"):
            checked["status_label"] = label
        return checked

    def _build_verified_telemetry(
        self,
        provider: str,
        steps: int,
        active_kcal: float,
        avg_hr: float,
        duration_min: Optional[int] = None
    ) -> Dict[str, Any]:
        p_name = self.SUPPORTED_PROVIDERS.get(provider, {}).get("name", provider)
        level, label = self.classify_activity_level(steps, active_kcal, avg_hr)
        raw = {
            "step_count": max(0, int(steps)),
            "active_calories_kcal": round(max(0.0, float(active_kcal)), 1),
            "heart_rate_avg_bpm": round(max(40.0, min(220.0, float(avg_hr))), 1),
            "activity_duration_min": duration_min if duration_min is not None else max(1, int(round(steps / 100.0))),
            "activity_level": level,
            "status_label": f"{label} · {p_name} 即時同步",
            "provider": provider,
            "provider_name": p_name,
            "source": f"{provider}_api",
            "fit_connected": True,
            "low_confidence": False,
            "timestamp": datetime.now().isoformat(),
        }
        return self.plausibility_check(raw)

    # ------------------------------------------------------------------
    # Provider 1: Google Fit REST API
    # ------------------------------------------------------------------
    def fetch_google_fit_today(
        self,
        access_token: str,
        user_profile: Optional[Dict[str, Any]] = None
    ) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        token = (access_token or "").strip()
        if not token:
            return None, "尚未提供 Google Fit Access Token"

        now = datetime.now()
        start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
        start_ms = int(start_of_day.timestamp() * 1000)
        end_ms = max(start_ms + 60000, int(now.timestamp() * 1000))

        payload = {
            "aggregateBy": [
                {"dataTypeName": "com.google.step_count.delta"},
                {"dataTypeName": "com.google.calories.expended"},
                {"dataTypeName": "com.google.heart_rate.bpm"},
            ],
            "bucketByTime": {"durationMillis": end_ms - start_ms},
            "startTimeMillis": start_ms,
            "endTimeMillis": end_ms,
        }

        try:
            req = urllib.request.Request(
                self.GOOGLE_FIT_AGGREGATE_URL,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))

            total_steps = 0
            total_expended_kcal = 0.0
            hr_values = []
            for bucket in data.get("bucket", []):
                for dataset in bucket.get("dataset", []):
                    src = dataset.get("dataSourceId", "").lower()
                    for pt in dataset.get("point", []):
                        dtype = pt.get("dataTypeName", "").lower()
                        vals = pt.get("value", [])
                        if not vals:
                            continue
                        if "step_count" in dtype or "step_count" in src:
                            total_steps += int(vals[0].get("intVal", 0))
                        elif "calories" in dtype or "calories" in src:
                            total_expended_kcal += float(vals[0].get("fpVal", 0.0))
                        elif "heart_rate" in dtype or "heart_rate" in src:
                            hr_v = float(vals[0].get("fpVal", 0.0))
                            if hr_v > 0:
                                hr_values.append(hr_v)

            avg_hr = round(sum(hr_values) / len(hr_values), 1) if hr_values else 76.0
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
            active_kcal = round(max(est_from_steps, total_expended_kcal - elapsed_bmr), 1) if total_expended_kcal > elapsed_bmr else est_from_steps
            return self._build_verified_telemetry("google_fit", total_steps, active_kcal, avg_hr), None
        except urllib.error.HTTPError as e:
            return None, f"Google Fit API 錯誤 (HTTP {e.code})，請重新授權或確認 Token 權限"
        except Exception as e:
            return None, f"無法連線至 Google Fit API: {e}"

    # ------------------------------------------------------------------
    # Provider 2: Fitbit Web API v1
    # ------------------------------------------------------------------
    def fetch_fitbit_today(
        self,
        access_token: str,
        user_profile: Optional[Dict[str, Any]] = None
    ) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        token = (access_token or "").strip()
        if not token:
            return None, "尚未提供 Fitbit Access Token"

        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        try:
            act_req = urllib.request.Request(
                "https://api.fitbit.com/1/user/-/activities/date/today.json",
                headers=headers
            )
            with urllib.request.urlopen(act_req, timeout=10) as resp:
                act_data = json.loads(resp.read().decode("utf-8"))
            summary = act_data.get("summary", {})
            steps = int(summary.get("steps", 0))
            active_kcal = float(summary.get("activityCalories", round(steps * 0.045, 1)))
            active_min = int(summary.get("fairlyActiveMinutes", 0)) + int(summary.get("veryActiveMinutes", 0))

            avg_hr = 76.0
            try:
                hr_req = urllib.request.Request(
                    "https://api.fitbit.com/1/user/-/activities/heart/date/today/1d.json",
                    headers=headers
                )
                with urllib.request.urlopen(hr_req, timeout=6) as hr_resp:
                    hr_data = json.loads(hr_resp.read().decode("utf-8"))
                hr_list = hr_data.get("activities-heart", [])
                if hr_list:
                    rhr = hr_list[0].get("value", {}).get("restingHeartRate")
                    if rhr:
                        avg_hr = float(rhr) + (15.0 if active_min >= 30 else 6.0)
            except Exception:
                pass

            return self._build_verified_telemetry("fitbit", steps, active_kcal, avg_hr, duration_min=max(1, active_min)), None
        except urllib.error.HTTPError as e:
            return None, f"Fitbit API 錯誤 (HTTP {e.code})，請重新授權或確認 Token"
        except Exception as e:
            return None, f"無法連線至 Fitbit API: {e}"

    # ------------------------------------------------------------------
    # Provider 3: Strava API v3
    # ------------------------------------------------------------------
    def fetch_strava_today(
        self,
        access_token: str,
        user_profile: Optional[Dict[str, Any]] = None
    ) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        token = (access_token or "").strip()
        if not token:
            return None, "尚未提供 Strava Access Token"

        now = datetime.now()
        start_ts = int(now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp())
        url = f"https://www.strava.com/api/v3/athlete/activities?after={start_ts}&per_page=30"
        try:
            req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                activities = json.loads(resp.read().decode("utf-8"))

            total_dist_m = 0.0
            total_kcal = 0.0
            total_sec = 0
            hr_list = []
            weight_kg = float((user_profile or {}).get("weight_kg", 70.0))

            for act in activities:
                dist = float(act.get("distance", 0.0))
                moving_sec = int(act.get("moving_time", 0))
                total_dist_m += dist
                total_sec += moving_sec
                if act.get("kilojoules"):
                    total_kcal += float(act["kilojoules"]) * 0.239
                elif act.get("calories"):
                    total_kcal += float(act["calories"])
                else:
                    # Estimate from MET * weight * duration_hr (~6.5 MET moderate workout)
                    total_kcal += 6.5 * weight_kg * (moving_sec / 3600.0)
                if act.get("average_heartrate"):
                    hr_list.append(float(act["average_heartrate"]))

            # Estimate equivalent steps (~1.35 steps per meter of running/walking)
            est_steps = int(round(total_dist_m * 1.35))
            avg_hr = round(sum(hr_list) / len(hr_list), 1) if hr_list else (112.0 if total_sec >= 1800 else 75.0)
            return self._build_verified_telemetry("strava", est_steps, total_kcal, avg_hr, duration_min=max(1, total_sec // 60)), None
        except urllib.error.HTTPError as e:
            return None, f"Strava API 錯誤 (HTTP {e.code})，請重新授權或確認 Token"
        except Exception as e:
            return None, f"無法連線至 Strava API: {e}"

    # ------------------------------------------------------------------
    # Provider 4: Oura Ring Cloud API v2
    # ------------------------------------------------------------------
    def fetch_oura_today(
        self,
        access_token: str,
        user_profile: Optional[Dict[str, Any]] = None
    ) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        token = (access_token or "").strip()
        if not token:
            return None, "尚未提供 Oura Ring Access Token"

        today_str = datetime.now().strftime("%Y-%m-%d")
        headers = {"Authorization": f"Bearer {token}"}
        try:
            url = f"https://api.ouraring.com/v2/usercollection/daily_activity?start_date={today_str}&end_date={today_str}"
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=10) as resp:
                act_json = json.loads(resp.read().decode("utf-8"))

            items = act_json.get("data", [])
            steps = int(items[0].get("steps", 0)) if items else 0
            active_kcal = float(items[0].get("active_calories", round(steps * 0.045, 1))) if items else 0.0

            avg_hr = 75.0
            try:
                hr_url = f"https://api.ouraring.com/v2/usercollection/heartrate?start_datetime={today_str}T00:00:00Z"
                hr_req = urllib.request.Request(hr_url, headers=headers)
                with urllib.request.urlopen(hr_req, timeout=6) as hr_resp:
                    hr_json = json.loads(hr_resp.read().decode("utf-8"))
                bpms = [float(x["bpm"]) for x in hr_json.get("data", []) if x.get("bpm")]
                if bpms:
                    avg_hr = round(sum(bpms) / len(bpms), 1)
            except Exception:
                pass

            return self._build_verified_telemetry("oura", steps, active_kcal, avg_hr), None
        except urllib.error.HTTPError as e:
            return None, f"Oura API 錯誤 (HTTP {e.code})，請重新授權或確認 Token"
        except Exception as e:
            return None, f"無法連線至 Oura API: {e}"

    # ------------------------------------------------------------------
    # Provider 5 & 6: Apple Health (iOS Shortcuts) & Android Health Connect Webhook Parser
    # ------------------------------------------------------------------
    def parse_device_push_payload(self, payload: Dict[str, Any], default_provider: str = "apple_health") -> Dict[str, Any]:
        """
        Parse standardized JSON pushed from iOS Shortcuts (Apple Health) or Android Health Connect / Tasker.
        Accepts common field aliases (`steps`/`step_count`, `active_calories_kcal`/`active_kcal`/`calories`,
        `heart_rate_avg_bpm`/`heart_rate`/`bpm`).
        """
        provider = str(payload.get("provider") or default_provider).lower()
        if provider not in self.SUPPORTED_PROVIDERS:
            provider = default_provider

        steps = int(float(payload.get("step_count", payload.get("steps", 0)) or 0))
        raw_kcal = payload.get("active_calories_kcal", payload.get("active_kcal", payload.get("calories", None)))
        active_kcal = float(raw_kcal) if raw_kcal is not None and str(raw_kcal).strip() != "" else round(steps * 0.045, 1)
        raw_hr = payload.get("heart_rate_avg_bpm", payload.get("heart_rate", payload.get("bpm", 76)))
        avg_hr = float(raw_hr) if raw_hr is not None and str(raw_hr).strip() != "" else 76.0
        duration = payload.get("activity_duration_min")
        dur_int = int(duration) if duration is not None else None

        return self._build_verified_telemetry(provider, steps, active_kcal, avg_hr, duration_min=dur_int)

    # ------------------------------------------------------------------
    # Unified Multi-Provider Dispatcher
    # ------------------------------------------------------------------
    def fetch_from_provider(
        self,
        provider: str,
        access_token: str,
        user_profile: Optional[Dict[str, Any]] = None
    ) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        p = str(provider or "google_fit").lower()
        if p == "google_fit":
            return self.fetch_google_fit_today(access_token, user_profile)
        if p == "fitbit":
            return self.fetch_fitbit_today(access_token, user_profile)
        if p == "strava":
            return self.fetch_strava_today(access_token, user_profile)
        if p == "oura":
            return self.fetch_oura_today(access_token, user_profile)
        return None, f"平台 {p} 為裝置端健康中心，請透過 Webhook (/api/wearable/push) 同步"

    def auto_resolve_telemetry(
        self,
        user_profile: Dict[str, Any],
        fit_access_token: Optional[str] = None,
        live_telemetry: Optional[Dict[str, Any]] = None,
        provider: str = "google_fit"
    ) -> Dict[str, Any]:
        """
        Automatically resolve wearable telemetry in priority order:
        1. Live Cloud API call for the active provider (Google Fit / Fitbit / Strava / Oura)
        2. Pre-synced live telemetry payload (including Apple Health / Health Connect push)
        3. Algorithm 1 Line 03 static fallback (LOW_CONF)
        """
        meta = self.SUPPORTED_PROVIDERS.get(provider, {})
        env_key = meta.get("access_token_env", "GOOGLE_FIT_ACCESS_TOKEN")
        token = (fit_access_token or os.environ.get(env_key, "")).strip()
        if token and meta.get("mode") == "cloud_oauth":
            tele, _ = self.fetch_from_provider(provider, token, user_profile=user_profile)
            if tele is not None:
                return tele

        if isinstance(live_telemetry, dict) and "step_count" in live_telemetry:
            tele_copy = live_telemetry.copy()
            tele_copy.setdefault("timestamp", datetime.now().isoformat())
            return self.plausibility_check(tele_copy)

        return self.static_estimate(user_profile, provider=provider)

    def fetch_user_telemetry(self, user_profile: Dict[str, Any], mock_preset: str = "moderate") -> Dict[str, Any]:
        """Algorithm 1 Lines 02-04: Preset & auto telemetry adapter (backward compatible)."""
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
        """Algorithm 1 Lines 05-07: Dynamic TDEE with 0.65 damping & 900 kcal cap."""
        gender = user_profile.get("gender", "male")
        weight = float(user_profile.get("weight_kg", 70.0))
        height = float(user_profile.get("height_cm", 172.0))
        age = int(user_profile.get("age", 30))

        bmr = self.calculate_bmr(gender, weight, height, age)
        active_kcal = float(telemetry.get("active_calories_kcal", 200.0))
        dynamic_tdee = bmr + (active_kcal * self.damping_factor)

        meal_ratios = {"breakfast": 0.25, "lunch": 0.40, "dinner": 0.35}
        ratio = meal_ratios.get(meal_type.lower(), 0.35)
        raw_meal_calories = dynamic_tdee * ratio
        capped = raw_meal_calories > self.SINGLE_MEAL_MAX_CAP_KCAL
        target_meal_calories = round(min(raw_meal_calories, self.SINGLE_MEAL_MAX_CAP_KCAL), 1)

        clinical_conditions = user_profile.get("clinical_conditions", [])
        metrics = user_profile.get("metrics", {})
        fg = metrics.get("fasting_glucose_mg_dl", 90)
        activity_level = telemetry.get("activity_level", "moderate")

        if "Athletic_Hyperactive" in clinical_conditions or (activity_level == "high_active" and fg < 100):
            carb_ratio, prot_ratio, fat_ratio = 0.40, 0.35, 0.25
        elif "Pre_Diabetes" in clinical_conditions or "Insulin_Resistance" in clinical_conditions or fg >= 100:
            carb_ratio, prot_ratio, fat_ratio = 0.35, 0.35, 0.30
        else:
            carb_ratio, prot_ratio, fat_ratio = 0.50, 0.25, 0.25

        return {
            "bmr_kcal": round(bmr, 1),
            "dynamic_tdee_kcal": round(dynamic_tdee, 1),
            "raw_meal_calories": round(raw_meal_calories, 1),
            "single_meal_cap_applied": capped,
            "target_meal_calories": target_meal_calories,
            "target_carb_g": round((target_meal_calories * carb_ratio) / 4.0, 1),
            "target_protein_g": round((target_meal_calories * prot_ratio) / 4.0, 1),
            "target_fat_g": round((target_meal_calories * fat_ratio) / 9.0, 1),
            "meal_type": meal_type,
            "steps": telemetry.get("step_count", 0),
            "active_calories_kcal": active_kcal,
            "activity_level": activity_level,
            "low_confidence": telemetry.get("low_confidence", False)
        }
