#!/bin/sh
# Part A of the builder-hub cleanup on the demo cluster (cluster only; nothing on GitHub).
set -eu
D=$(cd "$(dirname "$0")" && pwd)
KUBE_CONTEXT="${KUBE_CONTEXT:?set KUBE_CONTEXT to your kubectl context}"
K="kubectl --kubeconfig $HOME/.kube/config --context $KUBE_CONTEXT"

echo "== A1 mark the 24 old Repository CRs orphan"
xargs -I{} $K -n krateo-system annotate --overwrite {} krateo.io/deletion-policy=orphan < "$D/old-repository-crs.txt"

echo "== A2 delete the 24 old claims"
xargs $K -n krateo-system delete --wait=false < "$D/old-claims-resources.txt"

echo "== A3 unowned drafts"
$K -n krateo-preview get "$(cat "$D/kinds.txt")" -l 'krateo.io/purpose=preview-draft,!krateo.io/draft-owner' -o name > "$D/unowned-preview.txt"
wc -l < "$D/unowned-preview.txt"
if [ -s "$D/unowned-preview.txt" ]; then
  xargs -n 25 $K -n krateo-preview delete --wait=false < "$D/unowned-preview.txt"
fi

echo "== A4 the 5 extra draft records"
xargs $K -n krateo-preview delete --ignore-not-found < "$D/extra-draft-records.txt"

echo "== A5 the 19 owner-labelled orphan previews"
xargs $K -n krateo-preview delete --wait=false --ignore-not-found < "$D/owned-orphan-preview.txt"

echo "== done; tell Claude to verify before Part B"
