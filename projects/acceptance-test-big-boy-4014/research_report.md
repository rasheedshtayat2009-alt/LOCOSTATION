# Research report -- "Union Pacific Big Boy 4014: The Return of the Giants"

Acceptance-test scope: a ~5.5 minute (331.4s) documentary built from the user's own supplied
script and real recorded ElevenLabs voice-over. Produced with `engine/research/` (`ia.py`,
`commons.py`, `nara.py`, `loc.py`, `web.py`, `manifest.py`, `cli.py`) against the live Internet
Archive and Wikimedia Commons APIs on 2026-12-06.

## What was searched

- **Internet Archive** (`advancedsearch.php`): "Golden Spike National Historical Park" (video),
  "Big Boy 4014 Ogden", "Big Boy 4014 RailGiants Pomona", "Big Boy locomotive 1941 Alco
  Schenectady", "Union Pacific Big Boy Cheyenne restoration", "Union Pacific Big Boy 4014
  video", "Big Boy steam locomotive Sherman Hill", plus direct metadata checks on the most
  promising candidates (a 2019 Cheyenne "Christening Ceremony" community-media video, two
  "opensource_movies" fan uploads, a 2026 Greeley community-media segment).
- **Wikimedia Commons** (`w/api.php` generator=search + imageinfo/extmetadata): "Union Pacific
  Big Boy 4014", "Union Pacific Big Boy 4014 Ogden", "Big Boy 4014 Cheyenne restoration", "Big
  Boy 4014 RailGiants Pomona", "Big Boy 4014 in operation", "BigBoyFront 4014", "UP 4014 Wasatch
  Grade", "Big Boy Piston". This was by far the richest source: #4014 has been extensively
  photographed by railfans and uploaded to Commons under real CC licenses across its whole
  documented life (1941 construction, pre-2013 static display at Pomona, 2019 return to
  service).
- **NARA**: attempted (`transcontinental railroad route map`, `Union Pacific railroad`) --
  blocked outright: `NARA_API_KEY` is not set in this environment (a free key must be requested
  by email from NARA; no public/demo key exists). This is a pre-existing, documented gap, not
  new to this test, and it did not block the production (the Director's route-map scenes use a
  small hardcoded gazetteer of real city coordinates, not NARA imagery).
- **Library of Congress**: `www.loc.gov/search/?fo=json` tried directly first, live -- timed
  out (`loc.gov search is unreliable from this network`, a pre-existing documented limitation).
  No specific LOC item id for this topic was in hand to try the direct-fetch fallback, so LOC
  was not used for this project.

## What was found and verified (7 assets, all in `asset_manifest.json`)

**Video (1):**
1. *No. 119 Ready for Winter Steam Festival* -- NPS video of the real 4-4-0 replica locomotive
   "Union Pacific R.R. No. 119" at Golden Spike National Historical Park, Promontory, Utah.
   archive.org `licenseurl` explicitly public domain / CC0.
   (`ia:nps-video-gosp-no-119-ready-for-winter-steam-festival`, 1920x1080, 17.0s)
   **Visually verified**: this is the small 1869-era ceremonial replica, NOT Big Boy #4014 or
   any 4-8-8-4 -- confirmed by actually extracting and viewing a frame. Recorded explicitly as
   usable only to illustrate the Golden Spike site/transcontinental-anniversary concept in
   general, never as a Big Boy visual. The Director did in fact use it this way, for the
   sentence about mountain gradients/heavy freight (a general railroading-era visual, not a
   locomotive-identity claim).

**Photos (6), all visually verified by actually viewing the downloaded image, not assumed from
title/caption:**
2. *Union Pacific Big Boy 4014 Cajon Summit October 13th, 2019* -- #4014 in operation, smoke
   from the stack, pulling freight. Number boards and smokebox plate both read "4014"/"X4014".
   CC BY-SA 4.0. (`commons:File:Union Pacific Big Boy 4014 Cajon Summit October 13th, 2019.jpg`)
