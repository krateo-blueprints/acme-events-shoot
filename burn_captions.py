"""Burn a take's captions into its mp4, from cues.json — one capture, one render per language.

WHY NOT SUBTITLES. The ffmpeg on this machine (Homebrew 8.1.1) is built without libass and without
libfreetype: no `subtitles`, no `ass`, no `drawtext` filter. It does have `overlay`. So each caption is
rendered once in Chromium from the SAME CSS the live bar uses (rec_common.CAPTION_JS), screenshotted with a
transparent background, and overlaid for its span. That is closer to the live bar than a subtitle renderer
would get: same font stack, same padding, same radius, same blue border.

WHAT IT READS. cues.json, written by rec_common.write_cues at the end of every take:
    {"duration": 142.3, "cues": [{"text": …, "start": 4.6, "end": 12.2, "cx": 1187, "max": 1434}, …]}
`start` and `end` are seconds in the CUT mp4, so an agent wait that was shortened is already accounted for.
`cx` is where the bar's centre sat at that moment (the rail moves it), `max` the width it had to fit in.

A TRANSLATION is the same file with `text` rewritten and every number left alone:
    python3 burn_captions.py TAKE_DIR --cues cues-it.json --out ch1-a-it.mp4

Usage:
    python3 burn_captions.py TAKE_DIR [--in take.mp4] [--cues cues.json] [--out take-captioned.mp4]
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# The live bar's own styles, lifted from rec_common.CAPTION_JS. Kept here as one string so a change to the
# bar is made in two places on purpose, rather than drifting silently in one.
BAR_CSS = (
    "display:inline-block;padding:4px 14px;border-radius:8px;background:rgba(17,178,226,.18);"
    "border:1px solid rgba(17,178,226,.6);color:#fff;"
    'font:600 17px/1.3 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;text-align:center;'
    "box-shadow:0 4px 16px rgba(0,0,0,.35);"
)
TOP = 68  # the bar's y in the page, from CAPTION_JS


def render_bars(cues, out_dir):
    """One transparent PNG per caption, rendered in Chromium at the width the live bar would have had."""
    from playwright.sync_api import sync_playwright
    paths = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1920, "height": 300})
        for i, c in enumerate(cues):
            page.set_content(
                "<body style='margin:0;background:transparent'>"
                f"<div id='bar' style='{BAR_CSS}max-width:{c['max']}px;"
                f"white-space:{'nowrap' if len(c['text']) < 70 else 'normal'}'></div></body>")
            page.locator("#bar").evaluate("(el, t) => { el.textContent = t }", c["text"])
            png = os.path.join(out_dir, f"cap-{i:02d}.png")
            page.locator("#bar").screenshot(path=png, omit_background=True)
            paths.append(png)
        browser.close()
    return paths


def burn(src, cues, pngs, dst):
    """Overlay each caption for its span. x is the bar's measured centre minus half its rendered width."""
    inputs = []
    for png in pngs:
        inputs += ["-i", png]
    chain, last = [], "[0:v]"
    for i, c in enumerate(cues):
        nxt = f"[v{i}]" if i < len(cues) - 1 else "[v]"
        # overlay_w is the PNG's own width, so the bar is centred on cx whatever the text came out at.
        chain.append(f"{last}[{i + 1}:v]overlay=x='{c['cx']}-overlay_w/2':y={TOP}:"
                     f"enable='between(t,{c['start']},{c['end']})'{nxt}")
        last = nxt
    cmd = (["ffmpeg", "-v", "error", "-y", "-i", src] + inputs +
           ["-filter_complex", ";".join(chain), "-map", "[v]",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", dst])
    subprocess.run(cmd, check=True)
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", dst],
                         capture_output=True, text=True).stdout.strip()
    size = os.path.getsize(dst) / 1e6
    print(f"burned: {dst} ({float(dur):.1f}s, {size:.1f} MB)")
    if size > 15:
        print(f"  ! {size:.1f} MB is over the 15 MB an artifact file may hold — re-encode at a higher crf")
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("take_dir")
    ap.add_argument("--cues", default="cues.json", help="relative to TAKE_DIR; a translation is its own file")
    ap.add_argument("--in", dest="src", default=None, help="the clean mp4 (default: the only mp4 in TAKE_DIR)")
    ap.add_argument("--out", default=None, help="default: <in stem>-<cues stem suffix or 'captioned'>.mp4")
    a = ap.parse_args()

    d = a.take_dir
    with open(os.path.join(d, a.cues)) as f:
        cues = json.load(f)["cues"]
    if not cues:
        sys.exit(f"{a.cues} holds no captions")

    # NEVER pick an already-captioned file as the source. The old guard excluded the -it output but not
    # the -en one, which sorts FIRST in these directories (ch2-a-new-en.mp4 < ch2-by-hand-event-site.mp4),
    # so burning Italian re-used the English-captioned cut and produced two stacked bars for the whole
    # running time — shipped on chapters 2 and 3 Italian, 2026-10-06, measured at composite alpha 0.33
    # against 0.18 for a single burn. Exclude every known output shape, not one of them.
    def _is_output(f):
        stem = f[:-4]
        return ("-captioned" in f or stem.endswith("-it") or stem.endswith("-en")
                or stem.endswith("-full") or stem.endswith("-slated"))
    cands = [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith(".mp4") and not _is_output(f)]
    if not a.src and len(cands) > 1:
        sys.exit(f"{d} holds {len(cands)} candidate sources {cands} — pass --in to say which is the clean cut")
    src = a.src or (cands[0] if cands else None)
    if not src or not os.path.exists(src):
        sys.exit(f"no source mp4 in {d} — pass --in")
    stem = os.path.splitext(os.path.basename(src))[0]
    # cues.json -> "captioned"; cues-it.json -> "it", so a translation names itself.
    tag = os.path.splitext(a.cues)[0].replace("cues", "").strip("-") or "captioned"
    dst = a.out or os.path.join(d, f"{stem}-{tag}.mp4")

    work = os.path.join(d, "caption-pngs")
    os.makedirs(work, exist_ok=True)
    print(f"rendering {len(cues)} caption bars…")
    pngs = render_bars(cues, work)
    burn(src, cues, pngs, dst)


if __name__ == "__main__":
    main()
