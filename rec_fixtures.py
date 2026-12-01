"""The fixtures a blueprint chapter needs on the cluster, checked BEFORE the browser opens.

WHY THIS EXISTS. On 2026-10-06 rec_ch4_v2.py's preflight passed green — frontend build, namespace,
CompositionDefinition installed, CRD served, name free — on a chapter that could not be filmed at all.
Everything it checked was true; nothing it checked was what the take dies on. The take dies on the
FIXTURES: whether the blueprint's gated resources can ever be rendered, whether the image it deploys
exists, and whether the Configuration its custom resources reference is on the cluster. All three are
read-only questions, all three are answerable in seconds, and all three were left to minute 10 of a
take that creates a composition on camera before it finds out.

Everything here is READ-ONLY: kubectl get, helm pull (registry only), and a registry HEAD. Nothing
writes, so a recorder may call it as often as it likes.

Shared by rec_ch4.py (track A) and rec_ch4_v2.py (track B) — and by any later chapter that films a
blueprint's composition, because the three questions do not depend on the chapter.
"""
import base64
import glob
import json
import os
import re
import subprocess
import tempfile
import urllib.error
import urllib.request

import rec_common as rc


# --- the chart ------------------------------------------------------------------------------------

def chart_ref(blueprint, namespace):
    """{url, version} of the chart a CompositionDefinition installs."""
    cd = json.loads(rc.kget("-n", namespace, "get", "compositiondefinition", blueprint, "-o", "json"))
    return cd["spec"]["chart"]


