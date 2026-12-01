"""Chapter 2 with Agentiko (track B): one sentence turns a meetup site into a blueprint.

The by-hand take (rec_ch2.py) draws the four resources from the palette and the two edges in the Inspector.
Here the composer is open with NOTHING held, one message goes into the Agentiko rail on a FRESH thread, and
Agentiko delegates the chart to core-provider-agent — the only blueprint author (portal-protocol, deployed
2026-10-06: "ask it for the tree … and carry its output into previewBlueprint unchanged, since it has already
rendered the chart and validated the rendered manifests against this cluster's CRDs"). The tree it returns is
held as the draft in the SAME composer a person would have edited: its descriptor becomes the graph, its edges
become the generated gates, the machine steps the same way. Then a person steps the states and presses Preview,
and "Publish it." opens the destination form and the blast-radius confirm for them to answer.

FRESH THREAD, always: the agent reads its own history, and a thread carrying earlier turns can route around
the specialist. The rail reopens on the LAST thread before New thread clears it, which is why `segments()`
cuts those two seconds out of the mp4 — proven in rec_bp_v2.py / rec_pb_v2.py.

TWO SEGMENTS, like chapter 1. This take ends on the hub's change-request row; the merge and the release it
queues are the storyboard's "(cut)", and segment 2 (rec_ch2.py --from-install) films the Marketplace tile
through the installed CompositionDefinition — the ladder after the merge is identical whoever drafted the
chart, so it is shot once, by hand.

THE DESTINATION IS krateo-blueprints, as in chapter 1: the release's index-package job reads
krateo-blueprints/charts with an org secret, so a chart published elsewhere is released but never added to the
Marketplace index — and then no tile exists to Install from. It is also the configured default here, so
nothing is normally retyped; `owner=` is passed anyway so the take is self-describing and a reconfigured
portal is corrected on camera instead of publishing somewhere the index cannot see.

WHAT WAS READ OFF THE RUNNING BUILD (frontend 1.6.97 on the demo cluster, 2026-10-06), so these are the product's
own strings and not a guess:
  rail, while the turn runs   "asking core-provider-agent" — liveActivity.tsx's `asking ${entry.agent}`, the
                              agent name decoded from kagent's `krateo_system__NS__core_provider_agent`
                              (evidence.ts agentFromToolName). It shows only in the LIVE strip, which keeps
                              the last FOUR steps, and only while the message streams; once the turn ends the
                              rail collapses it into "Evidence · N". So the chip is caught by polling AND,
                              if it scrolled past, read back out of the Evidence panel — see delegated().
  rail, the agent's preview   "preview <chart> (N objects)" (previewHandlers.ts previewBlueprintSpec) —
                              "(render failed)" or "(draft rejected)" when it did not render, which is a
                              gate failure here, not a thing to film around.
  composer, after Preview     Alert "Rendered N objects — read them in Source. Publish is on until the chart
                              changes." (renderOutcome.ts) with "Gates opened for this preview: …" under it
                              (previewStubs.ts). There is no Rendered TAB for a chart: Chart files | Source.
  the states                  the stepper group "States of the machine", buttons labelled S1, S2 …
                              (ArchitectureCanvas.tsx, stepperModel.ts).
  a node card                 title="<Kind> · <apiVersion>" and aria-label "<id>, a <Kind> (<class>)"
                              (ArchitectureNodeCard.tsx) — which is how the Form's GROUP is checked below.
  the create form             "Create form preview" (previewFormSection.tsx), the draft's values.schema.json
                              mounted read-only through the production SchemaForm: literally the form Luca
                              fills in chapter 4.
  the destination form        "Where should this blueprint be committed?", the blurb BLURB below, and
                              "Autopilot asked to publish this blueprint." (publishTargetForm.tsx).

NOT YET VERIFIABLE, gated so a rehearsal fails loudly rather than a take filming something untrue. Each is
marked again at the line that uses it:
  • the Form kind. Chapter 1 (track B) registers event-feedback -> kind Form in group eventfeedback.example.io,
    and it does not exist on 057 yet. It also COLLIDES by name: forms.widgets.templates.krateo.io is already
    served (it is a Krateo widget), so "a Form" is ambiguous on this cluster and an agent that reaches for the
    widget would build a chart that has nothing to do with feedback. Hence the group gate, not a kind gate.
  • the six parameters. The storyboard's count, and the one thing in this take that no product string can
    promise: the only Agentiko-authored blueprint on record (draft-blueprint-admin-bp-v2-20261002-1, read
    2026-10-06) shipped values.schema.json with "properties": {} — nothing a team can set. Its ask never
    mentioned parameters; this one lists them. If the gate fails, the ask is what needs work.
  • four resources and two edges. The SHAPE is proven (the descriptor of that same record parses to 3
    resources and 2 dependsOn refs with the reader below); the COUNTS are this ask's, and the agent's.
  • whether the chart renders at all. core-provider-agent validates against this cluster's CRDs, and
    ComputeInstance IS served here (computeinstances.compute.cnrm.cloud.google.com/v1beta1, one of 187 cnrm
    CRDs, read 2026-10-06) — but the Form's CRD arrives only with chapter 1.

Usage: python3 rec_ch2_v2.py OUT_DIR --name meetup-site
       (env NO_VIDEO=1, CAPTIONS=off, HEADED=1, SETTLE_MAX=seconds, OWNER, FRONTEND, FORM_GROUP, PARAMS)
"""
import json
import os
import re
import time

