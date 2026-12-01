"""Chapter 4 with Agentiko (track B): a value Kubernetes refuses, diagnosed and fixed through the portal.

Luca orders cloud-meetup-turin from the meetup-site blueprint with the sizes off an old ticket — CPU
request 500m against a CPU limit of 200m — and the apiserver refuses the Deployment outright. The
by-hand take (rec_ch4.py) has Luca read the Conditions card and retype the value in the Edit drawer.
Here he presses the composition's own **Diagnose** button instead, and Agentiko reads the conditions,
names the refusal, and proposes the patch. THE PATCH IS NOT APPLIED BY AGENTIKO: the proposal is
compiled into the portal's own PATCH and the blast-radius confirm opens for Luca.

BEAT 1 IS BY HAND, deliberately. The chapter's claim is about diagnosis and the fix, and the storyboard
puts Agentiko in at beat 2 ("Luca asks Agentiko instead of reading the conditions himself"). So the order
is placed in the real create form, with the real wrong pair typed on camera, exactly as rec_ch4.py does.

WHAT "DIAGNOSE" REALLY IS — verified on the demo cluster, 2026-10-06, and it decides this recorder's shape.

  button.composition-detail-diagnose (krateo-system) is an antd Button labelled "Diagnose", icon
  fa-wand-magic-sparkles, in the detail action cluster `Blueprint · Diagnose · Sync · Pause · Edit ·
  Delete`. Read off the live page as luca AND as sara: present and enabled on both.
  Its one action is a `navigate` to the RESTAction's `.diagnoseHref`, which restaction.composition-detail
  builds as (jq, read off the cluster):

      "/compositions/" + $cns + "/" + $cn + "?ask=" + (("Diagnose composition \"" + $cn
        + "\" in namespace \"" + $cns + "\": is it healthy? If not, explain what is wrong from its"
        + " conditions and managed resources, and how to fix it.") | @uri)

  The portal consumes `?ask=` in useAskDeepLink → AutopilotProvider: `setOpen(true); newThread();
  send(ask)`. So Diagnose OPENS the rail, ARCHIVES the open thread, starts a FRESH one, and SENDS that
  prompt ITSELF. It does not type into the composer for the person to edit.

  CONSEQUENCE, and it is a storyboard conflict rather than a bug: the storyboard's verbatim ask for this
  chapter — "Why is cloud-meetup-turin failing? Fix it." — CANNOT travel through Diagnose. Diagnose sends
  the product's own sentence. The two are therefore separate modes here, neither invented:
      ASK_MODE=diagnose (default) Luca presses Diagnose; the ask on screen is DIAGNOSE_ASK below, and
                                  the gate checks the rail really carries THAT sentence about THIS
                                  composition — which is also what "seeded with the composition" means.
      ASK_MODE=typed              the rail is opened on a fresh thread and ASK is typed verbatim. The
                                  Diagnose beat is then not filmed, and the caption says so.
  Whichever runs, the page context makes the composition the subject: the rail's own strip reads
  "seeing · <Name> · N widgets · <user>", gated in both modes.

  Diagnose is drawn even when the caller may not READ the composition — as luca on a krateo-system
  composition the page rendered "No data" everywhere and the button was still enabled. With no
  `.diagnoseHref` resolved the navigate falls back to "/compositions", i.e. the button becomes "go to the
  list". Beat 2 therefore gates that the URL is STILL this composition's page after the press.

THE FIX IS A `patchField`, and its scope is narrow. ui/src/components/Autopilot/patchField.ts:
`isPatchAllowed` admits ONLY a composition group (ends `composition.krateo.io`) and ONLY a single simple
spec key — `spec.<key>`, one segment. `spec.resources.limits.cpu` is REFUSED. So the proposal has to be
`field: "spec.resources"` carrying the resources object, which is what the deployed prompt tells Agentiko
to do ("patchField writes ONE top-level key of spec, so a value nested deeper is sent as the whole
top-level object with the one field changed"). The dispatch goes through the same useHandleAction a
hand-clicked control uses, so runRest's isMutatingVerb chokepoint ALWAYS raises the blast-radius confirm:
title "Confirm write", okText "Confirm update" (VERB_INTENT.PATCH), body [data-testid=blast-radius-confirm].

THE RISK THIS TAKE CARRIES, named rather than filmed around: the deployed Agentiko is told BOTH things.
`kubectl -n krateo-system get cm krateo-prompts-eng -o jsonpath='{.data.autopilot}'` opens with "You are
read-only: you hold no apply tool, so a request to change the platform is answered with the exact change
to make and who makes it, never with a mutation of your own", while `{.data.portal-protocol}` lists
`patchField` under "Writes, each gated by a confirm dialog". Both are included in the one systemMessage of
Agent/autopilot. And portal-protocol's own "Failing compositions" section offers only runAction remedies
(Resume · Sync · Update) — patchField as "how a parameter changes" is stated in the Verbs section and in
"Incidents", not there. If Agentiko answers with prose instead of a patch, beat 4's gate fails; that is
the recorder reporting a prompt gap, not something to shoot around.

NOW VERIFIED on the demo cluster, 2026-10-06 — chapter 2 track B shipped the blueprint, so the guesses are gone:
  • `kubectl -n demo-system get compositiondefinitions` reads meetup-site Ready=True Synced=True,
    `kubectl get crd` serves meetupsites.composition.krateo.io, and `kubectl get meetupsites -A` is
    empty — so PLURAL and CR below are right and the name is free.
  • the CRD's own schema (`-o jsonpath={.spec.versions[0].schema.openAPIV3Schema.properties.spec}`)
    carries spec.resources.{cpuRequest,cpuLimit,memoryRequest,memoryLimit} with titles "cpu request",
    "cpu limit", …, plus image / surveyTitle ("survey title"). So SPEC_FIELD and every FIELD_* below
    match the live schema, and preflight_schema() now asserts that instead of hoping.
  • `kubectl auth can-i create|patch meetupsites.composition.krateo.io -n demo-system --as=luca
    --as-group=devs` is yes/yes (RoleBindings devs-create-get-list-… / devs-patch-any-composition-…).
  • beat 4's `CPU_LIMIT_BAD not in text` is NOT a false RED: at tag 1.6.97 useHandleActions.ts:336
    calls buildBlastRadius({maskTargets, path, payload, verb}) with NO `before`, and
    BlastRadiusConfirm renders the "Current" block only when `diff.before !== undefined`. The dialog
    therefore shows the proposed body alone, so 200m appearing in it really does mean the patch still
    carries the refused value. Do not "fix" that gate.
  • patchField's scope re-read at 1.6.97 (specKeyOf): one segment under spec only, so
    `spec.resources.cpuLimit` is refused and `spec.resources` is the only shape that can reach a
    confirm. SPEC_FIELD="resources" is therefore both the schema's key and the only patchable one.

THE CHAPTER IS BLOCKED, and the blocker is in the blueprint, not in this recorder. Read off
`oci://ghcr.io/krateo-blueprints/charts/meetup-site:0.1.0` (helm pull, read-only) on 2026-10-06:
  templates/deployment.yaml wraps the WHOLE Deployment in a generated `krateo:gate` —
      $dep0 := lookup "eventfeedback.example.io/v1alpha1" "Form"            <release>-form
      $dep1 := lookup "compute.cnrm.cloud.google.com/v1beta1" "ComputeInstance" <release>-computeinstance
      {{- if $gate }}…Deployment…{{- end }}   # $gate = both Ready=True
  so the apiserver never SEES the Deployment until both dependencies are Ready — and neither can be:
  • Form needs spec.configurationRef (required in the CRD) → FormConfiguration "event-feedback" in
    the composition's namespace. `kubectl get formconfigurations.eventfeedback.example.io -A` returns
    "No resources found" cluster-wide. The kind is a KOG proxy for the REAL https://api.typeform.com
    (cm krateo-system/event-feedback-oas, servers:), and chapter 1's recorder opens the Configure
    credentials form but never submits it (rec_ch1.py beats 10-11 are deliberately unwritten), so no
    Configuration and no bound token exist.
  • ComputeInstance: THREE independent problems, and the chart carries the worst of them.
    (1) templates/computeinstance.yaml boots from `sourceImageRef.external: debian-cloud/debian-11`,
        and that image family NO LONGER EXISTS. `gcloud compute images list --project debian-cloud
        --filter="family~debian"` returns debian-12, debian-12-arm64, debian-13, debian-13-arm64 only,
        and describe-from-family debian-11 answers "resource not found". A KCC smoke test on 057 at
        2026-10-06T15:07:54Z failed with exactly that: "Error resolving image name
        'debian-cloud/debian-11': Could not find image or family". Found by trackA-preclear; verified
        here against GCP and against cnrm-system/cnrm-controller-manager-0's own log.
    (2) no cnrm.cloud.google.com/project-id annotation on the template or on demo-system (whose only
        annotations are meta.helm.sh/release-*), so KCC falls back to the namespace NAME as project id.
        FIX IT IN THE CHART, ON THE RESOURCE — metadata.annotations on the ComputeInstance template:
            cnrm.cloud.google.com/project-id: <gcp-project>
        NOT `spec.projectRef`: ComputeInstance v1beta1's schema has no such property (its only top-level
        *Ref is instanceTemplateRef), and `deny-unknown-fields.cnrm.cloud.google.com` is an active
        webhook, so an unknown spec field is REFUSED at admission rather than ignored — it would turn a
        misprojected resource into an unappliable chart. NOT the namespace annotation either: demo-system
        carries meta.helm.sh/release-name=portal and has already had that metadata stripped once by
        cdc's ApplyNamespace blind PUT. The resource-level annotation is also the configuration the
        installer session's smoke test actually proved.
    (4) sourceImageRef IS IMMUTABLE. deny-immutable-field-updates.cnrm.cloud.google.com (a webhook
        inside validating-webhook.cnrm.cloud.google.com) rejects an in-place change, so a wrong boot
        image can only be fixed by deleting and recreating the ComputeInstance. THIS CHAPTER CANNOT FIX
        IT ON CAMERA: its whole beat is Luca correcting a composition's value in the portal, and this
        is the one value that correction cannot reach. Get the chart right before a composition exists.
    (3) the credential path, which is the one thing that is FINE — now PROVEN, not inferred: the
        installer session's second smoke test, with debian-12 and a resource-level project-id
        annotation, reached Ready=True/UpToDate in ~16 s and was then deleted. cnrm-controller-manager-0
        logs "successfully finished reconcile" for kcc-smoketest/kcc-smoketest-vm at 15:22:45Z.
        Credential, informers, project resolution and IAM are all confirmed good.
        AND THE STORYBOARD'S PREREQUISITE ROW IS RETIRED. "A ComputeInstance dry run in demo-system
        passed" was never evidence: `kubectl apply --dry-run=server` on a namespace+resource pair fails
        outright ("namespaces not found"), and on its own it clears ADMISSION only — project resolution
        and the image lookup happen in the controller afterwards, which is why a green dry run sat
        beside a chart that could never bring a VM up. Measured by the installer session, not reasoned. Earlier notes in this file said Config Connector had never
        reconciled a ComputeInstance here; that was wrong — it had, 13 error lines' worth, and a grep
        for project|credential|permission|denied could not match an error about an image name.
  Consequence: Synced never carries "must be less than or equal to cpu limit of 200m", so beat 1's
  caption ("Kubernetes answered") is unprovable and its gate goes RED after 600 s — with the
  composition already created on camera. rec_fixtures.check_gate() catches it before the browser opens.
  AND THE CHART IS WRONG ABOUT WHERE THE CONFIGURATION LIVES. templates/form.yaml says
  `configurationRef: {name: event-feedback}` with no namespace, and the Form CRD says an omitted
  namespace means the referring object's own — i.e. demo-system. But the portal's only surface for
  making one (the declarative Form widget krateo-system/controller-configure, whose RESTAction
  controller-configure-formdef sets `namespace: $rd.metadata.namespace`) writes it into the
  RestDefinition's namespace, krateo-system, and that namespace is not a form field. So no sequence of
  portal actions can produce demo-system/event-feedback. Say so; do not move the fixture to fit it.
  THE FIX IS TWO VALUES, not one (ch5b-record, who read the rendered page: four fields, no namespace
  control anywhere, and "in krateo-system" stated four times in its own copy):
      configurationRef: {name: event-feedback-form, namespace: krateo-system}
  The name changes too because the page prefills Configuration name from the RestDefinition
  (`initialValues: { __configuration_name__: $rdName }`, filter line 79) — so it offers
  `event-feedback-form`, and a chart asking for `event-feedback` dangles the first time anyone accepts
  the default. That name is safe to depend on: the event-feedback chart hardcodes
  `metadata.name: event-feedback-form` and templates only the namespace, so it is stable across installs.
  STILL UNEXERCISED: no Form and no FormConfiguration has ever existed on 057 for EITHER group
  (`forms`/`formconfigurations` × acmefeedback/eventfeedback all return "No resources found") while both
  RestDefinitions sit Ready. Nobody has completed this page here, so option 1 names where the
  Configuration must live — it does not prove the page can write it.
  ORDER MATTERS when the fixes land: the chart change edits templates/form.yaml, i.e. the Form, and
  the Deployment is gated on that Form reading Ready=True. If the Form blips while the controller
  reconciles a changed configurationRef, $gate goes false and the Deployment is not rendered at all —
  it LEAVES the release rather than restarting, taking the container, its restart count and its probe
  history with it. ONLY ONE POSITION IS LOAD-BEARING: the composition this take orders must be created
  AFTER the chart bump — and there are TWO independent reasons, of which the FIRST is the certain one:
    • CERTAIN. The bump GVK-RECREATES any live instance. meetupsites serves exactly one version today
      (`v0-1-0 served=true storage=true`) and the kind's version mirrors the chart's, so 0.2.0 serves
      v0-2-0; `upgradePolicy: Automatic` then "eagerly self-heal[s] every owned instance onto the
      current version" (the CompositionDefinition CRD's own words). A composition filmed before the
      bump is recreated under a new GVK — that is a BEAT changing, not a fixture.
    • INFERRED. The prune mechanism above: a changed configurationRef may unsettle the Form, closing
      the gate and taking the Deployment out of the release. Unverified, as marked.
  The first reason stands even if the second never materialises. Today neither bites, because there is
  no instance to recreate or prune
  (`kubectl get meetupsites -A` is empty: no Form, no Deployment, no probe history to lose), so the
  other fixes may land in any order. Agreed sequence, Configuration FIRST because it is the only
  reversible step that TESTS anything — nobody has completed that page on the demo cluster, so until the write runs
  this is all template-reading:
      Configuration created → chart 0.2.0 → CompositionDefinition moved → image pushed →
      then run this recorder.
  The chart bump is FIVE values, all of them in the chart and none of them a cluster edit:
      form.yaml            configurationRef.name       event-feedback → event-feedback-form
      form.yaml            configurationRef.namespace  (absent)       → krateo-system
      computeinstance.yaml sourceImageRef.external     debian-11      → debian-12 (as BOOT_IMAGE)
      computeinstance.yaml metadata.annotations        (none)         → cnrm.cloud.google.com/project-id
      — and parameterise that project rather than baking it in.
  Create the Configuration under the page's own default name, `event-feedback-form` — the same name the
  bumped chart will reference. Naming it `event-feedback` to match TODAY's chart produces a fixture that
  stops matching the moment the bump lands, and the symptom is a Form that never goes Ready.
  Treat the prune mechanism above as a STANDING rule for any later configurationRef change, not as a
  one-off ordering: once a composition is running, editing that field can take its Deployment out of the
  rendered release.
  VERIFYING THE BUMP LANDED needs no fixture at all. Only templates/deployment.yaml carries the gate —
  form.yaml, service.yaml, computeinstance.yaml and architecture.yaml all render with the gate SHUT
  (checked: `helm template` on the published chart, lookup disabled, emits those four # Source markers
  and not the Deployment). All three changed values live in the ungated two, so the moment a composition
  exists its rendered objects answer, with no Configuration, no image and no project-id annotation:
      forms.eventfeedback.example.io  spec.configurationRef.name       event-feedback  -> event-feedback-form
      forms.eventfeedback.example.io  spec.configurationRef.namespace  (absent)        -> krateo-system
      computeinstances.compute.cnrm.cloud.google.com
            spec.bootDisk.initializeParams.sourceImageRef.external     debian-cloud/debian-11 -> -12
  Zero old markers, at least one new — and do NOT verify a republish by reading the CompositionDefinition's
  status.apiVersion: every CD on 057 reads composition.krateo.io/v0-1-0 because they are all chart 0.1.0,
  so that string is identical whether a republish landed or nothing was re-pulled.
  chart_contract.assert_rendered_markers(composition, namespace, markers) does this and refuses on the
  three absences (resource unreadable, composition rendered none of it, path missing) before comparing. (The gate relationship is read from the chart;
  whether a configurationRef change really unsettles the Form is unverified — no Form has ever existed
  on 057 — and the pruning step is inferred from helm's treatment of a resource that leaves a release.)
  Second, independent blocker: the web app's image does not exist. ghcr.io tags/list with an
  authenticated token answers NAME_UNKNOWN for BOTH krateo-platformops/meetup-site-app (the chart's
  own default) and krateo-platformops/event-site-app (what this recorder used to type), while
  krateo-platformops/frontend lists fine with the same token — so beat 6's Ready=True could not be
  reached even with the gate open. preflight_image() checks it.

Usage: python3 rec_ch4_v2.py OUT_DIR --name cloud-meetup-turin
       (env NO_VIDEO=1 to rehearse, HEADED=1 to watch, CAPTIONS=off, ASK_MODE, FRONTEND, NAMESPACE,
        BLUEPRINT, PLURAL, SPEC_FIELD, FIELD_*, IMAGE, SETTLE_MAX)
"""
import json
import os
import re
import subprocess
import time

