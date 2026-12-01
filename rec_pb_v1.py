"""PB V1 — Pod sizing, by hand: which pods waste capacity and which are about to be throttled.

Films one take on the demo cluster through the portal UI (pw-profile-pb, portal.krateo.dev, dark theme):
open /portal-builder (Your drafts in frame, never clicked); open the composer; start the page "Pod
sizing"; drag a PieChart (its colorMap answered as key -> palette rows under Advanced) and a Table
(its columns answered as rows) from the palette; author ONE RESTAction through the Table's Data
modal — two API steps, the pods (their CPU requests) and metrics.k8s.io (their live usage), joined by
a filter that starts `include "quantity";` and calls provisioning_verdict — and bind the Table to its
`rows`; bind the PieChart to the SAME RESTAction, picked "In this draft", data <- `byVerdict`; watch
the live render — the pie of verdicts and the table of pods; glance at the files; then PUBLISH: the
destination form, the blast-radius confirm, the composer's "Published", the claim, and the page's row
under Your drafts on the hub. No YAML edits and no remounts.

2026-10-02 (frontend 1.6.89, ComposerHost): the take goes through Publish (the owner); the NAME is an argument
and must be fresh (rec_common.require_fresh); captions are burned in; --stop-before-publish stops at the
blast-radius confirm. The page composer's selectors (canvas-well-, palette-item-, canvas-frame-,
composer-split, Data for …, What fills the widget, action-picker) are unchanged in 1.6.89's PageComposer.

GATES, asserted as the take runs, never assumed:
  G1 a held page draft exists — page-<slug> in the composer, autosaved, and (read-only on 057) its draft
     record and its owner-scoped preview Flex page-<slug>-<8hex> in krateo-preview;
  G2 the preview rendered with no error — no "Not found" flash after any edit (polled every 200 ms), no
     error result, the Table has rows;
  G3 the widgets asked for — PageHeader "Pod sizing", a PieChart with semantic colours bound to the
     RESTAction whose resolved data has ≥1 slice with a count, a Table bound to it whose Verdict column
     shows verdicts, and the RESTAction reads both /api/v1/pods and metrics.k8s.io;
  G4 Publish — "Krateo pushes the page…", the strip and the form name the same repo, the blast radius;
     then (not in a dry run) "Published", the claim publish-<slug>, and the row on the hub.

Usage: python3 rec_pb_v1.py OUT_DIR --name pb-v1-20261002-1 [--stop-before-publish]
       (env NO_VIDEO=1 to rehearse, HEADED=1, THEME=dark|light, KEEP=1 to leave the draft held)
"""
import json
import os
import re
import time

import rec_common as rc

A = rc.args("pb-v1-take")
HERE = rc.HERE
SLUG = A.name
TITLE = "Pod sizing"
PIE = f"{SLUG}-verdicts"
TABLE = f"{SLUG}-pods"
ACTION = f"{SLUG}-query"
STEPS = [("pods", "/api/v1/pods"), ("metrics", "/apis/metrics.k8s.io/v1beta1/pods")]
# Prototyped with gojq over 057's own `kubectl get --raw` outputs and snowplow 1.12.22's quantity.jq
# (sizing/filter2.jq): 138 running pods, byVerdict Over 59 · Right-sized 16 · Under 22 · Unknown 41.
FILTER_HEAD = 'include "quantity";\n'
FILTER_REST = open(os.path.join(HERE, "sizing", "filter2.jq")).read().split("\n", 1)[1].rstrip("\n")
COLUMNS = [("Namespace", "namespace"), ("Pod", "pod"), ("CPU request", "request"), ("CPU used", "used"),
           ("Utilisation", "utilisation"), ("Verdict", "verdict")]
COLOR_MAP = {"Underprovisioned": "red", "Overprovisioned": "orange", "Right-sized": "green", "Unknown": "gray"}

T = None            # the Take: its clock, captions and gestures (rec_common)
PIE_DATA = {}       # the PieChart as snowplow resolved it, captured off the wire
kget = rc.kget


