#!/bin/sh
# Teardown before re-shooting chapter 2 track A. NOT RUN AUTOMATICALLY — read it, then run it.
#
# Order matters: this is [[reshoot-a-published-chapter]]'s five steps, and out of order each one fails
# disguised as something else. Steps 2 and 3 are IRREVERSIBLE (a deleted GitHub repository and a deleted
# GHCR package). Everything the take needs is recreated by the publish and the install.
#
# Verified present on 057 at 2026-10-06 17:2x UTC: all five.
set -eu
KUBE_CONTEXT="${KUBE_CONTEXT:?set KUBE_CONTEXT to your kubectl context}"
K="kubectl --kubeconfig=$HOME/.kube/config --context=$KUBE_CONTEXT"
NAME=event-site
NS=demo-system
ORG=krateo-blueprints

echo "== 1. the CompositionDefinition =="
# snowplow#504 is fixed (1.12.38), so this should delete cleanly. If it hangs on
# finalizer.managedresource.krateo.io, clear the finalizer and re-check — core-provider logs
# "External resource is up to date" and never processes it.
$K -n "$NS" delete compositiondefinition "$NAME" --wait=true --timeout=120s || {
  echo "   delete hung — clearing the finalizer"
  $K -n "$NS" patch compositiondefinition "$NAME" --type merge -p '{"metadata":{"finalizers":null}}'
}

echo "== 1b. the publish claim, BEFORE the repository =="
# Observed 2026-10-06: deleting the repository first, with the claim still live, let
# builder-publish reconcile and RECREATE it mid-teardown — the script's own closing check
# caught it ("still taken by: repository krateo-blueprints/event-site", created during the
# run). The claim owns the Repository CR, so it has to go first or the provider puts the
# repository straight back.
$K -n krateo-system delete builderpublish "publish-$NAME" --ignore-not-found
$K -n krateo-preview delete cm "draft-blueprint-admin-$NAME" --ignore-not-found
sleep 5

echo "== 2. the repository (IRREVERSIBLE) =="
# `gh repo rename` DOES NOT WORK HERE: GitHub keeps a redirect, the builder's git provider follows it,
# and the publish then reports Ready=True on the claim, Available on the repo CR and Synced=True on every
# file localresource WHILE WRITING NOTHING. Entirely green, entirely absent. Delete, do not rename.
gh repo delete "$ORG/$NAME" --yes

echo "== 3. the orphaned GHCR package (IRREVERSIBLE) =="
# Deleting the repo leaves charts/<name> with repository: NONE, and the next release fails
# 403 denied: permission_denied: write_package. The re-created package comes back public and linked.
gh api -X DELETE "orgs/$ORG/packages/container/charts%2F$NAME"

echo "== 4. the leftover status RESTAction =="
# It outlives its CD and has no ownerReferences. The Install confirm applies "2 objects, sequential —
# stops at the first failure", so a stale one silently prevents the CompositionDefinition being created.
$K -n krateo-system delete restaction.templates.krateo.io "$NAME-status" --ignore-not-found


echo
echo "== verify the name is free =="
python3 - <<'PY'
import os, sys
sys.path.insert(0, os.environ.get("REPO_ROOT", os.getcwd()))
import rec_common as rc
taken = rc.name_taken("event-site")
print("  still taken by:", taken if taken else "(nothing — ready to re-publish)")
PY
