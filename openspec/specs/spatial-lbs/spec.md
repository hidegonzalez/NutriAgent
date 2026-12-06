# Capability: Spatial LBS, Real-Time Taiwan Store Search & Transport ETA
Capability Path: `openspec/specs/spatial-lbs/spec.md`

## Overview
Retrieves physical restaurant meals and convenience store options around browser GPS coordinates using Haversine distance, user-selectable search radius (`0.5–10.0 km`), transport-mode ETA estimation (`walking`, `ubike`, `scooter`, `driving`), Google Maps Places API (New) targeted category Text Search with direct `googleMapsUri` single-store links (30-min spatial cache + strict store blacklist), and seamless OpenStreetMap Overpass / Nominatim area fallback across Taiwan.

---

### Requirement: Geospatial Distance & Transport-Mode ETA Calculation
The system SHALL compute great-circle distance in kilometers via Haversine formula and estimate arrival duration according to the selected transport mode (`walking`, `ubike`, `scooter`, `driving`).

#### Scenario: Transport-Mode ETA Comparison
- **GIVEN** a meal ~0.9 km away from user GPS coordinates
- **WHEN** retrieved with `transport_mode="scooter"` vs `transport_mode="walking"`
- **THEN** `scooter` `travel_time_min` SHALL be strictly smaller than `walking` `travel_time_min`

---

### Requirement: Bounded Radius Expansion & Real-Time Overpass Discovery
The system SHALL expand local search radius at most once (`1.2 km` $\rightarrow$ `2.5 km`) without infinite recursion; when `enable_live_search=True` and outside local catalog coverage, it SHALL query OpenStreetMap Overpass API (with Nominatim reverse-geocoding standard chain fallback).

#### Scenario: Coordinates Outside Local Catalog Area
- **GIVEN** coordinates outside Taipei (e.g., Taichung `24.1500, 120.6700`)
- **WHEN** `retrieve_nearby_meals(..., enable_live_search=False)` is called
- **THEN** it SHALL return `[]` without raising `RecursionError`
- **AND** when `enable_live_search=True`, it SHALL prioritize Google Places API (New) category Text Search (`google_places_live`) when `GOOGLE_MAPS_API_KEY` is configured, falling back to OSM Overpass / Nominatim area search seamlessly

---

### Requirement: Direct Single-Store Google Maps Links & Strict Store Blacklist (v2.5)
The system SHALL generate a valid `maps_url` for every candidate (`googleMapsUri` for `google_places_live`, `maps/dir` for exact catalog/OSM coordinates, `maps/search` for area fallback) and SHALL strictly reject mismatched store types (`肉包`, `豆漿`, `永和`, `炸雞`, `麥當勞`, `手搖飲`, etc.) from healthy meal templates.

#### Scenario: Category-Matched Real Store vs Blacklisted Shop
- **GIVEN** nearby Google Places candidates including `輕島 Isla Vita 精緻健康餐盒` and `(郎)港式鮮肉包` / `永和豆漿`
- **WHEN** `_match_google_place_prefix()` and `build_maps_links()` are executed
- **THEN** `輕島 Isla Vita 精緻健康餐盒` SHALL map to `FIT_` with its direct `googleMapsUri`
- **AND** `(郎)港式鮮肉包` and `永和豆漿` SHALL return `None`
