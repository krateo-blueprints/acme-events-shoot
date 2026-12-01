"""Chapter 2 by hand (Marta): an event site, as one blueprint, published to the Marketplace.

Four resources, drawn once: the event's web app (a Deployment), a Service in front of it, an attendee
feedback Form (the kind chapter 1 made), and a small Google Cloud VM through Config Connector that syncs
registrations with the venue's check-in desks. Two edges — the Deployment waits for the Form and the VM —
compile to krateo:gate blocks, which derive two states: S1 creates the Form and the VM, S2 starts the app.

Selectors are rec_bp_v1.py's, proven on 2026-10-02 against the ComposerHost: data-row palette entries,
node-card-<kind> on the canvas, the Inspector's "Add dependency" / "Accept edge", S1/S2 state buttons,
Preview, then the destination form and the blast-radius confirm.

NOT YET VERIFIED, and marked at each use below:
  • the palette entry for the Form kind — chapter 1's controller has not finished releasing, so the kind
    does not exist on 057 yet and its palette row cannot be read. PALETTE_FORM is the best guess from the
    kind name; run with NO_VIDEO=1 once chapter 1 is done and correct it before filming.
  • the ComputeInstance palette entry (Config Connector is installed; 187 cnrm CRDs are served).
  • the six top-level parameters in values.schema.json — the storyboard's count, not yet rendered.
A gate failure on any of these is the recorder doing its job; fix the selector, do not film around it.

THE DESTINATION IS krateo-blueprints, as in chapter 1: the release's index-package job reads
krateo-blueprints/charts with an org secret, so a chart published elsewhere is released but never listed.
Here it is also the configured default (AUTOPILOT_BLUEPRINT_BUILDER_REPO), so nothing is retyped.

TWO SEGMENTS, like chapter 1. Beats 1-8 end on the hub's change-request row; the merge and the release it
queues are the storyboard's "(cut)"; segment 2 (--from-install) films the Marketplace tile through the
installed CompositionDefinition.

Usage: python3 rec_ch2.py OUT_DIR --name event-site
       (env NO_VIDEO=1, CAPTIONS=off, HEADED=1, OWNER, FRONTEND, NAMESPACE)
"""
import json
import os
import re
import sys
import time

import chart_contract as cc
import rec_common as rc
import rec_fixtures as fx

FROM_INSTALL = "--from-install" in sys.argv
if FROM_INSTALL:
    sys.argv.remove("--from-install")
A = rc.args("ch2-take")
NAME = A.name
OWNER = os.environ.get("OWNER", "krateo-blueprints")
FRONTEND = os.environ.get("FRONTEND", "1.8.0")
NAMESPACE = os.environ.get("NAMESPACE", "demo-system")
# THE APP LIVES IN THE BLUEPRINT'S OWN REPO, so the image is published from there and the chart points at
# it: a cloned blueprint carries the app source and the workflow that builds it, rather than referencing
# an image from somewhere the clone has no claim on. Per blueprint, not a scaffold default — so
# krateo-blueprints/event-site holds app/ and .github/workflows/build-app.yaml, with /app/ in .helmignore.
# values.yaml is Builder-generated from what this take types, so the take types the new path.
#
# THE TAG IS THE CHART'S OWN VERSION, not a separate 1.0.0. Two version strings for one artifact can
# drift, and the drift is invisible until a pod fails to pull — which is exactly what happened on track B
# (values.yaml said :1.0.0 while docker/metadata-action published app-1.0.0 from the git ref). One tag,
# one source of truth. build-app.yaml reads `version:` out of Chart.yaml and passes it to the canonical
# component-image-build.yaml (krateo-platformops/.github#29), so the image tag is DERIVED from the chart
# and nobody types a version in two places.
IMAGE = os.environ.get("IMAGE", "ghcr.io/krateo-blueprints/event-site-app:0.1.0")
# The feedback Form kind chapter 1 registers. Track A: acme-feedback -> kind Form.
PALETTE_FORM = os.environ.get("PALETTE_FORM", "Form")
# The group is the gate, not the kind: 057 also serves forms.widgets.templates.krateo.io, a Krateo widget
# that has nothing to do with feedback. Track A's controller registered forms.acmefeedback.example.io on
# 2026-10-06 (`kubectl get crd | grep acmefeedback`), so the group is read from the chart's own name here.
FORM_GROUP = os.environ.get("FORM_GROUP", "acmefeedback.example.io")
# The FormConfiguration the Form's configurationRef names. Chapter 1's beats 10-11 create it; until they
# do, no FormConfiguration exists on 057 at all (`kubectl get formconfigurations.acmefeedback.example.io
# -A` -> none, 2026-10-06), so the Form never goes Ready and the gated Deployment is never rendered.
# That is a FIXTURE blocker, not a chart one, and it is why this take's own proof stops at the published
# artifact rather than at a running pod.
# The FormConfiguration the portal's Configure credentials page actually creates: $rd.metadata.name,
# i.e. <RestDefinition>-form. NOT the CompositionDefinition's name, which is what this used to assume.
FORM_CONFIG = os.environ.get("FORM_CONFIG", "acme-feedback-form")
VM_GROUP = os.environ.get("VM_GROUP", "compute.cnrm.cloud.google.com")
PALETTE_VM = os.environ.get("PALETTE_VM", "ComputeInstance")
# The six parameters the storyboard says a team sets, as values.schema.json. `title` is what the form
# labels on (SchemaFields.tsx fieldHeader prefers title over the key), so these titles are exactly what
# chapter 4's field() and chapter 5's PROBE_LABEL look for. `resources` is an object with an EMPTY default:
# a populated object default breaks Krateo's CRD generation.
SCHEMA = json.dumps({
    "$schema": "http://json-schema.org/draft-07/schema#",
    "type": "object",
    "properties": {
        "image": {"type": "string", "title": "image", "default": IMAGE,
                  "description": "The container image the event site runs."},
        "replicas": {"type": "integer", "title": "replicas", "default": 1,
                     "description": "How many copies of the web app run."},
        "resources": {
            "type": "object", "title": "resources", "default": {},
            "description": "What the web app may use.",
            "properties": {
                "cpuRequest": {"type": "string", "title": "cpu request", "default": "100m"},
                "cpuLimit": {"type": "string", "title": "cpu limit", "default": "500m"},
                "memoryRequest": {"type": "string", "title": "memory request", "default": "128Mi"},
                "memoryLimit": {"type": "string", "title": "memory limit", "default": "256Mi"},
            },
        },
        "probePath": {"type": "string", "title": "health check path", "default": "/",
                      "description": "The path the liveness probe requests."},
        "surveyTitle": {"type": "string", "title": "survey title", "default": "Event feedback",
                        "description": "The title of the attendee feedback form."},
        "machineType": {"type": "string", "title": "machine type", "default": "e2-small",
                        "description": "The Google Cloud machine type for the check-in VM."},
    },
}, indent=2)
PARAM_LABELS = ["image", "replicas", "resources", "health check path", "survey title", "machine type"]


