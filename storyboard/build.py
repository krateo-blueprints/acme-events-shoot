"""Builds storyboard.html: A Day at Acme Events, 6 chapters x 2 takes, with covers, scenario, persona and script."""
import json
import base64
import html
import os

HERE = os.path.dirname(os.path.abspath(__file__))
b64 = lambda f: base64.b64encode(open(os.path.join(HERE, f), "rb").read()).decode()
PO, AG = b64("platformops.png"), b64("agentiko.png")
e = html.escape

PEOPLE = {
    "marta": ("Marta Ferri", "Platform engineer", "Builds what product teams consume: kinds, blueprints, pages. Works in the builders every day; knows Helm, not every API Acme uses.", "wants self-service to replace the ticket queue"),
    "luca": ("Luca Bianchi", "Developer, Events team", "Puts a short-lived site online for each event. Knows his app, not Kubernetes resource rules.", "wants an event site for Spring Summit today, without a ticket"),
    "sara": ("Sara Conti", "On-call SRE", "Owns incidents for every event site this week. Wants a root cause she can trust and a fix she can apply and verify.", "wants the alert closed with the cause fixed, not silenced"),
    "paolo": ("Paolo Riva", "Head of Platform", "Reads the morning review with coffee. Decides what becomes a change to the platform.", "wants today's failures to be impossible tomorrow"),
}

# Track A (by hand) and Track B (with Agentiko) build parallel, named artifacts on the same day.
A = dict(kind="acme-feedback", bp="event-site", page="event-health", c4="spring-summit", ns4="demo-system", c5="devday-milan", ns5="demo-system")
B = dict(kind="event-feedback", bp="meetup-site", page="meetup-health", c4="cloud-meetup-turin", ns4="demo-system", c5="devday-firenze", ns5="demo-system")

from chapters12 import ch1_2


