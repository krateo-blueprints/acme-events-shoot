"""Open a recorder's browser profile headed so a person signs in; exits once the portal is past the login.

The recorder never types credentials: this window is for you. Each persona in the Acme Events cast films
from their own profile, so each one is signed in once, here.

    python3 bench/signin.py            # marta  -> pw-profile-pb   (the admin account)
    python3 bench/signin.py luca       # luca   -> pw-profile-luca
    python3 bench/signin.py sara       # sara   -> pw-profile-sara
    python3 bench/signin.py paolo      # paolo  -> pw-profile-paolo

It checks afterwards that the portal really stored the user you meant (localStorage K_user), because a
profile signed in as the wrong person only shows up at the edit.
"""
import os
import sys
import time

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from rec_common import PERSONAS, profile_for  # noqa: E402  the cast, and where each one's profile lives

PERSON = (sys.argv[1] if len(sys.argv) > 1 else "marta").lower()
if PERSON not in PERSONAS:
    sys.exit(f"unknown persona {PERSON!r} — one of {', '.join(PERSONAS)}")
PROFILE = profile_for(PERSON)
WANT = PERSONAS[PERSON][1]
URL = "https://portal.krateo.dev"
print(f"{PERSON}: sign in as {WANT!r} — profile {os.path.basename(PROFILE)}")

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(PROFILE, headless=False, ignore_https_errors=True,
                                               viewport={"width": 1440, "height": 900})
    pg = ctx.pages[0] if ctx.pages else ctx.new_page()
    pg.goto(f"{URL}/blueprint-builder", wait_until="domcontentloaded")
    print("Sign in in the browser window (up to 5 min)...", flush=True)
    t0 = time.time()
    ok = False
    while time.time() - t0 < 300:
        pg.wait_for_timeout(2000)
        try:
            body = pg.locator("body").inner_text(timeout=3000)
        except Exception:
            continue
        login = ("/login" in pg.url or "Session expired" in body or "Sign In" in body
                 or pg.locator("input[type=password]").count() > 0)
        if not login and "Blueprint Builder" in body:
            ok = True
            break
    pg.wait_for_timeout(3000)  # let the token land in storage
    who = ""
    if ok:
        try:
            who = pg.evaluate("() => { try { return (JSON.parse(localStorage.getItem('K_user') || '{}')"
                              ".user || {}).username || '' } catch (e) { return '' } }")
        except Exception:
            who = ""
    ctx.close()
    if not ok:
        print("NOT SIGNED IN (timed out)")
        sys.exit(1)
    if who != WANT:
        print(f"WRONG USER: the portal stored {who!r}, this profile is {PERSON}'s and wants {WANT!r}. "
              f"Sign out in that window and run it again.")
        sys.exit(2)
    print(f"SESSION OK — {PERSON} signed in as {who}")
    sys.exit(0)
