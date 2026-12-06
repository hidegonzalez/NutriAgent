# Delta Spec: Multi-Platform Wearable Auto-Detection & Real-Time Taiwan LBS
Capability Path: `openspec/changes/v2.1-live-lbs-wearable-hub/specs/multi-wearable-live-lbs/spec.md`

## Requirement: Unified 6-Platform Wearable Auto-Classification
The system SHALL support Google Fit, Fitbit, Strava, Oura Ring, Apple Health, and Android Health Connect through a unified IoT pipeline, and SHALL automatically classify activity levels (`sedentary`, `moderate`, `high_active`) after `plausibility_check()` without requiring manual activity preset dropdowns.

### Scenario: Apple Health Webhook Push & Vibration Artifact Filtering
- **GIVEN** a JSON push to `POST /api/wearable/push` with `provider="apple_health"`, `steps=11800`, `active_kcal=540`, `heart_rate=112`
- **WHEN** `parse_device_push_payload()` executes
- **THEN** `activity_level` SHALL be classified as `"high_active"` and `plausibility_passed` SHALL be `True`
- **AND** when `steps=14000` with resting `heart_rate=65`, `plausibility_passed` SHALL be `False` and `activity_level` SHALL be corrected to `"sedentary"`

## Requirement: GPS Location with Configurable Radius, Transport ETA & Taiwan Live Search
The system SHALL allow users to select search radius (`0.5`–`10.0 km`) and transport mode (`walking`, `ubike`, `scooter`, `driving`), compute transport-specific ETA (`travel_time_min`), and query real nearby stores via OpenStreetMap Overpass API without infinite recursion when operating outside the local catalog area.

### Scenario: Scooter ETA vs Walking ETA & Non-Taipei Coordinates
- **GIVEN** a candidate meal ~0.9 km away
- **WHEN** retrieved with `transport_mode="scooter"` vs `transport_mode="walking"`
- **THEN** `scooter` `travel_time_min` SHALL be strictly less than `walking` `travel_time_min`
- **AND** querying coordinates outside 2.5 km with `enable_live_search=False` SHALL NOT raise `RecursionError`

## Requirement: Pre-Flight Secret Leak Guard & Hidden API Key UI
The web UI SHALL load `GEMINI_API_KEY` strictly on the server (`.env` / cloud env vars) and SHALL NOT render the API key in client HTML; `scripts/deploy_check.py` SHALL block pushes if `.env` or hardcoded keys are detected.
