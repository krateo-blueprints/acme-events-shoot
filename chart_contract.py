"""Does a published blueprint chart actually CONSUME its own values.schema.json?

WHY THIS EXISTS. On 2026-10-06 chapter 2 track A shipped a finished video narrating "what a team sets:
image, replicas, resources, health check path, survey title, machine type" over a chart that reads none
of them. Every gate chapter 2 had passed: the schema really did carry the six properties, the lint really
was clean, and the create form preview really did render all six labels. The form renders from the
schema — so the SCHEMA IS NOT THE CONTRACT. The chart's templates are. event-site:0.1.0 declares the six
and references only `.Values.AsMap` and `.Values.global`; its templates/deployment.yaml is still the
32-line placeholder the Composer wrote when the Deployment was placed, with the image hardcoded and no
resources block and no probes. Chapters 4-A and 5-A are both premise-dead against it: there is no
resources block for the apiserver to refuse and no probe to fail.

TWO INSTRUMENTS, weakest first:

  values_referenced()  every `.Values.<path>` any template mentions. Cheap, and catches the whole class
                       of failure above — a schema property that no template names can never reach a
                       rendered object.
  render_differs()     THE STRONGER ONE, and the one to prefer: render the chart twice, once with the
                       values set and once without, and compare. A template can mention a value and
                       still throw it away; only the rendered output settles it. event-site renders
                       BYTE-IDENTICALLY with all six values set and with none (verified 2026-10-06).

THE krateo:gate. A Composer-authored chart wraps each gated resource in a `lookup`-based block compiled
from architecture.yaml, and `helm template` DISABLES lookup — so `$gate` is false and the resource is
omitted from the render entirely. Under plain `helm template` event-site emits no Deployment at all, and
a diff of two such renders would be identical for the wrong reason. render_differs() therefore works on a
SCRATCH COPY whose gate lines are neutralised, so the body renders and the comparison means something.
The published chart is never touched.

Read-only throughout: `helm pull` fetches and unpacks, `helm template` renders locally. Neither needs a
cluster and neither installs anything.
"""
import os
import re
import shutil
import subprocess
import tempfile

# The lines a Composer-generated krateo:gate uses to consult the cluster. Neutralised on a scratch copy so
# the gated body renders under `helm template`, which has no lookup.
_GATE_LINES = (
    re.compile(r'^\{\{- \$dep\d+ := lookup .*$', re.M),
    re.compile(r'^\{\{- \$ok\d+ :?= .*$', re.M),
    re.compile(r'^\{\{- range \(dig "status" "conditions".*$', re.M),
    re.compile(r'^\{\{- if not \$ok\d+ -\}\}.*$', re.M),
)