def chapters():
    out = []
    out.extend(ch1_2(A, B))
    # ---------------- 3 Portal Builder ----------------
    out.append(dict(num=3, title="Portal Builder", area="/portal-builder", person="marta",
        need="Once teams order event sites, everyone asks the same question: which event sites are up, and which are failing? Marta builds one page that answers it, from live data.",
        takes=[
         dict(mode="hand", t=A, tag="One page for every event site and its health.", length="about 150 s",
           start=[f"The blueprint {A['bp']} is installable. One sample event site may exist, or the page shows its empty state."],
           result=f"The page {A['page']} is published and listed in the portal's navigation.",
           script=[
            ("Portal Builder → start a page", f"Start a page: {A['page']}, titled \"Event sites\".", "Header renders live"),
            ("Place a PieChart", "A pie of event site health: Ready, Progressing, Failing.", None),
            ("Place a Table", "A table: event site, team namespace, image, replicas ready, feedback form, health.", None),
            ("Write the RESTAction in the Data dialog", "One RESTAction lists every EventSite and computes its health from its conditions.", "RA compiles"),
            ("Bind both widgets; ordering in the Table's widgetDataTemplate", "The table orders failing first. The RESTAction returns plain data; the widget does the ordering.", None),
            ("Live render", "The live render, from the cluster as Marta sees it.", "Both widgets have data or an empty state"),
            ("Publish → confirm → hub", f"Publish to krateo-blueprints/{A['page']}.", "Hub row #1"),
           ]),
         dict(mode="agent", t=B, tag="The same health page, from one sentence.", length="about 110 s",
           start=[f"The blueprint {B['bp']} is installable."],
           result=f"The page {B['page']} is published.",
           ask=f"Build a page called {B['page']}: a pie of meetup site health and a table of every meetup site with its namespace, image, replicas ready, feedback form and health, failing first.",
           script=[
            ("Empty composer, rail open", "The Portal Builder, empty. This time Agentiko builds the page.", None),
            ("Type the ask", "One sentence: the question the page answers.", None),
            ("Delegation to the frontend specialist; widgets land", "The page lands widget by widget in the same composer.", "Pie + Table placed"),
            ("Read-back chip", "Agentiko reads the preview back: every widget rendered with data.", "Read-back ok"),
            ("\"Publish it.\" → confirm → hub", "Published. Nothing was written until Marta confirmed.", "Hub row #1"),
           ]),
        ]))
    # ---------------- 4 Ordering ----------------
    out.append(dict(num=4, title="Ordering an event site", area="/marketplace → composition detail", person="luca",
        need="Spring Summit opens tomorrow. Luca orders an event site from the portal, copying the sizes from an old ticket. One value is wrong: the CPU request is higher than the CPU limit, which Kubernetes refuses.",
        failure="CPU request 500m with a CPU limit of 200m. The apiserver rejects the Deployment, so the composition reports Synced=False with the exact message. Real, deterministic, fixed by one value.",
        takes=[
         dict(mode="hand", t=A, tag="A wrong value, read on the page, fixed in the form.", length="about 130 s",
           start=[f"{A['bp']} is installable. Namespace {A['ns4']} exists and Luca may create and edit EventSites in it."],
           result=f"{A['c4']} is Ready and green on the Event sites page, and its VM stays as declared.",
           script=[
            ("Blueprints → EventSite → Create", "Luca finds EventSite under Blueprints and orders one for Spring Summit. No ticket.", None),
            ("Fill the form: name, namespace, image, survey title; CPU request 500m, limit 200m", f"{A['c4']} in {A['ns4']}. The sizes come from an old ticket.", None),
            ("Review → Create", "Review, then create. The portal opens the new event site.", "Composition created"),
            ("Detail page: Conditions card goes red", "Not synced: the request is higher than the limit, and Kubernetes refuses the Deployment.", "Synced=False with the apiserver message"),
            ("Event sites page (chapter 3): spring-summit Failing, first row", "Marta's page shows it too, failing first.", "Row health = Failing"),
            ("Back on detail → Edit", "Luca fixes the value where he set it.", None),
            ("Set the limit to 1 CPU → confirm", "The confirm says exactly what changes: one field of this event site.", "Confirm dialog"),
            ("Conditions turn green; Ready", "Synced, then Ready. The feedback form and the VM first, then the web app.", "Ready=True"),
            ("Event sites page: spring-summit Ready", "One page, every event site healthy.", "Row health = Ready"),
            ("GCP console: delete the event site's VM, spring-summit-…-computeinstance", "Someone deletes the check-in VM by hand in the Google Cloud console.", "VM gone in GCP"),
            ("Back in the portal (cut, real wait captioned): Config Connector restores the VM", "Config Connector notices the VM is missing and creates it again, as the event site declares it.", "VM exists again, as declared"),
           ]),
         dict(mode="agent", t=B, tag="Agentiko reads the failure and fixes the value.", length="about 100 s",
           start=[f"{B['bp']} is installable. Namespace {B['ns4']} exists."],
           result=f"{B['c4']} is Ready.",
           ask="Why is cloud-meetup-turin failing? Fix it.",
           script=[
            ("Install with the same wrong sizes", f"{B['c4']}: the same order, the same sizes from the old ticket.", "Synced=False"),
            ("Detail page → Diagnose", "Luca asks Agentiko instead of reading the conditions himself.", "Rail opens seeded with the composition"),
            ("Agentiko reads conditions and events", "Agentiko reads what Luca may read: the conditions and the apiserver's refusal.", "Answer names request > limit"),
            ("Agentiko proposes the patch", "The fix: raise the CPU limit to 1 in the meetup site's resources.", "patchField on spec.resources"),
            ("Confirm dialog → Confirm", "Agentiko changes nothing itself. The portal asks Luca first.", "Confirm dialog"),
            ("Ready", "Synced, then Ready.", "Ready=True"),
           ]),
        ]))
    # ---------------- 5 Incident ----------------
    out.append(dict(num=5, title="Incident response", area="/incidents", person="sara",
        need="The DevDay Milan team orders a second event site and sets its health check to /healthz, their own convention. The site's web server has no such path. Kubernetes keeps restarting the pod, an alert fires, and an incident opens on Sara's watch.",
        failure="Health check path /healthz on a web server that answers 404 there. The liveness probe fails, the kubelet restarts the container, and the alert sre-probe-failing fires (6 Unhealthy events in 15 minutes). Fixed by one value: the path back to /.",
        takes=[
         dict(mode="hand", t=A, tag="An alert opens an incident. Its fix is applied and verified.", length="about 130 s",
           start=[f"{A['c5']} was ordered with health check path /healthz (opening scene, 10 s).", "No other incident is open (noise cleared, see Before filming)."],
           result=f"The web app is back and stays back; {A['c5']} is Ready.",
           script=[
            ("Order devday-milan with path /healthz (short)", "Another team orders an event site. Its health check path is /healthz.", "Composition created"),
            ("Event sites page: Progressing, then Failing", "The web app starts, then keeps restarting.", "Restarts > 0"),
            ("Cut: 5 min 16 s of waiting removed, join at 77.0 s", "5 min 16 s later, still restarting.", "cues.json span 77.0 → 84.4"),
            ("Cut, captioned with the real wait: Incidents list", "Kubernetes reported the failing check six times in 15 minutes. The alert fired, and an incident opened.", "Incident Open, trigger = alert"),
            ("Incident detail: root cause, evidence, reasoning", "The root cause, with the evidence it was read from: the probe's 404 on /healthz.", "Root cause names the probe path"),
            ("Remediation: precondition, apply, verify, rollback", "The fix is one value of the event site: its health check path back to /.", "applyAction = patch of the EventSite's spec"),
            ("Apply → confirm", "The confirm shows the one field it changes, on the event site itself, not its Deployment.", "Confirm dialog"),
            ("The web app comes back", "The web app is back: a ready replica, and no new restarts.", "readyReplicas ≥ 1; restartCount steady for 30 s"),
            ("Event sites page: devday-milan Ready", "Fixed at the source: the next deploy keeps the fix.", "Row health = Ready"),
           ]),
         dict(mode="agent", t=B, tag="Agentiko walks the incident and applies the fix.", length="about 110 s",
           start=[f"{B['c5']} was ordered with /healthz; its incident is Open."],
           result=f"Sara confirms the fix; {B['c5']} is Ready again.",
           ask=f"Handle the open incident on {B['c5']}.",
           script=[
            ("Incidents → the open incident → Diagnose", "Sara asks Agentiko to handle it.", "Rail seeded with the incident"),
            ("Agentiko summarises root cause and evidence", "Agentiko restates the cause and where it read it.", "Answer names the probe path"),
            ("Agentiko names the change, and writes nothing", "Agentiko is read-only. It names the exact change; Sara is the one who makes it.", "Answer names spec.probePath"),
            ("Sara presses Apply → confirm", "Agentiko wrote nothing. Sara confirms, and the portal sends it as her.", "Confirm shows the PATCH of spec.probePath"),
            ("The meetup site is Ready again", "Fixed at the source: the next deploy keeps the fix.", "Ready=True on the composition"),
           ]),
        ]))
    # ---------------- 6 Review ----------------
    out.append(dict(num=6, title="Daily review", area="/reviews", person="paolo",
        need="At the end of the day Paolo wants to know what the platform learned from its two failures. He doesn't wait for the 02:00 run: he starts the review now. It reads the day, the refused order and the incident, and proposes changes. Paolo opens a change request from the one that fixes the blueprint.",
        failure="Not scripted. The review's model writes its own proposals from the day's real evidence. Expected, once incidents and composition failures reach it: a blueprint validation that keeps the CPU request within the limit, and a safer default or validation for the health check path. The Agentiko track runs later the same day, so its review also sees the by-hand track's failures.",
        takes=[
         dict(mode="hand", t=A, tag="The day's review turns its failures into change requests.", length="about 120 s",
           start=["Chapters 4 and 5 of this track were filmed earlier today.", "Run review now is live on /reviews."],
           result=f"A change request is open against krateo-blueprints/{A['bp']}.",
           script=[
            ("Platform Review → Run review now → confirm", "Paolo doesn't wait for 02:00. He runs the review now.", "Job created from the CronJob"),
            ("Runs tab: the run in progress, then Completed (cut, captioned with the real time)", "The run reads the whole day: incidents, failed compositions, error patterns.", "Run Completed"),
            ("Proposals tab", "What it proposes, newest first.", "≥1 proposal citing the day's failures"),
            ("Open the blueprint proposal: evidence left, change right", "The evidence: spring-summit's refusal and devday-milan's incident. The change: the blueprint itself.", "Evidence names both compositions"),
            ("Open change request → form (repo, file) → confirm", f"A change request against krateo-blueprints/{A['bp']}, opened from the review.", "BuilderPublish builder=review"),
            ("Proposal status: PR open", "The platform changes through a reviewed change, like any other.", "decision = PrOpen"),
           ]),
         dict(mode="agent", t=B, tag="Agentiko reads the review; Paolo opens the change.", length="about 110 s",
           start=["Chapters 4 and 5 of this track were filmed earlier today."],
           result=f"A change request is open against krateo-blueprints/{B['bp']}.",
           ask=["Run the platform review now. I'm not waiting for tonight's.",
                f"The run has finished. Tell me what it found about {B['c4']} and {B['c5']}, and open a change request for the {B['bp']} blueprint."],
           script=[
            ("Rail on /reviews", "Paolo asks Agentiko to review the day.", None),
            ("Agentiko points to Run review now; Paolo confirms", "Agentiko starts nothing itself. The run starts when Paolo confirms.", "Job created"),
            ("Run completes (cut, real time captioned)", "The same run, reading the same day.", "Run Completed"),
            ("Agentiko summarises the proposals and their evidence", "Each proposal tied to one of the day's failures.", "Answer cites both compositions"),
            ("Agentiko names the proposal, and opens nothing", "Agentiko names the proposal. Opening it is Paolo's.", "Answer names the proposal by its p-<id>"),
            ("Paolo opens the change request → form (repo, file) → confirm", f"Paolo opens it, and the write goes in as him.", "BuilderPublish builder=review"),
            ("Proposal status: PR open", "A reviewed change, opened from a review.", "decision = PrOpen"),
           ]),
        ]))
    return out

