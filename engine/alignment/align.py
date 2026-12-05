#!/usr/bin/env python3
"""
align.py -- Forced Alignment CLI for LOCOSTATION.

Given a script's text and a recorded voice-over audio file reading that
exact text, produce precise word-level start/end timestamps (in seconds)
for every word in the script.

This is TRUE forced alignment: the audio waveform is analyzed (via MFCC
features + Dynamic Time Warping, as implemented by the `aeneas` library)
against the known text to find where each word actually falls in the
recording. It is NOT a words-per-minute speed estimate.

Approach
--------
1. The script is split into sentences, and the FULL audio is aligned
   against the sentence list with aeneas (fast, numerically robust over
   long audio). This produces the "sentences" field of the output -- an
   intermediate, coarser alignment.
2. For each sentence, a small padded slice of the audio (using the
   sentence's aeneas-determined boundaries) is cut out with ffmpeg, and
   the words of *that* sentence are aligned against *that* slice only.
   Aligning words against a short slice (instead of the whole file) is
   both faster and more accurate, because aeneas/DTW has a much smaller
   search space and is less prone to drifting over a long recording.
   This produces the "words" field -- the main, fine-grained output.
3. The per-sentence word timestamps are offset back into the full audio's
   timeline, then a final pass enforces that the whole sequence is
   strictly monotonic and non-overlapping (clamping any millisecond-scale
   seams introduced by slicing), and that the first word starts at/after
   0.0s and the last word ends at/before the real audio duration (checked
   against ffprobe, not aeneas's own estimate).

Usage
-----
    python3 align.py --script script.txt --audio narration.wav --out alignment.json
    python3 align.py --script script.txt --audio narration.mp3 --out alignment.json --lang eng

Output JSON format
-------------------
{
  "audio_file": "...",
  "script_file": "...",
  "duration": 33.655238,
  "words": [
    {"word": "In", "start": 0.0, "end": 0.12},
    {"word": "the", "start": 0.12, "end": 0.24},
    ...
  ],
  "sentences": [
    {"text": "In the spring ... steam.", "start": 0.0, "end": 9.44},
    ...
  ]
}
"""

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def ffprobe_duration(audio_path: str) -> float:
    """Return the real duration (seconds) of an audio file via ffprobe."""
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(audio_path),
        ],
        capture_output=True, text=True, check=True,
    )
    return float(result.stdout.strip())


def ensure_wav(audio_path: Path, workdir: Path) -> Path:
    """
    aeneas (via its bundled scipy-based WAV reader) works reliably with
    PCM WAV audio. If the input is not already a WAV file, transcode it
    with ffmpeg into a 16-bit PCM mono WAV in the workdir and use that for
    alignment (timestamps are still reported against the original file's
    timeline since we transcode losslessly in terms of timing).
    """
    if audio_path.suffix.lower() == ".wav":
        return audio_path
    wav_path = workdir / "input_converted.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(audio_path),
            "-ac", "1", "-ar", "22050", "-c:a", "pcm_s16le",
            str(wav_path),
        ],
        check=True,
    )
    return wav_path


def split_sentences(text: str):
    """Split text into a list of sentence strings (punctuation kept)."""
    raw = re.findall(r"[^.!?]+[.!?]*", text)
    return [s.strip() for s in raw if s.strip()]


def tokenize_words(text: str):
    """
    Split text into words using whitespace boundaries (so word count
    matches `wc -w` / natural reading of the script), stripping leading
    and trailing punctuation from each token but keeping internal
    hyphens/apostrophes (e.g. "Electro-Motive", "don't") intact.
    """
    tokens = text.split()
    words = []
    for tok in tokens:
        cleaned = re.sub(r"^[^\w]+|[^\w]+$", "", tok, flags=re.UNICODE)
        if cleaned:
            words.append(cleaned)
    return words


def run_aeneas(audio_path: Path, fragments, out_json: Path, lang: str):
    """
    Run aeneas forced alignment of `fragments` (a list of text strings,
    one per line/fragment) against `audio_path`, writing/returning the
    resulting sync map (aeneas JSON format) with one {"begin","end"}
    per fragment, in the same order as `fragments`.
    """
    from aeneas.executetask import ExecuteTask
    from aeneas.task import Task

    plain_path = out_json.with_suffix(".txt")
    plain_path.write_text("\n".join(fragments) + "\n", encoding="utf-8")

    config_string = f"task_language={lang}|is_text_type=plain|os_task_file_format=json"
    task = Task(config_string=config_string)
    task.audio_file_path_absolute = str(audio_path)
    task.text_file_path_absolute = str(plain_path)
    task.sync_map_file_path_absolute = str(out_json)

    ExecuteTask(task).execute()
    task.output_sync_map_file()

    with open(out_json, encoding="utf-8") as f:
        data = json.load(f)

    fragments_out = data["fragments"]
    if len(fragments_out) != len(fragments):
        raise RuntimeError(
            f"aeneas returned {len(fragments_out)} fragments for "
            f"{len(fragments)} input lines -- alignment inconsistent"
        )
    return [(float(fr["begin"]), float(fr["end"])) for fr in fragments_out]


