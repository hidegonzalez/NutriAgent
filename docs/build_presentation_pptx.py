"""
Generate a 12-slide, 10-minute widescreen (16:9) PowerPoint presentation
(`NutriAgent_v2.6_10min_Presentation.pptx`) aligned 1-to-1 with the YouTube v2.6 video
(https://youtu.be/sO7iu-Y2WZA), complete with speaker notes & timing on every slide.
"""

from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# Color Palette (Modern Dark Slate + Emerald + Sky Blue)
BG_DARK = RGBColor(15, 23, 42)        # #0F172A
CARD_BG = RGBColor(30, 41, 59)        # #1E293B
CARD_ALT = RGBColor(22, 33, 52)       # #162134
EMERALD = RGBColor(16, 185, 129)      # #10B981
EMERALD_LT = RGBColor(110, 231, 183)  # #6EE7B7
SKY = RGBColor(56, 189, 248)          # #38BDF8
AMBER = RGBColor(251, 191, 36)        # #FBBF24
ROSE = RGBColor(248, 113, 113)        # #F87171
TEXT_MAIN = RGBColor(248, 250, 252)   # #F8FAFC
TEXT_SUB = RGBColor(148, 163, 184)    # #94A3B8
BORDER_CLR = RGBColor(51, 65, 85)     # #334155

FONT_ZH = "Microsoft JhengHei"


def set_slide_bg(slide, color=BG_DARK):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, tag_text, title_text, time_badge, slide_num):
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = EMERALD
    bar.line.fill.background()

    # Category pill
    tb_tag = slide.shapes.add_textbox(Inches(0.6), Inches(0.28), Inches(7.5), Inches(0.35))
    tf = tb_tag.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = tag_text
    r.font.name = FONT_ZH
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = SKY

    # Time badge (top right)
    badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(10.55), Inches(0.25), Inches(2.2), Inches(0.38))
    badge.fill.solid()
    badge.fill.fore_color.rgb = CARD_BG
    badge.line.color.rgb = EMERALD
    btf = badge.text_frame
    btf.vertical_anchor = MSO_ANCHOR.MIDDLE
    bp = btf.paragraphs[0]
    bp.alignment = PP_ALIGN.CENTER
    br = bp.add_run()
    br.text = f"⏱ {time_badge}  |  {slide_num}/12"
    br.font.name = FONT_ZH
    br.font.size = Pt(11)
    br.font.bold = True
    br.font.color.rgb = EMERALD_LT

    # Main Title
    tb_title = slide.shapes.add_textbox(Inches(0.6), Inches(0.62), Inches(12.1), Inches(0.65))
    ttf = tb_title.text_frame
    ttf.word_wrap = True
    tp = ttf.paragraphs[0]
    tr = tp.add_run()
    tr.text = title_text
    tr.font.name = FONT_ZH
    tr.font.size = Pt(26)
    tr.font.bold = True
    tr.font.color.rgb = TEXT_MAIN

    # Subtle footer
    tb_foot = slide.shapes.add_textbox(Inches(0.6), Inches(7.12), Inches(12.1), Inches(0.3))
    ftf = tb_foot.text_frame
    fp = ftf.paragraphs[0]
    fr = fp.add_run()
    fr.text = "NutriAgent v2.6  |  Live: https://nutriagent-us.onrender.com  |  Video: https://youtu.be/sO7iu-Y2WZA"
    fr.font.name = FONT_ZH
    fr.font.size = Pt(10)
    fr.font.color.rgb = TEXT_SUB


def add_card(slide, left, top, width, height, title, bullets, accent=EMERALD, bg_color=CARD_BG):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = bg_color
    box.line.color.rgb = BORDER_CLR
    box.line.width = Pt(1)

    # Top accent strip inside card
    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left + 0.15), Inches(top + 0.14), Inches(0.08), Inches(0.32))
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent
    strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.3), Inches(top + 0.1), Inches(width - 0.45), Inches(height - 0.2))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    p0.space_after = Pt(8)
    r0 = p0.add_run()
    r0.text = title
    r0.font.name = FONT_ZH
    r0.font.size = Pt(16)
    r0.font.bold = True
    r0.font.color.rgb = accent

    for b in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(6)
        p.line_spacing = 1.18
        r = p.add_run()
        r.text = f"• {b}"
        r.font.name = FONT_ZH
        r.font.size = Pt(13)
        r.font.color.rgb = TEXT_MAIN
    return box


def add_kpi_box(slide, left, top, width, height, big_val, label, sub="", accent=EMERALD):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = CARD_BG
    box.line.color.rgb = accent
    box.line.width = Pt(1.5)

    tb = slide.shapes.add_textbox(Inches(left + 0.12), Inches(top + 0.15), Inches(width - 0.24), Inches(height - 0.25))
    tf = tb.text_frame
    tf.word_wrap = True

    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    r1 = p1.add_run()
    r1.text = big_val
    r1.font.name = FONT_ZH
    r1.font.size = Pt(30)
    r1.font.bold = True
    r1.font.color.rgb = accent

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.space_before = Pt(4)
    r2 = p2.add_run()
    r2.text = label
    r2.font.name = FONT_ZH
    r2.font.size = Pt(13)
    r2.font.bold = True
    r2.font.color.rgb = TEXT_MAIN

    if sub:
        p3 = tf.add_paragraph()
        p3.alignment = PP_ALIGN.CENTER
        p3.space_before = Pt(3)
        r3 = p3.add_run()
        r3.text = sub
        r3.font.name = FONT_ZH
        r3.font.size = Pt(10.5)
        r3.font.color.rgb = TEXT_SUB


