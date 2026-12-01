"""Chapter 6 by hand (Paolo): the day's review turns its two failures into one change request.

17:30. Chapters 4 and 5 of this track were filmed earlier today: spring-summit's order was refused for a
CPU request larger than its limit, and devday-milan's /healthz probe put its pod in a restart loop. Paolo
does not wait for the 02:00 CronJob. He runs the review now, reads what it proposes from the day's own
evidence, and opens a change request against the blueprint.

THE REVIEW IS NOT SCRIPTED, and this recorder must not pretend otherwise. nightly-review's model writes
its own proposals from whatever the 24-hour window really holds. So the gates here assert that proposals
EXIST and that they CITE the day's real failures by name — never that a proposal says any particular
thing. If the review writes nothing about the day, the gate fails and there is no take: that is the
recorder working, and what to do about it is the owner's call, not something to film around.

SELECTORS, all read off 057 on 2026-10-06 (frontend 1.6.96 and then 1.6.97 — 057 rolled at 22:49 UTC
mid-rehearsal and every selector below passed unchanged on both — portal 1.8.67, nightly-review 0.1.30) from
the portal's own widget CRs and from the live DOM as paolo, and RE-REHEARSED there the same day against
the 26 real proposals and 30 real runs. Every selector below resolved in a browser, the change-request
drawer's included (see THE DRAWER), except the two gates that need chapters 4 and 5.

  Three facts the rehearsal established that the selectors depend on:
   · THE RUNS TABLE IS MOUNTED LAZILY. Re-measured 2026-10-06 on 1.6.97, correcting what this block used
     to claim: on FIRST LOAD `.ant-table` counts 1 and `.ant-table-row` 20 — the runs table does not
     exist until Runs has been clicked once. After that it stays, `.ant-table` is 2 and `.ant-table-row`
     is 35. Nor is it antd's pane mechanism keeping it: `.ant-tabs-tabpane` is 0 in every state, and the
     inactive table is collapsed to height 0 (ant-table, ant-spin-container, ant-tabs-content-active and
     ant-tabs-body-holder all h=0, all display:block). The inner pair ("Open N", "Decided N") LEAVES the
     DOM while Runs is the active outer tab: get_by_role("tab") returns 2 then, 4 when Proposals is in
     front. So nothing here may read a count off `.ant-table-row`; every row is reached by a text filter
     SCOPED TO ITS OWN TABLE (see table_with — an unscoped filter can resolve into the other one), and
     the tab in front is told by aria-selected, which antd does set.
     One side effect: `inner_text()` returns textContent for a hidden row, so the hidden table's headers
     read sentence-case ("Proposal", "Sources not read") while the visible ones read "PROPOSAL" and
     "SOURCES NOT READ" — the uppercase is a CSS text-transform on a child of the th, and the th's own
     computed text-transform is none. Every header match in this file is therefore case-insensitive.
   · the PROPOSAL column is not truncated IN THE DATA, and is clipped IN THE PIXELS. No jq cut, the full
     title is in the DOM (minWidth 300, ellipsis: null in tables/platform-proposals) and a full-title
     filter resolves to exactly one row — checked against three distinct titles, one of them 61
     characters. But the cell computes text-overflow: ellipsis at clientWidth 404px, and 8 of the 20 rows
     on page one are VISUALLY clipped (worst: scrollWidth 486 for an 85-character title). Safe for every
     selector here; a narration that promises the viewer a readable full title would be wrong, and none
     of this file's captions does. The incidents list is the opposite case; see ch5.
   · the two tables paginate DIFFERENTLY — platform-proposals at defaultPageSize 20, reviews-runs-table
     at 15 — PAGE SIZES, not counts: the cluster held 31 proposals and 31 runs on 2026-10-06, the
     proposals over 2 pages and the runs over 3. Runs really are newest first.
     PROPOSALS ARE NOT: platform-proposals groups by subject and reverses, and every proposal of one run
     shares a creationTimestamp to the second, so the tie collapses to reverse-alphabetical by subject.
     A proposal just written is therefore not necessarily row 1 of its own run's five, though the run as
     a whole does lead the table — its proposals are the newest on the cluster, so each group they head
     sorts ahead of every group headed by an older one. That is what the "today's run first" caption
     claims, and what its gate measures off the rendered rows. The plain text filters are safe for a
     different reason again — page one holds 20, and the newest run's subject groups sort to the front.

  /reviews  PageHeader "Platform review", counter "(N open)" — one heading, rendered as
            "Platform review(20 open)" with no space — paragraph "Last run <rr> · <phase> · <when>",
            seen verbatim as "Last run rr-20261005-0200 · Completed · 2026-10-05 02:00 UTC"
            button "Run review now" (buttons/reviews-run-now, icon fa-play) — it POSTs a Job
            nightly-review-manual-<epoch> built from the CronJob's own jobTemplate, owner CronJob
            nightly-review, annotation cronjob.kubernetes.io/instantiate=manual. POST, so it passes the
            one HITL gate (useHandleActions): modal "Confirm write" / button "Confirm create".
            tabs "Proposals" · "Runs"; inside Proposals, tabs "Open N" · "Decided N"
            tables/platform-proposals columns PROPOSAL · SUBJECT · KIND · EVIDENCE SOURCES · CHECKS ·
            STATUS · SUPERSEDED · PROPOSED · PROPOSED TARGET, rowNavigateTo /reviews/proposals/{name},
            newest first (the RESTAction sorts and reverses; the caption only repeats that)
            tables/reviews-runs-table columns RUN · PHASE · STARTED · TOOK · RESULT · SOURCES NOT READ
  /reviews/proposals/{name}
            cards "Why" · "Evidence" · "Proposal" (left, lg 12) and "Change" (right, lg 12)
            buttons "Run <rr>", "Ask Autopilot", "Reject", "Open change request"
            "Open change request" opens a Drawer titled "Open a change request" holding
            forms/review-open-pr-form: inputs #file ("File") and #repository ("Repository", help
            "Proposed by the model. Correct it if the change belongs elsewhere."), submit labelled
            "Open change request". Submitting runs TWO ops — POST BuilderPublish (spec.builder "review",
            repository.create false) and PATCH the Proposal spec.decision.phase=PrOpen — so its gate is
            the SET confirm: "Confirm 2 writes".

THE DRAWER was opened and read in a browser on 2026-10-06 (paolo, proposal p-3c3928534e940d42, frontend
1.6.97) and closed with Escape — never submitted. Opening it is a UI gesture, not a mutation; see the
first bullet. Afterwards krateo-system still held only its 8 pre-existing BuilderPublish claims (no
review-* among them) and the proposal's spec.decision was still null. All four of this recorder's drawer
gates resolved:
  · the drawer filter — exactly one .ant-drawer, .ant-drawer-title "Open a change request"
  · input#repository and input#file — both real, one each. Those IDs are the Form widget's, not the CR's,
    so the live DOM was the only honest source for them.
  · the help-text gate — matched verbatim
  · repo_in.input_value() == the proposal's spec.target.repo

  THE FORM ARRIVES PREFILLED, with the proposal's own target: repository "krateo-platformops/frontend",
  file "docs/page-pod-sizing.yaml" — exactly spec.target.repo and spec.target.path, which is what
  review-open-pr-form's initialValues template feeds it. So the retype branch below ("The model proposed
  X. Paolo settles it: Y.") runs against a real value, not an empty box, and the file gate has something
  to assert. Two things to know about that prefill:
   · it is the NIGHTLY REVIEW's model that filled it, through the proposal's spec.target and the form's
     initialValues — there is no Autopilot or Agentiko in this path at all. The storyboard's beat 5
     ("Agentiko fills the form. Paolo submits it.") is right that a model filled it and wrong about which
     one; nothing on screen credits Agentiko, and the help text says "Proposed by the model."
   · the asymmetry: Paolo retypes the REPOSITORY and the form keeps the MODEL's FILE path, so a corrected
     repository ships the file at whatever path the model chose for the old one. The product makes the
     repository a person's call and says nothing about the file; nothing here changes that, but a take
     that corrects one and not the other should know it is doing so.

  The drawer's own controls are, in order: "Reset", "Open change request" (the submit — NOT clicked) and
  an icon button with aria-label "Close". The two form items render FILE FIRST, then REPOSITORY —
  alphabetical, as every schema-driven form here orders them — and each field's help text sits INSIDE
  .ant-form-item-label ("File *\nPath of the file in that repository.", "Repository *\nProposed by the
  model. Correct it if the change belongs elsewhere."), not in .ant-form-item-explain, which is empty.

  The facts block confirms the claim name IN THE DOM, not only from jq: "Created as BuilderPublish
  review-3c3928534e940d42 · builder: review · repository.create: false", beside the branch and "Pull
  request title review: <the proposal's title>".
  THE BRANCH IS review/<kind lower-cased>-<first 12 of the id>, NOT a fixed review/widget- prefix. That
  older sample read "review/widget-3c3928534e94" only because that proposal's kind was Widget; measured
  2026-10-06, an Alert gave "review/alert-56d4a39ae9d4" and a Prompt "review/prompt-162817303746". The
  kind is the model's to choose, so review_pr_since matches the review/ prefix alone and never the kind.

  ONE THING ON CAMERA THAT THE STORYBOARD DOES NOT ACCOUNT FOR: this proposal's drawer also carried the
  review-proposal-kind alert (mounted whenever .kindAlert is non-empty), reading "Kind not served — The
  change is a templates.krateo.io/v1alpha1 Page. This cluster serves no such kind, so applying the file
  here would fail. The pull request can still be opened for a reviewer to rework." The same check shows in
  the proposals table's CHECKS column ("Kind not served" / "Kind check n/a"). A blueprint chart file is not
  a served kind either, so expect this banner in the take. Nothing here gates it — it is true, and it is
  the product being honest — but it is a sentence the narration should not be surprised by.

  What is still read rather than pressed is only what the SUBMIT would do:
  • review-proposal-open-pr is a PURE openDrawer button — one action, type openDrawer, id open-dialog,
    resourceRefId review-open-pr, title "Open a change request". No rest action, no ops: clicking it
    writes nothing at all.
  • review-open-pr mounts paragraphs/review-open-pr-intro, descriptions/review-open-pr-facts,
    (conditionally) alerts/review-proposal-kind, then forms/review-open-pr-form.
  • review-open-pr-intro's text is, verbatim: "The platform's publish chain commits this file to a new
    branch and opens a pull request. Nothing is applied, the portal holds no merge authority, and the
    repository is not created if it does not exist: the change lands only if someone merges it there."
    — which is where the drawer gate's substring comes from, word for word.
  • review-open-pr-form's schema has exactly two properties: `repository` (title "Repository",
    description "Proposed by the model. Correct it if the change belongs elsewhere.", pattern
    ^[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9][A-Za-z0-9._-]*$) and `file` (title "File", description
    "Path of the file in that repository.", pattern ^[^/].*[^/]$), both required.
    buttonConfig.primary.label is "Open change request". submitActionId is open-pr, whose ops are
    [create-builder-publish POST, decide-pr-open PATCH proposals/<name>] — hence "Confirm 2 writes",
    by the same runRestOps → runRestSet → buildBlastRadiusSet(count: ops.length) chain as ch5's Apply.
  • the claim name is the RESTAction's, not the form's: `def rv_claim: "review-" +
    ((.metadata.name // "") | ltrimstr("p-"))`, defined identically in platform-reviews,
    review-proposal and review-run. jq's ltrimstr strips at most one occurrence and so does Python's
    str.removeprefix, so the claim this recorder computes is byte-identical to the portal's. The
    decided line is "Change request opened (" + claimName + ")", which is what step 6 waits for.

NOT VERIFIABLE TODAY, marked at each use and gated so a rehearsal fails loudly:
  • the day's evidence. Chapters 4 and 5 have not been filmed, so no spring-summit refusal and no
    devday-milan incident exist on 057 yet. Every gate that names them is written against C4/C5 below.
  • WHICH proposal is the blueprint one, and what it says. Unknowable by design. The recorder picks the
    proposal from THIS run that targets krateo-blueprints/<bp>, falling back to the one citing the most
    of the day's names, then to the newest, and prints which rule won and why.
    Rehearsed against what is really there: 26 proposals from 5 runs (of 30 runs — 12 Completed, 9
    Failed, 9 PartiallyCompleted), kinds 11 Alert / 11 Prompt / 3 Widget / 1 Documentation, and NOT ONE
    targeting krateo-blueprints. Every target is krateo-platformops/{frontend,portal,observability} or
    krateo-agentiko/{autopilot,frontend-agent,incident-agent,snowplow-agent,clickstack-agent}. So the
    preferred branch has never fired on this cluster, and on rr-20261005-0200 the pick degraded to the
    newest of 6 — correctly, and now it says so.
  • Proposal.spec.kind has no "Blueprint" value on 057 (enum: Alert, Widget, Prompt, Policy,
    Documentation), so the blueprint proposal will carry some other kind. Nothing here asserts a kind.
    Every live proposal's spec.decision is unset, so "Decided 0" is the honest reading of today's
    cluster and Decided has never been seen populated.

CHANGED 2026-10-06, after rehearsing both tracks on 1.6.97 and auditing every caption against a gate:
  · pick_proposal(require_target=True) on a real take. "The change: the blueprint itself" and the closing
    card's "The blueprint's change request is open" are claims about the proposal's target. With the old
    fallback the pick degraded to whatever was newest — measured: krateo-platformops/observability, an
    alert template — the recorder then retyped the repository to the blueprint's and kept the model's own
    file path, so the take would have committed charts/krateo-observability/templates/
    snowplow-rbac-authorization-denied.yaml into krateo-blueprints/event-site while the caption called it
    the blueprint's own change. A dry run keeps the fallback and says so on stdout.
  · a pull-request gate (review_pr_since). Neither the BuilderPublish claim nor spec.decision.phase=PrOpen
    proves a pull request exists — the portal PATCHes PrOpen in the SAME set as the POST, before the
    publish chain has pushed anything, so a chain that failed leaves both looking like success.
  · a gate for "today's run first", measured off the rendered rows, plus the reason it must NOT be
    strengthened to "all of this run's rows above all older rows" (a shared subject group legitimately
    puts an older row between two of this run's). Measured 2026-10-06: this run's topmost row y=401, 15
    older rows also on page one, their topmost y=590.
  · a gate for the sources caption, off status.evidence's keys and coverage.sourcesFailed. The caption
    dropped "whole" because coverage.complete was false on rr-20261006-0200 — 228,148 characters of
    kagent-sessions were cut for size.

Usage: python3 rec_ch6.py OUT_DIR [--dry-run]
       (env NO_VIDEO=1, CAPTIONS=off, HEADED=1, THEME, VIEWPORT, BP, OWNER, C4, C5, FRONTEND)

--dry-run rehearses every selector WITHOUT writing: it starts no review (it reads the newest Completed
run already on the cluster instead), and it walks the change-request drawer up to its "Confirm 2 writes"
gate, hovers the button and stops — rc.run declines it off camera, so nothing is written. A dry run is
never a take: it relaxes the two gates that need the day's evidence and says so on stdout.
"""
import argparse
import calendar
from collections import Counter
import json
import os
import re
import subprocess
import sys
import time

