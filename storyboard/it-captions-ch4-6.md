# Italian captions, chapters 4–6 — the lines I chose

Companion to `it-captions-ch4-6.json`. That file holds every caption the six recorders emit, in
emission order, with its Italian. This file lists **only** the captions whose Italian is **not** a
verbatim lift from the storyboard or from an already-shipped `cues-it.json`, plus the places where the
caption count is not a fixed number.

Sources treated as settled and reused verbatim where the English matched:
`takes/ch1-a-redo/cues-it.json`, `takes/ch1-b/cues-it.json`, `takes/ch2-a/cues-it.json`,
`takes/ch2-a-seg2/cues-it.json`, `takes/ch3-a/cues-it.json`, and `storyboard/it_content.py`
(`STORY`, `STORY_B`, `STRIPS`, `BEFORE`, `LABELS`, and `chapters(A, B)` called with the A/B dicts).

## Counts, and which recorder run each key belongs to

| key | recorder invocation | captions |
|---|---|---|
| `ch4-hand` | `rec_ch4.py` (default, segment 1 — beats 0–9) | 15 |
| `ch4-hand-seg2` | `rec_ch4.py --from-restore` (segment 2 — beats 10–11) | 4 |
| `ch4-agent` | `rec_ch4_v2.py` | 12 |
| `ch5-hand` | `rec_ch5.py` (default, segment 1 — the order and the restarts) | 8 |
| `ch5-hand-seg2` | `rec_ch5.py --from-incident` (segment 2 — the incident) | 10 |
| `ch5-agent` | `rec_ch5_v2.py` | **9 or 10** — see below |
| `ch6-hand` | `rec_ch6.py` | **13 or 14** — see below |
| `ch6-agent` | `rec_ch6_v2.py` | **12 or 13** — see below |

Chapters 4 and 5 by hand are each filmed in **two runs**, so each writes its own `cues.json` and needs
its own `cues-it.json`. That is why there are two keys per hand track, not one — zipping segment 1's
Italian against segment 2's `cues.json` would corrupt both. The Agentiko tracks are one run each.

All counts are for a **real take**. `--dry-run` / `--stop-before-publish` rehearsals emit fewer (ch6
loses the Job caption and stops before the confirm; ch4 returns right after arming the create confirm).

## Counts that are not fixed — read these before zipping

1. **`ch5-agent` #6**, `"The patch is in. Sara records it on the incident, and the controller verifies."`
   Emitted **only** when the incident is still `Open` after Agentiko's patch lands, so the recorder has
   to press the page's own "I applied it". `rec_ch5_v2.py:393`. If the incident moves to `Verifying` on
   its own, the recorder prints `(the incident moved off Open on its own …)` and this caption never
   fires — **drop entry #6 and the list is 9.**

2. **`ch6-hand` #9**, the repository-correction caption. Emitted only when the drawer's prefilled
   repository is not `krateo-blueprints/event-site` (`rec_ch6.py:445`). The 2026-10-06 rehearsal
   prefilled `krateo-platformops/frontend`, so expect it to fire — but if the prefill already matches,
   **drop entry #9 and the list is 13.** It also has a second variant for a proposal with no
   `target.repo` at all; both Italian forms are in the entry's `note`.

3. **`ch6-agent` #8**, same mechanism against `krateo-blueprints/meetup-site` (`rec_ch6_v2.py:418`).
   **Drop it and the list is 12** if the prefill is already right.

4. **`ch4-agent` #7** and **`ch6-agent` #2 and #3** are *either/or*, not optional: exactly one caption
   is emitted at each position, but which text depends on what the agent did. The count does not change.
   Both Italian forms are in each entry's `note`:
   - `ch4-agent` #7 — whether the proposed CPU limit is literally `1`.
   - `ch6-agent` #2/#3 — whether Agentiko obeyed `portal-protocol` and only *named* the Run review now
     button (expected), or drove `reviews-run-now` itself (the prompt being disobeyed; the recorder
     captions what actually happened).

## The lines I chose — chapter 4