def pull_chart(chart):
    """Unpack the chart to a temp dir and return it. helm pull talks to the registry, not the cluster;
    the kube flags ride along so every helm in this shoot carries them explicitly."""
    tmp = tempfile.mkdtemp(prefix="fixtures-chart-")
    r = subprocess.run(["helm", "pull", chart["url"], "--version", chart["version"], "--untar",
                        "-d", tmp, "--kubeconfig", rc.KUBECTL[2], "--kube-context", rc.KUBECTL[4]],
                       capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        raise SystemExit(f"FIXTURES: cannot read {chart['url']}:{chart['version']} — "
                         f"{(r.stderr or r.stdout).strip()}. A check that could not run proves nothing.")
    roots = [d for d in glob.glob(os.path.join(tmp, "*")) if os.path.isdir(d)]
    if len(roots) != 1:
        raise SystemExit(f"FIXTURES: expected one chart directory under {tmp}, found {roots}")
    return roots[0]


def templates(chart_dir):
    return sorted(glob.glob(os.path.join(chart_dir, "templates", "*.yaml")))


# --- 1. the gate ----------------------------------------------------------------------------------

GATE_LOOKUP = re.compile(r'lookup\s+"([^"]+)"\s+"([^"]+)"')


def gate_dependencies(chart_dir):
    """[(template, apiVersion, Kind)] for every resource the Composer wrapped in a `krateo:gate`.

    The generated block resolves each dependency with `lookup` and wraps the resource in
    `{{- if $gate }}`. While a dependency is not Ready the resource IS NOT RENDERED — so the apiserver
    never validates it, never refuses it, and never reports it. A chapter whose claim is an apiserver
    refusal has nothing to film until the gate opens."""
    out = []
    for path in templates(chart_dir):
        body = open(path).read()
        if "krateo:gate" not in body:
            continue
        for api_version, kind in GATE_LOOKUP.findall(body):
            out.append((os.path.basename(path), api_version, kind))
    return out


def ready_instances(api_version, kind, namespace=None):
    """(total, ready) instances of a kind, IN ONE NAMESPACE. Read-only.

    SCOPED ON PURPOSE. This used to list -A, so a Ready instance anywhere satisfied a dependency it had
    nothing to do with: on 2026-10-06 chapter 4-A's preflight reported ComputeInstance "1 on the
    cluster, 1 Ready=True" on the strength of track B's VM in demo-system, while spring-summit's own
    ComputeInstance did not exist. A false pass, in the direction that costs a take. Found by
    trackA-preclear. Scoping to the composition would be better still, but its name is not knowable
    before the take creates it — the release namespace is as close as preflight can get."""
    group = api_version.split("/")[0] if "/" in api_version else ""
    target = f"{kind}.{group}" if group else kind
    where = ["-n", namespace] if namespace else ["-A"]
    r = subprocess.run(rc.KUBECTL + ["get", target] + where + ["-o", "json"],
                       capture_output=True, text=True, timeout=90)
    if r.returncode != 0:
        raise SystemExit(f"FIXTURES: cannot list {target}: {(r.stderr or r.stdout).strip()}")
    items = json.loads(r.stdout).get("items") or []
    ready = sum(1 for i in items
                if any(c.get("type") == "Ready" and c.get("status") == "True"
                       for c in ((i.get("status") or {}).get("conditions") or [])))
    return len(items), ready


def check_gate(chart_dir, first_run_ok=False, namespace=None):
    """Refuse when a gated resource's dependencies have never reached Ready on this cluster.

    "This kind has never had a Ready instance here" is not proof it cannot — but it is decisive enough
    that filming a 10-minute wait on it is a waste of a composition, and the message says what to fix."""
    deps = gate_dependencies(chart_dir)
    if not deps:
        print("  ✓ no templates/*.yaml carries a krateo:gate — every resource reaches the apiserver")
        return
    blocked = []
    for template, api_version, kind in deps:
        total, ready = ready_instances(api_version, kind, namespace)
        scope = f"in {namespace}" if namespace else "cluster-wide"
        print(f"    · {template}: waits on {kind} ({api_version}) — {total} {scope}, {ready} Ready=True")
        if ready == 0:
            blocked.append(f"{kind} ({api_version}), required by {template}: "
                           f"{total} instance(s) {scope}, none Ready=True")
    if blocked and first_run_ok:
        # "No instance of this kind has ever reached Ready here" is evidence about the PAST. It was the
        # right refusal while the fixtures were genuinely missing; it is the wrong one on the FIRST run
        # after they are fixed, because the precedent it asks for can only be created by this take.
        # The caller passes first_run_ok ONLY when every precondition it can verify is green, and the
        # take still carries its own mid-flight gate on the real condition — so the cost of being wrong
        # here is a wasted composition, not a false caption.
        print("  ! FIRST RUN: no instance of these kinds has ever reached Ready on this cluster:")
        for b in blocked:
            print(f"      {b}")
        print("    Proceeding because every verifiable precondition is green. If the gate does not open,"
              "\n    the take fails at its own Synced gate after ~10 min, having created a composition"
              "\n    and a real GCP VM. Nothing false is filmed either way.")
        return
    if blocked:
        raise SystemExit(
            "FIXTURES: a gated resource cannot be rendered, so the apiserver will never see it.\n    "
            + "\n    ".join(blocked)
            + "\n  While a dependency is not Ready the Composer's krateo:gate leaves the resource out of\n"
              "  the render entirely — it is not refused, it is absent. Any caption about what Kubernetes\n"
              "  did with that resource would narrate something the recording does not show.\n"
              "  Fix the fixture, do not film around it, and do not create it outside the portal.")
    print("  ✓ every gate dependency has a Ready instance — the gated resources can reach the apiserver")


# --- 2. the Configuration a custom resource references --------------------------------------------

CFG_REF = re.compile(r"^(\s*)configurationRef:\s*(\{\s*\})?\s*$", re.M)


def configuration_refs(chart_dir):
    """[(template, apiVersion, Kind, cfg_name, cfg_namespace_or_None)] for every `configurationRef`.

    oasgen's generated kinds carry a REQUIRED spec.configurationRef naming the Configuration CR that
    holds the API's endpoint and credential. Without it the controller cannot call the API and the
    resource never goes Ready — which, behind a gate, is invisible until the take has already run."""
    out = []
    for path in templates(chart_dir):
        body = open(path).read()
        m = CFG_REF.search(body)
        if not m:
            continue
        api_version = (re.search(r"^apiVersion:\s*(\S+)", body, re.M) or [None, ""])[1]
        kind = (re.search(r"^kind:\s*(\S+)", body, re.M) or [None, ""])[1]
        name = ns = None
        if not m.group(2):  # not the inline empty `configurationRef: {}`
            indent = len(m.group(1))
            for line in body[m.end():].splitlines():
                if not line.strip():
                    continue
                if len(line) - len(line.lstrip()) <= indent:
                    break
                if re.match(r"\s*name:\s*", line):
                    name = line.split(":", 1)[1].strip()
                elif re.match(r"\s*namespace:\s*", line):
                    ns = line.split(":", 1)[1].strip()
        out.append((os.path.basename(path), api_version, kind, name, ns))
    return out


def check_configuration_refs(chart_dir, release_namespace):
    """Refuse when a referenced Configuration is unnamed or absent.

    `configurationRef.namespace` is optional and defaults to the REFERRING resource's own namespace
    (the CRD says so), which is the composition's namespace — not the namespace the portal's Configure
    credentials page writes to. That mismatch is silent and fatal, so it is spelled out here."""
    refs = configuration_refs(chart_dir)
    if not refs:
        print("  ✓ no template references a Configuration")
        return
    bad = []
    for template, api_version, kind, name, ns in refs:
        group = api_version.split("/")[0] if "/" in api_version else ""
        cfg_kind = f"{kind}Configuration"
        target = f"{cfg_kind}.{group}" if group else cfg_kind
        where = ns or release_namespace
        if not name:
            bad.append(f"{template}: {kind} declares an EMPTY configurationRef, but the CRD marks "
                       f"spec.configurationRef.name required — the apiserver will refuse the object")
            continue
        r = subprocess.run(rc.KUBECTL + ["-n", where, "get", target, name, "-o", "name"],
                           capture_output=True, text=True, timeout=60)
        if r.returncode == 0:
            print(f"    · {template}: {kind} → {target}/{name} in {where} — present")
            continue
        blob = r.stdout + r.stderr
        if "NotFound" not in blob and "not found" not in blob:
            raise SystemExit(f"FIXTURES: cannot tell whether {target}/{name} exists in {where}: {blob.strip()}")
        found = subprocess.run(rc.KUBECTL + ["get", target, "-A", "-o",
                                             "jsonpath={range .items[*]}{.metadata.namespace}/{.metadata.name} {end}"],
                               capture_output=True, text=True, timeout=60).stdout.strip()
        bad.append(f"{template}: {kind} references {target}/{name} in {where} — absent. "
                   f"On the cluster: {found or '(none anywhere)'}")
    if bad:
        raise SystemExit(
            "FIXTURES: a Configuration a template references is missing.\n    "
            + "\n    ".join(bad)
            + "\n  Without it the resource never goes Ready, and anything gated on it is never rendered.\n"
              "  NOTE on namespaces: configurationRef with no `namespace` resolves in the REFERRING\n"
              "  object's namespace (the composition's), while the portal's Configure credentials page\n"
              "  writes the Configuration into the RestDefinition's namespace. If those differ, the\n"
              "  chart is what is wrong — say so rather than moving the fixture to fit it.")
    print("  ✓ every Configuration a template references is on the cluster")


# --- 3. the image ---------------------------------------------------------------------------------

IMAGE_LINE = re.compile(r"^\s*image:\s*(\S+)\s*$", re.M)


def chart_images(chart_dir):
    """Every literal image a template deploys (a templated `{{ .Values.image }}` is skipped — the
    take supplies that one and checks it separately)."""
    out = []
    for path in templates(chart_dir):
        for ref in IMAGE_LINE.findall(open(path).read()):
            if "{{" not in ref:
                out.append((os.path.basename(path), ref.strip('"\'')))
    return out


def image_exists(ref):
    """True / False / None (could not ask). ghcr.io only — the shoot deploys nothing else."""
    host, _, rest = ref.partition("/")
    repo, _, tag = rest.rpartition(":")
    if host != "ghcr.io" or not repo or not tag:
        return None
    token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True).stdout.strip()
    req = urllib.request.Request(f"https://ghcr.io/token?scope=repository:{repo}:pull&service=ghcr.io")
    if token:
        req.add_header("Authorization", "Basic " + base64.b64encode(f"x:{token}".encode()).decode())
    try:
        bearer = json.loads(urllib.request.urlopen(req, timeout=30).read())["token"]
        tags_req = urllib.request.Request(f"https://ghcr.io/v2/{repo}/tags/list")
        tags_req.add_header("Authorization", f"Bearer {bearer}")
        return tag in (json.loads(urllib.request.urlopen(tags_req, timeout=30).read()).get("tags") or [])
    except urllib.error.HTTPError as e:
        return False if b"NAME_UNKNOWN" in e.read() else None
    except Exception:
        return None


