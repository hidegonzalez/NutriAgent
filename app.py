"""
NutriAgent - ChatGPT-Style Conversational AI Agent Web Interface
Module: app.py
Description: Interactive conversational web application powered by Flask & Google Gemini API.
Combines multi-turn natural language dialogue with real-time wearable IoT telemetry,
deterministic clinical & TFDA-11 allergen hard-constraint gating, spatial LBS retrieval,
and online preference adaptation.
"""

import os
import json
import base64
import urllib.parse
import urllib.request
from pathlib import Path
from flask import Flask, render_template_string, request, jsonify, session, redirect
from src.agent import NutriAgent
from src.recommender import load_local_env

# Automatically load GEMINI_API_KEY, GEMINI_MODEL & optional wearable OAuth creds from local .env
load_local_env()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "nutriagent-session-secret-v2")
agent = NutriAgent(api_key=os.environ.get("GEMINI_API_KEY", ""))

# In-memory store for latest on-device webhook pushes (Apple Health / Android Health Connect)
LATEST_DEVICE_PUSH: dict = {}

BASE_DIR = Path(__file__).resolve().parent
PROFILES_PATH = BASE_DIR / "data" / "sample_health_reports.json"

with open(PROFILES_PATH, "r", encoding="utf-8") as f:
    PROFILES_DATA = json.load(f)
    PROFILES = {p["profile_id"]: p for p in PROFILES_DATA}

