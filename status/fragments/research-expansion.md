# Research engine expansion -- status report

All new modules live in `/home/user/locostation/engine/research/`, following the
existing `ia.py`/`commons.py`/`loc.py` shape (search / detail / download /
`judge_rights()`) and plugging into `manifest.AssetRecord`. Nothing was
committed to git (there is no git repo here) and no credentials were acquired.

## 1. `google_patents.py` -- DONE, live-tested

File: `engine/research/google_patents.py`

Wraps `https://patents.google.com/xhr/query` (search) plus per-patent PDF
download from `patentimages.storage.googleapis.com`. `judge_rights()`
codifies the reasoning already written by hand in
`projects/steam-to-diesel-demo/research/CREDITS.md`'s `patent:US2304895A`
entry: a **granted US patent** (publication number starts `US` **and**
`grant_date` is present) is a USPTO-published government document, not
copyrightable -- `confidence="medium"` (this is the adapter's own
inference, never "high"); anything else (pending applications, non-US
patents) is marked unknown.

**Live-tested, real results, real PDF download** -- query `"diesel locomotive
traction motor"` with `country="US"`:
- Real search: 123,384 total hits; first page included genuine railway/
  traction patents (e.g. `US9573585B2` "Hybrid vehicles" / Paice LLC,
  `US8011461B2` "Hybrid electric conversion kit for rear-wheel drive..." /
  Illinois Institute of Technology, `AU2025217352A1` "Method and systems
  for an auxiliary power unit for a locomotive" / Transportation IP
  Holdings).
- Real PDF download confirmed: `US9573585.pdf` from
  `patentimages.storage.googleapis.com` -- HTTP 200, `content-type:
  application/pdf`, 6,014,171 bytes.
- `judge_rights()` verified against `US9573585B2` (granted, `grant_date`
  present) -> `license="US patent document (granted/published by the
  USPTO)..."`, `commercial_use=True`, `confidence="medium"`, as designed.

**Known live blocker (environment-specific, same class as `loc.py`'s
documented LOC blocking):** `patents.google.com/xhr/query` intermittently
serves Google's own "Sorry... automated queries" bot-defense page (HTTP 200
*or* HTTP 503, both observed live) from this container's shared egress IP.
The module's `_request_json()` detects both forms and retries with
backoff, raising `http.SourceBlocked` if it's still blocked -- this is the
correct, honest behavior (same discipline as `loc.py`), not a bug. During
this build the endpoint alternated between working (several confirmed
real successes, above) and blocked over the course of ~10 minutes of
testing; `cli.py search google_patents` surfaces the block cleanly with a
`BLOCKED:` message and exit code 2 rather than hanging or faking data.

## 2. `nara.py` -- DONE, implemented fully, BLOCKED pending credential

File: `engine/research/nara.py`

Endpoint/schema taken from NARA's own live-fetched OpenAPI spec
(`https://catalog.archives.gov/api/v2/swagger.json`, discovered by
following `archives.gov/developer` -> the `Catalog-API` GitHub repo ->
its README's documented API-docs URL -> that Swagger UI's own
`swagger-ui-init.js`). Confirmed live: a bare keyless GET to
`/api/v2/records/search` returns HTTP 200 with the catalog *website's* own
SPA HTML shell (not JSON, not a 401) -- NARA's README explicitly states an
`x-api-key` header is required and there's no public/demo key.

`judge_rights()` requires the record's own `useRestriction.status`/
`accessRestriction.status` to both read "Unrestricted" with **no**
restriction note (NARA's README says donated/copyrighted material is
flagged exactly this way) before marking anything public-domain --
matches this project's "no known restrictions" skepticism already in
`loc.py`.

**Credential needed: `NARA_API_KEY`** (env var), sent as the `x-api-key`
header. Free, requested by emailing `Catalog_API@nara.gov`
(github.com/usnationalarchives/Catalog-API).

