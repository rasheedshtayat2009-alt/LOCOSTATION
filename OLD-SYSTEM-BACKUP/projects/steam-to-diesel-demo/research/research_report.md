# Research report -- "The historical transition from steam to diesel locomotives" (US railroads, 1930s-1950s)

Demo scope: a 90-120 second film, so this is a small curated set of real, rights-cleared
assets -- not an exhaustive archive trawl. Produced with `engine/research/` (`ia.py`,
`commons.py`, `loc.py`, `manifest.py`, `cli.py`) against the live Internet Archive,
Wikimedia Commons and Library of Congress APIs on 2026-12-04. A Google Patents document
was also sourced directly (curl), since no dedicated patents adapter exists in this engine
yet -- out of scope to build for this run, but permitted by the brief ("a patent diagram
via Google Patents if reachable").

## What was searched

- **Internet Archive** (`advancedsearch.php`, `mediatype:movies`/`texts`): "diesel locomotive
  1939/1940", "EMD FT demonstrator", "steam locomotive newsreel", "Union Pacific steam
  locomotive 1940s", "Pennsylvania Railroad diesel locomotive", "General Motors diesel
  locomotive demonstration", plus `licenseurl:(*publicdomain*)` and `collection:(prelinger)` /
  `collection:(stock_footage)` combined with "steam locomotive" / "diesel locomotive", and
  several document searches ("Electro-Motive diesel locomotive advertisement", "Baldwin
  Locomotive Works catalog", "Interstate Commerce Commission ... diesel", "Railway Age diesel
  1940", "Diesel Railway Traction", operator's manuals).
- **Wikimedia Commons** (`w/api.php` generator=search + imageinfo/extmetadata): "EMD FT 103
  locomotive", "EMD FT demonstrator locomotive", "PRR K4s Pacific locomotive", "Union Pacific
  FEF locomotive", "Norfolk Western class J locomotive", "Santa Fe 3751 steam locomotive",
  "New York Central Hudson locomotive", "steam locomotive 4-8-4 railroad 1940s", "diesel
  locomotive Electro-Motive 1939". Several real, clearly-licensed candidates were identified
  this way (PRR K4s builder's photo, N&W class J No. 600, a 1939 GM Electro-Motive engine
  photo, a Reading Railroad EMD-FT builder's portrait) but **none could actually be
  downloaded** -- see "Blocked/unavailable" below. None of the four appear in
  `asset_manifest.json`.
- **Library of Congress**: `www.loc.gov/search/?fo=json` was tried directly first (not assumed
  blocked -- tested live from this container). The documented SRU fallback
  (`lx2.loc.gov:210`) was also tried. Both failed (see "Blocked/unavailable"). Once Commons
  became unusable, LOC item records were used instead for the steam-locomotive photos: a web
  search surfaced the approximate FSA/OWI digital-id range for Chicago & North Western
  Railway roundhouse photographs (around `fsac.1a3480x`), and sequential ids in that range
  were checked directly against `www.loc.gov/item/<id>/?fo=json` / `tile.loc.gov` (both work
  reliably, unlike the search endpoint) until two genuine, well-captioned class-H locomotive
  photos were confirmed.
- **Google Patents** (`patents.google.com/xhr/query`, live JSON search, not scraped HTML):
  "Dilworth diesel-electric locomotive" restricted to priority dates 1930-1950, after Commons
  blocked the planned document source. Returned 10 real patents by Richard M. Dilworth (EMD's
  chief engineer, credited with leading the FT design team), assigned to General Motors Corp.

## What was found and verified (7 assets, all in `asset_manifest.json`)

**Video (3):**
1. *Steam Train Passes On Horizon* (1936) -- excerpt from the US Resettlement Administration
   film *The Plow That Broke the Plains* (dir. Pare Lorentz). A steam locomotive pulling a
   train across the Great Plains. archive.org `licenseurl` explicitly public domain.
   (`ia:CEP515`, 6.4 MB, 720x480, 8.9s)
2. *Steam Locomotive* -- a short clip of circa 1915-1927 footage, credited to the "U.S.
   National Archives and Records Service", re-released inside the 1962 compilation *Henry
   Ford's Mirror on America*. archive.org `licenseurl` explicitly public domain.
   (`ia:CEP180`, 3.3 MB, 720x480, 4.0s)
3. *The Passenger Train* (1940) -- an ERPI classroom educational film. Its own narration
   (confirmed against archive.org's auto-generated ASR transcript, not guessed from the
   picture) identifies the locomotive as "this big streamlined diesel electric locomotive."
   archive.org `licenseurl` explicitly public domain.
   (`ia:passenger_train/passenger_train.mp4`, 67 MB, 640x480, 11m 14s -- the explicit
   `.mp4` derivative was fetched deliberately; the item's largest file is a 336 MB `.mpeg`
   derivative that was rejected as unnecessarily large for a 90-120s demo)

**Photo (3):**
4. Santa Fe EMD FT diesel-electric freight locomotives (A-B-B-A set, 5,400 hp) being washed in
   the roundhouse at the Santa Fe's **Argentine Yard, Kansas City, Kansas**, March 1943.
   Photographer Jack Delano, LOC call no. LC-USW36-650, digital id `fsac.1a34711`. FSA/OWI
   collection -> US federal government work, public domain. (The "EMD FT" model name itself
   comes from a Wikimedia Commons mirror of this same photo, `File:ATSF DL in Kansas.jpg`,
   whose description spells it out; LOC's own item record gives the horsepower and railroad
   but not the model name verbatim -- recorded as such, not blended silently; the photo file
   itself was downloaded only from LOC, never from Commons.) This caption is also the demo's
   route/geographic reference: a real, named Santa Fe yard.
5. Chicago & North Western Railway class H steam locomotive, roundhouse "steam bath"
   (boiler-washing) at **Clinton, Iowa**, 1943. Photographer Jack Delano, FSA/OWI collection,
   digital id `fsac.1a34807`. US federal government work, public domain. A second, real,
   second named route/location reference.
6. Chicago & North Western Railway class H steam locomotive, wipers servicing the same
   roundhouse scene, digital id `fsac.1a34805` -- a companion frame from the same 1943 Clinton,
   Iowa shoot. US federal government work, public domain.

**Document (1):**
7. US Patent 2,304,895, "Dynamic Braking and Control System," filed 1942-04-09 and granted
   1942-12-15, inventor Richard M. Dilworth (General Motors Corp. / Electro-Motive Division's
   chief engineer, who led the EMD FT design team), 7 pages including control-circuit
   schematics. Sourced directly from Google Patents (`patents.google.com/patent/US2304895A`)
   and its PDF CDN. Marked public domain on the engine's own reasoning (granted US patent
   specifications, as published by the USPTO, are an official government publication and not
   protected by copyright), not from an explicit license field stated by the source --
   recorded at **"medium" confidence** rather than "high" for that reason, and flagged as such
   in `SOURCES.jsonl`/`asset_manifest.json`.

All seven pass `AssetRecord.is_verified()` (license either stated by the source itself, or a
specific, documented public-domain rule applied and disclosed, with commercial-use status
determined rather than guessed) and are in `asset_manifest.json`; see `CREDITS.md` for the
attribution text to actually put on screen.

## Rejected / excluded, and why

- **`70902OnTheTrack` ("On the Track", 1948, PeriscopeFilm)** -- directly on-topic ("Salute to
  American Railroads ... Transition to Diesel Locomotives") but archive.org's metadata has no
  `licenseurl`/`rights` field at all. PeriscopeFilm/ephemera uploads are often genuinely
  orphaned sponsored films, but that is not stated in the item's own metadata, so per this
  engine's policy it stays "unknown" and unused.
- **`0230_New_Horizons_01_00_38_00-0036` ("New Horizons", 1948, Prelinger, sponsor Seaboard Air
  Line Railroad)** -- same problem: no `licenseurl`, excluded.
- **`ft103_202604` ("FT103 | The Diesel that Revolutionized Railroading", 1990, Mark 1 Video)**
  -- a commercial 1990s documentary with no license field; clearly not public domain by its own
  nature (a recent for-sale production), excluded.
- **`operators-manual-standard-1600-hp...` and `GeneralElectricGP9LocomotiveOperatingManual`**
  (diesel locomotive operator's manuals, which would have made good "document" candidates) --
  no license field on archive.org, excluded. (The Dilworth patent was found afterward to cover
  the "document" requirement instead.)
- **Four Wikimedia Commons photos with clear, real license tags** -- PRR class K4s "Pacific"
  builder's photo; Norfolk & Western class J steam locomotive No. 600 delivery photo; a 1939
  GM Electro-Motive diesel engine photo (CC BY-SA 2.0, Flickr user "artistmac"); a Reading
  Railroad EMD-FT builder's portrait/advertisement -- were identified and their licenses were
  readable from Commons' own `extmetadata`, but every attempt to actually fetch imageinfo or
  the image bytes was refused by persistent rate limiting (see below). None were included,
  since none were ever actually downloaded and verified byte-for-byte; a license seen in a
  search snippet is not the same as a confirmed, fetched asset. They remain good, concrete
  candidates for a future run once Commons access is available.

## Blocked / unavailable

- **`www.loc.gov/search/?fo=json`** -- tried directly from this container (not assumed
  blocked). Observed behavior: either no response within the timeout, or a plain HTTP 503
  after a stall. `www.loc.gov/item/<id>/?fo=json` and `www.loc.gov/resource/<id>/?fo=json`
  (no search query) worked reliably and quickly every time. `loc.py` tries the search API
  first and raises a logged "blocked" condition on failure rather than retrying indefinitely
  or working around it; this run located LOC items via external captions/id-ranges instead of
  LOC's own search.
- **`lx2.loc.gov:210` (the documented SRU/MARCXML gateway)** -- connection refused immediately
  by this environment's network egress (non-standard port). Kept in `loc.py` as a documented
  fallback for environments where it is reachable.
- **Wikimedia Commons API and image CDN (`commons.wikimedia.org/w/api.php`,
  `upload.wikimedia.org`) -- persistently blocked for the entire remainder of this run.**
  Repeated `429` responses, one `curl -sv` check showing `x-envoy-ratelimited: true` and
  `retry-after: 600` (10 minutes), with response headers suggesting a shared egress IP
  (`x-client-ip`) under load from other sessions rather than this engine's own request volume
  (only a handful of searches were made in total). `http.py` honors `Retry-After` with
  exponential backoff but caps any single wait at `MAX_POLITE_WAIT = 90.0` seconds so a
  600-second header can never silently block for ten minutes per retry. After an initial wait
  and a ~20-minute backgrounded retry loop still returned `429`, Commons was logged as blocked
  and abandoned for this run rather than retried indefinitely or worked around (no IP
  rotation, no header spoofing, no indefinite retry) -- per the brief's explicit instruction.
  **No Wikimedia Commons asset was downloaded in this run.** All photo assets in the final set
  come from the Library of Congress instead.

## Still missing for a full 20-30 min documentary on this topic

- No Wikimedia Commons assets at all made it into the final set (see above) -- a full
  documentary would want to retry Commons once its rate limit clears, both for the four
  specific candidates identified above and for broader coverage (other named classes: Union
  Pacific FEF-3, Santa Fe 3751, NYC Hudson, EMD E-units, etc.).
- No NARA (beyond the one NARA-credited archive.org clip), Europeana, DPLA, or
  manufacturer/museum archive adapters exist yet -- only ia/commons/loc, plus one ad hoc
  Google Patents fetch outside the adapter pattern.
- No audio: period recordings (e.g. a public-domain diesel-horn or steam-whistle field
  recording) were not searched for this demo.
- No route map/GPX -- only named-location confirmations from source captions (Santa Fe's
  Argentine Yard, Kansas City, KS; the C&NW roundhouse at Clinton, Iowa), per this demo's
  reduced scope; `engine/maps/` is a separate, not-yet-built module per `ARCHITECTURE.md`.
- Coverage here leans on a handful of named classes (EMD FT, C&NW class H); a full film would
  want matched before/after photos of one specific railroad's own fleet, steam and diesel,
  photographed in the same yard -- the two C&NW class-H photos and the Santa Fe EMD-FT photo
  are from different railroads, not a single paired comparison.
- Several promising period documents/films (On the Track, New Horizons, the FT103 restoration
  documentary, two diesel operator's manuals) exist but could not be verified as public domain
  from their own metadata; a deeper provenance check (e.g. checking US Copyright Office renewal
  records for sponsored films, which is how Prelinger/PeriscopeFilm items are often actually
  cleared) was out of scope for this pass but would unlock more material.
- The Dilworth patent's public-domain status rests on this engine's own reasoning about US
  patent publications rather than an explicit license field read from the source -- correctly
  flagged "medium" confidence, but a documentary production should have that reasoning
  reviewed rather than relying on this engine's judgment alone.