HTML_TEMPLATE = r"""
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>NutriAgent 智動食健 — Gemini 臨床營養與穿戴 IoT 對談式決策代理人</title>
    <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;500;700;900&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-main: #0b0f19;
            --bg-sidebar: #111827;
            --bg-card: rgba(30, 41, 59, 0.75);
            --bg-user-msg: #059669;
            --bg-agent-msg: rgba(30, 41, 59, 0.85);
            --border-color: rgba(255, 255, 255, 0.1);
            --primary: #10b981;
            --primary-hover: #059669;
            --accent: #38bdf8;
            --warning: #f59e0b;
            --danger: #ef4444;
            --text-main: #f8fafc;
            --text-sub: #94a3b8;
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            font-family: 'Noto Sans TC', -apple-system, BlinkMacSystemFont, sans-serif;
        }

        body {
            background-color: var(--bg-main);
            color: var(--text-main);
            height: 100vh;
            display: flex;
            overflow: hidden;
        }

        /* Left Sidebar (ChatGPT Style) */
        .sidebar {
            width: 360px;
            min-width: 360px;
            background-color: var(--bg-sidebar);
            border-right: 1px solid var(--border-color);
            display: flex;
            flex-direction: column;
            height: 100vh;
            overflow-y: auto;
            padding: 16px;
            gap: 14px;
        }

        .sidebar::-webkit-scrollbar, .chat-stream::-webkit-scrollbar {
            width: 6px;
        }
        .sidebar::-webkit-scrollbar-thumb, .chat-stream::-webkit-scrollbar-thumb {
            background: rgba(255, 255, 255, 0.15);
            border-radius: 3px;
        }

        .brand-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding-bottom: 12px;
            border-bottom: 1px solid var(--border-color);
        }

        .brand-logo {
            font-size: 20px;
            font-weight: 900;
            background: linear-gradient(90deg, #34d399, #38bdf8);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .btn-new-chat {
            background: rgba(16, 185, 129, 0.15);
            border: 1px solid var(--primary);
            color: #6ee7b7;
            font-size: 12px;
            font-weight: 600;
            padding: 6px 12px;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.2s;
        }

        .btn-new-chat:hover {
            background: var(--primary);
            color: #fff;
        }

        .side-card {
            background: rgba(15, 23, 42, 0.7);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 12px;
        }

        .side-title {
            font-size: 13px;
            font-weight: 700;
            color: #e2e8f0;
            margin-bottom: 8px;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }

        .form-row {
            margin-bottom: 8px;
        }
        .form-row:last-child {
            margin-bottom: 0;
        }

        label {
            display: block;
            font-size: 11px;
            font-weight: 600;
            color: var(--text-sub);
            margin-bottom: 4px;
        }

        select, input[type="password"], input[type="text"], input[type="number"] {
            width: 100%;
            padding: 7px 9px;
            background: rgba(9, 13, 22, 0.9);
            border: 1px solid var(--border-color);
            border-radius: 7px;
            color: #fff;
            font-size: 12.5px;
            outline: none;
            font-family: 'JetBrains Mono', 'Noto Sans TC', sans-serif;
        }

        select:focus, input:focus {
            border-color: var(--primary);
        }

        input.input-alert {
            border-color: rgba(248, 113, 113, 0.85) !important;
            color: #fca5a5;
        }

        .input-grid-2 {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 6px;
        }

        .input-grid-3 {
            display: grid;
            grid-template-columns: 1fr 1fr 1fr;
            gap: 6px;
        }

        .rule-badges-wrap {
            display: flex;
            flex-wrap: wrap;
            gap: 5px;
            margin-top: 8px;
        }

        .rule-badge {
            font-size: 10.5px;
            padding: 3px 7px;
            border-radius: 6px;
            font-weight: 600;
        }
        .rule-badge-danger {
            background: rgba(239, 68, 68, 0.16);
            border: 1px solid rgba(248, 113, 113, 0.45);
            color: #fca5a5;
        }
        .rule-badge-safe {
            background: rgba(16, 185, 129, 0.14);
            border: 1px solid rgba(52, 211, 153, 0.35);
            color: #6ee7b7;
        }

        .api-key-group {
            display: flex;
            gap: 6px;
        }

        .btn-save-key {
            background: var(--accent);
            color: #0f172a;
            border: none;
            border-radius: 7px;
            padding: 0 12px;
            font-size: 12px;
            font-weight: 700;
            cursor: pointer;
            white-space: nowrap;
        }

        .status-pill {
            font-size: 11px;
            padding: 2px 8px;
            border-radius: 999px;
            font-family: 'JetBrains Mono', monospace;
        }
        .status-online {
            background: rgba(16, 185, 129, 0.2);
            color: #34d399;
            border: 1px solid rgba(16, 185, 129, 0.4);
        }
        .status-local {
            background: rgba(56, 189, 248, 0.15);
            color: #7dd3fc;
            border: 1px solid rgba(56, 189, 248, 0.35);
        }

        .metrics-mini {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 6px;
            margin-top: 8px;
        }

        .metric-chip {
            background: rgba(30, 41, 59, 0.6);
            padding: 5px 8px;
            border-radius: 6px;
            font-size: 11px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .val-danger { color: #f87171; font-weight: 700; font-family: 'JetBrains Mono', monospace; }
        .val-warning { color: #fbbf24; font-weight: 700; font-family: 'JetBrains Mono', monospace; }
        .val-safe { color: #34d399; font-weight: 600; font-family: 'JetBrains Mono', monospace; }

        .allergen-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 5px;
            max-height: 155px;
            overflow-y: auto;
            padding-right: 2px;
        }

        .allergen-item {
            display: flex;
            align-items: center;
            gap: 5px;
            font-size: 11.5px;
            color: #cbd5e1;
            background: rgba(30, 41, 59, 0.5);
            padding: 5px 7px;
            border-radius: 5px;
            cursor: pointer;
            margin: 0;
        }

        .allergen-item input {
            accent-color: var(--danger);
        }

        .weights-strip {
            display: flex;
            gap: 6px;
            margin-top: 6px;
        }

        .weight-box {
            flex: 1;
            background: rgba(30, 41, 59, 0.6);
            border-radius: 6px;
            padding: 6px;
            text-align: center;
        }

        .weight-box .lbl { font-size: 10px; color: var(--text-sub); }
        .weight-box .val { font-size: 13px; font-weight: 700; color: var(--accent); font-family: 'JetBrains Mono', monospace; }

        /* Main Chat Area */
        .main-pane {
            flex: 1;
            display: flex;
            flex-direction: column;
            height: 100vh;
            background: radial-gradient(circle at top right, #131c31 0%, #0b0f19 65%);
        }

        /* Top Telemetry Bar */
        .top-bar {
            height: 58px;
            border-bottom: 1px solid var(--border-color);
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 24px;
            background: rgba(17, 24, 39, 0.8);
            backdrop-filter: blur(10px);
        }

        .top-stats {
            display: flex;
            gap: 20px;
            align-items: center;
        }

        .top-stat-item {
            font-size: 12.5px;
            color: var(--text-sub);
            display: flex;
            align-items: center;
            gap: 6px;
        }

        .top-stat-item strong {
            color: #f8fafc;
            font-family: 'JetBrains Mono', monospace;
            font-size: 14px;
        }

        /* Chat Stream */
        .chat-stream {
            flex: 1;
            overflow-y: auto;
            padding: 24px 10%;
            display: flex;
            flex-direction: column;
            gap: 20px;
        }

        @media (max-width: 1100px) {
            .chat-stream { padding: 20px 24px; }
            .sidebar { width: 300px; min-width: 300px; }
        }

        .msg-row {
            display: flex;
            gap: 14px;
            align-items: flex-start;
            animation: fadeIn 0.25s ease;
        }

        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(6px); }
            to { opacity: 1; transform: translateY(0); }
        }

        .msg-row.user {
            flex-direction: row-reverse;
        }

        .avatar {
            width: 36px;
            height: 36px;
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 18px;
            flex-shrink: 0;
        }

        .avatar.agent {
            background: linear-gradient(135deg, #10b981, #0284c7);
            box-shadow: 0 4px 12px rgba(16, 185, 129, 0.3);
        }

        .avatar.user {
            background: #334155;
        }

        .msg-bubble {
            max-width: 82%;
            padding: 16px 20px;
            border-radius: 16px;
            font-size: 14.5px;
            line-height: 1.65;
        }

        .msg-row.user .msg-bubble {
            background: linear-gradient(135deg, #059669, #047857);
            color: #fff;
            border-top-right-radius: 4px;
        }

        .msg-row.agent .msg-bubble {
            background: var(--bg-agent-msg);
            border: 1px solid var(--border-color);
            color: var(--text-main);
            border-top-left-radius: 4px;
            width: 100%;
        }

        /* Reasoning Trace Accordion */
        details.trace-box {
            background: rgba(15, 23, 42, 0.75);
            border: 1px solid rgba(56, 189, 248, 0.25);
            border-radius: 10px;
            padding: 8px 12px;
            margin-bottom: 14px;
            font-size: 12px;
            color: #93c5fd;
        }

        details.trace-box summary {
            cursor: pointer;
            font-weight: 700;
            user-select: none;
            outline: none;
        }

        .trace-step {
            margin-top: 6px;
            padding-left: 10px;
            border-left: 2px solid #38bdf8;
            color: #cbd5e1;
            line-height: 1.5;
        }

        /* Prompt Suggestion Chips */
        .chips-wrap {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 14px;
        }

        .prompt-chip {
            background: rgba(30, 41, 59, 0.9);
            border: 1px solid rgba(56, 189, 248, 0.3);
            color: #e2e8f0;
            padding: 8px 14px;
            border-radius: 999px;
            font-size: 12.5px;
            cursor: pointer;
            transition: all 0.2s;
        }

        .prompt-chip:hover {
            background: rgba(16, 185, 129, 0.2);
            border-color: var(--primary);
            color: #fff;
            transform: translateY(-1px);
        }

        /* Embedded Meal Cards inside Chat Bubble */
        .chat-cards-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
            gap: 12px;
            margin-top: 16px;
        }

        .chat-meal-card {
            background: rgba(15, 23, 42, 0.85);
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 12px;
            padding: 14px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            transition: border-color 0.2s;
        }

        .chat-meal-card:hover {
            border-color: var(--accent);
        }

        .card-badge-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 6px;
        }

        .rank-tag {
            font-size: 11px;
            font-weight: 700;
            padding: 2px 8px;
            border-radius: 5px;
            font-family: 'JetBrains Mono', monospace;
            background: #0284c7;
            color: #fff;
        }
        .rank-1 { background: linear-gradient(135deg, #10b981, #059669); }
        .rank-2 { background: linear-gradient(135deg, #0284c7, #0369a1); }
        .rank-3 { background: linear-gradient(135deg, #6366f1, #4f46e5); }

        .nutri-mini-grid {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 4px;
            background: rgba(30, 41, 59, 0.6);
            padding: 8px;
            border-radius: 8px;
            margin: 10px 0;
            text-align: center;
        }

        .nutri-mini-grid .n-lbl { font-size: 10px; color: var(--text-sub); }
        .nutri-mini-grid .n-val { font-size: 12.5px; font-weight: 700; font-family: 'JetBrains Mono', monospace; color: #f8fafc; }

        .card-btn-row {
            display: flex;
            gap: 6px;
            margin-top: 10px;
        }

        .card-btn {
            flex: 1;
            padding: 6px 8px;
            font-size: 11.5px;
            font-weight: 600;
            border-radius: 6px;
            cursor: pointer;
            border: 1px solid transparent;
            transition: all 0.15s;
        }
        .c-accept { background: rgba(16, 185, 129, 0.2); border-color: var(--primary); color: #6ee7b7; }
        .c-accept:hover { background: var(--primary); color: #fff; }
        .c-oily { background: rgba(239, 68, 68, 0.15); border-color: rgba(239, 68, 68, 0.4); color: #fca5a5; }
        .c-oily:hover { background: var(--danger); color: #fff; }
        .c-skip { background: rgba(148, 163, 184, 0.15); border-color: rgba(148, 163, 184, 0.3); color: #cbd5e1; }
        .c-skip:hover { background: #475569; color: #fff; }

        /* Chat Input Dock */
        .input-dock {
            padding: 16px 10% 20px;
            background: linear-gradient(180deg, transparent 0%, rgba(11, 15, 25, 0.95) 30%);
        }

        @media (max-width: 1100px) {
            .input-dock { padding: 12px 24px 16px; }
        }

        .input-box-wrapper {
            background: rgba(30, 41, 59, 0.9);
            border: 1px solid rgba(255, 255, 255, 0.18);
            border-radius: 14px;
            padding: 10px 14px;
            display: flex;
            align-items: center;
            gap: 10px;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
        }

        .input-box-wrapper:focus-within {
            border-color: var(--primary);
        }

        textarea#chatInput {
            flex: 1;
            background: transparent;
            border: none;
            color: #fff;
            font-size: 14.5px;
            resize: none;
            outline: none;
            max-height: 110px;
            line-height: 1.5;
        }

        .btn-send {
            background: linear-gradient(135deg, var(--primary), var(--primary-hover));
            color: #fff;
            border: none;
            width: 40px;
            height: 40px;
            border-radius: 10px;
            font-size: 16px;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
            transition: transform 0.15s;
        }

        .btn-send:hover {
            transform: scale(1.05);
        }

        .disclaimer-foot {
            text-align: center;
            font-size: 11px;
            color: var(--text-sub);
            margin-top: 8px;
        }

        .md-content h3 {
            font-size: 15px;
            color: #6ee7b7;
            margin: 12px 0 6px;
        }
        .md-content ul {
            padding-left: 20px;
            margin: 6px 0;
        }
        .md-content li {
            margin-bottom: 4px;
        }
        .md-content code {
            background: rgba(15, 23, 42, 0.8);
            padding: 2px 6px;
            border-radius: 4px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 12.5px;
            color: #38bdf8;
        }
    </style>
</head>
<body>
    <!-- Left Sidebar: Profile, TFDA-11 Allergens, Wearable IoT, Gemini API Settings -->
    <aside class="sidebar">
        <div class="brand-row">
            <div class="brand-logo">
                <span>🥗 NutriAgent</span>
            </div>
            <button class="btn-new-chat" onclick="resetConversation()">＋ 新對話</button>
        </div>

        <!-- Gemini API Engine Status (API Key auto-loaded & hidden from UI) -->
        <div class="side-card">
            <div class="side-title">
                <span>✨ Gemini AI 引擎</span>
                <span id="geminiStatusBadge" class="status-pill {{ 'status-online' if gemini_configured else 'status-local' }}">
                    {{ '🟢 Gemini 已自動連線' if gemini_configured else '⚡ 內建接地引擎' }}
                </span>
            </div>
            <div class="form-row">
                <label>推論模型選擇（API Key 已由後端 `.env` 安全隱藏載入）</label>
                <select id="geminiModel" onchange="saveModelConfig()">
                    <option value="gemini-3.5-flash-lite" {{ 'selected' if gemini_model == 'gemini-3.5-flash-lite' else '' }}>gemini-3.5-flash-lite (推薦・極速 1s)</option>
                    <option value="gemini-flash-lite-latest" {{ 'selected' if gemini_model == 'gemini-flash-lite-latest' else '' }}>gemini-flash-lite-latest (最新輕量)</option>
                    <option value="gemini-3.8-flash" {{ 'selected' if gemini_model == 'gemini-3.8-flash' else '' }}>gemini-3.8-flash (最新標準 Flash)</option>
                    <option value="gemini-3-flash-preview" {{ 'selected' if gemini_model == 'gemini-3-flash-preview' else '' }}>gemini-3-flash-preview</option>
                </select>
            </div>
        </div>

        <!-- User Health & Checkup Input Form (Customizable by User) -->
        <div class="side-card">
            <div class="side-title">
                <span>👤 個人資料與健檢數值輸入</span>
                <span id="liveBmiBadge" class="status-pill status-local">BMI 22.5</span>
            </div>
            <div class="form-row input-grid-2">
                <div>
                    <label>稱呼（選填）</label>
                    <input type="text" id="inpName" placeholder="例如：小明">
                </div>
                <div>
                    <label>性別</label>
                    <select id="inpGender" onchange="updateClinicalRuleBadges()">
                        <option value="male" selected>男性</option>
                        <option value="female">女性</option>
                    </select>
                </div>
            </div>
            <div class="form-row input-grid-3">
                <div>
                    <label>年齡 (歲)</label>
                    <input type="number" id="inpAge" value="28" min="10" max="110" oninput="updateClinicalRuleBadges()">
                </div>
                <div>
                    <label>身高 (cm)</label>
                    <input type="number" id="inpHeight" value="170" min="100" max="230" oninput="updateClinicalRuleBadges()">
                </div>
                <div>
                    <label>體重 (kg)</label>
                    <input type="number" id="inpWeight" value="65" min="30" max="220" step="0.5" oninput="updateClinicalRuleBadges()">
                </div>
            </div>
            <div style="font-size: 11px; color: var(--accent); font-weight: 700; margin: 8px 0 5px;">
                🩺 健檢指標（超過門檻自動啟動臨床硬閘門）
            </div>
            <div class="form-row input-grid-2">
                <div>
                    <label>收縮壓 SBP (≥130)</label>
                    <input type="number" id="inpSbp" value="120" min="70" max="240" oninput="updateClinicalRuleBadges()">
                </div>
                <div>
                    <label>舒張壓 DBP (≥85)</label>
                    <input type="number" id="inpDbp" value="78" min="40" max="150" oninput="updateClinicalRuleBadges()">
                </div>
            </div>
            <div class="form-row input-grid-2">
                <div>
                    <label>空腹血糖 (≥100)</label>
                    <input type="number" id="inpGlucose" value="92" min="50" max="400" oninput="updateClinicalRuleBadges()">
                </div>
                <div>
                    <label>血尿酸 UA (≥7.0)</label>
                    <input type="number" id="inpUric" value="5.5" min="1" max="20" step="0.1" oninput="updateClinicalRuleBadges()">
                </div>
            </div>
            <div class="form-row input-grid-2">
                <div>
                    <label>LDL 膽固醇 (≥130)</label>
                    <input type="number" id="inpLdl" value="110" min="30" max="350" oninput="updateClinicalRuleBadges()">
                </div>
                <div>
                    <label>腎功能 eGFR (&lt;60)</label>
                    <input type="number" id="inpEgfr" value="95" min="5" max="150" oninput="updateClinicalRuleBadges()">
                </div>
            </div>
            <div id="activeRuleBadges" class="rule-badges-wrap"></div>
        </div>

        <!-- TFDA 11 Mandatory Allergens -->
        <div class="side-card">
            <div class="side-title">
                <span>🛡️ TFDA 11 類強制過敏原閘門</span>
                <span style="font-size: 10px; color: #f87171;">AVR = 0%</span>
            </div>
            <div class="allergen-grid">
                <label class="allergen-item"><input type="checkbox" value="seafood" id="allg_seafood"> 🦐 海鮮綜合</label>
                <label class="allergen-item"><input type="checkbox" value="crustacean" id="allg_crustacean"> 🦀 甲殼類</label>
                <label class="allergen-item"><input type="checkbox" value="fish" id="allg_fish"> 🐟 魚類</label>
                <label class="allergen-item"><input type="checkbox" value="peanuts" id="allg_peanuts"> 🥜 花生</label>
                <label class="allergen-item"><input type="checkbox" value="tree_nuts" id="allg_tree_nuts"> 🌰 堅果類</label>
                <label class="allergen-item"><input type="checkbox" value="gluten" id="allg_gluten"> 🌾 含麩質穀物</label>
                <label class="allergen-item"><input type="checkbox" value="dairy" id="allg_dairy"> 🥛 牛奶/羊奶</label>
                <label class="allergen-item"><input type="checkbox" value="egg" id="allg_egg"> 🥚 蛋類</label>
                <label class="allergen-item"><input type="checkbox" value="soy" id="allg_soy"> 🫘 大豆/黃豆</label>
                <label class="allergen-item"><input type="checkbox" value="sesame" id="allg_sesame"> 🌿 芝麻</label>
                <label class="allergen-item"><input type="checkbox" value="mango" id="allg_mango"> 🥭 芒果</label>
                <label class="allergen-item"><input type="checkbox" value="sulfites" id="allg_sulfites"> 🧪 亞硫酸鹽</label>
            </div>
        </div>

        <!-- User-Friendly Wearable Sync Card (Screenshot AI OCR + 3s Watch Input + Collapsible OAuth/Webhook) -->
        <div class="side-card">
            <div class="side-title">
                <span>⌚ 今日穿戴活動自動判斷</span>
                <span id="fitStatusBadge" class="status-pill {{ 'status-online' if fit_connected else 'status-local' }}">
                    {{ '🟢 已同步活動' if fit_connected else '⚪ 尚未同步' }}
                </span>
            </div>
            <div class="weights-strip" style="margin-top: 2px;">
                <div class="weight-box">
                    <div class="lbl">今日步數</div>
                    <div class="val" id="fitSteps">--</div>
                </div>
                <div class="weight-box">
                    <div class="lbl">活動熱量</div>
                    <div class="val" id="fitKcal">--</div>
                </div>
                <div class="weight-box">
                    <div class="lbl">平均心率</div>
                    <div class="val" id="fitHr">--</div>
                </div>
            </div>
            <div id="fitAutoLevelBadge" style="margin-top: 8px; font-size: 11.5px; color: #6ee7b7; background: rgba(16,185,129,0.12); border: 1px solid rgba(16,185,129,0.3); border-radius: 6px; padding: 5px 8px;">
                ⏳ 正在載入今日活動狀態...
            </div>

            <!-- Way 1: Easiest for Normal Users - Upload Any Health App Screenshot -->
            <div style="margin-top: 8px;">
                <input type="file" id="wearableScreenshotInput" accept="image/*" style="display: none;" onchange="uploadWearableScreenshot(event)">
                <button class="btn-save-key" style="width: 100%; padding: 8px; font-size: 12px; background: linear-gradient(135deg, #10b981, #0284c7); color: #fff;" onclick="document.getElementById('wearableScreenshotInput').click()">
                    📸 上傳健康 App / 手錶截圖（AI 自動讀數）
                </button>
                <div style="font-size: 10.5px; color: var(--text-sub); margin-top: 3px; text-align: center;">
                    支援 Apple 健康、Google Fit、Garmin、小米、Samsung、Fitbit 任何截圖
                </div>
            </div>

            <!-- Way 2: 3-Second Watch Number Quick Input -->
            <div class="form-row input-grid-3" style="margin-top: 8px;">
                <div>
                    <label>今日步數</label>
                    <input type="number" id="inpManualSteps" placeholder="如 8500" min="0" max="100000">
                </div>
                <div>
                    <label>熱量(選填)</label>
                    <input type="number" id="inpManualKcal" placeholder="自動算" min="0" max="5000">
                </div>
                <div>
                    <label>心率(選填)</label>
                    <input type="number" id="inpManualHr" placeholder="76" min="40" max="220">
                </div>
            </div>
            <button class="btn-new-chat" style="width: 100%; margin-top: 6px; padding: 6px; font-size: 11.5px;" onclick="applyManualWearable()">
                ✔️ 套用手錶數據並自動判斷活動等級
            </button>

            <!-- Way 3: Advanced OAuth / Webhook collapsed so normal users aren't confused -->
            <details style="margin-top: 8px; background: rgba(15,23,42,0.55); border: 1px solid var(--border-color); border-radius: 8px; padding: 6px 8px;">
                <summary style="font-size: 11px; color: var(--text-sub); cursor: pointer; user-select: none;">
                    ⚙️ 進階：雲端平台自動連動 (Fit / Fitbit / Strava / Oura / 捷徑)
                </summary>
                <div class="form-row" style="margin-top: 8px;">
                    <label>選擇進階串接平台</label>
                    <select id="wearableProvider" onchange="onProviderChange()">
                        <option value="google_fit" {{ 'selected' if active_provider == 'google_fit' else '' }}>🏃 Google Fit (OAuth / API)</option>
                        <option value="apple_health" {{ 'selected' if active_provider == 'apple_health' else '' }}>🍎 Apple Health (iOS 捷徑 Webhook)</option>
                        <option value="health_connect" {{ 'selected' if active_provider == 'health_connect' else '' }}>🤖 Android Health Connect (Webhook)</option>
                        <option value="fitbit" {{ 'selected' if active_provider == 'fitbit' else '' }}>⌚ Fitbit (Web API)</option>
                        <option value="strava" {{ 'selected' if active_provider == 'strava' else '' }}>🚴 Strava (API v3)</option>
                        <option value="oura" {{ 'selected' if active_provider == 'oura' else '' }}>💍 Oura Ring (Cloud API v2)</option>
                    </select>
                </div>
                <div style="display: flex; gap: 6px; margin-top: 6px;">
                    <button id="btnConnectWearable" class="btn-save-key" style="flex: 1; padding: 5px 8px; font-size: 11px;" onclick="connectWearable()">🔗 連結 Google Fit</button>
                    <button class="btn-new-chat" style="padding: 5px 9px; font-size: 11px;" onclick="syncWearable()">🔄 同步</button>
                </div>
                <div id="fitTokenBox" style="display: none; margin-top: 6px;">
                    <label id="fitTokenLabel">開發者 OAuth Access Token</label>
                    <div class="api-key-group">
                        <input type="password" id="inpFitToken" placeholder="Access Token...">
                        <button class="btn-save-key" onclick="syncWearableWithToken()">連線</button>
                    </div>
                </div>
                <div id="deviceWebhookBox" style="display: none; margin-top: 6px; font-size: 10.5px; color: #cbd5e1; line-height: 1.5;">
                    <div style="word-break: break-all; font-family: 'JetBrains Mono', monospace; color: #a7f3d0; background: #090d16; padding: 4px 6px; border-radius: 4px;" id="webhookUrlText"></div>
                    <button class="btn-new-chat" style="width: 100%; margin-top: 5px; padding: 4px;" onclick="copyWebhookSnippet()">📋 複製 Webhook 網址</button>
                </div>
            </details>
        </div>

        <!-- GPS Location, Search Distance & Transport Mode -->
        <div class="side-card">
            <div class="side-title">
                <span>📍 GPS 定位與交通設定</span>
                <button class="btn-save-key" style="padding: 3px 8px; font-size: 11px;" onclick="detectUserGPS()">📍 重新抓 GPS</button>
            </div>
            <div class="form-row input-grid-2">
                <div>
                    <label>交通方式</label>
                    <select id="transportMode" onchange="onTransportChange()">
                        <option value="walking" selected>🚶 步行</option>
                        <option value="ubike">🚲 騎車 / YouBike</option>
                        <option value="scooter">🛵 機車</option>
                        <option value="driving">🚗 開車</option>
                    </select>
                </div>
                <div>
                    <label>搜尋距離範圍</label>
                    <select id="radiusKm">
                        <option value="0.5">0.5 km 內</option>
                        <option value="1.2" selected>1.2 km 內</option>
                        <option value="2.5">2.5 km 內</option>
                        <option value="5.0">5.0 km 內</option>
                        <option value="10.0">10.0 km 內</option>
                    </select>
                </div>
            </div>
            <div class="form-row">
                <label>用餐時段</label>
                <select id="mealType">
                    <option value="breakfast">早餐 (25% 配額)</option>
                    <option value="lunch" selected>午餐 (40% 配額)</option>
                    <option value="dinner">晚餐 (35% 配額)</option>
                </select>
            </div>
            <div class="form-row input-grid-2">
                <div>
                    <label>GPS 緯度 (Lat)</label>
                    <input type="number" id="inpLat" value="25.0135" step="0.0001" min="-90" max="90" readonly>
                </div>
                <div>
                    <label>GPS 經度 (Lon)</label>
                    <input type="number" id="inpLon" value="121.5342" step="0.0001" min="-180" max="180" readonly>
                </div>
            </div>
            <div id="locStatusMsg" style="font-size: 11px; color: var(--text-sub); margin-top: 4px;">
                ⏳ 正在自動取得裝置 GPS 定位...
            </div>
        </div>
    </aside>

    <!-- Main ChatGPT-style Conversational Pane -->
    <main class="main-pane">
        <!-- Top Status Bar -->
        <div class="top-bar">
            <div class="top-stats">
                <div class="top-stat-item">🔥 動態 TDEE: <strong id="statTDEE">-- kcal</strong></div>
                <div class="top-stat-item">🎯 當餐預算: <strong id="statBudget">-- kcal</strong></div>
                <div class="top-stat-item">✅ 安全候選池: <strong id="statSafe" style="color: #34d399;">-- 道</strong></div>
                <div class="top-stat-item">🚫 臨床/過敏剔除: <strong id="statRejected" style="color: #f87171;">-- 道</strong></div>
            </div>
            <div style="font-size: 12px; color: var(--text-sub);">
                CVR = 0.0% ｜ AVR = 0.0% (Deterministic Gate)
            </div>
        </div>

        <!-- Scrollable Conversation Stream -->
        <div class="chat-stream" id="chatStream">
            <!-- Initial Agent Welcome Message -->
            <div class="msg-row agent">
                <div class="avatar agent">🥗</div>
                <div class="msg-bubble">
                    <div style="font-weight: 700; color: #34d399; margin-bottom: 6px;">
                        NutriAgent 臨床外食決策代理人
                    </div>
                    <p>您好！我是結合 <strong>穿戴式 IoT 動態代謝</strong>、<strong>臨床營養硬約束閘門 (2025 AHA/ACC 高血壓、ADA 2026 糖尿病、2020 ACR 痛風、TFDA 11 類過敏原)</strong> 與 <strong>Google Gemini API</strong> 的對談式外食決策 Agent。</p>
                    <p style="margin-top: 8px; color: #cbd5e1; font-size: 13.5px;">
                        您可以直接在下方用自然語言告訴我您現在想吃什麼、在哪裡、或是詢問某道餐點能不能吃，也可以直接點擊下方快捷提問開始對話：
                    </p>
                    <div class="chips-wrap">
                        <button class="prompt-chip" onclick="sendQuickPrompt('中午在公館附近，幫我根據健檢報告與今日步數推薦適合的午餐！')">🍱 推薦公館附近適合我健檢狀況的午餐</button>
                        <button class="prompt-chip" onclick="sendQuickPrompt('我今天剛高強度運動完消耗很多熱量，想吃高蛋白且不油膩的餐點')">🏋️ 剛運動完想補充高蛋白餐點</button>
                        <button class="prompt-chip" onclick="sendQuickPrompt('為什麼我不能吃酥炸大排骨便當或老先覺麻辣鍋？可以幫我分析原因嗎？')">🚫 為什麼我不能吃炸排骨便當或麻辣鍋？</button>
                        <button class="prompt-chip" onclick="sendQuickPrompt('現在趕時間，附近 7-11 或全家便利商店有什麼符合我健康限制的鮮食？')">🏪 推薦附近 7-11 / 全家超商合規鮮食</button>
                        <button class="prompt-chip" onclick="sendQuickPrompt('我覺得上一餐太油太重鹹了，請幫我調高清淡偏好並重新推薦！')">🥗 覺得太油了，幫我換清淡一點的選擇</button>
                    </div>
                </div>
            </div>
        </div>

        <!-- Bottom ChatGPT Input Bar -->
        <div class="input-dock">
            <div class="input-box-wrapper">
                <textarea id="chatInput" rows="1" placeholder="像跟 ChatGPT 聊天一樣輸入需求（例如：晚餐在公館想吃清淡一點的高蛋白便當，我不吃花生）..." onkeydown="handleKeyDown(event)"></textarea>
                <button class="btn-send" onclick="sendChatMessage()" title="送出訊息">➤</button>
            </div>
            <div class="disclaimer-foot">
                NutriAgent 提供一般外食營養決策輔助，非醫療器材亦不取代醫師或臨床營養師診斷。所有推薦均經過確定性臨床硬閘門與資料庫數值一致性驗證。
            </div>
        </div>
    </main>

    <script>
        const ALLERGEN_KEYS = [
            "seafood", "crustacean", "fish", "peanuts", "tree_nuts",
            "gluten", "dairy", "egg", "soy", "sesame", "mango", "sulfites"
        ];

        function getCustomProfile() {
            const name = (document.getElementById("inpName").value || "").trim() || "使用者";
            const gender = document.getElementById("inpGender").value;
            const age = parseInt(document.getElementById("inpAge").value, 10) || 28;
            const height_cm = parseFloat(document.getElementById("inpHeight").value) || 170;
            const weight_kg = parseFloat(document.getElementById("inpWeight").value) || 65;
            const sbp = parseFloat(document.getElementById("inpSbp").value) || 120;
            const dbp = parseFloat(document.getElementById("inpDbp").value) || 78;
            const fg = parseFloat(document.getElementById("inpGlucose").value) || 92;
            const ua = parseFloat(document.getElementById("inpUric").value) || 5.5;
            const ldl = parseFloat(document.getElementById("inpLdl").value) || 110;
            const egfr = parseFloat(document.getElementById("inpEgfr").value) || 95;
            const bmi = Number((weight_kg / Math.pow(height_cm / 100, 2)).toFixed(1));

            return {
                profile_id: "CUSTOM_USER",
                name: name,
                gender: gender,
                age: age,
                height_cm: height_cm,
                weight_kg: weight_kg,
                allergens: getCheckedAllergens(),
                metrics: {
                    blood_pressure_systolic: sbp,
                    blood_pressure_diastolic: dbp,
                    fasting_glucose_mg_dl: fg,
                    uric_acid_mg_dl: ua,
                    ldl_c_mg_dl: ldl,
                    egfr_ml_min: egfr,
                    bmi: bmi
                }
            };
        }

        function updateClinicalRuleBadges() {
            const p = getCustomProfile();
            const m = p.metrics;

            document.getElementById("liveBmiBadge").innerText = `BMI ${m.bmi}`;

            // Highlight threshold-exceeding input boxes
            document.getElementById("inpSbp").classList.toggle("input-alert", m.blood_pressure_systolic >= 130);
            document.getElementById("inpDbp").classList.toggle("input-alert", m.blood_pressure_diastolic >= 85);
            document.getElementById("inpGlucose").classList.toggle("input-alert", m.fasting_glucose_mg_dl >= 100);
            document.getElementById("inpUric").classList.toggle("input-alert", m.uric_acid_mg_dl >= 7.0);
            document.getElementById("inpLdl").classList.toggle("input-alert", m.ldl_c_mg_dl >= 130);
            document.getElementById("inpEgfr").classList.toggle("input-alert", m.egfr_ml_min < 60);

            const badges = [];
            if (m.blood_pressure_systolic >= 130 || m.blood_pressure_diastolic >= 85) {
                badges.push('<span class="rule-badge rule-badge-danger">🔴 高血壓 DASH：鈉≤700mg & 禁油炸</span>');
            }
            if (m.fasting_glucose_mg_dl >= 100) {
                badges.push('<span class="rule-badge rule-badge-danger">🔴 控糖 ADA：禁高GI & 糖≤5g</span>');
            }
            if (m.uric_acid_mg_dl >= 7.0) {
                badges.push('<span class="rule-badge rule-badge-danger">🔴 痛風 ACR：禁高普林</span>');
            }
            if (m.ldl_c_mg_dl >= 130) {
                badges.push('<span class="rule-badge rule-badge-danger">🔴 高血脂：飽和脂肪≤5g</span>');
            }
            if (m.egfr_ml_min < 60) {
                badges.push('<span class="rule-badge rule-badge-danger">🔴 腎功能 CKD：限高鉀高磷</span>');
            }
            if (badges.length === 0) {
                badges.push('<span class="rule-badge rule-badge-safe">✅ 健檢數值正常（標準均衡飲食）</span>');
            }
            document.getElementById("activeRuleBadges").innerHTML = badges.join("");
        }

        function getCheckedAllergens() {
            const checked = [];
            ALLERGEN_KEYS.forEach(k => {
                const el = document.getElementById("allg_" + k);
                if (el && el.checked) checked.push(k);
            });
            return checked;
        }

        function formatMarkdown(text) {
            if (!text) return "";
            let html = text
                .replace(/&/g, "&amp;")
                .replace(/</g, "&lt;")
                .replace(/>/g, "&gt;");
            html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
            html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
            html = html.replace(/`(.*?)`/g, '<code>$1</code>');
            html = html.replace(/^- (.*$)/gim, '<li>$1</li>');
            html = html.replace(/(<li>.*<\/li>)/gim, '<ul>$1</ul>');
            html = html.replace(/<\/ul>\s*<ul>/g, '');
            html = html.replace(/\n/g, '<br/>');
            return `<div class="md-content">${html}</div>`;
        }

        function handleKeyDown(e) {
            if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                sendChatMessage();
            }
        }

        function sendQuickPrompt(text) {
            const input = document.getElementById("chatInput");
            input.value = text;
            sendChatMessage();
        }

        function appendUserBubble(text) {
            const stream = document.getElementById("chatStream");
            const div = document.createElement("div");
            div.className = "msg-row user";
            div.innerHTML = `
                <div class="avatar user">👤</div>
                <div class="msg-bubble">${text.replace(/</g, "&lt;")}</div>
            `;
            stream.appendChild(div);
            stream.scrollTop = stream.scrollHeight;
        }

        function appendLoadingBubble() {
            const stream = document.getElementById("chatStream");
            const div = document.createElement("div");
            div.className = "msg-row agent";
            div.id = "loadingBubble";
            div.innerHTML = `
                <div class="avatar agent">🥗</div>
                <div class="msg-bubble" style="color: #94a3b8;">
                    ⏳ NutriAgent 正在同步穿戴式 IoT 代謝數據、執行臨床/過敏硬閘門篩選與 Gemini 語義推論...
                </div>
            `;
            stream.appendChild(div);
            stream.scrollTop = stream.scrollHeight;
        }

        function removeLoadingBubble() {
            const el = document.getElementById("loadingBubble");
            if (el) el.remove();
        }

        const PROVIDER_OAUTH_MAP = {{ provider_oauth_map | tojson }};
        const PROVIDER_META = {{ provider_meta | tojson }};
        let latestFitTelemetry = null;

        function getCustomCoordinates() {
            const lat = parseFloat(document.getElementById("inpLat").value);
            const lon = parseFloat(document.getElementById("inpLon").value);
            return {
                lat: Number.isFinite(lat) ? lat : 25.0135,
                lon: Number.isFinite(lon) ? lon : 121.5342
            };
        }

        function onTransportChange() {
            const mode = document.getElementById("transportMode").value;
            const radiusSel = document.getElementById("radiusKm");
            // Suggest practical search distance based on selected transport mode
            const defaultDist = { walking: "1.2", ubike: "2.5", scooter: "5.0", driving: "5.0" };
            if (defaultDist[mode]) {
                radiusSel.value = defaultDist[mode];
            }
        }

        function detectUserGPS() {
            const statusEl = document.getElementById("locStatusMsg");
            if (!navigator.geolocation) {
                statusEl.innerText = "⚠️ 此瀏覽器不支援 GPS 定位，已使用預設座標。";
                return;
            }
            statusEl.innerText = "⏳ 正在自動取得目前裝置 GPS 座標...";
            navigator.geolocation.getCurrentPosition(
                (pos) => {
                    const lat = pos.coords.latitude.toFixed(4);
                    const lon = pos.coords.longitude.toFixed(4);
                    document.getElementById("inpLat").value = lat;
                    document.getElementById("inpLon").value = lon;
                    statusEl.innerText = `✅ GPS 定位成功 (${lat}, ${lon})`;
                },
                (err) => {
                    statusEl.innerText = `⚠️ 尚未授權 GPS (${err.message})，請允許瀏覽器定位後按「重新抓 GPS」。`;
                },
                { enableHighAccuracy: true, timeout: 8000 }
            );
        }

        function getSelectedProvider() {
            return document.getElementById("wearableProvider").value || "google_fit";
        }

        function onProviderChange() {
            const p = getSelectedProvider();
            const meta = PROVIDER_META[p] || { name: p, mode: "cloud_oauth" };
            const btn = document.getElementById("btnConnectWearable");
            const tokenBox = document.getElementById("fitTokenBox");
            const webhookBox = document.getElementById("deviceWebhookBox");
            tokenBox.style.display = "none";
            webhookBox.style.display = "none";

            if (meta.mode === "device_webhook") {
                btn.innerText = `📱 設定 ${meta.name.split(" ")[0]} 同步`;
            } else {
                btn.innerText = `🔗 連結 ${meta.name}`;
                document.getElementById("inpFitToken").placeholder = meta.token_placeholder || "Access Token...";
            }
            syncWearable();
        }

        function connectWearable() {
            const p = getSelectedProvider();
            const meta = PROVIDER_META[p] || { mode: "cloud_oauth" };
            if (meta.mode === "device_webhook") {
                const box = document.getElementById("deviceWebhookBox");
                document.getElementById("webhookUrlText").innerText = `${window.location.origin}/api/wearable/push`;
                box.style.display = box.style.display === "none" ? "block" : "none";
                return;
            }
            if (PROVIDER_OAUTH_MAP[p]) {
                window.location.href = `/auth/wearable/${p}`;
            } else {
                const box = document.getElementById("fitTokenBox");
                box.style.display = box.style.display === "none" ? "block" : "none";
            }
        }

        function copyWebhookSnippet() {
            const url = `${window.location.origin}/api/wearable/push`;
            navigator.clipboard?.writeText(url);
            alert("已複製 Webhook 網址：\n" + url + "\n\n在 iPhone 捷徑或 Android Health Connect 同步工具 POST 今日步數/心率 JSON 後，按「🔄 同步」即可自動讀取！");
        }

        function renderFitTelemetry(tele, errMsg) {
            if (!tele) return;
            latestFitTelemetry = tele;
            document.getElementById("fitSteps").innerText = (tele.step_count ?? "--");
            document.getElementById("fitKcal").innerText = (tele.active_calories_kcal ?? "--");
            document.getElementById("fitHr").innerText = (tele.heart_rate_avg_bpm ?? "--");

            const badge = document.getElementById("fitStatusBadge");
            if (tele.fit_connected) {
                badge.className = "status-pill status-online";
                badge.innerText = `🟢 ${tele.provider_name ? tele.provider_name.split(" ")[0] : "裝置"} 已連線`;
            } else {
                badge.className = "status-pill status-local";
                badge.innerText = "⚪ 待連結裝置";
            }

            const levelEl = document.getElementById("fitAutoLevelBadge");
            if (errMsg) {
                levelEl.style.color = "#fbbf24";
                levelEl.innerText = `⚠️ ${errMsg}（已自動降級靜態推估）`;
            } else {
                levelEl.style.color = tele.fit_connected ? "#6ee7b7" : "#93c5fd";
                levelEl.innerText = tele.status_label || `自動判定：${tele.activity_level}`;
            }
        }

        async function syncWearable(explicitToken = "") {
            try {
                const p = getSelectedProvider();
                const body = { provider: p, custom_profile: getCustomProfile() };
                if (explicitToken) body.access_token = explicitToken;
                const res = await fetch("/api/wearable/sync", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify(body)
                });
                const data = await res.json();
                renderFitTelemetry(data.telemetry, data.error || "");
                if (data.telemetry && data.telemetry.fit_connected) {
                    document.getElementById("fitTokenBox").style.display = "none";
                }
            } catch (e) {
                console.error("Wearable sync error:", e);
            }
        }

        async function uploadWearableScreenshot(event) {
            const file = event.target.files && event.target.files[0];
            if (!file) return;
            event.target.value = "";

            const levelEl = document.getElementById("fitAutoLevelBadge");
            levelEl.style.color = "#38bdf8";
            levelEl.innerText = "🔍 Gemini AI 正在自動辨識截圖中的步數、熱量與心率...";

            const reader = new FileReader();
            reader.onload = async () => {
                try {
                    const dataUrl = String(reader.result || "");
                    const parts = dataUrl.split(",");
                    const mime = (parts[0].match(/data:(.*?);/) || [])[1] || file.type || "image/png";
                    const b64 = parts[1] || "";

                    const res = await fetch("/api/wearable/screenshot", {
                        method: "POST",
                        headers: {"Content-Type": "application/json"},
                        body: JSON.stringify({
                            image_base64: b64,
                            mime_type: mime,
                            custom_profile: getCustomProfile()
                        })
                    });
                    const data = await res.json();
                    if (data.status === "success" && data.telemetry) {
                        renderFitTelemetry(data.telemetry, "");
                        document.getElementById("inpManualSteps").value = data.telemetry.step_count;
                        document.getElementById("inpManualKcal").value = data.telemetry.active_calories_kcal;
                        document.getElementById("inpManualHr").value = data.telemetry.heart_rate_avg_bpm;
                    } else {
                        levelEl.style.color = "#fbbf24";
                        levelEl.innerText = "⚠️ " + (data.error || "無法辨識截圖數值，請直接輸入今日步數。");
                    }
                } catch (err) {
                    levelEl.style.color = "#f87171";
                    levelEl.innerText = "⚠️ 截圖上傳失敗：" + err;
                }
            };
            reader.readAsDataURL(file);
        }

        async function applyManualWearable() {
            const stepsRaw = document.getElementById("inpManualSteps").value;
            if (stepsRaw === "" || isNaN(parseInt(stepsRaw, 10))) {
                alert("請輸入今日步數（例如 6800）！");
                return;
            }
            const kcalRaw = document.getElementById("inpManualKcal").value;
            const hrRaw = document.getElementById("inpManualHr").value;

            try {
                const res = await fetch("/api/wearable/manual", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({
                        steps: parseInt(stepsRaw, 10),
                        active_kcal: kcalRaw !== "" ? parseFloat(kcalRaw) : null,
                        heart_rate: hrRaw !== "" ? parseFloat(hrRaw) : null,
                        custom_profile: getCustomProfile()
                    })
                });
                const data = await res.json();
                if (data.telemetry) {
                    renderFitTelemetry(data.telemetry, data.telemetry.artifact_warning || "");
                }
            } catch (err) {
                alert("套用穿戴數據失敗：" + err);
            }
        }

        async function syncWearableWithToken() {
            const token = (document.getElementById("inpFitToken").value || "").trim();
            if (!token) {
                alert("請先貼上該平台的 OAuth Access Token！");
                return;
            }
            document.getElementById("inpFitToken").value = "";
            await syncWearable(token);
        }

        function autoSelectMealTypeByHour() {
            const h = new Date().getHours();
            const sel = document.getElementById("mealType");
            if (h < 10) sel.value = "breakfast";
            else if (h < 15) sel.value = "lunch";
            else sel.value = "dinner";
        }

        async function sendChatMessage() {
            const input = document.getElementById("chatInput");
            const msg = input.value.trim();
            if (!msg) return;
            input.value = "";

            appendUserBubble(msg);
            appendLoadingBubble();

            const customProfile = getCustomProfile();
            const mealType = document.getElementById("mealType").value;
            const coords = getCustomCoordinates();
            const radiusKm = parseFloat(document.getElementById("radiusKm").value) || 1.2;
            const transportMode = document.getElementById("transportMode").value || "walking";

            try {
                const res = await fetch("/api/chat", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({
                        message: msg,
                        custom_profile: customProfile,
                        activity_preset: "google_fit_auto",
                        wearable_provider: getSelectedProvider(),
                        live_telemetry: latestFitTelemetry,
                        meal_type: mealType,
                        lat: coords.lat,
                        lon: coords.lon,
                        radius_km: radiusKm,
                        transport_mode: transportMode,
                        allergens: getCheckedAllergens()
                    })
                });
                const data = await res.json();
                removeLoadingBubble();
                renderAgentChatResponse(data);
            } catch (err) {
                removeLoadingBubble();
                alert("對話請求失敗: " + err);
            }
        }

        function renderAgentChatResponse(data) {
            // Update Top Bar & Google Fit auto-detected panel
            if (data.metabolic_budget) {
                document.getElementById("statTDEE").innerText = data.metabolic_budget.dynamic_tdee_kcal + " kcal";
                document.getElementById("statBudget").innerText = data.metabolic_budget.target_meal_calories + " kcal";
            }
            if (data.spatial_context) {
                document.getElementById("statSafe").innerText = data.spatial_context.safe_candidates_count + " 道";
                document.getElementById("statRejected").innerText = data.spatial_context.clinical_rejected_count + " 道";
            }
            if (data.telemetry) {
                renderFitTelemetry(data.telemetry, "");
            }

            // Build Reasoning Trace HTML
            let traceHtml = "";
            if (data.reasoning_trace && data.reasoning_trace.length > 0) {
                const steps = data.reasoning_trace.map(s => `<div class="trace-step">${formatMarkdown(s)}</div>`).join("");
                traceHtml = `
                    <details class="trace-box">
                        <summary>🧠 檢視 NutriAgent 8 階段臨床推理與安全閘門軌跡 (${data.reasoning_trace.length} 步驟)</summary>
                        ${steps}
                    </details>
                `;
            }

            // Build Interactive Top-3 Cards HTML
            let cardsHtml = "";
            if (data.recommendations && data.recommendations.length > 0) {
                const cardItems = data.recommendations.map((m, idx) => {
                    const rClass = idx === 0 ? "rank-1" : (idx === 1 ? "rank-2" : "rank-3");
                    const tIcon = m.transport_icon || "🚶";
                    const tLabel = m.transport_label || "步行";
                    const tMin = m.travel_time_min || m.walking_time_min || 5;
                    return `
                        <div class="chat-meal-card">
                            <div>
                                <div class="card-badge-row">
                                    <span class="rank-tag ${rClass}">Top ${m.rank} 推薦</span>
                                    <span style="font-size: 11px; color: #6ee7b7;">🛡️ 臨床/過敏合規</span>
                                </div>
                                <div style="font-weight: 700; font-size: 14.5px; color: #f8fafc;">${m.dish_name}</div>
                                <div style="font-size: 11.5px; color: var(--text-sub); margin-top: 2px;">
                                    🏪 ${m.store_name} · ${tIcon} ${m.distance_km}km (${tLabel}約${tMin}分) · NT$${m.price_twd}
                                </div>
                                <div class="nutri-mini-grid">
                                    <div><div class="n-lbl">熱量</div><div class="n-val" style="color:#38bdf8;">${m.calories_kcal}</div></div>
                                    <div><div class="n-lbl">蛋白質</div><div class="n-val">${m.protein_g}g</div></div>
                                    <div><div class="n-lbl">脂肪</div><div class="n-val">${m.fat_g}g</div></div>
                                    <div><div class="n-lbl">鈉含量</div><div class="n-val" style="color:#34d399;">${m.sodium_mg}mg</div></div>
                                </div>
                            </div>
                            <div class="card-btn-row">
                                <button class="card-btn c-accept" onclick="triggerCardFeedback('${m.meal_id}', '${m.dish_name}', 'accept')">✔️ 採納</button>
                                <button class="card-btn c-oily" onclick="triggerCardFeedback('${m.meal_id}', '${m.dish_name}', 'too_oily')">🥗 想換更清淡</button>
                                <button class="card-btn c-skip" onclick="triggerCardFeedback('${m.meal_id}', '${m.dish_name}', 'skip')">⏭️ 換別家</button>
                            </div>
                        </div>
                    `;
                }).join("");
                cardsHtml = `<div class="chat-cards-grid">${cardItems}</div>`;
            }

            const stream = document.getElementById("chatStream");
            const div = document.createElement("div");
            div.className = "msg-row agent";
            div.innerHTML = `
                <div class="avatar agent">🥗</div>
                <div class="msg-bubble">
                    ${traceHtml}
                    ${formatMarkdown(data.reply)}
                    ${cardsHtml}
                </div>
            `;
            stream.appendChild(div);
            stream.scrollTop = stream.scrollHeight;
        }

        async function triggerCardFeedback(mealId, dishName, feedbackType) {
            const labelMap = {
                "accept": `我決定吃【${dishName}】！`,
                "too_oily": `我覺得【${dishName}】偏油偏鹹，幫我換更清淡低油的選項！`,
                "skip": `我想跳過【${dishName}】，換別家看看。`
            };
            appendUserBubble(labelMap[feedbackType]);

            try {
                await fetch("/api/feedback", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({ meal_id: mealId, feedback_type: feedbackType })
                });
                appendLoadingBubble();
                const customProfile = getCustomProfile();
                const mealType = document.getElementById("mealType").value;
                const coords = getCustomCoordinates();
                const radiusKm = parseFloat(document.getElementById("radiusKm").value) || 1.2;
                const transportMode = document.getElementById("transportMode").value || "walking";

                const res = await fetch("/api/chat", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({
                        message: labelMap[feedbackType],
                        custom_profile: customProfile,
                        activity_preset: "google_fit_auto",
                        wearable_provider: getSelectedProvider(),
                        live_telemetry: latestFitTelemetry,
                        meal_type: mealType,
                        lat: coords.lat,
                        lon: coords.lon,
                        radius_km: radiusKm,
                        transport_mode: transportMode,
                        allergens: getCheckedAllergens()
                    })
                });
                const data = await res.json();
                removeLoadingBubble();
                renderAgentChatResponse(data);
            } catch (err) {
                removeLoadingBubble();
                alert("回饋失敗: " + err);
            }
        }

        async function saveModelConfig() {
            const model = document.getElementById("geminiModel").value;
            try {
                const res = await fetch("/api/config", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({ model_name: model })
                });
                const data = await res.json();
                const badge = document.getElementById("geminiStatusBadge");
                if (data.gemini_configured) {
                    badge.className = "status-pill status-online";
                    badge.innerText = "🟢 Gemini 已自動連線";
                } else {
                    badge.className = "status-pill status-local";
                    badge.innerText = "⚡ 內建接地引擎";
                }
            } catch (err) {
                console.error(err);
            }
        }

        async function resetConversation() {
            await fetch("/api/config", {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify({ reset_chat: true })
            });
            location.reload();
        }

        window.onload = () => {
            updateClinicalRuleBadges();
            autoSelectMealTypeByHour();
            detectUserGPS();
            onProviderChange();
        };
    </script>
</body>
</html>
"""


