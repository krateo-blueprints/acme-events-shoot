"""Chapter 5 by hand (Sara): an alert opens an incident, and its fix is applied and verified.

Track A. The DevDay Milan team orders an event site with their own convention — health check path
/healthz — on a web server that answers 404 there. The liveness probe fails, the kubelet restarts the
container, Kubernetes writes Unhealthy events, and the alert sre-probe-failing (threshold 6 above,
interval 15m) fires. An Incident opens with its root cause already worked out, and Sara applies the fix
to the EVENT SITE, not to its Deployment: one value, the path back to /.

SELECTORS, read off the live portal on 057 as Sara (pw-profile-sara, read-only) and REHEARSED there on
2026-10-06 against the 36 real incidents — every selector below was resolved in a browser except the
four marked UNVERIFIED. First on frontend 1.6.96, then RE-RUN on 1.6.97 after 057 rolled mid-rehearsal
(22:49 UTC): every one of them passed unchanged on both, which is why the pin below is 1.6.97.
The incident pages are CR-driven (Flex page-incidents / page-incident-detail), not React pages:
  /incidents              PageHeader "Incidents"; state filters "All | Analyzing | Open | Verifying |
                          Resolved | Closed" — a Listie with rowVariant chip (incidents-status-chips),
                          so each IS an antd Button whose textContent is the word then its count
                          ("Open" + "30"), each navigating to /incidents?status=<key>. A chip keeps
                          matching the same regex once it is the active one.
                          A .ant-table-row per incident, SIX columns: a blank-titled severity dot,
                          then INCIDENT · ROOT CAUSE · STATE · FIRINGS · AGE. INCIDENT is the ALERT's
                          displayName ("Readiness or liveness probe failing"), NOT the composition —
                          so a row is found by its ROOT CAUSE text, and clicking it navigates to the
                          detail page.
                          TWO things decide how that row is found, both read off incidents-table and
                          incidents-list on 057:
                            · the ROOT CAUSE cell is CUT by the table's own jq at 109 characters plus
                              "…", so the needle below is 48 — well inside the cut. (Measured: a
                              109-character needle still matches, a 120-character one does not.)
                            · the table paginates at defaultPageSize 15 and the list is newest first
                              (incidents-list: sort_by(.triggeredAt) | reverse), so only the newest 15
                              of the 30 Open incidents are in the DOM at once. This chapter's incident
                              is minutes old when it is filmed, so it is row 1 — but a rehearsal
                              against an OLDER incident finds nothing, which is why the row gate
                              prints the page it actually saw.
  /incidents/{ns}/{name}  title = the alert's displayName, a state pill (Open red / Verifying orange /
                          Resolved green), buttons Diagnose · Close · Discard, a chip
                          "Alert: <displayName>" and, when the analysis read a composition, a link chip
                          "<plural>/<name> · <namespace>".
                          Sections SUMMARY ("What happened:" / "Why:" / "How to fix:"), WHAT HAPPENED
                          (tabs "N resources" / "N sources"), WHY DID IT HAPPEN (tabs "Reasoning trace"
                          / "Verdict"), HOW TO FIX (STEP 1 Precondition · STEP 2 Review & apply ·
                          STEP 3 Verify · OPTIONAL Rollback), then tabs Involved resources ·
                          "Check history · N" (ONE tab, the count inside its own label) ·
                          Similar incidents. Rehearsed on sre-probe-failing-20261004-224520: the seven
                          tabs read exactly "5 resources", "5 sources", "Reasoning trace", "Verdict",
                          "Involved resources", "Check history · 20", "Similar incidents".
                          Step 2's lead reads, verbatim from incident-detail's own jq:
                            "The fix is one Kubernetes API write: update <resource>/<name> in <ns>,
                             setting <path> to <value>. Apply sends it as you, after a confirmation
                             that shows the exact request, then marks this incident applied: …"
                          A Resolved incident carries a meta field "Resolved · <rel> by the verify
                          script" and loses its Close button (canClose is false once Resolved).
  Apply                   one button, label "Apply" (Button widget incident-rem-apply, icon fa-play).
                          Rehearsed: on an Open incident whose analysis wrote an applyAction, exactly
                          one button is named "Apply" and it is enabled; on a Resolved one there is
                          none (the RA's $canApplyAction needs state Open and spec.applied unset).

                          "Confirm 2 writes" is now SETTLED FROM SOURCE, not derived. The chain, read
                          end to end on 2026-10-06 without ever clicking Apply:
                            1. incident-rem-apply's widgetDataTemplate (forPath actions) builds
                               rest[0].ops as a TWO-element list: { resourceRefId: "apply-target-" +
                               (verb|ascii_downcase), payload: $a.payload } then
                               { resourceRefId: "apply-mark-incident", payload: {spec:{applied:true}} }.
                               Its resourcesRefsTemplate emits the matching ref per verb; the
                               incident-detail RESTAction normalises status.howToFix.applyAction.verb
                               ("patch" on every live incident) to the HTTP method, which is what the
                               select(.verb == "PATCH") iterators match.
                            2. useHandleActions.ts runRest: `if (action.ops)` → runRestOps.
                            3. runRestOps builds one WriteOp per entry and calls runRestSet.
                            4. runRestSet: buildBlastRadiusSet(ops) → { kind: 'set', count: ops.length }
                               → ONE ctx.confirm for the whole set. (The sandboxConfined skip cannot
                               apply: runRestOps passes no sandboxNamespace.)
                            5. confirmModalProps.ts buildConfirmModalProps: for a set BOTH the title
                               and the okText are `Confirm ${radius.count} writes` — always plural,
                               there is no singular branch — and the body is BlastRadiusConfirm, which
                               carries data-testid="blast-radius-confirm".
                          So the Apply confirm is titled AND buttoned "Confirm 2 writes". The gate below
                          stays the general regex because the same helper also passes the create-form
                          confirm in segment 1, where the radius is scalar and the okText is
                          "Confirm create" (okText = "Confirm " + VERB_INTENT[verb]:
                          PATCH→update, PUT→replace, POST→create, DELETE→delete. "Confirm write" is the
                          scalar TITLE, never an okText, and was dropped from the regex.)

WHERE CHAPTER 2 MUST PUT THE BLUEPRINT, settled on 2026-10-06 and NOT a chapter-5 question any more.
Beat 1 films /blueprints as luca, and today that page reads "No data" for luca AND for sara. The cause
is RBAC, not missing data: all 50 CompositionDefinitions on 057 live in krateo-system, and demo-system's
Role devs-get-list-any-compositiondefinitions-in-demo-namespace grants `devs` get/list on
compositiondefinitions IN DEMO-SYSTEM ONLY. `kubectl auth can-i list compositiondefinitions
-n krateo-system` as luca/devs and sara/sre is "no"; as paolo/admins it is "yes" — which is why paolo
sees blueprints and the two demo users do not. So unless chapter 2 installs the EventSite
CompositionDefinition INTO demo-system, no EventSite card will ever appear on luca's /blueprints and
beat 1 cannot be filmed as luca at all. The card gate below names this, so a rehearsal says which of the
two it is: the blueprint missing, or the blueprint in the wrong namespace.

NOT YET VERIFIED, and marked at each use below. Chapter 2 has not been filmed, so the EventSite
blueprint does not exist on 057 and nothing about it can be read:
  • PLURAL / GROUP — the kind's plural and API group (the create form, the applyAction's resource,
    the composition chip's label all carry it).
  • PROBE_LABEL / PROBE_FIELD — the create form's label for the health check path and the spec field
    it writes. The storyboard calls the field spec.probePath; the blueprint's values.schema.json
    decides, and alphabetical ordering decides where the field sits in the form.
  • (RESOLVED 2026-10-06.) PAGE_ROUTE and the table's columns are no longer unknown: chapter 3's page is
    installed as krateo-system/event-health (kind EventHealth, instance event-health) and routes at
    /event-health — NOT /event-sites, which was renamed because it collided with the blueprint's own
    plural `eventsites`. Its Table widget event-health-table has six columns (Event site · Namespace ·
    Image · Replicas · Feedback form · Health) and its RESTAction event-health-health computes `health`
    as Ready / Failing / Progressing. What is NOT resolved is who may read it — see the preflight.
  • DEPLOY_LABEL — restarts are counted off the Deployment core-provider labels with
    krateo.io/composition-name, then its own selector. That labelling is core-provider's and is
    verified on other chart-rendered objects on 057; the Deployment's name is the chart's, so it is
    never assumed.
  • That the incident-agent's analysis names /healthz and targets the EventSite at all (beats 4 and 5).
    That is the chapter's whole claim and it is a model's output, so both are gates and neither is
    captioned as certain before the gate passes. Budget for retries: on 2026-10-06, 10 of the 36
    incidents on 057 had NO rootCause at all — three of the nine sre-probe-failing ones among them —
    with status.error reading "The analysis returned no output.", "The analysis was interrupted: the
    alert-provider restarted before it finished.", "The analysis failed: Response ended prematurely"
    and "503 Server Error … krateo-agent-gateway". The list paints those rows "analysis failed". So
    roughly one analysis in four produces nothing to film, and the fix is to re-run the beat, not to
    relax the gate.
Every one of these is a t.gate: a rehearsal (NO_VIDEO=1) fails loudly on the first one that is wrong.
Fix the selector; do not film around it.

RBAC, read off 057 (read-only) and re-checked with `kubectl auth can-i --as <user> --as-group <group>`
on 2026-10-06: the `sre` group — Sara — has get/list/patch on composition.krateo.io/* in demo-system
(Role sre-get-list-patch-any-composition-in-demo-namespace) and, through the ClusterRole
krateo-incident-responder, list/patch on incidents cluster-wide (both "yes"). So Sara can Apply (both
writes) but CANNOT CREATE a composition — create in demo-system is `devs` only (Role
devs-create-get-list-any-composition-in-demo-namespace; luca/devs "yes", sara/sre "no"). Beat 1 is
therefore filmed from the ordering team's own account (ORDER_PERSONA, default luca), which is also what
the storyboard says happens — "Another team orders an event site".

TWO SEGMENTS, as in chapters 1 to 3, split where the storyboard already cuts (beat 3, "Cut, captioned
with the real wait"). Segment 1 is beats 0 to 2, as ORDER_PERSONA: the order and the site going
Failing. Then the cluster takes its own time: six Unhealthy events must reach the alert, which
evaluates every 15 minutes, and the incident-agent then has to analyse. Segment 2 (--from-incident) is
beats 3 to 8, as Sara: the incidents list through the resolved incident and the healthy row. The wait
between them is real and is captioned with its real length in segment 2's opening beat.

Usage: python3 rec_ch5.py OUT_DIR --name devday-milan [--from-incident]
       (env NO_VIDEO=1, CAPTIONS=off, HEADED=1, FRONTEND, NAMESPACE, ORDER_PERSONA,
        PLURAL, GROUP, PROBE_LABEL, PROBE_FIELD, PAGE_ROUTE, IMAGE)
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

FROM_INCIDENT = "--from-incident" in sys.argv
if FROM_INCIDENT:
    sys.argv.remove("--from-incident")
A = rc.args("ch5-take")
NAME = A.name
NAMESPACE = os.environ.get("NAMESPACE", "demo-system")
# 1.6.97: 057 rolled 1.6.96 -> 1.6.97 at 22:49 UTC on 2026-10-05, mid-rehearsal. Every selector
# in this file was re-run against 1.6.97 the same evening and passed unchanged.
FRONTEND = os.environ.get("FRONTEND", "1.8.0")
# Beat 1 is not Sara's: demo-system grants create on composition.krateo.io only to `devs`, and the
# storyboard has another team place the order anyway.
ORDER_PERSONA = os.environ.get("ORDER_PERSONA", "luca")
PERSONA = "sara" if FROM_INCIDENT else ORDER_PERSONA

# The alert that opens the incident. Read off 057: spec.displayName "Readiness or liveness probe
# failing", interval 15m, threshold 6 above, where
#   ResourceAttributes['telemetry.source'] = 'k8s-events'
#   AND JSONExtractString(Body, 'object', 'reason') = 'Unhealthy'
# — which is exactly the storyboard's "six Unhealthy events in 15 minutes".
ALERT = os.environ.get("ALERT", "sre-probe-failing")
ALERT_TITLE = os.environ.get("ALERT_TITLE", "Readiness or liveness probe failing")
ALERT_NS = os.environ.get("ALERT_NS", "krateo-system")

# UNVERIFIED — chapter 2 derives all four from the blueprint that does not exist yet.
GROUP = os.environ.get("GROUP", "composition.krateo.io")
# The chart name chapter 2 published — what the /blueprints CARD reads. The card shows the blueprint's
# name, not its Kind, so matching on "EventSite" finds nothing.
BLUEPRINT = os.environ.get("BLUEPRINT", "event-site")
PLURAL = os.environ.get("PLURAL", "eventsites")
PROBE_LABEL = os.environ.get("PROBE_LABEL", "health check path")
PROBE_FIELD = os.environ.get("PROBE_FIELD", "probePath")
BAD_PATH = os.environ.get("BAD_PATH", "/healthz")
GOOD_PATH = os.environ.get("GOOD_PATH", "/")
IMAGE = os.environ.get("IMAGE", "ghcr.io/krateo-blueprints/event-site-app:0.1.0")
SURVEY = os.environ.get("SURVEY", "DevDay Milan feedback")
# VERIFIED on the demo cluster, 2026-10-06: chapter 3's page is installed and routes here. The slug is event-health,
# not event-sites — the old name collided with the blueprint's plural `eventsites` and was renamed.
PAGE_ROUTE = os.environ.get("PAGE_ROUTE", "/event-health")

# The alert needs six Unhealthy events and evaluates every 15 minutes; the analysis follows. Both
# waits are real, captioned with their real length, and marked so CUT_WAIT shortens the mp4 without
# hiding them.
WAIT_FAILING = int(os.environ.get("WAIT_FAILING", "600"))     # restarts to appear
WAIT_INCIDENT = int(os.environ.get("WAIT_INCIDENT", "2700"))  # the alert to fire and be analysed
WAIT_RESOLVED = int(os.environ.get("WAIT_RESOLVED", "900"))   # the verify script's settle window


# -- read-only cluster helpers ---------------------------------------------------------------------
# Every one of these goes through rc.kget, which passes --kubeconfig AND --context explicitly and
# raises on a non-zero exit: a check that could not run proves nothing.

def kjson(*a):
    return json.loads(rc.kget(*a, "-o", "json"))


def composition():
    """The EventSite claim, or None when it is not there.

    ONLY a genuine NotFound returns None. This used to catch SystemExit — which rc.kget raises for ANY
    non-zero kubectl exit — so a kind that was not served at all, or an RBAC denial, read as "no
    composition yet": the preflight then called the name fresh and the take opened a browser on a
    chapter that could not be filmed. A check that could not run proves nothing."""
    r = subprocess.run(rc.KUBECTL + ["-n", NAMESPACE, "get", f"{PLURAL}.{GROUP}", NAME, "-o", "json"],
                       capture_output=True, text=True, timeout=60)
    if r.returncode == 0:
        return json.loads(r.stdout)
    blob = r.stdout + r.stderr
    if "NotFound" in blob or "not found" in blob:
        return None
    raise SystemExit(f"cannot tell whether {PLURAL}.{GROUP}/{NAME} exists in {NAMESPACE}: {blob.strip()}")


def restarts():
    """Container restarts across the pods of the Deployment this composition renders.

    The Deployment's NAME is the chart's and is never assumed; it is found by the label core-provider
    stamps on every object a composition renders (krateo.io/composition-name), and its own
    spec.selector then finds the pods. UNVERIFIED only in that the chart must render a Deployment —
    which is what chapter 2 draws first."""
    deploys = kjson("-n", NAMESPACE, "get", "deployments",
                    "-l", f"krateo.io/composition-name={NAME}").get("items", [])
    total = 0
    for d in deploys:
        sel = ",".join(f"{k}={v}" for k, v in (d["spec"]["selector"].get("matchLabels") or {}).items())
        if not sel:
            continue
        for pod in kjson("-n", NAMESPACE, "get", "pods", "-l", sel).get("items", []):
            total += sum(c.get("restartCount", 0) for c in pod.get("status", {}).get("containerStatuses", []))
    return total, len(deploys)


def unhealthy_events():
    """Unhealthy events in the namespace — the rows the alert counts, read where Kubernetes writes them."""
    out = kjson("-n", NAMESPACE, "get", "events", "--field-selector", "reason=Unhealthy")
    return [e for e in out.get("items", []) if NAME in (e.get("involvedObject", {}).get("name") or "")]


def analysis_of(inc):
    """Only the STRUCTURED analysis — root cause, the fix, the resources it read, the trace. NOT
    status.report, which is the analyst's prose and enumerates every object in the alert's window.
    The keys are the live ones, read off a real incident on 057: analyzedResources with a z."""
    st = inc.get("status") or {}
    return json.dumps({k: st.get(k) for k in
                       ("rootCause", "howToFix", "analyzedResources", "reasoningTrace")})


def this_incident():
    """The Incident this chapter is about: opened by ALERT, whose ANALYSIS names this composition,
    newest first. None until it exists.

    MATCHING THE WHOLE status WAS A BUG, and it became load-bearing on 2026-10-07 when two subjects were
    deliberately failing at once (devday-milan for this chapter, devday-bologna for track B's). The alert
    is cluster-wide, so status.report of EITHER incident can name BOTH compositions, and matching the
    report would let this chapter select the other chapter's incident. Track B hit and fixed this first;
    the same fix is here."""
    items = kjson("-n", ALERT_NS, "get", "incidents.observability.krateo.io",
                  "-l", f"observability.krateo.io/alert={ALERT}").get("items", [])
    mine = [i for i in items if NAME in analysis_of(i)]
    mine.sort(key=lambda i: i.get("spec", {}).get("triggeredAt", ""), reverse=True)
    return mine[0] if mine else None


def incident_state(name):
    return rc.kget("-n", ALERT_NS, "get", "incidents.observability.krateo.io", name,
                   "-o", "jsonpath={.status.state}").strip()


# -- gestures --------------------------------------------------------------------------------------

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


def confirm(t, caption):
    """THE ONE HITL GATE every mutating write passes through (confirmModalProps.ts): it names the
    verb, the cluster, the namespace and the payload before anything is written.

    The okText alternatives are the complete set that buildConfirmModalProps can produce, read off
    confirmModalProps.ts and BlastRadiusConfirm.tsx on 2026-10-06 (frontend 1.6.96/1.6.97, the
    two are identical here): a SET gives
    `Confirm ${count} writes` (always plural — there is no singular branch), and a scalar gives
    "Confirm " + VERB_INTENT[verb], i.e. create / update / replace / delete. "Confirm write" is the
    scalar modal's TITLE and never its button, so it is not in this regex; "replace" (PUT) was missing
    and is. The union stays because this helper passes both of this chapter's confirms: segment 1's
    create (scalar POST, "Confirm create") and segment 2's Apply (set of 2, "Confirm 2 writes")."""
    pg = t.pg
    ok = re.compile(r"^Confirm (\d+ writes|create|update|replace|delete)$")
    dlg = pg.get_by_role("dialog").filter(has=pg.get_by_role("button", name=ok)).last
    t.gate(t.wait_for(lambda: dlg.count() >= 1 and dlg.is_visible(), 60), "the blast-radius confirm opened")
    t.gate(pg.get_by_test_id("blast-radius-confirm").count() >= 1,
           "the confirm is the structured blast radius, not a bare Are you sure?")
    t.caption(caption)
    print("  BLAST RADIUS:", dlg.inner_text()[:700].replace("\n", " | "))
    t.beat(4000, "blast radius, readable")
    t.glide(dlg.get_by_role("button", name=ok).first)
    t.beat(1500, "confirmed")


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
    t.pg.keyboard.press("Escape")  # in case anything opened a popup on the way
    print(f"  unfold: {opened} panel(s) opened, {skipped} skipped", flush=True)
    if opened:
        t.beat(1200, f"{opened} section(s) opened")
    return opened


def page_row(t, max_s=120):
    """The Event sites page's row for this composition, and its health word.

    UNVERIFIED: chapter 3 publishes this page, so neither its route nor its table exists on 057 yet.
    Both are gates — a rehearsal says exactly which one is wrong."""
    pg = t.pg
    pg.goto(f"{rc.URL}{PAGE_ROUTE}", wait_until="domcontentloaded")
    t.beat(5000, "Event sites")
    t.gate(t.wait_for(lambda: pg.locator(".ant-table-row").count() >= 1, 60),
           f"the Event sites page rendered its table at {PAGE_ROUTE} (UNVERIFIED route — chapter 3 publishes it)")
    row = pg.locator(".ant-table-row").filter(has_text=NAME).first
    t.gate(t.wait_for(lambda: row.count() == 1, max_s, 5000), f"the Event sites page has a row for {NAME}")
    row.scroll_into_view_if_needed()
    return row


def row_health(t, row, word, max_s=300, required=True):
    """Hold on the page until the row's health reads `word`, reloading. The page is live data, so the
    only honest wait is on the page itself.

    The three words are the page's own, read off 057 on 2026-10-06: the RESTAction event-health-health
    computes `health` as Ready if any condition is Ready=True, else Failing if any condition is False,
    else Progressing.

    required=False for a TRANSIENT. "Progressing" is the window between the claim being accepted and its
    first condition going False, which on a fast render is seconds long; a take that blinks and misses it
    is not a product failure, and making it fatal threw away the whole chapter for a word nothing later
    depends on. A missed transient is reported and filmed past; a missed END STATE still fails."""
    pg = t.pg
    t_from = time.time()
    while time.time() - t_from < max_s:
        try:
            if re.search(rf"\b{word}\b", row.inner_text()):
                break
        except Exception:
            pass
        t.beat(10000, f"waiting for the row to read {word} — reload")
        pg.reload(wait_until="domcontentloaded")
        t.beat(4000, "reloaded")
        row = pg.locator(".ant-table-row").filter(has_text=NAME).first
    else:
        if not required:
            print(f"  (transient) {NAME}'s row never read {word} within {max_s}s — it had already moved "
                  "on. Not fatal: no later gate depends on it.", flush=True)
            return pg.locator(".ant-table-row").filter(has_text=NAME).first
        raise SystemExit(f"GATE FAILED: {NAME}'s row did not read {word} within {max_s}s")
    if time.time() - t_from > 20:
        t.marks.setdefault("waits", []).append((t_from + 6, time.time()))
    print(f"  ROW: {row.inner_text().replace(chr(10), ' | ')}")
    t.gate(True, f"the row's health reads {word}")
    t.glide(row, click=False)
    return row


# -- segment 1: beats 0 to 2 -------------------------------------------------------------------------

def take_order(t):
    """The order with /healthz, and the site that keeps restarting. Filmed as ORDER_PERSONA."""
    pg = t.pg
    print(f"name: {NAME}  namespace: {NAMESPACE}  path: {BAD_PATH}  persona: {ORDER_PERSONA}")

    # 0. Cover and opening card. The chapter opens here; segment 2 re-enters on the cut.
    pg.goto(f"{rc.URL}/blueprints", wait_until="domcontentloaded")
    t.beat(6000, "Blueprints")
    rc.signed_in(t, "/blueprints", persona=ORDER_PERSONA)
    t.mark("open")
    t.caption("15:30, on call. Nobody files a ticket. The alert does.")
    t.beat(4500, "opening card")

    # 1. Order devday-milan with the team's own health check path.
    # UNVERIFIED: the EventSite card and its create form are chapter 2's. The gesture is rec_ch1's,
    # proven on 2026-10-02 for a CompositionDefinition's card: Create → the Create composition form.
    t.caption(f"Another team orders an event site. Its health check path is {BAD_PATH}.")
    # The card carries the BLUEPRINT's name, not its Kind: it reads "event-site", so /EventSite/i matched
    # zero cards live (057, 2026-10-06). BLUEPRINT is the chart name chapter 2 published.
    card = pg.locator(".ant-card").filter(has_text=re.compile(re.escape(BLUEPRINT), re.I)).first
    if not t.wait_for(lambda: card.count() >= 1, 60):
        # Two different failures look the same from here, so name both. On 2026-10-06 this page read
        # "No data" for luca AND sara: `devs` can list compositiondefinitions in demo-system only, and
        # every CompositionDefinition on 057 is in krateo-system. So an empty page means the blueprint
        # is in the wrong namespace for this persona; a page with other cards and no EventSite means
        # chapter 2 has not installed it.
        print(f"  .ant-card on {rc.URL}/blueprints as {ORDER_PERSONA}: {pg.locator('.ant-card').count()}")
        print("  page text:", pg.locator("main").last.inner_text().replace("\n", " | ")[:300])
    t.gate(card.count() >= 1,
           "the EventSite blueprint has a card under Blueprints (UNVERIFIED — chapter 2 installs it, "
           f"and must install it INTO {NAMESPACE}: `devs` cannot list compositiondefinitions in "
           "krateo-system, so a blueprint installed there is invisible to this persona)")
    t.glide(card.get_by_role("button", name="Create"))
    t.gate(t.wait_for(lambda: pg.get_by_role("heading", name="Create composition").count() == 1, 60),
           "the Create composition form opened")
    t.beat(2000, "create composition")

    # CASE-INSENSITIVE and anchored at the label's leading text. The portal renders each label as
    # "<name> *<description>" with no separator, so an exact match never fits and \b never fires on an
    # OPTIONAL field ("imageThe container image…"). Case mattered too: the schema's titles are lower-case
    # ("health check path", "survey title") but the portal title-cases some labels, and a case-sensitive
    # regex quietly matched nothing.
    item = lambda rx: pg.locator(".ant-form-item").filter(
        has=pg.locator(".ant-form-item-label", has_text=re.compile(rx, re.I))).first
    t.type_slow(item(r"^\s*Name").locator("input").first, NAME, delay=55)
    pick(pg, item(r"^\s*(Composition )?namespace"), NAMESPACE)
    # EVERY OTHER FIELD IS BEHIND A FOLD. event-site marks nothing required, so Name and the namespace
    # (which the portal adds itself) are the only two on show; image, surveyTitle and probePath are all
    # under "Advanced · N settings". Scoped to the form, because unscoped the first two
    # [aria-expanded=false] on this page are the top bar's project picker and the account menu.
    unfold(t, root=pg.locator("form").first)
    img = item(r"^\s*image")
    if img.count():
        t.type_slow(img.locator("input").first, IMAGE, delay=20)
    survey = item(r"^\s*(survey|feedback)")   # alternation needs the group: `^\s*survey|feedback` is
                                              # "starts with survey" OR "contains feedback" anywhere.
    if survey.count():
        t.type_slow(survey.locator("input").first, SURVEY, delay=25)
    # THE FAILURE, set on camera. The label is the schema's `title`, which on event-site 0.1.0 reads
    # "health check path" for spec.probePath (read out of the chart's values.schema.json, 2026-10-06).
    probe = item(rf"^\s*{re.escape(PROBE_LABEL)}")
    t.gate(probe.count() == 1,
           f"the create form has a {PROBE_LABEL!r} field (its schema title; spec.{PROBE_FIELD})")
    # IN THE DOM IS NOT ON SCREEN — see rec_ch4.field(). A field inside a panel unfold() did not open is
    # found and then unreachable, and typing into it dies 30 s later complaining about scrolling.
    t.gate(t.wait_for(lambda: probe.locator("input").first.is_visible(), 10),
           f"the {PROBE_LABEL!r} field is on screen, not just in the DOM — if this fails its panel is "
           "still collapsed and unfold() did not reach it")
    box = probe.locator("input").first
    t.type_slow(box, BAD_PATH, delay=70)
    # READ IT BACK. type_slow commits nothing on a Select and silently drops characters on a control that
    # is not a plain input, and THE FAILURE THIS CHAPTER IS ABOUT is this one value: a mangled path would
    # film as a different failure and only surface an hour later, after the incident had opened on it.
    got = (box.input_value() or "").strip()
    t.gate(got == BAD_PATH, f"the health check path field holds {BAD_PATH!r} (it holds {got!r})")
    # "answers 404 there" was never read by anything — no gate in this file ever sees a status code, and
    # a liveness probe fails the same way on a 404, a refused connection or a timeout. Narrowed to what
    # the restart gate below actually proves.
    t.caption(f"Their convention is {BAD_PATH}. The event site's web server does not serve that path.")
    t.beat(3500, "the path, typed")

    t.glide(pg.get_by_role("button", name=re.compile("Review")))
    t.beat(2500, "review")
    t.glide(pg.get_by_role("button", name="Create composition"))
    confirm(t, "The blast radius: one event site, in this namespace, before it is written.")
    t.gate(t.wait_for(lambda: composition() is not None, 180, 5000),
           f"the composition {NAME} exists in {NAMESPACE} (kubectl get, read-only)")
    t.caption("Ordered. Krateo creates the feedback form and the check-in VM, then the web app.")
    t.beat(3500, "ordered")

    # 2. The Event sites page: Progressing, then Failing.
    row = page_row(t)
    t.caption("The web app starts, then keeps restarting.")
    row = row_health(t, row, "Progressing", max_s=300, required=False)
    row = row_health(t, row, "Failing", max_s=WAIT_FAILING)

    # The real failure, read where Kubernetes records it: the restarts, not the page's word for them.
    t_r = time.time()
    t.gate(t.wait_for(lambda: restarts()[0] > 0, WAIT_FAILING, 15000),
           "the container is restarting — restartCount > 0 (kubectl get pods, read-only)")
    n, deploys = restarts()
    print(f"  restarts: {n} across {deploys} deployment(s) labelled krateo.io/composition-name={NAME}")
    if time.time() - t_r > 20:
        t.marks.setdefault("waits", []).append((t_r + 6, time.time()))
    # THE PROBE, not just "something restarted". restartCount proves a restart; it does not say the
    # LIVENESS PROBE caused it, which is what the caption claims and what the alert counts. Kubernetes
    # records that in the Unhealthy event's own message, so it is read there.
    evs = unhealthy_events()
    probe_evs = [e for e in evs if "Liveness probe failed" in (e.get("message") or "")]
    for e in evs[:4]:
        print("  EVENT:", e.get("reason"), "·", (e.get("message") or "").replace("\n", " ")[:120])
    t.gate(probe_evs,
           f"Kubernetes wrote Unhealthy events naming the liveness probe ({len(probe_evs)} of "
           f"{len(evs)} Unhealthy events on {NAME})")
    t.caption(f"The liveness probe fails, so the kubelet restarts the container — {n} times so far.")
    t.beat(4500, "the restarts")
    # THE ALERT'S OWN NUMBERS, so "six in fifteen minutes" is the cluster's and not the storyboard's.
    al = (json.loads(rc.kget("-n", ALERT_NS, "get", "alerts.observability.krateo.io", ALERT,
                             "-o", "json")).get("spec") or {})
    print(f"  ALERT {ALERT}: interval={al.get('interval')!r} threshold={al.get('threshold')!r}")
    t.gate(str(al.get("threshold")) == "6" and str(al.get("interval")).startswith("15"),
           f"the alert really is six in fifteen minutes (threshold={al.get('threshold')!r}, "
           f"interval={al.get('interval')!r}) — the number the caption says out loud")
    t.caption(f"Kubernetes writes an Unhealthy event each time — {len(probe_evs)} so far. "
              "Six in fifteen minutes fire the alert.")
    t.beat(4000, "closing card — segment 1")
    t.mark("end")


# -- segment 2: beats 3 to 8 -------------------------------------------------------------------------

def take_from_incident(t):
    """The incident, its fix, the confirm, the verify, the healthy row. Filmed as Sara."""
    pg = t.pg

    # 3. The cut: the alert fired and an incident opened. The wait is the cluster's, stated as it is.
    inc = this_incident()
    if inc is None:
        t_w = time.time()
        print(f"  waiting for an incident from {ALERT} naming {NAME} (up to {WAIT_INCIDENT}s)…", flush=True)
        while inc is None and time.time() - t_w < WAIT_INCIDENT:
            time.sleep(20)
            inc = this_incident()
    t.gate(inc is not None,
           f"an incident opened from {ALERT} and its analysis names {NAME} "
           "(UNVERIFIED until it happens — the analysis is the incident-agent's)")
    inc_name = inc["metadata"]["name"]
    ev = unhealthy_events()
    print(f"  incident: {inc_name}  state: {inc['status'].get('state')}  "
          f"firings: {inc['status'].get('firings')}  Unhealthy events on {NAME}: {len(ev)}")
    t.gate(inc["spec"].get("trigger") == "alert",
           f"the incident was opened by an alert, not a person (trigger={inc['spec'].get('trigger')!r})")
    t.gate(incident_state(inc_name) == "Open", f"the incident {inc_name} is Open")
    # THE ANALYSIS MUST BE ABOUT THIS COMPOSITION, not merely mention it. With two subjects failing at
    # once (2026-10-07: devday-milan here, devday-bologna on track B) these two gates are what keep the
    # chapters apart. The root cause is what beat 5 films in the list row and what the caption restates;
    # the applyAction is what the confirm will carry.
    _stmt = (inc["status"].get("rootCause") or {}).get("statement", "")
    t.gate(NAME in _stmt,
           f"the incident's ROOT CAUSE names {NAME} — it reads {_stmt[:120]!r}. A root cause about "
           "another composition would be filmed in the list row and restated in the caption")
    _aa = (inc["status"].get("howToFix") or {}).get("applyAction") or {}
    if _aa:
        print(f"  applyAction: {_aa.get('verb')} {_aa.get('resource')}/{_aa.get('name')} in {_aa.get('namespace')}")
        t.gate(_aa.get("resource") == PLURAL and _aa.get("name") == NAME,
               f"the fix targets {PLURAL}/{NAME}, not {_aa.get('resource')}/{_aa.get('name')}")

    pg.goto(f"{rc.URL}/incidents", wait_until="domcontentloaded")
    t.beat(7000, "Incidents")
    rc.signed_in(t, "/incidents", persona="sara")
    t.mark("open")
    t.caption("Kubernetes reported the failing check six times in 15 minutes. "
              "The alert fired, and an incident opened.")
    t.beat(3500, "the incidents list")
    # The state filters, read off the live page: each is a button whose text is the word then a count.
    open_filter = pg.get_by_role("button").filter(has_text=re.compile(r"^Open\s*\n?\s*\d+$"))
    t.gate(open_filter.count() == 1, "the list offers an Open filter with its count")
    t.glide(open_filter.first)
    t.beat(2500, "Open only")

    # The INCIDENT column carries the ALERT's display name, so several rows can read the same thing;
    # the row is found by the ROOT CAUSE cell, which the list truncates, so match its first words.
    statement = (inc["status"].get("rootCause") or {}).get("statement", "")
    # 10 of the 36 incidents on 057 on 2026-10-06 had no rootCause at all — the analysis failed, and the
    # list then prints "analysis failed" in the ROOT CAUSE cell. status.error says which failure it was
    # ("The analysis returned no output." / "…interrupted: the alert-provider restarted before it
    # finished." / "503 … krateo-agent-gateway"), so the gate quotes it rather than just saying no.
    t.gate(statement, "the incident has a root cause (the analysis completed) — "
                      f"status.error: {(inc['status'].get('error') or '(none)')!r}")
    # 48 characters: inside the ROOT CAUSE cell's 109-character cut (incidents-table's own jq).
    needle = statement[:48]
    row = pg.locator(".ant-table-row").filter(has_text=ALERT_TITLE).filter(has_text=needle).first
    if not t.wait_for(lambda: row.count() == 1, 60):
        # Say what the page DID hold before failing. The table paginates at 15 and lists newest first,
        # so the commonest cause of a miss is an incident that is no longer on page 1 — invisible from
        # the gate's text alone, and the one thing a rehearsal needs told.
        rows = pg.locator(".ant-table-row")
        print(f"  the list held {rows.count()} row(s) and "
              f"{pg.locator('.ant-pagination-item').count()} page(s) — pageSize is 15, newest first:")
        for i in range(rows.count()):
            print("    ·", rows.nth(i).inner_text().replace("\n", " | ")[:160])
        print(f"  rows matching {ALERT_TITLE!r} alone: "
              f"{pg.locator('.ant-table-row').filter(has_text=ALERT_TITLE).count()}")
    t.gate(row.count() == 1,
           f"the list has one row for this incident ({ALERT_TITLE}, root cause {needle!r})")
    print("  LIST ROW:", row.inner_text().replace("\n", " | "))
    t.glide(row, click=False)
    t.beat(3000, "the row")
    t.glide(row)
    pg.wait_for_url(re.compile(rf"/incidents/{ALERT_NS}/{re.escape(inc_name)}"), timeout=30000)
    t.beat(6000, "incident detail")

    # 4. Root cause, evidence, reasoning.
    main = pg.locator("main").last
    t.gate(t.wait_for(lambda: "HOW TO FIX" in main.inner_text(), 60), "the incident detail rendered")
    body = main.inner_text()
    t.gate(BAD_PATH in body,
           f"the root cause names the probe path ({BAD_PATH}) — THE claim of this chapter, "
           "and the incident-agent's output, so it is a gate and not an assumption")
    # The composition chip, not just the string somewhere on the page. incident-detail's jq builds it as
    # (gvr | split("/") | last) + "/" + name + " · " + namespace and renders it ONLY when the analysis
    # actually read a composition ($comp = the first analysedResource whose gvr contains "composition"),
    # so this is the honest form of "the incident is about the event site". The regex is unanchored on the
    # left because the agent writes gvr two ways — "composition.krateo.io/v0-1-19/eventsites" splits to
    # "eventsites", "composition.krateo.io/v1alpha1, Resource=eventsites" to "v1alpha1,
    # Resource=eventsites" — and only the tail is ours. Rehearsed 2026-10-06 on
    # sre-volume-attach-failure-20261005-070021, whose chip reads
    # "krateoobservabilities/krateo-observability · krateo-system".
    # locator("button").filter(has_text=…), NOT get_by_role(name=…): a role name that is a regex is
    # serialised into an attribute selector (button[name=/…/]), and the "/" between plural and name ends
    # the pattern there — "InvalidSelectorError: unexpected symbol". filter(has_text=) never goes through
    # that path. (Found by running this very gate against a live incident on 2026-10-06.)
    chip = pg.locator("button").filter(
        has_text=re.compile(rf"{PLURAL}/{re.escape(NAME)} · {NAMESPACE}"))
    t.gate(chip.count() == 1,
           f"the incident carries the event site's own chip ({PLURAL}/{NAME} · {NAMESPACE}) — "
           "i.e. the analysis read the composition, not only its Deployment")
    print("  COMPOSITION CHIP:", chip.first.inner_text())
    # Was "the probe's 404 on …". Nothing here reads a status code — the gate above proves the root cause
    # NAMES the path, which is the honest claim.
    t.caption(f"The root cause, with the evidence it was read from: the probe failing on {BAD_PATH}.")
    t.beat(4000, "summary")
    for tab in ("N sources", "Reasoning trace"):
        # The sources tab is labelled with its own count ("5 sources"), so it is matched by its tail.
        loc = (pg.get_by_role("tab", name=re.compile(r"^\d+ sources$")) if tab == "N sources"
               else pg.get_by_role("tab", name="Reasoning trace"))
        t.gate(loc.count() >= 1, f"the detail page has a {tab} tab")
        t.glide(loc.first)
        t.beat(4000, tab)
    # Was "Every step of the reasoning cites the evidence it was read from" — a claim about EVERY step,
    # gated only by the tab existing. Narrowed to what is on screen and gated.
    t.caption("The reasoning trace, step by step, with the evidence each step cites.")
    t.beat(3500, "the trace")

    # 5. The remediation: precondition, apply, verify, rollback.
    for heading in ("Precondition", "Review & apply", "Verify", "Rollback"):
        t.gate(heading in body, f"HOW TO FIX has its {heading} step")
    aa = (inc["status"].get("howToFix") or {}).get("applyAction") or {}
    print("  applyAction:", json.dumps(aa))
    t.gate(aa.get("verb", "").upper() == "PATCH" and aa.get("resource") == PLURAL
           and aa.get("name") == NAME and aa.get("namespace") == NAMESPACE,
           f"the fix is a patch of the EventSite itself ({aa.get('verb')} {aa.get('resource')}/"
           f"{aa.get('name')} in {aa.get('namespace')}), not of its Deployment")
    # THE FIELD **AND** THE VALUE. Checking only that the field name appears anywhere in the payload
    # passed a patch that set probePath to something else entirely — and the caption below says the path
    # goes back to GOOD_PATH, so the value is the claim.
    payload = aa.get("payload") or {}
    t.gate(PROBE_FIELD in json.dumps(payload),
           f"the patch sets the event site's own health check field (spec.{PROBE_FIELD})")
    t.gate(((payload.get("spec") or {}).get(PROBE_FIELD)) == GOOD_PATH,
           f"the patch sets spec.{PROBE_FIELD} to {GOOD_PATH!r} — the value the caption says "
           f"(it is {json.dumps((payload.get('spec') or {}).get(PROBE_FIELD))})")
    # The step's own lead, verbatim from incident-detail's jq.
    t.gate(re.search(rf"update {PLURAL}/{re.escape(NAME)} in {NAMESPACE}, setting spec\.", body),
           "Review & apply says, in words, the one write Apply sends")
    step2 = pg.get_by_text("Review & apply", exact=True).first
    step2.scroll_into_view_if_needed()
    t.glide(step2, click=False)
    t.caption(f"The fix is one value of the event site: its health check path back to {GOOD_PATH}.")
    t.beat(5000, "the remediation")

    # 6. Apply, then the confirm. THE one HITL gate: the portal writes nothing before it is answered.
    apply_btn = pg.get_by_role("button", name="Apply", exact=True)
    t.gate(apply_btn.count() == 1 and apply_btn.is_enabled(), "Apply is on (the fix is one API write)")
    t.caption("Apply sends that write as Sara, with her own permissions. Nothing is written yet.")
    t.glide(apply_btn)
    # Two ops — the patch on the event site, then the mark on the incident — so the confirm is the
    # aggregated set confirm (runRestOps → runRestSet).
    confirm(t, "The confirm shows the one field it changes, on the event site itself, not its Deployment.")

    # 7. Verify runs; the incident resolves on its own check.
    t_v = time.time()
    t.gate(t.wait_for(lambda: incident_state(inc_name) in ("Verifying", "Resolved"), 180, 5000),
           "the write landed and the incident moved on (Verifying)")
    # Was "… in its read-only sandbox" — true of the product, but nothing in this take reads it. What is
    # gated is the state moving on, so that is what is said.
    t.caption("Applied. The controller now runs its own verify script.")
    t.beat(3500, "verifying")
    # THE CHAPTER ENDS AT THE SITE RECOVERING — The owner's decision, 2026-10-07, for both tracks. Waiting
    # for the incident to read Resolved is UNREACHABLE on 057: status.howToFix.verify's first line is
    # `d=$(kubectl get deployment … -o json) || exit 2`, and the check sandbox cannot read the cluster.
    # Track B's take 2 recorded verify exit=2 seventeen times running while its subject was healthy
    # throughout — a correct fix, unverifiable behind a check that never executes. Filed as
    # krateo-platformops/alert-provider#59. Dropped with the Resolved gate: the "by the verify script"
    # metaItem and the "a Resolved incident offers no Close" gate, both of which need state Resolved.
    # The two gates BELOW are kept and are the stronger evidence anyway — they read the web app itself
    # rather than the incident's opinion of it.
    t.marks.setdefault("waits", []).append((t_v, time.time()))
    # "no restarts, the check passes" is a claim about the WEB APP, not about the incident's state, and
    # was gated only by the incident reading Resolved. Read it where Kubernetes keeps it: the Deployment
    # this composition renders has a ready replica, which is exactly "the check passes".
    deploys = kjson("-n", NAMESPACE, "get", "deployments",
                    "-l", f"krateo.io/composition-name={NAME}").get("items", [])
    ready = [(d["metadata"]["name"], (d.get("status") or {}).get("readyReplicas") or 0) for d in deploys]
    print("  READY REPLICAS:", ready)
    t.gate(ready and all(r >= 1 for _, r in ready),
           f"the web app has a ready replica again — the probe passes on {GOOD_PATH} ({ready})")
    stable = restarts()[0]
    t.beat(30000, "holding to see whether it restarts again")
    again = restarts()[0]
    t.gate(again == stable,
           f"it stopped restarting: restartCount held at {stable} over 30 s (now {again})")
    t.caption("The web app is back: a ready replica, and no new restarts.")
    t.beat(5000, "recovered")

    # 8. The Event sites page: devday-milan Ready.
    row = page_row(t)
    row = row_health(t, row, "Ready", max_s=600)
    # "Fixed at the source" is the chapter's whole point, so it is read off the EVENT SITE and not off the
    # Deployment: the claim is that the next render starts from the corrected value. Nothing here can film
    # a future deploy, but the spec that one would read is on the cluster now.
    spec = (composition() or {}).get("spec") or {}
    t.gate(spec.get(PROBE_FIELD) == GOOD_PATH,
           f"the event site's OWN spec.{PROBE_FIELD} is now {GOOD_PATH!r} "
           f"(it is {json.dumps(spec.get(PROBE_FIELD))}) — so the next render keeps the fix")
    t.caption("Fixed at the source: the next deploy keeps the fix.")
    t.beat(4000, "the healthy row")
    # WAS "Resolved and verified. …" — removed 2026-10-07. The chapter was re-cut to END AT RECOVERY
    # precisely because an incident reaching Resolved is not reliable: of the five recent
    # sre-probe-failing incidents with checks, three ran verify to exit 0 and Resolved (devday-napoli
    # twice, devday-milan) while two sat at verify exit 2 twenty times and stuck in Verifying
    # (devday-rome, devday-firenze). So "Resolved and verified" was true in the rehearsal by luck and
    # would be false on a take that hit the other branch — and nothing gates it, because the gates that
    # proved it were the ones the re-cut removed. The chapter-6 hook survives on its own; the two
    # captions above it carry the claim, and both are gated (ready replica, restartCount held).
    # NO FINAL BODY CAPTION — team-lead's call, 2026-10-07, and the reason is structural rather than a
    # wording preference. STORY[5]['close'] is a closing CARD that it-reslate renders as a slate after
    # the body; it was never meant to be a t.caption(). Burning it into the body put the same four words
    # on screen four seconds apart. The card now reads "Two failures today, both fixed. Will they happen
    # again tomorrow?" and the body ends on the already-gated "Fixed at the source: the next deploy
    # keeps the fix." — chapter 4-A's shape: a factual, gated last line, with the card carrying the hook.
    t.beat(5000, "closing card")
    t.mark("end")


def take(t):
    return take_from_incident(t) if FROM_INCIDENT else take_order(t)


# PREFLIGHT. Not rc.preflight: its require_fresh looks for draft records, BuilderPublish claims and
# repositories, none of which a composition has. What must be fresh here is the composition itself —
# an EventSite devday-milan left over from a rehearsal would make beat 1 fail on the apiserver and
# every later gate read the wrong object.
#
# WHAT THIS USED TO BE: preflight_build plus the name check, and nothing else. It passed GREEN on
# 2026-10-06 while every single thing this chapter needs was missing — no blueprint status, no chart
# wiring, no probe — because composition() swallowed the error that said so. A preflight that cannot go
# red is worse than none: it spends a browser, a sign-in and the first two beats to learn what one
# kubectl read already knew. Everything below is read-only.

def preflight():
    rc.preflight_build(expect_frontend=FRONTEND, persona=PERSONA)
    # CAPTIONS=on burns the live bar into the pixels, and a burned-in English bar makes the Italian
    # version impossible. Chapter 4-A passed 61 gates and was still unusable for exactly that reason
    # (2026-10-07). Refuse before the fixture is spent, not at the edit.
    if rc.CAPTIONS != "off":
        raise SystemExit(f"PREFLIGHT: CAPTIONS={rc.CAPTIONS!r}. This chapter ships in English AND "
                         "Italian, and CAPTIONS=on burns the bar into the frames, so a second language "
                         "is impossible afterwards. Run with CAPTIONS=off — the holds still run, the "
                         "footage is frame-for-frame identical, and burn_captions.py overlays "
                         "cues.json once per language.")
    rc.kget("get", "namespace", NAMESPACE, "-o", "name")
    print(f"  ✓ the namespace {NAMESPACE} exists")

    # The blueprint, AS A DEFINITION IN THIS NAMESPACE. Not a detail: `devs` and `sre` may list
    # compositiondefinitions in demo-system only (kubectl auth can-i, re-checked 2026-10-06), so a
    # blueprint installed in krateo-system is invisible on luca's /blueprints and beat 1 cannot be
    # filmed at all. This is the gate that tells the two failures apart before the browser opens.
    defs = rc.kget("-n", NAMESPACE, "get", "compositiondefinitions", "-o", "name").split()
    if f"compositiondefinition.core.krateo.io/{BLUEPRINT}" not in defs:
        raise SystemExit(f"PREFLIGHT: no CompositionDefinition {BLUEPRINT} in {NAMESPACE} (it holds "
                         f"{[d.split('/')[-1] for d in defs]}). Chapter 2 must install it INTO "
                         f"{NAMESPACE}: {ORDER_PERSONA} cannot list compositiondefinitions in "
                         "krateo-system, so a blueprint installed there has no card on his page.")
    print(f"  ✓ the blueprint {BLUEPRINT} is installed in {NAMESPACE}, where this persona can see it")

    crds = rc.kget("get", "crd", "-o", "name").split()
    if f"customresourcedefinition.apiextensions.k8s.io/{PLURAL}.{GROUP}" not in crds:
        raise SystemExit(f"PREFLIGHT: the kind {PLURAL}.{GROUP} is not served. Either chapter 2's "
                         f"blueprint derives a different plural than {PLURAL!r} (set PLURAL=…), or its "
                         "definition has not finished installing.")
    print(f"  ✓ {PLURAL}.{GROUP} is served — the kind the form will create")

    # A SERVED KIND IS NOT ENOUGH. blueprint-formdef short-circuits unless the CompositionDefinition's
    # status carries apiVersion, kind AND resource: with any of them empty the create form renders a
    # Result — "This blueprint is still being registered" — with no fields at all. On 057 this was
    # snowplow#504 (the status-projection read-set could not be enumerated, so the CD never reconciled);
    # it was fixed by snowplow 1.12.38, which rolled on 2026-10-06 at 14:45 UTC.
    st = {k: rc.kget("-n", NAMESPACE, "get", "compositiondefinition", BLUEPRINT,
                     "-o", f"jsonpath={{.status.{k}}}").strip() for k in ("apiVersion", "kind", "resource")}
    missing = [k for k, v in st.items() if not v]
    if missing:
        raise SystemExit(f"PREFLIGHT: {BLUEPRINT}'s CompositionDefinition has empty status {missing} "
                         f"({st}). The create form will have no fields. Do not film until it is Ready.")
    print(f"  ✓ its status is populated ({st['kind']}, {st['resource']}) — the form will have a schema")

    # THE SCHEMA CARRIES THE FIELD THIS CHAPTER TYPES INTO. One kubectl read, instead of learning it at
    # a gate fifteen seconds into the take. (The CRD drops `title`, and the form's LABEL comes from
    # `title`, so this gates the spec PATH; the label is still gated on screen at beat 1.)
    props = (((json.loads(rc.kget("get", "crd", f"{PLURAL}.{GROUP}", "-o", "json"))
               .get("spec") or {}).get("versions") or [{}])[0]
             .get("schema", {}).get("openAPIV3Schema", {})
             .get("properties", {}).get("spec", {}).get("properties") or {})
    if PROBE_FIELD not in props:
        raise SystemExit(f"PREFLIGHT: {PLURAL}.{GROUP}'s schema has no spec.{PROBE_FIELD} (it offers "
                         f"{sorted(props)}). Chapter 2's blueprint names the health check field something "
                         "else; set PROBE_FIELD and PROBE_LABEL to match.")
    print(f"  ✓ the schema carries spec.{PROBE_FIELD} (spec: {sorted(props)})")

    # THE CHART MUST ACTUALLY CONSUME ITS OWN SCHEMA. Nothing above implies it, and this is the gate
    # chapter 2 never had: a blueprint can declare probePath in its values.schema.json — so the CRD serves
    # it and the create form offers it, which is all chapter 2 checked — while its Deployment template
    # renders no probe at all. Then nothing ever restarts, Kubernetes writes no Unhealthy event, the alert
    # never fires and no incident opens; the take would sit through WAIT_FAILING and then WAIT_INCIDENT,
    # about 55 minutes, before failing. event-site:0.1.0 is exactly that chart (2026-10-06: it renders
    # byte-identically with all six values set and with none).
    #
    # Checked with the RENDER, not just a grep: chart_contract renders the chart twice, with this
    # chapter's probe path and without it, and the two must differ.
    spec = json.loads(rc.kget("-n", NAMESPACE, "get", "compositiondefinition", BLUEPRINT,
                              "-o", "json")).get("spec") or {}
    ch = spec.get("chart") or {}
    url, ver = ch.get("url", ""), ch.get("version", "")
    if not (url and ver):
        raise SystemExit(f"PREFLIGHT: {BLUEPRINT}'s CompositionDefinition names no chart url/version "
                         f"(got {url!r} {ver!r}).")
    cc.assert_consumes(url, ver, ["image", PROBE_FIELD],
                       values={"image": IMAGE, PROBE_FIELD: BAD_PATH},
                       what=f"chapter 5 (it sets the health check path to {BAD_PATH} and films the "
                            "liveness probe failing)")

    # THE FIXTURES, orthogonal to the contract check above (ch4b-record's module, reused not forked):
    # the contract asks whether a value a person types CAN reach a rendered object; these ask whether the
    # things the chart needs exist at all — every configurationRef resolves to a real Configuration, every
    # image it deploys is in its registry, and every krateo:gate dependency has a Ready instance. Without
    # them this chapter waits out WAIT_FAILING and then WAIT_INCIDENT before learning the web app never ran.
    fx.preflight_fixtures(BLUEPRINT, NAMESPACE, NAMESPACE, extra_images=(IMAGE,))

    # THE ALERT THIS CHAPTER'S CAPTIONS QUOTE. "Six in fifteen minutes" is stated on screen twice, so it
    # is read off the Alert rather than trusted to the storyboard.
    al = json.loads(rc.kget("-n", ALERT_NS, "get", "alerts.observability.krateo.io", ALERT, "-o", "json"))
    aspec = al.get("spec") or {}
    print(f"  · alert {ALERT}: displayName={aspec.get('displayName')!r} interval={aspec.get('interval')!r} "
          f"threshold={aspec.get('threshold')!r}")
    if aspec.get("displayName") != ALERT_TITLE:
        raise SystemExit(f"PREFLIGHT: the alert's displayName is {aspec.get('displayName')!r}, not "
                         f"{ALERT_TITLE!r} — the incidents list's INCIDENT column carries that string, so "
                         "the row would be looked up by the wrong text. Set ALERT_TITLE.")
    print(f"  ✓ the alert {ALERT} exists and is titled {ALERT_TITLE!r}")

    # THE PAGE'S OWN READ, as the person who will be filmed looking at it. page_row() opens PAGE_ROUTE in
    # BOTH segments — as ORDER_PERSONA at beat 2 and as sara at beat 8 — and the page's RESTAction lists
    # the kind IN ONE NAMESPACE — chapter 3 scopes its RESTAction to
    # GET /apis/composition.krateo.io/v0-1-0/namespaces/demo-system/eventsites — running as the caller.
    # That scoping was chosen over granting cluster-wide RBAC precisely so luca and sara stay themselves
    # on camera, so this asks for `list` in that namespace, not for --all-namespaces.
    # The group is the persona's, not a constant: ORDER_PERSONA is overridable, and asking can-i with the
    # wrong group answers a question nobody asked. (Read off 057's Roles, 2026-10-06.)
    groups = {"luca": "devs", "sara": "sre", "paolo": "admins", "marta": "admins"}
    for who in dict.fromkeys((ORDER_PERSONA, "sara")):
        grp = groups.get(who)
        if not grp:
            raise SystemExit(f"PREFLIGHT: no group known for persona {who!r} — add it to `groups` so the "
                             "page-read check asks about the right identity.")
        r = subprocess.run(rc.KUBECTL + ["auth", "can-i", "list", f"{PLURAL}.{GROUP}",
                                         "-n", NAMESPACE, "--as", who, "--as-group", grp],
                           capture_output=True, text=True, timeout=60)
        if r.stdout.strip() != "yes":
            raise SystemExit(
                f"PREFLIGHT: {who} may not list {PLURAL}.{GROUP} in {NAMESPACE} (kubectl auth can-i "
                f"--as {who} --as-group {grp} → {r.stdout.strip()!r}), and {PAGE_ROUTE}'s RESTAction "
                f"reads that namespace as the caller, so filmed as {who} the page draws an EMPTY table "
                "and the page beats fail. Fix the Role, not the gate.")
        print(f"  ✓ {who} may list {PLURAL}.{GROUP} in {NAMESPACE} — {PAGE_ROUTE} will have rows")

    if FROM_INCIDENT:
        print(f"  · segment 2 opens on the incident from {ALERT} that names {NAME}")
        return
    if composition() is not None:
        raise SystemExit(f"NAME TAKEN: {PLURAL}.{GROUP}/{NAME} already exists in {NAMESPACE}. "
                         "Delete it (or pick another name) before filming — do not film over it.")
    print(f"  ✓ {NAME} is fresh: no {PLURAL}.{GROUP} by that name in {NAMESPACE}")


preflight()

# PREFLIGHT_ONLY=1 stops here, before the browser opens. Added 2026-10-07 after track B nearly lost its
# fixture: checking whether a chapter was ready to shoot by running its recorder meant the preflight
# passed and the TAKE began, and a chapter-5 take presses a real confirm that patches probePath back —
# i.e. the readiness check would have fixed the very fault the chapter films, spending a GCP VM and a
# 15-minute alert interval. It survived only because the output happened to be piped to `head`.
if os.environ.get("PREFLIGHT_ONLY"):
    print("PREFLIGHT ONLY: every gate above passed; the take was not started.")
    raise SystemExit(0)

rc.run(A.out, take, f"ch5-by-hand-{NAME}{'-b' if FROM_INCIDENT else '-a'}.mp4", persona=PERSONA)