from story_data import STORY, STORY_B, ACTS, BEFORE, DECIDED, ORDER, STATE_CLASS


def cover(ch, tk):
    sub = "With Agentiko" if tk["mode"] == "agent" else "By hand"
    return f"""<div class="cover" role="img" aria-label="Cover: {e(ch['title'])}, {sub}">
  <div class="cv-logos"><span class="lg lg-po" aria-label="Krateo PlatformOps"></span><span class="cv-div"></span><span class="lg lg-ag" aria-label="Agentiko"></span></div>
  <div class="cv-rule"></div>
  <div class="cv-title">{e(ch['title'])}</div>
  <div class="cv-sub">{sub}</div>
  <div class="cv-tag">{e(tk['tag'])}</div>
  <div class="cv-foot">Recorded live on a Krateo cluster · Chapter {ch['num']} of 6</div>
</div>"""


# The takes that are finished and shipped, keyed (chapter, mode). A chapter with no entry
# still shows its cover card, so the page never implies a film that does not exist.
FILMS = {
    (1, "hand"): "chapter1-byhand", (1, "agent"): "chapter1-agentiko",
    (2, "hand"): "chapter2-byhand", (2, "agent"): "chapter2-agentiko",
    (3, "hand"): "chapter3-byhand", (3, "agent"): "chapter3-agentiko",
    (4, "hand"): "chapter4-byhand", (4, "agent"): "chapter4-agentiko",
    (5, "hand"): "chapter5-byhand", (5, "agent"): "chapter5-agentiko",
    (6, "hand"): "chapter6-byhand", (6, "agent"): "chapter6-agentiko",
}


