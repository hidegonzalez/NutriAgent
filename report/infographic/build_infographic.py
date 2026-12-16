"""
Fill the A4 infographic template with metrics.json and export PDF + 300 dpi PNG.

Output: report/output/NutriAgent_資訊圖表.{html,pdf,png}
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORT_DIR = HERE.parent
OUT = REPORT_DIR / "output"
sys.path.insert(0, str(REPORT_DIR))
from chrome import html_to_pdf, html_to_png  # noqa: E402

NAME = "NutriAgent_資訊圖表"
A4_CSS_PX = (794, 1123)      # 210 x 297 mm at 96 px/in
PNG_SCALE = 3.125            # -> 2481 x 3509 px, about 300 dpi

METHODS = [
    ("B1_Nearest", "B1 最近距離", False),
    ("B2_StaticCal", "B2 固定 600 kcal", False),
    ("B3_Ablation_NoGate", "B3 拿掉閘門", False),
    ("NutriAgent_v2.6", "NutriAgent", True),
]


def bars(exp):
    top = max(max(exp[k]["cvr_pct"], exp[k]["avr_pct"]) for k, _, _ in METHODS) or 1.0
    scale = 100.0 / (top * 1.08)
    rows = []
    for key, label, me in METHODS:
        e = exp[key]
        cvr_w, avr_w = e["cvr_pct"] * scale, e["avr_pct"] * scale
        value = f"{e['cvr_pct']:.1f}%" if e["cvr_pct"] == e["avr_pct"] else f"{e['cvr_pct']:.1f}／{e['avr_pct']:.1f}%"
        rows.append(
            f'<div class="bar-row{" me" if me else ""}"><div class="nm">{label}</div>'
            f'<div class="track"><div class="fill cvr" style="width:{cvr_w:.1f}%"></div>'
            f'<div class="fill avr" style="width:{avr_w:.1f}%"></div></div>'
            f'<div class="v">{value}</div></div>')
    return "\n".join(rows)


def main():
    m = json.loads((OUT / "metrics.json").read_text(encoding="utf-8"))
    exp = m["experiments"]
    na, b3 = exp["NutriAgent_v2.6"], exp["B3_Ablation_NoGate"]
    base = [exp[k]["cvr_pct"] for k in ("B1_Nearest", "B2_StaticCal", "B3_Ablation_NoGate")]
    values = {
        "bars": bars(exp),
        "mae": f"{na['caloric_mae_kcal']:.2f}",
        "gate_cost": f"{na['caloric_mae_kcal'] - b3['caloric_mae_kcal']:.1f}",
        "latency": f"{na['mean_latency_ms']:.2f}",
        "tests_passed": str(m["tests"]["passed"]),
        "tests_total": str(m["tests"]["total"]),
        "cvr_lo": f"{min(base):.0f}",
        "cvr_hi": f"{max(base):.0f}",
        "n": str(na["n"]),
        "profiles": str(m["data"]["profiles_total"]),
        "meals": str(m["data"]["meals_total"]),
        "generated_on": m["generated_on"],
    }
    html = (HERE / "template.html").read_text(encoding="utf-8")
    for k, v in values.items():
        html = html.replace("{{" + k + "}}", v)
    if "{{" in html:
        sys.exit("unfilled placeholder left in template")
    OUT.mkdir(parents=True, exist_ok=True)
    page = OUT / f"{NAME}.html"
    page.write_text(html, encoding="utf-8")
    html_to_pdf(page, OUT / f"{NAME}.pdf")
    html_to_png(page, OUT / f"{NAME}.png", *A4_CSS_PX, scale=PNG_SCALE)
    print(f"infographic -> {NAME}.pdf / .png")


if __name__ == "__main__":
    main()
