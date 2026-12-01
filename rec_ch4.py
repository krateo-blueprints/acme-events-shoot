"""Chapter 4 by hand (Luca): ordering an event site, a value Kubernetes refuses, and the fix.

Luca orders spring-summit from the EventSite blueprint, copying the sizes from an old ticket. One of them
is wrong in a way Kubernetes refuses outright — CPU request 500m against a CPU limit of 200m — so the
apiserver rejects the Deployment and the composition reports Synced=False carrying the refusal verbatim.
Luca reads it on the composition's own page, raises the limit in the same form he filled, and the
composition goes Synced, then Ready. Afterwards a colleague deletes the check-in VM by hand in the Google
Cloud console and Config Connector creates it again, as the event site declares it.

THE FAILURE IS REAL, NOT STAGED. Verified on 057 (Kubernetes v1.36.4-gke.1247000) with a SERVER-SIDE DRY
RUN — `kubectl apply --dry-run=server`, which creates nothing — that a Deployment with requests.cpu 500m
and limits.cpu 200m is rejected with, exactly:

    spec.template.spec.containers[0].resources.requests: Invalid value: "500m":
    must be less than or equal to cpu limit of 200m

APISERVER_REFUSAL below is the stable half of that sentence, and beats 4 and 8 gate on it twice: once
against the composition's own Synced condition read with kubectl (the fact), once against the Conditions
card on screen (the shot). Neither the message nor the recovery is simulated anywhere in this file.

SELECTORS VERIFIED LIVE on frontend 1.6.96 / portal 1.8.67, 2026-10-06, signed in read-only:
  /blueprints                       cards, each with a "Create" row action → /blueprints/{ns}/{name}/new
                                    (listy blueprints-grid), search box "Search blueprints by name or
                                    description…", 3 pages of cards — so the search is not optional
  /blueprints/{ns}/{name}/new       heading "Create composition"; required "Name" and "Composition
                                    namespace" (a Select, enum of namespaces the caller may create in);
                                    everything the blueprint does not mark required sits folded under
                                    "Advanced · N settings"; buttons "Save draft", "Cancel", "Review →",
                                    then on the review step "← Back to edit" and "Create composition"
                                    (form blueprint-create, widgets/Form/Form.tsx)
  the create confirm                blast-radius modal, okText "Confirm create" (POST → VERB_INTENT.create)
  after Create                      the form navigates to /compositions/{ns}/{name}
                                    (blueprint-create's onSuccessNavigateTo)
  /compositions/{ns}/{name}         header tag Ready | NotReady | Degraded | Unhealthy | Unknown; actions
                                    Blueprint · Diagnose · Sync · Pause · Edit · Delete; a card titled
                                    CONDITIONS whose .ant-list-item per condition reads
                                    "<type>\\n<reason · message>\\n<True|False>"
                                    (card-composition-detail-health → list-composition-detail-conditions)
  Edit                              opens a RIGHT DRAWER (.ant-drawer-open, role=dialog) titled "Edit
                                    composition", holding the blueprint's own values.schema.json
                                    prefilled from the composition's spec, with "Reset" and "Save changes"
                                    (button composition-detail-edit → form composition-edit)
  the save confirm                  blast-radius modal, title "Confirm write", okText "Confirm update"

NOT VERIFIABLE TODAY, and marked at every use as UNVERIFIED with a t.gate so a rehearsal fails loudly:
  • The EventSite blueprint does not exist on 057 — chapter 2 creates it. So its CompositionDefinition,
    its CRD (eventsites.composition.krateo.io), the field names in its create form, and the names of the
    objects it provisions are all unknown. FIELD_* below are the storyboard's names; preflight refuses to
    run until the definition and the CRD are both served, and every field is fetched through field(),
    which gates rather than silently skipping.
  • The CPU request and limit are almost certainly NOT required by the schema, so they sit under
    "Advanced · N settings" in the create form and inside a collapsible group in the Edit drawer. The
    recorder opens every collapsed section before looking for a field, which is how a form this deep is
    driven at all — but the exact group titles come from chapter 2's schema and are unknown.
  • (RESOLVED 2026-10-06, no longer unverified.) Chapter 3's page IS installed: krateo-system/event-health
    (kind EventHealth, instance event-health), route /event-health — NOT /event-sites, which was renamed
    because it collided with the blueprint's own plural `eventsites`. Its health words "Failing" /
    "Ready" / "Progressing" are the RESTAction event-health-health's own jq, read off the cluster. What
    is NOT resolved is who may look at it: that RESTAction lists eventsites CLUSTER-WIDE, and luca may
    not (preflight gates this).
  • Whether core-provider copies the apiserver's sentence into the composition's Synced message at all.
    It should — the message is helm's install error, which wraps the apiserver's — but no composition on
    057 has ever been Synced=False, so this is reasoning, not a reading. It is the single likeliest
    thing to kill this take, and beat 4 gates on it first against the cluster.

BEATS 10 AND 11 CANNOT BE DRIVEN BY THIS RECORDER, and are not pretended to be. Deleting the check-in VM
happens in the Google Cloud console: a different origin, a different sign-in, no persona profile, and
nothing a Playwright context pointed at portal.krateo.dev can reach. So chapter 4 is filmed in TWO
SEGMENTS, which is also what the storyboard's "(cut, real wait captioned)" asks for:

  segment 1 (default)        beats 0 to 9 — order, refusal, fix, green, the page.
  — off camera —             a person deletes spring-summit-checkin in the Google Cloud console. The
                             console is filmed separately (screen capture) or left as a caption card;
                             either way this recorder neither performs nor simulates it.
  segment 2 (--from-restore) beats 10 and 11 — opens by PROVING, read-only, that the VM really is gone
                             (`gcloud compute instances describe` returning not-found: the gate for
                             "VM gone in GCP" lives in GCP, not in the cluster — deleting the instance
                             by hand leaves the ComputeInstance CR standing), then holds on the
                             composition's page while Config Connector creates it again, captioning the
                             real wait, and gates on gcloud seeing it back with the declared machine type.

  The VM is never named by guesswork: segment 2 finds the ComputeInstance by the labels core-provider
  stamps on every managed child (krateo.io/composition-name / -namespace, verified on 057) and reads its
  zone and resourceID off the CR. The storyboard's name "spring-summit-checkin" is only checked against
  what is really there, and a mismatch is reported, not failed.

Usage: python3 rec_ch4.py OUT_DIR --name spring-summit [--from-restore]
       (env NO_VIDEO=1 to rehearse, HEADED=1 to watch, CAPTIONS=off, FRONTEND, NAMESPACE, BLUEPRINT,
        PLURAL, IMAGE, PROJECT)
"""
import json
import os
import re
import subprocess
import sys
import time

import chart_contract as cc
import rec_fixtures as fx
import rec_common as rc

FROM_RESTORE = "--from-restore" in sys.argv
if FROM_RESTORE:
    sys.argv.remove("--from-restore")
A = rc.args("ch4-take")
NAME = A.name                                                   # the composition: spring-summit
NAMESPACE = os.environ.get("NAMESPACE", "demo-system")
BLUEPRINT = os.environ.get("BLUEPRINT", "event-site")           # chapter 2's blueprint
BLUEPRINT_NS = os.environ.get("BLUEPRINT_NS", NAMESPACE)        # where chapter 2 installed the definition
PAGE = os.environ.get("PAGE", "event-health")                   # chapter 3's page → nav-path /event-health
FRONTEND = os.environ.get("FRONTEND", "1.8.0")
if not os.environ.get("PROJECT"):
    sys.exit("set PROJECT to the GCP project the VM is built in")
PROJECT = os.environ["PROJECT"]
IMAGE = os.environ.get("IMAGE", "ghcr.io/krateo-blueprints/event-site-app:0.1.0")
SURVEY_TITLE = os.environ.get("SURVEY_TITLE", "Spring Summit feedback")
# The kind chapter 2 derives from the blueprint name (event-site → EventSite → eventsites), and the group
# every composition claim is served under. Guessed from the name, so preflight REFUSES to run until the
# CRD is really served — a wrong plural then costs a preflight, not a take.
PLURAL = os.environ.get("PLURAL", BLUEPRINT.replace("-", "") + "s")
# The feedback Form's API group, chapter 2's. Used only to read the rendered Form back as a marker that
# the republished chart is the one that ran.
FORM_GROUP = os.environ.get("FORM_GROUP", "acmefeedback.example.io")
GROUP = os.environ.get("GROUP", "composition.krateo.io")
CR = f"{PLURAL}.{GROUP}"

