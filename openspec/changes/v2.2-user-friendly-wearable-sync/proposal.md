# OpenSpec Change Proposal: 一般使用者友善穿戴同步 (Gemini Vision 截圖辨識 + 快速輸入)
Change ID: `v2.2-user-friendly-wearable-sync`

## 1. Why & Motivation
一般外食使用者（及非開發者評審）無法自行申請 OAuth Access Token 或設定 iOS 捷徑 Webhook。若主畫面只顯示 Token 輸入框，會造成極高的使用門檻。

## 2. What (Proposed Solution)
1. **📸 健康 App 截圖自動辨識 (`POST /api/wearable/screenshot`)**：
   - 使用者直接上傳手機健康 App（Apple 健康、Google Fit、Garmin、小米、Samsung Health、Fitbit、Strava 等任何截圖），後端透過 Google Gemini 多模態視覺 API (`inlineData`) 自動抽取 `step_count`、`active_calories_kcal`、`heart_rate_avg_bpm` 與來源 App 名稱，接著通過 `plausibility_check()` 與 `classify_activity_level()` 自動判斷活動等級。
2. **⌨️ 看手錶直接輸入今日步數 (`POST /api/wearable/manual`)**：
   - 僅需填今日步數（活動熱量與心率留空則依步數自動推算），一鍵套用並自動判定活動等級與動態 TDEE。
3. **⚙️ 進階開發者連動摺疊**：
   - 將 OAuth 2.0 Token 與 Webhook 技術細節收折至「⚙️ 進階：雲端 OAuth / 捷徑 Webhook」，保持主介面簡潔直覺。
