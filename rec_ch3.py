"""Chapter 3 by hand (Marta): one page for every event site and its health.

Once teams can order event sites, everyone asks the same thing in chat: is mine up? Marta builds one
page that answers it for everyone, from live data, with the failing ones on top — before the first
order arrives, so chapter 4 has somewhere to show its failure.

Selectors are rec_pb_v1.py's, proven on 2026-10-02 against the ComposerHost's PageComposer: the Start
a page modal (placeholders "fleet-health" / "Fleet health"), the palette filter "Filter by name or
plural", canvas wells `canvas-well-page-<slug>`, the per-widget "Data for <name>" dialog, "Write a new
one", the step name/path placeholders, the jq filter textarea, then Publish.

NOT YET VERIFIED, and marked at each use:
  • the EventSite plural and API group the RESTAction lists — chapter 2 has not been filmed, so the
    kind does not exist on 057 yet. RA_GROUP/RA_PLURAL are the storyboard's names; a dry run with
    NO_VIDEO=1 after chapter 2 will say whether they are right, and the jq below compiles against
    whatever conditions the composition definition actually reports.
  • the health jq: it reads .status.conditions, which is what a composition claim carries, but the
    exact reason strings come from core-provider and are worth reading off one real EventSite first.
A gate failure on either is the recorder working; fix it and re-run, do not film around it.

TWO SEGMENTS, like chapters 1 and 2: the take ends on the hub's change-request row, and the merge and
the release it queues are the storyboard's "(cut)". A page set is a CHART_VERSION chart, so unlike a
controller or a blueprint it releases on a pushed TAG, not on the merge — see builder-scaffold.

Usage: python3 rec_ch3.py OUT_DIR --name event-health
       (env NO_VIDEO=1, CAPTIONS=off, HEADED=1, OWNER, FRONTEND, TITLE)
"""
import json
import os
import re
import sys
import time

import rec_common as rc

# Strip the segment flag BEFORE rc.args() parses argv — its parser rejects anything it does not declare.
FROM_PUBLISH = "--from-publish" in sys.argv
if FROM_PUBLISH:
    sys.argv.remove("--from-publish")
A = rc.args("ch3-take")
SLUG = A.name
TITLE = os.environ.get("TITLE", "Event sites")
OWNER = os.environ.get("OWNER", "krateo-blueprints")
FRONTEND = os.environ.get("FRONTEND", "1.8.0")
ACTION = os.environ.get("ACTION", f"{SLUG}-health")
PIE, TABLE = f"{SLUG}-health", f"{SLUG}-table"
# UNVERIFIED until chapter 2 registers the kind — the storyboard's names.
# A page set installs into the namespace the portal reads its pages from.
PAGE_NAMESPACE = os.environ.get("PAGE_NAMESPACE", "krateo-system")
# The tag cut for the page set; a page set keeps CHART_VERSION in Chart.yaml, so the install
# form cannot prefill it and refuses with "version is required" until it is typed.
PAGE_VERSION = os.environ.get("PAGE_VERSION", "0.1.0")
RA_GROUP = os.environ.get("RA_GROUP", "composition.krateo.io")
RA_PLURAL = os.environ.get("RA_PLURAL", "eventsites")
# THE PAGE READS ONE NAMESPACE, NOT THE CLUSTER.
#
# The first cut of this page listed eventsites cluster-wide. That is the wrong product behaviour and it
# broke chapters 4 and 5: a RESTAction runs as the CALLER, and neither luca (devs) nor sara (sre) may
# list the kind across all namespaces — verified with `kubectl auth can-i list eventsites
# --all-namespaces --as luca --as-group devs` -> no. The page drew an EMPTY table for both of them, which
# looks exactly like "no event sites yet" rather than like a permission problem.
#
# The owner chose namespace-scoping over granting cluster-wide RBAC, so luca and sara stay themselves on
# camera. Both can list in demo-system, which is where the event teams order.
RA_NAMESPACE = os.environ.get("RA_NAMESPACE", "demo-system")


