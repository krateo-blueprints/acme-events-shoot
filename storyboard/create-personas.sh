#!/bin/bash
# Creates the three demo personas on the demo cluster as basic.authn Users, the same shape as admin/cyberjoker.
# Asks for each password without echoing it; nothing is written to disk or printed.
set -euo pipefail
KUBE_CONTEXT="${KUBE_CONTEXT:?set KUBE_CONTEXT to your kubectl context}"
K=(kubectl --kubeconfig $HOME/.kube/config --context "$KUBE_CONTEXT" -n krateo-system)

make_user() {
  local user="$1" display="$2" group="$3" pw
  read -r -s -p "Password for ${user}: " pw; echo
  "${K[@]}" create secret generic "${user}-password" --type=kubernetes.io/basic-auth \
    --from-literal=username="${user}" --from-literal=password="${pw}"
  unset pw
  "${K[@]}" apply -f - <<EOF
apiVersion: basic.authn.krateo.io/v1alpha1
kind: User
metadata:
  name: ${user}
  namespace: krateo-system
spec:
  displayName: ${display}
  avatarURL: https://www.gravatar.com/avatar/${user}?d=identicon
  groups: ["${group}"]
  passwordRef:
    name: ${user}-password
    namespace: krateo-system
    key: password
EOF
}

make_user luca  "Luca Bianchi" devs
make_user sara  "Sara Conti"   sre
make_user paolo "Paolo Riva"   admins
echo "done"
