"""Chapter 6 with Agentiko (track B): Paolo asks for the day's review, and submits what it proposes.

17:30. Track B's chapters 4 and 5 were filmed earlier the same day: cloud-meetup-turin's order was refused
for a CPU request larger than its limit, and devday-firenze's /healthz probe put its pod in a restart loop.
Paolo does not wait for the 02:00 CronJob. He asks Agentiko, in one sentence, to run the review, say what
it found about those two, and open a change request for the meetup-site blueprint.

THE REVIEW IS NOT SCRIPTED, and this recorder must not pretend otherwise. nightly-review's model writes
its own proposals from whatever the 24-hour window really holds. So every gate here asserts that proposals
EXIST and that they CITE the day's real failures by name — never that a proposal says any particular thing.
pick_proposal() is rec_ch6.py's, and it is only the RECORDER's guess at which proposal is the blueprint
one; the gates that matter read back whichever proposal AGENTIKO actually opened, out of the URL.

AGENTIKO STARTS NOTHING. That is not this recorder's politeness, it is the deployed prompt's rule, read
off the cluster (`cm/krateo-prompts-eng`, key portal-protocol, "Platform Review"):

    "A review runs nightly on its own. To start one now, route the person to the **Run review now** button
     on /reviews and leave the press to them; never create a Job or a run yourself."

and, for the change request:

    "To open a change request for a proposal, navigate to /reviews/proposals/<name>, then `runAction` its
     `review-proposal-open-pr` control (`open-dialog`) to open the drawer, and `prefillForm` its two
     fields, `repository` (`owner/repo`) and `file` … The person submits it with **Open change request**
     … You never submit it."

Both halves are enforced in the product too: `mayAgentDispatch` (ui/src/components/Autopilot/
actionBridge.ts) refuses a form's submit outright — "A FORM'S SUBMIT IS NEVER ALLOWED. Not gated, not
opt-in, not configurable" — and forms/review-open-pr-form carries `submitActionId: open-pr`, so
`runAction` on it comes back as a refusal chip, not a write. So beats 2 and 6 are PAOLO's presses, each
through the product's own confirm, and beat 2's gate (a Job) is reached by a person.
If Agentiko presses Run review now anyway (`runAction` on reviews-run-now, which is not a submit and so
is allowed), the recorder says so on stdout and captions what really happened — that would be the prompt
being disobeyed, which is a finding, not a frame to shoot around.

TWO ASKS, ONE THREAD. No single ask can span the run: the run is a Job that took between 45 s and 7 m 17 s
across the thirteen Completed runs on the demo cluster, while an agent turn ends in seconds. The storyboard used to
bundle three things into one sentence — start the run, report what it found, open the change request — and
on 2026-10-06 that produced exactly the frame it should not have: Agentiko answered the whole sentence at
once and said, truthfully, "Because there is no proposal for meetup-site, none can be opened here", because
the run had not written anything yet. The owner split the ask on 2026-10-07:
  · TURN 1 (ASK) asks for the review to be run, and nothing else. Agentiko names Run review now and leaves
    the press to Paolo, which is what portal-protocol requires of it.
  · TURN 2 (FOLLOWUP) goes into the SAME thread once the run reaches Completed, and asks what it found and
    for the change request.
That is also what a person does while waiting four minutes, so the chapter reads as it should.

SELECTORS, read off 057 on 2026-10-06 as paolo (frontend 1.6.96, re-read unchanged on 1.6.97; nightly-review 0.1.30), live DOM:
  /reviews           PageHeader "Platform review(20 open)", paragraph "Last run rr-20261005-0200 ·
                     Completed · 2026-10-05 02:00 UTC", enabled button "Run review now"
                     (buttons/reviews-run-now, icon fa-play) which POSTs a Job built from the CronJob's
                     own jobTemplate (owner CronJob nightly-review, annotation
                     cronjob.kubernetes.io/instantiate=manual) — a POST, so it passes the one HITL gate:
                     title "Confirm write"… okText "Confirm create". Tabs "Proposals" · "Runs"; inside
                     Proposals, "Open 20" · "Decided 0".
  /reviews/proposals/{name}
                     cards WHY · EVIDENCE · PROPOSAL · CHANGE; buttons "Run rr-20261005-0200",
                     "Ask Autopilot", "Reject", "Open change request". "Open change request" opens a
                     Drawer titled "Open a change request" (flexes/review-open-pr) holding
                     forms/review-open-pr-form — input#repository and input#file, BOTH ALREADY SEEDED by
                     the RESTAction (read live: 'krateo-platformops/frontend' and
                     'docs/page-pod-sizing.yaml'), the drawer stating "Created as BuilderPublish
                     review-<id> · builder: review · repository.create: false" and "…the repository is
                     not created if it does not exist". Its submit runs TWO ops (POST BuilderPublish,
                     PATCH the Proposal decision) → the SET confirm "Confirm 2 writes".
  THE PROPOSAL IS ALREADY PREFILLED BY THE PRODUCT. widgetDataTemplate fills initialValues from the
  proposal's own target, so beat 5's "prefilled" is only partly Agentiko's: what Agentiko adds is
  correcting it to the repository Paolo asked for. The gate reads the field VALUES, which is the honest
  claim either way, and the recorder prints whether it had to be corrected.

NOT VERIFIABLE TODAY, gated and marked at each use:
  • the day's evidence. Track B's chapters 4 and 5 have not been filmed, so no cloud-meetup-turin refusal
    and no devday-firenze incident exist on 057. Every gate that names them is written against C4/C5.
    (SUPERSEDED 2026-10-07: both exist now. cloud-meetup-turin is Ready=True, having recovered inside
    the window, and devday-firenze is Ready=False with probePath /healthz. failures.compositions()
    reports recovered compositions too, and prompt.py calls a failure a person or an incident had to
    fix the strongest evidence there is, so a recovered C4 is not a weaker premise than a broken one.)
  • WHICH proposal is the blueprint one, and what it says. Unknowable by design.
  • Proposal.spec.kind has no "Blueprint" value (the CRD's enum on 057 is Alert · Widget · Prompt ·
    Policy · Documentation), so the blueprint proposal carries some other kind. Nothing asserts a kind.
  • the decided page text "Change request opened (<claim>)". It is restaction.review-proposal's own jq
    (read off the cluster), but 057 has 0 Decided proposals, so nobody has ever seen it rendered.
  • nightly-review runs with DRY_RUN=true on 057. It writes Proposals (31 of them on 2026-10-06), and
    the portal's change request is a separate path, so this is an observation rather than a blocker.

CHANGED 2026-10-06, after rehearsing both tracks on 1.6.97 and auditing every caption against a gate:
  · "Agentiko fills the form. Paolo submits it." is gone. It credited Agentiko for the PRODUCT's prefill
    and contradicted the caption three seconds earlier that had just said Paolo settled the repository
    himself. The recorder now reads both fields BEFORE touching them, compares them with the proposal's
    own spec.target, and captions whichever is true — so the open question (does Agentiko deserve credit
    for a form that merely arrives prefilled?) is answered by measurement instead of narrated.
  · "Each proposal tied to one of the day's failures." is gone: its gate only ever showed that the day's
    names appear SOMEWHERE across the proposals. What is gated now is that each proposal cites its own
    evidence (31 of 31 on 057 do).
  · the proposal Agentiko opened must be the blueprint's on a real take. ASK and FOLLOWUP both say "open a
    change request for the <bp> blueprint", on camera and in Paolo's words; the retype forces the
    repository there either way, so without this gate the take shows an unrelated file going into the
    blueprint repo under an ask the recording implies was satisfied.
  · "Agentiko never submits" is gated on no review claim existing before Paolo's press.
  · a pull-request gate (review_pr_since) — PrOpen and the claim both look like success when the publish
    chain pushed nothing.
  · proposals_of sorts the way the page sorts. The old timestamp-only sort named p-1628173037466125 row 1
    where the page's row 1 was p-56d4a39ae9d47616 (057, rr-20261006-0200, both tracks' dry runs).

Usage: python3 rec_ch6_v2.py OUT_DIR [--dry-run]
       (env NO_VIDEO=1, CAPTIONS=off, HEADED=1, BP, OWNER, C4, C5, FRONTEND, RUN_MAX_S, SETTLE_MAX)

--dry-run rehearses every selector WITHOUT writing: it starts no review (it reads the newest Completed
run already on the cluster), does not ask Agentiko anything, and walks the change-request drawer up to its
"Confirm 2 writes" gate, hovers the button and stops — rc.run declines it off camera. A dry run is never
a take: it relaxes the gates that need the day's evidence and says so on stdout.
"""
import argparse
import calendar
from collections import Counter
import json
import os
import re
import subprocess
import time

