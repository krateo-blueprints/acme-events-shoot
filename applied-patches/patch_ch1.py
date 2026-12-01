s = open('rec_ch1.py').read()
s = s.replace('SPEC_URL = "https://petstore3.swagger.io/api/v3/openapi.json"\nBASE_URL = "https://petstore3.swagger.io/api/v3"',
              'SPEC_FILE = "<scratchpad>/storyboard/typeform-forms.openapi.yaml"\nBASE_URL = "https://api.typeform.com"')
old = '''    t.glide(dlg.get_by_text("URL", exact=True))
    t.type_slow(dlg.get_by_label("Document URL"), SPEC_URL, delay=25)
    t.glide(dlg.get_by_role("button", name="Read"))'''
new = '''    t.glide(dlg.get_by_text("Upload", exact=True))
    dlg.locator("input[type=file]").set_input_files(SPEC_FILE)
    t.beat(1500, "document uploaded")'''
assert old in s
s = s.replace(old, new)
s = s.replace("Read from the URL: the inventory API's document, its paths and operations counted.",
              "Uploaded: the four operations of Typeform's forms API, written from Typeform's reference.")
s = s.replace("Acme keeps its catalog in the Petstore API. Marta turns it into a Kubernetes kind.",
              "Acme's feedback lives in Typeform. Marta turns its forms API into a Kubernetes kind.")
s = s.replace("09:10, platform team. Every storefront needs a catalog entry, and every entry is a ticket.",
              "09:10, platform team. Every feedback form is a ticket.")
s = s.replace("from the inventory API's OpenAPI document.", "from the four operations of Typeform's forms API.")
open('rec_ch1.py', 'w').write(s)
print("patched")
