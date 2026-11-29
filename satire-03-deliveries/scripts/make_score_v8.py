"""V8 score: variations of ONE theme (the company jingle, D major, 124 BPM), so the
soundtrack develops with the story instead of switching between unrelated tunes.

  theme_fanfare_d.wav  short "ta-ta-ta-TAA" in D for the VIP close-up (TAA at 0.50 s)
  theme_anthem.wav     the jingle melody as a mock-heroic brass/timpani anthem (courier)
  theme_epic.wav       2-bar orchestral build on the theme, huge D-major hit at HIT_SEC
  theme_finale.wav     last phrase of the jingle resolving on a final chord (end slate);
                       the resolution lands at FINALE_HIT_SEC
  logo_pad.wav         soft D-major pad + bells for the AINATI STUDIOS logo

Run:  python3 scripts/make_score_v8.py   (writes assets/music/, plus score_v8_map.json)
Everything is synthesized here (no samples): studio-owned.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import make_music as M  # noqa: E402  (instrument library of the original cues)
from audiolib import *  # noqa: E402,F401

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "music")
BPM = 124
BEAT = 60 / BPM
BAR = 4 * BEAT
E8 = BEAT / 2
rng = np.random.default_rng(808)

PROG = [("D", "maj"), ("A", "maj"), ("B", "min"), ("G", "maj"), ("D", "maj"), ("A", "maj"), ("G", "maj"),
        ("A", "maj")]
MEL = {
    0: [("F#5", 0, 1), ("A5", 1, 1), ("D6", 2, 2), ("A5", 4, 1), ("B5", 5, 1), ("A5", 6, 2)],
    1: [("E5", 0, 1), ("A5", 1, 1), ("C#6", 2, 2), ("B5", 4, 1), ("A5", 5, 1), ("E5", 6, 2)],
    2: [("F#5", 0, 1), ("B5", 1, 1), ("D6", 2, 2), ("C#6", 4, 1), ("B5", 5, 1), ("F#5", 6, 2)],
    3: [("G5", 0, 1), ("B5", 1, 1), ("D6", 2, 1), ("E6", 3, 1), ("D6", 4, 2), ("B5", 6, 1), ("A5", 7, 1)],
    4: [("F#5", 0, 1), ("A5", 1, 1), ("D6", 2, 2), ("A5", 4, 1), ("B5", 5, 1), ("A5", 6, 2)],
    5: [("E5", 0, 1), ("A5", 1, 1), ("C#6", 2, 1), ("E6", 3, 1), ("D6", 4, 1), ("C#6", 5, 1), ("A5", 6, 2)],
    6: [("B5", 0, 1), ("D6", 1, 1), ("G6", 2, 2), ("F#6", 4, 1), ("E6", 5, 1), ("D6", 6, 1), ("B5", 7, 1)],
    7: [("C#6", 0, 2), ("E6", 2, 2), ("A6", 4, 4)],
}


def snare(gain=1.0):
    n = int(0.18 * SR)
    x = bp(rng.standard_normal(n), 1200, 7000) * env_exp(n, 0.05, 0.0005)
    x += sine(np.geomspace(240, 160, n), n) * env_exp(n, 0.03, 0.001) * 0.6
    return x * gain


def mix_parts(parts, total):
    out = silence(total)
    for x in parts:
        x = to_stereo(x)
        m = min(len(x), len(out))
        out[:m] += x[:m]
    return out


def fanfare_d():
    total = 2.6
    out = silence(total)
    trip = BEAT / 3 * 0.9
    times = [0.0, trip, 2 * trip, 0.5]
    lens = [trip * 0.85] * 3 + [1.5]
    for line, g, p in [(["A4", "A4", "A4", "D5"], 0.55, 0.15), (["F#4", "F#4", "F#4", "A4"], 0.42, -0.1),
                       (["D4", "D4", "D4", "F#4"], 0.36, -0.3), (["D3", "D3", "D3", "D3"], 0.3, 0.0)]:
        for name, t, ln in zip(line, times, lens):
            out = place(out, pan(M.brass(midi(nm(name)), ln, bright=3400, attack=0.015), p), t, g)
    out = place(out, M.timpani(midi(nm("D2")), dur=2.0), 0.5, 0.5)
    out = place(out, M.crash(2.0), 0.5, 0.28)
    for k in range(6):
        out = place(out, snare(), k * 0.5 / 6, 0.12 + 0.04 * k)
    out = reverb(out, wet=0.28, dur=1.8, damp_hz=6500)
    out = fade(out, 0.0, 0.6)
    return soft_clip(normalize(out, -2.0) * 1.1, 1.2), 0.5


def anthem():
    bars = 8
    total = bars * BAR + 2.5
    brs, strs, perc, ch = silence(total), silence(total), silence(total), silence(total)
    for b, (root, q) in enumerate(PROG):
        t0 = b * BAR
        tones = M.chord_tones(root, q, 3)
        strs = place(strs, M.sum_strings(tones, BAR + 0.4), t0, 0.55)
        rm = nm(root + "2")
        if rm > nm("E2"):
            rm -= 12
        for k in range(4):  # march: timpani on 1 and 3, snare on 2 and 4 with a roll before the bar
            if k in (0, 2):
                perc = place(perc, M.timpani(midi(rm + 12), dur=1.0), t0 + k * BEAT, 0.55 if k == 0 else 0.4)
            else:
                perc = place(perc, snare(), t0 + k * BEAT, 0.35)
        if b % 2 == 1:
            for k in range(6):
                perc = place(perc, snare(), t0 + 3.5 * BEAT + k * BEAT / 12, 0.1 + 0.04 * k)
        if b in (0, 4):
            perc = place(perc, M.crash(2.4), t0, 0.32)
        for name, st, ln in MEL[b]:
            f = midi(nm(name)) / 2  # brass an octave below the jingle
            brs = place(brs, pan(M.brass(f, ln * E8 * 0.97, bright=2600, attack=0.03), 0.15), t0 + st * E8, 0.55)
            brs = place(brs, pan(M.brass(f / 2, ln * E8 * 0.97, bright=1500, attack=0.03), -0.2), t0 + st * E8, 0.3)
        if b >= 4:
            ch = place(ch, M.choir([midi(m) for m in M.chord_tones(root, q, 4)], BAR + 0.5), t0, 0.45)
    mix = mix_parts([brs * 1.1, strs * 0.9, perc * 0.9, ch * 0.8], total)
    mix = reverb(peaking(hp(mix, 35, order=2), 2600, 0.7, 3.0), wet=0.26, dur=2.0, damp_hz=6000)
    return soft_clip(normalize(mix, -2.0) * 1.15, 1.25)


def epic(hit_sec=None):
    """Build on the theme, then the hit at hit_sec (default 2 bars; tempo scales to fit)."""
    sc = (hit_sec or 2 * BAR) / (2 * BAR)
    BAR_s, BEAT_s, E8_s = BAR * sc, BEAT * sc, E8 * sc
    hit = 2 * BAR_s
    total = hit + 4.0
    low, hi, brs, perc, ch = (silence(total) for _ in range(5))
    build = [("D", "maj"), ("B", "min"), ("G", "maj"), ("A", "maj")]  # 2 chords per bar
    for k, (root, q) in enumerate(build):
        t0 = k * BAR_s / 2
        rm = nm(root + "2")
        if rm > nm("E2"):
            rm -= 12
        for j in range(4):
            low = place(low, pan(M.spiccato(midi(rm + 12), E8_s * 0.9), -0.3), t0 + j * E8_s, 0.45 + 0.1 * k)
        hi = place(hi, M.sum_strings([m + 12 for m in M.chord_tones(root, q, 3)], BAR_s / 2 + 0.3), t0, 0.25 + 0.1 * k)
        perc = place(perc, hp(M.taiko(), 40, order=2), t0, 0.4 + 0.12 * k)
        perc = place(perc, hp(M.taiko(), 40, order=2), t0 + BEAT_s, 0.3 + 0.1 * k)
        if k >= 1:
            ch = place(ch, M.choir([midi(m) for m in M.chord_tones(root, q, 4)], BAR_s / 2 + 0.4), t0, 0.3 + 0.12 * k)
    # the theme on horns, climbing: bar 0 motif then the bar 7 rise
    for name, st, ln in [("F#4", 0, 1), ("A4", 1, 1), ("D5", 2, 2), ("A4", 4, 1), ("B4", 5, 1), ("C#5", 6, 2),
                         ("C#5", 8, 2), ("E5", 10, 2), ("A5", 12, 4)]:
        brs = place(brs, pan(M.brass(midi(nm(name)), ln * E8_s * 0.97, bright=2400, attack=0.04), 0.1), st * E8_s,
                    0.45 + 0.03 * st)
    for k in range(16):  # timpani roll into the hit
        perc = place(perc, M.timpani(midi(nm("A2")), dur=0.5), hit - BEAT_s + k * BEAT_s / 16, 0.1 + 0.04 * k)
    n = int(BEAT_s * SR)
    sw = hp(rng.standard_normal(n), 3000) * np.linspace(0, 1, n) ** 3
    perc = place(perc, pan(sw, 0.0), hit - BEAT_s, 0.35)
    # THE HIT: D major everywhere
    for m in [nm("D3"), nm("F#3"), nm("A3"), nm("D4"), nm("F#4"), nm("A4"), nm("D5")]:
        brs = place(brs, M.brass(midi(m), 3.0, bright=3000, attack=0.02), hit, 0.2)
    ch = place(ch, M.choir([midi(m) for m in M.chord_tones("D", "maj", 4)], 3.2), hit, 0.9)
    hi = place(hi, M.sum_strings([m + 12 for m in M.chord_tones("D", "maj", 4)], 3.0), hit, 0.6)
    perc = place(perc, M.timpani(midi(nm("D2")), dur=3.0), hit, 1.0)
    perc = place(perc, hp(M.taiko(), 40, order=2), hit, 0.9)
    perc = place(perc, M.crash(3.5), hit, 0.6)
    mix = mix_parts([low, hi, brs * 1.1, perc * 0.9, ch * 0.85], total)
    mix = reverb(peaking(hp(mix, 32, order=2), 2800, 0.7, 3.0), wet=0.3, dur=2.6, damp_hz=5500, predelay=0.02)
    ramp = np.ones(len(mix))
    k = int(hit * SR)
    ramp[:k] = 10 ** (np.linspace(-9.0, 0.0, k) / 20)
    mix = mix * ramp[:, None]
    return soft_clip(normalize(mix, -2.0) * 1.15, 1.25), hit


def finale():
    """Jingle bar 13 (A major lead-in) then the final D major chord."""
    hit = BAR
    total = hit + 3.0
    lead, bed, perc = silence(total), silence(total), silence(total)
    for name, st, ln in [("A5", 0, 1), ("C#6", 1, 1), ("E6", 2, 2), ("G6", 4, 2), ("E6", 6, 2)]:
        f = midi(nm(name))
        lead = place(lead, pan(M.glock(f * 2, 0.9), 0.15), st * E8, 0.42)
        lead = place(lead, pan(M.whistle(f, ln * E8 * 0.95), -0.15), st * E8, 0.3)
    for k in range(8):
        f = midi(nm("A2") + (12 if k % 2 else 0))
        bed = place(bed, M.synth_bass(f, E8 * 0.9), k * E8, 0.5)
        bed = place(bed, pan(M.hat(), 0.35), k * E8, 0.25)
    for k in range(4):
        bed = place(bed, M.kick(), k * BEAT, 0.7)
    tones = [nm("D4"), nm("F#4"), nm("A4"), nm("D5")]
    for i, m in enumerate(tones):
        bed = place(bed, pan(M.pluck(midi(m), 1.6), -0.3 + 0.2 * i), hit + i * 0.012, 0.3)
    bed = place(bed, M.synth_bass(midi(nm("D2")), 1.5), hit, 0.7)
    lead = place(lead, M.glock(midi(nm("D7")), 1.5), hit, 0.5)
    lead = place(lead, M.whistle(midi(nm("D6")), 1.2), hit, 0.35)
    perc = place(perc, M.kick(1.2), hit, 0.9)
    perc = place(perc, M.crash(2.5), hit, 0.45)
    mix = mix_parts([lead, bed, perc], total)
    mix = reverb(mix, wet=0.16, dur=1.2, damp_hz=7000)
    return soft_clip(normalize(mix, -2.0) * 1.1, 1.2), hit


def logo_pad():
    total = 3.2
    out = silence(total)
    out = place(out, M.pad([midi(nm(x)) for x in ("D4", "F#4", "A4", "D5")], 3.0, gain=1.0), 0.0, 0.6)
    for i, (name, t) in enumerate([("A5", 0.05), ("D6", 0.28), ("F#6", 0.5)]):
        out = place(out, pan(bell(midi(nm(name)), 2.4, tau=0.7), -0.3 + 0.3 * i), t, 0.35)
    out = reverb(out, wet=0.4, dur=2.4, damp_hz=7000)
    return fade(normalize(out, -2.0), 0.02, 1.0)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    meta = {"bpm": BPM, "bar_sec": BAR}
    x, meta["fanfare_d_hit"] = fanfare_d()
    write(os.path.join(OUT, "theme_fanfare_d.wav"), x, peak_db=-1.0)
    x = anthem()
    write(os.path.join(OUT, "theme_anthem.wav"), fade(x, 0.0, 1.0), peak_db=-1.0)
    x, meta["epic_hit"] = epic(4.40)   # V8: from the cut into the journey to the end of "לישראל!"
    write(os.path.join(OUT, "theme_epic.wav"), fade(x, 0.0, 1.0), peak_db=-1.0)
    x, meta["finale_hit"] = finale()
    write(os.path.join(OUT, "theme_finale.wav"), fade(x, 0.0, 0.8), peak_db=-1.0)
    write(os.path.join(OUT, "logo_pad.wav"), logo_pad(), peak_db=-1.0)
    json.dump(meta, open(os.path.join(OUT, "score_v8_map.json"), "w"), indent=2)
    print(meta)
