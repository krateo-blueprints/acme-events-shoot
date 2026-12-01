# Published pages, kept locally

Every page published as an artifact during the Acme Events shoot, saved here as the HTML that was
published. An artifact lives under the account that published it, so if you sign in as a different
account the links stop resolving — these copies do not. Each one can be opened in a browser as it is,
and republished from any account, which creates a NEW artifact at a new URL.

## What is here

| File | Published as |
|---|---|
| `storyboard-en.html` | A Day at Acme Events |
| `storyboard-it.html` | Una giornata in Acme Events |
| `twelve-takes.html` | Twelve Takes (the production plan) |

**This is why the copies exist.** After the publishing account changed, the original URLs stopped
resolving — the new account's gallery did not list them — and the pages were republished from these files
under new URLs.

## The videos now ride along (2026-10-06)

Both storyboards embed the six finished takes, one `<video>` in the slot each take's cover card used to
hold. A chapter with no film still shows its cover, so the page never implies a take that does not exist.

    ../storyboard/build.py    -> FILMS + media()  -> <video src="video/<stem>-en.mp4">
    ../storyboard/build_it.py -> FILMS + media()  -> <video src="video/<stem>-it.mp4">

The mp4s are published as artifact files under `video/`. They are **not** in this directory — they live in
`../takes/<take>/`. To republish, stage a directory holding the page plus a `video/` folder and publish it
with `root` set to that directory; artifact sources must sit under the working directory or the session
scratchpad, and the shoot home is under neither.

**Publish in two goes per page.** Six takes come to ~63 MB and one publish accepts at most 64 MB, so the
page plus three videos went first and the other three followed. Files left out of a publish are kept, so
the second call does not drop the first three.

The Italian page also carries the native-Italian rewrite and the redrawn comic strips, and the six Italian
finals were re-slated on 2026-10-06 after that review changed eight opening/closing card lines — the videos
and the page say the same words again. Durations are unchanged to the frame.

## These are OUTPUT, not source

The two storyboards are **generated**. Editing the HTML here is thrown away by the next build. The
source is one directory up:

    ../storyboard/build.py        story_data.py  chapters12.py  decisions.py   -> storyboard.html
    ../storyboard/build_it.py     it_content.py                                -> storyboard-it.html

So: change the Python, run `python3 build.py && python3 build_it.py`, then copy the result here and
republish. `twelve-takes.html` is hand-written and this copy IS its source.

## Refreshing these copies

    cd <repo root>/storyboard
    python3 build.py && python3 build_it.py
    cp storyboard.html    ../artifacts/storyboard-en.html
    cp storyboard-it.html ../artifacts/storyboard-it.html

## Republishing

To the SAME artifact (keeps the URL, same account): publish the file with its URL above.
To a NEW artifact (any account): publish the file with no URL — you get a fresh link, and the old
one is untouched.

A republish is refused unless the live version has been read first, which is deliberate: it stops a
stale local copy overwriting an edit someone made in the page. Read the live one, merge, then publish.

## Note on the videos

The cut videos are **not** here — they live in `../takes/<take>/`. An artifact may hold files up to
15 MB each, so the finished mp4s (3 to 6 MB) can ride along with a storyboard when the videos are
embedded; until then they stay with their take, beside the `beats.json` and `cues.json` they were
cut and captioned from.
