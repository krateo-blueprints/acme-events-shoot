"""The covers, the opening and closing cards and the end slate, as mp4 segments that join onto a take.

WHAT WAS MISSING. Every one of the twelve takes is scripted to open on a cover and an opening card and to
end on a closing card and an end slate. The storyboard draws the cover (storyboard/build.py cover()) and
writes the cards (storyboard/story_data.py open= and close=), but nothing turned either into video. This
does, and it joins them onto a take without touching the take's pixels.

HOW IT RENDERS. The same way burn_captions.py renders its caption bars: in Chromium, from the storyboard's
own CSS. The ffmpeg on this machine (Homebrew 8.1.1) is built without libass and without libfreetype — no
`subtitles`, no `ass`, no `drawtext` — so every glyph here is set by the browser and ffmpeg only ever sees
a finished 1920x1080 PNG. Type is IBM Plex, from Google Fonts, as in the storyboard; without a network the
render still succeeds on the system stack and says so.

WHY IT JOINS WITHOUT RE-ENCODING. A take is H.264 High / yuv420p / crf 20 / +faststart at 25 fps, carrying
the colour properties of the webm it was cut from. Encode a still with the same settings and nothing else,
and its SPS differs in three places, which forces a re-encode of the whole take at join time. VF below
fixes those three, and the slate's avcC then comes out byte-identical to a take's — checked against
takes/ch1-a/ch1-a-seg1-en.mp4. concat() therefore copies every stream through.

USE IT
    import slates
    slates.concat([slates.cover(1, "hand", 3.5),
                   slates.card(slates.card_text(1, "hand", "open"), 3.5),
                   "takes/ch1-a/ch1-a-seg1-en.mp4",
                   slates.card(slates.card_text(1, "hand", "close"), 4.0),
                   slates.end_slate("https://form.typeform.com/to/XXXX", 6.0)], "ch1-a-full.mp4")

    # or the whole assembly in one call, in either language:
    slates.take_video(1, "hand", "takes/ch1-a/ch1-a-seg1-en.mp4", "ch1-a-full-en.mp4", url=FORM_URL)
    slates.take_video(1, "hand", "takes/ch1-a/ch1-a-seg1-it.mp4", "ch1-a-full-it.mp4", lang="it", url=FORM_URL)

    python3 slates.py cover 1 hand --out c.mp4 --seconds 3.5
    python3 slates.py open 1 hand --out o.mp4            # the card's text comes from story_data.py
    python3 slates.py close 1 agent --lang it --out c.mp4
    python3 slates.py card "Any line" --out x.mp4
    python3 slates.py end-slate https://form.typeform.com/to/XXXX --out e.mp4
    python3 slates.py concat a.mp4 b.mp4 --out joined.mp4
    python3 slates.py take 1 hand takes/ch1-a/ch1-a-seg1-en.mp4 --out full.mp4 --url https://…
"""
import argparse
import base64
import hashlib
import html
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SB = os.path.join(HERE, "storyboard")
W, H, FPS = 1920, 1080, 25

# rec_common.to_mp4's encode, verbatim. A take is made with exactly these four pairs and nothing else.
X264 = ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart"]

# What a still cannot inherit, and a take carries from its webm: square pixels declared in the SPS, limited
# range, bt470bg matrix, chroma sited in the centre. Without these three the slate's SPS differs from the
# take's and the join has to re-encode. With them the avcC is byte-identical:
#   01640028ffe1001e67640028acd940780227e5c05a810102d2800000030080000019078c18cb01000668ebe1b2c8b0fdf8f8
VF = "format=yuv420p,setsar=1/1,setparams=range=tv:colorspace=bt470bg:chroma_location=center"

# Where a slate goes when the caller does not say. Each run reuses one directory, so an assembly's parts sit
# together and can be looked at after the fact.
WORK = os.path.join(tempfile.gettempdir(), "krateo-slates")

