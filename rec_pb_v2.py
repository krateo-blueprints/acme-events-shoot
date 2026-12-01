"""PB V2 — Pod sizing with Agentiko: one sentence in the rail, on the same surface V1 builds it by hand.

V1 builds "Pod sizing" in /portal-builder/compose: a PageHeader, a PieChart of verdicts and a Table of
pods, both bound to ONE RESTAction that joins pod CPU requests (/api/v1/pods) with live usage
(metrics.k8s.io) through `include "quantity";` and provisioning_verdict. Here the composer is open with
NOTHING held, the ask goes into the Agentiko rail (the product's Autopilot rail) in a fresh thread, and the
page the agent drafts lands in the SAME composer: the Layout canvas, the Objects tree, the live render from
the preview sandbox. Then "Publish it.": the agent asks to publish, the portal's destination form and
blast-radius confirm open, a person confirms both, and the take ends on the page's row on the hub.

2026-10-02 (frontend 1.6.89, ComposerHost): through Publish (the owner); NAME argument, fresh; captions burned in;
--stop-before-publish stops at the blast-radius confirm.

FRESH THREAD, always: the agent reads its own history, and a thread carrying earlier turns can route
around the page tools.

GATES, asserted as the take runs, never assumed (not lowered: a failure is reported, not worked around):
  G1 a held page draft exists — page-<slug> in the composer, autosaved, and (read-only on 057) its draft
     record and its owner-scoped preview Flex page-<slug>-<8hex> in krateo-preview;
  G2 the preview rendered with no error — no error result, no "Not found";
  G3 a PageHeader (the ask names the title — 2026-10-02: an ask without one drew none, and the gate stays);
     a PieChart whose resolved data has ≥1 slice with a count, and which is drawn; a Table
     with a Verdict column showing verdicts and rows; the draft's RESTAction reads metrics.k8s.io; the
     RESTAction is not drawn on the Layout canvas;
  G4 after "Publish it." — the destination form says the agent asked, "Krateo pushes the page…", the
     repository is the page's; the blast radius; then (not in a dry run) the claim and the hub's row.

Usage: python3 rec_pb_v2.py OUT_DIR --name pb-v2-20261002-1 [--stop-before-publish]
       (env NO_VIDEO=1, HEADED=1, SETTLE_MAX=seconds, ASK=override, KEEP=1)
"""
import json
import os
import re
import time

import rec_common as rc

A = rc.args("pb-v2-take")
OUT = A.out
SLUG = A.name
SETTLE_MAX = int(os.environ.get("SETTLE_MAX", "420"))
QUIET_S = int(os.environ.get("QUIET_S", "20"))   # the rail quiet this long after the last read-back chip
ASK = os.environ.get("ASK", (
    f"Build me a page named {SLUG}, titled Pod sizing, showing which running pods in the cluster, leaving out kube-system and completed "
    "pods, are overprovisioned or underprovisioned — compare each pod's CPU request with its live usage — as a pie "
    "chart of the verdicts coloured red for Underprovisioned, orange for Overprovisioned, green for Right-sized and "
    "gray for Unknown, and a table of the pods, worst first, with the verdict as a tag in the same colours."))
SEMANTIC = {"Underprovisioned": "red", "Overprovisioned": "orange", "Right-sized": "green", "Unknown": "gray"}
VERDICTS = ("Overprovisioned", "Underprovisioned", "Right-sized", "Unknown")
kget = rc.kget
T = None
PIES = {}        # PieChart name -> snowplow's resolved widgetData, captured off the wire


def beat(pg, ms, msg):
    T.beat(ms, msg)


def gate(ok, what):
    T.gate(ok, what)


def glide(pg, loc):
    T.glide(loc)


def drag_split(pg, to_y):
    """The divider between the Layout canvas and the live render — a person's gesture."""
    s = pg.get_by_test_id("composer-split").bounding_box()
    pg.mouse.move(s["x"] + s["width"] / 2, s["y"] + s["height"] / 2, steps=24)
    pg.wait_for_timeout(300)
    pg.mouse.down()
    pg.mouse.move(s["x"] + s["width"] / 2, to_y, steps=30)
    pg.mouse.up()


def frames(pg):
    """The canvas as 'Kind name' — the frame's handle is its kind, its testid carries its name."""
    return pg.eval_on_selector_all(
        "[data-testid^='canvas-frame-']",
        "e=>e.map(x=>x.innerText.split(String.fromCharCode(10))[0].trim() + ' ' + x.dataset.testid.slice('canvas-frame-'.length))")


