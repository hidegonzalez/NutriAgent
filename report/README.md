# 專案解析報告與資訊圖表

期末繳交項目「report：專案解析＋資訊圖表」的成品與產生腳本。

## 成品（`report/output/`）

| 檔案 | 內容 |
| :--- | :--- |
| `NutriAgent_專案解析報告.docx` | 書面報告。章節依期末交付清單：問題 → 需求 → 架構 → 元件 → 資料流 → 資料 → AI 與分析 → 領域知識 → 演算法 → 實作對照 → 部署 → 執行方式 → 實驗結果 → 結論與限制 |
| `NutriAgent_資訊圖表.pdf`、`.png` | A4 直式單頁資訊圖表；PNG 約 300 dpi（2481 × 3509 px） |
| `figures/architecture.png`、`flowchart.png` | 報告中的系統架構圖（①–⑧）與流程圖 |
| `metrics.json` | 報告與資訊圖表引用的所有數字 |

打開 Word 檔時若詢問是否更新欄位，選「是」，目錄才會出現頁碼。

## 重新產生

```bash
python report/build_all.py
```

依序執行：

1. `build_metrics.py`：強制離線（不呼叫 Gemini），重跑 `experiments.py`、`benchmark.py` 與 `tests/test_agent.py`，數字寫入 `metrics.json`。
2. `build_figures.py`：以 SVG 繪製架構圖與流程圖，用 Chrome 轉成 PNG。
3. `build_report.py`：用 python-docx 產生 Word 報告，數字全部從 `metrics.json` 帶入。
4. `infographic/build_infographic.py`：把數字填進 `infographic/template.html`，用 Chrome 輸出 PDF 與 PNG。

需要 Google Chrome 或 Chromium；找不到時可用環境變數 `CHROME_PATH` 指定。延遲數字每次執行會有些微差異，其餘數字固定。
