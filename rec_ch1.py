"""Storefront Story, chapter 1 by hand (Marta): the inventory API becomes a Kind. Derived from rec_cb_v1.py.

CB V1 — the Controller Builder by hand: an OpenAPI document becomes a Kind, previewed and published.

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
Preview armed Publish and Rendered shows "Form — create form" with no petId field; the destination form
names the controller and its repository; the composer answers "Published"; the claim exists; the hub lists it.

Usage: python3 rec_cb_v1.py OUT_DIR --name cb-v1-20261002-1 [--stop-before-publish]
       (env NO_VIDEO=1 to rehearse, HEADED=1 to watch, THEME=dark|light, VIEWPORT=1920x1080)
"""
import os
import re
import time

import rec_common as rc

import sys
_g = None
if "--group" in sys.argv:
    i = sys.argv.index("--group"); _g = sys.argv[i + 1]; del sys.argv[i:i + 2]
# Chapter 1 films in TWO segments, because the merge and the release that follows it are not a shot:
# merging queues a GitHub Actions release that packages the chart, writes it into the Marketplace index
# and waits for Pages — ten minutes and more when Actions is busy. The storyboard's "(cut) merged" covers
# exactly that gap. --from-register films the second segment: the merged hub row through the configured
# kind, with the chart already in the catalogue.
FROM_REGISTER = "--from-register" in sys.argv
if FROM_REGISTER:
    sys.argv.remove("--from-register")
A = rc.args("ch1-take")
A.group = _g
NAME = A.name
GROUP = A.group or f"{NAME.replace('-', '')}.example.io"
SPEC_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "storyboard", "typeform-forms.openapi.yaml")
BASE_URL = "https://api.typeform.com"
# The Marketplace index is built from krateo-blueprints only — see the publish beat below.
OWNER = os.environ.get("OWNER", "krateo-blueprints")
# The build this recorder is written against. 1.6.96 carries PR #455, without which the Inspector beat
# shows a spurious "set in excludedSpecFields not found in schema" warning for Typeform's {form_id}.
FRONTEND = os.environ.get("FRONTEND", "1.8.0")
INSTANCE = os.environ.get("INSTANCE", f"{NAME}-controller")
NAMESPACE = os.environ.get("NAMESPACE", "krateo-system")
BLURB = "The controller chart (Chart.yaml, its RestDefinitions"


rc.preflight(A.name, expect_frontend=FRONTEND, persona="marta") if not FROM_REGISTER else \
    rc.preflight_build(expect_frontend=FRONTEND, persona="marta")


