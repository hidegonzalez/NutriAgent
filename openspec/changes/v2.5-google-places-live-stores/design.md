# Technical Design: v2.5 Google Places Live Stores

## Architecture Flow
```
User GPS (lat, lon, radius_km)
  ├─ GOOGLE_MAPS_API_KEY present?
  │    ├─ Hit 30-min spatial grid cache (`txt_{round(lat,3)}_{round(lon,3)}_{bucket}`)? -> Return cached real stores
  │    └─ Miss -> ThreadPoolExecutor(max_workers=4) -> 4 parallel `places:searchText` queries:
  │          1. FIT_  : "健康餐盒 舒肥 水煮餐"
  │          2. HOT_  : "涮涮鍋 個人小火鍋"
  │          3. NOO_  : "越南河粉 越式料理"
  │          4. POKE_ : "夏威夷拌飯 Poke 輕食沙拉"
  │         -> Filter distance <= max(radius_km, 2.5) km & reject `INAPPROPRIATE_STORE_KEYWORDS`
  │         -> Bind exact `store_name`, `coordinates`, `google_maps_uri` (`lbs_source = "google_places_live"`)
  └─ Fallback (no key or empty/quota paused):
       -> OpenStreetMap Overpass API -> Nominatim area `maps/search` fallback
```

## Google Maps Deep-Link Resolution (`SpatialLBSEngine.build_maps_links`)
1. `lbs_source == "google_places_live"` with `google_maps_uri` -> Direct single-store URL (`https://maps.google.com/?cid=...`), label `"直接開啟該店家 Google 地圖"`.
2. `lbs_source in ("local_catalog", "osm_live")` -> Turn-by-turn directions (`https://www.google.com/maps/dir/?api=1&destination=lat,lon&travelmode=...`).
3. `lbs_source == "chain_standard_nearby"` -> Area nearby search (`https://www.google.com/maps/search/?api=1&query=<area>+<keyword>`).
