"""
Draw the report figures as SVG (architecture + flowchart) and render them to PNG.

Output: report/output/figures/{architecture,flowchart}.{html,png}
"""
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chrome import html_to_png  # noqa: E402

OUT = Path(__file__).resolve().parent / "output" / "figures"

FONT = '"PingFang TC","Noto Sans TC","Microsoft JhengHei","Heiti TC",sans-serif'
CSS = f"""
html,body{{margin:0;background:#fff}}
svg{{display:block;font-family:{FONT}}}
.box{{fill:#fff;stroke:#111;stroke-width:2.2}}
.gate{{fill:#fdecea;stroke:#c62828;stroke-width:3.2}}
.ext{{fill:#f4f4f4;stroke:#777;stroke-width:2;stroke-dasharray:9 6}}
.pill{{fill:#111}}
.t{{font-size:25px;font-weight:700;fill:#111}}
.b{{font-size:20px;fill:#333}}
.c{{font-size:20px;fill:#fff;font-weight:700}}
.tag{{font-size:15px;fill:#fff;font-weight:700}}
.lab{{font-size:18px;fill:#555}}
.labr{{font-size:18px;fill:#c62828;font-weight:700}}
.ln{{stroke:#111;stroke-width:2.4;fill:none}}
.lnr{{stroke:#c62828;stroke-width:2.4;fill:none}}
.dash{{stroke:#666;stroke-width:2;fill:none;stroke-dasharray:7 6}}
"""
DEFS = """<defs>
<marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" fill="#111"/></marker>
<marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" fill="#c62828"/></marker>
<marker id="ag" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" fill="#666"/></marker>
</defs>"""


def box(x, y, w, h, title, lines=(), kind="box", num=None, gemini=False, center=False):
    s = [f'<rect class="{kind}" x="{x}" y="{y}" width="{w}" height="{h}" rx="12"/>']
    tx = x + 22
    ty = y + 42 if lines else y + h / 2 + 9
    if center and lines:
        ty = y + 38
    if num is not None:
        s.append(f'<circle class="pill" cx="{x + 30}" cy="{ty - 8}" r="17"/>'
                 f'<text class="c" x="{x + 30}" y="{ty - 1}" text-anchor="middle">{num}</text>')
        tx = x + 58
    anchor = ""
    if center:
        tx, anchor = x + w / 2, ' text-anchor="middle"'
    s.append(f'<text class="t" x="{tx}" y="{ty}"{anchor}>{escape(title)}</text>')
    if gemini:
        s.append(f'<rect x="{x + w - 92}" y="{y + 16}" width="78" height="26" rx="13" fill="#555"/>'
                 f'<text class="tag" x="{x + w - 53}" y="{y + 34}" text-anchor="middle">Gemini</text>')
    for i, line in enumerate(lines):
        lx = x + w / 2 if center else x + 22
        ly = y + (70 if center else 78) + i * 29
        s.append(f'<text class="b" x="{lx}" y="{ly}"{anchor}>{escape(line)}</text>')
    return "".join(s)


def arrow(points, cls="ln", marker="a"):
    d = "M" + " L".join(f"{px},{py}" for px, py in points)
    return f'<path class="{cls}" d="{d}" marker-end="url(#{marker})"/>'


def label(x, y, text, cls="lab", anchor="start"):
    return f'<text class="{cls}" x="{x}" y="{y}" text-anchor="{anchor}">{escape(text)}</text>'


def diamond(cx, cy, w, h, text):
    pts = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
    return (f'<polygon class="box" points="{pts}"/>'
            f'<text class="t" x="{cx}" y="{cy + 9}" text-anchor="middle" style="font-size:22px">{escape(text)}</text>')


