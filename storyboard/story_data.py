STORY = {
 1: dict(time="09:10", act="Act I · Build", beat="Every event gets an attendee feedback form, and every talk ends with an audience survey. Today each one is a ticket to Marta, who builds it by hand in Typeform and pastes the link back. This morning she decides a form should be something Kubernetes knows about, so nobody files that ticket again. The first form she creates is the one this video ends with.",
         open="09:10, platform team. Every feedback form is a ticket.", close="Form is a Kubernetes kind now, registered and configured. Next: an event site that declares its own form.",
         learns="Any OpenAPI document becomes a Kubernetes kind with its own controller, published as a reviewed change."),
 2: dict(time="10:30", act="Act I · Build", beat="Marta has built event sites by hand more times than she can count. Each one is a Deployment, a Service, a feedback form and a small VM on Google Cloud that syncs registrations with the check-in desks, plus one piece of knowledge that lives only in her head: the site must not open before its form and its VM exist. She writes all of it down once, as a blueprint with a form any team can fill, and its CI puts it in the Marketplace.",
         open="10:30. An event site is always the same four things. Marta writes them down once.", close="EventSite is in the Marketplace. Next: one place to see every event site.",
         learns="A blueprint is a chart that knows what waits for what, ships the form teams order it with, and reaches the Marketplace through its own CI."),
 3: dict(time="11:30", act="Act I · Build", beat="Once teams can order event sites, everyone will ask Marta the same thing in chat: is mine up? Before the first order arrives, she builds one page that answers it for everyone, from live data, with the failing ones on top.",
         open="11:30. Before the first order, one page to see them all.", close="The page is live. At 14:00 the first team orders.",
         learns="A portal page is composed from widgets and live data, and published like code."),
 4: dict(time="14:00", act="Act II · Run", beat="Luca's Spring Summit opens tomorrow. For the first time he doesn't file a ticket. He finds EventSite under Blueprints and fills its form, copying the sizes from last year's ticket. One number is wrong in a way he didn't know Kubernetes refuses: the CPU request is larger than the limit. The platform tells him exactly what and where, and he fixes it in the same form he filled. Later a colleague deletes the check-in VM by hand in the cloud console, and the platform creates it again, as the event site declares it.",
         open="14:00, developer. Spring Summit opens tomorrow. No ticket this time.", close="Ready in minutes. The platform keeps the refusal on record. At 15:30 another team orders.",
         learns="Self-service includes the failure: the error is on the page, in plain words, and the fix is one field. What an event site declares, the platform keeps, even outside Kubernetes."),
 5: dict(time="15:30", act="Act II · Run", beat="The DevDay Milan team orders their event site with their own conventions, including a health check at /healthz. Their web server answers 404 there, so Kubernetes keeps restarting it. Nobody files a ticket. An alert fires, an incident opens with its cause already worked out, and Sara applies the fix to the event site itself, not to the pod.",
         open="15:30, on call. Nobody files a ticket. The alert does.", close="Two failures today, both fixed. Will they happen again tomorrow?",
         learns="An alert becomes an incident with a root cause and a fix a person applies, recorded as theirs."),
 6: dict(time="17:30", act="Act III · Improve", beat="Paolo ends every day with one question: what stops today's problems from coming back? He doesn't wait for the nightly run. He runs the review now. It reads the day, the refused order and the incident, and proposes changes to the event site blueprint so the next team can't make either mistake. Paolo opens the change request, and it goes through review like any other change.",
         open="17:30, head of platform. Two failures today. Paolo wants neither tomorrow.", close="The blueprint's change request is open. Once it merges, tomorrow's teams get a form that won't let them make today's mistakes.",
         learns="The platform improves itself through the same reviewed changes people make."),
}

