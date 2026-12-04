"""Capture the actual offline Web UI as a short GIF (no API keys)."""
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from io import BytesIO

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:8765"

def main():
    server = subprocess.Popen([sys.executable, "-m", "code_council", "serve",
                               "--config", str(ROOT / "examples/agents.mock.toml")])
    try:
        for _ in range(100):
            try:
                with urllib.request.urlopen(URL + "/api/config", timeout=1):
                    break
            except OSError:
                if server.poll() is not None:
                    raise RuntimeError("Demo server exited")
                time.sleep(.1)
        else:
            raise RuntimeError("Demo server did not start")
        frames, durations = [], []
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1100, "height": 780}, device_scale_factor=1)
            page.goto(URL)
            page.locator("#chips .chip").first.wait_for()
            page.evaluate("""() => {
              const label = document.createElement('div');
              label.textContent = 'OFFLINE DEMO · Mock findings, not real AI analysis';
              label.style.cssText = 'position:fixed;bottom:0;left:0;right:0;background:#23334b;color:white;padding:8px;text-align:center;z-index:9999;font:14px system-ui';
              document.body.appendChild(label);
            }""")
            def capture(ms):
                frames.append(Image.open(BytesIO(page.screenshot(animations="disabled"))).convert("RGB"))
                durations.append(ms)
            capture(1500)
            page.get_by_role("tab", name="Compare two versions").click()
            page.locator("#old").fill((ROOT / "examples/orders_old.py").read_text())
            page.locator("#new").fill((ROOT / "examples/orders_new.py").read_text())
            page.locator("#lang").fill("Python")
            capture(3000)
            page.locator("#run").click()
            page.locator("#results").wait_for(state="visible")
            page.locator("#judge").scroll_into_view_if_needed()
            page.wait_for_timeout(800)
            capture(3500)
            page.locator("#reviewers").scroll_into_view_if_needed()
            page.wait_for_timeout(500)
            capture(2500)
            browser.close()
        output = ROOT / "docs/demo.gif"
        frames[0].save(output, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True)
        print(output)
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()

if __name__ == "__main__":
    main()
