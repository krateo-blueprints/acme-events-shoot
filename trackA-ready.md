# Track A (chapters 4 and 5, by hand) — readiness

Written 2026-10-06 against the demo cluster, frontend 1.6.97 / portal 1.8.67, snowplow **1.12.38**.
Everything below was read read-only. Nothing was recorded and nothing was written to the cluster.

Every command assumes:

```sh
K="kubectl --kubeconfig=$HOME/.kube/config \
  --context=<kube-context>"
```

---

## 1. The take commands

Chapter 4 is two segments, split where the storyboard cuts. Segment 2 opens **after** a person has
deleted the check-in VM by hand in the Google Cloud console; this recorder neither performs nor
simulates that.

```sh
cd <repo root>

# ch4 segment 1 — beats 0-9: order, refusal, fix, green, the page.  Filmed as luca.
CAPTIONS=off python3 rec_ch4.py takes/ch4a-$(date +%Y%m%d-%H%M) --name spring-summit

#   -- off camera: delete the check-in VM in the Google Cloud console --
#   (segment 1 prints the VM's real name, zone and project when it finishes)

# ch4 segment 2 — beats 10-11: the VM gone, and Config Connector putting it back.  Filmed as luca.
CAPTIONS=off python3 rec_ch4.py takes/ch4b-$(date +%Y%m%d-%H%M) --name spring-summit --from-restore
```

Chapter 5 is two segments split across a real wait (six Unhealthy events, a 15-minute alert interval,
then the analysis — budget ~45 min between them).

```sh
# ch5 segment 1 — beats 0-2: the order with /healthz, and the site going Failing.  Filmed as luca.
CAPTIONS=off python3 rec_ch5.py takes/ch5a-$(date +%Y%m%d-%H%M) --name devday-milan

#   -- real wait: the alert must fire and the incident-agent must analyse --

# ch5 segment 2 — beats 3-8: the incident, the fix, the confirm, the verify.  Filmed as sara.
CAPTIONS=off python3 rec_ch5.py takes/ch5b-$(date +%Y%m%d-%H%M) --name devday-milan --from-incident
```

To rehearse without recording, prefix `NO_VIDEO=1`. Both recorders run their whole preflight before the
browser opens, so a rehearsal that fails in preflight has cost nothing.

**Budget retries for chapter 5 segment 2.** On 2026-10-06, 10 of the 36 incidents on 057 had no
`status.rootCause` at all — the analysis returned nothing, was interrupted, or hit a 503 on
krateo-agent-gateway. Roughly one analysis in four produces nothing to film. The fix is to re-run the
beat, not to relax the gate.

---

## 2. Preconditions to re-verify before each take

snowplow 1.12.38 rolled during the pre-clear and cleared #504: its pod started at **14:39:41Z** on
2026-10-06, `event-site` reconciled at **14:45:51Z**, and by 14:54Z the 1.12.37 pod was gone. Every check
in this section passed after that. Re-run them anyway: the first three are the ones a later roll can undo.

