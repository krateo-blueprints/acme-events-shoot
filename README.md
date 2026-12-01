# A Day at Acme Events — the shoot harness

Twelve demo videos: six chapters, each filmed twice — **by hand** and **with Agentiko** — in English and
Italian. Every take is a real Playwright session against a real Krateo cluster. Nothing is mocked, nothing
is staged in the browser, and every claim a caption makes is checked against the cluster before the frame
that carries it is kept.

The twelve are finished and published:

| | by hand | with Agentiko |
|---|---|---|
| 1 Controller Builder | 211.3 s | 218.8 s |
| 2 Blueprint Builder | 220.4 s | 130.1 s |
| 3 Portal Builder | 239.6 s | 117.5 s |
| 4 Ordering an event site | 188.9 s | 176.8 s |
| 5 Incident response | 211.5 s | 115.3 s |
| 6 Daily review | 145.8 s | 145.8 s |

## Running a take

```sh
CAPTIONS=off python3 rec_ch6_v2.py takes/ch6-b13          # a real take
CAPTIONS=off NO_VIDEO=1 python3 rec_ch6_v2.py out --dry-run   # rehearse every selector, write nothing
PREFLIGHT_ONLY=1 python3 rec_ch6_v2.py                    # just the preflight, no browser
```

**`CAPTIONS=off` is not optional.** The default burns the caption bar into the capture, which makes the
take English-only forever. With it off, the recorder writes `cues.json` — each caption's seconds *in the
cut mp4* — and `burn_captions.py` overlays a bar afterwards, once per language. One capture, two languages.

**A bare run IS the take.** There is no "just checking" mode other than the two flags above; the preflight
mutates fixtures. Use `PREFLIGHT_ONLY=1` or `--dry-run`.

## What every recorder does before it films

`rec_common.signed_in()` gates on four things, in this order, and refuses the take rather than producing
footage that has to be thrown away at the edit:

1. not on `/login`, and no `ExpiredSignature` in the body
2. the portal's own `localStorage.K_user.user.username` is the persona the take names
3. **the session token has more than 30 minutes left** — decoded locally from that same `K_user`
4. the browser is running the build the cluster is running (`filming_the_checked_build()`), with a CDP
   cache-disabled reload if it is not

Gate 3 exists because an expired token does not announce itself: every call 401s, so no page arms a
refresh subscription, so an SSE probe records **zero** `/refreshes` requests — which is indistinguishable
from the live-refresh transport being broken. That false signal cost a wrong hypothesis on 2026-10-10.
Gate 4 exists because a cached bundle survives a plain reload *and* a new tab.

## Never wait on the page

Most portal widgets **cannot** be pushed to over SSE. Every data grid is `userAccessFilter`-backed,
therefore uncached, therefore snowplow never issues it a refresh key: the marketplace grid, the blueprints
grid, the proposals and runs tables, and every list inside the composition detail cards. The furniture
pushes; the data does not. The only exceptions are the incidents widgets (`incidents-table`,
`incidents-awaiting`, `composition-incidents`).

So: **wait on the cluster, reach the page, never wait on the page.** A beat that sits on a mounted widget
waiting for its contents to change reads on camera as a product that should update itself and doesn't, and
then needs a visible reload to rescue it. `push-update-audit.md` has the measured map, the beats that were
re-scripted, and the ones still latent in chapters already shot.

## Layout

    rec_ch<N>.py / rec_ch<N>_v2.py   the twelve chapter recorders; _v2 is the "with Agentiko" track
    rec_bp_*, rec_cb_*, rec_pb_*     the builder recorders (blueprint / controller / portal)
    rec_common.py                    the harness: Take, gates, captions, personas, cutting
    rec_fixtures.py                  read-only fixture checks a blueprint chapter needs
    bench/signin.py, signin_auto.py  create a persona's browser profile (reads the password from the
                                     Secret the User CR points at — never a literal, never logged)
    burn_captions.py                 overlay the caption bar from cues.json, once per language
    slates.py                        covers, opening and closing cards, joined without re-encoding
    finish_take.py                   cut, time the captions through the cut, burn, size-check
    storyboard/                      the two storyboard pages and their builders
    takes/CANONICAL.json             which 24 files are the real deliverables (see below)

## Two traps worth knowing before you touch anything

**Several chapters have more than one take on disk, and picking by `find | head -1` gives you EN from one
directory and IT from another** — which looks exactly like a mismatched pair and is not one. Within any
take directory the two languages always match. `takes/CANONICAL.json` names the right 24 files. The
non-obvious one is chapter 3 by hand: `ch3-a-nsscoped`, not `ch3-a` or `ch3-a-new`.

**Playwright's `has_text` is a substring test over concatenated `textContent`.** It fails in two opposite
ways and the second is worse. A regex anchored `^field\b` matches *nothing* when antd renders a title and
its description as adjacent nodes. And a title that is a strict *prefix* of another resolves to the *wrong*
row — on 2026-10-10 an older proposal titled "Alert on Snowplow RBAC authorization failures" and this run's
"…and forbidden Kubernetes API calls" both returned the same y-coordinate, and a correctly ordered table
failed an ordering gate. Anchoring with `^` does not fix the prefix case. Read the row's first cell and
compare it whole. When a gate derives a *number* from a locator, the failure to fear is matching the wrong
element, not none: a zero makes you look, a confident wrong number does not.

## What is not in this repo

`takes/` (3.2 GB of captures and cuts) and `pw-profile-*/` (476 MB of Chromium profiles holding **live
session tokens**) are ignored from the first commit. Built storyboard HTML is ignored too — `build.py` and
`build_it.py` regenerate it from `story_data.py`, `it_content.py` and `blobs-storyboard-<lang>.json`, all
of which are committed.