**`ch4-hand` #10** — `"The confirm names the write before it happens: one update to this event site, and the spec it will have."`
→ *"La conferma nomina la scrittura prima che avvenga: un solo update di questo sito dell'evento, e lo spec che avrà."*
The storyboard has an Italian line for this beat — *"La conferma dice esattamente cosa cambia: un campo
di questo sito."* — but **it cannot be used.** `rec_ch4.py:490-501` documents that the storyboard's claim
is verified false on frontend 1.6.96 (the save sends one merge PATCH carrying the whole spec, and the
confirm renders a single "After" block with no field-level diff), and the recorder changed the English
rather than film a false caption. So the Italian had to follow the new English. `scrittura` is chapter 1's
word (*"Marta conferma ogni scrittura"*); `spec` stays English as it does in ch1-a-redo
(*"spec non lo chiede mai"*); `update` stays English because it is the word on the confirm's own button.

**`ch4-hand` #6 / #12 / #13** — the three `wait_captioned` time lines.
→ *"Kubernetes ha risposto in {m} min {s} s."*
→ *"Synced: Kubernetes l'ha accettato dopo {m} min {s} s."*
→ *"Ready {m} min {s} s dopo."*
No storyboard equivalent: the storyboard says "(taglio, tempo reale in didascalia)" without giving the
sentence. I built them on the two time patterns already shipped — *"aperta 3 min 24 s dopo la conferma"*
(ch1-a-redo) and *"il turno di Agentiko è durato 4 min 40 s"* (ch1-b) — keeping `Synced` and `Ready`
untranslated, as every shipped cue does with condition names.

**`ch4-hand-seg2` #3** — `"Config Connector created it again after {m} min {s} s."`
→ *"Config Connector l'ha ricreata dopo {m} min {s} s."*
The verb is the storyboard's own, from the chapter-4 strip: *"…e Config Connector l'ha ricreata!"*. Only
the time clause is mine, on the pattern above.

**`ch4-agent` #2** — `"The blast radius: one meetup site, in this namespace, before it is written."`
→ *"Il raggio d'azione: un solo meetup site, in questo namespace, prima che venga scritto."*
Not in the storyboard. Assembled from the two settled blast-radius lines: *"Il raggio d'azione: una sola
publish claim — …"* (ch1/ch2/ch3) gives `una sola` + the noun, and *"Il raggio d'azione: cosa viene
scritto e dove, prima che venga scritto."* (ch2-a-seg2) gives the tail. `meetup site` is left in English
because the storyboard itself leaves it in English in track B's captions (*"nelle resources del meetup
site"*, *"il path dell'health check del meetup site"*).

**`ch4-agent` #12** — `"Agentiko proposed it. Luca confirmed it. The platform wrote it once."`
→ *"L'ha proposto Agentiko. L'ha confermato Luca. La piattaforma l'ha scritto una volta sola."*
The storyboard's chapter-4 Agentiko track ends at *"Synced, poi Ready."* and has no closing line, so this
is new. Every phrase is lifted: the fronted `L'ha proposto Agentiko` mirrors ch1-b's
*"il controller lo costruisce Agentiko"*; `una volta sola` is the storyboard's own refrain
(*"Marta le scrive una volta sola"*).

## The lines I chose — chapter 5

**`ch5-hand` #3** — `"Their convention is {BAD_PATH}. The event site's web server answers 404 there."`
→ *"La loro convenzione è {BAD_PATH}. Il web server del sito dell'evento lì risponde 404."*
No script caption covers it, but `STORY[5]["beat"]` does, almost word for word: *"…compreso un health
check su /healthz. Ma il loro web server su quel path risponde 404."* I took that clause and gave it the
caption's subject.

**`ch5-hand` #4** — `"The blast radius: one event site, in this namespace, before it is written."`
→ *"Il raggio d'azione: un solo sito dell'evento, in questo namespace, prima che venga scritto."*
Same construction as `ch4-agent` #2, with the storyboard's *sito dell'evento* for the by-hand track.

