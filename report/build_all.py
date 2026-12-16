"""
Rebuild every report deliverable in order:
  1. metrics.json   (offline re-run of experiments, benchmark and unit tests)
  2. figures        (architecture + flowchart PNG, needs Chrome)
  3. Word report    (NutriAgent_專案解析報告.docx)
  4. infographic    (NutriAgent_資訊圖表.pdf / .png, needs Chrome)

Usage: python report/build_all.py
"""
import sys
from pathlib import Path

REPORT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(REPORT_DIR))
sys.path.insert(0, str(REPORT_DIR / "infographic"))

import build_figures  # noqa: E402
import build_infographic  # noqa: E402
import build_metrics  # noqa: E402
import build_report  # noqa: E402

if __name__ == "__main__":
    build_metrics.main()
    build_figures.main()
    build_report.main()
    build_infographic.main()
