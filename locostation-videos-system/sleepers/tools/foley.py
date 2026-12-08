#!/usr/bin/env python3
"""LOCOSTATION · foley library: one synthesised sound per page event kind (events.json → {t, k, dur?}).

Every sound here is made from filtered noise and sine partials (no samples, nothing to license). The rule is that a sound must be
motivated by something on screen: paper moves → paper, a marker draws → felt tip, a pin goes in → pin, a wireless line is keyed →
the tone, a wheel crosses a rail joint → wheel_clack, a locomotive's data plate settles → steam or diesel. Transitions are mostly
silent on purpose; only the montage band gets a short air movement. No stingers, no risers.

    from tools.foley import place, ambience
    place(fx, events, sr)        # adds every event's sound to a stereo float32 buffer
    ambience(kind, dur)          # 'room' | 'sea' | 'court' | 'yard' | 'workshop' → mono bed
"""
import os, sys
import numpy as np

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.environ.get('LIB') or os.path.join(os.path.dirname(D), 'lib', 'lemo-opuscar')
if LIB not in sys.path: sys.path.insert(0, LIB)
from core.audio.sfx import SR, add, bp, hp, lp, noise, env_exp, t_, norm, brown, whoosh, thump, clack, rumble

R = np.random.default_rng(11)


def _ramp(x, a=.004, b=.02):
    n, na, nb = len(x), int(a * SR), int(b * SR)
    if na: x[:na] *= np.linspace(0, 1, na)
    if nb: x[-nb:] *= np.linspace(1, 0, nb)
    return x


def paper(v=1.0, d=.38):
    """Sheet handled and set down: a few crinkle grains over a soft slide."""
    n = int(d * SR); out = bp(noise(d), 500, 3500) * np.sin(np.pi * t_(d) / d) ** 2 * .25
    for _ in range(5):
        g = R.uniform(.02, .05); s = int(R.uniform(0, d - g) * SR); x = bp(noise(g), 1500, 7000) * env_exp(g, g / 3) * R.uniform(.4, 1)
        x = x[:len(out) - s]; out[s:s + len(x)] += x
    return _ramp(norm(out) * v)


def paperdrop(v=1.0):
    d = .3; body = lp(noise(d), 260) * env_exp(d, .03) * 1.6
    return _ramp(norm(body + np.pad(paper(.6, .22), (0, int(d * SR) - int(.22 * SR)))[:len(body)]) * v)


def marker(v=1.0, d=.55):
    """Felt tip drawn across paper: dry band noise with slow stroke modulation."""
    tt = t_(d); am = .55 + .45 * np.sin(2 * np.pi * 3.2 * tt + 1) ** 2
    return _ramp(norm(bp(noise(d), 1800, 5200) * am * np.sin(np.pi * tt / d) ** .6) * v, .01, .05)


def pen(v=1.0, d=.4):
    """Pen or pencil line: fine scratch with fast grain."""
    tt = t_(d); am = .5 + .5 * np.abs(np.sin(2 * np.pi * 11 * tt))
    return _ramp(norm(bp(noise(d), 3000, 9000) * am * np.sin(np.pi * tt / d) ** .5) * v, .005, .04)


def tick(v=1.0, f=1900):
    """Small wooden tick (a chip, a pin, a date landing on the axis)."""
    d = .045; tt = t_(d)
    return _ramp(norm(hp(noise(d), 1500) * env_exp(d, .003) + np.sin(2 * np.pi * f * tt) * env_exp(d, .006) * .5) * v, 0, .005)


def pin(v=1.0):
    d = .08; tt = t_(d)
    return norm(hp(noise(d), 2500) * env_exp(d, .004) + np.sin(2 * np.pi * 3100 * tt) * env_exp(d, .012) * .25 + lp(noise(d), 300) * env_exp(d, .01) * .6) * v


def key(v=1.0):
    """One typewriter key: type-bar strike (metal) + platen thud."""
    d = .07; tt = t_(d); f = R.uniform(2300, 2900)
    s = hp(noise(d), 1200) * env_exp(d, .005) + np.sin(2 * np.pi * f * tt) * env_exp(d, .008) * .3 + lp(noise(d), 220) * env_exp(d, .012) * 1.2
    return norm(s) * v


def typing(d, v=1.0, cps=10.5):
    out = np.zeros(int((d + .1) * SR)); t = 0.0
    while t < d:
        k = key(R.uniform(.6, 1.0)); s = int(t * SR); out[s:s + len(k)] += k[:len(out) - s]
        t += R.uniform(.7, 1.4) / cps
    return out * v


