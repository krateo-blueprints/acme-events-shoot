"""What the six builder recorders share (Portal, Blueprint and Controller Builder; V1 by hand, V2 Agentiko).

Written for frontend 1.6.89 / portal 1.8.63 on the demo cluster, where every builder is a Builder CR mounted by
the generic ComposerHost. Selectors are the 1.6.89 source's own roles, labels and texts:

  ComposerHost header   Preview · Undo · Publish · Close draft (Popconfirm: "Close draft" kept / "Discard")
  person Publish        Alert "Published — the change request is open for review." + "Open change request"
  destination form      Modal "Where should this <kind> be committed?", okText "Confirm destination",
                        cancelText "Cancel publish" (publishTargetForm.tsx)
  THE FINAL CONFIRM     the blast-radius confirm (confirmModalProps.ts): title "Confirm N writes" / "Confirm write",
                        okText "Confirm N write(s)" or "Confirm create" — the only click that writes.

THE NAME. Every take names its artifact on the command line and refuses a name already used anywhere a publish
would collide: a draft record (krateo-preview ConfigMaps labelled krateo.io/draft-kind, annotation
krateo.io/draft-name), a BuilderPublish claim (krateo-system publish-<name>), or a repository in
krateo-platformops / krateo-blueprints. All read-only: kubectl get, gh api GET.

DRY RUNS. --stop-before-publish runs the take up to the blast-radius confirm, hovers its button, and stops
there; the confirm is then declined off camera (Cancel: nothing written). A dry run must be named dry-*,
and a real take must not be.

CAPTIONS. One factual sentence per step, under the top bar, in the empty row under it, held at least 3 s.
Two ways, same pixels:
  CAPTIONS=on  (default) a fixed overlay injected into the page, surviving navigation through sessionStorage.
  CAPTIONS=off the take is shot clean and cues.json records each caption's seconds IN THE CUT MP4 and where
               the bar would have sat; burn_captions.py overlays it afterwards, once per language. The holds
               still run, so the footage is frame-for-frame what CAPTIONS=on would have shot.

PERSONAS. A take films from its persona's own signed-in profile (PERSONAS below, PERSONA=… or run(persona=…)),
and signed_in() checks the portal's own K_user against it: a take shot as the wrong person only shows at the edit.
"""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import time

URL = "https://portal.krateo.dev"
HERE = os.path.dirname(os.path.abspath(__file__))
PROFILE = os.path.join(HERE, "pw-profile-pb")
if not os.environ.get("KUBE_CONTEXT"):
    sys.exit("set KUBE_CONTEXT to your kubectl context")
KUBECTL = ["kubectl", "--kubeconfig", os.path.expanduser("~/.kube/config"),
           "--context", os.environ["KUBE_CONTEXT"]]

# THE CAST (A Day at Acme Events). Each persona films from their own signed-in profile, because a take
# filmed as the wrong person is only visible at the edit. `user` is the username the portal stores in
# localStorage K_user, which signed_in() checks — Marta is the admin account, the other three are their own.
PERSONAS = {
    "marta": ("pw-profile-pb", "admin"),
    "luca": ("pw-profile-luca", "luca"),
    "sara": ("pw-profile-sara", "sara"),
    "paolo": ("pw-profile-paolo", "paolo"),
}
PERSONA = os.environ.get("PERSONA", "marta")

# CAPTIONS=off records the take with no caption bar and writes cues.json instead, so one capture can be
# burned once per language (burn_captions.py). CAPTIONS=on (the default) keeps the live bar, which is what
# the six builder recorders and every dry run use.
CAPTIONS = os.environ.get("CAPTIONS", "on")
REPO_ORGS = ("krateo-platformops", "krateo-blueprints")
# Owner decision 2026-09-29: the videos are filmed in the dark theme. The portal reads localStorage
# krateo-theme-mode first, then prefers-color-scheme; both are set so neither can win the other way.
THEME = os.environ.get("THEME", "dark")
W, H = (int(v) for v in os.environ.get("VIEWPORT", "1920x1080").split("x"))

# A visible pointer: a headless recording has no cursor, and a click nobody sees reads as a jump cut.
CURSOR_JS = """
(() => {
  if (window.__demoCursor) return;
  const add = () => {
    const d = document.createElement('div');
    d.style.cssText = 'position:fixed;left:0;top:0;width:22px;height:22px;margin:-11px 0 0 -11px;border-radius:50%;' +
      'background:rgba(17,178,226,.35);border:2px solid #11B2E2;z-index:2147483647;pointer-events:none;' +
      'transition:transform .12s ease;';
    document.documentElement.appendChild(d);
    window.__demoCursor = d;
    addEventListener('mousemove', e => { d.style.left = e.clientX + 'px'; d.style.top = e.clientY + 'px'; }, true);
    addEventListener('mousedown', () => { d.style.transform = 'scale(.7)'; }, true);
    addEventListener('mouseup', () => { d.style.transform = 'scale(1)'; }, true);
  };
  document.documentElement ? add() : addEventListener('DOMContentLoaded', add);
})();
"""

