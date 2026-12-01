import re

FILES = ["build.py", "chapters12.py", "story_data.py", "it_content.py", "build_it.py"]
R = [
 # artifact names
 ('bp="storefront", page="storefronts"', 'bp="event-site", page="event-sites"'),
 ('bp="shopfront", page="shopfronts"', 'bp="meetup-site", page="meetup-sites"'),
 ("spring-sale-sync", "spring-summit-checkin"), ("spring-sale", "spring-summit"), ("puppy-week", "devday-milan"),
 ("summer-sale", "autumn-summit"), ("kitten-days", "devday-rome"), ("shop-feedback", "event-feedback"),
 ("shopfronts", "meetup sites"), ("shopfront", "meetup site"),
 # company and teams
 ("Acme Pets", "Acme Events"), ("Puppy Week", "DevDay Milan"),
 ("Seasonal Campaigns team", "Events team"), ("team Campagne stagionali", "team Eventi"),
 # English phrases
 ("a small VM on Google Cloud that syncs orders with the warehouse", "a small VM on Google Cloud that syncs registrations with the venue's check-in desks"),
 ("a small VM on Google Cloud for the warehouse sync", "a small VM on Google Cloud that syncs registrations with the check-in desks"),
 ("the warehouse sync VM on Google Cloud", "the check-in sync VM on Google Cloud"),
 ("the warehouse VM", "the check-in VM"), ("warehouse", "check-in desks"),
 ("customers rate each storefront, and every event ends with an audience survey", "attendees rate every event, and every talk ends with an audience survey"),
 ("Every storefront gets a customer feedback form, and every event ends with an audience survey.", "Every event gets an attendee feedback form, and every talk ends with an audience survey."),
 ("a customer feedback Form", "an attendee feedback Form"), ("customer feedback", "attendee feedback"),
 ("the shop's web app", "the event's web app"), ("the shop's Deployment", "the event's web app"),
 ("The shop opens only once", "The site opens only once"), ("the shop must not open", "the site must not open"),
 ("S2 starts the shop", "S2 starts the web app"), ("the shop, its Service", "the web app, its Service"),
 ("then the shop", "then the web app"), ("The shop starts, then keeps restarting.", "The web app starts, then keeps restarting."),
 ("Luca's spring sale opens tomorrow", "Luca's Spring Summit opens tomorrow"), ("The spring sale opens tomorrow", "Spring Summit opens tomorrow"),
 ("The spring sale starts tomorrow", "Spring Summit opens tomorrow"), ("for the spring sale", "for Spring Summit"),
 ("the spring sale", "Spring Summit"),
 ("Ships a short-lived storefront for each campaign.", "Puts a short-lived site online for each event."),
 ("wants a storefront for the spring sale today, without a ticket", "wants the Spring Summit site today, without a ticket"),
 ("opens a storefront for every campaign, and each one used to take a week of tickets", "runs a site for every conference and meetup, and each one used to take a week of tickets"),
 ("Owns incidents for every storefront this week.", "Owns incidents for every event site this week."),
 # Italian phrases
 ("una piccola VM su Google Cloud che sincronizza gli ordini col magazzino", "una piccola VM su Google Cloud che sincronizza le iscrizioni con i banchi di check-in"),
 ("la VM di sincronizzazione su Google Cloud", "la VM di check-in su Google Cloud"), ("la VM del magazzino", "la VM del check-in"),
 ("i clienti valutano ogni storefront e ogni evento finisce con un sondaggio per il pubblico", "i partecipanti valutano ogni evento e ogni talk finisce con un sondaggio per il pubblico"),
 ("Ogni storefront ha un modulo di feedback per i clienti, e ogni evento finisce con un sondaggio per il pubblico.", "Ogni evento ha un modulo di feedback per i partecipanti, e ogni talk finisce con un sondaggio per il pubblico."),
 ("Form di feedback clienti", "Form di feedback per i partecipanti"),
 ("la web app del negozio", "la web app dell'evento"), ("il negozio non apre", "il sito non apre"), ("Il negozio apre solo", "Il sito apre solo"),
 ("S2 avvia il negozio", "S2 avvia la web app"), ("il negozio, il suo Service", "la web app, il suo Service"),
 ("poi il negozio", "poi la web app"), ("Il negozio parte, poi continua a riavviarsi.", "La web app parte, poi continua a riavviarsi."),
 ("rilegge il negozio", "rilegge la web app"),
 ("I saldi di primavera di Luca aprono domani", "Lo Spring Summit di Luca apre domani"), ("I saldi di primavera aprono domani", "Lo Spring Summit apre domani"),
 ("I saldi aprono domani", "Lo Spring Summit apre domani"), ("per i saldi di primavera", "per lo Spring Summit"),
 ("Mette online uno storefront per ogni campagna.", "Mette online un sito per ogni evento."),
 ("vuole lo storefront dei saldi di primavera oggi, senza ticket", "vuole il sito dello Spring Summit oggi, senza ticket"),
 ("apre uno storefront per ogni campagna, e ognuno richiedeva una settimana di ticket", "gestisce un sito per ogni conferenza e meetup, e ognuno richiedeva una settimana di ticket"),
 ("degli incidenti di tutti gli storefront", "degli incidenti di tutti i siti degli eventi"),
 # remaining generic tokens
 ("Storefronts", "Event sites"), ("Storefront's", "EventSite's"), ("Storefront", "EventSite"),
 ("storefronts", "event sites"), ("storefront's", "event site's"), ("storefront", "event site"),
 ("Event sites</b>", "Event sites</b>"),
]
for f in FILES:
    s = open(f).read()
    for a, b in R:
        s = s.replace(a, b)
    open(f, "w").write(s)
left = {}
for f in FILES:
    for m in re.findall(r"[A-Za-z'’-]*(?:shop|sale|puppy|kitten|customer|warehouse|Pets|negozi|saldi|magazzino|clienti)[A-Za-z'’-]*", open(f).read()):
        left[m] = left.get(m, 0) + 1
print(left)
