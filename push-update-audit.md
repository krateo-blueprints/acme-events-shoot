# Which beats promise a push the product cannot make

Audited 2026-10-10 against the measured refresh-key map (frontend 1.8.0, snowplow 1.12.41). A widget can
only be pushed to over SSE if snowplow issued it an `x-snowplow-refresh-key`; every data grid in the portal
is `userAccessFilter`-backed, therefore uncached, therefore keyless. **The furniture pushes; the data does
not.** The only widgets that carry data *and* can be pushed to are `tables/incidents-table`,
`listies/incidents-awaiting` and `listies/composition-incidents`.

A **class-C** finding is a beat that sits on a mounted page waiting for a widget's *content* to change, on
a widget that has no key. On camera that reads as a product that should update itself and doesn't, and the
script then needs a visible reload to rescue the beat. That is the artefact the owner ordered removed.

## Fixed on 2026-10-10

| chapter | file | what changed |
|---|---|---|
| 6, both tracks | `rec_ch6.py`, `rec_ch6_v2.py` | `runs_row_appears` / `completed_row_appears` no longer reload up to ~40 times each. The wait moved **off** the page onto the cluster; the Runs tab is then **reached** by navigation, three loads maximum. Four `pg.reload` calls per recorder became one. |
| 6, both tracks | same | **Ordering bug.** The rescue reload fired *before* the kubectl `PrOpen` gate, so a load landing while the proposal was still Pending froze the Decision row and the 120 s DOM gate then waited for a string the page could never fetch again. This is the likeliest cause of take b11 dying on the final beat. The reload now comes after the gate. |
| all | `rec_common.py` | `signed_in()` gained a token-expiry gate: a take refuses to start with under 30 minutes of session left. |

One more, found by the rehearsal rather than the audit: the "today's run leads the proposals table" gate
in `rec_ch6.py` located rows with `has_text=title`, a **substring** test. An older proposal titled *"Alert
on Snowplow RBAC authorization failures"* is a strict prefix of this run's *"…and forbidden Kubernetes API
calls"*, so both resolved to the same row (y=398 for each) and the gate read that tie as a mis-ordered
table. It now reads each row's first cell once and compares it whole. Anchoring with `^` would **not** have
fixed it — the prefix still anchors to the longer row.

**Both tracks rehearse green on 1.8.0 as of 2026-10-10**: `rec_ch6_v2.py --dry-run` TAKE OK in 63 s,
`rec_ch6.py --dry-run` TAKE OK in 82 s, every selector resolving through to the final blast-radius confirm.

`tables/reviews-runs-table` was measured directly for this work: **no key**, while its container
`flexes/reviews-runs` has one — the same card-refreshes/contents-cannot split as the composition detail
page. The recorders' own comment claiming "clicking a tab does not refetch — antd swaps a pane that is
already mounted" is **wrong on 1.8.0**: `reviews-runs`, `reviews-runs-caption` and `reviews-runs-table` all
call only after the Runs tab is clicked. Both comments have been corrected in place.

## Still open, in chapters already shot

These are real but the footage is in the can. They matter only if a chapter is ever re-shot.

| chapter | track | file:line | widget | the beat |
|---|---|---|---|---|
| 1 | by hand | `rec_ch1.py:309` | `marketplace-grid` | a 900 s poll of the mounted grid for the published chart's tile; it can never resolve, and the tile only ever arrives via the three reloads below it |
| 2 | by hand | `rec_ch2.py:810` | `marketplace-grid` | the same, and worse — no reload fallback at all, so an unindexed chart burns 15 minutes and kills the take |
| 4 | by hand | `rec_ch4.py:852` | `list-composition-detail-conditions` | 180 s polling the Conditions row on a card frozen at one mount |
| 4 | Agentiko | `rec_ch4_v2.py:673`, `:834` | `list-composition-detail-conditions` | `wait_row` reloads the detail page up to ~37 times, uncaptioned |
| 4 | by hand | `rec_ch4.py:1069` | `list-composition-detail-relations` | sits on the detail page up to two hours waiting for a VM to be deleted and restored |
| 5 | Agentiko | `rec_ch5_v2.py:831`, `:849` | `list-composition-detail-conditions`, `compositions-table` | `reload_until`'s `live` branch is unreachable by construction — both call sites are on keyless widgets, so its 25 s "is it live?" watch is dead air on camera and can only ever print `cold` or `stale` |
| 3 | by hand | `rec_ch3.py:245` | *uncertain* — the `/portal-builder` hub table, not in the measured map | 300 s polling one row for "merged" with no reload at all |

## The beat nobody is filming

**No recorder waits on an incidents widget.** Both chapter-5 tracks wait for the incident *off* the portal
with kubectl and then navigate to `/incidents` — honest, but it spends the only surface in the product that
could carry a true "it updated by itself" moment. If the shoot ever wants one real SSE beat, it is there:
open `/incidents` before the alert fires and let the row arrive on its own.

## The rule going forward

Wait on the cluster. Reach the page. Never wait on the page.
