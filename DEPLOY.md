# NutriAgent 雲端部署指南 (GitHub + Render 免費上線)

本文件說明如何將 **NutriAgent v2.0**（Python Flask 後端 + 確定性臨床硬閘門 + Google Gemini API 自動隱藏連線）安全推送到 GitHub，並在 **Render** 上免費部署成公開 HTTPS 網址。

---

## 🚦 步驟 1：執行起飛前安全與金鑰外洩檢查

在每次推送程式碼到 GitHub 之前，請先執行：
```powershell
python scripts/deploy_check.py
```
確認輸出 **`ALL CHECKS PASSED`**（確保 `.env` 沒被 Git 追蹤、無硬編碼 API Key、9/9 測試與 `/healthz` 全數通過）。

---

## 📦 步驟 2：推送專案至 GitHub

1. 前往 [https://github.com/new](https://github.com/new) 建立一個新的 Repository（例如命名為 `NutriAgent`，設為 **Public**，**不要**勾選 Add README / .gitignore）。
2. 複製該 Repo 的 HTTPS 網址（例如 `https://github.com/你的帳號/NutriAgent.git`）。
3. 在本機專案目錄執行：
   ```powershell
   git add .
   git commit -m "feat: NutriAgent v2.0 Gemini conversational agent & Render deploy ready"
   git branch -M main
   git remote add origin https://github.com/你的帳號/NutriAgent.git
   git push -u origin main
   ```
   > 🔒 **安心確認**：本機的 `.env` 已被 `.gitignore` 排除，絕對不會被推到 GitHub 上。

---

## ☁️ 步驟 3：在 Render 一鍵免費部署（自動讀取 `render.yaml`）

1. 前往 [https://dashboard.render.com/](https://dashboard.render.com/) 並使用 **GitHub 帳號登入**。
2. 點選右上角 **New +** → 選擇 **Blueprint**（或選擇 **Web Service** 並連接剛剛的 `NutriAgent` Repo）。
3. 選擇你的 `NutriAgent` Repository，Render 會自動偵測專案根目錄的 [`render.yaml`](render.yaml)：
   - **Runtime**: Python (`3.11.11`)
   - **Build Command**: `pip install --upgrade pip && pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --timeout 60`
   - **Health Check Path**: `/healthz`
4. 在環境變數欄位 **`GEMINI_API_KEY`** 貼上你的 Google Gemini API Key（`AQ....`），`GEMINI_MODEL` 預設已填好 `gemini-3.5-flash-lite`。
5. 點擊 **Apply / Create Web Service**，等候約 1–2 分鐘建置完成！

---

## ✅ 步驟 4：驗證公開網址

建置完成後，Render 會給你一個公開 HTTPS 網址（例如 `https://nutriagent.onrender.com`）：
1. 開啟 `https://你的網址/healthz`，應回傳：
   ```json
   {"gemini_configured": true, "gemini_model": "gemini-3.5-flash-lite", "status": "ok", "service": "NutriAgent"}
   ```
2. 開啟首頁 `https://你的網址/`，左側邊欄顯示 **`🟢 Gemini 已自動連線`** 且完全不暴露 API Key，即可直接把網址分享給老師與同學測試！

> 💡 **免費方案小提醒**：Render Free Tier 閒置 15 分鐘後會自動休眠，下次開啟第一個請求約需等待 20–40 秒喚醒（Cold Start）；課堂簡報 Demo 前 1 分鐘先點開網址熱機即可秒回應！