# Films published as artifact assets rather than as sibling files. A stem listed here wins over
# video/<stem>-<lang>.mp4. Needed because the `files` publish parameter is not available in every
# session, so any film added after the first publish arrives as an asset at /_blob/<id>.
BLOBS = {}
_bp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blobs-storyboard-en.json")
if os.path.exists(_bp):
    BLOBS = json.load(open(_bp))


def media(ch, tk):
    """The finished take if there is one, its cover card if there is not."""
    stem = FILMS.get((ch["num"], tk["mode"]))
    if not stem:
        return cover(ch, tk)
    return (f'<div class="film-wrap"><video class="film" controls preload="metadata" playsinline '
            f'src="{BLOBS.get(stem) or f"video/{stem}-en.mp4"}"></video>'
            f'<p class="film-note">The finished take — recorded live on a Krateo cluster, '
            f'captions burned in.</p></div>')



def _ask_html(a, label, turns):
    """One ask, or a conversation of several turns — the rail takes one message at a time."""
    if not a:
        return ""
    lines = (f"<p>“{e(a)}”</p>" if isinstance(a, str)
             else "".join(f"<p><span class='turn'>{e(t)}</span> “{e(s)}”</p>"
                          for t, s in zip(turns, a)))
    return f"<div class='ask'><div class='lbl'>{e(label)}</div>{lines}</div>"


