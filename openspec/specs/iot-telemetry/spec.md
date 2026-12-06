# Capability: Multi-Platform Wearable IoT Telemetry & Dynamic Metabolic Pipeline
Capability Path: `openspec/specs/iot-telemetry/spec.md`

## Overview
Unifies 6 mainstream wearable & health ecosystems (Google Fit, Fitbit, Strava, Oura Ring via OAuth 2.0 / Bearer APIs; Apple Health & Android Health Connect via on-device webhook `/api/wearable/push`), filters sensor artifacts via cross-sensor plausibility checks, automatically classifies activity tiers, and computes damped dynamic TDEE with a 900 kcal single-meal cap.

---

### Requirement: Multi-Platform Wearable Ingestion & Auto Activity Classification
The system SHALL support Google Fit, Fitbit, Strava, Oura Ring, Apple Health, and Android Health Connect and SHALL automatically classify activity level (`sedentary`, `moderate`, `high_active`) from live steps, active calories, and heart rate.

#### Scenario: Automatic Classification & Cross-Sensor Plausibility Check
- **GIVEN** wearable telemetry ingested from any supported provider
- **WHEN** `plausibility_check()` and `classify_activity_level()` execute
- **THEN** vehicle vibration artifacts (`steps > 10000` with resting `heart_rate <= 70 bpm`) SHALL be flagged (`plausibility_passed == False`, `low_confidence == True`) and corrected downward
- **AND** valid telemetry with `steps >= 10000` or `active_kcal >= 500` or `heart_rate >= 105` SHALL be classified as `"high_active"`

---

### Requirement: Dynamic TDEE Calculation & Single-Meal Physiological Cap
The system SHALL compute Mifflin-St Jeor BMR, add active energy scaled by damping factor `0.65`, and cap single-meal target calories at `900.0 kcal`.

#### Scenario: Real-time active calorie damping and cap
- **GIVEN** user anthropometric attributes and active calories $C_{\text{act}}$
- **WHEN** `calculate_dynamic_budget()` executes
- **THEN** $\text{Dynamic TDEE} = \text{BMR} + (0.65 \times C_{\text{act}})$
- **AND** single-meal budget SHALL satisfy $\text{Budget}_{\text{meal}} \le 900.0\,\text{kcal}$
- **AND** when wearable data is unlinked or times out, `static_estimate()` SHALL execute with `low_confidence == True`