# --- THE TEMPLATES THE TAKE AUTHORS -------------------------------------------------------------------
# WHY THESE EXIST. The take used to make ONE edit to templates/deployment.yaml — swapping `image: ""` for a
# LITERAL image — and nothing else. Everything else stayed as the Composer wrote it when each resource was
# placed: `spec: {}` on the ComputeInstance, `configurationRef: {}` and `title: ""` on the Form,
# `selector: {}` on the Service, `{}` in values.yaml, and a Deployment with no resources block and no
# probes. The schema beat then declared six parameters that no template ever read.
#
# That shipped. event-site:0.1.0 renders BYTE-IDENTICALLY with all six values set and with none
# (measured 2026-10-06), so the caption "What a team sets: image, replicas, resources, health check path,
# survey title, machine type" was false downstream, and chapters 4 and 5 — which turn a cpu pair and a
# probe path into real failures — could not happen at all against it.
#
# The bodies below are meetup-site 0.1.0's, which consume all six, adapted to this chart's own names.
# They are authored ON CAMERA, in the same beat and with the same gesture the take already used.

DEPLOYMENT_BODY = """apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ printf "%s-deployment" $.Release.Name | trunc 63 | trimSuffix "-" }}
  namespace: {{ $.Release.Namespace }}
spec:
  replicas: {{ .Values.replicas }}
  selector:
    matchLabels:
      app.kubernetes.io/instance: {{ printf "%s-deployment" $.Release.Name | trunc 63 | trimSuffix "-" }}
  template:
    metadata:
      labels:
        app.kubernetes.io/instance: {{ printf "%s-deployment" $.Release.Name | trunc 63 | trimSuffix "-" }}
    spec:
      securityContext:
        runAsNonRoot: true
        runAsUser: 10001
        runAsGroup: 10001
        fsGroup: 10001
      containers:
        - name: main
          image: {{ .Values.image }}
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities:
              drop:
                - ALL
          ports:
            - name: http
              containerPort: 8080
          resources:
            requests:
              cpu: {{ .Values.resources.cpuRequest }}
              memory: {{ .Values.resources.memoryRequest }}
            limits:
              cpu: {{ .Values.resources.cpuLimit }}
              memory: {{ .Values.resources.memoryLimit }}
          livenessProbe:
            httpGet:
              path: {{ .Values.probePath }}
              port: http
          readinessProbe:
            httpGet:
              path: {{ .Values.probePath }}
              port: http
          volumeMounts:
            - name: tmp
              mountPath: /tmp
      volumes:
        - name: tmp
          emptyDir: {}
"""

# The Service was NOT in the brief's list and is fixed anyway, because `selector: {}` is not a harmless
# stub: an empty selector matches EVERY pod in the namespace, so the Service would front other teams'
# event sites. Leaving it would mean knowingly publishing a broken object in the same take that fixes
# the others. Flagged in the report rather than done silently.
SERVICE_BODY = """apiVersion: v1
kind: Service
metadata:
  name: {{ printf "%s-service" $.Release.Name | trunc 63 | trimSuffix "-" }}
  namespace: {{ $.Release.Namespace }}
spec:
  type: ClusterIP
  selector:
    app.kubernetes.io/instance: {{ printf "%s-deployment" $.Release.Name | trunc 63 | trimSuffix "-" }}
  ports:
    - name: http
      port: 80
      targetPort: http
"""

# BOOT_IMAGE. meetup-site 0.1.0 names `debian-cloud/debian-11`, and that family NO LONGER EXISTS: a
# ComputeInstance in kcc-smoketest failed on 057 at 2026-10-06T15:07:55Z with, verbatim from the
# cnrm computeinstance-controller,
#   "error applying desired state … summary: Error resolving image name 'debian-cloud/debian-11':
#    Could not find image or family debian-cloud/debian-11"
# Checked against GCP directly: `gcloud compute images list --project debian-cloud` serves debian-12,
# debian-12-arm64, debian-13 and debian-13-arm64 — debian-11 is retired, and
# `describe-from-family debian-11` is a hard 404. Copying meetup-site's line would have shipped a chart
# whose VM can never come up, and chapter 4's whole restore beat hangs on that VM existing.
BOOT_IMAGE = os.environ.get("BOOT_IMAGE", "debian-cloud/debian-12")

COMPUTEINSTANCE_BODY = """apiVersion: compute.cnrm.cloud.google.com/v1beta1
kind: ComputeInstance
metadata:
  name: {{{{ printf "%s-computeinstance" $.Release.Name | trunc 63 | trimSuffix "-" }}}}
  namespace: {{{{ $.Release.Namespace }}}}
spec:
  machineType: {{{{ .Values.machineType }}}}
  zone: us-central1-a
  bootDisk:
    initializeParams:
      sourceImageRef:
        external: {boot_image}
  networkInterface:
    - networkRef:
        external: default
"""

