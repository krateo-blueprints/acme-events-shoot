"""BP V2 — the same Blueprint Composer, with Agentiko building the chart from one sentence, then publishing it.

The point is not that an agent can write Helm. It is that the agent's chart lands in the SAME composer,
through the same kernels a person uses: Agentiko (the product's Autopilot rail) delegates authoring to
core-provider-agent (the specialist with the render-and-validate gate), and the tree it returns is held as the
draft — its edges become the graph, the gates are the generated ones, the machine steps the same way, and
Preview answers the same way. Then "Publish it.": the agent asks to publish, the portal's destination form and
blast-radius confirm open, a person confirms both; the take ends on the hub's row.

2026-10-02 (frontend 1.6.89, ComposerHost): pw-profile-pb (no longer /tmp/pw-profile); through Publish
(the owner), no longer cancel-and-close; NAME argument, fresh; captions; --stop-before-publish; mp4 output.

FRESH THREAD, always: the agent reads its own history, and a thread carrying earlier turns can route around
the specialist.

GATES, asserted as the take runs: the rail answered (not a transport error); the turn delegated to
core-provider-agent; the composer holds a draft whose graph has a Deployment, a Repository and the
AwsRdsStack; at least two derived states; Preview rendered, the stand-ins opened the gates, the gated
Deployment is among the objects; after "Publish it." the destination form says the agent asked and names the
chart's repository; then (not in a dry run) the claim and the hub row.

Usage: python3 rec_bp_v2.py OUT_DIR --name bp-v2-20261002-1 [--stop-before-publish]
       (env NO_VIDEO=1, HEADED=1, SETTLE_MAX=seconds)
"""
import os
import re
import time

import rec_common as rc

A = rc.args("bp-v2-take")
CHART = A.name
SETTLE_MAX = int(os.environ.get("SETTLE_MAX", "420"))
ASK = (f"Build me a blueprint named {CHART} that deploys ghcr.io/krateo-platformops/catalog-service:1.0.0 "
       "as a Deployment which waits until its GitHub Repository has a default branch and until an "
       "aws-rds-stack database composition is ready.")
T = None


def beat(pg, ms, msg):
    T.beat(ms, msg)


def gate(ok, what):
    T.gate(ok, what)


def glide(pg, loc):
    T.glide(loc)


def rail_text(pg):
    return T.rail_text()


def nodes(pg):
    return pg.eval_on_selector_all("[data-testid^='node-card-']", "e=>e.map(x=>x.dataset.testid)")


def segments(t):
    """1.5 s of the empty composer, then from the fresh thread on (the rail reopens on the LAST thread first)."""
    s = t.marks["start"]
    a0 = t.marks["open"] - s
    b0 = t.marks["fresh"] - s - 0.2
    b1 = t.marks.get("end", t.marks.get("armed", time.time())) - s + 3.5
    return [(a0, a0 + 1.5), (b0, b1)]


