s = open('rec_ch1.py').read()
# drop the probe
a = s.index('    import os as _os\n'); b = s.index('        raise SystemExit("probe done")\n') + len('        raise SystemExit("probe done")\n')
s = s[:a] + s[b:]
i = s.index('    # 2. Place the pet group.'); j = s.index('    # 5. Preview, and the Rendered tab.')
new = '''    # 2. Place the forms group.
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
    checked = {}
    for field in ("id", "form_id"):
        box = insp.locator(".ant-checkbox-wrapper").filter(has=pg.get_by_text(field, exact=True))
        checked[field] = box.count() > 0 and "ant-checkbox-wrapper-checked" in (box.last.get_attribute("class") or "")
    t.gate(all(checked.values()), f"id and form_id are excluded from spec ({checked})")
    t.glide(insp.locator(".ant-checkbox-wrapper").filter(has=pg.get_by_text("form_id", exact=True)).last, click=False)
    t.caption("Excluded from spec: id and form_id. Status carries them; nobody types them.")
    t.beat(3500, "excluded fields")
    auth = insp.get_by_text(re.compile(r"^bearerAuth")).first
    if auth.count():
        auth.scroll_into_view_if_needed()
        t.glide(auth, click=False)
        t.caption("Authentication comes from the document: a bearer token, read from a Secret the portal never sees.")
        t.beat(3500, "auth")

'''
s = s[:i] + new + s[j:]
s = s.replace('"Pet — create form"', '"Form — create form"').replace("'Pet — create form'", "'Form — create form'")
s = s.replace('"the preview rendered the Pet create form"', '"the preview rendered the Form create form"')
s = s.replace('"the Pet create form has fields"', '"the Form create form has fields"')
s = s.replace('print("  Pet create form fields:", labels)', 'print("  Form create form fields:", labels)')
s = s.replace(r're.fullmatch(r"(?i)\*?\s*(petId|id)\s*\*?", lab)', r're.fullmatch(r"(?i)\*?\s*(form_id|id)\s*\*?", lab)')
s = s.replace('"the create form asks for no petId (nor id)"', '"the create form asks for no form_id (nor id)"')
s = s.replace('t.caption("Rendered: the Pet create form a person fills in. It has no petId.")', 't.caption("Rendered: the Form create form a person fills: a title, the questions, the settings.")')
open('rec_ch1.py', 'w').write(s)
print("ok", s.count("Pet"), s.count("pet"))