# The caption bar: bottom centre, above every modal (pointer-events none, so it never takes a click).
CAPTION_JS = """
(() => {
  if (window.__setCaption) return;
  let bar = null;
  const ensure = () => {
    if (bar && bar.isConnected) return bar;
    bar = document.createElement('div');
    bar.id = '__demoCaption';
    // Under the top bar, right of the breadcrumb (y 68-100): empty on every builder page, rail open or shut.
    // In the top bar it collided with the search box once the rail narrowed the bar; at the bottom it covered
    // the evidence (the live table's rows). One line, so a modal's title (top 100px) stays clear.
    bar.style.cssText = 'position:fixed;top:68px;transform:translateX(-50%);width:max-content;white-space:nowrap;' +
      'padding:4px 14px;border-radius:8px;background:rgba(17,178,226,.18);border:1px solid rgba(17,178,226,.6);color:#fff;' +
      'font:600 17px/1.3 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;text-align:center;' +
      'box-shadow:0 4px 16px rgba(0,0,0,.35);z-index:2147483646;pointer-events:none;transition:opacity .25s ease;';
    document.documentElement.appendChild(bar);
    return bar;
  };
  // Centred between the breadcrumb's end and the rail's left edge (or the window's), re-measured as the rail moves.
  const place = () => {
    if (!bar) return;
    const rail = [...document.querySelectorAll('aside,[role=complementary]')].map(e => e.getBoundingClientRect())
      .filter(r => r.width > 40 && r.top < 120 && r.right >= innerWidth - 2).sort((x, y) => x.left - y.left)[0];
    const L = 470, R = (rail ? rail.left : innerWidth) - 16;
    bar.style.left = Math.round((L + R) / 2) + 'px';
    bar.style.maxWidth = (R - L) + 'px';
    bar.style.whiteSpace = bar.scrollWidth > R - L ? 'normal' : 'nowrap';
  };
  setInterval(place, 400);
  window.__setCaption = (text) => {
    try { sessionStorage.setItem('__demoCaption', text || ''); } catch (e) {}
    const b = ensure();
    b.textContent = text || '';
    b.style.opacity = text ? '1' : '0';
    place();
  };
  const restore = () => { let t = ''; try { t = sessionStorage.getItem('__demoCaption') || ''; } catch (e) {} window.__setCaption(t); };
  document.documentElement ? restore() : addEventListener('DOMContentLoaded', restore);
})();
"""


# Where the bar WOULD be, asked of the page at caption time when CAPTIONS=off. The same L and R as place()
# above, so a burned caption lands exactly where the live one does — and the rail opening mid-take moves it,
# which is why this is measured per caption instead of assumed per take.
CAPTION_GEOM_JS = """
(() => {
  const rail = [...document.querySelectorAll('aside,[role=complementary]')].map(e => e.getBoundingClientRect())
    .filter(r => r.width > 40 && r.top < 120 && r.right >= innerWidth - 2).sort((x, y) => x.left - y.left)[0];
  const L = 470, R = (rail ? rail.left : innerWidth) - 16;
  return {cx: Math.round((L + R) / 2), max: Math.round(R - L)};
})()
"""


def profile_for(persona):
    if persona not in PERSONAS:
        raise SystemExit(f"unknown persona {persona!r} — one of {', '.join(PERSONAS)}")
    return os.path.join(HERE, PERSONAS[persona][0])


def args(default_out):
    p = argparse.ArgumentParser()
    p.add_argument("out", nargs="?", default=default_out, help="output directory")
    p.add_argument("--name", required=True, help="the artifact's name — fresh: no draft, claim or repo has it")
    p.add_argument("--stop-before-publish", action="store_true",
                   help="run up to the final (blast-radius) Publish confirm, then decline it off camera")
    a = p.parse_args()
    if not re.fullmatch(r"[a-z0-9]([a-z0-9-]*[a-z0-9])?", a.name) or len(a.name) > 36:
        sys.exit(f"--name {a.name!r}: lower-case letters, digits and dashes, at most 36 (publish-<name> ≤ 44)")
    if a.stop_before_publish and not a.name.startswith("dry-"):
        sys.exit("a dry run (--stop-before-publish) is named dry-*")
    if not a.stop_before_publish and a.name.startswith("dry-"):
        sys.exit("a real take is not named dry-* — that prefix is for dry runs")
    os.makedirs(a.out, exist_ok=True)
    return a


