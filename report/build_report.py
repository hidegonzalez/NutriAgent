"""
Build the written project analysis report (Word) from metrics.json and the figures.

Structure follows the course Final Handover list:
Problem -> Requirements -> Architecture -> Components -> Data -> AI/Analytics ->
Domain Knowledge -> Algorithm -> Implementation -> How to Run -> Results.

Output: report/output/NutriAgent_專案解析報告.docx
"""
import json
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

REPORT_DIR = Path(__file__).resolve().parent
OUT = REPORT_DIR / "output"
FIG = OUT / "figures"
DOCX_NAME = "NutriAgent_專案解析報告.docx"

FONT = "Microsoft JhengHei"
MONO = "Consolas"
RED = RGBColor(0xC6, 0x28, 0x28)

SITE = "https://nutriagent-us.onrender.com"
REPO = "https://github.com/hidegonzalez/NutriAgent"
VIDEO = "https://youtu.be/sO7iu-Y2WZA"


# ---------------------------------------------------------------- helpers
def _set_run_font(run, name=FONT, size=None, bold=None, color=None):
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), name)
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color is not None:
        run.font.color.rgb = color


def _style_font(style, name=FONT, size=None, bold=None, color=RGBColor(0, 0, 0)):
    style.font.name = name
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), name)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rfonts.get(qn(attr)) is not None:
            del rfonts.attrib[qn(attr)]
    if size:
        style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if color is not None:
        style.font.color.rgb = color


_INLINE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`)")


def add_inline(par, text, size=None, color=None):
    for part in _INLINE.split(text):
        if not part:
            continue
        if part.startswith("**"):
            _set_run_font(par.add_run(part[2:-2]), size=size, bold=True, color=color)
        elif part.startswith("`"):
            _set_run_font(par.add_run(part[1:-1]), name=MONO, size=(size or 11) - 1, color=color)
        else:
            _set_run_font(par.add_run(part), size=size, color=color)
    return par


def _shade(cell, hex_fill):
    tcpr = cell._element.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcpr.append(shd)


def _field(par, instr):
    run = par.add_run()
    for tag, extra in (("begin", None), ("instr", instr), ("separate", None), ("end", None)):
        if tag == "instr":
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = extra
        else:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tag)
        run._r.append(el)


class Report:
    def __init__(self):
        self.doc = Document()
        self.tables = 0
        self.figures = 0
        self._setup()

    def _setup(self):
        d = self.doc
        for s in d.sections:
            s.page_height, s.page_width = Cm(29.7), Cm(21.0)
            s.top_margin = s.bottom_margin = Cm(2.4)
            s.left_margin = s.right_margin = Cm(2.4)
        normal = d.styles["Normal"]
        _style_font(normal, size=11)
        normal.paragraph_format.space_after = Pt(6)
        normal.paragraph_format.line_spacing = 1.35
        for name, size in (("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 11.5), ("Title", 22)):
            st = d.styles[name]
            _style_font(st, size=size, bold=True)
            st.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 10)
            st.paragraph_format.space_after = Pt(6)
            st.paragraph_format.keep_with_next = True
        for name in ("List Bullet", "List Number", "Caption"):
            _style_font(d.styles[name], size=11 if name != "Caption" else 10)
        # ask Word to refresh the TOC field when the file is opened
        settings = d.settings.element
        upd = OxmlElement("w:updateFields")
        upd.set(qn("w:val"), "true")
        settings.append(upd)
        # page number footer
        fp = d.sections[0].footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _field(fp, "PAGE")

    # blocks
    def h(self, text, level=1):
        return self.doc.add_heading(text, level=level)

    def p(self, text, align=None, size=None, color=None, after=None):
        par = self.doc.add_paragraph()
        add_inline(par, text, size=size, color=color)
        if align == "center":
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if after is not None:
            par.paragraph_format.space_after = Pt(after)
        return par

    def bullets(self, items, numbered=False):
        style = "List Number" if numbered else "List Bullet"
        for it in items:
            add_inline(self.doc.add_paragraph(style=style), it)

    def caption(self, text):
        par = self.doc.add_paragraph(style="Caption")
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _set_run_font(par.add_run(text), size=10, bold=True, color=RGBColor(0x33, 0x33, 0x33))
        return par

    def table(self, title, headers, rows, widths=None, size=9.5, red_col=None):
        self.tables += 1
        cap = self.caption(f"表 {self.tables}：{title}")
        cap.paragraph_format.keep_with_next = True
        t = self.doc.add_table(rows=1, cols=len(headers))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, htext in enumerate(headers):
            c = t.rows[0].cells[i]
            c.text = ""
            add_inline(c.paragraphs[0], f"**{htext}**", size=size)
            _shade(c, "E8E8E8")
        for row in rows:
            cells = t.add_row().cells
            for i, val in enumerate(row):
                cells[i].text = ""
                par = cells[i].paragraphs[0]
                par.paragraph_format.space_after = Pt(0)
                par.paragraph_format.line_spacing = 1.15
                add_inline(par, str(val), size=size, color=RED if red_col is not None and i == red_col else None)
        if widths:
            for row in t.rows:
                for i, w in enumerate(widths):
                    row.cells[i].width = Cm(w)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)
        return t

    def figure(self, path, title, width_cm=16.0):
        self.figures += 1
        par = self.doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.keep_with_next = True
        par.add_run().add_picture(str(path), width=Cm(width_cm))
        self.caption(f"圖 {self.figures}：{title}")

    def code(self, lines):
        t = self.doc.add_table(rows=1, cols=1)
        t.style = "Table Grid"
        c = t.rows[0].cells[0]
        _shade(c, "F5F5F5")
        c.text = ""
        for i, line in enumerate(lines):
            par = c.paragraphs[0] if i == 0 else c.add_paragraph()
            par.paragraph_format.space_after = Pt(0)
            par.paragraph_format.line_spacing = 1.1
            _set_run_font(par.add_run(line), name=MONO, size=9.5)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def algorithm(self, title, rows):
        """rows: (code, comment) — line numbers are added here."""
        self.caption(title).paragraph_format.keep_with_next = True
        t = self.doc.add_table(rows=0, cols=3)
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for n, (code, note) in enumerate(rows, 1):
            cells = t.add_row().cells
            for i, (txt, font, sz) in enumerate(((f"{n:02d}", MONO, 9), (code, MONO, 9.5), (note, FONT, 9))):
                cells[i].text = ""
                par = cells[i].paragraphs[0]
                par.paragraph_format.space_after = Pt(0)
                par.paragraph_format.line_spacing = 1.05
                _set_run_font(par.add_run(txt), name=font, size=sz,
                              color=RGBColor(0x66, 0x66, 0x66) if i != 1 else None)
        for row in t.rows:
            for i, w in enumerate((1.0, 9.6, 5.6)):
                row.cells[i].width = Cm(w)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def save(self, path):
        self.doc.save(str(path))


