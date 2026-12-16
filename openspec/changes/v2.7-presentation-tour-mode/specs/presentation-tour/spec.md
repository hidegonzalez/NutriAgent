# Delta Spec: Presentation Tour Mode
Change ID: `v2.7-presentation-tour-mode`

## ADDED Requirements

### Requirement: Guided Tour Entry Points
The web UI SHALL provide a guided tour that can be started from a top-bar `🎓 導覽` button and SHALL auto-start when the page is opened with the query parameter `tour=1`.

#### Scenario: Auto-start for presentation
- **GIVEN** the presenter opens `/?tour=1`
- **WHEN** the page finishes loading
- **THEN** the tour SHALL start at step 1 with a spotlight overlay and a tooltip card

#### Scenario: Exit at any time
- **GIVEN** the tour is active
- **WHEN** the user presses `Esc` or clicks `結束`
- **THEN** the overlay SHALL be removed and the UI SHALL remain fully usable with any applied demo values kept

### Requirement: Example on Every Step
Every tour step SHALL show a concrete example. Steps that target a form card SHALL provide a `套用範例` action that fills the demo persona values and triggers the existing UI handlers so the effect is visible immediately.

#### Scenario: Health metrics example triggers red-flag badges
- **GIVEN** the tour is on the health metrics step
- **WHEN** the user clicks `套用範例`
- **THEN** blood pressure SHALL be set to 145/92 and uric acid to 7.8
- **AND** the hypertension and hyperuricemia rule badges SHALL appear

#### Scenario: Wearable example shows plausibility check
- **GIVEN** the tour is on the today's activity step
- **WHEN** the user clicks `套用範例`
- **THEN** 15000 steps with heart rate 65 SHALL be applied through `/api/wearable/manual`
- **AND** the activity card SHALL show the low-confidence vehicle-vibration result

### Requirement: Example Question Gallery at Chat Input
The chat input step SHALL present example questions in three groups (`常用問法`, `你可能沒想到可以這樣問`, `推薦之後可以這樣回`), defined once in `TOUR_EXAMPLE_PROMPTS`. Clicking a question SHALL send it as a chat message.

#### Scenario: Non-obvious question explains the clinical gate
- **GIVEN** the demo persona with hypertension
- **WHEN** the user clicks `排骨便當為什麼不能吃？`
- **THEN** `/api/chat` SHALL return HTTP 200 and the reply SHALL list the gate rejection reasons

#### Scenario: Every gallery question works offline
- **GIVEN** no `GEMINI_API_KEY` and no `GOOGLE_MAPS_API_KEY`
- **WHEN** each question in `TOUR_EXAMPLE_PROMPTS` is posted to `/api/chat` with the demo persona
- **THEN** every response SHALL be HTTP 200 with `status == "success"` and match its declared expectation

### Requirement: Safety Invariants Unchanged
The tour SHALL NOT alter clinical rules, the allergen gate, ranking, or any API contract.

#### Scenario: Benchmark unchanged
- **WHEN** `python benchmark.py` runs after the change
- **THEN** `benchmark_status` SHALL be `PASSED` with CVR = 0.0%, AVR = 0.0%, and caloric MAE unchanged at 99.1 kcal