# Chapter titles and per-take tag lines: (title, tag by hand, tag with Agentiko). Copied from
# storyboard/chapters12.py (1 and 2) and storyboard/build.py (3 to 6) rather than imported, because build.py
# writes storyboard.html at import time and reading six titles is no reason to rebuild a storyboard. Copied
# the way burn_captions.py copies the caption bar's CSS: a change to a cover is made in two places on
# purpose, rather than drifting silently in one. The cover is English in both cuts, as build_it.py has it.
COVERS = {
    1: ("Controller Builder",
        "Typeform's forms API becomes a Kubernetes kind.",
        "One sentence turns Typeform's API into a kind."),
    2: ("Blueprint Builder",
        "An event site, as one blueprint, published to the Marketplace.",
        "The same blueprint, as a meetup site, from one sentence."),
    3: ("Portal Builder",
        "One page for every event site and its health.",
        "The same health page, from one sentence."),
    4: ("Ordering an event site",
        "A wrong value, read on the page, fixed in the form.",
        "Agentiko reads the failure and fixes the value."),
    5: ("Incident response",
        "An alert opens an incident. Its fix is applied and verified.",
        "Agentiko walks the incident and applies the fix."),
    6: ("Daily review",
        "The day's review turns its failures into change requests.",
        "Agentiko runs the review and opens the change."),
}
# The footer follows the card's language. Left in English on an Italian cut it is the one line
# that gives away a translated video, and the captions and card text already translate.
# The cover's footer, in ENGLISH in both cuts — the storyboard's own decision, not an oversight here.
# storyboard/build_it.py's cover() hardcodes this same English line into the ITALIAN storyboard, and
# it_content.LABELS calls the figure "Copertina del video, come apparirà (in inglese)". The cards under
# card_text() DO translate, because it_content.py carries them; the cover's tagline has no Italian in the
# storyboard, so a half-Italian cover is the only thing that would be wrong. If the cover should speak
# Italian, the six taglines (chapters12.py `tag=`) are what is missing, and they are the owner's to write.
FOOT = "Recorded live on a Krateo cluster · Chapter {n} of 6"

# The cover's styles, lifted from storyboard/style.css (:root's --cover-* and --f-*, body's 15px/1.55,
# .cover and .cv-*) and from build.py's two logo rules. Three changes, all forced by the medium:
#   .cover's `aspect-ratio:16/9; max-width:100%` becomes a fixed 1920x1080 — a video frame has one size;
#   `border-radius:8px` goes, or the page would show through the corners of a full-frame slate;
#   `position:relative`, so a card can sit over a frame of the take (see card(over=…)).
# The cqw units are untouched. A container query unit is a hundredth of the container's CONTENT box, so at
# 1920 wide with 7% side padding 1cqw = 16.512px and the design lands on 1080 to the pixel.
# .cd-*, .es-* and .bg are this file's own: the card and the end slate, in the cover's language.
SLATE_CSS = """
:root{
  --cover-bg:#0a0e12; --cover-ink:#ffffff; --cover-brand:#11b2e2;
  --f-sans:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",sans-serif;
  --f-mono:"IBM Plex Mono",ui-monospace,SFMono-Regular,Menlo,monospace;
}
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:var(--cover-bg)}
body{font:15px/1.55 var(--f-sans)}
.mono{font-family:var(--f-mono)}
.slate{position:relative;width:1920px;height:1080px;background:var(--cover-bg);color:var(--cover-ink);
  padding:6% 7%;display:flex;flex-direction:column;container-type:inline-size;font-family:var(--f-sans);
  overflow:hidden}
.slate>*{position:relative}
/* A card over a frame of the take: blurred, desaturated and sunk under the cover's own ground, so the app
   is recognisable behind the caption without any of its words competing with it. The scale covers the
   transparent edge a blur leaves behind. */
.bg{position:absolute;inset:0;background-size:cover;background-position:center;
  filter:blur(9px) saturate(.55);transform:scale(1.06)}
.bg::after{content:"";position:absolute;inset:0;background:rgba(10,14,18,.88)}
.cv-logos{display:flex;align-items:center;gap:3cqw;height:6.5cqw}
.lg{display:block;height:100%;background-size:contain;background-repeat:no-repeat;background-position:left center}
.cv-div{width:1px;height:80%;background:rgba(255,255,255,.45)}
.cv-rule{width:9cqw;height:.6cqw;background:var(--cover-brand);margin-top:8cqw}
.cv-title{font-weight:700;font-size:8.6cqw;line-height:1.05;margin-top:5cqw;letter-spacing:-.01em}
.cv-sub{color:var(--cover-brand);font-size:4.6cqw;margin-top:1cqw}
.cv-tag{font-size:3.2cqw;margin-top:4cqw;max-width:80%}
.cv-foot{font-family:var(--f-mono);font-size:1.9cqw;color:rgba(255,255,255,.55);margin-top:auto}

.card{justify-content:center}
.card .cv-rule{margin-top:0}
.cd-text{font-weight:600;line-height:1.25;margin-top:5cqw;max-width:88%;letter-spacing:-.005em}
.card .cv-foot{margin-top:5cqw}

.end .cv-rule{margin-top:6cqw}
.es-body{display:flex;align-items:center;gap:6cqw;margin-top:6cqw}
.es-text{flex:1;min-width:0}
.es-title{font-weight:700;font-size:6.4cqw;line-height:1.05;letter-spacing:-.01em}
.es-note{font-size:2.6cqw;color:rgba(255,255,255,.72);margin-top:2cqw;max-width:92%}
.es-url{font-family:var(--f-mono);color:var(--cover-brand);margin-top:3cqw;overflow-wrap:anywhere}
.es-qr{flex:0 0 auto;background:#fff;border-radius:1.4cqw;padding:1.4cqw;line-height:0}
.es-qr svg{display:block;width:23cqw;height:23cqw;shape-rendering:crispEdges}
"""

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
         'family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap">')

