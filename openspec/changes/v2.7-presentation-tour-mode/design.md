# Technical Design: v2.7 Presentation Tour Mode

## Architecture
Pure frontend addition inside `HTML_TEMPLATE` plus one Python constant. No backend route or algorithm changes.

```
/?tour=1  or  🎓 導覽 button
  -> startTour()
       -> for each step: resolve target selector -> (mobile) open/close drawer
          -> scrollIntoView -> position spotlight (box-shadow cutout) + tooltip card
       -> 套用範例 -> fill inputs -> call existing handlers
       -> gallery click -> chatInput.value = q -> sendChatMessage() -> wait for reply -> next step
  -> endTour() removes overlay, keeps the demo values for live demonstration
```

## Demo Persona (used by every 套用範例)
| Field | Value | Visible effect |
| --- | --- | --- |
| 性別／年齡／身高／體重 | 男、52、172 cm、80 kg | BMI 27.0 badge |
| 血壓 | 145 / 92 mmHg | 高血壓紅字規則 |
| 尿酸 | 7.8 mg/dL | 高尿酸（痛風）紅字規則 |
| 過敏 | 花生、蝦／蟹 | checkboxes ticked |
| 今日運動量 | 15,000 步、心率 65 | 判定為行車震動，活動量降為久坐 |
| 位置與交通 | 台大公館（示範位置）、YouBike 2.5 km、不推薦超商 | summary chip updates; GPS no longer overrides until 重新定位 |

## Tour Steps
| # | Target | Example shown |
| --- | --- | --- |
| 1 | (center) | 一句話說明情境：血壓偏高、對花生過敏，中午站在公館便當店門口 |
| 2 | 健檢數值卡 | 套用範例 → 出現高血壓、痛風紅字 |
| 3 | 健檢報告上傳鈕 | 拍紙本健檢報告或健康存摺截圖，自動帶入欄位（需 Gemini 金鑰） |
| 4 | 過敏食材卡 | 套用範例 → 勾花生、蝦蟹；含別名的餐點也會被排除 |
| 5 | 今日運動量卡 | 套用範例 → 15,000 步但心率 65，判定為行車震動，改以 2,500 步計算 |
| 6 | 位置與交通卡 | 套用範例 → 台大公館、YouBike 2.5 km、不推薦超商 |
| 7 | 狀態列 | 建議熱量隨運動量與餐次變動 |
| 8 | 輸入框 | 問題範例庫（三組） |
| 9 | 對話串 | 營養數字只來自資料庫；按地圖按鈕直接導航 |
| 10 | (center) | 結束，可重新導覽 |

## Example Question Gallery (`TOUR_EXAMPLE_PROMPTS`)
Each entry: `{group, text, expect}`; `expect` drives the unit test.

- 常用問法
  - 中午在公館，想吃清爽的便當 → recommend, 3 results
  - 剛重訓完很餓，想吃高蛋白的晚餐 → activity preset high_active, dinner budget
  - 不要超商，想找餐廳坐下來吃 → convenience stores excluded
  - 人在信義區 101 附近，午餐吃什麼？ → location switched
- 你可能沒想到可以這樣問
  - 排骨便當為什麼不能吃？ → gate explanation (`攔截原因`)
  - 海鮮粥能吃嗎？ → gate explanation
  - 今天整天坐在圖書館沒動，晚餐吃什麼比較好？ → sedentary, lower budget
  - 我對海鮮、牛奶、大豆、小麥、芝麻都過敏，還有東西能吃嗎？ → all five allergens detected, still returns safe meals (蛋 omitted: the rule-based parser only matches 蛋過敏／不吃蛋)
- 拿到推薦之後可以這樣回 (disabled until a recommendation exists; also shown on the result step)
  - 太油了，換清淡一點 → feedback too_oily, weights updated
  - 還有別的嗎 → feedback skip
  - 就吃這個 → accept, Google Maps button

All 11 were verified offline (no API keys) against the current `/api/chat` before this proposal.

## Implementation Notes
- Mobile: form steps open the drawer; the card becomes a bottom sheet, and after 套用範例 the visible effect (rule badges, plausibility note, exclude checkbox) is scrolled above the sheet.
- Result step scrolls the reply to its start and docks the card bottom-left on desktop so the reply stays readable.
- `<= 420px`: the top-bar title is hidden so the extra 🎓 導覽 button keeps the bar on one line.

## Constraints
- Overlay `z-index` above drawer; tooltip clamps inside viewport; recomputes on resize/scroll.
- No layout shift when tour is inactive (all tour DOM created on start, removed on end).
- Works without Gemini/Places keys (Invariant 4).