import rec_common as rc
import rec_fixtures as fx
import chart_contract as cc

A = rc.args("ch4-b-take")
NAME = A.name                                                  # the composition: cloud-meetup-turin
NAMESPACE = os.environ.get("NAMESPACE", "demo-system")
BLUEPRINT = os.environ.get("BLUEPRINT", "meetup-site")         # track B's chapter-2 blueprint
BLUEPRINT_NS = os.environ.get("BLUEPRINT_NS", NAMESPACE)
# NO PAGE. This chapter films /blueprints → the create form → /compositions/<ns>/<name> and nothing
# else; the storyboard's track-B script for chapter 4 (storyboard/build.py, the mode="agent" take) has
# six beats and none of them is a page. A `PAGE` variable used to sit here, assigned and never read —
# it only invited a hunt for meetup-health, which does not exist on 057 (`kubectl get
# compositiondefinitions -A` shows krateo-system/event-health and no meetup-health; no meetuphealths
# CRD is served). Track A's chapter 4 DOES have a page beat; track B's does not.
FRONTEND = os.environ.get("FRONTEND", "1.8.0")
# The blueprint's OWN default, read from values.yaml of meetup-site 0.3.0 and confirmed against the
# registry (`tags/list` -> ["app-1.0.0", "latest"]). Two corrections live here: the org is
# krateo-blueprints, not krateo-platformops, and the tag is app-1.0.0, not 1.0.0 — the blueprint repo's
# CI publishes the app under its own prefix. An earlier default named event-site-app, track A's image.
IMAGE = os.environ.get("IMAGE", "ghcr.io/krateo-blueprints/meetup-site-app:app-1.0.0")
SURVEY_TITLE = os.environ.get("SURVEY_TITLE", "Cloud Meetup Turin feedback")
ASK_MODE = os.environ.get("ASK_MODE", "diagnose")              # diagnose | typed — see the header
# One agent turn's ceiling. A diagnosis that reads conditions, events and managed resources runs for
# minutes; the caption states the real time either way (t.waited) and the mp4 shortens it.
SETTLE_MAX = int(os.environ.get("SETTLE_MAX", "600"))
# The kind chapter 2 derives from the blueprint name (meetup-site → MeetupSite → meetupsites).
# GUESSED from the name, so preflight REFUSES to run until the CRD is really served.
PLURAL = os.environ.get("PLURAL", BLUEPRINT.replace("-", "") + "s")
GROUP = os.environ.get("GROUP", "composition.krateo.io")
CR = f"{PLURAL}.{GROUP}"

