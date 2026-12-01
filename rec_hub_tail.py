"""A hub-only tail for a take that is already published: the hub's change-request row, captioned, as its own mp4.

For a take whose own ending filmed the wrong row (cb-v1-20261002-1: the Your drafts entry, 27 s after the confirm,
before the change request had opened). It writes nothing — it opens the hub and points at the row. Splice it in
place of the take's hub section (from its "Back on the … hub" caption).

Usage: python3 rec_hub_tail.py OUT_DIR --name <published name> --hub /controller-builder --noun "Controller Builder"
"""
import argparse
import os
import time

import rec_common as rc

p = argparse.ArgumentParser()
p.add_argument("out")
p.add_argument("--name", required=True)
p.add_argument("--hub", required=True)
p.add_argument("--noun", required=True)
A = p.parse_args()
os.makedirs(A.out, exist_ok=True)


def take(t):
    t.mark("confirmed")   # unknown here: the row says how long ago it was published
    t.marks["open"] = time.time() + 1.9   # skip the about:blank and the hub's first black frames
    t.hub_row(A.hub, A.name, A.noun, max_s=60)
    t.mark("end")


rc.run(A.out, take, f"hub-tail-{A.name}.mp4")
