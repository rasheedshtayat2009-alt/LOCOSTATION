# Forced Alignment Module

Given a script's text and a recorded voice-over audio file reading that
exact text, this module produces precise **word-level start/end
timestamps** (in seconds) for every word in the script, so downstream
scene-timing code can sync visuals to narration exactly.

This is **true forced alignment**: the actual audio waveform is analyzed
(MFCC feature extraction + Dynamic Time Warping against the known text)
to find where each word really falls in the recording. It is **not** a
words-per-minute speed estimate.

## How it works

Implemented on top of [`aeneas`](https://github.com/readbeyond/aeneas), a
forced-alignment library that uses `espeak`/`espeak-ng` internally to
synthesize a reference phonetic signal for the given text and then
DTW-aligns it against the real audio's MFCC features. aeneas needed two
small compatibility patches to run in this environment (see
"Environment notes" below) — once patched, it runs fully offline with no
network access or model downloads required.

The pipeline runs in two passes:

1. **Sentence pass** — the script is split into sentences, and the full
   audio is aligned against the sentence list. This is fast and
   numerically robust over long audio, and becomes the intermediate
   `"sentences"` field of the output.
2. **Word pass** — for each sentence, a small padded slice of the audio
   (based on that sentence's boundaries from pass 1) is cut out with
   `ffmpeg`, and only that sentence's words are aligned against that
   short slice. Aligning within a narrow window is both faster and more
   accurate than aligning every word against the whole file, since the
   DTW search space is much smaller and alignment drift cannot
   accumulate across a long recording.

A final reconciliation pass stitches the per-sentence word timestamps
back onto the full timeline and enforces that the result is strictly
monotonic, non-overlapping, starts at/after `0.0`, and ends at/before the
real audio duration (verified with `ffprobe`, not aeneas's own estimate).

## CLI usage

```
python3 align.py --script script.txt --audio narration.wav --out alignment.json
```

Options:

| Flag       | Required | Default | Description                                                        |
|------------|----------|---------|----------------------------------------------------------------------|
| `--script` | yes      | —       | Path to the plain-text script file                                   |
| `--audio`  | yes      | —       | Path to the narration audio file (wav, mp3, or anything ffmpeg reads) |
| `--out`    | yes      | —       | Path to write the output alignment JSON                              |
| `--lang`   | no       | `eng`   | aeneas `task_language` code for the narration                        |
| `--pad`    | no       | `0.1`   | Seconds of padding around each sentence slice for the word pass      |

The script accepts **any** `script.txt` + matching audio file with no
code changes — it does not hardcode anything about the test content.

## Output format

```json
{
  "audio_file": "narration.wav",
  "script_file": "script.txt",
  "duration": 33.655238,
  "words": [
    {"word": "In", "start": 0.0, "end": 0.12},
    {"word": "the", "start": 0.12, "end": 0.24},
    "..."
  ],
  "sentences": [
    {"text": "In the spring of 1939, ... steam.", "start": 0.0, "end": 9.44},
    "..."
  ]
}
```

- `words` — one entry per word in `script.txt`, in order, non-overlapping,
  monotonically increasing. `start` of the first word is `>= 0`; `end` of
  the last word is `<= duration`. This is the primary output.
- `sentences` — the coarser, intermediate sentence-level alignment that
  the word pass is built on top of. Useful if downstream code wants
  sentence-level sync without needing word granularity.
- `duration` — the real audio duration in seconds, from `ffprobe`.
- Word boundaries are whitespace-delimited tokens with surrounding
  punctuation stripped (so word count matches `wc -w` on the script),
  but internal punctuation such as hyphens and apostrophes is kept
  (e.g. `"Electro-Motive"`, `"don't"` each count as one word).

## What has actually been tested

All of the following were run and inspected as part of building this
module (not just assumed to work):

- **Primary test fixture**: `test_fixtures/test_script.txt` (73 words,
  EMD FT 1939 demonstration tour) + `test_fixtures/test_narration.wav`,
  synthesized with:
  `espeak-ng -v en-us -s 150 -w test_narration.wav "$(cat test_script.txt)"`
  — **16-bit PCM WAV, 22050 Hz, mono**. Word count matched exactly,
  timestamps were monotonic/non-overlapping, and 6+ individual words were
  spot-checked by slicing the real audio at the reported start/end times
  (`ffmpeg -ss <start> -to <end> -i narration.wav slice.wav`) and running
  `ffmpeg -af volumedetect` on each slice to confirm it contains real
  speech energy (mean volume around -18 to -25 dB) rather than silence,
  which would indicate a misalignment.
- **Genericity test**: a second, unrelated script about Baldwin
  Locomotive Works (86 words) with its own espeak-ng narration, run
  through the exact same `align.py` with no code changes. Word count
  matched (86), output was monotonic/non-overlapping, and spot-checked
  words again showed real speech energy in their audio slices.
- **Format robustness test**: the FT test narration was transcoded with
  `ffmpeg` to a **44.1 kHz stereo MP3**, and separately to a **44.1 kHz
  stereo WAV** (decoded back from that MP3). `align.py` was run directly
  on both (it auto-transcodes non-WAV input to a mono 16-bit PCM WAV
  internally via `ffmpeg` before handing it to aeneas). Both produced the
  same 73-word count, monotonic/non-overlapping output, and word start
  times within ~0.2s of the original 22050 Hz mono WAV's alignment —
  confirming the pipeline is not narrowly tied to espeak-ng's exact raw
  output format or sample rate.

### Known limitations / not yet proven

- Only tested against **synthetic espeak-ng narration** (clear, constant
  pace, no background noise, no breathing/filler sounds, no significant
  mispronunciation vs. the script). A real human voice-over recording —
  with pauses, breaths, filler words, or places where the speaker
  deviates slightly from the exact script text — has **not** been
  tested, since no such recording was available in this environment, and
  may align less precisely. aeneas's DTW approach is generally robust to
  pacing variation, but this is an assumption, not a verified result for
  real voice.
- Timestamp spot-checks confirmed each word's slice contains genuine
  speech energy (not silence), which rules out gross misalignment, but
  this is not the same as a human-verified "the word boundary is exactly
  on the correct frame" check — true fine-grained accuracy (e.g. ±20ms)
  was not independently validated by ear, since this environment cannot
  play audio.
- Only English (`eng`/`en-us`) was tested.

## Environment notes (for anyone reinstalling `aeneas`)

`pip install aeneas` does not work out of the box in a modern (Python
3.12+, numpy 2.x) environment. Two issues were found and fixed to make
it build and run here:

1. **Build-time**: aeneas's `setup.py` imports
   `numpy.distutils.misc_util`, which was removed in numpy 2.0 (and
   depends on the stdlib `distutils` module, itself removed in Python
   3.12+). Patched `setup.py` to use `numpy.get_include()` directly
   instead (that's all `misc_util.get_numpy_include_dirs()` was being
   used for in practice). `libespeak-dev` also needed to be installed
   (`apt-get install -y espeak libespeak-dev`) so the C extension headers
   are available.
2. **Run-time**: aeneas's own `aeneas/wavfile.py` calls
   `numpy.fromstring(data, dtype=...)` in binary mode, which raises
   `ValueError` on modern numpy (binary mode was removed; `frombuffer`
   is the replacement). Patched that one call site in the installed
   package to use `numpy.frombuffer`.

After both patches, `python3 -m aeneas.diagnostics` reports `cdtw`,
`cmfcc`, and `cew` C extensions all `AVAILABLE`, and end-to-end alignment
works fully offline (no network access, no model downloads).