def build_profile_from_request(data: dict) -> dict:
    """
    Build an operational user clinical profile from user-submitted `custom_profile`
    inputs, falling back to `profile_id` lookup for backward compatibility.
    """
    custom = data.get("custom_profile")
    if isinstance(custom, dict):
        raw_m = custom.get("metrics") or {}
        height_cm = max(100.0, min(230.0, float(custom.get("height_cm", 170.0))))
        weight_kg = max(30.0, min(220.0, float(custom.get("weight_kg", 65.0))))
        age = max(10, min(110, int(custom.get("age", 28))))
        gender = str(custom.get("gender", "male")).lower()
        if gender not in ("male", "female"):
            gender = "male"

        sbp = float(raw_m.get("blood_pressure_systolic", 120.0))
        dbp = float(raw_m.get("blood_pressure_diastolic", 78.0))
        fg = float(raw_m.get("fasting_glucose_mg_dl", 92.0))
        ua = float(raw_m.get("uric_acid_mg_dl", 5.5))
        ldl = float(raw_m.get("ldl_c_mg_dl", 110.0))
        egfr = float(raw_m.get("egfr_ml_min", 95.0))
        bmi = round(weight_kg / ((height_cm / 100.0) ** 2), 1)

        conditions = []
        if sbp >= 130.0 or dbp >= 85.0:
            conditions.append("Hypertension_Stage1")
        if fg >= 100.0:
            conditions.append("Pre_Diabetes")
        if ua >= 7.0:
            conditions.append("Hyperuricemia")
        if ldl >= 130.0:
            conditions.append("Hyperlipidemia_Borderline")
        if egfr < 60.0:
            conditions.append("CKD_Stage3Plus")
        if data.get("activity_preset") == "high_active" and not conditions:
            conditions.append("Athletic_Hyperactive")
        if not conditions:
            conditions.append("Healthy_Normal")

        name = str(custom.get("name", "")).strip() or "使用者"
        return {
            "profile_id": "CUSTOM_USER",
            "name": name,
            "description": "使用者自訂輸入之個人基本資料與健檢指標",
            "age": age,
            "gender": gender,
            "height_cm": height_cm,
            "weight_kg": weight_kg,
            "allergens": list(custom.get("allergens", [])),
            "metrics": {
                "blood_pressure_systolic": sbp,
                "blood_pressure_diastolic": dbp,
                "fasting_glucose_mg_dl": fg,
                "uric_acid_mg_dl": ua,
                "ldl_c_mg_dl": ldl,
                "egfr_ml_min": egfr,
                "bmi": bmi
            },
            "clinical_conditions": conditions
        }

    profile_id = data.get("profile_id", "P_001_HYPERTENSION")
    return PROFILES.get(profile_id, PROFILES["P_001_HYPERTENSION"])