def shutter(v=1.0):
    """Mechanical shutter (a photograph cut onto the screen)."""
    d = .09; a = hp(noise(d), 2000) * env_exp(d, .006)
    b = np.pad(hp(noise(.05), 1500) * env_exp(.05, .005), (int(.045 * SR), 0))[:len(a)]
    return norm(a + b * .8) * v


def tone(d, v=1.0, f=780):
    """Spark-gap wireless as heard on a receiver: a slightly buzzy tone, keyed (5 ms edges)."""
    tt = t_(max(d, .02)); s = np.sin(2 * np.pi * f * tt) + .18 * np.sin(2 * np.pi * 2 * f * tt) + .05 * bp(noise(len(tt) / SR), 600, 3000)
    return _ramp(s * .5 * v, .005, .006)


def lens(v=1.0):
    """Glass loupe set on paper: soft knock with a short glassy ring."""
    d = .5; tt = t_(d)
    ring = sum(np.sin(2 * np.pi * f * tt) * env_exp(d, tau) * a for f, tau, a in [(2630, .09, .25), (4170, .05, .12)])
    return norm(lp(noise(d), 500) * env_exp(d, .015) * 1.2 + ring) * v


def clockwork(d, v=1.0):
    """Wall-clock escapement under the jury clock: alternating tick/tock at 2 Hz, quiet."""
    out = np.zeros(int((d + .1) * SR))
    for i, t in enumerate(np.arange(0, d, .5)):
        k = tick(1, 1500 if i % 2 else 1250); s = int(t * SR); out[s:s + len(k)] += k[:len(out) - s] * (.8 if i % 2 else 1)
    return out * v


def low(v=1.0, f=48, d=1.6):
    """Felt, not heard: a deep body under a decisive moment (verdict, chapter, end card)."""
    tt = t_(d); fr = f * (1 + .25 * np.exp(-tt / .06))
    return _ramp(np.sin(2 * np.pi * np.cumsum(fr) / SR) * env_exp(d, .45) * v, .003, .2)


def thread(v=1.0, f=210):
    """String pulled taut between two pins: a short plucked tone with a fibre scrape."""
    d = .6; tt = t_(d)
    s = sum(np.sin(2 * np.pi * f * h * tt) * env_exp(d, .18 / h) / h for h in (1, 2, 3, 4.1))
    return _ramp(norm(s + bp(noise(d), 2000, 6000) * env_exp(d, .05) * .6) * v, .002, .05)


def projector(d, v=1.0):
    """16 mm projector running: the claw's 24 Hz flutter over a soft motor hum, faded in and out."""
    n = int(d * SR); tt = np.arange(n) / SR
    claw = bp(noise(d), 900, 4200)[:n] * (.55 + .45 * np.sign(np.sin(2 * np.pi * 24 * tt))) * .35
    hum = (np.sin(2 * np.pi * 96 * tt) * .25 + np.sin(2 * np.pi * 192 * tt) * .08) * .2
    x = claw + hum; f = min(n // 3, int(.6 * SR)); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
    return norm(x) * v


def air(d=.35, v=1.0):
    return whoosh(d, v) * .6


def wheel_clack(v=1.0):
    """A wheelset crossing a rail joint: two close metal clacks, duller and lower than a dropped brick."""
    a, b = clack(.55, v), clack(.5, v * .85)
    out = np.zeros(len(a) + int(.09 * SR))
    out[:len(a)] += a; s = int(.085 * SR); out[s:s + len(b)] += b[:len(out) - s]
    return norm(lp(out, 2600))


def steam(d=.6, v=1.0):
    """A steam chuff at the cylinder exhaust: a sharp band-passed burst over a short low thump."""
    tt = t_(d); burst = bp(noise(d), 180, 2600) * env_exp(d, d * .22)
    body = lp(noise(d), 220) * env_exp(d, d * .3) * 1.3
    return norm(burst + body) * v


def diesel(d=1.2, v=1.0):
    """A diesel engine idling under load: a low drone with a steady grit, swelling in and settling."""
    n = int(d * SR); e = np.minimum(1, t_(d) / .3) * np.minimum(1, (d - t_(d) + .3) / .5)
    return norm(rumble(d, 1.0) + hp(noise(d), 900)[:n] * .05) * e * v


def brake(d=.7, v=1.0):
    """Air brakes applied: a hiss release with a thin rising squeal that falls away."""
    tt = t_(d); hiss = hp(noise(d), 2200) * env_exp(d, d * .55)
    f = 2600 + 900 * np.sin(np.pi * tt / d); squeal = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / d) ** 1.4 * .12
    return norm(hiss + squeal) * v


