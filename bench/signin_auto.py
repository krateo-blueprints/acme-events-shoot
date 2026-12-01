"""Sign a persona's recorder profile in without anyone typing — for the Acme Events cast only.

bench/signin.py stays the way in for the owner's own account: it opens a window and never touches credentials.
These three are different. luca, sara and paolo are demo users the owner created on the demo cluster, and each User CR names
the Secret holding its password (`spec.passwordRef`), so this reads that Secret and drives the portal's own
login form (antd labels "Username" / "Password", button "Sign In" — LoginForm.tsx).

The password is passed to the browser and never printed, never written to disk, never put in argv.

    python3 bench/signin_auto.py luca
    python3 bench/signin_auto.py luca sara paolo
    HEADED=1 python3 bench/signin_auto.py sara      # watch it

It only succeeds when the portal ends up with that persona in localStorage K_user, which is what
rec_common.signed_in() checks at the head of every take.
"""
import os
import subprocess
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from rec_common import KUBECTL, PERSONAS, URL, profile_for  # noqa: E402


def password_of(user):
    """The password from the Secret the User CR points at. Returned, never logged."""
    ref = subprocess.run(
        KUBECTL + ["-n", "krateo-system", "get", "users.basic.authn.krateo.io", user, "-o",
                   "jsonpath={.spec.passwordRef.namespace} {.spec.passwordRef.name} {.spec.passwordRef.key}"],
        capture_output=True, text=True, timeout=60)
    if ref.returncode != 0 or len(ref.stdout.split()) != 3:
        raise SystemExit(f"{user}: cannot read spec.passwordRef — {ref.stderr.strip() or ref.stdout.strip()}")
    ns, name, key = ref.stdout.split()
    got = subprocess.run(KUBECTL + ["-n", ns, "get", "secret", name, "-o", f"jsonpath={{.data.{key}}}"],
                         capture_output=True, text=True, timeout=60)
    if got.returncode != 0 or not got.stdout.strip():
        raise SystemExit(f"{user}: cannot read secret {ns}/{name} key {key} — {got.stderr.strip()}")
    import base64
    return base64.b64decode(got.stdout.strip()).decode()


def sign_in(persona):
    user = PERSONAS[persona][1]
    profile = profile_for(persona)
    pw = password_of(user)
    print(f"{persona}: signing {user} into {os.path.basename(profile)}…", flush=True)
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            profile, headless=not os.environ.get("HEADED"), ignore_https_errors=True,
            viewport={"width": 1440, "height": 900})
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        try:
            pg.goto(f"{URL}/login", wait_until="domcontentloaded")
            pg.get_by_label("Username").fill(user)
            pg.get_by_label("Password").fill(pw)
            pg.get_by_role("button", name="Sign In").click()
            pg.wait_for_url(lambda u: "/login" not in u, timeout=45000)
            pg.wait_for_timeout(2500)  # let the token land in storage
            who = pg.evaluate("() => { try { return (JSON.parse(localStorage.getItem('K_user') || '{}')"
                              ".user || {}).username || '' } catch (e) { return '' } }")
        finally:
            ctx.close()
    if who != user:
        raise SystemExit(f"{persona}: the portal stored {who!r}, expected {user!r} — profile left as it is")
    print(f"  ✓ {persona} signed in as {who}")


if __name__ == "__main__":
    people = [a.lower() for a in sys.argv[1:]] or ["luca", "sara", "paolo"]
    for person in people:
        if person not in PERSONAS:
            raise SystemExit(f"unknown persona {person!r} — one of {', '.join(PERSONAS)}")
    for person in people:
        sign_in(person)
