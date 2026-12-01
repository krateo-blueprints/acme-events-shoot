"""Chapter 1 with Agentiko (track B): one sentence turns Typeform's forms API into a kind.

The by-hand take (rec_ch1.py) builds the controller in the composer. Here the composer is open with NOTHING
held, one message goes into the Agentiko rail on a FRESH thread with the OpenAPI document PASTED into it, and
the agent drives the composer's own controller verbs — controllerStart, controllerPlace, controllerMapVerb,
previewRestDef — so the draft lands in the SAME composer a person would have edited. Then "Publish it.":
Agentiko asks for publishRestDef, and the destination form and the blast-radius confirm open for a person.

TWO SEGMENTS, like the by-hand take. The merge and the release it queues are not a shot — merging queues a
GitHub Actions release that packages the chart, writes it into the Marketplace index and waits for Pages.
Segment 2 (--from-register, in rec_ch1.py) films the merged row through the configured kind, and is shared:
the ladder after the merge is identical whoever drafted the controller.

FRESH THREAD, always: the agent reads its own history, and a thread carrying earlier turns can route around
the controller verbs. New thread also CLEARS the held document, so the paste comes after it, never before.

HOW THE DOCUMENT IS ATTACHED: by paste, because that is the only way the rail takes one. The rail has no file
picker (probed on the running 1.6.96) — a pasted OpenAPI document is held client-side and controllerStart
reads it as specAttached. See attach_and_ask below.

THE DESTINATION IS krateo-blueprints. Not tidiness: the release's index-package job reads
krateo-blueprints/charts with an org secret, so a chart published elsewhere is released but never added to
the Marketplace index — and then no tile exists to Install from. The portal's config defaults a controller
to krateo-platformops, so the destination owner is retyped, on camera, in both takes.

GATES: the composer holds nothing; the rail holds the pasted document and the one message carries both it
and the sentence; the rail answered (no transport error); the "Previewed … Publish is
armed" chip arrived inside SETTLE_MAX; the Form card reads create, get, update, delete; form_id is explained
as a note rather than offered as a checkbox (frontend #455); Rendered shows "Form — create form"; after
"Publish it." the destination form says the agent asked and names the controller's repository; the claim
exists; the hub lists the change request.

Usage: python3 rec_ch1_v2.py OUT_DIR --name event-feedback
       (env NO_VIDEO=1, CAPTIONS=off, HEADED=1, SETTLE_MAX=seconds, OWNER, FRONTEND)
"""
import os
import re
import time

import rec_common as rc

A = rc.args("ch1-b-take")
NAME = A.name
GROUP = os.environ.get("GROUP", f"{NAME.replace('-', '')}.example.io")
OWNER = os.environ.get("OWNER", "krateo-blueprints")
FRONTEND = os.environ.get("FRONTEND", "1.8.0")
SETTLE_MAX = int(os.environ.get("SETTLE_MAX", "420"))
SPEC_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "storyboard", "typeform-forms.openapi.yaml")
ASK = (f"Build a controller called {NAME} from the attached OpenAPI document for Typeform's forms API: "
       f"one kind, Form, created, read, updated and deleted by its id. API group {GROUP}. "
       "It calls https://api.typeform.com. Then preview it.")
ARMED = re.compile(r"Previewed \S+ — .*Publish is armed")
BLURB = "The controller chart (Chart.yaml, its RestDefinitions"
# The rail's text ends in furniture that never changes — the held-document chip, the microphone note, the
# "Autopilot drives the portal" footer — so a tail of rail_text() shows the same 160 characters at every
# poll and an agent's turn reads as nothing happening. The gates still search the whole rail; only the
# progress log and the "did anything change" test are cut back to the conversation.
FOOTER = re.compile(r"\nOpenAPI attached · |\nMicrophone access is blocked|\nAutopilot drives the portal")


def transcript(text):
    cut = FOOTER.search(text)
    return text[:cut.start()] if cut else text


rc.preflight(NAME, expect_frontend=FRONTEND, persona="marta")


