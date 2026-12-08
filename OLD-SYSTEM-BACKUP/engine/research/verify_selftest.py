#!/usr/bin/env python3
"""Real, runnable test cases for verify.verify_locomotive_claim() and
verify.verify_historical_period() -- not pytest, just plain assertions with
printed output, same pattern as ranking_selftest.py. Run with:

    python3 -m research.verify_selftest
"""
from __future__ import annotations

from .verify import verify_historical_period, verify_locomotive_claim

# Real caption + date field, copied verbatim from projects/emd-ft-dieselization-test/
# asset_manifest.json's loc:fsac.1a34807 entry -- not a synthetic stand-in.
REAL_CAPTION = ('Mrs. Viola Sievers, one of the wipers at the roundhouse giving a giant "H" class '
                'locomotive a bath of live steam, Clinton, Iowa. Mrs. Sievers is the sole support of '
                'her mother and has a son-in-law in the Army')
REAL_DATE = "1943 April"


def main() -> None:
    # --- verify_locomotive_claim ---

    r = verify_locomotive_claim("H class", REAL_CAPTION, "")
    assert r["verified"] is True and r["confidence"] == "high", r
    print("PASS: 'H class' verifies high-confidence against the real loc:fsac.1a34807 caption "
          "(quoted in the source as giant \"H\" class locomotive).")

    r = verify_locomotive_claim("EMD FT", REAL_CAPTION, "")
    assert r["verified"] is False and r["confidence"] == "unverifiable", r
    print("PASS: 'EMD FT' correctly reports unverifiable against a caption that never mentions it "
          "(this is a C&NW steam photo, not a diesel photo) -- no false positive.")

    # False-positive guard: a caption that merely states a distance in feet must NOT verify "EMD FT".
    # This was a REAL bug found via this self-test: the "emd ft" variant list used to include bare
    # "ft", which word-boundary-matches an ordinary distance-in-feet mention. Fixed by removing it.
    r = verify_locomotive_claim("EMD FT", "The locomotive came to a stop about 300 ft from the depot crossing.", "")
    assert r["verified"] is False and r["confidence"] == "unverifiable", r
    print("PASS: a caption mentioning '300 ft' (distance) does not falsely verify the 'EMD FT' model claim.")

    # Legitimate hyphenated variant still matches.
    r = verify_locomotive_claim("EMD FT", "Santa Fe EMD-FT demonstrator unit at Argentine yard.", "")
    assert r["verified"] is True and r["confidence"] == "medium", r
    print("PASS: the legitimate hyphenated variant 'EMD-FT' still verifies at medium confidence.")

    # Manufacturer full-name <-> abbreviation (Task #33, found via a real QC check against real
    # data): a sentence saying "Electro-Motive" must verify against the real loc:fsac.1a34711
    # record's own `notes` text, which says "EMD FT" (not "Electro-Motive" verbatim) -- these are
    # the same real company under its own two standard names, not a fuzzy guess.
    REAL_NOTES_EMD_FT = ("Model identified as 'EMD FT' via the Wikimedia Commons mirror of this "
                          "same LOC image (File:ATSF DL in Kansas.jpg, also public domain, "
                          "description: 'Washing one of the Santa Fe R.R. 5,400 horse power EMD FT "
                          "diesel freight locomotives'); LOC's own item record states the horsepower "
                          "and railroad but not the model name verbatim.")
    r = verify_locomotive_claim("Electro-Motive", "", REAL_NOTES_EMD_FT)
    assert r["verified"] is True and r["confidence"] == "medium", r
    print("PASS: 'Electro-Motive' verifies (medium confidence, known variant 'EMD') against the real "
          "loc:fsac.1a34711 record's own notes text, which says 'EMD FT' rather than the full company name.")

    # Guard: this must still be an exact, listed pairing, not a general fuzzy company-name matcher --
    # an unrelated manufacturer claim must NOT be waved through just because some abbreviation exists.
    r = verify_locomotive_claim("Baldwin Locomotive Works", "", REAL_NOTES_EMD_FT)
    assert r["verified"] is False and r["confidence"] == "unverifiable", r
    print("PASS: an unrelated manufacturer claim ('Baldwin Locomotive Works') against the same EMD "
          "FT notes text still correctly fails to verify -- the new variant pairing is specific to "
          "Electro-Motive/EMD/General Motors, not a general manufacturer-name fuzzy matcher.")

    # Word-boundary guard: a short claim must not match inside an unrelated longer word.
    r = verify_locomotive_claim("H", "Mr. Smith inspected the Washington yard.", "")
    assert r["verified"] is False, r
    print("PASS: bare claim 'H' does not falsely match inside 'Smith' or 'Washington'.")

    # No text/claim provided at all.
    r = verify_locomotive_claim("", REAL_CAPTION, "")
    assert r["verified"] is False and r["confidence"] == "unverifiable", r
    r = verify_locomotive_claim("EMD FT", "", "")
    assert r["verified"] is False and r["confidence"] == "unverifiable", r
    print("PASS: empty claim / empty caption+notes both report unverifiable rather than erroring.")

    # --- verify_historical_period ---

    r = verify_historical_period("1943", REAL_CAPTION, "", REAL_DATE)
    assert r["verified"] is True and r["confidence"] == "high", r
    print("PASS: claimed period '1943' verifies high-confidence against the real record's own "
          "date field ('1943 April').")

    r = verify_historical_period("1940s", REAL_CAPTION, "", REAL_DATE)
    assert r["verified"] is True and r["confidence"] == "high", r
    print("PASS: claimed decade '1940s' verifies high-confidence against the real record's own date field.")

    r = verify_historical_period("1930s", REAL_CAPTION, "", REAL_DATE)
    assert r["verified"] is False and r["confidence"] == "unverifiable", r
    print("PASS: a wrong decade claim ('1930s' against an actual 1943 record) correctly fails to verify.")

    # Verbatim year in caption text alone (no structured date field given).
    r = verify_historical_period("1942", "Photographed in 1942 at the Topeka shops.", "", None)
    assert r["verified"] is True and r["confidence"] == "high", r
    print("PASS: a year stated directly in caption text verifies high-confidence with no date field.")

    # Decade match via a specific year mentioned only in the caption (medium confidence path).
    r = verify_historical_period("1930s", "Photographed in 1936 at the Topeka shops.", "", None)
    assert r["verified"] is True and r["confidence"] == "medium", r
    print("PASS: claimed decade '1930s' verifies at medium confidence via a specific year (1936) "
          "stated in the caption, not the literal decade string.")

    # Wrong year entirely -- must not verify.
    r = verify_historical_period("1943", "Photographed in 1936 at the Topeka shops.", "", None)
    assert r["verified"] is False and r["confidence"] == "unverifiable", r
    print("PASS: claimed year '1943' against an unrelated 1936 caption correctly fails to verify.")

    # No data at all.
    r = verify_historical_period("1943", "", "", None)
    assert r["verified"] is False and r["confidence"] == "unverifiable", r
    r = verify_historical_period("", REAL_CAPTION, "", REAL_DATE)
    assert r["verified"] is False and r["confidence"] == "unverifiable", r
    print("PASS: empty claim / no date-or-text at all both report unverifiable rather than erroring.")

    print("\nALL SELF-TESTS PASSED.")


if __name__ == "__main__":
    main()