def served_version(group=RA_GROUP, plural=RA_PLURAL):
    """The version the cluster SERVES for this kind, read from the CRD at take time.

    Never typed. Krateo derives a composition's API version from its chart version, so EventSite is
    served as `v0-1-0`, not `v1alpha1` — and on 057 (2026-10-06) NO composition.krateo.io CRD serves
    v1alpha1 at all. A hardcoded version makes the RESTAction address a path the apiserver does not
    have, and the page then renders an empty table while every gate in this recorder still passes."""
    name = f"{plural}.{group}"
    out = rc.kget("get", "crd", name, "-o",
                  "jsonpath={range .spec.versions[?(@.served)]}{.name}{\"\\n\"}{end}")
    vs = [v for v in out.split() if v]
    if not vs:
        raise SystemExit(f"PREFLIGHT: the cluster serves no version of {name} — chapter 2 must install it first")
    if len(vs) > 1:
        print(f"  note: {name} serves {vs}; using {vs[0]}", flush=True)
    print(f"  ✓ {name} is served as {vs[0]}", flush=True)
    return vs[0]
BLURB = "Krateo pushes the page to a branch"

# One RESTAction, one step: every EventSite, with its health computed from its own conditions.
# The widget does the ordering, not the RESTAction — a RESTAction stays widget-agnostic, and the
# Table's widgetDataTemplate is where "failing first" belongs.
FILTER = (
    '{ sites: [ .sites.items[]? | {\n'
    '    name: .metadata.name,\n'
    '    namespace: .metadata.namespace,\n'
    '    image: (.spec.image // "—"),\n'
    '    replicas: ((.status.readyReplicas // 0) | tostring),\n'
    '    form: (.status.formUrl // "—"),\n'
    '    health: (if any(.status.conditions[]?; .type == "Ready" and .status == "True") then "Ready"\n'
    '             elif any(.status.conditions[]?; .status == "False") then "Failing"\n'
    '             else "Progressing" end)\n'
    '  } ],\n'
    '  byHealth: [ .sites.items[]? | (if any(.status.conditions[]?; .type == "Ready" and .status == "True") then "Ready"\n'
    '             elif any(.status.conditions[]?; .status == "False") then "Failing"\n'
    '             else "Progressing" end) ] | group_by(.) | map({ health: .[0], count: length }) }\n'
)

# Segment 2 films an artifact that must ALREADY exist, so the freshness check is exactly wrong there —
# the same split chapters 1 and 2 make (rc.preflight_build for --from-register / --from-install).
if FROM_PUBLISH:
    rc.preflight_build(expect_frontend=FRONTEND, persona="marta")
else:
    rc.preflight(SLUG, expect_frontend=FRONTEND, persona="marta")

# Read from the cluster, once, before the browser opens: the version EventSite is actually served as, and
# how many exist right now. Both are printed, so the take's log says what the page was built against.
VERSION = served_version()
# ONE definition, used both where it is typed and where the committed draft is checked. These were two
# separate f-strings; two expressions that must agree is a defect waiting for someone to edit one.
RA_PATH = f"/apis/{RA_GROUP}/{VERSION}/namespaces/{RA_NAMESPACE}/{RA_PLURAL}"


def live_sites():
    """How many event sites the cluster holds right now, read-only. None when the kind is not served."""
    served = [n for n in rc.kget("get", "crd", "-o", "name").split()
              if n.endswith(f"/{RA_PLURAL}.{RA_GROUP}")]
    if not served:
        return None
    return len(rc.kget("get", RA_PLURAL, "-A", "-o", "name").split())



# pick() and confirm() are rec_ch4.py's, COPIED rather than imported — importing a recorder runs it.
# confirm() takes the product's wording, not a fixed verb, and never force-clicks a disabled control.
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


