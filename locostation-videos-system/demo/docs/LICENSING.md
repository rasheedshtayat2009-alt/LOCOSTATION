# Licensing report — LOCOSTATION engine acceptance test

Every asset used in the 60-second preview, its source, its licence, and its clearance status. Full
machine-readable records: `SOURCES.jsonl`. Full on-screen/credit text: `CREDITS`.

| Asset | Source | Licence | Status |
|---|---|---|---|
| SP 4449 station/roll footage (`sp4449_station`) | Ben Franske, 2009, via Internet Archive `sp4449mpls` | CC BY-SA 4.0 | **Cleared.** Credited on screen and in `CREDITS`. |
| Steam-on-horizon footage (`steamhorizon`) | Pare Lorentz / US Resettlement Administration, "The Plow That Broke the Plains", 1936, via Internet Archive `CEP515` | Public domain | **Cleared.** |
| CSL-1007 specification document (`csl1007`) | Southern Pacific Lines, dated 15 June 1940, digitized via a California State Library collection on Internet Archive | No explicit rights statement on the source page | **UNCONFIRMED.** Used only for this internal acceptance test. Not cleared for public release — see below. |
| California coastline terrain/route map | Natural Earth 1:10m vector + SR_HR shaded relief | Public domain | **Cleared.** |
| Fonts (Newsreader, IBM Plex Sans Condensed, IBM Plex Mono, Courier Prime, Oswald) | Respective foundries, see `fonts/OFL-*.txt` | SIL OFL 1.1 | **Cleared.** |
| Score samples | VSCO 2 Community Edition, Versilian Community Sample Library | CC0 | **Cleared.** |
| Engine / render / audio-sampler infrastructure | Lemo-Opuscar (Lemomo / LemoLab) | MIT (for the adapted limiter) + project licence for the rest | **Cleared for this use.** |

## The one open item: CSL-1007

This document is the single most valuable asset in the preview — a genuine, dated, primary-source
engineering specification that let every number on screen (wheel arrangement, cylinder bore and
stroke, driving-wheel diameter, boiler pressure, wheelbase, loaded weight) be transcribed from a real
source rather than invented or recalled from training knowledge. It was deliberately **not** rejected
outright, and **not** hidden — its unconfirmed status is disclosed in three places (`assets/manifest.json`
status field, `SOURCES.jsonl`, `CREDITS`) rather than silently treated as public domain.

Before any public release of a film using this document:

1. Confirm the digitizing institution's actual rights statement for this specific item (it may be
   public domain as a pre-1964 US corporate record without a copyright-renewal filing — this is likely
   but was not independently verified against the US Copyright Office renewal records in this session).
2. If it cannot be confirmed as public domain / openly licensed, either secure explicit permission or
   replace it with a comparable document whose rights are unambiguous.
3. Until then, treat this preview as an **internal engine acceptance test only**, per the disclosure
   already in place.

## What was rejected

Several postcard and trade-journal images of SP 4449 and comparable locomotives, surfaced during
research, were not used: no clear rights statement could be found and no primary institutional source
backed them, unlike the CSL-1007 document (which at least has a traceable institutional digitization
chain). Per the project's standing licensing discipline, "publicly accessible" was not treated as a
synonym for "free to reuse."
