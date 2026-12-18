# Tasks: v2.8-no-repeat-stores-in-session

- [x] Retain up to 4 distinct real stores per category prefix in `src/spatial_lbs.py`
- [x] Enforce store uniqueness in `GeminiRecommender.select_diverse_top_k()` Pass 2 (`src/recommender.py`)
- [x] Track `session_recommended_stores` in `src/agent.py` and exclude shown stores across turns with graceful exhaustion cycling
- [x] Persist `session["recommended_stores"]` across Gunicorn workers in `app.py` and clear on `reset_chat`
- [x] Add `test_21_no_duplicate_stores_within_same_conversation` in `tests/test_agent.py` (21/21 passing)
- [x] Sync `openspec/config.yaml` (`2.8.0`) and `AGENTS.md`, run `scripts/deploy_check.py`, and push to GitHub `main`
