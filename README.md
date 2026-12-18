# NutriAgent 智動食健 (v2.6)
## 結合穿戴式 IoT、健檢與運動截圖 OCR、臨床營養硬閘門、Google Maps 單店直連 LBS 與 Google Gemini API 之即時外食對談決策代理人
### A Deterministic-Guarded Conversational Dietary Decision Agent Integrating Wearable IoT Telemetry, Multimodal Report OCR, and Live Spatial LBS

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Gemini API](https://img.shields.io/badge/Google%20Gemini-3.5%20Flash%20Lite-4285F4.svg)](https://ai.google.dev/)
[![Flask](https://img.shields.io/badge/Flask-3.0%2B-green.svg)](https://flask.palletsprojects.com/)
[![OpenSpec](https://img.shields.io/badge/OpenSpec-v2.6%20Compliant-brightgreen.svg)](openspec/config.yaml)
[![Live Demo](https://img.shields.io/badge/Render-Live%20Demo-46E3B7.svg)](https://nutriagent-us.onrender.com)
[![YouTube Demo](https://img.shields.io/badge/YouTube-v2.6%20Full%20Demo%20(15:37)-FF0000.svg)](https://youtu.be/sO7iu-Y2WZA)

> **🌐 線上即時體驗 (Live Demo Site)**：https://nutriagent-us.onrender.com  
> **📺 專題展示影片 (YouTube)**：**[v2.6 完整實戰與迭代改良版 (15:37)](https://youtu.be/sO7iu-Y2WZA)** ｜ [前作 v2.0 概念完整版](https://youtu.be/l5edXaSCi_M) ｜ [改版對照與時間軸 (`docs/YOUTUBE_DEMO_SCRIPT.md`)](docs/YOUTUBE_DEMO_SCRIPT.md)  
> **📄 研討會論文草稿 (IEEE Style — ICEIB 2027 / IEEE ICCE-TW 2027 / ICIEQCIM 2027)**：[Word 雙欄版 (`paper/NutriAgent_IEEE_Conference_Draft.docx`)](paper/NutriAgent_IEEE_Conference_Draft.docx) ｜ [LaTeX IEEEtran 原始碼 (`paper/NutriAgent_IEEE_Conference_Draft.tex`)](paper/NutriAgent_IEEE_Conference_Draft.tex)  
> **📚 課程專題**：「物聯網應用與資料分析 (IoT Applications & Data Analysis)」期末專題  

---

## 📌 核心架構與創新 (Key Innovations — v2.6)

1. **安全與偏好解耦的雙層決策 (Safety-Preference Decoupling)**：
   - **第一層：確定性臨床與過敏原硬閘門 ([`src/clinical_rules.py`](src/clinical_rules.py))** — 依據 **2025 AHA/ACC 高血壓指引**（單餐鈉 ≤ 700 mg、禁油炸）、**ADA 2026 糖尿病照護標準**（禁高 GI、添加糖 ≤ 5 g）、**2020 ACR 痛風指引**（禁高普林）、**LDL-C**、**KDIGO CKD**（`eGFR < 60` 限鉀磷）及 **衛福部 TFDA 11 類強制過敏原** 進行 100% 零容忍篩選（`CVR = 0.00%`, `AVR = 0.00%`）。安全池為空時絕不放寬規則，改回報 `no_compliant_meal` 與 `order_tips`。
   - **第二層：Google Gemini API 語義對談引擎 ([`src/recommender.py`](src/recommender.py))** — 透過 `gemini-3.5-flash-lite`（含多模型自動備援）結合線上情境式拉霸偏好與否定句硬過濾（如「不要超商」跨 Multi-Worker Cookie Session 記憶），並通過 `assert numbers_in(E) == db_values(R)` 嚴格杜絕營養數值幻覺。
2. **雙多模態視覺 OCR — 零門檻匯入健檢報告與穿戴運動數據**：
   - **健檢報告／健康存摺 OCR (`POST /api/health/ocr`)**：拍照或上傳健檢圖片即可自動填入性別、年齡、身高、體重、血壓、空腹血糖、尿酸、LDL、eGFR 與過敏原（線上實測 **11/11 欄位 100% 命中**），經生理範圍消毒器防呆並即時點亮紅字規則標籤。
   - **穿戴運動截圖 OCR (`POST /api/wearable/screenshot`)＋6 平台穿戴中心 ([`src/iot_pipeline.py`](src/iot_pipeline.py))**：免複雜 OAuth，直接上傳小米運動健康、Google Fit、Apple 健康截圖即自動辨識步數與活動大卡（自動扣除 Google Fit 首頁總熱量內之基礎代謝），搭配跨感測器行車震動過濾、`0.65` 動態 TDEE 阻尼與單餐 `900 kcal` 上限。
3. **全台即時 Google Maps Places 單店直連 LBS ([`src/spatial_lbs.py`](src/spatial_lbs.py))**：
   - 結合瀏覽器 GPS、4 種交通方式（步行／騎車／機車／開車）與自選半徑（`0.5–10 km`），透過 **Google Maps Places API (New) 平行分類文字搜尋**（30 分鐘空間快取＋嚴格店家黑名單，封鎖肉包店、永和豆漿、炸雞等誤配），讓點擊 **「🗺️ 選這個・導航」** 直接開啟該真實店家的 Google 地圖專屬頁（`googleMapsUri`）且不重複推薦。

---

## 📊 基準線與消融實驗成果 (`experiments.py`)

於 5 組臨床族群 × 3 種穿戴活動情境（共 45 次餐點推薦，23 道台灣外食資料庫）之自動化評測結果：

| 方法 (Method) | 臨床違規率 CVR (%) | 過敏違規率 AVR (%) | 熱量誤差 MAE (kcal) | 平均延遲 (ms) |
| :--- | :---: | :---: | :---: | :---: |
| **B1 (最近距離基準)** | 13.33% | 13.33% | 225.74 | 0.01 |
| **B2 (靜態 600 kcal 規則)** | 33.33% | 26.67% | 140.87 | <0.01 |
| **B3 (消融實驗：移除臨床硬閘門)** | 13.33% | 13.33% | 91.80 | 0.26 |
| **NutriAgent (v2.6 完整系統)** | **0.00%** | **0.00%** | **99.10** | **0.47** |

---

## 🚀 快速啟動與驗證 (Quick Start)

```powershell
# 1. 安裝依賴套件
pip install -r requirements.txt

# 2. 複製環境範本並於 .env 填入 GEMINI_API_KEY 與選填 GOOGLE_MAPS_API_KEY
copy .env.example .env

# 3. 執行 4 階段起飛前安全與測試審查 (19/19 單元測試 + 金鑰外洩掃描)
python scripts/deploy_check.py

# 4. 執行基準線與消融實驗 / 客觀 KPI 評測
python experiments.py
python benchmark.py

# 5. 啟動 Mobile-First ChatGPT 風格網頁伺服器
python app.py
# 開啟瀏覽器前往 http://127.0.0.1:5000
```

---

## 📚 專題核心文件與 OpenSpec 演進歷史

* **[`NutriAgent_v2.6_10min_Presentation.pptx`](NutriAgent_v2.6_10min_Presentation.pptx)**：對應 YouTube 影片（`https://youtu.be/sO7iu-Y2WZA`）之 12 頁 10 分鐘口頭報告簡報（每頁皆含逐頁計時講者備忘錄）。
* **[`paper/NutriAgent_IEEE_Conference_Draft.docx`](paper/NutriAgent_IEEE_Conference_Draft.docx)** / **[`.tex`](paper/NutriAgent_IEEE_Conference_Draft.tex)**：IEEE 雙欄國際研討會論文草稿（適用 ICEIB 2027 / IEEE ICCE-TW 2027 / ICIEQCIM 2027）。
* **[`docs/YOUTUBE_DEMO_SCRIPT.md`](docs/YOUTUBE_DEMO_SCRIPT.md)**：從原影片 (`youtu.be/l5edXaSCi_M`) 升級至 v2.6 的完整改版對照表、新版 5 分鐘實機錄影腳本與 YouTube 資訊欄文案。
* **[`NutriAgent_Proposal.docx`](NutriAgent_Proposal.docx)** / **[`PROPOSAL.md`](PROPOSAL.md)** & **[`DESIGN.md`](DESIGN.md)**：原始專題提案書與系統架構設計。
* **[`AGENTS.md`](AGENTS.md)** & **[`HANDOVER.md`](HANDOVER.md)**：AI 代理人協同開發憲章與跨機接手指南。
* **[`docs/CONVERSATION_HISTORY.md`](docs/CONVERSATION_HISTORY.md)**：從 `v1.0 → v2.8` 完整 51 輪 AI 協作開發歷史對話紀錄（已自動遮罩所有 API 金鑰與隱私資訊）。
* **[`openspec/changes/`](openspec/changes/)**：完整 OpenSpec 規格驅動演進紀錄（`v1.0` → `v1.1` → `v1.2` → `v2.0` → `v2.1` → `v2.2` → `v2.3` → `v2.4` → `v2.5` → `v2.6` → `v2.7` → `v2.8`）。
