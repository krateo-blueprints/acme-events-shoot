# Builder hub cleanup on the demo cluster: plan (read-only investigation, 2026-10-05)

Goal: the builder hubs show only the six video takes:
pb-v1-20261002-1, pb-v2-20261005-3, bp-v1-20261002-1, bp-v2-20261002-1, cb-v1-20261002-1, cb-v2-20261002-1.

Nothing was changed. Every finding below comes from `kubectl get` on the demo cluster, `gh api`, or reading source code.
The list files referenced below are in this directory:
`<scratchpad>/cleanup/`

## 1. Key facts (the safety argument)

1. **Deleting a claim cannot delete a GitHub repo, close a PR or delete a branch.**
   - The BuilderPublish chart `builder-publish` 1.8.64 has no helm hooks and no `resource-policy`. Its templates are `architecture.yaml`, `localresources.yaml`, `repo.yaml`, `repository.yaml`, `pullrequest.yaml` and `username-secret.yaml`; the last one is not rendered for any claim. Uninstalling a claim deletes only these in-cluster CRs.
   - **RestDefinition `github-provider-kog-repository` on 057 has NO delete verb.** Its verbs are only `create: POST /orgs/{org}/repos`, `get: GET /repos/{org}/{name}` and `update: PATCH /repos/{org}/{name}`, so no `DELETE /repos/...` operation exists for the controller to call. `github-provider-kog-pullrequest` has no delete verb either (create, get, update).
   - rest-dynamic-controller `Delete()` (krateo-platformops source, `internal/controllers/restResources.go`): when `APICallBuilder(..., apiaction.Delete)` finds no delete action, it logs "API action delete not found" and returns nil. That releases the finalizer and makes no external call. Caveat: 057 runs image 0.28.1, and no 0.28.1 tag exists on krateo-platformops/rest-dynamic-controller, so I read main (2026-08-07). The verb-less RestDefinition is the stronger evidence, because it doesn't depend on the controller version.
   - git-provider 0.15.6 (tag read): `Repo.Delete` and `LocalResource.Delete` are both `return nil // noop`. Deleting them leaves the target repo, the branch and any pushed commits alone.
   - Extra safety, not required: unstructured-runtime `worker.go` skips Delete entirely when `krateo.io/deletion-policy: orphan` is set (`ShouldDelete` returns false, and the finalizer is removed without an external call). Step 1 sets this on the 24 old Repository CRs.
2. **Shared repo krateo-blueprints/demo-service-catalog:** 13 old page claims each have their own Repository CR (`publish-<x>-repo`) pointing at the same GitHub repo. Per point 1, deleting any or all of those CRs leaves the GitHub repo in place, so the claims can be deleted in any order. Also shared: `krateo-demo-pages` (service-directory, team-catalog) and `blueprints` (itbench-runner, sock-shop).
3. **The six takes share no repo with any old claim.** Each one publishes to its own repo: krateo-blueprints/{pb-v1-20261002-1, pb-v2-20261005-3, bp-v1-20261002-1, bp-v2-20261002-1} and krateo-platformops/{cb-v1-20261002-1, cb-v2-20261002-1}. No git CR in the cluster belongs to anything but a BuilderPublish.
4. **mongodb:** CompositionDefinition `mongodb` installs `oci://ghcr.io/krateo-blueprints/charts/mongodb` 0.1.2. That GHCR package is linked to the repo **krateo-blueprints/test-mongodb-db**, which is the target of `publish-mongodb`; its PR #1 was merged and its release 0.1.2 built the chart. Two live compositions use it: `default/my-mongo-db` and `krateo-system/sample-mongodb`. The CompositionDefinition reads the chart from GHCR, not from the claim, so **deleting the claim is safe.** **Do NOT delete the repo test-mongodb-db.** It is the chart's source, and the private package's access may be inherited from the repo.
5. **petstore:** CompositionDefinition `petstore` installs `oci://ghcr.io/krateo-platformops/charts/petstore` 0.1.0; the package is linked to krateo-platformops/petstore, whose PR #1 is merged. The composition `krateo-system/petstore-api` is live and renders RestDefinition `petstore-pet` (Ready). There are no Pet CRs. **petstore is in use: keep the CompositionDefinition, the composition, the RestDefinition and the repo.** Deleting the claim `publish-petstore` touches none of them; only the hub row goes away.
6. **publish-pet** targets **krateo-platformops/krateo-oas**, the superseded OAS registry, which has 4 merged PRs of history. The claim never opened a PR (the PR CR shows "API call not found for FindBy"); it only pushed branch `builder/pet`. Delete the claim, **never the repo**.
7. What the hubs read: the blueprint, controller and page hub lists (`builder-prs`, `blueprint-builder-deliverables` and `controller-builder-deliverables` RESTActions) are built from krateo-system LocalResources grouped by `krateo.io/publish`, plus the PullRequest CRs. "Your drafts" (`my-drafts`) is built from draft-record ConfigMaps in krateo-preview. So:
   - deleting a claim removes its hub row;
   - the petstore controller row ALSO comes from draft record `draft-controller-admin-petstore`, which is in state published;
   - four open `dry-pb-v2-*` page records also show under "Your drafts". See step 7.