def take(t):
    if FROM_REGISTER:
        return take_from_register(t)
    pg = t.pg
    print(f"name: {NAME}  group: {GROUP}  owner: {OWNER}")

    # 0. The hub, then the composer.
    pg.goto(f"{rc.URL}/controller-builder", wait_until="domcontentloaded")
    t.beat(6000, "Controller Builder hub")
    rc.signed_in(t, "/controller-builder")
    t.mark("open")
    toggle = pg.get_by_role("button", name="Autopilot").first
    if toggle.count() and toggle.get_attribute("aria-pressed") == "true":  # by hand: the rail stays shut
        toggle.click()
        pg.wait_for_timeout(800)
    t.caption("09:10, platform team. Every feedback form is a ticket.")
    t.beat(4500, "opening card")
    t.caption("Acme's feedback lives in Typeform. Marta turns its forms API into a Kubernetes kind.")
    t.beat(3500, "hub in frame")
    t.glide(pg.get_by_text("Build a controller", exact=True).first)
    pg.wait_for_url(re.compile(r"/controller-builder/compose"), timeout=20000)
    t.beat(3000, "composer, nothing held")
    t.gate(pg.get_by_role("button", name="Start a controller").count() == 1
           and not pg.get_by_role("button", name="Close draft").count(), "the composer holds no draft")

    # 1. Start the controller.
    t.caption(f"Start a controller: {NAME}, from the four operations of Typeform's forms API.")
    t.glide(pg.get_by_role("button", name="Start a controller"))
    dlg = pg.get_by_role("dialog").filter(has_text="Start a controller").last
    dlg.wait_for()
    t.beat(900, "start modal")
    t.type_slow(dlg.get_by_label("Controller name"), NAME, delay=60)
    t.type_slow(dlg.get_by_label("API group"), GROUP, delay=45)
    t.glide(dlg.get_by_text("Upload", exact=True))
    dlg.locator("input[type=file]").set_input_files(SPEC_FILE)
    t.beat(1500, "document uploaded")
    spec = dlg.get_by_test_id("derived-spec")
    t.gate(t.wait_for(lambda: spec.inner_text().startswith("OpenAPI 3"), 30),
           f"the document read from the URL ({spec.inner_text()})")
    t.caption("Uploaded: the four operations of Typeform's forms API, written from Typeform's reference.")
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

    # 2. Place the forms group.
    t.caption("Each resource group in the document can become one Kind. Place forms.")
    t.type_slow(pg.get_by_label("Filter by path or operation"), "forms", delay=90)
    t.beat(1200, "palette filtered")
    t.glide(pg.get_by_role("button", name="Place forms as a Kind"))
    card = pg.get_by_role("button", name=re.compile(r"^Form — "))
    t.gate(t.wait_for(lambda: card.count() == 1, 10), "Form is on Resources")
    pg.get_by_label("Filter by path or operation").fill("")
    t.beat(1500, f"Form placed — {card.get_attribute('aria-label')}")
    if card.get_attribute("aria-pressed") != "true":
        t.glide(card)
    insp = pg.get_by_role("region", name="Inspector")

    # 3. The verbs, read from the document.
    label = card.get_attribute("aria-label")
    t.gate(label == "Form — create, get, update, delete", f"the Form card reads create, get, update, delete ({label})")
    verbs = insp.get_by_text("PUT /forms/{form_id}", exact=True).first
    t.gate(verbs.count() == 1, "update is PUT /forms/{form_id}")
    t.glide(verbs, click=False)
    t.caption("One Kind, Form: created with POST /forms, then read, replaced and deleted by its id.")
    t.beat(4000, "the four verbs")
    confirm = insp.locator("[data-binding]").get_by_role("button", name="Confirm")
    for _ in range(confirm.count()):
        t.glide(confirm.first)
        t.beat(1200, "path id confirmed")
    pid = insp.get_by_text("status.id", exact=True).first
    t.gate(pid.count() == 1, "{form_id} is read from status.id")
    t.glide(pid, click=False)
    t.caption("Typeform assigns the id when the form is created, so the controller reads it from status.")
    t.beat(3500, "path id from status")

    # 4. What it is served as, and what spec leaves out.
    served = insp.get_by_text(re.compile(r"^Served as v1alpha1"))
    t.gate(served.count() == 1, f"Served as v1alpha1 ({served.first.inner_text() if served.count() else 'missing'})")
    ex_section = insp.get_by_text("Excluded from spec", exact=False).first
    ex_section.scroll_into_view_if_needed()
    box = insp.locator(".ant-checkbox-wrapper").filter(has=pg.get_by_text("id", exact=True))
    t.gate(box.count() > 0 and "ant-checkbox-wrapper-checked" in (box.last.get_attribute("class") or ""),
           "id is excluded from spec")
    # form_id is NOT a checkbox on 1.6.96 and must not be: the document declares it on the path item, so
    # oasgen never puts it in spec and there is nothing to exclude (frontend #455). Before that fix the
    # composer excluded it anyway and warned about a field it had invented. The note IS the fix on screen.
    note = insp.get_by_text(re.compile(r"form_id is read from status, and spec never asks for it"))
    t.gate(note.count() == 1, "form_id is explained as a note, not offered as a checkbox (#455)")
    t.gate(not insp.get_by_text(re.compile(r"not found in schema")).count(),
           "no spurious 'not found in schema' warning (#455)")
    note.first.scroll_into_view_if_needed()
    t.glide(note.first, click=False)
    t.caption("Typeform assigns the id, so spec never asks for it. Status carries it; nobody types it.")
    t.beat(4000, "excluded fields and the path-parameter note")
    links = insp.locator(".ant-checkbox-wrapper").filter(has=pg.get_by_text("_links", exact=True)).last
    if links.count() and "ant-checkbox-wrapper-checked" not in (links.get_attribute("class") or ""):
        t.caption("The public link is Typeform's to assign, so Marta excludes it from spec too.")
        t.glide(links)
        t.beat(2500, "_links excluded")
        t.gate("ant-checkbox-wrapper-checked" in (links.get_attribute("class") or ""), "_links is excluded from spec")
    auth = insp.get_by_text(re.compile(r"^bearerAuth")).first
    if auth.count():
        auth.scroll_into_view_if_needed()
        t.glide(auth, click=False)
        t.caption("Authentication comes from the document: a bearer token, read from a Secret the portal never sees.")
        t.beat(3500, "auth")

    # 5. Preview, and the Rendered tab.
    t.caption("Preview: oasgen-render generates the CRDs. Nothing is applied to the cluster.")
    t.glide(pg.get_by_role("button", name="Preview", exact=True))
    t.gate(t.wait_for(lambda: not pg.get_by_role("button", name="Previewing…").count()
                      and pg.get_by_text("Form — create form").count() > 0, 120, 1500),
           "the preview rendered the Form create form")
    tab = pg.get_by_role("tab", name="Rendered", exact=True)
    t.glide(tab)
    form = pg.get_by_text("Form — create form").first
    form.scroll_into_view_if_needed()
    # The heading at the top of the view, clear of the caption row (y 68-100), its fields below it: scroll the
    # nearest scrolling ancestor so the heading sits at y ~130 (f62: it was half-clipped under the pane's edge).
    pg.evaluate("""() => {
      const title = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6,span,div')].find(e => e.children.length === 0 && e.textContent.trim() === 'Form — create form');
      if (!title) return;
      let s = title.parentElement;
      while (s && !(s.scrollHeight > s.clientHeight + 4 && /(auto|scroll)/.test(getComputedStyle(s).overflowY))) s = s.parentElement;
      const top = title.getBoundingClientRect().top, want = Math.max(130, s && s !== document.body ? s.getBoundingClientRect().top + 12 : 130);
      (s && s !== document.body ? s : document.scrollingElement).scrollBy({ top: top - want, behavior: 'smooth' });
    }""")
    pg.wait_for_timeout(900)
    labels = pg.evaluate("""() => {
      const title = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6,span,div')].find(e => e.children.length === 0 && e.textContent.trim() === 'Form — create form');
      let n = title; while (n && !(n.tagName === 'SECTION' || (n.className || '').toString().includes('ant-card'))) n = n.parentElement;
      n = n || (title && title.parentElement && title.parentElement.parentElement);
      return n ? [...n.querySelectorAll('label, .ant-form-item-label')].map(l => l.textContent.trim()).filter(Boolean) : null;
    }""")
    print("  Form create form fields:", labels)
    t.gate(labels, "the Form create form has fields")
    # The questions live under the Form card's own "Advanced · N settings", not at the top level: the
    # create form leads with the title a respondent sees and keeps the rest one fold down.
    adv = pg.get_by_text(re.compile(r"^Advanced · \d+ settings")).first
    if adv.count():
        t.caption("The questions are a field of the resource, under the form's advanced settings.")
        t.glide(adv)
        t.beat(2500, "advanced opened")
    # The questions are an array of objects, so the form renders them as a repeatable editor rather than
    # a labelled control — look for them in the rendered pane's text, not among the field labels.
    rendered = pg.evaluate("""() => {
      const t = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6,span,div')].find(e => e.children.length === 0 && e.textContent.trim() === 'Form — create form');
      let n = t; for (let i = 0; i < 10 && n && n.innerText.length < 400; i++) n = n.parentElement;
      return n ? n.innerText : '';
    }""")
    asks_questions = "The questions, in order." in rendered or re.search(r"(^|\n)fields(\n|$)", rendered)
    if not asks_questions:
        print("  RENDERED PANE:", rendered[:900].replace("\n", " | "))
    t.gate(asks_questions, "the create form asks for the questions (fields)")
    t.gate(not any(lab.startswith("display") for lab in labels), "the create form does not ask for the public link")
    t.gate(not any(re.fullmatch(r"(?i)\*?\s*(form_id|id)\s*\*?", lab) for lab in labels),
           "the create form asks for no form_id (nor id)")
    t.caption("Rendered: the Form create form a person fills: a title, the questions, the settings.")
    hb = form.bounding_box()
    t.gate(hb and hb["y"] >= 100 and hb["y"] + hb["height"] <= rc.H - 300,
           f"the create form's heading is fully in view, its fields below it (heading y {hb and round(hb['y'])})")
    t.beat(5000, "the create form")
    pub = pg.get_by_role("button", name="Publish", exact=True)
    t.gate(t.wait_for(lambda: pub.is_enabled(), 20), "Preview armed Publish")

    # 6. Publish — to krateo-blueprints, NOT the configured default.
    # The release workflow's index-package job reads krateo-blueprints/charts with an ORG secret, so a
    # chart published anywhere else is released but never added to the Marketplace's blueprints index —
    # and beat 8 has no tile to Install from. The portal's config defaults a controller to
    # krateo-platformops (AUTOPILOT_KOG_BUILDER_REPO), so Marta retypes the owner here, on camera.
    pg.mouse.wheel(0, -3000)
    wrote = t.publish("controller", NAME, A.stop_before_publish, by_agentiko=False, blurb=BLURB,
                      owner=OWNER)
    if not wrote:
        return
    t.published_alert()
    t.claim_exists(NAME)
    t.hub_row("/controller-builder", NAME, "Controller Builder")

    # 7. The merge, off camera — the storyboard's "(cut) merged".
    # A person reviews and merges the change request; the take waits on the hub and says how long it
    # really took, and the mp4 shortens the wait without hiding it (marks["hub_waits"]).
    t.caption("Merged after review. The release builds the chart and adds it to the Marketplace.")
    merged_at = wait_until_merged(t, NAME)

    register_and_configure(t)

    t.caption("Form becomes a Kubernetes kind once the change is merged and registered.")
    t.beat(4500, "closing card")
    t.mark("end")



