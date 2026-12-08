"""Screenshots der laufenden App in Handygröße (hell und dunkel) + Klick-Test auf der Karte.

Aufruf: .venv/bin/python tools/shots.py [http://localhost:8599]
"""
from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "shots"
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8599"
PAGES = ["heute", "karte", "tage", "stellplaetze", "ideen", "buchen", "infos"]


def wait_app(page):
    page.wait_for_selector('[data-testid="stApp"]', timeout=60000)
    page.wait_for_selector('h1', timeout=60000)
    page.wait_for_timeout(2500)
    for _ in range(60):
        if page.locator('[data-testid="stStatusWidget"]').count() == 0:
            break
        page.wait_for_timeout(500)
    page.wait_for_timeout(1500)


def main():
    OUT.mkdir(exist_ok=True)
    errors = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for scheme in ("light", "dark"):
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                color_scheme=scheme, is_mobile=True, has_touch=True)
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            for name in PAGES:
                page.goto(f"{BASE}/" if name == "heute" else f"{BASE}/{name}")
                wait_app(page)
                exc = page.locator('[data-testid="stException"]')
                if exc.count():
                    errors.append(f"{name}: " + exc.first.inner_text()[:500])
                page.screenshot(path=str(OUT / f"{scheme}-{name}.png"), full_page=False)
                page.screenshot(path=str(OUT / f"{scheme}-{name}-full.png"), full_page=True)
            # Klick auf einen Pin
            page.goto(f"{BASE}/karte")
            wait_app(page)
            frame = page.frame_locator('iframe[title="streamlit_folium.st_folium"]').first
            try:
                pin = frame.locator(".pin").nth(3)
                pin.click(timeout=10000, force=True)
                page.wait_for_timeout(2500)
                page.screenshot(path=str(OUT / f"{scheme}-karte-klick.png"), full_page=True)
            except Exception as e:  # noqa: BLE001
                errors.append(f"Pin-Klick: {e}")
            ctx.close()
        b.close()
    print("\n".join(errors) if errors else "keine Fehler")


if __name__ == "__main__":
    main()
