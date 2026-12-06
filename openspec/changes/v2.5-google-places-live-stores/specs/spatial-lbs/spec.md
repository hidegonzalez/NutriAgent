# Delta Spec: Spatial LBS Google Places Direct Single-Store Links
Change ID: `v2.5-google-places-live-stores`

### Requirement: Category-Matched Real Store Retrieval via Google Places API (New)
When `GOOGLE_MAPS_API_KEY` is configured and `enable_live_search=True`, the system SHALL retrieve real nearby restaurants using category-specific `places:searchText` queries with a 30-minute spatial cache and Pro-tier `X-Goog-FieldMask`, binding each store's exact `googleMapsUri` directly to `maps_url`.

#### Scenario: Direct Single-Store Google Maps Link
- **GIVEN** `lbs_source == "google_places_live"` with a valid `google_maps_uri`
- **WHEN** `SpatialLBSEngine.build_maps_links()` is called
- **THEN** `maps_url` SHALL equal `google_maps_uri` so tapping「選這個・導航」opens that exact store's Google Maps page

### Requirement: Strict Store-Category Relevance & Blacklist Filtering
The system SHALL reject mismatched or unhealthy store types (e.g., `肉包`, `豆漿`, `永和`, `炸雞`, `麥當勞`, `手搖飲`) before binding any store to a clinical meal template.

#### Scenario: Rejecting Meat-Bun and Soy-Milk Shops
- **GIVEN** Google Places results named `(郎)港式鮮肉包 - 竹北店` (`restaurant`) or `永和豆漿` (`breakfast_restaurant`)
- **WHEN** `_match_google_place_prefix()` evaluates them
- **THEN** it SHALL return `None` and NEVER bind them to `FIT_` or `CAFE_` healthy meal templates