import rec_common as rc

A = rc.args("ch2-b-take")
NAME = A.name
# The composition Kind the composer derives from the name (chartIdentity.ts compositionKind): meetup-site ->
# MeetupSite. Said in the closing caption, so it has to be the composer's own derivation, not a guess.
KIND = "".join(part.capitalize() for part in NAME.split("-"))
OWNER = os.environ.get("OWNER", "krateo-blueprints")
FRONTEND = os.environ.get("FRONTEND", "1.8.0")
SETTLE_MAX = int(os.environ.get("SETTLE_MAX", "900"))
# UNVERIFIED until chapter 1 (track B) has merged and released: the kind is Form, and the group is the one
# rec_ch1_v2.py gives the controller — event-feedback -> eventfeedback.example.io. The group is what the gate
# reads, because forms.widgets.templates.krateo.io is ALSO served on 057 and is a different Form entirely.
FORM_KIND = os.environ.get("FORM_KIND", "Form")
FORM_GROUP = os.environ.get("FORM_GROUP", "eventfeedback.example.io")
# Verified on 057 (2026-10-06): computeinstances.compute.cnrm.cloud.google.com, served version v1beta1.
VM_KIND = os.environ.get("VM_KIND", "ComputeInstance")
VM_GROUP = os.environ.get("VM_GROUP", "compute.cnrm.cloud.google.com")
# image · replicas · cpu/memory requests+limits (one resources object) · health check path · survey title ·
# machine type. `global` is never counted: composition-dynamic-controller adds that block to the values of
# every render and the chart only declares it so Helm's schema check does not refuse the composition
# (blueprintDraft.ts lintValuesSchemaRoot) — it is the controller's key, not a parameter a team sets.
PARAMS = int(os.environ.get("PARAMS", "6"))
ASK = (f"Make a blueprint called {NAME}: a web Deployment with a Service, a feedback Form from event-feedback, "
       "and a small Google Cloud VM through Config Connector. The Deployment waits for the Form and the VM, "
       "and nothing else waits for anything. "
       "Six parameters a team sets: image; replicas; resources, as ONE object holding cpu request, cpu "
       "limit, memory request and memory limit; health check path; survey title; VM machine type.")