# The wrong pair from the old ticket, and the value that fixes it.
CPU_REQUEST = "500m"
CPU_LIMIT_BAD = "200m"
CPU_LIMIT_GOOD = "1"
# The stable half of the apiserver's own sentence, read off 057 (Kubernetes v1.36.4-gke.1247000) by
# rec_ch4.py with `kubectl apply --dry-run=server`, which validates and creates nothing:
#   The Deployment "…" is invalid: spec.template.spec.containers[0].resources.requests:
#   Invalid value: "500m": must be less than or equal to cpu limit of 200m
# The limit is spliced in, so the gate fails if the form was filled with a different number than the
# caption claims — the one way a take can look right and be wrong.
APISERVER_REFUSAL = f"must be less than or equal to cpu limit of {CPU_LIMIT_BAD}"

def answer_names_refusal(text):
    """Beat 3's claim — "the answer names request > limit" — asked of the agent's own prose.

    The agent words its answer itself, so the gate asks for the FACT and never for a phrasing. Any ONE
    of these settles it: the apiserver's sentence quoted; its stable half; the refused request value; or
    the two words the storyboard's gate names, both present in the same answer."""
    low = text.lower()
    return (APISERVER_REFUSAL in text
            or "less than or equal to cpu limit" in low
            or CPU_REQUEST in text
            or ("request" in low and "limit" in low))