def take_from_publish(t):
    """Segment 2: the merged page set tagged, installed, and the page actually live.

    This segment did not exist. `--from-publish` was parsed and thrown away, so chapter 3 stopped at the
    change-request row while its closing caption said "The page is live" — which was not true of anything:
    the PR was unmerged, the chart unreleased, and no page-set CompositionDefinition had ever existed on
    057. Chapters 1 and 2 both carry this rung; chapter 3 was simply unfinished.

    WHY IT GOES TO /marketplace/<slug>/install WITH NO TILE. A page set keeps the literal CHART_VERSION in
    Chart.yaml, and index-package excludes exactly that from the Marketplace index by design ("a page set:
    the Marketplace lists blueprints, so $VERSION is not added to its index"). So there is no card to
    click. The install FORM still resolves it, because restaction/blueprint-install-formdef reads
    `builderCds` and `builderProjections` off git.krateo.io localresources — the builder's own publish
    records — not only the catalogue. The hub says the same thing in words: builder-prs computes
    next = "Tag a release, then install" for a page.
    """
    pg = t.pg
    pg.goto(f"{rc.URL}/portal-builder", wait_until="domcontentloaded")
    t.beat(5000, "Portal Builder hub")
    rc.signed_in(t, "/portal-builder", persona="marta")
    t.mark("open")
    row = pg.locator(".ant-table tbody tr").filter(has_text=SLUG).first
    t.gate(t.wait_for(lambda: row.count() >= 1, 60), f"the hub lists {SLUG}")
    # The hub reads the PR's state through builder-prs, which polls GitHub — so a merge made seconds ago
    # shows as Open for a while. Wait for the row to catch up rather than failing on the lag; the merge
    # itself is a person's step and has already happened by the time this segment runs.
    def row_text():
        try:
            return row.inner_text().replace("\n", " | ")
        except Exception:
            return ""
    if not t.wait_for(lambda: "merged" in row_text().lower(), 300, 15000):
        print(f"  the hub still reads: {row_text()}", flush=True)
    txt = row_text()
    print(f"  HUB ROW: {txt}", flush=True)
    t.gate("merged" in txt.lower(), f"the change request is merged ({txt})")
    t.caption("Merged after review. A page set releases on a tag, so the hub asks for one.")
    t.beat(4000, "the merged row")
    # The hub states the next step as text; it does not link it.
    t.gate("install" in txt.lower(), f"the hub names the next step, install ({txt})")
    t.caption("The release is tagged. What is left is to install it, as any blueprint is installed.")
    t.beat(3500, "next step: install")

    pg.goto(f"{rc.URL}/marketplace/{SLUG}/install", wait_until="domcontentloaded")
    t.beat(4000, "the install form")
    head = pg.get_by_role("heading", name=re.compile(rf"^(Register|Install) {re.escape(SLUG)}$"))
    t.gate(t.wait_for(lambda: head.count() == 1, 60),
           f"the install form opened for {SLUG} (no tile: a page set is not listed in the catalogue)")
    item = lambda rx: pg.locator(".ant-form-item").filter(
        has=pg.locator(".ant-form-item-label", has_text=re.compile(rx))).first
    ns = item(r"^Namespace")
    if ns.count():
        pick(pg, ns, PAGE_NAMESPACE)
    t.caption(f"Installed into {PAGE_NAMESPACE}, where the portal reads its pages from.")
    t.beat(2500, "namespace")
    # A PAGE SET SHIPS version: CHART_VERSION, so the install form's chart section comes up EMPTY and the
    # press is refused with "version is required". A blueprint's compositiondefinition.yaml carries a real
    # version, which is why the identical form worked for chapter 2. Fill it with the tag we cut.
    t.glide(pg.get_by_role("tab", name=re.compile(r"^chart$"))
            .or_(pg.get_by_role("button", name=re.compile(r"^chart$")))
            .or_(pg.get_by_text("chart", exact=True)).first)
    t.beat(1200, "the chart section")
    ver = pg.locator(".ant-form-item").filter(
        has=pg.locator(".ant-form-item-label", has_text=re.compile(r"^\s*version", re.I))).first
    t.gate(t.wait_for(lambda: ver.count() >= 1, 20), "the chart section has a version field")
    box = ver.locator("input").first
    if not (box.input_value() or "").strip():
        t.type_slow(box, PAGE_VERSION, delay=60)
    t.gate((box.input_value() or "").strip() == PAGE_VERSION,
           f"the version is {PAGE_VERSION} (it is {box.input_value()!r})")
    t.caption(f"The release we tagged: {PAGE_VERSION}.")
    t.beat(2000, "version")

    btn = pg.get_by_role("button", name=re.compile(r"^(Register|Install)")).first
    t.gate(t.wait_for(lambda: btn.count() >= 1 and btn.is_enabled(), 30),
           "the install button is live")
    print(f"  install button: {btn.inner_text().strip()!r}", flush=True)
    t.glide(btn)
    pg.wait_for_timeout(2500)
    if not pg.get_by_role("dialog").filter(has=pg.get_by_role("button", name=re.compile(r"^Confirm"))).count():
        # Say what the page did instead of opening the confirm — a validation message, a toast, nothing.
        msgs = [m.strip() for m in pg.locator(".ant-alert, [role=alert], .ant-form-item-explain-error, "
                                              ".ant-message").all_inner_texts() if m.strip()]
        print(f"  no confirm after the first press; page says: {msgs[:4]}", flush=True)
        t.glide(btn)          # once more: the first press can land before the form settles
        pg.wait_for_timeout(2000)
    confirm(t, "Confirm")

    t.gate(t.wait_for(lambda: f"compositiondefinition.core.krateo.io/{SLUG}" in
                      rc.kget("-n", PAGE_NAMESPACE, "get", "compositiondefinitions", "-o", "name").split(),
                      300, 5000),
           f"the CompositionDefinition {SLUG} exists in {PAGE_NAMESPACE} (kubectl get, read-only)")
    t.caption("Registered. The page set is a kind now — one instance of it is the page.")
    t.beat(3000, "registered")

    # REGISTERED IS NOT LIVE. Installing the DEFINITION registers the kind; the page's widgets are only
    # applied when a COMPOSITION of that kind exists — the same Register-then-Create rung chapter 1 films
    # for its controller. Without this the only page-<slug> widget on the cluster is the preview sandbox's
    # copy in krateo-preview, and /<slug> never resolves (057, 2026-10-06).
    t.caption("Registered is not yet a page. Creating one instance applies its widgets.")
    # WAIT FOR THE KIND. blueprint-formdef short-circuits while the CompositionDefinition's status is
    # empty and returns a schema with no properties, so the Create form renders without even a Name field
    # — the same fieldless Result chapter 4 hits. The status populates a few seconds after the install.
    def cd_kind():
        return rc.kget("-n", PAGE_NAMESPACE, "get", "compositiondefinition", SLUG,
                       "-o", "jsonpath={.status.kind}").strip()
    t.gate(t.wait_for(lambda: bool(cd_kind()), 180, 5000),
           f"the definition generated its kind (status.kind on {SLUG})")
    print(f"  the page set is served as kind {cd_kind()}", flush=True)
    pg.goto(f"{rc.URL}/blueprints", wait_until="domcontentloaded")
    t.beat(4000, "blueprints")
    card = pg.locator(".ant-card").filter(has_text=SLUG).first
    t.gate(t.wait_for(lambda: card.count() >= 1, 120, 5000), f"the registered page set has a card ({SLUG})")
    t.glide(card.get_by_role("button", name="Create").first)
    t.gate(t.wait_for(lambda: pg.get_by_role("heading", name="Create composition").count() == 1, 60),
           "the Create composition form opened")
    t.beat(2000, "create composition")
    item = lambda rx: pg.locator(".ant-form-item").filter(
        has=pg.locator(".ant-form-item-label", has_text=re.compile(rx))).first
    t.type_slow(item(r"^Name").locator("input").first, SLUG, delay=55)
    ns = item(r"^Composition namespace")
    if ns.count():
        pick(pg, ns, PAGE_NAMESPACE)
    t.caption(f"One instance, {SLUG}, in {PAGE_NAMESPACE}.")
    t.beat(2500, "named")
    t.glide(pg.get_by_role("button", name=re.compile(r"^Review")))
    t.beat(2000, "review")
    t.glide(pg.get_by_role("button", name="Create composition"))
    confirm(t, "Confirm")
    t.caption("Krateo applies the page's widgets. The portal serves it from them.")
    t.beat(3000, "applied")

    # THE CLAIM THE OLD CLOSING CAPTION MADE WITHOUT CHECKING: the page is live. Prove it by going there.
    t_live = time.time()
    live = False
    for _ in range(40):
        pg.goto(f"{rc.URL}/{SLUG}", wait_until="domcontentloaded")
        pg.wait_for_timeout(3000)
        if pg.get_by_role("heading", name=re.compile(re.escape(TITLE), re.I)).count():
            live = True
            break
        t.beat(1500, "waiting for the page to be served")
    t.gate(live, f"/{SLUG} is served and shows “{TITLE}” — the page is genuinely live "
                 f"(waited {time.time() - t_live:.0f}s)")
    broken = pg.locator(".ant-result-error, .ant-alert-error").filter(
        has_text=re.compile(r"Not found|Request failed|could not be loaded", re.I))
    t.gate(not broken.count(), "the live page renders without an error")
    t.gate(pg.locator(".ant-table, .ant-empty").count() >= 1, "the table is on the live page")
    t.caption("The page is live. At 14:00 the first team orders.")
    t.beat(5000, "live")
    t.mark("end")