def pull(url, version, dest=None):
    """Unpack a chart from its OCI url. Returns the chart directory. Read-only."""
    dest = dest or tempfile.mkdtemp(prefix="chart-contract-")
    r = subprocess.run(["helm", "pull", url, "--version", version, "--untar", "--untardir", dest],
                       capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        raise SystemExit(f"cannot read the chart {url}:{version} — {(r.stdout + r.stderr).strip()[:300]}")
    d = os.path.join(dest, url.rstrip("/").rsplit("/", 1)[-1])
    if not os.path.isdir(d):
        raise SystemExit(f"{url}:{version} unpacked but {d} is not there — is the chart named differently?")
    return d


def values_referenced(chart_dir):
    """Every `.Values.<path>` mentioned anywhere under templates/, as a set."""
    found = set()
    tdir = os.path.join(chart_dir, "templates")
    for root, _, files in os.walk(tdir):
        for f in files:
            body = open(os.path.join(root, f), errors="replace").read()
            found |= {m.group(1) for m in re.finditer(r"\.Values\.([A-Za-z0-9_.]+)", body)}
    return found


def unreferenced(chart_dir, properties):
    """Which of `properties` no template mentions. Dotted paths are matched as prefixes, so
    `resources` counts as referenced when a template names `resources.cpuRequest`."""
    refs = values_referenced(chart_dir)
    out = []
    for p in properties:
        if not any(r == p or r.startswith(p + ".") or p.startswith(r + ".") for r in refs):
            out.append(p)
    return out


def chart_name(chart_dir):
    """The chart's own name, as helm reads it — which is what its `# Source:` markers carry. Not the
    directory's basename, which can differ."""
    for line in open(os.path.join(chart_dir, "Chart.yaml"), errors="replace"):
        m = re.match(r"^name:\s*(\S+)", line)
        if m:
            return m.group(1).strip("'\"")
    raise SystemExit(f"{chart_dir}/Chart.yaml has no name: field")


def _ungate(chart_dir):
    """A scratch copy whose krateo:gate lines are neutralised, so gated bodies render under
    `helm template`. The published chart is never modified.

    Returns (scratch_dir, gated_rel_paths) — the templates that carried a gate, so the caller can CHECK
    that neutralising it actually worked. See _assert_ungated."""
    scratch = os.path.join(tempfile.mkdtemp(prefix="chart-ungated-"), os.path.basename(chart_dir))
    shutil.copytree(chart_dir, scratch)
    tdir = os.path.join(scratch, "templates")
    gated = []
    for root, _, files in os.walk(tdir):
        for f in files:
            p = os.path.join(root, f)
            body = open(p, errors="replace").read()
            if "krateo:gate" not in body:
                continue
            gated.append(os.path.relpath(p, tdir))
            for rx in _GATE_LINES:
                body = rx.sub("", body)
            open(p, "w").write(body)
    return scratch, gated


def _assert_ungated(chart_dir, rendered, gated):
    """Every template that carried a krateo:gate must actually appear in the ungated render.

    WHY THIS IS NOT OPTIONAL. _GATE_LINES is anchored to the shapes the Composer generates today. If any
    of them changes, _ungate silently neutralises NOTHING: the gate stays, `helm template` has no lookup,
    the gated Deployment is omitted from BOTH renders, and render_differs then reports a difference that
    came only from the UNGATED resources — surveyTitle through the Form, machineType through the
    ComputeInstance. It returns True and assert_consumes prints a green while image, resources.* and
    probePath reach nothing at all. A FALSE GREEN, which is the dangerous direction: for chapter 5,
    probePath reaching nothing is the whole chapter. (Found by ch4b-record, 2026-10-06, by monkeypatching
    _ungate to the identity and re-running against meetup-site: differs=True on 8 diff lines, with cpu and
    the probe path in none of them.)

    MATCH THE `# Source:` MARKER, not the kind. architecture.yaml embeds the graph descriptor as a literal
    string that contains both `kind: Deployment` and `template: templates/deployment.yaml`, so either of
    those passes a naive substring check even when no Deployment document rendered at all."""
    name = chart_name(chart_dir)
    missing = [g for g in gated if f"# Source: {name}/templates/{g}" not in rendered]
    if missing:
        raise SystemExit(
            f"CHART CONTRACT: ungating {name} did not restore {missing} — the krateo:gate shape has "
            "changed and chart_contract._GATE_LINES no longer matches it, so those documents rendered "
            "for neither comparison and any difference found came only from the UNGATED resources. "
            "This would report a green while the gated values reach nothing. Update _GATE_LINES against "
            f"the current generated block in {chart_dir}/templates/{missing[0]} before trusting any "
            "result from this chart.")


def render(chart_dir, values_yaml=None, name="x", namespace="demo-system"):
    """`helm template` the chart, optionally with a values file. Returns the manifests as text."""
    cmd = ["helm", "template", name, chart_dir, "--namespace", namespace]
    if values_yaml:
        cmd += ["-f", values_yaml]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        raise SystemExit(f"cannot render {chart_dir} — {(r.stdout + r.stderr).strip()[:400]}")
    return r.stdout


def render_differs(chart_dir, values_yaml):
    """Does setting these values change ANYTHING the chart renders?

    Returns (differs, diff_text). False means not one of the values reaches a rendered object, whatever
    the schema promises — which is the defect this module exists for."""
    ungated, gated = _ungate(chart_dir)
    before = render(ungated)
    after = render(ungated, values_yaml)
    # The gate must really be off, in BOTH renders, or the comparison below is meaningless.
    _assert_ungated(chart_dir, before, gated)
    _assert_ungated(chart_dir, after, gated)
    if before == after:
        return False, ""
    import difflib
    diff = "\n".join(difflib.unified_diff(before.splitlines(), after.splitlines(),
                                          "without the values", "with the values", lineterm="", n=0))
    return True, diff


def values_file(values):
    """A dict written where helm can read it. JSON is valid YAML, so no yaml dependency."""
    import json
    fd, path = tempfile.mkstemp(prefix="chart-values-", suffix=".yaml")
    with os.fdopen(fd, "w") as f:
        json.dump(values, f)
    return path


def assert_consumes(url, version, properties, values_yaml=None, values=None, what="this chapter"):
    """THE GATE. Refuse to film unless the published chart really consumes the properties named.

    `properties` are the schema paths the captions promise a person can set. `values_yaml` (a path) or
    `values` (a dict) turns on the stronger instrument: a render with those values must differ from one
    without."""
    chart = pull(url, version)
    if values and not values_yaml:
        values_yaml = values_file(values)
    gaps = unreferenced(chart, properties)
    if gaps:
        raise SystemExit(
            f"CHART CONTRACT: {url}:{version} declares {gaps} in its values.schema.json but no template "
            f"under templates/ ever references them (it references: {sorted(values_referenced(chart))}). "
            f"{what} sets those values in a form and expects them in a rendered object, so nothing it "
            "films can happen. The schema is not the contract — the templates are. Fix the blueprint so "
            "its templates read its own values, and republish; do not film a staged result.")
    if values_yaml:
        differs, diff = render_differs(chart, values_yaml)
        if not differs:
            raise SystemExit(
                f"CHART CONTRACT: {url}:{version} renders BYTE-IDENTICALLY with {values_yaml} applied and "
                "without it — its templates mention these values but discard them, so nothing a person "
                f"types reaches a rendered object. {what} cannot be filmed against it.")
        print(f"  ✓ {url}:{version} consumes its own schema: setting the values changes the render "
              f"({len(diff.splitlines())} diff lines)")
    else:
        print(f"  ✓ {url}:{version} references every property {what} sets ({sorted(properties)})")
    return chart

def assert_page_version_matches(restaction, ra_namespace, blueprint, bp_namespace, plural=None):
    """A page's RESTAction must ask for the API version its blueprint actually serves.

    WHY. The served apiVersion IS the chart version: core-provider derives
    `composition.krateo.io/v<chart version, dots as dashes>` from `spec.chart.version` (verified across
    32 distinct chart versions on the demo cluster, 2026-10-06 — 0.1.0 -> v0-1-0, 0.2.47 -> v0-2-47). A health page
    hardcodes that version in its RESTAction path, e.g.
    `GET /apis/composition.krateo.io/v0-1-0/eventsites`. So republishing the blueprint at a NEW version
    silently breaks the page: it asks for a version nobody serves, gets nothing, and draws an empty
    table. No error, no gate — the page simply has no rows, which looks exactly like "no instances yet".

    REFUSES ON ABSENCE, NOT ONLY ON MISMATCH. A missing RESTAction would otherwise pass this check by
    having no version to disagree with — the same "absence and correctness produce the same observation"
    trap that `_assert_ungated` closes one level up. (ch4b-record's requirement, and their own situation:
    their page exists only as an unmerged draft.)

    Read-only. `ra_namespace` is where the RESTAction lives (krateo-system once installed,
    krateo-preview while it is still a draft)."""
    import json as _json
    import rec_common as rc

    def kget(*a):
        r = subprocess.run(rc.KUBECTL + list(a), capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            return None
        return r.stdout

    raw = kget("-n", ra_namespace, "get", "restactions.templates.krateo.io", restaction, "-o", "json")
    if raw is None:
        raise SystemExit(
            f"PAGE VERSION: no RESTAction {ra_namespace}/{restaction} on the cluster. This check cannot "
            "pass by finding nothing — an absent page has no version to disagree with, and a page that "
            "is not installed cannot be the one the take films. Install it, or name the namespace it is "
            "really in (a draft lives in krateo-preview).")
    paths = [st.get("path", "") for st in (_json.loads(raw).get("spec") or {}).get("api") or []]
    if not paths:
        raise SystemExit(f"PAGE VERSION: {ra_namespace}/{restaction} has no api stages — nothing reads "
                         "the blueprint, so the page cannot show its instances.")

    cd = kget("-n", bp_namespace, "get", "compositiondefinition", blueprint, "-o", "json")
    if cd is None:
        raise SystemExit(f"PAGE VERSION: no CompositionDefinition {bp_namespace}/{blueprint} — cannot "
                         "tell which version is served, so the page's path cannot be checked.")
    st = (_json.loads(cd).get("status") or {})
    served, resource = st.get("apiVersion", ""), st.get("resource", "")
    if not served:
        raise SystemExit(f"PAGE VERSION: {bp_namespace}/{blueprint} has no status.apiVersion yet — it "
                         "has not finished reconciling, so what it serves is not yet known.")

    want = plural or resource
    mine = [pth for pth in paths if want and want in pth]
    if not mine:
        raise SystemExit(f"PAGE VERSION: no stage of {ra_namespace}/{restaction} reads {want!r} "
                         f"(its stages are {paths}). The page does not list this blueprint at all.")
    bad = [pth for pth in mine if f"/{served}/" not in pth]
    if bad:
        raise SystemExit(
            f"PAGE VERSION: {ra_namespace}/{restaction} asks for {bad}, but {bp_namespace}/{blueprint} "
            f"now serves {served}. The page will return no rows and draw an empty table — silently. "
            "Either republish the blueprint at the version the page was written against, or re-author "
            "the page's RESTAction path and re-publish the page.")
    print(f"  ✓ {ra_namespace}/{restaction} reads {served} — the version {blueprint} serves")
    return served

def assert_rendered_markers(composition, namespace, markers):
    """Prove the chart the CLUSTER rendered is the republished one — a check that fails on absence.

    WHY NOT status.apiVersion. The obvious post-republish check is that the CompositionDefinition still
    serves the expected version. It cannot fail: the served apiVersion is derived from the chart VERSION,
    so a republish at the same version and a chart that was never re-pulled at all produce the identical
    string. Correctness and absence look the same — the trap that has cost this workstream three times.
    (ch4b-record, 2026-10-06.)

    WHAT THIS DOES INSTEAD. It reads the objects the composition actually rendered and requires the
    MARKERS only the new chart can produce. The old event-site chart shipped `title: ""`,
    `spec: {}` and `selector: {}`; the republished one renders a real title from .Values.surveyTitle, a
    machineType from .Values.machineType and a real selector. Zero old markers, at least one new.

    IT DOES NOT NEED THE GATED DEPLOYMENT. Only templates/deployment.yaml sits behind the krateo:gate, so
    a composition renders its Form, Service and ComputeInstance immediately — before any dependency is
    Ready. That is what makes this runnable while the FormConfiguration and the project-id annotation are
    still missing, and it is why it is not simply a weaker gate 2.

    `markers` is a list of (resource, dotted path into the object, expected). `expected` may be an exact
    value, a compiled regex, or a predicate. A resource with no object, or a path that is absent, FAILS —
    it is never read as "not yet", whichever form is used."""
    import json as _json
    import rec_common as rc

    def dig(obj, path):
        for k in path.split("."):
            if not isinstance(obj, dict) or k not in obj:
                return None
            obj = obj[k]
        return obj

    bad, seen = [], []
    for resource, path, want in markers:
        r = subprocess.run(rc.KUBECTL + ["-n", namespace, "get", resource,
                                         "-l", f"krateo.io/composition-name={composition}", "-o", "json"],
                           capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            bad.append(f"{resource}: cannot be read ({r.stderr.strip()[:120]})")
            continue
        items = _json.loads(r.stdout).get("items") or []
        if not items:
            bad.append(f"{resource}: the composition rendered none — the chart that ran did not place it")
            continue
        got = dig(items[0], path)
        seen.append(f"{resource}.{path}={got!r}")
        # `want` may be an exact value, a compiled regex, or a predicate. The looser forms exist for
        # fields a controller may normalise on admission — KCC runs a "generic defaulter" webhook over
        # every ComputeInstance — where an exact match would fail on a value that is actually correct.
        # An ABSENT field still fails whatever the form, because dig() returns None and none of the three
        # matches it by accident.
        if got is None:
            bad.append(f"{resource}.{path} is absent — the template that renders it did not run")
        elif hasattr(want, "search"):
            if not want.search(str(got)):
                bad.append(f"{resource}.{path} is {got!r}, expected to match {want.pattern!r}")
        elif callable(want):
            if not want(got):
                bad.append(f"{resource}.{path} is {got!r}, which the marker rejects")
        elif got != want:
            bad.append(f"{resource}.{path} is {got!r}, expected {want!r}")
    if bad:
        raise SystemExit(
            "REPUBLISH DID NOT LAND: the objects this composition rendered do not carry the new chart's "
            f"markers — {bad}. Read: {seen}. The cluster is still running the old chart, whatever its "
            "version string says. Do not film against it.")
    print(f"  ✓ the cluster rendered the republished chart ({'; '.join(seen)})")
    return seen

def _chart_values(chart_dir):
    """The chart's own values.yaml, as a dict. Empty when absent or unreadable."""
    import yaml
    f = os.path.join(chart_dir, "values.yaml")
    if not os.path.isfile(f):
        return {}
    try:
        return yaml.safe_load(open(f, errors="replace")) or {}
    except Exception:
        return {}


def _dig(d, dotted):
    for k in dotted.split("."):
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


def assert_boot_images_resolve(chart_dir):
    """Every GCP image family a chart names must actually exist in GCP — and must be NAMEABLE at all.

    WHY THIS EXISTS. Nothing in the pipeline checked it. `rec_fixtures.check_images` resolves CONTAINER
    images against their registry, which is the right check for the thing it looks at — but a
    ComputeInstance's boot disk names a GCP image FAMILY, in a different namespace of names, resolved by a
    different API, and no gate looked at it at all. `debian-cloud/debian-11` reached BOTH tracks' charts
    that way; Debian 11 is retired, and a chart naming a dead family publishes clean, installs clean, and
    produces a ComputeInstance that can never reconcile.

    WHY IT REFUSES ON ABSENCE. The first version scanned for a LITERAL `external: <project>/<family>`.
    When meetup-site parameterised that line to `external: {{ .Values.bootImage }}` — a good change, since
    debian-13 is out and 12 will rot too — the scan matched nothing, reported "no families named" and
    PASSED. Absence reading as green, in the check written to catch exactly that. (Found by ch4b-record
    via team-lead, 2026-10-06; the sixth instance of that shape in one day, and the first where
    parameterising a value blinded a working gate without anyone touching the gate.)

    So now: a templated value is followed through values.yaml, an `external:` this cannot reduce to a
    concrete `<project>/<family>` is a REFUSAL rather than a skip, and a chart that declares a
    ComputeInstance while naming no boot image at all is a refusal too. Read-only throughout."""
    vals = _chart_values(chart_dir)
    tdir = os.path.join(chart_dir, "templates")
    # THE CHART MUST BE THERE AT ALL. Without this, a path that does not exist — a stale scratch dir, a
    # pull that failed, a typo — walks zero files, finds zero ComputeInstances, prints "nothing to
    # resolve" and PASSES. That is the same absence-reads-as-green failure this function exists to catch,
    # one level up, and I hit it by accident on 2026-10-06 running the gate against a directory that had
    # been cleaned up underneath me. A check that could not run proves nothing.
    if not os.path.isdir(tdir):
        raise SystemExit(f"BOOT IMAGE: {chart_dir} has no templates/ — there is no chart here to check. "
                         "Passing would mean reporting green for a chart nobody looked at.")
    if not [f for _, _, fs in os.walk(tdir) for f in fs]:
        raise SystemExit(f"BOOT IMAGE: {tdir} is empty — there is no chart here to check.")
    resolved, unresolved, has_vm = [], [], []
    for root, _, files in os.walk(tdir):
        for f in files:
            rel = os.path.relpath(os.path.join(root, f), tdir)
            body = open(os.path.join(root, f), errors="replace").read()
            if re.search(r"^\s*kind:\s*ComputeInstance\s*$", body, re.M):
                has_vm.append(rel)
            # Each sourceImageRef's own `external:`, taken from the text that follows it.
            for m in re.finditer(r"sourceImageRef:\s*\n\s*external:\s*(.+)$", body, re.M):
                raw = m.group(1).strip().strip('"\'')
                lit = re.fullmatch(r"([a-z0-9-]+)/([a-z0-9-]+)", raw)
                if lit:
                    resolved.append((rel, lit.group(1), lit.group(2), raw))
                    continue
                tpl = re.fullmatch(r"\{\{-?\s*\.Values\.([A-Za-z0-9_.]+)\s*-?\}\}", raw)
                if tpl:
                    got = _dig(vals, tpl.group(1))
                    lit2 = re.fullmatch(r"([a-z0-9-]+)/([a-z0-9-]+)", str(got or "").strip())
                    if lit2:
                        resolved.append((rel, lit2.group(1), lit2.group(2),
                                         f"{raw} -> values.yaml {tpl.group(1)}={got!r}"))
                    else:
                        unresolved.append(f"{rel}: {raw} -> values.yaml {tpl.group(1)}={got!r}, "
                                          "which is not <project>/<family>")
                    continue
                unresolved.append(f"{rel}: external: {raw} is neither a literal <project>/<family> "
                                  "nor a .Values reference this can follow")
    if unresolved:
        raise SystemExit(
            f"BOOT IMAGE: {unresolved}. This gate cannot vouch for an image family it cannot name, and "
            "passing here would mean reporting green for a value nobody checked — which is how a retired "
            "family reached two charts. Give the template a literal, or a .Values key with a concrete "
            "default in values.yaml.")
    if has_vm and not resolved:
        # SAY WHAT WAS FOUND AND WHAT WOULD RESOLVE IT. The risk with refuse-and-be-taught is not that it
        # fires — it is that it fires with a message that makes bypassing look faster than fixing, and
        # then it gets bypassed. So name the bootDisk construct actually present, and state plainly the
        # one shape this understands. (ch4b-record, 2026-10-06.)
        found = set()
        for root, _, files in os.walk(tdir):
            for f in files:
                body = open(os.path.join(root, f), errors="replace").read()
                found |= {m.group(1) for m in re.finditer(r"\b(sourceRef|sourceDiskRef|source|snapshot|"
                                                         r"sourceImageRef|initializeParams|bootDisk)\s*:", body)}
        saw = ", ".join(sorted(found)) or "no bootDisk keys at all"
        raise SystemExit(
            f"BOOT IMAGE: {has_vm} declare a ComputeInstance but name no image family this gate can "
            f"resolve. Under bootDisk it found: {saw}. This gate resolves exactly one shape — "
            "`bootDisk.initializeParams.sourceImageRef.external: <project>/<family>`, literal or via a "
            "`.Values` key with a concrete default. A boot disk sourced another way (an existing disk, a "
            "snapshot) is legitimate and this gate simply cannot read it yet: say so and it takes two "
            "lines to teach. What it will not do is pass on a construct it cannot read, because that is "
            "indistinguishable from passing on one that is fine — which is how a retired image family "
            "reached two charts and a filmed chapter.")
    for where, project, family, how in resolved:
        r = subprocess.run(["gcloud", "compute", "images", "describe-from-family", family,
                            "--project", project, "--format", "value(name)"],
                           capture_output=True, text=True, timeout=120)
        if r.returncode == 0:
            print(f"  ✓ {where}: {project}/{family} resolves ({r.stdout.strip()})  [{how}]")
            continue
        blob = (r.stdout + r.stderr).strip()
        if "not found" not in blob.lower():
            raise SystemExit(f"BOOT IMAGE: cannot ask GCP about {project}/{family} ({blob[:200]}). "
                             "Without an answer there is no way to know whether the VM can come up.")
        avail = subprocess.run(["gcloud", "compute", "images", "list", "--project", project,
                                "--format", "value(family)"], capture_output=True, text=True, timeout=120)
        fams = sorted(set(avail.stdout.split()))
        stem = re.match(r"[a-z]+", family)
        near = [x for x in fams if stem and x.startswith(stem.group(0))]
        raise SystemExit(
            f"BOOT IMAGE: {where}: {project}/{family} does not exist — {project} serves "
            f"{near or fams[:8]}" + ("" if near else f" (and {len(fams) - 8} more)") +
            ". A ComputeInstance naming a retired family never reconciles, and the chart publishes and "
            "installs clean first, so it fails at the end of a wait. Fix the blueprint.")
    if not has_vm and not resolved:
        print("  · no ComputeInstance and no boot image in this chart — nothing to resolve")
    return resolved
