"""CB V1 — the Controller Builder by hand: an OpenAPI document becomes a Kind, previewed and published.

Films one take on the demo cluster through the portal UI (pw-profile-pb, portal.krateo.dev, dark theme), on
frontend 1.6.89's ComposerHost (route /controller-builder/compose, panes frame: Add · Resources · Inspector):
open the hub; Build a controller; Start a controller — name, API group (<name-nodash>.example.io, so no
earlier take's CRDs collide), OpenAPI spec by URL (petstore3, Read), base URL; Place the pet group; in the
Inspector settle update as PUT /pet and leave findby out (and confirm {petId}'s binding if the round-2 lint
asks); show "Served as …/v1alpha1" and the excluded spec fields id and petId; Preview, then the Rendered tab —
the Pet create form, with no petId; Publish → destination → blast-radius confirm; the hub's change-request row.

GATES, asserted as the take runs: the composer holds nothing; the document read (OpenAPI 3.x, its operations
counted) and the group is served as <group>/v1alpha1; Pet is placed; after the inspector, the Pet card reads
create, get, update, delete — nothing to choose, no findby; Served as v1alpha1; id and petId excluded;
Preview armed Publish and Rendered shows "Pet — create form" with no petId field; the destination form
names the controller and its repository; the composer answers "Published"; the claim exists; the hub lists it.

Usage: python3 rec_cb_v1.py OUT_DIR --name cb-v1-20261002-1 [--stop-before-publish]
       (env NO_VIDEO=1 to rehearse, HEADED=1 to watch, THEME=dark|light, VIEWPORT=1920x1080)
"""
import re

import rec_common as rc

A = rc.args("cb-v1-take")
NAME = A.name
GROUP = f"{NAME.replace('-', '')}.example.io"
SPEC_URL = "https://petstore3.swagger.io/api/v3/openapi.json"
BASE_URL = "https://petstore3.swagger.io/api/v3"
BLURB = "The controller chart (Chart.yaml, its RestDefinitions"


