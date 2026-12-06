"""Ward launch score: 90 seconds, 48 kHz stereo.

Ten scenes, ten sections. A restrained A-minor pulse that strips back for the
flat-file and text-card beats, then rebuilds around the Ward guard and traces.
No samples, no network.
"""

import math
import wave

import numpy as np

SR = 48_000
DUR = 90.0
N = int(SR * DUR)
rng = np.random.default_rng(11)


def tvec(dur):
    return np.arange(int(SR * dur)) / SR


def pan_gains(pan):
    pan = max(-1.0, min(1.0, pan))
    left = math.sqrt((1.0 - pan) * 0.5)
    right = math.sqrt((1.0 + pan) * 0.5)
    return left, right


def add(buf, sig, start, pan=0.0, gain=1.0):
    i = int(start * SR)
    if i >= N:
        return
    sig = sig[: N - i]
    l, r = pan_gains(pan)
    buf[i : i + len(sig), 0] += sig * gain * l
    buf[i : i + len(sig), 1] += sig * gain * r


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def pad_note(freq, dur, amp, attack=0.7, release=1.0, pan=0.0):
    tt = tvec(dur)
    env = smoothstep(tt / attack) * smoothstep((dur - tt) / release)
    detune = 1.003
    w = (
        0.62 * np.sin(2 * np.pi * freq * tt)
        + 0.26 * np.sin(2 * np.pi * freq * detune * tt + 0.7)
        + 0.12 * np.sin(2 * np.pi * freq * 2.0 * tt + 0.2)
        + 0.05 * np.sin(2 * np.pi * freq * 3.0 * tt + 1.1)
    )
    return w * env * amp


def bass_note(freq, dur, amp, pan=0.0):
    tt = tvec(dur)
    env = smoothstep(tt / 0.06) * smoothstep((dur - tt) / 0.42)
    w = np.sin(2 * np.pi * freq * tt) + 0.16 * np.sin(2 * np.pi * freq * 2 * tt)
    return w * env * amp


def pluck(freq, dur, amp, pan=0.0, bright=0.28):
    tt = tvec(dur)
    env = (1.0 - np.exp(-tt / 0.003)) * np.exp(-tt / 0.16)
    w = (
        np.sin(2 * np.pi * freq * tt)
        + bright * np.sin(2 * np.pi * freq * 2.0 * tt + 0.5)
        + 0.08 * np.sin(2 * np.pi * freq * 3.0 * tt + 1.2)
    )
    return w * env * amp


def kick(dur=0.45, amp=0.5):
    tt = tvec(dur)
    freq = 44 + 62 * np.exp(-tt / 0.045)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    env = np.exp(-tt / 0.19)
    body = np.sin(phase) * env
    click = rng.normal(0, 1, len(tt)) * np.exp(-tt / 0.008) * 0.06
    return (body + click) * amp


def hat(dur=0.07, amp=0.06):
    tt = tvec(dur)
    noise = rng.normal(0, 1, len(tt))
    noise = np.diff(np.concatenate([[0.0], noise]))
    return noise * np.exp(-tt / 0.022) * amp


def impact(dur=0.9, amp=0.55, low=52.0):
    tt = tvec(dur)
    freq = low * (0.72 + 0.55 * np.exp(-tt / 0.06))
    phase = 2 * np.pi * np.cumsum(freq) / SR
    body = np.sin(phase) * np.exp(-tt / 0.34)
    noise = rng.normal(0, 1, len(tt))
    kernel = np.ones(90) / 90.0
    noise = np.convolve(noise, kernel, mode="same")
    noise = noise * np.exp(-tt / 0.18) * 0.18
    return (body + noise) * amp


def whoosh(dur=0.55, amp=0.22, rise=True):
    tt = tvec(dur)
    noise = rng.normal(0, 1, len(tt))
    kernel = np.ones(140) / 140.0
    noise = np.convolve(noise, kernel, mode="same")
    if rise:
        env = np.sin(np.pi * np.clip(tt / dur, 0, 1)) ** 1.6
        env *= np.clip(tt / dur, 0, 1) ** 0.5
    else:
        env = np.sin(np.pi * np.clip(tt / dur, 0, 1)) ** 1.2
        env *= np.clip((dur - tt) / dur, 0, 1) ** 0.5
    return noise * env * amp