**`ch5-hand` #5** — `"Ordered. Krateo creates the feedback form and the check-in VM, then the web app."`
→ *"Ordinato. Krateo crea il modulo di feedback e la VM di check-in, poi la web app."*
Built from two settled lines: chapter 2's *"S1 crea il Form e la VM. S2 avvia la web app."* and chapter
4's *"Prima il modulo e la VM, poi la web app."* `modulo di feedback` and `VM di check-in` are both the
shipped ch2-a wording.

**`ch5-hand` #7** — `"The liveness probe fails, so the kubelet restarts the container — {n} times so far."`
→ *"La liveness probe fallisce, quindi il kubelet riavvia il container — {n} volte finora."*
The first clause is the storyboard's own `failure` note, verbatim: *"La liveness probe fallisce, il
kubelet riavvia il container"*. Only `— {n} volte finora` is mine.

**`ch5-hand` #8** — `"Kubernetes writes an Unhealthy event each time. Six in fifteen minutes fire the alert."`
→ *"Kubernetes scrive un evento Unhealthy ogni volta. Sei in quindici minuti fanno scattare l'allarme."*
Built from the storyboard's `failure` note: *"scatta l'allarme sre-probe-failing (6 eventi Unhealthy in
15 minuti)"*. `Unhealthy` stays English — it is the Kubernetes event reason, and the shipped cues keep
`Ready`/`Progressing`/`Failing` untranslated for the same reason. I wrote `quindici` in words because the
English does.

