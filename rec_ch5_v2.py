"""Chapter 5 with Agentiko (track B): Sara hands an open incident to Agentiko, and confirms the fix.

devday-rome was ordered with the team's own health check path, /healthz, on a web server that answers 404
there. The liveness probe fails, the kubelet restarts the container, Kubernetes writes Unhealthy events,
the alert sre-probe-failing fires, and an Incident opens with its root cause already worked out. The
by-hand take (rec_ch5.py) has Sara read the analysis and press the incident's own **Apply**. Here she
presses **Diagnose** instead: Agentiko restates the cause and the evidence, then proposes the fix as a
patch of the EVENT SITE — not of its Deployment — and the portal asks Sara to confirm it.

THIS TAKE OPENS ON AN INCIDENT THAT ALREADY EXISTS, because the chapter's stated start is "devday-rome was
ordered with /healthz; its incident is Open". The order, the restarts and the 15-minute alert interval are
track B's earlier footage, not this recorder's: preflight REFUSES to run until an Open incident from ALERT
naming this composition is on the cluster.

WHAT "DIAGNOSE" REALLY IS — verified on the demo cluster, 2026-10-06, read off the live page AS SARA.

  The incident-detail action cluster reads `Diagnose · Close · Discard`, and HOW TO FIX carries an enabled
  `Apply`. "Diagnose" is button.incident-detail-diagnose: an antd Button, icon fa-wand-magic-sparkles,
  whose one action is a `navigate` to restaction.incident-detail's `.diagnoseHref` —

      "/incidents/" + $ns + "/" + $n + "?ask=" + (("Diagnose this incident (\"" + $n
        + "\" in namespace \"" + $ns + "\"). Explain what it contains, what happened, the most likely"
        + " root cause, and how to fix it — grounded in the evidence on this page.") | @uri)

  and `?ask=` is consumed by useAskDeepLink → AutopilotProvider as `setOpen(true); newThread();
  send(ask)`. So Diagnose opens the rail, starts a FRESH thread, and SENDS that prompt itself.

  CONSEQUENCE: the storyboard's verbatim ask — "Handle the open incident on devday-rome." — cannot travel
  through Diagnose, which sends the product's own sentence about this incident. Both are offered, neither
  invented: ASK_MODE=diagnose (default) presses the button and gates that the rail really carries THAT
  sentence about THIS incident; ASK_MODE=typed opens a fresh thread and types the storyboard's line.

THE FIX IS A `patchField` ON THE EVENT SITE. The deployed prompt is explicit (krateo-prompts-eng,
portal-protocol, "Incidents"): when `status.howToFix.applyAction` targets a composition's spec, "Apply it
with patchField against that composition … patchField writes ONE top-level key of spec, so a value nested
deeper is sent as the whole top-level object with the one field changed"; and when the applyAction targets
a resource a composition MANAGES, "Do not apply it, by any route: the composition's controller reconciles
that object back". That is this chapter's claim, in the product's own prompt.
`ui/src/components/Autopilot/patchField.ts` then enforces it: composition groups only, one simple spec
key only, and dispatch through the SAME useHandleAction a hand-clicked control uses — so the blast-radius
confirm ALWAYS opens (title "Confirm write", okText "Confirm update", body
[data-testid=blast-radius-confirm]).

AND A SECOND HUMAN CONFIRM THE STORYBOARD DOES NOT HAVE. The incident moves to Verifying on its own
`spec.applied`, not on the composition changing. The product's **Apply** sends BOTH writes under one
aggregated confirm (button.incident-rem-apply: ops = [the applyAction PATCH, then
{spec:{applied:true}}] — read off the cluster). A `patchField` sends only the FIRST. So after Agentiko's
patch the incident can still read Open, and the control that records it is the page's own
**I applied it** (button.incident-rem-applied, PATCH {spec:{applied:true}}, successMessage "Recorded — the
controller now runs the verify script"). This recorder therefore waits for Verifying, and if the incident
has not moved it presses "I applied it" as Sara, with its own confirm, and CAPTIONS that. It is on
message — a person records it — but it is one beat more than the storyboard's "confirm → verify →
Resolved", and that is a storyboard correction, not a filming trick.

If Agentiko instead drives the page's own Apply control (`runAction` on incident-rem-apply/apply, which is
not a form submit and so is allowed), there is ONE confirm reading "Confirm 2 writes" and no second
gesture. Both routes end at the same gates; the recorder prints which one happened.

SETTLED ON 2026-10-06 — the blueprint IS on 057 now, so three of these are no longer guesses:
  • PLURAL / GROUP — `kubectl get crd` serves meetupsites.composition.krateo.io; the CompositionDefinition
    demo-system/meetup-site is Ready=True Synced=True, status.kind MeetupSite, chart
    oci://ghcr.io/krateo-blueprints/charts/meetup-site:0.1.0.
  • PROBE_FIELD — `spec.probePath`, read off the SERVED CRD's own schema: type string, default "/",
    description "The path the liveness probe requests." It is a TOP-LEVEL spec key, which is the one
    shape patchField can write.
  • GOOD_PATH "/" is that field's schema default, and the chart (templates/deployment.yaml, pulled
    read-only) feeds .Values.probePath into BOTH livenessProbe.httpGet.path and
    readinessProbe.httpGet.path — so /healthz on a server that 404s there really does make the kubelet
    write Unhealthy events, which is the alert's own where clause.

NOT VERIFIABLE TODAY, gated at every use:
  • that the incident-agent's analysis names /healthz and targets the MeetupSite at all — that is a
    model's output and this chapter's whole premise, so it is a gate, read off the Incident CR.
  • that Agentiko proposes the patch rather than prose. Its own persona prompt
    (`cm/krateo-prompts-eng -o jsonpath={.data.autopilot}`) opens "You are read-only: you hold no apply
    tool", while portal-protocol lists patchField under "Writes, each gated by a confirm dialog". Both
    are in the one systemMessage of Agent/autopilot. Beat 3's gate is where that contradiction shows.

Usage: python3 rec_ch5_v2.py OUT_DIR --name devday-rome
       (env NO_VIDEO=1, HEADED=1, CAPTIONS=off, ASK_MODE, FRONTEND, NAMESPACE, ALERT, PLURAL, GROUP,
        PROBE_FIELD, BAD_PATH, GOOD_PATH, SETTLE_MAX, WAIT_RESOLVED)
"""
import calendar
import json
import os
import re
import time

import rec_common as rc

A = rc.args("ch5-b-take")
NAME = A.name                                                  # the composition: devday-rome
NAMESPACE = os.environ.get("NAMESPACE", "demo-system")
FRONTEND = os.environ.get("FRONTEND", "1.8.0")
ASK_MODE = os.environ.get("ASK_MODE", "diagnose")              # diagnose | typed — see the header