def points(v=1.0):
    """A set of points thrown: a heavier mechanical clunk than a desk pin, metal into metal."""
    return norm(clack(.4, 1.0) * 1.1 + thump(.5, 60)[:int(.09 * SR)]) * v


def horn(d=1.0, v=1.0, f=185):
    """A diesel horn or steam whistle: one or two sustained partials, soft attack and release, no key edges."""
    tt = t_(d); e = np.minimum(1, tt / .08) * np.minimum(1, (d - tt) / .15)
    return norm((np.sin(2 * np.pi * f * tt) + .5 * np.sin(2 * np.pi * f * 1.5 * tt)) * e) * v


def bell(v=1.0):
    """A level-crossing bell: a bright, fast-decaying metallic ring (two inharmonic partials)."""
    d = .5; tt = t_(d)
    return norm(sum(np.sin(2 * np.pi * f * tt) * env_exp(d, tau) * a for f, tau, a in [(1480, .22, .6), (2960, .11, .3)])) * v


def sound(e):
    """Event → (mono signal, gain, pan). Returns None for events that stay silent."""
    k, d = e['k'], e.get('dur') or 0
    pan = float(R.uniform(-.25, .25))
    if k == 'paper': return paper(), .5, pan
    if k == 'paperdrop': return paperdrop(), .55, pan
    if k == 'marker': return marker(), .32, pan
    if k in ('pen', 'draw'): return pen(d=min(max(d, .4), 1.4)), .22, pan
    if k == 'route': return pen(d=min(max(d * .5, .8), 2.2)), .14, pan
    if k == 'tick': return tick(), .3, pan
    if k == 'pin': return pin(), .35, pan
    if k == 'type': return typing(max(d, .3)), .26, .15
    if k == 'cut': return shutter(), .35, pan
    if k == 'freeze': return shutter(), .3, 0                     # archive film freezes into a print
    if k == 'filmcut': return None                                 # cuts inside real film: the film's own sound carries them
    if k == 'projector': return projector(d or 4), .07, .1         # a gate scene with no sound of its own: a faint projector run
    if k == 'place': return marker(.6, .16), .16, pan              # a felt-tip dot as a place is marked on a map
    if k == 'band': return low(.9, 55, .9), .4, 0
    if k in ('morse', 'signal'): return tone(d or .08), .12, .2
    if k == 'lens': return lens(), .4, pan
    if k == 'clock': return clockwork(d or 3), .17, -.1
    if k == 'verdict': return low(1.0, 44, 2.2), .55, 0
    if k == 'chapter': return low(.8, 50, 1.6), .35, 0
    if k == 'thread': return thread(.8, float(R.uniform(190, 240))), .2, pan
    if k == 'thread_red': return thread(1.0, 150), .3, pan
    if k == 'end': return low(.8, 46, 2.0), .4, 0
    if k == 'trans:band': return air(.35), .18, 0
    if k == 'wheel': return wheel_clack(), .22, pan             # a wheelset over a rail joint, or a diagram's wheel beat
    if k == 'steam': return steam(min(max(d or .6, .3), 1.4)), .3, pan
    if k == 'diesel': return diesel(min(max(d or 1.2, .6), 3.0)), .22, pan
    if k == 'brake': return brake(min(max(d or .7, .4), 1.6)), .26, pan
    if k == 'points': return points(), .3, pan
    if k == 'horn': return horn(min(max(d or 1.0, .4), 2.5)), .24, pan * .5
    if k == 'bell': return bell(), .22, pan
    return None   # trans:cut / dip / focus / dissolve / mask / iris / flash: silence is the transition


def place(buf, events, gain=1.0):
    for e in events:
        s = sound(e)
        if s is None: continue
        x, g, p = s; add(buf, x.astype(np.float32), float(e['t']), g * gain, p)


def ambience(kind, d):
    """Beds. room: near-silent room tone. sea: slow swell of low surf + hiss (map crossings). court: a larger, duller room.
    yard: a railway yard at a distance, a low rumble with the faintest metal grit. workshop: a running shed's steady hum."""
    n = int(d * SR); tt = np.arange(n) / SR
    if kind == 'sea':
        sw = .55 + .45 * np.sin(2 * np.pi * .11 * tt) * np.sin(2 * np.pi * .043 * tt + 1)
        return (lp(brown(d), 520)[:n] * 1.2 + hp(noise(d), 2500)[:n] * .006) * sw
    if kind == 'court':
        return lp(brown(d), 220)[:n] * 1.1
    if kind == 'yard':
        return lp(brown(d), 160)[:n] * 1.3 + hp(noise(d), 3200)[:n] * .004
    if kind == 'workshop':
        return lp(brown(d), 340)[:n] * 1.15
    return lp(brown(d), 380)[:n]
