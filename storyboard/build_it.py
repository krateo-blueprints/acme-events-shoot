"""Builds storyboard-it.html: the Italian presenter edition, with one comic strip per chapter."""
import json
import base64
import html
import os

import it_content as C

HERE = os.path.dirname(os.path.abspath(__file__))
b64 = lambda f: base64.b64encode(open(os.path.join(HERE, f), "rb").read()).decode()
PO, AG = b64("platformops.png"), b64("agentiko.png")
e = html.escape
L = C.LABELS

A = dict(kind="acme-feedback", bp="event-site", page="event-health", c4="spring-summit", c5="devday-milan")
B = dict(kind="event-feedback", bp="meetup-site", page="meetup-health", c4="cloud-meetup-turin", c5="devday-firenze")

INK = "var(--ink)"
PAPER = "var(--surface)"

PROPS = {
    "ticket": '<g transform="translate(0,6)"><rect x="0" y="0" width="56" height="34" rx="4" fill="#fff3c4" stroke="{i}" stroke-width="2"/><line x1="40" y1="2" x2="40" y2="32" stroke="{i}" stroke-dasharray="3 3"/><text x="20" y="23" font-size="15" font-weight="700" text-anchor="middle" fill="{i}">#42</text></g>',
    "laptop": '<g><rect x="4" y="0" width="52" height="34" rx="3" fill="#cfeefa" stroke="{i}" stroke-width="2"/><rect x="10" y="6" width="40" height="22" fill="#ffffff" stroke="{i}"/><path d="M0 38 h60 l-4 6 h-52 z" fill="#9aa8b5" stroke="{i}" stroke-width="2"/></g>',
    "doc": '<g><path d="M8 0 h32 l12 12 v40 h-44 z" fill="#ffffff" stroke="{i}" stroke-width="2"/><line x1="15" y1="20" x2="44" y2="20" stroke="{i}"/><line x1="15" y1="28" x2="44" y2="28" stroke="{i}"/><line x1="15" y1="36" x2="36" y2="36" stroke="{i}"/></g>',
    "pr": '<g fill="none" stroke="{i}" stroke-width="3"><circle cx="10" cy="8" r="6" fill="#ffffff"/><circle cx="10" cy="46" r="6" fill="#ffffff"/><circle cx="46" cy="46" r="6" fill="#d4f5dd"/><line x1="10" y1="14" x2="10" y2="40"/><path d="M46 40 v-14 q0 -12 -12 -12 h-10"/></g>',
    "form": '<g><rect x="0" y="0" width="56" height="52" rx="4" fill="#ffffff" stroke="{i}" stroke-width="2"/><text x="8" y="16" font-size="13" fill="#f0a845">★★★★☆</text><rect x="8" y="24" width="40" height="8" rx="2" fill="#e8edf2" stroke="{i}"/><rect x="8" y="38" width="22" height="8" rx="2" fill="#11b2e2"/></g>',
    "blocks": '<g stroke="{i}" stroke-width="2"><rect x="0" y="0" width="24" height="24" rx="3" fill="#cfeefa"/><rect x="30" y="0" width="24" height="24" rx="3" fill="#ffe3b3"/><rect x="0" y="30" width="24" height="24" rx="3" fill="#d4f5dd"/><rect x="30" y="30" width="24" height="24" rx="3" fill="#e6dcff"/></g>',
    "graph": '<g stroke="{i}" stroke-width="2"><line x1="12" y1="12" x2="46" y2="28"/><line x1="12" y1="44" x2="46" y2="28"/><circle cx="12" cy="12" r="8" fill="#ffe3b3"/><circle cx="12" cy="44" r="8" fill="#e6dcff"/><circle cx="46" cy="28" r="10" fill="#cfeefa"/></g>',
    "gear": '<g transform="translate(30,30)"><rect x="-5" y="-30" width="10" height="13" rx="2" fill="#cfeefa" stroke="{i}" stroke-width="2" transform="rotate(0)"/><rect x="-5" y="-30" width="10" height="13" rx="2" fill="#cfeefa" stroke="{i}" stroke-width="2" transform="rotate(45)"/><rect x="-5" y="-30" width="10" height="13" rx="2" fill="#cfeefa" stroke="{i}" stroke-width="2" transform="rotate(90)"/><rect x="-5" y="-30" width="10" height="13" rx="2" fill="#cfeefa" stroke="{i}" stroke-width="2" transform="rotate(135)"/><rect x="-5" y="-30" width="10" height="13" rx="2" fill="#cfeefa" stroke="{i}" stroke-width="2" transform="rotate(180)"/><rect x="-5" y="-30" width="10" height="13" rx="2" fill="#cfeefa" stroke="{i}" stroke-width="2" transform="rotate(225)"/><rect x="-5" y="-30" width="10" height="13" rx="2" fill="#cfeefa" stroke="{i}" stroke-width="2" transform="rotate(270)"/><rect x="-5" y="-30" width="10" height="13" rx="2" fill="#cfeefa" stroke="{i}" stroke-width="2" transform="rotate(315)"/><circle r="21" fill="#cfeefa" stroke="{i}" stroke-width="2"/><circle r="9" fill="#ffffff" stroke="{i}" stroke-width="2"/></g>',
    "shop": '<g stroke="{i}" stroke-width="2"><rect x="4" y="18" width="52" height="36" fill="#ffffff"/><path d="M0 18 l6 -16 h48 l6 16 z" fill="#e5484d"/><path d="M10 2 v16 M22 2 v16 M34 2 v16 M46 2 v16" stroke="#ffffff" stroke-width="3"/><rect x="22" y="32" width="16" height="22" fill="#cfeefa"/></g>',
    "badge": '<g><path d="M18 0 l10 14 l10 -14" fill="none" stroke="#11b2e2" stroke-width="4"/><rect x="8" y="12" width="40" height="44" rx="5" fill="#ffffff" stroke="{i}" stroke-width="2"/><rect x="8" y="12" width="40" height="12" rx="5" fill="#11b2e2" stroke="{i}" stroke-width="2"/><circle cx="28" cy="36" r="7" fill="#ffe0c2" stroke="{i}"/><line x1="16" y1="50" x2="40" y2="50" stroke="{i}" stroke-width="2"/></g>',
    "chat": '<g><path d="M0 4 q0 -4 4 -4 h48 q4 0 4 4 v28 q0 4 -4 4 h-30 l-10 10 v-10 h-8 q-4 0 -4 -4 z" fill="#ffffff" stroke="{i}" stroke-width="2"/><text x="28" y="24" font-size="18" font-weight="700" text-anchor="middle" fill="{i}">?</text></g>',
    "pie": '<g transform="translate(28,28)"><circle r="24" fill="#d4f5dd" stroke="{i}" stroke-width="2"/><path d="M0 0 L0 -24 A24 24 0 0 1 22 -9 z" fill="#e5484d" stroke="{i}" stroke-width="2"/><path d="M0 0 L22 -9 A24 24 0 0 1 17 17 z" fill="#ffe3b3" stroke="{i}" stroke-width="2"/></g>',
    "check": '<g transform="translate(28,28)"><circle r="22" fill="#2fb36f" stroke="{i}" stroke-width="2"/><path d="M-10 0 l7 8 l14 -16" fill="none" stroke="#ffffff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></g>',
    "alert": '<g><path d="M28 2 l26 48 h-52 z" fill="#ffd166" stroke="{i}" stroke-width="2" stroke-linejoin="round"/><text x="28" y="44" font-size="26" font-weight="800" text-anchor="middle" fill="{i}">!</text></g>',
    "cloud": '<g><path d="M14 40 q-14 0 -12 -12 q2 -10 14 -9 q4 -14 20 -12 q14 2 14 16 q10 2 8 11 q-2 6 -10 6 z" fill="#e8f4ff" stroke="{i}" stroke-width="2"/><rect x="20" y="22" width="18" height="12" rx="2" fill="#9aa8b5" stroke="{i}"/></g>',
    "bell": '<g><path d="M28 4 q-16 0 -16 20 v12 l-6 8 h44 l-6 -8 v-12 q0 -20 -16 -20 z" fill="#ffd166" stroke="{i}" stroke-width="2"/><circle cx="28" cy="50" r="5" fill="{i}"/><path d="M4 10 q-4 8 0 16 M52 10 q4 8 0 16" fill="none" stroke="#e5484d" stroke-width="3"/></g>',
    "coffee": '<g stroke="{i}" stroke-width="2"><path d="M6 14 h36 v22 q0 14 -18 14 q-18 0 -18 -14 z" fill="#ffffff"/><path d="M42 20 q12 0 10 10 q-2 8 -10 6" fill="none"/><path d="M16 2 q-4 5 0 9 M26 2 q-4 5 0 9" fill="none" stroke="#9aa8b5"/></g>',
}