8. **Unowned drafts**, from RESTAction `krateo-system/unowned-drafts`, are the root Flexes in `krateo-preview` that meet all of these:
   - labelled `krateo.io/purpose=preview-draft`;
   - **without** a `krateo.io/draft-owner` label;
   - named `page-*`;
   - not the child of another Flex.

   Today there are **99 roots**, including c5111, c5112, proof-c and proof-d, the 229-era sandbox sets. The selector `krateo.io/purpose=preview-draft,!krateo.io/draft-owner` in krateo-preview matches exactly **225 objects**: 99 flexes, 92 pageheaders, 11 rows, 8 cards, 7 tables, 6 restactions, 1 piechart and 1 paragraph. None has a finalizer. None of them is referenced by an owned (draft-owner) object. Outside krateo-preview, the only references to the namespace are the portal's own list RESTActions and Listies. **The takes' preview objects all carry `krateo.io/draft-owner=admin`, so the selector cannot match them.**

## 2. Claim table

PR state is from `gh` on 2026-10-05. "Deletes" means what `kubectl delete builderpublish` removes. The in-cluster CRs removed for every claim are: ConfigMap `-architecture`, the LocalResources, Repo `-source` (if present), Repository `-repo` and PullRequest `-pr`. **No claim deletion changes anything on GitHub.**

| Claim | GitHub repo | PR | Shared repo? | GitHub effect of claim delete | Safe? | Recommendation |
|---|---|---|---|---|---|---|
| publish-aws-ec2-instance | krateo-blueprints/blueprint-daniela (private; the claim created it; main = README only) | #1 open | no | none | yes | delete claim; close PR #1; repo can be deleted (optional) |
| publish-itbench-runner | krateo-blueprints/blueprints (private; main = README only) | #2 open (CR never got a number) | yes, with sock-shop | none | yes | delete claim; close PR #2 |
| publish-sock-shop | krateo-blueprints/blueprints | #1 open (CR never got a number) | yes, with itbench-runner | none | yes | delete claim; close PR #1; repo can be deleted after both (optional) |
| publish-mongodb | krateo-blueprints/test-mongodb-db (private) | #2 open (#1 merged = the chart behind CD `mongodb`) | no | none | yes | delete claim; close PR #2; **KEEP REPO** (source of the in-use GHCR chart) |
| publish-pet | krateo-platformops/krateo-oas (OAS registry history) | none; branch `builder/pet` only | no | none | yes | delete claim; delete branch `builder/pet`; **KEEP REPO** |
| publish-petstore | krateo-platformops/petstore | #1 MERGED | no | none | yes | delete claim + draft record; **KEEP REPO, CD, composition petstore-api and RestDefinition petstore-pet** (in use) |
| publish-composer-demo-921a | krateo-blueprints/demo-service-catalog | #4 open | **yes (13 claims)** | none | yes | delete claim; close PR |
| publish-composer-demo-921b | demo-service-catalog | #5 open | yes | none | yes | delete claim; close PR |
| publish-composer-demo-922a | demo-service-catalog | #7 open | yes | none | yes | delete claim; close PR |
| publish-platform-services | demo-service-catalog | #3 open | yes | none | yes | delete claim; close PR |
| publish-pod-sizing-demo | demo-service-catalog | #8 open | yes | none | yes | delete claim; close PR |
| publish-pod-sizing-e13 | demo-service-catalog | #15 open | yes | none | yes | delete claim; close PR |
| publish-pod-sizing-e3 | demo-service-catalog | #13 open | yes | none | yes | delete claim; close PR |
| publish-pod-sizing-e7 | demo-service-catalog | #14 open | yes | none | yes | delete claim; close PR |
| publish-pod-sizing-v1a | demo-service-catalog | #12 open | yes | none | yes | delete claim; close PR |
| publish-pod-sizing-v1b | demo-service-catalog | #16 open | yes | none | yes | delete claim; close PR |
| publish-pod-sizing-v2 | demo-service-catalog | #6 open | yes | none | yes | delete claim; close PR |
| publish-pod-sizing-v2-final | demo-service-catalog | #9 open | yes | none | yes | delete claim; close PR |
| publish-pod-sizing-v2-take3 | demo-service-catalog | #10 open | yes | none | yes | delete claim; close PR |
| publish-pod-sizing-v2a | demo-service-catalog | #11 open | yes | none | yes | delete claim; close PR |
| publish-service-register | demo-service-catalog | #2 open | yes | none | yes | delete claim; close PR |
| (no claim; orphan) | demo-service-catalog | #1 open `builder/pod-sizing-v1` | yes | n/a | n/a | close PR #1 too |
| publish-service-directory | krateo-blueprints/krateo-demo-pages (private) | #2 open (CR never got a number) | yes, with team-catalog | none | yes | delete claim; close PR |
| publish-team-catalog | krateo-demo-pages | #1 open (CR never got a number) | yes | none | yes | delete claim; close PR |
| publish-team-health | krateo-blueprints/demo-destination (private) | #1 open (CR never got a number) | no | none | yes | delete claim; close PR |
| the 6 takes | own repos (see §1.3) | #1 open each | no | n/a | n/a | **KEEP**; nothing in this plan touches them |