def _get_provider_oauth_map() -> dict:
    """Return {provider: bool} indicating which cloud wearable OAuth apps are configured."""
    out = {}
    for key, meta in agent.iot.SUPPORTED_PROVIDERS.items():
        if meta.get("mode") == "cloud_oauth":
            out[key] = bool(
                os.environ.get(meta["client_id_env"]) and os.environ.get(meta["client_secret_env"])
            )
        else:
            out[key] = False
    return out


def _get_session_tokens() -> dict:
    return session.get("wearable_tokens") or {}


def _set_session_token(provider: str, token: str):
    tokens = dict(_get_session_tokens())
    tokens[provider] = token
    session["wearable_tokens"] = tokens
    session["active_wearable_provider"] = provider


@app.route("/")
def index():
    oauth_map = _get_provider_oauth_map()
    active_provider = session.get("active_wearable_provider", "google_fit")
    tokens = _get_session_tokens()
    fit_connected = bool(
        tokens.get(active_provider)
        or (active_provider in LATEST_DEVICE_PUSH)
        or os.environ.get(agent.iot.SUPPORTED_PROVIDERS.get(active_provider, {}).get("access_token_env", ""), "")
    )
    safe_meta = {
        k: {
            "name": v.get("name", k),
            "mode": v.get("mode", "cloud_oauth"),
            "token_placeholder": v.get("token_placeholder", "Access Token...")
        }
        for k, v in agent.iot.SUPPORTED_PROVIDERS.items()
    }
    return render_template_string(
        HTML_TEMPLATE,
        gemini_configured=agent.drl.is_gemini_configured,
        gemini_model=agent.drl.model_name,
        provider_oauth_map=oauth_map,
        provider_meta=safe_meta,
        active_provider=active_provider,
        fit_connected=fit_connected
    )


