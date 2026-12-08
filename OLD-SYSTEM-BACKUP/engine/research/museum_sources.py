"""Curated railway-institution sources: NOT an API adapter.

Railway museums, manufacturer archives and historical societies have no
common search API -- each site is its own one-off. Rather than scrape or
guess at a dozen different site structures, this module is a small, honest
registry pattern: a seed list of real institutions (every `base_url` and
`search_url` below was fetched live, HTTP 200, while building this module
-- see the verification notes on each entry) plus a function that turns a
query into a structured **manual research lead**, not an automated
download. A human has to actually go look.

This deliberately produces a different shape than `AssetRecord`
(`source_type: "curated_lead"`) -- `manifest.py`'s `is_verified()` /
`build_manifest()` logic is about *automated* license verification, which
makes no sense for "go look at this museum's site yourself." `cli.py` and
`ranking.py` both know how to handle a `curated_lead` dict distinctly from
an `AssetRecord`.
"""
from __future__ import annotations

import urllib.parse
from dataclasses import dataclass, field


@dataclass
class CuratedSource:
    name: str
    base_url: str
    search_url_template: str | None  # a format string taking {query}, or None if the
                                      # institution has no public online collection search
    notes: str
    requires_manual_review: bool = True
    verified_live: bool = True  # whether base_url (and search_url_template's host) were
                                 # actually fetched (HTTP 200) while building this registry


# Every entry below was verified live (HTTP 200, this environment, during this build) --
# none of these URLs are invented. Where an institution has no public online collection
# search, search_url_template is None and notes says so honestly rather than guessing
# at a plausible-looking path.
REGISTRY: list[CuratedSource] = [
    CuratedSource(
        name="California State Railroad Museum",
        base_url="https://californiarailroad.museum/",
        search_url_template="https://californiarailroad.museum/research/search-the-collection?q={query}",
        notes=("Sacramento, CA. Has a real 'Search the Collection' research page "
               "(/research/search-the-collection, verified live 200) plus highlighted "
               "oral-history/finding-aid collections under /research. Query-string form of "
               "the search URL is this module's own best guess at the parameter name, not "
               "independently confirmed -- a human should land on the page and search manually "
               "if the querystring doesn't pre-fill."),
    ),
    CuratedSource(
        name="National Railway Museum (York, UK / Science Museum Group)",
        base_url="https://www.railwaymuseum.org.uk/",
        search_url_template="https://www.railwaymuseum.org.uk/search?q={query}",
        notes=("York, UK. Part of the Science Museum Group; /search (verified live 200) is the "
               "museum's own front-end search. The underlying shared object database "
               "(collection.sciencemuseumgroup.org.uk) also exists and its root is reachable, "
               "but its own /search path returned HTTP 403 from this environment during "
               "verification (likely a WAF rule on that query string, not a dead endpoint) -- "
               "use the railwaymuseum.org.uk front door instead."),
    ),
    CuratedSource(
        name="Railroad Museum of Pennsylvania",
        base_url="https://www.rrmuseumpa.org/",
        search_url_template=None,
        notes=("Strasburg, PA. Verified live (200): no public online searchable collection "
               "database exists on the current site. Research requests go through "
               "/research-services (verified live 200) and /archive-order-form -- this is a "
               "contact-a-human-archivist tier, not a self-serve search."),
    ),
    CuratedSource(
        name="Union Pacific Railroad Museum",
        base_url="https://www.uprrmuseum.org/uprrm/",
        search_url_template=None,
        notes=("Council Bluffs, IA; operated by Union Pacific Railroad's corporate relations "
               "department. Verified live (200): the current site is visit-info/exhibits "
               "oriented with no public online collection search found in its nav. Donation/"
               "object inquiries go through /uprrm/join/donate/ and general contact -- treat "
               "as a manual-inquiry-only lead."),
    ),
    CuratedSource(
        name="Illinois Railway Museum",
        base_url="https://www.irm.org/",
        search_url_template="https://www.irm.org/collection/?s={query}",
        notes=("Union, IL; the largest railway museum in the US, volunteer-run. Has a real "
               "equipment roster/collection page at /collection/ (verified live 200). The "
               "?s={query} querystring form is this module's own guess at a WordPress-style "
               "search param, not independently confirmed against a live search result."),
    ),
]


def find_source(name: str) -> CuratedSource | None:
    for s in REGISTRY:
        if s.name.lower() == name.lower():
            return s
    return None


def make_lead(source: CuratedSource, query: str, subject: str | None = None) -> dict:
    """Produce a structured manual-research-lead entry -- NOT an AssetRecord,
    NOT a download. `source_type: 'curated_lead'` distinguishes this from an
    automated AssetRecord everywhere downstream (ranking.py, cli.py)."""
    search_url = None
    if source.search_url_template:
        search_url = source.search_url_template.format(query=urllib.parse.quote_plus(query))
    return {
        "source_type": "curated_lead",
        "institution": source.name,
        "base_url": source.base_url,
        "search_url": search_url,
        "query": query,
        "subject": subject,
        "requires_manual_review": source.requires_manual_review,
        "verified_live": source.verified_live,
        "notes": source.notes,
    }


def make_leads(query: str, subject: str | None = None) -> list[dict]:
    """One lead per registered institution -- the whole point of this tier
    is "here are real places a human should go look", not a ranked result
    set, so this returns all of them rather than trying to guess relevance
    without actually being able to search any of them programmatically."""
    return [make_lead(s, query, subject) for s in REGISTRY]