3. *Union Pacific Big Boy 4000 1941* -- a black-and-white builder's/official photo, early-1940s
   styling, on a turntable lead. Number boards clearly read **"4000"**, not "4014" -- this is
   sister unit #4000. Recorded as usable only for a class-level 1941-construction-era claim,
   never as a #4014-specific visual. Public domain. (`commons:File:Union Pacific Big Boy 4000
   1941.JPG`)
4. *UP Big Boy 4014* -- a static, non-operating #4014 parked on a paved lot (matte/dusty paint,
   no smoke), consistent with a museum display rather than active service. Supports the
   pre-2019 RailGiants Train Museum (Pomona) preservation period. CC BY-SA 3.0.
   (`commons:File:UP Big Boy 4014.jpg`)
5. *UP4014, 4-8-8-4 "Big Boy" Ready for restoration* -- genuinely #4014, static, weathered.
   **Correction found on inspection**: despite the filename, the setting (paved walkway, mature
   trees matching the separately-fetched Pomona photo) and the file's own caption ("had been on
   display at the Los Angeles County Fairgrounds Fairplex in Pomona since 1962... has returned
   to UP for a full restoration in Cheyenne") show this was photographed **at Pomona, shortly
   before** the 2013 move -- not at the Cheyenne restoration shop itself. Its date field
   (2010-11-07) also contradicts its own caption (which describes the 2013 reacquisition) and
   was flagged as unreliable rather than trusted. CC BY 2.0.
   (`commons:File:UP4014, 4-8-8-4 "Big Boy" Ready for restoration.jpg`)
6. *Big Boy 4014 In Operation* -- a dramatic operating shot, "Big Boy" hand-chalked on the
   smokebox, number boards read "4014"/"X4014". CC BY-SA 4.0.
   (`commons:File:Big Boy 4014 In Operation.jpg`)
7. *Big Boy Piston* -- a close-up of a cylinder/valve-chest with the front piston disconnected.
   No number plate is visible in this tight a crop, so the specific unit cannot be read directly
   off the image. Its own ObjectName ("Big Boy Piston"), caption ("Front pistons disconnected"),
   and 2014-02-09 date together strongly corroborate #4014 during its 2013-2019 Cheyenne
   restoration disassembly (the only Big Boy under restoration/disassembly at that time) -- but
   since the number itself isn't visible, this was recorded as **disclosed-illustrative**, not
   a confirmed unit-level match, per this project's strict identification tiers. CC BY-SA 2.0.
   (`commons:File:Big Boy Piston.jpg`)

## Blocked / unavailable (identified candidates that could not be downloaded)

Wikimedia Commons enforced a real, sustained HTTP 429 rate limit on this container's shared
network egress during this research session -- confirmed directly (repeated live `curl` checks
against the plain metadata API, not just file downloads, returned 429; Wikimedia's own error
body recommends thumbnail renditions, which `commons.py` was fixed mid-session to request by
default, see below). The limit came and went: several fetches succeeded after a wait, others
failed on every attempt across multiple retry rounds over the course of this research session.
Three good candidates, found and license-confirmed by search but never actually downloaded, had
to be left out rather than guessed at or substituted:

- *Union Pacific Big Boy 4014 Ready to Depart Ogden.jpg* (CC BY-SA 2.0) -- #4014 and sister
  engine #844 at Ogden Union Station, May 12 2019, directly relevant to the script's Ogden
  passage.
- *UP 4014 Unassisted On Wasatch Grade.jpg* (CC BY-SA 4.0) -- #4014 climbing the Wasatch grade
  unassisted, directly relevant to the script's Wasatch Mountains engineering-challenge passage.
- *BigBoyFront.jpg* (CC BY 4.0) -- a front/smokebox close-up.

Also excluded on licensing grounds (found, but not usable):
- IA's *"Big Boy and His Brothers"* and *"Last Of The Giants"* films -- explicit PeriscopeFilm
  LLC commercial stock footage ("available for licensing... visit PeriscopeFilm.com").
- Several YouTube-sourced IA re-uploads and a 2019 Cheyenne "Christening Ceremony" / a 2026
  Greeley community-media segment -- genuinely on-topic and well-produced, but carried no
  `licenseurl`/`rights` metadata at all. Per this project's standing policy, "no license stated"
  is treated as unknown/unusable, never as implicitly safe.
- Several Denver Public Library-credited IA postcard-archive photos -- same "no known
  restrictions is not itself sufficient" policy.

A real engine bug was found and fixed mid-session: `commons.py`'s `download()` was pulling
Commons' full-resolution "original" file CDN path by default, which carries a visibly stricter
rate limit than the resized-thumbnail path (confirmed from Wikimedia's own 429 error body). It
now requests a 2200px-wide thumbnail by default (`DEFAULT_THUMB_WIDTH`), falling back to the
original only when no separate thumbnail rendition exists -- already well above this project's
1920x1080 output, so no quality was lost.

## Known gap carried into scene selection (not fixed for this test)

`director/scene_selector.py`'s hardcoded `GAZETTEER` (used for route-map scene selection) lists
only Kansas City, Clinton, Chicago, Omaha, Denver, St. Louis, Los Angeles, San Francisco and New
York -- it does not include Ogden, Cheyenne, Pomona, Schenectady, Sherman Hill or the Wasatch
Mountains, all of which this script names. Per the engine's own stated design ("never invent
coordinates"), this gazetteer was deliberately left untouched for this acceptance test rather
than expanded, since the test's own instructions said not to author anything special-cased for
this one documentary; sentences naming these places fell through to the Director's other
fallback scene types (historical-reconstruction, mechanical-cutaway) instead of a route-map.

## Music

`music/bed.wav` is an original procedural score (`music/make_bed.py`, numpy sine synthesis) --
this project's own work, not a licensed third-party cue, so there is no music-license question.
Its arc follows the script's own shape: a quiet open for the 2019 return to steam, a slow build
through the 1940s engineering/construction section, a dip through the dieselization/retirement/
museum section, a swell through the Cheyenne restoration and return to service, and a soft
settle for the closing reflection.
