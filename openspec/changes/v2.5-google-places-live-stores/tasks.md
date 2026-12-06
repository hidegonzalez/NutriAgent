# Tasks: v2.5-google-places-live-stores

- [x] Integrate Google Maps Places API (New) parallel category Text Search (`places:searchText`) with 30-minute spatial grid cache in `src/spatial_lbs.py`
- [x] Return direct `googleMapsUri` single-store links in `SpatialLBSEngine.build_maps_links()`
- [x] Add strict `INAPPROPRIATE_STORE_KEYWORDS` blacklist and tighten `_match_google_place_prefix()` so meat-bun (`肉包`) and soy-milk (`永和豆漿`) shops never match healthy bento/salad templates
- [x] Add `GOOGLE_MAPS_API_KEY=` placeholder to `.env.example` (keep real key gitignored in `.env` and Render Environment Variables)
- [x] Add regression test `test_18_google_places_live_mapping` in `tests/test_agent.py` (18/18 passing)
- [x] Deploy to Render US Oregon (`https://nutriagent-us.onrender.com`) and verify live Zhubei single-store links (`深深蔓逸品鍋物`, `輕島 Isla Vita 精緻健康餐盒`, `彩碗 ColorBowl Poke`)
- [x] Sync `openspec/config.yaml`, `openspec/specs/*`, and `AGENTS.md` to v2.5.0