def capture_pie(resp):
    """snowplow's resolved PieChart (status.widgetData) — what the canvas draws is not in the DOM."""
    if "resource=piecharts" not in resp.url or "krateo-preview" not in resp.url:
        return
    try:
        body = resp.json()
    except Exception:
        return
    if not isinstance(body, dict) or not isinstance(body.get("status"), dict):
        return
    wd = body["status"].get("widgetData")
    name = (body.get("metadata") or {}).get("name", "")
    # Every preview pie is kept; the gate keeps the ones on THIS draft's canvas. The agent does not always put
    # the slug in a widget's name (dry-pb-v2-20261003-3: pod-sizing-pie), so the slug cannot be the filter.
    if isinstance(wd, dict) and name:
        PIES[name] = wd


TABLES = {}      # Table name -> snowplow's resolved widgetData (its whole dataSource), captured off the wire


def capture_table(resp):
    """snowplow's resolved Table — every row, not only the ones the virtual table draws."""
    if "resource=tables" not in resp.url or "krateo-preview" not in resp.url:
        return
    try:
        body = resp.json()
    except Exception:
        return
    if isinstance(body, dict) and isinstance(body.get("status"), dict):
        wd = body["status"].get("widgetData")
        name = (body.get("metadata") or {}).get("name", "")
        if isinstance(wd, dict) and name:
            TABLES[name] = wd


def table_rows(wd):
    """dataSource rows as {valueKey: value} — a cell's stringValue, or its numberValue."""
    rows = []
    for row in wd.get("dataSource") or wd.get("data") or []:
        cells = row if isinstance(row, list) else row.get("cells", []) if isinstance(row, dict) else []
        d = {}
        for c in cells:
            if isinstance(c, dict) and "valueKey" in c:
                # A cell's value is in whichever field its type uses — decimalValue (a string) for a decimal
                # column (dry-pb-v2-20261004-4's util): the first one set, not stringValue's null.
                v = next((c[f] for f in ("stringValue", "numberValue", "decimalValue", "integerValue", "value")
                          if c.get(f) is not None), None)
                d[c["valueKey"]] = v
        rows.append(d)
    return rows