HAIR = {
    "marta": ('#7a4a2a', 'M24 46 q-2 -32 26 -32 q28 0 26 32 q2 14 -4 26 l-4 -26 q-6 -14 -18 -16 q-12 2 -18 16 l-4 26 q-6 -12 -4 -26 z', ''),
    "luca": ('#2e2a26', 'M27 38 q4 -22 23 -22 q19 0 23 22 q-10 -10 -23 -10 q-13 0 -23 10 z', ''),
    "sara": ('#c4472f', 'M22 48 q-4 -34 28 -34 q32 0 28 34 l2 34 l-8 -2 l-2 -30 q-8 -14 -20 -14 q-12 0 -20 14 l-2 30 l-8 2 z', ''),
    "paolo": ('#9aa3ad', 'M26 34 q6 -16 24 -16 q18 0 24 16 q-8 -6 -24 -6 q-16 0 -24 6 z',
              '<circle cx="42" cy="46" r="8" fill="none" stroke="{i}" stroke-width="2.4"/><circle cx="58" cy="46" r="8" fill="none" stroke="{i}" stroke-width="2.4"/><line x1="50" y1="46" x2="50" y2="46" stroke="{i}" stroke-width="2.4"/><line x1="34" y1="44" x2="26" y2="42" stroke="{i}" stroke-width="2.4"/>'),
}

