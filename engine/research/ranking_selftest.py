#!/usr/bin/env python3
"""Real, runnable test cases for ranking.rank_candidates() -- not pytest,
just plain assertions with printed output, per the brief ("actually run it
and show it produces sensible orderings"). Run with:

    python3 -m research.ranking_selftest
"""
from __future__ import annotations

from .manifest import AssetRecord
from .ranking import rank_candidates, rank_with_scores

QUERY_CONTEXT = {"query": "EMD FT diesel locomotive Santa Fe", "subject": "EMD FT diesel-electric freight locomotive"}


def candidates() -> list[AssetRecord]:
    return [
        # 1. High relevance, explicit high-confidence PD license, archival source, decent res.
        AssetRecord(
            asset_id="loc:fsac.1a34711", type="photo", source="loc", source_page="https://www.loc.gov/item/x/",
            title="Washing one of the Santa Fe R.R. diesel freight locomotives",
            subject="EMD FT diesel-electric freight locomotives (A-B-B-A 4-unit set), Santa Fe Argentine Yard",
            license="US Government Work (FSA/OWI photograph, public domain)", commercial_use=True,
            attribution_required=False, confidence="high", resolution="798x1024",
            notes="Jack Delano, FSA/OWI, 1943.",
        ),
        # 2. High relevance, but license UNKNOWN -- must rank at/near bottom (or be dropped if strict).
        AssetRecord(
            asset_id="ia:unknown_emd_ft", type="video", source="internet_archive", source_page="https://archive.org/details/x",
            title="EMD FT diesel locomotive Santa Fe newsreel footage",
            subject="EMD FT diesel-electric freight locomotive",
            license=None, commercial_use=None, confidence="low", resolution="640x480", duration_seconds=12.0,
            notes="No licenseurl or rights field found on archive.org metadata.",
        ),
        # 3. Medium relevance, inferred/medium-confidence license (google_patents-style), archival-tier source.
        AssetRecord(
            asset_id="patent:US2304895A", type="document", source="google_patents",
            source_page="https://patents.google.com/patent/US2304895A/en",
            title="Dynamic Braking and Control System",
            subject="Dynamic-braking and motor-control circuit for diesel-electric locomotives (Dilworth/EMD, 1942)",
            license="US patent document (granted/published by the USPTO) -- not protected by copyright",
            commercial_use=True, attribution_required=False, confidence="medium",
            notes="Same engineer/period as the EMD FT design team; adapter's own PD inference.",
        ),
        # 4. Low relevance (generic steam, not diesel/EMD/Santa Fe at all), but explicit high-confidence PD.
        AssetRecord(
            asset_id="ia:CEP180", type="video", source="internet_archive", source_page="https://archive.org/details/CEP180",
            title="Steam Locomotive", subject="Generic steam locomotive, circa 1915-1927, railroad not stated",
            license="Public Domain / CC0 (stated by archive.org)", commercial_use=True, attribution_required=False,
            confidence="high", resolution="720x480", duration_seconds=4.0,
        ),
        # 5. High relevance, explicit commercial license, but NON-ARCHIVAL stock source (Pexels) -- must
        #    rank below equally-licensed archival material even though text/quality look good.
        AssetRecord(
            asset_id="pexels:111222", type="video", source="pexels", source_page="https://www.pexels.com/video/111222/",
            title="Diesel locomotive hauling freight train", subject="Generic modern diesel freight train",
            license="Pexels License (free for commercial & non-commercial use, no attribution required)",
            license_url="https://www.pexels.com/license/", commercial_use=True, attribution_required=False,
            confidence="high", resolution="3840x2160", duration_seconds=15.0, is_archival=False,
            notes="Modern stock footage, not period material.",
        ),
        # 6. High relevance, but explicitly NOT commercially usable (NC license) -- must never rank above
        #    a usable asset, strict or not.
        AssetRecord(
            asset_id="commons:File:EMD_FT_NC.jpg", type="photo", source="wikimedia_commons",
            source_page="https://commons.wikimedia.org/wiki/File:EMD_FT_NC.jpg",
            title="EMD FT diesel locomotive Santa Fe, restored", subject="EMD FT diesel-electric locomotive",
            license="CC BY-NC 4.0", commercial_use=False, attribution_required=True, confidence="high",
            resolution="4000x3000",
            notes="Explicitly non-commercial -- must not be usable for a commercial documentary.",
        ),
        # 7. A curated_lead-shaped dict (not an AssetRecord) -- ranking.py must not choke on it, and
        #    (since it has no license field at all) it must land at/near the bottom.
        {
            "source_type": "curated_lead", "source": "curated_lead",
            "title": "Illinois Railway Museum collection", "subject": "EMD FT diesel locomotive",
            "license": None, "commercial_use": None, "confidence": "low",
            "notes": "Manual research lead, not an automated asset.",
        },
    ]