def kget(*a):
    """Read-only kubectl on 057. A failure is loud: a check that could not run proves nothing."""
    r = subprocess.run(KUBECTL + list(a), capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise SystemExit(f"kubectl {' '.join(a)} failed: {r.stderr.strip()}")
    return r.stdout


def name_taken(name):
    """Every place the name is already used, read-only. Empty means fresh."""
    taken = []
    out = kget("-n", "krateo-preview", "get", "configmaps", "-l", "krateo.io/draft-kind",
               "-o", "jsonpath={range .items[*]}{.metadata.name} {.metadata.annotations.krateo\\.io/draft-name}{'\\n'}{end}")
    for line in out.splitlines():
        cm, _, drafted = line.partition(" ")
        # Exact only: the record's own draft-name, or draft-<kind>-<owner>-<name> with no prefix before <name>.
        # A suffix match took draft-page-admin-dry-pb-v2-20261005-1 for pb-v2-20261005-1 (2026-10-05).
        if drafted in (name, f"page-{name}") or re.fullmatch(rf"draft-[a-z]+-[^-]+-{re.escape(name)}", cm):
            taken.append(f"draft record {cm} ({drafted})")
    claims = kget("-n", "krateo-system", "get", "builderpublishes", "-o", "name").split()
    taken += [f"claim {c}" for c in claims if c.split("/")[-1] in (f"publish-{name}", f"publish-page-{name}")]
    for org in REPO_ORGS:
        for repo in (name, f"page-{name}"):
            r = subprocess.run(["gh", "api", f"repos/{org}/{repo}", "--jq", ".full_name"], capture_output=True, text=True, timeout=30)
            if r.returncode == 0:
                # GitHub FOLLOWS A RENAME REDIRECT: after `gh repo rename`, the old path still answers 200
                # and returns the NEW full_name. Reading only the status code therefore reports a slug as
                # taken by the very repository that was renamed to free it (event-sites -> event-sites-take1,
                # 2026-10-06). The name is only really taken when GitHub hands back the name we asked for.
                got = r.stdout.strip()
                if got.lower() == f"{org}/{repo}".lower():
                    taken.append(f"repository {got}")
                else:
                    print(f"  (note) {org}/{repo} redirects to {got} — renamed away, so the name is free")
            elif "Not Found" not in (r.stdout + r.stderr):
                raise SystemExit(f"cannot tell whether {org}/{repo} exists: {(r.stdout + r.stderr).strip()}")
    return taken


def require_fresh(name):
    taken = name_taken(name)
    if taken:
        raise SystemExit(f"NAME TAKEN: {name} is already used — " + "; ".join(taken) + ". Pick a fresh name.")
    print(f"  ✓ {name} is fresh: no draft record, claim or repository has it")


def frontend_version():
    """The frontend image actually running on 057 — the build the take will be filmed on."""
    img = kget("-n", "krateo-system", "get", "deploy", "frontend",
               "-o", "jsonpath={.spec.template.spec.containers[0].image}")
    return img.rsplit(":", 1)[-1].strip()


def preflight_build(expect_frontend=None, persona=None):
    """The build and persona checks alone — for a segment that films an artifact which already exists."""
    if persona:
        if not os.path.isdir(profile_for(persona)):
            raise SystemExit(f"PREFLIGHT: no browser profile for {persona} at {profile_for(persona)}")
    if expect_frontend:
        got = frontend_version()
        if got != expect_frontend:
            raise SystemExit(f"PREFLIGHT: 057 runs frontend {got}; this recorder is written for {expect_frontend}.")
        print(f"  ✓ 057 runs frontend {got}, the build this recorder is written for")


def preflight(name, expect_frontend=None, persona=None):
    """Everything that is cheap to check and expensive to discover at the edit, before the browser opens.

    The 2 October series lost takes two ways: a draft record already held the name, and a take filmed on a
    build whose UI had moved since the recorder was written. Both are one read each."""
    if persona:
        profile_for(persona)  # raises on an unknown persona
        if not os.path.isdir(profile_for(persona)):
            raise SystemExit(f"PREFLIGHT: no browser profile for {persona} at {profile_for(persona)} — "
                             f"run bench/signin.py as {PERSONAS[persona][1]} first.")
    if expect_frontend:
        got = frontend_version()
        if got != expect_frontend:
            raise SystemExit(f"PREFLIGHT: 057 runs frontend {got}; this recorder is written for {expect_frontend}. "
                             "Roll the cluster or re-check the recorder against the running build — do not film.")
        print(f"  ✓ 057 runs frontend {got}, the build this recorder is written for")
    require_fresh(name)


# The agents a V2 turn reaches (Agentiko's own pod and the specialists it delegates to). nightly-review-agent and
# autopilot-bench run on their own schedules and are not ours to wait for.
TURN_AGENTS = ("autopilot-", "frontend-agent-", "core-provider-agent-", "snowplow-agent-", "helm-agent-", "k8s-agent-")


def agents_busy(window_s=120):
    """{pod: tool calls started in the last window} for every turn agent that is working — read-only kubectl logs."""
    pods = [n.split("/")[-1] for n in kget("-n", "krateo-system", "get", "pods", "-o", "name").split()]
    busy = {}
    for pod in pods:
        if pod.startswith(TURN_AGENTS) and not pod.startswith("autopilot-bench"):
            r = subprocess.run(KUBECTL + ["-n", "krateo-system", "logs", pod, f"--since={window_s}s"],
                               capture_output=True, text=True, timeout=60)
            calls = r.stdout.count("Tool execution started")
            if calls:
                busy[pod] = calls
    return busy


def wait_agents_idle(max_s=1200):
    """A V2 take never asks while another turn is still running server-side: an abandoned turn (its browser closed
    on a failed gate) keeps going — 2026-10-02 PB V2's ran ~16 min — and two turns at once share the agents."""
    end = time.time() + max_s
    while True:
        busy = agents_busy()
        if not busy:
            print("  ✓ the agents are idle (no tool call in 2 min)")
            return
        if time.time() > end:
            raise SystemExit(f"GATE FAILED: the agents are still busy after {max_s}s: {busy}")
        print(f"  · agents busy {busy} — waiting", flush=True)
        time.sleep(30)


class Take:
    """One take's clock, captions and gestures."""

    def __init__(self, pg, out):
        self.pg, self.out = pg, out
        self.t0 = time.time()
        self.marks = {"start": time.time()}
        self.beats = []
        self.geom = []  # one {cx, max} per beat, measured when CAPTIONS=off — see CAPTION_GEOM_JS

    # -- narration ---------------------------------------------------------------------------------
    def beat(self, ms, msg):
        print(f"  [{time.time() - self.t0:6.1f}s] · {msg}", flush=True)
        self.pg.wait_for_timeout(ms)

    CAPTION_HOLD = 3.0

    def caption(self, text):
        """One short factual sentence on screen, until the next — and never replaced before it can be read:
        an agent's turn can land three steps in one poll, and three captions in a second read as a flicker."""
        if self.beats:
            wait = self.CAPTION_HOLD - (time.time() - self.beats[-1][1])
            if wait > 0:
                self.pg.wait_for_timeout(int(wait * 1000))
        self.beats.append((text, time.time()))
        print(f"  ▶ {text}", flush=True)
        if CAPTIONS == "off":
            # No bar on screen: note where it would have been, and let the burn put it there afterwards.
            # The hold above still runs, so the footage is frame-for-frame what CAPTIONS=on would have shot.
            try:
                self.geom.append(self.pg.evaluate(CAPTION_GEOM_JS))
            except Exception:
                self.geom.append({"cx": 1187, "max": 1434})  # the rail-shut geometry at 1920 wide
            return
        self.geom.append(None)
        try:
            self.pg.evaluate("t => window.__setCaption && window.__setCaption(t)", text)
        except Exception as e:  # a navigation in flight: the init script restores it from sessionStorage
            print(f"    (caption deferred: {type(e).__name__})")
            try:
                self.pg.evaluate("t => sessionStorage.setItem('__demoCaption', t)", text)
            except Exception:
                pass

    @staticmethod
    def gate(ok, what):
        if not ok:
            raise SystemExit(f"GATE FAILED: {what}")
        print(f"  ✓ {what}")

    def mark(self, key):
        self.marks[key] = time.time()

    def waited(self, t_from, what):
        """An agent's turn is over: say on screen how long it really took, and mark the wait, so CUT_WAIT=1 can
        shorten it in the mp4 without hiding it (the caption states the real time either way)."""
        secs = time.time() - t_from
        self.marks.setdefault("waits", []).append((t_from, time.time()))
        self.caption(f"{what} — Agentiko's turn took {int(secs // 60)} min {int(secs % 60)} s.")
        return secs

    # -- gestures ----------------------------------------------------------------------------------
    def glide(self, loc, click=True):
        """Move the pointer to the element as a person would, then click it.

        THE CLICK FALLS BACK TO force=True, and that is deliberate. Twice on 2026-10-07 a control
        resolved visible/enabled/stable, then Playwright refused the click for the full 30 s default
        because the element sat outside the window viewport with an ancestor over its coordinates —
        `<main class="ant-layout-content">` for the rail's composer (ch6-B take 6, lost at 482 s) and
        `<div class="ant-row">` for the rail's suggestion chip (take 9, lost at 616 s). Both times the
        take died AFTER its gates had passed, to a blocker that was not real: scroll_into_view_if_needed
        moves the rail's own scroll container but cannot bring the box into the WINDOW viewport.

        So: a real click first, briefly, then one without the interception check. The element was
        already confirmed visible and enabled by the locator resolve above, and a genuinely absent or
        disabled control still fails there — what this refuses to do is lose a 10-minute take to an
        ancestor that merely overlaps. Worst case ~10 s instead of 30 s and a dead take.
        """
        loc.scroll_into_view_if_needed()
        box = loc.bounding_box()
        if box:
            self.pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, steps=28)
            self.pg.wait_for_timeout(250)
        if click:
            try:
                loc.click(timeout=5000)
            except Exception:
                loc.click(force=True, timeout=5000)

    def park(self, wait_ms=700):
        """The pointer off every chart (over the page title's empty right side), and its tooltip gone, before
        an evidence frame: a hovered slice leaves "count 42" over the pie (pb-v2b/pie-and-table.png)."""
        self.pg.mouse.move(1250, 150, steps=20)
        self.pg.wait_for_timeout(wait_ms)
        tips = self.pg.locator(".g2-tooltip, [class*='tooltip']").filter(has_text=re.compile(r"\d"))
        visible = [i for i in range(tips.count()) if tips.nth(i).is_visible()]
        if visible:
            print(f"  (park) {len(visible)} tooltip(s) still showing after parking")

    def type_slow(self, loc, text, delay=70):
        self.glide(loc)
        loc.fill("")
        loc.press_sequentially(text, delay=delay)

    def wait_for(self, predicate, seconds, every_ms=1000):
        end = time.time() + seconds
        while time.time() < end:
            try:
                if predicate():
                    return True
            except Exception:
                pass
            self.pg.wait_for_timeout(every_ms)
        return False

    # -- the rail ----------------------------------------------------------------------------------
    def rail(self):
        return self.pg.get_by_role("complementary").last

    def rail_text(self):
        return self.rail().inner_text()

    def open_rail_fresh(self):
        """The rail open, on a fresh thread: Agentiko reads its own history, and old turns can route around tools."""
        pg = self.pg
        toggle = pg.get_by_role("button", name="Autopilot").first   # the product's toggle label
        if toggle.get_attribute("aria-pressed") != "true":
            self.glide(toggle)
            self.beat(2000, "rail open")
        self.glide(pg.get_by_role("button", name="New thread"))
        self.mark("fresh")
        self.beat(1200, "fresh thread")

    def ask(self, text, delay=18):
        box = self.pg.get_by_placeholder("Ask Autopilot to do something…")
        # ch6-B, 2026-10-07: on the SECOND ask of a two-turn conversation, after a 7-minute run-polling
        # loop with ~20 reloads, the composer resolved visible/enabled/stable but sat outside the window
        # viewport with <main> over its coordinates, so the plain click spent its full 30 s retrying
        # against a false blocker and lost the take at 482 s. The click is only the human-like gesture —
        # press_sequentially targets `box` either way — so glide, try a real click briefly, then click
        # without the interception check rather than lose a take to it. A genuine missing composer still
        # fails, at the resolve step above.
        box.scroll_into_view_if_needed()
        self.glide(box)
        box.press_sequentially(text, delay=delay)
        self.beat(1200, "the ask, typed")
        box.press("Enter")

    # -- Publish -----------------------------------------------------------------------------------
    def publish(self, noun, expect_repo, stop_before, by_agentiko, blurb=None, owner=None):
        """From an open destination form (or the Publish button, by hand) through the blast-radius confirm.

        by_agentiko=False: press the composer's Publish first. True: Agentiko already asked, the form is open.
        Returns True when written, False when stopped before the final confirm.

        `owner` RETYPES the destination's Repository owner (an editable required Input,
        publishTargetForm.tsx). It matters for more than tidiness: the release workflow's index-package job
        reads krateo-blueprints/charts with an ORG secret, so a chart published outside krateo-blueprints is
        released but never added to the Marketplace's blueprints index — and then no tile exists to Install
        from. The portal's config defaults a CONTROLLER to krateo-platformops, so chapter 1 overrides it."""
        pg = self.pg
        if not by_agentiko:
            btn = pg.get_by_role("button", name="Publish", exact=True)
            self.gate(btn.is_enabled(), "Publish is on — the draft is the one Preview rendered")
            self.caption(f"Publish: Krateo asks where to commit the {noun} first.")
            self.glide(btn)
        else:
            self.caption(f"Agentiko asks the portal to publish the held {noun} — the draft Preview rendered, nothing else.")
            t_asked = time.time()
        form = pg.get_by_role("dialog").filter(has=pg.get_by_role("button", name="Confirm destination"))
        self.gate(self.wait_for(lambda: form.count() == 1 and form.is_visible(), 180),
                  f"the destination form opened ({noun})")
        if by_agentiko:
            self.marks.setdefault("waits", []).append((t_asked, time.time()))
            self.caption(f"Agentiko asked to publish the {noun}, {time.time() - t_asked:.0f} s later. "
                         "Nothing is written until a person confirms.")
        self.beat(1500, "destination form")
        text = form.inner_text()
        self.gate(f"Where should this {noun} be committed?" in text, f"the form asks where the {noun} is committed")
        if blurb:
            self.gate(blurb in text, f"the form says what a {noun} publish commits ({blurb!r})")
        if by_agentiko:
            self.gate("asked to publish this" in text, "the form says the agent, not a person, asked")
        owner_field = form.get_by_label("Repository owner")
        if owner and owner_field.input_value() != owner:
            self.caption(f"The destination: the {noun} is committed to {owner}, the organisation the "
                         "Marketplace index is built from.")
            self.type_slow(owner_field, owner, delay=55)
            self.beat(1200, f"owner retyped as {owner}")
        owner = owner_field.input_value()
        repo = form.get_by_label("Repository", exact=True).input_value()
        base = form.get_by_label("Base branch").input_value() if form.get_by_label("Base branch").count() else "?"
        print(f"  destination: {owner}/{repo} @ {base}")
        self.gate(owner and repo, f"the destination is filled ({owner}/{repo})")
        if expect_repo:
            self.gate(repo == expect_repo, f"the repository is named for the {noun} ({repo} == {expect_repo})")
        self.caption(f"The destination: {owner}/{repo}, a new repository named for the {noun}.")
        self.beat(2500, "the destination, readable")
        self.glide(form.get_by_role("button", name="Confirm destination"))

        # THE FINAL CONFIRM: the blast radius of the one claim.
        final = pg.get_by_role("dialog").filter(has=pg.get_by_role(
            "button", name=re.compile(r"^Confirm (\d+ writes?|create|write)$")))
        self.gate(self.wait_for(lambda: final.count() >= 1 and final.last.is_visible(), 60),
                  "the blast-radius confirm opened")
        final = final.last
        self.caption("The blast radius: one publish claim — a branch, its files and a change request.")
        self.beat(3500, "blast radius, readable")
        print("  BLAST RADIUS:", final.inner_text()[:600].replace("\n", " | "))
        ok = final.get_by_role("button", name=re.compile(r"^Confirm (\d+ writes?|create|write)$"))
        self.glide(ok, click=False)
        self.mark("armed")
        if stop_before:
            self.beat(2500, "DRY RUN — stopped before the final confirm")
            print("  ■ stopped before the final Publish confirm (--stop-before-publish)")
            return False
        self.caption("Confirmed. Krateo commits the files and opens the change request.")
        ok.click()
        self.mark("confirmed")
        self.beat(1500, "confirmed")
        return True

    def published_alert(self):
        """The composer's own answer to a person's Publish."""
        pg = self.pg
        alert = pg.get_by_text("Published — the change request is open for review.")
        denial = pg.locator(".ant-alert-warning").filter(has_text=re.compile(r"^Not published|denied|cancelled"))
        self.wait_for(lambda: alert.count() or denial.count(), 90)
        self.gate(not denial.count(), f"the publish was not refused ({denial.first.inner_text() if denial.count() else ''})")
        self.gate(alert.count() == 1, "the composer says: Published — the change request is open for review")
        self.glide(pg.get_by_role("link", name="Open change request").or_(pg.get_by_role("button", name="Open change request")).first, click=False)
        self.beat(3000, "published")

    def claim_exists(self, name):
        self.gate(self.wait_for(lambda: f"builderpublish.composition.krateo.io/publish-{name}" in
                                kget("-n", "krateo-system", "get", "builderpublishes", "-o", "name").split(), 60, 3000),
                  f"the claim publish-{name} is on the cluster (kubectl get, read-only)")

    def hub_row(self, hub, name, noun, max_s=480):
        """The hub's row for what was just published: its CHANGE REQUEST, not the draft.

        2026-10-02 (cb-v1-20261002-1): matching any row with the name found the Your drafts entry — "Previewed ·
        ready to publish", Resume, Discard — 27 s after the confirm, while the claim was still creating the repo.
        The change request opened ~3 min after the confirm. So: on a hub with a deliverables table ("… from this
        builder", or the portal hub's "Change requests from the builders"), its row; on the portal hub (no table), the published drafts entry — one with no Resume. The
        wait is captioned with its real length and marked, so the mp4 cut shortens it without hiding it."""
        pg = self.pg
        t_from = self.marks.get("confirmed", time.time())
        self.caption(f"Back on the {noun} hub. The change request opens once Krateo has pushed the branch.")
        pg.goto(f"{URL}{hub}", wait_until="domcontentloaded")
        self.beat(5000, "hub")
        table = pg.locator(".ant-card").filter(has_text=re.compile(r"from (this|the) builder", re.I)).locator(".ant-table-row")
        # The published entry says so; "no Resume" alone also matches Unowned drafts (Adopt · Discard).
        listed = (pg.locator(".ant-list-item").filter(has_text=name).filter(has_text=re.compile(r"Published"))
                  .filter(has_not=pg.get_by_role("button", name="Resume")))

        def row():
            """The row once it IS the change request. A deliverables row reads "Publishing" until the PR opens
            (cb-v2-20261002-1, 99 s in), so the PR's ref ("#1") is required; the status word is the hub's own.
            The PR table is always preferred: the portal hub draws its drafts list before its "Change requests
            from the builders" card, and a first poll took the drafts entry (pb-v1-20261002-1's tail). The drafts
            entry is accepted only on a hub that has drawn no change-request card 15 s in."""
            r = table.filter(has_text=name).filter(has_text=re.compile(r"#\d+"))
            if r.count():
                return r
            has_card = pg.locator(".ant-card").filter(has_text=re.compile(r"from (this|the) builder", re.I)).count()
            if not has_card and time.time() - t_wait > 15 and listed.count():
                return listed
            return None

        t_wait = time.time()
        found = None
        while time.time() - t_wait < max_s:
            found = row()
            if found:
                break
            self.beat(15000, "waiting for the change request — reload")
            pg.reload(wait_until="domcontentloaded")
            self.beat(4000, "reloaded")
        if time.time() - t_wait > 20:
            self.marks.setdefault("hub_waits", []).append((t_wait + 6, time.time()))
        self.gate(found is not None, f"the hub lists {name}'s change request (waited {time.time() - t_wait:.0f}s)")
        text = found.first.inner_text().replace("\n", " | ")
        print("  HUB ROW:", text)
        self.gate("Resume" not in text and "ready to publish" not in text and re.search(r"#\d+|Published", text),
                  f"the row is the change request, not the draft ({text})")
        secs = time.time() - t_from
        if "confirmed" in self.marks and self.marks["confirmed"] > self.marks.get("open", 0):
            self.caption(f"The change request, opened {int(secs // 60)} min {int(secs % 60)} s after the confirm, awaiting review.")
        else:
            self.caption("The change request, open and awaiting review.")
        found.first.scroll_into_view_if_needed()
        self.glide(found.first, click=False)
        self.beat(5000, "the change-request row")

    def decline_final_confirm(self):
        """Off camera, after a dry run: decline the blast-radius confirm — nothing is written."""
        try:
            for d in self.pg.get_by_role("dialog").all():
                # ^Confirm — not a list of three verbs. The product words this itself: "Confirm create",
                # "Confirm 2 writes", "Confirm update". The old regex missed "Confirm update" outright, so a
                # dry run armed at an edit was never auto-declined and the dialog was left open on screen.
                if d.is_visible() and d.get_by_role("button", name=re.compile(r"^Confirm\b")).count():
                    d.get_by_role("button", name="Cancel").click()
                    self.pg.wait_for_timeout(1500)
                    print("  (dry run) blast-radius confirm declined — nothing written")
        except Exception as e:
            print(f"  (dry run) decline: {e}")

    # -- output ------------------------------------------------------------------------------------
    def write_beats(self, at=None):
        at = at or (lambda t: round(t - self.marks.get("open", self.marks["start"]), 1))
        beats = [(text, at(t)) for text, t in self.beats]
        with open(os.path.join(self.out, "beats.json"), "w") as f:
            json.dump(beats, f, indent=1)
        return beats