# One prop per person, drawn on top of the figure, so a reader tells them apart by
# silhouette instead of by reading a two-letter monogram.
TRAIT = {
    # Sara is the SRE on call: headset.
    "sara": f'<g fill="none" stroke="{INK}" stroke-width="2.6"><path d="M26 44 q0 -22 24 -22 q24 0 24 22"/><rect x="20" y="42" width="9" height="15" rx="4" fill="#e5484d"/><rect x="71" y="42" width="9" height="15" rx="4" fill="#e5484d"/><path d="M75 57 q0 12 -14 13" /></g><circle cx="59" cy="70" r="3.4" fill="#e5484d" stroke="{INK}" stroke-width="1.6"/>',
    # Paolo is the one in a collar.
    "paolo": f'<g><path d="M40 72 l10 10 l10 -10" fill="#ffffff" stroke="{INK}" stroke-width="2"/></g>',
    # Marta the builder: a pencil behind the ear.
    "marta": f'<g transform="rotate(-24 74 40)"><rect x="70" y="26" width="6" height="18" fill="#ffd166" stroke="{INK}" stroke-width="1.6"/><path d="M70 26 l3 -6 l3 6 z" fill="{INK}"/></g>',
}

# Text-weight versions of each shirt colour, so a speaker's name in the bubble can be
# set in their own colour and still clear 4.5:1 on the white bubble.
NAME_INK = {"marta": "#0b7ba6", "luca": "#945c06", "sara": "#b4262b", "paolo": "#5b3fb8", "agentiko": "#0a6a8c"}

# Height of each prop glyph in its own coordinates, so it can be stood on the floor line.
PROP_H = {"ticket": 40, "laptop": 44, "doc": 52, "pr": 52, "form": 52, "blocks": 54, "graph": 52,
          "gear": 60, "shop": 54, "badge": 56, "chat": 46, "pie": 52, "check": 50, "alert": 50,
          "cloud": 40, "bell": 55, "coffee": 50}