def riser(dur=1.3, amp=0.16):
    tt = tvec(dur)
    noise = rng.normal(0, 1, len(tt))
    kernel = np.ones(60) / 60.0
    noise = np.convolve(noise, kernel, mode="same")
    sweep = np.sin(2 * np.pi * (180 + 780 * (tt / dur) ** 1.8) * tt)
    env = np.clip(tt / dur, 0, 1) ** 2.1
    return (noise * 0.55 + sweep * 0.12) * env * amp


def chime(freq, dur=1.8, amp=0.2):
    tt = tvec(dur)
    env = (1.0 - np.exp(-tt / 0.006)) * np.exp(-tt / 0.75)
    w = (
        np.sin(2 * np.pi * freq * tt)
        + 0.36 * np.sin(2 * np.pi * freq * 2.01 * tt)
        + 0.16 * np.sin(2 * np.pi * freq * 3.02 * tt)
        + 0.07 * np.sin(2 * np.pi * freq * 4.97 * tt)
    )
    return w * env * amp


def tick(dur=0.055, amp=0.08):
    tt = tvec(dur)
    noise = rng.normal(0, 1, len(tt))
    noise = np.diff(np.concatenate([[0.0], noise]))
    return noise * np.exp(-tt / 0.012) * amp


def ping_pong(sig, delay=0.375, feedback=0.26, wet=0.14):
    out = np.zeros((len(sig) + int(delay * SR) * 4, 2))
    for i in range(4):
        start = int(i * delay * SR)
        gain = (feedback ** i) * wet
        pan = -0.55 if i % 2 == 0 else 0.55
        l, r = pan_gains(pan)
        out[start : start + len(sig), 0] += sig * gain * l
        out[start : start + len(sig), 1] += sig * gain * r
    return out


A2, C3, D3, E3, F2, G2 = 110.00, 130.81, 146.83, 164.81, 87.31, 98.00
A3, B3, C4, D4, E4, F4, G4 = 220.00, 246.94, 261.63, 293.66, 329.63, 349.23, 392.00

# 45 bars of 2 s: 0–14 intro, 14–36 build, 36–42 breath, 42–54 guard,
# 54–76 forensic, 76–86 close, 86–90 resolve.
prog = [
    (A2, C4, E4), (F2, A3, C4), (C3, E4, G4), (G2, B3, D4), (A2, C4, E4), (F2, A3, C4), (C3, E4, G4),
    (G2, B3, D4), (A2, C4, E4), (F2, A3, C4), (C3, E4, G4), (G2, B3, D4), (A2, C4, E4), (F2, A3, C4), (C3, E4, G4), (G2, B3, D4), (A2, C4, E4), (F2, A3, C4),
    (C3, E4, G4), (G2, B3, D4), (A2, C4, E4),
    (F2, A3, C4), (C3, E4, G4), (G2, B3, D4), (A2, C4, E4), (F2, A3, C4), (G2, B3, D4),
    (A2, C4, E4), (F2, A3, C4), (C3, E4, G4), (G2, B3, D4), (A2, C4, E4), (F2, A3, C4), (C3, E4, G4), (G2, B3, D4), (A2, C4, E4), (F2, A3, C4), (C3, E4, G4),
    (G2, B3, D4), (A2, C4, E4), (F2, A3, C4), (C3, E4, G4), (G2, B3, D4),
    (C3, E4, G4), (C3, E4, G4),
]
assert len(prog) == 45, len(prog)

mix = np.zeros((N, 2))

# Opening sub. It is deliberately quiet until the 410 lands.
swell_t = tvec(3.2)
swell_env = smoothstep(swell_t / 1.8) * smoothstep((3.2 - swell_t) / 1.0)
add(mix, np.sin(2 * np.pi * 55.0 * swell_t) * swell_env * 0.18, 0.0, 0.0, 1.0)