def launch(p, out, record=True, persona=None):
    opts = {"headless": not os.environ.get("HEADED"), "ignore_https_errors": True, "viewport": {"width": W, "height": H},
            "color_scheme": THEME}
    if record and not os.environ.get("NO_VIDEO"):
        opts.update(record_video_dir=out, record_video_size={"width": W, "height": H})
    ctx = p.chromium.launch_persistent_context(profile_for(persona or PERSONA), **opts)
    ctx.add_init_script(f"try {{ localStorage.setItem('krateo-theme-mode', '{THEME}') }} catch (e) {{}}")
    ctx.add_init_script(CURSOR_JS)
    if CAPTIONS != "off":
        ctx.add_init_script(CAPTION_JS)
    pg = ctx.pages[0] if ctx.pages else ctx.new_page()
    try:
        pg.evaluate("() => sessionStorage.removeItem('__demoCaption')")
    except Exception:
        pass
    return ctx, pg


def filming_the_checked_build(take):
    """The preflight reads the DEPLOYMENT's image; the camera films the BUNDLE the browser loaded.

    These are not the same fact, and a persistent recorder profile can keep serving the previous
    bundle out of its own HTTP cache across a roll. Measured twice: 2026-10-06, deployment already
    on 1.6.97 and this profile still rendering "build 1.6.96 · 7fb2263"; and 2026-10-10, 32 minutes
    after the roll to 1.8.0, a browser still on 1.6.97 — which also meant it still used the OLD
    `GET ?sub=` live-refresh transport and read as the new one having failed.

    So a take can pass a version preflight and still film the old UI. Shell.tsx stamps the bundle's
    own __APP_VERSION__ in the sidebar; that is the build on camera. One cache-disabled reload is
    allowed to clear a stale client cache — if the stamp still disagrees the gate fails, because
    then it is the cluster and not the cache.

    Compared against `frontend_version()` (the live deployment) rather than a per-recorder constant,
    so a roll cannot leave twelve recorders asserting a version nobody updated.
    """
    pg = take.pg
    want = frontend_version()
    stamp = pg.get_by_text(re.compile(r"^build \S+ · \S+$")).first
    take.gate(take.wait_for(lambda: stamp.count() > 0, 20), "the shell says which build it is running")
    if stamp.inner_text().split()[1] != want:
        print(f"  · the browser loaded {stamp.inner_text()!r}, not {want} — reloading with the cache off")
        cdp = pg.context.new_cdp_session(pg)
        cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
        pg.reload(wait_until="domcontentloaded")
        take.beat(7000, "reloaded past a stale cache")
        take.wait_for(lambda: stamp.count() > 0, 20)
        cdp.send("Network.setCacheDisabled", {"cacheDisabled": False})
    built = stamp.inner_text().split()[1]
    take.gate(built == want,
              f"the browser is filming the build the cluster runs ({built} == {want})")