def check_images(chart_dir, extra=()):
    """Refuse when an image the chart deploys does not exist: the Deployment would never become
    Available, so any Ready=True the chapter ends on is unreachable."""
    refs = chart_images(chart_dir) + [("(the take types it)", r) for r in extra if r]
    if not refs:
        print("  ✓ no literal image in the chart — the take supplies it")
        return
    missing, unknown = [], []
    for where, ref in refs:
        got = image_exists(ref)
        print(f"    · {where}: {ref} — {'exists' if got else 'MISSING' if got is False else 'could not ask'}")
        (missing if got is False else unknown if got is None else []).append(f"{ref} ({where})")
    if missing:
        raise SystemExit("FIXTURES: an image this chart deploys does not exist:\n    "
                         + "\n    ".join(missing)
                         + "\n  The Deployment would stay in ImagePullBackOff, so a chapter that ends on\n"
                           "  Ready=True cannot end. Build and push it, or point the chart at one that exists.")
    if unknown:
        raise SystemExit("FIXTURES: could not ask the registry about:\n    " + "\n    ".join(unknown)
                         + "\n  A check that could not run proves nothing. Verify by hand, then re-run\n"
                           "  with SKIP_IMAGE_CHECK=1 if you are sure.")
    print("  ✓ every image this chart deploys exists in its registry")