None of the claims needs to be orphaned first: deletion is already a no-op on GitHub for every kind involved. Step 1 adds the orphan annotation anyway, at no cost, because 13 claims point at one repo.

## 3. Procedure and order

Order matters for one reason: **delete the claims before touching GitHub.** While a claim's LocalResources exist, git-provider reconciles them and would push a deleted `builder/*` branch again. Closing a PR first does no harm, because the PullRequest CR has no `state` in its spec, but deleting its branch first does.

1. Optional extra safety: annotate the 24 old Repository CRs with `krateo.io/deletion-policy=orphan`.
2. Delete the 24 old claims from the list file.
3. Wait until they and their child CRs are gone. If one hangs, read the composition-dynamic-controller and rest-dynamic-controller logs. **Do not strip finalizers.**
4. Delete the 225 unowned preview objects (Unowned drafts).
5. Delete the 5 extra draft records: petstore (published) and 4 `dry-pb-v2-*` (open).
6. Optional: delete 19 owner-labelled orphan preview objects (demo-pb-01/03/13, pod-sizing-01/06 and krateo-pods). They show in no list.
7. On GitHub, close the old PRs with `--delete-branch`, and delete branch `builder/pet` in krateo-oas.
8. Optional, deliberately and one at a time with `gh repo delete`, never through a cascade: blueprint-daniela and blueprints, which have no merged work. demo-service-catalog, krateo-demo-pages and demo-destination have human or CI commits on main; delete them only if you no longer want those. **Never delete** test-mongodb-db, petstore or krateo-oas.

## 4. Exact commands (in order, one per step)

Run them from the cleanup directory:

```sh
cd <scratchpad>/cleanup
```

The list files are:

- `old-claims-resources.txt`: 24 `builderpublishes.composition.krateo.io/<name>` entries; the six takes are excluded.
- `old-repository-crs.txt`: 24 `repositories.github.krateo.io/publish-<x>-repo` entries.
- `unowned-preview.txt`: 225 objects generated from the selector. Step 4 regenerates it just before the delete.
- `extra-draft-records.txt`: 5 ConfigMaps.
- `owned-orphan-preview.txt`: 19 objects.

**Step 0: check the lists** (expect 24, 24 and 5 lines):

```sh
wc -l old-claims-resources.txt old-repository-crs.txt extra-draft-records.txt
```

```sh
grep -E 'pb-v1-20261002-1|pb-v2-20261005-3|bp-v1-20261002-1|bp-v2-20261002-1|cb-v1-20261002-1|cb-v2-20261002-1' old-claims-resources.txt old-repository-crs.txt extra-draft-records.txt owned-orphan-preview.txt || echo "no take in any list"
```

**Step 1 (optional extra safety): mark the Repository CRs orphan**

```sh
xargs -I{} kubectl --kubeconfig $HOME/.kube/config --context <kube-context> -n krateo-system annotate --overwrite {} krateo.io/deletion-policy=orphan < old-repository-crs.txt
```

**Step 2: delete the 24 old claims**

```sh
xargs kubectl --kubeconfig $HOME/.kube/config --context <kube-context> -n krateo-system delete --wait=false < old-claims-resources.txt
```

**Step 3: verify.** Re-run until each check gives the expected result.

Expect only the 6 takes:

```sh
kubectl --kubeconfig $HOME/.kube/config --context <kube-context> -n krateo-system get builderpublishes
```