# The alert that opens the incident. Read off 057: spec.displayName "Readiness or liveness probe
# failing", interval 15m, threshold 6 above, matching k8s-events whose object.reason is 'Unhealthy' —
# the storyboard's "six Unhealthy events in 15 minutes". Both names confirmed in the live /incidents
# table on 2026-10-06 (15 rows read as sara, several of them this alert's).
ALERT = os.environ.get("ALERT", "sre-probe-failing")
ALERT_TITLE = os.environ.get("ALERT_TITLE", "Readiness or liveness probe failing")
ALERT_NS = os.environ.get("ALERT_NS", "krateo-system")

# VERIFIED on the demo cluster, 2026-10-06, off the served CRD and the chart itself — see the header. The blueprint
# demo-system/meetup-site (Ready/Synced, kind MeetupSite) serves meetupsites.composition.krateo.io, whose
# schema carries spec.probePath (string, default "/") as a TOP-LEVEL key.
GROUP = os.environ.get("GROUP", "composition.krateo.io")
PLURAL = os.environ.get("PLURAL", "meetupsites")
PROBE_FIELD = os.environ.get("PROBE_FIELD", "probePath")
BAD_PATH = os.environ.get("BAD_PATH", "/healthz")
GOOD_PATH = os.environ.get("GOOD_PATH", "/")
CR = f"{PLURAL}.{GROUP}"

SETTLE_MAX = int(os.environ.get("SETTLE_MAX", "600"))          # one agent turn's ceiling
WAIT_APPLIED = int(os.environ.get("WAIT_APPLIED", "180"))      # the incident to move off Open on its own
WAIT_RESOLVED = int(os.environ.get("WAIT_RESOLVED", "900"))    # the verify script's settle window
WAIT_READY = int(os.environ.get("WAIT_READY", "900"))          # the event site back to Ready

# The storyboard's ask (ASK_MODE=typed) and the product's own (ASK_MODE=diagnose, the exact sentence
# restaction.incident-detail's diagnoseHref builds — read off the cluster, not guessed).
ASK = f"Handle the open incident on {NAME}."


def diagnose_ask(inc_name):
    return (f'Diagnose this incident ("{inc_name}" in namespace "{ALERT_NS}"). Explain what it contains, '
            "what happened, the most likely root cause, and how to fix it — grounded in the evidence on "
            "this page.")


# -- read-only cluster helpers ---------------------------------------------------------------------
# Every read goes through rc.kget, which passes --kubeconfig AND --context explicitly and raises on a
# non-zero exit: a check that could not run proves nothing.

def kjson(*a):
    return json.loads(rc.kget(*a, "-o", "json"))


def soft(fn, *a):
    """A cluster read used INSIDE t.wait_for. rc.kget raises SystemExit, and Take.wait_for swallows only
    Exception — SystemExit is a BaseException, so one throttled or blipped kubectl would abort the whole
    take instead of being retried, with a message about kubectl rather than about the gate. Re-raised as
    a plain Exception the poll retries, so what fails is the gate's own timeout."""
    try:
        return fn(*a)
    except SystemExit as e:
        raise RuntimeError(f"cluster read failed, retrying: {e}") from None


def analysis_of(inc):
    """Only the fields this chapter's claims rest on: the root cause, the fix, and the resources the
    analysis says it read. NOT status.report — that is the analyst's long prose, and on 057 it enumerates
    every pod that emitted an Unhealthy event in the window (read 2026-10-06: the newest
    sre-probe-failing report lists 14 krateo-system platform pods and no composition). The alert is
    cluster-wide — its where clause is every k8s-event whose object.reason is Unhealthy, with no
    namespace filter — so matching the whole status would pick an incident that merely MENTIONS this
    composition while its root cause blames something else, and beat 3's gates would go red mid-take
    after two captions had already said otherwise."""
    # The key is analyzedResources, with a z — read off a real incident's status on the demo cluster, 2026-10-06
    # (status keys: analyzedResources, checks, completedAt, conditions, firings, howToFix, lastFiredAt,
    # reasoningTrace, report, rootCause, sources, state).
    st = inc.get("status") or {}
    return json.dumps({k: st.get(k) for k in
                       ("rootCause", "howToFix", "analyzedResources", "reasoningTrace")})


# -- the dominance precondition ---------------------------------------------------------------------
# WHY THIS IS A GATE AND NOT A HOPE. sre-probe-failing is CLUSTER-WIDE: its where clause is every
# k8s-event whose object.reason is 'Unhealthy', with no namespace and no object filter, over a 15-minute
# window at threshold > 6 (read off Alert/sre-probe-failing on the demo cluster, 2026-10-06).
#
# The analysis that follows does NOT list everything in that window. Measured on 057 the same day: all
# six SUCCESSFUL sre-probe-failing analyses converged on exactly one object, and
# sre-probe-failing-20261004-224520 read five resources (analyzedResources: the Alert, the Incident
# itself, deployments/snowplow, statistics/sp-pod-uptime, pods/krateo-clickstack-mongodb-0) and blamed
# exactly one of them, with one applyAction. The "14 krateo-system pods" prose that was once cited
# against this came from sre-probe-failing-20261005-133034, whose status.error reads "The analysis
# returned no structured block" — a FAILED analysis, not a scoping failure.
#
# But it converges BY DOMINANCE, NOT BY IDENTITY: its own reasoningTrace step 1 reads "The alert
# 'sre-probe-failing' fired on k8s-events reporting probe failures, with snowplow experiencing 65
# readiness probe 503 failures" — it chases the LOUDEST signal in the window. So this chapter's caption,
# that the incident on screen is about the event site, is true only while the event site is the loudest
# thing in the window. Three things have to hold, and each is read rather than assumed:
#
#   1. no platform roll in flight — a rolling Deployment restarts pods, and a restarting pod emits
#      Unhealthy by the dozen. The snowplow 1.12.38 roll put 63 of them into one window on 2026-10-06,
#      ten times the threshold, entirely on its own.
#   2. the background, excluding this composition, under the alert's own threshold — otherwise the
#      window fires with or without the event site and the analysis has two candidates.
#   3. the event site's probe actually emitting, and emitting MORE than everything else together.
#
# APPROXIMATION, and on 2026-10-07 it was shown to be an UPPER BOUND rather than an estimate. The alert
# counts ROWS in ClickHouse (otel_logs, fed from k8s-events). This reads the apiserver's own Event
# objects, which AGGREGATE repeats into a single object's .count — and one object's .count going from 1
# to 63 does not necessarily produce 63 rows downstream. Measured: with devday-bologna at ~37 and
# devday-milan at ~35 by this estimator, i.e. twelve times the threshold between them, Alert
# sre-probe-failing read `state: OK, okSince 05:45:56Z` while syncing every minute. So these numbers can
# be far above the threshold while the alert is legitimately not firing.
# WHAT SURVIVES: the RATIO. Both subjects are counted the same way, so "is my subject the loudest in the
# window" is still sound, and that is what the dominance arms below actually decide. What does NOT
# survive is reading the absolute figure as the alert's own count — so the threshold arms say "by this
# estimator" rather than claiming the alert's view. It
# is good enough to tell "nothing else is firing" from "a roll is under way", which is what it is for.

