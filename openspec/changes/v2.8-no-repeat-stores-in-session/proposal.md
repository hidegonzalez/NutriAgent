# OpenSpec Change Proposal: v2.8 No Repeat Stores Within Same Conversation

## Motivation
When a user asks for another recommendation or clicks「換一家」within the same conversation, the system previously returned the same Top-3 stores repeatedly because:
1. `SpatialLBSEngine._build_live_candidates_from_osm()` kept only 1 nearest store per brand/category prefix (`matched_brands[prefix] = place`), discarding the 2nd–5th real stores returned by Google Places.
2. `NutriAgent.chat()` and `app.py` did not track previously shown store names across turns.
3. `GeminiRecommender.select_diverse_top_k()` Pass 2 did not check `store in used_stores`.

## Proposed Changes
1. **Multi-Store Pool per Category (`src/spatial_lbs.py`)**: Retain up to 4 distinct real stores per category prefix with unique `meal_id` suffixes (`__s1`..`__s3`).
2. **Session Shown-Store Memory (`src/agent.py`, `src/recommender.py`)**:
   - Track `self.session_recommended_stores` in `NutriAgent` (reset on `clear_conversation()`).
   - Exclude already-shown stores after clinical & allergen hard gating (never relaxing safety rules); gracefully cycle only when all safe stores have been exhausted.
   - Enforce `store not in used_stores` in `select_diverse_top_k()` Pass 2 as well.
3. **Multi-Worker Session Persistence (`app.py`)**: Persist `session["recommended_stores"]` across Gunicorn workers and clear on `reset_chat`.
4. **Regression Testing (`tests/test_agent.py`)**: Add `test_21_no_duplicate_stores_within_same_conversation` (`21/21` passing).