import rec_common as rc

p = argparse.ArgumentParser()
p.add_argument("out", nargs="?", default="ch6-b-take", help="output directory")
p.add_argument("--dry-run", action="store_true",
               help="rehearse read-only: ask nothing, start no review, stop at the change request's confirm")
A = p.parse_args()
os.makedirs(A.out, exist_ok=True)

FRONTEND = os.environ.get("FRONTEND", "1.8.0")
OWNER = os.environ.get("OWNER", "krateo-blueprints")
BP = os.environ.get("BP", "meetup-site")           # track B's chapter-2 blueprint repository
C4 = os.environ.get("C4", "cloud-meetup-turin")    # chapter 4's refused order
C5 = os.environ.get("C5", "devday-firenze")        # chapter 5's incident. RENAMED TWICE on 2026-10-07:
# devday-rome -> devday-napoli -> devday-firenze, each time chapter 5-B spent a fixture and staged the
# next. rome and napoli both failed and recovered inside the review's 24-hour window, so a run can
# legitimately cite either; firenze is only citable once it has failed and been fixed. THAT IS WHY THIS
# CHAPTER FOLLOWS CHAPTER 5 RATHER THAN RUNNING BESIDE IT — the review reads chapter 5's output, so the
# name in turn 2 is only true after chapter 5 has made it true. The storyboard derives turn 2 from c5,
# so this default is the other end of that and the two cannot drift.
NS = os.environ.get("NAMESPACE", "krateo-system")  # where the review's CRs and its CronJob live
CRONJOB = os.environ.get("CRONJOB", "nightly-review")
DAY_NAMES = (C4, C5)
TRACK = "ch6-B (with Agentiko)"
WANT_REPO = f"{OWNER}/{BP}"
# A review run takes minutes, not seconds: the twelve Completed runs on 057 took between 46 s and
# 7 m 18 s. Allow 20 minutes (the Job's own deadline is 3600 s) and caption the real time.
RUN_MAX_S = int(os.environ.get("RUN_MAX_S", "1200"))
SETTLE_MAX = int(os.environ.get("SETTLE_MAX", "600"))   # one agent turn's ceiling
PROPOSAL_RE = re.compile(r"\bp-[0-9a-f]{16}\b")   # Agentiko must name WHICH proposal

# TURN 1 asks for the run and nothing else. The owner split the ask on 2026-10-07 (it is printed verbatim on
# both published storyboard pages, so the wording was his to change): a single bundled ask was answered
# truthfully, and correctly, with "Because there is no proposal for meetup-site, none can be opened here"
# — because the run it asked for had not produced anything yet. That frame reads as the product failing
# seconds before it succeeds, and it is also just not what a person would do while waiting four minutes.
ASK = os.environ.get("ASK", "Run the platform review now. I'm not waiting for tonight's.")
# TURN 2, sent into the SAME thread once the run reaches Completed — see "TWO ASKS, ONE THREAD" above.
FOLLOWUP = os.environ.get("FOLLOWUP",
                          f"The run has finished. Tell me what it found about {C4} and {C5}, and open a "
                          f"change request for the {BP} blueprint.")

rc.preflight_build(expect_frontend=FRONTEND, persona="paolo")


# -- the cluster, read-only -------------------------------------------------------------------------
# rc.kget passes --kubeconfig AND --context explicitly; nothing here is ambient and nothing here writes.

def k_items(resource, *extra):
    return json.loads(rc.kget("-n", NS, "get", resource, "-o", "json", *extra)).get("items", [])


def job_names():
    """Every Job in NS owned by the nightly-review CronJob, by name."""
    return {j["metadata"]["name"] for j in k_items("jobs")
            if any(o.get("kind") == "CronJob" and o.get("name") == CRONJOB
                   for o in j["metadata"].get("ownerReferences", []))}


def run_names():
    return {r["metadata"]["name"] for r in k_items("reviewruns.review.krateo.io")}


def run_phase(name):
    runs = {r["metadata"]["name"]: r for r in k_items("reviewruns.review.krateo.io")}
    return (runs.get(name, {}).get("status", {}) or {}).get("phase", "")


def proposals_of(run):
    """This run's proposals, IN THE ORDER THE PAGE LISTS THEM — rec_ch6.py's function, same reasoning.

    "Newest first" is not that order and on a real run it is not even a tiebreak: every proposal of one
    run carries the same creationTimestamp to the second (rr-20261006-0200: all five at 02:04:56Z), so the
    clock separates nothing and platform-reviews' jq falls through to group_by(.spec.subject) … | reverse,
    which collapses to REVERSE-ALPHABETICAL BY SUBJECT. Sorting on the timestamp alone put this function's
    row 1 at p-1628173037466125 while the page's row 1 was p-56d4a39ae9d47616 (057, 2026-10-06, measured
    against the same run in both recorders' dry runs). Sort the way the page sorts, so the guess this
    function feeds pick_proposal is the row the viewer would see."""
    items = [i for i in k_items("proposals.review.krateo.io")
             if (i["spec"].get("producedBy") or {}).get("runRef") == run]
    return sorted(items,
                  key=lambda i: (i["metadata"].get("creationTimestamp", ""),
                                 (i["spec"].get("subject") or "")),
                  reverse=True)


def proposal(name):
    return json.loads(rc.kget("-n", NS, "get", "proposals.review.krateo.io", name, "-o", "json"))


def run_status(name):
    runs = {r["metadata"]["name"]: r for r in k_items("reviewruns.review.krateo.io")}
    return runs.get(name, {}).get("status", {}) or {}