e = html.escape


# ----------------------------------------------------------------- the storyboard's own text

def _logos():
    """The two logos as data URIs, read from the storyboard beside their CSS rules in build.py."""
    out = []
    for f in ("platformops.png", "agentiko.png"):
        p = os.path.join(SB, f)
        if not os.path.exists(p):
            raise SystemExit(f"missing {p} — the cover's logos live in the storyboard")
        out.append(base64.b64encode(open(p, "rb").read()).decode())
    return out


def _story(lang):
    """STORY and STORY_B, from storyboard/story_data.py (en) or storyboard/it_content.py (it).

    These two are imported rather than copied: both are data only — no imports, no writes — so the cards
    keep one source of truth, and a reworded caption reaches the video without touching this file."""
    mod = {"en": "story_data", "it": "it_content"}.get(lang)
    if not mod:
        raise ValueError(f"lang must be en or it, not {lang!r}")
    if SB not in sys.path:
        sys.path.insert(0, SB)
    try:
        m = __import__(mod)
    except ImportError as err:
        raise SystemExit(f"cannot read the cards from {SB}/{mod}.py: {err}")
    return m.STORY, m.STORY_B


def card_text(chapter, mode, which="open", lang="en"):
    """The opening or closing caption for a take, exactly as build.py's take_html picks it: the Agentiko
    track overrides the chapter's card wherever STORY_B says so."""
    story, story_b = _story(lang)
    st = dict(story[chapter], **story_b.get(chapter, {})) if _mode(mode) == "agent" else story[chapter]
    return st[which]


def _mode(mode):
    if mode not in ("hand", "agent"):
        raise ValueError(f"mode must be hand or agent, not {mode!r}")
    return mode


def _out(out, name):
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        return out
    os.makedirs(WORK, exist_ok=True)
    return os.path.join(WORK, name)


# ----------------------------------------------------------------- Chromium renders the pixels

def _shoot(body, png):
    """One 1920x1080 PNG, rendered in Chromium. Warns if the webfonts never arrived or the slate overflows."""
    from playwright.sync_api import sync_playwright
    doc = f"<!doctype html><html><head><meta charset='utf-8'>{FONTS}<style>{SLATE_CSS}</style></head><body>{body}</body></html>"
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        page.set_content(doc)
        try:
            page.evaluate("document.fonts.ready")
        except Exception:
            pass
        # What this page actually loaded, not what one weight of it would answer: a card sets its caption in
        # 600 and would report a missing 700 it never asked for.
        plex = page.evaluate("() => [...document.fonts].filter(f => /IBM Plex/.test(f.family) "
                             "&& f.status === 'loaded').map(f => f.family + ' ' + f.weight)")
        if not plex:
            print("  ! IBM Plex did not load — the slate is set in the system stack, not the storyboard's type")
        tall = page.evaluate("() => { const s = document.querySelector('.slate'); return s.scrollHeight }")
        if tall > H:
            print(f"  ! the slate wants {tall}px of the 1080 it has — the bottom is cut off")
        page.screenshot(path=png)
        browser.close()
    return png


def _logos_html(po, ag):
    return (f"<style>.lg-po{{background-image:url(data:image/png;base64,{po});aspect-ratio:480/99}}"
            f".lg-ag{{background-image:url(data:image/png;base64,{ag});aspect-ratio:480/119}}</style>"
            "<div class='cv-logos'><span class='lg lg-po'></span><span class='cv-div'></span>"
            "<span class='lg lg-ag'></span></div>")