ANSWER_LOOKED_FOR = (f"{APISERVER_REFUSAL!r}, 'less than or equal to cpu limit', {CPU_REQUEST!r}, "
                     "or the words 'request' and 'limit' together")

# UNVERIFIED — chapter 2 writes meetup-site's values.schema.json. These are the storyboard's names.
# SPEC_FIELD is the one that matters most: it is the single top-level spec key patchField may write,
# and the storyboard says the sizes live under `resources`.
SPEC_FIELD = os.environ.get("SPEC_FIELD", "resources")
FIELD_IMAGE = os.environ.get("FIELD_IMAGE", "image")
FIELD_SURVEY = os.environ.get("FIELD_SURVEY", "survey title")
FIELD_CPU_REQUEST = os.environ.get("FIELD_CPU_REQUEST", "cpu request")
FIELD_CPU_LIMIT = os.environ.get("FIELD_CPU_LIMIT", "cpu limit")

# The storyboard's ask (ASK_MODE=typed), and the product's own (ASK_MODE=diagnose). The second is
# restaction.composition-detail's `diagnoseHref` jq, read off 057 — not a guess at what Diagnose says.
ASK = f"Why is {NAME} failing? Fix it."
DIAGNOSE_ASK = (f'Diagnose composition "{NAME}" in namespace "{NAMESPACE}": is it healthy? If not, '
                "explain what is wrong from its conditions and managed resources, and how to fix it.")


# --- read-only cluster reads -----------------------------------------------------------------------
# rc.kget passes --kubeconfig AND --context explicitly (rec_common.KUBECTL); nothing here runs against
# an ambient one, and nothing here writes.

def composition_condition(ctype):
    """One condition of the composition as {status, reason, message}, or None when it has none yet."""
    conds = (json.loads(rc.kget("-n", NAMESPACE, "get", CR, NAME, "-o", "json")).get("status") or {}).get("conditions") or []
    for c in conds:
        if c.get("type") == ctype:
            return {"status": c.get("status", ""), "reason": c.get("reason", ""), "message": c.get("message", "")}
    return None


def composition_exists():
    r = subprocess.run(rc.KUBECTL + ["-n", NAMESPACE, "get", CR, NAME, "-o", "name"],
                       capture_output=True, text=True, timeout=60)
    if r.returncode == 0:
        return True
    blob = r.stdout + r.stderr
    if "NotFound" in blob or "not found" in blob:
        return False
    raise SystemExit(f"cannot tell whether {CR}/{NAME} exists: {blob.strip()}")


def spec_field_value():
    """The composition's own spec.<SPEC_FIELD>, read back after the patch — the fact behind the pixels."""
    out = rc.kget("-n", NAMESPACE, "get", CR, NAME, "-o", f"jsonpath={{.spec.{SPEC_FIELD}}}")
    return out.strip()


# --- preflight ------------------------------------------------------------------------------------
# --- the three checks that would have saved this take ---------------------------------------------
# Each one is cheap, read-only, and answers a question the OLD preflight left to the take: it passed
# green on 2026-10-06 while the chapter was unshootable for two independent reasons.

def cd_chart():
    """The chart the CompositionDefinition installs — the artifact the take really films against."""
    return fx.chart_ref(BLUEPRINT, BLUEPRINT_NS)


def preflight_schema():
    """The create form's fields and the patchable spec key, asserted against the SERVED CRD schema.

    field() already gates on screen, but by then the browser is open and (for the sizes) the
    composition is one click away. The CRD is the same schema the portal renders the form from."""
    spec = json.loads(rc.kget("get", "crd", CR, "-o",
                              "jsonpath={.spec.versions[0].schema.openAPIV3Schema.properties.spec}"))
    props = spec.get("properties") or {}
    if SPEC_FIELD not in props:
        raise SystemExit(f"PREFLIGHT: the schema of {CR} has no spec.{SPEC_FIELD} "
                         f"(it has {sorted(props)}). patchField may write ONE top-level spec key, so "
                         "SPEC_FIELD must name a real one \u2014 set SPEC_FIELD=\u2026 or re-read the blueprint.")
    # Every label the take types into, as the portal renders it: the property's `title`, else its key.
    titles = set()
    def walk(p):
        for key, v in (p.get("properties") or {}).items():
            titles.add((v.get("title") or key).lower())
            if v.get("type") == "object":
                walk(v)
    walk(spec)
    for label in (FIELD_IMAGE, FIELD_SURVEY, FIELD_CPU_REQUEST, FIELD_CPU_LIMIT):
        if not any(t.startswith(label.lower()) for t in titles):
            raise SystemExit(f"PREFLIGHT: no field labelled {label!r} in {CR}'s schema "
                             f"(it offers {sorted(titles)}). The form would not have it either \u2014 set the "
                             "matching FIELD_* env, do not film around a field that is not there.")
    print(f"  \u2713 the schema of {CR} carries spec.{SPEC_FIELD} and every field the take types")


