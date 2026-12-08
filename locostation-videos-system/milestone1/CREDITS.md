# Source & licensing record — Milestone 1

Full detail (exact item URLs, in/out timestamps) is in `demo/assets/raw/SOURCES.md`. This is the
summary used for on-screen/credit purposes.

## Photographs

Jack Delano, Farm Security Administration / Office of War Information (FSA/OWI) Collection,
Library of Congress, Prints & Photographs Division. 1943, Santa Fe Railway and Chicago & North
Western. **Rights: "No known restrictions on publication"** (U.S. government work).

Used in the deliverables:
- `conductor_engineer_corwith_yard_1943` — loc.gov/item/2017878085
- `super_chief_albuquerque_1943` — loc.gov/item/2017878110

Downloaded but not used in a style frame or the demo (available for future production):
`ash_pit_roundhouse_chicago_1943`, `locomotive_shops_topeka_1943`,
`overhauled_engine_transfer_table_albuquerque_1943`, `santa_fe_curve_gleed_az_1943`,
`santa_fe_yards_argentine_kansas_1943`, `women_wipers_hclass_clinton_iowa_1943`.

Resolution note: ~1024px long edge is the largest size the public LOC API served for this
collection over HTTP within the time available; see `LIMITATIONS.md`.

## Footage

"The Passenger Train" (1940), Prelinger Archives, via archive.org, identifier `passenger_train`.
**Rights: explicit `licenseurl: creativecommons.org/licenses/publicdomain/`** (public domain).

Three clips cut from the single source file (`passenger_train.mp4`, 640×480 h.264 — the highest
resolution archive.org serves for this item; see `LIMITATIONS.md`):

- `streamliner_approach_1940` — source 76s–106s — diesel streamliner approaching, cab profile
- `level_crossing_1940` — source 271s–293s — streamliner at a rural grade crossing
- `steam_countryside_harpers_ferry_1940` — source 365s–404s — steam locomotive through a cutting,
  tunnels, and the lettered Harpers Ferry bridge portal

No audio was kept or used (the demo is silent, per the brief).

## Engineering drawing

W. J. Lewis, **"Locomotive Valve-Gear,"** U.S. Patent 355,770, patented January 11, 1887.
Source: Google Patents / USPTO (patents.google.com/patent/US355770A/en). **Rights: public domain**
(expired 19th-century U.S. patent).

## Geographic data

U.S. Census Bureau cartographic boundary file (state boundaries), via a public GeoJSON mirror
(`PublicaMundi/MappingAPI` on GitHub). **Rights: U.S. government work, public domain.**

## Fonts

Barlow Condensed, Inter, IBM Plex Mono — all via Google Fonts, **SIL Open Font License 1.1**.
License text bundled alongside each family in `demo/fonts/`.

## Not used — flagged, not downloaded

Three archive.org items in the `prelingerhomemovies` collection (a "Grand Trunk Fan Trip, 1960"
color railfan reel and two further home-movie reels, one explicitly a color steam passenger train)
were found and looked promising, but that collection carries no collection-level or item-level
`licenseurl`/`rights` field verifiable the way `passenger_train`'s is. They were left out rather than
guessed at.