import rec_common as rc

p = argparse.ArgumentParser()
p.add_argument("out", nargs="?", default="ch6-take", help="output directory")
p.add_argument("--dry-run", action="store_true",
               help="rehearse read-only: start no review, stop at the change request's confirm")
A = p.parse_args()
os.makedirs(A.out, exist_ok=True)

# 1.6.97: 057 rolled 1.6.96 -> 1.6.97 at 22:49 UTC on 2026-10-05, mid-rehearsal. Every selector
# in this file was re-run against 1.6.97 the same evening and passed unchanged.
FRONTEND = os.environ.get("FRONTEND", "1.8.0")
OWNER = os.environ.get("OWNER", "krateo-blueprints")
BP = os.environ.get("BP", "event-site")            # chapter 2's blueprint repository
C4 = os.environ.get("C4", "spring-summit")         # chapter 4's refused order
C5 = os.environ.get("C5", "devday-milan")          # chapter 5's incident
NS = os.environ.get("NAMESPACE", "krateo-system")  # where the review's CRs and its CronJob live
CRONJOB = os.environ.get("CRONJOB", "nightly-review")
DAY_NAMES = (C4, C5)
TRACK = "ch6-A (by hand)"
# A review run takes minutes, not seconds: the twelve Completed runs on 057 took between 46 s and
# 7 m 18 s. Allow 20 minutes (the Job's own deadline is 3600 s) and caption the real time.
RUN_MAX_S = int(os.environ.get("RUN_MAX_S", "1200"))

