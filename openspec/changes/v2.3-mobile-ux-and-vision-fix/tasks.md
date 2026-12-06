# Implementation Tasks: `v2.3-mobile-ux-and-vision-fix`

- [x] 1. Create OpenSpec `v2.3-mobile-ux-and-vision-fix` change package.
- [x] 2. Fix `extract_wearable_from_image()` in `src/recommender.py` (remove multimodal JSON-mode conflict, strengthen Mi Fitness / Google Fit Chinese OCR prompt, sanitize comma/unit strings).
- [x] 3. Rebuild `app.py` with Mobile-First responsive layout (mobile slide-out drawer, `100dvh`, safe-area padding), client-side Canvas image compression, and strip all technical/academic jargon from user-facing UI.
- [x] 4. Test Mi Fitness & Google Fit Chinese screenshot OCR live, verify 14/14 unit tests & `scripts/deploy_check.py`, mark OpenSpec completed, and push to GitHub/Render.