Expect 6 of each (the takes' Repository and PullRequest CRs):

```sh
kubectl --kubeconfig $HOME/.kube/config --context <kube-context> -n krateo-system get repositories.github.krateo.io,pullrequests.github.krateo.io
```

Expect no output (no git CR left from an old claim):

```sh
kubectl --kubeconfig $HOME/.kube/config --context <kube-context> -n krateo-system get repoes.git.krateo.io,localresources.git.krateo.io -o name | grep -v -E 'pb-v1-20261002-1|pb-v2-20261005-3|bp-v1-20261002-1|bp-v2-20261002-1|cb-v1-20261002-1|cb-v2-20261002-1'
```

**Step 4: Unowned drafts.** Regenerate the list from the selector (expect about 225 lines), then delete:

```sh
kubectl --kubeconfig $HOME/.kube/config --context <kube-context> -n krateo-preview get "$(cat kinds.txt)" -l 'krateo.io/purpose=preview-draft,!krateo.io/draft-owner' -o name > unowned-preview.txt && wc -l unowned-preview.txt
```

```sh
xargs -n 25 kubectl --kubeconfig $HOME/.kube/config --context <kube-context> -n krateo-preview delete --wait=false < unowned-preview.txt
```

Check that the Unowned drafts list is now empty:

```sh
kubectl --kubeconfig $HOME/.kube/config --context <kube-context> -n krateo-preview get flexes.widgets.templates.krateo.io -l 'krateo.io/purpose=preview-draft,!krateo.io/draft-owner' --no-headers | wc -l
```

The expected output is 0.

**Step 5: extra draft records** (petstore published, 4 open dry-pb-v2 drafts):

```sh
xargs kubectl --kubeconfig $HOME/.kube/config --context <kube-context> -n krateo-preview delete < extra-draft-records.txt
```

**Step 6 (optional): owner-labelled orphan previews.** These are demo-pb-01/03/13, pod-sizing-01/06 and krateo-pods, from 2026-09-29/30. They show in no list.

```sh
xargs kubectl --kubeconfig $HOME/.kube/config --context <kube-context> -n krateo-preview delete --wait=false < owned-orphan-preview.txt
```

**Step 7: GitHub. Close the old PRs and delete their branches** (only after step 3 is clean). One command per repo:

```sh
for n in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16; do gh pr close "$n" -R krateo-blueprints/demo-service-catalog --delete-branch; done
```

```sh
gh pr close 1 -R krateo-blueprints/blueprint-daniela --delete-branch
```

```sh
for n in 1 2; do gh pr close "$n" -R krateo-blueprints/blueprints --delete-branch; done
```

```sh
gh pr close 2 -R krateo-blueprints/test-mongodb-db --delete-branch
```

```sh
for n in 1 2; do gh pr close "$n" -R krateo-blueprints/krateo-demo-pages --delete-branch; done
```

```sh
gh pr close 1 -R krateo-blueprints/demo-destination --delete-branch
```

```sh
gh api -X DELETE repos/krateo-platformops/krateo-oas/git/refs/heads/builder/pet
```

Optional: the merged petstore branch.

```sh
gh api -X DELETE repos/krateo-platformops/petstore/git/refs/heads/builder/petstore
```

**Step 8 (optional): delete repos that hold no merged work**, deliberately, one at a time:

```sh
gh repo delete krateo-blueprints/blueprint-daniela --yes
```

```sh
gh repo delete krateo-blueprints/blueprints --yes
```

The following hold commits on main: a maintainer's CI fix in demo-service-catalog, and merged release-notes PRs in the other two. Delete them only if that's intended:

```sh
gh repo delete krateo-blueprints/demo-service-catalog --yes
```

```sh
gh repo delete krateo-blueprints/krateo-demo-pages --yes
```

```sh
gh repo delete krateo-blueprints/demo-destination --yes
```

**NEVER:** krateo-blueprints/test-mongodb-db, krateo-platformops/petstore or krateo-platformops/krateo-oas.

## 5. Not determined / caveats

- rest-dynamic-controller 0.28.1 source: krateo-platformops has no 0.28.1 tag, so I read main. The verb-less RestDefinitions make the outcome version-independent, and step 1 short-circuits Delete in any case.
- I found no 057 log evidence of an earlier Repository CR delete: the controller logs for the last 7 days hold no Delete lines.
- I didn't check whether a deleted repo's private GHCR package (charts/mongodb) would still be pullable. That is why test-mongodb-db is marked KEEP.
- Step 1's annotate uses `-I{}`, so it runs once per CR (24 calls). That is intended.