def beat(pg, ms, msg):
    T.beat(ms, msg)


def gate(ok, what):
    T.gate(ok, what)


def glide(pg, loc):
    T.glide(loc)


def type_slow(pg, loc, text, delay=70):
    T.type_slow(loc, text, delay)


def drag(pg, handle, target):
    """dnd-kit's PointerSensor: press on the HANDLE, pass the 6px activation distance, then stepped moves
    onto the drop well. dragTo's single jump never activates the sensor."""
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


def drag_split(pg, to_y):
    """The divider between the Layout canvas and the live render — a person's gesture."""
    s = pg.get_by_test_id("composer-split").bounding_box()
    pg.mouse.move(s["x"] + s["width"] / 2, s["y"] + s["height"] / 2, steps=24)
    pg.wait_for_timeout(300)
    pg.mouse.down()
    pg.mouse.move(s["x"] + s["width"] / 2, to_y, steps=30)
    pg.mouse.up()


def watch_render(pg, ms, msg):
    """A beat that WATCHES the live render: the re-apply after an edit must not flash a "Not found" card.
    Polled every 200 ms for the whole beat, so a one-second flash is caught, not sampled past."""
    print(f"  [{time.time() - T.t0:6.1f}s] · {msg}", flush=True)
    seen, end = [], time.time() + ms / 1000
    while time.time() < end:
        if pg.locator(".ant-result").filter(has_text="Not found").count():
            seen.append(round(time.time() - T.t0, 1))
        pg.wait_for_timeout(200)
    return seen


def frames(pg):
    """The canvas as 'Kind name' — the frame's handle is its kind, its testid carries its name."""
    return pg.eval_on_selector_all(
        "[data-testid^='canvas-frame-']",
        "e=>e.map(x=>x.innerText.split(String.fromCharCode(10))[0].trim() + ' ' + x.dataset.testid.slice('canvas-frame-'.length))")


def capture_pie(resp):
    """The PieChart as snowplow resolved it — what the canvas draws is not in the DOM, so read the wire."""
    if "piecharts" not in resp.url or PIE not in resp.url:
        return
    try:
        body = resp.json()
    except Exception:
        return

    def find(o):
        if isinstance(o, dict):
            wd = o.get("widgetData")
            if isinstance(wd, dict) and isinstance(wd.get("data"), list):
                return wd
            for v in o.values():
                r = find(v)
                if r:
                    return r
        elif isinstance(o, list):
            for v in o:
                r = find(v)
                if r:
                    return r
        return None
    # snowplow's resolved widget is `status.widgetData`; `spec.widgetData` is the authored one ([] until bound).
    wd = find(body.get("status")) if isinstance(body, dict) else None
    if wd is not None:
        PIE_DATA["widgetData"] = wd


def finish(t):
    """Off camera (trimmed): close the draft so its sandbox preview is removed — KEPT, never discarded: the
    close is only confirmed when its Popconfirm says "Close draft" (a record exists), not "Discard"."""
    pg = t.pg
    if os.environ.get("KEEP"):
        return
    for d in pg.get_by_role("dialog").all():  # a modal left open by a failed gate
        if d.is_visible() and d.get_by_role("button", name="Cancel").count():
            d.get_by_role("button", name="Cancel").click()
            pg.wait_for_timeout(500)
    if pg.get_by_role("button", name="Close draft").count():
        pg.get_by_role("button", name="Close draft").first.click()
        pg.wait_for_timeout(800)
        pop = pg.locator(".ant-popover").last
        if pop.get_by_role("button", name="Close draft").count():
            pop.get_by_role("button", name="Close draft").click()
            pg.wait_for_timeout(3000)
            print("  (finish) draft closed, record kept — sandbox preview removed")
        else:
            pg.keyboard.press("Escape")
            print("  (finish) the close would DISCARD — left held")


