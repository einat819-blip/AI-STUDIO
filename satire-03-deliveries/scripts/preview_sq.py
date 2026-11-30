# -*- coding: utf-8 -*-
"""Preview the 1:1 framing of every shot before the long render.

  python3 scripts/preview_sq.py edit/edit_v13_sq.py out.png [seg_id ...]

For each clip segment it cuts the 1080x1080 window with the renderer's own maths (uniform scale, same zoom / centre /
keys) at 3 moments of the shot, and marks the caption zone (the lowest 38 percent) so faces can be kept above it.
"""
import importlib.util
import os
import subprocess
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
spec = importlib.util.spec_from_file_location("e", sys.argv[1])
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)
out = sys.argv[2]
want = sys.argv[3:]


def src_frame(path, t, sw, sh):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", path, "-frames:v", "1", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    if len(raw) != sw * sh * 3:   # past the end of the clip: use the last frame
        raw = subprocess.run(["ffmpeg", "-v", "error", "-sseof", "-0.1", "-i", path, "-frames:v", "1", "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(sh, sw, 3)


tiles = []
for sg in E.SEGMENTS:
    if sg["kind"] != "clip" or (want and sg["id"] not in want):
        continue
    src = os.path.join(ROOT, sg["src"])
    sw, sh = R.probe_size(src)
    base = max(E.W / sw, E.H / sh)
    dur = sg["tout"] - sg["tin"]
    for k, f in enumerate((0.08, 0.5, 0.95)):
        t = f * dur
        if sg.get("keys"):
            z, cx, cy = R._keyed(sg["keys"], t)
        else:
            t0, t1 = sg.get("zoom_t0", 0.0), sg.get("zoom_t1", dur)
            p = R._ease((min(t, sg.get("freeze_at", 1e9)) - t0) / max(t1 - t0, 1e-3), sg.get("ease", "inout"))
            z = sg.get("zoom", 1.0) + (sg.get("zoom_to", sg.get("zoom", 1.0)) - sg.get("zoom", 1.0)) * p
            cx = sg.get("cx", 0.5) + (sg.get("cx_to", sg.get("cx", 0.5)) - sg.get("cx", 0.5)) * p
            cy = sg.get("cy", 0.5) + (sg.get("cy_to", sg.get("cy", 0.5)) - sg.get("cy", 0.5)) * p
        img = src_frame(src, min(sg["tin"] + t, 6.0), sw, sh)
        s = base * z
        ww, wh = E.W / s, E.H / s
        cxp = float(np.clip(cx * sw, ww / 2, sw - ww / 2))
        cyp = float(np.clip(cy * sh, wh / 2, sh - wh / 2))
        M = np.float32([[s, 0, E.W / 2 - s * cxp], [0, s, E.H / 2 - s * cyp]])
        fr = cv2.warpAffine(img, M, (E.W, E.H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
        fr = np.ascontiguousarray(fr)
        zone = int(E.H * 0.62)
        fr[zone:] = (fr[zone:] * 0.62 + np.array([255, 80, 80]) * 0.38).astype(np.uint8)   # the caption zone
        cv2.putText(fr, f"{sg['id']} z{z:.2f} cy{cy:.2f}", (14, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 0), 3)
        tiles.append(cv2.resize(fr, (320, 320), interpolation=cv2.INTER_AREA))
cols = 6
rows = (len(tiles) + cols - 1) // cols
sheet = np.zeros((rows * 326, cols * 326, 3), np.uint8)
for i, tl in enumerate(tiles):
    r, c = divmod(i, cols)
    sheet[r * 326:r * 326 + 320, c * 326:c * 326 + 320] = tl
cv2.imwrite(out, cv2.cvtColor(sheet, cv2.COLOR_RGB2BGR))
print("wrote", out, len(tiles), "tiles")