def take_html(ch, tk):
    p = PEOPLE[ch["person"]]
    sub = "With Agentiko" if tk["mode"] == "agent" else "By hand"
    st = dict(STORY[ch["num"]], **STORY_B.get(ch["num"], {})) if tk["mode"] == "agent" else STORY[ch["num"]]
    rows = f"<tr class='card'><td class='n'>0</td><td>Cover, then the opening card over the first frame</td><td class='cap'>{e(st['open'])}</td><td class='gate'>—</td></tr>"
    rows += "".join(
        f"<tr><td class='n'>{i}</td><td>{e(a)}</td><td class='cap'>{e(c)}</td><td class='gate'>{e(g) if g else '<span class=muted>—</span>'}</td></tr>"
        for i, (a, c, g) in enumerate(tk["script"], 1))
    rows += f"<tr class='card'><td class='n'>end</td><td>Closing card over the last frame</td><td class='cap'>{e(st['close'])}</td><td class='gate'>—</td></tr>"
    rows += f"<tr class='card'><td class='n'>+</td><td>End slate: the Audience feedback form's public link and QR code</td><td class='cap'>Audience feedback</td><td class='gate'>link opens the form</td></tr>"
    ask = _ask_html(tk.get("ask"), "The ask, typed in the rail",
                    ["First", "After the run completes"])
    start = "".join(f"<li>{e(s)}</li>" for s in tk["start"])
    slug = f"c{ch['num']}-{tk['mode']}"
    return f"""<article class="take" id="{slug}">
  <header class="take-head"><span class="mode {tk['mode']}">{sub}</span><h3>{e(ch['title'])}</h3><span class="len">{e(tk['length'])}</span></header>
  <div class="take-top">
    {media(ch, tk)}
    <dl class="facts">
      <div><dt>Persona</dt><dd><b>{e(p[0])}</b>, {e(p[1])}</dd></div>
      <div><dt>Artifacts</dt><dd class="mono">kind {tk['t']['kind']} · blueprint {tk['t']['bp']} · page {tk['t']['page']}{' · ' + (tk['t']['c4'] if ch['num']==4 else tk['t']['c5']) if ch['num'] in (4,5) else ''}</dd></div>
      <div><dt>Starts with</dt><dd><ul>{start}</ul></dd></div>
      <div><dt>Ends with</dt><dd>{e(tk['result'])}</dd></div>
    </dl>
  </div>
  {ask}
  <div class="script-wrap"><table class="script"><thead><tr><th>#</th><th>On screen</th><th>Caption</th><th>Recorder checks</th></tr></thead><tbody>{rows}</tbody></table></div>
</article>"""


