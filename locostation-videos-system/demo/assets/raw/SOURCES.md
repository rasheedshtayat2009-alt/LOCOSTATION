# Milestone 1 asset sources

## Photos — Jack Delano, FSA/OWI color collection, Library of Congress (public domain, "no known restrictions on publication")
All from the Santa Fe Railway / Chicago & North Western 1943 Kodachrome series. Prefix fsac = FSA/OWI color.

| File | LOC item | Title | Date |
|---|---|---|---|
| santa_fe_curve_gleed_az_1943.jpg | loc.gov/item/2017878135 | West-bound passenger train going around a curve on the ATSF between Winslow and Seligman, AZ, near Gleed | 1943 (cataloged 1939) |
| super_chief_albuquerque_1943.jpg | loc.gov/item/2017878110 | Santa Fe "Super Chief" streamliner being serviced, Albuquerque, NM | 1943 |
| overhauled_engine_transfer_table_albuquerque_1943.jpg | loc.gov/item/2017878119 | Overhauled engine on the transfer table, ATSF locomotive shops, Albuquerque, NM | 1943 |
| women_wipers_hclass_clinton_iowa_1943.jpg | loc.gov/item/2017878362 | Women wipers cleaning a C&NW "H class" locomotive, roundhouse, Clinton, Iowa | 1943 |
| locomotive_shops_topeka_1943.jpg | loc.gov/item/2017878094 | Santa Fe locomotive shops, Topeka, Kansas | 1943 |
| ash_pit_roundhouse_chicago_1943.jpg | loc.gov/item/2017878030 | Locomotives over the ash pit, C&NW roundhouse, Chicago | 1943 |
| conductor_engineer_corwith_yard_1943.jpg | loc.gov/item/2017878085 | Conductor and engineer comparing time before departure, Corwith yard, Chicago | 1943 |
| santa_fe_yards_argentine_kansas_1943.jpg | loc.gov/item/2017878097 | Santa Fe yards, Argentine, Kansas City, KS | 1943 |

Photographer: Jack Delano. Rights: "No known restrictions on publication" (U.S. government work, FSA/OWI). Resolution: ~1024px long edge (tile.loc.gov `v.jpg` derivative — the largest size this collection serves over HTTP; no higher-res master found via the API used). Credit line: Library of Congress, Prints & Photographs Division, FSA/OWI Collection.

## Footage — "The Passenger Train" (1940), Prelinger Archives via archive.org
archive.org identifier: `passenger_train`. **License: explicit `licenseurl: http://creativecommons.org/licenses/publicdomain/`** (public domain). Source file: `passenger_train.mp4` (640×480, h.264), downloaded then deleted after cutting; three short clips kept:

| File | In/out (source) | Duration | Content |
|---|---|---|---|
| streamliner_approach_1940.mp4 | 76s–106s | 30s | Diesel streamliner (EMD E-unit-style cab) approaching head-on at low angle, then profile with engineer leaning from the cab window |
| level_crossing_1940.mp4 | 271s–293s | 22s | Streamliner passing a rural grade crossing at speed past waiting cars, crossbuck signage, a hand pulling a signal/vestibule lever |
| steam_countryside_harpers_ferry_1940.mp4 | 365s–404s | 39s | Steam locomotive seen from the rear platform pulling a train through a curving cutting, into tunnels, and across the bridge at Harpers Ferry (identifiable by the lettered arch) |

No audio kept (silent demo). Not downloaded (uncertain/unverifiable license, flagged for your decision, NOT used): archive.org items `HMGrandTrunkFanTri98224` ("Grand Trunk Fan Trip, 1960", color railfan footage of steam switching) and `098256`/`098243` (Prelinger home-movie railfan reels, one explicitly described as a "coal-fueled, steam powered passenger train" in color) — these sit in the `prelingerhomemovies` collection, which carries no collection-level or item-level `licenseurl`/`rights` field, so their status isn't verifiable the way `passenger_train`'s is.

## Engineering drawing — US Patent 355,770 (1887), via Google Patents / USPTO
"Locomotive Valve-Gear", W. J. Lewis of Tyler, Texas, patented Jan. 11, 1887. Public domain (expired 19th-century US patent). Full sheet 1 drawing extracted from the official patent PDF at 300 DPI (2320×3408): `locomotive_valve_gear_patent_US355770_1887_fig1.png`. Source: https://patents.google.com/patent/US355770A/en

## Not sourced / came up empty
- Could not get above ~1024 px on the LOC Delano photos through the public API within the time available; a higher-resolution master may exist via LOC's Duplication Services but isn't fetchable over plain HTTP.
- Did not pursue Mallet articulated-locomotive or NARA newsreel footage — "The Passenger Train" alone already covered diesel, steam, and action-footage needs well, and time was better spent verifying what was found than widening the search.

---

## 2026-12-08 — widened search (second pass)

Second, broader pass across archive.org, Library of Congress, Wikimedia Commons, NARA, Google Patents, Europeana and DPLA, specifically to find additional real, properly-licensed material (more photos/footage/drawings, higher resolution where possible, more decades/railroads). Every item below was verified by reading its actual rights/license metadata field before downloading — titles alone were not trusted (see declined items).