def main() -> None:
    cands = candidates()

    print("=== strict=True (unknown/unusable licensing dropped) ===")
    strict_ranked = rank_with_scores(cands, QUERY_CONTEXT, strict=True)
    for score, c in strict_ranked:
        aid = c.get("asset_id") if isinstance(c, dict) else c.asset_id
        src = c.get("source") if isinstance(c, dict) else c.source
        print(f"  {score:.3f}  {aid:30s} source={src}")

    ids_strict = [c.get("asset_id") if isinstance(c, dict) else c.asset_id for c in [c for _, c in strict_ranked]]
    assert "ia:unknown_emd_ft" not in ids_strict, "unknown-license candidate must be dropped when strict=True"
    assert "commons:File:EMD_FT_NC.jpg" not in ids_strict, "NC/non-commercial candidate must be dropped when strict=True"
    assert ids_strict[0] == "loc:fsac.1a34711", f"expected the high-relevance, high-confidence LOC photo first, got {ids_strict[0]!r}"
    assert ids_strict.index("loc:fsac.1a34711") < ids_strict.index("pexels:111222"), \
        "archival-tier source must outrank an equally-licensed stock (pexels) source"
    print("PASS: strict ordering looks right "
          "(unknown & non-commercial dropped; archival LOC photo first; archival beats stock).\n")

    print("=== strict=False (kept, but still sorted below judged candidates) ===")
    loose_ranked = rank_with_scores(cands, QUERY_CONTEXT, strict=False)
    for score, c in loose_ranked:
        aid = c.get("asset_id") if isinstance(c, dict) else c.asset_id
        print(f"  {score:.3f}  {aid}")
    ids_loose = [c.get("asset_id") if isinstance(c, dict) else c.asset_id for c in [c for _, c in loose_ranked]]
    assert set(ids_loose) == set(c.get("asset_id") if isinstance(c, dict) else c.asset_id for c in cands)
    # unknown/unusable candidates present, but never above the top usable candidate.
    top_usable_idx = ids_loose.index("loc:fsac.1a34711")
    for bad_id in ("ia:unknown_emd_ft", "commons:File:EMD_FT_NC.jpg"):
        assert ids_loose.index(bad_id) > top_usable_idx, f"{bad_id} ranked above the best usable candidate"
    print("PASS: strict=False keeps every candidate but never promotes unknown/unusable above usable ones.\n")

    print("=== low-relevance-but-licensed candidate still beats nothing, but loses to high-relevance ===")
    assert ids_strict.index("loc:fsac.1a34711") < ids_strict.index("ia:CEP180"), \
        "a highly-relevant usable asset should outrank a barely-relevant usable asset"
    print("PASS.")

    print("\n=== identification tier: hard eligibility gate (mirrors licensing's treatment, per the "
          "user's own 'never just a scoring bonus' directive), not merely a score adjustment ===")
    # loc:fsac.1a34711 is otherwise the clear #1 (see strict-mode ranking above) -- here it's
    # deliberately marked identification-unacceptable, standing in for e.g. a sentence claiming a
    # specific locomotive_class this asset's own metadata doesn't actually support.
    identification = {
        "loc:fsac.1a34711": {"tier": "uncertain", "acceptable": False,
                              "reasoning": "test: claim not supported by this asset's own text"},
        "patent:US2304895A": {"tier": "verified", "acceptable": True, "reasoning": "test: known variant match"},
    }
    gated = rank_with_scores(cands, QUERY_CONTEXT, strict=True, identification=identification)
    gated_scores = {(c.get("asset_id") if isinstance(c, dict) else c.asset_id): s for s, c in gated}
    gated_ids = list(gated_scores)
    assert "loc:fsac.1a34711" not in gated_ids, \
        "a candidate marked identification-unacceptable must be HARD-GATED OUT under strict=True, " \
        "exactly like unknown licensing -- not merely ranked lower"
    baseline_scores = {(c.get("asset_id") if isinstance(c, dict) else c.asset_id): s for s, c in strict_ranked}
    assert gated_scores["patent:US2304895A"] > baseline_scores["patent:US2304895A"], \
        "a 'verified'-tier identification result must raise this candidate's score above its " \
        "no-identification baseline"
    assert gated_ids.index("patent:US2304895A") < gated_ids.index("ia:CEP180"), \
        "the identification-boosted 'verified' candidate must now outrank the no-identification " \
        "candidate it previously trailed"
    print("PASS: identification-unacceptable candidate is dropped entirely under strict=True (not "
          "just scored down -- same hard-gate treatment as licensing), and a 'verified' tier "
          "measurably raises a candidate's rank.\n")

    print("=== identification tier score ordering: exact > verified > illustrative > uncertain, all "
          "else being equal ===")
    same_everything = [
        AssetRecord(asset_id="x:exact", type="photo", source="loc", source_page="p",
                    title="t", subject="s", license="PD", commercial_use=True, confidence="high"),
        AssetRecord(asset_id="x:verified", type="photo", source="loc", source_page="p",
                    title="t", subject="s", license="PD", commercial_use=True, confidence="high"),
        AssetRecord(asset_id="x:illustrative", type="photo", source="loc", source_page="p",
                    title="t", subject="s", license="PD", commercial_use=True, confidence="high"),
        AssetRecord(asset_id="x:uncertain", type="photo", source="loc", source_page="p",
                    title="t", subject="s", license="PD", commercial_use=True, confidence="high"),
    ]
    tier_id = {
        "x:exact": {"tier": "exact", "acceptable": True},
        "x:verified": {"tier": "verified", "acceptable": True},
        "x:illustrative": {"tier": "illustrative", "acceptable": True},
        "x:uncertain": {"tier": "uncertain", "acceptable": True},  # acceptable (e.g. non-strict
                                                                    # category) but still scored low
    }
    ordered = rank_candidates(same_everything, {"query": "", "subject": ""}, strict=True, identification=tier_id)
    ordered_ids = [c.asset_id for c in ordered]
    assert ordered_ids == ["x:exact", "x:verified", "x:illustrative", "x:uncertain"], \
        f"expected exact > verified > illustrative > uncertain, got {ordered_ids}"
    print(f"PASS: ordering is exactly {ordered_ids}.\n")

    print("=== backward compatibility: omitting `identification` entirely changes nothing ===")
    no_ident = rank_with_scores(cands, QUERY_CONTEXT, strict=True)
    no_ident_ids = [c.get('asset_id') if isinstance(c, dict) else c.asset_id for _, c in no_ident]
    assert no_ident_ids == ids_strict, "omitting identification must reproduce the exact same ordering as before"
    print("PASS: identical ordering with no `identification` argument at all.\n")

    print("ALL SELF-TESTS PASSED.")


if __name__ == "__main__":
    main()
