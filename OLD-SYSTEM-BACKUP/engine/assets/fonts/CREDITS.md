# Font credits

All fonts below are pinned (downloaded, not loaded from a CDN at render time) from the
`google/fonts` GitHub repository, commit `4662aa00aa3cbe69de11428b65ead922c2ab9683`
(`main` branch, pinned 2026-12-04). Every family is published under the
**SIL Open Font License 1.1 (OFL)** — open source, free for commercial use, redistribution
and modification allowed; the only restriction is that the font files may not be sold by
themselves. The OFL text for each family is vendored alongside the font files
(`OFL-<Family>.txt`) so the licence travels with the asset.

| File | Family | Weight(s) | Source URL |
|---|---|---|---|
| `BarlowCondensed-Regular.ttf` | Barlow Condensed | 400 (Regular) | https://raw.githubusercontent.com/google/fonts/4662aa00aa3cbe69de11428b65ead922c2ab9683/ofl/barlowcondensed/BarlowCondensed-Regular.ttf |
| `BarlowCondensed-SemiBold.ttf` | Barlow Condensed | 600 (SemiBold) | https://raw.githubusercontent.com/google/fonts/4662aa00aa3cbe69de11428b65ead922c2ab9683/ofl/barlowcondensed/BarlowCondensed-SemiBold.ttf |
| `BarlowCondensed-Bold.ttf` | Barlow Condensed | 700 (Bold) | https://raw.githubusercontent.com/google/fonts/4662aa00aa3cbe69de11428b65ead922c2ab9683/ofl/barlowcondensed/BarlowCondensed-Bold.ttf |
| `Inter-Variable.ttf` | Inter | variable, covers 400 (Regular) and 600 (SemiBold) via `font-weight` / `font-variation-settings: "wght" N` | https://raw.githubusercontent.com/google/fonts/4662aa00aa3cbe69de11428b65ead922c2ab9683/ofl/inter/Inter%5Bopsz,wght%5D.ttf |
| `IBMPlexMono-Regular.ttf` | IBM Plex Mono | 400 (Regular) | https://raw.githubusercontent.com/google/fonts/4662aa00aa3cbe69de11428b65ead922c2ab9683/ofl/ibmplexmono/IBMPlexMono-Regular.ttf |
| `IBMPlexMono-Medium.ttf` | IBM Plex Mono | 500 (Medium) | https://raw.githubusercontent.com/google/fonts/4662aa00aa3cbe69de11428b65ead922c2ab9683/ofl/ibmplexmono/IBMPlexMono-Medium.ttf |
| `OFL-BarlowCondensed.txt` | — (licence text) | — | https://raw.githubusercontent.com/google/fonts/4662aa00aa3cbe69de11428b65ead922c2ab9683/ofl/barlowcondensed/OFL.txt |
| `OFL-Inter.txt` | — (licence text) | — | https://raw.githubusercontent.com/google/fonts/4662aa00aa3cbe69de11428b65ead922c2ab9683/ofl/inter/OFL.txt |
| `OFL-IBMPlexMono.txt` | — (licence text) | — | https://raw.githubusercontent.com/google/fonts/4662aa00aa3cbe69de11428b65ead922c2ab9683/ofl/ibmplexmono/OFL.txt |

## Why these weights

- **Barlow Condensed 400/600/700** — the condensed grotesque used for important titles and
  headline cards (chapter titles, locomotive names, place names). The three weights cover
  quiet captions (400), standard headline (600) and the rare emphatic title (700) without
  needing more.
- **Inter 400/600** (variable file, two static weights pulled from it) — the neutral
  humanist sans used for informational graphics and body/caption labels (subtitles, credit
  lines, map labels). 400 for running text, 600 for small label headers.
- **IBM Plex Mono 400/500** — the monospace used for dates, measurements, locomotive
  specifications and other technical/data labels (`No. 844 · 4-8-4 · BUILT 1944`), because a
  monospace reads as "instrument/record", not "decoration" — consistent with the restrained,
  non-stylised documentary tone of the style.

## Note on Inter

`google/fonts` ships Inter as a single variable font (`Inter[opsz,wght].ttf`, axes `opsz`
and `wght`). Rather than fetch separate static weight files, the one variable file is
vendored and the two weights used by this style (400, 600) are selected at render time via
standard CSS (`font-weight: 400` / `600`, or `font-variation-settings: "wght" 400|600`),
which Chromium (and Playwright's bundled Chromium) resolves correctly from a variable font.