def _ts(v):
    """An RFC3339 UTC stamp as epoch seconds. calendar.timegm, not time.mktime, which would read the
    stamp as local time and put every event an hour or two out on this machine."""
    try:
        return calendar.timegm(time.strptime(v, "%Y-%m-%dT%H:%M:%SZ"))
    except Exception:
        return None


def alert_window():
    """The alert's own interval and threshold, read off the CR rather than hardcoded here."""
    a = kjson("-n", ALERT_NS, "get", "alerts.observability.krateo.io", ALERT).get("spec", {})
    m = re.fullmatch(r"(\d+)m", str(a.get("interval", "15m")))
    return (int(m.group(1)) if m else 15), int(a.get("threshold", 6))


def rollouts_in_flight():
    """Platform Deployments in krateo-system that are mid-roll, by their own status."""
    out = []
    for dep in kjson("-n", "krateo-system", "get", "deployments").get("items", []):
        meta, spec, st = dep["metadata"], dep.get("spec", {}), dep.get("status", {})
        want = spec.get("replicas", 1)
        if (meta.get("generation") != st.get("observedGeneration")
                or st.get("updatedReplicas", 0) != want
                or st.get("availableReplicas", 0) != want
                or st.get("unavailableReplicas", 0)):
            out.append(f"{meta['name']} (want {want}, updated {st.get('updatedReplicas', 0)}, "
                       f"available {st.get('availableReplicas', 0)})")
    return out


def unhealthy_rate(window_min):
    """{namespace/object: estimated Unhealthy events inside the window}, from the apiserver's Events."""
    now = time.time()
    rate = {}
    for e in kjson("get", "events", "-A", "--field-selector", "reason=Unhealthy").get("items", []):
        last = _ts(e.get("lastTimestamp") or e.get("eventTime") or "")
        first = _ts(e.get("firstTimestamp") or "") or last
        if last is None or now - last > window_min * 60:
            continue                                   # nothing from this object inside the window
        count = e.get("count", 1) or 1
        span_min = max((last - first) / 60.0, 1.0)
        key = f"{e['metadata']['namespace']}/{e['involvedObject'].get('name')}"
        rate[key] = rate.get(key, 0.0) + min(count, count * window_min / span_min)
    return rate


def preflight_dominance():
    window_min, threshold = alert_window()
    print(f"  · {ALERT}: every Unhealthy k8s-event cluster-wide, > {threshold} in {window_min}m")
    rolling = rollouts_in_flight()
    if rolling:
        raise SystemExit(
            "PREFLIGHT: a platform roll is in flight in krateo-system — " + "; ".join(rolling) +
            ". A restarting pod emits Unhealthy events by the dozen (the snowplow 1.12.38 roll put 63 "
            f"into one window on 2026-10-06, against a threshold of {threshold}), and the analysis "
            "converges on the loudest object in the window. Filmed now, the incident would very likely "
            f"be about that pod and not about {NAME}. Wait for the roll to finish.")
    rate = unhealthy_rate(window_min)
    mine = sum(v for k, v in rate.items() if NAME in k)
    others = {k: v for k, v in rate.items() if NAME not in k}
    bg = sum(others.values())
    print(f"  · Unhealthy in the last {window_min}m (estimated, apiserver Events): "
          f"{NAME} {mine:.0f}, background {bg:.0f} { {k: round(v) for k, v in others.items()} }")
    if mine < threshold:
        raise SystemExit(
            f"PREFLIGHT: {NAME} is emitting about {mine:.0f} Unhealthy events per {window_min}m, under "
            f"the alert's own threshold of {threshold}. Three things look like this: its probe is not "
            "failing yet (the kubelet needs failureThreshold consecutive failures before it writes "
            "one), the fix is already in, or its pod is GONE — a blip in the Form's readiness closes "
            "the chart's krateo:gate, and a gate that renders no Deployment gets it pruned rather than "
            "restarted. The Deployment check above rules the third out. There is no incident to hand "
            "over until this composition is the thing setting the alert off.")
    if bg >= threshold:
        raise SystemExit(
            f"PREFLIGHT: the background is about {bg:.0f} Unhealthy events per {window_min}m BY THIS "
            f"ESTIMATOR (an upper bound: the alert counts ClickHouse rows, this counts apiserver event "
            f"aggregation) — at or over the threshold of {threshold} WITHOUT {NAME}: {sorted(others)}. The window "
            "fires either way, so the analysis has more than one candidate for the loudest object and "
            f"the incident may not be about {NAME} at all. Quieten those first.")
    if mine <= bg:
        raise SystemExit(
            f"PREFLIGHT: {NAME} is about {mine:.0f} Unhealthy events per {window_min}m against a "
            f"background of {bg:.0f} ({sorted(others)}). The analysis converges on the LOUDEST object in "
            "the window, so the incident would be about the background, not about the event site — and "
            "this chapter's captions say otherwise.")
    print(f"  ✓ {NAME} is the dominant source in the alert's window ({mine:.0f} against {bg:.0f}), and "
          "no platform roll is in flight")


def this_incident():
    """The Incident this chapter is about: opened by ALERT, whose ANALYSIS names this composition,
    newest first. None until it exists."""
    items = kjson("-n", ALERT_NS, "get", "incidents.observability.krateo.io",
                  "-l", f"observability.krateo.io/alert={ALERT}").get("items", [])
    mine = [i for i in items if NAME in analysis_of(i)]
    mine.sort(key=lambda i: i.get("spec", {}).get("triggeredAt", ""), reverse=True)
    return mine[0] if mine else None


def incident_state(name):
    return rc.kget("-n", ALERT_NS, "get", "incidents.observability.krateo.io", name,
                   "-o", "jsonpath={.status.state}").strip()


def incident_applied(name):
    return rc.kget("-n", ALERT_NS, "get", "incidents.observability.krateo.io", name,
                   "-o", "jsonpath={.spec.applied}").strip() == "true"


def composition_condition(ctype):
    conds = (kjson("-n", NAMESPACE, "get", CR, NAME).get("status") or {}).get("conditions") or []
    for c in conds:
        if c.get("type") == ctype:
            return {"status": c.get("status", ""), "reason": c.get("reason", ""), "message": c.get("message", "")}
    return None


def probe_value():
    """The event site's own spec.<PROBE_FIELD>, read back after the patch."""
    return rc.kget("-n", NAMESPACE, "get", CR, NAME, "-o", f"jsonpath={{.spec.{PROBE_FIELD}}}").strip()


# -- preflight -------------------------------------------------------------------------------------
# Not rc.preflight: require_fresh looks for draft records, publish claims and repositories, none of
# which a composition or an incident has. What must hold here is the chapter's stated start.

