# Tasks: v2.7-presentation-tour-mode

- [x] Add `TOUR_EXAMPLE_PROMPTS` (group, text, expect) and demo persona constants in `app.py`; pass them to the template via `tojson`
- [x] Add tour CSS (overlay spotlight, tooltip card, example block, question gallery, mobile layout) to `HTML_TEMPLATE`
- [x] Add `🎓 導覽` top-bar button and `?tour=1` auto-start
- [x] Implement tour engine JS: step list, positioning, drawer handling on mobile, keyboard navigation, `套用範例` actions, gallery click-to-send and advance
- [x] Add `test_20_presentation_tour_examples` in `tests/test_agent.py`
- [x] Verify in browser at desktop and mobile widths (every step, every 套用範例, gallery send)
- [x] Run `tests/test_agent.py`, `benchmark.py`, `scripts/deploy_check.py`
- [x] Sync `openspec/config.yaml` (`2.7.0`) and `AGENTS.md` version history