def architecture():
    W, H = 1700, 850
    p = []
    p.append(box(40, 40, 380, 130, "使用情境", ["外食族在店門口或下班前，", "用手機網頁決定這一餐"], num="①"))
    p.append(box(480, 40, 440, 130, "輸入與意圖解析", ["對話、GPS、健檢報告與運動截圖", "截圖由 Gemini Vision 讀出數值"], num="②", gemini=True))
    p.append(arrow([(420, 105), (476, 105)]))
    # legend
    lx, ly = 990, 46
    p.append(f'<rect class="box" x="{lx}" y="{ly}" width="34" height="22" rx="5"/>' + label(lx + 46, ly + 18, "一般程式計算"))
    p.append(f'<rect class="gate" x="{lx}" y="{ly + 38}" width="34" height="22" rx="5"/>' + label(lx + 46, ly + 56, "確定性規則，不經過語言模型"))
    p.append(f'<rect x="{lx - 6}" y="{ly + 76}" width="46" height="22" rx="11" fill="#555"/>' + label(lx + 46, ly + 94, "會呼叫 Gemini"))
    p.append(f'<rect class="ext" x="{lx + 300}" y="{ly}" width="34" height="22" rx="5"/>' + label(lx + 346, ly + 18, "外部資料來源"))
    p.append(box(40, 220, 1560, 92, "代理協調器（NutriAgent）", [], num="③"))
    p.append(label(470, 274, "依序呼叫 ④–⑦，保存對話紀錄、排除條件（例如「不要超商」）與口味權重"))
    p.append(arrow([(700, 170), (700, 216)]))
    y3 = 370
    p.append(box(40, y3, 340, 200, "資料取得", ["穿戴：API→推送→截圖→手動", "合理性檢查（行車震動）", "店家：Google Places／OSM", "營養：餐點資料庫"], num="④"))
    p.append(box(420, y3, 340, 200, "熱量預算", ["BMR＋0.65×活動熱量", "依早、午、晚餐分配比例", "單餐上限 900 kcal"], num="⑤"))
    p.append(box(800, y3, 370, 200, "臨床硬閘門", ["5 類病況規則", "TFDA 11 類過敏原與別名", "違反任一條就刪除", "門檻是常數，不放寬"], kind="gate", num="⑥"))
    p.append(box(1210, y3, 390, 200, "排序與推薦", ["偏好、營養適配、距離加權", "語意分數只加在安全池內", "Top-3，超商最多一家"], num="⑦", gemini=True))
    for x in (210, 590, 985, 1405):
        p.append(arrow([(x, 312), (x, y3 - 4)], cls="dash", marker="ag"))
    p.append(arrow([(380, y3 + 100), (416, y3 + 100)]))
    p.append(arrow([(760, y3 + 100), (796, y3 + 100)]))
    p.append(arrow([(1170, y3 + 100), (1206, y3 + 100)]))
    p.append(label(1188, y3 + 88, "S", "labr", "middle"))
    y4 = 640
    p.append(box(40, y4, 720, 186, "外部資料來源", ["Google Fit、Fitbit、Strava、Oura；Apple 健康、Health Connect", "Gemini Vision（健檢報告、運動截圖）", "Google Places API (New)、OpenStreetMap", "data/meal_catalog.json、sample_health_reports.json"], kind="ext"))
    p.append(arrow([(210, y4), (210, y3 + 204)], cls="dash", marker="ag"))
    p.append(box(800, y4, 370, 170, "安全池為空", ["回傳 no_compliant_meal", "附上點餐調整建議", "不會為了湊滿三道而放寬"], kind="gate"))
    p.append(arrow([(985, y3 + 200), (985, y4 - 4)], cls="lnr", marker="ar"))
    p.append(label(997, y3 + 232, "S 為空", "labr"))
    p.append(box(1210, y4, 390, 170, "輸出與互動", ["Top-3 與推薦理由（數字取自資料庫）", "對話回覆、Google 地圖導航", "回饋：接受／太油／略過"], num="⑧", gemini=True))
    p.append(arrow([(1405, y3 + 200), (1405, y4 - 4)]))
    p.append(arrow([(1170, y4 + 85), (1206, y4 + 85)], cls="lnr", marker="ar"))
    p.append(arrow([(1600, y4 + 85), (1632, y4 + 85), (1632, 266), (1604, 266)], cls="dash", marker="ag"))
    p.append(f'<text class="lab" transform="translate(1660,{(y4 + 85 + 266) / 2}) rotate(90)" text-anchor="middle">回饋更新口味權重</text>')
    return W, H, p