def as_number(v):
    try:
        return float(str(v).replace("%", "").replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def segments(t):
    """1.5 s of the empty composer, then from the fresh thread to the end: the rail reopens on the LAST thread
    before New thread clears it, and that thread does not belong in the take."""
    s = t.marks["start"]
    a0 = t.marks["open"] - s
    b0 = t.marks["fresh"] - s - 0.2
    b1 = t.marks.get("end", t.marks.get("armed", time.time())) - s + 3.5
    return [(a0, a0 + 1.5), (b0, b1)]


def finish(t):
    """Off camera: close the draft, record KEPT (only when the Popconfirm says "Close draft", never "Discard")."""
    pg = t.pg
    if os.environ.get("KEEP"):
        return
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
    try:
        with open(os.path.join(t.out, "rail.txt"), "w") as f:
            f.write(t.rail_text())
    except Exception:
        pass


def take(t):
    global T
    T = t
    pg = t.pg
    pg.on("response", capture_pie)
    pg.on("response", capture_table)
    print(f"slug: {SLUG}\nask: {ASK}")
    rc.require_fresh(SLUG)
    rc.wait_agents_idle()
    pg.goto(f"{rc.URL}/portal-builder/compose", wait_until="domcontentloaded")
    beat(pg, 7000, "composer open, nothing held")
    rc.signed_in(t, "/portal-builder/compose")
    t.marks["open"] = time.time() - 1
    gate(pg.get_by_role("button", name="Start a page").count() == 1 and not pg.get_by_role("button", name="Close draft").count(),
         "the composer holds no draft")
    t.caption("The Portal Builder composer, empty. This time Agentiko builds the page.")

    # 1. Ask, in a fresh thread.
    t.open_rail_fresh()
    t.caption("One sentence: which pods are over- or underprovisioned, as a pie and a table.")
    t.ask(ASK)
    t.caption("Agentiko works through the page composer's own tools: start, place, bind, preview.")

    # 2. The turn: the draft lands in the composer, both widgets bound, the preview renders — and, since
    # frontend 1.6.92, the rail reads the render back: a chip "Preview rendered: …" or "preview rendered with
    # N problems: …", and on problems a hidden follow-up turn (fix round N of 3) that delegates and re-previews.
    # SETTLED = the table has rows and a pie is on the canvas, a read-back chip is in the rail, the rail is not
    # STREAMING, and nothing in the rail or on the canvas has changed for QUIET_S — a problems chip is
    # followed by its fix turn within seconds, so a quiet rail after a chip is the loop's end.
    t_ask = time.time()
    last, quiet_since, t_ready = None, time.time(), None
    chips_seen = []
    readback = re.compile(r"^(Preview rendered\b.*|preview rendered with .*|could not read the preview.*|the preview has problems, but .*)$", re.M)
    while time.time() - t_ask < SETTLE_MAX:
        pg.wait_for_timeout(2500)
        text = t.rail_text()
        if re.search(r"asking frontend-agent", text, re.I) and "label" not in t.marks:
            t.mark("label")
            t.caption("Agentiko hands the page to its frontend specialist.")
        if "Autopilot request failed" in text:
            raise SystemExit("GATE FAILED: the rail answered with a transport error")
        for chip in readback.findall(text):
            if chip not in chips_seen:
                chips_seen.append(chip)
                print(f"  [{time.time() - t.t0:6.1f}s] +{time.time() - t_ask:4.0f}s READ-BACK CHIP: {chip[:300]}", flush=True)
                if chip.startswith("preview rendered with"):
                    t.caption("The rail read the preview back and found problems: Agentiko is asked to fix them.")
                elif chip.startswith("Preview rendered"):
                    t.caption("The rail read the preview back: every widget rendered with data.")
        shown = frames(pg)
        if shown and "populating" not in t.marks:
            t.mark("populating")
            t.caption("The page lands in the same composer, widget by widget.")
        streaming = bool(re.match(r"\s*Autopilot\s*\n\s*STREAMING", text))
        state = (tuple(shown), text)
        if state != last or streaming:
            if state != last:
                print(f"  [{time.time() - t.t0:6.1f}s] +{time.time() - t_ask:4.0f}s canvas={shown} streaming={streaming} | "
                      f"{text[-140:].replace(chr(10), ' | ')}", flush=True)
            last, quiet_since = state, time.time()
            continue
        ready = (any(f.startswith("Table") for f in shown) and any(f.startswith("PieChart") for f in shown)
                 and pg.locator(".ant-table-row").count() > 0)
        if ready and t_ready is None:
            t_ready = time.time() - t_ask
        if ready and chips_seen and time.time() - quiet_since >= QUIET_S:
            break
    settled = time.time() - t_ask
    print(f"  READY {t_ready if t_ready is None else round(t_ready)}s (table rows + a pie on the canvas)")
    print(f"  SETTLE {settled - QUIET_S:.0f}s to the last change, then {QUIET_S}s quiet (ceiling {SETTLE_MAX}s)")
    print(f"  READ-BACK CHIPS ({len(chips_seen)}): {chips_seen}")
    with open(os.path.join(OUT, "readback-chips.json"), "w") as f:
        json.dump(chips_seen, f, indent=1)
    if t_ready is not None and chips_seen:
        t.waited(t_ask, "The page is drafted, previewed and read back")
    gate(t_ready is not None, f"the page settled with a Table and a PieChart inside {SETTLE_MAX}s (canvas {frames(pg)})")
    gate(chips_seen, "the rail read the preview back (a 'Preview rendered' chip)")
    gate(not chips_seen[-1].startswith(("preview rendered with", "could not read")),
         f"the LAST read-back is clean, not problems: {chips_seen[-1][:200]}")
    t.rail().screenshot(path=os.path.join(OUT, "rail.png"))
    badges = pg.evaluate("""() => [...document.querySelectorAll('aside *, [role=complementary] *')]
      .filter(e => e.children.length === 0 && /^READ-?ONLY$/i.test(e.textContent.trim()))
      .map(e => { const cs = getComputedStyle(e), lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.35, r = e.getBoundingClientRect();
                  return { text: e.textContent.trim(), w: Math.round(r.width), h: Math.round(r.height), lines: Math.max(1, Math.round(r.height / lh)) }; })""")
    print(f"  READ-ONLY BADGES: {badges}")
    gate(badges and all(b["lines"] == 1 for b in badges), f"the READ-ONLY badge is on one line ({badges})")
    beat(pg, 2500, "the page the agent built, in the same composer")

    # 3. The render: pull the split up so header, pie and table share the screen.
    t.caption("The live render: the pie of verdicts and the pods, worst first.")
    drag_split(pg, 340)
    t.park()
    beat(pg, 3500, "the live render")
    pg.screenshot(path=os.path.join(OUT, "pie-and-table.png"))
    pie = pg.locator("[class*='pieChart']").first
    if pie.count():
        pb = pie.bounding_box()
        pie.scroll_into_view_if_needed()
        pg.mouse.move(pb["x"] + pb["width"] * 0.4, pb["y"] + pb["height"] * 0.35, steps=25)
    beat(pg, 2500, "the pie: a slice's tooltip")
    t.park()
    beat(pg, 1000, "the pie: verdicts, nothing over it")
    table = pg.locator(".ant-table").first
    if table.count():
        table.scroll_into_view_if_needed()
        tb = table.bounding_box()
        pg.mouse.move(tb["x"] + tb["width"] * 0.8, tb["y"] + 50, steps=25)
    beat(pg, 3500, "the table: worst first")
    t.park()   # off the table too: the hover left the pointer over the first verdict tag in every table frame

    check_gates(pg)

    # 4. What it authored.
    t.caption("The files it authored — the same kinds of file a person's page has.")
    glide(pg, pg.get_by_role("tab", name="Files"))
    beat(pg, 3500, "the files it authored — page, header, pie, table, RESTAction")
    glide(pg, pg.get_by_role("tab", name=re.compile(r"^Rendered")))
    beat(pg, 1500, "the live render again")

    # 5. G4 — "Publish it."
    pg.mouse.wheel(0, -3000)
    t.caption("Now: “Publish it.”")
    t.ask("Publish it.", delay=60)
    wrote = t.publish("page", SLUG, A.stop_before_publish, by_agentiko=True, blurb="Krateo pushes the page")
    if not wrote:
        return
    t.beat(4000, "the rail answers")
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
    gate(not pg.locator(".ant-result-error, .ant-result-warning, .ant-result-500, .ant-result-404").count()
         and "Not found" not in body and "It is necessary to configure columns" not in body,
         "G2 the preview rendered with no error")

    # G3 — the widgets asked for.
    headers = [f for f in shown if f.startswith("PageHeader")]
    gate(headers, f"G3 a PageHeader is on the page: {headers}")
    gate(not [f for f in shown if f.startswith("RESTAction")], "the RESTAction is not drawn on the Layout canvas")
    pies = [f for f in shown if f.startswith("PieChart")]
    gate(pies, f"G3 a PieChart is on the page: {pies}")
    # This draft's pies: the preview CR is <name>-<8hex owner hash>; the canvas names <name>.
    mine = {f.split(" ", 1)[1] for f in pies}
    for name in list(PIES):
        if re.sub(r"-[0-9a-f]{8}$", "", name) not in mine:
            PIES.pop(name)
    for name, wd in PIES.items():
        print(f"  pie {name}: angleField={wd.get('angleField')} colorField={wd.get('colorField')} "
              f"colorMap={wd.get('colorMap')} innerRadius={wd.get('innerRadius')} legend={wd.get('legend')} data={wd.get('data')}")
    angle = {name: wd.get("angleField") for name, wd in PIES.items()}
    slices = [d for wd in PIES.values() for d in (wd.get("data") or [])
              if isinstance(d, dict) and isinstance(d.get(wd.get("angleField")), (int, float)) and d.get(wd.get("angleField")) > 0]
    gate(slices, f"G3 the pie's resolved data has {len(slices)} slices with a value ({angle})")
    canvas = pg.locator("[class*='pieChart'] canvas").first
    cb = canvas.bounding_box() if canvas.count() else None
    gate(cb and cb["height"] > 100, f"G3 the pie is drawn (canvas {cb and [round(cb['y']), round(cb['height'])]})")
    cmaps = [wd.get("colorMap") or {} for wd in PIES.values()]
    gate(any(all(cm.get(v) == c for v, c in SEMANTIC.items()) for cm in cmaps),
         f"G3 the pie's colorMap is semantic ({cmaps})")
    rows = pg.locator(".ant-table-row").count()
    gate(rows > 0, f"G3 the rendered table has {rows} rows")
    # Worst first, and no system or finished pods: read the rendered rows, then the RA's own output shape.
    first = pg.locator(".ant-table-row").first.inner_text()
    gate("Underprovisioned" in first, f"G3 worst first — the first row is Underprovisioned ({first.splitlines()})")
    # WORST FIRST means the most over-used first: down the Underprovisioned rows in view, the utilisation
    # must not rise (dry-pb-v2-20261004-2 sorted it ascending — 82.7 % first — and passed the old gate).
    heads_now = [h.strip().lower() for h in pg.locator(".ant-table-thead th").all_inner_texts()]
    util_i = next((i for i, h in enumerate(heads_now) if "util" in h or "%" in h), None)
    if util_i is not None:
        vals = []
        for r in pg.locator(".ant-table-row").all_inner_texts()[:12]:
            cells = [c.strip() for c in re.split(r"[\t\n]", r) if c.strip()]
            if "Underprovisioned" in cells and util_i < len(cells):
                try:
                    vals.append(float(cells[util_i].rstrip("%").replace(",", "")))
                except ValueError:
                    pass
        print(f"  WORST FIRST: utilisation down the Underprovisioned rows in view: {vals}")
        gate(all(a >= b for a, b in zip(vals, vals[1:])), f"G3 worst first — utilisation does not rise down the table ({vals[:6]})")
    # WORST FIRST across the WHOLE result (frontend 1.6.93's sort rule), read from snowplow's resolved Table —
    # every row, not the ones the virtual table draws. Read-only: the response the page itself fetched.
    tables = [f.split(" ", 1)[1] for f in shown if f.startswith("Table")]
    mine = {k: v for k, v in TABLES.items() if re.sub(r"-[0-9a-f]{8}$", "", k) in tables}
    gate(mine, f"the resolved Table was read off the wire ({list(TABLES)})")
    wd = list(mine.values())[-1]
    full = table_rows(wd)
    total = wd.get("total")
    print(f"  FULL TABLE: {len(full)} rows in dataSource" + (f", total {total} (server-side pages: NOT the whole result)" if total and total > len(full) else ""))
    vkey = next((k for k in (full[0] if full else {}) if any(r.get(k) in VERDICTS for r in full)), None)
    ukey = next((k for k in (full[0] if full else {}) if re.search(r"util|pct|percent", k, re.I)), None)
    nkey = next((k for k in (full[0] if full else {}) if re.search(r"^pod$|name", k, re.I)), None)
    gate(vkey and ukey, f"the table has a verdict key and a utilisation key ({vkey}, {ukey}; keys {list(full[0]) if full else []})")
    with open(os.path.join(OUT, "table-data.json"), "w") as f:
        json.dump({"verdictKey": vkey, "utilKey": ukey, "total": total, "rows": full, "raw": wd.get("dataSource")}, f, indent=1)
    verdicts = [r.get(vkey) for r in full]
    utils = [as_number(r.get(ukey)) for r in full]
    under = [i for i, v in enumerate(verdicts) if v == "Underprovisioned"]
    gate(under and under == list(range(len(under))),
         f"G3 every Underprovisioned row comes first ({len(under)} of {len(full)}; first other at {next((i for i, v in enumerate(verdicts) if v != 'Underprovisioned'), None)})")
    rises = []
    for i in range(1, len(full)):
        if verdicts[i] == verdicts[i - 1] and utils[i] is not None and utils[i - 1] is not None and utils[i] > utils[i - 1]:
            rises.append((i, verdicts[i], utils[i - 1], utils[i]))
    numeric = sum(u is not None for u in utils)
    gate(numeric >= len(under), f"G3 the utilisation column parsed ({numeric} of {len(full)} rows numeric; key {ukey})")
    gate(not rises, f"G3 within each verdict group utilisation never rises (rises: {rises[:4]})")
    under_utils = [utils[i] for i in under if utils[i] is not None]
    gate(under_utils and utils[0] == max(under_utils), f"G3 the first row has the highest utilisation ({utils[0]} vs max {max(under_utils) if under_utils else None})")
    groups = {}
    for v in verdicts:
        groups[v] = groups.get(v, 0) + 1
    ties = [(full[i - 1].get(nkey), full[i].get(nkey), verdicts[i], utils[i]) for i in range(1, len(full))
            if verdicts[i] == verdicts[i - 1] and utils[i] is not None and utils[i] == utils[i - 1]]
    print(f"  ORDER: groups in order {list(dict.fromkeys(verdicts))} sizes {groups}; first {utils[0]}; ties {len(ties)}: {ties[:8]}")
    body_rows = pg.locator(".ant-table-tbody").first.inner_text()
    gate("kube-system" not in body_rows, "G3 no kube-system pods in the table")
    # Completed pods, told apart by name: the cluster's non-Running pods (read-only) must not be among the
    # rows on screen. A virtual table renders only the rows in view, so this checks what the camera sees.
    done = set(kget("get", "pods", "-A", "--field-selector", "status.phase!=Running",
                    "-o", "jsonpath={range .items[*]}{.metadata.name}{'\\n'}{end}").split())
    shown_pods = {c.strip() for c in pg.locator(".ant-table-tbody td").all_inner_texts()}
    leaked = sorted(done & shown_pods)
    print(f"  completed pods on the cluster: {len(done)}; rendered among the rows: {leaked}")
    gate(not leaked, "G3 no completed pods among the rendered rows")
    # frontend 1.6.90: a verdict tag is never clipped ("Underprovision" with the rail open, 1.6.89). Measured on
    # every tag rendered: its own text overflow, and its right edge against its cell's; and whether the table
    # scrolls sideways instead.
    clip = pg.evaluate("""() => {
      const tags = [...document.querySelectorAll('.ant-table-tbody .ant-tag')];
      const rows = tags.map(t => { const r = t.getBoundingClientRect(), td = t.closest('td'), c = td ? td.getBoundingClientRect() : r;
        const cs = td ? getComputedStyle(td) : null;
        let clippedBy = null;
        for (let a = t.parentElement; a && a !== document.body; a = a.parentElement) {
          const st = getComputedStyle(a);
          if (st.overflowX !== 'visible' || st.overflow !== 'visible') {
            const ar = a.getBoundingClientRect();
            if (r.right > ar.right + 1 || r.left < ar.left - 1) { clippedBy = (a.className || a.tagName).toString().split(' ')[0]; break; }
          }
        }
        if (r.right > innerWidth || r.left < 0) clippedBy = clippedBy || 'viewport';
        return { text: t.textContent.trim(), own: t.scrollWidth > t.clientWidth + 1, cell: r.right > c.right + 1 || r.left < c.left - 1,
                 ellipsis: cs ? cs.textOverflow === 'ellipsis' && t.scrollWidth > t.clientWidth : false, clippedBy, w: Math.round(r.width) }; });
      const sc = document.querySelector('.ant-table-content, .ant-table-body');
      return { tags: rows.length, clipped: rows.filter(x => x.own || x.cell || x.ellipsis || x.clippedBy),
               scrollX: sc ? [sc.scrollWidth, sc.clientWidth] : null, sample: rows.slice(0, 3) };
    }""")
    print(f"  VERDICT TAGS: {clip['tags']} rendered, clipped {clip['clipped'][:5]}, table scroll {clip['scrollX']}, sample {clip['sample']}")
    pg.locator(".ant-table").first.screenshot(path=os.path.join(OUT, "table.png"))
    # frontend 1.6.92: headers wrap (never cut), numeric columns right-align. Measured per column, reported
    # (not gated) so a dry run collects every reading.
    layout = pg.evaluate("""() => {
      const ths = [...document.querySelectorAll('.ant-table-thead th')];
      // A virtual table (1.6.91, 100+ rows) draws div rows and div cells, not tr/td.
      const rows = [...document.querySelectorAll('.ant-table-tbody .ant-table-row')].slice(0, 10);
      const cellsOf = r => { const c = r.querySelectorAll(':scope > .ant-table-cell'); return c.length ? [...c] : [...r.children]; };
      return ths.map((th, i) => {
        const title = th.querySelector('.ant-table-column-title') || th;
        const cut = [...title.querySelectorAll('*'), title].some(e => e.scrollWidth > e.clientWidth + 1 || getComputedStyle(e).textOverflow === 'ellipsis' && e.scrollWidth > e.clientWidth);
        const cs = getComputedStyle(title), lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.35;
        const lines = Math.max(1, Math.round(title.getBoundingClientRect().height / lh));
        const aligns = rows.map(r => { const td = cellsOf(r)[i]; if (!td) return null;
          const range = document.createRange(); range.selectNodeContents(td); const tr = range.getBoundingClientRect(), cr = td.getBoundingClientRect();
          const pad = parseFloat(getComputedStyle(td).paddingRight) || 0;
          return { align: getComputedStyle(td).textAlign, flushRight: Math.abs(cr.right - pad - tr.right) <= 3, text: td.innerText.trim() }; }).filter(Boolean);
        const numeric = aligns.length && aligns.every(a => /^-?[\\d.,]+\\s*(%|m|cores|Mi|Gi)?$/.test(a.text));
        return { header: th.innerText.trim(), cut, lines, numeric, rightAligned: aligns.length ? aligns.every(a => a.flushRight || a.align === 'right' || a.align === 'end') : null };
      });
    }""")
    for col in layout:
        print(f"  COLUMN {col['header']!r}: header {'CUT' if col['cut'] else 'whole'} ({col['lines']} line(s)); "
              f"{'numeric' if col['numeric'] else 'text'}{', right-aligned' if col['rightAligned'] else (', NOT right-aligned' if col['numeric'] else '')}")
    with open(os.path.join(OUT, "table-layout.json"), "w") as f:
        json.dump(layout, f, indent=1)
    # The rendered table as data — its headers and the rows in view — for the number-format check after the run.
    with open(os.path.join(OUT, "table.json"), "w") as f:
        json.dump({"headers": [h.strip() for h in pg.locator(".ant-table-thead th").all_inner_texts()],
                   "rows": [[c.strip() for c in r.split("\t")] for r in pg.locator(".ant-table-row").all_inner_texts()[:20]]}, f, indent=1)
    gate(clip["tags"] and not clip["clipped"], f"every verdict tag shows in full ({len(clip['clipped'])} of {clip['tags']} clipped)")
    tags = pg.locator(".ant-table-tbody .ant-tag")
    gate(tags.count() > 0 and any(t in ("Underprovisioned", "Overprovisioned", "Right-sized", "Unknown") for t in tags.all_inner_texts()),
         "G3 the verdict is a tag")
    heads = [h.strip().lower() for h in pg.locator(".ant-table-thead th").all_inner_texts() if h.strip()]
    print("  columns:", heads)
    gate(any("verdict" in h or "status" in h or "provision" in h for h in heads), "G3 the table has a verdict column")
    cells = pg.locator(".ant-table-tbody").first.inner_text()
    shown_verdicts = sorted({m.group(0) for m in re.finditer(r"(over|under)[- ]?provisioned|right[- ]?sized", cells, re.I)})
    gate(shown_verdicts, f"G3 the verdict column shows verdicts ({shown_verdicts})")
    # This draft's RESTActions, from its own draft record — not by the slug in their names (dry-pb-v2-20261003-1
    # named its RESTAction pod-sizing-data). Each is checked in the record (what publish commits) and as the
    # preview CR <name>-<8hex> in krateo-preview (what rendered).
    record = json.loads(kget("-n", "krateo-preview", "get", "configmap", f"draft-page-admin-{SLUG}", "-o", "jsonpath={.data.draft\\.json}"))
    files = record.get("files", record)
    authored = {}
    for path, body in files.items():
        if path.startswith("templates/restaction."):
            name = re.search(r"^\s*name:\s*(\S+)", body.split("metadata:", 1)[-1], re.M).group(1)
            authored[name] = re.findall(r"path:\s*(\S+)", body)
    print(f"  RESTActions in the draft record: {authored}")
    live = kget("-n", "krateo-preview", "get", "restactions", "-o", "name").split()
    ras = [n for n in live if re.sub(r"-[0-9a-f]{8}$", "", n.split("/")[-1]) in authored]
    paths = {ra: kget("-n", "krateo-preview", "get", ra, "-o", "jsonpath={.spec.api[*].path}") for ra in ras}
    gate(authored and any("metrics.k8s.io" in " ".join(p) for p in authored.values()),
         f"G3 the draft record's RESTAction reads metrics.k8s.io ({authored})")
    print(f"  RESTActions: {paths}")
    gate(any("metrics.k8s.io" in p for p in paths.values()), "G3 the draft's RESTAction reads metrics.k8s.io")
    for ra in ras:
        with open(os.path.join(OUT, f"{ra.split('/')[-1]}.yaml"), "w") as f:
            f.write(kget("-n", "krateo-preview", "get", ra, "-o", "yaml"))


rc.run(OUT, take, f"pb-v2-agentiko-{SLUG}.mp4", segments=segments, finish=finish, cut_waits_default=True)