# publishTargetForm.tsx KIND_BLURB.blueprint, read off 1.6.97. rec_ch2.py's by-hand BLURB ("The chart
# (Chart.yaml, its templates") is NOT this build's wording and would fail the same gate.
# WHY THE ASK SAYS "and nothing else waits for anything". Left to itself (057, 2026-10-06) the agent
# also made the Service wait for the Deployment — three edges, and three derived states. That is arguably
# better engineering, but it is NOT what track A published: krateo-blueprints/event-site's
# templates/architecture.yaml carries exactly two, `deployment dependsOn form, computeinstance`, with the
# Service depending on nothing. The two tracks are shot to be compared, and this chapter's narration is
# "two edges … S1 creates the Form and the VM, S2 starts the web app" in both. Track A is already merged,
# released and installed, so the graph is settled; stating it completely in the ask is specification, not
# a trick. If the THREE-edge graph is preferred, that is a storyboard change and track A must be re-shot.
BLURB = "The Helm chart tree (Chart.yaml, values.schema.json, templates/)"
# WHY THE ASK SAYS "Six … resources, as ONE object". The earlier wording — "cpu and memory requests and
# limits" — reads as two parameters, or four, and the agent took it that way: it authored seven top-level
# properties (image, replicas, cpu, memory, healthCheckPath, surveyTitle, vmMachineType) against a gate
# and a caption that both say six (057, 2026-10-06). The storyboard counts `resources` as one, and
# rec_ch2.py's by-hand schema nests cpu/memory request and limit inside it, so naming the shape keeps the
# two tracks comparable and keeps chapter 4's field labels ("cpu request", "cpu limit") the same in both.
# The agent's own render, as the portal reports it (previewHandlers.ts): "preview <chart> (N objects)" when it
# rendered — and the draft is held and armed only then — "(render failed)" or "(draft rejected)" when it did
# not. Every one of these chips is collected in order and only the LAST is gated: an agent that is refused and
# corrects itself has not failed the take, and an agent whose last word is a refusal has.
PREVIEW_CHIP = re.compile(rf"preview {re.escape(NAME)} \(([^)]*)\)")
# The three ways a render can be reported as NOT having happened (previewHandlers.ts): the two outcome
# strings, and the graceful-absence label when neither previewBlueprint transport is available. These are
# gate failures whatever the chip is called, because the agent cannot relabel them away.
FAILURE_CHIP = re.compile(r"\(render failed\)|\(draft rejected\)|render(?:ing)? (?:is )?unavailable",
                          re.IGNORECASE)
RENDERED_CHIP = re.compile(r"^\d+ objects?$")
# The person's Preview, as the composer reports it (renderOutcome.ts).
RENDERED = re.compile(r"Rendered \d+ objects? — read them in Source")
# The rail's text ends in furniture that never changes — the microphone note, the "Autopilot drives the
# portal" footer — so a tail of rail_text() reads the same at every poll and a long turn looks like nothing
# happening. The gates search the whole rail; only the progress log and the "is it still busy" test are cut
# back to the conversation. Same device as rec_ch1_v2.py.
FOOTER = re.compile(r"\nMicrophone access is blocked|\nAutopilot drives the portal")

NODES_JS = """() => [...document.querySelectorAll('[data-testid^="node-card-"]')].map((e) => ({
  id: e.dataset.testid.slice('node-card-'.length),
  title: e.getAttribute('title') || '',
  label: e.getAttribute('aria-label') || '',
}))"""


def transcript(text):
    cut = FOOTER.search(text)
    return text[:cut.start()] if cut else text


def nodes(pg):
    """Every card on the canvas: {id, kind, apiVersion}. The kind and the FULL apiVersion come from the
    card's own title attribute ("Form · eventfeedback.example.io/v1alpha1", ArchitectureNodeCard.tsx); the
    visible eyebrow shows the group alone and is upper-cased by CSS, so it cannot answer the group question."""
    out = []
    for card in pg.evaluate(NODES_JS):
        kind, _, api = card["title"].partition(" · ")
        out.append({"id": card["id"], "kind": kind.strip(), "apiVersion": api.strip(), "label": card["label"]})
    return out


def descriptor(name):
    """The chart's own descriptor, read from the draft record on the cluster (read-only kubectl).

    The record IS the draft (draftRecord.ts: draft-<kind>-<owner>-<slug> in krateo-preview, the whole held
    tree under draft.json), so this reads what a Publish would commit rather than what the canvas drew.
    Returns (resources, files): each resource as {id, kind, apiVersion, waits}, waits being the ids it
    depends on — the descriptor's own `dependsOn: - ref:` entries, which are what the gates are generated
    from. Proven against draft-blueprint-admin-bp-v2-20261002-1: 3 resources, 2 edges."""
    files = json.loads(rc.kget("-n", "krateo-preview", "get", "configmap", f"draft-blueprint-admin-{name}",
                               "-o", r"jsonpath={.data.draft\.json}"))["files"]
    arch = files.get("templates/architecture.yaml", "")
    body = arch.split("architecture: |", 1)[-1].split("{{- /* krateo:graph begin")[0]
    out = []
    for block in re.split(r"^\s+- id:\s*", body, flags=re.M)[1:]:
        kind = re.search(r"^\s+kind:\s*(\S+)", block, re.M)
        api = re.search(r"^\s+apiVersion:\s*(\S+)", block, re.M)
        out.append({"id": block.split("\n", 1)[0].strip(),
                    "kind": kind.group(1) if kind else None,
                    "apiVersion": api.group(1) if api else None,
                    "waits": re.findall(r"^\s+- ref:\s*(\S+)", block, re.M)})
    return out, files


