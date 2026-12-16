# OpenSpec Change Proposal: v2.7 Presentation Tour Mode

## Motivation
NutriAgent is demonstrated live at the final project presentation. A first-time viewer (the professor) sees a sidebar with ten numeric fields, twelve allergen checkboxes, a wearable card, a location card, and an empty chat box, and does not know what to type or why each part matters. The demo currently depends on the presenter remembering which questions exercise which feature (clinical gate explanation, feedback re-ranking, wearable plausibility check, Google Maps hand-off).

## Proposed Changes
1. **Guided tour overlay (`app.py` HTML_TEMPLATE, frontend only)**:
   - Entry points: a `🎓 導覽` button in the top bar, and `/?tour=1` auto-starts the tour on page load.
   - Spotlight overlay highlighting one UI region per step, with a tooltip card showing step title, one-sentence purpose, an **example** block, step counter, `上一步／下一步／結束`, and keyboard `← → Esc`.
   - Mobile (`<= 900px`): sidebar steps open the drawer automatically; chat steps close it.
2. **Example on every step**:
   - Form steps (health metrics, allergens, today's activity, location) carry a `套用範例` button that fills the demo persona values and fires the existing handlers (`updateClinicalRuleBadges()`, `applyManualWearable()`, `refreshSummaryBar()`), so the effect is visible immediately.
   - Non-form steps (health report OCR, summary chips, result cards) show a concrete worked example in text.
3. **Example question gallery at the chat input step**:
   - Three groups: `常用問法`, `你可能沒想到可以這樣問`, `推薦之後可以這樣回`.
   - Clicking a question fills `#chatInput`, sends it, and advances the tour to the result step.
   - The question list is defined once in Python (`TOUR_EXAMPLE_PROMPTS` in `app.py`) and rendered into the page via Jinja `tojson`, so tests and UI share the same source.
4. **Verification**:
   - Add `test_20_presentation_tour_examples` in `tests/test_agent.py`: the index page renders the tour markup, and every gallery question returns HTTP 200 with its expected behaviour from `/api/chat` with no API keys set.
   - Sync `openspec/config.yaml` (`2.7.0`) and `AGENTS.md` version history.

## Out of Scope
- No change to clinical rules, allergen gate, ranking, TDEE, LBS, or any `/api/*` contract. CVR/AVR/MAE must be unchanged.
- No new dependencies; no external tour library.