### Footage — "Troop Train" (1943), U.S. Office of War Information, Prelinger Archives via archive.org
archive.org identifier: `TroopTra1943`. **License: explicit `licenseurl: http://creativecommons.org/licenses/publicdomain/`** (public domain — U.S. government work). Downloaded in full, not yet trimmed into shot clips: `troop_train_1943.mp4` (640×480, h.264, ~65 MB, same resolution tier as `passenger_train.mp4`).

| File | Content |
|---|---|
| troop_train_1943.mp4 | WWII homefront documentary: assembly/staging of a troop train, cars and cargo being loaded, the train's guarded journey through the countryside, and soldiers eating/sleeping/drilling/recreating aboard. Adds a WWII-homefront subject not covered by the existing 1940 "Passenger Train" footage (diesel streamliner, grade crossing, steam countryside). |

### Engineering drawing — California Powder Works track/buildings blueprint (1898), Hercules Historical Society / California Revealed, via archive.org
archive.org identifier: `cahrhs_000051`. **License: explicit `licenseurl: http://creativecommons.org/publicdomain/mark/1.0/`** (public domain mark). Description confirms content: "Blueprint line drawing showing location of buildings with named functions, railroad lines and contours." Downloaded at full resolution: `powder_works_track_map_blueprint_1898.jpg` — **7358×10127 px**, far above the ~1024px ceiling hit on the LOC photo API. Credit: California Powder Works, 1898, via Hercules Historical Society/California Revealed (archive.org collection `herculeshistoricalsociety`).

### Engineering drawing — US Patent 1,091,178 "Steam-Locomotive" (G. W. Wyman, filed Nov. 21, 1913, patented Mar. 24, 1914), via Google Patents / USPTO
Public domain (expired, pre-1914 US patent; USPTO patent documents carry no copyright). Sheet 1 (Figs. 1–3: boiler/firebox cross-section, valve/piping assembly, wheel-and-axle detail) extracted from the official patent PDF at 300 DPI (2320×3408): `steam_locomotive_patent_US1091178_1914_fig1.jpg`. Source: https://patents.google.com/patent/US1091178A/en — a second, later (1914 vs. 1887) locomotive patent to complement the existing valve-gear drawing, covering different mechanism detail (firebox/boiler and wheel assembly rather than valve gear alone).

### Declined items (checked and rejected — reasons given)
- **archive.org `hoosier_line`** ("Hoosier Line", Prelinger Archives) — carries an explicit CC Public Domain Dedication `licenseurl`, so license was fine, but a sample frame pulled from the actual video (not just the title) showed a horse race at a grandstand, not railroad content at all. Declined on content-relevance grounds after direct inspection, not license.
- **archive.org `0196_Completion_of_Northwestern_Pacific_Rail_Road_Part_II_15_21_27_00`** (1914 Golden Spike ceremony film, Prelinger collection) — genuinely railroad content and an appealing 1914 subject, but has **no `licenseurl` field at all**. Per the Prelinger Archives' own published rights FAQ (panix.com/~footage/prelarch.html): "Many people believe that all Prelinger Archives films are in the public domain. Some are. Many are not. DO NOT ASSUME." Usability there is explicitly tied to the item carrying the CC Public Domain Dedication; this one doesn't, so it was not downloaded.
- **archive.org `0222_Wheels_of_Progress_17_30_04_00`** (1950, Prelinger collection, sponsor: Rock Island Lines, produced by Zenith Cinema Services) — a sponsored/industrial corporate film with a credited director and sponsor and no `licenseurl`. Same Prelinger rights caveat applies; declined.
- **archive.org `cahrhs_000049`** ("Water Lines, Hercules revised 1966", same collection as the powder-works blueprint above) — carries the same CC-PD-Mark license (so it would be usable), but its actual subject is a water-supply system, not railroad infrastructure, and it is a later (1966) sheet outside the project's 1870s–1960s steam/diesel-electric focus; lower priority, left for a future pass if needed.
- Many other archive.org "train"-keyword hits (Thomas the Tank Engine media, modern personal/phone video, TV commercials, simulator games) were excluded outright: either non-era, non-documentary, or licensed CC-BY-NC-ND/BY-NC-SA, which restrict commercial use and derivative works — not compatible with this project's reuse needs even though they're nominally "Creative Commons."

### Sources checked but not usable in this pass
- **Library of Congress** (`loc.gov/search`) and **Wikimedia Commons** (`commons.wikimedia.org/w/api.php`) — both returned rate-limit/bot-challenge responses (HTTP 429) for the duration of this search session on plain, unmodified requests (no header spoofing attempted or used). Not pursued further rather than attempting any workaround; worth retrying in a later session.
- **NARA National Archives Catalog** (`catalog.archives.gov/api/v2/`) — the public endpoint returns the website's JavaScript application shell rather than JSON to a plain HTTP client; NARA's documented API appears to need registration/key-based access not set up in this environment. Not pursued further.
- **Europeana** and **DPLA** — both require a registered API key for their search endpoints (not configured in this environment); their plain root URLs returned 403/404 as expected for unauthenticated, path-less requests. Not pursued further.
- **Google Patents** search itself (`patents.google.com/xhr/query`) worked without a key and surfaced the Wyman patent above; it's a good avenue for further early-20th-century railroad/locomotive patent drawings in a future pass.