# ----------------------------------------------------------------- ffmpeg turns a PNG into a segment

def still_mp4(png, mp4, seconds):
    """A still held for `seconds`, encoded exactly as rec_common.to_mp4 encodes a take."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", str(FPS),
                    "-t", f"{float(seconds):.3f}", "-i", png, "-vf", VF] + X264 + [mp4], check=True)
    print(f"slate: {mp4} ({float(seconds):.1f}s)")
    return mp4


def frame(mp4, seconds, png):
    """One frame out of a video — what card(over=…) sits a caption on, and how a join is checked."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{float(seconds):.3f}", "-i", mp4,
                    "-frames:v", "1", png], check=True)
    return png


# ----------------------------------------------------------------- the four slates

def cover(chapter, mode, seconds=3.5, out=None, png=None, lang="en"):
    """The chapter's cover, held for `seconds`. Same markup as storyboard/build.py's cover()."""
    mode = _mode(mode)
    title, hand, agent = COVERS[chapter]
    sub = "With Agentiko" if mode == "agent" else "By hand"
    tag = agent if mode == "agent" else hand
    po, ag = _logos()
    body = (f"<div class='slate cover'>{_logos_html(po, ag)}"
            "<div class='cv-rule'></div>"
            f"<div class='cv-title'>{e(title)}</div>"
            f"<div class='cv-sub'>{sub}</div>"
            f"<div class='cv-tag'>{e(tag)}</div>"
            f"<div class='cv-foot'>{e(FOOT.format(n=chapter))}</div></div>")
    mp4 = _out(out, f"cover-ch{chapter}-{mode}-{lang}.mp4")
    return still_mp4(_shoot(body, png or os.path.splitext(mp4)[0] + ".png"), mp4, seconds)


def card(text, seconds=3.5, out=None, png=None, foot=None, over=None):
    """An opening or closing card: the caption on the cover's dark ground, under the cover's brand rule.

    `over` is a still to run it over instead — storyboard/build.py scripts the cards as "the opening card
    over the first frame", and frame(take, 0, png) gets that frame. The still is dimmed to 84% ground so
    the caption carries; without it the card is the flat #0a0e12 the covers use.

    The caption sets itself: three sizes, picked by length, so a two-line opener and a five-line closer
    both fill the frame without either overflowing it."""
    n = len(text)
    size = 6.0 if n <= 60 else 5.0 if n <= 110 else 4.2
    bg = ""
    if over:
        b = base64.b64encode(open(over, "rb").read()).decode()
        kind = "png" if over.lower().endswith(".png") else "jpeg"
        bg = f"<div class='bg' style='background-image:url(data:image/{kind};base64,{b})'></div>"
    tail = f"<div class='cv-foot'>{e(foot)}</div>" if foot else ""
    body = (f"<div class='slate card'>{bg}<div class='cv-rule'></div>"
            f"<div class='cd-text' style='font-size:{size}cqw'>{e(text)}</div>{tail}</div>")
    # Named after the text, not hash(), which is salted per process: the same card lands on the same path
    # on every run, so a second go reuses its file instead of littering.
    mp4 = _out(out, "card-" + hashlib.md5(text.encode()).hexdigest()[:8] + ".mp4")
    return still_mp4(_shoot(body, png or os.path.splitext(mp4)[0] + ".png"), mp4, seconds)


def open_card(chapter, mode, seconds=3.5, lang="en", out=None, over=None):
    """The chapter's opening card, with its text from the storyboard."""
    return card(card_text(chapter, mode, "open", lang), seconds, out=out or None,
                png=None, foot=FOOT.format(n=chapter), over=over)


def close_card(chapter, mode, seconds=4.0, lang="en", out=None, over=None):
    """The chapter's closing card, with its text from the storyboard."""
    return card(card_text(chapter, mode, "close", lang), seconds, out=out or None,
                png=None, foot=FOOT.format(n=chapter), over=over)


def qr_svg(url, dark="#0a0e12"):
    """The link as an SVG QR, inline so the slate's CSS can keep its edges crisp.

    segno is the library that is here (1.6.6); `qrcode` is not installed. If segno goes, the end slate says
    so and renders the link alone rather than quietly dropping the code."""
    try:
        import segno
    except ImportError:
        return None
    return segno.make(url, error="m").svg_inline(scale=10, border=0, dark=dark, light="#ffffff")