def token_life(pg):
    """Seconds left on the session token the portal is actually holding, or None if there is no token.

    Read from the same place the portal reads it — localStorage K_user — and decoded locally; the JWT is
    never sent anywhere. A take that starts on an expired token does not fail loudly: every /content/call
    answers 401, so NO page arms a refresh subscription, so an SSE probe records ZERO /refreshes requests.
    That reads exactly like a broken transport, and on 2026-10-10 it cost a wrong hypothesis before anyone
    thought to decode the token. These had expired 57-88 hours earlier and nothing surfaced it until a take
    was attempted. A shoot spanning days dies this way in the middle."""
    raw = pg.evaluate("() => localStorage.getItem('K_user') || ''")
    if not raw:
        return None
    try:
        u = json.loads(raw)
        tok = (u.get("user") or {}).get("accessToken") or u.get("accessToken") or ""
        payload = tok.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        return int(json.loads(base64.urlsafe_b64decode(payload)).get("exp", 0)) - int(time.time())
    except Exception:
        return None


def signed_in(take, path, persona=None):
    """The profile's session, checked on the page the take opens: no login, no expired token — and, when the
    take names a persona, that the session really is that person's. The portal keeps the login in
    localStorage K_user (Login.tsx, SessionResumeModal.tsx), so this reads the same place the portal does."""
    pg = take.pg
    take.gate("/login" not in pg.url, "signed in (not on /login)")
    body = pg.locator("body").inner_text()
    take.gate("ExpiredSignature" not in body and "token is invalid" not in body,
              "the session is valid (no ExpiredSignature) — if not, run bench/signin.py")
    if persona:
        want = PERSONAS[persona][1]
        got = pg.evaluate("() => { try { return (JSON.parse(localStorage.getItem('K_user') || '{}').user || {})"
                          ".username || '' } catch (e) { return '' } }")
        take.gate(got == want, f"signed in as {persona} — the portal's user is {got!r}, expected {want!r}")

    # The token has to outlive the take, not merely exist. A chapter runs 3-20 minutes and some wait on a
    # real cluster operation for a quarter of an hour, so anything under 30 minutes is filmed on borrowed time.
    left = token_life(pg)
    who = persona or "this profile"
    take.gate(left is not None, f"{who} has a session token in localStorage K_user")
    if left is not None:
        ok = left > 1800
        take.gate(ok, f"{who}'s token has {left // 60} min left (needs > 30)" + ("" if ok else
                  f" — run `python3 bench/signin.py {persona or '<persona>'}` and start the take again. "
                  "An expired token does not announce itself: every call 401s, no page subscribes, and an "
                  "SSE probe then shows zero /refreshes, which looks identical to the transport being broken."))
    filming_the_checked_build(take)