def build():
    chs = chapters()
    nav = "".join(f"<a href='#ch{c['num']}'><span class='mono'>{c['num']}</span> {e(c['title'])}</a>" for c in chs)
    cast = "".join(f"<div class='person'><div class='pn'>{e(v[0])}</div><div class='pr'>{e(v[1])}</div><p>{e(v[2])}</p><p class='want'>{e(v[3][:1].upper() + v[3][1:])}.</p></div>" for v in PEOPLE.values())
    before = "".join(f"<tr><td><b>{e(a)}</b><div class='own mono'>{e(b)}</div></td><td><span class='st {STATE_CLASS[c]}'>{e(c)}</span></td><td>{e(d)}</td><td class='mono'>{e(x)}</td></tr>" for a, b, c, d, x in BEFORE)
    dec = "".join(f"<div class='dec'><h4>{e(a)}</h4><p class='rec'>{e(b)}</p></div>" for a, b in DECIDED)
    acts = ""
    for act, nums, sumy in ACTS:
        beats = "".join(f"<li><span class='mono t'>{STORY[n]['time']}</span><div><b>{e([c for c in chs if c['num']==n][0]['title'])}</b><p>{e(STORY[n]['beat'])}</p></div></li>" for n in nums)
        acts += f"<div class='act'><h3>{e(act)}</h3><p class='act-sum'>{e(sumy)}</p><ol class='beats'>{beats}</ol></div>"
    order = "".join(f"<li><span class='mono day'>{e(a)}</span><span>{e(b)}</span></li>" for a, b in ORDER)
    body = ""
    for c in chs:
        p = PEOPLE[c["person"]]
        fail = f"<div class='fail'><div class='lbl'>{'The real failure' if c['num'] in (4,5) else 'What it can and cannot promise'}</div><p>{e(c['failure'])}</p></div>" if c.get("failure") else ""
        body += f"""<section class="chapter" id="ch{c['num']}">
  <div class="ch-head"><span class="ch-num mono">Chapter {c['num']}</span><h2>{e(c['title'])}</h2><span class="ch-area mono">{e(c['area'])}</span></div>
  <div class="story"><div class="lbl">{STORY[c['num']]['act']} · {STORY[c['num']]['time']}</div><p>{e(STORY[c['num']]['beat'])}</p><p class="learns"><span class="lbl">The viewer learns</span> {e(STORY[c['num']]['learns'])}</p></div>
  <div class="scenario"><div class="lbl">Scenario on the cluster</div><p>{e(c['need'])}</p><p class="who">Persona: <b>{e(p[0])}</b>, {e(p[1])}</p></div>
  {fail}
  {''.join(take_html(c, t) for t in c['takes'])}
</section>"""
    css = open(os.path.join(HERE, "style.css")).read()
    return f"""<title>A Day at Acme Events</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>{css}\n.lg-po{{background-image:url(data:image/png;base64,{PO});aspect-ratio:480/99}}\n.lg-ag{{background-image:url(data:image/png;base64,{AG});aspect-ratio:480/119}}</style>
<div class="wrap">
<header class="top">
  <div class="eyebrow mono">Krateo PlatformOps · Agentiko · demo storyboard</div>
  <h1>A Day at Acme Events</h1>
  <p class="lede">Twelve videos, one company, one working day. Acme Events' platform team turns Typeform's forms API into a kind, the kind into an event site blueprint, and the blueprint into a page. Then teams order event sites, one fails on a wrong value, one fails at runtime and opens an incident, and at the end of the day the platform proposes how to stop both. Every chapter is filmed twice: by hand, and with Agentiko.</p>
  <ol class="chain">
    <li><span class="mono">1</span>Kind <b>Form</b></li><li><span class="mono">2</span>Blueprint <b>EventSite</b></li><li><span class="mono">3</span>Page <b>Event sites</b></li><li><span class="mono">4</span>Order fails, fixed</li><li><span class="mono">5</span>Alert, incident, fixed</li><li><span class="mono">6</span>Review proposes</li>
  </ol>
  <nav class="toc"><a href="#story"><span class="mono">≡</span> The story</a>{nav}<a href="#before"><span class="mono">!</span> Before filming</a></nav>
</header>

<section class="block" id="story"><h2 class="sec">The story</h2>
  <p class="logline">Acme Events runs a site for every conference and meetup, and each one used to take a week of tickets. This is the day the platform team made it self-service, and what happened when the first two teams used it.</p>
  <div class="acts">{acts}</div>
  <p class="note">Each video stands alone: a cover, an opening card that places it in the day, the scenes, and a closing card that hands over to the next chapter. Watched in order, the by-hand series and the Agentiko series each tell the whole day. &ldquo;By hand&rdquo; means without Agentiko's rail, not without agents: from chapter 4 on, the platform's own analysis &mdash; a refused order explained in the form, an incident with its root cause already worked out, a review that writes blueprint proposals &mdash; is on the page in <em>both</em> series. What the two tracks differ in is who drives: the person reads it themselves, or asks Agentiko.</p>
</section>
<section class="block"><h2 class="sec">The cast</h2><div class="cast">{cast}</div></section>

<section class="block" id="before">
  <h2 class="sec">Before filming</h2>
  <p class="note">All twelve are filmed. The last two went in the can on 2026-10-10, on frontend 1.8.0 and snowplow 1.12.41. The table below is kept as the record of what each chapter needed before it could be shot &mdash; every row is now done.</p>
  <div class="tbl-wrap"><table class="before"><thead><tr><th>Change</th><th>State</th><th>Why</th><th>Chapters</th></tr></thead><tbody>{before}</tbody></table></div>
  <h3 class="sub">Decided</h3>
  <div class="decs">{dec}</div>
  <h3 class="sub">Today's plan</h3>
  <ol class="order">{order}</ol>
</section>

{body}
<footer class="foot mono">Captions follow the recorder's style: plain sentences, the real wait stated whenever time is cut. Covers match the current builder videos.</footer>
</div>"""


open(os.path.join(HERE, "storyboard.html"), "w").write(build())
print("ok", os.path.getsize(os.path.join(HERE, "storyboard.html")))