def add_columns(pg, dlg):
    """Table columns as the create form's own rows (frontend >= 1.6.81): Add columns, then title and valueKey."""
    for i, (title, key) in enumerate(COLUMNS):
        glide(pg, dlg.get_by_role("button", name="Add columns"))
        type_slow(pg, dlg.locator(f"#columns_{i}_title"), title, delay=30)
        type_slow(pg, dlg.locator(f"#columns_{i}_valueKey"), key, delay=30)


def add_color_map(pg, dlg):
    """The pie's colorMap as key -> palette-name rows under Advanced (frontend >= 1.6.81)."""
    add = dlg.get_by_role("button", name="Add entry")
    if not add.is_visible():
        glide(pg, dlg.get_by_text(re.compile(r"^Advanced")).first)
        pg.wait_for_timeout(500)
    for i, (verdict, colour) in enumerate(COLOR_MAP.items(), start=1):
        glide(pg, add)
        type_slow(pg, dlg.get_by_label(f"key {i}", exact=True), verdict, delay=35)
        value = dlg.get_by_label(f"value {i}", exact=True)
        glide(pg, value.locator("xpath=ancestor::*[contains(@class,'ant-select')][1]"))
        value.press_sequentially(colour, delay=60)
        glide(pg, pg.locator(f".ant-select-item-option[title='{colour}']").last)


def place(pg, kind, name, fields, extra=None):
    """Filter the palette, drag the kind onto the page, answer the fields its CRD requires."""
    flt = pg.get_by_placeholder("Filter by name or plural")
    type_slow(pg, flt, kind.lower(), delay=90)
    beat(pg, 700, f"palette: {kind}")
    drag(pg, pg.get_by_test_id(f"palette-item-{kind}"), pg.get_by_test_id(f"canvas-well-page-{SLUG}"))
    dlg = pg.get_by_role("dialog").filter(has_text=f"Create a {kind}").last
    dlg.wait_for()
    beat(pg, 900, f"Create a {kind} — the fields its CRD requires")
    type_slow(pg, dlg.locator("#krateoName"), name, delay=40)
    for field, value in fields.items():
        type_slow(pg, dlg.locator(f"#{field}"), value, delay=60)
    if extra:
        extra(pg, dlg)
    beat(pg, 1200, "answered")
    glide(pg, dlg.get_by_role("button", name="Create"))
    flash = watch_render(pg, 2500, f"{kind} placed")
    gate(f"{kind} {name}" in frames(pg), f"the {kind} landed on the page ({frames(pg)})")
    return flash