# configurationRef names the FormConfiguration the controller reads its credentials from. BOTH the name
# and the namespace are written, and neither is what the Composer hands you.
#
# WHY. configurationRef with no `namespace` resolves in the REFERRING object's namespace — here the
# composition's, demo-system. But the portal's Configure credentials page can only ever write a
# Configuration into the RestDefinition's OWN namespace, krateo-system, and it seeds the name from
# $rd.metadata.name, giving `acme-feedback-form`. So `{name: acme-feedback}` with no namespace names an
# object that CANNOT BE CREATED by the page that creates these — demo-system/acme-feedback is not a thing
# anyone can make. Verified on the demo cluster, 2026-10-06: the only FormConfiguration in this group is
# krateo-system/acme-feedback-form, and demo-system holds none.
#
# The Composer emits configurationRef WITHOUT a namespace, so a take that authors what the Composer gives
# you authors a dangling reference. That is why the gate for this lives on the PUBLISHED chart
# (rec_fixtures.check_configuration_refs, in the post-publish block) and not on what was typed.
FORM_CONFIG_NS = os.environ.get("FORM_CONFIG_NS", "krateo-system")
FORM_BODY = """apiVersion: {group}/v1alpha1
kind: Form
metadata:
  name: {{{{ printf "%s-form" $.Release.Name | trunc 63 | trimSuffix "-" }}}}
  namespace: {{{{ $.Release.Namespace }}}}
spec:
  title: {{{{ .Values.surveyTitle }}}}
  configurationRef:
    name: {config}
    namespace: {config_ns}
"""

# values.yaml is `{}` today, under the Composer's own comment saying every placed field gets its default
# here. Without it `.Values.resources.cpuRequest` is nil in any render that does not come from a CR, and
# `helm template` emits `cpu:` with no value.
VALUES_YAML = """image: "{image}"
replicas: 1
resources:
  cpuRequest: "100m"
  cpuLimit: "500m"
  memoryRequest: "128Mi"
  memoryLimit: "256Mi"
probePath: "/"
surveyTitle: "Event feedback"
machineType: "e2-small"
"""

BLURB = "The Helm chart tree (Chart.yaml, values.schema.json, templates/)"

if FROM_INSTALL:
    rc.preflight_build(expect_frontend=FRONTEND, persona="marta")
else:
    rc.preflight(NAME, expect_frontend=FRONTEND, persona="marta")


# pick() and confirm() are rec_ch1.py's, COPIED rather than imported — the same call rec_ch4.py makes,
# and for the same reason: rec_ch1.py has no `if __name__ == "__main__"` guard, its last statement is
# `rc.run(...)`, so `from rec_ch1 import ...` would run CHAPTER ONE — parsing this script's argv, and
# launching a second Chromium on the single-writer pw-profile-pb while this take holds it.
def pick(pg, item, value):
    """Choose a value in a form item that may be a Select or a plain input.

    The option is committed with the KEYBOARD. antd's dropdown is virtualised, so clicking an option by
    locator is unreliable in two different ways, both seen on 057 (2026-10-06): the click can land on a
    neighbour because the list re-renders under the pointer (the Blueprint Composer's dependency picker
    took "Form" as "service"), or it can simply time out against an option that is in the DOM. Typing
    filters a searchable Select and ArrowDown walks the list's own active item, so what is committed is
    what the product itself reports as selected."""
    sel = item.locator(".ant-select").first
    if not sel.count():
        item.locator("input").first.fill(value)
        return
    sel.click()
    pg.wait_for_timeout(900)
    try:
        pg.keyboard.type(value, delay=35)
        pg.wait_for_timeout(600)
    except Exception:
        pass
    want = re.compile(rf"^{re.escape(value)}$", re.I)
    # A node carrying `suggestions` renders an antd AutoComplete, which still matches .ant-select but has
    # NO active-option to walk — the ArrowDown loop below would exhaust and raise on a control that is
    # really just a text input. Type into it and leave it.
    if sel.get_attribute("class") and "ant-select-auto-complete" in (sel.get_attribute("class") or ""):
        box = item.locator("input").first
        box.fill("")
        box.press_sequentially(value, delay=35)
        pg.wait_for_timeout(400)
        return
    active = pg.locator(".ant-select-item-option-active").first
    for _ in range(25):
        if active.count() and want.match(active.inner_text().strip()):
            break
        pg.keyboard.press("ArrowDown")
        pg.wait_for_timeout(120)
    on = active.inner_text().strip() if active.count() else ""
    if not want.match(on):
        offered = pg.locator(".ant-select-item-option").evaluate_all(
            "els => els.map(e => (e.innerText || '').trim())")
        raise SystemExit(f"PICK FAILED: wanted {value!r}, the list is on {on!r}; it offers {offered[:12]}")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(500)


def confirm(t, label):
    """The blast-radius confirm every write goes through: it names the resource, cluster, namespace and
    shows the YAML before anything is written."""
    dlg = t.pg.get_by_role("dialog").last
    t.gate(t.wait_for(lambda: dlg.count() >= 1 and dlg.is_visible(), 60), f"the confirm opened ({label})")
    t.caption("The blast radius: what is written, where, before it is written.")
    t.beat(3500, "blast radius")
    print("  CONFIRM:", dlg.inner_text()[:300].replace("\n", " | "))
    btn = dlg.get_by_role("button", name=re.compile(rf"^{label}")).first
    if not btn.count():
        # The confirm's verb belongs to the product, not to this recorder — Register, Create and Publish
        # each word it differently, and Take.decline_final_confirm already recognises the whole family
        # (^Confirm (N writes|create|write)$). Fall back to that rather than guess a second string.
        btn = dlg.get_by_role("button", name=re.compile(r"^Confirm(\s|$)")).first
        t.gate(btn.count() >= 1, f"the confirm has a Confirm button (expected {label!r})")
        print(f"  CONFIRM BUTTON: {btn.inner_text().strip()!r}, not {label!r}")
    t.glide(btn)
    t.beat(1500, "confirmed")


