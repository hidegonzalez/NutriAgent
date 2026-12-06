# OpenSpec Change Proposal: v2.4 Maps Navigation & Store Diversity

## Motivation (User Feedback from Mobile Live Testing)
1. Clicking「選這個」on a recommendation card triggered a redundant `/api/chat` round-trip that generated another AI reply and another set of Top-3 recommendation cards, with no Google Maps navigation jump.
2. Recommendations were heavily biased toward convenience stores (`7-Eleven` / `全家`), and typing `不要超商` actually boosted convenience stores (`+0.25`) due to substring matching (`"超商" in "不要超商"`) without negative-intent exclusion.

## Proposed Changes
1. **Non-Convenience Catalog Expansion (`data/meal_catalog.json`)**: Add diverse healthy Taiwan dining templates (健康餐盒、昆布清湯涮涮鍋、越式牛肉河粉、日式鹽烤定食、夏威夷波奇碗、輕食咖啡館).
2. **Real OSM Restaurant Mapping & Google Maps Deep Links (`src/spatial_lbs.py`)**:
   - Map real Overpass `restaurant`/`fast_food`/`cafe` results to cuisine-matched templates instead of discarding non-chain restaurants.
   - Generate `maps_url` and `maps_label` for every candidate (turn-by-turn `maps/dir` for exact coordinates; `maps/search` with area + store keyword for area fallback).
3. **Deterministic Negative Filter & Category Diversity (`src/recommender.py`, `src/agent.py`)**:
   - Parse negative store/category constraints (`不要超商`, `不要便利商店`, `不要7-11`, `不要全家`, `不要便當`, `不要火鍋`, `不要麵`) and persist session-level exclusions.
   - Fix substring bug so negated keywords never receive positive query boost.
   - Cap convenience stores to at most 1 item in default Top-3 when non-convenience safe candidates exist.
   - Return clean confirmation (`selected_meal`, `recommendations: []`) on `accept` feedback without re-recommending.
4. **Direct Google Maps Jump on Selection (`app.py`)**:
   - Clicking「選這個」synchronously opens Google Maps (`maps_url`), logs `accept` via `/api/feedback`, and renders a clean confirmation card with a Google Maps button instead of triggering a new chat recommendation loop.