def take(t):
    if FROM_PUBLISH:
        return take_from_publish(t)
    pg = t.pg
    print(f"slug: {SLUG}  title: {TITLE}  owner: {OWNER}")
    pg.goto(f"{rc.URL}/portal-builder", wait_until="domcontentloaded")
    t.beat(6000, "Portal Builder hub")
    rc.signed_in(t, "/portal-builder", persona="marta")
    t.mark("open")
    t.caption("11:30. Before the first order, one page to see them all.")
    t.beat(3500, "opening card")

    # 1. Start the page. The hub does not hold the composer — "Open the composer" does, exactly as
    # rec_pb_v1.py proved on 2026-10-02 and as chapter 2 opens the Blueprint Composer. Going straight for
    # "Start a page" on the hub waited 30 s for a button that lives on the next screen.
    t.glide(pg.get_by_text("Open the composer").first)
    pg.wait_for_url(re.compile(r"/portal-builder/compose"), timeout=20000)
    t.beat(3000, "composer, nothing held")
    t.gate(pg.get_by_role("button", name="Start a page").count() == 1
           and not pg.get_by_role("button", name="Close draft").count(),
           "the composer holds no draft")

    t.caption(f"Start a page: {SLUG}, titled “{TITLE}”.")
    t.glide(pg.get_by_role("button", name="Start a page"))
    dlg = pg.get_by_role("dialog").filter(has_text="Start a page").last
    dlg.wait_for()
    t.type_slow(dlg.get_by_placeholder("fleet-health"), SLUG, delay=55)
    t.type_slow(dlg.get_by_placeholder("Fleet health"), TITLE, delay=45)
    t.beat(900, "named")
    t.glide(dlg.get_by_role("button", name="Start", exact=True))
    t.gate(t.wait_for(lambda: pg.get_by_test_id(f"canvas-well-page-{SLUG}").count() == 1
                      and pg.get_by_role("heading", name=TITLE).count() > 0, 30),
           f"page-{SLUG} is on the canvas, its header rendered live")
    t.caption("The page starts with its header, rendered live from the preview sandbox.")
    t.beat(2500, "draft started")

    # 2. The two widgets.
    t.caption("A pie of event site health: Ready, Progressing, Failing.")
    # The fields are the jq's own output shape: byHealth is [{health, count}], so the angle is the
    # count and the colour is the health. rec_pb_v1.py answers the same two for its verdict pie.
    place(t, "PieChart", PIE, {"angleField": "count", "colorField": "health"})
    t.caption("A table: event site, team namespace, image, replicas ready, feedback form, health.")
    place(t, "Table", TABLE, extra=add_columns)
    pg.get_by_placeholder("Filter by name or plural").fill("")
    t.beat(2500, "both widgets placed")

    # 3. The data — one RESTAction, written in the Table's Data dialog.
    t.caption("One RESTAction lists every EventSite and computes its health from its conditions.")
    t.glide(pg.get_by_label(f"Data for {TABLE}"))
    data = pg.get_by_role("dialog").filter(has_text=f"Data for {TABLE}").last
    data.wait_for()
    t.beat(900, "the Data dialog")
    t.glide(data.get_by_text("Write a new one"))
    t.type_slow(data.get_by_placeholder("pod-sizing"), ACTION, delay=40)
    # NO "Add a step". "Write a new one" already gives you step 1, and this chapter has exactly one step.
    # Pressing it created an EMPTY step 2, and Apply then refused the whole dialog with
    #   "step 2: the name must be lower-case letters, digits and dashes — the filter reads it back as .<name>"
    # while the recorder, which never read the error, carried on and published a page with no RESTAction and
    # a Table with columns: []. That is what shipped on 2026-10-06. rec_pb_v1.py presses it correctly
    # because it genuinely has two steps (pods, then metrics).
    t.gate(data.get_by_placeholder("pods", exact=True).count() >= 1,
           "Write a new one gave us step 1 — nothing to add")
    t.type_slow(data.get_by_placeholder("pods", exact=True).first, "sites", delay=60)
    t.type_slow(data.get_by_placeholder("/api/v1/namespaces/krateo-system/pods").first,
                RA_PATH, delay=30)
    flt = data.locator("textarea").first
    t.glide(flt)
    pg.keyboard.insert_text(FILTER)
    t.gate("byHealth" in flt.input_value(), "the filter computes health and its counts")
    t.caption("Health comes from each event site's own conditions. Nothing is invented.")
    t.beat(4000, "the filter, readable")
    # The dialog has no Save/Use/Done: writing the RESTAction is only half of it, and the half that makes
    # the widget show anything is the "What fills the widget" tab, committed with Apply. This is
    # rec_pb_v1.py's flow, proven 2026-10-02; the Save button this file used to look for never existed.
    t.glide(data.get_by_role("tab", name="What fills the widget"))
    t.beat(800, "what fills the widget")
    t.type_slow(data.get_by_label("expression 1"), ".sites", delay=80)
    t.caption("The table's rows come from the RESTAction's .sites.")
    t.beat(1500, "dataSource ← .sites")
    t.glide(data.get_by_role("button", name="Apply"))
    pg.wait_for_timeout(1200)
    # Apply VALIDATES. DataBindingModal.submit() calls setError() and returns without writing anything, so
    # a refusal looks exactly like success to a recorder that does not read it.
    errs = [e.strip() for e in data.locator(".ant-alert, [role=alert], .ant-form-item-explain-error")
            .all_inner_texts() if e.strip()] if data.count() else []
    if errs:
        print(f"  the Data dialog refused: {errs}", flush=True)
    t.gate(not errs, f"the Data dialog accepted the RESTAction ({errs})")
    # Apply COMMITS the binding; it does not promise to close the dialog, and rec_pb_v1.py never assumed
    # it did. Gating on closure failed a binding that had worked. Close it the way a person would, then
    # assert the thing that actually matters: the widget is still on the page, now bound.
    pg.wait_for_timeout(1500)
    if data.count():
        closer = data.get_by_role("button", name=re.compile(r"^(Close|Done|Cancel)$")).first
        if closer.count():
            t.glide(closer)
        else:
            pg.keyboard.press("Escape")
        pg.wait_for_timeout(1200)
    t.gate(f"Table {TABLE}" in frames(pg), f"the table is still on the page, bound ({frames(pg)})")

    # 4. Bind the pie to the SAME RESTAction, picked from "In this draft" — no second RESTAction, no YAML.
    t.caption("The pie reads the same RESTAction, picked from this draft: its .byHealth counts.")
    t.glide(pg.get_by_label(f"Data for {PIE}"))
    pie = pg.get_by_role("dialog").filter(has_text=f"Data for {PIE}").last
    t.gate(t.wait_for(lambda: pie.count() >= 1, 20), f"the Data dialog opened for {PIE}")
    t.beat(900, "Data for the pie")
    # The pie reuses the RESTAction the table authored, chosen from the dialog's Select. "In this draft"
    # is the SELECT'S PLACEHOLDER ("a RESTAction in this draft or this namespace"), not a clickable
    # option — clicking it waited out 30 s on a placeholder div (057, 2026-10-06). Open the Select and
    # commit with the keyboard, because the option list is virtualised.
    sel = pie.locator(".ant-select").first
    t.gate(t.wait_for(lambda: sel.count() >= 1, 20), "the pie's dialog offers a RESTAction picker")
    t.glide(sel)
    pg.wait_for_timeout(800)
    pg.keyboard.type(ACTION, delay=35)
    pg.wait_for_timeout(700)
    active = pg.locator(".ant-select-item-option-active").first
    for _ in range(20):
        if active.count() and ACTION.lower() in active.inner_text().strip().lower():
            break
        pg.keyboard.press("ArrowDown")
        pg.wait_for_timeout(140)
    on = active.inner_text().strip() if active.count() else ""
    if ACTION.lower() not in on.lower():
        offered = pg.locator(".ant-select-item-option").evaluate_all(
            "els => els.map(e => (e.innerText || '').trim())")
        print(f"  the picker never landed on {ACTION!r}; it offers {offered[:10]}", flush=True)
    t.gate(ACTION.lower() in on.lower(), f"the pie's picker is on {ACTION} (it is on {on!r})")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(600)
    t.beat(900, "the same RESTAction, picked")
    t.glide(pie.get_by_role("tab", name="What fills the widget"))
    t.beat(800, "what fills the pie")
    t.type_slow(pie.get_by_label("expression 1"), ".byHealth", delay=80)
    t.glide(pie.get_by_role("button", name="Apply"))
    pg.wait_for_timeout(1500)
    if pie.count():
        closer = pie.get_by_role("button", name=re.compile(r"^(Close|Done|Cancel)$")).first
        if closer.count():
            t.glide(closer)
        else:
            pg.keyboard.press("Escape")
        pg.wait_for_timeout(1200)
    t.gate(f"PieChart {PIE}" in frames(pg), f"the pie is still on the page, bound ({frames(pg)})")

    # READ THE DRAFT RECORD. "Still on the page" is true of a widget with no columns and no data, and that
    # is exactly what shipped: the delivered take published templates/table.event-sites-table.yaml with
    # `columns: []`, `allowedResources: []` and NO templates/restaction.* file at all — the Data dialog's
    # work was never committed, and the live page renders Table.tsx's "It is necessary to configure
    # columns data" error. rec_pb_v1.py proved the binding by gating `.ant-table-row > 0`; with zero event
    # sites that gate cannot be used, so assert the ARTIFACT instead, the way rec_ch3_v2.py does.
    def draft_files():
        try:
            rec = json.loads(rc.kget("-n", "krateo-preview", "get", "configmap", f"draft-page-admin-{SLUG}",
                                     "-o", r"jsonpath={.data.draft\.json}"))
            return rec.get("files", rec)
        except Exception:
            return {}
    # The draft autosaves on a debounce (the header's "Saved · HH:MM"), so give it time to carry the
    # RESTAction before concluding it was never written.
    t.wait_for(lambda: any(k.startswith("templates/restaction.") for k in draft_files()), 30, 2000)
    files = draft_files()
    ras = {path: re.findall(r"path:\s*(\S+)", text)
           for path, text in files.items() if path.startswith("templates/restaction.")}
    print("  draft files:", sorted(files), flush=True)
    print("  RESTActions in the draft record:", ras, flush=True)
    t.gate(bool(ras), f"the draft holds a RESTAction — the Data dialog committed it ({sorted(files)})")
    want = RA_PATH
    t.gate(any(want in p for ps in ras.values() for p in ps),
           f"its RESTAction reads {want}, the path this cluster serves: {ras}")
    tbl = next((t_ for p_, t_ in files.items() if p_.startswith("templates/table.")), "")
    cols = re.search(r"columns:\s*\[\s*\]", tbl)
    t.gate(not cols, "the Table carries columns — not the empty list that renders an error")
    t.gate(".sites" in tbl, f"the Table's rows come from the RESTAction's .sites")
    t.beat(3000, "bound")

    # 5. The live render. GATED, because this is the one step that could film a lie: the page is allowed
    # to list nothing (chapter 3 is built BEFORE the first order, which is the storyboard's own order of
    # events), but it is NOT allowed to be erroring or unrendered. Without a gate here a RESTAction
    # pointing at a path the apiserver does not serve looks exactly like a quiet, empty, healthy page.
    t.caption("The live render, from the cluster as Marta sees it.")
    # Look at the ERROR SURFACES, not at the word "Error" anywhere on the page — the widget palette alone
    # carries an Alert entry, and a substring sweep failed a page that had rendered perfectly (057,
    # 2026-10-06). These are the components the portal actually fails into.
    surfaces = pg.locator(".ant-result-error, .ant-alert-error, .ant-result").filter(
        has_text=re.compile(r"Not found|Request failed|could not be loaded|no matches for kind|"
                            r"Something went wrong", re.I))
    # WAIT FOR THE RENDER TO SETTLE BEFORE JUDGING IT. The preview is live data, so reading the error
    # surfaces at one arbitrary instant can be vacuously clean simply because nothing has rendered yet —
    # the gate then passes for the wrong reason and the table gate below fails instead, reporting the
    # wrong cause. Worse, an error surface can appear AFTER the table, on a later fetch. So: wait for the
    # table (or its empty state) to exist, hold a moment for a late error, and only then look.
    # (Track B lost a read to the same shape on a condition that flapped, 2026-10-06.)
    # An EMPTY table is the honest result here: chapter 3 is built BEFORE the first order, which is the
    # storyboard's own sequence. What must be true is that the page rendered its table at all.
    t.gate(t.wait_for(lambda: pg.locator(".ant-table, .ant-empty").count() >= 1, 120, 2000),
           "the table rendered (rows or the empty state — both are honest before chapter 4)")
    t.beat(3000, "the render, settling")
    broken = surfaces.all_inner_texts() if surfaces.count() else []
    if broken:
        print(f"  the page shows an error surface: {[b[:90] for b in broken]}", flush=True)
    t.gate(not broken, f"the page rendered without an error ({[b[:60] for b in broken]})")
    sites = live_sites()
    print(f"  the cluster holds {sites} {RA_PLURAL} right now", flush=True)
    t.beat(5000, "live render")

    # 6. Publish.
    wrote = t.publish("page", SLUG, A.stop_before_publish, by_agentiko=False, blurb=BLURB, owner=OWNER)
    if not wrote:
        return
    t.published_alert()
    t.claim_exists(SLUG)
    t.hub_row("/portal-builder", SLUG, "Portal Builder")
    # NOT "the page is live" here. Segment 1 ends on the change request — nothing is merged, released or
    # installed yet. The honest twin is in segment 2, after /<slug> has actually been fetched and gated.
    t.caption("Merged after review, its own release tags the page set. Then it is installed.")
    t.beat(4500, "closing card")
    t.mark("end")


