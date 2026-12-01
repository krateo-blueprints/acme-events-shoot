"""The audience cut of the storyboard.

Same source data as build.py / build_it.py, but it keeps only what someone watching
the story needs: the premise, the cast, and each chapter's two films with what the
person asked for and what they ended up with.

Dropped on purpose: the recorder-checks column, the artifact identifiers, the
"starts with" preconditions, the before-the-shoot table and the decisions log. Those
are production notes and they belong on the working pages, not in front of an audience.
"""
import html
import json
import os
import sys

LANG = sys.argv[1] if len(sys.argv) > 1 else "en"

if LANG == "it":
    import build_it as B
    import it_content as C
    PEOPLE, STORY, STORY_B, ACTS = C.PEOPLE, C.STORY, C.STORY_B, C.ACTS
    CHAPTERS = lambda: C.chapters(B.A, B.B)
    L = dict(hand="A mano", agent="Con Agentiko", ask="Cosa viene chiesto ad Agentiko",
             ends="Come finisce", watch="Cosa si vede", soon="Girato a breve",
             note="La ripresa finita — girata su un cluster Krateo vero.",
             sub="Sei capitoli, due modi di fare la stessa cosa: a mano, e chiedendo ad Agentiko.",
             cast="Chi c'è", every="Ogni capitolo è registrato dal vivo su un cluster vero. "
                                  "Niente mockup, niente montaggio creativo: quello che si vede è successo.",
             byhand="“A mano” vuol dire senza il pannello di Agentiko, non senza agenti: dal capitolo 4 in poi "
                    "l’analisi della piattaforma — un ordine rifiutato spiegato nel form, un incident con la "
                    "causa già individuata, una review che scrive proposte sul blueprint — è sulla pagina in "
                    "entrambe le serie. Quello che cambia è chi guida: la persona legge da sé, oppure lo "
                    "chiede ad Agentiko.")
    out_name, title = "audience-it.html", "Una giornata alla Acme Events"
else:
    import build as B
    from story_data import STORY, STORY_B, ACTS
    PEOPLE = B.PEOPLE
    CHAPTERS = B.chapters
    L = dict(hand="By hand", agent="With Agentiko", ask="What they ask Agentiko",
             ends="How it ends", watch="What you see", soon="Filming shortly",
             note="The finished take — recorded live on a Krateo cluster.",
             sub="Six chapters, two ways of doing the same thing: by hand, and by asking Agentiko.",
             cast="The cast", every="Every chapter is recorded live on a real cluster. "
                                    "No mockups and no creative editing: what you see happened.",
             byhand="“By hand” means without Agentiko’s rail, not without agents: from chapter 4 on, the "
                    "platform’s own analysis — a refused order explained in the form, an incident with its "
                    "root cause already worked out, a review that writes blueprint proposals — is on the "
                    "page in both series. What the two tracks differ in is who drives: the person reads it "
                    "themselves, or asks Agentiko.")
    out_name, title = "audience-en.html", "A Day at Acme Events"

e = html.escape


# Films published as artifact assets rather than as sibling files — the two mechanisms coexist, and a
# stem listed here wins. Needed because `files` is not available in every session, so any film added
# after the first publish arrives as an asset at /_blob/<id>.
BLOBS = {}
_bp = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"blobs-audience-{LANG}.json")
if os.path.exists(_bp):
    BLOBS = json.load(open(_bp))


def film(ch, tk):
    stem = B.FILMS.get((ch["num"], tk["mode"]))
    if not stem:
        return f'<div class="soon"><span>{e(L["soon"])}</span></div>'
    src = BLOBS.get(stem) or f"video/{stem}-{LANG}.mp4"
    return (f'<video class="film" controls preload="metadata" playsinline '
            f'src="{src}"></video>'
            f'<p class="note">{e(L["note"])}</p>')


def ask_block(tk):
    a = tk.get("ask")
    if not a:
        return ""
    lines = [a] if isinstance(a, str) else list(a)
    inner = "".join(f"<p>&ldquo;{e(s)}&rdquo;</p>" for s in lines)
    return f'<div class="ask"><div class="lbl">{e(L["ask"])}</div>{inner}</div>'


def take(ch, tk):
    person = PEOPLE[ch["person"]]
    mode = L["agent"] if tk["mode"] == "agent" else L["hand"]
    caps = "".join(f"<li>{e(c)}</li>" for _, c, _ in tk["script"] if c)
    return f"""<section class="take {tk['mode']}">
  <div class="th"><span class="badge">{e(mode)}</span>
    <span class="who">{e(person[0])} &middot; {e(person[1])}</span>
    <span class="len">{e(tk['length'])}</span></div>
  {film(ch, tk)}
  {ask_block(tk)}
  <div class="ends"><span class="lbl">{e(L['ends'])}</span> {e(tk['result'])}</div>
  <details class="watch"><summary>{e(L['watch'])}</summary><ol>{caps}</ol></details>
</section>"""