def end_slate(url, seconds=6.0, title="Audience feedback", note=None, out=None, png=None, foot=None):
    """The last frame: the form's public link, and a QR of the same link to point a phone at."""
    po, ag = _logos()
    code = qr_svg(url)
    if code is None:
        print("  ! no QR: neither segno nor qrcode is installed (pip3 install segno) — the link stands alone")
    qr = f"<div class='es-qr'>{code}</div>" if code else ""
    # The link sets itself to stay on one line beside the QR: the column it has is 1126px, and IBM Plex Mono
    # advances 0.6em, so 48 characters is what 2.3cqw holds. A long link steps down rather than breaking
    # mid-word, which is what a link people are meant to type needs.
    n = len(url)
    size = 2.3 if n <= 48 else 1.9 if n <= 59 else 1.6
    body = (f"<div class='slate end'>{_logos_html(po, ag)}"
            "<div class='cv-rule'></div>"
            "<div class='es-body'><div class='es-text'>"
            f"<div class='es-title'>{e(title)}</div>"
            + (f"<div class='es-note'>{e(note)}</div>" if note else "") +
            f"<div class='es-url' style='font-size:{size}cqw'>{e(url)}</div></div>{qr}</div>"
            f"<div class='cv-foot'>{e(foot) if foot else 'Recorded live on a Krateo cluster'}</div></div>")
    mp4 = _out(out, "end-slate.mp4")
    return still_mp4(_shoot(body, png or os.path.splitext(mp4)[0] + ".png"), mp4, seconds)


# ----------------------------------------------------------------- joining them to a take

def probe(path):
    """width, height, pixel format, frame rate, frames and duration, as ffprobe reports them."""
    keys = "stream=width,height,pix_fmt,r_frame_rate,nb_frames,codec_name,profile:format=duration"
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", keys, "-of", "default=nw=1", path],
                       capture_output=True, text=True, check=True)
    return dict(l.split("=", 1) for l in r.stdout.strip().splitlines() if "=" in l)


def _avcc(path):
    """The mp4's avcC: the SPS and PPS a player configures its decoder from. Two parts whose avcC agrees
    can be copied into one file; two that disagree cannot, whatever their resolution says."""
    d = open(path, "rb").read()
    i = d.find(b"avcC")
    return d[i + 4:i + 40].hex() if i > 0 else None


