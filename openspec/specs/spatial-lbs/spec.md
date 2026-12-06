# Capability: Spatial LBS, Real-Time Taiwan Store Search & Transport ETA
Capability Path: `openspec/specs/spatial-lbs/spec.md`

## Overview
Retrieves physical restaurant meals and convenience store options around browser GPS coordinates using Haversine distance, user-selectable search radius (`0.5–10.0 km`), transport-mode ETA estimation (`walking`, `ubike`, `scooter`, `driving`), and real-time OpenStreetMap Overpass API store discovery across Taiwan.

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
- **AND** when `enable_live_search=True`, it SHALL return nearby Taiwan convenience store / matched OSM store candidates bound to verified nutrition menus
