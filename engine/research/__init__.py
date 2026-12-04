"""LOCOSTATION research/sourcing engine.

Stdlib-only tools to search public archives (Internet Archive, Wikimedia
Commons, Library of Congress) for documentary source material, verify
licensing from each source's own metadata, and record what was found in a
`SOURCES.jsonl` / `asset_manifest.json` pair that the rest of the pipeline
(and a human) can audit.

See `cli.py` for the command-line entry point and `manifest.py` for the
shared `AssetRecord` structure. This package deliberately never guesses a
license: if a source's own metadata doesn't state one clearly, the asset's
`license` stays `None` and it is excluded from the verified manifest.
"""
