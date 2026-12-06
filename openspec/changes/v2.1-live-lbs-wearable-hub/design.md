# Technical Design: v2.1 Multi-Wearable Hub, Real-Time Taiwan LBS & Cloud Deployment

## 1. Unified Multi-Platform Wearable IoT Hub (`src/iot_pipeline.py`, `app.py`)
```
Cloud OAuth 2.0 APIs (Google Fit / Fitbit / Strava / Oura) ──┐
                                                             ├──► plausibility_check() ──► classify_activity_level() ──► Dynamic TDEE (0.65 damping, 900 kcal cap)
On-Device Webhooks (Apple Health / Android Health Connect) ──┘
```
- **OAuth Routes**: `GET /auth/wearable/<provider>` and `GET /auth/wearable/<provider>/callback` store Bearer tokens strictly in server-side `session` (never rendered in HTML).
- **Device Push Webhook**: `POST /api/wearable/push` ingests standardized JSON from iOS Shortcuts or Android Health Connect companion apps.
- **Auto Classification**:
  - `high_active`: `steps >= 10000` or `active_kcal >= 500` or `avg_hr >= 105`
  - `moderate`: `steps >= 4000` or `active_kcal >= 220`
  - `sedentary`: otherwise
- **Graceful Degradation**: Unlinked or timed-out streams fall back to `static_estimate()` with `low_confidence = True` without blocking recommendations.

## 2. Real-Time Taiwan LBS & Transport ETA (`src/spatial_lbs.py`)
- Supports 4 transport modes (`walking`: 12 min/km, `ubike`: 4 min/km, `scooter`: 2 min/km, `driving`: 1.8 min/km) and user-selected search radius (`0.5` to `10.0 km`).
- Local catalog queries remain zero-latency (`< 0.5 ms`) for unit tests and benchmarks (`enable_live_search=False`).
- Live chat requests (`enable_live_search=True`) query OpenStreetMap Overpass API when outside local coverage, binding real nearby store names and exact Haversine distances to verified nutrition menus (with Nominatim reverse-geocoding standard chain fallback when Overpass is rate-limited).

## 3. Cloud Deployment & Secret Safety (`render.yaml`, `scripts/deploy_check.py`)
- `scripts/deploy_check.py` enforces 4 pre-flight gates before any Git push: required assets, full `unittest` suite (13/13) + `/healthz` + zero key in HTML, Git `.env` & regex secret leak scan, and optional Render Deploy Hook trigger.