def take(t):
    pg = t.pg
    print(f"name: {NAME}  group: {GROUP}")
    rc.require_fresh(NAME)

    # 0. The hub, then the composer.
    pg.goto(f"{rc.URL}/controller-builder", wait_until="domcontentloaded")
    t.beat(6000, "Controller Builder hub")
    rc.signed_in(t, "/controller-builder")
    t.mark("open")
    toggle = pg.get_by_role("button", name="Autopilot").first
    if toggle.count() and toggle.get_attribute("aria-pressed") == "true":  # by hand: the rail stays shut
        toggle.click()
        pg.wait_for_timeout(800)
    t.caption("The Controller Builder turns an OpenAPI document into Kubernetes Kinds.")
    t.beat(2500, "hub in frame")
    t.glide(pg.get_by_text("Build a controller", exact=True).first)
    pg.wait_for_url(re.compile(r"/controller-builder/compose"), timeout=20000)
    t.beat(3000, "composer, nothing held")
    t.gate(pg.get_by_role("button", name="Start a controller").count() == 1
           and not pg.get_by_role("button", name="Close draft").count(), "the composer holds no draft")

    # 1. Start the controller.
    t.caption("Start a controller: its name, its API group, the OpenAPI document and the URL it calls.")
    t.glide(pg.get_by_role("button", name="Start a controller"))
    dlg = pg.get_by_role("dialog").filter(has_text="Start a controller").last
    dlg.wait_for()
    t.beat(900, "start modal")
    t.type_slow(dlg.get_by_label("Controller name"), NAME, delay=60)
    t.type_slow(dlg.get_by_label("API group"), GROUP, delay=45)
    t.glide(dlg.get_by_text("URL", exact=True))
    t.type_slow(dlg.get_by_label("Document URL"), SPEC_URL, delay=25)
    t.glide(dlg.get_by_role("button", name="Read"))
    spec = dlg.get_by_test_id("derived-spec")
    t.gate(t.wait_for(lambda: spec.inner_text().startswith("OpenAPI 3"), 30),
           f"the document read from the URL ({spec.inner_text()})")
    t.caption("Read from the URL: the Petstore document, its paths and operations counted.")
    t.type_slow(dlg.get_by_label("Base URL the controller calls"), BASE_URL, delay=25)
    paths = dlg.get_by_text("Paths this controller serves")
    if paths.count():  # over what a draft holds beside its chart: serve the /pet paths only
        boxes = dlg.locator(".ant-checkbox-wrapper").filter(has_text=re.compile(r"^/pet"))
        for i in range(boxes.count()):
            t.glide(boxes.nth(i))
    served = dlg.get_by_test_id("derived-group").inner_text()
    t.gate(served.startswith(f"{GROUP}/v1alpha1"), f"the Kinds are served as {GROUP}/v1alpha1 ({served})")
    t.gate(dlg.get_by_test_id("derived-registration").inner_text() == f"CompositionDefinition {NAME}",
           "it registers as CompositionDefinition <name>")
    t.caption(f"Derived before Start: served as {GROUP}/v1alpha1, registered as {NAME}.")
    t.beat(3500, "derived facts, readable")
    t.glide(dlg.get_by_role("button", name="Start", exact=True))
    t.gate(t.wait_for(lambda: pg.get_by_role("button", name="Close draft").count() == 1, 20), "the controller draft is held")
    t.beat(2500, "draft started")

    # 2. Place the pet group.
    t.caption("Each resource group in the document can become one Kind. Place the pet group.")
    t.type_slow(pg.get_by_label("Filter by path or operation"), "pet", delay=90)
    t.beat(1200, "palette filtered")
    t.glide(pg.get_by_role("button", name="Place pet as a Kind"))
    card = pg.get_by_role("button", name=re.compile(r"^Pet — "))
    t.gate(t.wait_for(lambda: card.count() == 1, 10), "Pet is on Resources")
    pg.get_by_label("Filter by path or operation").fill("")
    t.beat(1500, f"Pet placed — {card.get_attribute('aria-label')}")
    if card.get_attribute("aria-pressed") != "true":
        t.glide(card)
    insp = pg.get_by_role("region", name="Inspector")

    # 3. Settle the verbs a person must choose.
    t.caption("Two verbs need a person: update could be PUT /pet, and findby has two candidates.")
    t.beat(2500, "the conflicts, in the inspector")
    upd = insp.get_by_role("radiogroup", name="Which operation is update")
    if upd.count():
        t.glide(upd.get_by_text("PUT /pet", exact=True))
        t.caption("Update: confirm PUT /pet — its body carries the id.")
        t.beat(2000, "update confirmed")
    else:
        sel = insp.get_by_label("Operation for update")
        t.gate(sel.count() == 1, "the update row is in the inspector")
        t.glide(sel.locator("xpath=ancestor::*[contains(@class,'ant-select')][1]"))
        t.glide(pg.locator(".ant-select-item-option[title='PUT /pet']").last)
    fb = insp.get_by_role("radiogroup", name="Which operation is findby")
    if fb.count():
        t.glide(fb.get_by_text("Leave findby out", exact=True))
    else:
        sel = insp.get_by_label("Operation for findby")
        t.glide(sel.locator("xpath=ancestor::*[contains(@class,'ant-select')][1]"))
        t.glide(pg.locator(".ant-select-item-option[title='Leave findby out']").last)
    t.caption("Findby: left out. The Kind is created, read, updated and deleted by id.")
    t.beat(2000, "findby left out")
    # Round 2: an ambiguous path id waits for a confirm, and the lint holds Publish until then.
    confirm = insp.locator("[data-binding]").get_by_role("button", name="Confirm")
    for i in range(confirm.count()):
        t.caption("{petId} is read from status — the id the create returns. Confirmed.")
        t.glide(confirm.first)
        t.beat(1500, "path id confirmed")
    label = card.get_attribute("aria-label")
    t.gate(label == "Pet — create, get, update, delete", f"the Pet card reads create, get, update, delete ({label})")

    # 4. What it is served as, and what spec leaves out.
    head = insp.get_by_text(f"{GROUP}/v1alpha1", exact=False).first
    t.gate(head.count() == 1, f"the inspector names {GROUP}/v1alpha1")
    t.glide(head, click=False)
    served = insp.get_by_text(re.compile(r"^Served as v1alpha1"))
    t.gate(served.count() == 1, f"Served as v1alpha1 ({served.first.inner_text() if served.count() else 'missing'})")
    t.caption(f"Served as {GROUP}/v1alpha1, whatever version the vendor's document carries.")
    t.beat(3500, "served as")
    excl = insp.locator(".ant-checkbox-wrapper").filter(has=pg.locator("span", has_text=re.compile(r"^(id|petId)$")))
    ex_section = insp.get_by_text("Excluded from spec", exact=False).first
    ex_section.scroll_into_view_if_needed()
    checked = {}
    for field in ("id", "petId"):
        box = insp.locator(".ant-checkbox-wrapper").filter(has=pg.get_by_text(field, exact=True))
        checked[field] = box.count() > 0 and "ant-checkbox-wrapper-checked" in (box.last.get_attribute("class") or "")
    t.gate(all(checked.values()), f"id and petId are excluded from spec ({checked})")
    t.glide(insp.locator(".ant-checkbox-wrapper").filter(has=pg.get_by_text("petId", exact=True)).last, click=False)
    t.caption("Excluded from spec: id and petId. Status carries them; nobody is asked for them.")
    t.beat(4000, "excluded fields")

    # 5. Preview, and the Rendered tab.
    t.caption("Preview: oasgen-render generates the CRDs. Nothing is applied to the cluster.")
    t.glide(pg.get_by_role("button", name="Preview", exact=True))
    t.gate(t.wait_for(lambda: not pg.get_by_role("button", name="Previewing…").count()
                      and pg.get_by_text("Pet — create form").count() > 0, 120, 1500),
           "the preview rendered the Pet create form")
    tab = pg.get_by_role("tab", name="Rendered", exact=True)
    t.glide(tab)
    form = pg.get_by_text("Pet — create form").first
    form.scroll_into_view_if_needed()
    # The heading at the top of the view, clear of the caption row (y 68-100), its fields below it: scroll the
    # nearest scrolling ancestor so the heading sits at y ~130 (f62: it was half-clipped under the pane's edge).
    pg.evaluate("""() => {
      const title = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6,span,div')].find(e => e.children.length === 0 && e.textContent.trim() === 'Pet — create form');
      if (!title) return;
      let s = title.parentElement;
      while (s && !(s.scrollHeight > s.clientHeight + 4 && /(auto|scroll)/.test(getComputedStyle(s).overflowY))) s = s.parentElement;
      const top = title.getBoundingClientRect().top, want = Math.max(130, s && s !== document.body ? s.getBoundingClientRect().top + 12 : 130);
      (s && s !== document.body ? s : document.scrollingElement).scrollBy({ top: top - want, behavior: 'smooth' });
    }""")
    pg.wait_for_timeout(900)
    labels = pg.evaluate("""() => {
      const title = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6,span,div')].find(e => e.children.length === 0 && e.textContent.trim() === 'Pet — create form');
      let n = title; while (n && !(n.tagName === 'SECTION' || (n.className || '').toString().includes('ant-card'))) n = n.parentElement;
      n = n || (title && title.parentElement && title.parentElement.parentElement);
      return n ? [...n.querySelectorAll('label, .ant-form-item-label')].map(l => l.textContent.trim()).filter(Boolean) : null;
    }""")
    print("  Pet create form fields:", labels)
    t.gate(labels, "the Pet create form has fields")
    t.gate(not any(re.fullmatch(r"(?i)\*?\s*(petId|id)\s*\*?", lab) for lab in labels),
           "the create form asks for no petId (nor id)")
    t.caption("Rendered: the Pet create form a person fills in. It has no petId.")
    hb = form.bounding_box()
    t.gate(hb and hb["y"] >= 100 and hb["y"] + hb["height"] <= rc.H - 300,
           f"the create form's heading is fully in view, its fields below it (heading y {hb and round(hb['y'])})")
    t.beat(5000, "the create form")
    pub = pg.get_by_role("button", name="Publish", exact=True)
    t.gate(t.wait_for(lambda: pub.is_enabled(), 20), "Preview armed Publish")

    # 6. Publish.
    pg.mouse.wheel(0, -3000)
    wrote = t.publish("controller", NAME, A.stop_before_publish, by_agentiko=False, blurb=BLURB)
    if not wrote:
        return
    t.published_alert()
    t.claim_exists(NAME)
    t.hub_row("/controller-builder", NAME, "Controller Builder")
    t.mark("end")


rc.run(A.out, take, f"cb-v1-{NAME}.mp4")
