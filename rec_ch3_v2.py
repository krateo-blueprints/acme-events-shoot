"""Chapter 3 with Agentiko (track B): one sentence turns "is mine up?" into a page.

The by-hand take (rec_ch3.py) starts the page, places the two widgets and writes the RESTAction's jq in the
Table's Data dialog. Here the composer is open with NOTHING held, one message goes into the Agentiko rail on a
FRESH thread, and the page lands in the SAME composer: the Layout canvas, the live render from the preview
sandbox, the same files a person's page has. Agentiko delegates the widget CRs to frontend-agent, which owns
that authoring (portal-protocol, deployed 2026-10-06: "ask it to author and validate the CRs, and carry its
output into previewPage unchanged"); it may hand the RESTAction on to snowplow-agent, and often does not.
Then "Publish it.": the destination form and the blast-radius confirm open, a person answers both, and the
take ends on the hub's change-request row.

FRESH THREAD, always, and the two-segment cut: the rail reopens on the LAST thread before New thread clears
it, so `segments()` keeps 1.5 s of the empty composer and then starts at the fresh thread — proven in
rec_pb_v2.py, which is also where the settle loop and the read-back handling below come from.

WHAT WAS READ OFF THE RUNNING BUILD (frontend 1.6.97 on the demo cluster, 2026-10-06):
  the canvas            `canvas-frame-<widget name>` per widget and `canvas-well-page-<slug>` for the page
                        root (PageComposer/CanvasPanel.tsx); the split handle is `composer-split`.
  the rail, mid-turn    "asking frontend-agent" — liveActivity.tsx's `asking ${entry.agent}`, from kagent's
                        `krateo_system__NS__frontend_agent` (evidence.ts). It is in the LIVE strip only,
                        which keeps the last FOUR steps and vanishes when the turn ends; the post-hoc
                        record is the collapsed "Evidence · N" panel, which is why delegated() reads both.
  the read-back         the portal renders the preview, reads every widget back and puts the result on the
                        fence as `previewRender`; the agent is told to report it in the portal's own numbers
                        ("Preview rendered: the pie has 4 slices, the table has 148 rows."). The chip shapes
                        below are rec_pb_v2.py's, measured over the 2-5 October takes.
  the destination form  "Where should this page be committed?", the blurb BLURB below, and "Autopilot asked
                        to publish this page." (publishTargetForm.tsx KIND_NOUN/KIND_BLURB).

NOT YET VERIFIABLE, gated so a rehearsal fails loudly, and marked again at each use:
  • the kind itself. Chapter 2 publishes meetup-site and its segment 2 installs it; only then is
    meetupsites.composition.krateo.io served and only then can a page list meetup sites. The gate is read
    off the cluster BEFORE the ask, so a missing kind costs ten seconds instead of a five-minute turn.
  • its served VERSION is the chart version mangled, not v1alpha1: chartIdentity.ts claimApiVersion turns
    0.1.0 into composition.krateo.io/v0-1-0, which is why awsrdsstacks is served at v0-3-0 on 057. The
    recorder never writes that path — the agent reads the cluster and writes its own RESTAction — but the
    gate prints the served version so the take's own evidence says which one it used.
  • NO DATA IS THE EXPECTED CASE. The storyboard puts this chapter at 11:30, before the first order in
    chapter 4, so the cluster holds no meetup site at all. The portal counts a widget that "resolved to no
    data" among `previewRender.problems`, and the prompt tells the agent to CHECK the cluster and explain
    such a line rather than send it to be fixed. So the last read-back chip may legitimately report
    problems, and the gate below accepts that only when the cluster really holds zero meetup sites — read,
    not assumed. The caption follows the evidence instead of claiming data that is not there.
  • the ask names no TITLE, so no PageHeader is required of the agent. rec_pb_v2.py's note (2026-10-02: an
    ask without a title drew no header) is why this take gates the pie and the table, and nothing else.

Usage: python3 rec_ch3_v2.py OUT_DIR --name meetup-health
       (env NO_VIDEO=1, CAPTIONS=off, HEADED=1, SETTLE_MAX=seconds, QUIET_S=seconds, OWNER, FRONTEND)
"""
import json
import os
import re
import sys
import time

import rec_common as rc