def add_notes(slide, text):
    notes = slide.notes_slide
    notes.notes_text_frame.text = text


def add_table(slide, left, top, width, height, headers, rows, highlight_last=False):
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = shape.table
    for j, h in enumerate(headers):
        cell = tbl.cell(0, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor(16, 86, 68)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = h
        r.font.name = FONT_ZH
        r.font.size = Pt(12.5)
        r.font.bold = True
        r.font.color.rgb = TEXT_MAIN

    for i, row in enumerate(rows, 1):
        is_hl = highlight_last and (i == len(rows))
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor(20, 62, 54) if is_hl else (CARD_BG if i % 2 == 1 else CARD_ALT)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if j > 0 else PP_ALIGN.LEFT
            r = p.add_run()
            r.text = val
            r.font.name = FONT_ZH
            r.font.size = Pt(12)
            r.font.bold = is_hl or (j == 0)
            r.font.color.rgb = EMERALD_LT if is_hl else TEXT_MAIN
    return shape


def build_deck(output_path: Path):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # =========================================================
    # SLIDE 1: Cover (00:00 - 00:40)
    # =========================================================
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1)
    top_bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.14))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = EMERALD
    top_bar.line.fill.background()

    tb = s1.shapes.add_textbox(Inches(0.9), Inches(1.1), Inches(11.5), Inches(4.5))
    tf = tb.text_frame
    tf.word_wrap = True

    p_k = tf.paragraphs[0]
    rk = p_k.add_run()
    rk.text = "物聯網應用與資料分析 期末專題  |  第 10 組：李偉聖（組長）、陳建均  |  OpenSpec v2.6 正式雲端部署版"
    rk.font.name = FONT_ZH
    rk.font.size = Pt(15)
    rk.font.bold = True
    rk.font.color.rgb = SKY

    p_t = tf.add_paragraph()
    p_t.space_before = Pt(16)
    rt = p_t.add_run()
    rt.text = "🥗 NutriAgent 智動食健 (v2.6)"
    rt.font.name = FONT_ZH
    rt.font.size = Pt(44)
    rt.font.bold = True
    rt.font.color.rgb = EMERALD_LT

    p_sub = tf.add_paragraph()
    p_sub.space_before = Pt(12)
    rsub = p_sub.add_run()
    rsub.text = "結合穿戴式 IoT、多模態健檢 OCR、臨床營養硬閘門與 Google Maps 單店直連之即時外食決策 AI Agent"
    rsub.font.name = FONT_ZH
    rsub.font.size = Pt(20)
    rsub.font.color.rgb = TEXT_MAIN

    p_en = tf.add_paragraph()
    p_en.space_before = Pt(8)
    ren = p_en.add_run()
    ren.text = "A Deterministic-Guarded Conversational Dietary Decision Agent Integrating Wearable IoT, Multimodal OCR, and Live Spatial LBS"
    ren.font.name = FONT_ZH
    ren.font.size = Pt(13)
    ren.font.italic = True
    ren.font.color.rgb = TEXT_SUB

    # Bottom link cards on cover
    add_kpi_box(s1, 0.9, 5.2, 3.6, 1.4, "Live Demo", "nutriagent-us.onrender.com", "Render 美國奧勒岡正式站點", EMERALD)
    add_kpi_box(s1, 4.85, 5.2, 3.6, 1.4, "YouTube (15:37)", "youtu.be/sO7iu-Y2WZA", "v2.6 完整實戰＋迭代改良版", ROSE)
    add_kpi_box(s1, 8.8, 5.2, 3.6, 1.4, "Open Source", "github.com/hidegonzalez/NutriAgent", "19/19 測試通過 · OpenSpec v2.6", SKY)

    add_notes(s1, (
        "【建議時間 0:00–0:40（40秒）｜對應影片 00:00 導言】\n"
        "大家好！今天為各位介紹我們的期末專題 NutriAgent 智動食健 v2.6。\n"
        "這是一個真正部署在雲端、手機打開就能用的外食決策 AI Agent，結合了穿戴式 IoT、多模態健檢與運動截圖 OCR、"
        "確定性臨床營養硬閘門，以及 Google Maps 即時單店導航。\n"
        "接下來的 10 分鐘，我會先介紹核心信任架構與 v2.6 完整功能，再分享我們從 v1.0 迭代到 v2.6 的真實踩坑與改良歷程，以及消融實驗成果。"
    ))

    # =========================================================
    # SLIDE 2: Motivation & Problem (00:40 - 01:30)
    # =========================================================
    s2 = prs.slides.add_slide(blank)
    set_slide_bg(s2)
    add_header(s2, "01 / PROBLEM & MOTIVATION  (對應影片 00:33)", "台灣外食危機與現有 AI 工具的三大致命缺陷", "0:40–1:30", 2)

    add_kpi_box(s2, 0.6, 1.45, 3.8, 1.55, "近 70%", "台灣上班族有外食習慣", "逾 4 成天天外食（2025 N=1,000 調查）", AMBER)
    add_kpi_box(s2, 4.75, 1.45, 3.8, 1.55, "3 / 10", "20歲以上成人具代謝症候群", "WHO 2025：全球 14 億人高血壓僅 1/5 受控", ROSE)
    add_kpi_box(s2, 8.9, 1.45, 3.8, 1.55, "20–70%", "通用 LLM 營養估算變異係數", "2025 台灣超商便當實測：普遍低估鈉含量", SKY)

    add_card(s2, 0.6, 3.25, 3.8, 3.55, "1. 飲食記錄 App 只能事後記帳", [
        "無法在使用者站在店門口時即時給建議",
        "沒有結合當日穿戴運動量與個人健檢紅字",
        "手動輸入餐點與檢驗數值門檻高、難以持續"
    ], AMBER)
    add_card(s2, 4.75, 3.25, 3.8, 3.55, "2. 通用 LLM 的三大致命風險", [
        "數值幻覺：嚴重低估超商便當鈉含量（變異 20–70%）",
        "醫療盲區：腎臟病菜單常出現鉀／磷超標",
        "提示詞位置偏誤：忽略病歷限制、軟性妥協安全"
    ], ROSE)
    add_card(s2, 8.9, 3.25, 3.8, 3.55, "3. 學術推薦系統與穿戴誤差", [
        "MOPI-HFRS / MORL-A2C 把健康當「軟性目標」可與口味交換",
        "多為離線食譜推薦，未考慮當下 GPS 可購店家",
        "手錶活動熱量誤差普遍 > 30%，直接 1:1 吃回來反而過量"
    ], SKY)

    add_notes(s2, (
        "【建議時間 0:40–1:30（50秒）｜對應影片 00:33】\n"
        "先看痛點：台灣近七成上班族外食、每十個成人就有三個代謝症候群，每天都在『附近買得到什麼』和『健檢紅字不能吃什麼』之間拉扯。\n"
        "為什麼不能直接問 ChatGPT？2025 年針對台灣超商便當的研究證實，五款主流聊天機器人普遍低估鈉含量，重複問同一個便當變異係數高達 20 到 70%。\n"
        "而學術界的健康推薦系統多半把健康當成可以跟口味交換的軟性目標，穿戴手錶的熱量誤差又超過 30%。這就是我們想解決的 Research Gap。"
    ))

    # =========================================================
    # SLIDE 3: 8-Stage Decoupled Architecture (01:30 - 02:25)
    # =========================================================
    s3 = prs.slides.add_slide(blank)
    set_slide_bg(s3)
    add_header(s3, "02 / SYSTEM ARCHITECTURE  (對應影片 00:00 & 02:00)", "核心哲學：安全由架構保證，語言交給模型，數字只來自資料庫", "1:30–2:25", 3)

    # Banner
    banner = s3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(1.42), Inches(12.1), Inches(0.75))
    banner.fill.solid()
    banner.fill.fore_color.rgb = RGBColor(16, 86, 68)
    banner.line.color.rgb = EMERALD
    btf = banner.text_frame
    btf.vertical_anchor = MSO_ANCHOR.MIDDLE
    bp = btf.paragraphs[0]
    bp.alignment = PP_ALIGN.CENTER
    br = bp.add_run()
    br.text = "雙層信任架構（Safety-Preference Decoupling）：第一層確定性硬閘門 100% 過濾 → 第二層 Gemini 語義排序與自然對話"
    br.font.name = FONT_ZH
    br.font.size = Pt(15)
    br.font.bold = True
    br.font.color.rgb = TEXT_MAIN

    stages = [
        ("① 自然語言對話", "Mobile-First 聊天\n解析時段/否定詞", SKY),
        ("② 多模態輸入", "健檢 OCR (11欄)\n運動截圖 OCR", SKY),
        ("③ IoT 動態代謝", "行車震動過濾\n0.65阻尼/900上限", EMERALD),
        ("④ 即時空間 LBS", "GPS+4交通方式\nGoogle Places單店", EMERALD),
        ("⑤ 臨床/過敏閘門", "AHA/ADA/ACR/CKD\nTFDA-11 絕不放寬", ROSE),
        ("⑥ 情境排序多樣化", "Gemini+線上拉霸\n否定過濾/超商≤1", AMBER),
        ("⑦ 數值接地驗證", "assert numbers(E)\n== db_values(R)", EMERALD),
        ("⑧ 一鍵導航回饋", "直跳Google地圖單店\n線上更新偏好權重", SKY),
    ]
    for idx, (st_title, st_desc, clr) in enumerate(stages):
        row = idx // 4
        col = idx % 4
        x = 0.6 + col * 3.08
        y = 2.45 + row * 2.2
        box = s3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(2.85), Inches(1.85))
        box.fill.solid()
        box.fill.fore_color.rgb = CARD_BG
        box.line.color.rgb = clr
        box.line.width = Pt(1.5)
        tf = box.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.alignment = PP_ALIGN.CENTER
        p1.space_before = Pt(12)
        r1 = p1.add_run()
        r1.text = st_title
        r1.font.name = FONT_ZH
        r1.font.size = Pt(15)
        r1.font.bold = True
        r1.font.color.rgb = clr
        p2 = tf.add_paragraph()
        p2.alignment = PP_ALIGN.CENTER
        p2.space_before = Pt(10)
        p2.line_spacing = 1.25
        r2 = p2.add_run()
        r2.text = st_desc
        r2.font.name = FONT_ZH
        r2.font.size = Pt(12.5)
        r2.font.color.rgb = TEXT_MAIN

    add_notes(s3, (
        "【建議時間 1:30–2:25（55秒）｜對應影片 00:00 & 02:00】\n"
        "NutriAgent 的核心設計哲學只有一句話：『安全由架構保證，語言交給模型，數字只來自資料庫』。\n"
        "整個 8 階段管線把臨床安全與 AI 語言模型完全解耦：先透過多模態 OCR 與穿戴 IoT 算出動態熱量預算，"
        "用 GPS 與 Google Places 撈出周邊真實餐廳，接著進入第五階段『確定性臨床硬閘門』——把不合規的餐點 100% 剔除，"
        "只有通過安檢的安全候選池才會交給 Gemini 做語義排序與對話回覆，最後再跑一次數值一致性驗證，確保零幻覺。"
    ))

    # =========================================================
    # SLIDE 4: Clinical Hard Gate & Never-Relax (02:25 - 03:20)
    # =========================================================
    s4 = prs.slides.add_slide(blank)
    set_slide_bg(s4)
    add_header(s4, "03 / CLINICAL GUARDRAIL  (對應影片 02:00)", "確定性臨床硬閘門：國際醫學指引＋TFDA 11 類過敏原＋絕不放寬", "2:25–3:20", 4)

    add_table(
        s4, 0.6, 1.45, 12.1, 3.45,
        ["臨床指標 / 法規標準", "觸發門檻", "硬閘門強制排除條件（CVR / AVR = 0.00%）"],
        [
            ["高血壓 (2025 AHA/ACC)", "SBP ≥ 130 或 DBP ≥ 85 mmHg", "排除 鈉含量 > 700 mg 或 油炸烹調餐點"],
            ["糖尿病前期 (ADA 2026)", "空腹血糖 ≥ 100 mg/dL", "排除 高 GI (High) 或 添加糖 > 5.0 g"],
            ["高尿酸 / 痛風 (2020 ACR)", "血尿酸 UA ≥ 7.0 mg/dL", "排除 高普林 (High Purine) 與濃縮肉湯內臟"],
            ["高血脂 (LDL-C)", "LDL-C ≥ 130 mg/dL", "排除 飽和脂肪 > 5.0 g 或 油炸餐點"],
            ["慢性腎臟病 (KDIGO CKD)", "eGFR < 60 mL/min", "排除 高鉀 / 高磷 風險餐點"],
            ["食物過敏原 (衛福部 TFDA-11)", "任一勾選或對話提及", "11 大類過敏原別名零容忍即時剔除（花生/海鮮/麩質/奶/蛋等）"],
        ]
    )

    add_card(s4, 0.6, 5.15, 12.1, 1.75, "🛡️ Never-Relax 零妥協鐵則（安全候選池為空時的最後防線）", [
        "當使用者同時具備多重共病或多重過敏，導致附近 0 道餐點完全合規時，系統「絕不放寬」任何一條臨床或過敏規則。",
        "改為誠實回報 status = \"no_compliant_meal\"，並動態產生可執行的點餐調整指引（order_tips：例如醬汁分開放、不喝湯、去皮減油）。"
    ], ROSE)

    add_notes(s4, (
        "【建議時間 2:25–3:20（55秒）｜對應影片 02:00】\n"
        "我們把五套國際臨床醫學指引與台灣 TFDA 11 大類食物過敏原，全部轉成可單元測試的確定性布林閘門。\n"
        "特別強調底下的 Never-Relax 鐵則：初代原型曾在找不到安全餐點時放寬條件遞補，這會造成高鈉餐點漏網；"
        "在 v2.0 以後我們徹底封死這個漏洞，寧可回報無合規餐點並提供 order_tips 教使用者怎麼客製點餐，也絕不為了湊答案而拿健康妥協。"
    ))

    # =========================================================
    # SLIDE 5: Dynamic TDEE & Plausibility Check (03:20 - 04:10)
    # =========================================================
    s5 = prs.slides.add_slide(blank)
    set_slide_bg(s5)
    add_header(s5, "04 / WEARABLE IOT & METABOLIC ENGINE  (對應影片 03:16)", "誤差意識的動態 TDEE 預算、0.65 阻尼與行車震動過濾", "3:20–4:10", 5)

    add_card(s5, 0.6, 1.48, 5.85, 2.6, "📐 動態代謝公式與生理上限", [
        "BMR 基礎代謝：Mifflin-St Jeor 公式（依性別、體重、身高、年齡）",
        "動態 TDEE ＝ BMR ＋ 0.65 × 穿戴活動熱量",
        "為何乘 0.65？因消費級手錶熱量高估誤差普遍 > 30%，保守阻尼避免吃超標",
        "單餐生理上限：min(TDEE × 餐次比例, 900 kcal)，防止暴飲暴食"
    ], EMERALD)

    add_card(s5, 6.85, 1.48, 5.85, 2.6, "🚨 跨感測器合理性檢查 (plausibility_check)", [
        "常見假步數陷阱：搭公車／騎機車震動讓手錶誤記上萬步",
        "防呆邏輯：若 步數 > 10,000 但平均心率 < 75 bpm → 判定為震動雜訊",
        "處置：標記 low_confidence 並保守調降為久坐等級，不亂給高熱量預算",
        "穿戴 API 逾時或未授權時，自動平滑降級為靜態估算，服務不中斷"
    ], AMBER)

    add_card(s5, 0.6, 4.35, 12.1, 2.45, "⌚ 6 大穿戴平台統一中心（src/iot_pipeline.py）", [
        "雲端 OAuth 2.0 / Bearer API：Google Fit、Fitbit、Strava、Oura Ring",
        "裝置端 Webhook 推播（POST /api/wearable/push）：Apple Health (iOS 捷徑)、Android Health Connect",
        "自動活動等級判定（classify_activity_level）：sedentary / moderate / high_active，免使用者手動猜測活動強度"
    ], SKY)

    add_notes(s5, (
        "【建議時間 3:20–4:10（50秒）｜對應影片 03:16】\n"
        "在穿戴 IoT 這塊，我們承認感測器一定有誤差。所以我們設計了三道防線：\n"
        "第一，用 0.65 阻尼係數折算手錶活動熱量，再壓上單餐 900 大卡上限；\n"
        "第二，跨感測器合理性檢查，如果步數飆到一萬五但心率只有 66，立刻識破這是搭車震動假步數；\n"
        "第三，整合了 6 大主流穿戴平台，但接下來我們在真實測試中發現一般人根本不會設 OAuth，所以才有下一頁的 OCR 大改版。"
    ))

    # =========================================================
    # SLIDE 6: Multimodal Vision OCR (04:10 - 05:05)
    # =========================================================
    s6 = prs.slides.add_slide(blank)
    set_slide_bg(s6)
    add_header(s6, "05 / MULTIMODAL VISION OCR  (對應影片 03:52 & 09:31)", "零門檻雙多模態 OCR：健檢報告＋運動 App 截圖一拍自動帶入", "4:10–5:05", 6)

    add_card(s6, 0.6, 1.48, 5.85, 5.25, "📄 健檢報告／健康存摺 OCR（v2.6 新增）", [
        "端點：POST /api/health/ocr（Gemini 3.5 Flash Lite 視覺模型）",
        "前端 Canvas 自動壓縮至 1400px 清晰 JPEG，手機拍照秒傳",
        "自動辨識 11 項欄位：性別、年齡、身高、體重、收縮壓/舒張壓（含 138/88 拆解）、空腹血糖、尿酸、LDL、eGFR 與過敏原",
        "生理範圍消毒器（_sanitize_health_ocr_payload）：自動剔除不合理數值，防呆不汙染臨床閘門",
        "線上實測結果：11 / 11 欄位 100% 精準命中，自動點亮紅字標籤"
    ], EMERALD)

    add_card(s6, 6.85, 1.48, 5.85, 5.25, "📸 小米／Google Fit／Apple 健康截圖 OCR（v2.2–v2.3）", [
        "端點：POST /api/wearable/screenshot ＋ 3 秒手動步數保底",
        "解決痛點：一般民眾不會開 Google Fit OAuth，小米也沒有免費公開 API",
        "關鍵細節修正：Google Fit 首頁顯示的是「含基礎代謝之全日總消耗（1,785 卡）」，程式自動以步數換算活動熱量（652.0 kcal）避免重複計算 BMR",
        "真實手機截圖線上實測（nutriagent-us.onrender.com）：",
        "  • Google Fit 截圖：14,489 步 → 652.0 kcal (high_active)",
        "  • 小米運動健康截圖：10,847 步 → 613.0 kcal (high_active)"
    ], SKY)

    add_notes(s6, (
        "【建議時間 4:10–5:05（55秒）｜對應影片 03:52 & 09:31】\n"
        "這是讓 NutriAgent 真正落地給一般人用的關鍵升級——雙多模態視覺 OCR。\n"
        "左邊是 v2.6 新增的健檢報告 OCR：拍一張體檢單或截圖健康存摺，11 項指標含血壓、血糖、尿酸、膽固醇、eGFR 跟過敏原自動填入，並經過生理合理範圍消毒器把關。\n"
        "右邊是運動截圖 OCR：直接截圖小米運動健康或 Google Fit 上傳即可，我們還特別抓出 Google Fit 首頁會把基礎代謝算進去的陷阱，自動扣除避免重複計算 TDEE。"
    ))

    # =========================================================
    # SLIDE 7: Live Spatial LBS & Google Places (05:05 - 06:00)
    # =========================================================
    s7 = prs.slides.add_slide(blank)
    set_slide_bg(s7)
    add_header(s7, "06 / LIVE SPATIAL LBS  (對應影片 04:52 & 11:03)", "全台即時 Google Maps Places 單店直連＋嚴格店家黑名單", "5:05–6:00", 7)

    add_card(s7, 0.6, 1.48, 5.85, 2.55, "📍 4 路平行分類搜尋（Google Places API New）", [
        "結合瀏覽器 GPS、自選半徑 (0.5–10 km) 與 4 種交通方式 ETA",
        "平行發送 4 路分類文字搜尋：健康餐盒／涮涮鍋／越南河粉／波奇沙拉",
        "Pro-tier FieldMask ＋ 30 分鐘空間網格快取，免費 Maps 試用金鑰零扣款風險",
        "無 Key 或額度暫停時，無縫降級回 OpenStreetMap 與 Google 地圖區域搜尋"
    ], EMERALD)

    add_card(s7, 6.85, 1.48, 5.85, 2.55, "🚫 嚴格店家黑名單（解決荒謬誤配）", [
        "初版 searchNearby 盲抓最近 20 店時，曾把「港式鮮肉包」配對舒肥餐盒、「永和豆漿」配對溫沙拉！",
        "v2.5 改用分類精準搜尋＋黑名單（封鎖肉包、包子、豆漿、永和、炸雞、手搖飲、麥當勞等）",
        "並新增 test_18 自動化回歸測試，確保日後絕不復發"
    ], ROSE)

    add_table(
        s7, 0.6, 4.3, 12.1, 2.45,
        ["線上實測順位（竹北 GPS＋不要超商）", "推薦健康餐點類別", "Google Places 即時抓到的竹北真實店家", "點擊跳轉目標"],
        [
            ["推薦 1", "健康鍋物（昆布嫩雞腿鍋）", "深深蔓逸品鍋物 博愛店", "直連該店 googleMapsUri"],
            ["推薦 2", "健康餐盒（迷迭香豬里肌餐盒）", "輕島 Isla Vita 精緻健康餐盒 竹北台元店", "直連該店 googleMapsUri"],
            ["推薦 3", "夏威夷拌飯（炙烤雞胸波奇碗）", "彩碗 ColorBowl Poke 竹北博愛店", "直連該店 googleMapsUri"],
        ]
    )

    add_notes(s7, (
        "【建議時間 5:05–6:00（55秒）｜對應影片 04:52 & 11:03】\n"
        "在空間檢索 LBS 方面，舊版只收錄台大公館 14 道餐點，到了竹北就找不到真實單店。\n"
        "我們接上免費免綁卡的 Google Maps Places API 試用金鑰，並且從盲抓附近店家升級成『4 路平行分類文字搜尋＋嚴格黑名單』——"
        "徹底杜絕肉包店賣健康餐盒、永和豆漿賣溫沙拉的狀況。底下表格就是竹北 GPS 的真實線上實測，三家全部精準對應並直接連到該間店的 Google 地圖頁。"
    ))

    # =========================================================
    # SLIDE 8: Negation Filter & Mobile-First UX (06:00 - 06:50)
    # =========================================================
    s8 = prs.slides.add_slide(blank)
    set_slide_bg(s8)
    add_header(s8, "07 / CONVERSATIONAL UX  (對應影片 04:52 & 11:03)", "否定句硬過濾、一鍵導航閉環與 Mobile-First 手機優先重構", "6:00–6:50", 8)

    add_card(s8, 0.6, 1.48, 5.85, 5.2, "🧠 否定詞解析＋多樣性控制（v2.4）", [
        "修復經典 Bug：原本 `\"超商\" in q` 讓使用者打「不要超商」反而幫超商 +0.25 加分！",
        "改寫為否定前綴正則解析：支援「不要超商／不要便利商店／不要7-11／不要火鍋」等，在排序前 100% 剔除",
        "跨 Gunicorn 多行程持久化：將排除偏好與上次推薦清單存入 Flask Cookie Session，換一家仍記住「不要超商」",
        "預設 Top-3 多樣性上限：未指定超商時，便利商店最多僅佔 1 席，優先呈現 23 款非超商健康外食"
    ], AMBER)

    add_card(s8, 6.85, 1.48, 5.85, 5.2, "📱 Mobile-First 介面與一鍵導航（v2.3–v2.4）", [
        "針對手機實測痛點全面重構：100dvh 視窗、滑出式「⚙️ 個人設定」抽屜、16px 防自動縮放輸入框",
        "移除所有使用者不需要看到的工程／學術術語（如 CVR、硬閘門、權重係數），對話精簡自然",
        "打通最後一哩路：點「🗺️ 選這個・導航」同步開啟 Google 地圖（避開手機彈窗封鎖）並顯示乾淨選定確認卡",
        "背景非同步送出線上情境式拉霸回饋（accept / too_oily / skip），不再重複推薦洗版"
    ], SKY)

    add_notes(s8, (
        "【建議時間 6:00–6:50（50秒）｜對應影片 04:52 & 11:03】\n"
        "手機實測中我們還抓到兩個非常真實的體驗問題：第一，說『不要超商』系統竟然繼續推超商，查出來是原本字串比對反而幫超商加分；"
        "第二，點『選這個』沒有跳轉地圖反而又重推一次。我們把否定詞過濾寫成跨 Gunicorn 多行程的 Cookie Session 狀態，"
        "並讓『選這個・導航』在點擊當下同步開啟 Google 地圖、只留下乾淨確認卡，同時拿掉所有工程術語，讓手機操作像一般外送 App 一樣順手。"
    ))

    # =========================================================
    # SLIDE 9: OpenSpec v1.0 -> v2.6 Iterative Evolution (06:50 - 07:50)
    # =========================================================
    s9 = prs.slides.add_slide(blank)
    set_slide_bg(s9)
    add_header(s9, "08 / ITERATIVE ENGINEERING  (對應影片 07:24–12:59)", "OpenSpec v1.0 → v2.6 實戰迭代改良歷程：每個版本都源自真實踩坑", "6:50–7:50", 9)

    add_table(
        s9, 0.6, 1.45, 12.1, 5.35,
        ["版本", "實測發現的真實痛點 / Bug", "工程改良解法與驗證結果"],
        [
            ["v1.0 → v1.2", "安全池空時放寬遞補有高鈉漏網；過敏原僅 7 類", "v2.0 落實 Never-Relax 鐵則＋order_tips；補齊 TFDA 11 類與 CKD；PyTorch 轉 Gemini"],
            ["v2.1", "公館外座標觸發 LBS 無限遞迴 (HTTP 500)", "修正半徑擴展邊界條件＋新增 test_10；導入 6 平台穿戴、GPS 與 4 階段安全審查"],
            ["v2.2 → v2.3", "一般人連不了 Google Fit OAuth；Render 新加坡機房遭 Gemini 封鎖 (HTTP 400)；手機難用", "新增小米/Fit 截圖 OCR（自動扣 BMR）；重構 Mobile-First 抽屜；遷移美國奧勒岡機房"],
            ["v2.4", "「不要超商」反向加分；多 Worker 失憶；點選後重複推薦沒跳地圖", "否定句硬過濾＋Cookie Session 持久化；擴至 23 道非超商餐點；點選直跳 Google 地圖"],
            ["v2.5", "外縣市無單店直連；searchNearby 把肉包店配餐盒、永和豆漿配沙拉", "改用 Google Places 4 路分類 Text Search＋30 分快取＋嚴格黑名單；竹北 3/3 精準命中"],
            ["v2.6", "手動輸入 10 個健檢數值門檻高；缺乏基準線消融數據", "新增健檢報告 OCR（11/11 命中）＋生理消毒器；完成 experiments.py 與 19/19 測試"],
        ],
        highlight_last=True
    )

    add_notes(s9, (
        "【建議時間 6:50–7:50（60秒）｜對應影片 07:24–12:59】\n"
        "這一頁是我們整個專題最有價值的地方——對應下集影片《從概念到真實世界的進化》。\n"
        "我們全程用 OpenSpec 規格驅動開發，從 v1.0 一路迭代到 v2.6，每一次改版都不是憑空想像，而是實際拿手機測試抓出真實問題：\n"
        "包括安全池空時絕不放寬、新加坡機房被 Gemini API 區域封鎖所以遷去美國奧勒岡、Google Fit 總熱量重複算基礎代謝、"
        "不要超商反向加分、多行程 Cookie 失憶、肉包店誤配健康餐，一直到 v2.6 的健檢報告 OCR。每修一個坑就補一隻自動化回歸測試鎖死。"
    ))

    # =========================================================
    # SLIDE 10: Baseline & Ablation Experiments (07:50 - 08:45)
    # =========================================================
    s10 = prs.slides.add_slide(blank)
    set_slide_bg(s10)
    add_header(s10, "09 / EXPERIMENTAL EVALUATION  (對應影片 05:51 & 12:59)", "基準線與消融實驗（experiments.py）：硬數據證明硬閘門不可取代", "7:50–8:45", 10)

    add_table(
        s10, 0.6, 1.48, 12.1, 2.85,
        ["方法（5 臨床族群 × 3 穿戴情境，共 N = 45 次推薦）", "臨床違規率 CVR", "過敏違規率 AVR", "熱量誤差 MAE", "平均延遲"],
        [
            ["B1（最近距離基準：模擬一般地圖排序）", "13.33%", "13.33%", "225.74 kcal", "0.01 ms"],
            ["B2（靜態 600 kcal 規則：無動態 TDEE／無閘門）", "33.33%", "26.67%", "140.87 kcal", "<0.01 ms"],
            ["B3（消融實驗：保留動態 TDEE 與排序，僅移除硬閘門）", "13.33%", "13.33%", "91.80 kcal", "0.26 ms"],
            ["NutriAgent (v2.6 完整系統)", "0.00%", "0.00%", "99.10 kcal", "0.47 ms"],
        ],
        highlight_last=True
    )

    add_kpi_box(s10, 0.6, 4.65, 2.85, 2.05, "0.00%", "CVR & AVR 雙零違規", "徹底消除 13.33%–33.33% 風險", EMERALD)
    add_kpi_box(s10, 3.68, 4.65, 2.85, 2.05, "99.10", "熱量誤差 MAE (kcal)", "較初代 114.55 優化 · 遠低於 180", SKY)
    add_kpi_box(s10, 6.76, 4.65, 2.85, 2.05, "0.47 ms", "本地決策平均延遲", "P95 1.30 ms · 遠低於 50 ms 目標", AMBER)
    add_kpi_box(s10, 9.85, 4.65, 2.85, 2.05, "Δ = 0.40", "5 步線上偏好適應", "連續回饋「太油」快速收斂清淡", ROSE)

    add_notes(s10, (
        "【建議時間 7:50–8:45（55秒）｜對應影片 05:51 & 12:59】\n"
        "來看量化實驗結果。我們寫了可重現的 experiments.py，在 5 組臨床族群乘上 3 種運動情境共 45 次推薦中，對比三個基準線：\n"
        "有趣的是，只看固定 600 大卡的 B2 反而讓臨床違規率飆升到 33.33%，因為很多高鈉、高普林或含花生的餐點剛好就在 600 大卡附近；\n"
        "而消融實驗 B3 拿掉臨床硬閘門後，就算熱量很準（91.8 kcal），還是會出現 13.33% 的違規。\n"
        "唯有 NutriAgent v2.6 用極小的 +7.3 kcal 誤差代價，把臨床與過敏違規雙雙壓到 0.00%，熱量 MAE 99.10 kcal，本地推論只要 0.47 毫秒。"
    ))

    # =========================================================
    # SLIDE 11: Cloud Deployment & Engineering QA (08:45 - 09:25)
    # =========================================================
    s11 = prs.slides.add_slide(blank)
    set_slide_bg(s11)
    add_header(s11, "10 / PRODUCTION & QUALITY ASSURANCE  (對應影片 14:42)", "雲端正式部署、自動化回歸測試與 OpenSpec 工程治理", "8:45–9:25", 11)

    add_card(s11, 0.6, 1.48, 5.85, 5.25, "☁️ 雲端正式環境與安全審查", [
        "正式站點：https://nutriagent-us.onrender.com（Render 美國奧勒岡機房，GitHub main 自動部署）",
        "API 金鑰零外洩：後端 .env 自動載入，通過 scripts/deploy_check.py 4 階段掃描，前端 HTML 與 Git 零金鑰暴露",
        "多模型自動備援：gemini-3.5-flash-lite 為主力，搭配多層備援與無網離線確定性降級引擎",
        "健康檢查端點：/healthz?probe=1 即時監控 Gemini 連線狀態"
    ], EMERALD)

    add_card(s11, 6.85, 1.48, 5.85, 5.25, "✅ 完整測試與 OpenSpec 規格治理", [
        "19 / 19 自動化單元測試全數通過（涵蓋高血壓、痛風、TFDA-11、Never-Relax、震動濾波、否定過濾、店家黑名單、健檢 OCR）",
        "OpenSpec 規格驅動開發：openspec/config.yaml (v2.6.0) ＋ 6 份基準規格 ＋ 9 個完整版本變更包 (v1.0 → v2.6)",
        "AI Agent 無縫交接：AGENTS.md、HANDOVER.md 與 2 套可重用 Workspace Skills",
        "完整繳交包：Live Demo＋GitHub＋15:37 YouTube 完整版（含 170 條 SRT 字幕）＋IEEE 雙欄論文草稿"
    ], SKY)

    add_notes(s11, (
        "【建議時間 8:45–9:25（40秒）｜對應影片 14:42】\n"
        "在工程品質上，NutriAgent 不只是跑在本機的作業，而是真正部署在 Render 美國奧勒岡的公開服務。\n"
        "每次推送前都會跑 4 階段起飛前審查 scripts/deploy_check.py，確保 19 項單元測試全過、前端與 Git 零 API Key 外洩；"
        "所有設計決策與版本演進都完整記錄在 OpenSpec v1.0 到 v2.6 規格庫中，隨時可重現、可稽核。"
    ))

    # =========================================================
    # SLIDE 12: Conclusion, Paper & Future Work (09:25 - 10:00)
    # =========================================================
    s12 = prs.slides.add_slide(blank)
    set_slide_bg(s12)
    add_header(s12, "11 / CONCLUSION & FUTURE WORK", "總結、研討會論文投稿準備與未來展望（Q&A）", "9:25–10:00", 12)

    add_card(s12, 0.6, 1.48, 5.85, 3.2, "🎯 本專題核心成果總結", [
        "驗證「確定性臨床硬閘門＋多模態 LLM」可兼顧 0.00% 醫療安全底線與自然對話體驗",
        "透過雙多模態 OCR 與 Google Places 單店直連，真正打通一般外食族日常使用最後一哩路",
        "已完成 IEEE 雙欄論文草稿（.docx / .tex），瞄準 ICEIB 2027 / IEEE ICCE-TW 2027 / ICIEQCIM 2027"
    ], EMERALD)

    add_card(s12, 6.85, 1.48, 5.85, 3.2, "🚀 未來擴充方向", [
        "將台灣外食營養資料庫由 23 道擴充至 200+ 真實連鎖餐點與 50 組合成臨床病歷",
        "導入 SQLite 長期個人偏好與對話記憶，支援跨週飲食追蹤",
        "展開 10–15 人實地工作週測試，量化實際採納率與 SUS 系統可用性分數"
    ], SKY)

    # Big CTA / Thank You bar
    cta = s12.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(5.0), Inches(12.1), Inches(1.75))
    cta.fill.solid()
    cta.fill.fore_color.rgb = CARD_BG
    cta.line.color.rgb = EMERALD
    cta.line.width = Pt(2)
    ctf = cta.text_frame
    ctf.word_wrap = True
    cp1 = ctf.paragraphs[0]
    cp1.alignment = PP_ALIGN.CENTER
    cp1.space_before = Pt(14)
    cr1 = cp1.add_run()
    cr1.text = "感謝聆聽！歡迎現場用手機試用 NutriAgent v2.6  |  Q & A"
    cr1.font.name = FONT_ZH
    cr1.font.size = Pt(22)
    cr1.font.bold = True
    cr1.font.color.rgb = EMERALD_LT

    cp2 = ctf.add_paragraph()
    cp2.alignment = PP_ALIGN.CENTER
    cp2.space_before = Pt(10)
    cr2 = cp2.add_run()
    cr2.text = "🌐 Live Demo: https://nutriagent-us.onrender.com    |    📺 YouTube: https://youtu.be/sO7iu-Y2WZA    |    💻 GitHub: https://github.com/hidegonzalez/NutriAgent"
    cr2.font.name = FONT_ZH
    cr2.font.size = Pt(12.5)
    cr2.font.color.rgb = TEXT_MAIN

    add_notes(s12, (
        "【建議時間 9:25–10:00（35秒）】\n"
        "總結來說，NutriAgent 證明了透過『確定性硬閘門與生成式 AI 解耦』，我們能在不犧牲 0% 安全底線的前提下，"
        "把健檢報告、穿戴手錶跟真實餐廳導航整合成一個手機打開就能用的外食決策助理。\n"
        "我們也已經將完整成果整理成 IEEE 雙欄研討會論文草稿，未來會進一步擴充到 200 道以上菜單並進行實地 SUS 使用者測試。\n"
        "以上是我們的報告，歡迎大家直接打開上方網址試用，也歡迎提問，謝謝！"
    ))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_path))
    print(f"Generated 12-slide 10-min PowerPoint deck: {output_path}")


if __name__ == "__main__":
    build_deck(Path(__file__).resolve().parent.parent / "NutriAgent_v2.6_10min_Presentation.pptx")
