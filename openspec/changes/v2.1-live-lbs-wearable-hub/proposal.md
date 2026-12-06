# OpenSpec Change Proposal: NutriAgent v2.1 全台即時 LBS、六大穿戴平台自動同步與雲端上線
Change ID: `v2.1-live-lbs-wearable-hub`

## 1. Why & Motivation
在完成 v2.0（Gemini 對談式介面與新版 Proposal 演算法同步）後，實際部署至雲端並進行真實使用者測試時，發現五項影響真實外食體驗的核心痛點：
1. **API Key 暴露與部署門檻**：前端輸入框容易在簡報／截圖時外洩金鑰，且舊版 `gemini-2.5-flash` 對新帳號已停用（HTTP 404）。
2. **固定範本人物與權重面板不貼近真實使用**：真實使用者需要輸入「自己的」身高體重與健檢紅字，而非從 5 位假設人物中挑選；側邊欄個人化權重數值對一般使用者造成介面干擾。
3. **跨縣市座標無資料與遞迴異常**：原型 14 筆資料集中於台大公館，使用者點擊 GPS 定位至其他縣市時，舊版 `radius_km < 3.0` 造成無限遞迴，且缺乏即時周邊店家檢索能力。
4. **交通工具與距離彈性不足**：外食族常依步行、騎車（YouBike）、機車或開車決定可接受距離與預估抵達時間。
5. **穿戴裝置需要手動下拉選擇活動等級且僅限單一平台**：應改為直接串接主流穿戴式健康平台（Google Fit、Apple Health、Android Health Connect、Fitbit、Strava、Oura Ring），自動讀取步數／熱量／心率並自動判定活動等級。

## 2. What (Delivered Changes)
1. **雲端安全自動連線與 Render 部署**：新增 `.env` 自動載入、`.env.example`、`render.yaml`、`Procfile`、`/healthz`、`scripts/deploy_check.py`，預設升級至 `gemini-3.5-flash-lite` 並附多模型自動備援，前端隱藏 API Key 輸入框。
2. **使用者自訂健檢表單**：移除固定 Profile 下拉與個人化權重 UI，新增即時 BMI 與紅字臨床規則徽章互動表單，後端 `build_profile_from_request()` 向下相容 `profile_id`。
3. **GPS + 搜尋距離 + 交通方式 + 全台即時 LBS 搜尋**：修復 `radius_km < 2.5` 遞迴漏洞，實作 OpenStreetMap Overpass API 即時全台周邊門市搜尋與反向地理編碼備援，新增 3 道無過敏原／低碳低油超商鮮食與 4 種交通方式 ETA 計算。
4. **6 大主流穿戴健康平台統一串接**：於 `src/iot_pipeline.py` 與 `app.py` 實作統一 OAuth 2.0 授權（Google Fit / Fitbit / Strava / Oura）與裝置端 Webhook 推送（Apple Health iOS 捷徑 / Android Health Connect），所有資料統一通過 `plausibility_check()` 與 `classify_activity_level()` 自動判斷活動等級。