# The Table's columns, as the storyboard names them: "event site, team namespace, image, replicas ready,
# feedback form, health". They are authored in the Create a Table dialog's own rows — WITHOUT this the
# widget ships `columns: []` and Table.tsx renders "It is necessary to configure columns data in order to
# display Table data." That is exactly what the delivered take published (2026-10-06).
COLUMNS = [("Event site", "name"), ("Namespace", "namespace"), ("Image", "image"),
           ("Replicas", "replicas"), ("Feedback form", "form"), ("Health", "health")]


def add_columns(pg, dlg):
    """Table columns as the create form's own rows (frontend >= 1.6.81): Add columns, then title and valueKey."""
    for i, (title, key) in enumerate(COLUMNS):
        dlg.get_by_role("button", name="Add columns").click()
        pg.wait_for_timeout(250)
        dlg.locator(f"#columns_{i}_title").fill(title)
        dlg.locator(f"#columns_{i}_valueKey").fill(key)
        pg.wait_for_timeout(150)


def drag(pg, handle, target):
    """dnd-kit's PointerSensor, exactly as rec_pb_v1.py proved on 2026-10-02: press on the HANDLE, pass
    the 6 px activation distance, then stepped moves onto the drop well. A single dragTo never activates
    the sensor, and a plain click does not place a widget at all."""
    handle.scroll_into_view_if_needed()
    a = handle.bounding_box()
    pg.mouse.move(a["x"] + a["width"] / 2, a["y"] + a["height"] / 2, steps=24)
    pg.wait_for_timeout(300)
    pg.mouse.down()
    pg.wait_for_timeout(200)
    pg.mouse.move(a["x"] + a["width"] / 2 + 14, a["y"] + a["height"] / 2 + 4, steps=6)
    b = target.bounding_box()
    pg.mouse.move(b["x"] + b["width"] / 2, b["y"] + b["height"] - 14, steps=40)
    pg.wait_for_timeout(700)
    pg.mouse.up()