FIG_S, PROP_S = 1.62, 1.95          # the panel is twice as wide as it was; the art grows with it
W, H, FLOOR = 560, 212, 193         # viewBox, and the y the figures and props stand on


def figure(who, color, name):
    hair, path, extra = HAIR.get(who, HAIR["luca"])
    return (f'<g><path d="M18 108 q0 -36 32 -36 q32 0 32 36 z" fill="{color}" stroke="{INK}" stroke-width="2.5"/>'
            f'<circle cx="50" cy="44" r="24" fill="#ffe0c2" stroke="{INK}" stroke-width="2.5"/>'
            f'<path d="{path}" fill="{hair}"/>'
            f'<circle cx="42" cy="46" r="2.8" fill="{INK}"/><circle cx="58" cy="46" r="2.8" fill="{INK}"/>{extra.format(i=INK)}'
            f'<path d="M43 57 q7 6 14 0" fill="none" stroke="{INK}" stroke-width="2.2" stroke-linecap="round"/>'
            f'{TRAIT.get(who, "")}'
            f'<text x="50" y="104" font-size="13" font-weight="700" text-anchor="middle" fill="#ffffff" '
            f'font-family="IBM Plex Mono, monospace" letter-spacing="0.5">{name}</text></g>')


def robot():
    return (f'<g><line x1="50" y1="2" x2="50" y2="18" stroke="{INK}" stroke-width="2.5"/><circle cx="50" cy="2" r="5" fill="#ffd166" stroke="{INK}" stroke-width="2"/>'
            f'<rect x="22" y="18" width="56" height="42" rx="13" fill="#11b2e2" stroke="{INK}" stroke-width="2.5"/>'
            f'<rect x="30" y="28" width="40" height="20" rx="9" fill="#0b2a36"/>'
            f'<circle cx="41" cy="38" r="5" fill="#7ef0ff"/><circle cx="59" cy="38" r="5" fill="#7ef0ff"/>'
            f'<path d="M22 108 q0 -42 28 -42 q28 0 28 42 z" fill="#0e8fb8" stroke="{INK}" stroke-width="2.5"/>'
            f'<text x="50" y="104" font-size="10.5" font-weight="700" text-anchor="middle" fill="#ffffff" '
            f'font-family="IBM Plex Mono, monospace" letter-spacing="0.4">AGENTIKO</text></g>')


def person_svg(who):
    p = C.PEOPLE[who]
    return robot() if who == "agentiko" else figure(who, p[4], p[0].split()[0].upper())


def _fig(who, cx):
    """Stand `who` on the floor with their centre at x=cx."""
    return f'<g transform="translate({cx - 50 * FIG_S:.0f},{FLOOR - 108 * FIG_S:.0f}) scale({FIG_S})">{person_svg(who)}</g>'


def _prop(name, cx):
    h = PROP_H.get(name, 52)
    return (f'<g transform="translate({cx - 28 * PROP_S:.0f},{FLOOR - h * PROP_S:.0f}) scale({PROP_S})">'
            f'{PROPS[name].format(i=INK)}</g>')


def panel(i, narr, props, lines):
    speakers = [w for w, _ in lines]
    if len(speakers) == 1:
        art = _fig(speakers[0], 118)
        at = [[], [340], [300, 448]][min(len(props), 2)]
        art += "".join(_prop(pr, x) for pr, x in zip(props, at))
        tails = ["20%"]
    else:
        art = _fig(speakers[0], 104) + _fig(speakers[1], 456)
        art += _prop(props[0], 280) if props else ""
        tails = ["18%", "82%"]
    svg = (f'<svg viewBox="0 0 {W} {H}" aria-hidden="true">'
           f'<rect x="0" y="{FLOOR}" width="{W}" height="{H - FLOOR}" fill="var(--floor)"/>{art}</svg>')
    bubbles = "".join(
        f'<div class="bubble b{k}" style="--tail:{tails[min(k, len(tails) - 1)]}">'
        f'<b style="color:{NAME_INK.get(w, INK)}">{e(C.PEOPLE[w][0].split()[0])}:</b> {e(t)}</div>'
        for k, (w, t) in enumerate(lines))
    return f'<div class="panel"><div class="narr">{e(narr)}</div><div class="bubbles">{bubbles}</div>{svg}</div>'


