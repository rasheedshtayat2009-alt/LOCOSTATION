# Research report -- "The historical transition from steam to diesel locomotives" (US railroads, 1930s-1950s)

Demo scope: a 90-120 second film, so this is a small curated set of real, rights-cleared
assets -- not an exhaustive archive trawl. Produced with `engine/research/` (`ia.py`,
`commons.py`, `loc.py`, `manifest.py`, `cli.py`) against the live Internet Archive,
Wikimedia Commons and Library of Congress APIs on 2026-12-04.

## What was searched

- **Internet Archive** (`advancedsearch.php`, `mediatype:movies`/`texts`): "diesel locomotive
  1939/1940", "EMD FT demonstrator", "steam locomotive newsreel", "Union Pacific steam
  locomotive 1940s", "Pennsylvania Railroad diesel locomotive", "General Motors diesel
  locomotive demonstration", plus `licenseurl:(*publicdomain*)` and `collection:(prelinger)` /
  `collection:(stock_footage)` combined with "steam locomotive" / "diesel locomotive", and
  several document searches ("Electro-Motive diesel locomotive advertisement", "Baldwin
  Locomotive Works catalog", "Interstate Commerce Commission ... diesel", "Railway Age diesel
  1940", "Diesel Railway Traction").
- **Wikimedia Commons** (`w/api.php` generator=search + imageinfo/extmetadata): "EMD FT 103
  locomotive", "EMD FT demonstrator locomotive", "PRR K4s Pacific locomotive", "Union Pacific
  FEF locomotive", "Norfolk Western class J locomotive", "Santa Fe 3751 steam locomotive",
  "New York Central Hudson locomotive", "steam locomotive 4-8-4 railroad 1940s", "diesel
  locomotive Electro-Motive 1939".
- **Library of Congress**: `www.loc.gov/search/?fo=json` was tried directly first (not assumed
  blocked -- tested live from this container). The documented SRU fallback
  (`lx2.loc.gov:210`) was also tried. Both failed (see "Blocked/unavailable" below); the item
  actually used was found via its real LOC digital id (`fsac.1a34711`) discovered through a web
  search quoting the photo's own caption, then fetched directly from `www.loc.gov/item/.../?fo=json`
  and `tile.loc.gov`, which both worked reliably.

## What was found and verified (8 assets, all in `asset_manifest.json`)

**Video (3):**
1. *Steam Train Passes On Horizon* (1936) -- excerpt from the US Resettlement Administration
   film *The Plow That Broke the Plains* (dir. Pare Lorentz). A steam locomotive pulling a
   train across the Great Plains. archive.org `licenseurl` explicitly public domain.
2. *Steam Locomotive* -- a 4-second clip of circa 1915-1927 footage, credited to the "U.S.
   National Archives and Records Service", re-released inside the 1962 compilation *Henry
   Ford's Mirror on America*. archive.org `licenseurl` explicitly public domain.
3. *The Passenger Train* (1940) -- an ERPI classroom educational film. Its own narration
   (confirmed against archive.org's auto-generated ASR transcript, not guessed from the
   picture) identifies the locomotive as "this big streamlined diesel electric locomotive."
   archive.org `licenseurl` explicitly public domain.

**Photo (4):**
4. Santa Fe EMD FT diesel-electric freight locomotives (A-B-B-A set, 5,400 hp) being washed in
   the roundhouse at the Santa Fe's **Argentine Yard, Kansas City, Kansas**, March 1943.
   Photographer Jack Delano, LOC call no. LC-USW36-650, digital id `fsac.1a34711`. FSA/OWI
   collection -> US federal government work, public domain. (The "EMD FT" model name itself
   comes from the Wikimedia Commons mirror of this same photo, `File:ATSF DL in Kansas.jpg`,
   whose description spells it out; LOC's own item record gives the horsepower and railroad
   but not the model name verbatim -- recorded as such, not blended silently.) This caption is
   also the demo's route/geographic reference: a real, named Santa Fe yard.
5. Pennsylvania Railroad class K4s steam locomotive (4-6-2 "Pacific"), builder's photograph.
   Commons' own license tag: public domain.
6. Norfolk and Western Railway class J steam locomotive No. 600, delivery photograph. Commons'
   own license tag: public domain.
7. The 1939 GM Electro-Motive diesel engine (the power unit, captioned by the photographer as
   "the diesel that did it: it proved the viability of diesel locomotive technology"). CC BY-SA
   2.0, Flickr user "artistmac" -- attribution required and recorded.

**Document (1):**
8. ElectroMotive builder's portrait/advertisement of an EMD FT diesel-electric freight
   locomotive built for the Reading Railroad (1939-1945). Commons' own license tag: public
   domain.

All eight pass `AssetRecord.is_verified()` (license stated by the source itself, and
commercial-use status determined, not guessed) and are in `asset_manifest.json`; see
`CREDITS.md` for the attribution text to actually put on screen.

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
  no license field on archive.org, excluded.
- **Several Commons CC BY-SA/CC BY results** (e.g. Union Pacific 844 modern photos, Denver &
  Rio Grande Western photos) were real options with clear licenses but were skipped in favor of
  period (1930s-1950s) sources once enough assets were in hand for a 90-120s demo; they're
  good candidates for a future, longer film.
- **A Google Patents diagram** was not pursued: no `patents.google.com` adapter exists yet in
  this engine (only ia/commons/loc), and building one was out of scope for this run. The
  EMD FT builder's advertisement (asset 8) was used instead for the "technical
  document/advertisement" requirement.

## Blocked / unavailable

- **`www.loc.gov/search/?fo=json`** -- tried directly from this container (not assumed
  blocked). Observed behavior: either no response within the timeout, or, once, a plain HTTP
  503 after a ~45-second stall. `www.loc.gov/item/<id>/?fo=json` and
  `www.loc.gov/resource/<id>/?fo=json` (no search query) worked reliably and quickly every
  time. `loc.py` tries the search API first and raises a logged "blocked" condition on
  failure rather than retrying indefinitely or working around it.
- **`lx2.loc.gov:210` (the documented SRU/MARCXML gateway)** -- connection refused immediately
  by this environment's network egress (non-standard port). Kept in `loc.py` as a documented
  fallback for environments where it is reachable.
- **Wikimedia Commons API and image CDN** -- real rate limiting (`429`, `x-envoy-ratelimited`,
  `Retry-After` 30-50s) was hit repeatedly, consistent with a shared egress IP under load from
  other sessions, not this engine making excessive requests (a handful of searches). Handled
  with polite exponential backoff honoring `Retry-After` (`http.py`); no attempt was made to
  bypass it. Several Commons fetches took multiple minutes to complete as a result.

## Still missing for a full 20-30 min documentary on this topic

- No NARA (National Archives, beyond the one NARA-credited archive.org clip), Europeana, DPLA,
  Google Patents, or manufacturer/museum archive adapters yet -- only ia/commons/loc exist.
- No audio: period recordings (e.g. a public-domain diesel-horn or steam-whistle field
  recording) were not searched for this demo.
- No route map/GPX -- only a named-location confirmation from a source caption (Santa Fe's
  Argentine Yard, Kansas City, KS), per this demo's reduced scope; `engine/maps/` is a
  separate, not-yet-built module per `ARCHITECTURE.md`.
- Coverage here leans on a handful of named classes (EMD FT, PRR K4s, N&W class J); a full film
  would want matched before/after photos of specific named railroads switching over (e.g. one
  railroad's own fleet, steam and diesel, photographed in the same yard).
- Several promising period documents/films (On the Track, New Horizons, the FT103 restoration
  documentary, two diesel operator's manuals) exist but could not be verified as public domain
  from their own metadata; a deeper provenance check (e.g. checking US Copyright Office renewal
  records for sponsored films, which is how Prelinger/PeriscopeFilm items are often actually
  cleared) was out of scope for this pass but would unlock more material.