def tap(t, loc, label=""):
    """Click something the composer re-renders under the pointer.

    Take.glide() scrolls the element into view, walks the mouse to it and clicks — which is right for a
    page that holds still, and wrong here. In the Blueprint Composer the Inspector and the dependency
    dropdown re-render as soon as a selection changes, so the element the click was aimed at is replaced
    mid-action and Playwright retries for its full 30 s. Seen twice on 057 (2026-10-06): the dependency
    option, and "Accept edge" on the second edge — both of which a gate had just found a second earlier.
    So: move the pointer for the camera, then click with a short timeout, then force, then the keyboard."""
    try:
        box = loc.bounding_box()
        if box:
            t.pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, steps=20)
            t.pg.wait_for_timeout(200)
    except Exception:
        pass
    # NEVER force a disabled control. force=True skips the actionability checks, so it will happily
    # "click" a greyed-out button and report success — which is how this recorder came to believe it had
    # accepted an edge the composer had deliberately withheld (057, 2026-10-06).
    try:
        if not loc.is_enabled(timeout=2000):
            print(f"  {label or 'control'} is present but DISABLED — not clicking it", flush=True)
            return False
    except Exception:
        pass
    for attempt in (dict(timeout=4000), dict(timeout=4000, force=True)):
        try:
            loc.click(**attempt)
            t.pg.wait_for_timeout(400)
            return True
        except Exception:
            continue
    try:
        t.pg.keyboard.press("Enter")
        t.pg.wait_for_timeout(400)
        return True
    except Exception:
        print(f"  could not click {label or loc}", flush=True)
        return False


def place(t, label, row=None, find=None):
    """One palette entry onto the canvas, addressed the way rec_bp_v1.py proved on 2026-10-02.

    `row` is the entry's own data-row value — `custom:<group>/<Kind>` for a custom resource, and a
    substring for a native one. `find` is typed into the filter first, for the entries the palette does
    not show until it is narrowed.

    THE TWO THINGS THIS GETS RIGHT, both learned by failing on 057 (2026-10-06):
      · the palette is a REGION named "Add" and its filter is labelled "Filter by kind or group" — not
        "Filter the palette". With the wrong label the box was never found by label, the placeholder
        fallback matched, and the first characters of the term were lost to the re-render ("Deployment"
        reached the box as "loyment"), so the filter narrowed to the wrong group.
      · an entry is matched on its data-row ATTRIBUTE, not on its text. `[data-row]` + has_text found
        nothing even with Deployment plainly on screen. It also disambiguates: this cluster serves 315
        kinds in 88 groups, so "Deployment" alone is apps/v1 AND github.krateo.io, and "Form" alone is
        this chapter's feedback kind AND the Krateo widget forms.widgets.templates.krateo.io."""
    pg = t.pg
    pal = pg.get_by_role("region", name="Add")
    if find:
        flt = pal.get_by_label("Filter by kind or group")
        t.gate(t.wait_for(lambda: flt.count() >= 1, 20), "the palette has its filter")
        flt.fill("")
        t.type_slow(flt, find, delay=45)
        t.beat(900, f"palette filtered to {find}")
    want = row or label
    ent = pal.locator(f"[data-row*={want!r}]").first
    if not t.wait_for(lambda: ent.count() >= 1, 20):
        # Say what the palette DOES offer. A bare "not found" sent this recorder round twice on 057;
        # the entries were on screen the whole time under data-row values nobody had read.
        have = t.pg.eval_on_selector_all("[data-row]", "els => els.map(e => e.getAttribute('data-row'))")
        near = [v for v in have if label.lower() in (v or "").lower()]
        print(f"  PALETTE has {len(have)} entries; {len(near)} mention {label!r}:", flush=True)
        for v in (near or have)[:12]:
            print("     ", v, flush=True)
    t.gate(ent.count() >= 1, f"the palette offers {label} ({want})")
    t.glide(ent)
    t.beat(2200, f"{label} placed")
    if find:
        pal.get_by_label("Filter by kind or group").fill("")


def edge(t, frm, to, why, ready=".status.conditions"):
    """Draw frm -> to and accept the gate the composer generates."""
    pg = t.pg
    card = pg.locator(f"[data-testid^=node-card-]").filter(has_text=re.compile(frm, re.I)).first
    t.glide(card)
    insp = pg.get_by_role("region", name="Inspector")
    # "Add dependency" is an antd SELECT, not a button — rec_bp_v1.py:51 reaches it through its
    # ant-select ancestor, and asking for a button here sat for the full 30 s on 057 (2026-10-06)
    # while the control was on screen the whole time.
    sel = insp.get_by_label("Add dependency").locator(
        "xpath=ancestor::*[contains(@class,'ant-select')][1]")
    t.gate(t.wait_for(lambda: sel.count() >= 1, 20), f"the Inspector offers Add dependency (on {frm})")
    t.glide(sel)
    t.beat(1200, "dependency picker")
    # WALK THE LIST WITH THE KEYBOARD. Two pointer-based approaches failed silently here, and silence is
    # the problem: get_by_role("option", name=…) resolves a node, but this antd list is virtualised and
    # re-renders before the click lands, so the click takes whatever now sits in that position — asking
    # for "Form" recorded `ref: service`, the first option, with every step reporting success. Typing
    # does not narrow it either (the Select has no search: the list stayed ['service', 'form']). Arrow
    # keys move the list's OWN active item, so what is committed is what the product says is selected.
    # Scope to the dropdown's OWN active item. `[aria-selected=true]` is not specific enough — it matched
    # the "Chart files" tab and walked fourteen ArrowDowns against it.
    active = pg.locator(".ant-select-item-option-active").first
    seen = []
    for _ in range(14):
        if not active.count():
            pg.keyboard.press("ArrowDown")
            pg.wait_for_timeout(180)
            continue
        txt = active.inner_text().strip()
        seen.append(txt)
        if txt.lower() == to.lower():
            break
        pg.keyboard.press("ArrowDown")
        pg.wait_for_timeout(180)
    on = (active.inner_text().strip() if active.count() else "")
    if on.lower() != to.lower():
        offered = pg.get_by_role("option").evaluate_all(
            "els => els.map(e => (e.innerText || '').trim())")
        print(f"  PICKER never landed on {to!r}; walked {seen}, list shows {offered}", flush=True)
    t.gate(on.lower() == to.lower(), f"the dependency picker is on {to} (it is on {on!r})")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(600)

    # A dependency on a CUSTOM resource has no default readiness, and the composer says so rather than
    # guessing: "Pick what 'ready' means for <node> — a custom resource has no default. These are the
    # fields the CRD declares under status; nothing is guessed." Accept edge stays DISABLED until it is
    # answered. Both of this chapter's edges point at custom resources, so both ask.
    acc = insp.get_by_role("button", name="Accept edge")
    if t.wait_for(lambda: acc.count() >= 1, 8):
        if not acc.is_enabled():
            choice = insp.get_by_text(re.compile(re.escape(ready), re.I)).first
            if not t.wait_for(lambda: choice.count() >= 1, 10):
                offered = insp.locator("[role=radio], .ant-radio-wrapper, label").evaluate_all(
                    "els => els.map(e => (e.innerText || '').trim()).filter(Boolean)")
                print(f"  readiness for {to}: {ready!r} not offered; choices are {offered[:8]}", flush=True)
            t.gate(choice.count() >= 1, f"the composer offers a readiness field for {to} ({ready})")
            t.caption(f"A custom resource has no default readiness, so {frm} is told what to wait for.")
            tap(t, choice, f"ready: {ready}")
            t.beat(1800, f"readiness for {to}")
        t.gate(t.wait_for(lambda: acc.is_enabled(), 10), f"Accept edge is enabled for {frm} -> {to}")
        tap(t, acc, "Accept edge")
    else:
        btns = insp.locator("button").evaluate_all(
            "els => els.map(e => (e.innerText || '').trim()).filter(Boolean)")
        print(f"  no 'Accept edge' for {frm} -> {to}; Inspector offers {btns[:12]}", flush=True)
    # ASSERT THE EDGE THIS JUST DREW. Picking an option and pressing Accept is not evidence that the
    # dependency the chapter claims now exists: on 057 (2026-10-06) two edges were "drawn" and
    # architecture.yaml came out with `dependsOn: service, form` — neither of them the pair the
    # storyboard describes — while every step above reported success. The composer writes the truth into
    # architecture.yaml, so read it there.
    def depends_on_to():
        try:
            body = pg.locator("body").inner_text()
        except Exception:
            return False
        return re.search(rf"ref:\s*{re.escape(to.lower())}\b", body, re.I) is not None
    if not t.wait_for(depends_on_to, 15):
        try:
            body = pg.locator("body").inner_text()
        except Exception:
            body = ""
        refs = re.findall(r"ref:\s*(\S+)", body)
        print(f"  EDGE NOT RECORDED: wanted ref {to.lower()!r}, architecture names {refs[:8]}", flush=True)
    t.gate(depends_on_to(), f"architecture.yaml records {frm} dependsOn {to}")
    t.beat(2600, f"edge {frm} -> {to}")
    t.caption(why)


