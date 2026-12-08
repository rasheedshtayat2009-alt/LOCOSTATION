#!/usr/bin/env python3
# LOCOSTATION · clipprep.py — turn a licensed source clip into a JPEG frame sequence footage.js can scrub.
# The archive.org "passenger_train" master tops out at 640x480 (no higher-resolution file exists for this item —
# see SOURCES.md and the milestone limitations report). To present it full-screen at 16:9 without inventing detail,
# this: (1) center-crops to 16:9 (keeps full width, trims top/bottom), (2) Lanczos-upscales 2x so the on-screen
# upscale at render time stays modest and documented, never pretending to be native resolution. Each shot gets its
# own folder of f0001.jpg... frames plus a clip.json describing fps and per-shot frame counts.
import json, subprocess, sys
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / 'assets' / 'raw' / 'footage'
OUT = Path(__file__).resolve().parents[1] / 'assets' / 'clips'
FPS = 24

CLIPS = {
    'streamliner_approach': {'src': 'streamliner_approach_1940.mp4'},
    'level_crossing': {'src': 'level_crossing_1940.mp4'},
    'steam_harpers_ferry': {'src': 'steam_countryside_harpers_ferry_1940.mp4'},
}

def prep_clip(clip_id, src_name):
    src = RAW / src_name
    shot_dir = OUT / clip_id / 'a'
    shot_dir.mkdir(parents=True, exist_ok=True)
    vf = 'crop=iw:iw*9/16:0:(ih-iw*9/16)/2,scale=iw*2:ih*2:flags=lanczos,fps=' + str(FPS)
    cmd = ['ffmpeg', '-y', '-i', str(src), '-vf', vf, '-q:v', '3', str(shot_dir / 'f%04d.jpg')]
    print(' '.join(cmd))
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    n = len(list(shot_dir.glob('f*.jpg')))
    # frames are numbered from 1 already (ffmpeg -start_number default 1)
    probe = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                             'stream=width,height', '-of', 'csv=p=0', str(shot_dir / 'f0001.jpg')],
                            capture_output=True, text=True, check=True)
    w, h = probe.stdout.strip().split(',')
    return n, int(w), int(h)

if __name__ == '__main__':
    manifest = {}
    for clip_id, cfg in CLIPS.items():
        n, w, h = prep_clip(clip_id, cfg['src'])
        manifest[clip_id] = {'fps': FPS, 'w': w, 'h': h, 'shots': {'a': {'n': n}}}
        (OUT / clip_id / 'clip.json').write_text(json.dumps({'fps': FPS, 'w': w, 'h': h, 'shots': {'a': {'n': n}}}, indent=2))
        print(f'{clip_id}: {n} frames at {w}x{h}')
    (OUT / 'clipprep_report.json').write_text(json.dumps(manifest, indent=2))
