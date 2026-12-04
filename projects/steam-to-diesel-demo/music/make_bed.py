#!/usr/bin/env python3
"""make_bed.py -- an original, restrained ambient/industrial score for the LOCOSTATION demo.

Fully procedural (numpy sine/saw synthesis), so there is no third-party music license question
for this demo: it is this project's own original material, not a stand-in for a real licensed
cue. mix.py loops/trims it to the final video's exact length, so the only thing that matters here
is a believable ~100s arc: a quiet open, a gradual lift through the diesel/engineering section,
and a soft settle at the end -- restrained industrial/ambient, no melody, no drums, matching the
style's "sound palette" (STYLE.md): low sustained tones, soft metallic ticks, no generic
"piano and strings".
"""
import numpy as np
import soundfile as sf

SR = 44100
DUR = 100.0
t = np.linspace(0, DUR, int(SR * DUR), endpoint=False)


def env_swell(center, width, t):
    return np.exp(-((t - center) ** 2) / (2 * width ** 2))


def soft_sine(freq, t, phase=0.0):
    return np.sin(2 * np.pi * freq * t + phase)


# --- base drone: two sustained low tones a fifth apart, slow amplitude "breathing" ---
base_freqs = [36.71, 55.0]  # D1, A1 -- felt more than heard, a floor under everything
breath = 0.75 + 0.25 * np.sin(2 * np.pi * (1 / 9.0) * t)  # ~9s breathing cycle
drone = sum(soft_sine(f, t) * 0.5 for f in base_freqs) * breath

# a slightly detuned second layer per channel gives width without a stereo delay trick
drone_l = drone + 0.06 * soft_sine(base_freqs[0] * 1.004, t)
drone_r = drone + 0.06 * soft_sine(base_freqs[0] * 0.996, t)

# --- rising pad: a soft upper layer that swells through the diesel/engineering mid-section ---
pad_freqs = [146.83, 220.0, 293.66]  # D3, A3, D4 -- a plain open fifth + octave, no melody
pad_env = 0.15 + 0.85 * env_swell(58.0, 26.0, t)  # centred on the diesel/engineering stretch
pad = sum(soft_sine(f, t, phase=i) * (0.12 / (i + 1)) for i, f in enumerate(pad_freqs)) * pad_env

# --- sparse soft metallic ticks: restrained, industrial, not a beat/groove ---
ticks = np.zeros_like(t)
tick_times = np.arange(3.0, DUR - 2.0, 6.5)
for tt in tick_times:
    idx = int(tt * SR)
    length = int(0.35 * SR)
    if idx + length >= len(ticks):
        continue
    tl = np.arange(length) / SR
    burst = np.sin(2 * np.pi * 880 * tl) * np.exp(-tl * 18.0)
    ticks[idx:idx + length] += burst * 0.05

left = drone_l + pad + ticks
right = drone_r + pad + ticks

# gentle fade in/out
fade_in = int(2.0 * SR)
fade_out = int(3.0 * SR)
fade = np.ones_like(t)
fade[:fade_in] = np.linspace(0, 1, fade_in)
fade[-fade_out:] = np.linspace(1, 0, fade_out)
left *= fade
right *= fade

stereo = np.stack([left, right], axis=1)
stereo = stereo / max(1e-6, np.max(np.abs(stereo))) * 0.55  # headroom; mix.py masters loudness

sf.write('bed.wav', stereo.astype(np.float32), SR)
print('wrote bed.wav', stereo.shape[0] / SR, 'seconds')