```sh
# (a) snowplow is 1.12.38 and nothing older is still serving.
$K -n krateo-system get pods -l app.kubernetes.io/name=snowplow \
  -o custom-columns='NAME:.metadata.name,IMAGE:.spec.containers[0].image,READY:.status.containerStatuses[0].ready'
#   expect exactly ONE pod, image …/snowplow:1.12.38, READY true.
#   Two pods means the roll is mid-flight: the old one still answers /rbac and still 422s.

# (b) the blueprint reconciles, and its status carries the three fields the create form needs.
$K -n demo-system get compositiondefinition event-site \
  -o jsonpath='{range .status.conditions[*]}{.type}={.status} {.reason}{"\n"}{end}'
#   expect Ready=True Available / Synced=True ReconcileSuccess
$K -n demo-system get compositiondefinition event-site \
  -o jsonpath='apiVersion={.status.apiVersion} kind={.status.kind} resource={.status.resource}{"\n"}'
#   expect composition.krateo.io/v0-1-0, EventSite, eventsites — NONE of them empty.
#   Any empty one and the create form renders "This blueprint is still being registered", no fields.

# (c) the dynamic controller for the kind exists.
$K -n demo-system get deploy eventsites-v0-1-0-controller
#   expect 1/1. Without it nothing reconciles the claim the form creates.

# (d) the kind is served at the version the page reads.
$K get crd eventsites.composition.krateo.io \
  -o jsonpath='{range .spec.versions[*]}{.name} served={.served}{"\n"}{end}'
#   expect v0-1-0 served=true — the same version /event-health's RESTAction requests.

# (e) the name is free.  Both chapters refuse to film over an existing claim.
$K -n demo-system get eventsites.composition.krateo.io
#   expect no spring-summit (ch4) and no devday-milan (ch5).

# (f) the alert the chapter-5 captions quote.
$K -n krateo-system get alerts.observability.krateo.io sre-probe-failing \
  -o jsonpath='displayName={.spec.displayName}{"\n"}interval={.spec.interval}{"\n"}threshold={.spec.threshold}{"\n"}'
#   expect "Readiness or liveness probe failing", 15m, 6.

# (g) the page both chapters open, and WHO MAY READ IT.
$K -n krateo-system get tables.widgets.templates.krateo.io event-health-table -o jsonpath='{.spec.widgetData.columns}'
$K auth can-i list eventsites.composition.krateo.io --all-namespaces --as luca --as-group devs
$K auth can-i list eventsites.composition.krateo.io --all-namespaces --as sara --as-group sre
#   BOTH answer "no" today — see blocker B2.
```

Both recorders now check (a) through (g) themselves, plus the chart, in their own preflight. Run the
rehearsal rather than the list:

```sh
NO_VIDEO=1 python3 rec_ch4.py /tmp/pf --name spring-summit   # stops at the first thing that is wrong
NO_VIDEO=1 python3 rec_ch5.py /tmp/pf --name devday-milan
```

---

## 3. What the 1.12.38 roll was expected to clear — and did

This was the pile the roll owned. All of it is now green, read at 14:54 UTC on 2026-10-06:

| was | now | instrument |
|---|---|---|
| `event-site` CD `Ready=False Creating` | `Ready=True Available` @14:47:08Z | `kubectl get compositiondefinition event-site -o jsonpath={.status.conditions}` |
| `Synced=False ReconcileError`, 422 from `/rbac` | `Synced=True ReconcileSuccess` @14:45:51Z | same |
| `status.kind` / `.resource` / `.apiVersion` empty | `EventSite` / `eventsites` / `composition.krateo.io/v0-1-0` | `… -o jsonpath={.status.kind}` |
| no `eventsites-*-controller` Deployment | `eventsites-v0-1-0-controller` 1/1 | `kubectl -n demo-system get deploy` |
| the create form would render no fields | the form will have a schema | implied by status, gated in preflight |

The 422 was `RESTAction krateo-system/event-site-status has stage(s) that cannot be enumerated without
dispatching: stage=o1 … o2 … o3 … arch … o0`. That RESTAction has five stages whose paths are all
`${ … }` templates over request extras, which 1.12.37's read-set enumeration could not resolve.
`event-site` was the only CompositionDefinition on 057 carrying `spec.apiRef`, which is why it was the
only one affected — `meetup-site`, same chart family and same schema shape, has no `apiRef` and was
`Ready=True` throughout.

---

## 4. What is still red

### B1 — BLOCKER. The `event-site` chart is a stub. Neither chapter's failure can happen.

`oci://ghcr.io/krateo-blueprints/charts/event-site:0.1.0`, `templates/deployment.yaml`, is still the
placeholder core-provider wrote when the Deployment was first placed on the canvas — its own header says
so: `krateo:placed Deployment apps/v1 (native) — written when it was placed; the rest of this file is
yours.` Nobody filled it in. It renders:

```yaml
containers:
  - name: main
    image: ghcr.io/krateo-platformops/event-site-app:1.0.0   # hardcoded, ignores .Values.image
# no resources:   no livenessProbe:   no readinessProbe:   replicas: 1 hardcoded
```

`values.yaml` is `{}`. So:

- **Chapter 4 cannot happen.** Its whole claim is that the apiserver refuses `requests.cpu: 500m`
  against `limits.cpu: 200m`. The chart emits no `resources` block, so the Deployment is valid, the
  apiserver accepts it, and the composition goes `Synced=True`. Beat 4 would wait out its full 600 s and
  then fail. This is not the failure mode the recorder's docstring feared (core-provider swallowing the
  message) — there is simply no refusal to carry.
- **Chapter 5 cannot happen.** Its claim is that `probePath: /healthz` makes the liveness probe fail and
  the kubelet restart the container. The chart renders no probe, so nothing restarts, Kubernetes writes
  no `Unhealthy` event, the alert never fires and no incident opens. The take would sit through
  `WAIT_FAILING` and then `WAIT_INCIDENT` — about 55 minutes — before failing.

**Second instrument, stronger than the grep.** Rendering the chart with all six values set is
**byte-identical** to rendering it with none:

```sh
helm pull oci://ghcr.io/krateo-blueprints/charts/event-site --version 0.1.0 --untar --untardir /tmp/c
python3 -c "import sys; sys.path.insert(0,'<repo root>'); \
  import chart_contract as cc; print(cc.render_differs('/tmp/c/event-site', 'six.yaml')[0])"
#   event-site  -> False   (not one value reaches a rendered object)
#   meetup-site -> True    (30 diff lines: replicas, image, both probes, cpu/memory, machineType, title)
```

Note `helm template` **disables `lookup`**, so the Composer's `krateo:gate` is false and the Deployment is
omitted from the render entirely — a naive diff of two renders is identical for the wrong reason.
`chart_contract.render_differs()` neutralises the gate on a scratch copy first; the published chart is
never touched.

**What chapter 2 track A fails to author.** `rec_ch2.py` touches `templates/deployment.yaml` exactly once,
at step 2b (`:379-427`), and only to replace `image: ""` with a **literal** `image: {IMAGE}` — never a
`{{ .Values.* }}` reference, never a `resources:` block, never a probe. Step 4 (`:454-525`) then writes
`values.schema.json` with all six properties and gates three things: the lint is clean, publish is not
blocked, and the create-form preview renders all six labels. All three pass, because all three read the
schema. Nothing in the take ever reads a template. Two further problems in that one edit:

- it is **conditional** — `if pg.get_by_text("a container image is empty").count():` — so if the lint
  banner does not appear, the only template edit in the whole take never happens at all;
- it runs **before** the schema beat, so a template referencing `.Values.resources.cpuRequest` would name
  a value the schema has not declared yet.

Smallest honest change, keeping the storyboard's beats: move the `templates/deployment.yaml` edit to
**after** step 4, make it unconditional, and have it write the container spec that consumes the schema
rather than a literal image — the same gesture the beat already performs (select the Deployment node →
its own Edit → fill the textarea → "Apply edits"), on the same file, in the same beat. `meetup-site`'s
own `deployment.yaml` is the text to write. Then gate it with `chart_contract.assert_consumes()` after
the publish, which is the gate chapter 2 never had.

The schema is fine and is not the problem: `eventsites`' CRD and the chart's `values.schema.json` both
carry `image`, `replicas`, `probePath`, `surveyTitle`, `machineType` and
`resources.{cpuRequest,cpuLimit,memoryRequest,memoryLimit}`. The values exist, reach the CR, and are
never read by a template.

**The model is already in the same registry.** `meetup-site:0.1.0`'s `templates/deployment.yaml` wires
all of it correctly:

```yaml
image: {{ .Values.image }}
replicas: {{ .Values.replicas }}
resources:
  requests: {cpu: {{ .Values.resources.cpuRequest }}, memory: {{ .Values.resources.memoryRequest }}}
  limits:   {cpu: {{ .Values.resources.cpuLimit }},   memory: {{ .Values.resources.memoryLimit }}}
livenessProbe:  {httpGet: {path: {{ .Values.probePath }}, port: http}}
readinessProbe: {httpGet: {path: {{ .Values.probePath }}, port: http}}
```

Fixing this means editing chapter 2's blueprint and republishing the chart — chapter 2's work, and a
publish, so it was not done here. Both preflights now refuse to film on it and say exactly which
values are missing.

### B3 — a chart version bump cascades into chapter 3. Decide this BEFORE republishing.

The served apiVersion **is** the chart version. Verified across 32 distinct chart versions on the demo cluster, not
inferred from `event-site` alone:

```sh
kubectl --kubeconfig=… --context=… get compositiondefinitions -A -o json | python3 -c "..."
#   chart 0.1.0  -> composition.krateo.io/v0-1-0    (acme-feedback)
#   chart 0.2.0  -> composition.krateo.io/v0-2-0    (agentgateway-controller)
#   chart 0.15.6 -> composition.krateo.io/v0-15-6   (git-provider)
#   chart 0.2.47 -> composition.krateo.io/v0-2-47   (alert-provider)
```

So fixing B1 by republishing `event-site` at **0.2.0** makes the served kind
`composition.krateo.io/v0-2-0`, and the **installed** page's RESTAction breaks:

```sh
kubectl --kubeconfig=… --context=… -n krateo-system   get restactions.templates.krateo.io event-health-health -o jsonpath='{.spec.api[0].path}'
#   /apis/composition.krateo.io/v0-1-0/eventsites     <- hardcoded v0-1-0
```

The page then draws an empty table, and chapter 3's shipped captions ("One RESTAction lists every
EventSite and computes its health from its conditions"; "The live render, from the cluster as Marta sees
it") stop being true of the running system. Chapters 4 and 5 lose their page beats on top of B2.

`v0-1-0` is also **legibly on screen** in chapter 3 track A's finished, caption-burned video —
`takes/ch3-a-new/ch3-a-new-en.mp4` at t=68s, in the RESTAction editor's API steps field, held across the
beat that runs 59.2s→94.2s.

Three options, in increasing cost:

1. **Republish at the same 0.1.0.** Nothing cascades: the video and the installed page both stay correct.
   Open question, NOT verified here: whether an unchanged OCI tag is re-pulled at all (`upgradePolicy:
   Automatic` resolves a tag). Test it first — it is cheap and leaves the other two options intact.
   After republishing, confirm the fix actually reached the cluster:
   ```sh
   kubectl --kubeconfig=… --context=… -n demo-system      get compositiondefinition event-site -o jsonpath='{.status.packageUrl}'
   helm pull oci://ghcr.io/krateo-blueprints/charts/event-site --version 0.1.0 --untar --untardir /tmp/v
   grep -c 'Values.resources' /tmp/v/event-site/templates/deployment.yaml   # expect >0
   ```
   A fix in the registry that does not appear in the render means the tag was not re-pulled.
2. **Bump, and re-publish chapter 3's page** with the new path. A second artifact publish, and it
   contradicts the ch3-A video, so that re-shoots too.
3. **Bump, and accept ch3-A is re-shot.** Same cost, without pretending the old video still stands.

Note for whichever is chosen: ch3-A's "live render" beat (94s) currently renders an **empty** page, since
no EventSite existed then and none exists now. The caption claims only that it is the live render, so
nothing is false — but if ch3-A is re-shot anyway, shooting it after `spring-summit` and `devday-milan`
exist puts real rows in that shot.

### The app image belongs to the blueprint's repo — settled 2026-10-06