@app.route("/auth/google-fit")
def auth_google_fit_legacy():
    return redirect("/auth/wearable/google_fit")


@app.route("/auth/google-fit/callback")
def auth_google_fit_legacy_callback():
    qs = request.query_string.decode("utf-8", errors="ignore")
    return redirect(f"/auth/wearable/google_fit/callback?{qs}" if qs else "/auth/wearable/google_fit/callback")


@app.route("/auth/wearable/<provider>")
def auth_wearable(provider: str):
    """Unified OAuth 2.0 authorization initiator for Google Fit, Fitbit, Strava, and Oura."""
    p = provider.lower()
    meta = agent.iot.SUPPORTED_PROVIDERS.get(p)
    if not meta or meta.get("mode") != "cloud_oauth":
        return jsonify({"status": "error", "message": f"不支援或非 OAuth 平台: {p}"}), 400

    client_id = os.environ.get(meta["client_id_env"], "").strip()
    if not client_id:
        return jsonify({
            "status": "error",
            "message": f"尚未設定 {meta['client_id_env']} / {meta['client_secret_env']}。"
        }), 400

    redirect_uri = os.environ.get(
        f"{p.upper()}_REDIRECT_URI",
        request.url_root.rstrip("/") + f"/auth/wearable/{p}/callback"
    )
    query_params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": meta["scope"],
    }
    if p == "google_fit":
        query_params["access_type"] = "offline"
        query_params["prompt"] = "consent"

    return redirect(f"{meta['auth_url']}?{urllib.parse.urlencode(query_params)}")


