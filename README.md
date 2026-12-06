# NutriAgent 智動食健 (v2.1)
## 結合多平台穿戴式 IoT、臨床營養硬規則、全台即時 LBS 與 Google Gemini API 之即時外食對談決策代理人
### A Real-Time Conversational Dietary Decision Agent Integrating Multi-Platform Wearable IoT, Clinical Nutrition Rules, Live Taiwan LBS, and Google Gemini API

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Gemini API](https://img.shields.io/badge/Google%20Gemini-3.5%20Flash%20Lite-4285F4.svg)](https://ai.google.dev/)
[![Flask](https://img.shields.io/badge/Flask-3.0%2B-green.svg)](https://flask.palletsprojects.com/)
[![OpenSpec](https://img.shields.io/badge/OpenSpec-v2.1%20Compliant-brightgreen.svg)]()
[![Live Demo](https://img.shields.io/badge/Render-Live%20Demo-46E3B7.svg)](https://nutriagent-ahgu.onrender.com)

> **線上即時體驗**：https://nutriagent-ahgu.onrender.com  
> **課程專題**：「物聯網應用與資料分析 (IoT Applications & Data Analysis)」期末專題  
> **核心範式**：`AI Agent + Domain Knowledge + Data Analytics + Real-World Application`  
> **AI Agent 交接支援**：本儲存庫遵循 **OpenSpec** 規格驅動開發，完整演進歷史皆收錄於 `openspec/changes/`，任何人類開發者或 AI Coding Agent 皆可透過 [`AGENTS.md`](AGENTS.md)、[`HANDOVER.md`](HANDOVER.md) 與 [`DEPLOY.md`](DEPLOY.md) 無縫接手。

---

## 📌 專題核心架構與創新 (Key Innovations — v2.1)

1. **安全與偏好解耦的雙層決策 (Safety-Preference Decoupling)**：
   - **第一層：確定性臨床與過敏原硬閘門 ([`src/clinical_rules.py`](src/clinical_rules.py))** — 依據 **2025 AHA/ACC 高血壓指引**（單餐鈉 $\le 700\text{ mg}$、禁油炸）、**ADA 2026 糖尿病照護標準**（禁高 GI、添加糖 $\le 5\text{ g}$）、**2020 ACR 痛風指引**（禁高普林）、**CKD 腎病變規則**（`eGFR < 60` 限鉀磷）及 **衛福部 TFDA 11 類強制過敏原** 進行 100% 零容忍篩選（`CVR = 0.0%`, `AVR = 0.0%`）。使用者可直接在側邊欄自由輸入自己的身高、體重與健檢紅字數值。
   - **第二層：Google Gemini API 語義對談引擎 ([`src/recommender.py`](src/recommender.py))** — 後端透過 `.env` / 雲端環境變數自動隱藏連線 `gemini-3.5-flash-lite`（含多模型自動備援），嚴格執行 `assert numbers_in(E) == db_values(R)` 數值一致性檢查，徹底杜絕 LLM 營養數值幻覺。
2. **6 大主流穿戴式健康平台統一串接與自動活動判定 ([`src/iot_pipeline.py`](src/iot_pipeline.py))**：
   - 統一整合 **Google Fit**、**Fitbit**、**Strava**、**Oura Ring**（OAuth 2.0 / Bearer API）以及 **Apple Health (Apple Watch)**、**Android Health Connect**（裝置端 Webhook `POST /api/wearable/push`）。
   - 所有來源統一通過跨感測器合理性檢查 (`plausibility_check`，識破行車震動假步數)、自動活動等級判定 (`classify_activity_level`)、Mifflin-St Jeor BMR + `0.65` 活動熱量阻尼與單餐 `900 kcal` 上限。
3. **GPS 自動定位、交通方式與全台灣即時 LBS 搜尋 ([`src/spatial_lbs.py`](src/spatial_lbs.py))**：
   - 自動抓取裝置 GPS 座標，支援使用者自選搜尋半徑（`0.5–10 km`）與交通方式（步行／騎車 YouBike／機車／開車）動態計算預估抵達時間；並整合 OpenStreetMap Overpass API 即時檢索全台灣任意座標周邊真實超商與餐飲門市。

---

## 🚀 快速啟動與驗證 (Quick Start)

```powershell
# 1. 安裝依賴套件
pip install -r requirements.txt

# 2. 複製環境範本並於 .env 填入 GEMINI_API_KEY（.env 已被 .gitignore 保護）
copy .env.example .env

# 3. 執行 4 階段起飛前安全與測試審查 (13/13 測試 + 金鑰外洩掃描)
python scripts/deploy_check.py

# 4. 執行客觀 KPI 基準評測 (CVR=0.0%, AVR=0.0%, MAE=113.13 kcal)
python benchmark.py

# 5. 啟動 ChatGPT 風格對談式網頁伺服器
python app.py
# 請開啟瀏覽器前往 http://127.0.0.1:5000
```

---

## 📚 專題核心文件與 OpenSpec 演進歷史

* **[`NutriAgent_Proposal.docx`](NutriAgent_Proposal.docx)** / **[`PROPOSAL.md`](PROPOSAL.md)**：完整期末專題提案書（含文獻回顧、三大核心深度探討、系統架構圖、流程圖與 Algorithm 1–3 Pseudocode）。
* **[`DESIGN.md`](DESIGN.md)** & **[`DEPLOY.md`](DEPLOY.md)**：系統架構設計與 GitHub + Render 免費雲端部署指南。
* **[`AGENTS.md`](AGENTS.md)** & **[`HANDOVER.md`](HANDOVER.md)**：AI 代理人協同開發憲章與跨電腦接手指南。
* **[`openspec/changes/`](openspec/changes/)**：完整 OpenSpec 規格驅動開發歷史（`proposal-nutriagent-v1` → `add-allergen-filtering` → `agentic-continuity-optimization` → `gemini-chat-agent-v2` → `v2.1-live-lbs-wearable-hub`）。