def to_mp4(webm, mp4, start, end, segments=None):
    """Trim to the take and convert to H.264. `segments`: [(a, b), ...] seconds into the webm, concatenated."""
    segments = segments or [(start, end)]
    parts = "".join(f"[0:v]trim={a:.2f}:{b:.2f},setpts=PTS-STARTPTS[s{i}];" for i, (a, b) in enumerate(segments))
    graph = parts + "".join(f"[s{i}]" for i in range(len(segments))) + f"concat=n={len(segments)}:v=1[v]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", webm, "-filter_complex", graph, "-map", "[v]",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", mp4], check=True)
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4],
                         capture_output=True, text=True).stdout.strip()
    print(f"mp4: {mp4} ({float(dur):.1f}s)")
    return float(dur)


def at_mp4(t, segs):
    """Where a second of the webm lands in the cut mp4, or None when that moment was cut out.

    `segs` are the kept [a, b) spans of the webm, in webm seconds, concatenated in order — exactly what
    to_mp4 is given. A caption that falls inside a dropped span (an agent wait) is pulled back to the
    splice, so it is on screen when the cut resumes rather than lost."""
    acc = 0.0
    for a, b in segs:
        if t < a:
            return round(acc, 2)
        if t <= b:
            return round(acc + (t - a), 2)
        acc += b - a
    return None


