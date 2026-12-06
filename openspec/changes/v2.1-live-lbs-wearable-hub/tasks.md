# Implementation Tasks: `v2.1-live-lbs-wearable-hub`

- [x] 1. Add zero-dependency `.env` loader (`load_local_env`), support `AQ.` / `AIza` Gemini keys via `x-goog-api-key`, upgrade default model to `gemini-3.5-flash-lite` with multi-model fallback, and hide API key input in UI.
- [x] 2. Add Render Blueprint deployment assets (`render.yaml`, `Procfile`, `gunicorn`, `/healthz`, `DEPLOY.md`) and 4-stage pre-flight check script (`scripts/deploy_check.py`).
- [x] 3. Replace preset clinical profile dropdown and online preference weights panel in `app.py` with direct user anthropometric & checkup input form and live clinical rule badges.
- [x] 4. Fix infinite recursion in `src/spatial_lbs.py` (`radius_km < 2.5`), add Taiwan-wide OpenStreetMap Overpass live store search + Nominatim reverse geocoding fallback, and add 3 zero-allergen low-carb convenience store meals.
- [x] 5. Switch location UI to automatic browser GPS with user-selectable search distance (`0.5–10 km`) and transport mode (`walking`, `ubike`, `scooter`, `driving`) ETA computation.
- [x] 6. Implement 6-platform wearable IoT hub (`google_fit`, `fitbit`, `strava`, `oura`, `apple_health`, `health_connect`) with unified OAuth routes, device push webhook (`/api/wearable/push`), and automatic activity classification.
- [x] 7. Expand automated verification suite to 13/13 tests (`tests/test_agent.py`) and verify `CVR = 0.0%`, `AVR = 0.0%`, `MAE = 113.13 kcal`.
- [x] 8. Sync permanent OpenSpec specs (`openspec/specs/`), `AGENTS.md`, `HANDOVER.md`, and `README.md` with full v1.0 → v2.1 history.
