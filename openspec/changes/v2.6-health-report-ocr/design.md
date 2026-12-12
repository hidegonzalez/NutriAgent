# Technical Design: v2.6 Health Checkup Report Vision OCR

## Data Flow
```
User Photo / 健康存摺 Screenshot
  -> Client-side Canvas Compression (max 1400px JPEG, quality 0.88)
  -> POST /api/health/ocr { image_base64, mime_type }
  -> GeminiRecommender.extract_health_report_from_image()
       -> Gemini REST API (`gemini-3.5-flash-lite` + fallback chain, `x-goog-api-key`)
       -> `_sanitize_health_ocr_payload()` (numeric extraction, SBP/DBP slash parsing, physiological range guards, TFDA allergen key normalization)
  -> JSON response { status, extracted, recognized_fields, recognized_count }
  -> Frontend auto-fills form inputs + allergen checkboxes -> triggers `updateClinicalRuleBadges()`
```

## Physiological Sanity Bounds
- `age`: `[10, 110]`
- `height_cm`: `[100, 230]`
- `weight_kg`: `[30, 220]`
- `blood_pressure_systolic`: `[70, 240]`
- `blood_pressure_diastolic`: `[40, 150]`
- `fasting_glucose_mg_dl`: `[50, 450]`
- `uric_acid_mg_dl`: `[1.0, 20.0]`
- `ldl_c_mg_dl`: `[30, 350]`
- `egfr_ml_min`: `[5, 160]`
