#!/usr/bin/env python3
"""Are the four shoot profiles still signed in? Ask the portal, not the filesystem.

    python3 check_personas.py            # all four
    python3 check_personas.py luca sara  # just these

A profile DIRECTORY existing proves nothing — that is all rec_common.preflight() can check before the
browser opens, and a Krateo session outlives neither a token expiry nor a second Chromium opening the same
single-writer profile. Both failures cost a take: the recorder launches, films the login page, and the gate
only fires seconds in. This asks the same question the portal asks itself — localStorage K_user's
`user.username`, which is what rec_common.signed_in() reads — from a cold headless launch per profile.

SERIALLY, one profile at a time, deliberately. Two Chromium instances on one persistent profile is exactly
what signed Marta out on 2026-10-05; running this in parallel would reproduce the bug it exists to catch.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["NO_VIDEO"] = "1"
import rec_common as rc  # noqa: E402  (NO_VIDEO must be set before launch() reads it)

from playwright.sync_api import sync_playwright  # noqa: E402

READ = ("() => { try { const u = (JSON.parse(localStorage.getItem('K_user') || '{}').user || {});"
        " return (u.username || '') + '|' + (u.displayName || '') } catch (e) { return '|' } }")


def check(persona):
    want = rc.PERSONAS[persona][1]
    prof = rc.profile_for(persona)
    if not os.path.isdir(prof):
        return False, f"no profile at {prof} — bench/signin_auto.py {persona}"
    with sync_playwright() as p:
        ctx, pg = rc.launch(p, out=None, record=False, persona=persona)
        try:
            pg.goto(rc.URL, wait_until="domcontentloaded", timeout=60000)
            pg.wait_for_timeout(2500)
            url, body = pg.url, pg.locator("body").inner_text()[:4000]
            got, shown = (pg.evaluate(READ) + "|").split("|")[:2]
        finally:
            ctx.close()
    if "/login" in url:
        return False, "on /login — the session is gone"
    if "ExpiredSignature" in body or "token is invalid" in body:
        return False, "the token has expired"
    if got != want:
        return False, f"signed in as {got!r}, not {want!r}"
    return True, f"{want}" + (f" (shown as {shown!r})" if shown and shown != want else "")


def main():
    names = sys.argv[1:] or list(rc.PERSONAS)
    bad = []
    for n in names:
        if n not in rc.PERSONAS:
            sys.exit(f"unknown persona {n!r} — one of {', '.join(rc.PERSONAS)}")
        ok, why = check(n)
        print(f"  {'✓' if ok else '✗'} {n:<6} {why}", flush=True)
        if not ok:
            bad.append(n)
    if bad:
        sys.exit(f"\n{len(bad)} profile(s) need signing in again:\n    python3 bench/signin_auto.py "
                 + " ".join(bad) + "\n(the owner's own account uses the headed bench/signin.py.)")
    print(f"\nall {len(names)} profiles are signed in — safe to film")


if __name__ == "__main__":
    main()
