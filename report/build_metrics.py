"""
Collect every number the written report and the infographic quote.

Runs offline (GEMINI_API_KEY forced empty) so the figures are reproducible:
  - experiments.run_experiments()   -> B1-B3 baselines vs NutriAgent (N = 45)
  - benchmark.run_agent_benchmark() -> CVR / AVR / MAE / latency KPIs
  - tests/test_agent.py             -> unit test count and pass count
  - data/*.json                     -> catalog and cohort sizes

Output: report/output/metrics.json
"""
import contextlib
import io
import json
import os
import sys
import unittest
from collections import Counter
from datetime import date
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

REPORT_DIR = Path(__file__).resolve().parent
ROOT = REPORT_DIR.parent
OUT_DIR = REPORT_DIR / "output"

# Deterministic grounded engine only: never call Gemini while measuring
os.environ["GEMINI_API_KEY"] = ""
sys.path.insert(0, str(ROOT))


def _quiet(fn):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        return fn()


def run_tests():
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern="test_agent.py")
    total = suite.countTestCases()
    stream = io.StringIO()
    with contextlib.redirect_stdout(io.StringIO()):
        result = unittest.TextTestRunner(stream=stream, verbosity=0).run(suite)
    failed = len(result.failures) + len(result.errors)
    return {"total": total, "passed": total - failed, "failed": failed}


def main():
    import benchmark
    import experiments

    exp = _quiet(experiments.run_experiments)
    bench = _quiet(benchmark.run_agent_benchmark)

    meals = json.loads((ROOT / "data" / "meal_catalog.json").read_text(encoding="utf-8"))
    profiles = json.loads((ROOT / "data" / "sample_health_reports.json").read_text(encoding="utf-8"))
    cats = Counter(m.get("store_category", "") for m in meals)

    tests = run_tests()

    metrics = {
        "generated_on": date.today().isoformat(),
        "experiments": exp,
        "benchmark": bench,
        "tests": tests,
        "data": {
            "meals_total": len(meals),
            "meals_convenience": cats.get("便利商店", 0),
            "meal_categories": len(cats),
            "profiles_total": len(profiles),
        },
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / "metrics.json"
    out.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"metrics -> {out.relative_to(ROOT)}  (tests {tests['passed']}/{tests['total']})")
    return metrics


if __name__ == "__main__":
    main()