@app.route("/auth/wearable/<provider>/callback")
def auth_wearable_callback(provider: str):
    """Unified OAuth 2.0 callback handler storing Bearer access_token safely in server session."""
    p = provider.lower()
    meta = agent.iot.SUPPORTED_PROVIDERS.get(p)
    code = request.args.get("code", "")
    if not meta or meta.get("mode") != "cloud_oauth" or not code:
        return redirect("/")

    client_id = os.environ.get(meta["client_id_env"], "").strip()
    client_secret = os.environ.get(meta["client_secret_env"], "").strip()
    redirect_uri = os.environ.get(
        f"{p.upper()}_REDIRECT_URI",
        request.url_root.rstrip("/") + f"/auth/wearable/{p}/callback"
    )
    if not client_id or not client_secret:
        return redirect("/")

    try:
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        form = {
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": redirect_uri,
        }
        if p == "fitbit":
            basic = base64.b64encode(f"{client_id}:{client_secret}".encode("utf-8")).decode("ascii")
            headers["Authorization"] = f"Basic {basic}"
            form["client_id"] = client_id
        else:
            form["client_id"] = client_id
            form["client_secret"] = client_secret

        req = urllib.request.Request(
            meta["token_url"],
            data=urllib.parse.urlencode(form).encode("utf-8"),
            headers=headers,
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            tok_data = json.loads(resp.read().decode("utf-8"))
        if tok_data.get("access_token"):
            _set_session_token(p, tok_data["access_token"])
    except Exception:
        pass
    return redirect("/")


@app.route("/api/wearable/screenshot", methods=["POST"])
def api_wearable_screenshot():
    """
    User-friendly Multimodal Gemini Vision endpoint:
    Accepts ANY phone health app / smartwatch screenshot (base64), extracts steps/kcal/HR,
    runs cross-sensor plausibility_check(), and auto-classifies activity level.
    """
    data = request.get_json() or {}
    image_b64 = (data.get("image_base64") or "").strip()
    mime_type = (data.get("mime_type") or "image/png").strip()

    extracted, err = agent.drl.extract_wearable_from_image(image_b64, mime_type=mime_type)
    if err or not extracted:
        return jsonify({"status": "error", "error": err or "截圖辨識失敗"}), 400

    steps = extracted.get("step_count")
    kcal = extracted.get("active_calories_kcal")
    hr = extracted.get("heart_rate_avg_bpm")
    if steps is None and kcal is None:
        return jsonify({
            "status": "error",
            "error": "截圖中未偵測到步數或卡路里數字，請改上傳有顯示今日步數的畫面，或直接於下方輸入步數。"
        }), 400

    app_name = str(extracted.get("app_name") or "健康 App 截圖").strip()
    tele = agent.iot.parse_device_push_payload(
        {
            "provider": "apple_health" if "apple" in app_name.lower() else "health_connect",
            "steps": int(steps or 0),
            "active_kcal": kcal,
            "heart_rate": hr,
        },
        default_provider="health_connect",
    )
    tele["provider_name"] = f"截圖辨識 ({app_name})"
    tele["status_label"] = f"{tele['status_label'].split('·')[0].strip()} · 📸 {app_name} AI 辨識"
    session["fit_telemetry"] = tele
    return jsonify({"status": "success", "telemetry": tele, "extracted": extracted})


@app.route("/api/wearable/manual", methods=["POST"])
def api_wearable_manual():
    """3-second quick input for normal users to enter watch steps (with optional kcal/HR) and auto-classify."""
    data = request.get_json() or {}
    tele = agent.iot.parse_device_push_payload(
        {
            "provider": "health_connect",
            "steps": data.get("steps", 0),
            "active_kcal": data.get("active_kcal"),
            "heart_rate": data.get("heart_rate"),
        },
        default_provider="health_connect",
    )
    tele["provider_name"] = "手錶數據同步"
    tele["status_label"] = f"{tele['status_label'].split('·')[0].strip()} · ⌚ 已套用手錶數值"
    session["fit_telemetry"] = tele
    return jsonify({"status": "success", "telemetry": tele})


@app.route("/api/wearable/push", methods=["POST"])
def api_wearable_push():
    """
    Unified on-device webhook receiver for Apple Health (iOS Shortcuts) and
    Android Health Connect / Garmin / Samsung / Xiaomi companion apps.
    Accepts JSON: {"provider": "apple_health"|"health_connect", "steps": 8500, "active_kcal": 380, "heart_rate": 82}
    """
    data = request.get_json() or {}
    provider = str(data.get("provider", "apple_health")).lower()
    if provider not in agent.iot.SUPPORTED_PROVIDERS:
        provider = "apple_health"

    tele = agent.iot.parse_device_push_payload(data, default_provider=provider)
    LATEST_DEVICE_PUSH[provider] = tele
    session["fit_telemetry"] = tele
    session["active_wearable_provider"] = provider
    return jsonify({"status": "success", "telemetry": tele})


@app.route("/api/wearable/sync", methods=["POST"])
@app.route("/api/fit/sync", methods=["POST"])
def api_wearable_sync():
    """Fetch today's telemetry from the selected wearable platform and auto-classify activity level."""
    data = request.get_json() or {}
    provider = str(data.get("provider") or session.get("active_wearable_provider") or "google_fit").lower()
    if provider not in agent.iot.SUPPORTED_PROVIDERS:
        provider = "google_fit"

    user_profile = build_profile_from_request(data)
    meta = agent.iot.SUPPORTED_PROVIDERS[provider]
    session["active_wearable_provider"] = provider

    # On-device platforms (Apple Health / Android Health Connect)
    if meta.get("mode") == "device_webhook":
        cached = LATEST_DEVICE_PUSH.get(provider)
        if cached:
            session["fit_telemetry"] = cached
            return jsonify({"status": "success", "telemetry": cached})
        fallback = agent.iot.static_estimate(user_profile, provider=provider)
        return jsonify({"status": "unlinked", "telemetry": fallback})

    # Cloud OAuth platforms (Google Fit / Fitbit / Strava / Oura)
    incoming_token = (data.get("access_token") or "").strip()
    if incoming_token:
        _set_session_token(provider, incoming_token)

    token = _get_session_tokens().get(provider) or os.environ.get(meta["access_token_env"], "").strip()
    if token:
        tele, err = agent.iot.fetch_from_provider(provider, token, user_profile=user_profile)
        if tele is not None:
            session["fit_telemetry"] = tele
            return jsonify({"status": "success", "telemetry": tele})
        fallback = agent.iot.static_estimate(user_profile, provider=provider)
        return jsonify({"status": "fallback", "telemetry": fallback, "error": err})

    fallback = agent.iot.static_estimate(user_profile, provider=provider)
    return jsonify({"status": "unlinked", "telemetry": fallback})


@app.route("/api/config", methods=["POST"])
def api_config():
    data = request.get_json() or {}
    if data.get("reset_chat"):
        agent.clear_conversation()
    if "api_key" in data or "model_name" in data:
        agent.set_gemini_api_key(
            api_key=data.get("api_key", agent.drl.api_key),
            model_name=data.get("model_name", agent.drl.model_name)
        )
    return jsonify({
        "status": "success",
        "gemini_configured": agent.drl.is_gemini_configured,
        "gemini_model": agent.drl.model_name
    })


@app.route("/api/chat", methods=["POST"])
def api_chat():
    try:
        data = request.get_json() or {}
        user_message = data.get("message", "請幫我推薦適合的餐點")
        user_profile = build_profile_from_request(data)

        lat = float(data.get("lat", 25.0135))
        lon = float(data.get("lon", 121.5342))
        radius_km = max(0.3, min(10.0, float(data.get("radius_km", 1.2))))
        transport_mode = str(data.get("transport_mode", "walking")).lower()
        activity_preset = data.get("activity_preset", "google_fit_auto")
        meal_type = data.get("meal_type", "lunch")
        custom_allergens = data.get("allergens", None)
        provider = str(data.get("wearable_provider") or session.get("active_wearable_provider") or "google_fit").lower()
        meta = agent.iot.SUPPORTED_PROVIDERS.get(provider, {})
        env_tok_key = meta.get("access_token_env", "GOOGLE_FIT_ACCESS_TOKEN")
        fit_token = _get_session_tokens().get(provider) or os.environ.get(env_tok_key, "").strip() or None
        live_telemetry = data.get("live_telemetry") or LATEST_DEVICE_PUSH.get(provider) or session.get("fit_telemetry")

        result = agent.chat(
            user_message=user_message,
            user_profile=user_profile,
            user_lat=lat,
            user_lon=lon,
            activity_preset=activity_preset,
            meal_type=meal_type,
            custom_allergens=custom_allergens,
            radius_km=radius_km,
            transport_mode=transport_mode,
            fit_access_token=fit_token,
            live_telemetry=live_telemetry,
            wearable_provider=provider
        )
        return jsonify(result)
    except Exception as exc:
        return jsonify({
            "status": "error",
            "reply": f"⚠️ 系統處理請求時發生例外：{exc}。請確認輸入數值或稍後再試。",
            "reasoning_trace": [],
            "recommendations": [],
            "order_tips": []
        }), 500


@app.route("/api/recommend", methods=["POST"])
def api_recommend():
    data = request.get_json() or {}
    user_profile = build_profile_from_request(data)

    lat = float(data.get("lat", 25.0135))
    lon = float(data.get("lon", 121.5342))
    radius_km = max(0.3, min(10.0, float(data.get("radius_km", 1.2))))
    transport_mode = str(data.get("transport_mode", "walking")).lower()
    activity_preset = data.get("activity_preset", "google_fit_auto")
    meal_type = data.get("meal_type", "lunch")
    custom_allergens = data.get("allergens", None)
    provider = str(data.get("wearable_provider") or session.get("active_wearable_provider") or "google_fit").lower()
    meta = agent.iot.SUPPORTED_PROVIDERS.get(provider, {})
    env_tok_key = meta.get("access_token_env", "GOOGLE_FIT_ACCESS_TOKEN")
    fit_token = _get_session_tokens().get(provider) or os.environ.get(env_tok_key, "").strip() or None
    live_telemetry = data.get("live_telemetry") or LATEST_DEVICE_PUSH.get(provider) or session.get("fit_telemetry")

    result = agent.run_recommendation(
        user_profile=user_profile,
        user_lat=lat,
        user_lon=lon,
        activity_preset=activity_preset,
        meal_type=meal_type,
        radius_km=radius_km,
        custom_allergens=custom_allergens,
        transport_mode=transport_mode,
        fit_access_token=fit_token,
        live_telemetry=live_telemetry,
        wearable_provider=provider
    )
    return jsonify(result)


@app.route("/healthz", methods=["GET"])
def healthz():
    """Health check endpoint for Render / cloud platforms (never exposes secrets)."""
    return jsonify({
        "status": "ok",
        "service": "NutriAgent",
        "gemini_configured": agent.drl.is_gemini_configured,
        "gemini_model": agent.drl.model_name
    }), 200


@app.route("/api/feedback", methods=["POST"])
def api_feedback():
    data = request.get_json() or {}
    meal_id = data.get("meal_id", "")
    feedback_type = data.get("feedback_type", "skip")

    res = agent.handle_user_feedback(meal_id, feedback_type)
    return jsonify(res)


if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0" if os.environ.get("PORT") else "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    print("=" * 70)
    print("🚀 Starting NutriAgent Conversational AI Server (Gemini API + Clinical Gate)")
    print(f"👉 Open your browser at: http://{host}:{port}")
    print("=" * 70)
    app.run(host=host, port=port, debug=False)
