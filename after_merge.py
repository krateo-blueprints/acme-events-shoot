#!/usr/bin/env python3
"""Everything between a merged change request and a filmed second segment, in one command.

    python3 after_merge.py event-feedback --chapter 1 --mode agent

A builder publish ends on a change request. Once a person merges it, four things have to happen before
the next segment can be filmed, and three of them are waits of unpredictable length:

    1. the release workflow runs            — minutes, and longer when Actions is busy
    2. index-package adds the chart         — and is SILENT when it refuses (see below)
    3. GitHub Pages rebuilds the index      — a minute or two more
    4. the portal's catalogue re-reads it   — so the Marketplace tile appears

This watches all four, says which one it is on, and only then films the segment. It writes nothing to
the cluster itself: the filming is rec_ch1.py's --from-register, which drives the product's own
Register and Create and stops at each blast-radius confirm the same way a person would.

WHY IT CHECKS THE INDEX LOG AND NOT THE RUN'S COLOUR. Every Marketplace index refusal is a
`::warning::` followed by `exit 0`, so the release goes GREEN while the chart is silently left out.
Four independent gates refuse, in this order: the index-package job not existing at all (repos seeded
before 2026-10-05T11:33Z have none); a missing values.schema.json, compositiondefinition.yaml or https
icon; a name the index already holds from another source-repo; and a chart still carrying the literal
CHART_VERSION, which is a page set and excluded by design. So this reads index-package's own log and
tells you which gate refused, rather than reporting a green run as success.

Nothing here merges anything. The merge is a person's decision and stays one.
"""
import argparse
import json
import subprocess
import sys
import time

import rec_common as rc

ORG = "krateo-blueprints"
INDEX = "https://krateo-blueprints.github.io/charts/blueprints/index.yaml"


def sh(*a, timeout=120):
    r = subprocess.run(a, capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def say(step, msg):
    print(f"  [{step}] {msg}", flush=True)


def merged(repo):
    _, out, _ = sh("gh", "pr", "view", "1", "-R", repo, "--json", "state", "--jq", ".state")
    return out == "MERGED"


def release_run(repo):
    """The release run for the push to main, or None."""
    _, out, _ = sh("gh", "run", "list", "-R", repo, "--limit", "10", "--json",
                   "databaseId,name,event,headBranch,status,conclusion")
    for r in json.loads(out or "[]"):
        if r["name"] == "release" and r["event"] == "push" and r["headBranch"] == "main":
            return r
    return None


def index_verdict(repo, run_id):
    """What index-package decided, read from its own log — not from the run's colour."""
    _, out, _ = sh("gh", "run", "view", str(run_id), "-R", repo, "--json", "jobs")
    jobs = {j["name"]: j for j in json.loads(out or "{}").get("jobs", [])}
    if "index-package" not in jobs:
        return "absent", "this repo was seeded before index-package existed — republish it"
    job = jobs["index-package"]
    if job["status"] != "completed":
        return "running", job["status"]
    _, log, _ = sh("gh", "api", f"repos/{repo}/actions/jobs/{job['databaseId']}/logs", timeout=180)
    # `##[warning]` is what the runner EMITS. `::warning::` is the workflow's own source, and every
    # `run:` block is echoed into the log verbatim, so a scan for `::warning::` matches the *unreached*
    # branches of the script and reports a refusal that never happened. That is exactly what this did on
    # krateo-blueprints/event-feedback run 37413276858: it read the first echoed `echo "::warning::..."`
    # and called the token unset, while index-package had in fact SUCCEEDED.
    for line in log.splitlines():
        if "##[warning]" in line and "index" in line.lower():
            return "refused", line.split("##[warning]", 1)[1].strip()
    # index-package passing is not the chart being listed: the `index` job that actually writes gh-pages
    # runs after it, and can fail on its own. Its conclusion is the one that decides.
    idx = jobs.get("index") or jobs.get("index / publish")
    if idx and idx.get("conclusion") not in (None, "success", "skipped"):
        return "refused", f"the index job finished {idx['conclusion']} — read its log, nothing was listed"
    return "ok", (idx or {}).get("conclusion", "?")


def in_index(name):
    try:
        import urllib.request
        import yaml
        y = yaml.safe_load(urllib.request.urlopen(INDEX, timeout=30))
        return name in (y.get("entries") or {})
    except Exception as e:
        say("index", f"could not read the index: {type(e).__name__}")
        return False


def wait(label, predicate, timeout, every=30):
    t0 = time.time()
    while time.time() - t0 < timeout:
        got = predicate()
        if got:
            say(label, f"yes, after {time.time() - t0:.0f}s")
            return got
        say(label, f"not yet, {time.time() - t0:.0f}s")
        time.sleep(every)
    raise SystemExit(f"TIMED OUT waiting for {label} after {timeout}s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name", help="the controller's name, which is also its repository")
    ap.add_argument("--chapter", type=int, default=1)
    ap.add_argument("--mode", choices=["hand", "agent"], default="hand")
    ap.add_argument("--org", default=ORG)
    ap.add_argument("--no-film", action="store_true", help="wait and report, film nothing")
    a = ap.parse_args()
    repo = f"{a.org}/{a.name}"

    say("merge", f"{repo} PR #1")
    if not merged(repo):
        raise SystemExit(f"NOT MERGED. A person merges it:\n    gh pr merge 1 -R {repo} --merge")
    say("merge", "merged")

    run = wait("release", lambda: release_run(repo), 900)
    while run["status"] != "completed":
        say("release", f"{run['status']}…")
        time.sleep(30)
        run = release_run(repo)
    say("release", f"{run['conclusion']}")

    verdict, detail = index_verdict(repo, run["databaseId"])
    say("index-package", f"{verdict}: {detail}")
    if verdict == "refused":
        raise SystemExit("The chart is released but NOT in the Marketplace index. Fix the cause above "
                         "and re-release; do not film a Register beat that has no tile.")
    if verdict == "absent":
        raise SystemExit("No index-package job in this run. Republish from a freshly seeded repo.")

    wait("tile", lambda: in_index(a.name), 900, every=45)

    if a.no_film:
        say("done", "the chart is in the index; filming skipped as asked")
        return
    out = f"takes/ch{a.chapter}-{'b' if a.mode == 'agent' else 'a'}-seg2"
    say("film", f"rec_ch1.py --from-register --name {a.name} -> {out}")
    code = subprocess.call([sys.executable, "rec_ch1.py", out, "--name", a.name, "--from-register"],
                           env={**__import__("os").environ, "CAPTIONS": "off", "CUT_WAIT": "1"})
    raise SystemExit(code)


if __name__ == "__main__":
    main()