def preflight():
    rc.preflight_build(expect_frontend=FRONTEND, persona="sara")
    # CAPTIONS=on burns the live bar into the pixels, and a burned-in English bar makes an Italian
    # version impossible. Chapter 4-A passed 61 gates and was still unusable for exactly this
    # (2026-10-07). Refuse before the fixture is spent, not at the edit.
    if rc.CAPTIONS != "off":
        raise SystemExit(f"PREFLIGHT: CAPTIONS={rc.CAPTIONS!r}. This chapter ships in English AND "
                         "Italian, and CAPTIONS=on burns the bar into the frames, so a second language "
                         "is impossible afterwards. Run with CAPTIONS=off — the holds still run, the "
                         "footage is frame-for-frame identical, and burn_captions.py overlays "
                         "cues.json once per language.")
    if ASK_MODE not in ("diagnose", "typed"):
        raise SystemExit(f"ASK_MODE={ASK_MODE!r}: one of diagnose, typed")
    if A.stop_before_publish:
        # rc.args requires a dry run to be named dry-*, and this chapter's --name IS the event site that
        # must already exist with its bad probe path. The two cannot both be true, so the flag is
        # refused outright rather than half-honoured: rehearse with NO_VIDEO=1 instead, which runs every
        # gate — and understand that it reaches the same real confirms, because the chapter's whole
        # subject is a write a person confirms.
        raise SystemExit("--stop-before-publish does not apply here: a dry run must be named dry-* "
                         "(rec_common.args) while --name must be the event site that already carries the "
                         "bad probe path. Rehearse with NO_VIDEO=1.")
    if f"customresourcedefinition.apiextensions.k8s.io/{CR}" not in rc.kget("get", "crd", "-o", "name").split():
        raise SystemExit(f"PREFLIGHT: the kind {CR} is not served — track B's chapter 2 installs the "
                         f"blueprint. If its plural is not {PLURAL!r}, set PLURAL=…")
    try:
        kjson("-n", NAMESPACE, "get", CR, NAME)
    except SystemExit:
        raise SystemExit(f"PREFLIGHT: {CR}/{NAME} is not in {NAMESPACE}. This chapter opens on an event "
                         "site that was already ordered with its bad probe path — film that first.")
    # THE CHART GATE, BEFORE THE EVENT COUNT. meetup-site's templates/deployment.yaml wraps the whole
    # Deployment in a generated `krateo:gate` that needs BOTH a Ready Form (eventfeedback.example.io,
    # "<release>-form") and a Ready ComputeInstance. When the gate is false the Deployment is not
    # rendered at all, so on the next reconcile it is PRUNED from the release rather than left
    # unhealthy — the pod does not bounce, it disappears. Without this check the symptom reaches the
    # dominance gate as "0 Unhealthy events", whose message would blame the probe or the fix and send
    # someone looking in the wrong place entirely.
    # Read the Deployment's name off the composition's OWN status.managed, never guess it. The chart
    # names every resource after the HELM RELEASE, and core-provider gives the release a generated
    # suffix — cloud-meetup-turin's Deployment is `cloud-meetup-turin-22cx6728-deployment` (057,
    # 2026-10-06). A check for `<composition>-deployment` therefore refuses a perfectly good staging on
    # anything past chart 0.1.0, which is a false gate, the one thing worse than no gate.
    dep = None
    for m in (kjson("-n", NAMESPACE, "get", CR, NAME).get("status") or {}).get("managed") or []:
        if m.get("resource") == "deployments":
            dep = m.get("name")
            break
    if dep is None:
        raise SystemExit(
            f"PREFLIGHT: {NAME} reports no Deployment in status.managed, so it has no container and no "
            "probe to fail. The blueprint wraps its Deployment in a krateo:gate that renders nothing "
            "until BOTH a Ready Form and a Ready ComputeInstance exist (named after the helm release, "
            "e.g. <name>-<suffix>-form). A composition that is Ready with no Deployment is a closed "
            "gate, not a broken probe — and Ready=True does not rule it out, because a chart that "
            "renders nothing still reconciles successfully.")
    try:
        kjson("-n", NAMESPACE, "get", "deploy", dep)
    except SystemExit:
        raise SystemExit(f"PREFLIGHT: {NAMESPACE}/{dep} is in {NAME}'s status.managed but not on the "
                         "cluster — the release lists it and the apiserver does not have it.")
    print(f"  ✓ {NAME} has rendered its Deployment ({dep}) — the chart gate is open")
    # DOMINANCE IS A STAGING PRECONDITION, NOT A FILMING ONE — corrected 2026-10-07. It answers "will the
    # incident that opens next be about THIS composition?", which is a guess about the future. Once an
    # Open incident exists whose applyAction targets this composition by name, that guess has been
    # settled by direct evidence and the proxy adds nothing. Applying it at film time instead refused a
    # perfectly good fixture: devday-napoli sat in CrashLoopBackOff with a 5-minute backoff, so the
    # container is down most of the time and the kubelet writes Unhealthy only in bursts — the rate read
    # 0 per 15 min while the subject was still restarting every ~5 minutes and its incident was Open with
    # a correct applyAction. So: find the incident first, and only fall back to dominance to explain why
    # staging has not produced one. The applyAction gate below is the strong check and stays mandatory.
    inc = this_incident()
    if inc is not None:
        try:
            preflight_dominance()
        except SystemExit as e:
            print(f"  · (dominance, informational only — the incident already exists) {str(e).splitlines()[0][:150]}")
    if inc is None:
        preflight_dominance()
        raise SystemExit(f"PREFLIGHT: no incident from {ALERT} whose analysis names {NAME}. The alert "
                         "evaluates every 15 minutes and the analysis follows it; wait, and check with "
                         f"`kubectl --kubeconfig … --context … -n {ALERT_NS} get "
                         f"incidents.observability.krateo.io -l observability.krateo.io/alert={ALERT}`.")
    name = inc["metadata"]["name"]
    state = incident_state(name)
    if state != "Open":
        raise SystemExit(f"PREFLIGHT: the incident {name} is {state!r}, not Open. This chapter films an "
                         "OPEN incident being handled; an already-Resolved one has nothing to confirm.")
    # NO STRUCTURED BLOCK, NO CHAPTER. The analysis can finish and still write nothing to act on: on 057
    # sre-probe-failing-20261005-133034 carries a full 4.5 kB status.report and status.error "The analysis
    # returned no structured block, so the incident has no scripts to check or fix it" — with howToFix and
    # rootCause both null. Filmed, that incident would reach HOW TO FIX with no Apply, no verify script and
    # nothing for Agentiko to ground a patch on, under captions that narrate all three. Refuse here.
    err = (inc["status"].get("error") or "").strip()
    if err:
        raise SystemExit(f"PREFLIGHT: the incident {name} carries status.error {err!r}. Its analysis did "
                         "not land, so there is no root cause to restate and no fix to confirm.")
    htf = inc["status"].get("howToFix") or {}
    missing = [k for k in ("apply", "precondition", "verify") if not htf.get(k)]
    if missing:
        raise SystemExit(f"PREFLIGHT: the incident {name} has no {', '.join(missing)} in status.howToFix "
                         f"(it carries {sorted(htf) or 'nothing'}). This chapter ends on the incident "
                         "resolving BY ITS OWN VERIFY SCRIPT, and the closing gate reads \"by the verify "
                         "script\" off the page — a structured block without those scripts cannot get "
                         "there, whatever the prose report says.")
    if (inc["status"].get("rootCause") or {}).get("statement", "") == "":
        raise SystemExit(f"PREFLIGHT: the incident {name} has no root cause yet — its analysis has not "
                         "finished (or failed; status.error says which). There is no chapter until it "
                         "has. Measured on 057 2026-10-06: 3 of the 9 open sre-probe-failing incidents "
                         "carry status.error and no analysis at all (a 503 from the incident-agent, an "
                         "alert-provider restart mid-analysis, and one that returned no structured "
                         "block), so this is a real outcome, not a wait.")
    # THE ROOT CAUSE MUST NAME THIS COMPOSITION TOO, not just the applyAction. this_incident() matches
    # NAME anywhere in the structured analysis, so an incident whose applyAction targets this site while
    # its ROOT CAUSE blames a different one would pass — and the root cause is what beat 1 films in the
    # list row and what beat 2's caption says Agentiko restates. Harmless while one subject is failing;
    # a real hole the moment two are, which is exactly what staging a second chapter's fixture early
    # would create (2026-10-07).
    _stmt = (inc["status"].get("rootCause") or {}).get("statement", "")
    if NAME not in _stmt:
        raise SystemExit(f"PREFLIGHT: incident {name}'s root cause does not name {NAME} — it reads "
                         f"{_stmt[:160]!r}. Beat 1 films that sentence in the list row and beat 2 says "
                         "Agentiko restates it, so filming it against another composition's root cause "
                         "would caption a claim the frames contradict.")
    # The fix has to be THIS composition's fix. Beat 3 gates that the confirm names PLURAL and
    # PROBE_FIELD; checking the same thing here turns a take wasted three captions in as a refusal
    # before the browser opens.
    aa = (inc["status"].get("howToFix") or {}).get("applyAction") or {}
    if aa:
        print(f"  · applyAction: {aa.get('verb')} {aa.get('resource')}/{aa.get('name')} "
              f"in {aa.get('namespace')} ({aa.get('apiVersion')})")
        if aa.get("resource") != PLURAL or aa.get("name") != NAME:
            raise SystemExit(
                f"PREFLIGHT: incident {name}'s fix targets {aa.get('resource')}/{aa.get('name')} in "
                f"{aa.get('namespace')}, not {PLURAL}/{NAME}. This chapter's claim is a patch of the "
                "event site's OWN kind, so filming it against another resource's fix would put beat 3's "
                f"gates red mid-take. {ALERT} is cluster-wide (its where clause matches every k8s-event "
                "whose object.reason is Unhealthy, no namespace filter), so on 057 it opens incidents "
                "about platform pods too.")
    else:
        print("  · this incident carries no applyAction: ASK_MODE=diagnose has Agentiko compile the "
              "patch from the analysis, and beat 3's confirm is what proves what it proposed")
    print(f"  ✓ incident {name} is Open, from {ALERT}, and its analysis names {NAME}")
    return inc


