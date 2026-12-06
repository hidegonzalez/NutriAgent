# OpenSpec Change Proposal: v2.5 Google Places Live Stores & Strict Category Matching

## Motivation
In v2.4, when OpenStreetMap Overpass timed out or lacked Taiwan restaurant coverage (e.g., Zhubei), recommendations fell back to generic area Google Maps search links (`maps/search/?api=1&query=<area>+<category>`). Users expect tapping「選這個・導航」to jump **directly to a real nearby store's Google Maps page**, and a blind `searchNearby(includedTypes=["restaurant"])` caused mismatches where meat-bun shops (`肉包店`) or traditional soy-milk shops (`永和豆漿`) were mapped onto healthy bento / salad templates.

## Proposed Changes
1. **Google Maps Places API (New) Targeted Category Text Search (`src/spatial_lbs.py`)**:
   - When `GOOGLE_MAPS_API_KEY` (including free no-credit-card Maps Demo Keys) is configured, run parallel category-specific `places:searchText` calls (`健康餐盒 舒肥 水煮餐`, `涮涮鍋 個人小火鍋`, `越南河粉 越式料理`, `夏威夷拌飯 Poke 輕食沙拉`) biased to user GPS & radius.
   - Bind each real store's exact name, coordinates, Haversine distance/ETA, and direct `googleMapsUri` (`https://maps.google.com/?cid=...`) onto matching clinically verified nutrition templates.
2. **Quota Protection & Seamless Fallback**:
   - Use Pro-tier `X-Goog-FieldMask` (`places.displayName,places.location,places.googleMapsUri,places.primaryType,places.types`) and a 30-minute spatial grid cache (`_places_cache`) to minimize API calls.
   - Automatically fall back to OSM Overpass + area Google Maps search if `GOOGLE_MAPS_API_KEY` is unset or daily demo quota pauses.
3. **Strict Store Blacklist & Regression Testing**:
   - Strictly reject inappropriate store types (`肉包`, `包子`, `豆漿`, `永和`, `炸雞`, `鹹酥雞`, `手搖飲`, `麥當勞`, `肯德基`, etc.) in `_query_google_places_text()` and `_match_google_place_prefix()`.
   - Add `test_18_google_places_live_mapping` in `tests/test_agent.py`.