def parameters(files):
    """The top-level parameters a team sets — values.schema.json's properties, less `global`."""
    schema = json.loads(files.get("values.schema.json", "{}"))
    return [key for key in (schema.get("properties") or {}) if key != "global"]


def delegated(t, seen):
    """Whether this turn asked core-provider-agent, read the two places the rail says so.

    `seen` is True when polling caught "asking core-provider-agent" in the LIVE strip. That strip keeps only
    the last FOUR steps and disappears when the turn ends (liveActivity.tsx), so a turn that ran more tools
    after the delegation can hide it from a 2.5 s poll. The post-hoc record is the Evidence panel, collapsed
    by default: open it and the delegation's own row names the specialist (AutopilotRail.tsx DelegationRow).
    Opening it is a read — it GETs the specialist's session to resolve its sub-evidence, nothing else."""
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
    return "core-provider-agent" in text


def segments(t):
    """1.5 s of the empty composer, then from the fresh thread on: the rail reopens on the LAST thread
    before New thread clears it, and that thread is not part of this take (rec_bp_v2.py / rec_pb_v2.py)."""
    s = t.marks["start"]
    a0 = t.marks["open"] - s
    b0 = t.marks["fresh"] - s - 0.2
    b1 = t.marks.get("end", t.marks.get("armed", time.time())) - s + 3.5
    return [(a0, a0 + 1.5), (b0, b1)]


rc.preflight(NAME, expect_frontend=FRONTEND, persona="marta")


