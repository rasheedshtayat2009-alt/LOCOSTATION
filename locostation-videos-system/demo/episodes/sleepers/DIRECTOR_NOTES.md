# "Sleepers: The Second Life" — director's cut plan

Voice-over: `audio/vo.mp3`, 79.07s. Cut points below come from forced word-level timing
(`assets/raw/transcript.json`, faster-whisper `small.en`) checked against the natural pauses in the actual
recording (`ffmpeg silencedetect`), not guessed from the text alone. This is a trial build (per the user's own
"تجربة" framing) — eleven scenes, all reusing existing generic engine scene types (`chapter`, `photograph`,
`document`). No new scene module needed; this episode is the first real test that the generic engine (built for
the demo's steam-era material) also carries a completely unrelated modern-infrastructure topic.

| # | t0–t1 | type | VO | needs |
|---|---|---|---|---|
| S1 | 0.00–11.70 | photograph | "Somewhere in Britain this weekend... of tar." | UK raised veg bed built from reused railway sleepers, allotment/garden setting, texture visible |
| S2 | 11.70–16.18 | photograph | "They bought it from a garden centre for the price of a few pints." | stacked reclaimed sleepers for sale, garden centre/timber yard |
| S3 | 16.18–22.96 | document | "What they are holding is... hazardous waste." | real UK/EU hazardous-waste classification doc for creosote-treated wood (EA position statement / EWC code 17 02 04*) |
| S4 | 22.96–30.00 | photograph | "It is also... runner beans." | runner beans growing in a sleeper-edged bed |
| S5 | 30.00–34.06 | chapter | "That contradiction is the starting point for this film." | title card, dimmed track/sleeper still behind it |
| S6 | 34.06–44.38 | footage or photograph | "Every year... ballast beneath." | real footage (or, if none licensed, a still) of UK track sleeper renewal/removal |
| S7 | 44.38–46.86 | photograph | "Some are concrete." | concrete sleeper close-up/stack |
| S8 | 46.86–56.46 | photograph | "Some are wood, soaked... industrial history." | creosote-soaked wood sleeper close-up, or historical creosote-works photo |
| S9 | 56.46–64.00 | photograph | "A small but growing number... recycled again." | recycled-plastic composite sleeper |
| S10 | 64.00–68.04 | photograph | "All of them, eventually, come out." | reclamation yard / stockpile of removed sleepers |
| S11 | 68.04–79.07 | chapter | "The question this film answers is simple... second lives?" | closing title card posing the question |

Transitions: dissolve ~0.8s at S4→S5, S5→S6, S10→S11 (the three real tonal pivots); hard cuts elsewhere, matching
the VO's own hard pauses.

Asset sourcing (targeted to this script, per the standing rule — verified, licensed, personally inspected before
use, nothing else): see `assets/raw/SOURCES.md` once research completes. Preferred sources for UK-specific
material: Geograph Britain and Ireland (CC-BY-SA, UK garden/allotment/infrastructure photos), Wikimedia Commons,
Internet Archive, UK government / Environment Agency published guidance for the hazardous-waste document. `film.json`
is written only once real manifest IDs exist for every scene above — no placeholder IDs are committed.