def strip(num):
    return '<div class="strip">' + "".join(panel(i, *pn) for i, pn in enumerate(C.STRIPS[num])) + '</div>'


def cover(ch, tk):
    sub = "With Agentiko" if tk["mode"] == "agent" else "By hand"
    title = {4: "Ordering an event site", 5: "Incident response", 6: "Daily review"}.get(ch["num"], ch["title"])
    return f"""<figure class="cover-fig"><div class="cover" role="img" aria-label="Copertina: {e(title)}, {sub}">
  <div class="cv-logos"><span class="lg lg-po"></span><span class="cv-div"></span><span class="lg lg-ag"></span></div>
  <div class="cv-rule"></div><div class="cv-title">{e(title)}</div><div class="cv-sub">{sub}</div>
  <div class="cv-tag">{e(tk['tag'])}</div><div class="cv-foot">Recorded live on a Krateo cluster · Chapter {ch['num']} of 6</div>
</div><figcaption>{e(L['cover_note'])}</figcaption></figure>"""


# The takes that are finished and shipped, keyed (chapter, mode). A chapter with no entry
# still shows its cover card, so the page never implies a film that does not exist.
FILMS = {
    (1, "hand"): "chapter1-byhand", (1, "agent"): "chapter1-agentiko",
    (2, "hand"): "chapter2-byhand", (2, "agent"): "chapter2-agentiko",
    (3, "hand"): "chapter3-byhand", (3, "agent"): "chapter3-agentiko",
    (4, "hand"): "chapter4-byhand", (4, "agent"): "chapter4-agentiko",
    (5, "hand"): "chapter5-byhand", (5, "agent"): "chapter5-agentiko",
    (6, "hand"): "chapter6-byhand", (6, "agent"): "chapter6-agentiko",
}


# Films published as artifact assets rather than as sibling files. A stem listed here wins over
# video/<stem>-<lang>.mp4. Needed because the `files` publish parameter is not available in every
# session, so any film added after the first publish arrives as an asset at /_blob/<id>.
BLOBS = {}
_bp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blobs-storyboard-it.json")
if os.path.exists(_bp):
    BLOBS = json.load(open(_bp))


def media(ch, tk):
    """La ripresa finita, se c'e; altrimenti la copertina."""
    stem = FILMS.get((ch["num"], tk["mode"]))
    if not stem:
        return cover(ch, tk)
    return (f'<div class="film-wrap"><video class="film" controls preload="metadata" playsinline '
            f'src="{BLOBS.get(stem) or f"video/{stem}-it.mp4"}"></video>'
            f'<p class="film-note">La ripresa finita — girata su un cluster Krateo vero, '
            f'con le didascalie impresse nel video.</p></div>')



def _ask_html(a, label, turns):
    """Una richiesta, o una conversazione di piu turni — il rail prende un messaggio alla volta."""
    if not a:
        return ""
    lines = (f"<p>“{e(a)}”</p>" if isinstance(a, str)
             else "".join(f"<p><span class='turn'>{e(t)}</span> “{e(s)}”</p>"
                          for t, s in zip(turns, a)))
    return f"<div class='ask'><div class='lbl'>{e(label)}</div>{lines}</div>"


