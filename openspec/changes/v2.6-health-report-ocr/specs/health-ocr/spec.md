# Delta Spec: Health Checkup Report Vision OCR
Change ID: `v2.6-health-report-ocr`

### Requirement: Structured Health Checkup OCR Extraction
When a user uploads a health checkup report image or 健康存摺 screenshot to `POST /api/health/ocr`, the system SHALL extract anthropometric and clinical checkup metrics (`gender`, `age`, `height_cm`, `weight_kg`, `blood_pressure_systolic`, `blood_pressure_diastolic`, `fasting_glucose_mg_dl`, `uric_acid_mg_dl`, `ldl_c_mg_dl`, `egfr_ml_min`, `allergens`), sanitize all numbers within physiological bounds, and auto-fill only the recognized fields in the UI.

#### Scenario: Taiwan Health Report Auto-Fill & Red-Flag Activation
- **GIVEN** a health checkup image showing BP `142/92 mmHg`, AC Glucose `112 mg/dL`, Uric Acid `7.6 mg/dL`, LDL `145 mg/dL`, eGFR `88`
- **WHEN** `POST /api/health/ocr` processes the image
- **THEN** the API SHALL return HTTP `200` with `recognized_count >= 5` and exact sanitized numbers
- **AND** the UI SHALL populate those fields and immediately activate corresponding red-flag clinical rule badges without overwriting unrecognized fields

#### Scenario: Missing or Unreadable Image Handling
- **GIVEN** an empty payload or an image containing no recognizable health metrics
- **WHEN** `POST /api/health/ocr` is called
- **THEN** the API SHALL return HTTP `400` with a clear Traditional Chinese error message and SHALL NOT crash or overwrite existing form values