A = rc.args("ch3-b-take")
SLUG = A.name
OWNER = os.environ.get("OWNER", "krateo-blueprints")
FRONTEND = os.environ.get("FRONTEND", "1.8.0")
SETTLE_MAX = int(os.environ.get("SETTLE_MAX", "900"))
QUIET_S = int(os.environ.get("QUIET_S", "20"))   # the rail quiet this long after the last read-back chip
# The kind chapter 2 registers: the blueprint meetup-site -> Kind MeetupSite (chartIdentity.ts
# compositionKind) -> plural meetupsites in composition.krateo.io. UNVERIFIED until chapter 2 is installed.
GROUP = os.environ.get("RA_GROUP", "composition.krateo.io")
PLURAL = os.environ.get("RA_PLURAL", "meetupsites")
ASK = (f"Build a page called {SLUG}: a pie of meetup site health and a table of every meetup site with its "
       "namespace, image, replicas ready, feedback form and health, failing first.")
# publishTargetForm.tsx KIND_BLURB.page, read off 1.6.97. rec_ch3.py's by-hand BLURB ("The page set (its
# widgets and the RESTActions they read") is not this build's wording and would fail the same gate.
BLURB = "Krateo pushes the page"
# The portal's read-back, as the rail carries it. rec_pb_v2.py's measured shapes, unchanged.
READBACK = re.compile(r"^(Preview rendered\b.*|preview rendered with .*|could not read the preview.*"
                      r"|the preview has problems, but .*)$", re.M)
# The rail's trailing furniture, cut out of the progress log and the "is it still busy" test only — the
# gates always search the whole rail. Same device as rec_ch1_v2.py / rec_ch2_v2.py.
FOOTER = re.compile(r"\nMicrophone access is blocked|\nAutopilot drives the portal")


def transcript(text):
    cut = FOOTER.search(text)
    return text[:cut.start()] if cut else text


def frames(pg):
    """The canvas as 'Kind name' — a frame's handle is its kind, its testid carries its name."""
    return pg.eval_on_selector_all(
        "[data-testid^='canvas-frame-']",
        "e=>e.map(x=>x.innerText.split(String.fromCharCode(10))[0].trim() + ' ' + x.dataset.testid.slice('canvas-frame-'.length))")


def drag_split(pg, to_y):
    """The divider between the Layout canvas and the live render — a person's gesture (rec_pb_v2.py)."""
    s = pg.get_by_test_id("composer-split").bounding_box()
    pg.mouse.move(s["x"] + s["width"] / 2, s["y"] + s["height"] / 2, steps=24)
    pg.wait_for_timeout(300)
    pg.mouse.down()
    pg.mouse.move(s["x"] + s["width"] / 2, to_y, steps=30)
    pg.mouse.up()


def served_version(group=GROUP, plural=PLURAL):
    """The version the cluster SERVES for this kind, read from the CRD at take time.

    Never typed. Krateo derives a composition's API version from its chart version, so EventSite is
    served as `v0-1-0`, not `v1alpha1` — and on 057 (2026-10-06) NO composition.krateo.io CRD serves
    v1alpha1 at all. A hardcoded version makes the RESTAction address a path the apiserver does not
    have, and the page then renders an empty table while every gate in this recorder still passes."""
    name = f"{plural}.{group}"
    out = rc.kget("get", "crd", name, "-o",
                  "jsonpath={range .spec.versions[?(@.served)]}{.name}{\"\\n\"}{end}")
    vs = [v for v in out.split() if v]
    if not vs:
        raise SystemExit(f"PREFLIGHT: the cluster serves no version of {name} — chapter 2 must install it first")
    if len(vs) > 1:
        print(f"  note: {name} serves {vs}; using {vs[0]}", flush=True)
    print(f"  ✓ {name} is served as {vs[0]}", flush=True)
    return vs[0]
BLURB = "Krateo pushes the page to a branch"

# One RESTAction, one step: every EventSite, with its health computed from its own conditions.
# The widget does the ordering, not the RESTAction — a RESTAction stays widget-agnostic, and the
# Table's widgetDataTemplate is where "failing first" belongs.
FILTER = (
    '{ sites: [ .sites.items[]? | {\n'
    '    name: .metadata.name,\n'
    '    namespace: .metadata.namespace,\n'
    '    image: (.spec.image // "—"),\n'
    '    replicas: ((.status.readyReplicas // 0) | tostring),\n'
    '    form: (.status.formUrl // "—"),\n'
    '    health: (if any(.status.conditions[]?; .type == "Ready" and .status == "True") then "Ready"\n'
    '             elif any(.status.conditions[]?; .status == "False") then "Failing"\n'
    '             else "Progressing" end)\n'
    '  } ],\n'
    '  byHealth: [ .sites.items[]? | (if any(.status.conditions[]?; .type == "Ready" and .status == "True") then "Ready"\n'
    '             elif any(.status.conditions[]?; .status == "False") then "Failing"\n'
    '             else "Progressing" end) ] | group_by(.) | map({ health: .[0], count: length }) }\n'
)