# The wrong pair, from the old ticket, and the one value that fixes it.
CPU_REQUEST = "500m"
CPU_LIMIT_BAD = "200m"
CPU_LIMIT_GOOD = "1"
# The stable half of the apiserver's own sentence. Read off 057 (Kubernetes v1.36.4-gke.1247000) with
# `kubectl apply --dry-run=server`, which validates and creates nothing:
#   The Deployment "…" is invalid: spec.template.spec.containers[0].resources.requests:
#   Invalid value: "500m": must be less than or equal to cpu limit of 200m
# The limit is spliced in so the gate fails if the form was filled with a different number than the
# caption claims — the one way a take can look right and be wrong.
APISERVER_REFUSAL = f"must be less than or equal to cpu limit of {CPU_LIMIT_BAD}"

# The create form's field names, from the storyboard. UNVERIFIED — chapter 2 writes the schema these come
# from. field() gates on each, so a rehearsal names the one that moved instead of filming an empty box.
FIELD_IMAGE = os.environ.get("FIELD_IMAGE", "image")
FIELD_SURVEY = os.environ.get("FIELD_SURVEY", "survey title")
FIELD_CPU_REQUEST = os.environ.get("FIELD_CPU_REQUEST", "cpu request")
FIELD_CPU_LIMIT = os.environ.get("FIELD_CPU_LIMIT", "cpu limit")
# The create form's section rail: one button per object in the schema. The cpu pair is NOT at the top
# level — it is under `resources`, which is its own section with its own Advanced panel.
SECTION_TOP = os.environ.get("SECTION_TOP", "Top-level values")
SECTION_RESOURCES = os.environ.get("SECTION_RESOURCES", "resources")


# --- read-only cluster and cloud reads -----------------------------------------------------------
# rc.kget already passes an explicit kubeconfig AND context (rec_common.KUBECTL); nothing here runs
# against an ambient one, and nothing here writes.

def composition_condition(ctype):
    """One condition of the composition, as {status, reason, message} — or None when it has none yet."""
    out = rc.kget("-n", NAMESPACE, "get", CR, NAME, "-o", "json")
    conds = (json.loads(out).get("status") or {}).get("conditions") or []
    for c in conds:
        if c.get("type") == ctype:
            return {"status": c.get("status", ""), "reason": c.get("reason", ""), "message": c.get("message", "")}
    return None


def composition_exists():
    r = subprocess.run(rc.KUBECTL + ["-n", NAMESPACE, "get", CR, NAME, "-o", "name"],
                       capture_output=True, text=True, timeout=60)
    if r.returncode == 0:
        return True
    if "NotFound" in (r.stdout + r.stderr) or "not found" in (r.stdout + r.stderr):
        return False
    raise SystemExit(f"cannot tell whether {CR}/{NAME} exists: {(r.stdout + r.stderr).strip()}")


def checkin_vm():
    """The ComputeInstance this composition manages, found by the labels core-provider stamps on every
    managed child (verified on 057 against kagent's children) — never by guessing the name."""
    out = rc.kget("-n", NAMESPACE, "get", "computeinstances.compute.cnrm.cloud.google.com",
                  "-l", f"krateo.io/composition-name={NAME},krateo.io/composition-namespace={NAMESPACE}",
                  "-o", "json")
    items = json.loads(out).get("items") or []
    if len(items) != 1:
        raise SystemExit(f"GATE FAILED: expected exactly 1 ComputeInstance managed by {NAME} in "
                         f"{NAMESPACE}, found {len(items)}: {[i['metadata']['name'] for i in items]}")
    cr = items[0]
    k8s_name = cr["metadata"]["name"]
    return {
        "cr": k8s_name,
        # resourceID is what the VM is actually called in GCP; it defaults to metadata.name.
        "gcp": cr.get("spec", {}).get("resourceID") or k8s_name,
        "zone": cr.get("spec", {}).get("zone", ""),
        "machineType": cr.get("spec", {}).get("machineType", ""),
    }


def gce_instance(name, zone):
    """The VM in Google Cloud, or None when it is not there. Read-only `gcloud compute instances
    describe`; anything that is neither a clean read nor a clean not-found is loud, because a check that
    could not run proves nothing."""
    r = subprocess.run(["gcloud", "compute", "instances", "describe", name, "--zone", zone,
                        "--project", PROJECT, "--format", "json"],
                       capture_output=True, text=True, timeout=120)
    if r.returncode == 0:
        return json.loads(r.stdout)
    blob = r.stdout + r.stderr
    if "was not found" in blob or "404" in blob:
        return None
    raise SystemExit(f"cannot read the VM {name} in {zone}: {blob.strip()}")


# --- the published chart, and the page's own read -------------------------------------------------
# Both are read-only, and both answer a question that otherwise only surfaces after the composition has
# been created and 600 s of footage has been shot.

def chart_ref():
    """The chart the CompositionDefinition installs: (url, version), from its own spec."""
    spec = json.loads(rc.kget("-n", BLUEPRINT_NS, "get", "compositiondefinition", BLUEPRINT,
                              "-o", "json")).get("spec") or {}
    ch = spec.get("chart") or {}
    return ch.get("url", ""), ch.get("version", "")


