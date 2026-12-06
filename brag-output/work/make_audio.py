"""Ward launch score: 20 seconds, 48 kHz stereo.

A restrained analog pulse in A minor, with a soft sub, a dotted arpeggio,
and transition sound design mixed under the picture. No samples, no network.
"""

import math
import wave

import numpy as np

SR = 48_000
DUR = 20.0
N = int(SR * DUR)
rng = np.random.default_rng(7)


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


def pad_note(freq, dur, amp, attack=0.5, release=0.7, pan=0.0):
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
    # cheap high-pass: difference of neighbouring noise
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


def ping_pong(sig, delay=0.375, feedback=0.28, wet=0.2):
    """Cheap stereo ping-pong delay for the arp."""
    out = np.zeros((len(sig) + int(delay * SR) * 4, 2))
    mono = sig
    for i in range(4):
        start = int(i * delay * SR)
        gain = (feedback ** i) * wet
        pan = -0.55 if i % 2 == 0 else 0.55
        l, r = pan_gains(pan)
        out[start : start + len(mono), 0] += mono * gain * l
        out[start : start + len(mono), 1] += mono * gain * r
    return out


# ---------------------------------------------------------------------------
# Harmony: 10 bars of 2 s. A minor / F / C / G, resolving to C at the end.
# Each tuple is (root, third, fifth) in Hz; minor/major thirds are explicit.
# ---------------------------------------------------------------------------
A2, C3, D3, E3, F2, G2 = 110.00, 130.81, 146.83, 164.81, 87.31, 98.00
A3, B3, C4, D4, E4, F4, G4 = 220.00, 246.94, 261.63, 293.66, 329.63, 349.23, 392.00

chords = [
    (A2, C4, E4),   # Am
    (F2, A3, C4),   # F
    (C3, E4, G4),   # C
    (G2, B3, D4),   # G
    (A2, C4, E4),   # Am
    (F2, A3, C4),   # F
    (C3, E4, G4),   # C
    (G2, B3, D4),   # G
    (A2, C4, E4),   # Am
    (C3, E4, G4),   # C (resolve)
]

mix = np.zeros((N, 2))

# Slow sub swell under the opening.
swell_t = tvec(2.4)
swell_env = smoothstep(swell_t / 1.3) * smoothstep((2.4 - swell_t) / 0.7)
add(mix, np.sin(2 * np.pi * 55.0 * swell_t) * swell_env * 0.22, 0.0, 0.0, 1.0)

# Pads, bass, and arpeggio.
for bar, (root, third, fifth) in enumerate(chords):
    start = bar * 2.0
    dur = 2.0
    notes = [
        (root * 2.0, 0.055, -0.55),
        (third, 0.040, 0.25),
        (fifth, 0.034, 0.65),
        (root * 4.0, 0.012, -0.15),
    ]
    for freq, amp, pan in notes:
        add(mix, pad_note(freq, dur, amp, attack=0.55, release=0.8), start, pan, 1.0)

    add(mix, bass_note(root, 1.94, 0.16), start, 0.0, 1.0)
    add(mix, bass_note(root * 0.5, 1.94, 0.035), start, 0.0, 1.0)  # octave-down body

    pattern = [0, 1, 2, 1, 0, 2, 1, 2]
    tones = [root * 2.0, third * 2.0, fifth * 2.0]
    arp_sig = np.zeros(int(2.0 * SR))
    for step, idx in enumerate(pattern):
        at = step * 0.25
        freq = tones[idx]
        p = pluck(freq, 0.55, 0.035, pan=(-0.4 if step % 2 == 0 else 0.4))
        i = int(at * SR)
        arp_sig[i : i + len(p)] += p[: len(arp_sig) - i]
    # delay is added to the mix, not the dry arp
    add(mix, arp_sig, start, 0.0, 1.0)
    pp = ping_pong(arp_sig, delay=0.375, feedback=0.26, wet=0.15)
    i0 = int(start * SR)
    seg = pp[: max(0, N - i0)]
    mix[i0 : i0 + len(seg)] += seg