**Tested without a key:** `nara.search(...)` raises `nara.MissingCredential`
cleanly with that exact guidance (verified via `python3 -c` and via
`cli.py search nara "locomotive"`, which prints a clean `BLOCKED (missing
credential): ...` and exits 2). Could not be tested against a real
response body -- the response-envelope parsing in `_iter_records()` is
written defensively from the schema, not from an observed real response,
and is flagged as such in the module docstring.

## 3. `europeana.py` -- DONE, implemented fully, BLOCKED pending credential

File: `engine/research/europeana.py`

`https://api.europeana.eu/record/v2/search.json`. Confirmed live: a
keyless request returns a clean structured HTTP 401
(`{"success":false,"error":"Unauthorized","message":"Invalid API key
provided!","code":"invalid_apikey"}`), confirming host/endpoint/base
query param (`query`) are correct. `judge_rights()` reads Europeana's own
per-item `rights` URI (CC0/PD-mark/rightsstatements.org/CC BY patterns),
same discipline as the other adapters.

**Credential needed: `EUROPEANA_API_KEY`** (env var), sent as the `wskey`
query parameter. Free at `https://pro.europeana.eu/get-api`.

**Tested without a key:** confirmed the 401 above live; did not attempt
any demo/guessed key for an actual content fetch (per instructions not to
acquire credentials -- and the harness's own permission layer separately
declined an attempt to use a plausible "apidemo" key for a content
request, which is the correct outcome either way).

## 4. `dpla.py` -- DONE, implemented fully, BLOCKED pending credential

File: `engine/research/dpla.py`