def register_and_configure(t):
    """Beats 8 to 9: the merged controller becomes a kind, and gets its credential.

    Shared by the continuous take and by --from-register, because the merge and the release it queues are
    not a shot — see FROM_REGISTER above."""
    pg = t.pg
    # 8. Register, from the Marketplace.
    # The hub names the next step but does not link it (the whole row is text): the gesture is the
    # Marketplace tile's Install, which opens the same form at /marketplace/<chart>/install.
    t.caption("The hub says what is left: Register. The chart is in the Marketplace now.")
    t.beat(3500, "next step: Register")
    pg.goto(f"{rc.URL}/marketplace", wait_until="domcontentloaded")
    t.beat(4000, "marketplace")
    search = pg.get_by_placeholder("Search the catalog by name or description…")

    def search_for(term, delay=55):
        """Type the term, then CHECK the box holds it.

        type_slow() clears and presses the keys one at a time, which is right for the camera and
        unreliable against a box that re-renders as it filters: the palette filter took "Deployment" as
        "loyment" the same day. Here that silence is worse than a wrong filter — the catalogue is
        alphabetical, so a mistyped search still shows page one, and acme-feedback (first alphabetically)
        was found while event-feedback, two hours in the index, never appeared."""
        t.type_slow(search, term, delay=delay)
        got = (search.input_value() or "").strip()
        if got != term:
            print(f"  search box holds {got!r}, not {term!r} — setting it directly", flush=True)
            search.fill(term)
            pg.wait_for_timeout(400)
        # THE CATALOGUE FILTERS ON ENTER, NOT ON KEYSTROKE. Typing alone leaves all 24 cards of page one
        # showing (measured on the demo cluster, 2026-10-06); Enter narrows them to the one. This matters more than it
        # looks: the list is alphabetical, so acme-feedback sits on page one and was "found" by a search
        # that had never filtered, while event-feedback — two hours in the index — was simply on a later
        # page. Every Marketplace beat in the shoot was relying on that accident.
        search.press("Enter")
        pg.wait_for_timeout(1200)

    search_for(NAME)
    tile = pg.locator(".ant-card").filter(has_text=NAME).first
    # The tile is not instant and must not be hurried: merging queues the release, which packages the
    # chart, writes it into krateo-blueprints/charts, and GitHub Pages then rebuilds the index the portal
    # reads. On the 2026-10-05 take the release was still QUEUED 180 s after the merge. Allow 15 minutes,
    # reloading, and say on screen how long it really took — the mp4 shortens it, the caption does not.
    t_idx = time.time()
    found = t.wait_for(lambda: tile.count() == 1, 900, 10000)
    if not found:
        for _ in range(3):
            pg.reload(wait_until="domcontentloaded"); t.beat(6000, "catalogue reload")
            search_for(NAME, delay=30)
            if t.wait_for(lambda: tile.count() == 1, 120, 10000):
                found = True
                break
    t.gate(found, f"the Marketplace lists {NAME} (waited {time.time() - t_idx:.0f}s for the index to publish)")
    if time.time() - t_idx > 20:
        t.marks.setdefault("waits", []).append((t_idx, time.time()))
        t.caption(f"The release published the chart to the catalogue — {int((time.time() - t_idx) // 60)} min "
                  f"{int((time.time() - t_idx) % 60)} s after the merge.")
    t.caption(f"{NAME} is in the catalogue, released by its own repository minutes ago.")
    t.beat(3500, "the tile")
    t.glide(tile.get_by_role("button", name="Install"))

    form = pg.get_by_role("heading", name=re.compile(rf"^Register {re.escape(NAME)}$"))
    t.gate(t.wait_for(lambda: form.count() == 1, 60), f"the Register form opened (Register {NAME})")
    t.beat(2500, "register form")
    # The Register form is SECTIONED — Top-level values · apiRef · chart · controller · deploy — and the
    # inactive panes are NOT mounted, so `form, main` only ever carries the pane in front. Reading the
    # whole body for the chart URL therefore gated on text the page genuinely does not have yet (it did,
    # on acme-feedback, 2026-10-06). The OCI URL is under `chart`, which is also the one worth showing:
    # it is what the release pushed minutes earlier. So open that section, film it, and gate there.
    chart_nav = (pg.get_by_role("tab", name=re.compile(r"^chart$"))
                 .or_(pg.get_by_role("menuitem", name=re.compile(r"^chart$")))
                 .or_(pg.get_by_role("button", name=re.compile(r"^chart$")))).first
    t.gate(t.wait_for(lambda: chart_nav.count() >= 1, 30), "the Register form has a chart section")
    t.glide(chart_nav)
    t.beat(1800, "chart section")
    want = f"oci://ghcr.io/{OWNER}/charts/{NAME}"
    # The url is an INPUT VALUE, not text: inner_text() cannot see it, which is why reading the pane's
    # text gated false even with the right section open. Read the values the way the form holds them.
    def chart_fields():
        return pg.locator("form input, main input").evaluate_all(
            "els => els.map(e => (e.value || '').trim())")
    t.gate(t.wait_for(lambda: any(v == want for v in chart_fields()), 30, 1000),
           f"the chart section carries the chart the release pushed ({want})")
    shown = [v for v in chart_fields() if re.fullmatch(r"\d+\.\d+\.\d+(-\S+)?", v or "")]
    print(f"  · the form registers version {shown[0] if shown else '?'}", flush=True)
    t.caption("Register: the chart Krateo just released, and the namespace it is served in.")
    t.beat(4000, "the register form, readable")
    t.glide(pg.get_by_role("button", name="Register controller"))
    # Register is a WRITE, so it opens the blast-radius confirm like every other one. Without answering it
    # nothing reaches the cluster and the CompositionDefinition gate below times out — which is exactly
    # what happened on acme-feedback, 2026-10-06, where the cleanup path then cancelled the open dialog.
    confirm(t, "Confirm")

    t.gate(t.wait_for(lambda: f"compositiondefinition.core.krateo.io/{NAME}" in
                      rc.kget("-n", "krateo-system", "get", "compositiondefinitions", "-o", "name").split(),
                      120, 3000),
           f"the CompositionDefinition {NAME} is on the cluster (kubectl get, read-only)")
    t.caption("Registered: core-provider has the chart. Form is not a kind yet.")
    t.beat(4000, "registered")
    t.mark("registered")

    # 8b. Install — Register made the chart a definition; THIS makes Form a kind.
    # The hub says Install and the card is under Blueprints: a CompositionDefinition is installable, and
    # installing it applies the controller's RestDefinitions, which is what generates the kind.
    t.caption("Registered is not yet a kind. Installing the definition applies the controller.")
    pg.goto(f"{rc.URL}/blueprints", wait_until="domcontentloaded")
    t.beat(4000, "blueprints")
    card = pg.locator(".ant-card").filter(has_text=NAME).first
    t.gate(t.wait_for(lambda: card.count() == 1, 90, 3000), f"the registered controller has a card ({NAME})")
    t.glide(card.get_by_role("button", name="Create"))
    t.gate(t.wait_for(lambda: pg.get_by_role("heading", name="Create composition").count() == 1, 60),
           "the Create composition form opened")
    t.beat(2000, "create composition")
    item = lambda rx: pg.locator(".ant-form-item").filter(
        has=pg.locator(".ant-form-item-label", has_text=re.compile(rx))).first
    t.type_slow(item(r"^Name").locator("input").first, INSTANCE, delay=55)
    pick(pg, item(r"^Composition namespace"), NAMESPACE)
    t.caption(f"One instance of the controller, {INSTANCE}, in {NAMESPACE}.")
    t.beat(2500, "named")
    t.glide(pg.get_by_role("button", name=re.compile("Review")))
    t.beat(2500, "review")
    t.glide(pg.get_by_role("button", name="Create composition"))
    confirm(t, "Confirm create")
    t.caption("Krateo applies the controller's RestDefinitions. oasgen generates the kind from them.")

    # The kind appears when the RestDefinition goes Ready — a real wait (2 min 11 s on the rehearsal),
    # stated on screen and shortened in the mp4, never hidden.
    t_rd = time.time()
    rd = f"{NAME}-pet" if "cb-v1" in NAME else None
    t.gate(t.wait_for(lambda: "True" in rc.kget("-n", NAMESPACE, "get", "restdefinitions.ogen.krateo.io",
                                                "-o", "jsonpath={.items[?(@.metadata.name==\"" + (rd or f"{NAME}-form") + "\")].status.conditions[?(@.type==\"Ready\")].status}"),
                      420, 10000),
           "the RestDefinition is Ready — the kind is generated")
    t.marks.setdefault("waits", []).append((t_rd, time.time()))
    t.caption(f"Form is a kind on the cluster — oasgen took {int((time.time() - t_rd) // 60)} min "
              f"{int((time.time() - t_rd) % 60)} s to generate it.")
    t.beat(4000, "the generated kind")

    # 9. Configure credentials — the Configuration the kind reads its token from.
    t.caption("The kind exists but cannot call Typeform yet: it needs the credential.")
    pg.goto(f"{rc.URL}/controller-builder/configure/{NAMESPACE}/{rd or f'{NAME}-form'}",
            wait_until="domcontentloaded")
    t.gate(t.wait_for(lambda: pg.get_by_role("heading", name="Configure credentials").count() == 1, 60),
           "the Configure credentials form opened")
    t.beat(3000, "configure credentials")
    t.caption("The Configuration names the Secret; the token is sent once and never shown again.")
    t.beat(4000, "the credential form, readable")

    # --- beats 10 and 11 are NOT written ---------------------------------------------------------
    # Creating the first Form, and opening its public link. The portal has NO page that creates an
    # instance of a generated kind: 28 pages, none of them a create form for one, and none of the 16
    # form widgets posts to one. The composer's "Form — create form" is a PREVIEW rendered by
    # controller-render-service, not a live page. This is a product gap, not a missing selector, and
    # the storyboard's ending depends on it — it is the owner's call, not something to invent here.
    # Configure credentials (the controller-configure form, whose submit creates the Secret), create the
    # first Form "Audience feedback", and open its public link. Their surfaces cannot be read until a
    # controller is registered, which has never happened on 057 — writing them against a guess is how a
    # take dies at beat 10. They are written after this take reaches "Registered" once.