def preflight():
    rc.preflight_build(expect_frontend=FRONTEND, persona="luca")
    rc.kget("get", "namespace", NAMESPACE, "-o", "name")
    print(f"  ✓ the namespace {NAMESPACE} exists")
    # The blueprint as a DEFINITION and as a SERVED KIND. Both: a CompositionDefinition that is
    # registered but not installed serves no CRD, and the create form would then have no schema.
    defs = rc.kget("-n", BLUEPRINT_NS, "get", "compositiondefinitions", "-o", "name").split()
    if f"compositiondefinition.core.krateo.io/{BLUEPRINT}" not in defs:
        raise SystemExit(f"PREFLIGHT: no CompositionDefinition {BLUEPRINT} in {BLUEPRINT_NS}. Track B's "
                         "chapter 2 publishes and installs it — film that first.")
    print(f"  ✓ the blueprint {BLUEPRINT} is installed in {BLUEPRINT_NS}")
    if f"customresourcedefinition.apiextensions.k8s.io/{CR}" not in rc.kget("get", "crd", "-o", "name").split():
        raise SystemExit(f"PREFLIGHT: the kind {CR} is not served. Either chapter 2's blueprint derives a "
                         f"different plural than {PLURAL!r} (set PLURAL=…), or its definition has not "
                         "finished installing. Do not film on a guess.")
    print(f"  ✓ {CR} is served — the kind the form will create")
    if composition_exists():
        raise SystemExit(f"NAME TAKEN: {CR}/{NAME} already exists in {NAMESPACE}. Pick a fresh name, or "
                         "clean the earlier take up first — this take films the FIRST order.")
    print(f"  ✓ {NAME} is fresh: no {CR} by that name in {NAMESPACE}")
    if ASK_MODE not in ("diagnose", "typed"):
        raise SystemExit(f"ASK_MODE={ASK_MODE!r}: one of diagnose, typed")
    preflight_schema()
    # THE CHART CONTRACT (trackA-preclear's chart_contract.py, reused rather than forked): the schema
    # promising a field is not the same as a template consuming it. event-site declares all six and
    # renders byte-identically with and without them; this take's four must really reach an object.
    # It renders the chart twice on an UNGATED scratch copy, because `helm template` disables `lookup`
    # and the gated Deployment would otherwise be missing from both sides of the diff.
    chart = cd_chart()
    cc.assert_consumes(chart["url"], chart["version"],
                       ["image", "surveyTitle", "resources.cpuRequest", "resources.cpuLimit"],
                       values={"image": IMAGE, "surveyTitle": SURVEY_TITLE,
                               "resources": {"cpuRequest": CPU_REQUEST, "cpuLimit": CPU_LIMIT_BAD}},
                       what="chapter 4 track B")
    # A ComputeInstance's boot disk names a GCP image FAMILY — a different namespace of names from a
    # container image, resolved by a different API, which is why check_images never looked at it and
    # debian-cloud/debian-11 reached both tracks' charts. trackA-preclear's, reused.
    cc.assert_boot_images_resolve(fx.pull_chart(chart))
    # The fixtures: the Configuration the chart's Form references, the images it deploys, and whether
    # the gated Deployment can ever be rendered. Shared with rec_ch4.py (track A) — rec_fixtures.py.
    # first_run_ok: the gate's "no instance of this kind has ever reached Ready here" rule is evidence
    # about the PAST. It was the right refusal while the Configuration, the image and the boot image were
    # genuinely missing; on the FIRST run after they are fixed it asks for a precedent only this take can
    # create. Every precondition that CAN be verified is checked above and green, and beat 1 still gates
    # on the real condition (Synced=False carrying the apiserver's sentence, 600 s), so if the gate never
    # opens the take dies there rather than filming a claim it cannot show.
    fx.preflight_fixtures(BLUEPRINT, BLUEPRINT_NS, NAMESPACE, extra_images=[IMAGE], first_run_ok=True)


preflight()
# PREFLIGHT_ONLY=1 answers "can this be filmed?" without opening a browser or touching the cluster.
if os.environ.get("PREFLIGHT_ONLY"):
    print("  ■ PREFLIGHT_ONLY: green — the take was not run")
    raise SystemExit(0)


# --- the gestures ---------------------------------------------------------------------------------
# pick / confirm / unfold / field / conditions_card / condition_row / wait_captioned are rec_ch4.py's,
# COPIED rather than imported: rec_ch4.py has no __main__ guard, so importing it would parse THIS
# script's argv, run its preflight and then its whole take, browser and all.

def pick(pg, item, value):
    """Choose a value in a form item that may be a Select or a plain input."""
    sel = item.locator(".ant-select").first
    if sel.count():
        sel.click(); pg.wait_for_timeout(900)
        pg.locator(".ant-select-item-option").filter(has_text=re.compile(rf"^{re.escape(value)}$", re.I)).first.click()
        pg.wait_for_timeout(500)
    else:
        item.locator("input").first.fill(value)


OK_TEXT = re.compile(r"^Confirm (\d+ writes?|write|create|update|delete)$")


def blast_radius(t, seconds=60):
    """THE ONE HITL GATE (hooks/confirmModalProps.ts + components/BlastRadius/BlastRadiusConfirm.tsx):
    a modal whose body is [data-testid=blast-radius-confirm], headlined "<VERB> <intent> <name>", with
    Resource / Cluster / Namespace / Objects and the diff, and an ok button naming the outcome
    ("Confirm create", "Confirm update", "Confirm N writes"). Returns (dialog, ok button)."""
    pg = t.pg
    dlg = pg.get_by_role("dialog").filter(has=pg.get_by_role("button", name=OK_TEXT)).last
    t.gate(t.wait_for(lambda: dlg.count() >= 1 and dlg.is_visible(), seconds),
           "the blast-radius confirm opened")
    t.gate(pg.get_by_test_id("blast-radius-confirm").count() >= 1,
           "the confirm is the structured blast radius, not a bare Are you sure?")
    return dlg, dlg.get_by_role("button", name=OK_TEXT).first


def confirm(t, caption, seconds=60):
    dlg, ok = blast_radius(t, seconds)
    t.caption(caption)
    print("  BLAST RADIUS:", dlg.inner_text()[:700].replace("\n", " | "))
    t.beat(3500, "blast radius, readable")
    t.glide(ok)
    t.beat(1500, "confirmed")


def unfold(t, root=None):
    """Open every collapsed section of a form. A blueprint's create form shows only what the schema
    marks required at the top level; everything else sits behind a collapsed "Advanced · N settings"
    panel (44 of 49 fields on 057's aws-rds-stack), and the sizes are certainly among them.
    Idempotent: it clicks only panels whose aria-expanded is false."""
    scope = root or t.pg
    opened = 0
    # VISIBLE collapse headers only. The old version took any [aria-expanded=false], and 1.6.97's create
    # form carries hidden ones (5 on meetup-site, of which 2 are off-screen in an inactive section); the
    # first was invisible, glide timed out, and `except: break` swallowed it and left every panel shut.
    # The take then failed on "the form has a field image" with the field sitting in the DOM all along,
    # collapsed. Two panels here: "Advanced · 5 settings" (top-level) and "Advanced · 4 settings"
    # (resources) — so this must keep going after the first, not stop at it.
    for _ in range(12):  # a panel may reveal another
        heads = scope.locator(".ant-collapse-header[aria-expanded=false]")
        target = next((heads.nth(i) for i in range(heads.count()) if heads.nth(i).is_visible()), None)
        if target is None:
            break
        try:
            t.glide(target)
            opened += 1
            t.pg.wait_for_timeout(600)
        except Exception as e:
            print(f"  (unfold) stopped after {opened}: {type(e).__name__}")
            break
    if opened:
        t.beat(1200, f"{opened} section(s) opened")
    return opened


def section(t, name):
    """Switch the create form to one of its sections. 1.6.97 splits the form: a left rail of <button>s
    ("Top-level values", "resources" — one per object in the schema), with only the active section's
    items visible. Every item is in the DOM throughout, which is what made this look like a missing
    field rather than a hidden one."""
    btn = t.pg.get_by_role("button", name=re.compile(rf"^{re.escape(name)}$", re.I)).first
    t.gate(t.wait_for(lambda: btn.count() >= 1, 15), f"the form has a “{name}” section")
    t.glide(btn)
    t.pg.wait_for_timeout(900)