# ---------------------------------------------------------------- content
def pct(v):
    return f"{v:.2f}%"


def ms(v):
    return "<0.01 ms" if v < 0.01 else f"{v:.2f} ms"


def build(m):
    E = m["experiments"]
    b1, b2, b3, na = E["B1_Nearest"], E["B2_StaticCal"], E["B3_Ablation_NoGate"], E["NutriAgent_v2.6"]
    base_cvr = [b1["cvr_pct"], b2["cvr_pct"], b3["cvr_pct"]]
    cvr_lo, cvr_hi = min(base_cvr), max(base_cvr)
    gate_cost = na["caloric_mae_kcal"] - b3["caloric_mae_kcal"]
    T = m["tests"]
    D = m["data"]
    B = m["benchmark"]
    savory_drop = B["drl_adaptation_sensitivity"]

    r = Report()

    # ---- cover
    for _ in range(5):
        r.p("")
    r.p("物聯網應用與資料分析　期末專題", align="center", size=13, color=RGBColor(0x55, 0x55, 0x55))
    t = r.doc.add_paragraph(style="Title")
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _set_run_font(t.add_run("NutriAgent"), size=30, bold=True)
    r.p("結合穿戴式 IoT、健檢 OCR 與臨床規則閘門的外食決策代理人", align="center", size=15)
    r.p("專案解析報告（Final Project Handover）", align="center", size=13, color=RGBColor(0x55, 0x55, 0x55))
    for _ in range(3):
        r.p("")
    r.p("第 10 組　李偉聖、陳建均", align="center", size=12.5)
    r.p("")
    r.p(f"線上系統：{SITE}", align="center", size=10.5, after=2)
    r.p(f"程式碼：{REPO}", align="center", size=10.5, after=2)
    r.p(f"展示影片：{VIDEO}", align="center", size=10.5, after=2)
    r.p(f"系統版本 v2.7　｜　數據產生日期 {m['generated_on']}", align="center", size=10, color=RGBColor(0x77, 0x77, 0x77))
    r.page_break()

    # ---- TOC
    r.p("**目錄**", size=15)
    _field(r.doc.add_paragraph(), 'TOC \\o "1-2" \\h \\z \\u')
    r.p("（開啟檔案時若詢問是否更新欄位，請選「是」；或在目錄上按右鍵選「更新功能變數」。）", size=9,
        color=RGBColor(0x77, 0x77, 0x77))
    r.page_break()

    # ---- abstract
    r.h("摘要", 1)
    r.p("外食族每一餐都要同時判斷兩件事：附近買得到什麼，以及健檢報告上的紅字不准吃什麼。2025 年一份 1,000 名上班族的調查中，"
        "逾 4 成天天外食 [18]。現有工具各缺一塊：飲食記錄 App 只能吃完再記帳；通用 LLM 估算超商便當時常低估鈉含量，"
        "同一題重問的變異係數達 20–70% [5]；健康感知推薦研究則把健康當成可以和口味權衡的軟目標 [1][2]。")
    r.p("本專題提出 NutriAgent，一個在店門口幾秒內推薦三道安全餐點的領域 AI 代理人。系統先用穿戴裝置的活動量算出當餐熱量預算，"
        "以 GPS 找出附近真實存在的店家，再讓候選餐點通過確定性的臨床硬閘門：5 類病況規則與 TFDA 11 類過敏原，違反任一條就刪除，"
        "候選全被刪光也不放寬門檻。Gemini 只負責三件事：讀健檢報告與運動截圖、在安全名單內加語意分數、寫對話回覆。")
    r.p(f"我們以 {D['profiles_total']} 組合成受試者 × 3 種活動情境，共 {na['n']} 筆推薦，和三種沒有閘門的基準線比較。"
        f"基準線的臨床違規率為 {cvr_lo:.2f}%–{cvr_hi:.2f}%，NutriAgent 為 {na['cvr_pct']:.2f}%；加上閘門後，"
        f"熱量誤差從 {b3['caloric_mae_kcal']:.2f} 升到 {na['caloric_mae_kcal']:.2f} kcal。NutriAgent 的 0% 是設計上的必然結果，"
        "因為評分和過濾用的是同一套規則；實驗真正量到的是「沒有閘門會出多少事」。"
        f"系統已部署在 Render，{T['total']} 項單元測試全數通過。")

    # ---- 1 problem
    r.h("1. 問題（Problem）", 1)
    r.h("1.1 外食族每一餐都在做兩個判斷", 2)
    r.p("外食族在店門口要很快決定這一餐：附近有什麼可以買，以及自己的健檢數值不允許吃什麼。這個問題的規模可以從三個數字看出來：")
    r.table("問題規模的公開證據", ["指標", "數值", "來源"], [
        ["上班族天天外食的比例（22–65 歲，N＝1,000）", "逾 4 成", "台灣營養基金會等，2025 [18]"],
        ["20 歲以上國人符合代謝症候群", "約每 10 人有 3 人", "國民健康署，國民營養健康調查 [17]"],
        ["全球高血壓人口", "14 億；控制良好的只略高於五分之一", "WHO, Global Report on Hypertension 2025 [15]"],
    ], widths=[6.8, 4.4, 5.0])
    r.p("有慢性病風險的人並不是不知道要少鹽少油，而是點餐當下沒有工具能同時考慮「今天動了多少」「健檢哪幾項超標」「附近真的買得到哪幾道」。")

    r.h("1.2 現有做法放到店門口，各缺一塊", 2)
    r.table("現有做法在店門口情境的缺口", ["類型", "代表", "缺什麼"], [
        ["飲食記錄 App", "MyFitnessPal、FatSecret", "吃完才記帳，點餐當下給不出建議，也不讀健檢指標"],
        ["通用 LLM", "ChatGPT、Gemini", "營養數字不穩：超商便當的鈉普遍被低估，同題重問的變異係數 20–70% [5]"],
        ["健康感知推薦", "MOPI-HFRS [1]、MORL-A2C [2]", "沒有即時活動量，也沒有真實店家"],
        ["外送與地圖平台", "外送 App、地圖搜尋", "排序看商業指標，不考慮使用者的病況與過敏"],
    ], widths=[3.2, 4.4, 8.6])
    r.p("**研究缺口**：這四類做法都沒有同時考慮即時活動量、健檢硬限制與附近買得到的餐點，也沒有保證每一筆推薦都安全。")

    r.h("1.3 相關研究", 2)
    r.p("相關研究分成 AI 技術與領域知識兩半：前兩列偏 AI 方法，第三列與第 8 章的臨床指引屬於領域知識。")
    r.table("相關研究整理", ["研究類別", "代表文獻", "已有的成果", "尚未處理的問題"], [
        ["健康感知食物推薦", "MOPI-HFRS [1]、MORL-A2C [2]、KERL [3]", "用多目標最佳化或知識圖譜排序，再由 LLM 產生解釋",
         "健康是可以和口味權衡的軟目標；多為離線食譜推薦，沒有即時活動量與真實店家"],
        ["LLM 營養估計與安全決策", "NutriBench [4]、Hsuan et al. [5]、Bhatambarekar [9]；Yang 與 Rahmani [7]、Yan et al. [8]",
         "評測發現 LLM 常算錯熱量與鈉；安全決策研究主張把確定性的安全機制和模型評分分開",
         "在我們查到的文獻中，這個分離原則還沒用在即時外食推薦"],
        ["穿戴裝置與行動健康個人化", "Germini et al. [10]、Shcherbina et al. [11]；Lei et al. [24]、PEARL [6]、Švihrová et al. [25]",
         "手腕式裝置的熱量估計誤差大；contextual bandit 已用於行動健康介入的個人化", "手環的活動熱量要先校正，才能拿來算飲食預算"],
    ], widths=[3.0, 4.4, 4.6, 4.2], size=9)
    r.p("本專題的做法：把安全決策研究「安全規則與模型評分分開」的原則用在外食推薦上，再用校正過的穿戴資料決定每一餐的熱量預算。")

    # ---- 2 requirements
    r.h("2. 需求（Requirements）", 1)
    r.h("2.1 功能需求：一份推薦要同時滿足四個條件", 2)
    r.bullets([
        "**安全**：每一筆推薦都符合使用者的臨床指標與過敏原限制，沒有例外。",
        "**營養適配**：熱量和蛋白質接近依今天活動量算出的當餐預算。",
        "**個人化**：符合使用者口味，並且會隨「太油」「略過」這類回饋調整。",
        "**即時**：人站在店門口的幾秒內完成，並附上能直接導航的店家。",
    ], numbered=True)
    r.p("四個條件衝突時，安全優先：先把不安全的餐點刪掉，其餘三項只在剩下的候選裡比較。")
    r.h("2.2 非功能需求", 2)
    r.bullets([
        "**沒有金鑰也能跑**：沒有設定 Gemini 金鑰時，測試、實驗與網站改用內建的規則排序，結果可以重現。",
        "**金鑰不外洩**：金鑰只放在伺服器端的 `.env`，網頁原始碼與 Git 紀錄都不能出現，由 `scripts/deploy_check.py` 檢查。",
        "**數字有來源**：推薦理由裡的熱量、鈉等數字只能來自餐點資料庫，產生後再比對一次。",
        "**輸入門檻低**：一般使用者不需要申請 OAuth，拍健檢報告或運動截圖、手動輸入步數都可以。",
        "**手機優先**：介面以手機直式為主，設定欄收在側邊抽屜。",
    ])

    # ---- 3 architecture
    r.h("3. 系統架構（Architecture）", 1)
    r.p("整體設計只有一句話：**規則先過濾，語言模型只在安全名單裡排序**。圖 1 依課程建議的八個模組編號，紅框是確定性規則，"
        "標有 Gemini 的模組會呼叫語言模型。")
    r.figure(FIG / "architecture.png", "NutriAgent 系統架構（①–⑧）", 16.2)
    mods = [
        "**① 使用情境**：使用者是有健檢紅字或食物過敏的外食族，在店門口或下班前用手機打開網頁，直接問「午餐吃什麼」。",
        "**② 輸入與意圖解析**：輸入包含對話文字、瀏覽器 GPS、健檢數值（手填或拍健檢報告）與運動資料（手錶 API、截圖或手動步數）。"
        "意圖解析是規則式的：「不要超商」轉成排除類別，「太油了」「還有別的嗎」「就吃這個」轉成回饋，「為什麼不能吃」轉成解釋閘門的請求。"
        "截圖由 Gemini Vision 讀出數值，讀出的值要落在生理範圍內才採用。",
        "**③ 代理協調器**：`NutriAgent` 類別（`src/agent.py`）。`chat()` 處理每一輪對話，`run_recommendation()` 依序呼叫 ④–⑦，"
        "並在 session 裡保存對話紀錄、排除條件與口味權重，所以「不要超商」到下一輪仍然有效。",
        "**④ 資料取得**：活動資料依序嘗試 OAuth API（Google Fit、Fitbit、Strava、Oura）、裝置推送（Apple 健康、Health Connect）、"
        "截圖 OCR 或手動輸入，最後才用靜態估計；拿到之後先做合理性檢查。店家來自 Google Places API (New)，失敗時改用 OpenStreetMap；"
        "餐點營養來自 `data/meal_catalog.json`。",
        "**⑤ 熱量預算**：以 Mifflin-St Jeor 公式算基礎代謝，加上打 65 折的活動熱量，再依早、午、晚餐比例分配，單餐上限 900 kcal。",
        "**⑥ 臨床硬閘門**：`ClinicalRulesEngine`（`src/clinical_rules.py`）。在任何語言模型之前執行，違反任一條就刪除，門檻是程式常數。"
        "候選全被刪光時回傳 `no_compliant_meal` 與點餐調整建議。",
        "**⑦ 排序與推薦**：`GeminiRecommender`（`src/recommender.py`）在安全池裡計分，選出 Top-3，超商最多一家。"
        "Gemini 拿到的名單已經過閘門，沒辦法把被刪掉的餐點加回來。",
        "**⑧ 輸出與互動**：Top-3 附推薦理由、熱量、蛋白質、鈉、距離與 Google 地圖單店連結，Gemini 再把結果寫成對話回覆。"
        "使用者的回饋（接受、太油、略過）會更新口味權重，影響下一輪排序。",
    ]
    for t_ in mods:
        r.p(t_)

    # ---- 4 components
    r.h("4. 元件（Components）", 1)
    r.p("程式依職責拆成五個模組，網頁與 API 集中在 `app.py`。表 4 列出每個元件對應的檔案與主要函式，方便接手的人直接找到程式碼。")
    r.table("元件與程式碼對照", ["元件", "檔案", "主要類別與函式", "負責什麼"], [
        ["網頁與 API", "app.py", "`/api/chat`、`/api/health/ocr`、`/api/wearable/screenshot`、`/api/wearable/manual`、`/api/wearable/push`、`/healthz`",
         "對話介面、導覽模式、OCR 與穿戴資料端點、健康檢查"],
        ["代理協調器", "src/agent.py", "`NutriAgent.chat()`、`run_recommendation()`、`handle_user_feedback()`、`verify_explanation_consistency()`",
         "多輪對話、依序呼叫各模組、推薦理由的數值比對"],
        ["臨床規則", "src/clinical_rules.py", "`ClinicalRulesEngine.evaluate_meal_safety()`、`filter_safe_candidates()`、`generate_order_tips()`",
         "5 類病況規則、11 類過敏原與別名、空池時的點餐建議"],
        ["穿戴 IoT", "src/iot_pipeline.py", "`IoTPipeline.auto_resolve_telemetry()`、`plausibility_check()`、`calculate_bmr()`、`calculate_dynamic_budget()`",
         "多來源活動資料、合理性檢查、熱量預算"],
        ["空間檢索", "src/spatial_lbs.py", "`SpatialLBSEngine.retrieve_nearby_meals()`、`haversine_distance()`、`build_maps_links()`",
         "Google Places／OSM 店家、距離與交通時間、地圖連結"],
        ["推薦與 Gemini", "src/recommender.py", "`GeminiRecommender.parse_conversation_intent()`、`rank_meals()`、`select_diverse_top_k()`、`update_online()`、`extract_health_report_from_image()`",
         "意圖解析、排序、多樣性、偏好更新、Gemini 呼叫與 OCR"],
        ["評測", "benchmark.py、experiments.py、tests/test_agent.py", "`run_agent_benchmark()`、`run_experiments()`",
         f"KPI 評測、基準線比較、{T['total']} 項單元測試"],
        ["部署", "render.yaml、Procfile、scripts/deploy_check.py", "4 階段上線前檢查", "Render 部署設定與金鑰外洩掃描"],
    ], widths=[2.3, 3.2, 6.3, 4.4], size=8.5)

    # ---- 5 data flow
    r.h("5. 資料流（Data Flow）", 1)
    r.p("圖 2 是一次推薦的完整流程。重點在第 05 步之後的判斷：安全池是空的就直接回傳，不會回頭調鬆門檻。")
    r.figure(FIG / "flowchart.png", "一次推薦的處理流程", 11.5)
    r.p("流程裡有三個例外處理：")
    r.bullets([
        "**行車震動**：步數超過 10,000 但平均心率 ≤70 bpm，判定為坐車時手環誤記，步數下修為 2,500、活動熱量最多 140 kcal，並標記低信度。",
        "**安全池為空**：回傳 `no_compliant_meal`，附上醬汁減半、不喝湯、去皮減油這類點餐建議，不會為了湊滿三道而放寬。",
        "**店家查詢失敗**：沒有 Google Maps 金鑰或額度用完時，改用 OpenStreetMap 與地區搜尋；同一區域 30 分鐘內不重查。",
    ])

    # ---- 6 data
    r.h("6. 資料（Data）", 1)
    r.h("6.1 餐點資料庫", 2)
    r.p(f"`data/meal_catalog.json` 收錄台大公館周邊 {D['meals_total']} 道餐點，其中 {D['meals_convenience']} 道來自超商，"
        f"店家類別共 {D['meal_categories']} 種（便當、健康餐盒、鍋物、越式、丼飯等）。每道餐點的欄位包含：熱量、蛋白質、脂肪、飽和脂肪、"
        "碳水化合物、膳食纖維、鈉、添加糖、升糖指數、普林等級、烹調方式、是否油炸、價格、口味標籤與過敏原。閘門與排序都只讀這些欄位。")
    r.h("6.2 合成受試者", 2)
    r.p("`data/sample_health_reports.json` 有 5 組合成受試者，各對應一種常見族群。所有數值都是虛構的，不含真實個資。")
    r.table("合成受試者", ["族群", "關鍵數值", "宣告過敏原", "觸發的規則"], [
        ["高血壓＋高血脂", "血壓 145/94、LDL 142", "海鮮", "低鈉、非油炸、低飽和脂肪"],
        ["糖尿病前期", "空腹血糖 115", "乳製品", "低 GI、低添加糖"],
        ["高尿酸／痛風", "尿酸 8.4", "花生", "低普林"],
        ["運動員", "各項正常，活動量大", "無", "無（只看熱量與蛋白質）"],
        ["健康、久坐", "各項正常，步數極少", "麩質", "無（只看熱量）"],
    ], widths=[3.4, 4.6, 2.6, 5.6])
    r.h("6.3 即時資料", 2)
    r.bullets([
        "**穿戴資料**：四家雲端 API、兩種裝置推送、截圖 OCR 與手動輸入，統一轉成步數、活動熱量與心率。",
        "**健檢報告 OCR**：照片先在前端壓到最長邊 1,400 px，再交給 Gemini Vision 讀 11 個欄位；讀出的值必須落在生理範圍內，"
        "例如收縮壓 70–240、尿酸 1–20、eGFR 5–160，超出範圍直接丟棄。",
        "**運動截圖 OCR**：支援小米運動健康、Google Fit、Apple 健康。Google Fit 首頁的熱量包含基礎代謝，超過 1,200 kcal 時改用「步數 × 0.045」估活動熱量，避免重複計算。",
        "**即時店家**：Google Places API (New) 平行送出 4 組分類搜尋（健康餐盒、涮涮鍋、越南河粉、波奇碗），店名黑名單擋掉肉包店、豆漿店、炸雞、手搖飲、速食店等誤配。",
    ])
    r.p("**一個要先講清楚的假設**：線上找到的店家，營養數值來自資料庫裡同類別的模板，不是那家店的實際菜單。例如竹北一家涮涮鍋，"
        "會掛上兩道鍋物模板的數值，再交給閘門判斷。我們認為這是目前資料面最主要的誤差來源。")

    # ---- 7 AI / analytics
    r.h("7. AI 與分析方法（AI / Analytics）", 1)
    r.h("7.1 Gemini 只用在三個地方", 2)
    r.bullets([
        "**讀圖**：健檢報告與運動截圖的 OCR。結果要先通過數值範圍檢查。",
        "**語意加分**：在安全池內給每道餐點 0–1 的語意分數，和規則式的偏好分數各占一半。",
        "**寫回覆**：把 Top-3 與推薦理由寫成對話。理由裡的數字是程式先填好的，不由模型產生。",
    ])
    r.p("預設模型是 `gemini-3.5-flash-lite`，呼叫失敗時依序改用 5 個備援模型；完全沒有金鑰時，系統用內建的規則排序與模板回覆，功能不中斷。")
    r.h("7.2 熱量預算", 2)
    r.code([
        "BMR  = 10·W + 6.25·H − 5·A + s        （Mifflin-St Jeor；男性 s = +5，女性 s = −161）",
        "TDEE = BMR + 0.65 · E_active          （E_active：穿戴裝置回報的當日活動熱量）",
        "B    = min(TDEE · r, 900 kcal)        （r：早餐 0.25、午餐 0.40、晚餐 0.35）",
    ])
    r.p("消費級手環的熱量估計誤差常超過 30% [10][11]，一比一補回去容易吃過量，所以活動熱量打 65 折。0.65 是保守的預設值，還沒有依個人校正。")
    r.h("7.3 排序分數", 2)
    r.code(["Score(m) = 0.50 · Q + 0.35 · Fit − 0.15 · min(1, d / 1.5)"])
    r.bullets([
        "**Q（偏好）**：口味權重 w＝〔清淡、重口味、高蛋白〕乘上餐點特徵。有 Gemini 時再和語意分數各占一半。",
        "**Fit（營養適配）**：1 −（0.6 × 熱量誤差 ＋ 0.4 × 蛋白質誤差），誤差以當餐預算為分母。",
        "**d（距離）**：以公里計，超過 1.5 km 扣滿 0.15 分；交通方式只影響預估時間，不影響分數。",
        "**多樣性**：前三名最多一家超商，使用者明講要超商才解除。",
    ])
    r.h("7.4 偏好學習", 2)
    r.p("口味權重用類似 contextual bandit 的方式線上更新：接受某道餐，這道餐有的特徵各加 0.08；回饋「太油」，重口味減 0.15、清淡加 0.12；"
        "略過則全部乘 0.95。權重限制在 0.1 到 1 之間。")
    r.h("7.5 推薦理由的數值比對", 2)
    r.p("推薦理由由程式用資料庫數值填入模板，產生後 `verify_explanation_consistency()` 會再檢查理由裡的熱量與鈉是否和資料庫一致，"
        "不一致就中止這次推薦。目前只比對熱量與鈉，蛋白質、飽和脂肪還沒納入。")

    # ---- 8 domain knowledge
    r.h("8. 領域知識（Domain Knowledge）", 1)
    r.h("8.1 臨床規則", 2)
    r.p("規則寫死在程式裡，每一條都有單元測試。表 6 列出觸發門檻與依據。")
    r.table("臨床硬閘門的規則", ["條件", "觸發門檻", "排除的餐點", "依據"], [
        ["高血壓", "收縮壓 ≥130 或舒張壓 ≥85 mmHg", "單餐鈉 >700 mg、油炸", "2025 AHA/ACC [12]"],
        ["糖尿病前期", "空腹血糖 ≥100 mg/dL", "高 GI、添加糖 >5 g", "ADA 2026 [13]"],
        ["高尿酸／痛風", "尿酸 ≥7.0 mg/dL", "高普林", "2020 ACR [14]"],
        ["高血脂", "LDL-C ≥130 mg/dL", "飽和脂肪 >5 g、油炸", "未引用特定指引"],
        ["慢性腎臟病", "eGFR <60", "高鉀或高磷", "KDIGO"],
        ["食物過敏", "使用者勾選", "含 TFDA 11 類過敏原或其別名", "TFDA 標示規定 [16]"],
    ], widths=[2.6, 4.8, 4.8, 4.0])
    r.h("8.2 過敏原與別名", 2)
    r.p("過敏原依 TFDA 公告的 11 類：甲殼類、芒果、花生、牛奶與羊奶、蛋、堅果、芝麻、含麩質穀物、大豆、魚類、亞硫酸鹽類 [16]。"
        "每一類都有中英文別名，例如勾選「海鮮」會同時排除魚、蝦、蟹、蚵；勾選「花生」會一併排除含堅果的餐點。別名對照表在 "
        "`ClinicalRulesEngine.ALLERGEN_ALIAS_MAP`。")
    r.h("8.3 不放寬原則", 2)
    r.p("有些推薦系統在候選太少時會放寬條件，讓使用者至少看到東西。NutriAgent 刻意不這樣做：門檻是常數，候選全被刪光就回傳 "
        "`no_compliant_meal`，改給點餐調整建議。對有過敏或慢性病的人來說，「沒有推薦」比「推薦一道不安全的餐」好。")
    r.h("8.4 穿戴資料的可信度", 2)
    r.p("消費級手環的熱量估計誤差大 [10][11]，而且坐車、騎車時的震動會被算成步數。所以活動熱量先打 65 折，"
        "步數多但心率低時再判定為行車震動。兩個機制都會在回覆裡告訴使用者，不會默默修改。")

    # ---- 9 algorithm
    r.h("9. 演算法（Algorithm）", 1)
    r.p("核心演算法分成三個：主程序 RECOMMEND、閘門 GATE、排序與回饋 RANK／UPDATE。")
    r.algorithm("Algorithm 1　RECOMMEND：一次推薦的主程序", [
        ("procedure RECOMMEND(H, loc, q, meal)", "H：健檢與過敏原，q：訊息"),
        ("  T ← RESOLVE_TELEMETRY(H)", "API → 推送 → 截圖 → 手動 → 估計"),
        ("  if T.steps > 10000 and T.hr ≤ 70 then", "行車震動"),
        ("    T.steps ← 2500; T.E ← min(T.E, 140); T.low ← true", ""),
        ("  TDEE ← BMR(H) + 0.65 · T.E", "Mifflin-St Jeor"),
        ("  B ← min(TDEE · r[meal], 900)", "r：早 0.25、午 0.40、晚 0.35"),
        ("  C ← NEARBY(loc, radius, mode)", "Google Places，失敗改 OSM"),
        ("  S ← GATE(C, H)", "Algorithm 2"),
        ("  if S = ∅ then", ""),
        ("    return no_compliant_meal, ORDER_TIPS(C, H)", "不放寬規則"),
        ("  S ← S \\ EXCLUDED(q)", "例如「不要超商」"),
        ("  R ← RANK(S, B, w, q)", "Algorithm 3"),
        ("  K ← DIVERSE_TOP(R, 3)", "超商最多一家"),
        ("  for each m ∈ K do", ""),
        ("    m.reason ← EXPLAIN(m, H, B)", "數字取自資料庫"),
        ("    assert CONSISTENT(m.reason, m)", "比對熱量與鈉"),
        ("  return K", ""),
    ])
    r.algorithm("Algorithm 2　GATE：違反任一條就刪除", [
        ("procedure GATE(C, H)", "C：候選餐點"),
        ("  S ← ∅", ""),
        ("  for each m ∈ C do", ""),
        ("    V ← ∅", "這道餐違反的規則"),
        ("    if ALIAS(H.allergens) ∩ m.allergens ≠ ∅ then V.add(過敏)", "海鮮 → 魚、蝦、蟹、蚵"),
        ("    if H.sbp ≥ 130 or H.dbp ≥ 85 then", "高血壓"),
        ("      if m.sodium > 700 or m.fried then V.add(血壓)", ""),
        ("    if H.glucose ≥ 100 then", "糖尿病前期"),
        ("      if m.GI = High or m.sugar > 5 then V.add(血糖)", ""),
        ("    if H.uric ≥ 7.0 and m.purine = High then V.add(痛風)", "高尿酸"),
        ("    if H.ldl ≥ 130 then", "高血脂"),
        ("      if m.satfat > 5 or m.fried then V.add(血脂)", ""),
        ("    if H.egfr < 60 and (m.K = High or m.P = High) then V.add(腎臟)", "慢性腎臟病"),
        ("    if V = ∅ then S ← S ∪ {m}", "規則之間不互相抵銷"),
        ("  return S", "門檻是常數，S 為空也不變"),
    ])
    r.algorithm("Algorithm 3　RANK 與 UPDATE：排序與回饋", [
        ("procedure RANK(S, B, w, q)", "w：清淡、重口味、高蛋白"),
        ("  g ← GEMINI_SCORE(S, q) if key and q ≠ \"\" else {}", "語意分數 0–1"),
        ("  for each m ∈ S do", ""),
        ("    Q ← PREF(w, m, q)", "口味權重 × 餐點特徵"),
        ("    if m ∈ g then Q ← 0.5·Q + 0.5·g[m]", ""),
        ("    Fit ← max(0, 1 − (0.6·e_kcal + 0.4·e_prot))", "誤差除以當餐預算"),
        ("    m.score ← 0.50·Q + 0.35·Fit − 0.15·min(1, m.dist/1.5)", ""),
        ("  return S sorted by score, descending", ""),
        ("procedure UPDATE(w, m, fb)", "fb：使用者回饋"),
        ("  if fb = accept then", ""),
        ("    w[f] ← min(1, w[f] + 0.08) for each feature f of m", "只加這道餐有的特徵"),
        ("  else if fb = too_oily then", ""),
        ("    w.savory ← max(0.1, w.savory − 0.15)", ""),
        ("    w.light ← min(1, w.light + 0.12)", ""),
        ("  else if fb = skip then", ""),
        ("    w ← clip(0.95 · w, 0.1, 1)", "全部微幅下修"),
    ])

    # ---- 10 implementation mapping
    r.h("10. 實作對照（Implementation Mapping）", 1)
    r.table("演算法步驟與程式碼對照", ["演算法步驟", "程式位置"], [
        ["Alg. 1 RECOMMEND（整體）", "`NutriAgent.run_recommendation()`（src/agent.py）"],
        ["Alg. 1 第 02 行 RESOLVE_TELEMETRY", "`IoTPipeline.auto_resolve_telemetry()`、`fetch_from_provider()`（src/iot_pipeline.py）"],
        ["Alg. 1 第 03–04 行 行車震動", "`IoTPipeline.plausibility_check()`"],
        ["Alg. 1 第 05–06 行 熱量預算", "`IoTPipeline.calculate_bmr()`、`calculate_dynamic_budget()`"],
        ["Alg. 1 第 07 行 NEARBY", "`SpatialLBSEngine.retrieve_nearby_meals()`（src/spatial_lbs.py）"],
        ["Alg. 1 第 10 行 ORDER_TIPS", "`ClinicalRulesEngine.generate_order_tips()`"],
        ["Alg. 1 第 11 行 EXCLUDED", "`GeminiRecommender.parse_conversation_intent()` 解析排除類別，存入 session"],
        ["Alg. 1 第 13 行 DIVERSE_TOP", "`GeminiRecommender.select_diverse_top_k()`"],
        ["Alg. 1 第 15–16 行 EXPLAIN、CONSISTENT", "`NutriAgent._generate_clinical_explanation()`、`verify_explanation_consistency()`"],
        ["Alg. 2 GATE", "`ClinicalRulesEngine.filter_safe_candidates()`、`evaluate_meal_safety()`、`check_allergen_conflict()`"],
        ["Alg. 3 RANK", "`GeminiRecommender.rank_meals()`、`predict_preference_score()`、`_gemini_semantic_rerank()`"],
        ["Alg. 3 UPDATE", "`NutriAgent.handle_user_feedback()` → `GeminiRecommender.update_online()`"],
    ], widths=[6.0, 10.2], size=9)

    # ---- 11 dev & deploy
    r.h("11. 開發歷程與部署", 1)
    r.h("11.1 版本演進", 2)
    r.p("每次改動都先寫 OpenSpec 變更包（proposal、spec、tasks），完整紀錄在 `openspec/changes/`。v2.1 之後的改動大多來自實際使用時遇到的問題。")
    r.table("版本演進", ["版本", "遇到的問題", "改了什麼"], [
        ["v1.0", "初版原型", "8 階段管線、臨床規則、PyTorch DQN 排序"],
        ["v1.1", "沒有處理食物過敏", "過敏原別名過濾"],
        ["v1.2", "換 AI 工具接手時，容易改壞既有功能", "AGENTS.md 協作規範、benchmark.py 自動評測"],
        ["v2.0", "PyTorch 依賴過重，也需要對話能力", "改接 Gemini API，介面改成對話式"],
        ["v2.1", "前端輸入金鑰有外洩風險；資料只在公館", "後端讀取金鑰、部署 Render、GPS 即時店家"],
        ["v2.2–2.3", "一般人不會用 OAuth；手機版面跑版", "截圖 OCR、手動輸入步數、手機優先介面"],
        ["v2.4", "打「不要超商」，超商反而被加分", "否定詞解析、前三名超商最多一家"],
        ["v2.5", "OpenStreetMap 在竹北等地找不到店", "Google Places 單店直連"],
        ["v2.6", "健檢數值要手打十幾格", "健檢報告 OCR"],
        ["v2.7", "第一次用的人不知道每個欄位怎麼填、可以問什麼", "簡報導覽模式：每一步附範例，輸入框附 11 句範例問題"],
    ], widths=[1.8, 7.0, 7.4])
    r.h("11.2 部署", 2)
    r.p("後端是 Flask＋Gunicorn，放在 Render 美國奧勒岡機房。原本選新加坡，因為 Gemini API 有地區限制才改到美國。"
        f"線上網址為 {SITE}；免費方案閒置 15 分鐘會休眠，第一次開啟約需 20–40 秒。")
    r.h("11.3 測試與上線前檢查", 2)
    r.p(f"`tests/test_agent.py` 共 {T['total']} 項單元測試，本報告產生時 {T['passed']}/{T['total']} 通過，涵蓋臨床零違規、過敏原、"
        "行車震動、空池不放寬、OCR 解析與導覽模式的範例問題。`scripts/deploy_check.py` 依序檢查部署設定檔、測試與管線、"
        "Git 是否夾帶 `.env` 或金鑰，全部通過才觸發 Render 部署。")
    r.h("11.4 簡報導覽模式（v2.7）", 2)
    r.p("網頁右上角的「導覽」按鈕（或網址加上 `?tour=1`）會帶使用者走過 10 個步驟。每一步都有範例，按「套用範例」會填入同一位示範使用者："
        "52 歲男性、血壓 145/92、尿酸 7.8、對花生與甲殼類過敏、15,000 步但心率 65（示範行車震動）。"
        "輸入框那一步列出 11 句範例問題，分成「常用問法」「你可能沒想到可以這樣問」「拿到推薦之後可以這樣回」三組，"
        "每一句都有單元測試確認回應符合預期。")

    # ---- 12 how to run
    r.h("12. 執行方式（How to Run）", 1)
    r.code([
        f"git clone {REPO}.git",
        "cd NutriAgent",
        "pip install -r requirements.txt",
        "cp .env.example .env            # 選填：GEMINI_API_KEY、GOOGLE_MAPS_API_KEY",
        "",
        "python -m unittest tests/test_agent.py   # 單元測試",
        "python benchmark.py                      # KPI 評測（CVR、AVR、MAE、延遲）",
        "python experiments.py                    # 基準線比較",
        "python scripts/deploy_check.py           # 上線前檢查",
        "python app.py                            # 開啟 http://127.0.0.1:5000 ，加 ?tour=1 進入導覽",
        "",
        "python report/build_all.py               # 重新產生本報告與資訊圖表（需要 Google Chrome）",
    ])
    r.p("不填任何金鑰也能完成上面所有步驟：測試與實驗會用內建的規則排序，網站的對話回覆改用模板，店家改用 OpenStreetMap。")

    # ---- 13 results
    r.h("13. 實驗與結果（Results）", 1)
    r.h("13.1 實驗設計", 2)
    r.p(f"{D['profiles_total']} 組合成受試者（表 5）各搭配 3 種活動情境：久坐／早餐、通勤步行／午餐、高強度運動／晚餐，"
        f"每個情境推薦 3 道，共 {na['n']} 筆推薦。餐點為台大公館周邊 {D['meals_total']} 道。比較方法如下：")
    r.bullets([
        "**B1 最近距離**：取最近的 3 道。",
        "**B2 固定熱量**：取最接近 600 kcal 的 3 道。",
        "**B3 消融**：保留動態預算與排序，拿掉硬閘門。",
        "**NutriAgent**：完整系統。",
    ])
    r.p("評估指標為臨床違規率（CVR）、過敏原違規率（AVR）、與當餐預算的熱量平均絕對誤差（MAE），以及單次推薦的本機計算時間。")
    r.h("13.2 結果", 2)
    r.table(f"基準線比較（N＝{na['n']}）", ["方法", "CVR", "AVR", "熱量 MAE", "延遲"], [
        ["B1 最近距離", pct(b1["cvr_pct"]), pct(b1["avr_pct"]), f"{b1['caloric_mae_kcal']:.2f} kcal", ms(b1["mean_latency_ms"])],
        ["B2 固定 600 kcal", pct(b2["cvr_pct"]), pct(b2["avr_pct"]), f"{b2['caloric_mae_kcal']:.2f} kcal", ms(b2["mean_latency_ms"])],
        ["B3 消融：拿掉閘門", pct(b3["cvr_pct"]), pct(b3["avr_pct"]), f"{b3['caloric_mae_kcal']:.2f} kcal", ms(b3["mean_latency_ms"])],
        ["**NutriAgent**", f"**{pct(na['cvr_pct'])}**", f"**{pct(na['avr_pct'])}**", f"**{na['caloric_mae_kcal']:.2f} kcal**", ms(na["mean_latency_ms"])],
    ], widths=[4.6, 2.6, 2.6, 3.4, 3.0], size=10)
    r.p("延遲只算本機計算，不含 Gemini 與地圖 API 的網路時間，每次執行會有些微差異。表中數字由 `report/build_metrics.py` 離線重跑產生。",
        size=9.5, color=RGBColor(0x66, 0x66, 0x66))
    r.h("13.3 結果解讀", 2)
    r.bullets([
        "**0% 不能當成發現**：CVR、AVR 用的是同一套規則引擎評分，NutriAgent 推薦前已經用這套規則過濾，0% 是必然結果，無法證明規則在醫學上夠嚴謹。",
        f"**要看的是基準線**：不設閘門時，三種常見的排序方式有 {cvr_lo:.0f}–{cvr_hi:.0f}% 的推薦會碰到使用者的禁忌，說明閘門有存在的必要。",
        f"**B2 最危險**：熱量最接近 600 kcal 的餐點，剛好多是高鈉、高普林或含花生的品項，CVR 達 {b2['cvr_pct']:.2f}%。",
        f"**閘門的代價**：和只拿掉閘門的 B3 相比，熱量誤差從 {b3['caloric_mae_kcal']:.2f} 升到 {na['caloric_mae_kcal']:.2f} kcal，"
        f"多 {gate_cost:.1f} kcal，仍在 180 kcal 的目標內。",
        f"**偏好會跟著回饋走**：連續 5 次回饋「太油」，重口味權重下降 {savory_drop:.2f}，從 0.50 降到下限 0.10。",
    ])
    r.h("13.4 線上實測", 2)
    r.table("正式站點上的實測", ["項目", "輸入", "結果"], [
        ["Google Fit 截圖", "真實手機截圖", "14,489 步；總熱量 1,785 kcal 換算為活動熱量 652 kcal，判定高活動量"],
        ["小米運動健康截圖", "真實手機截圖", "10,847 步、活動熱量 613 kcal，判定高活動量"],
        ["健檢報告 OCR", "自製的合成健檢報告", "11 個欄位全部正確（血壓 138/88、血糖 108、尿酸 7.5、LDL 142、eGFR 89、花生與海鮮過敏）"],
        ["即時店家", "新竹竹北定位，輸入「不要超商」", "3 家同類別店家（涮涮鍋、健康餐盒、波奇碗），0 家超商、0 家黑名單店，皆附單店地圖連結"],
    ], widths=[3.2, 4.0, 9.0])
    r.p("每一項只測了一次。這些結果說明整條流程在線上走得通，不能當作 OCR 準確率或推薦品質的統計。")

    # ---- 14 conclusion
    r.h("14. 結論、限制與未來工作", 1)
    r.h("14.1 貢獻", 2)
    r.bullets([
        "把 5 類病況與 TFDA 11 類過敏原寫成可單元測試的規則，放在語言模型之前執行；安全池空了也不放寬。",
        "用健檢報告與運動截圖 OCR 降低輸入門檻，用 Google Places 把推薦接到真實店家，點一下就能導航。",
        f"在 {na['n']} 筆推薦的比較中，沒有閘門的方法違規率 {cvr_lo:.0f}–{cvr_hi:.0f}%；加上閘門，熱量誤差只多 {gate_cost:.1f} kcal。",
    ])
    r.h("14.2 限制", 2)
    r.table("提案規劃與目前完成度", ["項目", "提案規劃", "目前完成"], [
        ["資料規模", "200 道以上餐點、50 組合成受試者", f"{D['meals_total']} 道餐點、{D['profiles_total']} 組受試者"],
        ["基準線", "B1–B4，含 LLM Zero-Shot 直接挑餐", "B1–B3，LLM Zero-Shot 尚未執行"],
        ["使用者測試", "10–15 人、連續 5 個工作日、SUS 量表", "尚未進行"],
    ], widths=[3.0, 6.6, 6.6])
    r.bullets([
        "0.65 阻尼係數是保守的預設值，沒有依個人校正。",
        "推薦理由的數值檢查目前只比對熱量與鈉，蛋白質、飽和脂肪等還沒納入。",
        "線上店家套用同類別的營養模板；包裝食品的營養標示本身也有法定誤差。",
        "高血脂規則目前未引用特定指引；整套規則尚未經營養師審閱。",
        "本系統提供一般飲食建議，不是醫療器材，不取代醫師或營養師。",
    ])
    r.h("14.3 未來工作", 2)
    r.bullets([
        "擴充到 200 道以上餐點與 50 組受試者，補做 LLM Zero-Shot 基準線。",
        "請營養師審閱規則；數值檢查擴大到所有營養欄位。",
        "招募 10–15 人做 5 天實測，收集採納率與 SUS 分數。",
        "IEEE 論文草稿已完成（`paper/`），預計投稿 ICEIB 2027 或 IEEE ICCE-TW 2027。",
    ])

    # ---- references
    r.h("參考文獻", 1)
    refs = [
        "[1] Z. Zhang et al., “MOPI-HFRS: A multi-objective personalized health-aware food recommendation system with LLM-enhanced interpretation,” in Proc. 31st ACM SIGKDD Conf. Knowl. Discov. Data Min. (KDD ’25), 2025, pp. 2860–2871.",
        "[2] A. Vasantlal, J. Zolla, and C. Zhang, “MORL-A2C: Multi-objective reinforcement learning reranker for optimizing healthiness in MOPI-HFRS,” arXiv:2606.23603, 2026.",
        "[3] F. Mohbat and M. J. Zaki, “KERL: Knowledge-enhanced personalized recipe recommendation using large language models,” in Proc. ACL, 2025.",
        "[4] M. P. Dhaliwal et al., “NutriBench: A dataset for evaluating large language models on nutrition estimation from meal descriptions,” in Proc. ICLR, 2025.",
        "[5] C.-F. Hsuan et al., “Comparison of accuracy in the evaluation of nutritional labels on commercial ready-to-eat meal boxes between professional nutritionists and chatbots,” Nutrients, vol. 17, no. 19, p. 3044, 2025.",
        "[6] A. A. Lee et al., “A personalized exercise assistant using reinforcement learning (PEARL): Results from a four-arm randomized-controlled trial,” arXiv:2508.10060, 2025.",
        "[7] Z. Yang and A. Rahmani, “Personalized causal graph reasoning for LLMs: An implementation for dietary recommendations,” arXiv:2503.00134, 2025.",
        "[8] R. Yan et al., “Offline guarded safe reinforcement learning for medical treatment optimization strategies,” in Proc. NeurIPS, 2025.",
        "[9] G. M. Bhatambarekar, “Conversational multimodal LLMs for food nutritional information retrieval: A systematic evaluation,” M.S. thesis, Virginia Tech, 2025.",
        "[10] F. Germini et al., “Accuracy and acceptability of wrist-wearable activity-tracking devices: Systematic review of the literature,” J. Med. Internet Res., vol. 24, no. 1, e30791, 2022.",
        "[11] A. Shcherbina et al., “Accuracy in wrist-worn, sensor-based measurements of heart rate and energy expenditure in a diverse cohort,” J. Pers. Med., vol. 7, no. 2, p. 3, 2017.",
        "[12] D. W. Jones et al., “2025 AHA/ACC/AANP/AAPA/ABC/ACCP/ACPM/AGS/AMA/ASPC/NMA/PCNA/SGIM guideline for the prevention, detection, evaluation and management of high blood pressure in adults,” Hypertension / JACC, Aug. 2025.",
        "[13] American Diabetes Association, “Standards of Care in Diabetes—2026,” Diabetes Care, vol. 49, Suppl. 1, 2026.",
        "[14] J. D. FitzGerald et al., “2020 American College of Rheumatology guideline for the management of gout,” Arthritis Rheumatol., vol. 72, no. 6, pp. 879–895, 2020.",
        "[15] World Health Organization, Global Report on Hypertension 2025: High Stakes—Turning Evidence into Action. Geneva: WHO, 2025.",
        "[16] Ministry of Health and Welfare (Taiwan FDA), “Regulations governing food allergen labeling (11 mandatory allergen categories),” 2018.",
        "[17] Health Promotion Administration, MOHW Taiwan, “Nutrition and Health Survey in Taiwan (metabolic syndrome prevalence),” 2024.",
        "[18] Taiwan Nutrition Foundation et al., “Survey on metabolic awareness and dining-out behavior among working adults (N = 1,000),” Nov. 2025.",
        "[22] M. D. Mifflin et al., “A new predictive equation for resting energy expenditure in healthy individuals,” Am. J. Clin. Nutr., vol. 51, no. 2, pp. 241–247, 1990.",
        "[24] H. Lei, A. Tewari, and S. A. Murphy, “An actor-critic contextual bandit algorithm for personalized mobile health interventions,” arXiv:1706.09090, 2017.",
        "[25] R. Švihrová et al., “Designing digital health interventions with causal inference and multi-armed bandits: A review,” Front. Digit. Health, 2025.",
    ]
    for ref in refs:
        par = r.p(ref, size=9.5, after=3)
        par.paragraph_format.left_indent = Cm(0.9)
        par.paragraph_format.first_line_indent = Cm(-0.9)
    r.p("編號沿用 IEEE 論文草稿；[19]–[21]、[23] 本報告沒有引用，所以沒有列出。", size=9, color=RGBColor(0x77, 0x77, 0x77))

    # ---- appendix
    r.h("附錄：生成式 AI 使用說明", 1)
    r.bullets([
        "系統本身使用 Google Gemini API 做 OCR、語意加分與對話回覆，用途與限制見第 7 章。",
        "開發過程使用 AI 程式助理協助撰寫程式、測試、文件與簡報。每次功能變更都先寫 OpenSpec 變更包，再實作並跑測試。",
        "與 AI 的開發對話已匯出為 `docs/CONVERSATION_HISTORY.md`，金鑰與個人資料已去識別化。",
        "本報告所有實驗數字由 `report/build_metrics.py` 重跑程式產生，不是手動填寫；參考文獻已逐筆確認存在。",
    ])
    return r


def main():
    metrics_path = OUT / "metrics.json"
    if not metrics_path.exists():
        sys.exit("metrics.json not found: run report/build_metrics.py first")
    for name in ("architecture.png", "flowchart.png"):
        if not (FIG / name).exists():
            sys.exit(f"{name} not found: run report/build_figures.py first")
    m = json.loads(metrics_path.read_text(encoding="utf-8"))
    r = build(m)
    out = OUT / DOCX_NAME
    r.save(out)
    print(f"report -> {out.name}  ({r.tables} tables, {r.figures} figures)")


if __name__ == "__main__":
    main()
