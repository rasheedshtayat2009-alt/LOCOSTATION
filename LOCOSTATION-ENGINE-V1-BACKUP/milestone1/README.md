# LOCOSTATION — Milestone 1 deliverables

> **STOP after this milestone.** Per the brief: do not proceed to full documentary production or
> permanent style registration until this visual result has been reviewed.

This is the first milestone only: establishing visual quality with real, licensed assets. It is not a
test of the full production workflow, and no 20–30 minute film or permanent style was built.

## Contents

| File | What |
|---|---|
| `frames/01_footage_2.4.jpg` | Full-screen cinematic railway footage — Harpers Ferry, WV, 1940 |
| `frames/02_photograph_10.0.jpg` | Authentic historical railway photography — Corwith Yard, Chicago, 1943 |
| `frames/03_locomotive_17.5.jpg` | Locomotive introduction — Santa Fe "Super Chief," 1943 |
| `frames/04_document_22.0.jpg` | Authentic engineering drawing presentation — U.S. Patent 355,770 (1887) |
| `frames/05_map_30.8.jpg` | A meaningful railway map — the Santa Fe route, Chicago–Los Angeles |
| `frames/06_mechanism_39.4.jpg` | Concept-specific engineering explanation — steam vs. diesel-electric drive |
| `contact_sheet.jpg` | All six frames together |
| `demo.mp4` | The 52-second silent cinematic demonstration (CRF 14 master, ~150MB) |
| `demo_review.mp4` | The same demonstration, re-encoded smaller for easy review (~33MB) |
| `demo_poster.jpg` | A poster frame from the demonstration |
| `CREDITS.md` | Full source/licensing record for every asset used |
| `LIMITATIONS.md` | Honest account of resolution limits, scope cuts, and what wasn't attempted |
| `../CHANGES.md` | What was reused/adapted/dropped from the Rasheed History engine and Lemo-Opuscar |
| `../STYLE.md` | The visual identity itself (palette, type, shot grammar) |
| `../SKILL.md` | How to operate this project (rendering, asset prep, writing a scene) |
| `../DEMO.md` | Exact commands used to produce everything here |
| `../style.json` | Machine-readable style descriptor (marked provisional) |

## What to look at first

`contact_sheet.jpg` for the six still frames at a glance, then `demo_review.mp4` for the moving
picture. Every frame and every scene in the video was personally inspected before being accepted —
three real defects were found this way (a corner caption an edge-fade made invisible, a spec-row
column overlap, a document plate sized so tall it covered its own caption) and fixed in the engine
code, not patched around in the output. One footage-timing error (an unrelated close-up spliced
before the actual grade-crossing shot in the source clip) was also found and corrected.

## What this milestone used, in one line

Eight Jack Delano FSA/OWI photographs (1943, Library of Congress, public domain), three clips cut
from a public-domain 1940 Prelinger Archives reel, one 1887 U.S. patent drawing (public domain), and
real U.S. Census Bureau state boundary data — no AI-generated imagery anywhere.
