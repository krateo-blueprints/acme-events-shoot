import os, sys
from playwright.sync_api import sync_playwright
PROFILE = sys.argv[1]
with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(PROFILE, headless=True, viewport={"width":1440,"height":900})
    pg = ctx.pages[0] if ctx.pages else ctx.new_page()
    pg.goto("https://portal.krateo.dev/controller-builder", wait_until="domcontentloaded")
    pg.wait_for_timeout(6000)
    print("url", pg.url)
    print("build", pg.locator("text=/build 1\\.6\\./").first.inner_text(timeout=3000) if pg.locator("text=/build 1\\.6\\./").count() else "none")
    ctx.close()
