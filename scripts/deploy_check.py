"""
NutriAgent - AI Agent Pre-flight Verification & Deploy Trigger Script
Module: scripts/deploy_check.py
Usage:
  python scripts/deploy_check.py                  # Run all 4 safety & pipeline checks
  python scripts/deploy_check.py --trigger-render # Trigger Render Deploy Hook after passing
"""

import argparse
import io
import os
import re
import subprocess
import sys
import unittest
import urllib.request
from pathlib import Path

# Force UTF-8 console output on Windows
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src.recommender import load_local_env

SECRET_PATTERNS = [
    re.compile(r"AIzaSy[0-9A-Za-z_\-]{25,}"),
    re.compile(r"AQ\.[0-9A-Za-z_\-]{30,}"),
]


def check_deployment_files() -> bool:
    print("[1/4] 檢查部署必要檔案與環境範本 (Deployment Assets)...")
    required = [
        "app.py",
        "requirements.txt",
        "render.yaml",
        "Procfile",
        ".env.example",
        ".gitignore",
        "data/meal_catalog.json",
        "data/sample_health_reports.json",
    ]
    missing = [rel for rel in required if not (ROOT_DIR / rel).is_file()]
    if missing:
        print(f"  ❌ FAIL: 缺少必要檔案: {', '.join(missing)}")
        return False

    req_text = (ROOT_DIR / "requirements.txt").read_text(encoding="utf-8")
    if "gunicorn" not in req_text.lower():
        print("  ❌ FAIL: requirements.txt 缺少 gunicorn 生產伺服器依賴。")
        return False

    print("  ✅ PASS: 部署必要檔案與 gunicorn 依賴皆齊全。")
    return True


def check_pipeline_and_tests() -> bool:
    print("[2/4] 執行單元測試、KPI 檢核與 Flask 端點乾跑 (Pipeline Dry-run)...")
    # 1. Run unit tests (isolated offline)
    loader = unittest.TestLoader()
    suite = loader.discover(str(ROOT_DIR / "tests"), pattern="test_*.py")
    runner = unittest.TextTestRunner(stream=io.StringIO(), verbosity=1)
    result = runner.run(suite)
    if not result.wasSuccessful():
        print(f"  ❌ FAIL: 單元測試未通過 (失敗={len(result.failures)}, 錯誤={len(result.errors)})")
        return False

    # 2. Verify Flask /healthz and / without leaking API keys
    from app import app, agent

    client = app.test_client()
    hz = client.get("/healthz")
    if hz.status_code != 200 or hz.get_json().get("status") != "ok":
        print(f"  ❌ FAIL: /healthz 異常 (status={hz.status_code})")
        return False

    html = client.get("/").get_data(as_text=True)
    if agent.drl.api_key and agent.drl.api_key in html:
        print("  ❌ CRITICAL FAIL: 前端 HTML 意外包含 API Key！")
        return False

    print(f"  ✅ PASS: {result.testsRun}/{result.testsRun} 單元測試通過，/healthz 正常，前端零金鑰暴露。")
    return True


def check_git_secrets_leak() -> bool:
    print("[3/4] 執行 Git 機敏資訊與 .env 外洩掃描 (Git Secrets Check)...")
    try:
        # Check tracked .env files
        ls_res = subprocess.run(
            ["git", "ls-files", ".env"],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
            check=True,
        )
        if ls_res.stdout.strip():
            print("  ❌ CRITICAL FAIL: .env 已被 Git 追蹤！請立刻執行 `git rm --cached .env`。")
            return False

        # Check git status for any untracked/staged .env (excluding .env.example)
        st_res = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
            check=True,
        )
        for line in st_res.stdout.splitlines():
            path_part = line[3:].strip()
            if path_part == ".env" or (path_part.endswith("/.env")):
                print(f"  ❌ CRITICAL FAIL: 偵測到 .env 即將被提交至 Git: {line}")
                return False

        # Scan all tracked & untracked (non-ignored) text files for hardcoded Gemini keys
        all_files_res = subprocess.run(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
            check=True,
        )
        text_exts = {".py", ".md", ".yaml", ".yml", ".json", ".txt", ".html", ".js", ".bat", ".sh", ".example"}
        leaks = []
        for rel in all_files_res.stdout.splitlines():
            p = ROOT_DIR / rel
            if not p.is_file() or p.suffix.lower() not in text_exts:
                continue
            try:
                content = p.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            for pat in SECRET_PATTERNS:
                if pat.search(content):
                    leaks.append(rel)
                    break

        if leaks:
            print(f"  ❌ CRITICAL FAIL: 下列檔案疑似硬編碼真實 API Key: {', '.join(leaks)}")
            return False

        print("  ✅ PASS: .env 未被追蹤且所有待提交檔案皆無硬編碼 API Key 洩漏。")
        return True
    except Exception as e:
        print(f"  ⚠️ 無法執行 Git 檢查 ({e})，請手動確認 .env 未被追蹤。")
        return False


def trigger_render_hook() -> bool:
    print("[4/4] 檢查 Render Deploy Hook (Cloud Deploy Trigger)...")
    load_local_env()
    hook_url = os.getenv("RENDER_DEPLOY_HOOK_URL", "").strip()
    if not hook_url:
        print("  💡 SKIP: 未設定 RENDER_DEPLOY_HOOK_URL，請於推送至 GitHub 後在 Render 介面自動部署。")
        return True
    try:
        req = urllib.request.Request(hook_url, method="POST", headers={"User-Agent": "NutriAgent-DeployCheck/2.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            if resp.status in (200, 201):
                print(f"  🚀 PASS: Render Deploy Hook 觸發成功 (HTTP {resp.status})！")
                return True
            print(f"  ❌ FAIL: 非預期 HTTP 狀態碼 {resp.status}")
            return False
    except Exception as e:
        print(f"  ❌ FAIL: 觸發 Render Deploy Hook 失敗: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="NutriAgent Pre-flight Inspection & Deploy Helper")
    parser.add_argument("--trigger-render", action="store_true", help="Trigger Render Deploy Hook if configured")
    args = parser.parse_args()

    print("=" * 66)
    print("🤖 NutriAgent v2.0 起飛前安全與部署審查 (Pre-flight Check)")
    print("=" * 66)

    if not check_deployment_files():
        sys.exit(1)
    if not check_pipeline_and_tests():
        sys.exit(1)
    if not check_git_secrets_leak():
        sys.exit(1)
    if args.trigger_render:
        if not trigger_render_hook():
            sys.exit(1)
    else:
        print("[4/4] 略過 Webhook 觸發 (未帶 --trigger-render 參數)。")

    print("=" * 66)
    print("🎉 ALL CHECKS PASSED！可安全執行 `git push` 並部署至 Render。")
    print("=" * 66)


if __name__ == "__main__":
    main()
