"""
Render local HTML files to PNG / PDF with headless Google Chrome or Chromium.

Set CHROME_PATH to override the browser location.
"""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
]


def find_chrome() -> str:
    env = os.environ.get("CHROME_PATH")
    if env and Path(env).exists():
        return env
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"):
        found = shutil.which(name)
        if found:
            return found
    for c in _CANDIDATES:
        if Path(c).exists():
            return c
    raise RuntimeError("Chrome/Chromium not found: install it or set CHROME_PATH")


def _run(args):
    with tempfile.TemporaryDirectory() as profile:
        cmd = [find_chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars",
               "--no-first-run", "--no-default-browser-check", f"--user-data-dir={profile}",
               "--virtual-time-budget=3000"] + args
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)


def html_to_png(html: Path, png: Path, width: int, height: int, scale: float = 2.0) -> Path:
    png.parent.mkdir(parents=True, exist_ok=True)
    _run([f"--screenshot={png}", f"--window-size={width},{height}",
          f"--force-device-scale-factor={scale}", html.resolve().as_uri()])
    return png


def html_to_pdf(html: Path, pdf: Path) -> Path:
    pdf.parent.mkdir(parents=True, exist_ok=True)
    _run([f"--print-to-pdf={pdf}", "--no-pdf-header-footer", html.resolve().as_uri()])
    return pdf