INCIDENT = preflight()
INC_NAME = INCIDENT["metadata"]["name"]

# PREFLIGHT_ONLY=1 stops here, before the browser opens. Added 2026-10-06 after checking the preflight
# by running this file: the preflight passed and the TAKE began, and this chapter's take presses a real
# confirm that patches spec.probePath back to "/" — i.e. checking readiness would have fixed the very
# fault the chapter films, consuming a fixture that costs a GCP VM and a 15-minute alert interval to
# rebuild. It survived only because the output was piped to `head`, which killed the process first.
if os.environ.get("PREFLIGHT_ONLY"):
    print("PREFLIGHT ONLY: every gate above passed; the take was not started.")
    raise SystemExit(0)


# -- gestures --------------------------------------------------------------------------------------

OK_TEXT = re.compile(r"^Confirm (\d+ writes?|write|create|update|delete)$")


def blast_radius(t, seconds=60):
    """THE ONE HITL GATE (hooks/confirmModalProps.ts): a modal whose body is
    [data-testid=blast-radius-confirm] and whose ok button names the outcome. Returns (dialog, ok)."""
    pg = t.pg
    dlg = pg.get_by_role("dialog").filter(has=pg.get_by_role("button", name=OK_TEXT)).last
    t.gate(t.wait_for(lambda: dlg.count() >= 1 and dlg.is_visible(), seconds),
           "the blast-radius confirm opened")
    t.gate(pg.get_by_test_id("blast-radius-confirm").count() >= 1,
           "the confirm is the structured blast radius, not a bare Are you sure?")
    return dlg, dlg.get_by_role("button", name=OK_TEXT).first


def confirm_open(pg):
    return pg.get_by_role("dialog").filter(has=pg.get_by_role("button", name=OK_TEXT)).count() >= 1


def rail_toggle(pg):
    """The header toggle. Its accessible name on 1.6.96 and 1.6.97 is "Autopilot ⌘G" (read live); the anchor keeps
    it off the "Ask Autopilot" button other pages carry."""
    return pg.get_by_role("button", name=re.compile(r"^Autopilot")).first


def reload_until(t, predicate, seconds=180, settle_ms=4000, watch_s=25, watch_every_ms=2500):
    """Hold until `predicate`, and RECORD WHICH OF THREE THINGS HAPPENED — that distinction is the
    measurement, not a by-product.

      live   it satisfies on the MOUNTED page, before any reload fires → delivery is working.
      cold   it satisfies only after a reload → the payload is frozen at mount, a fresh load is correct.
      stale  neither, inside the bound → stale end to end.

    Why it matters (team-lead, 2026-10-07, from the snowplow trace): the dependency-edge store is capped
    at a million records and silently stops recording past the cap, so a page fills correctly and then
    never invalidates again — and a keepwarm-covered page is never evicted, so a quiet cluster only
    climbs. That predicts take 4 exactly: `Ready=True` on kubectl with `waited 0s`, then 43 full reloads
    over 180 s with the Conditions card never moving. The store lives in the process, so a restart zeroes
    it; this take is the experiment. `live` promotes the cap hypothesis, `stale` on a fresh pod refutes it.

    Locators are lazy, so the ones captured before the first load re-resolve against each new DOM."""
    t.diagnosis = "stale"
    watch_from = time.time()
    while time.time() - watch_from < watch_s:
        try:
            if predicate():
                t.diagnosis = "live"
                print(f"  (reload_until) LIVE — the mounted page updated on its own after "
                      f"{time.time() - watch_from:.0f}s, with NO reload", flush=True)
                return True
        except Exception:
            pass
        t.pg.wait_for_timeout(watch_every_ms)
    print(f"  (reload_until) the mounted page did not move in {watch_s}s — reloading from here", flush=True)
    end = time.time() + seconds
    loads = 0
    while time.time() < end:
        t.pg.reload(wait_until="domcontentloaded")
        loads += 1
        t.pg.wait_for_timeout(settle_ms)
        try:
            if predicate():
                t.diagnosis = "cold"
                print(f"  (reload_until) COLD — satisfied after {loads} reload(s): frozen at mount, "
                      "but a fresh load is correct", flush=True)
                return True
        except Exception:
            pass
    print(f"  (reload_until) STALE — not satisfied after {loads} reload(s) in {seconds}s", flush=True)
    return False


