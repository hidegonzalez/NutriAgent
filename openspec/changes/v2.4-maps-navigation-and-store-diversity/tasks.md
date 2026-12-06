# Tasks: v2.4-maps-navigation-and-store-diversity

- [x] Expand `data/meal_catalog.json` with diverse non-convenience Taiwan dining meals (hotpot, Vietnamese pho, Japanese grilled set, poke bowl, cafe plate, healthy pork box)
- [x] Upgrade `src/spatial_lbs.py` to map real OSM restaurants, diversify fallback categories, and generate `maps_url` / `maps_label`
- [x] Upgrade `src/recommender.py` to fix negated keyword boost, parse `excluded_categories`/`included_categories`, enforce default convenience-store cap (max 1 in Top-3), and streamline Gemini conversational tone
- [x] Upgrade `src/agent.py` to enforce session-level category exclusions before ranking and return clean confirmation without re-recommending on `accept`
- [x] Upgrade `app.py` so tapping「選這個」directly opens Google Maps and shows a clean confirmation + navigation card, plus map preview links on cards
- [x] Add regression tests in `tests/test_agent.py` and verify `tests`, `benchmark.py`, and `scripts/deploy_check.py`
- [x] Push to GitHub `main` and verify live on `https://nutriagent-us.onrender.com`