def filming_the_right_build(t):
    """The preflight reads the DEPLOYMENT's image; the camera films the BUNDLE the browser loaded.

    These are not the same fact. A persistent recorder profile can keep serving the previous bundle out
    of its own HTTP cache across a roll — 2026-10-06, with the deployment already on 1.6.97, this profile
    still rendered "build 1.6.96 · 7fb2263" — so a take can pass a version preflight and still film the
    old UI. Shell.tsx stamps the bundle's own __APP_VERSION__ in the sidebar, which is the build that is
    on camera. One cache-disabled reload is allowed to clear a stale client cache; if the stamp still
    disagrees the gate fails, because then it is the cluster and not the cache.
    """
    pg = t.pg
    stamp = pg.get_by_text(re.compile(r"^build \S+ · \S+$")).first
    t.gate(t.wait_for(lambda: stamp.count() > 0, 20), "the shell says which build it is running")
    if stamp.inner_text().split()[1] != FRONTEND:
        print(f"  · the browser loaded {stamp.inner_text()!r}, not {FRONTEND} — reloading with the cache off")
        cdp = pg.context.new_cdp_session(pg)
        cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
        pg.reload(wait_until="domcontentloaded")
        t.beat(7000, "reloaded past a stale cache")
        t.wait_for(lambda: stamp.count() > 0, 20)
        cdp.send("Network.setCacheDisabled", {"cacheDisabled": False})
    built = stamp.inner_text().split()[1]
    t.gate(built == FRONTEND, f"the browser is filming the build the preflight checked ({built} == {FRONTEND})")


def attach_and_ask(t):
    """The product's gesture for "the document is attached to the ask": a PASTE into the rail's box.

    THE RAIL HAS NO FILE PICKER. Probed on the running 1.6.96 (2026-10-06): zero input[type=file] in the
    rail, and none anywhere on the composer page while the rail is open — the composer's own Start modal
    has one (rec_ch1.py uses it), AutopilotRail.tsx does not. 1.6.97 does not change the rail at all
    (its only composer change is the Chart.yaml icon, #454's fix carried to controllers). What the rail has is onPaste: a pasted
    document whose ROOT declares `openapi`/`swagger` is held client-side (oasAttachment.ts, 512 KiB cap,
    cleared by New thread) and the chip "OpenAPI attached · N KiB — held in the portal, substituted at
    publish" appears, while the text itself stays in the box and rides with the message. controllerStart
    reads the held copy as `specAttached: true` (controllerVerbs.ts readSource); the document bytes go
    user -> cluster verbatim and are never reproduced by the model.

    The earlier `if attach.count(): set_input_files(...)` was a SILENT no-op: count() is 0, so the take
    would have asked the agent to read a document that was never attached. Hence the gate: a take that
    cannot attach the document must fail here, not three minutes later inside the agent's turn.
    """
    pg = t.pg
    with open(SPEC_FILE) as f:
        doc = f.read()
    box = pg.get_by_placeholder("Ask Autopilot to do something\u2026")
    t.glide(box)
    pg.context.grant_permissions(["clipboard-read", "clipboard-write"], origin=rc.URL)
    pg.evaluate("text => navigator.clipboard.writeText(text)", doc)
    box.press("ControlOrMeta+V")
    held = t.rail().get_by_test_id("autopilot-oas-attachment")
    t.gate(t.wait_for(lambda: held.count() == 1, 15), "the rail holds the pasted OpenAPI document")
    print("  attachment:", held.inner_text().splitlines()[0])
    t.beat(2500, "document attached")
    # The caret is where the paste left it, at the end of the document, so the sentence is typed AFTER it
    # and the one message carries both. The gate refuses to send a message missing either half.
    box.press_sequentially(ASK, delay=18)
    value = box.input_value()
    t.gate(value.startswith(doc[:40]) and value.endswith(ASK),
           f"the one message carries the document and the sentence ({len(value)} chars)")
    t.beat(1200, "the ask, typed")
    box.press("Enter")


