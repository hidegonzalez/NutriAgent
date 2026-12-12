# Capability: Clinical Rules, Medical Nutrition Therapy (MNT) & TFDA-11 Allergen Gate
Capability Path: `openspec/specs/clinical-rules/spec.md`

## Overview
Enforces deterministic clinical constraint gating (2025 AHA/ACC Hypertension, ADA 2026 Pre-Diabetes, 2020 ACR Gout, LDL-C Hyperlipidemia, CKD `eGFR < 60`) and Taiwan FDA (TFDA) 11 mandatory food allergen alias isolation before AI scoring. Never relaxes clinical or allergen rules when the safe pool is empty.

---

### Requirement: Clinical Hard-Constraint Pruning (Never-Relax Invariant)
The system SHALL evaluate candidate meals against user clinical metrics and declared TFDA-11 allergens, rejecting any violation with zero exceptions (`CVR = 0.0%`, `AVR = 0.0%`).

#### Scenario: Multi-Disease & TFDA-11 Allergen Gate
- **GIVEN** a user health profile (preset or user-submitted `custom_profile`)
- **WHEN** `filter_safe_candidates()` executes
- **THEN** hypertension ($\text{SBP} \ge 130$ or $\text{DBP} \ge 85$) SHALL reject `sodium_mg > 700` or `is_deep_fried == True`
- **AND** pre-diabetes ($\text{FG} \ge 100$) SHALL reject `glycemic_index == "High"` or `added_sugar_g > 5.0`
- **AND** gout ($\text{UA} \ge 7.0$) SHALL reject `purine_level == "High"`
- **AND** hyperlipidemia ($\text{LDL} \ge 130$) SHALL reject `saturated_fat_g > 5.0` or `is_deep_fried == True`
- **AND** CKD (`egfr_ml_min < 60`) SHALL reject high potassium or high phosphorus items
- **AND** any declared TFDA-11 allergen (or alias) SHALL be rejected immediately

#### Scenario: Empty Safe Candidate Pool
- **GIVEN** a scenario where zero candidates pass clinical and allergen rules
- **WHEN** `run_recommendation()` executes
- **THEN** the system SHALL NOT relax rules and SHALL return `status == "no_compliant_meal"`, `recommendations == []`, and actionable `order_tips`

---

### Requirement: Health Checkup Report Vision OCR Ingestion (v2.6)
The system SHALL accept health checkup report photos or 健康存摺 screenshots via `POST /api/health/ocr`, extract structured anthropometric/clinical metrics and TFDA-11 allergens via Gemini Multimodal Vision, sanitize all numbers within physiological bounds, and auto-fill recognized fields in the UI to immediately trigger clinical red-flag badges.

#### Scenario: Health Report Photo Auto-Fill
- **GIVEN** a health checkup image showing `142/92 mmHg`, fasting glucose `112 mg/dL`, uric acid `7.6 mg/dL`, LDL `145 mg/dL`, eGFR `88`
- **WHEN** `POST /api/health/ocr` processes the image
- **THEN** `_sanitize_health_ocr_payload()` SHALL extract all valid biomarkers within physiological bounds, drop any out-of-range artifacts, and return HTTP `200` with `recognized_fields` for UI auto-fill
