#!/bin/sh
# RASHEED HISTORY VIDEOS SYSTEM · full build of a film made with this style.  sh build.sh [--fast]   (run from anywhere)
#   gates (stop the build): asset/licence validation · fact coverage · frame QC
#   advisory (printed, never stops): readcheck reading times — narration-doubled labels may sit under the library's 15 cps + 1.5 s rule
#   then: score + foley + film sound + narration mix (soundcheck gate) → video (24 fps) → subtitles → mux at −14 LUFS / −1 dBTP, film grain 0 (grain is drawn by the page)
# Narration must already exist (core/tts → audio/vo, then asr_check). Re-run tools/mapbake.py after changing a map view.
set -e
D=$(cd "$(dirname "$0")" && pwd)
# Portable copy (style/demo, ~/lemo-my-styles/…): never write into the source folder. With OUT set — or by default in a copy
# marked .portable — the source is copied to $OUT/work and built there; the film lands in $OUT/work/out/.
[ -f "$D/.portable" ] && [ -z "${OUT:-}" ] && OUT="$HOME/rasheed-history-build"
if [ -n "${OUT:-}" ]; then WK="$OUT/work"; rm -rf "$WK"; mkdir -p "$WK"; cp -r "$D/." "$WK/"; rm -f "$WK/.portable"; rm -rf "$WK/out"; OUT= exec sh "$WK/build.sh" "$@"; fi
LIB=${LIB:-"$(cd "$D/../lib/lemo-opuscar" && pwd)"}; export LIB
if [ -x "$LIB/.venv/Scripts/python.exe" ]; then PY="$LIB/.venv/Scripts/python.exe -I"; elif [ -x "$LIB/.venv/bin/python" ]; then PY="$LIB/.venv/bin/python -I"; else PY="python3 -I"; fi
W=${WORKERS:-6}; [ "$1" = "--fast" ] && STEP=0.5 || STEP=0.25
cd "$LIB"
echo "── gates"
$PY "$D/tools/validate_assets.py"
$PY "$D/tools/factcheck.py"
$PY "$D/tools/mapsay.py" --edit "$D/edit.json"          # every map mark lands on the word that names it; a city is never marked as its state
$PY "$D/tools/timeline.py"
( cd "$D" && $PY tools/mapbake.py )                     # atlas maps (real data in ~/rasheed-history-data; tools/getdata.py once)
$PY "$D/tools/mapsay.py" --edit "$D/edit.json"          # again, now that the baked label sheets say which spoken names the map can show
node core/render/events.mjs "$D"
node "$D/tools/qc.mjs" "$D" --step $STEP
echo "── readcheck (advisory)"
node core/render/readcheck.mjs "$D" | grep -E "^BAD|never fully" || true
echo "── audio"
$PY "$D/audio/mix.py" --stems                          # score + foley + archive-film sound + narration, written from the edit
$PY "$D/tools/soundcheck.py" "$D"                       # gate: nothing competes with the voice; real film sound heard; levels.png
echo "── picture"
node core/render/video.mjs "$D" --fps 24 --workers $W --out "$D/out/video.mp4"
$PY core/render/srt.py "$D/audio/cues.json" "$D/out/film.srt"
echo "── mux"
sh core/render/mux.sh "$D/out/video.mp4" "$D/out/mix.wav" "$D/out/film.mp4" 24 0
echo "done → $D/out/film.mp4 + film.srt"