for bar, (root, third, fifth) in enumerate(prog):
    start = bar * 2.0
    dur = 2.0

    # Pads run throughout. The top voice drops out in the forensic section.
    notes = [
        (root * 2.0, 0.050, -0.55),
        (third, 0.034, 0.25),
        (fifth, 0.030, 0.65),
        (root * 4.0, 0.010, -0.15),
    ]
    if 54.0 <= start < 76.0:
        notes = notes[:3]
    for freq, amp, pan in notes:
        add(mix, pad_note(freq, dur, amp, attack=0.75, release=1.0), start, pan, 1.0)

    # Warm bass through the build and guard, but not under the text card.
    if 14.0 <= start < 86.0 and not (36.0 <= start < 42.0):
        add(mix, bass_note(root, 1.94, 0.135), start, 0.0, 1.0)
        add(mix, bass_note(root * 0.5, 1.94, 0.030), start, 0.0, 1.0)

    # Pulse sections.
    if (14.0 <= start < 36.0) or (42.0 <= start < 54.0) or (76.0 <= start < 86.0):
        for beat in range(2):
            at = start + beat
            add(mix, kick(amp=0.24), at, 0.0, 1.0)
        for off in (0.5, 1.5):
            add(mix, hat(amp=0.035), start + off, 0.25 if off < 1 else -0.25, 1.0)

        pattern = [0, 1, 2, 1, 0, 2, 1, 2]
        tones = [root * 2.0, third * 2.0, fifth * 2.0]
        arp_sig = np.zeros(int(2.0 * SR))
        for step, idx in enumerate(pattern):
            at = step * 0.25
            freq = tones[idx]
            p = pluck(freq, 0.55, 0.028, pan=(-0.4 if step % 2 == 0 else 0.4))
            i = int(at * SR)
            arp_sig[i : i + len(p)] += p[: len(arp_sig) - i]
        add(mix, arp_sig, start, 0.0, 1.0)
        pp = ping_pong(arp_sig, delay=0.375, feedback=0.24, wet=0.12)
        i0 = int(start * SR)
        seg = pp[: max(0, N - i0)]
        mix[i0 : i0 + len(seg)] += seg

    # Sparse, forensic pulse.
    if 54.0 <= start < 76.0:
        pattern = [0, 2, 1, 2]
        tones = [root * 2.0, third * 2.0, fifth * 2.0]
        for step, idx in enumerate(pattern):
            at = start + step * 0.5
            add(mix, pluck(tones[idx], 0.8, 0.019, pan=(-0.35 if step % 2 == 0 else 0.35)), at, 0.0, 1.0)
        add(mix, bass_note(root, 1.96, 0.050), start, 0.0, 1.0)
        add(mix, tick(amp=0.035), start + 0.5, 0.2)
        add(mix, tick(amp=0.030), start + 1.5, -0.2)

# ---------------------------------------------------------------------------
# Sound design, locked to the picture.
# ---------------------------------------------------------------------------
add(mix, tick(amp=0.09), 0.55, -0.3)
add(mix, whoosh(0.55, amp=0.16, rise=True), 1.35, 0.2)
add(mix, impact(amp=0.70, low=48), 2.20, 0.0)        # 410 stamp
add(mix, tick(amp=0.06), 2.55, 0.25)
add(mix, whoosh(0.45, amp=0.13, rise=False), 5.35, -0.2)

add(mix, impact(amp=0.50, low=44), 6.00, 0.0)        # graph reveal
add(mix, chime(440.00, dur=1.7, amp=0.10), 6.18, 0.25)
add(mix, chime(659.25, dur=1.6, amp=0.08), 6.72, -0.2)
add(mix, tick(amp=0.055), 8.2, 0.2)
add(mix, whoosh(0.5, amp=0.14, rise=True), 13.35, -0.15)

add(mix, impact(amp=0.36, low=52), 14.00, 0.0)       # cat decisions.md
for i in range(16):
    add(mix, tick(amp=0.038), 14.20 + i * 0.045, -0.05)
add(mix, tick(amp=0.055), 19.20, 0.2)               # no dec-2 flag
add(mix, impact(amp=0.18, low=64), 20.20, 0.0)
add(mix, whoosh(0.5, amp=0.15, rise=True), 23.35, -0.15)

add(mix, impact(amp=0.34, low=50), 24.00, 0.0)       # baseline
for i in range(27):
    add(mix, tick(amp=0.035), 24.20 + i * 0.045, -0.05)
add(mix, impact(amp=0.72, low=42), 29.00, 0.0)       # 410 response
add(mix, tick(amp=0.07), 29.30, 0.2)
add(mix, impact(amp=0.20, low=58), 33.00, 0.0)       # "shipped the stale decision"
add(mix, whoosh(0.5, amp=0.14, rise=True), 35.15, 0.15)

add(mix, impact(amp=0.46, low=40), 36.20, 0.0)       # text card
add(mix, chime(523.25, dur=2.6, amp=0.10), 36.35, -0.1)
add(mix, riser(1.8, amp=0.13), 40.25, 0.0)
add(mix, whoosh(0.5, amp=0.15, rise=True), 41.25, -0.15)