def take(t):
    pg = t.pg
    print(f"name: {NAME}  kind: {KIND}  owner: {OWNER}\nask: {ASK}")
    rc.wait_agents_idle()
    pg.goto(f"{rc.URL}/blueprint-builder/compose", wait_until="domcontentloaded")
    t.beat(7000, "composer open, nothing held")
    rc.signed_in(t, "/blueprint-builder/compose", persona="marta")
    t.mark("open")
    t.gate(pg.get_by_role("button", name="Start a chart").count() == 1
           and not pg.get_by_role("button", name="Close draft").count(), "the composer holds no draft")
    t.caption("The Blueprint Composer, empty. This time Agentiko builds the chart.")
    t.beat(2000, "empty composer")

    # 1. One message, on a fresh thread.
    t.open_rail_fresh()
    t.caption("One sentence: what a meetup site is, what waits for what, and what a team may set.")
    t.ask(ASK)
    t.caption("Agentiko works on the chart: the specialist authors the files, the composer holds them.")

    # 2. The turn: the delegation, then the chart landing in this composer, rendered.
    t_ask = time.time()
    last, seen, said_delegation, previews = None, set(), False, []
    while time.time() - t_ask < SETTLE_MAX:
        pg.wait_for_timeout(2500)
        text = t.rail_text()
        if "Autopilot request failed" in text:
            raise SystemExit("GATE FAILED: the rail answered with a transport error")
        chips = PREVIEW_CHIP.findall(text)   # every render chip, in the order the rail shows them
        if len(chips) > len(previews):
            for outcome in chips[len(previews):]:
                print(f"  [{time.time() - t.t0:6.1f}s] +{time.time() - t_ask:4.0f}s "
                      f"the agent's render: {NAME} ({outcome})", flush=True)
            previews = chips
        if not said_delegation and re.search(r"asking core-provider-agent", text, re.I):
            said_delegation = True
            print(f"  ✓ delegated to core-provider-agent at {time.time() - t_ask:.0f}s")
            t.caption("Agentiko hands the chart to the specialist that renders and validates it.")
        if pg.get_by_role("button", name="Close draft").count() and "held" not in seen:
            seen.add("held")
            t.caption("The chart lands in the same composer a person would have used.")
        shown = [n["kind"] for n in nodes(pg)]
        state = (tuple(shown), transcript(text))
        if state != last:
            print(f"  [{time.time() - t.t0:6.1f}s] +{time.time() - t_ask:4.0f}s nodes={shown} | "
                  f"{state[1][-200:].replace(chr(10), ' | ')}", flush=True)
            last = state
        # Settled: the four resources are on the canvas, the agent's own render reported objects, and the
        # rail is neither streaming nor mid-step. The busy words are looked for in the CONVERSATION's tail,
        # never the whole rail: "working" and "answering" occur in ordinary prose.
        streaming = bool(re.match(r"\s*Autopilot\s*\n\s*STREAMING", text))
        busy = streaming or re.search(r"answering|thinking|working", state[1][-120:], re.I)
        if len(shown) >= 4 and previews and RENDERED_CHIP.match(previews[-1]) and not busy:
            break
    print(f"  SETTLE {time.time() - t_ask:.0f}s (ceiling {SETTLE_MAX}s)")
    rail = t.rail_text()
    previews = PREVIEW_CHIP.findall(rail) or previews
    # THE PORTAL'S LABEL IS A FALLBACK, NOT A PROMISE. previewHandlers.ts:117 is
    # `label: proposal.label ?? \`preview ${name} (${outcome})\`` — when the AGENT names its own chip the
    # generated "preview <chart> (N objects)" never appears. It did exactly that on 057 (2026-10-06):
    # the chip read "Preview dry-meetup-site blueprint" while the chart was open in the composer with all
    # four nodes and the right edges. Gating on the generated wording failed a render that had plainly
    # happened. So: take the portal's own count when it is there, and otherwise require the two things
    # that are true only of a real render — no failure marker in the rail, and the draft on the canvas.
    counted = bool(previews) and bool(RENDERED_CHIP.match(previews[-1]))
    failed = [m for m in FAILURE_CHIP.findall(rail)]
    on_canvas = len(nodes(pg))
    rendered = counted or (not failed and on_canvas >= 4)
    if rendered and on_canvas >= 4:
        t.waited(t_ask, "The chart is drafted and rendered")
    print(f"  the agent's renders, in order: {previews}; failures: {failed}; nodes: {on_canvas}")
    t.gate(rendered, f"the agent's render produced a held chart inside {SETTLE_MAX}s "
                     f"(portal count {previews or 'absent'}, failures {failed}, {on_canvas} nodes)")
    t.gate(delegated(t, said_delegation), "the turn asked core-provider-agent, the only blueprint author")
    with open(os.path.join(t.out, "rail-drafted.txt"), "w") as f:
        f.write(t.rail_text())
    # The agent's preview is adopted by the composer that is already mounted (previewSurface.tsx
    # onPreviewSurfaceClaimed), so it shows INLINE in the lower half and the canvas stays on camera.
    # Defensive only: if this build still put it in the drawer, close it with the drawer's own control so
    # the graph the next beat is about is not behind it. A chart preview holds nothing that a close tears
    # down (that is the PAGE case, which is why rec_ch3_v2.py never closes one).
    drawer = pg.get_by_role("dialog").filter(has_text=f"Blueprint preview — {NAME}")
    if drawer.count() and drawer.last.is_visible():
        print("  (the preview opened as a drawer; closing it to show the canvas)")
        t.glide(drawer.last.get_by_role("button", name="Close").first)
        t.beat(1500, "drawer closed")

    # 3. What the agent built — the same four facts the by-hand take settles by hand.
    graph = nodes(pg)
    print("  canvas:", [f"{n['id']} = {n['kind']} · {n['apiVersion']}" for n in graph])
    t.gate(len(graph) == 4, f"four resources on the canvas ({[n['kind'] for n in graph]})")
    by_kind = {n["kind"]: n for n in graph}
    t.gate("Deployment" in by_kind and "Service" in by_kind,
           f"the web app and its Service are nodes ({sorted(by_kind)})")
    # UNVERIFIED until chapter 1 released the kind — and the GROUP is the gate, not the kind: 057 already
    # serves forms.widgets.templates.krateo.io, a Krateo widget that is also called Form. A chart built on
    # that one would be a different chart that happens to pass a kind check.
    t.gate(FORM_KIND in by_kind and by_kind[FORM_KIND]["apiVersion"].startswith(f"{FORM_GROUP}/"),
           f"the feedback Form is chapter 1's kind, not the widget "
           f"({by_kind.get(FORM_KIND, {}).get('apiVersion')} starts with {FORM_GROUP}/)")
    # Config Connector's own kind, verified served on 057: compute.cnrm.cloud.google.com/v1beta1.
    t.gate(VM_KIND in by_kind and by_kind[VM_KIND]["apiVersion"].startswith(f"{VM_GROUP}/"),
           f"the check-in VM is Config Connector's {VM_KIND} "
           f"({by_kind.get(VM_KIND, {}).get('apiVersion')} starts with {VM_GROUP}/)")
    t.caption("The same graph and form a person draws.")
    t.beat(4000, "the chart the agent built, in the same composer")

    # The edges and the parameters, read from the draft record — what a Publish would commit, not what the
    # canvas drew. The canvas cannot answer either: the edges are drawn on a graph canvas, not in the DOM.
    resources, files = descriptor(NAME)
    print("  descriptor:", [(r["id"], r["kind"], r["waits"]) for r in resources])
    t.gate(len(resources) == 4, f"the descriptor declares four resources ({[r['kind'] for r in resources]})")
    edges = [(r["id"], ref) for r in resources for ref in r["waits"]]
    t.gate(len(edges) == 2, f"two edges, and only two ({edges})")
    dep = next((r for r in resources if r["kind"] == "Deployment"), None)
    waited_on = {r["id"]: r["kind"] for r in resources if dep and r["id"] in dep["waits"]}
    t.gate(dep and len(dep["waits"]) == 2 and sorted(waited_on.values()) == sorted([FORM_KIND, VM_KIND]),
           f"the Deployment is the one that waits, for the Form and the VM ({waited_on})")
    # UNVERIFIED, and the likeliest failure in this take: the one Agentiko-authored blueprint on record
    # shipped "properties": {}. A failure here is the ask's to answer, not a selector's.
    params = parameters(files)
    print("  parameters:", params)
    t.gate(len(params) == PARAMS, f"{PARAMS} parameters a team sets ({len(params)}: {params})")
    with open(os.path.join(t.out, "descriptor.json"), "w") as f:
        json.dump({"resources": resources, "edges": edges, "parameters": params}, f, indent=1)
    t.caption("Four resources, two waits, and the parameters a team fills — in the chart, not in anyone's head.")
    t.beat(4000, "the descriptor's own facts")

    # 4. The states the gates derive, and the render.
    states = pg.get_by_role("group", name="States of the machine").get_by_role("button")
    t.gate(states.count() >= 2, f"the machine has at least two states ({states.count()})")
    t.caption("The same two states, the same render.")
    t.glide(states.nth(0))
    t.beat(2500, "S1 — the Form and the VM; the app is withheld")
    t.glide(states.nth(states.count() - 1))
    t.beat(2500, "the last state — the app renders")
    t.glide(pg.get_by_role("button", name="Preview", exact=True))
    t.gate(t.wait_for(lambda: not pg.get_by_role("button", name="Previewing…").count(), 300, 2000),
           "Preview answered")
    body = pg.locator("body").inner_text()
    t.gate(RENDERED.search(body), f"the composer says Rendered ({(RENDERED.search(body) or [''])[0]})")
    print("  render outcome:", RENDERED.search(body).group(0))
    t.gate("Gates opened for this preview" in body, "the render stood in for the gates, and says so")
    form = pg.get_by_text("Create form preview").first
    t.gate(t.wait_for(lambda: form.count() > 0, 20), "the preview shows the create form (values.schema.json)")
    form.scroll_into_view_if_needed()
    t.caption("This is the form a team will fill in chapter 4, generated from the chart's own schema.")
    t.beat(4500, "the create form")
    t.gate(pg.get_by_role("button", name="Publish", exact=True).is_enabled(),
           "Publish is on — the chart is the one Preview rendered")

    # 5. "Publish it." — the agent asks; a person confirms, twice.
    pg.mouse.wheel(0, -3000)
    t.caption("Now: “Publish it.”")
    t.ask("Publish it.", delay=60)
    wrote = t.publish("blueprint", NAME, A.stop_before_publish, by_agentiko=True, blurb=BLURB, owner=OWNER)
    if not wrote:
        return
    t.beat(4000, "the rail answers")
    with open(os.path.join(t.out, "rail-published.txt"), "w") as f:
        f.write(t.rail_text())
    t.claim_exists(NAME)
    t.hub_row("/blueprint-builder", NAME, "Blueprint Builder")
    t.caption(f"Merged after review, its own CI releases the chart. {KIND} is in the Marketplace.")
    t.beat(4000, "closing card")
    t.caption("Next: one place to see every meetup site.")
    t.beat(3500, "closing card")
    t.mark("end")


rc.run(A.out, take, f"ch2-agentiko-{NAME}.mp4", segments=segments, cut_waits_default=True, persona="marta")
