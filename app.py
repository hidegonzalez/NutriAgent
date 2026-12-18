"""
NutriAgent - Mobile-First Clean Conversational Dietary Assistant
Module: app.py
Description: Flask web server featuring a clean, mobile-friendly ChatGPT-style UI
(zero technical jargon), client-side screenshot compression for Gemini Vision wearable OCR,
automatic GPS + distance/transport selection, and unified multi-platform wearable OAuth/webhooks.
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

# v2.7 Presentation Tour Mode: one demo persona shared by every "套用範例" button,
# and the example question gallery shown at the chat-input step. Tests post every
# question to /api/chat (tests/test_agent.py::test_20) so the live demo never breaks.
TOUR_DEMO_PERSONA = {
    "gender": "male", "age": 52, "height_cm": 172, "weight_kg": 80,
    "sbp": 145, "dbp": 92, "glucose": 92, "uric": 7.8, "ldl": 110, "egfr": 95,
    "allergens": ["peanuts", "crustacean"],
    "steps": 15000, "heart_rate": 65,
    "transport_mode": "ubike", "exclude_convenience": True,
    "lat": 25.0135, "lon": 121.5342, "location_label": "台大公館（示範位置）",
}

TOUR_EXAMPLE_PROMPTS = [
    {"group": "common", "text": "中午在公館，想吃清爽的便當", "expect": "recommend", "hint": "最基本的推薦"},
    {"group": "common", "text": "剛重訓完很餓，想吃高蛋白的晚餐", "expect": "high_active", "hint": "熱量預算會跟著變高"},
    {"group": "common", "text": "不要超商，想找餐廳坐下來吃", "expect": "exclude_convenience", "hint": "結果不會出現超商"},
    {"group": "common", "text": "人在信義區 101 附近，午餐吃什麼？", "expect": "location", "hint": "改到信義區找店"},
    {"group": "unexpected", "text": "排骨便當為什麼不能吃？", "expect": "explain", "hint": "列出被閘門擋下的原因"},
    {"group": "unexpected", "text": "海鮮粥能吃嗎？", "expect": "explain", "hint": "過敏原也會被擋下"},
    {"group": "unexpected", "text": "今天整天坐在圖書館沒動，晚餐吃什麼比較好？", "expect": "sedentary", "hint": "熱量預算會跟著變低"},
    {"group": "unexpected", "text": "我對海鮮、牛奶、大豆、小麥、芝麻都過敏，還有東西能吃嗎？", "expect": "many_allergens", "hint": "限制再多也會找安全的"},
    {"group": "followup", "text": "太油了，換清淡一點", "expect": "too_oily", "hint": "調整口味權重再排一次"},
    {"group": "followup", "text": "還有別的嗎", "expect": "skip", "hint": "換一批推薦"},
    {"group": "followup", "text": "就吃這個", "expect": "accept", "hint": "直接開 Google 地圖導航"},
]

HTML_TEMPLATE = r"""
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, viewport-fit=cover">
    <title>NutriAgent 外食健康助手</title>
    <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;500;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-main: #0d1117;
            --bg-sidebar: #161b22;
            --bg-card: #1c2330;
            --bg-input: #0d1117;
            --border: rgba(255, 255, 255, 0.1);
            --primary: #10b981;
            --primary-dark: #059669;
            --accent: #38bdf8;
            --danger: #f87171;
            --text: #f3f4f6;
            --text-sub: #9ca3af;
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            font-family: 'Noto Sans TC', -apple-system, BlinkMacSystemFont, sans-serif;
            -webkit-tap-highlight-color: transparent;
        }

        html, body {
            height: 100%;
            height: 100dvh;
            background: var(--bg-main);
            color: var(--text);
            overflow: hidden;
        }

        .app-shell {
            display: flex;
            height: 100dvh;
            width: 100%;
            position: relative;
        }

        /* Backdrop for Mobile Drawer */
        .drawer-backdrop {
            display: none;
            position: fixed;
            inset: 0;
            background: rgba(0, 0, 0, 0.65);
            z-index: 90;
            backdrop-filter: blur(2px);
        }
        .drawer-backdrop.open {
            display: block;
        }

        /* Left Settings Panel (Desktop Fixed / Mobile Slide-Out Drawer) */
        .sidebar {
            width: 330px;
            min-width: 330px;
            background: var(--bg-sidebar);
            border-right: 1px solid var(--border);
            display: flex;
            flex-direction: column;
            height: 100dvh;
            z-index: 100;
        }

        .sidebar-header {
            padding: 14px 16px;
            border-bottom: 1px solid var(--border);
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-shrink: 0;
        }

        .brand {
            font-size: 18px;
            font-weight: 700;
            color: #34d399;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .sidebar-body {
            flex: 1;
            overflow-y: auto;
            -webkit-overflow-scrolling: touch;
            padding: 14px 16px 24px;
            display: flex;
            flex-direction: column;
            gap: 14px;
        }

        .sidebar-footer {
            display: none;
            padding: 12px 16px max(12px, env(safe-area-inset-bottom));
            border-top: 1px solid var(--border);
            background: var(--bg-sidebar);
            flex-shrink: 0;
        }

        .btn-close-drawer-mobile {
            display: none;
            background: transparent;
            border: 1px solid var(--border);
            color: var(--text);
            border-radius: 8px;
            padding: 6px 10px;
            font-size: 14px;
            cursor: pointer;
        }

        .btn-done-mobile {
            width: 100%;
            background: var(--primary);
            color: #fff;
            border: none;
            border-radius: 10px;
            padding: 12px;
            font-size: 15px;
            font-weight: 700;
            cursor: pointer;
        }

        .side-card {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 12px;
        }

        .card-title {
            font-size: 13.5px;
            font-weight: 700;
            color: var(--text);
            margin-bottom: 10px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
        }

        .pill {
            font-size: 11px;
            padding: 2px 8px;
            border-radius: 999px;
            font-weight: 600;
        }
        .pill-ok { background: rgba(16, 185, 129, 0.18); color: #34d399; }
        .pill-info { background: rgba(56, 189, 248, 0.16); color: #7dd3fc; }

        .form-row { margin-bottom: 10px; }
        .form-row:last-child { margin-bottom: 0; }

        .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
        .grid-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px; }

        label {
            display: block;
            font-size: 11.5px;
            color: var(--text-sub);
            margin-bottom: 4px;
        }

        /* 16px prevents iOS Safari auto-zoom on focus */
        select, input[type="text"], input[type="number"] {
            width: 100%;
            padding: 8px 10px;
            background: var(--bg-input);
            border: 1px solid var(--border);
            border-radius: 8px;
            color: var(--text);
            font-size: 14px;
            outline: none;
        }

        select:focus, input:focus {
            border-color: var(--primary);
        }

        input.input-alert {
            border-color: var(--danger) !important;
            color: #fca5a5;
        }

        .badge-wrap {
            display: flex;
            flex-wrap: wrap;
            gap: 5px;
            margin-top: 8px;
        }
        .rule-tag {
            font-size: 11px;
            padding: 3px 8px;
            border-radius: 6px;
        }
        .rule-tag-red { background: rgba(239, 68, 68, 0.16); color: #fca5a5; }
        .rule-tag-green { background: rgba(16, 185, 129, 0.14); color: #6ee7b7; }

        .allergen-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 6px;
        }

        .allergen-item {
            display: flex;
            align-items: center;
            gap: 6px;
            font-size: 12.5px;
            color: #e5e7eb;
            background: rgba(13, 17, 23, 0.6);
            padding: 7px 8px;
            border-radius: 8px;
            cursor: pointer;
            margin: 0;
        }
        .allergen-item input { accent-color: var(--danger); width: 15px; height: 15px; }

        .stat-mini-row {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 6px;
            margin-bottom: 8px;
        }
        .stat-mini {
            background: rgba(13, 17, 23, 0.65);
            border-radius: 8px;
            padding: 7px 4px;
            text-align: center;
        }
        .stat-mini .lbl { font-size: 10.5px; color: var(--text-sub); }
        .stat-mini .val { font-size: 14px; font-weight: 700; color: var(--accent); margin-top: 2px; }

        .btn-primary {
            width: 100%;
            background: linear-gradient(135deg, var(--primary), #0284c7);
            color: #fff;
            border: none;
            border-radius: 9px;
            padding: 10px 12px;
            font-size: 13px;
            font-weight: 700;
            cursor: pointer;
        }
        .btn-outline {
            width: 100%;
            background: rgba(255, 255, 255, 0.05);
            color: var(--text);
            border: 1px solid var(--border);
            border-radius: 9px;
            padding: 8px 10px;
            font-size: 12.5px;
            font-weight: 600;
            cursor: pointer;
        }
        .btn-sm {
            background: rgba(56, 189, 248, 0.16);
            color: #7dd3fc;
            border: none;
            border-radius: 7px;
            padding: 4px 9px;
            font-size: 11.5px;
            font-weight: 600;
            cursor: pointer;
        }

        .status-note {
            font-size: 11.5px;
            color: #6ee7b7;
            background: rgba(16, 185, 129, 0.1);
            border-radius: 7px;
            padding: 6px 8px;
            margin-bottom: 8px;
            line-height: 1.4;
        }

        /* Main Chat Area */
        .main-pane {
            flex: 1;
            min-width: 0;
            display: flex;
            flex-direction: column;
            height: 100dvh;
            background: var(--bg-main);
        }

        .top-bar {
            height: 54px;
            padding: 0 14px;
            border-bottom: 1px solid var(--border);
            background: rgba(22, 27, 34, 0.92);
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-shrink: 0;
            gap: 8px;
        }

        .btn-menu {
            display: none;
            align-items: center;
            gap: 5px;
            background: rgba(16, 185, 129, 0.16);
            border: 1px solid rgba(16, 185, 129, 0.4);
            color: #6ee7b7;
            border-radius: 8px;
            padding: 6px 10px;
            font-size: 13px;
            font-weight: 700;
            cursor: pointer;
            white-space: nowrap;
        }

        .top-title {
            font-size: 16px;
            font-weight: 700;
            color: #34d399;
            display: none;
        }

        .summary-bar {
            display: flex;
            align-items: center;
            gap: 8px;
            overflow-x: auto;
            padding: 8px 14px;
            border-bottom: 1px solid var(--border);
            background: rgba(22, 27, 34, 0.5);
            flex-shrink: 0;
            scrollbar-width: none;
        }
        .summary-bar::-webkit-scrollbar { display: none; }

        .summary-chip {
            flex-shrink: 0;
            font-size: 12px;
            color: #d1d5db;
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 999px;
            padding: 4px 10px;
            cursor: pointer;
            white-space: nowrap;
        }

        .btn-new-chat {
            background: rgba(255, 255, 255, 0.06);
            border: 1px solid var(--border);
            color: var(--text);
            font-size: 12.5px;
            font-weight: 600;
            padding: 6px 11px;
            border-radius: 8px;
            cursor: pointer;
            white-space: nowrap;
        }

        /* Chat Stream */
        .chat-stream {
            flex: 1;
            overflow-y: auto;
            -webkit-overflow-scrolling: touch;
            padding: 18px 16px;
            display: flex;
            flex-direction: column;
            gap: 16px;
            max-width: 860px;
            width: 100%;
            margin: 0 auto;
        }

        .msg-row {
            display: flex;
            gap: 10px;
            align-items: flex-start;
        }
        .msg-row.user {
            flex-direction: row-reverse;
        }

        .avatar {
            width: 32px;
            height: 32px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 16px;
            flex-shrink: 0;
        }
        .avatar.agent { background: linear-gradient(135deg, #10b981, #0284c7); }
        .avatar.user { background: #374151; }

        .msg-bubble {
            max-width: 86%;
            padding: 12px 15px;
            border-radius: 16px;
            font-size: 14.5px;
            line-height: 1.6;
            word-break: break-word;
        }
        .msg-row.user .msg-bubble {
            background: var(--primary-dark);
            color: #fff;
            border-bottom-right-radius: 4px;
        }
        .msg-row.agent .msg-bubble {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-bottom-left-radius: 4px;
            width: 100%;
        }

        .chips-wrap {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 12px;
        }
        .prompt-chip {
            background: rgba(255, 255, 255, 0.06);
            border: 1px solid var(--border);
            color: var(--text);
            padding: 8px 12px;
            border-radius: 999px;
            font-size: 13px;
            cursor: pointer;
            text-align: left;
        }
        .prompt-chip:active, .prompt-chip:hover {
            border-color: var(--primary);
            background: rgba(16, 185, 129, 0.16);
        }

        /* Meal Cards */
        .chat-cards-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
            gap: 10px;
            margin-top: 12px;
        }

        .chat-meal-card {
            background: rgba(13, 17, 23, 0.85);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 12px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }

        .rank-tag {
            font-size: 11px;
            font-weight: 700;
            padding: 2px 8px;
            border-radius: 5px;
            background: var(--primary-dark);
            color: #fff;
        }
        .rank-2 { background: #0284c7; }
        .rank-3 { background: #4f46e5; }

        .nutri-mini-grid {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 4px;
            background: rgba(255, 255, 255, 0.04);
            padding: 7px 4px;
            border-radius: 8px;
            margin: 8px 0;
            text-align: center;
        }
        .nutri-mini-grid .n-lbl { font-size: 10px; color: var(--text-sub); }
        .nutri-mini-grid .n-val { font-size: 12px; font-weight: 700; color: var(--text); }

        .card-btn-row {
            display: flex;
            gap: 6px;
            margin-top: 6px;
        }
        .card-btn {
            flex: 1;
            padding: 7px 6px;
            font-size: 12px;
            font-weight: 600;
            border-radius: 7px;
            cursor: pointer;
            border: 1px solid var(--border);
            background: rgba(255, 255, 255, 0.05);
            color: var(--text);
        }
        .c-accept { background: rgba(16, 185, 129, 0.22); border-color: rgba(16, 185, 129, 0.55); color: #6ee7b7; }
        .card-map-link {
            color: #38bdf8;
            text-decoration: none;
            font-weight: 600;
            margin-left: 6px;
            white-space: nowrap;
        }
        .selected-meal-card {
            background: rgba(16, 185, 129, 0.08);
            border: 1.5px solid rgba(16, 185, 129, 0.5);
            border-radius: 13px;
            padding: 13px;
            margin-top: 4px;
        }
        .maps-cta-btn {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 6px;
            width: 100%;
            margin-top: 10px;
            padding: 11px 14px;
            border-radius: 10px;
            background: linear-gradient(135deg, #10b981, #0284c7);
            color: #fff;
            font-size: 14px;
            font-weight: 700;
            text-decoration: none;
            text-align: center;
        }
        .maps-cta-btn:active { opacity: 0.9; }

        /* Bottom Chat Input Dock */
        .input-dock {
            padding: 10px 14px max(12px, env(safe-area-inset-bottom));
            background: var(--bg-main);
            border-top: 1px solid var(--border);
            flex-shrink: 0;
        }

        .input-box-wrapper {
            max-width: 860px;
            margin: 0 auto;
            background: var(--bg-card);
            border: 1px solid rgba(255, 255, 255, 0.16);
            border-radius: 22px;
            padding: 6px 8px 6px 14px;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .input-box-wrapper:focus-within {
            border-color: var(--primary);
        }

        textarea#chatInput {
            flex: 1;
            background: transparent;
            border: none;
            color: var(--text);
            font-size: 16px;
            resize: none;
            outline: none;
            max-height: 100px;
            line-height: 1.4;
            padding: 4px 0;
        }

        .btn-send {
            background: var(--primary);
            color: #fff;
            border: none;
            width: 38px;
            height: 38px;
            border-radius: 50%;
            font-size: 16px;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }

        .disclaimer-foot {
            text-align: center;
            font-size: 10.5px;
            color: var(--text-sub);
            margin-top: 6px;
        }

        .md-content h3 { font-size: 15px; color: #6ee7b7; margin: 10px 0 4px; }
        .md-content ul { padding-left: 18px; margin: 4px 0; }
        .md-content li { margin-bottom: 3px; }
        .md-content code { background: rgba(255,255,255,0.08); padding: 1px 5px; border-radius: 4px; font-size: 13px; color: #7dd3fc; }

        /* Mobile Responsive Drawer (< 900px) */
        @media (max-width: 900px) {
            .sidebar {
                position: fixed;
                top: 0;
                left: 0;
                width: min(88vw, 350px);
                min-width: 0;
                transform: translateX(-105%);
                transition: transform 0.25s ease;
                box-shadow: 6px 0 24px rgba(0, 0, 0, 0.5);
            }
            .sidebar.open {
                transform: translateX(0);
            }
            .btn-close-drawer-mobile, .sidebar-footer, .btn-menu, .top-title {
                display: inline-flex;
            }
            .sidebar-footer {
                display: block;
            }
            .msg-bubble {
                max-width: 92%;
                font-size: 14.5px;
            }
            .chat-stream {
                padding: 14px 12px;
            }
            .chat-cards-grid {
                grid-template-columns: 1fr;
            }
            select, input[type="text"], input[type="number"] {
                font-size: 16px;
            }
        }

        /* ===== v2.7 Presentation Tour Mode ===== */
        .top-actions { margin-left: auto; display: flex; align-items: center; gap: 8px; }
        .btn-tour {
            background: rgba(56, 189, 248, 0.14);
            border: 1px solid rgba(56, 189, 248, 0.45);
            color: #7dd3fc;
            font-size: 12.5px;
            font-weight: 700;
            padding: 6px 11px;
            border-radius: 8px;
            cursor: pointer;
            white-space: nowrap;
        }
        .tour-dim { position: fixed; inset: 0; background: rgba(3, 7, 12, 0.72); z-index: 2000; pointer-events: none; display: none; }
        .tour-dim.show { display: block; }
        .tour-spot {
            position: fixed;
            z-index: 2001;
            border-radius: 12px;
            box-shadow: 0 0 0 3px var(--accent), 0 0 0 9999px rgba(3, 7, 12, 0.72);
            pointer-events: none;
            transition: left 0.2s ease, top 0.2s ease, width 0.2s ease, height 0.2s ease;
        }
        .tour-card {
            position: fixed;
            z-index: 2002;
            width: min(400px, calc(100vw - 24px));
            max-height: calc(100dvh - 24px);
            overflow-y: auto;
            background: #111827;
            border: 1px solid rgba(56, 189, 248, 0.35);
            border-radius: 14px;
            padding: 16px 18px;
            box-shadow: 0 18px 48px rgba(0, 0, 0, 0.55);
            color: var(--text);
        }
        .tour-card.wide { width: min(600px, calc(100vw - 24px)); }
        .tour-card.center { left: 50% !important; top: 50% !important; transform: translate(-50%, -50%); width: min(520px, calc(100vw - 24px)); }
        .tour-card.sheet { left: 10px !important; right: 10px; bottom: 10px; top: auto !important; width: auto; max-height: 50dvh; transform: none; }
        .tour-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
        .tour-count { font-size: 12px; color: var(--accent); font-weight: 700; letter-spacing: 0.04em; }
        .tour-x { background: none; border: none; color: var(--text-sub); font-size: 16px; cursor: pointer; padding: 2px 6px; }
        .tour-card h3 { font-size: 17px; margin-bottom: 6px; }
        .tour-body { font-size: 14px; line-height: 1.65; color: #d1d5db; }
        .tour-example { margin-top: 12px; background: rgba(16, 185, 129, 0.08); border-left: 3px solid var(--primary); border-radius: 8px; padding: 10px 12px; }
        .tour-ex-lbl { font-size: 11.5px; font-weight: 700; color: #34d399; margin-bottom: 4px; }
        .tour-example p { font-size: 13.5px; line-height: 1.6; color: #e5e7eb; }
        .tour-apply { margin-top: 8px; background: var(--primary); color: #04120c; border: none; border-radius: 8px; padding: 6px 12px; font-size: 13px; font-weight: 700; cursor: pointer; }
        .tour-apply:disabled { opacity: 0.6; cursor: wait; }
        .tour-apply-msg { margin-top: 6px; font-size: 12.5px; color: #fbbf24; line-height: 1.5; }
        .tour-gallery { margin-top: 12px; display: flex; flex-direction: column; gap: 10px; }
        .tour-group-title { font-size: 12.5px; font-weight: 700; color: #7dd3fc; margin-bottom: 6px; }
        .tour-q-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
        .tour-q {
            display: block;
            width: 100%;
            text-align: left;
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 8px 10px;
            color: var(--text);
            font-size: 13.5px;
            line-height: 1.45;
            cursor: pointer;
        }
        .tour-q:hover:not(:disabled) { border-color: var(--accent); }
        .tour-q small { display: block; font-size: 11.5px; color: var(--text-sub); margin-top: 3px; }
        .tour-q:disabled { opacity: 0.45; cursor: not-allowed; }
        .tour-note { font-size: 12px; color: var(--text-sub); margin-bottom: 6px; }
        .tour-wait { margin-top: 10px; font-size: 13px; color: #fbbf24; }
        .tour-nav { display: flex; gap: 8px; margin-top: 14px; }
        .tour-nav button { flex: 1; padding: 8px 10px; border-radius: 8px; font-size: 13.5px; font-weight: 700; cursor: pointer; border: 1px solid var(--border); background: rgba(255, 255, 255, 0.06); color: var(--text); }
        .tour-nav .tour-next { background: var(--accent); color: #04121c; border-color: transparent; }
        .tour-nav button:disabled { opacity: 0.4; cursor: default; }
        .tour-kbd { margin-top: 8px; font-size: 11px; color: var(--text-sub); text-align: center; }
        @media (max-width: 900px) {
            .tour-kbd { display: none; }
            .tour-q-grid { grid-template-columns: 1fr; }
        }
        @media (max-width: 420px) {
            /* Keep the top bar on one line once the tour button is added */
            .top-title { display: none !important; }
        }
    </style>
</head>
<body>
    <div class="app-shell">
        <div id="drawerBackdrop" class="drawer-backdrop" onclick="closeDrawer()"></div>

        <!-- Settings Sidebar / Mobile Drawer -->
        <aside id="settingsSidebar" class="sidebar">
            <div class="sidebar-header">
                <div class="brand">🥗 NutriAgent</div>
                <button class="btn-close-drawer-mobile" onclick="closeDrawer()">✕</button>
            </div>

            <div class="sidebar-body">
                <!-- 1. Basic & Health Checkup Inputs -->
                <div class="side-card">
                    <div class="card-title">
                        <span>👤 基本資料與健檢數值</span>
                        <span id="liveBmiBadge" class="pill pill-info">BMI 22.5</span>
                    </div>
                    <input type="file" id="healthReportInput" accept="image/*" style="display: none;" onchange="uploadHealthReportOCR(event)">
                    <button class="btn-primary" id="btnHealthOcr" style="margin-bottom: 8px;" onclick="document.getElementById('healthReportInput').click()">
                        📄 上傳健檢報告／健康存摺截圖
                    </button>
                    <div id="healthOcrStatus" class="status-note" style="display: none;"></div>
                    <div class="form-row grid-2">
                        <div>
                            <label>稱呼</label>
                            <input type="text" id="inpName" placeholder="選填">
                        </div>
                        <div>
                            <label>性別</label>
                            <select id="inpGender" onchange="updateClinicalRuleBadges()">
                                <option value="male" selected>男性</option>
                                <option value="female">女性</option>
                            </select>
                        </div>
                    </div>
                    <div class="form-row grid-3">
                        <div>
                            <label>年齡</label>
                            <input type="number" id="inpAge" value="28" min="10" max="110" oninput="updateClinicalRuleBadges()">
                        </div>
                        <div>
                            <label>身高 cm</label>
                            <input type="number" id="inpHeight" value="170" min="100" max="230" oninput="updateClinicalRuleBadges()">
                        </div>
                        <div>
                            <label>體重 kg</label>
                            <input type="number" id="inpWeight" value="65" min="30" max="220" step="0.5" oninput="updateClinicalRuleBadges()">
                        </div>
                    </div>
                    <div class="form-row grid-2">
                        <div>
                            <label>收縮壓 (mmHg)</label>
                            <input type="number" id="inpSbp" value="120" min="70" max="240" oninput="updateClinicalRuleBadges()">
                        </div>
                        <div>
                            <label>舒張壓 (mmHg)</label>
                            <input type="number" id="inpDbp" value="78" min="40" max="150" oninput="updateClinicalRuleBadges()">
                        </div>
                    </div>
                    <div class="form-row grid-2">
                        <div>
                            <label>空腹血糖</label>
                            <input type="number" id="inpGlucose" value="92" min="50" max="400" oninput="updateClinicalRuleBadges()">
                        </div>
                        <div>
                            <label>血尿酸</label>
                            <input type="number" id="inpUric" value="5.5" min="1" max="20" step="0.1" oninput="updateClinicalRuleBadges()">
                        </div>
                    </div>
                    <div class="form-row grid-2">
                        <div>
                            <label>LDL 膽固醇</label>
                            <input type="number" id="inpLdl" value="110" min="30" max="350" oninput="updateClinicalRuleBadges()">
                        </div>
                        <div>
                            <label>腎功能 eGFR</label>
                            <input type="number" id="inpEgfr" value="95" min="5" max="150" oninput="updateClinicalRuleBadges()">
                        </div>
                    </div>
                    <div id="activeRuleBadges" class="badge-wrap"></div>
                </div>

                <!-- 2. Allergens -->
                <div class="side-card">
                    <div class="card-title"><span>🚫 過敏或不吃的食材</span></div>
                    <div class="allergen-grid">
                        <label class="allergen-item"><input type="checkbox" value="seafood" id="allg_seafood"> 海鮮</label>
                        <label class="allergen-item"><input type="checkbox" value="crustacean" id="allg_crustacean"> 蝦 / 蟹</label>
                        <label class="allergen-item"><input type="checkbox" value="fish" id="allg_fish"> 魚類</label>
                        <label class="allergen-item"><input type="checkbox" value="peanuts" id="allg_peanuts"> 花生</label>
                        <label class="allergen-item"><input type="checkbox" value="tree_nuts" id="allg_tree_nuts"> 堅果</label>
                        <label class="allergen-item"><input type="checkbox" value="gluten" id="allg_gluten"> 小麥 / 麩質</label>
                        <label class="allergen-item"><input type="checkbox" value="dairy" id="allg_dairy"> 牛奶 / 奶製品</label>
                        <label class="allergen-item"><input type="checkbox" value="egg" id="allg_egg"> 蛋類</label>
                        <label class="allergen-item"><input type="checkbox" value="soy" id="allg_soy"> 大豆 / 黃豆</label>
                        <label class="allergen-item"><input type="checkbox" value="sesame" id="allg_sesame"> 芝麻</label>
                        <label class="allergen-item"><input type="checkbox" value="mango" id="allg_mango"> 芒果</label>
                        <label class="allergen-item"><input type="checkbox" value="sulfites" id="allg_sulfites"> 亞硫酸鹽</label>
                    </div>
                </div>

                <!-- 3. Today's Activity (Screenshot OCR + Quick Watch Input + Direct OAuth if configured) -->
                <div class="side-card">
                    <div class="card-title">
                        <span>⌚ 今日運動量</span>
                        <span id="fitStatusBadge" class="pill {{ 'pill-ok' if fit_connected else 'pill-info' }}">
                            {{ '已同步' if fit_connected else '未同步' }}
                        </span>
                    </div>
                    <div class="stat-mini-row">
                        <div class="stat-mini"><div class="lbl">步數</div><div class="val" id="fitSteps">--</div></div>
                        <div class="stat-mini"><div class="lbl">活動大卡</div><div class="val" id="fitKcal">--</div></div>
                        <div class="stat-mini"><div class="lbl">心率</div><div class="val" id="fitHr">--</div></div>
                    </div>
                    <div id="fitAutoLevelBadge" class="status-note">上傳運動 App 截圖或輸入步數即可自動計算</div>

                    <input type="file" id="wearableScreenshotInput" accept="image/*" style="display: none;" onchange="uploadWearableScreenshot(event)">
                    <button class="btn-primary" onclick="document.getElementById('wearableScreenshotInput').click()">
                        📸 上傳小米 / Fit / 健康 App 截圖
                    </button>

                    <div class="form-row grid-3" style="margin-top: 10px;">
                        <div>
                            <label>今日步數</label>
                            <input type="number" id="inpManualSteps" placeholder="如 8500" min="0" max="100000">
                        </div>
                        <div>
                            <label>熱量(選填)</label>
                            <input type="number" id="inpManualKcal" placeholder="自動" min="0" max="5000">
                        </div>
                        <div>
                            <label>心率(選填)</label>
                            <input type="number" id="inpManualHr" placeholder="選填" min="40" max="220">
                        </div>
                    </div>
                    <button class="btn-outline" onclick="applyManualWearable()">✔️ 套用今日運動量</button>

                    {% if any_oauth_enabled %}
                    <div style="display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px;">
                        {% if provider_oauth_map.google_fit %}
                        <button class="btn-outline" style="flex: 1;" onclick="window.location.href='/auth/wearable/google_fit'">🔗 Google Fit 授權</button>
                        {% endif %}
                        {% if provider_oauth_map.fitbit %}
                        <button class="btn-outline" style="flex: 1;" onclick="window.location.href='/auth/wearable/fitbit'">🔗 Fitbit 授權</button>
                        {% endif %}
                        {% if provider_oauth_map.strava %}
                        <button class="btn-outline" style="flex: 1;" onclick="window.location.href='/auth/wearable/strava'">🔗 Strava 授權</button>
                        {% endif %}
                    </div>
                    {% endif %}
                </div>

                <!-- 4. GPS, Transport & Distance -->
                <div class="side-card">
                    <div class="card-title">
                        <span>📍 位置與交通</span>
                        <button class="btn-sm" onclick="tourLocationLocked = false; detectUserGPS()">📍 重新定位</button>
                    </div>
                    <div class="form-row grid-2">
                        <div>
                            <label>交通方式</label>
                            <select id="transportMode" onchange="onTransportChange()">
                                <option value="walking" selected>🚶 步行</option>
                                <option value="ubike">🚲 騎車</option>
                                <option value="scooter">🛵 機車</option>
                                <option value="driving">🚗 開車</option>
                            </select>
                        </div>
                        <div>
                            <label>搜尋距離</label>
                            <select id="radiusKm" onchange="refreshSummaryBar()">
                                <option value="0.5">0.5 km</option>
                                <option value="1.2" selected>1.2 km</option>
                                <option value="2.5">2.5 km</option>
                                <option value="5.0">5 km</option>
                                <option value="10.0">10 km</option>
                            </select>
                        </div>
                    </div>
                    <div class="form-row">
                        <label>餐次</label>
                        <select id="mealType">
                            <option value="breakfast">早餐</option>
                            <option value="lunch" selected>午餐</option>
                            <option value="dinner">晚餐</option>
                        </select>
                    </div>
                    <label class="allergen-item" style="margin-bottom: 8px;">
                        <input type="checkbox" id="chkExcludeConv" onchange="refreshSummaryBar()"> 🚫 不推薦超商（只找餐廳／餐盒）
                    </label>
                    <input type="hidden" id="inpLat" value="25.0135">
                    <input type="hidden" id="inpLon" value="121.5342">
                    <div id="locStatusMsg" style="font-size: 11.5px; color: var(--text-sub);">⏳ 定位中...</div>
                </div>
            </div>

            <div class="sidebar-footer">
                <button class="btn-done-mobile" onclick="closeDrawer()">✔️ 完成，開始對話</button>
            </div>
        </aside>

        <!-- Main Chat Interface -->
        <main class="main-pane">
            <header class="top-bar">
                <button class="btn-menu" onclick="openDrawer()">⚙️ 個人設定</button>
                <div class="top-title">🥗 NutriAgent</div>
                <div class="top-actions">
                    <button class="btn-tour" id="btnTour" onclick="startTour()">🎓 導覽</button>
                    <button class="btn-new-chat" onclick="resetConversation()">＋ 新對話</button>
                </div>
            </header>

            <!-- Compact clickable status chips -->
            <div class="summary-bar" onclick="openDrawer()">
                <div class="summary-chip" id="chipBudget">🎯 建議熱量：--</div>
                <div class="summary-chip" id="chipSteps">👟 步數：--</div>
                <div class="summary-chip" id="chipTransport">🚶 步行 · 1.2 km</div>
            </div>

            <!-- Conversation Stream -->
            <div class="chat-stream" id="chatStream">
                <div class="msg-row agent">
                    <div class="avatar agent">🥗</div>
                    <div class="msg-bubble">
                        <p>嗨！想吃什麼直接告訴我，我會依你的健康數值、過敏食材和目前位置，幫你挑出附近最安心的餐點 👇</p>
                        <div class="chips-wrap">
                            <button class="prompt-chip" onclick="sendQuickPrompt('幫我推薦附近適合我的正餐')">🍱 推薦附近餐廳／餐盒</button>
                            <button class="prompt-chip" onclick="sendQuickPrompt('我想吃低碳水、低油的高蛋白餐點，不要超商')">🥗 低碳低油（非超商）</button>
                            <button class="prompt-chip" onclick="sendQuickPrompt('想吃清爽的個人涮涮鍋或越式河粉')">🍲 鍋物／清爽河粉</button>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Sticky Bottom Chat Input -->
            <div class="input-dock">
                <div class="input-box-wrapper">
                    <textarea id="chatInput" rows="1" placeholder="輸入你想吃什麼（例如：低碳低油、清淡便當）..." onkeydown="handleKeyDown(event)"></textarea>
                    <button class="btn-send" onclick="sendChatMessage()" aria-label="送出">➤</button>
                </div>
                <div class="disclaimer-foot">僅供日常外食參考，不取代醫師或營養師診斷</div>
            </div>
        </main>
    </div>

    <script>
        const ALLERGEN_KEYS = [
            "seafood", "crustacean", "fish", "peanuts", "tree_nuts",
            "gluten", "dairy", "egg", "soy", "sesame", "mango", "sulfites"
        ];
        let latestFitTelemetry = null;
        const lastRecommendationsMap = {};

        function openDrawer() {
            if (window.innerWidth <= 900) {
                document.getElementById("settingsSidebar").classList.add("open");
                document.getElementById("drawerBackdrop").classList.add("open");
            }
        }

        function closeDrawer() {
            document.getElementById("settingsSidebar").classList.remove("open");
            document.getElementById("drawerBackdrop").classList.remove("open");
            refreshSummaryBar();
        }

        function getCheckedAllergens() {
            const checked = [];
            ALLERGEN_KEYS.forEach(k => {
                const el = document.getElementById("allg_" + k);
                if (el && el.checked) checked.push(k);
            });
            return checked;
        }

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
                name, gender, age, height_cm, weight_kg,
                allergens: getCheckedAllergens(),
                metrics: {
                    blood_pressure_systolic: sbp,
                    blood_pressure_diastolic: dbp,
                    fasting_glucose_mg_dl: fg,
                    uric_acid_mg_dl: ua,
                    ldl_c_mg_dl: ldl,
                    egfr_ml_min: egfr,
                    bmi
                }
            };
        }

        function updateClinicalRuleBadges() {
            const m = getCustomProfile().metrics;
            document.getElementById("liveBmiBadge").innerText = `BMI ${m.bmi}`;
            document.getElementById("inpSbp").classList.toggle("input-alert", m.blood_pressure_systolic >= 130);
            document.getElementById("inpDbp").classList.toggle("input-alert", m.blood_pressure_diastolic >= 85);
            document.getElementById("inpGlucose").classList.toggle("input-alert", m.fasting_glucose_mg_dl >= 100);
            document.getElementById("inpUric").classList.toggle("input-alert", m.uric_acid_mg_dl >= 7.0);
            document.getElementById("inpLdl").classList.toggle("input-alert", m.ldl_c_mg_dl >= 130);
            document.getElementById("inpEgfr").classList.toggle("input-alert", m.egfr_ml_min < 60);

            const tags = [];
            if (m.blood_pressure_systolic >= 130 || m.blood_pressure_diastolic >= 85) tags.push('<span class="rule-tag rule-tag-red">低鈉・非油炸</span>');
            if (m.fasting_glucose_mg_dl >= 100) tags.push('<span class="rule-tag rule-tag-red">低GI・少糖</span>');
            if (m.uric_acid_mg_dl >= 7.0) tags.push('<span class="rule-tag rule-tag-red">低普林</span>');
            if (m.ldl_c_mg_dl >= 130) tags.push('<span class="rule-tag rule-tag-red">低飽和脂肪</span>');
            if (m.egfr_ml_min < 60) tags.push('<span class="rule-tag rule-tag-red">低鉀低磷</span>');
            if (!tags.length) tags.push('<span class="rule-tag rule-tag-green">一般均衡飲食</span>');
            document.getElementById("activeRuleBadges").innerHTML = tags.join("");
        }

        function refreshSummaryBar() {
            const modeEl = document.getElementById("transportMode");
            const modeText = modeEl.options[modeEl.selectedIndex].text;
            const rKm = document.getElementById("radiusKm").value;
            document.getElementById("chipTransport").innerText = `${modeText} · ${rKm} km`;
            if (latestFitTelemetry && latestFitTelemetry.step_count != null) {
                document.getElementById("chipSteps").innerText = `👟 ${latestFitTelemetry.step_count} 步`;
            }
        }

        function onTransportChange() {
            const mode = document.getElementById("transportMode").value;
            const defaults = { walking: "1.2", ubike: "2.5", scooter: "5.0", driving: "5.0" };
            if (defaults[mode]) document.getElementById("radiusKm").value = defaults[mode];
            refreshSummaryBar();
        }

        function detectUserGPS() {
            const statusEl = document.getElementById("locStatusMsg");
            if (!navigator.geolocation) {
                statusEl.innerText = "此裝置不支援定位";
                return;
            }
            statusEl.innerText = "⏳ 定位中...";
            navigator.geolocation.getCurrentPosition(
                (pos) => {
                    if (tourLocationLocked) return;
                    const lat = pos.coords.latitude.toFixed(4);
                    const lon = pos.coords.longitude.toFixed(4);
                    document.getElementById("inpLat").value = lat;
                    document.getElementById("inpLon").value = lon;
                    statusEl.innerText = `✅ 已取得目前位置`;
                },
                () => {
                    statusEl.innerText = "未授權定位，請允許定位權限後再點「重新定位」";
                },
                { enableHighAccuracy: true, timeout: 8000 }
            );
        }

        function renderFitTelemetry(tele, errMsg) {
            if (!tele) return;
            latestFitTelemetry = tele;
            document.getElementById("fitSteps").innerText = tele.step_count ?? "--";
            document.getElementById("fitKcal").innerText = tele.active_calories_kcal ?? "--";
            document.getElementById("fitHr").innerText = tele.heart_rate_avg_bpm ?? "--";

            const badge = document.getElementById("fitStatusBadge");
            if (tele.fit_connected) {
                badge.className = "pill pill-ok";
                badge.innerText = "已同步";
            } else {
                badge.className = "pill pill-info";
                badge.innerText = "未同步";
            }

            const levelNames = { high_active: "🏃 高活動量", moderate: "🚶 中等活動量", sedentary: "🪑 久坐少動" };
            const levelEl = document.getElementById("fitAutoLevelBadge");
            if (errMsg) {
                levelEl.style.color = "#fbbf24";
                levelEl.innerText = errMsg;
            } else {
                levelEl.style.color = "#6ee7b7";
                const lv = levelNames[tele.activity_level] || "🚶 一般活動";
                levelEl.innerText = tele.fit_connected ? `${lv}（已套用今日數據）` : "尚未同步，可上傳截圖或直接填步數";
            }
            refreshSummaryBar();
        }

        /* Downscale high-res mobile screenshots to max 1024px JPEG (~80KB) for fast reliable OCR */
        function compressImageToBase64(file, maxSide = 1024, quality = 0.85) {
            return new Promise((resolve, reject) => {
                const reader = new FileReader();
                reader.onerror = reject;
                reader.onload = () => {
                    const img = new Image();
                    img.onerror = reject;
                    img.onload = () => {
                        let w = img.width;
                        let h = img.height;
                        if (w > maxSide || h > maxSide) {
                            if (w >= h) { h = Math.round(h * maxSide / w); w = maxSide; }
                            else { w = Math.round(w * maxSide / h); h = maxSide; }
                        }
                        const canvas = document.createElement("canvas");
                        canvas.width = w;
                        canvas.height = h;
                        const ctx = canvas.getContext("2d");
                        ctx.drawImage(img, 0, 0, w, h);
                        const dataUrl = canvas.toDataURL("image/jpeg", quality);
                        resolve({ base64: dataUrl.split(",")[1], mime: "image/jpeg" });
                    };
                    img.src = reader.result;
                };
                reader.readAsDataURL(file);
            });
        }

        async function uploadHealthReportOCR(event) {
            const file = event.target.files && event.target.files[0];
            if (!file) return;
            event.target.value = "";

            const statusEl = document.getElementById("healthOcrStatus");
            statusEl.style.display = "block";
            statusEl.style.color = "#38bdf8";
            statusEl.innerText = "⏳ 正在辨識健檢報告中的數值...";

            try {
                const { base64, mime } = await compressImageToBase64(file, 1400, 0.88);
                const res = await fetch("/api/health/ocr", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({ image_base64: base64, mime_type: mime })
                });
                const data = await res.json();
                if (res.ok && data.status === "success" && data.extracted) {
                    const ex = data.extracted;
                    const fieldMap = {
                        gender: "inpGender",
                        age: "inpAge",
                        height_cm: "inpHeight",
                        weight_kg: "inpWeight",
                        blood_pressure_systolic: "inpSbp",
                        blood_pressure_diastolic: "inpDbp",
                        fasting_glucose_mg_dl: "inpGlucose",
                        uric_acid_mg_dl: "inpUric",
                        ldl_c_mg_dl: "inpLdl",
                        egfr_ml_min: "inpEgfr"
                    };
                    Object.entries(fieldMap).forEach(([k, domId]) => {
                        if (ex[k] !== undefined && ex[k] !== null) {
                            const el = document.getElementById(domId);
                            if (el) el.value = ex[k];
                        }
                    });
                    if (Array.isArray(ex.allergens)) {
                        ex.allergens.forEach(aKey => {
                            const cb = document.getElementById("allg_" + aKey);
                            if (cb) cb.checked = true;
                        });
                    }
                    updateClinicalRuleBadges();
                    const names = (data.recognized_fields || []).join("、");
                    statusEl.style.color = "#6ee7b7";
                    statusEl.innerText = `✅ 已自動帶入 ${data.recognized_count || 0} 項數值${names ? "（" + names + "）" : ""}，請確認無誤`;
                } else {
                    statusEl.style.color = "#fbbf24";
                    statusEl.innerText = data.error || "讀不到健檢數值，請換一張較清楚的照片或直接填寫";
                }
            } catch (err) {
                statusEl.style.color = "#f87171";
                statusEl.innerText = "上傳失敗，請稍後再試或直接填寫數值";
            }
        }

        async function uploadWearableScreenshot(event) {
            const file = event.target.files && event.target.files[0];
            if (!file) return;
            event.target.value = "";

            const levelEl = document.getElementById("fitAutoLevelBadge");
            levelEl.style.color = "#38bdf8";
            levelEl.innerText = "⏳ 正在辨識截圖中的步數與熱量...";

            try {
                const { base64, mime } = await compressImageToBase64(file);
                const res = await fetch("/api/wearable/screenshot", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({ image_base64: base64, mime_type: mime, custom_profile: getCustomProfile() })
                });
                const data = await res.json();
                if (res.ok && data.status === "success" && data.telemetry) {
                    renderFitTelemetry(data.telemetry, "");
                    document.getElementById("inpManualSteps").value = data.telemetry.step_count;
                    document.getElementById("inpManualKcal").value = data.telemetry.active_calories_kcal;
                    document.getElementById("inpManualHr").value = data.telemetry.heart_rate_avg_bpm;
                } else {
                    levelEl.style.color = "#fbbf24";
                    levelEl.innerText = data.error || "讀不到步數，請換一張截圖或直接填寫步數";
                }
            } catch (err) {
                levelEl.style.color = "#f87171";
                levelEl.innerText = "上傳失敗，請稍後再試或直接填寫步數";
            }
        }

        async function applyManualWearable() {
            const stepsRaw = document.getElementById("inpManualSteps").value;
            if (stepsRaw === "" || isNaN(parseInt(stepsRaw, 10))) {
                alert("請輸入今日步數");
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
                if (data.telemetry) renderFitTelemetry(data.telemetry, data.telemetry.artifact_warning || "");
            } catch (err) {
                alert("套用失敗，請稍後再試");
            }
        }

        async function syncInitialWearable() {
            try {
                const res = await fetch("/api/wearable/sync", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({ custom_profile: getCustomProfile() })
                });
                const data = await res.json();
                if (data.telemetry) renderFitTelemetry(data.telemetry, "");
            } catch (_) {}
        }

        function formatMarkdown(text) {
            if (!text) return "";
            let html = text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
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
            document.getElementById("chatInput").value = text;
            sendChatMessage();
        }

        function appendUserBubble(text) {
            const stream = document.getElementById("chatStream");
            const div = document.createElement("div");
            div.className = "msg-row user";
            div.innerHTML = `<div class="avatar user">👤</div><div class="msg-bubble">${text.replace(/</g, "&lt;")}</div>`;
            stream.appendChild(div);
            stream.scrollTop = stream.scrollHeight;
        }

        function appendLoadingBubble() {
            const stream = document.getElementById("chatStream");
            const div = document.createElement("div");
            div.className = "msg-row agent";
            div.id = "loadingBubble";
            div.innerHTML = `<div class="avatar agent">🥗</div><div class="msg-bubble" style="color: #9ca3af;">⏳ 正在幫你搜尋附近合適的餐點...</div>`;
            stream.appendChild(div);
            stream.scrollTop = stream.scrollHeight;
        }

        function removeLoadingBubble() {
            const el = document.getElementById("loadingBubble");
            if (el) el.remove();
        }

        async function callChatApi(msg, opts = {}) {
            appendLoadingBubble();
            const lat = parseFloat(document.getElementById("inpLat").value);
            const lon = parseFloat(document.getElementById("inpLon").value);
            try {
                const res = await fetch("/api/chat", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({
                        message: msg,
                        custom_profile: getCustomProfile(),
                        activity_preset: "google_fit_auto",
                        live_telemetry: latestFitTelemetry,
                        meal_type: document.getElementById("mealType").value,
                        lat: Number.isFinite(lat) ? lat : 25.0135,
                        lon: Number.isFinite(lon) ? lon : 121.5342,
                        radius_km: parseFloat(document.getElementById("radiusKm").value) || 1.2,
                        transport_mode: document.getElementById("transportMode").value || "walking",
                        allergens: getCheckedAllergens(),
                        excluded_categories: document.getElementById("chkExcludeConv").checked ? ["便利商店"] : [],
                        allow_repeat_stores: !!opts.allowRepeatStores
                    })
                });
                const data = await res.json();
                removeLoadingBubble();
                renderAgentChatResponse(data);
            } catch (err) {
                removeLoadingBubble();
                const stream = document.getElementById("chatStream");
                const div = document.createElement("div");
                div.className = "msg-row agent";
                div.innerHTML = `<div class="avatar agent">🥗</div><div class="msg-bubble">網路忙線中，請再試一次。</div>`;
                stream.appendChild(div);
            }
        }

        async function sendChatMessage() {
            const input = document.getElementById("chatInput");
            const msg = input.value.trim();
            if (!msg) return;
            input.value = "";
            appendUserBubble(msg);
            await callChatApi(msg);
        }

        function buildSelectedMealCardHtml(meal) {
            const tIcon = meal.transport_icon || "🚶";
            const tLabel = meal.transport_label || "步行";
            const tMin = meal.travel_time_min || meal.walking_time_min || 5;
            const mapsUrl = meal.maps_url || ("https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(meal.store_name || meal.dish_name));
            const mapsLabel = meal.maps_label || "開啟 Google 地圖導航";
            return `
                <div class="selected-meal-card">
                    <div style="font-size:12px; font-weight:700; color:#34d399; margin-bottom:4px;">✅ 已選定餐點・立即出發</div>
                    <div style="font-weight:700; font-size:15.5px; color:#f9fafb;">${meal.dish_name}</div>
                    <div style="font-size:12.5px; color:#d1d5db; margin-top:4px;">
                        ${meal.store_name} · ${tIcon} ${meal.distance_km}km (${tLabel}約${tMin}分) · NT$${meal.price_twd}
                    </div>
                    <div class="nutri-mini-grid">
                        <div><div class="n-lbl">熱量</div><div class="n-val" style="color:#38bdf8;">${meal.calories_kcal}</div></div>
                        <div><div class="n-lbl">蛋白質</div><div class="n-val">${meal.protein_g}g</div></div>
                        <div><div class="n-lbl">脂肪</div><div class="n-val">${meal.fat_g}g</div></div>
                        <div><div class="n-lbl">鈉</div><div class="n-val" style="color:#34d399;">${meal.sodium_mg}mg</div></div>
                    </div>
                    <a class="maps-cta-btn" href="${mapsUrl}" target="_blank" rel="noopener noreferrer">🗺️ ${mapsLabel}</a>
                    <div style="display:flex; gap:8px; margin-top:8px;">
                        <button class="card-btn" onclick="sendQuickPrompt('換別家看看')">🔄 想換別家</button>
                    </div>
                </div>
            `;
        }

        function renderAgentChatResponse(data) {
            tourLastChat = data;
            if (data.metabolic_budget) {
                document.getElementById("chipBudget").innerText = `🎯 建議 ${data.metabolic_budget.target_meal_calories} kcal`;
            }
            if (data.telemetry) {
                renderFitTelemetry(data.telemetry, "");
            }
            if (data.intent_info && Array.isArray(data.intent_info.excluded_categories)) {
                if (data.intent_info.excluded_categories.includes("便利商店")) {
                    document.getElementById("chkExcludeConv").checked = true;
                }
            }
            if (data.intent_info && Array.isArray(data.intent_info.included_categories)) {
                if (data.intent_info.included_categories.includes("便利商店")) {
                    document.getElementById("chkExcludeConv").checked = false;
                }
            }

            // If user accepted/confirmed a meal via chat text, render clean confirmation + Google Maps card (no re-recommendation)
            if (data.action === "meal_selected" && data.selected_meal) {
                const stream = document.getElementById("chatStream");
                const div = document.createElement("div");
                div.className = "msg-row agent";
                div.innerHTML = `
                    <div class="avatar agent">🥗</div>
                    <div class="msg-bubble">${buildSelectedMealCardHtml(data.selected_meal)}</div>
                `;
                stream.appendChild(div);
                stream.scrollTop = stream.scrollHeight;
                return;
            }

            let cardsHtml = "";
            if (data.recommendations && data.recommendations.length > 0) {
                const cardItems = data.recommendations.map((m, idx) => {
                    lastRecommendationsMap[m.meal_id] = m;
                    const rClass = idx === 1 ? "rank-2" : (idx === 2 ? "rank-3" : "");
                    const tIcon = m.transport_icon || "🚶";
                    const tLabel = m.transport_label || "步行";
                    const tMin = m.travel_time_min || m.walking_time_min || 5;
                    const mapsUrl = m.maps_url || ("https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(m.store_name || m.dish_name));
                    const safeDish = String(m.dish_name || "").replace(/'/g, "\\'");
                    return `
                        <div class="chat-meal-card">
                            <div>
                                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                                    <span class="rank-tag ${rClass}">推薦 ${m.rank} · ${m.store_category || "餐廳"}</span>
                                    <span style="font-size:12px; color:#9ca3af;">NT$${m.price_twd}</span>
                                </div>
                                <div style="font-weight:700; font-size:14.5px; color:#f9fafb;">${m.dish_name}</div>
                                <div style="font-size:12px; color:#9ca3af; margin-top:3px; line-height:1.45;">
                                    ${m.store_name} · ${tIcon} ${m.distance_km}km (${tLabel}約${tMin}分)
                                    <a class="card-map-link" href="${mapsUrl}" target="_blank" rel="noopener noreferrer">📍 地圖</a>
                                </div>
                                <div class="nutri-mini-grid">
                                    <div><div class="n-lbl">熱量</div><div class="n-val" style="color:#38bdf8;">${m.calories_kcal}</div></div>
                                    <div><div class="n-lbl">蛋白質</div><div class="n-val">${m.protein_g}g</div></div>
                                    <div><div class="n-lbl">脂肪</div><div class="n-val">${m.fat_g}g</div></div>
                                    <div><div class="n-lbl">鈉</div><div class="n-val" style="color:#34d399;">${m.sodium_mg}mg</div></div>
                                </div>
                            </div>
                            <div class="card-btn-row">
                                <button class="card-btn c-accept" onclick="selectMealAndNavigate('${m.meal_id}')">🗺️ 選這個・導航</button>
                                <button class="card-btn" onclick="triggerCardFeedback('${m.meal_id}', '${safeDish}', 'too_oily')">🥗 換更清淡</button>
                                <button class="card-btn" onclick="triggerCardFeedback('${m.meal_id}', '${safeDish}', 'skip')">⏭️ 換一家</button>
                            </div>
                        </div>
                    `;
                }).join("");
                cardsHtml = `<div class="chat-cards-grid">${cardItems}</div>`;
            }

            let expandHtml = "";
            if (data.suggested_radius_km && (!data.recommendations || data.recommendations.length === 0)) {
                const nextR = Number(data.suggested_radius_km);
                const repeatBtn = data.action === "ask_expand_radius"
                    ? `<button class="card-btn" onclick="repeatCurrentRadiusSearch()">🔄 重新看原本範圍</button>`
                    : "";
                expandHtml = `
                    <div class="card-btn-row" style="margin-top: 12px;">
                        <button class="card-btn c-accept" onclick="expandRadiusAndSearch(${nextR})">🔍 擴大範圍到 ${nextR} km 搜尋</button>
                        ${repeatBtn}
                    </div>
                `;
            }

            const stream = document.getElementById("chatStream");
            const div = document.createElement("div");
            div.className = "msg-row agent";
            div.innerHTML = `
                <div class="avatar agent">🥗</div>
                <div class="msg-bubble">
                    ${formatMarkdown(data.reply)}
                    ${cardsHtml}
                    ${expandHtml}
                </div>
            `;
            stream.appendChild(div);
            stream.scrollTop = stream.scrollHeight;
        }

        async function expandRadiusAndSearch(nextRadius) {
            const sel = document.getElementById("radiusKm");
            if (sel) {
                const valStr = String(nextRadius);
                const exists = Array.from(sel.options).some(o => parseFloat(o.value) === Number(nextRadius));
                if (!exists) {
                    const opt = document.createElement("option");
                    opt.value = valStr;
                    opt.text = `${nextRadius} km`;
                    sel.appendChild(opt);
                }
                const matchOpt = Array.from(sel.options).find(o => parseFloat(o.value) === Number(nextRadius));
                if (matchOpt) sel.value = matchOpt.value;
            }
            refreshSummaryBar();
            const msg = `擴大搜尋範圍到 ${nextRadius} km，幫我找新店家`;
            appendUserBubble(msg);
            await callChatApi(msg);
        }

        async function repeatCurrentRadiusSearch() {
            const msg = "重新看一次目前範圍內的推薦";
            appendUserBubble(msg);
            await callChatApi(msg, { allowRepeatStores: true });
        }

        function selectMealAndNavigate(mealId) {
            const meal = lastRecommendationsMap[mealId];
            if (!meal) return;

            const mapsUrl = meal.maps_url || ("https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(meal.store_name || meal.dish_name));

            // 1. Open Google Maps synchronously inside user click event (prevents mobile popup blocking!)
            window.open(mapsUrl, "_blank", "noopener,noreferrer");

            // 2. Render clean confirmation + navigation card directly (no redundant AI dialogue or re-recommendation)
            appendUserBubble(`就吃【${meal.dish_name}】`);
            const stream = document.getElementById("chatStream");
            const div = document.createElement("div");
            div.className = "msg-row agent";
            div.innerHTML = `
                <div class="avatar agent">🥗</div>
                <div class="msg-bubble">${buildSelectedMealCardHtml(meal)}</div>
            `;
            stream.appendChild(div);
            stream.scrollTop = stream.scrollHeight;

            // 3. Log online preference feedback silently in background
            fetch("/api/feedback", {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify({ meal_id: mealId, feedback_type: "accept" })
            }).catch(() => {});
        }

        async function triggerCardFeedback(mealId, dishName, feedbackType) {
            const labelMap = {
                too_oily: `【${dishName}】太油太鹹了，換更清淡一點的`,
                skip: `換別家看看`
            };
            appendUserBubble(labelMap[feedbackType]);
            try {
                await fetch("/api/feedback", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({ meal_id: mealId, feedback_type: feedbackType })
                });
            } catch (_) {}
            await callChatApi(labelMap[feedbackType]);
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
            const h = new Date().getHours();
            document.getElementById("mealType").value = h < 10 ? "breakfast" : (h < 15 ? "lunch" : "dinner");
            updateClinicalRuleBadges();
            refreshSummaryBar();
            detectUserGPS();
            syncInitialWearable();
            const qs = new URLSearchParams(location.search);
            if (qs.get("tour") === "1") {
                qs.delete("tour");
                const rest = qs.toString();
                history.replaceState(null, "", location.pathname + (rest ? "?" + rest : ""));
                setTimeout(startTour, 500);
            }
        };

        /* ===== v2.7 Presentation Tour Mode ===== */
        const TOUR_PROMPTS = {{ tour_prompts|tojson }};
        const TOUR_PERSONA = {{ tour_persona|tojson }};
        const TOUR_GROUPS = [
            { key: "common", title: "常用問法" },
            { key: "unexpected", title: "你可能沒想到可以這樣問" },
            { key: "followup", title: "拿到推薦之後可以這樣回" }
        ];
        let tourIdx = -1;
        let tourBusy = false;
        let tourLastChat = null;
        let tourLocationLocked = false;
        const tourEls = {};

        function tourIsMobile() { return window.innerWidth <= 900; }
        function tourEsc(s) {
            return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
        }
        function tourSleep(ms) { return new Promise(r => setTimeout(r, ms)); }
        function tourSet(id, v) { const el = document.getElementById(id); if (el) el.value = v; }
        function tourCardOf(id) { const el = document.getElementById(id); return el ? el.closest(".side-card") : null; }
        function tourHasRecs() {
            return !!(tourLastChat && Array.isArray(tourLastChat.recommendations) && tourLastChat.recommendations.length);
        }

        function tourApplyHealth() {
            const p = TOUR_PERSONA;
            tourSet("inpGender", p.gender); tourSet("inpAge", p.age);
            tourSet("inpHeight", p.height_cm); tourSet("inpWeight", p.weight_kg);
            tourSet("inpSbp", p.sbp); tourSet("inpDbp", p.dbp); tourSet("inpGlucose", p.glucose);
            tourSet("inpUric", p.uric); tourSet("inpLdl", p.ldl); tourSet("inpEgfr", p.egfr);
            updateClinicalRuleBadges();
            return "已填入：男性、52 歲、血壓 145/92、尿酸 7.8。紅框的欄位就是超過門檻的數值。";
        }
        function tourApplyAllergens() {
            ALLERGEN_KEYS.forEach(k => {
                const el = document.getElementById("allg_" + k);
                if (el) el.checked = TOUR_PERSONA.allergens.includes(k);
            });
            return "已勾選：花生、蝦／蟹。";
        }
        async function tourApplyActivity() {
            const p = TOUR_PERSONA;
            tourSet("inpManualSteps", p.steps); tourSet("inpManualKcal", ""); tourSet("inpManualHr", p.heart_rate);
            await applyManualWearable();
            const note = document.getElementById("fitAutoLevelBadge");
            return note && note.innerText ? "系統回應：" + note.innerText : "已套用。";
        }
        function tourApplyLocation() {
            const p = TOUR_PERSONA;
            tourSet("transportMode", p.transport_mode); onTransportChange();
            tourSet("inpLat", p.lat); tourSet("inpLon", p.lon);
            tourLocationLocked = true;
            const s = document.getElementById("locStatusMsg");
            if (s) s.innerText = "📍 " + p.location_label;
            document.getElementById("chkExcludeConv").checked = !!p.exclude_convenience;
            refreshSummaryBar();
            return "已設定：台大公館、騎 YouBike 搜尋 2.5 km、不推薦超商。按「📍 重新定位」可以改回目前位置。";
        }

        const TOUR_STEPS = [
            {
                title: "NutriAgent 在做什麼",
                target: null,
                body: "告訴它你想吃什麼，它會依你的健檢數值、過敏食材、今天的運動量和所在位置，從附近的店挑出三個可以吃的選項。",
                example: "52 歲、血壓和尿酸都偏高、對花生和蝦過敏，中午站在公館的便當店門口，不知道該吃什麼。接下來每一步都用這個人示範。"
            },
            {
                title: "第 1 步：填健檢數值",
                target: () => tourCardOf("inpSbp"), drawer: true,
                body: "填身高、體重和健檢報告上的數字。超過臨床門檻的欄位會變紅，下方會出現這個人吃飯要遵守的規則。",
                example: "血壓 145/92、尿酸 7.8 → 出現「低鈉・非油炸」和「低普林」兩條規則，之後所有推薦都要先通過它們。",
                apply: tourApplyHealth, focus: "activeRuleBadges"
            },
            {
                title: "不想手打？拍健檢報告",
                target: () => document.getElementById("btnHealthOcr"), drawer: true,
                body: "拍紙本健檢報告，或健康存摺 App 的截圖，系統會讀出數字自動填進上面的欄位。",
                example: "拍一張寫著「血壓 138/88、尿酸 7.6」的報告 → 兩個欄位自動帶入，紅字規則跟著更新。（這個功能需要設定 Gemini 金鑰）"
            },
            {
                title: "第 2 步：勾選過敏或不吃的食材",
                target: () => tourCardOf("allg_peanuts"), drawer: true,
                body: "含有這些食材的餐點，在排序之前就會被刪掉，語言模型完全看不到。",
                example: "勾「花生」「蝦／蟹」→ 標示含花生、甲殼類，或籠統標成「海鮮」的餐點，全部排除。",
                apply: tourApplyAllergens
            },
            {
                title: "第 3 步：今天動了多少",
                target: () => tourCardOf("inpManualSteps"), drawer: true,
                body: "上傳運動 App 的截圖，或直接輸入手錶上的步數，系統會判斷今天的活動量，決定這一餐能吃多少熱量。",
                example: "輸入 15,000 步、心率 65 → 步數很多但心跳很慢，系統判斷可能是騎車或坐車時手環誤記，改以 2,500 步計算，不會因此讓你多吃。",
                apply: tourApplyActivity, focus: "fitAutoLevelBadge"
            },
            {
                title: "第 4 步：位置與交通方式",
                target: () => tourCardOf("transportMode"), drawer: true,
                body: "系統會抓手機定位，再依交通方式決定要找多遠的店。不想吃超商也可以直接排除。",
                example: "把位置設在台大公館、改騎 YouBike（搜尋 2.5 km），並勾選不推薦超商。",
                apply: tourApplyLocation, focus: "chkExcludeConv"
            },
            {
                title: "目前的設定一眼看完",
                target: () => document.querySelector(".summary-bar"),
                body: "這一列顯示這一餐的建議熱量、今天的步數和交通方式。點一下可以回去改設定。",
                example: "同一個人，剛重訓完和整天坐著不動，系統算出的這一餐建議熱量不一樣。等一下問問題時可以注意這個數字。"
            },
            {
                title: "第 5 步：直接問",
                target: () => document.querySelector(".input-dock"), wide: true, gallery: ["common", "unexpected", "followup"],
                body: "用平常說話的方式問就可以，不用選單。點下面任何一句會直接送出。",
                example: null
            },
            {
                title: "看推薦結果",
                target: () => {
                    const rows = document.querySelectorAll("#chatStream .msg-row.agent");
                    return rows.length ? rows[rows.length - 1] : document.getElementById("chatStream");
                },
                gallery: ["followup"], scrollBlock: "start", corner: "left",
                body: "每道推薦都附上熱量、蛋白質、鈉和距離。這些數字直接取自資料庫，不讓語言模型自己寫，按地圖按鈕可以直接導航。",
                example: "看完推薦不滿意，直接用一句話回它，系統會調整口味偏好再排一次。"
            },
            {
                title: "導覽結束",
                target: null,
                body: "剛才套用的範例資料會保留，可以直接接著示範。想從頭再看一次，按右上角的「🎓 導覽」。",
                example: "也可以試著把尿酸改回 5.5，再問一次「排骨便當為什麼不能吃？」，看看擋下的原因少了哪一條。"
            }
        ];
        const TOUR_RESULT_STEP = TOUR_STEPS.findIndex(s => s.title === "看推薦結果");

        function startTour() {
            if (tourEls.root) endTour();
            const root = document.createElement("div");
            root.className = "tour-root";
            root.innerHTML = '<div class="tour-dim"></div><div class="tour-spot"></div><div class="tour-card" role="dialog" aria-live="polite"></div>';
            document.body.appendChild(root);
            tourEls.root = root;
            tourEls.dim = root.querySelector(".tour-dim");
            tourEls.spot = root.querySelector(".tour-spot");
            tourEls.card = root.querySelector(".tour-card");
            document.addEventListener("keydown", tourKey);
            window.addEventListener("resize", tourReposition);
            document.addEventListener("scroll", tourReposition, true);
            tourGo(0);
        }

        function endTour() {
            if (!tourEls.root) return;
            tourEls.root.remove();
            Object.keys(tourEls).forEach(k => delete tourEls[k]);
            document.removeEventListener("keydown", tourKey);
            window.removeEventListener("resize", tourReposition);
            document.removeEventListener("scroll", tourReposition, true);
            tourIdx = -1;
            tourBusy = false;
        }

        function tourKey(e) {
            if (tourIdx < 0) return;
            if (e.key === "Escape") { endTour(); return; }
            const tag = (e.target && e.target.tagName) || "";
            if (["INPUT", "TEXTAREA", "SELECT"].includes(tag) || tourBusy) return;
            if (e.key === "ArrowRight") { e.preventDefault(); tourGo(tourIdx + 1); }
            if (e.key === "ArrowLeft") { e.preventDefault(); tourGo(tourIdx - 1); }
        }

        async function tourGo(i) {
            if (!tourEls.root || i < 0 || i >= TOUR_STEPS.length) return;
            tourIdx = i;
            const st = TOUR_STEPS[i];
            if (tourIsMobile()) {
                const open = document.getElementById("settingsSidebar").classList.contains("open");
                if (st.drawer && !open) { openDrawer(); await tourSleep(300); }
                if (!st.drawer && open) { closeDrawer(); await tourSleep(300); }
            }
            if (tourIdx !== i || !tourEls.root) return;
            const el = st.target ? st.target() : null;
            if (el) el.scrollIntoView({ block: tourIsMobile() ? "start" : (st.scrollBlock || "center"), behavior: "auto" });
            tourRenderCard(st, i);
            requestAnimationFrame(tourReposition);
        }

        function tourRenderGallery(keys) {
            const hasRecs = tourHasRecs();
            return '<div class="tour-gallery">' + TOUR_GROUPS.filter(g => keys.includes(g.key)).map(g => {
                const items = TOUR_PROMPTS.map((p, idx) => ({ p, idx })).filter(x => x.p.group === g.key);
                const locked = g.key === "followup" && !hasRecs;
                const note = locked ? '<div class="tour-note">要先有一次推薦結果，這一組才能用。</div>' : "";
                return '<div><div class="tour-group-title">' + tourEsc(g.title) + '</div>' + note + '<div class="tour-q-grid">' +
                    items.map(x => '<button class="tour-q" ' + (locked ? "disabled" : "") + ' onclick="tourAsk(' + x.idx + ')">' +
                        tourEsc(x.p.text) + '<small>' + tourEsc(x.p.hint) + '</small></button>').join("") +
                    '</div></div>';
            }).join("") + '</div>';
        }

        function tourRenderCard(st, i) {
            const last = i === TOUR_STEPS.length - 1;
            let html = '<div class="tour-head"><span class="tour-count">導覽 ' + (i + 1) + ' / ' + TOUR_STEPS.length +
                '</span><button class="tour-x" onclick="endTour()" aria-label="結束導覽">✕</button></div>';
            html += '<h3>' + tourEsc(st.title) + '</h3><p class="tour-body">' + tourEsc(st.body) + '</p>';
            if (st.example) {
                html += '<div class="tour-example"><div class="tour-ex-lbl">範例</div><p>' + tourEsc(st.example) + '</p>';
                if (st.apply) html += '<button class="tour-apply" onclick="tourRunApply()">套用範例</button><div class="tour-apply-msg"></div>';
                html += '</div>';
            }
            if (st.gallery) html += tourRenderGallery(st.gallery);
            html += '<div class="tour-nav"><button onclick="tourGo(' + (i - 1) + ')" ' + (i === 0 ? "disabled" : "") + '>← 上一步</button>' +
                '<button class="tour-next" onclick="' + (last ? "endTour()" : "tourGo(" + (i + 1) + ")") + '">' + (last ? "完成" : "下一步 →") + '</button></div>';
            html += '<div class="tour-kbd">鍵盤 ← → 切換步驟，Esc 結束</div>';
            const card = tourEls.card;
            card.className = "tour-card" + (st.wide ? " wide" : "");
            card.innerHTML = html;
            card.scrollTop = 0;
        }

        async function tourRunApply() {
            const st = TOUR_STEPS[tourIdx];
            if (!st || !st.apply || tourBusy) return;
            const btn = tourEls.card.querySelector(".tour-apply");
            const msg = tourEls.card.querySelector(".tour-apply-msg");
            tourBusy = true;
            if (btn) btn.disabled = true;
            try {
                const text = await st.apply();
                if (msg) msg.innerText = text || "";
            } catch (_) {
                if (msg) msg.innerText = "套用失敗，請再試一次。";
            }
            tourBusy = false;
            if (btn) btn.disabled = false;
            if (tourIsMobile() && st.focus) {
                // The bottom sheet covers the lower half on phones: lift the visible effect above it
                const f = document.getElementById(st.focus);
                const body = f ? f.closest(".sidebar-body") : null;
                if (f && body) {
                    f.scrollIntoView({ block: "start", behavior: "auto" });
                    body.scrollTop -= Math.round(window.innerHeight * 0.18);
                }
            }
            requestAnimationFrame(tourReposition);
        }

        async function tourAsk(idx) {
            const p = TOUR_PROMPTS[idx];
            if (!p || tourBusy) return;
            tourBusy = true;
            tourEls.card.querySelectorAll("button").forEach(b => { if (!b.classList.contains("tour-x")) b.disabled = true; });
            const wait = document.createElement("div");
            wait.className = "tour-wait";
            wait.innerText = "⏳ 已送出「" + p.text + "」，等待回覆…";
            tourEls.card.appendChild(wait);
            document.getElementById("chatInput").value = p.text;
            await sendChatMessage();
            tourBusy = false;
            if (tourEls.root) tourGo(TOUR_RESULT_STEP);
        }

        function tourReposition() {
            if (tourIdx < 0 || !tourEls.root) return;
            const st = TOUR_STEPS[tourIdx];
            const el = st.target ? st.target() : null;
            const spot = tourEls.spot, card = tourEls.card, dim = tourEls.dim;
            card.classList.remove("center", "sheet");
            card.style.left = ""; card.style.top = "";
            if (!el) {
                spot.style.display = "none";
                dim.classList.add("show");
                card.classList.add("center");
                return;
            }
            dim.classList.remove("show");
            spot.style.display = "block";
            const vw = window.innerWidth, vh = window.innerHeight, pad = 6, gap = 14, m = 12;
            const raw = el.getBoundingClientRect();
            const r = {
                left: Math.max(raw.left, 4), right: Math.min(raw.right, vw - 4),
                top: Math.max(raw.top, 4), bottom: Math.min(raw.bottom, vh - 4)
            };
            spot.style.left = (r.left - pad) + "px";
            spot.style.top = (r.top - pad) + "px";
            spot.style.width = Math.max(0, r.right - r.left + pad * 2) + "px";
            spot.style.height = Math.max(0, r.bottom - r.top + pad * 2) + "px";
            if (tourIsMobile()) { card.classList.add("sheet"); return; }
            const cw = card.offsetWidth, ch = card.offsetHeight;
            let left, top;
            if (st.corner === "left") { left = m; top = vh - ch - m; }
            else if (r.right + gap + cw <= vw - m) { left = r.right + gap; top = r.top; }
            else if (r.left - gap - cw >= m) { left = r.left - gap - cw; top = r.top; }
            else if (r.top - gap - ch >= m) { top = r.top - gap - ch; left = r.left; }
            else if (r.bottom + gap + ch <= vh - m) { top = r.bottom + gap; left = r.left; }
            else { left = vw - cw - m; top = vh - ch - m; }
            left = Math.min(Math.max(left, m), vw - cw - m);
            top = Math.min(Math.max(top, m), vh - ch - m);
            card.style.left = left + "px";
            card.style.top = top + "px";
        }
    </script>
</body>
</html>
"""


def build_profile_from_request(data: dict) -> dict:
    """Build operational clinical profile from user-submitted custom_profile or fallback profile_id."""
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
        session.get("fit_telemetry", {}).get("fit_connected")
        or tokens.get(active_provider)
        or (active_provider in LATEST_DEVICE_PUSH)
        or os.environ.get(agent.iot.SUPPORTED_PROVIDERS.get(active_provider, {}).get("access_token_env", ""), "")
    )
    return render_template_string(
        HTML_TEMPLATE,
        provider_oauth_map=oauth_map,
        any_oauth_enabled=any(oauth_map.values()),
        fit_connected=fit_connected,
        tour_prompts=TOUR_EXAMPLE_PROMPTS,
        tour_persona=TOUR_DEMO_PERSONA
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
        return jsonify({"status": "error", "message": f"尚未設定 {meta['client_id_env']}"}), 400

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
        form = {"code": code, "grant_type": "authorization_code", "redirect_uri": redirect_uri}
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


@app.route("/api/health/ocr", methods=["POST"])
def api_health_ocr():
    """Gemini Vision OCR endpoint for Taiwan health checkup reports & 健康存摺 screenshots."""
    try:
        data = request.get_json() or {}
        image_b64 = (data.get("image_base64") or "").strip()
        mime_type = (data.get("mime_type") or "image/jpeg").strip()
        if not image_b64:
            return jsonify({"status": "error", "error": "未收到圖片。"}), 400

        extracted, err = agent.drl.extract_health_report_from_image(image_b64, mime_type=mime_type)
        if err or not extracted:
            return jsonify({
                "status": "error",
                "error": err or "健檢報告辨識失敗",
                "debug_error": agent.drl.last_api_error
            }), 400

        labels = agent.drl.HEALTH_OCR_FIELD_LABELS
        recognized_fields = [labels[k] for k in extracted.keys() if k in labels]
        if extracted.get("allergens"):
            recognized_fields.append("過敏原")

        return jsonify({
            "status": "success",
            "extracted": extracted,
            "recognized_fields": recognized_fields,
            "recognized_count": len(recognized_fields)
        })
    except Exception as exc:
        return jsonify({"status": "error", "error": f"健檢圖片處理失敗：{exc}"}), 500


@app.route("/api/wearable/screenshot", methods=["POST"])
def api_wearable_screenshot():
    """Gemini Vision OCR endpoint for Mi Fitness, Google Fit, Apple Health, Garmin, Samsung screenshots."""
    try:
        data = request.get_json() or {}
        image_b64 = (data.get("image_base64") or "").strip()
        mime_type = (data.get("mime_type") or "image/jpeg").strip()

        extracted, err = agent.drl.extract_wearable_from_image(image_b64, mime_type=mime_type)
        if err or not extracted:
            return jsonify({
                "status": "error",
                "error": err or "截圖辨識失敗",
                "debug_error": agent.drl.last_api_error
            }), 400

        steps = extracted.get("step_count")
        kcal = extracted.get("active_calories_kcal")
        hr = extracted.get("heart_rate_avg_bpm")
        if steps is None and kcal is None:
            return jsonify({
                "status": "error",
                "error": "這張圖裡找不到步數或卡路里，請上傳有顯示步數的畫面或直接輸入步數。"
            }), 400

        app_name = str(extracted.get("app_name") or "健康 App").strip()
        tele = agent.iot.parse_device_push_payload(
            {
                "provider": "apple_health" if "apple" in app_name.lower() else "health_connect",
                "steps": int(steps or 0),
                "active_kcal": kcal,
                "heart_rate": hr,
            },
            default_provider="health_connect",
        )
        tele["provider_name"] = app_name
        session["fit_telemetry"] = tele
        return jsonify({"status": "success", "telemetry": tele, "extracted": extracted})
    except Exception as exc:
        return jsonify({"status": "error", "error": f"截圖處理失敗：{exc}"}), 500


@app.route("/api/wearable/manual", methods=["POST"])
def api_wearable_manual():
    """Quick input for normal users to enter watch steps (with optional kcal/HR) and auto-classify."""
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
    tele["provider_name"] = "手錶數據"
    session["fit_telemetry"] = tele
    return jsonify({"status": "success", "telemetry": tele})


@app.route("/api/wearable/push", methods=["POST"])
def api_wearable_push():
    """Unified webhook receiver for Apple Health Shortcuts and Android Health Connect."""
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
    """Fetch today's telemetry from active wearable session or cloud API."""
    data = request.get_json() or {}
    provider = str(data.get("provider") or session.get("active_wearable_provider") or "google_fit").lower()
    if provider not in agent.iot.SUPPORTED_PROVIDERS:
        provider = "google_fit"

    user_profile = build_profile_from_request(data)
    meta = agent.iot.SUPPORTED_PROVIDERS[provider]

    if session.get("fit_telemetry", {}).get("fit_connected") and not data.get("access_token"):
        return jsonify({"status": "success", "telemetry": session["fit_telemetry"]})

    if meta.get("mode") == "device_webhook":
        cached = LATEST_DEVICE_PUSH.get(provider)
        if cached:
            session["fit_telemetry"] = cached
            return jsonify({"status": "success", "telemetry": cached})
        return jsonify({"status": "unlinked", "telemetry": agent.iot.static_estimate(user_profile, provider=provider)})

    incoming_token = (data.get("access_token") or "").strip()
    if incoming_token:
        _set_session_token(provider, incoming_token)

    token = _get_session_tokens().get(provider) or os.environ.get(meta["access_token_env"], "").strip()
    if token:
        tele, err = agent.iot.fetch_from_provider(provider, token, user_profile=user_profile)
        if tele is not None:
            session["fit_telemetry"] = tele
            return jsonify({"status": "success", "telemetry": tele})
        return jsonify({"status": "fallback", "telemetry": agent.iot.static_estimate(user_profile, provider=provider), "error": err})

    return jsonify({"status": "unlinked", "telemetry": agent.iot.static_estimate(user_profile, provider=provider)})


@app.route("/api/config", methods=["POST"])
def api_config():
    data = request.get_json() or {}
    if data.get("reset_chat"):
        agent.clear_conversation()
        session.pop("excluded_categories", None)
        session.pop("last_recommended_meals", None)
        session.pop("recommended_stores", None)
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
        excluded_categories = list(data.get("excluded_categories") or [])
        allow_repeat_stores = bool(data.get("allow_repeat_stores", False))

        # Restore per-user session state cleanly across Gunicorn workers
        saved_recs = session.get("last_recommended_meals")
        if saved_recs:
            agent.last_recommended_meals = saved_recs
        agent.session_excluded_categories = set(session.get("excluded_categories") or [])
        agent.session_recommended_stores = set(session.get("recommended_stores") or [])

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
            wearable_provider=provider,
            excluded_categories=excluded_categories,
            allow_repeat_stores=allow_repeat_stores
        )

        # Persist compact session state across Gunicorn workers
        session["excluded_categories"] = sorted(agent.session_excluded_categories)
        session["recommended_stores"] = sorted(agent.session_recommended_stores)[-30:]
        if result.get("recommendations"):
            session["last_recommended_meals"] = [
                {
                    "meal_id": m.get("meal_id"),
                    "dish_name": m.get("dish_name"),
                    "store_name": m.get("store_name"),
                    "store_category": m.get("store_category"),
                    "price_twd": m.get("price_twd"),
                    "distance_km": m.get("distance_km"),
                    "transport_icon": m.get("transport_icon"),
                    "transport_label": m.get("transport_label"),
                    "travel_time_min": m.get("travel_time_min"),
                    "calories_kcal": m.get("calories_kcal"),
                    "protein_g": m.get("protein_g"),
                    "fat_g": m.get("fat_g"),
                    "sodium_mg": m.get("sodium_mg"),
                    "maps_url": m.get("maps_url"),
                    "maps_label": m.get("maps_label"),
                }
                for m in result["recommendations"][:3]
            ]

        return jsonify(result)
    except Exception as exc:
        return jsonify({
            "status": "error",
            "reply": f"系統暫時無法處理，請稍後再試。（{exc}）",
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
    resp = {
        "status": "ok",
        "service": "NutriAgent",
        "gemini_configured": agent.drl.is_gemini_configured,
        "gemini_model": agent.drl.model_name
    }
    if request.args.get("probe") == "1":
        reply = agent.drl._call_gemini_api("Reply OK", max_output_tokens=16)
        resp["probe_ok"] = bool(reply)
        resp["last_used_model"] = agent.drl.last_used_model
        resp["last_api_error"] = agent.drl.last_api_error
    return jsonify(resp), 200


@app.route("/api/feedback", methods=["POST"])
def api_feedback():
    data = request.get_json() or {}
    meal_id = data.get("meal_id", "")
    feedback_type = data.get("feedback_type", "skip")
    return jsonify(agent.handle_user_feedback(meal_id, feedback_type))


if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0" if os.environ.get("PORT") else "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    print(f"NutriAgent running at http://{host}:{port}")
    app.run(host=host, port=port, debug=False)