def field(t, label, scope=None):
    r"""The form item whose field NAME is `label`, gated on the input being VISIBLE.

    MATCH THE NAME SPAN, NOT THE LABEL. 1.6.97 renders
        <label for="image"><span class=_fieldLabel_>
            <span class=_fieldName_>image</span><span class=_fieldDesc_>The container image …</span>
    and Playwright's has_text tests textContent, which concatenates those to "imageThe container …"
    with no separator. The old regex `^\s*image\b` therefore never matched any field carrying a
    description — image, replicas, health check path, survey title, machine type — while cpu request and
    friends matched only because they have no description. It failed as "the form has no field image"
    with the field present in the DOM the whole time.

    Gating on VISIBLE as well as present matters for the same reason: an item inside a collapsed
    "Advanced" panel, or in an inactive section, is in the DOM and would pass a count() check."""
    pg = scope or t.pg
    item = pg.locator(".ant-form-item").filter(
        has=pg.locator('[class*="_fieldName_"]').filter(
            has_text=re.compile(rf"^{re.escape(label)}\s*\*?$", re.I))).first
    t.gate(t.wait_for(lambda: item.count() >= 1, 15), f"the form has a field “{label}”")
    t.gate(t.wait_for(lambda: item.locator("input, textarea").first.is_visible(), 15),
           f"“{label}” is visible — its section is open and its panel unfolded")
    return item


def conditions_card(t):
    """The CONDITIONS card on composition detail (card-composition-detail-health). Verified on 1.6.96 and 1.6.97."""
    return t.pg.locator(".ant-card").filter(has_text=re.compile(r"^\s*CONDITIONS", re.I)).first


def condition_row(t, ctype):
    r"""One condition's row: "<type>\n<reason · message>\n<True|False>" (verified on 1.6.96 and 1.6.97).

    NO \b AFTER THE TYPE. Playwright's has_text tests textContent, which concatenates the row's spans
    with no separator — the Synced row reads "SyncedReconcileError · observe failed: …", so `^Synced\b`
    demands a boundary between "Synced" and "R" and finds none. Measured on 1.6.97: `^Synced\b` matched
    0 rows, `^Synced` matched 1. Identical to the create form's label bug; same cause, same fix."""
    return conditions_card(t).locator(".ant-list-item").filter(has_text=re.compile(rf"^{re.escape(ctype)}")).first


def wait_row(t, ctype, value, max_s=300):
    """Hold until the Conditions card's <ctype> row READS <value>, reloading while it does not.

    The condition FLAPS. core-provider's reconcile briefly reports Synced=True/ReconcileSuccess between
    attempts while the Deployment is still refused — measured on 1.6.97: the take read
    "Synced | ReconcileSuccess | True" off the page seconds after kubectl had returned
    Synced=False/ReconcileError, and a 10-sample poll then showed False/ReconcileError steady for 3 min.
    A single read of the card is therefore a coin toss on a transient. This waits for the screen to
    agree with the cluster fact the kubectl gate has ALREADY proved; it never weakens that gate."""
    end = time.time() + max_s
    while time.time() < end:
        row = condition_row(t, ctype)
        try:
            if row.count() == 1 and value in row.inner_text():
                return True
        except Exception:
            pass
        t.pg.reload(wait_until="domcontentloaded")
        t.pg.wait_for_timeout(6000)
    return False


