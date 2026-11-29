# -*- coding: utf-8 -*-
"""Per-shot colour match: brings every shot toward one shared look.

  python3 scripts/color_match.py edit/edit_v9.py            # writes edit/grade_v9.json + prints a table

For every clip segment the used part of the source is sampled (3 fps) and measured in Lab
(8-bit, OpenCV): mean lightness L, tonal spread (p95 - p5), mean chroma, mean a and b (b is
the warm/cool axis, i.e. colour temperature). The TARGET is the average of the reference
shots (the animated family). Each shot gets a grade (black lift, gamma, contrast, saturation,
a/b shift) that moves its numbers toward the target by a per-shot STRENGTH, so that
deliberately special shots (the black-and-gold VIP card, the neon control room) keep their
character while all of them end up in the same family of exposure, contrast and warmth.

The edit module supplies:
  COLOR_REFERENCE : [segment ids] defining the target
  COLOR_STRENGTH  : {segment id: (L, spread, chroma, white-balance)}, 0..1, default COLOR_DEFAULT
"""
import importlib.util
import json
import os
import subprocess
import sys

import cv2
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def load_edit(path):
    spec = importlib.util.spec_from_file_location("edit", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0:s=x", path], capture_output=True, text=True).stdout.strip().split("x")
    return int(r[0]), int(r[1])


def sample(seg, fps=3):
    src = os.path.join(ROOT, seg["src"])
    w, h = probe(src)
    sc = 0.4
    nw, nh = int(w * sc), int(h * sc)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(seg["tin"]), "-t", str(seg["tout"] - seg["tin"]),
                          "-i", src, "-map", "0:v:0", "-vf", f"fps={fps},scale={nw}:{nh}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8)
    fr = fr[: len(fr) // (nw * nh * 3) * nw * nh * 3].reshape(-1, nh, nw, 3)
    # central band only: the graphics printed at the very top / bottom of some clips do not count
    y0, y1 = int(nh * 0.08), int(nh * 0.80)
    lab = np.concatenate([cv2.cvtColor(np.ascontiguousarray(f[y0:y1]), cv2.COLOR_RGB2LAB).reshape(-1, 3) for f in fr])
    return lab[:: max(1, len(lab) // 60000)]


def stats(lab):
    L = lab[:, 0].astype(np.float32)
    a, b = lab[:, 1].astype(np.float32) - 128, lab[:, 2].astype(np.float32) - 128
    return dict(L=float(L.mean()), spread=float(np.percentile(L, 95) - np.percentile(L, 5)),
                C=float(np.hypot(a, b).mean()), a=float(a.mean()), b=float(b.mean()))


def lut(black, gamma, contrast):
    x = np.arange(256, dtype=np.float32) / 255.0
    y = black + (1 - black) * np.power(x, gamma)
    y = 0.5 + (y - 0.5) * contrast
    return np.clip(y * 255.0, 0, 255).astype(np.uint8)


def fit(lab, tgt_L, tgt_spread, black=0.03):
    L = lab[:, 0]
    best = (1e9, 1.0, 1.0)
    for g in np.linspace(0.5, 1.4, 46):
        for c in np.linspace(0.75, 1.3, 23):
            m = lut(black, g, c)[L].astype(np.float32)
            cost = (m.mean() - tgt_L) ** 2 + 0.6 * ((np.percentile(m, 95) - np.percentile(m, 5)) - tgt_spread) ** 2
            if cost < best[0]:
                best = (cost, g, c)
    return best[1], best[2]


def main():
    E = load_edit(sys.argv[1])
    out_path = os.path.join(ROOT, "edit", getattr(E, "GRADE_JSON", "grade_v9.json"))
    segs = [s for s in E.SEGMENTS if s["kind"] == "clip"]
    S = {s["id"]: stats(sample(s)) for s in segs}
    ref = [S[i] for i in E.COLOR_REFERENCE]
    T = {k: float(np.mean([r[k] for r in ref])) for k in ("L", "spread", "C", "a", "b")}
    print(f"TARGET  L {T['L']:.1f}  spread {T['spread']:.1f}  chroma {T['C']:.1f}  a {T['a']:.1f}  b {T['b']:.1f}")
    grades = {}
    print(f"{'shot':9s} {'L':>6s} {'spr':>6s} {'chroma':>7s} {'a':>6s} {'b':>6s}   ->  {'gamma':>6s} {'contr':>6s} {'sat':>5s} {'da':>5s} {'db':>5s}   after: L spr C b")
    for s in segs:
        sid, st = s["id"], S[s["id"]]
        sL, sS, sC, sW = E.COLOR_STRENGTH.get(sid, E.COLOR_DEFAULT)
        lab = sample(s)
        tL = st["L"] + sL * (T["L"] - st["L"])
        tS = st["spread"] + sS * (T["spread"] - st["spread"])
        g, c = fit(lab, tL, tS)
        tC = st["C"] + sC * (T["C"] - st["C"])
        sat = float(np.clip(tC / max(st["C"], 1e-3), 0.72, 1.45))
        da = float(np.clip((st["a"] + sW * (T["a"] - st["a"])) - st["a"] * sat, -8, 8))
        db = float(np.clip((st["b"] + sW * (T["b"] - st["b"])) - st["b"] * sat, -8, 8))
        grades[sid] = dict(black=0.03, gamma=round(float(g), 3), contrast=round(float(c), 3), sat=round(sat, 3),
                           a=round(da, 2), b=round(db, 2))
        m = lut(0.03, g, c)[lab[:, 0]].astype(np.float32)
        a2 = (lab[:, 1].astype(np.float32) - 128) * sat + da
        b2 = (lab[:, 2].astype(np.float32) - 128) * sat + db
        print(f"{sid:9s} {st['L']:6.1f} {st['spread']:6.1f} {st['C']:7.1f} {st['a']:6.1f} {st['b']:6.1f}   ->  "
              f"{g:6.2f} {c:6.2f} {sat:5.2f} {da:5.1f} {db:5.1f}   {m.mean():5.1f} {np.percentile(m, 95) - np.percentile(m, 5):5.1f} "
              f"{np.hypot(a2, b2).mean():5.1f} {b2.mean():5.1f}")
    json.dump(grades, open(out_path, "w"), indent=1)
    print("wrote", out_path)


if __name__ == "__main__":
    main()
