"""CB V2 — the Controller Builder with Agentiko: one message, the same composer, then "Publish it."

V1 builds the Pet controller by hand in /controller-builder/compose. Here the composer is open with NOTHING
held, one message goes into the Agentiko rail (the product's Autopilot rail) on a fresh thread, and the agent
drives the composer's own controller verbs — controllerStart, controllerPlace, controllerMapVerb … and
previewRestDef — so the draft lands in the SAME composer: Resources, Inspector, the Rendered create form.
Then "Publish it.": the agent asks for publishRestDef, the portal's destination form and blast-radius confirm
open, and a person confirms both. The take ends on the hub's change-request row.

FRESH THREAD, always: the agent reads its own history, and a thread carrying earlier turns can route around
the controller verbs.

GATES, asserted as the take runs: the composer holds nothing; the rail answered (no transport error); the
"Previewed … Publish is armed" chip arrived inside SETTLE_MAX (default 6 min); the Pet card reads create, get,
update, delete — nothing to choose, no findby; the Rendered tab shows "Pet — create form"; after "Publish it."
the destination form opens saying the agent asked, and names the controller's repository; the claim exists;
the hub lists it.

Usage: python3 rec_cb_v2.py OUT_DIR --name cb-v2-20261002-1 [--stop-before-publish]
       (env NO_VIDEO=1, HEADED=1, SETTLE_MAX=seconds, THEME, VIEWPORT)
"""
import os
import re
import time

import rec_common as rc

A = rc.args("cb-v2-take")
NAME = A.name
GROUP = f"{NAME.replace('-', '')}.example.io"
SETTLE_MAX = int(os.environ.get("SETTLE_MAX", "360"))
ASK = (f"Start a controller draft: specUrl https://petstore3.swagger.io/api/v3/openapi.json, name {NAME}, group {GROUP}, "
       "base URL https://petstore3.swagger.io/api/v3. Place only the pet group as the Pet kind with create, get, update "
       "and delete. Omit findby. Then preview it.")
ARMED = re.compile(r"Previewed \S+ — .*Publish is armed")
BLURB = "The controller chart (Chart.yaml, its RestDefinitions"


def take(t):
    pg = t.pg
    print(f"name: {NAME}\nask: {ASK}")
    rc.require_fresh(NAME)
    rc.wait_agents_idle()
    pg.goto(f"{rc.URL}/controller-builder/compose", wait_until="domcontentloaded")
    t.beat(7000, "composer open, nothing held")
    rc.signed_in(t, "/controller-builder/compose")
    t.mark("open")
    t.gate(pg.get_by_role("button", name="Start a controller").count() == 1
           and not pg.get_by_role("button", name="Close draft").count(), "the composer holds no draft")
    t.caption("The Controller Builder, empty. This time Agentiko builds the controller.")
    t.beat(1500, "empty composer")

    # 1. One message, on a fresh thread.
    t.open_rail_fresh()
    t.caption("One message: the Petstore document, the pet group as the Pet Kind, findby left out, then preview.")
    t.ask(ASK)
    t.caption("Agentiko works through the composer's own controller verbs: start, place, map, preview.")

    # 2. The turn: chips, the draft in the composer, the preview armed.
    t_ask = time.time()
    last, seen = None, set()
    card = pg.get_by_role("button", name=re.compile(r"^Pet — "))
    while time.time() - t_ask < SETTLE_MAX:
        pg.wait_for_timeout(2500)
        text = t.rail_text()
        if "Autopilot request failed" in text:
            raise SystemExit("GATE FAILED: the rail answered with a transport error")
        if pg.get_by_role("button", name="Close draft").count() and "held" not in seen:
            seen.add("held")
            t.caption("Agentiko started the controller in this composer — the same draft a person edits.")
        if card.count() and "placed" not in seen:
            seen.add("placed")
            t.caption("The pet group, placed as the Pet Kind; its verbs mapped by the composer's own rules.")
        if text != last:
            print(f"  [{time.time() - t.t0:6.1f}s] +{time.time() - t_ask:4.0f}s card={card.get_attribute('aria-label') if card.count() else None} | "
                  f"{text[-160:].replace(chr(10), ' | ')}", flush=True)
            last = text
        if ARMED.search(text):
            break
    settle = time.time() - t_ask
    print(f"  SETTLE {settle:.0f}s (ceiling {SETTLE_MAX}s)")
    if ARMED.search(t.rail_text()):
        t.waited(t_ask, "The controller is drafted and previewed")
    t.gate(ARMED.search(t.rail_text()), f"the 'Previewed … Publish is armed' chip arrived inside {SETTLE_MAX}s")
    chip = t.rail().get_by_text(ARMED).last
    t.glide(chip, click=False)
    t.caption("Previewed: oasgen-render generated the CRDs, and Publish is armed.")
    t.beat(3500, "the armed chip")
    with open(os.path.join(t.out, "rail-armed.txt"), "w") as f:
        f.write(t.rail_text())

    # 3. What the agent built, in the composer.
    label = card.get_attribute("aria-label") if card.count() else None
    t.gate(label == "Pet — create, get, update, delete", f"the Pet card reads create, get, update, delete ({label})")
    t.glide(card)
    t.caption("Pet: create, get, update, delete — and no findby, as asked.")
    t.beat(3500, "the Pet Kind in the inspector")
    insp = pg.get_by_role("region", name="Inspector")
    t.gate(insp.get_by_text(f"{GROUP}/v1alpha1", exact=False).count() > 0, f"served as {GROUP}/v1alpha1")
    tab = pg.get_by_role("tab", name="Rendered", exact=True)
    t.gate(t.wait_for(lambda: tab.count() == 1, 10), "the Rendered tab is there")
    t.glide(tab)
    form = pg.get_by_text("Pet — create form").first
    t.gate(t.wait_for(lambda: form.count() == 1, 15), "Rendered shows the Pet create form")
    form.scroll_into_view_if_needed()
    t.caption("Rendered: the Pet create form, generated from the CRD the preview produced.")
    t.beat(4500, "the create form")

    # 4. "Publish it."
    pg.mouse.wheel(0, -3000)
    t.caption("Now: “Publish it.”")
    t.ask("Publish it.", delay=60)
    wrote = t.publish("controller", NAME, A.stop_before_publish, by_agentiko=True, blurb=BLURB)
    if not wrote:
        return
    t.beat(4000, "the rail answers")
    with open(os.path.join(t.out, "rail-published.txt"), "w") as f:
        f.write(t.rail_text())
    t.claim_exists(NAME)
    t.hub_row("/controller-builder", NAME, "Controller Builder")
    t.mark("end")


rc.run(A.out, take, f"cb-v2-agentiko-{NAME}.mp4", cut_waits_default=True)
