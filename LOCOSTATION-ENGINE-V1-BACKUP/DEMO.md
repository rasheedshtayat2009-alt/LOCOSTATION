# DEMO — reproducing the milestone-1 deliverables

Exact commands used to produce everything in `milestone1/`. All paths are relative to
`locostation-videos-system/`.

## 1. Assets

```bash
python3 -I demo/tools/prep.py        # crops the 8 LOC photos + passes through the patent drawing
python3 -I demo/tools/clipprep.py    # extracts 3 footage clips to 16:9 JPEG sequences
```

Sources are recorded in `demo/assets/raw/SOURCES.md`; the registered, QC-tagged set is
`demo/assets/manifest.json`.

## 2. Six style frames

`demo/film.json` holds six back-to-back 6–8s scenes, one per required family. Stills were rendered
at a settled moment inside each scene (late enough for titles/specs to finish animating in, timed to
when the footage shot actually shows its subject):

```bash
node demo/render/still.mjs demo 2.4  --out milestone1/frames --prefix 01_footage_     --size 1920x1080
node demo/render/still.mjs demo 10.0 --out milestone1/frames --prefix 02_photograph_  --size 1920x1080
node demo/render/still.mjs demo 17.5 --out milestone1/frames --prefix 03_locomotive_  --size 1920x1080
node demo/render/still.mjs demo 22.0 --out milestone1/frames --prefix 04_document_    --size 1920x1080
node demo/render/still.mjs demo 30.8 --out milestone1/frames --prefix 05_map_         --size 1920x1080
node demo/render/still.mjs demo 39.4 --out milestone1/frames --prefix 06_mechanism_   --size 1920x1080

python3 demo/render/sheet.py milestone1/contact_sheet.jpg --cols 3 --w 640 \
  milestone1/frames/01_footage_2.4.jpg milestone1/frames/02_photograph_10.0.jpg \
  milestone1/frames/03_locomotive_17.5.jpg milestone1/frames/04_document_22.0.jpg \
  milestone1/frames/05_map_30.8.jpg milestone1/frames/06_mechanism_39.4.jpg
```

Each frame was opened and inspected by hand before being accepted; three real defects were found and
fixed this way (not caught by any automated check): a corner caption rendered invisible by an
edge-fade meant for a different use (`core.js: placeCard`), a spec-row column spacing bug that let a
long value overlap the next column (`locomotive.js`), and a document plate sized so tall that its own
page covered the caption zone (`document.js`). All three are fixed in the current code, not papered
over in the output.

## 3. Silent demonstration (52s)

`demo/film.json` was then replaced with a nine-scene edit (the six-frame version above is not kept
live; its exact content is reproducible from this file plus the `t0/t1/p` values below, and the six
stills are preserved in `milestone1/frames/`):

1. `0–6s` footage — Harpers Ferry, WV, 1940 (steam, countryside, tunnel, bridge)
2. `6–11s` chapter — title card, dissolve in
3. `11–17s` footage — Santa Fe streamliner approach, 1940
4. `17–23s` photograph — Corwith Yard, Chicago, 1943
5. `23–29s` locomotive — Santa Fe "Super Chief," Albuquerque, 1943
6. `29–34s` footage — a grade crossing, 1940
7. `34–39s` document — U.S. Patent 355,770 (1887), dissolve in
8. `39–46s` map — the Santa Fe route, Chicago to Los Angeles, dissolve in
9. `46–52s` mechanism — steam vs. diesel-electric drive, dissolve in

```bash
node demo/render/video.mjs demo --fps 24 --out milestone1/demo.mp4 --size 1920x1080
ffmpeg -y -i milestone1/demo.mp4 -c:v libx264 -preset slow -crf 20 -pix_fmt yuv420p milestone1/demo_review.mp4
ffmpeg -y -ss 24.0 -i milestone1/demo.mp4 -frames:v 1 -update 1 milestone1/demo_poster.jpg
```

`demo.mp4` is the CRF 14 master (large, near-visually-lossless); `demo_review.mp4` is a CRF 20 copy
sized for easy review. The footage timing for scene 6 (the grade crossing) was corrected after the
first render: the raw clip's first ~4s is a different, unrelated close-up shot (a hand on a brake
valve) spliced ahead of the actual crossing action in the source compilation reel; the `a`/`b` trim
was moved past it.

Every scene was spot-checked by extracting frames across the full 52s at `ffmpeg -ss <t> ... -frames:v 1`
and viewing them, not just trusted from the edit list.