add(mix, impact(amp=0.44, low=50), 42.00, 0.0)       # ward guard
for i in range(23):
    add(mix, tick(amp=0.035), 42.20 + i * 0.045, -0.05)
add(mix, impact(amp=0.50, low=46), 45.00, 0.0)       # STALE
add(mix, chime(1046.50, dur=1.7, amp=0.14), 50.50, 0.3)  # 200
add(mix, impact(amp=0.30, low=54), 50.50, 0.0)
add(mix, tick(amp=0.06), 52.55, -0.2)
add(mix, whoosh(0.5, amp=0.14, rise=True), 53.35, -0.15)

add(mix, impact(amp=0.32, low=48), 54.00, 0.0)       # trace step-3
for i in range(30):
    add(mix, tick(amp=0.032), 54.20 + i * 0.045, -0.05)
for i in range(12):
    add(mix, tick(amp=0.030), 55.0 + i * 0.10, 0.25 if i % 2 == 0 else -0.25)
add(mix, chime(659.25, dur=1.8, amp=0.10), 60.00, -0.2)  # VERIFIED
add(mix, impact(amp=0.18, low=62), 63.00, 0.0)
add(mix, whoosh(0.5, amp=0.14, rise=True), 65.35, -0.15)

add(mix, impact(amp=0.32, low=46), 66.00, 0.0)       # trace step-4
for i in range(30):
    add(mix, tick(amp=0.032), 66.20 + i * 0.045, -0.05)
for i in range(10):
    add(mix, tick(amp=0.030), 67.0 + i * 0.10, 0.25 if i % 2 == 0 else -0.25)
add(mix, impact(amp=0.42, low=40), 69.00, 0.0)       # UNVERIFIABLE
add(mix, whoosh(0.5, amp=0.14, rise=True), 75.35, 0.15)

add(mix, impact(amp=0.48, low=44), 76.00, 0.0)       # direct query
add(mix, tick(amp=0.06), 76.70, 0.2)
add(mix, tick(amp=0.06), 77.00, -0.2)
add(mix, tick(amp=0.06), 77.30, 0.2)
add(mix, impact(amp=0.42, low=38), 83.00, 0.0)       # dec-1 red
add(mix, chime(1046.50, dur=1.8, amp=0.10), 84.00, 0.3)
add(mix, riser(1.5, amp=0.11), 84.45, 0.0)
add(mix, whoosh(0.5, amp=0.16, rise=True), 85.30, -0.1)

add(mix, impact(amp=0.68, low=36), 86.00, 0.0)       # end card
add(mix, chime(523.25, dur=3.0, amp=0.16), 86.04, -0.1)
add(mix, chime(783.99, dur=2.8, amp=0.11), 86.14, 0.3)
add(mix, chime(1046.50, dur=2.4, amp=0.06), 86.26, -0.3)
add(mix, tick(amp=0.055), 88.00, 0.2)

# Air and a small, fixed room.
air = rng.normal(0, 1, (N, 2)) * 0.0016
mix += air
for delay_ms, gain, pan in [(83, 0.10, -0.55), (127, 0.075, 0.55), (211, 0.05, -0.25), (337, 0.032, 0.25)]:
    d = int(SR * delay_ms / 1000)
    l, r = pan_gains(pan)
    delayed = np.zeros_like(mix)
    delayed[d:, 0] = mix[:-d, 0] * gain * l
    delayed[d:, 1] = mix[:-d, 1] * gain * r
    mix += delayed

# Glue and normalize.
mix = np.tanh(mix * 1.06) / np.tanh(1.06)
mix *= 0.92 / max(1e-9, np.max(np.abs(mix)))

# Fade the tail under the end card.
fade_n = int(0.55 * SR)
mix[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)[:, None]

pcm = (np.clip(mix, -1.0, 1.0) * 32767.0).astype(np.int16)
with wave.open("score90.wav", "wb") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(pcm.tobytes())

rms = float(np.sqrt(np.mean(mix**2)))
print(f"score90.wav  {DUR:.1f}s  {SR} Hz  peak={np.max(np.abs(mix)):.3f}  rms={rms:.4f}")
for a in range(0, 90, 10):
    seg = mix[a * SR : min((a + 10) * SR, N)]
    print(f"  {a:02d}-{a+10:02d}s rms={float(np.sqrt(np.mean(seg**2))):.4f}")
