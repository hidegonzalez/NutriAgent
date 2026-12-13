# Tasks: v2.6-health-report-ocr

- [x] Implement `_sanitize_health_ocr_payload()` and `extract_health_report_from_image()` in `src/recommender.py`
- [x] Add `POST /api/health/ocr` endpoint in `app.py`
- [x] Add `📄 上傳健檢報告／健康存摺截圖` button, client-side 1400px image compression, auto-fill handler, and live badge refresh in `app.py`
- [x] Add regression test `test_19_health_report_ocr_parsing_and_endpoint` in `tests/test_agent.py`
- [x] Sync `openspec/config.yaml` (`2.6.0`), `openspec/specs/clinical-rules/spec.md`, and `AGENTS.md`
- [x] Run `tests/test_agent.py`, `benchmark.py`, and `scripts/deploy_check.py`, push to GitHub `main`, and verify `/api/health/ocr` live on Render
- [x] Complete final submission deliverables: `experiments.py` baseline/ablation study, IEEE 2-column conference paper draft (`paper/NutriAgent_IEEE_Conference_Draft.docx` & `.tex`), updated `NutriAgent_Proposal.docx`, 15:37 YouTube v2.6 full video (`https://youtu.be/sO7iu-Y2WZA`) with 170-cue SRT & 13 chapters, and 12-slide 10-min PowerPoint (`NutriAgent_v2.6_10min_Presentation.pptx`)
