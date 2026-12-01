#!/bin/sh
KUBE_CONTEXT="${KUBE_CONTEXT:?set KUBE_CONTEXT to your kubectl context}"
exec kubectl --kubeconfig $HOME/.kube/config --context "$KUBE_CONTEXT" "$@"