ACTS = [
    ("Act I · Build", (1, 2, 3), "Morning. Marta turns what the platform team does by hand into things the platform knows: a kind, a blueprint, a page."),
    ("Act II · Run", (4, 5), "Afternoon. The first teams use it, and things go wrong the way they do in real life: a wrong value, then a wrong assumption at runtime."),
    ("Act III · Improve", (6,), "End of day. The platform reads its own day and proposes the change that stops it happening again."),
]

BEFORE = [
    ("Incident fixes target the composition", "incident-agent 0.3.0 + alert-provider 0.2.47", "Released", "A fix for an object a composition manages is written as a change to the composition's value; alert-provider accepts composition versions like v1-12-36. Live on 057.", "5"),
    ("Incident noise", "alert-provider 0.2.47, observability 0.1.20", "Released", "The default alerts no longer fire on the incident pipeline's own logs. Live, and the seeded Alert was patched. Close the old noise incidents from the portal before chapter 5.", "5"),
    ("Apply button and Run review now", "portal 1.8.65, nightly-review 0.1.30", "Released", "Apply sends an incident's fix as the person; Run review now starts a review from /reviews. Live.", "5, 6"),
    ("The review sees incidents and compositions", "nightly-review 0.1.30", "Released", "Incidents, failed or recovered compositions and their refusal events are evidence. Live.", "6"),
    ("Agentiko knows incidents and reviews", "autopilot 0.6.9", "Released", "Live on 057.", "5, 6"),
    ("Blueprint CI publishes to the Marketplace", "portal 1.8.66, builder-scaffold, charts, frontend 1.6.94, core-provider-agent 0.62.0", "Released", "A new blueprint's CI publishes to the org Helm repository with RELEASE_FEED_TOKEN, and the Marketplace reads it. First real test: chapter 2.", "2, 4"),
    ("Config Connector", "installer session", "Released", "Live in cluster mode (one GCP service account for the cluster). A ComputeInstance dry run in demo-system passed.", "2, 4"),
    ("Typeform token and personas", "you", "Released", "typeform-token exists; luca (devs), sara (sre), paolo (admins) exist with their rights checked.", "all"),
    ("Path-id warning in the Controller Builder", "frontend 1.6.96", "Released", "A parameter the document declares on the path item never reaches spec, so excluding it warned about a field the composer had invented. The composer now excludes only what spec carries, and explains the rest as a note. Live on 057 and asserted by the recorder's own gates.", "1"),
]

DECIDED = [
    ("Everything is filmed today", "Both tracks, all six chapters, in one day. The Agentiko track starts once the by-hand track's chapter 3 is done."),
    ("Real sign-in", "Luca, Sara and Paolo sign in as their own users, so the avatar and every confirm dialog show who acted."),
    ("Run review now", "Chapter 6 starts the review from the page instead of waiting for 02:00. That is also the story: Paolo reviews the day before it ends."),
    ("Two tracks, two sets of names", "By hand: acme-feedback, event-site, event-health, spring-summit, devday-milan. With Agentiko: event-feedback, meetup-site, meetup-health, cloud-meetup-turin, devday-firenze. Compositions go in demo-system."),
]

ORDER = [
    ("Done", "Every product fix is released and live on 057; Config Connector is live; the personas and the Typeform token exist."),
    ("Next", "Film chapter 1 by hand: the composer through Publish, then — after the merge and its release — Register, Create and the credential."),
    ("Then", "By hand: chapters 2 to 6, closing the old noise incidents before chapter 5."),
    ("After", "With Agentiko: chapters 1 to 6, same order."),
]

STATE_CLASS = {"Released": "done", "In review": "prog", "In progress": "prog", "Needs your go-ahead": "ask", "To do": "todo", "Being traced": "prog", "After the roll": "todo"}

# Cards for the Agentiko track where its names or steps differ.
STORY_B = {
    1: dict(close="Form is a Kubernetes kind now. Next: an event site that declares its own form."),
    4: dict(open="14:00, developer. Cloud Meetup Turin opens tomorrow. No ticket this time."),
    5: dict(open="15:30, on call. Nobody files a ticket for devday-firenze. The alert does."),
}
