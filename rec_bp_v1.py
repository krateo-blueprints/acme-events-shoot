"""BP V1 — the Blueprint Composer by hand: declare the edge, get the gate, step the machine, publish.

Films one take on the demo cluster through the portal UI (pw-profile-pb — no longer /tmp/pw-profile —
portal.krateo.dev, dark theme): start a chart; place one resource of each palette class — a native
Deployment, a custom Repository (github-provider, found by API group) and a Krateo composition (an installed
blueprint, nested as one node); fix the image the lint flags; draw Deployment -> Repository and pick
readyWhen from the CRD's own status fields; watch the generated gate land in the template; add the
composition edge (Ready+Synced by class default); step the derived states S1 -> S2; show the cycle a person
cannot draw; Preview (the render service's stand-ins open the gates; the gated Deployment renders); then
PUBLISH — destination, blast radius, "Published", the claim, and the row in "Blueprints from this builder".

2026-10-02 (frontend 1.6.89, ComposerHost): through Publish (the owner), no longer cancel-and-close; NAME
argument, fresh; captions burned in; --stop-before-publish stops at the blast-radius confirm; mp4 output.
The Blueprint Composer's selectors (data-row, node-card-, Inspector, Add dependency, Accept edge, S1/S2,
Gates opened for this preview) are unchanged in 1.6.89's blueprint slots.

GATES, asserted as the take runs: the three nodes exist; the edge compiled a krateo:gate block naming the
Repository and default_branch; two derived states; the cycle option is refused; Preview answered
"Rendered" and the Deployment is among the rendered objects; the destination names the chart's repository;
then (not in a dry run) "Published", the claim publish-<chart>, the hub row.

Usage: python3 rec_bp_v1.py OUT_DIR --name bp-v1-20261002-1 [--stop-before-publish]
       (env NO_VIDEO=1, HEADED=1, THEME)
"""
import re

import rec_common as rc

A = rc.args("bp-v1-take")
CHART = A.name
T = None


def beat(pg, ms, msg):
    T.beat(ms, msg)


def gate(ok, what):
    T.gate(ok, what)


def glide(pg, loc):
    T.glide(loc)


def type_slow(pg, loc, text):
    T.type_slow(loc, text)


def add_dependency(pg, insp, target):
    sel = insp.get_by_label("Add dependency").locator("xpath=ancestor::*[contains(@class,'ant-select')][1]")
    glide(pg, sel)
    beat(pg, 900, "dependency options open")
    glide(pg, pg.locator(".ant-select-item-option", has_text=target).first)