def take_html(ch, tk):
    p = C.PEOPLE[ch["person"]]
    st = dict(C.STORY[ch["num"]], **C.STORY_B.get(ch["num"], {})) if tk["mode"] == "agent" else C.STORY[ch["num"]]
    sub = L["agent"] if tk["mode"] == "agent" else L["hand"]
    rows = f"<tr class='card'><td class='n'>0</td><td>{e(L['opencard'])}</td><td class='cap'>{e(st['open'])}</td><td class='gate'>—</td></tr>"
    rows += "".join(f"<tr><td class='n'>{i}</td><td>{e(a)}</td><td class='cap'>{e(c)}</td><td class='gate'>{e(g) if g else '—'}</td></tr>" for i, (a, c, g) in enumerate(tk["script"], 1))
    rows += f"<tr class='card'><td class='n'>fine</td><td>{e(L['closecard'])}</td><td class='cap'>{e(st['close'])}</td><td class='gate'>—</td></tr>"
    rows += f"<tr class='card'><td class='n'>+</td><td>Cartello finale: link pubblico e QR code del modulo Audience feedback</td><td class='cap'>Audience feedback</td><td class='gate'>link opens the form</td></tr>"
    ask = _ask_html(tk.get("ask"), L['ask'], ["Primo messaggio", "A review finita"])
    start = "".join(f"<li>{e(s)}</li>" for s in tk["start"])
    extra = (" · " + (tk['t']['c4'] if ch['num'] == 4 else tk['t']['c5'])) if ch['num'] in (4, 5) else ""
    return f"""<article class="take" id="c{ch['num']}-{tk['mode']}">
  <header class="take-head"><span class="mode {tk['mode']}">{sub}</span><h3>{e(ch['title'])}</h3><span class="len">{e(tk['length'])}</span></header>
  <div class="take-top">{media(ch, tk)}
    <dl class="facts">
      <div><dt>{e(L['persona'])}</dt><dd><b>{e(p[0])}</b>, {e(p[1])}</dd></div>
      <div><dt>{e(L['artifacts'])}</dt><dd class="mono">kind {tk['t']['kind']} · blueprint {tk['t']['bp']} · page {tk['t']['page']}{extra}</dd></div>
      <div><dt>{e(L['starts'])}</dt><dd><ul>{start}</ul></dd></div>
      <div><dt>{e(L['ends'])}</dt><dd>{e(tk['result'])}</dd></div>
    </dl></div>{ask}
  <div class="script-wrap"><table class="script"><thead><tr><th>#</th><th>{e(L['onscreen'])}</th><th>{e(L['caption'])}</th><th>{e(L['checks'])}</th></tr></thead><tbody>{rows}</tbody></table></div>
</article>"""