def splice_gate(current, body):
    """Put `body` inside the file's existing krateo:gate, keeping the gate exactly as the Composer wrote it.

    The gate block is COMPILED FROM THE EDGES this take drew — it names the Form and the ComputeInstance
    and is the chapter's own claim — so it is never retyped, only preserved. Everything from the top of
    the file through `{{- if $gate }}` is kept, the body replaces what follows, and the file is closed with
    the matching `{{- end }}`. A file with no gate (the Composer only writes one for a gated resource) is
    replaced outright."""
    marker = "{{- if $gate }}"
    if marker not in current:
        return body
    head = current[:current.index(marker) + len(marker)]
    return head + "\n" + body + "{{- end }}\n{{- /* krateo:gate end */}}\n"


def author_file(t, path, body, node=None, splice=False):
    """Write a file in the composer's own file panel, on camera, and commit it.

    The gestures are the ones the take already used for deployment.yaml, with the three things that were
    learned the hard way kept intact:
      · the panel follows the SELECTED node, so a node-backed template needs its node selected first,
        or the panel is still showing whatever was placed last;
      · EVERY file panel has its own Edit — there are seven on this page — so `.first` opens Chart.yaml;
        take the Edit that belongs to THIS file's label;
      · the panel commits with "Apply edits", NOT on blur and not with Save/Done/Apply, and the lint only
        re-runs on the committed file.
    Each step is gated: a file this take cannot write is a file the chart ships without."""
    pg = t.pg
    if node:
        t.glide(pg.locator("[data-testid^=node-card-]").filter(has_text=re.compile(node, re.I)).first)
        pg.wait_for_timeout(600)
    t.gate(t.wait_for(lambda: pg.get_by_text(path, exact=True).count() >= 1, 20),
           f"the file panel shows {path}")
    lbl = pg.get_by_text(path, exact=True).first
    ed = lbl.locator("xpath=ancestor::*[.//button[normalize-space()='Edit']][1]"
                     "//button[normalize-space()='Edit']").first
    if ed.count():
        t.glide(ed)
        t.beat(900, f"editing {path}")
    box = lbl.locator("xpath=ancestor::*[.//textarea][1]").locator("textarea").first
    t.gate(t.wait_for(lambda: box.count() >= 1, 20), f"{path} is editable")
    text = splice_gate(box.input_value() or "", body) if splice else body
    box.fill(text)
    t.beat(1200, f"{path} written")
    panel = lbl.locator("xpath=ancestor::*[.//textarea][1]")
    apply_btn = panel.get_by_role("button", name=re.compile(r"^Apply", re.I)).first
    t.gate(t.wait_for(lambda: apply_btn.count() >= 1, 15), f"{path}'s editor offers Apply edits")
    tap(t, apply_btn, "Apply edits")
    t.beat(900, f"{path} applied")
    # READ IT BACK. fill() on a control that is not a plain textarea commits nothing, and an uncommitted
    # edit looks identical on camera to a committed one — which is how a chart shipped with none of this.
    t.gate(t.wait_for(lambda: body.splitlines()[-2].strip() in pg.locator("body").inner_text(), 10),
           f"{path} holds what was written (its last line is on screen)")