# --- all three ------------------------------------------------------------------------------------

def boot_image_of(chart_dir):
    """The GCP image family the chart really boots from, resolving a templated value through values.yaml.

    chart_contract.assert_boot_images_resolve scans the TEMPLATE text, so it goes silent the moment the
    family is parameterised — `external: {{ .Values.bootImage }}` matches no literal and it reports
    "no GCP boot image families named in this chart" and passes. That is the absence-reads-as-green shape,
    in the check written to catch exactly that class. Found on meetup-site 0.3.0, 2026-10-06."""
    import glob as _glob
    for path in templates(chart_dir):
        body = open(path).read()
        m = re.search(r"sourceImageRef:\s*\n\s*external:\s*(\S.*?)\s*$", body, re.M)
        if not m:
            continue
        val = m.group(1)
        ref = re.match(r"\{\{-?\s*\.Values\.([A-Za-z0-9_.]+)\s*-?\}\}", val)
        if ref:
            vals = open(os.path.join(chart_dir, "values.yaml")).read()
            vm = re.search(rf"^{re.escape(ref.group(1))}:\s*\"?([^\"\n]+)\"?\s*$", vals, re.M)
            val = vm.group(1).strip().strip('"') if vm else None
        return os.path.basename(path), val
    return None, None


def check_boot_image(chart_dir):
    """Resolve the chart's real boot image family against GCP, templated or literal. Read-only."""
    where, ref = boot_image_of(chart_dir)
    if not where:
        print("  \u2713 the chart names no GCP boot image")
        return
    if not ref or "/" not in ref:
        raise SystemExit(f"FIXTURES: {where} names a boot image this check could not resolve ({ref!r}). "
                         "A check that could not run proves nothing.")
    project, family = ref.split("/", 1)
    r = subprocess.run(["gcloud", "compute", "images", "describe-from-family", family,
                        "--project", project, "--format", "value(name)"],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise SystemExit(f"FIXTURES: {where} boots from {ref}, which does not resolve "
                         f"({(r.stdout + r.stderr).strip()[:160]}). A ComputeInstance naming a retired "
                         "family never reconciles, and sourceImageRef is immutable once created.")
    print(f"  \u2713 {where} boots from {ref} \u2014 resolves ({r.stdout.strip()})")


def preflight_fixtures(blueprint, blueprint_namespace, release_namespace, extra_images=(), first_run_ok=False):
    """The three checks, in the order a take meets them. Returns the unpacked chart directory."""
    chart = chart_ref(blueprint, blueprint_namespace)
    print(f"  · fixtures for {blueprint} ({chart['url']}:{chart['version']})")
    chart_dir = pull_chart(chart)
    check_configuration_refs(chart_dir, release_namespace)
    if os.environ.get("SKIP_IMAGE_CHECK"):
        print("  ! SKIP_IMAGE_CHECK: the images are unverified — a closing Ready=True rests on a guess")
    else:
        check_images(chart_dir, extra_images)
    check_boot_image(chart_dir)
    check_gate(chart_dir, first_run_ok=first_run_ok, namespace=release_namespace)
    return chart_dir
