s = open('build.py').read()
s = s.replace('A = dict(kind="acme-catalog"', 'A = dict(kind="acme-feedback"').replace('B = dict(kind="pet-inventory"', 'B = dict(kind="shop-feedback"')
i = s.index("    # ---------------- 1 Controller Builder ----------------")
j = s.index("    # ---------------- 3 Portal Builder ----------------")
s = s[:i] + "    out.extend(ch1_2(A, B))\n" + s[j:]
s = s.replace("def chapters():", "from chapters12 import ch1_2\n\n\ndef chapters():", 1)
s = s.replace('("Blueprints → Storefront → Install", "Luca orders a storefront for the spring sale. No ticket.", None),',
              '("Marketplace → Storefront → Install", "Luca finds Storefront in the Marketplace and orders one for the spring sale. No ticket.", None),')
s = s.replace('''            ("Storefronts page: spring-sale Ready", "One page, every storefront healthy.", "Row health = Ready"),
           ]),''', '''            ("Storefronts page: spring-sale Ready", "One page, every storefront healthy.", "Row health = Ready"),
            ("GCP console: the VM spring-sale-sync → change its machine type (or delete it)", "Someone changes the warehouse VM by hand in the Google Cloud console.", "Machine type changed in GCP"),
            ("Back in the portal: the VM drifts, Config Connector restores it", "Config Connector notices and puts it back the way the storefront declares it.", "VM machine type back to the declared one"),
           ]),''', 1)
s = s.replace("inventory API into a kind,", "feedback API into a kind,")
open('build.py', 'w').write(s)

d = open('story_data.py').read()
R = [
 ('beat="Every storefront needs a catalog entry in the inventory API. Today that is a ticket to Marta, who creates the entry with curl and pastes its id back into the ticket. This morning she decides the catalog should be something Kubernetes knows about, so nobody files that ticket again."',
  'beat="Every storefront gets a customer feedback form, and every event ends with an audience survey. Today each one is a ticket to Marta, who builds it by hand in Typeform and pastes the link back. This morning she decides a form should be something Kubernetes knows about, so nobody files that ticket again. The first form she creates is the one this video ends with."'),
 ('open="09:10, platform team. Every storefront needs a catalog entry, and every entry is a ticket."', 'open="09:10, platform team. Every feedback form is a ticket."'),
 ('close="Pet is a Kubernetes kind now. Next: a storefront that declares its own entry."', 'close="Form is a Kubernetes kind now. Next: a storefront that declares its own. Tell us what you think: the Audience feedback form."'),
 ('beat="Marta has built storefronts by hand more times than she can count. Each one is a Deployment, a Service and a catalog entry, plus one piece of knowledge that lives only in her head: the shop must not start before its entry exists. She writes all of it down once, as a blueprint with a form any team can fill."',
  'beat="Marta has built storefronts by hand more times than she can count. Each one is a Deployment, a Service, a feedback form and a small VM on Google Cloud for the warehouse sync, plus one piece of knowledge that lives only in her head: the shop must not open before its form and its VM exist. She writes all of it down once, as a blueprint with a form any team can fill, and its CI puts it in the Marketplace."'),
 ('close="Storefront is installable. Next: one place to see every storefront."', 'close="Storefront is in the Marketplace. Next: one place to see every storefront."'),
 ('open="10:30. A storefront is always the same three things. Marta writes them down once."', 'open="10:30. A storefront is always the same four things. Marta writes them down once."'),
 ('learns="A blueprint is a chart that knows what waits for what, and ships the form teams order it with."', 'learns="A blueprint is a chart that knows what waits for what, ships the form teams order it with, and reaches the Marketplace through its own CI."'),
 ("He fills the storefront form, copying", "He finds Storefront in the Marketplace and fills its form, copying"),
 ("and he fixes it in the same form he filled.\",", "and he fixes it in the same form he filled. Later a colleague resizes the warehouse VM by hand in the cloud console, and the platform quietly puts it back the way the storefront declares it.\","),
 ('learns="Self-service includes the failure: the error is on the page, in plain words, and the fix is one field."', 'learns="Self-service includes the failure: the error is on the page, in plain words, and the fix is one field. What a storefront declares, the platform keeps, even outside Kubernetes."'),
 ('("Run review now", "portal + nightly-review", "In progress",', '("Run review now", "portal + nightly-review (PR #41)", "In progress",'),
 ('("The review sees incidents and compositions", "nightly-review", "In progress",', '("The review sees incidents and compositions", "nightly-review (PR #41)", "In progress",'),
 ('("Agentiko knows incidents and reviews", "autopilot prompt", "In progress",', '("Agentiko knows incidents and reviews", "autopilot prompt (PR #149)", "In review",'),
 ('STATE_CLASS = {"In progress": "prog",', 'STATE_CLASS = {"In review": "prog", "In progress": "prog",'),
 ("By hand builds acme-catalog, storefront, storefronts; with Agentiko builds pet-inventory, shopfront, shopfronts.", "By hand builds acme-feedback, storefront, storefronts; with Agentiko builds shop-feedback, shopfront, shopfronts."),
]
for a, b in R:
    assert a in d, a[:60]
    d = d.replace(a, b)
NB = '''BEFORE = [
    ("Config Connector on the cluster", "installer session + you", "Needs your go-ahead", "Not installed on the demo cluster, and the cluster has no Workload Identity. Install the Config Connector operator through the installer, namespaced, with a GCP service account key in a Secret (Compute Instance Admin, Service Account User). You create the service account and key.", "2, 4"),
    ("Typeform token", "you", "To do", "A personal access token with forms:read and forms:write, in the Secret krateo-system/typeform-token. Tell me if the account is in Typeform's EU data center.", "1, 2"),
    ("CHARTS_PUBLISH_TOKEN org secret", "you, in krateo-blueprints", "To do", "A classic PAT with the repo scope, visible to all repositories, so a blueprint's CI can publish its chart to Acme's Helm repository.", "2"),
    ("Blueprint CI publishes to the Marketplace", "builder-scaffold + portal", "In progress", "After the OCI release, the seeded repository's CI publishes the chart to the org Helm repository, and the Marketplace reads that index on top of its curated catalog.", "2, 4"),
'''
d = d.replace("BEFORE = [\n", NB, 1)
open('story_data.py', 'w').write(d)
print("patched")