def take(t):
    global T
    T = t
    pg = t.pg
    pg.on("response", capture_pie)
    print(f"slug: {SLUG}")
    rc.require_fresh(SLUG)
    # 0. The hub.
    pg.goto(f"{rc.URL}/portal-builder", wait_until="domcontentloaded")
    beat(pg, 6000, "Portal Builder hub")
    rc.signed_in(t, "/portal-builder")
    t.marks["open"] = time.time() - 0.5
    toggle = pg.get_by_role("button", name="Autopilot").first
    if toggle.get_attribute("aria-pressed") == "true":  # by hand: the rail stays shut
        toggle.click()
        pg.wait_for_timeout(800)
    t.caption("The Portal Builder: pages for the portal, composed from widgets and data.")
    drafts = pg.get_by_text("Your drafts", exact=True)
    if drafts.count():
        drafts.scroll_into_view_if_needed()
        pg.mouse.move(900, 600, steps=20)
        beat(pg, 3000, "Your drafts / Unowned drafts, in frame, untouched")
        pg.mouse.wheel(0, -2000)
        beat(pg, 800, "back to the top")
    glide(pg, pg.get_by_text("Open the composer").first)
    pg.wait_for_url(re.compile(r"/portal-builder/compose"), timeout=20000)
    beat(pg, 3000, "composer, nothing held")
    gate(pg.get_by_role("button", name="Start a page").count() == 1 and not pg.get_by_role("button", name="Close draft").count(),
         "the composer holds no draft")

    # 1. Start the page.
    t.caption(f"Start a page: {SLUG}, titled “{TITLE}”.")
    glide(pg, pg.get_by_role("button", name="Start a page"))
    beat(pg, 900, "start modal")
    dlg = pg.get_by_role("dialog").filter(has_text="Start a page").last
    type_slow(pg, dlg.get_by_placeholder("fleet-health"), SLUG)
    type_slow(pg, dlg.get_by_placeholder("Fleet health"), TITLE)
    beat(pg, 800, "named")
    glide(pg, dlg.get_by_role("button", name="Start", exact=True))
    for _ in range(20):
        pg.wait_for_timeout(1000)
        if pg.get_by_test_id(f"canvas-well-page-{SLUG}").count() and pg.get_by_role("heading", name=TITLE).count():
            break
    t.caption("The page starts with its header, rendered live from the preview sandbox.")
    beat(pg, 2000, "draft started — root Flex + PageHeader, rendered live from the sandbox")
    gate(pg.get_by_test_id(f"canvas-well-page-{SLUG}").count() == 1, f"page-{SLUG} is on the canvas")

    # 2. Place the pie and the table.
    t.caption("A PieChart from the palette: its colours mapped to the four verdicts.")
    flash = place(pg, "PieChart", PIE, {"angleField": "count", "colorField": "verdict"}, add_color_map)
    t.caption("A Table: one column per field — namespace, pod, request, usage, utilisation, verdict.")
    flash += place(pg, "Table", TABLE, {}, add_columns)
    pg.get_by_placeholder("Filter by name or plural").fill("")
    gate(not flash, f"no Not found flash after the drops {flash}")
    gate("cards only" not in pg.get_by_test_id("canvas-panel").inner_text(), "no 'cards only' tag on the page Flex")

    # 3. The RESTAction, written in the Table's Data modal: two sources, one join.
    t.caption("The data: one RESTAction, written in the Table's Data dialog.")
    glide(pg, pg.get_by_label(f"Data for {TABLE}"))
    data = pg.get_by_role("dialog").filter(has_text=f"Data for {TABLE}").last
    data.wait_for()
    beat(pg, 900, "Data for the table")
    glide(pg, data.get_by_text("Write a new one"))
    type_slow(pg, data.get_by_placeholder("pod-sizing"), ACTION, delay=40)
    glide(pg, data.get_by_role("button", name="Add a step"))
    names = data.get_by_placeholder("pods", exact=True)
    paths = data.get_by_placeholder("/api/v1/namespaces/krateo-system/pods")
    for i, (step, path) in enumerate(STEPS):
        type_slow(pg, names.nth(i), step, delay=60)
        type_slow(pg, paths.nth(i), path, delay=35)
    t.caption("Two steps: the pods, for their CPU requests, then metrics.k8s.io, for their live usage.")
    glide(pg, data.locator(".ant-select").nth(1))
    glide(pg, pg.locator(".ant-select-item-option", has_text="after pods").last)
    beat(pg, 1500, "metrics runs after pods")
    flt = data.locator("textarea").first
    glide(pg, flt)
    flt.press_sequentially(FILTER_HEAD, delay=60)
    pg.keyboard.insert_text(FILTER_REST)
    flt.evaluate("e => { e.scrollTop = 0 }")   # back to line 1, so `include "quantity";` stays in frame
    gate("provisioning_verdict" in flt.input_value() and flt.input_value().startswith('include "quantity";'),
         "the filter starts include \"quantity\"; and calls provisioning_verdict")
    vb = flt.bounding_box()
    pg.mouse.move(vb["x"] + vb["width"] * 0.55, vb["y"] + vb["height"] * 0.55, steps=30)  # over the verdict line
    t.caption("The filter joins them and gives each pod a verdict: utilisation against its request.")
    beat(pg, 5000, "the join and the verdict, readable")
    pg.screenshot(path=os.path.join(t.out, "restaction.png"))

    # 4. Bind the Table: its rows. The template row starts on the kind's own data path (>= 1.6.81).
    glide(pg, data.get_by_role("tab", name="What fills the widget"))
    beat(pg, 800, "what fills the widget")
    gate(data.get_by_label("widgetData path 1").input_value() == "dataSource", "the Table's row starts on dataSource")
    type_slow(pg, data.get_by_label("expression 1"), ".rows", delay=80)
    t.caption("The Table's rows come from the RESTAction's .rows.")
    beat(pg, 1500, "dataSource ← .rows")
    glide(pg, data.get_by_role("button", name="Apply"))
    flash = []
    for _ in range(40):
        flash += watch_render(pg, 1000, "waiting for rows")
        if pg.locator(".ant-table-row").count():
            break
    gate(pg.locator(".ant-table-row").count() > 0, "the Table renders rows from the RESTAction")

    # 5. Bind the pie to the SAME RESTAction — picked from "In this draft" (>= 1.6.81), no YAML.
    t.caption("The pie reads the same RESTAction, picked from this draft: its .byVerdict counts.")
    glide(pg, pg.get_by_label(f"Data for {PIE}"))
    data = pg.get_by_role("dialog").filter(has_text=f"Data for {PIE}").last
    data.wait_for()
    beat(pg, 900, "Data for the pie")
    glide(pg, data.get_by_test_id("action-picker"))
    group = pg.locator(".ant-select-item-group", has_text="In this draft")
    gate(group.count() > 0, "the picker offers the draft's own RESTActions, 'In this draft'")
    beat(pg, 1200, "In this draft")
    glide(pg, pg.locator(f".ant-select-item-option[title='{ACTION}']").first)
    glide(pg, data.get_by_role("tab", name="What fills the widget"))
    gate(data.get_by_label("widgetData path 1").input_value() == "data", "the pie's row starts on data")
    type_slow(pg, data.get_by_label("expression 1"), ".byVerdict", delay=80)
    beat(pg, 1500, "data ← .byVerdict")
    glide(pg, data.get_by_role("button", name="Apply"))
    flash += watch_render(pg, 3000, "pie bound")

    # 6. The live render: pie and table together.
    glide(pg, pg.get_by_role("tab", name=re.compile(r"^Rendered")))
    t.caption("The live render: the pie of verdicts and the pods, worst first.")
    drag_split(pg, 340)   # the canvas yields most of the column: header, pie and table on one screen
    t.park()
    flash += watch_render(pg, 3000, "the live render")
    pg.screenshot(path=os.path.join(t.out, "live-render.png"))
    pb = pg.locator("[class*='pieChart']").first.bounding_box()
    pg.mouse.move(pb["x"] + pb["width"] * 0.42, pb["y"] + pb["height"] * 0.3, steps=25)   # hover a slice: its tooltip
    flash += watch_render(pg, 2500, "the pie: a slice's tooltip")
    t.park()
    flash += watch_render(pg, 1500, "the pie: verdicts, nothing over it")
    pg.screenshot(path=os.path.join(t.out, "pie-and-table.png"))
    table = pg.locator(".ant-table").first
    tb = table.bounding_box()
    pg.mouse.move(tb["x"] + tb["width"] * 0.8, tb["y"] + 60, steps=25)
    flash += watch_render(pg, 4000, "the table: worst first")
    gate(not flash, f"no Not found flash after the bind, the file edits or the render {flash}")

    check_gates(pg)

    # 7. What it will publish.
    t.caption("The files the change request will commit: page, header, pie, table and RESTAction.")
    glide(pg, pg.get_by_role("tab", name="Files"))
    beat(pg, 3500, "the files — page, header, pie, table, RESTAction")
    glide(pg, pg.get_by_role("tab", name=re.compile(r"^Rendered")))
    beat(pg, 1500, "back to the render")

    # 8. G4 — Publish.
    pg.mouse.wheel(0, -3000)
    beat(pg, 600, "top")
    strip = pg.get_by_text("Publishes to", exact=True).locator("xpath=..").inner_text()
    wrote = t.publish("page", SLUG, A.stop_before_publish, by_agentiko=False, blurb="Krateo pushes the page")
    gate(SLUG in strip, f"the strip names the same repo ({strip!r} ∋ {SLUG})")
    if not wrote:
        return
    t.published_alert()
    t.claim_exists(SLUG)
    t.hub_row("/portal-builder", SLUG, "Portal Builder")
    t.mark("end")