rc.preflight_build(expect_frontend=FRONTEND, persona="paolo")


# -- the cluster, read-only -------------------------------------------------------------------------
def k_items(resource, *extra):
    out = rc.kget("-n", NS, "get", resource, "-o", "json", *extra)
    return json.loads(out).get("items", [])


def job_names():
    """Every Job in NS owned by the nightly-review CronJob, by name. Read-only."""
    return {j["metadata"]["name"] for j in k_items("jobs")
            if any(o.get("kind") == "CronJob" and o.get("name") == CRONJOB
                   for o in j["metadata"].get("ownerReferences", []))}


def run_names():
    return {r["metadata"]["name"] for r in k_items("reviewruns.review.krateo.io")}


def run_phase(name):
    runs = {r["metadata"]["name"]: r for r in k_items("reviewruns.review.krateo.io")}
    return (runs.get(name, {}).get("status", {}) or {}).get("phase", "")


def run_status(name):
    runs = {r["metadata"]["name"]: r for r in k_items("reviewruns.review.krateo.io")}
    return runs.get(name, {}).get("status", {}) or {}


def review_pr_since(repo, since_epoch):
    """The review's own pull request on `repo`, opened at or after `since_epoch` — or None. Read-only.

    THIS IS THE ONLY HONEST INSTRUMENT for the caption "…commits the file to a branch and opens the pull
    request", and for the closing card's "The blueprint's change request is open". Neither of the two
    things the recorder already checks proves a pull request exists:
      · the BuilderPublish claim is the REQUEST, not the result — the git writes are its LocalResources'
        job and can fail (git-provider has wedged before);
      · spec.decision.phase=PrOpen is weaker still, because the portal PATCHes it in the SAME set as the
        POST (ops: [create-builder-publish, decide-pr-open]), so it is written before the chain has
        pushed anything. A chain that failed leaves both of those looking exactly like success.
    Matched on the branch prefix the product itself prints in the confirm dialog, read on 057 2026-10-06:
    "Open a change request to krateo-blueprints/event-site on review/alert-56d4a39ae9d4" for an Alert
    proposal, "review/prompt-162817303746" for a Prompt one. So the prefix is review/ and the rest is the
    proposal's kind and id — never hardcoded here, because the kind is the model's to choose."""
    r = subprocess.run(["gh", "api", f"repos/{repo}/pulls", "-X", "GET", "-f", "state=open",
                        "-f", "sort=created", "-f", "direction=desc", "-f", "per_page=20"],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise SystemExit(f"gh api repos/{repo}/pulls failed: {(r.stdout + r.stderr).strip()}")
    for pr in json.loads(r.stdout):
        made = calendar.timegm(time.strptime(pr["created_at"], "%Y-%m-%dT%H:%M:%SZ"))
        # 60 s of slack: GitHub stamps created_at to the second and the two clocks are not the same one.
        if made >= since_epoch - 60 and ((pr.get("head") or {}).get("ref") or "").startswith("review/"):
            return pr
    return None


def proposals_of(run):
    """This run's proposals, IN THE ORDER THE PAGE LISTS THEM.

    "Newest first" alone is not that order, and on a real run it is not even a tiebreak: every proposal
    of rr-20261006-0200 carries creationTimestamp 2026-10-06T02:04:56Z — the same second — so the clock
    separates nothing. platform-proposals then groups by subject and reverses, which on a tied timestamp
    collapses to REVERSE-ALPHABETICAL BY SUBJECT. Sorting here by timestamp only put this recorder's
    pick at row 5 of 5 while it printed "#1 … newest first" (057, 2026-10-06). Sort the way the page
    sorts, so the index this function reports is the row the viewer sees."""
    items = [p for p in k_items("proposals.review.krateo.io")
             if (p["spec"].get("producedBy") or {}).get("runRef") == run]
    return sorted(items,
                  key=lambda p: (p["metadata"].get("creationTimestamp", ""),
                                 (p["spec"].get("subject") or "")),
                  reverse=True)


def cites(proposal, names):
    """Which of `names` the proposal mentions anywhere — title, subject, rationale, evidence, change."""
    blob = json.dumps(proposal).lower()
    return [n for n in names if n.lower() in blob]


def pick_proposal(items, require_target=False):
    """The blueprint proposal, as far as the cluster can say which it is.

    Preferred: one whose model-chosen target repository IS the blueprint's (nightly-review's
    TARGET_BLUEPRINTS on 057 is {"orgs":["krateo-blueprints"],"pathPrefix":"chart"}, so this is the
    shape a blueprint proposal takes). Otherwise the one citing the most of the day's names, and failing
    that the newest — `items` arrives newest first. Never a guess at the proposal's kind or wording:
    those are the model's to write.

    It SAYS which of the three rules won, because the three mean very different things and a silent pick
    reads the same either way. Rehearsed 2026-10-06 against the 26 real proposals (5 runs that produced
    any): not one of them targets krateo-blueprints — every target is krateo-platformops/{frontend,
    portal,observability} or krateo-agentiko/{autopilot,frontend-agent,incident-agent,snowplow-agent,
    clickstack-agent} — so the preferred branch has NEVER fired on this cluster, and on the newest
    Completed run (rr-20261005-0200, 6 proposals, none citing the day) the fallback chose the newest,
    p-3c3928534e940d42. That is the right degradation, and it is now legible on stdout."""
    want = f"{OWNER}/{BP}"
    scored = [(2 if (p["spec"].get("target") or {}).get("repo") == want else 0, len(cites(p, DAY_NAMES)), i)
              for i, p in enumerate(items)]
    scored.sort(key=lambda s: (-s[0], -s[1], s[2]))
    if not scored:
        return None
    target_hit, n_cites, idx = scored[0]
    why = (f"its target repository IS {want}" if target_hit
           else f"it cites {n_cites} of the day's names ({', '.join(cites(items[idx], DAY_NAMES))})" if n_cites
           else f"NOTHING distinguished it — no proposal targets {want} and none cites "
                f"{' or '.join(DAY_NAMES)}, so this is simply the first of the {len(items)} as the page "
                f"orders them")
    print(f"  PICK: {items[idx]['metadata']['name']} (row {idx + 1} of {len(items)}, in the page's own "
          f"order: creationTimestamp then subject, both descending) — {why}")
    # A REAL TAKE NEEDS THE BLUEPRINT, and this is where it is refused if the review did not propose one.
    # Two captions assert it outright — "The change: the blueprint itself" and the closing card's "The
    # blueprint's change request is open" — and the storyboard's beat is that the review "proposes changes
    # to the event site blueprint". When no proposal targets it the fallback picks something else (on the demo cluster,
    # 2026-10-06, an observability alert template), the recorder then retypes the repository to the
    # blueprint's, and the take films those captions over a change to another repository entirely: the
    # file keeps the model's own path, so what ships is a snowplow alert template committed into the
    # blueprint repo while the caption calls it the blueprint's own change. That is the failure nobody
    # catches at the edit, so it is a gate, not a degradation. A dry run keeps the fallback, because its
    # job is to exercise every selector past this point.
    if require_target and not target_hit:
        raise SystemExit(
            f"GATE FAILED: no proposal from this run targets {want}, so the review did not propose a "
            f"change to the blueprint and there is no chapter 6 to film. The targets it did choose: "
            + ", ".join(sorted({(p["spec"].get("target") or {}).get("repo") or "—" for p in items}))
            + ". This is the review's own output, not a selector fault, and the agreed response is to "
              "press Run review now again: a miss costs a Job and a few minutes, and this gate refuses "
              "before anything is written. Alert and Prompt can NEVER aim at a blueprint (targets.py "
              "destination(): config.targets.Alert wins first, branch 3 excludes Prompt), so check the "
              "KINDS line above — a run of only those two cannot produce this chapter however long you "
              "wait for it.")
    return items[idx]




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
def confirm(t, label):
    """The blast-radius confirm every write goes through. Same gesture as rec_ch1's, local because
    importing rec_ch1 parses its own argv (it requires --name, which this chapter has none of)."""
    dlg = t.pg.get_by_role("dialog").filter(
        has=t.pg.get_by_role("button", name=re.compile(rf"^{label}$"))).last
    t.gate(t.wait_for(lambda: dlg.count() >= 1 and dlg.is_visible(), 60), f"the confirm opened ({label})")
    # The caption names the blast radius, so the gate asserts the dialog IS one — the same test-id
    # rec_ch6_v2's confirm() checks (hooks/confirmModalProps.ts), not merely that some dialog opened.
    # Verified rendered on 057 2026-10-06 at both of this chapter's confirms.
    t.gate(t.pg.get_by_test_id("blast-radius-confirm").count() >= 1,
           "the confirm is the structured blast radius, not a bare Are you sure?")
    t.caption("The blast radius: what is written, where, before it is written.")
    t.beat(3500, "blast radius")
    print("  CONFIRM:", dlg.inner_text()[:400].replace("\n", " | "))
    ok = dlg.get_by_role("button", name=re.compile(rf"^{label}$")).first
    return dlg, ok


def take(t):
    pg = t.pg
    # One name for the blueprint's repository, used by the target gate in step 4 and by the form in step 5.
    want_bp = f"{OWNER}/{BP}"
    print(f"blueprint: {want_bp}  day's failures: {C4}, {C5}  dry-run: {A.dry_run}")

    # 0. Cover and opening card.
    pg.goto(f"{rc.URL}/reviews", wait_until="domcontentloaded")
    t.beat(6000, "Platform review")
    rc.signed_in(t, "/reviews", persona="paolo")
    t.mark("open")
    # By hand: the rail stays shut. The toggle is found by aria-pressed, NOT by name alone — on THIS
    # page get_by_role("button", name="Autopilot") matched THREE buttons on 2026-10-06, because
    # Playwright's `name` is a case-insensitive substring and two proposal rows (rowNavigateTo makes a
    # row a button) read "…autopilot normative portal contracts / autopilot/portal-action-verbs…" and
    # "Fix unreachable krateo-autopilot repository reference in autopilot prompt". `.first` happened to
    # be the header toggle only because the header precedes the table in the DOM; one layout change and
    # this click would navigate to a proposal instead. Five buttons on the page carry aria-pressed — the
    # toggle and four icon-only rail buttons whose text is empty — so aria-pressed AND the leading word
    # together name exactly one, which is what was measured.
    toggle = pg.locator("button[aria-pressed]").filter(has_text=re.compile(r"^Autopilot"))
    t.gate(t.wait_for(lambda: toggle.count() == 1, 30),
           f"the Autopilot rail toggle is exactly one button ({toggle.count()} found)")
    if toggle.first.get_attribute("aria-pressed") == "true":
        toggle.first.click()
        pg.wait_for_timeout(800)
    t.gate(pg.get_by_role("heading", name=re.compile(r"^Platform review")).count() >= 1
           or pg.get_by_text(re.compile(r"^Platform review")).count() >= 1, "the Platform review page is open")
    t.caption("17:30, head of platform. Two failures today. Paolo wants neither tomorrow.")
    t.beat(4500, "opening card")

    # 1. Run review now.
    # The page states when the review last ran; the whole point of this beat is that Paolo does not
    # wait for the next one. Read the paragraph on camera before starting a run of his own.
    last = pg.get_by_text(re.compile(r"^Last run "))
    t.gate(last.count() == 1, f"the page says when the review last ran ({last.first.inner_text() if last.count() else 'missing'})")
    t.glide(last.first, click=False)
    t.beat(3000, "last run")
    btn = pg.get_by_role("button", name="Run review now")
    t.gate(btn.count() == 1 and btn.is_enabled(), "Run review now is on the page and enabled")
    # "02:00" is the CronJob's schedule, not something the page states, so it is read from the CronJob.
    sched = rc.kget("-n", NS, "get", "cronjob", CRONJOB, "-o", "jsonpath={.spec.schedule}").strip()
    t.gate(sched == "0 2 * * *", f"the nightly review really is scheduled for 02:00 (schedule is {sched!r})")
    t.caption("Paolo doesn't wait for 02:00. He runs the review now.")

    if A.dry_run:
        # No write in a rehearsal: hover the control, then read the newest run already on the cluster.
        t.glide(btn, click=False)
        t.beat(2500, "DRY RUN — Run review now hovered, not clicked")
        done = [r for r in k_items("reviewruns.review.krateo.io") if (r.get("status") or {}).get("phase") == "Completed"]
        t.gate(done, "there is a Completed run on the cluster to rehearse against")
        run = sorted(done, key=lambda r: r["metadata"].get("creationTimestamp", ""))[-1]["metadata"]["name"]
        print(f"  DRY RUN: rehearsing against the existing run {run}")
    else:
        jobs_before, runs_before = job_names(), run_names()
        t.glide(btn)
        dlg, ok = confirm(t, "Confirm create")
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
        t.caption(f"The run starts as a Job from the nightly review's own CronJob: {job}.")
        t.beat(3500, "the job")
        t.gate(t.wait_for(lambda: run_names() - runs_before, 300, 5000),
               "the Job created its ReviewRun (kubectl get reviewruns, read-only)")
        run = sorted(run_names() - runs_before)[-1]
        print(f"  RUN: {run}")

    # 2. The Runs tab: the run in progress, then Completed.
    t.glide(pg.get_by_role("tab", name="Runs", exact=True))
    t.beat(3500, "Runs tab")
    # Scoped to the RUNS table. See table_with: both tables are mounted from here on and .ant-table-row is
    # page-wide. "SOURCES NOT READ" is the runs table's own column; the proposals table's is
    # "EVIDENCE SOURCES", so neither header matches the other.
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
    #  · The note above ("clicking a tab does not refetch — antd swaps a pane that is already mounted")
    #    is WRONG on this build. Three widgets — reviews-runs, reviews-runs-caption and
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
    # "the day" and these three sources, not "the whole day": the gate below reads status.evidence's keys
    # and coverage.sourcesFailed, which is exactly this much and no more. coverage.complete was false on
    # rr-20261006-0200 (kagent-sessions had 228,148 characters cut for size), so "the whole day" would be
    # a claim the product's own coverage record contradicts.
    t.caption("The run reads the day: incidents, compositions, error patterns.")
    t.glide(row.first, click=False)
    t.beat(4000, "the run, in progress")

    t_run = time.time()
    if not A.dry_run:
        # The wait happens OFF the page. The run takes minutes and the table cannot be pushed to, so
        # reloading it every 15 s only films a page refreshing itself — the thing this re-script removes.
        # The row says "in progress" throughout, which is TRUE for the whole wait, and the cluster is the
        # instrument. Marked, so CUT_WAIT shortens it in the mp4, and captioned with its real length.
        def finished():
            return run_phase(run) in ("Completed", "PartiallyCompleted", "Failed")
        while time.time() - t_run < RUN_MAX_S and not finished():
            t.beat(15000, "waiting for the run — the row reads in progress, which it is")
        phase = run_phase(run)
        # Completed only. PartiallyCompleted paints a warning banner on the page ("The last review saw
        # part of the platform…") and means the proposals rest on incomplete evidence — not a take.
        t.gate(phase == "Completed", f"the run is Completed (kubectl: phase is {phase!r})")
        t.marks.setdefault("waits", []).append((t_run, time.time()))
        secs = time.time() - t_run
        t.caption(f"Completed — the review took {int(secs // 60)} min {int(secs % 60)} s to read the day.")
    else:
        t.caption("Completed — the review read the day.")
    # BACKING FOR the sources caption above. That caption is spoken while the run is still going, so its
    # gate can only be read here, once the run has written its status — a gate that goes RED after its
    # caption still stops the take, and a caption that never reaches an mp4 never lies to anyone.
    # status.evidence's KEYS are the sources the run gathered (057, rr-20261006-0200: agent-analysis,
    # clickhouse, compositions, incidents, kagent-sessions, kubernetes) and coverage.sourcesFailed is the
    # product's own record of a source it could not read — the same thing the Runs table shows in its
    # SOURCES NOT READ column, which read "—" for that run.
    st = run_status(run)
    ev_sources = set((st.get("evidence") or {}).keys())
    t.gate({"incidents", "compositions", "clickhouse"} <= ev_sources,
           f"the run read incidents, compositions and the error logs (status.evidence: {sorted(ev_sources)})")
    failed = (st.get("coverage") or {}).get("sourcesFailed")
    t.gate(not failed, f"no evidence source failed to be read (coverage.sourcesFailed: {failed})")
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
    t.beat(4500, "the run, completed")

    # 3. The Proposals tab.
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
    aimed = [i for i in items if (i["spec"].get("target") or {}).get("repo") == want_bp]
    print(f"  KINDS: {', '.join(f'{k} {v}' for k, v in sorted(kinds.items()))}")
    eligible = sum(v for k, v in kinds.items() if k in ("Widget", "Policy", "Documentation"))
    print(f"  KIND-ELIGIBLE FOR A BLUEPRINT TARGET: {eligible} of {len(items)} "
          f"(Alert and Prompt structurally cannot — see the comment above)")
    print(f"  AIMED AT {want_bp}: {len(aimed)} of {len(items)}"
          + ("" if aimed else "  ← NOTHING TO FILM FROM THIS RUN. Press Run review now again; the gate "
                              "below refuses before anything is written."))
    for i in aimed:
        print(f"    ✓ {i['metadata']['name']} [{i['spec'].get('kind')}] {i['spec'].get('subject')}")
    # A machine-readable record of this run, so the lottery can be measured across takes rather than
    # re-read out of terminal scrollback.
    with open(os.path.join(t.out, "proposals.json"), "w") as f:
        json.dump({"run": run, "blueprint": want_bp, "kinds": dict(kinds),
                   "kindEligible": eligible, "aimedAtBlueprint": [i["metadata"]["name"] for i in aimed],
                   "proposals": [{"name": i["metadata"]["name"], "kind": i["spec"].get("kind"),
                                  "subject": i["spec"].get("subject"), "title": i["spec"].get("title"),
                                  "target": (i["spec"].get("target") or {}).get("repo"),
                                  "cites": cites(i, DAY_NAMES)} for i in items]}, f, indent=1)
    t.gate(items, f"{run} proposed something (kubectl get proposals, read-only)")
    chosen = pick_proposal(items, require_target=not A.dry_run)
    named = cites(chosen, DAY_NAMES)
    # THE HONEST GATE: proposals exist AND at least one cites the day's real failures by name. What it
    # proposes is the model's to write and is never asserted here.
    # UNVERIFIABLE TODAY: C4/C5 do not exist on 057 until chapters 4 and 5 are filmed.
    if A.dry_run:
        print(f"  DRY RUN: not gating on the day's failures — {C4}/{C5} do not exist yet. Cited: {named}")
    else:
        t.gate(named, f"THE CHOSEN proposal cites the day's failures — {named} of ({C4}, {C5}). This is a "
                      f"PROPOSAL-level claim and the label used to say \"a proposal from {run}\", which "
                      f"reads as a claim about the run and is not what is checked")
    t.glide(pg.get_by_role("tab", name="Proposals", exact=True))
    t.beat(3000, "Proposals tab")
    # aria-selected, not mere presence. All four tabs ("Proposals", "Runs", "Open N", "Decided N") are in
    # the DOM at once — antd keeps the inactive panes mounted, so counting the Open tab proved nothing
    # about which tab was showing. Rehearsed 2026-10-06: Proposals and "Open 20" both read
    # aria-selected="true" on load, and clicking Runs flips Proposals to "false".
    open_tab = pg.get_by_role("tab", name=re.compile(r"^Open \d+$"))
    t.gate(open_tab.count() == 1, f"there is one Open tab ({open_tab.count()} found)")
    t.gate(pg.get_by_role("tab", name="Proposals", exact=True).get_attribute("aria-selected") == "true"
           and open_tab.first.get_attribute("aria-selected") == "true",
           "the Proposals tab is the one showing, and it opens on Open")
    # BACKING FOR "today's run first". The table is not ordered by time alone. platform-reviews' own jq,
    # read off 057 on 2026-10-06, is
    #     group_by(.spec.subject) | map(sort_by(.metadata.creationTimestamp) | reverse)
    #     | sort_by(.[0].metadata.creationTimestamp) | reverse | add
    # — group by subject, order each group newest-first, then order the GROUPS by their newest member,
    # descending. This run's proposals are the newest on the cluster, so the group each one leads comes
    # before every group led by an older one: the run leads the table, which is all the caption claims.
    # WHAT THIS MUST NOT BE STRENGTHENED TO: "all of this run's rows above all older rows". When this run
    # and an older one both proposed for the SAME subject they share a group, so the older one sits second
    # in that group — above this run's proposals in every LATER group. An older row legitimately appears
    # between two of this run's rows, and `max(mine) < min(older)` would go RED on a correctly ordered
    # table. The faithful gate is that this run owns the topmost proposal row.
    # Scoped to the PROPOSALS table, for the same reason the runs lookups are. Its own column.
    props_table = table_with(pg, r"^evidence sources$")
    t.gate(props_table.count() == 1,
           f"the proposals table is on the page, exactly once ({props_table.count()} found)")

    # MATCH THE TITLE CELL EXACTLY, NEVER has_text. has_text is a SUBSTRING test over the row's
    # concatenated textContent, so any proposal whose title is a prefix of another's resolves to that
    # other one's row. Measured on 057 2026-10-10: an older proposal titled "Alert on Snowplow RBAC
    # authorization failures" is a strict prefix of this run's "Alert on Snowplow RBAC authorization
    # failures and forbidden Kubernetes API calls", so both returned y=398 — the SAME row — and the gate
    # below read that as an older row tying this run's topmost. It was a locator collision, not a
    # mis-ordered table. The title is the row's first cell; compare it whole.
    # (Same family as the ^Synced trap in rec_ch4_v2.condition_row: Playwright text matching concatenates,
    # and a boundary that looks safe is not one.)
    def row_tops():
        """{title cell -> y} for every proposal row on page one, read in a single pass."""
        out = {}
        rows = props_table.locator(".ant-table-row")
        for i in range(rows.count()):
            r = rows.nth(i)
            cells = r.inner_text().split("\t")
            box = r.bounding_box()
            if cells and box:
                out.setdefault(cells[0].strip(), box["y"])
        return out

    by_title = row_tops()

    def tops(props):
        return [y for y in (by_title.get((p["spec"].get("title") or p["metadata"]["name"]).strip())
                            for p in props) if y is not None]

    mine = tops(items)
    t.gate(mine, f"this run's proposals have rows in the table ({len(mine)} of {len(items)} on page one)")
    older = tops([p for p in k_items("proposals.review.krateo.io")
                  if (p["spec"].get("producedBy") or {}).get("runRef") != run])
    t.gate(not older or min(mine) < min(older),
           f"this run leads the table — its topmost row is above every older one (this run y={min(mine):.0f}, "
           f"{len(older)} older rows on page one" + (f", topmost y={min(older):.0f})" if older else ")"))
    t.caption("What it proposes, today's run first.")
    t.beat(4000, "the proposals")

    # 4. The blueprint proposal: evidence left, change right.
    title = chosen["spec"].get("title") or chosen["metadata"]["name"]
    print(f"  CHOSEN: {chosen['metadata']['name']} — {title!r}")
    prow = props_table.locator(".ant-table-row").filter(has_text=title)
    t.gate(t.wait_for(lambda: prow.count() >= 1, 60, 3000), f"the table lists the proposal ({title[:60]!r})")
    t.glide(prow.first)
    pg.wait_for_url(re.compile(rf"/reviews/proposals/{re.escape(chosen['metadata']['name'])}"), timeout=30000)
    t.beat(5000, "the proposal")
    card = lambda rx: pg.locator(".ant-card").filter(has_text=re.compile(rx, re.I)).first
    ev, ch = card(r"^Evidence"), card(r"^Change")
    t.gate(ev.count() == 1 and ch.count() == 1, "the proposal shows Evidence and Change side by side")
    evb, chb = ev.bounding_box(), ch.bounding_box()
    t.gate(evb and chb and evb["x"] < chb["x"], "the evidence is on the left, the change on the right")
    ev_text = ev.inner_text()
    print("  EVIDENCE:", ev_text.replace("\n", " | ")[:500])
    # WHICH of the day's compositions this proposal's Evidence card actually names. The gate used to
    # require BOTH, and the caption below asserted both — and measured against real proposals on 057 on
    # 2026-10-07, NO proposal has ever cited two of a day's compositions. A proposal is about ONE finding:
    #   blueprint-meetup-site/probe-path-404-crashloop        cites devday-napoli, devday-rome
    #   blueprint-meetup-site/cannot-observe-external-resource cites cloud-meetup-turin
    # So `all(...)` would have rejected every honest candidate the review can produce. The fix is NOT to
    # weaken the gate so a shot passes — it is that the CAPTION was claiming more than one proposal can
    # show. The gate now requires at least one, and the caption names whichever the card really carries,
    # so the words and the pixels agree whichever way the model wrote it.
    # WHAT BACKS THE RUN-LEVEL CLAIM, since this comment used to say it was "gated separately across all
    # of the run's proposals" and that gate does not exist — the one above asserts on the CHOSEN proposal.
    # "The run reads the day: incidents, compositions, error patterns" is backed by the evidence-sources
    # gate (status.evidence's keys plus coverage.sourcesFailed), and the opening card's "Two failures today"
    # by the preflight, which refuses to open a browser unless both C4 and C5 exist as compositions.
    # Neither needs a names assertion across the run, and claiming one existed was the same mislabelling
    # the gate above just had fixed.
    shown = [n for n in DAY_NAMES if n.lower() in ev_text.lower()]
    if A.dry_run:
        print(f"  DRY RUN: the evidence names {shown or 'neither of the day'} — not gating that here")
    else:
        t.gate(shown, f"the proposal's evidence names one of the day's compositions — it names {shown} "
                      f"of ({C4}, {C5})")
    t.glide(ev, click=False)
    # "The change: the blueprint itself" is a claim about this proposal's target, so it is gated on the
    # target. In a real take pick_proposal has already refused anything else, so this reads as the
    # caption's backing rather than a second chance at it. In a dry run the pick degrades on purpose, and
    # the caption then names what is actually on screen instead of calling it the blueprint.
    tgt_repo = (chosen["spec"].get("target") or {}).get("repo")
    if A.dry_run:
        print(f"  DRY RUN: the pick degraded to {tgt_repo}, so the caption names that, not the blueprint")
        t.caption(f"The evidence the model cites. The change it proposes: {tgt_repo}.")
    else:
        t.gate(tgt_repo == want_bp, f"the proposal's own target is the blueprint ({want_bp}; it is {tgt_repo})")
        # The caption names what the Evidence card on screen really carries — both when it has both, one
        # when it has one. "shown" is the gated list, so the sentence cannot outrun the pixels.
        which = (f"{shown[0]}'s refusal and {shown[1]}'s incident" if len(shown) > 1
                 else f"{shown[0]}'s failure")
        t.caption(f"The evidence: {which}. The change: the blueprint itself.")
    t.beat(5000, "evidence and change")

    # 5. Open the change request.
    openb = pg.get_by_role("button", name="Open change request")
    t.gate(openb.count() >= 1, "the proposal offers Open change request")
    t.glide(openb.first)
    drawer = pg.locator(".ant-drawer").filter(has_text="Open a change request").last
    t.gate(t.wait_for(lambda: drawer.count() >= 1 and drawer.is_visible(), 30),
           "the change-request drawer opened (Open a change request)")
    t.beat(2500, "the drawer")
    t.gate("the repository is not created if it does not exist" in drawer.inner_text(),
           "the drawer says what the publish chain does and does not do")
    repo_in, file_in = drawer.locator("input#repository").first, drawer.locator("input#file").first
    t.gate(repo_in.count() == 1 and file_in.count() == 1, "the form asks for a repository and a file")
    want = want_bp
    proposed = repo_in.input_value()
    print(f"  PREFILL: repository={proposed!r} file={file_in.input_value()!r}")
    if proposed != want:
        # The field's own help text invites this: "Proposed by the model. Correct it if the change
        # belongs elsewhere." The repository is a person's call, not the model's.
        # The caption is branched because it is burned into the video: the form really does arrive
        # prefilled from the proposal's spec.target (rehearsed 2026-10-06 — "krateo-platformops/frontend"
        # / "docs/page-pod-sizing.yaml"), but a proposal with no target.repo would otherwise put "The
        # model proposed ." on screen.
        t.caption(f"The model proposed {proposed}. Paolo settles it: {want}."
                  if proposed.strip() else f"The model named no repository. Paolo settles it: {want}.")
        t.type_slow(repo_in, want, delay=45)
        t.beat(1500, "repository corrected")
    t.gate(repo_in.input_value() == want, f"the change request targets {want}")
    # NOTE: only the repository is corrected. The file keeps the model's own path — the product offers no
    # opinion on it and neither does this recorder, so a corrected repository ships the file wherever the
    # model aimed it. See THE DRAWER in the header.
    t.gate(file_in.input_value().strip(), f"the form names the file ({file_in.input_value()})")
    print(f"  FORM: {repo_in.input_value()} · {file_in.input_value()}")
    # WAS "…opened from the review." — spoken over a form that has not been submitted yet, so for the four
    # seconds it is on screen the change request is not open. It opens two beats later and is gated there.
    # This caption labels what the viewer is looking at, which is the form.
    t.caption(f"A change request against {want}, written from the review itself.")
    t.beat(4000, "the form, readable")
    t.glide(drawer.get_by_role("button", name="Open change request").first)

    # Two writes, one gate: the BuilderPublish claim and the proposal's own decision.
    dlg, ok = confirm(t, "Confirm 2 writes")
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

    claim = "review-" + chosen["metadata"]["name"].removeprefix("p-")
    t.gate(t.wait_for(lambda: any(
        b["metadata"]["name"] == claim and b["spec"].get("builder") == "review"
        for b in k_items("builderpublishes")), 120, 3000),
        f"the claim {claim} is on the cluster with builder=review (kubectl get builderpublishes)")

    # 6. The proposal's status: PR open.
    t.gate(t.wait_for(lambda: rc.kget("-n", NS, "get", "proposals.review.krateo.io",
                                      chosen["metadata"]["name"],
                                      "-o", "jsonpath={.spec.decision.phase}").strip() == "PrOpen", 120, 3000),
           f"the proposal's decision is PrOpen (kubectl get proposal {chosen['metadata']['name']})")
    # ORDER MATTERS, and it killed take b11 on 7 Oct. This load has to come AFTER the PrOpen gate, not
    # before it: the Decision row is `listies`-class content on a page snowplow issues no refresh key for,
    # so a load that lands while the proposal is still Pending freezes that text for good and the DOM gate
    # below then waits 120 s for a string the page can never fetch again. The kubectl gate first means the
    # one load is guaranteed to mount a page that already says PrOpen.
    pg.reload(wait_until="domcontentloaded")
    t.beat(5000, "the proposal, reloaded")
    decided = pg.get_by_text(re.compile(rf"Change request opened \({re.escape(claim)}\)"))
    t.gate(t.wait_for(lambda: decided.count() >= 1, 120, 5000),
           f"the page says the change request is open ({claim})")
    print("  DECISION:", decided.first.inner_text()[:200])
    # BACKING FOR "…commits the file to a branch and opens the pull request" and for the closing card's
    # "The blueprint's change request is open". See review_pr_since: the claim and PrOpen both look like
    # success even when the publish chain pushed nothing, so the repository is the instrument. Marked as a
    # wait, so CUT_WAIT shortens it in the mp4 the way the run's own wait is shortened.
    t_pr = time.time()
    pr = review_pr_since(want, t_press)
    while pr is None and time.time() - t_pr < 300:
        t.beat(10000, "waiting for the publish chain to open the pull request")
        pr = review_pr_since(want, t_press)
    t.marks.setdefault("waits", []).append((t_pr, time.time()))
    t.gate(pr, f"the publish chain opened a pull request on {want} (gh api repos/{want}/pulls, read-only)")
    print(f"  PR: {want}#{pr['number']} {pr['title']!r} on branch {pr['head']['ref']}")
    t.glide(decided.first, click=False)
    t.caption("The platform changes through a reviewed change, like any other.")
    t.beat(4500, "PR open")

    t.caption("The blueprint's change request is open. Once it merges, tomorrow's teams get a form "
              "that won't let them make today's mistakes.")
    t.beat(5000, "closing card")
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


rc.run(A.out, take, "ch6-by-hand.mp4", cut_waits_default=True, persona="paolo")
