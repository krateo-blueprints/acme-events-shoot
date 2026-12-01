"""Applies the 12 review decisions to both storyboards."""
FILES = ["build.py", "chapters12.py", "story_data.py", "it_content.py", "build_it.py"]
R = [
 # 3. Track B compositions are meetups
 ("autumn-summit", "cloud-meetup-turin"), ("Autumn Summit", "Cloud Meetup Turin"),
 ('tag="The same event site blueprint, from one sentence."', 'tag="The same blueprint, as a meetup site, from one sentence."'),
 # 4. Luca creates from Blueprints; Install stays Marta's registration
 ('("Marketplace → EventSite → Install", "Luca finds EventSite in the Marketplace and orders one for Spring Summit. No ticket.", None)',
  '("Blueprints → EventSite → Create", "Luca finds EventSite under Blueprints and orders one for Spring Summit. No ticket.", None)'),
 ('("Marketplace → EventSite → Install", "Luca trova EventSite nel Marketplace e ne ordina uno per lo Spring Summit. Niente ticket.", None)',
  '("Blueprints → EventSite → Create", "Luca trova EventSite tra le Blueprints e ne ordina uno per lo Spring Summit. Niente ticket.", None)'),
 ("He finds EventSite in the Marketplace and fills its", "He finds EventSite under Blueprints and fills its"),
 ("trova EventSite nel Marketplace e compila il form", "trova EventSite tra le Blueprints e compila il form"),
 ('("luca", "EventSite, Install. Niente ticket!")', '("luca", "EventSite, Create. Niente ticket!")'),
 # 5. six top-level parameters
 ('"What a team sets: image, replicas, CPU and memory requests and limits, health check path, survey title, VM machine type."',
  '"What a team sets: image, replicas, resources (CPU and memory requests and limits), health check path, survey title, VM machine type."'),
 ("values.schema.json has 8 properties", "values.schema.json has 6 top-level properties"),
 ("4 nodes, 2 edges, 8 parameters", "4 nodes, 2 edges, 6 parameters"), ('"4 nodes, 2 edges, 8 properties"', '"4 nodes, 2 edges, 6 top-level properties"'),
 ('"Cosa imposta un team: immagine, repliche, request e limit di CPU e memoria,', '"Cosa imposta un team: immagine, repliche, resources (request e limit di CPU e memoria),'),
 ("values.schema.json ha 8 proprietà", "values.schema.json ha 6 proprietà di primo livello"),
 ("4 nodi, 2 archi, 8 parametri", "4 nodi, 2 archi, 6 parametri"), ('"4 nodi, 2 archi, 8 proprietà"', '"4 nodi, 2 archi, 6 proprietà di primo livello"'),
 # 6. drift: delete the VM, deterministic, real wait captioned
 ('("GCP console: the VM spring-summit-checkin → change its machine type (or delete it)", "Someone changes the check-in VM by hand in the Google Cloud console.", "Machine type changed in GCP")',
  '("GCP console: delete the VM spring-summit-checkin", "Someone deletes the check-in VM by hand in the Google Cloud console.", "VM gone in GCP")'),
 ('"Config Connector notices and puts it back the way the event site declares it.", "VM machine type back to the declared one")',
  '"Config Connector notices the VM is missing and creates it again, as the event site declares it.", "VM exists again, as declared")'),
 ('("Console GCP: la VM spring-summit-checkin → si cambia il tipo di macchina (o la si cancella)", "Qualcuno modifica a mano la VM del check-in nella console di Google Cloud.", "Tipo di macchina cambiato in GCP")',
  '("Console GCP: si cancella la VM spring-summit-checkin", "Qualcuno cancella a mano la VM del check-in nella console di Google Cloud.", "VM sparita in GCP")'),
 ('"Config Connector se ne accorge e la rimette come il sito dell\'evento la dichiara.", "Tipo di macchina di nuovo quello dichiarato")',
  '"Config Connector si accorge che la VM manca e la ricrea, come il sito dell\'evento la dichiara.", "La VM esiste di nuovo, come dichiarata")'),
 ("Later a colleague resizes the check-in VM by hand in the cloud console, and the platform quietly puts it back the way the event site declares it.",
  "Later a colleague deletes the check-in VM by hand in the cloud console, and the platform creates it again, as the event site declares it."),
 ('("marta", "Qualcuno ha cambiato la VM dalla console…")', '("marta", "Qualcuno ha cancellato la VM dalla console…")'),
 ('("luca", "…e Config Connector l\'ha rimessa com\'era!")', '("luca", "…e Config Connector l\'ha ricreata!")'),
 # 7. chapter 3 is before the first order
 ('("luca", "Il mio sito è online?"), ("sara", "E quello di DevDay?")', '("luca", "Quando ordino il sito, come vedo se è online?"), ("sara", "E io come vedo quelli in errore?")'),
 ('("sara", "Quelli in errore in cima. Perfetto."), ("marta", "È online.")', '("sara", "Quelli in errore andranno in cima. Perfetto."), ("marta", "È online.")'),
 # 9. chapter 6 Agentiko ask names its own failures
 ('ask="Run the review now. Then tell me what it found and open a change request for the meetup site proposal."',
  'ask="Run the review now. Then tell me what it found about cloud-meetup-turin and devday-rome, and open a change request for the meetup-site blueprint."'),
 # 10. Deployment is masculine in Italian
 ("Sono sempre una Deployment,", "Sono sempre un Deployment,"), ("una Deployment, un Service, un Form (cap. 1)", "un Deployment, un Service, un Form (cap. 1)"),
 ("la Deployment aspetta il Form e la VM", "il Deployment aspetta il Form e la VM"),
 ("L'apiserver rifiuta la Deployment", "L'apiserver rifiuta il Deployment"), ("Kubernetes rifiuta la Deployment.", "Kubernetes rifiuta il Deployment."),
]
for f in FILES:
    s = open(f).read()
    for a, b in R:
        s = s.replace(a, b)
    open(f, "w").write(s)