def take(t):
    if FROM_INSTALL:
        return take_from_install(t)
    pg = t.pg
    print(f"name: {NAME}  owner: {OWNER}  namespace: {NAMESPACE}")
    pg.goto(f"{rc.URL}/blueprint-builder", wait_until="domcontentloaded")
    t.beat(6000, "Blueprint Builder hub")
    rc.signed_in(t, "/blueprint-builder", persona="marta")
    t.mark("open")
    t.caption("An event site is always the same four things. Marta writes them down once.")
    t.beat(3500, "opening card")

    # 1. Start the chart — the Kind derives from the name.
    t.glide(pg.get_by_text("Compose a blueprint", exact=True).first)
    pg.wait_for_url(re.compile(r"/blueprint-builder/compose"), timeout=20000)
    t.beat(2500, "composer, nothing held")
    t.glide(pg.get_by_role("button", name=re.compile("Start a chart")))
    dlg = pg.get_by_role("dialog").last
    dlg.wait_for()
    t.type_slow(dlg.get_by_label(re.compile("name", re.I)).first, NAME, delay=60)
    kind = "".join(p.capitalize() for p in NAME.split("-"))
    t.gate(dlg.get_by_text(kind, exact=False).count() > 0, f"the Kind {kind} is derived from the name")
    t.caption(f"Start a chart: {NAME}. Its Kind, {kind}, is derived from the name.")
    t.beat(3000, "kind derived")
    t.glide(dlg.get_by_role("button", name=re.compile(r"^Start")))
    t.gate(t.wait_for(lambda: pg.get_by_role("button", name="Close draft").count() == 1, 20), "the chart draft is held")

    # 2. Four resources: the app, its Service, its feedback Form, the check-in VM.
    t.caption("Four resources: the web app, its Service, its feedback Form, and the check-in VM on Google Cloud.")
    place(t, "Deployment", row="native:apps/v1/Deployment")
    place(t, "Service", row="native:v1/Service")
    place(t, PALETTE_FORM, row=f"custom:{FORM_GROUP}/{PALETTE_FORM}", find=FORM_GROUP.split(".")[0])
    place(t, PALETTE_VM, row=f"custom:{VM_GROUP}/{PALETTE_VM}", find="compute")
    nodes = pg.locator("[data-testid^=node-card-]")
    t.gate(nodes.count() == 4, f"four resources on the canvas ({nodes.count()})")
    t.beat(3000, "the graph")

    # 2b. The lint refuses an empty image, and says so on camera. It is NOT fixed here any more.
    #
    # This step used to swap `image: ""` for a LITERAL image, and that single edit was the only time the
    # take ever touched a template — which is exactly how event-site:0.1.0 shipped with a hardcoded image
    # and no resources block, no probes, and six schema parameters no template reads. It was also
    # CONDITIONAL on the lint banner appearing, so the one template edit in the whole take could be
    # skipped entirely.
    #
    # The templates are now authored in step 4b, after the schema beat that declares the values they
    # read, unconditionally, and with `{{ .Values.image }}` rather than a literal — which is what the
    # banner suggests on camera anyway. Here the take only shows the refusal, which is a true beat.
    if pg.get_by_text("a container image is empty").count():
        t.caption("The lint refuses an empty container image before anything reaches the cluster.")
        t.beat(3000, "the lint refuses an empty image")

    # 3. The edges, and the gates they compile to.
    edge(t, "Deployment", PALETTE_FORM, "The site opens only once its feedback form exists…")
    edge(t, "Deployment", PALETTE_VM, "…and once the check-in VM is running.")
    def sources():
        """Every file body on screen — textareas while editing, the read-only viewer otherwise.

        Not just <pre>: the viewer is a line-numbered component, so the surest reading is the page's own
        text plus the value of any open editor. This gate exists because the edges are the chapter's
        claim — "two edges compile to krateo:gate blocks, which derive two states" — and a take that
        drew them without compiling them would say something untrue on camera."""
        vals = pg.locator("textarea").evaluate_all("els => els.map(e => e.value || '')")
        try:
            body = pg.locator("body").inner_text()
        except Exception:
            body = ""
        return "\n".join(vals) + "\n" + body
    if not t.wait_for(lambda: "krateo:gate" in sources(), 25):
        src = sources()
        print(f"  NO krateo:gate IN {len(src)} chars on screen. files named here:", flush=True)
        for ln in sorted({l.strip() for l in src.splitlines()
                          if "templates/" in l or l.strip().endswith(".yaml")})[:12]:
            print("     ", ln[:100], flush=True)
    t.gate("krateo:gate" in sources(), "the edges compiled krateo:gate blocks")
    t.beat(2500, "the gates")

    # 4. What a team may set — AUTHORED, not asserted.
    #
    # This beat used to be a caption and a 4.5 s hold with no action and no gate, so the take narrated
    # "what a team sets: image, replicas, …" over a chart whose values.schema.json was literally
    # {"properties": {}}. It shipped that way once (chapter 2 by hand, 2026-10-06). The composer says so
    # on screen the whole time — the Inspector reads "The form is empty because values.schema.json has no
    # properties yet." — and three chapters depend on these parameters existing: the create form chapter 4
    # fills, and the health-check path chapter 5 corrects.
    #
    # The schema is written through the product's own form editor (FormEditorDrawer.tsx): Open form
    # editor → the values.schema.json pane → Edit swaps in a TextArea → Apply writes it and the lint and
    # the Create form preview both read it again.
    #
    # Labels, not keys: fieldHeader() prefers a property's `title` over its key, so `title` is what
    # chapter 4's field("cpu request") and chapter 5's PROBE_LABEL match on.
    # Object defaults stay EMPTY — a populated object default breaks Krateo's CRD generation and wedges
    # the CompositionDefinition at Ready=False, which the editor's own lint refuses.
    # The Inspector is an aria-LABEL, not a role=region (BlueprintComposer.form.test.tsx uses
    # getByLabelText('Inspector')), and by this point a node is selected so it shows that node rather
    # than the chart's form. Clear the selection, then take the button wherever it is.
    # After an edge is accepted the right-hand column shows "What just happened" — a diff panel that
    # REPLACES the Inspector until its Done is pressed. So neither the Inspector nor its "Open form
    # editor" is reachable at this point (057, 2026-10-06: get_by_label("Inspector") matched nothing).
    done = pg.get_by_role("button", name=re.compile(r"^Done$")).first
    if done.count():
        t.glide(done)
        pg.wait_for_timeout(1000)
    clear = pg.get_by_role("button", name=re.compile(r"^Clear$")).first
    if clear.count():
        t.glide(clear)
        pg.wait_for_timeout(800)
    opener = (pg.get_by_label("Inspector").get_by_role("button", name="Open form editor")
              .or_(pg.get_by_role("button", name="Open form editor"))).first
    if not t.wait_for(lambda: opener.count() >= 1, 30):
        insp = pg.get_by_label("Inspector")
        print("  Inspector says:", (insp.inner_text()[:220].replace("\n", " | ") if insp.count() else "(no Inspector)"),
              flush=True)
    t.gate(opener.count() >= 1, "the Inspector offers Open form editor")
    t.glide(opener)
    ed = pg.get_by_role("dialog").filter(has=pg.get_by_role("region", name="values.schema.json")).last
    t.gate(t.wait_for(lambda: ed.count() >= 1 and ed.is_visible(), 30), "the form editor opened")
    t.caption("The create form is the chart's contract. Marta writes what a team may set.")
    t.beat(2500, "the form editor")
    pane = ed.get_by_role("region", name="values.schema.json")
    t.glide(pane.get_by_role("button", name=re.compile(r"^Edit")).first)
    box = ed.get_by_label("Edit values.schema.json")
    t.gate(t.wait_for(lambda: box.count() >= 1, 20), "the schema is editable")
    box.fill(SCHEMA)
    t.beat(1500, "the schema, written")
    apply_btn = pane.get_by_role("button", name=re.compile(r"^Apply$")).first
    t.gate(t.wait_for(lambda: apply_btn.count() >= 1 and apply_btn.is_enabled(), 20),
           "Apply is live — the schema differs from what was held")
    t.glide(apply_btn)
    t.beat(1800, "applied")

    # The lint must be clean, or the draft cannot be published at all.
    t.gate(not ed.get_by_text(re.compile(r"publish blocked")).count(),
           "the schema has no problems — publish is not blocked")
    # And the preview must actually render them: this is the gate the old caption never had.
    preview = ed.get_by_role("region", name="Create form preview")
    missing = [lbl for lbl in PARAM_LABELS if not preview.get_by_text(lbl, exact=False).count()]
    if missing:
        shown = preview.inner_text()[:400].replace("\n", " | ")
        print(f"  the create form preview is missing {missing}; it shows: {shown}", flush=True)
    t.gate(not missing, f"the create form renders what a team sets ({PARAM_LABELS}) — missing {missing}")
    t.caption("What a team sets: image, replicas, resources, health check path, survey title, machine type.")
    t.beat(4000, "the parameters, rendered")
    closer = ed.get_by_role("button", name=re.compile(r"^(Close|Done)$")).first
    if closer.count():
        t.glide(closer)
    else:
        pg.keyboard.press("Escape")
    t.gate(t.wait_for(lambda: not ed.count() or not ed.is_visible(), 20), "the form editor closed")

    # 4b. THE TEMPLATES THAT READ THOSE VALUES. The beat the take never had.
    #
    # The schema is not the contract — the templates are. Step 4 above declares six parameters and gates
    # that the create form renders all six; all of that passed against a chart whose templates referenced
    # only `.Values.AsMap` and `.Values.global`. A person could fill every field and change nothing.
    #
    # Authored here, AFTER the schema, so every `.Values.x` written below names a value that already
    # exists — and unconditionally, so this cannot be skipped the way the old image fix could. The
    # krateo:gate blocks the edges compiled are spliced around, never retyped.
    t.caption("Now the templates that read them: the image, the sizes and the health check path.")
    author_file(t, "templates/deployment.yaml", DEPLOYMENT_BODY, node="deployment", splice=True)
    author_file(t, "templates/service.yaml", SERVICE_BODY, node="service", splice=True)
    author_file(t, "templates/computeinstance.yaml",
                COMPUTEINSTANCE_BODY.format(boot_image=BOOT_IMAGE), node=PALETTE_VM, splice=True)
    author_file(t, "templates/form.yaml",
                FORM_BODY.format(group=FORM_GROUP, config=FORM_CONFIG, config_ns=FORM_CONFIG_NS),
                node=PALETTE_FORM, splice=True)
    author_file(t, "values.yaml", VALUES_YAML.format(image=IMAGE))
    t.caption("Every value a team sets is read by the chart it ships.")
    t.beat(3500, "the templates, authored")

    # 5. The states the gates derive.
    states = pg.get_by_role("button", name=re.compile(r"^S\d"))
    t.gate(states.count() >= 2, f"two derived states ({states.count()})")
    t.caption("S1 creates the Form and the VM. S2 starts the web app.")
    t.glide(states.nth(0)); t.beat(2500, "S1")
    t.glide(states.nth(1)); t.beat(2500, "S2")

    # 6. The create form a team will fill — chapter 4's form.
    t.caption("This is the form Luca will fill in chapter 4.")
    t.beat(3500, "create-form preview")

    # 7. Preview.
    #
    # THE PREVIEW IS NOT PROOF, and the caption must not say it is. The composer renders a draft in the
    # quarantined preview sandbox with render-service's lookupStubs standing in for anything a
    # krateo:gate waits on — which is the feature that lets a draft be previewed before its dependencies
    # exist. The product says so on camera: "Gates opened for this preview: the render stood in for Form
    # render-form, ComputeInstance render-computeinstance… Stand-ins only — nothing was read from or
    # applied to the cluster." A green preview therefore proves the chart RENDERS, not that it works.
    # The proof is in step 8's gate, against the published artifact.
    t.caption("Preview: the chart rendered, every object listed, the VM among them.")
    t.glide(pg.get_by_role("button", name="Preview", exact=True))
    t.gate(t.wait_for(lambda: not pg.get_by_role("button", name="Previewing…").count(), 180, 2000),
           "the preview rendered")
    # The render is what re-runs the lint, so this is the first honest moment to say the image is fixed —
    # and it is the gate that matters: a draft the lint still refuses cannot be published at all.
    t.gate(not pg.get_by_text("a container image is empty").count(),
           "the image lint is satisfied — the draft can be published")
    # Say what the banner says, if it is there: the stand-ins are the reason the next caption is careful.
    banner = pg.get_by_text(re.compile(r"Gates opened for this preview")).first
    if banner.count():
        print("  PREVIEW BANNER:", banner.inner_text().replace("\n", " | ")[:220], flush=True)
        t.caption("The preview opens the gates with stand-ins — it renders the chart, it does not run it.")
        t.beat(3500, "stand-ins named")
    t.beat(4000, "rendered")

    # 8. Publish.
    wrote = t.publish("blueprint", NAME, A.stop_before_publish, by_agentiko=False, blurb=BLURB, owner=OWNER)
    if not wrote:
        return
    t.published_alert()
    t.claim_exists(NAME)
    t.hub_row("/blueprint-builder", NAME, "Blueprint Builder")
    t.caption("Merged after review, its own CI releases the chart and puts it in the Marketplace.")
    t.beat(4500, "closing card")
    t.mark("end")