# Kick on beats 1 and 3, soft hats on offbeats.
for beat in range(40):
    at = beat * 0.5
    if beat % 2 == 0:
        add(mix, kick(amp=0.30), at, 0.0, 1.0)
    if beat % 2 == 1:
        add(mix, hat(amp=0.05), at, 0.25 if beat % 4 == 1 else -0.25, 1.0)

# ---------------------------------------------------------------------------
# Sound design, timed to the edit.
# ---------------------------------------------------------------------------
add(mix, tick(amp=0.10), 0.55, -0.3)
add(mix, impact(amp=0.65, low=48), 1.0, 0.0)
add(mix, whoosh(0.55, amp=0.18, rise=True), 1.85, 0.2)
add(mix, impact(amp=0.34, low=62), 2.3, 0.0)
add(mix, whoosh(0.45, amp=0.13, rise=False), 4.42, -0.2)

# Command typing, five soft clicks.
for i in range(6):
    add(mix, tick(amp=0.055), 4.62 + i * 0.07, -0.1)
add(mix, impact(amp=0.24, low=72), 5.18, 0.0)
add(mix, chime(659.25, dur=1.3, amp=0.12), 6.15, 0.25)  # E5 on the instruction
add(mix, whoosh(0.4, amp=0.16, rise=True), 7.38, -0.15)
add(mix, impact(amp=0.40, low=50), 7.88, -0.3)
add(mix, chime(1046.50, dur=1.5, amp=0.15), 7.98, 0.35)  # C6 on 200
add(mix, tick(amp=0.07), 9.15, 0.2)
add(mix, whoosh(0.45, amp=0.12, rise=True), 10.2, 0.2)
add(mix, impact(amp=0.22, low=68), 10.3, 0.0)
add(mix, tick(amp=0.055), 11.78, -0.2)
add(mix, impact(amp=0.18, low=58), 12.04, 0.0)
add(mix, riser(1.9, amp=0.17), 13.65, 0.0)
add(mix, whoosh(0.5, amp=0.14, rise=True), 13.5, -0.15)
add(mix, impact(amp=0.70, low=44), 15.9, 0.0)
add(mix, chime(523.25, dur=2.4, amp=0.18), 15.92, -0.1)  # C5 final
add(mix, chime(783.99, dur=2.2, amp=0.12), 16.0, 0.3)   # G5
add(mix, chime(1046.50, dur=2.0, amp=0.06), 16.08, -0.3)
add(mix, tick(amp=0.06), 17.5, 0.2)
add(mix, chime(1318.51, dur=1.5, amp=0.05), 17.55, -0.2)  # E6 sparkle

# A little air / room.
air = rng.normal(0, 1, (N, 2)) * 0.0018
mix += air

# Gentle early-reflection space.
for delay_ms, gain, pan in [(83, 0.10, -0.55), (127, 0.075, 0.55), (211, 0.05, -0.25), (337, 0.032, 0.25)]:
    d = int(SR * delay_ms / 1000)
    l, r = pan_gains(pan)
    delayed = np.zeros_like(mix)
    delayed[d:, 0] = mix[:-d, 0] * gain * l
    delayed[d:, 1] = mix[:-d, 1] * gain * r
    mix += delayed

# Gently glue the low end and tame peaks.
mix = np.tanh(mix * 1.08) / np.tanh(1.08)
mix *= 0.92 / max(1e-9, np.max(np.abs(mix)))

# Fade the tail.
fade_n = int(0.45 * SR)
mix[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)[:, None]

# Write 16-bit PCM.
pcm = (np.clip(mix, -1.0, 1.0) * 32767.0).astype(np.int16)
with wave.open("score.wav", "wb") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(pcm.tobytes())

rms = float(np.sqrt(np.mean(mix**2)))
print(f"score.wav  {DUR:.1f}s  {SR} Hz  peak={np.max(np.abs(mix)):.3f}  rms={rms:.4f}")
