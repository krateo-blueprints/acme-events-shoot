#!/bin/sh
# Part B of the builder-hub cleanup: GitHub. Run only after Part A was verified.
# Keeps krateo-blueprints/test-mongodb-db and krateo-platformops/petstore (in use on 057).
set -u

echo "== B1 last old PR and leftover branch"
gh pr close 2 -R krateo-blueprints/test-mongodb-db --delete-branch
gh api -X DELETE repos/krateo-platformops/petstore/git/refs/heads/builder/petstore && echo "deleted builder/petstore"

echo "== B2 delete repositories"
for r in krateo-blueprints/blueprint-daniela \
         krateo-blueprints/blueprints \
         krateo-blueprints/demo-service-catalog \
         krateo-blueprints/krateo-demo-pages \
         krateo-blueprints/demo-destination \
         krateo-platformops/oas; do
  gh repo delete "$r" --yes && echo "deleted $r"
done

echo "== done; tell Claude to verify"