def take_from_register(t):
    """Segment 2: open on the merged row, with the chart already in the catalogue."""
    pg = t.pg
    pg.goto(f"{rc.URL}/controller-builder", wait_until="domcontentloaded")
    t.beat(6000, "Controller Builder hub")
    rc.signed_in(t, "/controller-builder", persona="marta")
    t.mark("open")
    row = pg.locator(".ant-table tbody tr").filter(has_text=NAME)
    t.gate(t.wait_for(lambda: row.count() >= 1, 60), f"the hub lists {NAME}")
    t.gate("Merged" in row.first.inner_text(), f"{NAME}'s change request is merged")
    t.caption("Merged after review. The release built the chart and put it in the Marketplace.")
    t.beat(4000, "the merged row")
    register_and_configure(t)
    t.caption("Form is a kind on the cluster, configured and ready to use.")
    t.beat(4500, "closing card")
    t.mark("end")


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


def wait_until_merged(t, name, max_s=1800):
    """Hold on the hub until the row says Merged, captioning the real wait. The merge is a person's
    decision and happens off camera; the take neither performs it nor pretends it was instant."""
    pg, t_from = t.pg, time.time()
    row = pg.locator(".ant-table tbody tr").filter(has_text=name)
    while time.time() - t_from < max_s:
        try:
            if "Merged" in row.first.inner_text():
                break
        except Exception:
            pass
        t.beat(15000, "waiting for the merge — reload")
        pg.reload(wait_until="domcontentloaded")
        t.beat(4000, "reloaded")
    else:
        raise SystemExit(f"GATE FAILED: {name}'s change request was not merged within {max_s}s")
    secs = time.time() - t_from
    if secs > 20:
        t.marks.setdefault("hub_waits", []).append((t_from + 6, time.time()))
    t.gate("Register" in row.first.inner_text(), "the hub's next step for a merged controller is Register")
    print(f"  merged after {secs:.0f}s")
    return secs


rc.run(A.out, take, f"ch1-by-hand-{NAME}.mp4", persona="marta")