def check_gates(pg):
    # G1 — held draft, with its record and its owner-scoped preview on the cluster.
    shown = frames(pg)
    print("  canvas:", shown)
    gate(pg.get_by_role("button", name="Close draft").count() == 1, "G1 a page draft is held in the composer")
    gate(f"Flex page-{SLUG}" in shown, f"G1 the held draft is page-{SLUG}")
    for _ in range(10):
        if pg.get_by_text(re.compile(r"^Saved")).count():
            break
        pg.wait_for_timeout(1000)
    gate(pg.get_by_text(re.compile(r"^Saved")).count() > 0, "G1 the draft autosaved (Saved · HH:MM)")
    flexes = [n for n in kget("-n", "krateo-preview", "get", "flexes", "-o", "name").split()
              if re.fullmatch(rf"flex\.widgets\.templates\.krateo\.io/page-{re.escape(SLUG)}-[0-9a-f]{{8}}", n)]
    gate(len(flexes) == 1, f"G1 the owner-scoped preview is in krateo-preview: {flexes}")
    print(f"  PREVIEW {flexes[0].split('/')[-1]}")
    records = [n for n in kget("-n", "krateo-preview", "get", "configmaps", "-o", "name").split() if n.endswith(f"-{SLUG}") and "draft-page-" in n]
    gate(len(records) >= 1, f"G1 the draft record is stored: {records}")

    # G2 — the render, no error.
    body = pg.locator("body").inner_text()
    rows = pg.locator(".ant-table-row").count()
    gate(rows > 0, f"G2 the rendered table has {rows} rows")
    gate(not pg.locator(".ant-result-error, .ant-result-warning, .ant-result-500, .ant-result-404").count()
         and "Not found" not in body and "It is necessary to configure columns" not in body,
         "G2 the preview rendered with no error")

    # G3 — the widgets asked for.
    gate(f"PageHeader page-{SLUG}-header" in shown, "G3 the PageHeader is on the page")
    gate(pg.get_by_role("heading", name=TITLE).count() > 0, f"G3 the header reads {TITLE}")
    gate(f"PieChart {PIE}" in shown and f"Table {TABLE}" in shown, "G3 the PieChart and the Table are on the page")
    for name in (PIE, TABLE):
        gate(pg.get_by_test_id(f"canvas-frame-{name}").get_by_text("data", exact=True).count() > 0, f"G3 {name} reads its data from a RESTAction")
    wd = PIE_DATA.get("widgetData") or {}
    slices = [d for d in wd.get("data", []) if isinstance(d, dict) and d.get("count")]
    print(f"  pie data: {wd.get('data')}")
    gate(len(slices) >= 1, f"G3 the pie has {len(slices)} slices with a count")
    gate(wd.get("colorMap") == COLOR_MAP, f"G3 the pie's colours are semantic ({wd.get('colorMap')})")
    canvas = pg.locator("canvas").first
    cb = canvas.bounding_box() if canvas.count() else None
    gate(cb and cb["height"] > 100 and cb["y"] >= 0 and cb["y"] + cb["height"] <= rc.H,
         f"G3 the pie is drawn, whole, on screen (canvas {cb and [round(cb['y']), round(cb['height'])]})")
    heads = [h.strip().lower() for h in pg.locator(".ant-table-thead th").all_inner_texts() if h.strip()]
    print("  columns:", heads)
    gate("verdict" in heads, "G3 the table has a Verdict column")
    verdicts = [t for t in pg.locator(".ant-table-tbody .ant-tag").all_inner_texts()
                if t in ("Overprovisioned", "Underprovisioned", "Right-sized", "Unknown")]
    gate(verdicts, f"G3 the Verdict column shows verdicts ({sorted(set(verdicts))})")
    # frontend 1.6.90: no verdict tag clipped. Measured on every rendered tag; the column saved as a frame.
    clip = pg.evaluate("""() => {
      const tags = [...document.querySelectorAll('.ant-table-tbody .ant-tag')];
      const rows = tags.map(t => { const r = t.getBoundingClientRect(), td = t.closest('td'), c = td ? td.getBoundingClientRect() : r;
        let clippedBy = null;
        for (let a = t.parentElement; a && a !== document.body; a = a.parentElement) {
          const st = getComputedStyle(a);
          if (st.overflowX !== 'visible' || st.overflow !== 'visible') {
            const ar = a.getBoundingClientRect();
            if (r.right > ar.right + 1 || r.left < ar.left - 1) { clippedBy = (a.className || a.tagName).toString().split(' ')[0]; break; }
          }
        }
        if (r.right > innerWidth || r.left < 0) clippedBy = clippedBy || 'viewport';
        return { text: t.textContent.trim(), own: t.scrollWidth > t.clientWidth + 1, cell: r.right > c.right + 1 || r.left < c.left - 1, clippedBy }; });
      const sc = document.querySelector('.ant-table-content, .ant-table-body');
      return { tags: rows.length, clipped: rows.filter(x => x.own || x.cell || x.clippedBy), scrollX: sc ? [sc.scrollWidth, sc.clientWidth] : null };
    }""")
    print(f"  VERDICT TAGS: {clip['tags']} rendered, clipped {clip['clipped'][:5]}, table scroll {clip['scrollX']}")
    pg.locator(".ant-table").first.screenshot(path=os.path.join(T.out, "table.png"))
    col = pg.evaluate("""() => { const th = [...document.querySelectorAll('.ant-table-thead th')].find(h => /verdict/i.test(h.textContent));
      const r = th && th.getBoundingClientRect(); const t = document.querySelector('.ant-table').getBoundingClientRect();
      return r ? { x: r.left - 8, y: r.top - 4, width: r.width + 16, height: Math.min(t.bottom, innerHeight) - r.top + 4 } : null; }""")
    if col:
        pg.screenshot(path=os.path.join(T.out, "verdict-column.png"), clip=col)
    gate(clip["tags"] and not clip["clipped"], f"every verdict tag shows in full ({len(clip['clipped'])} of {clip['tags']} clipped)")
    ra = [n for n in kget("-n", "krateo-preview", "get", "restactions", "-o", "name").split()
          if re.fullmatch(rf"restaction\.templates\.krateo\.io/{re.escape(ACTION)}-[0-9a-f]{{8}}", n)]
    gate(len(ra) == 1, f"G3 the RESTAction is in the sandbox: {ra}")
    spec = kget("-n", "krateo-preview", "get", ra[0], "-o", "jsonpath={.spec.api[*].path}")
    gate("/api/v1/pods" in spec and "metrics.k8s.io" in spec, f"G3 the RESTAction reads pods and metrics.k8s.io ({spec})")

    head = pg.locator(".ant-table-thead").first.bounding_box()
    row = pg.locator(".ant-table-row").first.bounding_box()
    gate(head and row and row["y"] >= head["y"] + head["height"] - 1 and row["y"] + row["height"] <= rc.H,
         f"the first table row is fully visible (row top {row and round(row['y'])} ≥ header bottom {head and round(head['y'] + head['height'])})")
    gate("cards only" not in pg.get_by_test_id("canvas-panel").inner_text(), "still no 'cards only' tag")


rc.run(A.out, take, f"pb-v1-{SLUG}.mp4", finish=finish)
