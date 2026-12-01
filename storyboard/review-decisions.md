# Storyboard review: decisions needed

1. **The opening and closing cards are shared between the two tracks.** `STORY[n]` open/close is used for both takes.
   - The chapter 4 opening card says "Spring Summit opens tomorrow", but the Agentiko take orders autumn-summit.
   - The chapter 1 closing card ("Tell us what you think: the Audience feedback form") and beat ("The first form she creates is the one this video ends with") don't fit the Agentiko take, which creates no Form.
   - Options: per-track open/close fields, names neutral enough for both tracks, or add an "Audience feedback" Form step to the Agentiko take of chapter 1.

2. **"The form at the end of every video".** The chapter 1 script and the chapter 1 strip promise it, but only chapter 1's closing card carries it. Either add the feedback call to every closing card or drop the claim.

3. **The Agentiko track's naming doesn't hold together.**
   - The blueprint is meetup-site / meetup-sites, but its compositions are autumn-summit (a summit) and devday-rome.
   - The chapter 2 Agentiko cover tag says "The same event site blueprint".
   - The Marketplace tile in that track would be MeetupSite, not EventSite.
   - The chapter-level scenarios of chapters 4 and 5 name only Spring Summit and DevDay Milan.
   - Pick one: rename the compositions to meetups (for example go-meetup-rome, devday-rome), or rename the blueprint to something like conference-site.

4. **"Install" means two things.** In chapter 2, Marketplace Install is Marta registering the CompositionDefinition. In chapter 4, "Marketplace → EventSite → Install" is Luca ordering an instance; the Italian strip also has "EventSite, Install". Decide which button Luca really presses (Marketplace form or /blueprints) and word one of the two steps differently.

5. **The parameter count doesn't match.** "values.schema.json has 8 properties" and "8 parameters" sit next to a list of 9 values: image, replicas, CPU and memory requests and limits (4), health check path, survey title, VM machine type. The patch paths `spec.resources` and `spec.probePath` suggest 6 top-level properties. Set the real number in both files.

6. **The drift scene in chapter 4.**
   - Changing the machine type of a running GCE VM requires stopping it, and Config Connector's revert may need it to be allowed to stop the VM.
   - "(or delete it)" leaves the take open-ended. Pick one action; deleting is the more deterministic.
   - The revert follows Config Connector's resync (minutes), so the real wait must be captioned.
   - The Agentiko take has no drift scene, although the chapter beat mentions it.

7. **Chapter 3 at 11:30 is "before the first order".** Yet the strip has Luca ("Il mio sito è su?") and Sara ("E quello di DevDay?") asking about sites that don't exist yet; DevDay orders at 15:30. The by-hand start also allows a sample site. Make the strip lines future tense ("Quando ordino, come vedo se è online?"), or accept the sample site.

8. **The "Before filming" plan is stale in both editions.**
   - Every BEFORE row except one says Released/Live.
   - ORDER still says "fixes land as PRs" and lists an "After the roll" step.
   - ORDER's "Create the three users" contradicts the row saying the personas exist.
   - Rewrite ORDER to today's actual state.

9. **The chapter 6 Agentiko review runs on the same cluster.** It sees all four of the day's failures, both tracks. The ask "the meetup site proposal" and the check "cites both compositions" may be ambiguous. Decide whether the Agentiko ask and its check name autumn-summit and devday-rome explicitly.

10. **Italian grammatical gender of Deployment.** The text uses the feminine throughout. Italian Kubernetes usage is mostly masculine ("il Deployment"). Review item `sulil … non sul suo Deployment` assumes the masculine. If you switch, these strings also change in it_content.py:
    - `Sono sempre una Deployment`
    - `una Deployment, un Service, un Form (cap. 1)`
    - `la Deployment aspetta il Form e la VM`
    - `L'apiserver rifiuta la Deployment`
    - `Kubernetes rifiuta la Deployment.`

11. **Terminology for "event site" in Italian.** The review settles on "sito dell'evento" for a specific site, "il sito di un evento" for the generic, and "siti degli eventi" in the plural. "Sito evento" is the shorter alternative if a product term is preferred.

12. **The chapter 4 and 6 strip panels labelled "Con Agentiko"** sit beside panels that follow the by-hand flow. Fine if the strips summarise both tracks, but it should be deliberate.