The owner's rule: a cloned blueprint carries the app source and the workflow that builds it, rather than
referencing an image from somewhere the clone has no claim on. Per blueprint, not a scaffold default. So
`krateo-blueprints/event-site` holds `app/`, `.github/workflows/build-app.yaml` and `/app/` in
`.helmignore`, and the chart points at `ghcr.io/krateo-blueprints/event-site-app:1.0.0`.
`values.yaml` is Builder-generated from what the take types, so the take types that path — correct even
while it 404s, because the repo that builds it does not exist until the take rebuilds it.

Two things learned doing this for track B, worth not re-deriving:

- **A hand `docker push` lands the GHCR package PRIVATE**, which then fails to pull. CI publishes it, not
  a person.
- **The canonical `component-image-build.yaml` asserts the release tag is contained in `main`.** A tag cut
  from a side branch would publish an image built from code that was never merged, and the two would be
  indistinguishable afterwards. A reimplementation of the build loses that guard — call the canonical
  workflow instead of rewriting it.

Also: `require-pull-request` has **no bypass actor** in any of the three orgs, so direct pushes to `main`
are blocked everywhere including krateo-blueprints. A push that used to work and now fails wants a PR.

### Config Connector and boot images — settled 2026-10-06

Two facts, now certain rather than inferred:

- **Config Connector on 057 works.** A real VM reached `Ready=True/UpToDate` in sixteen seconds on
  `debian-cloud/debian-12`. The earlier `kcc-smoketest-vm` failure was the boot image alone, not the
  credential and not the project: its error was semantic — *"Error resolving image name
  'debian-cloud/debian-11': Could not find image or family"* — which an unauthenticated or misprojected
  call does not produce.
- **`bootDisk.initializeParams.sourceImageRef` is IMMUTABLE.** A wrong boot image cannot be patched; the
  ComputeInstance must be deleted and recreated. That is why `BOOT_IMAGE` is a parameter and not a
  constant — `debian-11` is retired, `debian-13` is already out, and `debian-12` will go the same way.

`chart_contract.assert_boot_images_resolve()` resolves every `sourceImageRef` family against GCP before a
chart is filmed against. Nothing else in the pipeline checks GCP image families:
`rec_fixtures.check_images` resolves CONTAINER images against their registry, a different namespace of
names resolved by a different API. That gap is how `debian-cloud/debian-11` reached both tracks' charts.

### Verifying a republish actually landed — do NOT use status.apiVersion

The obvious check after republishing `event-site` at 0.1.0 is that the CompositionDefinition still serves
`composition.krateo.io/v0-1-0`. **It cannot fail.** The served apiVersion is derived from the chart
VERSION, so a republish that landed and a chart that was never re-pulled produce the identical string —
and every CD on 057 reads `v0-1-0` today. Correctness and absence look the same.

Use markers only the new chart can render (`chart_contract.assert_rendered_markers`). The old chart ships
`title: ""`, `spec: {}` and `selector: {}`; the republished one renders real values:

```python
cc.assert_rendered_markers("spring-summit", "demo-system", [
    ("forms.acmefeedback.example.io",                  "spec.title",       "Spring Summit feedback"),
    ("computeinstances.compute.cnrm.cloud.google.com", "spec.machineType", "n2-standard-8"),
])
```

Order one event site with a NON-DEFAULT `surveyTitle` and `machineType` first. A resource the composition
did not render, or an absent path, FAILS — it is never read as "not yet".

**This runs even while gate 2 is blocked.** Only `templates/deployment.yaml` sits behind the
`krateo:gate`; the Form, Service and ComputeInstance render immediately, before any dependency is Ready.
So the republish can be proven landed without the FormConfiguration or the project-id annotation.

### The deferred proof (gate 2), for the moment the fixtures land

`chart_contract.assert_consumes` proves the chart *can* consume its schema, from the registry, with no
cluster involvement. The end-to-end proof — form → CR → chart → apiserver — needs a real instance, and
cannot run while the chart's `krateo:gate` is unsatisfiable:

```sh
kubectl … get formconfigurations.acmefeedback.example.io -A   # -> No resources found (cluster-wide)
kubectl … get ns demo-system -o jsonpath='{.metadata.annotations}' | grep cnrm   # -> (none)
kubectl … get computeinstances -A    # -> kcc-smoketest-vm  READY=False  UpdateFailed
```

The Deployment renders only once the Form AND the ComputeInstance are Ready. The Form needs a
`FormConfiguration` (chapter 1's unwritten beats 10-11); the ComputeInstance needs
`cnrm.cloud.google.com/project-id` on the namespace. Both are on hold with the owner.

The moment both exist, this is the whole check — create one event site with a NON-DEFAULT `cpuRequest`
and read it back off the rendered Deployment. An absent Deployment fails it rather than passing quietly,
which is the property the preview and the schema gates both lacked:

```sh
# order one through the portal UI with cpuRequest 250m (NOT the 100m default), then:
kubectl … -n demo-system get deploy -l krateo.io/composition-name=<name>   -o jsonpath='{.items[0].spec.template.spec.containers[0].resources.requests.cpu}'
#   expect exactly 250m.  Empty output, or no Deployment, is a FAILURE — not a wait.
```

### Signing the cast in — `signin_auto.py`, not `signin.py`

`bench/signin.py` opens a HEADED window for a person to type credentials: it is **the owner's**, for their own
account. `bench/signin_auto.py` is for **the cast** — luca, sara and paolo are demo users whose `User` CRs
name the Secret holding their password in `spec.passwordRef`, so it reads that Secret and drives the
portal's own login form. The password never reaches argv, disk or a log, and it reports success only when
the portal ends with that persona in `localStorage K_user` — the same thing `rc.signed_in()` checks.

```sh
python3 bench/signin_auto.py luca
python3 bench/signin_auto.py sara
```

Reaching for `signin.py` blocks on a human who is not needed. (Cost one hand-off on 2026-10-06.)

**A stale session is invisible until the gate.** Profile file mtimes do not tell you: `pw-profile-pb`'s
Cookies file last changed 29 Sep and worked all day; `pw-profile-luca`'s changed 5 Oct and was dead. The
only instrument is `rc.signed_in()`, which is why every take runs it before its first caption — a take
that dies there costs 13 s and writes a 2-byte `beats.json`.

### Every take writes its own log

`takes/<dir>/take.log`, beside the webm. Redirecting to `/tmp` leaves the artifacts looking complete
while the reasoning behind them is unreadable by anyone else — chapters 2-A, 3-A and 4-A had no log in
their take directory at all, and that was invisible precisely because the mp4s were fine.

### The two preflight modules, and why both run

`chart_contract.assert_consumes()` asks **can a value a person types reach a rendered object at all** —
the gate chapter 2 never had. `rec_fixtures.preflight_fixtures()` (ch4b-record's, reused not forked) asks
**do the things the chart needs exist**: every `configurationRef` resolves to a real Configuration, every
image is in its registry, every `krateo:gate` dependency has a Ready instance. They are orthogonal and a
chart can pass one and fail the other, so both recorders run both, contract first. Together they cost a
few seconds and they replace the two failure modes that cost whole takes.

One trap inside `chart_contract`, found by ch4b-record on 2026-10-06 and fixed: `_ungate` neutralises the
Composer's `krateo:gate` with regexes anchored to its generated line shapes. If a shape changes, nothing
is neutralised, the gated Deployment renders for *neither* comparison, and the diff then comes only from
the **ungated** resources — `machineType` through the ComputeInstance, `surveyTitle` through the Form —
so `render_differs` returns True and the gate prints a **green** while `image`, `resources.*` and
`probePath` reach nothing. A false green, the dangerous direction; for chapter 5, `probePath` reaching
nothing is the whole chapter. `_assert_ungated()` now requires every gated template's
`# Source: <chart>/templates/<file>` marker in the render and raises naming the file and `_GATE_LINES`
otherwise. Match that marker, not `kind: Deployment` — `architecture.yaml` embeds the descriptor as a
literal string containing both `kind: Deployment` and `template: templates/deployment.yaml`.

### Chapter 5-A needs no staging — unlike track B

Worth stating plainly, because track B's `devday-rome` had the opposite shape: `rec_ch5.py` **orders
`devday-milan` itself**, on camera, in segment 1 beat 1, through the create form. Its preflight *requires*
the composition not to exist (`NAME TAKEN` otherwise, `:884`). It contains no reference to
`spring-summit` or to chapter 4 anywhere, so the two chapters are independent and neither needs a
pre-existing site. Segment 2 (`--from-incident`) needs only the incident that segment 1's failure causes.

Verify the fix landed with:

```sh
helm pull oci://ghcr.io/krateo-blueprints/charts/event-site --version 0.1.0 --untar --untardir /tmp/c
grep -E 'resources\.cpu(Request|Limit)|Values\.probePath' /tmp/c/event-site/templates/deployment.yaml
#   expect three hits: cpuRequest, cpuLimit, probePath.
#   CAUTION (not verified here): a chart republished under the SAME version 0.1.0 may not be picked up,
#   since the OCI tag is already resolved.  If the grep above shows the fix but the rendered Deployment
#   still has no resources block, bump the chart version and the CD's spec.chart.version with it.
```

### B2 — BLOCKER. `/event-health` reads cluster-wide; neither luca nor sara may.

The installed page is `krateo-system/event-health` (kind `EventHealth`, instance `event-health`). Its
single RESTAction stage is:

```
event-health-health  →  GET /apis/composition.krateo.io/v0-1-0/eventsites     # no namespace
```

A cluster-wide list. RESTAction reads run as the caller, and:

```
luca  (devs)  list eventsites --all-namespaces  →  no
sara  (sre)   list eventsites --all-namespaces  →  no
paolo (admins)                                  →  yes
```

Both personas *can* list `eventsites` in `demo-system`; it is only the cluster-wide list they are
denied. So filmed as luca or sara the page draws an **empty table**, and these beats fail:

- ch4 beat 5 (`Marta's page shows it too, failing`) and beat 9 (`One page for every event site`)
- ch5 beat 2 (`Progressing` → `Failing` on the page) and beat 8 (the healthy row)

Two honest fixes, both outside these recorders:

1. **Film the page beats as an admin.** The ch4 caption already calls it *Marta's* page, and chapter 3
   builds and verifies it as marta (`rec_ch3.py` → `persona="marta"`). This needs a third segment per
   chapter, since `rc.run` films one take as one persona.
2. **Make chapter 3's RESTAction read its own namespace** — `/apis/composition.krateo.io/v0-1-0/
   namespaces/demo-system/eventsites`. A chapter-3 artifact change, and it changes what the page means
   (one namespace, not the cluster).

This is a decision, not a defect to patch, so both preflights gate on it and name both options rather
than weakening the page gates. The one assumption worth confirming in the first minute after B1 is
fixed: open `/event-health` as luca and look. If rows appear, the caller-identity reasoning is wrong and
the gate can be dropped.

### Not red, but know about it

- **Chapter 4 beat 11's wait is uncapped by design.** Config Connector's resync interval is whatever
  the installed 1.99.0 defaults to — the ComputeInstance carries no
  `cnrm.cloud.google.com/reconcile-interval-in-seconds` annotation, and neither the CRD nor the
  controller sets one. The recorder allows two hours and captions the real time. If a rehearsal shows
  the default is too long to film, the fix is in chapter 2's blueprint (annotate the ComputeInstance),
  not in the recorder.
- **`gcloud` must be authenticated** for chapter 4 segment 2: it proves the VM is gone, and then back,
  with `gcloud compute instances describe … --project <gcp-project>`. The recorder is loud if
  the read is neither a clean describe nor a clean not-found.
- **Do not run two takes against the same persona profile at once.** The profiles are persistent
  Playwright contexts (`pw-profile-luca`, `pw-profile-sara`); two processes on one directory conflict.
