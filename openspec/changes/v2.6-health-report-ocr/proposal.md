# OpenSpec Change Proposal: v2.6 Health Checkup Report Vision OCR

## Motivation
Users already have 1-tap Gemini Vision screenshot OCR for wearable activity apps (`POST /api/wearable/screenshot`), but still had to manually type 10+ anthropometric and health checkup numbers (height, weight, SBP/DBP, fasting glucose, uric acid, LDL-C, eGFR) into the sidebar form.

## Proposed Changes
1. **Gemini Multimodal Health Report OCR (`src/recommender.py`)**:
   - Add `GeminiRecommender.extract_health_report_from_image(image_b64, mime_type)` and deterministic sanitizer `_sanitize_health_ocr_payload(parsed)`.
   - Extract `gender`, `age`, `height_cm`, `weight_kg`, `blood_pressure_systolic`, `blood_pressure_diastolic`, `fasting_glucose_mg_dl`, `uric_acid_mg_dl`, `ldl_c_mg_dl`, `egfr_ml_min`, and any declared `allergens` (mapped to the 12 standard TFDA keys) from paper checkup photos or 健康存摺 screenshots.
   - Enforce physiological bounds validation so OCR artifacts never inject impossible values into clinical gates.
2. **REST Endpoint (`app.py`)**:
   - Add `POST /api/health/ocr` accepting `{ image_base64, mime_type }` and returning sanitized structured health metrics plus a human-readable list of recognized fields.
3. **Mobile-First Upload & Auto-Fill UI (`app.py`)**:
   - Add `📄 拍照／上傳健檢報告自動帶入` button inside the `👤 基本資料與健檢數值` card, compressing uploads to 1400px JPEG client-side, auto-filling all detected inputs/allergens, and immediately refreshing live red-flag clinical rule badges (`updateClinicalRuleBadges()`).
4. **Verification & OpenSpec Sync**:
   - Add unit test `test_19_health_report_ocr_parsing_and_endpoint` in `tests/test_agent.py`.
   - Sync `openspec/config.yaml` (`2.6.0`), `openspec/specs/clinical-rules/spec.md`, and `AGENTS.md`.