def write_cues(out, beats, geom, start, segs, name="cues.json"):
    """The take's captions with their seconds IN THE CUT MP4 — what burn_captions.py overlays.

    One capture, one of these per language: a translation rewrites `text` and leaves every number alone.
    A caption stays up until the next one, which is what the live bar does."""
    dur = round(sum(b - a for a, b in segs), 2)
    cues = []
    for i, (text, t) in enumerate(beats):
        s = at_mp4(t - start, segs)
        if s is None:
            continue
        g = geom[i] if i < len(geom) and geom[i] else {"cx": 1187, "max": 1434}
        cues.append({"text": text, "start": s, "cx": g["cx"], "max": g["max"]})
    for i, c in enumerate(cues):
        c["end"] = cues[i + 1]["start"] if i + 1 < len(cues) else dur
    path = os.path.join(out, name)
    with open(path, "w") as f:
        json.dump({"duration": dur, "cues": cues}, f, indent=1, ensure_ascii=False)
    print(f"cues: {path} ({len(cues)} captions over {dur:.1f}s)")
    return cues


def cut_waits(segs, waits, keep_head=8.0, keep_tail=4.0):
    """Drop the middle of each agent wait longer than keep_head + keep_tail + 4 s (CUT_WAIT=1)."""
    for w0, w1 in waits:
        if w1 - w0 <= keep_head + keep_tail + 4:
            continue
        c0, c1 = w0 + keep_head, w1 - keep_tail
        out = []
        for a, b in segs:
            if b <= c0 or a >= c1:
                out.append((a, b))
            else:
                if a < c0:
                    out.append((a, c0))
                if b > c1:
                    out.append((c1, b))
        segs = out
    return segs