def wait_captioned(t, predicate, what, say, max_s=900, every_ms=5000):
    """Hold until `predicate`, then say on screen how long it really took. Marked so the mp4 shortens
    it; the caption states the real time either way."""
    t_from = time.time()
    ok = t.wait_for(predicate, max_s, every_ms)
    secs = time.time() - t_from
    t.gate(ok, f"{what} (waited {secs:.0f}s)")
    if secs > 20:
        t.marks.setdefault("waits", []).append((t_from, time.time()))
    t.caption(say.format(m=int(secs // 60), s=int(secs % 60)))
    return secs


# -- the take --------------------------------------------------------------------------------------

def take(t):
    pg = t.pg
    inc = INCIDENT
    statement = (inc["status"].get("rootCause") or {}).get("statement", "")
    aa = (inc["status"].get("howToFix") or {}).get("applyAction") or {}
    print(f"incident: {INC_NAME}  state: {incident_state(INC_NAME)}  firings: {inc['status'].get('firings')}")
    print(f"root cause: {statement[:200]}")
    print(f"applyAction: {json.dumps(aa)[:400]}")
    print(f"ask mode: {ASK_MODE}")
    rc.wait_agents_idle()

    # 1. Sara opens the incident and asks Agentiko to handle it.
    pg.goto(f"{rc.URL}/incidents", wait_until="domcontentloaded")
    t.beat(6000, "Incidents")
    rc.signed_in(t, "/incidents", persona="sara")
    t.mark("open")
    tog = rail_toggle(pg)
    if tog.count() and tog.get_attribute("aria-pressed") == "true":
        tog.click()                     # the rail opens when Sara asks for it, not before
        pg.wait_for_timeout(800)
    t.caption("Sara asks Agentiko to handle it.")
    # The state filters, read off the live page on 1.6.96 and 1.6.97: each is a button whose text is the word then
    # its count ("Open 30" as sara, 2026-10-06).
    open_filter = pg.get_by_role("button").filter(has_text=re.compile(r"^Open\s*\n?\s*\d+$"))
    t.gate(open_filter.count() == 1, "the list offers an Open filter with its count")
    t.glide(open_filter.first)
    t.beat(2500, "Open only")
    # The INCIDENT column carries the ALERT's display name, so several rows read the same thing; the row
    # is found by its ROOT CAUSE cell, which the table truncates — so match its first words.
    # Playwright's has_text compares WHITESPACE-NORMALISED text, so a newline anywhere in the first 48
    # characters of the statement makes the needle unmatchable — and the symptom is an empty row set, not
    # an error. Collapse it here instead of discovering it on the day.
    # 100, not 48. The table's own jq cuts the ROOT CAUSE cell at 109 characters plus "…", so 100 is the
    # longest needle that still matches, and length is what keeps it unique: on 2026-10-07 devday-napoli
    # had TWO open sre-probe-failing incidents whose statements begin "MeetupSite composition
    # devday-napoli in namespac…" and "Composition MeetupSite devday-napoli in namespac…" — 48
    # characters apart only by word order. The gate stays == 1 so a collision fails loudly rather than
    # filming whichever row happened to be first; the count is printed either way.
    needle = re.sub(r"\s+", " ", statement[:100]).strip()
    row = pg.locator(".ant-table-row").filter(has_text=ALERT_TITLE).filter(has_text=needle).first
    t.gate(t.wait_for(lambda: row.count() == 1, 60),
           f"the list has exactly ONE row matching this incident ({ALERT_TITLE}, root cause "
           f"{needle[:60]!r}…) — it matched {row.count()}. More than one means two incidents share the "
           "first 100 characters of their root cause and the needle can no longer tell them apart")
    print("  LIST ROW:", row.inner_text().replace("\n", " | "))
    t.glide(row)
    pg.wait_for_url(re.compile(rf"/incidents/{ALERT_NS}/{re.escape(INC_NAME)}"), timeout=30000)
    t.beat(5000, "incident detail")
    main = pg.locator("main").last
    t.gate(t.wait_for(lambda: "HOW TO FIX" in main.inner_text(), 60), "the incident detail rendered")

    asked = ASK if ASK_MODE == "typed" else diagnose_ask(INC_NAME)
    t_ask = time.time()
    if ASK_MODE == "diagnose":
        diag = pg.get_by_role("button", name="Diagnose", exact=True)
        # VERIFIED LIVE as sara on 1.6.96 and again on 1.6.97 (2026-10-06): the action cluster is Diagnose · Close · Discard,
        # and Diagnose is an enabled antd <button> — not a link, so its ?ask= prompt is in the navigate
        # action and cannot be read off the DOM before the press.
        t.gate(diag.count() == 1 and diag.is_enabled(), "Diagnose is on the incident's page for Sara")
        t.glide(diag)
        t.gate(t.wait_for(lambda: re.search(rf"/incidents/{ALERT_NS}/{re.escape(INC_NAME)}", pg.url) is not None, 30),
               f"Diagnose stayed on this incident's page (it is now {pg.url}) — a fall back to /incidents "
               "means the page's RESTAction resolved no diagnoseHref")
        t.beat(2000, "the rail opens itself")
    else:
        t.open_rail_fresh()
        t.ask(ASK)
    rail = t.rail()
    t.gate(t.wait_for(lambda: rail.count() >= 1 and rail.is_visible(), 30), "the Autopilot rail is open")
    # SEEDED WITH THE INCIDENT, two ways: the ask names it (in diagnose mode that sentence is the
    # product's own), and the rail's context strip names the page's subject — "seeing · <Name> ·
    # N widgets · <user>", read off the live rail on this very page as sara.
    t.gate(t.wait_for(lambda: asked[:60] in t.rail_text(), 60),
           f"the rail carries the ask about this incident ({asked[:60]!r})")
    t.gate(re.search(rf"seeing.*{re.escape(INC_NAME)}", t.rail_text(), re.I | re.S) is not None,
           f"the rail's context strip names {INC_NAME} — the page it is reading")
    print("  RAIL (seeded):", t.rail_text()[:400].replace("\n", " | "))
    t.beat(2500, "the rail, seeded with this incident")

    # 2. Agentiko restates the cause and where it read it.
    # The gate is the FACT, not a phrasing: the answer has to carry the probe path the analysis blames,
    # and name the event site rather than its Deployment. The prompt tells it to restate the root cause,
    # the evidence by resource, and the how-to-fix plan step by step ("Incidents", portal-protocol).
    t.caption("Agentiko restates the cause and where it read it.")
    named, last = False, None
    while time.time() - t_ask < SETTLE_MAX:
        pg.wait_for_timeout(3000)
        text = t.rail_text()
        if "Autopilot request failed" in text:
            raise SystemExit("GATE FAILED: the rail answered with a transport error")
        if text != last:
            print(f"  [{time.time() - t.t0:6.1f}s] +{time.time() - t_ask:4.0f}s | {text[-200:].replace(chr(10), ' | ')}",
                  flush=True)
            last = text
        if not named and BAD_PATH in text:
            named = True
            t.waited(t_ask, "Agentiko read the incident")
        if named and confirm_open(pg):
            break
    with open(os.path.join(t.out, "rail-diagnosis.txt"), "w") as f:
        f.write(t.rail_text())
    t.gate(named,
           f"Agentiko's answer names the probe path the analysis blames ({BAD_PATH}) — the rail is in "
           "rail-diagnosis.txt. The agent writes its own prose, so a failure here means it did not read "
           "the analysis, not that it worded it differently")
    rail_text = t.rail_text()
    print("  RAIL (answer):", rail_text[-900:].replace("\n", " | "))
    t.glide(rail, click=False)
    t.beat(4000, "the restatement, readable")

    # 3. AGENTIKO IS READ-ONLY, AND THE STORYBOARD IS WRONG ABOUT THIS. Its deployed persona says so in
    # its own first line — "You are read-only: you hold no apply tool, so a request to change the
    # platform is answered with the exact change to make and who makes it, never with a mutation of your
    # own" (cm/krateo-prompts-eng, .data.autopilot, read off 057 on 2026-10-06). So it answers with the
    # kubectl patch as TEXT and offers rail chips, and rail chips are follow-up PROMPTS, not actions: no
    # confirm can open by itself. The take of 2026-10-06 waited 785 s for one and failed here, which is
    # the gate doing its job — this recorder's own header said beat 3 is where that contradiction shows.
    # What IS true, and what this beat now films: Agentiko names the change, and SARA makes it, with the
    # incident's own Apply (button.incident-rem-apply, two ops under one confirm).
    t.caption("Agentiko is read-only. It names the exact change; Sara is the one who makes it.")
    apply_btn = pg.get_by_role("button", name="Apply", exact=True)
    t.gate(t.wait_for(lambda: apply_btn.count() == 1 and apply_btn.first.is_enabled(), 60),
           "the incident offers its own Apply to Sara — the control that opens the write confirm")
    t.beat(2500, "Sara reaches for Apply")
    t.glide(apply_btn.first)
    t.caption(f"The fix: the meetup site's health check path back to {GOOD_PATH}.")
    dlg, ok = blast_radius(t, seconds=90)
    text = dlg.inner_text()
    print("  BLAST RADIUS:", text[:900].replace("\n", " | "))
    # Either route lands here: a patchField (one PATCH, "Confirm update") or the page's own Apply driven
    # by runAction (two ops, "Confirm 2 writes"). Both are PATCHes of the event site; the recorder says
    # which, and the gates below hold for both.
    ok_label = dlg.get_by_role("button", name=OK_TEXT).first.inner_text().strip()
    aggregated = re.fullmatch(r"Confirm \d+ writes?", ok_label) is not None
    print(f"  route: {ok_label!r} — "
          f"{'the incident page’s own Apply, ops under one confirm' if aggregated else 'patchField, one PATCH'}")
    # The outcome is named by the confirm's OWN ok button, which confirmModalProps builds from the verb,
    # so that is where "this is an update" is read. The old gate scanned the whole dialog for \bupdate\b —
    # which dlg.inner_text() contains BECAUSE the ok button reads "Confirm update", so it could not go red.
    t.gate(ok_label == "Confirm update" or aggregated,
           f"the confirm names an update, not a create or a delete ({ok_label!r})")
    if aggregated:
        t.gate(re.search(r"\bPATCH\b|\bupdate\b", text.replace(ok_label, " "), re.I) is not None,
               f"the writes the aggregated confirm lists are PATCHes ({text[:160]!r})")
    t.gate(NAME in text, f"the confirm names the event site ({NAME})")
    t.gate(PLURAL in text,
           f"the fix is a patch of the event site's own kind ({PLURAL}), NOT of its Deployment — which "
           "its controller would reconcile straight back")
    t.gate(PROBE_FIELD in text,
           f"the patch sets the event site's own health check field (spec.{PROBE_FIELD}, read off the "
           'served CRD 2026-10-06: string, default "/", top-level — the one shape patchField writes)')
    # THE VALUE, read NEXT TO the field name. GOOD_PATH is "/", which occurs in "meetupsites/devday-rome",
    # in the request path and in every URL the confirm prints, so `GOOD_PATH in text` is itself a gate
    # that cannot go red — and the gate that stood here was weaker still: its left arm (BAD_PATH not in
    # text) passed whenever the dialog did not happen to mention /healthz, so nothing about the new value
    # was checked at all, under a caption that names it. Accepts the shapes the confirm can render: JSON
    # ("probePath": "/"), YAML (probePath: /) and incident-detail's own prose (setting spec.probePath
    # to /). Fail-closed on purpose, and unrehearsed — no incident existed to rehearse it against on
    # 2026-10-06 — so it prints every value it read beside the gate.
    pair = re.compile(rf'{re.escape(PROBE_FIELD)}"?\s*[:=]?\s*(?:to\s+)?"?([^\s",}}\]]+)', re.I)
    vals = [m.group(1).rstrip(".,;") for m in pair.finditer(text)]
    print(f"  spec.{PROBE_FIELD} as the confirm shows it: {vals}")
    t.gate(GOOD_PATH in vals and BAD_PATH not in vals,
           f"the confirm sets spec.{PROBE_FIELD} to {GOOD_PATH!r}, not to {BAD_PATH!r} — it reads "
           f"{vals} beside the field name ({text[:200]!r})")
    t.beat(4500, "the proposed patch")

    # 4. Sara confirms. Then verify runs, and the incident resolves on its own check.
    t.caption("Agentiko wrote nothing. Sara confirms, and the portal sends it as her.")
    t.beat(3000, "the blast radius, readable")
    t.glide(ok, click=False)
    t.mark("armed")
    t.glide(ok)
    t.mark("confirmed")
    t.beat(2000, "confirmed")
    t.gate(t.wait_for(lambda: soft(probe_value) == GOOD_PATH, 180, 5000),
           f"the event site's spec.{PROBE_FIELD} is now {GOOD_PATH!r} (kubectl get, read-only)")

    # THE BEAT THE STORYBOARD DOES NOT HAVE. The incident moves on its own spec.applied, which the
    # product's Apply sets as its second op and a patchField does not set at all. So: wait, and if it is
    # still Open, press the page's own "I applied it" — a person's gesture, with its own confirm.
    t_v = time.time()
    if not t.wait_for(lambda: soft(incident_state, INC_NAME) in ("Verifying", "Resolved"), WAIT_APPLIED, 5000):
        # The page offers ONE of three mutually exclusive controls, decided by restaction/incident-detail:
        # `canApply` requires `not $aaOk`, so "I applied it" NEVER co-exists with "Apply". This chapter's
        # incident carries a valid applyAction, so after a patch the page shows "Apply" (or "Run apply")
        # and "I applied it" is count 0 — gating on it alone was unreachable (057, 2026-10-06).
        # PREFERENCE ORDER, not or_(). A union locator resolves in DOM ORDER, and
        # incident-rem-script-actions emits run-apply FIRST, so .first on the chain picked "Run apply"
        # on every incident (measured on the demo cluster, 2026-10-06: chain DOM order ['Run apply', 'I applied it']).
        # That is a different gesture — it POSTs an IncidentApply, re-runs the script as Sara and
        # navigates away — and it is not what records the fix, which is what this beat claims.
        # "Run apply" is NOT in this list, deliberately. It POSTs an IncidentApply, re-runs the check
        # script as Sara and navigates away; it does not set spec.applied, so it does not record the fix —
        # which is exactly what this beat's caption says is happening. Accepting it as a fallback bought
        # nothing: the gate below it (spec.applied) would have gone red a minute later, after the caption
        # had already claimed it. Refuse here instead, and say what the page did offer.
        applied, applied_label = None, None
        for _nm in ("I applied it", "Apply"):
            _c = pg.get_by_role("button", name=_nm, exact=True)
            if _c.count() and _c.first.is_enabled():
                applied, applied_label = _c.first, _nm
                break
        print(f"  the control that records the fix: {applied_label!r}", flush=True)
        if applied is None:
            offered = pg.locator("button").evaluate_all(
                "els => els.map(e => (e.innerText || '').trim()).filter(Boolean).slice(0, 25)")
            print(f"  no record-the-fix control on the incident; buttons: {offered}", flush=True)
        t.gate(applied is not None,
               "the incident offers the control that records the fix — “I applied it” or “Apply”, "
               "whichever restaction/incident-detail chose for this incident. “Run apply” does not "
               "count: it re-runs the check script and leaves spec.applied unset, so it cannot back "
               "the caption this beat burns")
        t.caption("The patch is in. Sara records it on the incident, and the controller verifies.")
        t.glide(applied)
        dlg2, ok2 = blast_radius(t)
        print("  BLAST RADIUS (applied):", dlg2.inner_text()[:400].replace("\n", " | "))
        t.beat(3000, "the second blast radius")
        t.glide(ok2)
        t.beat(1500, "recorded")
        t.gate(t.wait_for(lambda: soft(incident_applied, INC_NAME), 120, 5000),
               "the incident records the fix as applied (kubectl get, read-only)")
    else:
        print("  (the incident moved off Open on its own — the write that records it came with the fix)")
    t.gate(t.wait_for(lambda: soft(incident_state, INC_NAME) in ("Verifying", "Resolved"), 180, 5000),
           "the incident moved on (Verifying)")
    t.caption("The controller now runs the verify script in its read-only sandbox.")
    t.beat(3500, "verifying")
    # THE CHAPTER ENDS AT THE SITE RECOVERING — The owner's decision, 2026-10-07. It used to wait for the
    # incident to read Resolved, and that is UNREACHABLE on 057: status.howToFix.verify's first line is
    # `d=$(kubectl get deployment … -o json) || exit 2`, and the check sandbox cannot read the cluster.
    # Take 2 recorded verify exit=2 SEVENTEEN times in a row while the subject was healthy the whole
    # while (deployment liveness path /, 1/1 ready, pod 0 restarts, composition Ready=True/Synced=True):
    # a correct fix sitting unverifiable behind a check that never executes. Filed as
    # krateo-platformops/alert-provider#59, which also covers the worse half — exit 2 is retried forever
    # and never surfaced, so "still settling" and "has never once run" look identical from outside.
    # Dropped with it: the "by the verify script" metaItem gate and the "a Resolved incident offers no
    # Close" gate, both of which need state Resolved. The loop the chapter shows is still whole:
    # failure, diagnosis, a human confirm, recovery.
    t.marks.setdefault("waits", []).append((t_v, time.time()))
    t.caption("Sara confirmed. The write went in as her.")
    t.beat(3500, "confirmed, settling")

    # The chapter's stated end state: the event site itself is Ready again.
    wait_captioned(t, lambda: (lambda c: c and c["status"] == "True")(soft(composition_condition, "Ready")),
                   f"Ready=True on {NAME} (kubectl get, read-only)",
                   "The meetup site is Ready again, {m} min {s} s after the fix.", max_s=WAIT_READY)
    pg.goto(f"{rc.URL}/compositions/{NAMESPACE}/{NAME}", wait_until="domcontentloaded")
    t.beat(5000, "the meetup site")
    card = pg.locator(".ant-card").filter(has_text=re.compile(r"^\s*CONDITIONS", re.I)).first
    rdy = card.locator(".ant-list-item").filter(has_text=re.compile(r"^Ready\b")).first
    _ok = reload_until(t, lambda: rdy.count() == 1 and "True" in rdy.inner_text(), 180)
    print(f"  CONDITIONS-CARD DIAGNOSIS: {t.diagnosis}", flush=True)
    closing, ending = card, "conditions-card"
    if not _ok:
        # FALL BACK RATHER THAN SPEND THE FIXTURE — team-lead's call, 2026-10-07, and it is a resource
        # decision rather than a gate being weakened. Both endings show the SAME FACT: the claim is "the
        # meetup site is Ready again", and the Compositions list reading `Ready · Synced · Converged` is
        # that claim shown. The captions name no route, so neither branch can outrun its own pixels.
        # The list is a DIFFERENT snowplow key from the detail page — measured 2026-10-07, the detail
        # page served `└─Pending` while the list served `Ready · Synced · Converged` for the same
        # composition in the same browser minute — so one page being frozen does not imply the other is.
        # This is still a gate: if the list is stale too, inside its own bound, the take fails.
        # The diagnosis above is printed either way, which is the measurement that actually matters.
        ending = "compositions-list"
        print("  the Conditions card never moved — falling back to the Compositions list", flush=True)
        pg.goto(f"{rc.URL}/compositions", wait_until="domcontentloaded")
        t.beat(4000, "the Compositions list")
        listrow = pg.locator(".ant-table-row").filter(has_text=NAME).first
        t.gate(reload_until(t, lambda: listrow.count() == 1
                            and re.search(r"\bReady\b", listrow.inner_text()) is not None, 120),
               f"the Compositions list shows {NAME} Ready — the Conditions card was stale, so the same "
               "fact is read off a page that is not. If this is stale too, the take fails")
        print("  LIST ROW:", listrow.inner_text().replace("\n", " | ")[:160], flush=True)
        closing = listrow
    print(f"  ENDING USED: {ending}", flush=True)
    closing.scroll_into_view_if_needed()
    t.glide(closing, click=False)
    t.caption("Fixed at the source: the next deploy keeps the fix.")
    t.beat(4500, "closing card")
    t.mark("end")


rc.run(A.out, take, f"ch5-agentiko-{NAME}.mp4", persona="sara", cut_waits_default=True)