FROM_PUBLISH = "--from-publish" in sys.argv
if FROM_PUBLISH:
    sys.argv.remove("--from-publish")
rc.preflight(SLUG, expect_frontend=FRONTEND, persona="marta")

# The version this cluster SERVES for the kind, read once before the browser opens and printed, so the
# take's log says what its RESTAction was gated against.
VERSION = served_version()


def live_sites():
    """How many meetup sites the cluster holds right now, read-only. None when the kind is not served."""
    served = [n for n in rc.kget("get", "crd", "-o", "name").split() if n.endswith(f"/{PLURAL}.{GROUP}")]
    if not served:
        return None
    return len(rc.kget("get", PLURAL, "-A", "-o", "name").split())


def delegated(t, seen):
    """Whether this turn asked frontend-agent, read the two places the rail says so.

    `seen` is True when polling caught "asking frontend-agent" in the LIVE strip. That strip keeps the last
    FOUR steps and disappears when the turn ends (liveActivity.tsx), and this turn runs many steps, so the
    post-hoc record is the Evidence panel: collapsed by default, and its delegation row names the specialist
    (AutopilotRail.tsx DelegationRow). Opening it is a read — it GETs the specialist's session, nothing else."""
    if seen:
        return True
    button = t.rail().locator("button").filter(has_text=re.compile("Evidence", re.I)).last
    if not button.count():
        return False
    t.glide(button)
    t.beat(2500, "the Evidence panel, opened to read the delegation")
    panel = t.rail().get_by_test_id("autopilot-evidence").last
    text = panel.inner_text() if panel.count() else ""
    print("  EVIDENCE:", text[:600].replace("\n", " | "))
    return "frontend-agent" in text


def segments(t):
    """1.5 s of the empty composer, then from the fresh thread to the end (rec_pb_v2.py)."""
    s = t.marks["start"]
    a0 = t.marks["open"] - s
    b0 = t.marks["fresh"] - s - 0.2
    b1 = t.marks.get("end", t.marks.get("armed", time.time())) - s + 3.5
    return [(a0, a0 + 1.5), (b0, b1)]


def finish(t):
    """Off camera: close the draft, keeping its record — a page's preview is live sandbox CRs in
    krateo-preview, and a take that walks away from them leaves them behind (rec_pb_v2.py). KEEP=1 skips it.
    Only the Popconfirm's "Close draft" is ever clicked; "Discard" would throw the record away."""
    pg = t.pg
    if os.environ.get("KEEP"):
        return
    try:
        with open(os.path.join(t.out, "rail.txt"), "w") as f:
            f.write(t.rail_text())
    except Exception:
        pass
    if pg.get_by_role("button", name="Close draft").count():
        pg.get_by_role("button", name="Close draft").first.click()
        pg.wait_for_timeout(800)
        pop = pg.locator(".ant-popover").last
        if pop.get_by_role("button", name="Close draft").count():
            pop.get_by_role("button", name="Close draft").click()
            pg.wait_for_timeout(3000)
            print("  (finish) draft closed, record kept — sandbox preview removed")
        else:
            pg.keyboard.press("Escape")


rc.preflight(SLUG, expect_frontend=FRONTEND, persona="marta")


