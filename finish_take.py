#!/usr/bin/env python3
"""Finish one take: cut it, time its captions through the cut, burn them once per language, size the result.

    python3 finish_take.py takes/ch1-a --name ch1-a-seg1 [--open 6.4] [--keep 0:93,279:293] [--force]

writes, into the take directory:

    <name>.mp4      the cut, clean          — rec_common.to_mp4 (H.264, yuv420p, crf 20, +faststart)
    cues.json       each caption's seconds IN THE CUT — rec_common.write_cues, through rec_common.at_mp4
    <name>-en.mp4   cues.json burned in     — burn_captions (Chromium-rendered bars, ffmpeg overlay)
    <name>-it.mp4   cues-it.json burned in, when the take directory has one (any cues-<lang>.json)

and FAILS, non-zero, if any output is over 15 MB — the per-file limit for publishing into an artifact. A
take that breaches it is re-encoded at a higher crf, not quietly shipped.


HOW THE TRIM IS RECOVERED, AND WHY THIS WAY
-------------------------------------------
rec_common.run() cuts a take from Take.marks — open, end, waits, hub_waits — and marks are NEVER written to
disk. Worse, run() only cuts `if path and ok`: a take that fails a gate late (ch1-a failed the Marketplace
gate at 701 s) keeps its webm and its beats.json and gets no mp4 at all. So for exactly the takes that need
finishing by hand, the marks are gone. Two things survive: beats.json (caption text + seconds FROM THE OPEN
MARK, Take.write_beats) and the tee'd run.log.

This script uses BOTH — the log as the derivation, the arguments as the override — and prints what it
derived either way, because the two halves of the trim are not equally recoverable:

  --open  IS recoverable, tightly. Take.caption() stamps its beat and then the recorder's very next
          Take.beat() prints an absolute `[ N s]` line, so for every caption
          `time_of_the_next_beat_line - its_beats.json_offset` over-estimates the open mark by exactly the
          work between the two — one page evaluate at best, a glide and a click at worst. The MINIMUM over
          all captions is therefore the estimate, and the spread is the evidence: on ch1-a, 21 captions give
          6.4 … 8.3 s with four sitting on 6.4, and 6.4 is the answer. One caption is enough to get a
          number; the spread is what says whether to trust it. --open overrides, and a disagreement of more
          than 0.5 s is reported rather than swallowed.

  --keep  IS NOT recoverable — not the part that matters. The log does say where the agent waits were (the
          "waiting … reload" / "reloaded" runs), and a Take.waited() caption states its own turn length, so
          a default falls out: one span from the open to just past the last beat, with those waits shortened
          by rec_common.cut_waits on run()'s own numbers. What no log can say is where a SEGMENT ends.
          Chapter 1 ships in two segments because the merge and the release it queues are a ten-minute gap
          nobody films; the hand-cut of ch1-a chose 0:93,279:293 — stop on the hub, resume on the opened
          change request, end on "Merged after review" — and nothing in run.log implies those boundaries.
          The derived default for ch1-a is 0:98.3,278.8:297.5,496.7:511.1: the right shape, three spans
          instead of two, 131.4 s instead of 107.0. A good starting point, a wrong shipped cut. So --keep is
          printed as a derived SUGGESTION, loudly flagged when it is the one being used, and passing it is
          how a take is finished for real.

Both options are in BEATS.JSON SECONDS — seconds from the open mark — because that is the one clock that
survives on disk, and the reason --keep reads 0:93 rather than 6.4:99.4. to_mp4 wants webm seconds, so every
span is shifted by --open on the way in. rec_common.run() treats the webm's t=0 as Take.marks["start"]; the
recording in fact starts a moment earlier, inside launch(), and that offset is measurable from nothing on
disk. This script inherits the same assumption deliberately — it is the assumption ch1-a was cut under, and
inheriting it is why ch1-a reproduces frame-for-frame instead of a few frames out.


WHAT IS STILL NOT ON DISK
-------------------------
Caption GEOMETRY. write_cues takes a `geom` list — where the bar's centre sat and how wide it could be,
measured per caption by CAPTION_GEOM_JS when CAPTIONS=off. write_beats drops it, so it cannot be recovered
either. This script passes geom=[] and lets write_cues fall back to its own documented rail-shut default
rather than hardcoding those numbers a second time here. That is exactly what takes/ch1-a/cues.json holds,
so for a rail-shut take nothing is lost — but a take shot with the rail OPEN needs its geometry re-measured,
and this script cannot do it.


WHY CHROMIUM RENDERS THE TEXT
-----------------------------
Not a choice. The ffmpeg on this machine (Homebrew 8.1.1) is built without libass and without libfreetype:
`ffmpeg -filters` lists no drawtext, no subtitles, no ass — overlay only. burn_captions.py renders each bar
in Chromium from the live bar's own CSS and overlays the PNG, and this script calls into it rather than
re-deriving any of that.
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import burn_captions as bc  # noqa: E402  — the caption bars and the overlay, unchanged
import rec_common as rc     # noqa: E402  — the encode, at_mp4, write_cues, cut_waits

MAX_MB = 15.0            # what one file in an artifact may hold
TAIL = 3.5               # run()'s own tail past the last beat
HUB_HEAD, HUB_TAIL = 6.0, 3.0   # run()'s numbers for a hub reload loop (marks["hub_waits"])

# `  [  52.0s] · the armed chip` — Take.beat. The V2 rail watchers print `+ 21s …` in the same slot.
BEAT_RE = re.compile(r"^\s*\[\s*([\d.]+)\s*s\]\s*[·+]?\s*(.*?)\s*$")
CAP_RE = re.compile(r"^\s*▶\s*(.*?)\s*$")                       # Take.caption, no timestamp of its own
RELOAD_RE = re.compile(r"waiting\b.*\breload|^reloaded\b", re.I)  # a hub/run poll loop
TURN_RE = re.compile(r"turn took (\d+) min (\d+) s")              # Take.waited's own caption


# -- the log ---------------------------------------------------------------------------------------
def parse_log(path):
    """The log as events: ("beat", seconds, message) and ("caption", None, text), in order."""
    events = []
    with open(path, errors="replace") as f:
        for line in f:
            m = CAP_RE.match(line)
            if m:
                events.append(("caption", None, m.group(1)))
                continue
            m = BEAT_RE.match(line)
            if m:
                events.append(("beat", float(m.group(1)), m.group(2)))
    return events


def read_log(take_dir):
    """The take's tee'd log. Both conventions are on disk: <take_dir>/run.log and <take_dir>.log."""
    for p in (os.path.join(take_dir, "run.log"), take_dir + ".log"):
        if os.path.exists(p):
            return p, parse_log(p)
    return None, []


def recover_open(beats, events):
    """Where the open mark sits in the webm, from the log. Returns (estimate, sorted estimates).

    See the module docstring: the minimum over all captions is the estimate, the spread is the evidence."""
    ests, pending, seen = [], None, 0
    for kind, t, text in events:
        if kind == "caption":
            pending = seen if seen < len(beats) else None
            if pending is not None and text != beats[pending][0]:
                print(f"  ! log caption {seen} reads {text[:48]!r}, beats.json has {beats[pending][0][:48]!r}")
            seen += 1
        elif pending is not None:
            ests.append(round(t - beats[pending][1], 2))
            pending = None
    if seen != len(beats):
        print(f"  ! the log has {seen} captions, beats.json has {len(beats)} — not the same take?")
    return (min(ests) if ests else None), sorted(ests)


# -- the kept spans -------------------------------------------------------------------------------
def reload_spans(events, open_s):
    """The hub/run poll loops, in beats.json seconds: runs of consecutive "waiting … reload"/"reloaded"
    beats. These are marks["hub_waits"], which run() always shortens, 6 s in and 3 s out."""
    spans, run = [], []
    for kind, t, text in events:
        if kind == "beat" and RELOAD_RE.search(text):
            run.append(t)
            continue
        if len(run) > 1 and run[-1] - run[0] >= 20:       # wait_until_merged's own floor
            spans.append((run[0] - open_s, run[-1] - open_s))
        run = []
    if len(run) > 1 and run[-1] - run[0] >= 20:
        spans.append((run[0] - open_s, run[-1] - open_s))
    return spans


def turn_spans(beats):
    """An agent turn Take.waited() captioned: it prints no beats, but the caption states the real length, so
    the span ends at the caption and starts that much earlier. beats.json carries both, in its own clock."""
    out = []
    for text, v in beats:
        m = TURN_RE.search(text)
        if m:
            out.append((round(v - (int(m.group(1)) * 60 + int(m.group(2))), 2), v))
    return out


def recover_keep(beats, events, open_s):
    """A SUGGESTION, never a decision — see the module docstring.

    One span from the open to just past the last beat, with every wait the log and beats.json name
    shortened by rec_common.cut_waits, in run()'s own order and on run()'s own numbers."""
    last = max([t - open_s for kind, t, _ in events if kind == "beat"] + [v for _, v in beats])
    segs = [(0.0, round(last + TAIL, 2))]
    segs = rc.cut_waits(segs, turn_spans(beats))          # marks["waits"]: cut_waits' own 8 s / 4 s
    return rc.cut_waits(segs, reload_spans(events, open_s), keep_head=HUB_HEAD, keep_tail=HUB_TAIL)


def parse_keep(text):
    segs = []
    for part in text.split(","):
        a, sep, b = part.partition(":")
        if not sep:
            sys.exit(f"--keep {text!r}: each span is A:B in beats.json seconds, e.g. 0:93,279:293")
        segs.append((float(a), float(b)))
    for i, (a, b) in enumerate(segs):
        if b <= a:
            sys.exit(f"--keep: the span {a:g}:{b:g} does not move forward")
        if i and a < segs[i - 1][1]:
            sys.exit(f"--keep: the span {a:g}:{b:g} starts before {segs[i - 1][0]:g}:{segs[i - 1][1]:g} ends")
    return segs


def fmt(segs):
    return ",".join(f"{a:g}:{b:g}" for a, b in segs)


def probe(path):
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    return float(dur), os.path.getsize(path) / 1e6


# -- the run --------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Cut, caption and size one take — see the module docstring.")
    ap.add_argument("take_dir")
    ap.add_argument("--name", required=True, help="the finished video's stem, e.g. ch1-a-seg1")
    ap.add_argument("--open", dest="open_s", type=float, default=None,
                    help="seconds into the webm where the open mark sits (default: derived from the log)")
    ap.add_argument("--keep", default=None,
                    help="spans to keep, in beats.json seconds: 0:93,279:293 (default: the log's suggestion)")
    ap.add_argument("--force", action="store_true", help="overwrite outputs that are already there")
    a = ap.parse_args()

    d = a.take_dir.rstrip("/")
    if not os.path.isdir(d):
        sys.exit(f"{d} is not a directory")
    webms = sorted(glob.glob(os.path.join(d, "*.webm")))
    if len(webms) != 1:
        sys.exit(f"{d} holds {len(webms)} .webm files — exactly one raw take is expected")
    webm = webms[0]
    beats_path = os.path.join(d, "beats.json")
    if not os.path.exists(beats_path):
        sys.exit(f"no beats.json in {d} — Take.write_beats writes one for every take, failed or not")
    with open(beats_path) as f:
        beats = [(text, float(v)) for text, v in json.load(f)]
    if not beats:
        sys.exit(f"{beats_path} holds no captions")

    log_path, events = read_log(d)
    print(f"take:  {d}")
    print(f"webm:  {os.path.basename(webm)} ({probe(webm)[0]:.1f}s)")
    print(f"beats: {len(beats)} captions, {beats[0][1]:.1f}…{beats[-1][1]:.1f}s from the open mark")
    print(f"log:   {log_path or '(none)'}")

    # 1. The open mark.
    derived_open, ests = recover_open(beats, events)
    if ests:
        print(f"open:  the log derives {derived_open:.2f}s from {len(ests)} captions "
              f"(spread {ests[0]:.2f}…{ests[-1]:.2f}s; the minimum is the estimate)")
    open_s = a.open_s if a.open_s is not None else derived_open
    if open_s is None:
        sys.exit(f"nothing to derive the open mark from ({log_path or 'no log'}) — pass --open")
    if a.open_s is not None and derived_open is not None and abs(a.open_s - derived_open) > 0.5:
        print(f"  ! --open {a.open_s:g} disagrees with the log's {derived_open:.2f}s by "
              f"{abs(a.open_s - derived_open):.2f}s — using --open")
    print(f"open:  using {open_s:.2f}s")

    # 2. The kept spans. Derived is a suggestion; only --keep is a decision.
    derived_keep = recover_keep(beats, events, open_s) if events else None
    if derived_keep:
        print(f"keep:  the log suggests {fmt(derived_keep)} "
              f"({sum(y - x for x, y in derived_keep):.1f}s) — a suggestion, not a segment boundary")
    segs = parse_keep(a.keep) if a.keep else derived_keep
    if not segs:
        sys.exit(f"nothing to derive the kept spans from ({log_path or 'no log'}) — pass --keep")
    if not a.keep:
        print("  ! no --keep given: shipping the log's suggestion. Where a SEGMENT ends is a human decision —"
              "\n    read the suggestion, then pass the spans you mean.")
    print(f"keep:  using {fmt(segs)} ({sum(y - x for x, y in segs):.1f}s over {len(segs)} span(s))")

    # 3. What the cut does to the captions, said out loud before anything is encoded.
    for text, v in beats:
        at = rc.at_mp4(v, segs)
        if at is None:
            print(f"  ! the caption at {v:.1f}s falls past the last kept span and is DROPPED: {text[:64]!r}")
        elif not any(x <= v <= y for x, y in segs):
            print(f"  · the caption at {v:.1f}s sat inside a dropped span — held to the splice at "
                  f"{at:.1f}s: {text[:56]!r}")

    # 4. Refuse to tread on a finished take.
    trans = sorted(glob.glob(os.path.join(d, "cues-*.json")))
    langs = ["en"] + [os.path.basename(p)[len("cues-"):-len(".json")] for p in trans]
    mp4 = os.path.join(d, f"{a.name}.mp4")
    outs = [mp4, os.path.join(d, "cues.json")] + [os.path.join(d, f"{a.name}-{g}.mp4") for g in langs]
    held = [p for p in outs if os.path.exists(p)]
    if held and not a.force:
        sys.exit("refusing to overwrite:\n  " + "\n  ".join(held) +
                 "\npass --force, or copy the inputs into a fresh directory and cut there")

    # 5. The cut, on rec_common's own encode.
    segs_webm = [(round(open_s + x, 2), round(open_s + y, 2)) for x, y in segs]
    print(f"cut:   webm {fmt(segs_webm)}")
    rc.to_mp4(webm, mp4, segs_webm[0][0], segs_webm[-1][1], segs_webm)

    # 6. The captions, timed through that same cut. beats.json is already in open-mark seconds, so the
    # start write_cues subtracts is 0; geom is empty so write_cues applies its own rail-shut default.
    cues = rc.write_cues(d, beats, [], 0.0, segs)
    burns = [("en", cues)]

    # 7. A translation is the same file with `text` rewritten and every number left alone — so a re-cut
    # retimes it in place, texts untouched, and refuses when it no longer lines up with the cut.
    for lang, path in zip(langs[1:], trans):
        with open(path) as f:
            was = json.load(f)
        rows = was["cues"]
        if len(rows) != len(cues):
            sys.exit(f"{os.path.basename(path)} holds {len(rows)} captions, this cut has {len(cues)} — the "
                     f"translation was made for a different cut.\nRe-translate from the new cues.json, or "
                     f"pass the --keep it was written for.")
        retimed = [dict(c, text=t["text"]) for c, t in zip(cues, rows)]
        with open(path, "w") as f:
            json.dump({"duration": round(sum(y - x for x, y in segs), 2), "cues": retimed}, f,
                      indent=1, ensure_ascii=False)
        print(f"cues: {path} retimed to this cut ({len(retimed)} captions, "
              f"{was.get('duration')}s → {sum(y - x for x, y in segs):.1f}s) — texts untouched")
        burns.append((lang, retimed))

    # 8. One Chromium render and one overlay pass per language.
    for lang, rows in burns:
        work = os.path.join(d, f"caption-pngs-{lang}")
        os.makedirs(work, exist_ok=True)
        print(f"rendering {len(rows)} caption bars ({lang})…")
        bc.burn(mp4, rows, bc.render_bars(rows, work), os.path.join(d, f"{a.name}-{lang}.mp4"))

    # 9. What came out, and the one limit that is not negotiable.
    print("\noutputs")
    over = []
    for p in [mp4] + [os.path.join(d, f"{a.name}-{g}.mp4") for g, _ in burns]:
        dur, mb = probe(p)
        print(f"  {os.path.basename(p):<26} {dur:8.2f}s {mb:7.2f} MB"
              f"{'   OVER THE LIMIT' if mb > MAX_MB else ''}")
        if mb > MAX_MB:
            over.append((p, mb))
    if over:
        sys.exit(f"\nFAILED: " + ", ".join(f"{os.path.basename(p)} is {mb:.1f} MB" for p, mb in over) +
                 f" — over the {MAX_MB:.0f} MB one file in an artifact may hold.\nRe-encode at a higher crf. "
                 f"Do not publish this take.")
    print(f"\nok — {len(burns) + 1} files, every one under {MAX_MB:.0f} MB")


if __name__ == "__main__":
    main()
