import sys
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(sys.argv[1], headless=True, viewport={"width":1440,"height":900})
    pg = ctx.pages[0] if ctx.pages else ctx.new_page()
    pg.goto("https://portal.krateo.dev/controller-builder", wait_until="domcontentloaded")
    pg.wait_for_timeout(8000)
    pg.screenshot(path=sys.argv[2])
    t = pg.inner_text("body")
    print(pg.url); print(t[:600].replace("\n"," | "))
    ctx.close()