def take(t):
    global T
    T = t
    pg = t.pg
    _T0 = t.t0
    print(f"chart: {CHART}\nask: {ASK}")
    rc.require_fresh(CHART)
    rc.wait_agents_idle()
    pg.goto(f"{rc.URL}/blueprint-builder/compose", wait_until="domcontentloaded")
    beat(pg, 7000, "composer open, nothing held")
    rc.signed_in(t, "/blueprint-builder/compose")
    t.mark("open")
    if pg.get_by_role("button", name="Close draft").count():
        raise SystemExit("a draft is already held in this browser — close it first")
    t.caption("The Blueprint Composer, empty. This time Agentiko builds the chart.")

    # 1. Ask, in a fresh thread.
    t.open_rail_fresh()
    t.caption("One sentence: the image, a Deployment that waits for its Repository and its database.")
    t.ask(ASK)
    t.caption('Agentiko works on the chart: it authors the files and the composer holds them as the draft.')

    # 2. The turn: delegation, then the chart landing in the composer.
    t_ask = time.time()
    delegated = False
    last = None
    while time.time() - t_ask < SETTLE_MAX:
        pg.wait_for_timeout(2500)
        text = rail_text(pg)
        if "Autopilot request failed" in text:
            raise SystemExit("GATE FAILED: the rail answered with a transport error")
        if not delegated and re.search(r"core-provider-agent", text, re.I):
            delegated = True
            print(f"  ✓ delegated to core-provider-agent at {time.time() - t_ask:.0f}s")
            T.caption("Agentiko hands the chart to core-provider-agent, the specialist that renders and validates it.")
        shown = nodes(pg)
        state = (tuple(shown), text[-120:])
        if state != last:
            print(f"  [{time.time() - _T0:6.1f}s] nodes={shown} | {text[-140:].replace(chr(10), ' | ')}", flush=True)
            last = state
        busy = re.search(r"answering|thinking|working", text[-80:], re.I)
        if shown and len(shown) >= 3 and not busy:
            break
        if not busy and re.search(r"Preview\s+\S+", text) and time.time() - t_ask > 30:
            print("  the turn ended with a preview, and the composer holds nothing")
            break
    settle = time.time() - t_ask
    if nodes(pg):
        T.waited(t_ask, "The chart is drafted")
    print(f"  turn settled in {settle:.0f}s (ceiling {SETTLE_MAX}s)")
    gate(delegated, "the turn delegated to core-provider-agent")
    # The rail settles before the canvas has drawn: the graph fades in after the draft lands.
    for _ in range(30):
        if len(nodes(pg)) >= 3:
            break
        pg.wait_for_timeout(1000)
    if not nodes(pg) and pg.get_by_role("dialog").count():
        drawer = pg.get_by_role("dialog").last
        if drawer.get_by_role("tab", name="Source").count():
            drawer.get_by_role("tab", name="Source").click()
            pg.wait_for_timeout(1500)
        print("  DRAWER:", drawer.inner_text()[:1500].replace(chr(10), " | "))
    shown = set(nodes(pg))
    kinds = pg.eval_on_selector_all("[data-testid^='node-card-']", "e=>e.map(x=>x.innerText.split(String.fromCharCode(10))[0])")
    print("  graph:", kinds)
    gate(len(shown) >= 3, f"the graph holds {len(shown)} nodes")
    gate(any("DEPLOYMENT" in k for k in kinds) and any("REPOSITORY" in k for k in kinds) and any("AWSRDSSTACK" in k for k in kinds),
         "Deployment, Repository and AwsRdsStack are nodes")
    T.caption("The chart lands in the same composer: a Deployment, a Repository and the database composition.")
    beat(pg, 4000, "the chart the agent built, in the same composer")
    body = pg.locator("body").inner_text()
    gate(CHART in body and "phonenumber" not in body.lower() and "PHONE_NUMBER" not in body,
         f"the chart arrived as {CHART}, nothing masked")

    # 3. The machine it declared.
    T.caption("The states it declared step the same way: the Deployment waits for both.")
    states = pg.get_by_role("button", name=re.compile(r"^S\d"))
    gate(states.count() >= 2, f"{states.count()} derived states")
    glide(pg, states.nth(states.count() - 1))
    beat(pg, 3000, "the last state — the Deployment renders")
    glide(pg, states.nth(0))
    beat(pg, 2500, "S1 — the Deployment is withheld")
    dep = pg.locator("[data-testid^='node-card-']", has_text=re.compile("DEPLOYMENT", re.I)).first
    glide(pg, dep)
    beat(pg, 3500, "its gate, generated from the edges the agent declared")

    # 4. Preview — the same render, the same stand-ins.
    T.caption("Preview: the same render service, the same stand-ins for the gates.")
    glide(pg, pg.get_by_role("button", name="Preview", exact=True))
    for _ in range(60):
        pg.wait_for_timeout(1500)
        if not pg.get_by_role("button", name="Previewing…").count():
            break
    beat(pg, 2500, "preview answered")
    body = pg.locator("body").inner_text()
    gate("Rendered" in body, "Preview rendered")
    gate("Gates opened for this preview" in body, "the stand-ins opened the gates")
    glide(pg, pg.get_by_role("tab", name="Source"))
    beat(pg, 1500, "Source")
    # Scoped to the Source panel: an unscoped match can land on a palette row, and a stray click
    # there PLACES a node — the chart changes and Publish goes back to "Preview needed".
    source = pg.get_by_role("tabpanel").filter(has_text="Gates opened for this preview").last
    rendered = source.locator("text=/render-.*deployment/").first
    gate(rendered.count() == 1, "the gated Deployment is rendered")
    rendered.scroll_into_view_if_needed()
    beat(pg, 800, "the rendered objects")
    rendered.hover()
    rendered.click()
    T.caption("Rendered: the gated Deployment is among the objects.")
    beat(pg, 4000, "the Deployment, rendered")
    gate(pg.get_by_role("button", name="Publish", exact=True).is_enabled(), "Publish is on — the chart is the one Preview rendered")

    # 5. "Publish it."
    pg.mouse.wheel(0, -3000)
    t.caption("Now: \u201cPublish it.\u201d")
    t.ask("Publish it.", delay=60)
    wrote = t.publish("blueprint", CHART, A.stop_before_publish, by_agentiko=True, blurb="The Helm chart tree")
    if not wrote:
        return
    t.beat(4000, "the rail answers")
    t.claim_exists(CHART)
    t.hub_row("/blueprint-builder", CHART, "Blueprint Builder")
    t.mark("end")


rc.run(A.out, take, f"bp-v2-agentiko-{CHART}.mp4", segments=segments, cut_waits_default=True)