def take_from_install(t):
    """Segment 2: the released blueprint in the Marketplace, installed into demo-system."""
    pg = t.pg
    pg.goto(f"{rc.URL}/marketplace", wait_until="domcontentloaded")
    t.beat(5000, "marketplace")
    rc.signed_in(t, "/marketplace", persona="marta")
    t.mark("open")
    search = pg.get_by_placeholder("Search the catalog by name or description…")
    t.type_slow(search, NAME, delay=55)
    if (search.input_value() or "").strip() != NAME:
        search.fill(NAME)
        pg.wait_for_timeout(400)
    # The catalogue filters on ENTER, not on keystroke — without it all 24 cards of page one stay up, and
    # a chart that does not sort onto page one is never found (057, 2026-10-06; see rec_ch1.search_for).
    search.press("Enter")
    pg.wait_for_timeout(1200)
    tile = pg.locator(".ant-card").filter(has_text=NAME).first
    t.gate(t.wait_for(lambda: tile.count() == 1, 900, 10000), f"the Marketplace lists {NAME}")
    t.caption(f"{NAME} is in the Marketplace. Install registers it as a kind anyone can order.")
    t.beat(3500, "the tile")
    t.glide(tile.get_by_role("button", name="Install"))
    t.gate(t.wait_for(lambda: pg.get_by_role("heading", name=re.compile(rf"^(Register|Install) {re.escape(NAME)}$")).count() == 1, 60),
           "the install form opened")
    item = lambda rx: pg.locator(".ant-form-item").filter(
        has=pg.locator(".ant-form-item-label", has_text=re.compile(rx))).first
    pick(pg, item(r"^Namespace"), NAMESPACE)
    t.caption(f"Installed into {NAMESPACE}, where the event teams order from.")
    t.beat(2500, "namespace")
    t.glide(pg.get_by_role("button", name=re.compile(r"^(Register|Install)")))
    confirm(t, "Confirm create")
    t.gate(t.wait_for(lambda: f"compositiondefinition.core.krateo.io/{NAME}" in
                      rc.kget("-n", NAMESPACE, "get", "compositiondefinitions", "-o", "name").split(), 300, 5000),
           f"the CompositionDefinition {NAME} exists in {NAMESPACE}")

    # THE GATE THIS CHAPTER NEVER HAD, against the PUBLISHED ARTIFACT — not the preview, whose stand-ins
    # open the gates by design, and not the schema, which was always right. The chart is pulled from the
    # registry it was released to and rendered twice, with this chapter's own six values and without
    # them; the two must differ. An absent Deployment fails this rather than passing it quietly, because
    # chart_contract checks that every gated template came back in the ungated render before comparing.
    spec = json.loads(rc.kget("-n", NAMESPACE, "get", "compositiondefinition", NAME,
                              "-o", "json")).get("spec") or {}
    ch = (spec.get("chart") or {})
    cc.assert_consumes(
        ch.get("url", ""), ch.get("version", ""),
        ["image", "replicas", "resources.cpuRequest", "resources.cpuLimit",
         "resources.memoryRequest", "resources.memoryLimit", "probePath", "surveyTitle", "machineType"],
        values={"image": IMAGE, "replicas": 3, "probePath": "/healthz",
                "surveyTitle": "Proof", "machineType": "n2-standard-8",
                "resources": {"cpuRequest": "500m", "cpuLimit": "200m",
                              "memoryRequest": "999Mi", "memoryLimit": "111Mi"}},
        what="chapter 2's own caption (image, replicas, resources, health check path, survey title, "
             "machine type)")
    # And that the VM it declares can actually be built. Nothing else in the pipeline checks a GCP image
    # FAMILY — rec_fixtures.check_images resolves CONTAINER images against their registry, a different
    # namespace of names resolved by a different API — which is how `debian-cloud/debian-11` reached both
    # tracks' charts and was found only by a hand-run smoke test failing on 057.
    chart_dir = cc.pull(ch.get("url", ""), ch.get("version", ""))
    cc.assert_boot_images_resolve(chart_dir)
    # EVERY configurationRef IN THE RELEASED CHART MUST RESOLVE. Nothing checked this, and it let a
    # dangling reference through twice: the Composer emits configurationRef without a namespace, so the
    # take authored what it was given and published a Form pointing at demo-system/acme-feedback — an
    # object the portal's own credentials page cannot create, since it writes only into the
    # RestDefinition's namespace. check_configuration_refs resolves each ref in the namespace it will
    # REALLY resolve in, which is the whole point: a ref that is merely spelled right still dangles.
    fx.check_configuration_refs(chart_dir, NAMESPACE)
    t.caption("Every parameter the form offers is read by the published chart.")
    t.beat(3500, "the contract, proven")
    t.caption("EventSite is a kind anyone at Acme can order.")
    t.beat(4500, "closing card")
    t.mark("end")


# The mp4 carries its SEGMENT. Without the suffix both segments write ch2-by-hand-<name>.mp4, so running
# segment 2 into the same directory silently overwrites segment 1's take — a filmed take lost to a
# filename. rec_ch4 has -restore and rec_ch5 has -a/-b for exactly this reason; chapter 2 did not.
rc.run(A.out, take, f"ch2-by-hand-{NAME}{'-install' if FROM_INSTALL else ''}.mp4", persona="marta")