def concat(parts, out, verify=True):
    """Join the parts into one mp4, copying the streams — the take's pixels come through untouched.

    The copy is tried first and the result is decoded end to end to prove it. Only if the parts disagree
    does this re-encode, and then it says so in one line, because a re-encode is a second generation of
    the take and the slates are not worth that."""
    parts = [os.path.abspath(p) for p in parts]
    for p in parts:
        if not os.path.exists(p):
            raise SystemExit(f"no such part: {p}")
    heads = {_avcc(p) for p in parts}
    out = _out(out, "joined.mp4")

    work = tempfile.mkdtemp(prefix="slates-concat-")
    lst = os.path.join(work, "parts.txt")
    with open(lst, "w") as f:
        for p in parts:
            f.write("file '%s'\n" % p.replace("'", "'\\''"))
    copied = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                             "-c", "copy", "-movflags", "+faststart", out], capture_output=True, text=True)
    ok = copied.returncode == 0 and (not verify or _decodes(out))
    if ok:
        print(f"joined: {out} — stream copy, {len(parts)} parts, nothing re-encoded"
              + ("" if len(heads) == 1 else " (their headers differ, but the copy decodes clean)"))
    else:
        why = (copied.stderr.strip().splitlines() or ["the joined file would not decode"])[-1]
        print(f"  ! the parts do not copy together ({why})")
        print("  ! RE-ENCODING — the take is now second generation; make the slates with this file's VF to avoid it")
        ins = []
        for p in parts:
            ins += ["-i", p]
        graph = "".join(f"[{i}:v]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=1[v]"
        subprocess.run(["ffmpeg", "-v", "error", "-y"] + ins +
                       ["-filter_complex", graph, "-map", "[v]"] + X264 + [out], check=True)
        print(f"joined: {out} — re-encoded, {len(parts)} parts")
    p = probe(out)
    print(f"  {p.get('width')}x{p.get('height')} {p.get('codec_name')} {p.get('profile')} {p.get('pix_fmt')} "
          f"{p.get('r_frame_rate')} · {p.get('nb_frames')} frames · {float(p.get('duration', 0)):.2f}s")
    return out


def _decodes(path):
    """Decode every frame and report whether ffmpeg complained. A copy that muxes is not a copy that plays."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "null", "-"],
                       capture_output=True, text=True)
    return r.returncode == 0 and not r.stderr.strip()


def take_video(chapter, mode, take, out, lang="en", url=None, cover_s=3.5, open_s=3.5, close_s=4.0,
               end_s=6.0, work=None, over=False):
    """A take with everything the storyboard scripts around it: cover, opening card, take, closing card,
    and — when a form link is given — the end slate.

    `over` runs the cards over the take's own first and last frame instead of the flat ground."""
    mode = _mode(mode)
    work = work or os.path.join(os.path.dirname(os.path.abspath(out)), "slates")
    os.makedirs(work, exist_ok=True)
    j = lambda n: os.path.join(work, n)
    o_bg = c_bg = None
    if over:
        dur = float(probe(take).get("duration", 0))
        o_bg = frame(take, 0, j("first.png"))
        c_bg = frame(take, max(dur - 0.2, 0), j("last.png"))
    parts = [cover(chapter, mode, cover_s, out=j(f"cover-ch{chapter}-{mode}-{lang}.mp4"), lang=lang),
             open_card(chapter, mode, open_s, lang, out=j(f"open-ch{chapter}-{mode}-{lang}.mp4"), over=o_bg),
             take,
             close_card(chapter, mode, close_s, lang, out=j(f"close-ch{chapter}-{mode}-{lang}.mp4"), over=c_bg)]
    if url:
        parts.append(end_slate(url, end_s, out=j("end-slate.mp4")))
    return concat(parts, out)


# ----------------------------------------------------------------- cli

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, secs):
        p.add_argument("--seconds", type=float, default=secs)
        p.add_argument("--out", default=None, help=f"default: a file under {WORK}")

    c = sub.add_parser("cover", help="a chapter's cover")
    c.add_argument("chapter", type=int, choices=sorted(COVERS))
    c.add_argument("mode", choices=["hand", "agent"])
    common(c, 3.5)

    for name, secs in (("open", 3.5), ("close", 4.0)):
        k = sub.add_parser(name, help=f"a chapter's {name}ing card, worded by the storyboard")
        k.add_argument("chapter", type=int, choices=sorted(COVERS))
        k.add_argument("mode", choices=["hand", "agent"])
        k.add_argument("--lang", default="en", choices=["en", "it"])
        k.add_argument("--over", default=None, help="a still to run the card over, e.g. the take's first frame")
        common(k, secs)

    k = sub.add_parser("card", help="a card from text given here")
    k.add_argument("text")
    k.add_argument("--foot", default=None)
    k.add_argument("--over", default=None)
    common(k, 3.5)

    s = sub.add_parser("end-slate", help="the form's link and its QR")
    s.add_argument("url")
    s.add_argument("--title", default="Audience feedback")
    s.add_argument("--note", default=None)
    common(s, 6.0)

    j = sub.add_parser("concat", help="join mp4s, copying the streams")
    j.add_argument("parts", nargs="+")
    j.add_argument("--out", required=True)

    t = sub.add_parser("take", help="cover + opening card + take + closing card [+ end slate]")
    t.add_argument("chapter", type=int, choices=sorted(COVERS))
    t.add_argument("mode", choices=["hand", "agent"])
    t.add_argument("take")
    t.add_argument("--out", required=True)
    t.add_argument("--lang", default="en", choices=["en", "it"])
    t.add_argument("--url", default=None, help="the feedback form's public link; without it there is no end slate")
    t.add_argument("--over", action="store_true", help="run the cards over the take's first and last frame")

    a = ap.parse_args()
    if a.cmd == "cover":
        cover(a.chapter, a.mode, a.seconds, a.out, lang=getattr(a, "lang", "en"))
    elif a.cmd in ("open", "close"):
        (open_card if a.cmd == "open" else close_card)(a.chapter, a.mode, a.seconds, a.lang, a.out, a.over)
    elif a.cmd == "card":
        card(a.text, a.seconds, a.out, foot=a.foot, over=a.over)
    elif a.cmd == "end-slate":
        end_slate(a.url, a.seconds, a.title, a.note, a.out)
    elif a.cmd == "concat":
        concat(a.parts, a.out)
    elif a.cmd == "take":
        take_video(a.chapter, a.mode, a.take, a.out, a.lang, a.url, over=a.over)


if __name__ == "__main__":
    main()