def build():
    chs = C.chapters(A, B)
    nav = "".join(f"<a href='#ch{c['num']}'><span class='mono'>{c['num']}</span> {e(c['title'])}</a>" for c in chs)
    cast = "".join(f"<div class='person'><div class='pn'><span class='dot' style='background:{v[4]}'></span>{e(v[0])}</div><div class='pr'>{e(v[1])}</div><p>{e(v[2])}</p><p class='want'>{e(v[3][:1].upper() + v[3][1:])}.</p></div>" for k, v in C.PEOPLE.items() if k != 'agentiko')
    stc = {"In review": "prog", "In progress": "prog", "Needs your go-ahead": "ask", "To do": "todo", "Being traced": "prog", "After the roll": "todo", "Released": "done"}
    before = "".join(f"<tr><td><b>{e(a)}</b><div class='own mono'>{e(b)}</div></td><td><span class='st {stc[c]}'>{e(C.STATE_IT[c])}</span></td><td>{e(d)}</td><td class='mono'>{e(x)}</td></tr>" for a, b, c, d, x in C.BEFORE)
    dec = "".join(f"<div class='dec'><h4>{e(a)}</h4><p class='rec'>{e(b)}</p></div>" for a, b in C.DECIDED)
    order = "".join(f"<li><span class='mono day'>{e(a)}</span><span>{e(b)}</span></li>" for a, b in C.ORDER)
    acts = ""
    for act, nums, sumy in C.ACTS:
        beats = "".join(f"<li><span class='mono t'>{C.STORY[n]['time']}</span><div><b>{e([c for c in chs if c['num'] == n][0]['title'])}</b><p>{e(C.STORY[n]['beat'])}</p></div></li>" for n in nums)
        acts += f"<div class='act'><h3>{e(act)}</h3><p class='act-sum'>{e(sumy)}</p><ol class='beats'>{beats}</ol></div>"
    body = ""
    for c in chs:
        p = C.PEOPLE[c["person"]]
        st = C.STORY[c["num"]]
        fail = f"<div class='fail'><div class='lbl'>{e(L['failure_real'] if c['num'] in (4, 5) else L['failure_promise'])}</div><p>{e(c['failure'])}</p></div>" if c.get("failure") else ""
        body += f"""<section class="chapter" id="ch{c['num']}">
  <div class="ch-head"><span class="ch-num mono">{e(L['chapter'])} {c['num']}</span><h2>{e(c['title'])}</h2><span class="ch-area mono">{e(c['area'])}</span></div>
  <div class="lbl strip-lbl">{e(L['strip'])}</div>{strip(c['num'])}
  <div class="story"><div class="lbl">{e(st['act'])} · {st['time']}</div><p>{e(st['beat'])}</p><p class="learns"><span class="lbl">{e(L['learns'])}</span> {e(st['learns'])}</p></div>
  <div class="scenario"><div class="lbl">{e(L['scenario'])}</div><p>{e(c['need'])}</p><p class="who">{e(L['persona'])}: <b>{e(p[0])}</b>, {e(p[1])}</p></div>
  {fail}{''.join(take_html(c, t) for t in c['takes'])}
</section>"""
    css = open(os.path.join(HERE, "style.css")).read() + open(os.path.join(HERE, "style_it.css")).read()
    return f"""<title>Una giornata in Acme Events</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&family=Comic+Neue:wght@400;700&display=swap">
<style>{css}
.lg-po{{background-image:url(data:image/png;base64,{PO});aspect-ratio:480/99}}
.lg-ag{{background-image:url(data:image/png;base64,{AG});aspect-ratio:480/119}}</style>
<div class="wrap" lang="it">
<header class="top">
  <div class="eyebrow mono">{e(L['eyebrow'])}</div>
  <h1>{e(L['title'])}</h1>
  <p class="lede">{e(L['lede'])}</p>
  <ol class="chain"><li><span class="mono">1</span>Kind <b>Form</b></li><li><span class="mono">2</span>Blueprint <b>EventSite</b></li><li><span class="mono">3</span>Pagina <b>Event sites</b></li><li><span class="mono">4</span>Ordine fallito, corretto</li><li><span class="mono">5</span>Allarme, incidente, corretto</li><li><span class="mono">6</span>La review propone</li></ol>
  <nav class="toc"><a href="#story"><span class="mono">≡</span> {e(L['toc_story'])}</a>{nav}<a href="#before"><span class="mono">!</span> {e(L['toc_before'])}</a></nav>
</header>
<section class="block" id="story"><h2 class="sec">{e(L['story'])}</h2><p class="logline">{e(L['logline'])}</p><div class="acts">{acts}</div><p class="note">{e(L['note_cards'])}</p></section>
<section class="block"><h2 class="sec">{e(L['cast'])}</h2><div class="cast">{cast}</div></section>
<section class="block" id="before"><h2 class="sec">{e(L['before'])}</h2><p class="note">{e(L['before_note'])}</p>
  <div class="tbl-wrap"><table class="before"><thead><tr><th>{e(L['change'])}</th><th>{e(L['state'])}</th><th>{e(L['why'])}</th><th>{e(L['chapters'])}</th></tr></thead><tbody>{before}</tbody></table></div>
  <h3 class="sub">{e(L['decided'])}</h3><div class="decs">{dec}</div>
  <h3 class="sub">{e(L['plan'])}</h3><ol class="order">{order}</ol></section>
{body}
<footer class="foot mono">{e(L['foot'])}</footer>
</div>"""


open(os.path.join(HERE, "storyboard-it.html"), "w").write(build())
print("ok", os.path.getsize(os.path.join(HERE, "storyboard-it.html")))