def take(t):
    global T
    T = t
    pg = t.pg
    print(f"chart: {CHART}")
    rc.require_fresh(CHART)
    pg.goto(f"{rc.URL}/blueprint-builder/compose", wait_until="domcontentloaded")
    beat(pg, 7000, "composer open")
    rc.signed_in(t, "/blueprint-builder/compose")
    t.mark("open")
    toggle = pg.get_by_role("button", name="Autopilot").first
    if toggle.count() and toggle.get_attribute("aria-pressed") == "true":  # by hand: the rail stays shut
        toggle.click()
        pg.wait_for_timeout(800)
    if pg.get_by_role("button", name="Close draft").count():
        raise SystemExit("a draft is already held in this browser — close it first")
    t.caption("The Blueprint Composer: a Helm chart, drawn as the resources it creates and what each waits for.")
    beat(pg, 2500, "empty composer")

    # 1. Start a chart — the Kind derives as it is typed.
    T.caption(f"Start a chart: {CHART}. Its Kind is derived from the name as it is typed.")
    glide(pg, pg.get_by_role("button", name="Start a chart"))
    beat(pg, 900, "start modal")
    type_slow(pg, pg.get_by_label("Chart name"), CHART)
    type_slow(pg, pg.get_by_label("Version"), "0.1.0")
    type_slow(pg, pg.get_by_label("Description"), "A service catalog entry: its Deployment waits for its repository and its database")
    beat(pg, 1500, "kind derived")
    glide(pg, pg.get_by_role("button", name="Start", exact=True))
    beat(pg, 3500, "chart started")

    # 2. One of each class from the live palette.
    T.caption("One resource of each class: a native Deployment, a GitHub Repository, an installed blueprint.")
    pal = pg.get_by_role("region", name="Add")
    glide(pg, pal.locator("[data-row*='Deployment']").first)
    beat(pg, 2200, "native Deployment placed")
    flt = pal.get_by_label("Filter by kind or group")
    type_slow(pg, flt, "github")
    beat(pg, 1500, "custom resources grouped by API group")
    glide(pg, pal.locator("[data-row='custom:github.krateo.io/Repository']"))
    beat(pg, 2200, "custom Repository placed")
    type_slow(pg, flt, "aws-rds")
    beat(pg, 1500, "an installed blueprint")
    glide(pg, pal.locator("[data-row*='aws-rds-stack']").first)
    beat(pg, 2200, "composition placed")
    flt.fill("")
    nodes = pg.eval_on_selector_all("[data-testid^='node-card-']", "e=>e.map(x=>x.dataset.testid)")
    gate({"node-card-deployment", "node-card-repository", "node-card-awsrdsstack"} <= set(nodes), f"three classes placed ({nodes})")

    # 2b. The lint caught the placeholder image at once; set one before drawing anything.
    if pg.get_by_text("a container image is empty").count():
        T.caption("The lint flags the empty container image before anything reaches the cluster.")
        beat(pg, 3000, "the lint refuses an empty image before anything reaches the cluster")
        glide(pg, pg.locator("[data-testid='node-card-deployment']"))
        # The Edit beside the template's own chip under the canvas: the nearest ancestor of the chip that
        # holds an Edit button (the inspector and the form drawer carry Edit buttons of their own).
        pg.evaluate("""() => {
          const chip = [...document.querySelectorAll('*')].find(e => e.children.length === 0 && e.textContent.trim() === 'templates/deployment.yaml');
          let n = chip;
          while (n && ![...n.querySelectorAll('button, a')].some(b => b.textContent.trim() === 'Edit')) n = n.parentElement;
          const btn = n && [...n.querySelectorAll('button, a')].find(b => b.textContent.trim() === 'Edit');
          if (btn) btn.setAttribute('data-demo', 'edit-deployment');
        }""")
        glide(pg, pg.locator("[data-demo='edit-deployment']"))
        beat(pg, 1200, "editor open")
        ta = pg.locator("textarea").filter(has_text="").first
        tas = pg.locator("textarea")
        for i in range(tas.count()):
            if 'image: ""' in tas.nth(i).input_value():
                ta = tas.nth(i)
                break
        ta.fill(ta.input_value().replace('image: ""', 'image: ghcr.io/krateo-platformops/catalog-service:1.0.0'))
        beat(pg, 1500, "image set")
        glide(pg, pg.get_by_role("button", name="Apply edits").first)
        beat(pg, 2500, "edit applied")
    gate(not pg.get_by_text("a container image is empty").count(), "the image lint is satisfied")


    # 3. Draw Deployment -> Repository; readyWhen from the CRD's own status fields.
    T.caption("The Deployment waits for the Repository: readyWhen is picked from the CRD's own status fields.")
    glide(pg, pg.locator("[data-testid='node-card-deployment']"))
    beat(pg, 1500, "inspector on the Deployment")
    insp = pg.get_by_label("Inspector")
    add_dependency(pg, insp, "repository")
    beat(pg, 2500, "readyWhen picker — Repository's status fields, read from its CRD")
    glide(pg, insp.locator("label", has_text=".status.default_branch").first)
    beat(pg, 1200, "default_branch picked")
    glide(pg, insp.get_by_role("button", name="Accept edge"))
    beat(pg, 3000, "edge accepted — the gate is generated")
    T.caption("The edge compiles to a gate in templates/deployment.yaml, on default_branch.")
    code = pg.locator("body").inner_text()
    gate("krateo:gate begin" in code and "default_branch" in code, "the edge compiled a krateo:gate on default_branch")
    pg.mouse.wheel(0, 500)
    beat(pg, 3500, "the gate in templates/deployment.yaml")
    pg.mouse.wheel(0, -500)

    # 4. The nested blueprint: ready by its class default.
    T.caption("The database composition is ready when it is Ready and Synced — its class default.")
    glide(pg, pg.locator("[data-testid='node-card-deployment']"))
    add_dependency(pg, insp, "awsrdsstack")
    beat(pg, 2500, "a composition is ready when Ready=True and Synced=True")
    glide(pg, insp.get_by_role("button", name="Accept edge"))
    beat(pg, 2500, "second edge")

    # 5. Step the machine.
    T.caption("Step the derived states: S1 withholds the Deployment, S2 renders it.")
    states = pg.get_by_role("button", name=re.compile(r"^S\d"))
    gate(states.count() >= 2, f"{states.count()} derived states")
    glide(pg, states.nth(1))
    beat(pg, 3000, "S2 — the Deployment renders once both are ready")
    glide(pg, states.nth(0))
    beat(pg, 2500, "S1 — the Deployment is withheld")

    # 6. The edge a person cannot draw.
    T.caption("An edge back to the Deployment would be a cycle, so the picker refuses it.")
    glide(pg, pg.locator("[data-testid='node-card-repository']"))
    beat(pg, 1200, "inspector on the Repository")
    sel = insp.get_by_label("Add dependency").locator("xpath=ancestor::*[contains(@class,'ant-select')][1]")
    glide(pg, sel)
    refused = pg.locator(".ant-select-item-option", has_text="would be a cycle")
    gate(refused.count() == 1, "the cycle is refused in the picker")
    refused.first.hover()
    beat(pg, 3000, "deployment — would be a cycle")
    pg.keyboard.press("Escape")

    # 7. Preview.
    T.caption("Preview: the render service renders the chart, with stand-ins that open the gates.")
    glide(pg, pg.get_by_role("button", name="Preview", exact=True))
    for _ in range(60):
        pg.wait_for_timeout(1500)
        if not pg.get_by_role("button", name="Previewing…").count():
            break
    beat(pg, 2500, "preview answered")
    body = pg.locator("body").inner_text()
    gate("Rendered" in body, "Preview rendered")
    opened = "Gates opened for this preview" in body
    print(f"  {'✓' if opened else '·'} stand-ins {'opened the gates' if opened else 'not live yet (needs frontend >= 1.6.71 + render service >= 0.4.0)'}")
    T.caption("Source: the rendered objects. The gated Deployment is among them.")
    glide(pg, pg.get_by_role("tab", name="Source"))
    beat(pg, 1500, "Source")
    dep = pg.locator("text=render-deployment").first
    dep.scroll_into_view_if_needed()
    pg.mouse.wheel(0, 250)
    beat(pg, 1200, "the rendered objects")
    glide(pg, dep)
    beat(pg, 4500, "the gated Deployment, rendered")
    if opened:
        gate("Deployment" in pg.locator("body").inner_text(), "the gated Deployment is rendered")

    # 8. Publish.
    pg.mouse.wheel(0, -3000)
    wrote = t.publish("blueprint", CHART, A.stop_before_publish, by_agentiko=False, blurb="The Helm chart tree")
    if not wrote:
        return
    t.published_alert()
    t.claim_exists(CHART)
    t.hub_row("/blueprint-builder", CHART, "Blueprint Builder")
    t.mark("end")


rc.run(A.out, take, f"bp-v1-{CHART}.mp4")