def run(out, body, mp4_name, segments=None, finish=None, cut_waits_default=False, persona=None):
    """Launch, run `body(take)`, then screenshot, decline a dry run's confirm, and cut the mp4 (only on success)."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        ctx, pg = launch(p, out, persona=persona)
        take = Take(pg, out)
        ok = False
        try:
            body(take)
            ok = True
        except BaseException as e:  # say what failed before anything in `finally` can mask it
            print(f"TAKE FAILED: {type(e).__name__}: {str(e).splitlines()[0] if str(e) else ''}", flush=True)
            raise
        finally:
            try:
                pg.screenshot(path=os.path.join(out, "last.png"), timeout=10000)
            except Exception as e:
                print(f"  (no last.png: {type(e).__name__})")
            take.decline_final_confirm()
            if finish:
                try:
                    finish(take)
                except Exception as e:
                    print(f"  (finish) {e}")
            video = pg.video
            ctx.close()
            path = video.path() if video else None
            print("video:", path or "(none)")
            take.write_beats()
            print(f"TAKE {'OK' if ok else 'FAILED'} in {time.time() - take.marks['start']:.0f}s wall")
            if path and ok:
                s = take.marks["start"]
                a = take.marks.get("open", s) - s
                b = take.marks.get("end", take.marks.get("armed", time.time())) - s + 3.5
                segs = segments(take) if segments else [(a, b)]
                # Owner decision 2026-10-02: the V2 takes cut long agent waits by default (CUT_WAIT=0 keeps them whole); the
                # caption that states the real turn time stays either way.
                if os.environ.get("CUT_WAIT", "1" if cut_waits_default else "0") != "0":
                    segs = cut_waits(segs, [(w0 - s, w1 - s) for w0, w1 in take.marks.get("waits", [])])
                # The hub's reloads while the change request opens: always shortened (captioned with the real delay).
                segs = cut_waits(segs, [(w0 - s, w1 - s) for w0, w1 in take.marks.get("hub_waits", [])], keep_head=6.0, keep_tail=3.0)
                to_mp4(path, os.path.join(out, mp4_name), a, b, segs)
                # The captions, timed through the same cuts the mp4 just made. Written for every take: with
                # CAPTIONS=on it is a record of what is already burned in; with CAPTIONS=off it is the burn list.
                write_cues(out, take.beats, take.geom, s, segs)
