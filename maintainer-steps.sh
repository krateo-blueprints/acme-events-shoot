#!/usr/bin/env bash
# Every step that needs the maintainer's hands, in order. Each block is independent and safe to
# copy-paste whole. Run a block only when the line above it says it is due.
set -euo pipefail

KUBE_CONTEXT="${KUBE_CONTEXT:?set KUBE_CONTEXT to your kubectl context}"
K="kubectl --kubeconfig=$HOME/.kube/config --context=$KUBE_CONTEXT"