**`ch5-hand-seg2` #3** — `"Every step of the reasoning cites the evidence it was read from."`
→ *"Ogni passo del ragionamento cita le prove da cui è stato letto."*
The storyboard names this beat only in its on-screen column (*"Dettaglio incidente: causa, prove,
ragionamento"*). The relative clause is lifted from the caption immediately before it, which the
storyboard does give: *"le prove da cui è stata letta"*.

**`ch5-hand-seg2` #5** — `"Apply sends that write as Sara, with her own permissions. Nothing is written yet."`
→ *"Apply invia quella scrittura con l'identità di Sara e i suoi permessi. Nulla è ancora stato scritto."*
First half from the storyboard's `BEFORE` row for this very feature: *"Apply invia la correzione di un
incidente con l'identità di chi la applica"*. Second half from ch1-b's shipped *"Nulla viene scritto
finché una persona non conferma."*

**`ch5-hand-seg2` #7** — `"Applied. The controller now runs the verify script in its read-only sandbox."`
→ *"Applicata. Ora il controller esegue lo script di verifica nella sua sandbox in sola lettura."*
Not in the storyboard, which only says *"Parte la verifica; incidente Resolved"*. `sandbox` is the
shipped ch3-a word (*"dalla preview sandbox"*); `in sola lettura` is the storyboard's own phrase, from
`LABELS["before_note"]`. `Applicata` agrees with *la correzione*, the subject the storyboard uses
throughout chapter 5.

**`ch5-agent` #5**, second clause — `"… Sara confirms the one write."`
→ *"… Sara conferma l'unica scrittura."*
First clause is storyboard verbatim (it appears in chapter 4's Agentiko script). For the second I combined
*"Marta conferma ogni scrittura"* (ch1-b) with the storyboard's *"l'unico campo che cambia"*.

**`ch5-agent` #6** (conditional) — `"The patch is in. Sara records it on the incident, and the controller verifies."`
→ *"La patch è scritta. Sara la registra sull'incidente, e il controller verifica."*
A beat the storyboard explicitly does not have — `rec_ch5_v2.py:386` calls it "THE BEAT THE STORYBOARD
DOES NOT HAVE". `patch` is the storyboard's own noun (*"Agentiko propone la patch"*). I chose
*è scritta* over a literal rendering of "is in" because `scrivere` is the verb this whole series uses for
a write reaching the cluster.

**`ch5-agent` #7** — same sentence as `ch5-hand-seg2` #7 without the opening word, so:
*"Ora il controller esegue lo script di verifica nella sua sandbox in sola lettura."*

**`ch5-agent` #9** — `"The meetup site is Ready again, {m} min {s} s after the fix."`
→ *"Il meetup site è di nuovo Ready, {m} min {s} s dopo la correzione."*
Not in the storyboard (this is the recorder's own extra end-state beat). `di nuovo` is the shipped word
for "again" in both ch1 (*"Di nuovo sull'hub"*) and ch4 (*"La VM esiste di nuovo"*).

## The lines I chose — chapter 6

**`ch6-hand` #4** — `"The run starts as a Job from the nightly review's own CronJob: {job}."`
→ *"Il run parte come Job dal CronJob della review notturna: {job}."*
The storyboard gives only the gate (*"Job creato dal CronJob"*). `review notturna` is the storyboard's
own term, from `STORY[6]["beat"]`: *"Non aspetta la review notturna"*. I kept `run` masculine and
untranslated to match the page's own "Runs" tab, which the storyboard also leaves in English
(*"Tab Runs"*, *"Run Completed"*).

**`ch6-hand` #6 / `ch6-agent` #5** — `"Completed — the review took {m} min {s} s to read the day."`
→ *"Completed — la review ha letto la giornata in {m} min {s} s."*
`Completed` untranslated (it is the phase word on the row). The clause is the storyboard's
*"La review legge tutta la giornata"* put into the past with the measured time.

**`ch6-hand` #9** (conditional) — `"The model proposed {proposed}. Paolo settles it: {want}."`
→ *"Il modello ha proposto {proposed}. Decide Paolo: {want}."*
and the no-repository variant → *"Il modello non ha indicato nessun repository. Decide Paolo: {want}."*
`Il modello` is the storyboard's own subject for chapter 6 (*"Il modello della review scrive le sue
proposte dalle prove reali della giornata"*). For "Paolo settles it" I used the fronted *Decide Paolo*,
which keeps the storyboard's register and its point — the repository is a person's call, not the model's.

**`ch6-hand` #12 / `ch6-agent` #11** — `"Confirmed. Krateo commits the file to a branch and opens the pull request."`
→ *"Confermato. Krateo committa il file su un branch e apre la pull request."*
This is an **adaptation** of the line shipped four times already — *"Confermato. Krateo committa i file e
apre la change request."* — because this English differs in three ways on purpose: one file not several,
the branch is named, and it says *pull request* where the builders say *change request*. I kept the
settled verb (`committa`) and changed only what the English changed. **If you would rather the Italian
stay identical to the shipped line across all six chapters, this is the one to overrule.**

**`ch6-agent` #2** — the `t.waited` label, disobedience variant.
→ expected: *"Agentiko ha letto la pagina — il turno di Agentiko è durato {m} min {s} s."*
→ if it drove the run itself: *"Agentiko ha provato ad avviare il run da solo — il turno di Agentiko è durato {m} min {s} s."*
The tail is shipped verbatim from ch1-b. I wrote the variant as *ha provato ad avviare* rather than a
past participle of *andare* on purpose: no shipped Italian cue ever makes an adjective or participle
agree with Agentiko, so its grammatical gender is still unfixed, and `ha provato` keeps it that way.

**`ch6-agent` #3**, disobedience variant — `"Agentiko reached for the button. Even then, the run starts only when Paolo confirms."`
→ *"Agentiko ha premuto il pulsante da solo. Anche così, la review parte solo quando Paolo conferma."*
The expected branch is storyboard verbatim. For the variant I stayed with what the recorder's own comment
says happened (`rec_ch6_v2.py:270` — "the confirm opened without Paolo pressing anything — Agentiko drove
reviews-run-now itself") and reused the storyboard's second clause unchanged.

**`ch6-agent` #10** — `"Agentiko never submits. This press is Paolo's."`
→ *"Agentiko non invia mai. Questo click è di Paolo."*
Built on the storyboard's *"Agentiko compila il form. Paolo lo invia."* — same verb, negated.

**`ch6-agent` #13** — `"Agentiko read the day and filled the form. Every write today was a person's."`
→ *"Agentiko ha letto la giornata e compilato il form. Ogni scrittura di oggi è stata di una persona."*
No storyboard closing line for this take. `ogni scrittura` is ch1-b's (*"Marta conferma ogni scrittura"*);
the sentence restates ch1-b's *"Nulla viene scritto finché una persona non conferma."*

## Judgement calls that are *not* new wording — flagging them anyway

These use the storyboard's Italian verbatim even though it does not track the English word for word. I
chose the storyboard every time, per the brief. Overrule any you want changed.

- **`ch4-hand` #8** — EN "failing first", storyboard IT *"in cima"* (on top). The storyboard carries
  "failing" implicitly, as chapter 3 established (*"quelli in errore in cima"*).
- **`ch5-hand` #2** — EN "Its health check **path** is /healthz", storyboard IT *"Il suo health check è
  /healthz"*, with no *path*. Elsewhere the storyboard does say *il path dell'health check*, so
  *"Il path del suo health check è /healthz."* would be the literal rendering.
- **`ch5-agent` #8** — EN past ("Sara confirmed"), storyboard IT present (*"Sara conferma"*).
- **`ch6-hand` #5** — EN "The **run** reads the whole day", storyboard IT *"La **review** legge tutta la
  giornata"*.

## One observation, no action needed

`STORY_B[4]["open"]` and `STORY_B[5]["open"]` give Italian opening cards for the Agentiko track
(*"14:00, sviluppatore. Il Cloud Meetup Turin apre domani…"*, *"15:30, SRE di turno. Per devday-rome
nessuno apre un ticket…"*), but **neither v2 recorder emits an opening-card caption** — `rec_ch4_v2.py`
opens on the composition-name line and `rec_ch5_v2.py` on *"Sara chiede ad Agentiko di gestirlo."* So
those two Italian lines have nowhere to go in a `cues-it.json`. If they are wanted on screen they are a
recorder change, not a translation one.

`ch6-hand` #14 is the longest line in the set at 138 characters (its English is 126). The longest
Italian cue already shipped is 116, so this is the one line to glance at in the burn. Next longest are
`ch5-hand-seg2` #1 at 117 and `ch4-hand` #10 at 113, both inside what has already burned cleanly.

---

## Re-checked against the recorders, 2026-10-06 (text-only pass)

The six recorders were edited after this file was written (`rec_ch4.py`, `rec_ch5.py` 12:57,
`rec_ch6.py` 11:09, `rec_common.py` 11:23, `rec_ch5_v2.py` 10:43; `rec_ch4_v2.py` and `rec_ch6_v2.py`
untouched since 01:10 and 01:11). I re-extracted every caption each recorder emits, in emission order, and
positionally diffed it against the JSON.

**Method, so it can be repeated.** A Python `ast` walk of each entry point — `rec_ch4.py:take` and
`take_from_restore`, `rec_ch4_v2.py:take`, `rec_ch5.py:take_order` and `take_from_incident`,
`rec_ch5_v2.py:take`, `rec_ch6.py:take`, `rec_ch6_v2.py:take` — following statement order and inlining
every local helper that captions (`confirm`, `wait_captioned`, `blast_radius`, `watch_turn`), plus
`Take.waited` from `rec_common.py:341`. Two things a grep would have missed and this does not: a caption
emitted from inside an `if` **test** (`if not confirm(t, "Confirm create", …)`, `rec_ch4.py:502` — that
is `ch4-hand` #5, the create confirm's blast radius), and the `say.format(m=…, s=…)` inside
`wait_captioned`, which is where three of `ch4-hand`'s lines actually come from. As a completeness check,
every one of the 83 `t.caption(…)`/`t.waited(…)` sites in the six files is reached by the walk — 15 in
`rec_ch4.py`, 11 in `rec_ch4_v2.py`, 17 in `rec_ch5.py`, 10 in `rec_ch5_v2.py`, 14 in `rec_ch6.py`,
16 in `rec_ch6_v2.py` — so nothing was added anywhere the walk does not go.

### What I changed in the JSON — one line

**`ch6-hand` #7** — `rec_ch6.py:408`. The recorder now says **"What it proposes, today's run first."**
where it said *"What it proposes, newest first."* The claim changed: it is no longer about recency in
the abstract but about today's run sorting to the top of the Proposals tab. The storyboard's
*"Cosa propone, dalla più recente."* (`it_content.py:275`) is the Italian for the old English and no
longer tracks it, so for the first time in this key the storyboard cannot simply be lifted.

→ ***"Cosa propone, il run di oggi in cima."***

- *Cosa propone* is the storyboard's own opening, kept verbatim.
- *in cima* is the settled rendering of first-in-a-list in this shoot: chapter 3's
  *"quelli in errore in cima"* / *"La tabella mette in cima quelli in errore."*
  (`it_content.py:52`, `:188`), already reused for `ch4-hand` #8. The trailing-apposition shape
  — `…, in cima.` — is `ch4-hand` #8's own (`it_content.py:216`).
- *il run* is this key's own word for one review run, from #4 (*"Il run parte come Job dal CronJob della
  review notturna"*); #5 keeps *la review* for the thing that reads the day, as the storyboard has it.
  Masculine *il run* also matches `ch6-agent` #7's *"Agentiko ha letto il run e le sue proposte"*.

Nothing was added and nothing was removed, so **every position in every key still lines up** and no
other Italian needed writing.

### Nothing else moved — verified, not assumed

- **Counts are unchanged** in all eight keys: 15 / 4 / 12 / 8 / 10 / 10 / 14 / 13 for a real take.
- **Every other English string is identical** to what is stored, including the four lines
  `rec_common.py:341` supplies through `t.waited` and the eight `wait_captioned` lines. The only
  normalisation applied before comparing was on the placeholders, which this file writes `{m}`/`{s}`
  and `{repo}` where the source reads `{int(secs // 60)}`/`{int(secs % 60)}` and
  `{repo_in.input_value()}` — the prose around them was compared literally.
- **The conditionals are still the same conditionals.** `ch5-agent` #6 is still only emitted when the
  incident is still `Open`; `ch6-hand` #9 and `ch6-agent` #8 are still only emitted when the drawer's
  prefilled repository is wrong; `ch4-agent` #7 and `ch6-agent` #2/#3 are still either/or at a fixed
  position. Both `t.waited` lines that sit inside a polling loop (`ch4-agent` #6, `ch5-agent` #3) are
  still followed by `t.gate(named, …)`, so a take that completes has emitted them — they are not
  optional.
- **The segment split is unchanged**: `rec_ch4.py` still dispatches to `take_from_restore` on
  `FROM_RESTORE` and `rec_ch5.py` to `take_from_incident` on `FROM_INCIDENT`, so the two-key-per-hand-track
  arrangement above still holds.
- **The settled Italian this file borrows is still settled.** `"Il raggio d'azione: cosa viene scritto e
  dove, prima che venga scritto."` is identical in `ch1-a-seg2`, `ch1-b-seg2`, `ch2-a-seg2` and
  `ch3-a-seg2`; the re-shot `ch2-a-new` and `ch3-a-new` did not touch it (their blast radius is the
  publish one, *"una sola publish claim"*). The `t.waited` tail *"— il turno di Agentiko è durato
  {m} min {s} s."* is still `ch1-b`'s.

### Stale line references in the sections above — corrected

The recorders moved under them. Where this file cites a line, read:

| cited above | now |
|---|---|
| `rec_ch5_v2.py:393` (`ch5-agent` #6, the still-`Open` branch) | **`rec_ch5_v2.py:386`** is the `if`, **`:401`** the caption |
| `rec_ch6.py:445` (`ch6-hand` #9, the repository correction) | **`rec_ch6.py:454`** is the `if`, **`:461`** the caption |
| `rec_ch6_v2.py:418` (`ch6-agent` #8, same mechanism) | **`rec_ch6_v2.py:416`** is the `if`, **`:419`** the caption |
| `rec_ch6_v2.py:270` (`ch6-agent` #2/#3, Agentiko drove the button) | **`rec_ch6_v2.py:269`** is the `if`, **`:273`–`:274`** the two captions |

Also worth knowing before the next zip: the source list at the top of this file names
`takes/ch2-a/cues-it.json` and `takes/ch3-a/cues-it.json`, but chapters 2 and 3 by hand have since been
re-shot as `takes/ch2-a-new` and `takes/ch3-a-new`. The lines this file borrows are unchanged in the
re-shoots (checked above), so no Italian here depends on the old take — but quote the `-new` directories
from now on.