def take(t):
    pg = t.pg
    print(f"slug: {SLUG}  owner: {OWNER}\nask: {ASK}")
    rc.wait_agents_idle()
    pg.goto(f"{rc.URL}/portal-builder/compose", wait_until="domcontentloaded")
    t.beat(7000, "composer open, nothing held")
    rc.signed_in(t, "/portal-builder/compose", persona="marta")
    t.mark("open")
    t.gate(pg.get_by_role("button", name="Start a page").count() == 1
           and not pg.get_by_role("button", name="Close draft").count(), "the composer holds no draft")
    # UNVERIFIED until chapter 2 is published, merged, released and installed: before that there is nothing
    # to list and no page can be right. Gated HERE, before the ask, so the failure costs seconds.
    sites = live_sites()
    t.gate(sites is not None, f"the kind chapter 2 registers is served ({PLURAL}.{GROUP} — install it first)")
    # versions[0] is not necessarily the SERVED one, and a path built on an unserved version 404s while
    # every gate still passes. served_version() filters on .served, the way rec_ch3.py does.
    version = VERSION
    print(f"  the cluster serves {GROUP}/{version} {PLURAL}; it holds {sites} right now")
    t.caption("The Portal Builder, empty. This time Agentiko builds the page.")
    t.beat(2000, "empty composer")

    # 1. One message, on a fresh thread.
    t.open_rail_fresh()
    t.caption("One sentence: the question the page answers.")
    t.ask(ASK)
    t.caption("Agentiko works through the page composer's own tools: start, place, bind, preview.")

    # 2. The turn. SETTLED = the pie and the table are on the canvas, a read-back chip is in the rail, the
    # rail is not streaming, and nothing in the rail or on the canvas has changed for QUIET_S — a problems
    # chip is followed by its fix turn within seconds, so a quiet rail after a chip is the loop's end.
    t_ask = time.time()
    last, quiet_since, t_ready = None, time.time(), None
    chips, seen, said_delegation = [], set(), False
    while time.time() - t_ask < SETTLE_MAX:
        pg.wait_for_timeout(2500)
        text = t.rail_text()
        if "Autopilot request failed" in text:
            raise SystemExit("GATE FAILED: the rail answered with a transport error")
        if not said_delegation and re.search(r"asking frontend-agent", text, re.I):
            said_delegation = True
            print(f"  ✓ delegated to frontend-agent at {time.time() - t_ask:.0f}s")
            t.caption("Agentiko hands the page to its frontend specialist.")
        for chip in READBACK.findall(text):
            if chip not in chips:
                chips.append(chip)
                print(f"  [{time.time() - t.t0:6.1f}s] +{time.time() - t_ask:4.0f}s READ-BACK: {chip[:300]}",
                      flush=True)
        shown = frames(pg)
        if shown and "landing" not in seen:
            seen.add("landing")
            t.caption("The page lands widget by widget in the same composer.")
        streaming = bool(re.match(r"\s*Autopilot\s*\n\s*STREAMING", text))
        state = (tuple(shown), transcript(text))
        if state != last or streaming:
            if state != last:
                print(f"  [{time.time() - t.t0:6.1f}s] +{time.time() - t_ask:4.0f}s canvas={shown} "
                      f"streaming={streaming} | {state[1][-200:].replace(chr(10), ' | ')}", flush=True)
            last, quiet_since = state, time.time()
            continue
        ready = (any(f.startswith("PieChart") for f in shown) and any(f.startswith("Table") for f in shown))
        if ready and t_ready is None:
            t_ready = time.time() - t_ask
        if ready and chips and time.time() - quiet_since >= QUIET_S:
            break
    settled = time.time() - t_ask
    print(f"  READY {t_ready if t_ready is None else round(t_ready)}s (a pie and a table on the canvas)")
    print(f"  SETTLE {settled - QUIET_S:.0f}s to the last change, then {QUIET_S}s quiet (ceiling {SETTLE_MAX}s)")
    print(f"  READ-BACK CHIPS ({len(chips)}): {chips}")
    with open(os.path.join(t.out, "readback-chips.json"), "w") as f:
        json.dump(chips, f, indent=1)

    # 3. What landed — the brief's gate: a pie and a table, placed, in this composer. The canvas is read HERE
    # rather than trusted from the loop: the loop can run out of time one poll after a change, with both
    # widgets on screen and `t_ready` never set.
    shown = frames(pg)
    print("  canvas:", shown)
    placed = (any(f.startswith("PieChart") for f in shown) and any(f.startswith("Table") for f in shown))
    if placed and chips:
        t.waited(t_ask, "The page is drafted, previewed and read back")
    t.gate(delegated(t, said_delegation), "the turn asked frontend-agent, which owns widget-CR authoring")
    t.gate(pg.get_by_role("button", name="Close draft").count() == 1, "a page draft is held in the composer")
    t.gate(pg.get_by_test_id(f"canvas-well-page-{SLUG}").count() == 1, f"the held draft is page-{SLUG}")
    t.gate(placed, f"a PieChart and a Table are on the canvas ({shown})")
    t.gate(not [f for f in shown if f.startswith("RESTAction")],
           "the RESTAction is not drawn on the Layout canvas — it is data, not a widget")
    t.rail().screenshot(path=os.path.join(t.out, "rail.png"))
    t.beat(2500, "the page the agent built, in the same composer")

    # 4. The read-back. A clean chip means every widget rendered WITH DATA. A problems chip is accepted only
    # when the cluster explains it: at 11:30 no meetup site has been ordered yet, so "resolved to no data" is
    # the truth about the cluster and not a fault in the page — which is exactly what the agent is told to
    # check before sending anything to be fixed. The cluster is read here, now, read-only; the caption then
    # says whichever of the two is true.
    t.gate(chips, "the portal read the preview back (a read-back chip is in the rail)")
    final = chips[-1]
    t.gate(not final.startswith("could not read"), f"the read-back was readable ({final[:200]})")
    clean = not final.startswith(("preview rendered with", "the preview has problems"))
    sites = live_sites()
    print(f"  the cluster holds {sites} {PLURAL}; last read-back {'clean' if clean else 'reports problems'}")
    if clean:
        t.caption("Agentiko reads the preview back: every widget rendered with data.")
    else:
        t.gate(sites == 0, f"the only problems are emptiness, and the cluster is empty "
                           f"({sites} {PLURAL}): {final[:300]}")
        t.caption("Agentiko reads the preview back: nothing failed — no meetup site has been ordered yet.")
    t.beat(3500, "the read-back chip")

    # The live render, from the preview sandbox: pull the split up so the whole page is on screen.
    t.caption("The live render, from the cluster as Marta sees it.")
    drag_split(pg, 340)
    t.park()
    body = pg.locator("body").inner_text()
    t.gate(not pg.locator(".ant-result-error, .ant-result-warning, .ant-result-500, .ant-result-404").count()
           and "Not found" not in body and "It is necessary to configure columns" not in body,
           "the preview rendered with no error")
    pg.screenshot(path=os.path.join(t.out, "pie-and-table.png"))
    t.beat(4000, "the live render")

    # The RESTAction it authored, read from the draft record — what a Publish would commit. The recorder
    # never writes the path; it checks that the one the agent wrote reads the kind chapter 2 registered.
    record = json.loads(rc.kget("-n", "krateo-preview", "get", "configmap", f"draft-page-admin-{SLUG}",
                                "-o", r"jsonpath={.data.draft\.json}"))
    authored = {}
    for path, text in record.get("files", record).items():
        if path.startswith("templates/restaction."):
            name = re.search(r"^\s*name:\s*(\S+)", text.split("metadata:", 1)[-1], re.M)
            authored[name.group(1) if name else path] = re.findall(r"path:\s*(\S+)", text)
    print("  RESTActions in the draft record:", authored)
    # GATE THE WHOLE PATH, not just the plural. "/apis/composition.krateo.io/v1alpha1/meetupsites"
    # contains "/meetupsites" and would pass — which is exactly the hardcoded-version bug rec_ch3.py was
    # fixed for, and it would pass SILENTLY here: the widgets then resolve nothing, the "0 meetup sites"
    # gate below accepts that because at 11:30 the cluster really does hold none, and the take captions
    # "nothing failed — no meetup site has been ordered yet" over a page that is reading a path the
    # apiserver does not serve. The agent's own jq uses .items[]?, whose ? swallows the error.
    want = f"/apis/{GROUP}/{VERSION}/{PLURAL}"
    t.gate(any(want in path for paths in authored.values() for path in paths),
           f"its RESTAction reads {want}, the path this cluster actually serves: {authored}")
    # And nothing may address a version the cluster does not serve.
    bad = [p for ps in authored.values() for p in ps
           if f"/{GROUP}/" in p and f"/{GROUP}/{VERSION}/" not in p]
    t.gate(not bad, f"no RESTAction addresses an unserved version of {GROUP}: {bad}")
    with open(os.path.join(t.out, "restactions.json"), "w") as f:
        json.dump(authored, f, indent=1)
    t.caption("Health comes from each meetup site's own conditions. Nothing is invented.")
    t.beat(3500, "the data it authored")

    # 5. "Publish it." — the agent asks; a person confirms, twice.
    pg.mouse.wheel(0, -3000)
    t.caption("Now: “Publish it.”")
    t.ask("Publish it.", delay=60)
    wrote = t.publish("page", SLUG, A.stop_before_publish, by_agentiko=True, blurb=BLURB, owner=OWNER)
    if not wrote:
        return
    t.beat(4000, "the rail answers")
    with open(os.path.join(t.out, "rail-published.txt"), "w") as f:
        f.write(t.rail_text())
    t.claim_exists(SLUG)
    t.hub_row("/portal-builder", SLUG, "Portal Builder")
    t.caption("Published. Nothing was written until Marta confirmed.")
    t.beat(4000, "the change request")
    # NOT "the page is live" here — this take ends on the change request, with nothing merged,
    # released or installed. The honest twin lives in chapter 3 by hand's segment 2, after
    # /<slug> has actually been fetched and gated.
    t.caption("Merged after review, its own release tags the page set. Then it is installed.")
    t.beat(3500, "closing card")
    t.mark("end")


rc.run(A.out, take, f"ch3-agentiko-{SLUG}.mp4", segments=segments, finish=finish,
       cut_waits_default=True, persona="marta")