def frames(pg):
    """The canvas as 'Kind name' — the frame's handle is its kind, its testid carries its name."""
    return pg.eval_on_selector_all(
        "[data-testid^='canvas-frame-']",
        "e=>e.map(x=>x.innerText.split(String.fromCharCode(10))[0].trim() + ' '"
        " + x.dataset.testid.slice('canvas-frame-'.length))")


def place(t, kind, name, fields=None, extra=None):
    """One widget from the palette onto the canvas, named and answered.

    This is rec_pb_v1.py's gesture, ported whole. The short version this file used to carry — filter,
    then CLICK a `[data-row]` matching the kind — was wrong three times over and failed on 057
    (2026-10-06): the palette filter wants the kind LOWER-CASE, an entry is `palette-item-<Kind>` rather
    than a data-row, a widget is DRAGGED onto `canvas-well-page-<slug>` rather than clicked, and the drop
    opens a "Create a <Kind>" dialog whose CRD-required fields have to be answered before it lands."""
    pg = t.pg
    flt = pg.get_by_placeholder("Filter by name or plural")
    t.type_slow(flt, kind.lower(), delay=90)
    t.beat(700, f"palette: {kind}")
    item = pg.get_by_test_id(f"palette-item-{kind}")
    if not t.wait_for(lambda: item.count() >= 1, 20):
        offered = pg.eval_on_selector_all(
            "[data-testid^='palette-item-']",
            "e=>e.map(x=>x.dataset.testid.slice('palette-item-'.length))")
        print(f"  PALETTE has no {kind!r}; it offers {offered[:15]}", flush=True)
    t.gate(item.count() >= 1, f"the palette offers {kind}")
    drag(pg, item, pg.get_by_test_id(f"canvas-well-page-{SLUG}"))
    dlg = pg.get_by_role("dialog").filter(has_text=f"Create a {kind}").last
    t.gate(t.wait_for(lambda: dlg.count() >= 1, 20), f"the Create a {kind} dialog opened")
    t.beat(900, f"Create a {kind} — the fields its CRD requires")
    t.type_slow(dlg.locator("#krateoName"), name, delay=40)
    for field, value in (fields or {}).items():
        t.type_slow(dlg.locator(f"#{field}"), value, delay=60)
    if extra:
        extra(pg, dlg)
    t.beat(1200, "answered")
    t.glide(dlg.get_by_role("button", name="Create"))
    t.beat(2500, f"{kind} placed as {name}")
    t.gate(f"{kind} {name}" in frames(pg), f"the {kind} landed on the page ({frames(pg)})")


rc.run(A.out, take, f"ch3-by-hand-{SLUG}.mp4", persona="marta")
