#!/usr/bin/env python3
"""Rasheed History · archival film clip prep: a downloaded newsreel → the frames one footage scene plays.

    python -I tools/clipprep.py clips.json            # every clip and shot in the list
    python -I tools/clipprep.py clips.json --only eichmann

clips.json: {"<clip>": {"src": "<path to the archive file>", "crop": "w:h:x:y" (from cropdetect), "trim": 0.02, "bw": false,
                        "shots": {"<shot>": [in_s, out_s], ...}}}
"bw" (default false) forces grayscale for a source that was actually shot in black-and-white; a color source (Kodachrome film,
modern video) is kept in its real color — never colorized, never desaturated to match an unrelated house style.
Writes assets/clips/<clip>/<shot>/f0001.jpg …, the shot's own sound assets/clips/<clip>/<shot>.wav (48 kHz mono, when the film has sound),
and assets/clips/<clip>/clip.json {fps, w, h, sound, shots: {shot: {in, out, n, wav}}}.
The sound is the film's real soundtrack for exactly those seconds (rumble cut below 70 Hz, hiss lightly reduced, nothing added);
audio/mix.py lays it under the scene as the footage scene's p.sound asks ('bed' | 'full' | 'off').

What it does to the picture, and nothing more (no AI upscaling, colourising, interpolation or "restoration"):
  inverse telecine (fieldmatch + decimate) back to the original ~24 film frames per second — a 1930s–60s NTSC transfer of 24 fps
  film carries 3:2 pulldown; the field order comes from the file; crop the transfer's black edges and a small safety margin;
  square the pixels (SAR) and scale to 1080 lines with Lanczos; light temporal denoise of video noise (hqdn3d); grey; light unsharp.
"""
import argparse, json, os, subprocess, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def probe(src):
    o = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=field_order,sample_aspect_ratio', '-of', 'json', src],
                       capture_output=True, text=True, check=True)
    s = json.loads(o.stdout)['streams'][0]; fo = s.get('field_order', 'tt'); sar = s.get('sample_aspect_ratio', '1:1')
    a, b = (int(v) for v in sar.split(':')) if ':' in sar and sar != '0:1' else (1, 1)
    return ('bff' if fo in ('bb', 'bt') else 'tff'), a / b


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(); ap.add_argument('list'); ap.add_argument('--only'); ap.add_argument('--q', default='3'); a = ap.parse_args()
    L = json.load(open(a.list, encoding='utf-8'))
    for name, c in L.items():
        if a.only and name != a.only: continue
        src = c['src'] if os.path.isabs(c['src']) else os.path.join(os.path.dirname(os.path.abspath(a.list)), c['src'])
        order, sar = probe(src); has_audio = bool(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout.strip()); cw, ch, cx, cy = (int(v) for v in c['crop'].split(':')); t = c.get('trim', .02)
        mx, my = round(cw * t), round(ch * t); cw, ch, cx, cy = cw - 2 * mx, ch - 2 * my, cx + mx, cy + my
        H = 1080; Wd = round(cw * sar / ch * H / 2) * 2
        gray = ',format=gray' if c.get('bw') else ''                       # only for sources that were actually shot in B&W;
        vf = (f"fieldmatch=order={order}:combmatch=full,yadif=deint=interlaced,decimate,"             # real color film/video stays color
              f"crop={cw}:{ch}:{cx}:{cy},scale={Wd}:{H}:flags=lanczos,setsar=1,hqdn3d=1.2:1.2:4:4{gray},unsharp=5:5:0.35:5:5:0")
        out = os.path.join(HERE, 'assets', 'clips', name); os.makedirs(out, exist_ok=True)
        meta = {'fps': 24000 / 1001, 'w': Wd, 'h': H, 'src': c['src'], 'page': c.get('page'), 'sound': has_audio, 'shots': {}}
        for shot, (i0, i1) in c['shots'].items():
            d = os.path.join(out, shot); os.makedirs(d, exist_ok=True)
            for f in os.listdir(d): os.remove(os.path.join(d, f))
            pre = max(0, i0 - 2)                     # start a little early so field matching has context, then drop the lead-in
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{pre:.3f}', '-i', src, '-t', f'{i1 - pre + .2:.3f}', '-an',
                            '-vf', vf + f",trim=start={i0 - pre:.3f}:end={i1 - pre:.3f},setpts=PTS-STARTPTS", '-q:v', a.q, os.path.join(d, 'f%04d.jpg')], check=True)
            n = len([f for f in os.listdir(d) if f.endswith('.jpg')]); meta['shots'][shot] = {'in': i0, 'out': i1, 'n': n}
            if has_audio:                            # the same seconds of the real soundtrack (IVTC keeps real time, so frame k ↔ i0 + k/fps)
                w = os.path.join(out, shot + '.wav')
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{i0:.3f}', '-i', src, '-t', f'{i1 - i0:.3f}', '-vn', '-ac', '1', '-ar', '48000',
                                '-af', 'highpass=f=70,lowpass=f=9500,afftdn=nf=-28', w], check=True)
                meta['shots'][shot]['wav'] = shot + '.wav'
            print(f'{name}/{shot}: {i0:.2f}–{i1:.2f} s → {n} frames ({n / (i1 - i0):.2f} fps) {Wd}x{H}', flush=True)
        json.dump(meta, open(os.path.join(out, 'clip.json'), 'w', encoding='utf-8'), indent=1)


if __name__ == '__main__':
    main()