def resolved_gcp_project(chart_dir):
    """The project Config Connector will really target for THIS chart's ComputeInstance, read back from
    the KCC mutating webhook with a SERVER-SIDE DRY RUN — which validates and creates nothing.

    WHY THIS GATE EXISTS, and it cost a take. ComputeInstance has no spec.projectRef, so in `cluster` mode
    KCC resolves the project from, in order: the resource's own cnrm.cloud.google.com/project-id
    annotation, then the NAMESPACE's, then — and this is the trap — the NAMESPACE NAME. event-site:0.1.0's
    templates/computeinstance.yaml declares no annotation (krateo-blueprints/event-site#3), so on
    2026-10-06 the VM was created against `projects/demo-system`, GCP answered 404, the ComputeInstance
    stuck at Ready=False/UpdateFailed, the chart's krateo:gate never opened, the Deployment was never
    submitted, and beat 4 waited out 604 s for an apiserver refusal that could not happen. demo-system now
    carries the annotation, which fixes NEW instances only.

    IT ASSERTS THE POSITIVE ARTEFACT: the project the webhook actually returns. It does not check that
    nothing errored, and it does not read the two healthy MeetupSite VMs as a precedent — meetup-site:0.3.0
    sets the annotation IN ITS OWN TEMPLATE from .Values.gcpProject, so those two would read the right
    project with or without the namespace default and prove nothing about this chart.

    It dry-runs the chart's OWN rendered ComputeInstance rather than a synthetic one, so it stays correct
    once #3 lands and the annotation comes from the template instead of the namespace."""
    # Match the `# Source:` marker, not `kind: ComputeInstance`: architecture.yaml embeds the graph
    # descriptor as a literal string containing both that kind and the template path, so a naive search
    # finds the descriptor instead of the object. Same trap chart_contract._assert_ungated documents.
    name = cc.chart_name(chart_dir)
    marker = f"# Source: {name}/templates/computeinstance.yaml"
    docs = [d for d in cc.render(chart_dir, name="ch4-preflight", namespace=NAMESPACE).split("---")
            if marker in d]
    if len(docs) != 1:
        raise SystemExit(
            f"PREFLIGHT: {name} rendered {len(docs)} documents from templates/computeinstance.yaml, "
            "expected exactly 1. This chapter's segment 2 films that VM being deleted and rebuilt, and "
            "the krateo:gate on its Deployment waits for it, so the chart must render one.")
    # The document goes through verbatim: the release name above ("ch4-preflight") already keeps the
    # rendered object's name clear of every real composition's, so nothing is rewritten here.
    # --dry-run=server runs the admission webhooks and persists NOTHING.
    r = subprocess.run(rc.KUBECTL + ["apply", "--dry-run=server", "-f", "-", "-o", "json"],
                       input=docs[0], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise SystemExit(
            f"PREFLIGHT: the server-side dry run of {name}'s ComputeInstance in {NAMESPACE} was rejected "
            f"— {(r.stdout + r.stderr).strip()[:400]}. The VM this chapter's gate waits for cannot be "
            "admitted, so the Deployment would never be submitted and the refusal never filmed.")
    ann = (json.loads(r.stdout).get("metadata") or {}).get("annotations") or {}
    return ann.get("cnrm.cloud.google.com/project-id", "")


def preflight():
    # THE CAPTURE MODE, FIRST AND CHEAPEST. This chapter ships in English AND Italian, so the burn is done
    # once per language from ONE clean capture (burn_captions.py over cues.json). CAPTIONS defaults to
    # "on" (rec_common.py:60), which paints the live caption bar INTO the recording — and that is
    # unrecoverable downstream: the bar is in the source webm, not in the cut, so re-cutting cannot remove
    # it and burning Italian over it stacks two bars into overlapping glyphs.
    #
    # It cost the 2026-10-07 take that passed 61 gates and failed none. Every gate in this file asks
    # whether the PRODUCT behaved, and not one of them can see the capture mode — so a take can be
    # perfect and still be unusable, which is the most expensive failure there is because everything
    # says yes. Measured by it-reslate on that take: teal coverage of the caption strip 25–37% across
    # five sample points, against 0.00% on chapter 4-B's clean cut.
    #
    # Asserted POSITIVELY: the mode really is "off", so the source is clean and cues.json carries the
    # {cx, max} geometry the burner needs (Take.geom is only populated when CAPTIONS=off).
    # A rehearsal is exempt, because NO_VIDEO=1 produces nothing that can ship.
    if rc.CAPTIONS != "off" and not os.environ.get("NO_VIDEO"):
        raise SystemExit(
            f"PREFLIGHT: CAPTIONS={rc.CAPTIONS!r}, which burns the live caption bar into the recording. "
            "This chapter is burned per language from one clean capture, so the bar makes the take "
            "unusable and no re-cut can recover it — re-run with CAPTIONS=off. (Rehearse with NO_VIDEO=1 "
            "if you want the bar on screen.)")
    print(f"  ✓ CAPTIONS={rc.CAPTIONS} — clean source, cues.json carries the burn list and its geometry")
    rc.preflight_build(expect_frontend=FRONTEND, persona="luca")
    rc.kget("get", "namespace", NAMESPACE, "-o", "name")
    print(f"  ✓ the namespace {NAMESPACE} exists")
    # Chapter 2's blueprint, as a definition AND as a served kind. Both, because a CompositionDefinition
    # that is registered but not installed serves no CRD, and the create form would then have no schema.
    defs = rc.kget("-n", BLUEPRINT_NS, "get", "compositiondefinitions", "-o", "name").split()
    if f"compositiondefinition.core.krateo.io/{BLUEPRINT}" not in defs:
        raise SystemExit(f"PREFLIGHT: no CompositionDefinition {BLUEPRINT} in {BLUEPRINT_NS}. "
                         "Chapter 2 publishes and installs it — film chapter 2 first.")
    print(f"  ✓ the blueprint {BLUEPRINT} is installed in {BLUEPRINT_NS}")
    crds = rc.kget("get", "crd", "-o", "name").split()
    if f"customresourcedefinition.apiextensions.k8s.io/{CR}" not in crds:
        raise SystemExit(f"PREFLIGHT: the kind {CR} is not served. Either chapter 2's blueprint derives a "
                         f"different plural than {PLURAL!r} (set PLURAL=…), or its definition has not "
                         "finished installing. Do not film on a guess.")
    print(f"  ✓ {CR} is served — the kind the form will create")
    # A SERVED KIND IS NOT ENOUGH. blueprint-formdef short-circuits unless the CompositionDefinition's
    # status carries apiVersion, kind AND resource: with any of them empty it returns a schema with a
    # title and no properties, and Form.tsx renders a Result instead of a form — no Name, no Advanced, no
    # Create. On 057 (2026-10-06) the CRD was served while status was empty, so every check above passed
    # and the take died at the first field(). The cause is snowplow#504: the CD cannot reconcile, so it
    # never populates status.
    st = {k: rc.kget("-n", BLUEPRINT_NS, "get", "compositiondefinition", BLUEPRINT,
                     "-o", f"jsonpath={{.status.{k}}}").strip() for k in ("apiVersion", "kind", "resource")}
    missing = [k for k, v in st.items() if not v]
    if missing:
        raise SystemExit(
            f"PREFLIGHT: {BLUEPRINT}'s CompositionDefinition has empty status {missing} ({st}). The create "
            "form will render 'This blueprint is still being registered' and no fields at all. This is "
            "snowplow#504 — the status-projection read-set cannot be enumerated, so the CD never "
            "reconciles. Do not film until it is Ready.")
    print(f"  ✓ its status is populated ({st['kind']}, {st['resource']}) — the form will have a schema")

    # THE SCHEMA CARRIES THE FIELDS THIS CHAPTER TYPES INTO. The CRD's own schema is core-provider's
    # rendering of the blueprint's values.schema.json, so a renamed or moved field shows up here — one
    # kubectl read — instead of fifteen seconds into the take at a field() that finds nothing. (The CRD
    # keeps `description` but drops `title`, and the FORM labels come from `title`, so this gates the
    # spec PATHS; field() still gates each label on screen.)
    props = (((json.loads(rc.kget("get", "crd", CR, "-o", "json"))
               .get("spec") or {}).get("versions") or [{}])[0]
             .get("schema", {}).get("openAPIV3Schema", {})
             .get("properties", {}).get("spec", {}).get("properties") or {})
    res = (props.get("resources") or {}).get("properties") or {}
    want = {"image": "image" in props, "surveyTitle": "surveyTitle" in props,
            "resources.cpuRequest": "cpuRequest" in res, "resources.cpuLimit": "cpuLimit" in res}
    absent = [k for k, ok in want.items() if not ok]
    if absent:
        raise SystemExit(f"PREFLIGHT: {CR}'s schema has no {absent} (it offers spec: {sorted(props)}, "
                         f"spec.resources: {sorted(res)}). Chapter 2's blueprint renamed them; set "
                         "FIELD_* to the new labels rather than filming into an empty box.")
    print(f"  ✓ the schema carries image, surveyTitle and the cpu pair (spec: {sorted(props)})")

    # THE CHART MUST ACTUALLY CONSUME ITS OWN SCHEMA. Nothing above implies it, and this is the gate
    # chapter 2 never had: a blueprint can declare cpuRequest/cpuLimit in its values.schema.json — so the
    # CRD serves them and the create form offers them, which is all chapter 2 checked — while its
    # Deployment template references neither. The apiserver then has nothing to refuse, the composition
    # goes Synced=True, and beat 4 waits out its full 600 s before failing. event-site:0.1.0 is exactly
    # that chart (2026-10-06: it renders byte-identically with all six values set and with none).
    #
    # Checked with the RENDER, not just a grep: chart_contract renders the chart twice, with the cpu pair
    # this chapter types and without it, and the two must differ. A template can name a value and still
    # discard it; only the render settles it.
    url, ver = chart_ref()
    if not (url and ver):
        raise SystemExit(f"PREFLIGHT: {BLUEPRINT}'s CompositionDefinition names no chart url/version "
                         f"(got {url!r} {ver!r}) — nothing to check the refusal against.")
    cc.assert_consumes(url, ver,
                       ["image", "surveyTitle", "resources.cpuRequest", "resources.cpuLimit"],
                       values={"image": IMAGE, "surveyTitle": SURVEY_TITLE,
                               "resources": {"cpuRequest": CPU_REQUEST, "cpuLimit": CPU_LIMIT_BAD}},
                       what="chapter 4 (it types a cpu request above the cpu limit and films the refusal)")
    # The check-in VM's boot image must exist in GCP. Segment 2's whole subject is that VM being deleted
    # and rebuilt, and a chart naming a retired image family installs clean and then never reconciles —
    # the failure surfaces at the end of a wait, in a chapter about something else.
    chart_dir = cc.pull(url, ver)
    cc.assert_boot_images_resolve(chart_dir)

    # THE PROJECT THE VM WILL BE BUILT IN. Read off the KCC webhook, not assumed — see
    # resolved_gcp_project. Everything downstream of the VM in this chapter hangs off it: the krateo:gate
    # on the Deployment waits for ComputeInstance Ready=True, and the refusal beat 4 films is the
    # apiserver's answer to that Deployment. A wrong project means no VM, no gate, no Deployment, and no
    # refusal to shoot.
    proj = resolved_gcp_project(chart_dir)
    if not proj:
        raise SystemExit(
            f"PREFLIGHT: Config Connector resolved NO project for {BLUEPRINT}'s ComputeInstance in "
            f"{NAMESPACE}. Annotate the namespace with cnrm.cloud.google.com/project-id, or fix "
            "krateo-blueprints/event-site#3 so the chart declares one.")
    if proj == NAMESPACE:
        raise SystemExit(
            f"PREFLIGHT: Config Connector resolved the project {proj!r} for {BLUEPRINT}'s ComputeInstance "
            f"— that is the NAMESPACE NAME, i.e. the annotation is missing at both the resource and the "
            f"namespace level and KCC has fallen back to the namespace. GCP will answer 404 for "
            f"projects/{proj}, the VM will stick at Ready=False/UpdateFailed, the Deployment will never be "
            "submitted and beat 4 will wait out its full 600 s for a refusal that cannot happen. This is "
            "exactly what wasted the 2026-10-06 take.")
    if proj != PROJECT:
        raise SystemExit(
            f"PREFLIGHT: Config Connector resolved the project {proj!r}, but this chapter reads the VM "
            f"back out of {PROJECT!r} (segment 2 runs `gcloud compute instances describe` there). Set "
            f"PROJECT={proj} if that is the right one, or fix the annotation — do not film across two "
            "projects.")
    print(f"  ✓ the VM will be built in {proj} (KCC webhook, server-side dry run — nothing created)")

    # THE FIXTURES, orthogonal to the contract check above (ch4b-record's module, reused not forked):
    # the contract asks whether a value a person types CAN reach a rendered object; these ask whether the
    # things the chart needs exist at all — every configurationRef resolves to a real Configuration, every
    # image it deploys is in its registry, and every krateo:gate dependency has a Ready instance. A take
    # that passes the contract and fails these creates a composition on camera that never goes Ready.
    # first_run_ok: this chapter CREATES the first EventSite on the cluster, so the Form its chart renders
    # cannot already have reached Ready — the precedent check_gate asks for can only be made by this
    # take. ch4b-record's parameter is for exactly that case, and it is passed ONLY because every
    # precondition that CAN be verified ahead of time is green above: the chart consumes its values, the
    # FormConfiguration the Form references exists, the image exists, the boot image resolves. The take
    # still gates on the real conditions mid-flight, so the cost of being wrong is a wasted composition
    # and a VM, not a false frame.
    fx.preflight_fixtures(BLUEPRINT, BLUEPRINT_NS, NAMESPACE, extra_images=(IMAGE,), first_run_ok=True)

    # THE PAGE'S OWN READ, as the person who will be filmed looking at it. Beats 5 and 9 open /{PAGE},
    # and chapter 3 scopes its RESTAction to ONE NAMESPACE —
    #   GET /apis/composition.krateo.io/v0-1-0/namespaces/demo-system/eventsites
    # — running as the caller. So what the filming persona needs is `list` IN THAT NAMESPACE, which devs
    # already have; a cluster-wide list is neither needed nor granted.
    #
    # THIS GATE USED TO ASK FOR --all-namespaces, because the page's first RESTAction read the kind
    # cluster-wide and neither luca nor sara may do that. Namespace-scoping the page was chosen over
    # granting the RBAC, precisely so the two of them stay themselves on camera — so the old gate would
    # now refuse a page that works perfectly. Inverted with the page, in the same change.
    who = subprocess.run(rc.KUBECTL + ["auth", "can-i", "list", CR, "-n", NAMESPACE,
                                       "--as", "luca", "--as-group", "devs"],
                         capture_output=True, text=True, timeout=60)
    if who.stdout.strip() != "yes":
        raise SystemExit(
            f"PREFLIGHT: luca may not list {CR} in {NAMESPACE} (kubectl auth can-i --as luca --as-group "
            f"devs list {CR} -n {NAMESPACE} → {who.stdout.strip()!r}), and /{PAGE}'s RESTAction reads "
            "that namespace as the caller. Filmed as luca the page draws an EMPTY table and beats 5 and "
            "9 fail. Fix the Role, not the gate.")
    print(f"  ✓ luca may list {CR} in {NAMESPACE} — /{PAGE} will have rows for him")

    if FROM_RESTORE:
        if not composition_exists():
            raise SystemExit(f"PREFLIGHT: --from-restore films the VM beats of an event site that already "
                             f"exists, and {CR}/{NAME} is not in {NAMESPACE}. Run segment 1 first.")
        print(f"  ✓ {NAME} exists in {NAMESPACE} — segment 2 opens on it")
        return
    if composition_exists():
        raise SystemExit(f"NAME TAKEN: {CR}/{NAME} already exists in {NAMESPACE}. Pick a fresh name, or "
                         "clean the earlier take up first — this take films the FIRST order.")
    print(f"  ✓ {NAME} is fresh: no {CR} by that name in {NAMESPACE}")


preflight()

# PREFLIGHT_ONLY=1 answers "can this be filmed?" and stops, before the browser opens and before anything
# is created. Added 2026-10-07, on rec_ch5_v2.py's pattern, because this file had no such stop: every
# check above runs at IMPORT time and `rc.run(...)` at the bottom runs unconditionally, so invoking this
# recorder to "see whether it is ready" IS the take. ch5b-record lost a fixture to exactly that on
# 2026-10-06. Here the cost is higher than a wasted mp4: the take CREATES spring-summit on camera and its
# preflight refuses to run while that name is taken, so a stray invocation both burns the take and leaves
# the composition behind that makes the next attempt refuse.
if os.environ.get("PREFLIGHT_ONLY"):
    print("PREFLIGHT ONLY: every gate above passed; the take was not started and nothing was created.")
    raise SystemExit(0)


# --- the gestures ---------------------------------------------------------------------------------
# pick() and confirm() are rec_ch1.py's, COPIED rather than imported.
#
# rec_ch2.py USED to import them (`from rec_ch1 import pick, confirm`); that import was a trap, and was
# removed on 2026-10-06. rec_ch1.py has
# no `if __name__ == "__main__"` guard, so importing it runs `rc.args("ch1-take")` against THIS script's
# argv (which carries --from-restore, a flag chapter 1's parser rejects), then rc.preflight, and then
# `rc.run(...)` — chapter 1's whole take, browser and all, from inside chapter 4. Copying twelve lines is
# the smaller evil; the import in rec_ch2.take_from_install() is a real bug and is reported separately.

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


def confirm(t, label, commit=True):
    """The blast-radius confirm every write goes through: it names the resource, cluster, namespace and
    shows the YAML before anything is written."""
    # Pick the dialog BY ITS CONFIRM BUTTON, not by being last. At beat 7 the Edit drawer is also
    # role=dialog, and if antd does not put the modal last in DOM order, `.last` inspects the drawer and
    # the gate fails on a confirm that opened perfectly.
    dlg = t.pg.get_by_role("dialog").filter(
        # NO \b, even though it is only finding the dialog: an accessible name is computed by
        # CONCATENATING child text, and a button rendered as <span>Confirm</span><span>create</span>
        # computes as "Confirmcreate" with no boundary to anchor on. ^-anchored is enough — nothing else
        # on this page starts with "Confirm". (Track B lost takes to the same trap in field() and
        # condition_row(), 2026-10-06.)
        has=t.pg.get_by_role("button", name=re.compile(r"^Confirm"))).last
    if not t.wait_for(lambda: dlg.count() >= 1 and dlg.is_visible(), 60):
        seen = [d.inner_text()[:60].replace("\n", " | ") for d in t.pg.get_by_role("dialog").all()]
        print(f"  no dialog carries a Confirm button; {len(seen)} dialog(s) open: {seen}", flush=True)
    t.gate(dlg.count() >= 1 and dlg.is_visible(), f"the confirm opened ({label})")
    t.caption("The blast radius: what is written, where, before it is written.")
    t.beat(3500, "blast radius")
    print("  CONFIRM:", dlg.inner_text()[:300].replace("\n", " | "))
    btn = dlg.get_by_role("button", name=re.compile(rf"^{label}")).first
    if not btn.count():
        # The confirm's verb belongs to the product — Register, Create and Publish word it differently,
        # and on 1.6.97 an Install confirm reads "Confirm 2 writes".
        btn = dlg.get_by_role("button", name=re.compile(r"^Confirm(\s|$)")).first
        t.gate(btn.count() >= 1, f"the confirm has a Confirm button (expected {label!r})")
    if not commit:
        # A DRY RUN MUST NOT WRITE. This used to click unconditionally and let the CALLER check
        # stop_before_publish afterwards — i.e. after the composition had already been created. And
        # rec_common.args() REQUIRES --stop-before-publish for any dry-* name, so the only invocation it
        # allowed was the one that wrote. Hover it for the camera and decline, the way rec_common.publish
        # does (glide(ok, click=False)).
        t.glide(btn, click=False)
        t.beat(2000, "DRY RUN — stopped before the confirm")
        print("  ■ dry run: hovered the confirm and did not press it")
        return False
    t.glide(btn)
    t.beat(1500, "confirmed")
    return True


def unfold(t, root=None):
    """Open every collapsed section in the form, including a nested object's own panel.

    WHY IT IS WRITTEN THIS WAY. The first version did `glide(heads.first)` and `break` on any exception.
    On 2026-10-06 that cost a take: `[aria-expanded=false]` matched a panel that was in the DOM but NOT
    VISIBLE, `scroll_into_view_if_needed` burned its full 30 s default, the except printed and broke —
    so only ONE panel opened. "Advanced" opened, `image` and `survey title` filled, and then `cpu request`
    was FOUND (it is in the DOM) while its input stayed invisible inside the still-closed `resources`
    panel. The take died on the next scroll, 30 s later, with a message about scrolling rather than about
    a fold. (Track B hit the same shape and fixed it in the panel selector; this is the same bug from the
    other end.)

    Three changes, each aimed at that:
      · only VISIBLE heads are candidates — an invisible one can never be clicked, so it is not tried;
      · short explicit timeouts, so a bad candidate costs 4 s and not 30;
      · a head that will not open is SKIPPED and the next tried, rather than ending the whole unfold —
        the fold that matters may be the second one, which is exactly what happened here.
    It stops when no visible closed panel will open, so it cannot spin."""
    scope = root or t.pg
    sel = (".ant-collapse-header[aria-expanded=false], "
           "[aria-expanded=false]:not([role=combobox]):not(.ant-select-selector)")
    opened = skipped = 0
    for _ in range(12):  # a panel may reveal another
        heads = scope.locator(sel)
        cands = []
        for i in range(min(heads.count(), 20)):
            h = heads.nth(i)
            try:
                if h.is_visible():
                    cands.append(h)
            except Exception:
                pass
        if not cands:
            break
        progressed = False
        for h in cands:
            try:
                h.scroll_into_view_if_needed(timeout=4000)
                h.click(timeout=4000)
                opened += 1
                progressed = True
                t.pg.wait_for_timeout(400)
                break
            except Exception as e:
                skipped += 1
                print(f"  unfold: a panel would not open ({type(e).__name__}), trying the next",
                      flush=True)
                continue
        if not progressed:
            break
    # NEVER A BARE ESCAPE. This was an unconditional `t.pg.keyboard.press("Escape")` "in case anything
    # opened a popup on the way", and inside the Edit DRAWER that one keystroke CLOSES THE DRAWER — antd
    # Drawer dismisses on Escape. It cost the 2026-10-07 take: unfold opened "Advanced · 4 settings",
    # pressed Escape, and the very next `field(t, FIELD_CPU_LIMIT, scope=drawer)` searched a drawer that
    # no longer existed and failed "the form has a field “cpu limit”" with 0 matches — reading exactly
    # like a missing field, which is the one thing this recorder must never confuse. (Measured on 057:
    # before Escape, .ant-form-item inside the drawer = 9 and the cpu limit item = 1; after it, 0 and 0.
    # The field was there the whole time, one level down under `resources`, and already on screen.)
    # Dismiss only a popup that is REALLY open, so no popup means no keystroke and the drawer survives.
    popup = t.pg.locator(".ant-select-dropdown:visible, .ant-picker-dropdown:visible")
    if popup.count():
        t.pg.keyboard.press("Escape")
    print(f"  unfold: {opened} panel(s) opened, {skipped} skipped", flush=True)
    if opened:
        t.beat(1200, f"{opened} section(s) opened")
    return opened


def section(t, name):
    """Switch the create form to one of its sections. ch4b-record's helper, COPIED rather than imported
    for the same reason pick() and confirm() are: importing a recorder runs its take.

    1.6.97 splits the create form into SECTIONS — a left rail of <button>s, one per object in the schema
    ("Top-level values", "resources") — with only the active section's items visible and every item in the
    DOM throughout. That is what made `cpu request` look like a field unfold() had missed: it is not in a
    panel that failed to open, it is in a section the take never entered, so its panel was never a
    candidate. `image` and `surveyTitle` are top-level and filled fine; the cpu pair lives under
    `resources`. Each section has its own Advanced panel — "Advanced · 5 settings" at the top level,
    "Advanced · 4 settings" for resources — so unfold() runs again after every switch."""
    btn = t.pg.get_by_role("button", name=re.compile(rf"^{re.escape(name)}$", re.I)).first
    t.gate(t.wait_for(lambda: btn.count() >= 1, 15), f"the form has a “{name}” section")
    t.glide(btn)
    t.pg.wait_for_timeout(900)


def field(t, label, scope=None):
    """The form item whose label starts with `label` — gated, because a field that is not there is the
    one thing this recorder must never film around.

    Matched on the label's leading text: the portal renders each label as "<name> *<description>" (read
    off /blueprints/krateo-system/aws-rds-stack/new on 1.6.96), so an exact match never fits."""
    pg = scope or t.pg
    # NO \b. SchemaFields.tsx renders the label as <name> + " *" when REQUIRED + <description>, with no
    # separator — so a required field gets its boundary from the " *" and matches, while an OPTIONAL one
    # reads "imageThe container image…" and matches nothing. Every field this chapter types into is
    # optional (they sit under Advanced), so \b failed exactly where it mattered (057, 2026-10-06).
    # The has= locator is rooted at t.pg, NOT at `pg`. Playwright re-roots a has= locator at each outer
    # match, so when `pg` is the Edit drawer the inner selector reads "the drawer, inside this
    # .ant-form-item" — which never exists, and the scoped call matched 0 every time while the unscoped
    # one matched 1 (057, 2026-10-06). Scope the OUTER, root the INNER at the page.
    item = pg.locator(".ant-form-item").filter(
        has=t.pg.locator(".ant-form-item-label", has_text=re.compile(rf"^\s*{re.escape(label)}", re.I))).first
    t.gate(t.wait_for(lambda: item.count() >= 1, 15),
           f"the form has a field “{label}”")
    # IN THE DOM IS NOT ON SCREEN. Every form item exists in the DOM whether or not its panel is open, so
    # a found field can still be unreachable — and typing into it then burns scroll_into_view's full 30 s
    # and dies with a message about scrolling, which tells the next person nothing about folds. Gate it
    # here, where the cause is still legible. (This is what killed the first chapter 4-A take: `cpu
    # request` was found inside a `resources` panel unfold had not opened.)
    t.gate(t.wait_for(lambda: item.locator("input").first.is_visible(), 10),
           f"the field “{label}” is on screen, not just in the DOM — if this fails its panel is still "
           "collapsed and unfold() did not reach it")
    return item


def conditions_card(t):
    """The CONDITIONS card on composition detail (card-composition-detail-health)."""
    return t.pg.locator(".ant-card").filter(has_text=re.compile(r"^\s*CONDITIONS", re.I)).first


def condition_row(t, ctype):
    """One condition's row in that card. Verified shape on 1.6.96:
       "<type>\\n<reason · message>\\n<True|False>" — primaryText, subPrimaryText, status tag."""
    # NO \b. Playwright matches the element's CONCATENATED text, with nothing between child elements, so
    # a row reads "SyncedReconcileError · must be less than…False" — there is no word boundary after the
    # type. With \b this matched zero rows on every composition on the cluster (057, 2026-10-06).
    return conditions_card(t).locator(".ant-list-item").filter(
        has_text=re.compile(rf"^{re.escape(ctype)}")).first


def wait_captioned(t, predicate, what, say, max_s=900, every_ms=5000):
    """Hold until `predicate` is true, then say on screen how long it really took. The wait is marked so
    the mp4 shortens it (rc.cut_waits); the caption states the real time either way, so nothing is hidden."""
    t_from = time.time()
    ok = t.wait_for(predicate, max_s, every_ms)
    secs = time.time() - t_from
    t.gate(ok, f"{what} (waited {secs:.0f}s)")
    if secs > 20:
        t.marks.setdefault("waits", []).append((t_from, time.time()))
    t.caption(say.format(m=int(secs // 60), s=int(secs % 60)))
    return secs


# --- segment 1: beats 0 to 9 -------------------------------------------------------------------

def take(t):
    if FROM_RESTORE:
        return take_from_restore(t)
    pg = t.pg
    print(f"composition: {NAME}  namespace: {NAMESPACE}  blueprint: {BLUEPRINT}  kind: {CR}")

    # 0. Cover + opening card.
    pg.goto(f"{rc.URL}/blueprints", wait_until="domcontentloaded")
    t.beat(6000, "Blueprints")
    rc.signed_in(t, "/blueprints", persona="luca")
    t.mark("open")
    toggle = pg.get_by_role("button", name="Autopilot").first
    if toggle.count() and toggle.get_attribute("aria-pressed") == "true":  # by hand: the rail stays shut
        toggle.click()
        pg.wait_for_timeout(800)
    t.caption("14:00, developer. Spring Summit opens tomorrow. No ticket this time.")
    t.beat(4500, "opening card")

    # 1. Blueprints → EventSite → Create.
    # The catalogue is paginated (3 pages on 057 as Marta), so the card is reached through the search box,
    # not by scrolling. As Luca the list is RBAC-filtered — he sees the blueprints he may create from —
    # which is exactly the fact the caption claims, so an empty list is a gate failure, not a retry.
    t.caption("Luca finds EventSite under Blueprints and orders one for Spring Summit. No ticket.")
    search = pg.get_by_placeholder("Search blueprints by name or description…")
    t.type_slow(search, BLUEPRINT, delay=55)
    cards = pg.locator(".ant-card").filter(has_text=BLUEPRINT)
    card = cards.first
    # Count on the SET, not on .first — a .first locator can never exceed 1, so `card.count() == 1`
    # asserted "at least one" while reading like "exactly one".
    t.gate(t.wait_for(lambda: cards.count() == 1, 30),
           f"Luca's Blueprints page offers {BLUEPRINT} (if not: he may not list it — check his RBAC)")
    t.beat(3000, "the blueprint card")
    t.glide(card.get_by_role("button", name="Create").first)
    pg.wait_for_url(re.compile(rf"/blueprints/[^/]+/{re.escape(BLUEPRINT)}/new"), timeout=30000)
    t.gate(t.wait_for(lambda: pg.get_by_role("heading", name="Create composition").count() == 1, 60),
           "the Create composition form opened")
    t.beat(2500, "create composition")

    # 2. Fill the form. Name and Composition namespace are the two the portal adds to every blueprint's
    # schema (blueprint-formdef, verified); the rest are chapter 2's and are each gated by field().
    t.caption(f"{NAME} in {NAMESPACE}. The sizes come from an old ticket.")
    def typed(label, value, delay=55):
        """Type it, then CHECK the control kept it.

        type_slow is fill("") + press_sequentially, which commits nothing on a Select and silently drops a
        unit on an InputNumber ("500m" -> 500). The one failure this chapter is ABOUT is a cpu pair, so a
        mangled value would film as a different refusal and only surface 600 s later, after the
        composition had been created. Read it back here instead."""
        inp = field(t, label).locator("input").first
        t.type_slow(inp, value, delay=delay)
        got = (inp.input_value() or "").strip()
        if got != value:
            print(f"  field {label!r} holds {got!r}, not {value!r} — the control is not a plain text input",
                  flush=True)
        t.gate(got == value, f"the field “{label}” holds {value!r} (it holds {got!r})")

    typed("Name", NAME)
    pick(pg, field(t, "Composition namespace"), NAMESPACE)
    t.beat(1500, "named")
    # SCOPED to the form. Unscoped, unfold() walks every [aria-expanded=false] on the page, and on the
    # create page the first two in document order are the top bar's "All projects" picker and the account
    # menu — it would open both on camera before reaching "Advanced · N settings" (057, 2026-10-06).
    # SECTION, THEN FOLD — in that order, and once per section. The form is split into sections with
    # their own Advanced panels, so unfolding without switching reaches only the active one's fields.
    # unfold is SCOPED to the form: unscoped it walks every [aria-expanded=false] on the page, and the
    # first two in document order are the top bar's "All projects" picker and the account menu.
    section(t, SECTION_TOP)
    unfold(t, root=pg.locator("form").first)
    typed(FIELD_IMAGE, IMAGE, delay=20)
    typed(FIELD_SURVEY, SURVEY_TITLE, delay=35)
    # THE WRONG PAIR, in the resources section — its own rail button, its own Advanced panel.
    # Typed on camera, both of them, so the refusal that follows is visibly Luca's own.
    section(t, SECTION_RESOURCES)
    unfold(t, root=pg.locator("form").first)
    typed(FIELD_CPU_REQUEST, CPU_REQUEST, delay=90)
    typed(FIELD_CPU_LIMIT, CPU_LIMIT_BAD, delay=90)
    t.beat(3000, f"cpu request {CPU_REQUEST}, limit {CPU_LIMIT_BAD}")

    # 3. Review → Create.
    t.caption("Review, then create. The portal opens the new event site.")
    t.glide(pg.get_by_role("button", name=re.compile(r"^Review")))
    t.beat(3000, "review step")
    t.gate(pg.get_by_text(re.compile(r"Review — these values will create the composition")).count() == 1,
           "the review step lists the values that will be sent")
    t.glide(pg.get_by_role("button", name="Create composition"))
    if not confirm(t, "Confirm create", commit=not A.stop_before_publish):
        return
    t.gate(t.wait_for(composition_exists, 120, 3000),
           f"the composition {CR}/{NAME} is on the cluster (kubectl get, read-only)")

    # THE REPUBLISHED CHART IS THE ONE THAT RAN. Checked here, in seconds, rather than discovered at the
    # end of beat 4's 600 s wait.
    #
    # The obvious check — that the CompositionDefinition still serves composition.krateo.io/v0-1-0 —
    # CANNOT FAIL: the served apiVersion is derived from the chart VERSION, so a republish that landed and
    # a chart that was never re-pulled give the identical string. Correctness and absence look the same.
    # (ch4b-record, 2026-10-06.) So the markers are read off the objects the composition actually
    # rendered: the old chart shipped `title: ""`, `selector: {}` and `spec: {}` on its ComputeInstance,
    # and the republished one renders a real title from .Values.surveyTitle, a real selector, and a boot
    # image that exists. Zero old markers, at least one new.
    #
    # None of this needs the Deployment: only templates/deployment.yaml sits behind the krateo:gate, so
    # the Form, the Service and the ComputeInstance are rendered as soon as the claim is accepted —
    # before any dependency is Ready, and while the FormConfiguration and the project-id annotation are
    # still missing.
    t.gate(t.wait_for(lambda: json.loads(rc.kget(
        "-n", NAMESPACE, "get", f"forms.{FORM_GROUP}", "-l",
        f"krateo.io/composition-name={NAME}", "-o", "json")).get("items"), 180, 5000),
        "the composition rendered its Form (the chart's ungated objects are up)")
    cc.assert_rendered_markers(NAME, NAMESPACE, [
        # Typed on camera at beat 2 — so this proves the value reaches the object, not just that the
        # template was re-authored.
        (f"forms.{FORM_GROUP}", "spec.title", SURVEY_TITLE),
        # Chart-only markers: nothing types these, so they can only come from the new templates.
        ("services", "spec.selector", lambda v: isinstance(v, dict) and len(v) > 0),
        # machineType is NOT typed by this chapter, so it carries the schema default (e2-small) — which
        # is still a marker, because the old chart shipped `spec: {}` and rendered no machineType at all.
        # Any value proves the new template ran; the assertion is non-empty rather than an equality a
        # default would make vacuous.
        ("computeinstances.compute.cnrm.cloud.google.com", "spec.machineType",
         lambda v: isinstance(v, str) and v.strip() != ""),
        ("computeinstances.compute.cnrm.cloud.google.com",
         "spec.bootDisk.initializeParams.sourceImageRef.external",
         re.compile(r"debian-cloud/debian-1[23]")),
    ])
    # blueprint-create's onSuccessNavigateTo → /compositions/{ns}/{name} (verified in the CR).
    pg.wait_for_url(re.compile(rf"/compositions/{re.escape(NAMESPACE)}/{re.escape(NAME)}"), timeout=60000)
    t.beat(4000, "the new event site's page")

    # 4. The Conditions card goes red.
    # Gated twice, cluster first: the composition's own Synced condition must carry the apiserver's
    # sentence, and only then is the card on screen checked for the same words. If core-provider does NOT
    # pass the message through, this gate says so before a frame of it is filmed — which is the single
    # likeliest way this chapter dies, and the reason it is checked against kubectl and not against pixels.
    synced = wait_captioned(
        t,
        lambda: (lambda c: c and c["status"] == "False" and APISERVER_REFUSAL in c["message"])(
            composition_condition("Synced")),
        f"Synced=False, carrying the apiserver's refusal ({APISERVER_REFUSAL!r}) — UNVERIFIED that "
        "core-provider passes the message through; if this fails, read the real message with "
        f"`kubectl -n {NAMESPACE} get {CR} {NAME} -o yaml` and fix APISERVER_REFUSAL, do not film around it",
        "Kubernetes answered in {m} min {s} s.", max_s=600)
    print("  SYNCED:", json.dumps(composition_condition("Synced"))[:500])
    pg.reload(wait_until="domcontentloaded")
    t.beat(6000, "detail reloaded")
    row = condition_row(t, "Synced")
    t.gate(t.wait_for(lambda: row.count() == 1, 60), "the Conditions card has a Synced row")
    # WAIT FOR THE WORDS, do not sample once. The Synced condition FLAPS: core-provider re-reconciles on
    # its own schedule, so the card can read ReconcileSuccess/True seconds after kubectl returned
    # False/ReconcileError, and a single read taken on the wrong beat fails a gate about a refusal that
    # really did happen. (Track B hit exactly this on 2026-10-06.) Waiting for the refusal to be on screen
    # is both more robust AND still honest: it cannot pass unless the card really shows it, and it fails
    # loudly if it never does.
    def refusal_on_screen():
        txt = row.inner_text()
        return "False" in txt and APISERVER_REFUSAL in txt
    if not t.wait_for(refusal_on_screen, 180, 3000):
        print("  the Synced row never showed the refusal; last read:",
              row.inner_text().replace("\n", " | ")[:300], flush=True)
    t.gate(refusal_on_screen(),
           f"the Conditions card shows Synced False carrying the apiserver's own words "
           f"({APISERVER_REFUSAL!r})")
    text = row.inner_text()
    print("  CONDITIONS · Synced:", text.replace("\n", " | "))
    t.caption("Not synced: the request is higher than the limit, and Kubernetes refuses the Deployment.")
    row.scroll_into_view_if_needed()
    t.glide(row, click=False)
    t.beat(6000, "the refusal, readable")

    # 5. The Event sites page — chapter 3's, and the whole reason it was built before the first order.
    # VERIFIED on the demo cluster, 2026-10-06, against the installed page (krateo-system/event-health, kind
    # EventHealth, instance event-health): its route is /event-health, its Table widget
    # event-health-table has six columns — Event site · Namespace · Image · Replicas · Feedback form ·
    # Health — and its RESTAction event-health-health computes `health` with its own jq:
    #   Ready if any condition Ready=True, else Failing if any condition is False, else Progressing.
    # So "Failing" and "Ready" below are the page's own words, read off the cluster, not the storyboard's.
    pg.goto(f"{rc.URL}/{PAGE}", wait_until="domcontentloaded")
    t.beat(6000, "Event sites")
    t.caption("Marta's page shows it too, failing.")
    t.gate(t.wait_for(lambda: pg.locator(".ant-table-row").count() >= 1, 90),
           f"the {PAGE} page draws its table")
    # BY NAME, NOT BY POSITION. The page lists every event site in the cluster and its RESTAction does
    # not sort, so rows arrive in the apiserver's order — alphabetical within a namespace. Chapter 5
    # creates devday-milan in this same namespace, which sorts BEFORE spring-summit, so asserting "row 1
    # is mine" fails as soon as both chapters have been filmed. The claim the caption makes is that the
    # page shows THIS site failing, and that is what is gated.
    mine = pg.locator(".ant-table-row").filter(has_text=NAME).first
    t.gate(t.wait_for(lambda: mine.count() == 1, 90), f"the {PAGE} page has a row for {NAME}")
    head = mine.inner_text().replace("\n", " | ")
    print("  ROW:", head)
    t.gate("Failing" in head, f"{NAME}'s health reads Failing on the page ({head})")
    mine.scroll_into_view_if_needed()
    t.glide(mine, click=False)
    t.beat(5000, "failing")

    # 6. Back on detail → Edit.
    pg.goto(f"{rc.URL}/compositions/{NAMESPACE}/{NAME}", wait_until="domcontentloaded")
    t.beat(6000, "detail")
    t.caption("Luca fixes the value where he set it.")
    edit = pg.get_by_role("button", name="Edit", exact=True).first
    t.gate(t.wait_for(lambda: edit.count() == 1 and edit.is_enabled(), 60),
           "Edit is on this page for Luca (if not: he may read the composition but not patch it)")
    t.glide(edit)
    # Verified on 1.6.96: Edit opens a RIGHT DRAWER, not a modal — .ant-drawer-open, role=dialog, titled
    # "Edit composition", holding the blueprint's schema prefilled from the composition's spec, with
    # "Reset" and "Save changes". (.ant-drawer-content does NOT exist in antd 6; matching on it finds
    # nothing and reads as "the drawer never opened".)
    drawer = pg.get_by_role("dialog").filter(has_text="Edit composition").last
    t.gate(t.wait_for(lambda: drawer.count() >= 1 and drawer.is_visible(), 60),
           "the Edit composition drawer opened")
    t.beat(3000, "edit drawer")

    # 7. Set the limit to 1 CPU → confirm.
    # The drawer renders the same values.schema.json as the create form, prefilled from the composition's
    # spec — but its field ORDER is not preserved (composition-editdef hands the Form a parsed object,
    # not a stringSchema), so the CPU pair is wherever the alphabet puts it, behind the same folds.
    # The drawer renders the same sectioned form, so the cpu pair is behind the same rail button here
    # too. The section buttons live inside the drawer, which is why section() is given its scope.
    sec = drawer.get_by_role("button", name=re.compile(rf"^{re.escape(SECTION_RESOURCES)}$", re.I)).first
    if sec.count():
        t.glide(sec)
        t.pg.wait_for_timeout(900)
    else:
        print(f"  (the Edit drawer has no {SECTION_RESOURCES!r} section rail — it may render flat)",
              flush=True)
    unfold(t, drawer)
    limit = field(t, FIELD_CPU_LIMIT, scope=drawer)
    limit.scroll_into_view_if_needed()
    t.glide(limit.locator("input").first, click=False)
    t.beat(2000, "the field he set")
    t.type_slow(limit.locator("input").first, CPU_LIMIT_GOOD, delay=140)
    t.beat(2000, f"limit {CPU_LIMIT_GOOD}")
    # STORYBOARD CAPTION: "The confirm says exactly what changes: one field of this event site."
    # VERIFIED FALSE on frontend 1.6.96, and changed here rather than filmed as written. The save sends
    # ONE merge PATCH carrying the WHOLE spec (form composition-edit: payloadToOverride spec = ${ .json }),
    # and useHandleActions builds the blast radius with no `before`, so DiffView renders a single block
    # labelled "After" holding the entire spec — no current-vs-new, no field named. What the confirm does
    # say, truthfully, is the verb, the kind, the cluster, the namespace, the name and the object count.
    # Restore the storyboard line the day the confirm gains a field-level diff; until then this is what
    # is on screen.
    t.caption("The confirm names the write before it happens: one update to this event site, and the "
              "spec it will have.")
    t.glide(drawer.get_by_role("button", name="Save changes"))
    # A scalar PATCH: title "Confirm write", okText "Confirm update" (VERB_INTENT.PATCH, verified).
    confirm(t, "Confirm update")

    # 8. Conditions turn green; Ready.
    wait_captioned(
        t,
        lambda: (lambda c: c and c["status"] == "True")(composition_condition("Synced")),
        "Synced=True — the apiserver accepted the Deployment",
        "Synced: Kubernetes accepted it after {m} min {s} s.", max_s=900)
    wait_captioned(
        t,
        lambda: (lambda c: c and c["status"] == "True")(composition_condition("Ready")),
        "Ready=True on the composition (kubectl get, read-only)",
        "Ready {m} min {s} s later.", max_s=1200)
    pg.reload(wait_until="domcontentloaded")
    t.beat(6000, "detail reloaded")
    for ctype in ("Synced", "Ready"):
        r = condition_row(t, ctype)
        t.gate(t.wait_for(lambda r=r: r.count() == 1 and "True" in r.inner_text(), 120, 5000),
               f"the Conditions card reads {ctype} True")
    # THE ORDER IS A CLAIM, so it is read rather than narrated. The chart gates its Deployment behind the
    # Form and the ComputeInstance both being Ready (templates/deployment.yaml renders nothing until
    # then), which means the Deployment is created LAST. Proven here by the three objects' own
    # creationTimestamps — if the blueprint ever stops gating, this goes red instead of the caption
    # quietly becoming false.
    born = {}
    for kind, key in (("forms.acmefeedback.example.io", "form"),
                      ("computeinstances.compute.cnrm.cloud.google.com", "vm"),
                      ("deployments.apps", "web app")):
        items = json.loads(rc.kget("-n", NAMESPACE, "get", kind,
                                   "-l", f"krateo.io/composition-name={NAME}", "-o", "json")).get("items") or []
        born[key] = min((i["metadata"]["creationTimestamp"] for i in items), default=None)
    print("  CREATED:", json.dumps(born))
    t.gate(all(born.values()), f"the composition rendered a form, a VM and a web app ({born})")
    t.gate(born["web app"] >= max(born["form"], born["vm"]),
           f"the feedback form and the VM were created before the web app ({born})")
    t.caption("Synced, then Ready. The feedback form and the VM first, then the web app.")
    conditions_card(t).scroll_into_view_if_needed()
    t.glide(conditions_card(t), click=False)
    t.beat(6000, "green")

    # 9. The Event sites page again.
    pg.goto(f"{rc.URL}/{PAGE}", wait_until="domcontentloaded")
    t.beat(6000, "Event sites")
    # THE CAPTION USED TO SAY "every event site healthy". It is gated on THIS row only, and the page
    # lists every event site in the cluster — including chapter 5's devday-milan, which that chapter
    # deliberately leaves Failing. So the old line was false on screen the moment both chapters existed.
    # Narrowed to what is gated; every row's health is printed so the edit can see the whole table.
    t.caption("One page for every event site. Spring Summit: Ready.")
    mine = pg.locator(".ant-table-row").filter(has_text=NAME).first
    t.gate(t.wait_for(lambda: mine.count() == 1 and "Ready" in mine.inner_text(), 180, 10000),
           f"{NAME}'s row on {PAGE} reads Ready")
    rows = pg.locator(".ant-table-row")
    for i in range(rows.count()):
        print(f"  ROW {i}:", rows.nth(i).inner_text().replace("\n", " | "))
    t.glide(mine, click=False)
    t.beat(5000, "every event site healthy")
    t.mark("end")

    # Beats 10 and 11 are segment 2 (--from-restore). They are NOT filmed from here, because deleting the
    # check-in VM happens in the Google Cloud console — a different origin with its own sign-in, which no
    # Playwright context pointed at the portal can reach, and which this recorder will not fake.
    vm = checkin_vm()
    print(f"\n  NEXT, OFF CAMERA: delete the VM {vm['gcp']} (zone {vm['zone']}, project {PROJECT}) by hand "
          f"in the Google Cloud console, then run:\n"
          f"    python3 rec_ch4.py {A.out} --name {NAME} --from-restore")
    if vm["gcp"] != f"{NAME}-checkin":
        print(f"  (the storyboard calls it {NAME}-checkin; chapter 2's blueprint names it {vm['gcp']} — "
              "the storyboard's caption cards should say the real name)")


# --- segment 2: beats 10 and 11 ------------------------------------------------------------------

def take_from_restore(t):
    """Beats 10 and 11: the VM deleted by hand in Google Cloud, and Config Connector putting it back.

    Opens AFTER the deletion, which is a person's act in the Google Cloud console and is filmed (or
    captioned) separately. The first thing this segment does is prove the deletion really happened —
    read-only, in GCP, where the evidence is: deleting the instance by hand leaves the ComputeInstance CR
    standing, so the cluster alone cannot tell you the VM is gone."""
    pg = t.pg
    vm = checkin_vm()
    print(f"  VM: CR {vm['cr']} → GCP {vm['gcp']} in {vm['zone']} (machineType {vm['machineType']})")
    t.gate(vm["zone"], "the ComputeInstance declares a zone")

    # 10. The deletion, verified in GCP before anything is filmed.
    t.gate(gce_instance(vm["gcp"], vm["zone"]) is None,
           f"the VM {vm['gcp']} is gone from Google Cloud (gcloud describe → not found) — this segment "
           "opens after a person deleted it in the console; if it is still there, delete it first")
    pg.goto(f"{rc.URL}/compositions/{NAMESPACE}/{NAME}", wait_until="domcontentloaded")
    t.beat(6000, "detail")
    rc.signed_in(t, f"/compositions/{NAMESPACE}/{NAME}", persona="luca")
    t.mark("open")
    toggle = pg.get_by_role("button", name="Autopilot").first
    if toggle.count() and toggle.get_attribute("aria-pressed") == "true":
        toggle.click()
        pg.wait_for_timeout(800)
    t.caption("Someone deletes the check-in VM by hand in the Google Cloud console.")
    # The managed-children list on composition detail (list-composition-detail-relations) draws one row
    # per object, "└─ <Kind> <name> <health>" — verified on 057 against kagent's page. The VM's row is the
    # portal's own view of the thing that was just deleted underneath it.
    vmrow = pg.locator("[role=button], .ant-list-item").filter(has_text=re.compile(r"ComputeInstance")).first
    t.gate(t.wait_for(lambda: vmrow.count() >= 1, 90),
           "the composition's page lists its ComputeInstance (UNVERIFIED — chapter 2 decides what this "
           "composition manages; read the row off one real event site before filming)")
    vmrow.scroll_into_view_if_needed()
    t.glide(vmrow, click=False)
    print("  VM ROW (before):", vmrow.inner_text().replace("\n", " | "))
    t.beat(5000, "the VM the event site declares")

    # 11. Config Connector creates it again.
    # A REAL WAIT, and possibly a long one: Config Connector corrects drift on its own resync, and this
    # cluster's ComputeInstance carries no cnrm.cloud.google.com/reconcile-interval-in-seconds annotation
    # (checked on 057: neither the CRD nor the controller sets one), so the interval is whatever the
    # installed Config Connector 1.99.0 defaults to — not something this recorder may assert. Two hours is
    # allowed; the caption states the real time; the mp4 shortens it (marks["waits"]) and hides nothing.
    # If a rehearsal shows the default is too long to film, the fix is in CHAPTER 2's blueprint — annotate
    # the ComputeInstance with a reconcile interval — not in this recorder.
    t.caption("Config Connector notices the VM is missing and creates it again, as the event site declares it.")
    wait_captioned(
        t,
        lambda: gce_instance(vm["gcp"], vm["zone"]) is not None,
        f"the VM {vm['gcp']} exists again in Google Cloud (gcloud describe, read-only)",
        "Config Connector created it again after {m} min {s} s.", max_s=7200, every_ms=30000)
    back = gce_instance(vm["gcp"], vm["zone"])
    t.gate(back["status"] in ("RUNNING", "STAGING", "PROVISIONING"),
           f"the VM is up again (status {back['status']})")
    if vm["machineType"]:
        t.gate(back["machineType"].rsplit("/", 1)[-1] == vm["machineType"],
               f"it came back as declared: machineType {vm['machineType']}")
    pg.reload(wait_until="domcontentloaded")
    t.beat(6000, "detail reloaded")
    vmrow = pg.locator("[role=button], .ant-list-item").filter(has_text=re.compile(r"ComputeInstance")).first
    t.gate(t.wait_for(lambda: vmrow.count() >= 1, 120), "the VM is listed on the page again")
    print("  VM ROW (after):", vmrow.inner_text().replace("\n", " | "))
    vmrow.scroll_into_view_if_needed()
    t.glide(vmrow, click=False)
    t.beat(5000, "the VM, back as declared")
    # "Ready in minutes" asserted a duration this beat does not control — wait_captioned allows up to two
    # hours, and the caption just before it already states the real time. "The platform keeps the refusal
    # on record" was false by now: conditions carry current state, and Synced went True at beat 8, so the
    # refusal is no longer anywhere on screen. Both dropped; what is left is what the gates just proved.
    t.caption("Back, as the event site declares it. At 15:30 another team orders.")
    t.beat(4500, "closing card")
    t.mark("end")


rc.run(A.out, take, f"ch4-by-hand-{NAME}{'-restore' if FROM_RESTORE else ''}.mp4",
       persona="luca", cut_waits_default=True)
