#!/usr/bin/env python3
"""mix.py — mix narration + music bed + one-shot SFX, master to broadcast loudness,
and mux the result onto a silent video to produce the final deliverable MP4.

Usage:
  python3 mix.py --video SILENT.mp4 --out FINAL.mp4
                  [--narration NARR.wav]
                  [--music MUSIC.wav]
                  [--sfx events.json]
                  [--target-lufs -14] [--target-tp -1.0]

events.json (optional one-shot SFX): a JSON list of {"time": seconds, "file": path}.

Mixing policy:
  - If narration is present, the music bed is ducked under it (gain automation
    keyed to narration envelope — a practical stand-in for a sidechain compressor).
  - If no narration, music plays at full presence.
  - SFX are one-shot events, mixed in at their given start times, unducked.
  - Music (if given) is looped/trimmed to the video's duration.

Mastering: two-pass ffmpeg loudnorm (pass 1 measures I/TP/LRA, pass 2 applies the
linear correction using the measured values), targeting ~-14 LUFS integrated /
~-1 dBTP true peak. After mastering we re-measure the actual output file; if it is
off by more than 1.5 LU from the target, or ffmpeg flags clipping, we refuse to
hand back a final file (non-zero exit), rather than silently ship a bad mix.
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

TARGET_I_DEFAULT = -14.0
TARGET_TP_DEFAULT = -1.0
LRA_DEFAULT = 11.0


def die(msg):
    print(f"mix.py: error: {msg}", file=sys.stderr)
    sys.exit(1)


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def require_tools():
    for tool in ("ffmpeg", "ffprobe"):
        if shutil.which(tool) is None:
            die(f"{tool} not found on PATH")


def ffprobe_duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", path])
    if r.returncode != 0:
        die(f"ffprobe failed on {path}: {r.stderr.strip()}")
    try:
        return float(r.stdout.strip())
    except ValueError:
        die(f"could not read duration of {path}: {r.stdout!r}")


def has_audio_stream(path):
    r = run(["ffprobe", "-v", "error", "-select_streams", "a:0",
             "-show_entries", "stream=codec_type", "-of", "csv=p=0", path])
    return r.returncode == 0 and r.stdout.strip() != ""


def build_premix(video_dur, narration, music, sfx_events, out_wav):
    """Build the pre-mastering mix (narration + ducked/full music + SFX) as one WAV,
    padded/trimmed to video_dur seconds, using a single ffmpeg filter graph."""
    inputs = []
    filter_parts = []
    label_count = 0
    input_index = 0

    def new_label():
        nonlocal label_count
        label_count += 1
        return f"mlbl{label_count}"

    mix_labels = []

    # Narration (if present): decode, pad to length. A named pad can only be
    # consumed once in ffmpeg's filtergraph, so when music is also present we
    # asplit the narration into two copies: one feeds the final mix, the other
    # keys the sidechain compressor that ducks the music.
    narr_label = None
    narr_sidechain_key = None
    if narration:
        inputs += ["-i", narration]
        idx = input_index
        input_index += 1
        narr_decoded = new_label()
        filter_parts.append(
            f"[{idx}:a]aresample=48000,apad=whole_dur={video_dur},"
            f"atrim=0:{video_dur}[{narr_decoded}]"
        )
        if music:
            narr_label = new_label()
            narr_sidechain_key = new_label()
            filter_parts.append(f"[{narr_decoded}]asplit=2[{narr_label}][{narr_sidechain_key}]")
        else:
            narr_label = narr_decoded
        mix_labels.append(narr_label)

    # Music bed (if present): loop to cover full duration, then trim.
    music_label = None
    if music:
        inputs += ["-stream_loop", "-1", "-i", music]
        idx = input_index
        input_index += 1
        raw_label = new_label()
        filter_parts.append(
            f"[{idx}:a]aresample=48000,atrim=0:{video_dur}[{raw_label}]"
        )
        if narr_sidechain_key:
            # Duck music under narration: sidechain-style gain reduction using
            # sidechaincompress, keyed off the narration track.
            ducked_label = new_label()
            filter_parts.append(
                f"[{raw_label}][{narr_sidechain_key}]sidechaincompress="
                f"threshold=0.05:ratio=8:attack=20:release=400:makeup=1[{ducked_label}]"
            )
            music_label = ducked_label
        else:
            music_label = raw_label
        mix_labels.append(music_label)

    # SFX one-shots: each delayed to its start time then padded to full length.
    sfx_labels = []
    for ev in sfx_events:
        inputs += ["-i", ev["file"]]
        idx = input_index
        input_index += 1
        delay_ms = max(0, int(round(ev["time"] * 1000)))
        lbl = new_label()
        filter_parts.append(
            f"[{idx}:a]aresample=48000,adelay=delays={delay_ms}:all=1,"
            f"apad=whole_dur={video_dur},atrim=0:{video_dur}[{lbl}]"
        )
        sfx_labels.append(lbl)
        mix_labels.append(lbl)

    if not mix_labels:
        die("nothing to mix: provide at least one of --narration/--music/--sfx")

    if len(mix_labels) == 1:
        final_label = mix_labels[0]
    else:
        final_label = new_label()
        joined = "".join(f"[{l}]" for l in mix_labels)
        filter_parts.append(
            f"{joined}amix=inputs={len(mix_labels)}:normalize=0[{final_label}]"
        )

    filter_graph = ";".join(filter_parts)
    cmd = ["ffmpeg", "-y", "-loglevel", "error"] + inputs + [
        "-filter_complex", filter_graph,
        "-map", f"[{final_label}]",
        "-ar", "48000", out_wav,
    ]
    r = run(cmd)
    if r.returncode != 0:
        die(f"pre-mix ffmpeg failed: {r.stderr.strip()}")


def measure_loudness(path):
    """Pass 1: measure I/TP/LRA/threshold/offset via loudnorm print_format=json."""
    r = run(["ffmpeg", "-i", path, "-af",
             f"loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={LRA_DEFAULT}:print_format=json",
             "-f", "null", "-"])
    text = r.stderr
    start = text.rfind("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        die(f"could not parse loudnorm measurement pass: {text[-800:]}")
    data = json.loads(text[start:end + 1])
    for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset"):
        v = data.get(k)
        try:
            if v is None or math.isnan(float(v)) or math.isinf(float(v)):
                die(f"audio measured as silent/unmeasurable ({k}={v}); check your input levels")
        except (TypeError, ValueError):
            die(f"bad loudnorm measurement field {k}={v!r}")
    return data


def master_two_pass(in_wav, out_wav, measured):
    ln = (
        f"loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={LRA_DEFAULT}:"
        f"measured_I={measured['input_i']}:measured_TP={measured['input_tp']}:"
        f"measured_LRA={measured['input_lra']}:measured_thresh={measured['input_thresh']}:"
        f"offset={measured['target_offset']}:linear=true"
    )
    r = run(["ffmpeg", "-y", "-loglevel", "error", "-i", in_wav, "-af", ln,
             "-ar", "48000", out_wav])
    if r.returncode != 0:
        die(f"pass-2 (mastering) ffmpeg failed: {r.stderr.strip()}")


def verify_output(path, target_i, target_tp, tolerance_lu=1.5):
    """Re-measure the mastered file with ebur128 and check for clipping /
    off-target loudness. Returns (measured_I, measured_peak_dbfs)."""
    r = run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true",
             "-f", "null", "-"])
    text = r.stderr
    i_val = None
    peak_val = None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("I:") and i_val is None:
            try:
                i_val = float(line.split()[1])
            except (IndexError, ValueError):
                pass
        if line.startswith("Peak:"):
            try:
                peak_val = float(line.split()[1])
            except (IndexError, ValueError):
                pass
    # ebur128's integrated "I:" summary line appears near the end; take the last one.
    i_candidates = [float(l.split()[1]) for l in text.splitlines()
                     if l.strip().startswith("I:") and len(l.split()) > 1
                     and _is_float(l.split()[1])]
    if i_candidates:
        i_val = i_candidates[-1]
    peak_candidates = [float(l.split()[1]) for l in text.splitlines()
                        if l.strip().startswith("Peak:") and len(l.split()) > 1
                        and _is_float(l.split()[1])]
    if peak_candidates:
        peak_val = peak_candidates[-1]

    if i_val is None:
        die(f"could not verify mastered output loudness (no ebur128 reading found):\n{text[-600:]}")

    if abs(i_val - target_i) > tolerance_lu:
        die(f"mastered output measures {i_val:.2f} LUFS, off target ({target_i} LUFS) "
            f"by more than {tolerance_lu} LU — refusing to produce the final file")

    if peak_val is not None and peak_val > -0.1:
        die(f"mastered output true/sample peak measures {peak_val:.2f} dB — "
            f"this indicates clipping; refusing to produce the final file")

    return i_val, peak_val


def _is_float(s):
    try:
        float(s)
        return True
    except ValueError:
        return False


def mux_onto_video(video, mastered_wav, out_mp4):
    tmp_out = out_mp4 + ".part.mp4"
    r = run(["ffmpeg", "-y", "-loglevel", "error",
             "-i", video, "-i", mastered_wav,
             "-map", "0:v:0", "-map", "1:a:0",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
             "-shortest", "-movflags", "+faststart", tmp_out])
    if r.returncode != 0:
        try:
            os.remove(tmp_out)
        except OSError:
            pass
        die(f"final mux failed: {r.stderr.strip()}")
    if not os.path.exists(tmp_out) or os.path.getsize(tmp_out) == 0:
        die("final mux produced no output (or a zero-byte file)")
    os.replace(tmp_out, out_mp4)


def main():
    global TARGET_I, TARGET_TP
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--video", required=True, help="silent assembled video (mp4)")
    ap.add_argument("--out", required=True, help="final output mp4")
    ap.add_argument("--narration", help="narration WAV")
    ap.add_argument("--music", help="music bed WAV")
    ap.add_argument("--sfx", help="JSON file: list of {time, file} one-shot SFX events")
    ap.add_argument("--target-lufs", type=float, default=TARGET_I_DEFAULT)
    ap.add_argument("--target-tp", type=float, default=TARGET_TP_DEFAULT)
    args = ap.parse_args()

    TARGET_I = args.target_lufs
    TARGET_TP = args.target_tp

    require_tools()

    if not os.path.exists(args.video):
        die(f"video not found: {args.video}")
    for f in (args.narration, args.music):
        if f and not os.path.exists(f):
            die(f"audio file not found: {f}")

    sfx_events = []
    if args.sfx:
        if not os.path.exists(args.sfx):
            die(f"sfx events file not found: {args.sfx}")
        with open(args.sfx) as fh:
            sfx_events = json.load(fh)
        for ev in sfx_events:
            if "time" not in ev or "file" not in ev:
                die(f"bad sfx event (needs time+file): {ev}")
            if not os.path.exists(ev["file"]):
                die(f"sfx file not found: {ev['file']}")

    video_dur = ffprobe_duration(args.video)
    print(f"[mix] video duration: {video_dur:.3f}s")

    with tempfile.TemporaryDirectory(prefix="locostation-mix-") as tmpdir:
        premix_wav = os.path.join(tmpdir, "premix.wav")
        mastered_wav = os.path.join(tmpdir, "mastered.wav")

        print("[mix] building pre-mastering mix (narration/music/SFX)...")
        build_premix(video_dur, args.narration, args.music, sfx_events, premix_wav)

        print("[mix] pass 1: measuring loudness...")
        measured = measure_loudness(premix_wav)
        print(f"[mix]   measured input_i={measured['input_i']} input_tp={measured['input_tp']} "
              f"input_lra={measured['input_lra']}")

        print("[mix] pass 2: mastering to target loudness...")
        master_two_pass(premix_wav, mastered_wav, measured)

        print("[mix] verifying mastered output...")
        final_i, final_peak = verify_output(mastered_wav, TARGET_I, TARGET_TP)
        print(f"[mix]   verified: {final_i:.2f} LUFS integrated, peak {final_peak} dB")

        print(f"[mix] muxing final audio onto {args.video} -> {args.out}")
        mux_onto_video(args.video, mastered_wav, args.out)

    print(f"[mix] done: {args.out}  ({final_i:.2f} LUFS, peak {final_peak} dB)")


if __name__ == "__main__":
    main()
