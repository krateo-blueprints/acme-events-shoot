#!/bin/sh
# Part C: full removal of the mongodb and petstore blueprints from the demo cluster and GitHub.
# Order: compositions -> CompositionDefinitions -> repos -> chart packages. Stops at the first failure.
# Never touches krateo-clickstack-mongodb or the mongodb-operator.
set -eu
KUBE_CONTEXT="${KUBE_CONTEXT:?set KUBE_CONTEXT to your kubectl context}"
K="kubectl --kubeconfig $HOME/.kube/config --context $KUBE_CONTEXT"

echo "== C1 delete the three compositions"
$K -n default delete mongodbs.composition.krateo.io my-mongo-db --wait=false
$K -n krateo-system delete mongodbs.composition.krateo.io sample-mongodb --wait=false
$K -n krateo-system delete petstores.composition.krateo.io petstore-api --wait=false
echo "waiting up to 5 min for them to go (helm uninstall by their controllers)"
$K -n default wait --for=delete mongodbs.composition.krateo.io/my-mongo-db --timeout=300s
$K -n krateo-system wait --for=delete mongodbs.composition.krateo.io/sample-mongodb --timeout=300s
$K -n krateo-system wait --for=delete petstores.composition.krateo.io/petstore-api --timeout=300s
echo "check: what they managed is gone"
$K -n default get mongodbcommunity my-mongo-db-6zcwcbwx-mongodb --ignore-not-found
$K -n krateo-system get mongodbcommunity sample-mongodb-46z978d9 --ignore-not-found
$K -n krateo-system get restdefinitions.ogen.krateo.io petstore-pet --ignore-not-found

echo "== C2 delete the two CompositionDefinitions"
$K -n krateo-system delete compositiondefinitions mongodb petstore --wait=false
$K -n krateo-system wait --for=delete compositiondefinitions/mongodb compositiondefinitions/petstore --timeout=300s

echo "== C3 delete the two repositories"
gh repo delete krateo-blueprints/test-mongodb-db --yes && echo "deleted krateo-blueprints/test-mongodb-db"
gh repo delete krateo-platformops/petstore --yes && echo "deleted krateo-platformops/petstore"

echo "== C4 delete the two chart packages"
gh api -X DELETE orgs/krateo-blueprints/packages/container/charts%2Fmongodb && echo "deleted ghcr.io/krateo-blueprints/charts/mongodb"
gh api -X DELETE orgs/krateo-platformops/packages/container/charts%2Fpetstore && echo "deleted ghcr.io/krateo-platformops/charts/petstore"

echo "== done; tell Claude to verify"