def align(script_path: Path, audio_path: Path, lang: str = "eng", pad: float = 0.1):
    text = script_path.read_text(encoding="utf-8")
    duration = ffprobe_duration(audio_path)

    sentences = split_sentences(text)
    if not sentences:
        raise ValueError("script file contains no text to align")

    with tempfile.TemporaryDirectory(prefix="locostation_align_") as tmpdir:
        tmp = Path(tmpdir)
        wav_path = ensure_wav(audio_path, tmp)

        # --- Pass 1: sentence-level alignment over the full audio -------
        sentence_bounds = run_aeneas(
            wav_path, sentences, tmp / "sentences.json", lang
        )
        sentences_out = [
            {"text": s, "start": b, "end": e}
            for s, (b, e) in zip(sentences, sentence_bounds)
        ]

        # --- Pass 2: word-level alignment within each sentence's slice --
        words_out = []
        for i, (sentence_text, (s_begin, s_end)) in enumerate(
            zip(sentences, sentence_bounds)
        ):
            words = tokenize_words(sentence_text)
            if not words:
                continue

            slice_begin = max(0.0, s_begin - pad)
            slice_end = min(duration, s_end + pad)
            slice_path = tmp / f"slice_{i:03d}.wav"
            subprocess.run(
                [
                    "ffmpeg", "-y", "-v", "error",
                    "-i", str(wav_path),
                    "-ss", str(slice_begin), "-to", str(slice_end),
                    "-c", "copy",
                    str(slice_path),
                ],
                check=True,
            )

            word_bounds = run_aeneas(
                slice_path, words, tmp / f"words_{i:03d}.json", lang
            )
            for w, (wb, we) in zip(words, word_bounds):
                words_out.append(
                    {"word": w, "start": wb + slice_begin, "end": we + slice_begin}
                )

    # --- Final reconciliation pass --------------------------------------
    # Slicing introduces small seams at sentence boundaries; enforce a
    # strictly monotonic, non-overlapping sequence and clamp to [0, duration].
    prev_end = 0.0
    for w in words_out:
        start = max(w["start"], prev_end, 0.0)
        end = max(w["end"], start)
        w["start"], w["end"] = start, end
        prev_end = end
    if words_out and words_out[-1]["end"] > duration:
        words_out[-1]["end"] = duration
        # guard against the clamp pushing end below start for the last word
        if words_out[-1]["end"] < words_out[-1]["start"]:
            words_out[-1]["end"] = words_out[-1]["start"]

    return {
        "audio_file": str(audio_path),
        "script_file": str(script_path),
        "duration": duration,
        "words": words_out,
        "sentences": sentences_out,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Forced-align a script's text to its narration audio, "
                     "producing word-level start/end timestamps."
    )
    parser.add_argument("--script", required=True, help="Path to the script text file")
    parser.add_argument("--audio", required=True, help="Path to the narration audio file")
    parser.add_argument("--out", required=True, help="Path to write the output alignment JSON")
    parser.add_argument(
        "--lang", default="eng",
        help="aeneas task_language code for the narration (default: eng)",
    )
    parser.add_argument(
        "--pad", type=float, default=0.1,
        help="Padding (seconds) around each sentence slice for the word pass (default: 0.1)",
    )
    args = parser.parse_args()

    script_path = Path(args.script)
    audio_path = Path(args.audio)
    out_path = Path(args.out)

    if not script_path.is_file():
        sys.exit(f"error: script file not found: {script_path}")
    if not audio_path.is_file():
        sys.exit(f"error: audio file not found: {audio_path}")

    result = align(script_path, audio_path, lang=args.lang, pad=args.pad)

    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Wrote {len(result['words'])} word timestamps to {out_path}")
    print(f"Audio duration: {result['duration']:.3f}s | "
          f"last word ends at: {result['words'][-1]['end']:.3f}s")


if __name__ == "__main__":
    main()
