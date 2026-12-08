# LOCOSTATION — operating this project

A Canvas2D documentary-rendering engine, directed scene-by-scene by hand (see the brief's core rule:
the director is a person understanding the script and footage, not a keyword-driven scene-selector).
This file is the mechanical how-to; `STYLE.md` is the visual identity; `CHANGES.md` is the reuse record.

## Layout

```
demo/
  index.html              boots the engine, @font-face declarations
  film.json               the current edit: {fps, dur, scenes:[{id,type,t0,t1,cam?,trans?,p}]}
  engine/
    tokens.json           design tokens (palette, grade, type, motion, QC budgets)
    core.js                maths, QC registry, text/shape/image helpers, materials, asset loader
    camera.js              keyframed camera (push/pull/pan/track/hold)
    transitions.js         cut/flash/mask/iris/focus/dip/dissolve/match
    film.js                scene runner: window.render(t), window.DUR, window.READY, etc.
    scenes/
      common.js            shared scene parts (namePlate, specRow, statement, titleBlock)
      chapter.js            family 9: title/chapter card
      footage.js            families 1 & 4: full-screen footage / archival "gate" presentation
      photograph.js          families 3 & 5: historical photograph / photographic parallax
      locomotive.js          family 6: locomotive introduction + specs + wheel diagram
      document.js            family 7: document / engineering drawing presentation
      map.js                 family 8: geographic railway map
      mechanism.js            family 10: concept-specific engineering explanation
      index.js               scene type registry
  tools/
    prep.py                crops the LOC slide-mount border off a raw scan -> assets/prepared/
    clipprep.py             crops archival footage to 16:9, extracts a JPEG frame sequence -> assets/clips/
  render/
    serve.mjs               minimal static server (ES modules need http, not file://)
    page.mjs                Playwright page bootstrap (openDemo/requireDemo/takeSize/closeServer)
    still.mjs               node render/still.mjs <dir> <t> [<t>...] [--out dir] [--size WxH] [--prefix p]
    video.mjs                node render/video.mjs <dir> --fps 24 --out <file> [--size WxH]
    sheet.py                 python render/sheet.py <out.jpg> <img>... [--cols N] [--w px]
  assets/
    manifest.json            {id: {file, kind, max_scale, credit, rights}}  — every still image
    geo/us-states.json        US Census Bureau state boundaries (public domain)
    raw/{photos,footage,drawings}/   untouched downloads + SOURCES.md
    prepared/{photos,drawings}/      cropped/passthrough, ready to register in manifest.json
    clips/<id>/<shot>/f0001.jpg...    extracted frame sequences + clip.json
```

## The page contract

`demo/index.html` loads `engine/film.js`, which exposes on `window`:
`render(t)`, `READY`, `DUR`, `EV` (event list for narration sync), `TEXTS(t)`, `QC(t)`.
`still.mjs`/`video.mjs` drive this headlessly through Playwright.

## Rendering

```bash
# one or more stills, at exact seconds into the current film.json
node demo/render/still.mjs demo 4.5 10.0 --out out_dir --prefix sf_ --size 1920x1080

# the whole film as an MP4 (silent — no audio pipeline is wired up yet)
node demo/render/video.mjs demo --fps 24 --out out.mp4 --size 1920x1080

# a contact sheet from a set of stills
python3 render/sheet.py contact_sheet.jpg img1.jpg img2.jpg ... --cols 3 --w 640
```

`film.json` is read once, at page load, from the server root (`demo/`) — editing it requires
re-running `still.mjs`/`video.mjs` (each run boots a fresh headless page).

**JSON note**: `film.json` must be strict JSON — no bare leading-dot numbers (`.5` must be `0.5`).

## Preparing new assets

1. Download only real, licensed, properly sourced material; record it in
   `assets/raw/SOURCES.md` (item id, holder, date, rights statement, URL).
2. `python3 tools/prep.py` — crops LOC-style slide-mount borders off every file in
   `assets/raw/photos/` and `assets/raw/drawings/`, writes `assets/prepared/...` and a
   `prep_report.json`.
3. `python3 tools/clipprep.py` — crops each configured footage clip to 16:9 and extracts a JPEG
   sequence under `assets/clips/<id>/a/f####.jpg` plus a `clip.json`. Edit the `CLIPS` dict at the
   top of the script to add a new clip.
4. Register every prepared asset in `assets/manifest.json` with `kind`, `max_scale` (the QC upscale
   budget from `tokens.json: qc.max_upscale`), and provenance (`credit`, `rights`).
5. Personally inspect every candidate (open it with an image tool) before writing it into a scene —
   never trust a filename or a search result.

## Writing a scene (directing, not generating)

A scene in `film.json` is `{id, type, t0, t1, cam?, trans?, p}`. `type` selects a module from
`scenes/index.js`; `p` is that module's own documented prop shape (see the header comment of each
`scenes/*.js` file). There is no keyword-to-scene-type inference anywhere in this engine — every
scene's type and content is a choice made by whoever writes `film.json`, informed by having actually
looked at the footage and read the script. Keep that: do not add an automatic scene-selector.
