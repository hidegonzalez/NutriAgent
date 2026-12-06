# OpenSpec Change Proposal: 手機版極簡體驗重製與小米/Google Fit 截圖辨識修復
Change ID: `v2.3-mobile-ux-and-vision-fix`

## 1. Why & Motivation
手機實測發現兩大嚴重問題：
1. **手機版面無法使用**：原本固定寬度 `360px` 側邊欄搭配 `overflow: hidden` 直接把聊天視窗擠出手機螢幕，且畫面充斥大量開發者與學術術語（Gemini 模型、`.env`、CVR/AVR、Algorithm 推理軌跡）。
2. **小米運動健康與 Google Fit 真實手機截圖辨識失敗**：手機高解析度截圖未壓縮（動輒 4–8 MB）導致上傳逾時，且部分 Gemini 端點在多模態圖片請求搭配 `responseMimeType: application/json` 易失敗，加上未清洗千分位逗號與中文單位（如 `"8,520 步"`、`"320 千卡"`）。

## 2. What (Delivered Changes)
1. **前端圖片自動壓縮 + 強健視覺 OCR (`src/recommender.py`, `app.py`)**：上傳前以 Canvas 自動縮放至最長邊 1024px JPEG，移除多模態 `responseMimeType` 衝突改用穩健 JSON 抽取與數值清洗，精準辨識小米運動健康（步數／千卡／大卡／次/分）、Google Fit、Apple 健康、Garmin 等繁簡中英文截圖。
2. **Mobile-First 極簡介面 (`app.py`)**：
   - 手機端預設全螢幕對話視窗，所有設定收進平滑滑出式抽屜（`⚙️ 設定`）。
   - 移除所有非使用者導向之工程／學術文字（Gemini 模型選單、`.env` 提示、CVR/AVR 標語、8 階段推理日誌、開發者 Token 文案），僅保留直覺的個人數值、過敏食材、穿戴同步（截圖辨識 / 快填步數 / Google Fit 帳號授權）與 GPS／交通／距離設定。