def wait_captioned(t, predicate, what, say, max_s=900, every_ms=5000):
    """Hold until `predicate`, then say on screen how long it really took. The wait is marked so the mp4
    shortens it (rc.cut_waits); the caption states the real time either way, so nothing is hidden."""
    t_from = time.time()
    ok = t.wait_for(predicate, max_s, every_ms)
    secs = time.time() - t_from
    t.gate(ok, f"{what} (waited {secs:.0f}s)")
    if secs > 20:
        t.marks.setdefault("waits", []).append((t_from, time.time()))
    t.caption(say.format(m=int(secs // 60), s=int(secs % 60)))
    return secs


def rail_toggle(pg):
    """The header's Autopilot toggle. Its accessible name on 1.6.96 and 1.6.97 is "Autopilot ⌘G" (read live), and
    `^Autopilot` is anchored so it can never take the "Ask Autopilot" button some pages also carry."""
    return pg.get_by_role("button", name=re.compile(r"^Autopilot")).first


def shut_rail(t):
    """Beat 1 is by hand: the rail stays shut until Luca asks for it."""
    tog = rail_toggle(t.pg)
    if tog.count() and tog.get_attribute("aria-pressed") == "true":
        tog.click()
        t.pg.wait_for_timeout(800)


# --- the take -------------------------------------------------------------------------------------

def take(t):
    pg = t.pg
    print(f"composition: {NAME}  namespace: {NAMESPACE}  blueprint: {BLUEPRINT}  kind: {CR}")
    print(f"ask mode: {ASK_MODE}  ask: {ASK if ASK_MODE == 'typed' else DIAGNOSE_ASK}")
    # No V2 take asks while another turn is still running server-side: an abandoned turn (its browser
    # closed on a failed gate) keeps going, and two turns at once share the specialists.
    rc.wait_agents_idle()

    # 0. Open on the catalogue, rail shut.
    pg.goto(f"{rc.URL}/blueprints", wait_until="domcontentloaded")
    t.beat(6000, "Blueprints")
    rc.signed_in(t, "/blueprints", persona="luca")
    t.mark("open")
    shut_rail(t)

    # 1. The order, by hand, with the sizes from the old ticket.
    # The catalogue is paginated (3 pages on 057 as an admin), so the card is reached through the search
    # box. As Luca the list is RBAC-filtered — he sees the blueprints he may create from — so an empty
    # list is a gate failure, not a retry.
    t.caption(f"{NAME}: the same order, the same sizes from the old ticket.")
    search = pg.get_by_placeholder("Search blueprints by name or description…")
    t.type_slow(search, BLUEPRINT, delay=55)
    card = pg.locator(".ant-card").filter(has_text=BLUEPRINT).first
    t.gate(t.wait_for(lambda: card.count() == 1, 30),
           f"Luca's Blueprints page offers {BLUEPRINT} (if not: he may not list it — check his RBAC)")
    t.beat(2500, "the blueprint card")
    t.glide(card.get_by_role("button", name="Create").first)
    pg.wait_for_url(re.compile(rf"/blueprints/[^/]+/{re.escape(BLUEPRINT)}/new"), timeout=30000)
    t.gate(t.wait_for(lambda: pg.get_by_role("heading", name="Create composition").count() == 1, 60),
           "the Create composition form opened")
    t.beat(2000, "create composition")

    # Name and Composition namespace are the two the portal adds to every blueprint's schema
    # (blueprint-formdef, verified); the rest are chapter 2's and are each gated by field().
    t.type_slow(field(t, "Name").locator("input").first, NAME, delay=55)
    pick(pg, field(t, "Composition namespace"), NAMESPACE)
    t.beat(1200, "named")
    # The form has two sections and each hides its optional fields behind an "Advanced" panel, so both
    # the section and the fold have to be opened before a field is reachable.
    section(t, "Top-level values")
    unfold(t)
    t.type_slow(field(t, FIELD_IMAGE).locator("input").first, IMAGE, delay=20)
    t.type_slow(field(t, FIELD_SURVEY).locator("input").first, SURVEY_TITLE, delay=30)
    # THE WRONG PAIR, typed on camera — both of them — so the refusal is visibly Luca's own.
    section(t, "resources")
    unfold(t)
    t.type_slow(field(t, FIELD_CPU_REQUEST).locator("input").first, CPU_REQUEST, delay=90)
    t.type_slow(field(t, FIELD_CPU_LIMIT).locator("input").first, CPU_LIMIT_BAD, delay=90)
    t.beat(3000, f"cpu request {CPU_REQUEST}, limit {CPU_LIMIT_BAD}")

    t.glide(pg.get_by_role("button", name=re.compile(r"^Review")))
    t.beat(2500, "review step")
    t.gate(pg.get_by_text(re.compile(r"Review — these values will create the composition")).count() == 1,
           "the review step lists the values that will be sent")
    t.glide(pg.get_by_role("button", name="Create composition"))
    confirm(t, "The blast radius: one meetup site, in this namespace, before it is written.")
    if A.stop_before_publish:
        print("  ■ dry run: stopped after arming the create confirm")
        return
    t.gate(t.wait_for(composition_exists, 120, 3000),
           f"the composition {CR}/{NAME} is on the cluster (kubectl get, read-only)")
    # blueprint-create's onSuccessNavigateTo → /compositions/{ns}/{name} (verified in the CR).
    pg.wait_for_url(re.compile(rf"/compositions/{re.escape(NAMESPACE)}/{re.escape(NAME)}"), timeout=60000)
    t.beat(4000, "the new meetup site's page")

    # The refusal, gated against the CLUSTER first. If core-provider does NOT pass the apiserver's
    # sentence through into the Synced message, this says so before a frame of it is filmed — the single
    # likeliest way this chapter dies, which is why it is checked with kubectl and not against pixels.
    wait_captioned(
        t,
        lambda: (lambda c: c and c["status"] == "False" and APISERVER_REFUSAL in c["message"])(
            composition_condition("Synced")),
        f"Synced=False, carrying the apiserver's refusal ({APISERVER_REFUSAL!r}) — UNVERIFIED that "
        f"core-provider passes the message through; if this fails, read the real message with "
        f"`kubectl --kubeconfig … --context … -n {NAMESPACE} get {CR} {NAME} -o yaml` and fix "
        "APISERVER_REFUSAL. Do not film around it",
        "Kubernetes answered in {m} min {s} s.", max_s=600)
    print("  SYNCED:", json.dumps(composition_condition("Synced"))[:500])
    pg.reload(wait_until="domcontentloaded")
    t.beat(5000, "detail reloaded")
    t.gate(wait_row(t, "Synced", "False"),
           "the Synced row reads False on screen (waiting through the reconcile's brief "
           "ReconcileSuccess flap, not sampling once)")
    row = condition_row(t, "Synced")
    print("  CONDITIONS · Synced:", row.inner_text().replace("\n", " | "))
    row.scroll_into_view_if_needed()
    t.glide(row, click=False)
    t.beat(3000, "not synced")

    # 2. Luca asks Agentiko instead of reading the conditions himself.
    t.caption("Luca asks Agentiko instead of reading the conditions himself.")
    asked = ASK if ASK_MODE == "typed" else DIAGNOSE_ASK
    t_ask = time.time()
    if ASK_MODE == "diagnose":
        diag = pg.get_by_role("button", name="Diagnose", exact=True)
        # VERIFIED LIVE on 1.6.96 and again on 1.6.97 (2026-10-06, as luca and as sara): one enabled "Diagnose" button in
        # the detail action cluster. It is an antd <button>, NOT a link — the ?ask= prompt is in its
        # navigate action, not in an href, so it cannot be read off the DOM before the press.
        t.gate(diag.count() == 1 and diag.is_enabled(), "Diagnose is on this page for Luca")
        t.glide(diag)
        # Diagnose navigates to this same page carrying ?ask=…; the provider consumes and strips the
        # param. If the composition-detail RESTAction resolved nothing, .diagnoseHref is "" and the
        # navigate falls back to /compositions — so the URL is the first thing gated.
        t.gate(t.wait_for(lambda: re.search(rf"/compositions/{re.escape(NAMESPACE)}/{re.escape(NAME)}", pg.url)
                          is not None, 30),
               f"Diagnose stayed on this composition's page (it is now {pg.url}) — a fall back to "
               "/compositions means the page's RESTAction resolved no diagnoseHref")
        t.beat(2000, "the rail opens itself")
    else:
        # The storyboard's verbatim ask. A fresh thread, always: the agent reads its own history, and a
        # thread carrying earlier turns can route around the verbs.
        t.open_rail_fresh()
        t.ask(ASK)
    rail = t.rail()
    t.gate(t.wait_for(lambda: rail.count() >= 1 and rail.is_visible(), 30), "the Autopilot rail is open")
    # SEEDED WITH THE COMPOSITION, two ways. The ask itself names it (in diagnose mode that sentence is
    # the product's own, built by restaction.composition-detail), and the rail's context strip names the
    # page's subject — "seeing · <Name> · N widgets · <user>", read off the live rail on 1.6.96 and 1.6.97.
    t.gate(t.wait_for(lambda: asked[:60] in t.rail_text(), 60),
           f"the rail carries the ask about this composition ({asked[:60]!r})")
    t.gate(re.search(rf"seeing.*{re.escape(NAME)}", t.rail_text(), re.I | re.S) is not None,
           f"the rail's context strip names {NAME} — the page it is reading")
    print("  RAIL (seeded):", t.rail_text()[:400].replace("\n", " | "))
    t.beat(2500, "the rail, seeded with this meetup site")

    # 3. Agentiko reads what Luca may read.
    # "what Luca may read" asserted an RBAC SCOPE that no gate here tests, and the evidence on screen
    # cuts against it: the topology renders Service, Form, ComputeInstance and Deployment as "not
    # readable with your access" for luca, while the answer discusses all four. The diagnosis also
    # reports "(core-provider-agent, this turn)" — a delegated specialist reading with its own identity,
    # not the caller's. The conditions and the refusal ARE gated (answer_names_refusal), so the caption
    # now claims only that.
    t.caption("Agentiko reads the conditions and the apiserver's refusal.")
    named, last = False, None
    confirm_open = (lambda: pg.get_by_role("dialog")
                    .filter(has=pg.get_by_role("button", name=OK_TEXT)).count() >= 1)
    # The suggestion chips the turn ends with (AutopilotRail.tsx:704) — the signal that it is finished.
    suggestions_up = (lambda: pg.locator("button").filter(
        has_text=re.compile(r"(increase|raise|lower)\s+\w*\s*(limit|request)", re.I)).count() >= 1)
    while time.time() - t_ask < SETTLE_MAX:
        pg.wait_for_timeout(3000)
        text = t.rail_text()
        if "Autopilot request failed" in text:
            raise SystemExit("GATE FAILED: the rail answered with a transport error")
        if text != last:
            print(f"  [{time.time() - t.t0:6.1f}s] +{time.time() - t_ask:4.0f}s | {text[-200:].replace(chr(10), ' | ')}",
                  flush=True)
            last = text
        if not named and answer_names_refusal(text):
            named = True
            t.waited(t_ask, "Agentiko read the conditions")
        # STOP AS SOON AS THE TURN HAS LANDED. The old exit was `named and confirm_open()`, which became
        # unreachable the moment beat 3b was added: the diagnosis turn offers suggestions and dispatches
        # nothing, so the confirm cannot open until Luca clicks one, which happens AFTER this loop. The
        # loop therefore ran the full SETTLE_MAX every time — measured on the 2026-10-06 take as a 560 s
        # dead hold under the caption "Agentiko read the conditions", 9 of the mp4's 12 minutes, and the
        # reason it came out at 28.7 MB. The turn is over when the answer names the refusal AND the
        # suggestions have rendered; the confirm is still accepted in case a future build dispatches.
        if named and (confirm_open() or suggestions_up()):
            break
    with open(os.path.join(t.out, "rail-diagnosis.txt"), "w") as f:
        f.write(t.rail_text())
    t.gate(named,
           "Agentiko's answer names the refusal — request above limit "
           f"(looked for {ANSWER_LOOKED_FOR}; the rail is in rail-diagnosis.txt). The agent writes its "
           "own prose, so a failure here means it did not read the condition, not that it worded it "
           "differently")
    t.glide(rail, click=False)
    t.beat(4000, "the diagnosis, readable")

    # 3b. LUCA CHOOSES. Measured on 1.6.97: the diagnosis turn answers with prose and offers SUGGESTIONS,
    # it does not dispatch a write. AutopilotRail.tsx:704-706 renders each one as
    # `<button onClick={() => send(suggestion)}>`, so a suggestion is a FOLLOW-UP ASK, not an action —
    # the rail carries no proposal button at all (its only other control is ApprovalCard for a pause).
    # A patchField reaches the blast radius through actionBridge, which the agent must call in a turn.
    # So the confirm cannot open until someone asks for the fix, and that someone is Luca. This is also
    # the storyboard's own beat: Agentiko proposes, the person chooses, the portal asks before writing.
    sugg = pg.locator("button").filter(has_text=re.compile(r"(increase|raise).*limit", re.I))
    t.gate(t.wait_for(lambda: sugg.count() >= 1, 60),
           "Agentiko offered a fix that RAISES THE LIMIT (the chapter's claim). Its own words, so this "
           f"gates the fact not the phrasing; the rail is in rail-diagnosis.txt. Offered: "
           f"{[b.strip() for b in t.rail_text().splitlines() if b.strip()][-4:]}")
    chosen = sugg.first.inner_text().strip()
    print("  LUCA CHOOSES:", repr(chosen))
    t.caption("Agentiko proposes. Luca takes the one that raises the limit.")
    t.beat(2500, "the proposed fixes, readable")
    t_fix = time.time()
    t.glide(sugg.first)
    t.marks.setdefault("waits", []).append((t_fix, time.time()))

    # 4. The patch Agentiko proposes — and the confirm is the proof of what it proposed.
    # patchField compiles to a PATCH dispatched through the SAME useHandleAction a hand-clicked control
    # uses, so runRest's isMutatingVerb chokepoint raises the blast radius. That modal IS the evidence:
    # it names the verb, the GVR, the cluster, the namespace, the object and the payload.
    # A fresh budget: this is a SECOND agent turn, not the tail of the first.
    dlg, ok = blast_radius(t, seconds=SETTLE_MAX)
    t.waited(t_fix, "Agentiko compiled the patch")
    text = dlg.inner_text()
    print("  BLAST RADIUS:", text[:900].replace("\n", " | "))
    t.gate(re.search(r"\bPATCH\b|\bupdate\b", text) is not None, f"the write is an update, not a create ({text[:120]!r})")
    t.gate(NAME in text, f"the confirm names this meetup site ({NAME})")
    t.gate(PLURAL in text, f"the confirm names the composition's own kind ({PLURAL}) — not its Deployment")
    t.gate(SPEC_FIELD in text,
           f"the patch is on spec.{SPEC_FIELD} (UNVERIFIED — chapter 2's schema names this key; "
           "patchField admits only ONE top-level spec key, so a nested path would have been refused "
           "outright and no confirm would be here at all)")
    # SOUND, re-checked at tag 1.6.97 — do not loosen it. BlastRadiusConfirm draws a "Current" block
    # only when diff.before !== undefined, and useHandleActions.ts:336 builds the radius with no
    # `before` at all, so an action-dispatched PATCH shows the PROPOSED body alone. 200m in this dialog
    # therefore means the patch still carries the value Kubernetes refused, not that a diff echoed it.
    t.gate(CPU_LIMIT_BAD not in text,
           f"the proposed limit is no longer {CPU_LIMIT_BAD} — the value Kubernetes refused is gone "
           f"from the patch ({text[:200]!r})")
    if re.search(rf'"?cpu"?\s*:\s*"?{re.escape(CPU_LIMIT_GOOD)}"?', text):
        t.caption(f"The fix: raise the CPU limit to {CPU_LIMIT_GOOD} in the meetup site's {SPEC_FIELD}.")
    else:
        # Honest fallback: the number is the model's to choose, and the caption says what is on screen.
        print(f"  (the proposed limit is not {CPU_LIMIT_GOOD!r}; captioning what the confirm shows)")
        t.caption(f"The fix: Agentiko raises the CPU limit in the meetup site's {SPEC_FIELD}.")
    t.beat(4500, "the proposed patch")

    # 5. The confirm is Luca's. Agentiko has changed nothing.
    t.caption("Agentiko changes nothing itself. The portal asks Luca first.")
    t.beat(3000, "the blast radius, readable")
    t.glide(ok, click=False)
    t.mark("armed")
    t.glide(ok)
    t.mark("confirmed")
    t.beat(2000, "confirmed")

    # 6. Synced, then Ready.
    wait_captioned(t, lambda: (lambda c: c and c["status"] == "True")(composition_condition("Synced")),
                   "Synced=True — the apiserver accepted the Deployment",
                   "Synced: Kubernetes accepted it after {m} min {s} s.", max_s=900)
    wait_captioned(t, lambda: (lambda c: c and c["status"] == "True")(composition_condition("Ready")),
                   "Ready=True on the composition (kubectl get, read-only)",
                   "Ready {m} min {s} s later.", max_s=1200)
    print(f"  spec.{SPEC_FIELD} now:", spec_field_value()[:300])
    pg.reload(wait_until="domcontentloaded")
    t.beat(5000, "detail reloaded")
    for ctype in ("Synced", "Ready"):
        t.gate(wait_row(t, ctype, "True"), f"the Conditions card reads {ctype} True")
    t.caption("Synced, then Ready.")
    conditions_card(t).scroll_into_view_if_needed()
    t.glide(conditions_card(t), click=False)
    t.beat(5000, "green")
    t.caption("Agentiko proposed it. Luca confirmed it. The platform wrote it once.")
    t.beat(4500, "closing card")
    t.mark("end")


rc.run(A.out, take, f"ch4-agentiko-{NAME}.mp4", persona="luca", cut_waits_default=True)