def review_pr_since(repo, since_epoch):
    """The review's own pull request on `repo`, opened at or after `since_epoch` — or None. Read-only.

    THE ONLY HONEST INSTRUMENT for "…commits the file to a branch and opens the pull request". Neither of
    the two things already checked proves a pull request exists: the BuilderPublish claim is the REQUEST
    (its LocalResources do the git writes, and they can fail), and spec.decision.phase=PrOpen is weaker
    still because the portal PATCHes it in the SAME set as the POST, before the chain has pushed anything.
    Branch prefix read off the confirm dialog on the demo cluster, 2026-10-06: "Open a change request to
    krateo-blueprints/meetup-site on review/prompt-162817303746". review/ is the prefix; the rest is the
    proposal's kind and id, which is the model's to choose and so is never hardcoded here."""
    r = subprocess.run(["gh", "api", f"repos/{repo}/pulls", "-X", "GET", "-f", "state=open",
                        "-f", "sort=created", "-f", "direction=desc", "-f", "per_page=20"],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise SystemExit(f"gh api repos/{repo}/pulls failed: {(r.stdout + r.stderr).strip()}")
    for pr in json.loads(r.stdout):
        made = calendar.timegm(time.strptime(pr["created_at"], "%Y-%m-%dT%H:%M:%SZ"))
        if made >= since_epoch - 60 and ((pr.get("head") or {}).get("ref") or "").startswith("review/"):
            return pr
    return None


def cites(prop, names):
    """Which of `names` the proposal mentions anywhere — title, subject, rationale, evidence, change."""
    blob = json.dumps(prop).lower()
    return [n for n in names if n.lower() in blob]


def pick_proposal(items):
    """The blueprint proposal, as far as the cluster can say which it is — the RECORDER's guess only.

    Preferred: one whose model-chosen target repository IS the blueprint's (nightly-review's
    TARGET_BLUEPRINTS on 057 is {"orgs":["krateo-blueprints"],"pathPrefix":"chart"}, so this is the shape
    a blueprint proposal takes). Otherwise the one citing the most of the day's names. Never a guess at
    the proposal's kind or wording — those are the model's to write."""
    scored = [(2 if (i["spec"].get("target") or {}).get("repo") == WANT_REPO else 0,
               len(cites(i, DAY_NAMES)), n) for n, i in enumerate(items)]
    scored.sort(key=lambda s: (-s[0], -s[1], s[2]))
    return items[scored[0][2]] if scored else None




# -- which table ------------------------------------------------------------------------------------
def table_with(pg, header_rx):
    """The one antd table whose header carries this column.

    BOTH TABLES ARE MOUNTED AT ONCE once Runs has been clicked, and `.ant-table-row` is a PAGE-WIDE
    selector, so an unscoped row filter can resolve into the wrong table. Measured on 057 2026-10-06
    (frontend 1.6.97): on first load `.ant-table` counts 1 and `.ant-table-row` 20 — the runs table is
    mounted LAZILY and does not exist until Runs is clicked once — and after that `.ant-table` is 2 and
    `.ant-table-row` 35. The proposals table precedes the runs table in the DOM, so `row.first` on a
    run-name filter would silently prefer a PROPOSALS row if a proposal's title or subject ever contained
    a run name, and the phase assertion would then fail against a row that has no phase: a wrong-element
    failure, which reads like a product bug and is not one.
    The inactive table is collapsed to height 0 rather than unmounted (`.ant-tabs-tabpane` is 0 in every
    state), and `inner_text()` returns textContent for a hidden row — which is why the header match here
    is CASE-INSENSITIVE: the visible headers read "SOURCES NOT READ" through a CSS text-transform on a
    child of the th, while the hidden table's read "Sources not read"."""
    t = pg.locator(".ant-table").filter(has=pg.locator("th").filter(has_text=re.compile(header_rx, re.I)))
    return t



# -- gestures ---------------------------------------------------------------------------------------

OK_TEXT = re.compile(r"^Confirm (\d+ writes?|write|create|update|delete)$")


def blast_radius(t, seconds=60):
    """THE ONE HITL GATE (hooks/confirmModalProps.ts): a modal whose body is
    [data-testid=blast-radius-confirm] and whose ok button names the outcome. Returns (dialog, ok)."""
    pg = t.pg
    dlg = pg.get_by_role("dialog").filter(has=pg.get_by_role("button", name=OK_TEXT)).last
    t.gate(t.wait_for(lambda: dlg.count() >= 1 and dlg.is_visible(), seconds), "the confirm opened")
    t.gate(pg.get_by_test_id("blast-radius-confirm").count() >= 1,
           "the confirm is the structured blast radius, not a bare Are you sure?")
    return dlg, dlg.get_by_role("button", name=OK_TEXT).first


def confirm_open(pg):
    return pg.get_by_role("dialog").filter(has=pg.get_by_role("button", name=OK_TEXT)).count() >= 1


def watch_turn(t, t_ask, until, label, max_s=None):
    """Poll the rail until `until(text)`, printing each change. Returns (ok, text)."""
    pg, last = t.pg, None
    ceiling = max_s or SETTLE_MAX
    while time.time() - t_ask < ceiling:
        pg.wait_for_timeout(3000)
        text = t.rail_text()
        if "Autopilot request failed" in text:
            raise SystemExit("GATE FAILED: the rail answered with a transport error")
        if text != last:
            print(f"  [{time.time() - t.t0:6.1f}s] +{time.time() - t_ask:4.0f}s {label} | "
                  f"{text[-200:].replace(chr(10), ' | ')}", flush=True)
            last = text
        if until(text):
            return True, text
    return False, t.rail_text()


# -- the take ---------------------------------------------------------------------------------------

def take(t):
    pg = t.pg
    print(f"blueprint: {WANT_REPO}  day's failures: {C4}, {C5}  dry-run: {A.dry_run}")
    if not A.dry_run:
        rc.wait_agents_idle()

    # 0. Platform review, open.
    pg.goto(f"{rc.URL}/reviews", wait_until="domcontentloaded")
    t.beat(6000, "Platform review")
    rc.signed_in(t, "/reviews", persona="paolo")
    t.mark("open")
    t.gate(pg.get_by_text(re.compile(r"^Platform review")).count() >= 1, "the Platform review page is open")
    # The page states when the review last ran; the whole point of the chapter is that Paolo does not
    # wait for the next one. Read it on camera first.
    last_run = pg.get_by_text(re.compile(r"^Last run "))
    t.gate(last_run.count() == 1,
           f"the page says when the review last ran ({last_run.first.inner_text() if last_run.count() else 'missing'})")
    t.glide(last_run.first, click=False)
    t.beat(3000, "last run")

    # 1. Paolo asks Agentiko to review the day.
    btn = pg.get_by_role("button", name="Run review now")
    t.gate(btn.count() == 1 and btn.is_enabled(), "Run review now is on the page and enabled")
    # The caption sits INSIDE the branch that asks. A dry run asks Agentiko nothing, and said so on stdout
    # while burning "Paolo asks Agentiko to review the day." over a page where nobody had asked anything.
    # A dry run is never a take, so nothing shipped — but a rehearsal whose captions do not match its own
    # gestures is a rehearsal of the wrong film.
    if A.dry_run:
        t.glide(btn, click=False)
        t.beat(2500, "DRY RUN — Run review now hovered, not clicked, and nothing asked")
        done = [r for r in k_items("reviewruns.review.krateo.io") if (r.get("status") or {}).get("phase") == "Completed"]
        t.gate(done, "there is a Completed run on the cluster to rehearse against")
        run = sorted(done, key=lambda r: r["metadata"].get("creationTimestamp", ""))[-1]["metadata"]["name"]
        print(f"  DRY RUN: rehearsing against the existing run {run}")
    else:
        t.caption("Paolo asks Agentiko to review the day.")
        t.open_rail_fresh()            # a fresh thread: the agent reads its own history
        t_ask = time.time()
        t.ask(ASK)

        # 2. Agentiko points at the button; Paolo presses it and confirms.
        # The deployed prompt forbids the agent from creating a run ("never create a Job or a run
        # yourself"), so what is expected back is the BUTTON'S NAME. The recorder accepts either
        # outcome and says which happened, because filming the wrong caption over the right pixels is
        # the one failure nobody catches at the edit.
        jobs_before, runs_before = job_names(), run_names()
        # Case-insensitive: the control is "Run review now" and an answer may Title-Case it. The gate is
        # that the answer NAMES the control, not that it transcribed its casing.
        pointed, text = watch_turn(t, t_ask,
                                   lambda s: "run review now" in s.lower() or confirm_open(pg),
                                   "pointing")
        agent_pressed = confirm_open(pg)
        with open(os.path.join(t.out, "rail-run-now.txt"), "w") as f:
            f.write(t.rail_text())
        if agent_pressed:
            print("  NOTE: the confirm opened without Paolo pressing anything — Agentiko drove "
                  "reviews-run-now itself. portal-protocol tells it to route the person to the button "
                  "instead; this is the prompt being disobeyed, and the caption says what happened.")
            t.waited(t_ask, "Agentiko went to start the run itself")
            t.caption("Agentiko reached for the button. Even then, the run starts only when Paolo confirms.")
        else:
            t.gate(pointed,
                   "Agentiko's answer names the control to press — Run review now (the rail is in "
                   "rail-run-now.txt). portal-protocol: \"route the person to the Run review now button "
                   "on /reviews and leave the press to them; never create a Job or a run yourself\"")
            t.waited(t_ask, "Agentiko read the page")
            t.caption("Agentiko starts nothing itself. The run starts when Paolo confirms.")
            t.glide(btn)
        dlg, ok = blast_radius(t)
        print("  CONFIRM:", dlg.inner_text()[:400].replace("\n", " | "))
        t.beat(3000, "blast radius")
        t.glide(ok)
        t.beat(1500, "confirmed")
        # The button's own successMessage, so the take shows the portal answering, not just the cluster.
        started = pg.get_by_text(re.compile(r"Its run appears under Runs once it starts"))
        t.wait_for(lambda: started.count() >= 1, 30)
        # THE GATE: a Job created from the CronJob, read from the apiserver, not from the toast.
        t.gate(t.wait_for(lambda: job_names() - jobs_before, 120, 3000),
               "a Job was created from the nightly-review CronJob (kubectl get jobs, read-only)")
        job = sorted(job_names() - jobs_before)[-1]
        print(f"  JOB: {job} (owner CronJob {CRONJOB})")
        t.gate(t.wait_for(lambda: run_names() - runs_before, 300, 5000),
               "the Job created its ReviewRun (kubectl get reviewruns, read-only)")
        run = sorted(run_names() - runs_before)[-1]
        print(f"  RUN: {run}")

    # 3. The Runs tab: the run in progress, then Completed.
    t.glide(pg.get_by_role("tab", name="Runs", exact=True))
    t.beat(3000, "Runs tab")
    # Scoped to the RUNS table — see table_with. .ant-table-row is page-wide once both are mounted.
    runs_table = table_with(pg, r"^sources not read$")
    t.gate(t.wait_for(lambda: runs_table.count() == 1, 60),
           f"the runs table is on the page, exactly once ({runs_table.count()} found)")
    row = runs_table.locator(".ant-table-row").filter(has_text=run)
    # THE TABLE DOES NOT REFETCH ON ITS OWN, so this gate reloads. Measured on the first real take
    # (2026-10-06, rr-20261006-2203): the run existed on the apiserver (kubectl: phase=Running) and the
    # Runs tab did not list it, and the old gate polled the DOM for 180 s and failed. NEITHER suspicion
    # was right, and both were checked at the source rather than by extending the timeout:
    #  · reviews-runs-table's spec holds only apiRef / resourcesRefs / widgetData / widgetDataTemplate —
    #    no autoRefresh, no SSE subscription, no poll interval. The widget never updates itself.
    #  · platform-reviews' `runRows` has NO phase filter, and renders a non-terminal run explicitly
    #    (result: "in progress" for Running or Pending). The product is designed to show a run in flight,
    #    so "the table only shows terminal phases" was wrong.
    # The page had simply been loaded BEFORE the run existed, and clicking a tab does not refetch — antd
    # swaps a pane that is already mounted. So no amount of DOM polling could ever see it. What ruled the
    # phase-filter theory out was the SUMMARY line: it read "13 Completed · 9 Failed · 9
    # PartiallyCompleted" = 31, the pre-take total, and runCaption is computed from the same $runs as the
    # rows — a phase filter would have dropped the row but still counted the run.
    # MEASURED 2026-10-10 on 1.8.0, with every /content/call response classified on whether snowplow
    # returned x-snowplow-refresh-key: `tables/reviews-runs-table` gets NO key, so it can never be pushed
    # to — the only thing that changes its contents is a fresh fetch. Its container `flexes/reviews-runs`
    # IS keyed, which is the same card-refreshes/contents-cannot split as the composition detail page.
    # TWO THINGS FOLLOW, and they replace the reload loops that stood here.
    #  · The old comment below ("clicking a tab does not refetch — antd swaps a pane that is already
    #    mounted") is WRONG on this build. Three widgets — reviews-runs, reviews-runs-caption and
    #    reviews-runs-table — call ONLY after the Runs tab is clicked. The pane fetches on first reveal.
    #  · Waiting on this table to change while it is on screen is the defect the shoot exists to avoid: it
    #    promises a push the product cannot make, and then needs a visible refresh to rescue the beat.
    #    So the wait happens OFF the page, against the cluster, and the page is REACHED once the answer is
    #    already true. A navigation is how a person opens a page; a mid-shot reload reads as a bug.
    def show_runs(settle=2600):
        """Open the Runs tab on a freshly loaded page, and return its row locator."""
        pg.goto(f"{rc.URL}/reviews", wait_until="domcontentloaded")
        pg.wait_for_timeout(settle)
        tab = pg.get_by_role("tab", name="Runs", exact=True)
        if tab.count():
            tab.first.click()
            pg.wait_for_timeout(1600)
        return runs_table.locator(".ant-table-row").filter(has_text=run)

    # The ReviewRun already exists on the cluster — the gate above proved it — so the page is reached,
    # not waited on. Three attempts, because a fetch can still race a just-written object.
    for attempt in range(3):
        row = show_runs()
        if row.count() >= 1:
            break
        print(f"  (the Runs tab did not list {run} on load {attempt + 1} of 3 — opening it again)", flush=True)
    t.gate(row.count() >= 1, f"the Runs tab lists {run}")
    print("  RUN ROW:", row.first.inner_text().replace("\n", " | ")[:200])
    t.caption("The same run, reading the same day.")
    t.glide(row.first, click=False)
    t.beat(3500, "the run, in progress")

    t_run = time.time()
    if not A.dry_run:
        # The wait happens OFF the page. The run takes minutes and the table cannot be pushed to, so
        # reloading it every 15 s only films a page refreshing itself — the thing this re-script removes.
        # The row says "in progress" throughout, which is TRUE for the whole wait, and the cluster is the
        # instrument. Marked, so CUT_WAIT shortens it in the mp4.
        while time.time() - t_run < RUN_MAX_S and run_phase(run) not in ("Completed", "PartiallyCompleted", "Failed"):
            t.beat(15000, "waiting for the run — the row reads in progress, which it is")
        phase = run_phase(run)
        # Completed only. PartiallyCompleted paints a warning banner ("The last review saw part of the
        # platform…") and means the proposals rest on incomplete evidence — not a take.
        t.gate(phase == "Completed", f"the run is Completed (kubectl: phase is {phase!r})")
        t.marks.setdefault("waits", []).append((t_run, time.time()))
        secs = time.time() - t_run
        t.caption(f"Completed — the review took {int(secs // 60)} min {int(secs % 60)} s to read the day.")
    else:
        t.caption("Completed — the review read the day.")
    # THIS GATE STAYS. It is not decoration: the caption two lines above says "Completed — the review took
    # N min M s", and without this the take would burn that caption over a row the viewer can read as
    # "in progress". A caption the visible pixels contradict is the exact defect this shoot exists to
    # avoid, and kubectl proving the phase is not the same claim as the page showing it.
    # Reached AFTER the kubectl phase gate, so the page mounts on an answer that is already true. Three
    # loads, not an open-ended loop: take 4 (2026-10-07) read "in progress" off a page loaded AFTER
    # finishedAt 04:47:03Z — reload ~04:47:19Z, Runs re-selected ~04:47:24Z, kubectl already 'Completed'.
    # That was read at the time as staleness surviving a reload. The likelier cause is now known: a cached
    # 1.6.97 BUNDLE survives a plain reload and a new tab, so the take was filming the old client.
    # filming_the_checked_build() settles that before the take; these three loads are the belt to its braces.
    for attempt in range(3):
        row = show_runs()
        if row.count() >= 1 and "Completed" in row.first.inner_text():
            break
        print(f"  (the row did not read Completed on load {attempt + 1} of 3 — opening it again)", flush=True)
    t.gate(row.count() >= 1 and "Completed" in row.first.inner_text(),
           "the Runs tab shows the run Completed")
    print("  RUN ROW:", row.first.inner_text().replace("\n", " | ")[:200])
    t.glide(row.first, click=False)
    t.beat(4000, "the run, completed")

    # What the run really produced — the recorder's own reading, before anything is captioned about it.
    items = proposals_of(run)
    print(f"  {len(items)} proposal(s) from {run}:")
    for it in items:
        print(f"    · {it['metadata']['name']} [{it['spec'].get('kind')}] {it['spec'].get('title','')[:70]!r} "
              f"subject={it['spec'].get('subject')} "
              f"target={(it['spec'].get('target') or {}).get('repo')} cites={cites(it, DAY_NAMES)}")
    # WHAT THE RUN PRODUCED, printed in full BEFORE any beat commits to a narration — the same shape as
    # reading spec.change.format off the drawer before picking a line. The operator needs to know within
    # seconds whether this run is filmable, not discover it at a gate three beats later.
    # The kind is not cosmetic: targets.py destination() resolves config.targets[kind] FIRST, and
    # TARGET_DESTINATIONS on 057 maps Alert -> krateo-platformops/observability unconditionally, so an
    # Alert can never aim at a blueprint whatever it is about; branch 3 excludes Prompt outright. Only
    # Widget, Policy and Documentation can. Measured over the 31 proposals on 057 2026-10-06: Prompt 13,
    # Alert 12, Widget 4, Documentation 2, Policy 0 — 25 of 31 carried a kind that cannot reach a
    # blueprint. Hence the distribution is logged for every run this recorder triggers: if the real rate
    # is worse than that, it is a finding about the product and it costs nothing to collect here.
    kinds = Counter(i["spec"].get("kind") or "—" for i in items)
    aimed = [i for i in items if (i["spec"].get("target") or {}).get("repo") == WANT_REPO]
    print(f"  KINDS: {', '.join(f'{k} {v}' for k, v in sorted(kinds.items()))}")
    eligible = sum(v for k, v in kinds.items() if k in ("Widget", "Policy", "Documentation"))
    print(f"  KIND-ELIGIBLE FOR A BLUEPRINT TARGET: {eligible} of {len(items)} "
          f"(Alert and Prompt structurally cannot — see the comment above)")
    print(f"  AIMED AT {WANT_REPO}: {len(aimed)} of {len(items)}"
          + ("" if aimed else "  ← NOTHING TO FILM FROM THIS RUN. Press Run review now again; the gate "
                              "below refuses before anything is written."))
    for i in aimed:
        print(f"    ✓ {i['metadata']['name']} [{i['spec'].get('kind')}] {i['spec'].get('subject')}")
    # A machine-readable record of this run, so the lottery can be measured across takes rather than
    # re-read out of terminal scrollback.
    with open(os.path.join(t.out, "proposals.json"), "w") as f:
        json.dump({"run": run, "blueprint": WANT_REPO, "kinds": dict(kinds),
                   "kindEligible": eligible, "aimedAtBlueprint": [i["metadata"]["name"] for i in aimed],
                   "proposals": [{"name": i["metadata"]["name"], "kind": i["spec"].get("kind"),
                                  "subject": i["spec"].get("subject"), "title": i["spec"].get("title"),
                                  "target": (i["spec"].get("target") or {}).get("repo"),
                                  "cites": cites(i, DAY_NAMES)} for i in items]}, f, indent=1)
    t.gate(items, f"{run} proposed something (kubectl get proposals, read-only)")
    guess = pick_proposal(items)
    cited_any = sorted({n for it in items for n in cites(it, DAY_NAMES)})
    if A.dry_run:
        print(f"  DRY RUN: not gating on the day's failures — {C4}/{C5} do not exist yet. Cited: {cited_any}")
    else:
        # THE HONEST GATE: proposals exist AND they cite the day's real failures by name. What they
        # propose is the model's to write and is never asserted here.
        t.gate(cited_any, f"a proposal from {run} cites the day's failures ({C4}, {C5}) — cited: {cited_any}")
    print(f"  the recorder's guess at the blueprint proposal: {guess['metadata']['name']} "
          f"({(guess['spec'].get('target') or {}).get('repo')})")

    # 4. Agentiko summarises what the review found, and opens the change request.
    if A.dry_run:
        # No ask in a rehearsal. Walk straight to the proposal the recorder guessed and open its drawer
        # by hand, so every selector past here is still exercised.
        chosen_name = guess["metadata"]["name"]
        pg.goto(f"{rc.URL}/reviews/proposals/{chosen_name}", wait_until="domcontentloaded")
        t.beat(5000, "the proposal")
        openb = pg.get_by_role("button", name="Open change request", exact=True)
        t.gate(openb.count() >= 1, "the proposal offers Open change request")
        t.glide(openb.first)
    else:
        # WAS "Each proposal tied to one of the day's failures." — far stronger than anything gated here.
        # The gate above is that the day's names are cited SOMEWHERE across the proposals; "each" claimed a
        # one-to-one tie that a real run does not produce. rr-20261006-0200's five were about snowplow RBAC
        # errors, a pod-sizing page, two autopilot prompts and a jq note; nothing tied them to a composition.
        # What IS true of every proposal, and gated: each carries its own evidence (31 of 31 on 057 have a
        # non-empty spec.evidence).
        t.gate(all(i["spec"].get("evidence") for i in items),
               f"every proposal of {run} cites its own evidence "
               f"({sum(1 for i in items if i['spec'].get('evidence'))} of {len(items)})")
        t.caption("Each proposal written from evidence the run recorded.")
        t_ask2 = time.time()
        t.ask(FOLLOWUP)
        # WHAT THIS GATE USED TO DEMAND, AND WHY IT NO LONGER DOES. It waited for the DRAWER, on the
        # grounds that portal-protocol's "Platform Review" prescribes navigate → runAction
        # review-proposal-open-pr open-dialog → prefillForm. Measured on 1.6.97, 2026-10-07 (ch6-b7,
        # failed at 966 s): Agentiko writes "Navigating to its proposal page to begin opening…", tags the
        # turn READ-ONLY, and stops, offering "Open change request drawer" as a SUGGESTION CHIP. Chips are
        # prompts that re-ask; they perform nothing. So the drawer never opens on Agentiko's turn and the
        # old gate could not pass. Opening a prefilled drawer mutates NOTHING — the write is Paolo's
        # confirm — so this is the rail over-applying read-only to a non-mutating action, filed separately.
        # The chapter now films what the product does, the same way ch5-B was re-cut: Agentiko names the
        # proposal and routes; the person opens it. The gate therefore asserts the HANDOFF, and the drawer
        # is opened below by Paolo, on camera.
        ok_sum, text = watch_turn(
            t, t_ask2,
            lambda s: PROPOSAL_RE.search(s or "") is not None,
            "summarising", max_s=SETTLE_MAX)
        with open(os.path.join(t.out, "rail-review.txt"), "w") as f:
            f.write(t.rail_text())
        answer = t.rail_text()
        # The storyboard's gate for beat 4: the answer cites BOTH of the day's compositions. It is the
        # agent's own prose over the model's own proposals, so it can legitimately fail — that is the
        # recorder refusing to film a chapter whose premise the review did not produce.
        t.gate(all(n.lower() in answer.lower() for n in DAY_NAMES),
               f"Agentiko's answer cites both compositions ({C4}, {C5}) — the rail is in rail-review.txt")
        t.waited(t_ask2, "Agentiko read the run and its proposals")
        t.gate(ok_sum,
               "Agentiko named the proposal to open, by its own p-<id> (the rail is in rail-review.txt). "
               "It does not open the drawer itself and the chapter no longer asks it to — but it must say "
               "WHICH proposal, or Paolo has nothing to act on and there is no handoff to film")
        t.caption("Agentiko names the proposal. Opening it is Paolo's.")

    # 5. The form, prefilled — opened by PAOLO, on the proposal's own page.
    #
    # NOT from the rail's chip. Take 10 (2026-10-07) clicked "Open change request drawer" and the
    # drawer never came: the rail's suggestions are PROMPTS, not actions — a chip re-asks Agentiko,
    # which narrates the navigation again and still opens nothing (autopilot#150). The chip click
    # itself landed; it simply cannot do this. The honest handoff is the one the product supports:
    # Agentiko names the proposal, Paolo goes to it and presses the page's own control.
    drawer = pg.locator(".ant-drawer").filter(has_text="Open a change request").last
    if not drawer.count():
        named = PROPOSAL_RE.search(t.rail_text() or "")
        t.gate(named is not None, "Agentiko named a proposal for Paolo to open")
        if f"/reviews/proposals/{named.group(0)}" not in pg.url:
            pg.goto(f"{rc.URL}/reviews/proposals/{named.group(0)}", wait_until="domcontentloaded")
            t.beat(2500, "Paolo opens the proposal Agentiko named")
        opener = pg.get_by_role("button", name=re.compile(r"^Open change request$", re.I)).first
        t.gate(t.wait_for(lambda: opener.count() >= 1, 30),
               "the proposal page offers its own Open change request control to Paolo")
        t.glide(opener)
        t.beat(1500, "Paolo opens it")
    t.gate(t.wait_for(lambda: drawer.count() >= 1 and drawer.is_visible(), 60),
           "the change-request drawer is open (Open a change request)")
    t.beat(2500, "the drawer")
    dtext = drawer.inner_text()
    print("  DRAWER:", dtext[:600].replace("\n", " | "))
    t.gate("the repository is not created if it does not exist" in dtext,
           "the drawer says what the publish chain does and does not do")
    # WHICH proposal was actually opened — read out of the URL, never assumed from the recorder's guess.
    m = re.search(r"/reviews/proposals/([^/?#]+)", pg.url)
    t.gate(m is not None, f"the drawer is open on a proposal's page (url is {pg.url})")
    chosen_name = m.group(1)
    chosen = proposal(chosen_name)
    print(f"  CHOSEN: {chosen_name} [{chosen['spec'].get('kind')}] {chosen['spec'].get('title','')!r} "
          f"target={(chosen['spec'].get('target') or {}).get('repo')} cites={cites(chosen, DAY_NAMES)}")
    if not A.dry_run and chosen_name != guess["metadata"]["name"]:
        print(f"  (Agentiko chose {chosen_name}; the recorder would have guessed {guess['metadata']['name']})")
    # THE CHAPTER'S OWN ASK, gated. ASK and FOLLOWUP both say "open a change request for the <bp>
    # blueprint", on camera and in Paolo's own words. If the proposal Agentiko opened is about something
    # else, the retype below still forces the repository to the blueprint's — and what the take then shows
    # is the model's file for another repository being committed into the blueprint's, under an ask the
    # recording says was satisfied. So a real take requires the proposal to be the blueprint's. A dry run
    # walks on, because its job is to exercise every selector past here; it prints what it settled for.
    tgt_repo = (chosen["spec"].get("target") or {}).get("repo")
    # WHAT THE PROPOSAL IS ABOUT, not only where it would land. These are different properties and until
    # 2026-10-07 only the second was gated, which is the same hole chapter 5's preflight had: it required a
    # root cause and never that the root cause named its subject. Harmless with one failing composition,
    # live with several. Measured on 057 the moment a second site was failing — four proposals resolved to
    # a blueprint repository and they were about three different findings:
    #   p-3b63bf6026436fa2  blueprint-meetup-site/probe-path-http-404            cites devday-napoli, devday-rome
    #   p-94d239303265d13e  blueprint-meetup-site/probe-path-404-crashloop       cites devday-napoli, devday-rome
    #   p-4260f5da7e442b73  blueprint-meetup-site/cannot-observe-external-resource  cites cloud-meetup-turin
    # Every one of them passes a repository-only gate. Two are about SPENT fixtures (napoli and rome, not
    # the firenze this take's turn 2 names), and the third is about the VM observation rather than either of
    # the day's failures. Any of the three would have been filmed as "the change request this review
    # proposed for today's failures" while the Evidence card on screen named a composition the ask never
    # mentioned. So the chosen proposal must cite one of THIS day's names.
    # ONE, not both: a proposal is about a single finding, and no proposal on 057 has ever cited both of a
    # day's compositions. Requiring both would reject every honest candidate — see the note in rec_ch6.py,
    # where that mistake was made in the opposite direction.
    chosen_cites = cites(chosen, DAY_NAMES)
    if A.dry_run:
        print(f"  DRY RUN: chosen cites {chosen_cites or 'none of the day'} — not gating that here")
    else:
        t.gate(chosen_cites,
               f"the proposal Agentiko opened is about one of the day's failures — it cites "
               f"{chosen_cites} of ({C4}, {C5}). A proposal that resolves to {WANT_REPO} but is about "
               f"another finding would film a change request the ask never asked for")
    if A.dry_run:
        print(f"  DRY RUN: the proposal targets {tgt_repo}, not {WANT_REPO} — not gating that here")
    else:
        t.gate(tgt_repo == WANT_REPO,
               f"the proposal Agentiko opened is the blueprint's own ({WANT_REPO}; it is {tgt_repo}). The "
               f"ask was for the {BP} blueprint — if the review proposed no change to it, there is no "
               f"chapter 6 to film. That is the review's output, not a selector fault, and the agreed "
               f"response is to run the review again; see the KINDS line, since Alert and Prompt can "
               f"never aim at a blueprint")
    repo_in, file_in = drawer.locator("input#repository").first, drawer.locator("input#file").first
    t.gate(repo_in.count() == 1 and file_in.count() == 1, "the form asks for a repository and a file")
    t.gate(repo_in.input_value().strip() and file_in.input_value().strip(),
           f"the form arrives prefilled ({repo_in.input_value()} · {file_in.input_value()})")
    # WHO FILLED IT, read before anything here types into it. The PRODUCT prefills both fields from the
    # proposal's own spec.target, through review-open-pr-form's initialValues — that is not Agentiko's
    # doing, and the owner has NOT settled whether Agentiko deserves credit for a form that merely arrives
    # prefilled. So the recorder does not narrate the question: it compares the live values against
    # spec.target and captions whichever is true. Anything other than spec.target got there because
    # Agentiko's prefillForm put it there, since nothing else has touched the form yet.
    seeded = ((chosen["spec"].get("target") or {}).get("repo") or "",
              (chosen["spec"].get("target") or {}).get("path") or "")
    live = (repo_in.input_value(), file_in.input_value())
    agentiko_filled = live != seeded
    print(f"  PREFILL: spec.target {seeded[0]} · {seeded[1]}")
    print(f"  LIVE:    {live[0]} · {live[1]}  -> "
          + ("Agentiko changed the form" if agentiko_filled else "the proposal's own target, untouched"))
    if repo_in.input_value() != WANT_REPO:
        # The field's own help text invites this: "Proposed by the model. Correct it if the change
        # belongs elsewhere." The repository is a person's call, not the model's.
        t.caption(f"The repository proposed was {repo_in.input_value()}. Paolo settles it: {WANT_REPO}.")
        t.type_slow(repo_in, WANT_REPO, delay=45)
        t.beat(1500, "repository corrected")
    t.gate(repo_in.input_value() == WANT_REPO, f"the change request targets {WANT_REPO}")
    print(f"  FORM: {repo_in.input_value()} · {file_in.input_value()}")
    # WAS "Agentiko fills the form. Paolo submits it." — which credited Agentiko for the product's own
    # prefill, and contradicted the caption three seconds earlier that had just said Paolo settled the
    # repository himself. Each branch below is backed by the comparison above.
    if agentiko_filled:
        t.gate(live != seeded, f"Agentiko changed the form from the proposal's target ({seeded[0]} -> {live[0]})")
        t.caption("Agentiko corrected the form. Paolo submits it.")
    else:
        t.gate(live == seeded, "the form arrived as the proposal's own target, and Agentiko did not change it")
        t.caption("The proposal filled the form. Paolo settles it, and submits.")
    t.beat(4000, "the form, readable")

    # 6. Paolo submits. Two writes, one gate: the publish claim and the proposal's own decision.
    submit = drawer.get_by_role("button", name="Open change request", exact=True)
    t.gate(submit.count() >= 1, "the drawer's own submit is there")
    t.glide(submit.first)
    dlg, ok = blast_radius(t)
    print("  CONFIRM:", dlg.inner_text()[:500].replace("\n", " | "))
    # BACKING FOR "Agentiko never submits". The product's reason is mayAgentDispatch refusing a form's
    # submit outright, which is a claim about the code; what this recording can show is that the write had
    # not already happened before Paolo pressed. So: no review claim for this proposal exists yet. If
    # Agentiko had submitted, the claim would be on the cluster and this goes RED — which is the finding,
    # not a frame to shoot around.
    claim = "review-" + chosen_name.removeprefix("p-")
    pre = {b["metadata"]["name"] for b in k_items("builderpublishes")}
    t.gate(claim not in pre,
           f"nothing had submitted this form before Paolo's press — no {claim} on the cluster "
           f"({len(pre)} claims, none of them this one)")
    t.caption("Agentiko never submits. This press is Paolo's.")
    t.beat(3500, "blast radius")
    t.glide(ok, click=False)
    t.mark("armed")
    if A.dry_run:
        t.beat(2500, "DRY RUN — stopped before the confirm")
        print("  ■ stopped before the change request's confirm (--dry-run); rc.run declines it")
        return
    t.caption("Confirmed. Krateo commits the file to a branch and opens the pull request.")
    t_press = time.time()        # the pull-request gate below only counts a PR opened after this press
    ok.click()
    t.mark("confirmed")
    t.beat(2000, "confirmed")

    # claim was computed before the press, for the gate that nothing had submitted yet. Its name is the
    # proposal's, verified live in the drawer's own "Created as" line (BuilderPublish
    # review-1628173037466125 for p-1628173037466125, read on 057 2026-10-06).
    t.gate(t.wait_for(lambda: any(b["metadata"]["name"] == claim and b["spec"].get("builder") == "review"
                                  for b in k_items("builderpublishes")), 120, 3000),
           f"the claim {claim} is on the cluster with builder=review (kubectl get builderpublishes)")
    t.gate(t.wait_for(lambda: rc.kget("-n", NS, "get", "proposals.review.krateo.io", chosen_name,
                                      "-o", "jsonpath={.spec.decision.phase}").strip() == "PrOpen", 120, 3000),
           f"the proposal's decision is PrOpen (kubectl get proposal {chosen_name})")
    # ORDER MATTERS, and it killed take b11 on 7 Oct. This load has to come AFTER the PrOpen gate, not
    # before it: the Decision row is `listies`-class content on a page snowplow issues no refresh key for,
    # so a load that lands while the proposal is still Pending freezes that text for good and the DOM gate
    # below then waits 120 s for a string the page can never fetch again. The kubectl gate first means the
    # one load is guaranteed to mount a page that already says PrOpen.
    pg.reload(wait_until="domcontentloaded")
    t.beat(5000, "the proposal, reloaded")
    # UNVERIFIED ON SCREEN: this string is restaction.review-proposal's own jq ("Change request opened ("
    # + $claimName + ")"), read off the cluster — but 057 has 0 Decided proposals, so nobody has ever
    # seen it rendered. If it fails, read the Decision row off the page and fix this line; do not drop it.
    decided = pg.get_by_text(re.compile(rf"Change request opened \({re.escape(claim)}\)"))
    t.gate(t.wait_for(lambda: decided.count() >= 1, 120, 5000),
           f"the page says the change request is open ({claim}) — UNVERIFIED selector, see the comment")
    print("  DECISION:", decided.first.inner_text()[:200])
    # BACKING FOR "…commits the file to a branch and opens the pull request". See review_pr_since: the
    # claim and PrOpen both look like success even when the publish chain pushed nothing. Marked as a wait
    # so CUT_WAIT shortens it in the mp4.
    t_pr = time.time()
    pr = review_pr_since(WANT_REPO, t_press)
    while pr is None and time.time() - t_pr < 300:
        t.beat(10000, "waiting for the publish chain to open the pull request")
        pr = review_pr_since(WANT_REPO, t_press)
    t.marks.setdefault("waits", []).append((t_pr, time.time()))
    t.gate(pr, f"the publish chain opened a pull request on {WANT_REPO} (gh api repos/{WANT_REPO}/pulls)")
    print(f"  PR: {WANT_REPO}#{pr['number']} {pr['title']!r} on branch {pr['head']['ref']}")
    t.glide(decided.first, click=False)
    t.caption("A reviewed change, opened from a review.")
    t.beat(4500, "PR open")
    # WAS "Agentiko read the day and filled the form." — the second half is the unsettled question again,
    # and it is already answered on screen by whichever of the two form captions ran. The closing card
    # keeps only what every gate in this take has proved: Agentiko read, and both writes were Paolo's
    # presses through the product's own confirms.
    t.caption("Agentiko read the day. Every write today went through a person's confirm.")
    t.beat(4500, "closing card")
    t.mark("end")



# -- readiness, before the browser opens -------------------------------------------------------------
# A BARE RUN OF THIS FILE IS A TAKE. It presses Run review now, creates a Job from the CronJob, and
# submits a change request through two real confirms. There is no way to "just check readiness" by
# invoking the recorder, so every check that does not need a browser lives here and PREFLIGHT_ONLY=1
# stops before one opens — the guard rec_ch5_v2.py added on 2026-10-06, after a readiness check performed
# its chapter's repair and spent a fixture that costs a GCP VM and a 15-minute alert interval to rebuild.
# A failure here aborts before the browser in a real run too, which is the point: the day's evidence is
# the chapter's premise, and finding it missing at beat 3 has already cost a review run and the wait.
DEMO_NS = os.environ.get("DEMO_NS", "demo-system")   # where chapters 4 and 5 leave their compositions


def _soft(fn, default=None):
    """A read that is allowed to fail. A missing CRD is an ANSWER here, not a crash — rc.kget raises
    SystemExit on a non-zero kubectl, which would abort the report instead of printing the line."""
    try:
        return fn()
    except BaseException:                                        # noqa: BLE001
        return default


def preflight_ch6():
    """Print what the chapter needs and whether it is there. Returns the list of failed checks."""
    fails, notes = [], []

    def check(ok, label, detail=""):
        print(f"  {'OK  ' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""), flush=True)
        if not ok:
            fails.append(f"{label} ({detail})" if detail else label)
        return ok

    def note(label, detail=""):
        print(f"  ··   {label}" + (f" — {detail}" if detail else ""), flush=True)
        notes.append(label)

    print(f"PREFLIGHT {TRACK}: blueprint {OWNER}/{BP}, the day's failures {C4} and {C5}, "
          f"review in {NS}, compositions in {DEMO_NS}")

    # 1. The review's own API. Without these the page is an empty state, not a chapter.
    served = _soft(lambda: rc.kget("get", "crd", "proposals.review.krateo.io",
                                   "reviewruns.review.krateo.io", "-o", "name"), "") or ""
    check(served.count("review.krateo.io") >= 2, "the review's two CRDs are served",
          " ".join(served.split()) or "NOT FOUND")

    # 2. The component that writes them.
    cd = _soft(lambda: json.loads(rc.kget("-n", NS, "get", "compositiondefinition", CRONJOB, "-o", "json")), {}) or {}
    conds = {c["type"]: c["status"] for c in ((cd.get("status") or {}).get("conditions") or [])}
    check(conds.get("Ready") == "True" and conds.get("Synced") == "True",
          f"the {CRONJOB} CompositionDefinition is healthy", str(conds or "NOT FOUND"))

    # 3. The CronJob the chapter borrows a Job from, and the 02:00 a caption names.
    cj = _soft(lambda: json.loads(rc.kget("-n", NS, "get", "cronjob", CRONJOB, "-o", "json")), {}) or {}
    sp = cj.get("spec") or {}
    check(sp.get("schedule") == "0 2 * * *" and not sp.get("suspend"),
          "the nightly review's CronJob is schedulable and set for 02:00",
          f"schedule={sp.get('schedule')!r} suspend={sp.get('suspend')}")

    # 4. THE CHAPTER'S PREMISE. Chapters 4 and 5 must have left their compositions behind, or the review
    #    has nothing of the day to read and every gate that names them goes RED. The Kind comes from the
    #    blueprint's own CompositionDefinition, and the SINGULAR Kind is used as the resource because
    #    kubectl resolves it — pluralising EventSite/MeetupSite by hand is a guess that does not need
    #    making.
    bpcd = _soft(lambda: json.loads(rc.kget("-n", DEMO_NS, "get", "compositiondefinition", BP, "-o", "json")), {}) or {}
    kind = ((bpcd.get("status") or {}).get("kind") or "")
    bpconds = {c["type"]: c["status"] for c in ((bpcd.get("status") or {}).get("conditions") or [])}
    check(bool(kind) and bpconds.get("Ready") == "True",
          f"the {BP} blueprint serves a kind", f"{kind or 'NO KIND'} {bpconds or ''}"
          + f" chart {(bpcd.get('spec') or {}).get('chart', {}).get('version')}")
    if kind:
        res = f"{kind.lower()}.composition.krateo.io"
        live = _soft(lambda: json.loads(rc.kget("-n", DEMO_NS, "get", res, "-o", "json")), {}) or {}
        by_name = {i["metadata"]["name"]: i for i in (live.get("items") or [])}
        for who, name in (("chapter 4's refused order", C4), ("chapter 5's incident", C5)):
            it = by_name.get(name)
            if it is None:
                check(False, f"{who} exists as a composition ({name})",
                      f"no {kind} named {name} in {DEMO_NS}; that chapter has not been filmed on this track")
            else:
                c = {x["type"]: x["status"] for x in ((it.get("status") or {}).get("conditions") or [])}
                check(True, f"{who} exists as a composition ({name})", f"{it.get('apiVersion')} {c}")
    else:
        check(False, f"the day's compositions could be looked up", "no Kind to look them up by")

    # 5. The publish target. review-open-pr-form submits with repository.create false, so the repository
    #    must already exist or the chain commits nothing and the pull-request gate goes RED after the write.
    repo = f"{OWNER}/{BP}"
    got = _soft(lambda: subprocess.run(["gh", "api", f"repos/{repo}", "--jq", ".full_name"],
                                       capture_output=True, text=True, timeout=30).stdout.strip(), "")
    check((got or "").lower() == repo.lower(), f"the publish target {repo} exists on GitHub",
          got or "NOT FOUND (repository.create is false, so the chain would commit nothing)")

    # 6. INFORMATIONAL, never a gate: the state of the blueprint-target lottery. The take presses Run
    #    review now and gets a NEW run, so what the existing proposals aim at does not decide anything —
    #    but the kind distribution is the odds, and it is free to read here. targets.py destination()
    #    resolves config.targets[kind] first, and TARGET_DESTINATIONS maps Alert -> observability
    #    unconditionally; branch 3 excludes Prompt. Only Widget, Policy and Documentation can reach a
    #    blueprint at all.
    props = _soft(lambda: k_items("proposals.review.krateo.io"), []) or []
    kinds = Counter(p["spec"].get("kind") or "—" for p in props)
    eligible = sum(v for k, v in kinds.items() if k in ("Widget", "Policy", "Documentation"))
    aimed = [p for p in props if (p["spec"].get("target") or {}).get("repo") == repo]
    note(f"{len(props)} proposals on the cluster", ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())))
    note(f"kind-eligible for a blueprint target: {eligible} of {len(props)}",
         "Alert and Prompt structurally cannot — the take's own run is what matters, not these")
    note(f"already aimed at {repo}: {len(aimed)}",
         "the take creates a new run; this is the odds, not a gate")
    cited = sorted({n for p in props for n in cites(p, DAY_NAMES)})
    note(f"existing proposals citing the day: {cited or 'none'}",
         "runs older than the fixtures cannot cite them; the take's own run is read after they exist")
    runs = _soft(lambda: k_items("reviewruns.review.krateo.io"), []) or []
    done = [r for r in runs if ((r.get("status") or {}).get("phase")) == "Completed"]
    note(f"{len(runs)} runs, {len(done)} Completed",
         f"newest Completed {sorted(r['metadata']['name'] for r in done)[-1] if done else '—'}")
    return fails


_fails = preflight_ch6()
if _fails:
    raise SystemExit("PREFLIGHT FAILED: " + "; ".join(_fails)
                     + "\nThe browser was not opened and nothing was written.")
print("PREFLIGHT: every check above passed.")
if os.environ.get("PREFLIGHT_ONLY"):
    print("PREFLIGHT ONLY: the take was not started, no browser opened, nothing written.")
    raise SystemExit(0)


rc.run(A.out, take, "ch6-agentiko.mp4", cut_waits_default=True, persona="paolo")
