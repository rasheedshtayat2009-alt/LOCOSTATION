#!/usr/bin/env python3
"""make_bed.py -- an original, restrained industrial/ambient score for this acceptance-test
documentary (Big Boy #4014). Fully procedural (numpy sine synthesis): this project's own
original material, not a stand-in for a real licensed cue, so there is no third-party music
license question. mix.py trims/loops it to the final video's exact length.

Arc follows the script's own narrative shape (331.4s of narration):
  0-40s    quiet open (2019 return to steam) -- low drone only
  40-170s  slow build through the 1940s engineering/construction/mechanics section
  170-230s dip for the dieselization/retirement/museum section (reflective, sparser)
  230-300s swell for the Cheyenne restoration + return to service
  300-332s soft settle for the closing reflection
No melody, no drums -- restrained industrial/ambient, matching the style's sound palette.
"""
import numpy as np
import soundfile as sf

SR = 44100
DUR = 335.0
t = np.linspace(0, DUR, int(SR * DUR), endpoint=False)


def env_swell(center, width, t):
    return np.exp(-((t - center) ** 2) / (2 * width ** 2))


def soft_sine(freq, t, phase=0.0):
    return np.sin(2 * np.pi * freq * t + phase)


base_freqs = [36.71, 55.0]  # D1, A1
breath = 0.75 + 0.25 * np.sin(2 * np.pi * (1 / 11.0) * t)
drone = sum(soft_sine(f, t) * 0.5 for f in base_freqs) * breath

drone_l = drone + 0.06 * soft_sine(base_freqs[0] * 1.004, t)
drone_r = drone + 0.06 * soft_sine(base_freqs[0] * 0.996, t)

pad_freqs = [146.83, 220.0, 293.66]  # D3, A3, D4

# Two swells: the long 1940s engineering build, and the restoration/return-to-service build.
pad_env = (0.65 * env_swell(105.0, 55.0, t) + 1.0 * env_swell(265.0, 35.0, t))
pad_env = np.clip(pad_env, 0.0, 1.0)
pad = sum(soft_sine(f, t, phase=i) * (0.12 / (i + 1)) for i, f in enumerate(pad_freqs)) * pad_env

# dip through the dieselization/retirement/museum section (170-230s): thin the drone itself
dip = 1.0 - 0.35 * env_swell(200.0, 28.0, t)
drone_l *= dip
drone_r *= dip

ticks = np.zeros_like(t)
tick_times = np.arange(5.0, DUR - 4.0, 7.0)
for tt in tick_times:
    idx = int(tt * SR)
    length = int(0.35 * SR)
    if idx + length >= len(ticks):
        continue
    tl = np.arange(length) / SR
    burst = np.sin(2 * np.pi * 880 * tl) * np.exp(-tl * 18.0)
    ticks[idx:idx + length] += burst * 0.045

left = drone_l + pad + ticks
right = drone_r + pad + ticks

fade_in = int(2.5 * SR)
fade_out = int(4.0 * SR)
fade = np.ones_like(t)
fade[:fade_in] = np.linspace(0, 1, fade_in)
fade[-fade_out:] = np.linspace(1, 0, fade_out)
left *= fade
right *= fade

stereo = np.stack([left, right], axis=1)
stereo = stereo / max(1e-6, np.max(np.abs(stereo))) * 0.55

sf.write('bed.wav', stereo.astype(np.float32), SR)
print('wrote bed.wav', stereo.shape[0] / SR, 'seconds')