def take(t):
    pg = t.pg
    print(f"name: {NAME}  group: {GROUP}  owner: {OWNER}\nask: {ASK}")
    rc.wait_agents_idle()
    pg.goto(f"{rc.URL}/controller-builder/compose", wait_until="domcontentloaded")
    t.beat(7000, "composer open, nothing held")
    rc.signed_in(t, "/controller-builder/compose", persona="marta")
    filming_the_right_build(t)
    t.mark("open")
    t.gate(pg.get_by_role("button", name="Start a controller").count() == 1
           and not pg.get_by_role("button", name="Close draft").count(), "the composer holds no draft")
    t.caption("The Controller Builder, empty. This time Agentiko builds the controller.")
    t.beat(2000, "empty composer")

    # 1. One message, on a fresh thread, with the document attached.
    t.open_rail_fresh()
    t.caption("One sentence and the document: the API, the name, the one kind.")
    attach_and_ask(t)
    t.caption("Agentiko reads the document and maps the four operations.")

    # 2. The turn: the draft lands in this composer, and Preview arms Publish.
    t_ask = time.time()
    last, seen = None, set()
    card = pg.get_by_role("button", name=re.compile(r"^Form — "))
    while time.time() - t_ask < SETTLE_MAX:
        pg.wait_for_timeout(2500)
        text = t.rail_text()
        if "Autopilot request failed" in text:
            raise SystemExit("GATE FAILED: the rail answered with a transport error")
        if pg.get_by_role("button", name="Close draft").count() and "held" not in seen:
            seen.add("held")
            t.caption("The draft lands in the same composer a person would have used.")
        if card.count() and "placed" not in seen:
            seen.add("placed")
            t.caption("One Kind, Form, with the verbs the document declares.")
        said = transcript(text)
        if said != last:
            print(f"  [{time.time() - t.t0:6.1f}s] +{time.time() - t_ask:4.0f}s "
                  f"card={card.get_attribute('aria-label') if card.count() else None} | "
                  f"{said[-200:].replace(chr(10), ' | ')}", flush=True)
            last = said
        if ARMED.search(text):
            break
    print(f"  SETTLE {time.time() - t_ask:.0f}s (ceiling {SETTLE_MAX}s)")
    if ARMED.search(t.rail_text()):
        t.waited(t_ask, "The controller is drafted and previewed")
    t.gate(ARMED.search(t.rail_text()), f"the 'Previewed … Publish is armed' chip arrived inside {SETTLE_MAX}s")
    t.glide(t.rail().get_by_text(ARMED).last, click=False)
    t.caption("Previewed: the same render service, the same create form.")
    t.beat(3500, "the armed chip")
    with open(os.path.join(t.out, "rail-armed.txt"), "w") as f:
        f.write(t.rail_text())

    # 3. What the agent built — the same facts the by-hand take settles by hand.
    label = card.get_attribute("aria-label") if card.count() else None
    t.gate(label == "Form — create, get, update, delete", f"the Form card reads create, get, update, delete ({label})")
    t.glide(card)
    insp = pg.get_by_role("region", name="Inspector")
    t.gate(insp.get_by_text(f"{GROUP}/v1alpha1", exact=False).count() > 0, f"served as {GROUP}/v1alpha1")
    # The same #455 behaviour the by-hand take asserts: a path-item parameter spec never carries is
    # explained, not excluded. An agent that "helpfully" excluded it would be building a different chart.
    note = insp.get_by_text(re.compile(r"form_id is read from status, and spec never asks for it"))
    t.gate(note.count() == 1, "form_id is explained as a note, not offered as a checkbox (#455)")
    t.caption("The same Form kind, the same verbs a person would settle.")
    t.beat(4000, "the Form Kind in the inspector")
    tab = pg.get_by_role("tab", name="Rendered", exact=True)
    t.gate(t.wait_for(lambda: tab.count() == 1, 10), "the Rendered tab is there")
    t.glide(tab)
    form = pg.get_by_text("Form — create form").first
    t.gate(t.wait_for(lambda: form.count() == 1, 20), "Rendered shows the Form create form")
    form.scroll_into_view_if_needed()
    t.caption("Rendered: the create form a person will fill, generated from the CRD.")
    t.beat(4500, "the create form")

    # 4. "Publish it." — the agent asks; a person confirms, twice.
    pg.mouse.wheel(0, -3000)
    t.caption("Now: “Publish it.”")
    t.ask("Publish it.", delay=60)
    wrote = t.publish("controller", NAME, A.stop_before_publish, by_agentiko=True, blurb=BLURB, owner=OWNER)
    if not wrote:
        return
    t.beat(4000, "the rail answers")
    with open(os.path.join(t.out, "rail-published.txt"), "w") as f:
        f.write(t.rail_text())
    t.claim_exists(NAME)
    t.hub_row("/controller-builder", NAME, "Controller Builder")
    t.caption("Marta confirms each write. The rest is the same ladder: merge, Register, Create.")
    t.beat(4500, "closing card")
    t.mark("end")


rc.run(A.out, take, f"ch1-agentiko-{NAME}.mp4", cut_waits_default=True, persona="marta")