def chapter(ch):
    st = STORY[ch["num"]]
    takes = "".join(take(ch, tk) for tk in ch["takes"])
    return f"""<article class="ch" id="ch{ch['num']}">
  <header>
    <div class="meta"><span class="num">{ch['num']}</span>
      <span class="time">{e(st.get('time', ''))}</span>
      <span class="act">{e(st.get('act', ''))}</span></div>
    <h2>{e(ch['title'])}</h2>
    <p class="beat">{e(st.get('beat', ch.get('need', '')))}</p>
  </header>
  <div class="takes">{takes}</div>
</article>"""


CSS = """
:root{--bg:#fbfcfd;--fg:#141a21;--dim:#5b6876;--line:#dfe5ec;--card:#fff;--accent:#0C86AC;
  --shadow:0 1px 3px rgba(16,24,40,.06),0 1px 2px rgba(16,24,40,.04)}
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){--bg:#0d1117;--fg:#e8edf3;--dim:#9aa7b4;--line:#243040;--card:#131a24;
    --accent:#11B2E2;--shadow:0 1px 3px rgba(0,0,0,.4)}
}
:root[data-theme="dark"]{--bg:#0d1117;--fg:#e8edf3;--dim:#9aa7b4;--line:#243040;--card:#131a24;
  --accent:#11B2E2;--shadow:0 1px 3px rgba(0,0,0,.4)}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);
  font:16px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
.wrap{max-width:1180px;margin:0 auto;padding:0 16px 96px}
header.top{padding:64px 0 36px;border-bottom:1px solid var(--line);margin-bottom:40px}
header.top h1{margin:0 0 10px;font-size:clamp(30px,5vw,46px);letter-spacing:-.02em}
header.top p{margin:0;max-width:62ch;color:var(--dim);font-size:18px}
header.top .every{margin-top:18px;font-size:14px;color:var(--dim);border-left:2px solid var(--accent);padding-left:12px}
header.top .byhand{margin-top:14px;font-size:13.5px;color:var(--dim);max-width:78ch}
.cast{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:14px;margin:0 0 56px}
.cast .p{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;box-shadow:var(--shadow)}
.cast .pn{font-weight:650}.cast .pr{color:var(--accent);font-size:13px;margin-bottom:6px}
.cast p{margin:0;font-size:14px;color:var(--dim)}
.ch{margin:0 0 72px;scroll-margin-top:16px}
.ch header .meta{display:flex;gap:12px;align-items:baseline;font-size:13px;color:var(--dim);margin-bottom:6px}
.ch .num{display:inline-grid;place-items:center;width:26px;height:26px;border-radius:50%;
  background:var(--accent);color:#fff;font-weight:700;font-size:13px}
.ch h2{margin:0 0 10px;font-size:clamp(22px,3vw,30px);letter-spacing:-.01em}
.ch .beat{margin:0 0 24px;max-width:78ch;color:var(--dim)}
.takes{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:22px}
.take{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;min-width:0;box-shadow:var(--shadow)}
.th{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:12px}
.badge{font-size:12px;font-weight:650;letter-spacing:.04em;text-transform:uppercase;
  padding:3px 9px;border-radius:20px;border:1px solid var(--line)}
.take.agent .badge{background:rgba(17,178,226,.14);border-color:rgba(17,178,226,.5);color:var(--accent)}
.who{font-size:13px;color:var(--dim)}.len{margin-left:auto;font-size:12px;color:var(--dim)}
video.film{width:100%;border-radius:8px;background:#000;display:block}
.note{margin:8px 0 0;font-size:12px;color:var(--dim)}
.soon{display:grid;place-items:center;aspect-ratio:16/9;border:1px dashed var(--line);
  border-radius:8px;color:var(--dim);font-size:14px}
.ask{margin:14px 0 0;padding:12px 14px;border-left:2px solid var(--accent);background:rgba(17,178,226,.06)}
.ask .lbl{font-size:11px;letter-spacing:.07em;text-transform:uppercase;color:var(--dim);margin-bottom:6px}
.ask p{margin:0 0 6px;font-style:italic}.ask p:last-child{margin:0}
.ends{margin-top:14px;font-size:14px}
.ends .lbl{font-size:11px;letter-spacing:.07em;text-transform:uppercase;color:var(--dim);margin-right:6px}
.watch{margin-top:12px;font-size:14px}
.watch summary{cursor:pointer;color:var(--accent);font-size:13px}
.watch ol{margin:10px 0 0;padding-left:20px;color:var(--dim)}
.watch li{margin-bottom:5px}
@media (max-width:640px){.takes{grid-template-columns:1fr}header.top{padding-top:40px}}
"""


def build():
    chs = CHAPTERS()
    cast = "".join(f'<div class="p"><div class="pn">{e(v[0])}</div>'
                   f'<div class="pr">{e(v[1])}</div><p>{e(v[2])}</p></div>'
                   for k, v in PEOPLE.items() if k != "agentiko")
    body = "".join(chapter(c) for c in chs)
    doc = f"""<!doctype html>
<html lang="{LANG}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><style>{CSS}</style></head>
<body><div class="wrap">
<header class="top"><h1>{e(title)}</h1><p>{e(L['sub'])}</p>
<p class="every">{e(L['every'])}</p>
<p class="byhand">{e(L['byhand'])}</p></header>
<div class="cast">{cast}</div>
{body}
</div></body></html>"""
    open(out_name, "w", encoding="utf-8").write(doc)
    print("ok", out_name, len(doc))


build()