def flowchart():
    W, H = 1040, 1520
    cx, bx, bw = 380, 160, 440
    p = []

    def step(y, title, line, kind="box"):
        return box(bx, y, bw, 84, title, [line], kind=kind, center=True)

    p.append(f'<rect class="pill" x="{bx + 70}" y="30" width="{bw - 140}" height="56" rx="28"/>'
             f'<text class="c" x="{cx}" y="66" text-anchor="middle" style="font-size:23px">收到使用者訊息 q</text>')
    p.append(arrow([(cx, 86), (cx, 126)]))
    p.append(step(130, "01 解析訊息", "否定詞轉成排除類別；回饋詞更新權重"))
    p.append(arrow([(cx, 214), (cx, 246)]))
    p.append(step(250, "02 取得活動資料", "API → 推送 → 截圖 → 手動 → 估計"))
    p.append(arrow([(cx, 334), (cx, 360)]))
    p.append(diamond(cx, 420, 400, 116, "步數 >10,000 且心率 ≤70？"))
    p.append(box(660, 372, 340, 96, "判定為行車震動", ["步數改為 2,500，標記低信度"], center=True))
    p.append(arrow([(580, 420), (656, 420)]))
    p.append(label(612, 408, "是", anchor="middle"))
    p.append(arrow([(830, 468), (830, 500), (cx + 4, 500)]))
    p.append(arrow([(cx, 478), (cx, 526)]))
    p.append(label(cx - 12, 496, "否", anchor="end"))
    p.append(step(530, "03 當餐預算 B", "BMR＋0.65×活動熱量，上限 900 kcal"))
    p.append(arrow([(cx, 614), (cx, 646)]))
    p.append(step(650, "04 空間檢索候選 C", "Google Places；失敗改用 OSM"))
    p.append(arrow([(cx, 734), (cx, 766)]))
    p.append(step(770, "05 臨床硬閘門", "S ← 通過所有規則的餐點", kind="gate"))
    p.append(arrow([(cx, 854), (cx, 878)]))
    p.append(diamond(cx, 936, 340, 112, "安全池 S 為空？"))
    p.append(box(660, 884, 340, 104, "回傳 no_compliant_meal", ["附點餐建議，門檻不放寬"], kind="gate", center=True))
    p.append(arrow([(550, 936), (656, 936)], cls="lnr", marker="ar"))
    p.append(label(603, 924, "是", "labr", "middle"))
    p.append(arrow([(cx, 992), (cx, 1030)]))
    p.append(label(cx + 14, 1016, "否"))
    p.append(step(1034, "06 排除指定類別後計分", "偏好 0.50、適配 0.35、距離 0.15"))
    p.append(arrow([(cx, 1118), (cx, 1150)]))
    p.append(step(1154, "07 多樣性 Top-3", "超商最多一家，使用者指定時解除"))
    p.append(arrow([(cx, 1238), (cx, 1270)]))
    p.append(step(1274, "08 推薦理由", "數字取自資料庫，比對熱量與鈉"))
    p.append(arrow([(cx, 1358), (cx, 1390)]))
    p.append(step(1394, "09 輸出與對話", "Top-3、推薦理由、Google 地圖導航"))
    p.append(arrow([(830, 988), (830, 1436), (604, 1436)], cls="lnr", marker="ar"))
    p.append(arrow([(bx, 1436), (70, 1436), (70, 172), (bx - 4, 172)], cls="dash", marker="ag"))
    p.append(f'<text class="lab" transform="translate(50,804) rotate(-90)" text-anchor="middle">下一輪：使用者回饋（接受／太油／略過）</text>')
    return W, H, p


def render(name, spec, scale=2.0):
    W, H, parts = spec()
    html = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'{DEFS}{"".join(parts)}</svg></body></html>')
    OUT.mkdir(parents=True, exist_ok=True)
    h = OUT / f"{name}.html"
    h.write_text(html, encoding="utf-8")
    png = html_to_png(h, OUT / f"{name}.png", W, H, scale)
    print(f"figure -> {png.name}")
    return png


def main():
    render("architecture", architecture)
    render("flowchart", flowchart)


if __name__ == "__main__":
    main()
