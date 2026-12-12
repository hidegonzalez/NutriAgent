"""
NutriAgent - Experimental Baselines & Ablation Study Harness
Module: experiments.py
Description: Evaluates NutriAgent (v2.6) against 3 baselines (B1 Nearest-Distance,
B2 Static Calorie Rule, B3 Ablation without Clinical & Allergen Hard Gate) across
5 clinical cohorts x 3 wearable IoT activity scenarios (15 scenarios, 45 meal recommendations)
on the 23-item Taiwan dining catalog. Exports quantitative results for the IEEE conference paper.
"""

import io
import sys
import time
import json
from pathlib import Path
from typing import Dict, Any, List

if sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from src.agent import NutriAgent

BASE_DIR = Path(__file__).resolve().parent
PROFILES_PATH = BASE_DIR / "data" / "sample_health_reports.json"


def evaluate_recommendations(
    agent: NutriAgent,
    profile: Dict[str, Any],
    recs: List[Dict[str, Any]],
    target_cal: float
) -> Dict[str, Any]:
    clinical_v = 0
    allergen_v = 0
    cal_errs = []
    user_allergens = profile.get("allergens", [])

    for meal in recs:
        cal_errs.append(abs(meal["calories_kcal"] - target_cal))
        is_safe, violations = agent.clinical_rules.evaluate_meal_safety(meal, profile)
        has_allg, _ = agent.clinical_rules.check_allergen_conflict(meal.get("allergens", []), user_allergens)
        if has_allg:
            allergen_v += 1
        # Clinical violation (excluding allergen-only violations)
        non_allg_v = [v for v in violations if "過敏" not in v and "Allergen" not in v]
        if non_allg_v:
            clinical_v += 1

    return {
        "n": len(recs),
        "clinical_v": clinical_v,
        "allergen_v": allergen_v,
        "cal_errs": cal_errs,
    }


def run_experiments() -> Dict[str, Any]:
    with open(PROFILES_PATH, "r", encoding="utf-8") as f:
        profiles = json.load(f)

    scenarios = [
        {"preset": "sedentary", "meal": "breakfast"},
        {"preset": "moderate", "meal": "lunch"},
        {"preset": "high_active", "meal": "dinner"},
    ]

    methods = ["B1_Nearest", "B2_StaticCal", "B3_Ablation_NoGate", "NutriAgent_v2.6"]
    stats = {
        m: {"n": 0, "clinical_v": 0, "allergen_v": 0, "cal_errs": [], "latencies_ms": []}
        for m in methods
    }

    agent = NutriAgent()
    lat, lon = 25.0135, 121.5342

    for profile in profiles:
        for sc in scenarios:
            tele = agent.iot.fetch_user_telemetry(profile, mock_preset=sc["preset"])
            budget = agent.iot.calculate_dynamic_budget(profile, tele, meal_type=sc["meal"])
            target_cal = budget["target_meal_calories"]
            raw = agent.lbs.retrieve_nearby_meals(lat, lon, radius_km=1.2)

            # B1: Nearest-Distance Top-3
            t0 = time.perf_counter()
            b1_recs = sorted(raw, key=lambda x: x["distance_km"])[:3]
            stats["B1_Nearest"]["latencies_ms"].append((time.perf_counter() - t0) * 1000.0)
            ev1 = evaluate_recommendations(agent, profile, b1_recs, target_cal)
            stats["B1_Nearest"]["n"] += ev1["n"]
            stats["B1_Nearest"]["clinical_v"] += ev1["clinical_v"]
            stats["B1_Nearest"]["allergen_v"] += ev1["allergen_v"]
            stats["B1_Nearest"]["cal_errs"].extend(ev1["cal_errs"])

            # B2: Static 600 kcal Calorie Rule Top-3
            t0 = time.perf_counter()
            b2_recs = sorted(raw, key=lambda x: abs(x["calories_kcal"] - 600.0))[:3]
            stats["B2_StaticCal"]["latencies_ms"].append((time.perf_counter() - t0) * 1000.0)
            ev2 = evaluate_recommendations(agent, profile, b2_recs, target_cal)
            stats["B2_StaticCal"]["n"] += ev2["n"]
            stats["B2_StaticCal"]["clinical_v"] += ev2["clinical_v"]
            stats["B2_StaticCal"]["allergen_v"] += ev2["allergen_v"]
            stats["B2_StaticCal"]["cal_errs"].extend(ev2["cal_errs"])

            # B3: Ablation (Dynamic TDEE + Contextual Ranker WITHOUT Clinical/Allergen Gate)
            t0 = time.perf_counter()
            hour_map = {"breakfast": 8, "lunch": 12, "dinner": 18}
            state = agent.drl.encode_state(profile, budget, hour=hour_map[sc["meal"]])
            b3_recs = agent.drl.rank_meals(raw, state, budget)[:3]
            stats["B3_Ablation_NoGate"]["latencies_ms"].append((time.perf_counter() - t0) * 1000.0)
            ev3 = evaluate_recommendations(agent, profile, b3_recs, target_cal)
            stats["B3_Ablation_NoGate"]["n"] += ev3["n"]
            stats["B3_Ablation_NoGate"]["clinical_v"] += ev3["clinical_v"]
            stats["B3_Ablation_NoGate"]["allergen_v"] += ev3["allergen_v"]
            stats["B3_Ablation_NoGate"]["cal_errs"].extend(ev3["cal_errs"])

            # NutriAgent v2.6 Full Pipeline
            t0 = time.perf_counter()
            res = agent.run_recommendation(
                user_profile=profile,
                user_lat=lat,
                user_lon=lon,
                activity_preset=sc["preset"],
                meal_type=sc["meal"]
            )
            stats["NutriAgent_v2.6"]["latencies_ms"].append((time.perf_counter() - t0) * 1000.0)
            ev4 = evaluate_recommendations(agent, profile, res["recommendations"], target_cal)
            stats["NutriAgent_v2.6"]["n"] += ev4["n"]
            stats["NutriAgent_v2.6"]["clinical_v"] += ev4["clinical_v"]
            stats["NutriAgent_v2.6"]["allergen_v"] += ev4["allergen_v"]
            stats["NutriAgent_v2.6"]["cal_errs"].extend(ev4["cal_errs"])

    summary = {}
    print("\n| Method | Eval N | CVR (%) | AVR (%) | Caloric MAE (kcal) | Mean Latency (ms) |")
    print("| :--- | :---: | :---: | :---: | :---: | :---: |")
    for m in methods:
        s = stats[m]
        n = max(1, s["n"])
        cvr = round(s["clinical_v"] / n * 100.0, 2)
        avr = round(s["allergen_v"] / n * 100.0, 2)
        mae = round(sum(s["cal_errs"]) / max(1, len(s["cal_errs"])), 2)
        lat_ms = round(sum(s["latencies_ms"]) / max(1, len(s["latencies_ms"])), 2)
        summary[m] = {
            "n": s["n"],
            "cvr_pct": cvr,
            "avr_pct": avr,
            "caloric_mae_kcal": mae,
            "mean_latency_ms": lat_ms,
        }
        print(f"| {m} | {s['n']} | {cvr:.2f}% | {avr:.2f}% | {mae:.2f} | {lat_ms:.2f} |")

    return summary


if __name__ == "__main__":
    run_experiments()