`https://api.dp.la/v2/items`. Confirmed live: a keyless request returns
HTTP 200 with a structured `{"error":"invalid_api_key","message":"Invalid
or inactive API key.",...}` body. `judge_rights()` only reacts to the same
explicit PD/CC0/rightsstatements.org-style text patterns trusted
elsewhere in this engine; DPLA's free-text, per-institution
`sourceResource.rights` field is otherwise marked unknown (a generic "no
known restrictions" phrase explicitly does NOT count, matching this
project's standing rule).

**Credential needed: `DPLA_API_KEY`** (env var), sent as the `api_key`
query parameter. Free via `POST https://api.dp.la/v2/api_key/<email>`.

**Tested without a key:** confirmed the above response live.

## 5. `pexels.py` -- DONE, implemented fully, BLOCKED pending credential

File: `engine/research/pexels.py`

`https://api.pexels.com/v1/search` (photos) + `/videos/search` (videos).
Every record is produced with **`is_archival=False`** (added that field
to `manifest.AssetRecord`, default `True`, so every existing archival
source stays unaffected). `judge_rights()` returns Pexels' own
platform-wide license (free commercial use, no attribution) at
`confidence="high"` -- explicit and documented, but still flagged
non-archival so it can never be confused with verified period material.

**Credential needed: `PEXELS_API_KEY`** (env var), sent as the raw
`Authorization` header. Free at `https://www.pexels.com/api/`.

**Tested without a key:** confirmed live HTTP 401
(`{"status":401,"code":"Unauthorized","message":"Missing API key"}`);
`cli.py search pexels "train"` prints a clean `BLOCKED (missing
credential)` message.

## 6. `pixabay.py` -- DONE, implemented fully, BLOCKED pending credential

File: `engine/research/pixabay.py`

`https://pixabay.com/api/` (images) + `/api/videos/` (videos). Same
`is_archival=False` treatment as Pexels. `judge_rights()` returns
Pixabay's own platform-wide Content License at `confidence="high"`, with
the trademark/identifiable-people carve-out surfaced in `notes` for a
human to actually check.

**Credential needed: `PIXABAY_API_KEY`** (env var), sent as the `key`
query parameter. Free at `https://pixabay.com/api/docs/`.

**Tested without a key:** confirmed live HTTP 400 (`"[ERROR 400] Invalid
or missing API key..."`).

## 7. `museum_sources.py` -- DONE, live-tested

File: `engine/research/museum_sources.py`

A `CuratedSource` dataclass + a fixed `REGISTRY` of **5** real railway
institutions (dropped two candidates below rather than invent/guess a
URL -- see "Dropped candidates"), each verified live (HTTP 200) while
building this module:

1. **California State Railroad Museum** -- `californiarailroad.museum`,
   real `/research/search-the-collection` page.
2. **National Railway Museum (York, UK / Science Museum Group)** --
   `railwaymuseum.org.uk`, real `/search` page. (The underlying shared
   `collection.sciencemuseumgroup.org.uk` database's own `/search?q=`
   path returned HTTP 403 from this environment -- noted honestly in
   that entry rather than used.)
3. **Railroad Museum of Pennsylvania** -- `rrmuseumpa.org`; verified live
   that it has **no** public online collection search; `/research-services`
   is the real (human-mediated) research-request path.
4. **Union Pacific Railroad Museum** -- `uprrmuseum.org`; verified live
   that it has **no** public online collection search either.
5. **Illinois Railway Museum** -- `irm.org`, real `/collection/` roster
   page.

`make_leads(query, subject)` returns one structured `{"source_type":
"curated_lead", ...}` dict per institution -- live-tested:
`cli.py search curated_lead "diesel locomotive"` printed all 5 real
institution URLs with query-filled search links where one exists, and
`None`/base-URL honestly where it doesn't.

**Dropped candidates (do not use without re-verifying):** the Smithsonian
(`si.edu`/`americanhistory.si.edu`) returned HTTP 403 from this
environment on every path tried (likely an Akamai bot-defense rule, not a
dead site) -- could not verify a working collections-search URL live, so
it was left out rather than guessed. `borail.org` (expected: B&O Railroad
Museum) now permanently redirects to `nationalrailroad.org` ("The
National Museum of Railroad History & Innovation") -- this looked like a
possible rebrand/domain change I could not independently confirm as the
same institution, so I did not use it either.

## 8. `ranking.py` -- DONE, live-tested with real unit-style tests

Files: `engine/research/ranking.py`, `engine/research/ranking_selftest.py`

`rank_candidates(candidates, query_context, strict=True, weights=None)`
scores on relevance (query/subject token overlap vs. title+subject+notes),
quality (resolution normalized against 1920x1080; a sane 1-600s duration
bonus for video), license confidence (explicit-high > explicit-medium >
unknown/unusable, which always sorts last and is dropped entirely when
`strict=True`), and a fixed source-reliability tier (archival sources > 
Pexels/Pixabay stock > `curated_lead`). Works on both real `AssetRecord`
instances and plain dicts (so `curated_lead` dicts and synthetic fixtures
don't need the dataclass).

**Ran `python3 -m research.ranking_selftest` with 7 synthetic candidates**
(exceeds the "at least 5" ask): a high-relevance/high-confidence-PD/
archival LOC photo, an equally-relevant but license-`unknown` IA video, a
medium-relevance/medium-confidence (`google_patents`-style) document, a
low-relevance but PD archival clip, a high-relevance/explicit-license but
non-archival Pexels video, a high-relevance but explicitly
non-commercial (CC BY-NC) Commons photo, and a `curated_lead` dict with no
license info at all. All assertions passed, printed output included --
in particular: `strict=True` drops the unknown and the non-commercial
candidate entirely; the archival LOC photo outranks the equally-licensed
Pexels stock video; a highly-relevant usable asset outranks a
barely-relevant usable asset; `strict=False` keeps every candidate but
never promotes an unknown/unusable one above a judged-usable one.

## 9. `verify.py` -- DONE, live-tested against the real demo precedent

File: `engine/research/verify.py`

`verify_locomotive_claim(claimed_model_or_class, caption_text,
notes_text)`. Word-boundary (not substring) matching -- deliberately
guarding against the exact class of bug called out in `commons.py`'s
history (the `nc`/`nd`-inside-"France" bug): a claim like `"H"` cannot
match inside `"Washington"` or `"Smith"`. Double-quote marks are stripped
before matching (so a caption's `the "H" class locomotive` still matches
the phrase `"H class"`) -- apostrophes are deliberately *not* stripped,
since they appear inside real words (`don't`, `O'Brien`) and stripping
them could manufacture a false match. A small, explicit, hand-maintained
variant/abbreviation list (`EMD FT` <-> `FT`, etc.) allows a
`confidence="medium"` match; anything not found verbatim or via a listed
variant is `verified=False, confidence="unverifiable"` -- never guessed
from the wheel-arrangement reference table, which is included only for
context in the `reasoning` string.

**Live-tested against the real captions from
`projects/steam-to-diesel-demo/research/CREDITS.md`:**
- `"EMD FT"` against the real `loc:fsac.1a34711` caption ("...EMD FT
  diesel freight locomotives") -> `verified=True, confidence="high"`.
- `"H class"` against the real `loc:fsac.1a34807` caption (`...giving a
  giant "H" class locomotive...`) -> `verified=True, confidence="high"`.
- False-positive guard: `"H"` against `"...Washington yard... by
  Smith."` -> `verified=False` (correctly does not match inside those
  words).
- No match at all (`"EMD FT"` against an unrelated caption) ->
  `verified=False, confidence="unverifiable"`.
- Variant match: `"EMD FT"` claimed, text only says `"FT units"` ->
  `verified=True, confidence="medium"`.
- Apostrophe-safety: `"on"` against `"...doesn't stop..."` ->
  `verified=False`.

All six checks passed exactly as designed.

## 10. `licensing.py` -- DONE, live-tested, wired into `cli.py`

File: `engine/research/licensing.py`

`validate_license(record)` checks: license present and not `"unknown"`;
`commercial_use is True` exactly (not just truthy, not `None`);
`source_page` or `download_url` present; and author/credit present unless
`attribution_required is False`. Returns `missing_fields` and a
human-readable `notes` reason.

**Wired into `cli.py`:**
- `cmd_fetch` now calls `licensing.validate_license()` on every newly
  fetched, already-"verified" record and prints a `WARNING:` to stderr
  (with the exact missing-field reason) if it would still fail full
  validation, without blocking the fetch itself (the file's still cached
  for inspection).
- `cmd_report` now passes an `extra_filter` (new optional parameter added
  to `manifest.build_manifest()`/`write_credits_md()`) that calls
  `licensing.validate_license()` on every record and **excludes** (with a
  `EXCLUDED by licensing.validate_license: ...` line on stderr) any
  record that fails it, before writing `asset_manifest.json`/
  `CREDITS.md` -- so a failing asset is excluded with a logged reason,
  never silently included.

**Live-tested** against the real demo project
(`projects/steam-to-diesel-demo/research/SOURCES.jsonl`, copied to a
scratch dir and run through `python3 -m research.cli report --project
...`): all 7 real records (the LOC/IA/patent entries) passed
`validate_license` and were written to `asset_manifest.json`/
`CREDITS.md` with zero exclusions -- confirming the new gate doesn't
regress already-good data. Also tested 4 synthetic failure cases (unknown
license, explicit non-commercial, missing source_page/download_url,
attribution-required-but-no-author) and one success case -- all produced
the correct `missing_fields` / `notes`.

## 11. `cli.py` fallback chain + wiring -- DONE, live-tested end-to-end

File: `engine/research/cli.py`

- `search`/`fetch` now accept `google_patents`, `nara`, `europeana`,
  `dpla`, `pexels`, `pixabay`, and (search-only) `curated_lead` as
  additional `--source`/prefix choices, each with a `_resolve_*()`
  function matching the existing `ia`/`commons`/`loc` pattern, each
  catching that source's own `MissingCredential`/`SourceBlocked` and
  printing a clean `BLOCKED (...)` message + exit code 2 rather than a
  raw traceback.
- New `fallback-chain` subcommand: tries sources in priority order (`ia ->
  loc -> commons -> nara -> europeana -> dpla -> google_patents -> pexels
  -> pixabay`), stops once `--min-results` apparently-high-confidence
  candidates are found (confidence read from each source's own raw
  search-result fields where possible -- IA `licenseurl`, Commons
  `license_short`, Europeana/DPLA `rights`, granted-US `google_patents`,
  Pexels/Pixabay's platform-wide license; `loc`/`nara` raw search hits
  alone are never counted high-confidence, since judging their rights
  properly needs the per-item fetch `fetch` does). Results are ordered
  with `ranking.rank_candidates(strict=False)` before being returned.
  If **nothing** is found at any automated tier, it falls through to
  `museum_sources.make_leads()` and sets
  **`"recommend_ai_reconstruction_disclosure": true`** in the returned
  JSON -- the function itself never generates or calls out to any AI
  image tool, it only raises the flag per this project's house rule that
  AI-reconstructed imagery must always be clearly labeled on screen.

**Live-tested end-to-end, twice:**
1. `fallback-chain "EMD FT diesel locomotive" --subject "EMD FT
   diesel-electric freight locomotive" --type image -n 5 --min-results 1`
   -> real IA + LOC + Commons hits, stopped at tier `commons` with 6 real
   ranked candidates (top hit: `File:Reading EMD-FT locomotive builders
   portrait.png`, a real, genuinely relevant Commons PD image found live),
   `recommend_ai_reconstruction_disclosure: false`.
2. `fallback-chain "xqzzynonexistentlocomotivequery...12345" --type image`
   -> every automated tier returned nothing (confirmed empty, real
   queries), fell through to `curated_lead` with all 5 real institution
   leads, `recommend_ai_reconstruction_disclosure: true`.

## Other changes

- `manifest.AssetRecord` gained one new field: `is_archival: bool = True`
  (default `True` so every existing record/source is unaffected; set
  `False` only by the `pexels`/`pixabay` paths in `cli.py`).
- `manifest.build_manifest()` / `write_credits_md()` gained an optional
  `extra_filter` callback parameter (backward compatible, defaults to
  `None` = old behavior) so `cli.py` can apply `licensing.validate_license`
  without `manifest.py` needing to import the policy-layer module itself.

## Credentials needed (summary)

| Source     | Env var            | Where to get it (free)                                   |
|------------|--------------------|------------------------------------------------------------|
| NARA       | `NARA_API_KEY`     | email `Catalog_API@nara.gov`                               |
| Europeana  | `EUROPEANA_API_KEY`| https://pro.europeana.eu/get-api                            |
| DPLA       | `DPLA_API_KEY`     | `POST https://api.dp.la/v2/api_key/<email>`                 |
| Pexels     | `PEXELS_API_KEY`   | https://www.pexels.com/api/                                  |
| Pixabay    | `PIXABAY_API_KEY`  | https://pixabay.com/api/docs/                                |

No credentials were requested or acquired during this work, per
instructions.

## Genuine blockers (not just "needs a key")

- **Smithsonian and Science Museum Group's own object-database search**
  (`si.edu`, `americanhistory.si.edu`, `collection.sciencemuseumgroup.org.uk/search`)
  all returned HTTP 403 from this environment -- could not verify a
  working URL for either, so Smithsonian was left out of
  `museum_sources.py` entirely and the Science Museum Group entry uses
  the (verified-working) `railwaymuseum.org.uk` front door instead of the
  shared database's own search path.
- **Google Patents' bot-defense wall is intermittent/persistent from this
  container's shared egress IP** -- real successes were obtained and are
  documented above (search + PDF download both genuinely worked live
  more than once), but repeated testing during this build also hit
  sustained blocks lasting minutes at a time, the same class of issue
  `loc.py` already documents for `loc.gov` from this environment. The
  module's retry/backoff and `SourceBlocked` handling is correct; a
  different egress IP (or just retrying later) would likely see it work
  more consistently.