# 8. today's actual plan
EN_ORDER = '''ORDER = [
    ("Done", "Every product fix is released and live on 057; Config Connector is live; the personas and the Typeform token exist."),
    ("Next", "Film chapter 1 by hand: the composer through Publish, then — after the merge and its release — Register, Create and the credential."),
    ("Then", "By hand: chapters 2 to 6, closing the old noise incidents before chapter 5."),
    ("After", "With Agentiko: chapters 1 to 6, same order."),
]
'''
IT_ORDER = '''ORDER = [
    ("Fatto", "Tutte le correzioni sono rilasciate e live su 057; Config Connector è live; i personaggi e il token Typeform esistono."),
    ("Prossimo", "Rilascio della correzione del path id nel frontend (un altro rollout), poi la ripresa del capitolo 1 a mano."),
    ("Poi", "A mano: capitoli da 2 a 6, chiudendo i vecchi incidenti di rumore prima del capitolo 5."),
    ("Dopo", "Con Agentiko: capitoli da 1 a 6, nello stesso ordine."),
]
'''
for f, new in (("story_data.py", EN_ORDER), ("it_content.py", IT_ORDER)):
    s = open(f).read()
    a = s.index("ORDER = ["); b = s.index("\n]\n", a) + 3
    open(f, "w").write(s[:a] + new + s[b:])

# 1 + 2. per-track cards, and the audience-feedback end slate on every video
for f, slate in (("build.py", "End slate: the Audience feedback form's public link and QR code"), ("build_it.py", "Cartello finale: link pubblico e QR code del modulo Audience feedback")):
    s = open(f).read()
    s = s.replace("    st = STORY[ch[\"num\"]]\n", "    st = dict(STORY[ch[\"num\"]], **STORY_B.get(ch[\"num\"], {})) if tk[\"mode\"] == \"agent\" else STORY[ch[\"num\"]]\n", 1) if f == "build.py" else \
        s.replace("    st = C.STORY[ch[\"num\"]]\n", "    st = dict(C.STORY[ch[\"num\"]], **C.STORY_B.get(ch[\"num\"], {})) if tk[\"mode\"] == \"agent\" else C.STORY[ch[\"num\"]]\n", 1)
    marker = "<td class='gate'>—</td></tr>\"\n    ask ="
    if marker in s:
        s = s.replace(marker, "<td class='gate'>—</td></tr>\"\n    rows += f\"<tr class='card'><td class='n'>+</td><td>" + slate + "</td><td class='cap'>Audience feedback</td><td class='gate'>link opens the form</td></tr>\"\n    ask =", 1)
    else:
        print("slate marker missing in", f)
    if f == "build.py":
        s = s.replace("from story_data import STORY, ", "from story_data import STORY, STORY_B, ")
    open(f, "w").write(s)

s = open("story_data.py").read()
s += '''
# Cards for the Agentiko track where its names or steps differ.
STORY_B = {
    1: dict(close="Form is a Kubernetes kind now. Next: an event site that declares its own form."),
    4: dict(open="14:00, developer. Cloud Meetup Turin opens tomorrow. No ticket this time."),
    5: dict(open="15:30, on call. Nobody files a ticket for devday-rome. The alert does."),
}
'''
open("story_data.py", "w").write(s)
s = open("it_content.py").read()
s += '''
STORY_B = {
    1: dict(close="Form ora è un kind Kubernetes. Prossimo passo: un sito dell'evento che dichiara il proprio modulo."),
    4: dict(open="14:00, sviluppatore. Il Cloud Meetup Turin apre domani. Questa volta niente ticket."),
    5: dict(open="15:30, SRE di turno. Per devday-rome nessuno apre un ticket. Lo fa l'allarme."),
}
'''
s = s.replace('strip="La striscia",', 'strip="La striscia (riassume entrambe le versioni)",')
open("it_content.py", "w").write(s)
print("done")
