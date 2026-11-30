# -*- coding: utf-8 -*-
"""Render engine for "משלוחים לכל חלקי הארץ*".

  python3 scripts/render.py [edit_module] [output.mp4]

Defaults: edit/edit_v1.py -> renders/draft_v1.mp4
Pipeline: per-segment video (1080x1920, 30 fps, no stretch) -> concat ->
logo + ASS captions -> original music/SFX mix -> loudness to -14 LUFS with a
true-peak ceiling -> H.264 High / AAC 320k MP4.

If source/audio/narration.wav exists together with edit/narration_words.json
(word-level timings from a real transcription), the narration is mixed in,
the music is ducked under it and the captions use the real word times.
"""
import importlib.util
import json
import os
import re
import subprocess
import sys

import cv2
import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter
from scipy import signal

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BUILD = os.path.join(ROOT, "build")
SR = 48000


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        print(" ".join(cmd))
        print(r.stderr[-3000:])
        raise SystemExit(1)
    return r


def load_edit(path):
    spec = importlib.util.spec_from_file_location("edit", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def probe_size(path):
    r = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
             "-of", "csv=p=0:s=x", path])
    w, h = r.stdout.strip().split("x")
    return int(w), int(h)


# ======================================================================= timeline
def build_timeline(E):
    t = 0
    segs = []
    for s in E.SEGMENTS:
        dur = (s["tout"] - s["tin"]) if s["kind"] == "clip" else s["dur"]
        nfr = int(round(dur * E.FPS))
        seg = dict(s)
        seg["frames"] = nfr
        seg["start_f"] = t
        seg["start"] = t / E.FPS
        seg["dur"] = nfr / E.FPS
        segs.append(seg)
        t += nfr
    total = t / E.FPS
    by_id = {s["id"]: s for s in segs}
    return segs, by_id, total


def at(by_id, seg, off):
    return by_id[seg]["start"] + off


# ======================================================================= video
def render_clip(E, seg, out):
    src = os.path.join(ROOT, seg["src"])
    sw, sh = probe_size(src)
    zoom = seg.get("zoom", 1.0)
    s0 = max(E.W / sw, E.H / sh) * zoom
    nw, nh = int(round(sw * s0 / 2) * 2), int(round(sh * s0 / 2) * 2)
    cx, cy = seg.get("cx", 0.5), seg.get("cy", 0.5)
    x = int(np.clip(cx * nw - E.W / 2, 0, nw - E.W))
    y = int(np.clip(cy * nh - E.H / 2, 0, nh - E.H))
    sharpen = ",unsharp=5:5:0.6:5:5:0.0" if s0 > 1.7 else ""
    vf = (f"trim=start={seg['tin']}:end={seg['tout'] + 0.2},setpts=PTS-STARTPTS,fps={E.FPS},"
          f"scale={nw}:{nh}:flags=lanczos,crop={E.W}:{E.H}:{x}:{y}{sharpen},setsar=1,format=yuv420p")
    run(["ffmpeg", "-v", "error", "-y", "-i", src, "-map", "0:v:0", "-vf", vf, "-frames:v", str(seg["frames"]),
         "-c:v", "libx264", "-preset", "fast", "-crf", "10", "-r", str(E.FPS), "-an", out])
    seg["scale"] = round(s0, 3)


def INTERMEDIATE_Q(E):
    """Quality of the per-segment intermediates: lossless when the edit asks for it."""
    return ["-qp", "0"] if getattr(E, "LOSSLESS_INTERMEDIATES", False) else ["-crf", "8"]


def _ease(p, kind):
    p = float(np.clip(p, 0, 1))
    if kind == "out":          # fast start, soft landing (crash zoom)
        return 1 - (1 - p) ** 3
    if kind == "in":
        return p ** 3
    if kind == "linear":
        return p
    return p * p * (3 - 2 * p)  # inout


def _billboard_patch(img, spec):
    """Hide text printed in a static part of the frame (e.g. a billboard line) by
    inpainting it from its surroundings. spec: rect (x0,y0,x1,y1) in source px and
    the colour rule of the pixels to remove ("dark_on_yellow")."""
    x0, y0, x1, y1 = spec["rect"]
    blk = img[y0:y1, x0:x1]
    hsv = cv2.cvtColor(blk, cv2.COLOR_RGB2HSV)
    yellow = (hsv[..., 0] > 12) & (hsv[..., 0] < 40) & (hsv[..., 1] > 110) & (hsv[..., 2] > 140)
    region = cv2.morphologyEx(yellow.astype(np.uint8), cv2.MORPH_CLOSE,
                              cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
    text = ((region > 0) & ~yellow).astype(np.uint8)
    if "keep_below" in spec:  # keep only letters that reach below this source y (drops the line above)
        nlab, lab, stats, _ = cv2.connectedComponentsWithStats(text, 8)
        keep = np.zeros_like(text)
        for k in range(1, nlab):
            bottom = y0 + stats[k, cv2.CC_STAT_TOP] + stats[k, cv2.CC_STAT_HEIGHT] - 1
            if bottom > spec["keep_below"]:
                keep[lab == k] = 1
        text = keep
    text = cv2.dilate(text, np.ones((5, 5), np.uint8))
    full = np.zeros(img.shape[:2], np.uint8)
    full[y0:y1, x0:x1] = text
    fixed = cv2.inpaint(img, full, 7, cv2.INPAINT_TELEA)
    m = cv2.GaussianBlur(full.astype(np.float32), (0, 0), 1.0)[..., None]
    return (img * (1 - m) + fixed * m).astype(np.uint8), full


def _reveal_patch(img, spec, t):
    """Text printed on a static strip (lower third) is hidden until spec["t"]
    (segment seconds), then wiped in right to left (Hebrew reading order)."""
    x0, y0, x1, y1 = spec["rect"]
    tr, wd = spec["t"], spec.get("wipe", 0.3)
    if t >= tr + wd:
        return img
    blk = img[y0:y1, x0:x1]
    hsv = cv2.cvtColor(blk, cv2.COLOR_RGB2HSV)
    text = ((hsv[..., 1] < spec.get("sat_max", 70)) & (hsv[..., 2] > spec.get("val_min", 150))).astype(np.uint8)
    text = cv2.dilate(text, np.ones((5, 5), np.uint8))
    clean = cv2.inpaint(np.ascontiguousarray(blk), text, 5, cv2.INPAINT_TELEA).astype(np.float32)
    p = _ease((t - tr) / wd, "inout") if t > tr else 0.0
    w = x1 - x0
    edge = w * (1 - p)
    xs = np.arange(w, dtype=np.float32)[None, :, None]
    a = np.clip((xs - edge) / 24 + 0.5, 0, 1) if p > 0 else np.zeros((1, w, 1), np.float32)
    img[y0:y1, x0:x1] = (clean * (1 - a) + blk.astype(np.float32) * a).astype(np.uint8)
    return img


def _fill_floor(img, spec):
    """Replace everything below spec["y0"] (source px, padded canvas included) with a clean
    gradient that continues the colours just above the line and settles into spec["color"].
    No blur, no ghosts of what used to be there; light grain keeps it from banding."""
    h, w = img.shape[:2]
    y0, L = int(spec["y0"]), float(spec.get("feather", 120))
    if spec.get("ref_color") is not None:   # start from a fixed colour (e.g. under a hard edge)
        ref = np.broadcast_to(np.array(spec["ref_color"], np.float32), (w, 3)).copy()
    else:
        ref = img[max(0, y0 - 16):max(1, y0 - 2)].astype(np.float32).mean(axis=0)
        ref = cv2.GaussianBlur(ref[None], (0, 0), spec.get("xsmooth", 22))[0]
    tgt = np.array(spec.get("color", (22, 4, 9)), np.float32)
    rows = np.arange(h, dtype=np.float32)[:, None]
    k = np.clip((rows - y0) / L, 0, 1)
    k = k * k * (3 - 2 * k)
    base = ref[None] * (1 - k[..., None]) + tgt * k[..., None]
    rp = float(spec.get("ramp", 28))
    a = np.clip((rows - (y0 - rp)) / (2 * rp), 0, 1)
    a = (a * a * (3 - 2 * a))[..., None]
    if spec.get("glow"):  # the card "lights" the floor: a soft warm pool under its lower edge
        gcol, gk, gr = spec["glow"]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        pool = np.exp(-(((xx - w * spec.get("glow_x", 0.5)) / (gr * 1.5)) ** 2 + ((yy - (y0 + 40)) / gr) ** 2))
        base = base + pool[..., None] * np.array(gcol, np.float32) * gk * (1 - k[..., None] * 0.55)
    out = img.astype(np.float32) * (1 - a) + base * a
    out += np.random.default_rng(11).normal(0, 1.3, out.shape).astype(np.float32) * a
    return np.clip(out, 0, 255).astype(np.uint8)


def _logo_swap(img, spec, state, i):
    """Replace a truck mark by the company's cube mark (clean cases only).
    spec: rect (x0,y0,x1,y1) of the truck mark in source px; template (optional, for tracking);
    mask: "dark" (engraved/dark mark on a light plate) or "light" (white/orange mark on a dark sign);
    size: glyph height in px; color / ring: glyph colours; blur: softness to match the footage."""
    sys.path.insert(0, os.path.dirname(__file__))
    from overlays_v9 import company_logo
    x0, y0, x1, y1 = spec["rect"]
    dx = dy = 0
    if spec.get("track"):
        tx0, ty0, tx1, ty1 = spec["track"]
        g = cv2.cvtColor(np.ascontiguousarray(img), cv2.COLOR_RGB2GRAY)
        if "tpl" not in state:
            state["tpl"] = g[ty0:ty1, tx0:tx1].copy()
            state["off"] = (0, 0)
        pad = int(spec.get("search", 70))
        ox, oy = state["off"]
        iox, ioy = int(round(ox)), int(round(oy))
        sx0, sy0 = max(0, tx0 + iox - pad), max(0, ty0 + ioy - pad)
        reg = g[sy0:ty1 + ioy + pad, sx0:tx1 + iox + pad]
        r = cv2.matchTemplate(reg, state["tpl"], cv2.TM_CCOEFF_NORMED)
        _, mx, _, loc = cv2.minMaxLoc(r)
        if mx > 0.55:
            nx, ny = sx0 + loc[0] - tx0, sy0 + loc[1] - ty0
            ox, oy = (0.6 * ox + 0.4 * nx, 0.6 * oy + 0.4 * ny)   # light smoothing
            state["off"] = (ox, oy)
        dx, dy = int(round(state["off"][0])), int(round(state["off"][1]))
    rx0, ry0, rx1, ry1 = x0 + dx, y0 + dy, x1 + dx, y1 + dy
    blk = np.ascontiguousarray(img[ry0:ry1, rx0:rx1])
    hsv = cv2.cvtColor(blk, cv2.COLOR_RGB2HSV)
    if spec.get("mask", "dark") == "dark":
        m = (hsv[..., 2] < spec.get("v_max", 120)).astype(np.uint8)
    else:
        white = (hsv[..., 1] < 80) & (hsv[..., 2] > 165)
        orange = (hsv[..., 0] >= 5) & (hsv[..., 0] <= 26) & (hsv[..., 1] > 130) & (hsv[..., 2] > 140)
        m = (white | orange).astype(np.uint8)
    m = cv2.dilate(m, np.ones((5, 5), np.uint8))
    clean = cv2.inpaint(blk, m, 6, cv2.INPAINT_TELEA)
    size = int(spec["size"])
    ss = 3
    lrgb, la = company_logo(size, 1.0, 0.0 if spec.get("no_ring") else 1.0,
                            line=tuple(spec.get("color", (255, 255, 255))), ring_rgb=spec.get("ring"))
    if spec.get("blur"):
        lrgb = cv2.GaussianBlur(lrgb, (0, 0), spec["blur"])
        la = cv2.GaussianBlur(la[..., 0], (0, 0), spec["blur"])[..., None]
    h, w = clean.shape[:2]
    gx, gy = (w - size) // 2 + spec.get("ox", 0), (h - size) // 2 + spec.get("oy", 0)
    out = clean.astype(np.float32)
    ya, yb, xa, xb = max(0, gy), min(h, gy + size), max(0, gx), min(w, gx + size)
    a_ = la[ya - gy:yb - gy, xa - gx:xb - gx] * spec.get("alpha", 1.0)
    out[ya:yb, xa:xb] = out[ya:yb, xa:xb] * (1 - a_) + lrgb[ya - gy:yb - gy, xa - gx:xb - gx] * a_
    img = img.copy()
    img[ry0:ry1, rx0:rx1] = np.clip(out, 0, 255).astype(np.uint8)
    return img


def _soften_patch(img, spec):
    """Blur and darken everything below spec["y0"] (source px) with a soft ramp,
    so unwanted small print becomes an out-of-focus luxury vignette."""
    h = img.shape[0]
    y0, feather = spec["y0"], spec.get("feather", 70)
    soft = cv2.GaussianBlur(img, (0, 0), spec.get("sigma", 16)).astype(np.float32) * spec.get("dark", 0.5)
    ramp = np.clip((np.arange(h, dtype=np.float32) - y0) / feather, 0, 1)[:, None, None]
    return (img.astype(np.float32) * (1 - ramp) + soft * ramp).astype(np.uint8)


def _grade_lut(g):
    """L curve for a grade: black lift then gamma, as an 8-bit LUT on OpenCV Lab L (0..255)."""
    x = np.arange(256, dtype=np.float32) / 255.0
    y = g.get("black", 0.0) + (1 - g.get("black", 0.0)) * np.power(x, g.get("gamma", 1.0))
    y = 0.5 + (y - 0.5) * g.get("contrast", 1.0)
    return np.clip(y * 255.0, 0, 255).astype(np.uint8)


def _grade(img, g, lut):
    """Tone and colour correction in Lab: L curve, chroma scale, a/b shift."""
    lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB)
    L = cv2.LUT(lab[..., 0], lut)
    ab = lab[..., 1:].astype(np.float32) - 128.0
    ab *= g.get("sat", 1.0)
    ab[..., 0] += g.get("a", 0.0)
    ab[..., 1] += g.get("b", 0.0)
    lab = np.dstack([L, np.clip(ab + 128.0, 0, 255).astype(np.uint8)])
    return cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)


def _keyed(keys, t):
    """keys: [(t, zoom, cx, cy), ...] -> smoothstep interpolation at t"""
    if t <= keys[0][0]:
        return keys[0][1:]
    for (ta, *va), (tb, *vb) in zip(keys, keys[1:]):
        if t <= tb:
            p = _ease((t - ta) / max(tb - ta, 1e-6), "inout")
            return tuple(a + (b - a) * p for a, b in zip(va, vb))
    return keys[-1][1:]


def render_clip_py(E, seg, out):
    """Frame-accurate clip render with sub-pixel animated zoom/pan (no stretching:
    one uniform scale), optional static patch, light sharpening on big upscales."""
    src = os.path.join(ROOT, seg["src"])
    sw, sh = probe_size(src)
    n = seg["frames"]
    dur = seg["dur"]
    base = max(E.W / sw, E.H / sh)
    z0 = seg.get("zoom", 1.0)
    z1 = seg.get("zoom_to", z0)
    cx0, cy0 = seg.get("cx", 0.5), seg.get("cy", 0.5)
    cx1, cy1 = seg.get("cx_to", cx0), seg.get("cy_to", cy0)
    t0, t1 = seg.get("zoom_t0", 0.0), seg.get("zoom_t1", dur)
    ease = seg.get("ease", "inout")
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-map", "0:v:0", "-vf",
                            f"trim=start={seg['tin']}:end={seg['tout'] + 0.25},setpts=PTS-STARTPTS,fps={E.FPS}",
                            "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{E.W}x{E.H}", "-r", str(E.FPS), "-i", "-", "-vf", "format=yuv420p",
                            "-c:v", "libx264", "-preset", "fast", *INTERMEDIATE_Q(E), out], stdin=subprocess.PIPE)
    patches = seg.get("patches") or ([seg["patch"]] if seg.get("patch") else [])
    pad_b = int(seg.get("pad_bottom", 0))
    swap_state = {}
    lift = seg.get("lift")
    lift_alpha = None
    grade_lut = None
    frozen = None
    ov_cache = {}
    last = None
    smax = 0
    pp_k = int(round(seg.get("tail_pingpong", 0) * E.FPS))      # when the footage runs out: bounce over its last seconds
    hist, eof, eof_k = [], False, 0                             # (instead of freezing the last frame)
    for i in range(n):
        buf = b"" if eof else dec.stdout.read(sw * sh * 3)
        if len(buf) == sw * sh * 3:
            last = np.frombuffer(buf, np.uint8).reshape(sh, sw, 3)
            if pp_k:
                hist.append(last)
                if len(hist) > pp_k:
                    hist.pop(0)
        elif pp_k and hist and len(hist) >= 2:
            eof = True
            Lh = len(hist)
            p_ = eof_k % (2 * (Lh - 1))
            last = hist[(Lh - 2 - p_) if p_ <= Lh - 2 else (p_ - (Lh - 2))]
            eof_k += 1
        img = last
        if pad_b:
            img = cv2.copyMakeBorder(np.ascontiguousarray(img), 0, pad_b, 0, 0, cv2.BORDER_REPLICATE)
        t = i / E.FPS
        for pt in patches:
            kind = pt.get("kind", "billboard")
            if kind == "billboard":
                img, _ = _billboard_patch(img.copy(), pt)
            elif kind == "reveal":
                img = _reveal_patch(img.copy(), pt, t)
            elif kind == "soften":
                img = _soften_patch(img, pt)
            elif kind == "fill_floor":
                img = _fill_floor(img, pt)
            elif kind == "logo_swap":
                img = _logo_swap(img, pt, swap_state, i)
        fz = seg.get("freeze_at")
        if fz is not None and t >= fz:
            if frozen is None:
                frozen = img.copy()
            img = frozen
        if seg.get("grade"):
            if grade_lut is None:
                grade_lut = _grade_lut(seg["grade"])
            img = _grade(np.ascontiguousarray(img), seg["grade"], grade_lut)
        if fz is not None and seg.get("drain_at") is not None and t >= seg["drain_at"]:
            # the colour drains out of the frozen frame: the success feeling stops
            kd = min(1.0, (t - seg["drain_at"]) / 0.18) * seg.get("drain", 0.6)
            gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)[..., None].astype(np.float32)
            img = np.clip(img.astype(np.float32) * (1 - kd) + gray * kd * 0.92, 0, 255).astype(np.uint8)
        if seg.get("keys"):
            z, cx, cy = _keyed(seg["keys"], fz if (fz is not None and t >= fz) else t)
        else:
            tz = fz if (fz is not None and t >= fz) else t
            p = _ease((tz - t0) / max(t1 - t0, 1e-3), ease)
            z = z0 + (z1 - z0) * p
            cx = cx0 + (cx1 - cx0) * p
            cy = cy0 + (cy1 - cy0) * p
        s = base * z
        smax = max(smax, s)
        ww, wh = E.W / s, E.H / s
        sh_g = sh + pad_b
        cxp = float(np.clip(cx * sw, ww / 2, sw - ww / 2))
        cyp = float(np.clip(cy * sh_g, wh / 2, sh_g - wh / 2))
        M = np.float32([[s, 0, E.W / 2 - s * cxp], [0, s, E.H / 2 - s * cyp]])
        fr = cv2.warpAffine(img, M, (E.W, E.H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
        if s > 1.7:
            bl = cv2.GaussianBlur(fr, (0, 0), 1.1)
            fr = cv2.addWeighted(fr, 1.5, bl, -0.5, 0)
        if lift:  # static graphic lifted from the source and re-placed in the safe area
            lx0, ly0, lx1, ly1 = lift["rect"]
            if lift_alpha is None:
                sys.path.insert(0, os.path.dirname(__file__))
                from overlay_lift import graphic_mask, static_graphic_rgba
                tw = int(lift["width"])
                th = int(round((ly1 - ly0) * tw / (lx1 - lx0)))
                static_g = None
                if lift.get("method") == "static":
                    # graphic rebuilt from the whole clip (fixed parts only), graded like the shot
                    rawc = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-map", "0:v:0", "-f", "rawvideo",
                                           "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
                    allf = np.frombuffer(rawc, np.uint8)
                    allf = allf[: len(allf) // (sw * sh * 3) * sw * sh * 3].reshape(-1, sh, sw, 3)
                    grgb, lift_alpha = static_graphic_rgba(allf, lift["rect"], dark=lift.get("dark", (18, 20, 26)))
                    if seg.get("grade"):
                        grgb = _grade(grgb, seg["grade"], _grade_lut(seg["grade"]))
                    static_g = cv2.resize(grgb, (tw, th), interpolation=cv2.INTER_LANCZOS4)
                    del allf, rawc
                else:
                    lift_alpha = graphic_mask(last, lift["rect"], lift["accents"], close=lift.get("close", 15),
                                             keep_n=lift.get("keep_n"))
                la = cv2.resize(lift_alpha, (tw, th), interpolation=cv2.INTER_LINEAR)
                sh_a = cv2.GaussianBlur(la, (0, 0), 9) * 0.45
                tx, ty = int(lift.get("cx", E.W / 2) - tw / 2), int(lift["y"])
            if static_g is not None:
                g = static_g
            else:
                g = cv2.resize(np.ascontiguousarray(img[ly0:ly1, lx0:lx1]), (tw, th), interpolation=cv2.INTER_LANCZOS4)
            if lift.get("opaque_dark") and static_g is None:
                # translucent dark panels would carry the old background with them: make them solid
                hsv_g = cv2.cvtColor(g, cv2.COLOR_RGB2HSV)
                keep = ((hsv_g[..., 1] < 70) & (hsv_g[..., 2] > 165)) | \
                       ((hsv_g[..., 0] <= 22) & (hsv_g[..., 1] >= 140) & (hsv_g[..., 2] >= 140))
                keep = cv2.GaussianBlur(cv2.dilate(keep.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32),
                                        (0, 0), 0.8)[..., None]
                dark = np.array(lift["opaque_dark"], np.float32)
                g = (g.astype(np.float32) * keep + (g.astype(np.float32) * 0.12 + dark * 0.88) * (1 - keep))
                g = np.clip(g, 0, 255).astype(np.uint8)
            reg = fr[ty:ty + th, tx:tx + tw].astype(np.float32)
            so = 7
            shadow = np.zeros_like(la)
            shadow[so:, :] = sh_a[:-so, :]
            reg = reg * (1 - shadow[..., None])
            reg = reg * (1 - la[..., None]) + g.astype(np.float32) * la[..., None]
            fr = fr.copy()
            fr[ty:ty + th, tx:tx + tw] = np.clip(reg, 0, 255).astype(np.uint8)
        if seg.get("overlays"):
            sys.path.insert(0, os.path.dirname(__file__))
            from overlays_v8 import OVERLAYS
            import overlays_v10  # noqa: F401  (registers its overlay kinds)
            import overlays_v11  # noqa: F401
            fr = np.ascontiguousarray(fr).copy()
            for ov in seg["overlays"]:
                if ov.get("track") == "red_marker":   # find the marker in the source frame, map it to the output
                    rx0, ry0, rx1, ry1 = ov["roi"]
                    hsv_r = cv2.cvtColor(np.ascontiguousarray(last[ry0:ry1, rx0:rx1]), cv2.COLOR_RGB2HSV)
                    red = (((hsv_r[..., 0] < 8) | (hsv_r[..., 0] > 172)) & (hsv_r[..., 1] > 150) & (hsv_r[..., 2] > 120)).astype(np.uint8)
                    ys_, xs_ = np.nonzero(red)
                    if len(xs_) > 30:
                        px, py = rx0 + xs_.mean(), ry0 + ys_.mean()
                        ov["_pos"] = (M[0, 0] * px + M[0, 2], M[1, 1] * py + M[1, 2])
                        ov["_scale"] = float(s)
                fr = OVERLAYS[ov["kind"]](fr, ov, seg["start"] + t, ov_cache)
        enc.stdin.write(np.ascontiguousarray(fr).tobytes())
    dec.stdout.read()
    dec.stdout.close()
    dec.wait()
    enc.stdin.close()
    enc.wait()
    seg["scale"] = round(smax, 3)


def slate_bg(E, seg, path):
    w, h = E.W, E.H
    yy = np.linspace(0, 1, h)[:, None]
    top = np.array([16, 26, 52], float)
    bot = np.array([6, 10, 24], float)
    img = top * (1 - yy[..., None]) + bot * yy[..., None]
    img = np.broadcast_to(img, (h, w, 3)).copy()
    # faint diagonal hatch = "placeholder"
    X, Yg = np.meshgrid(np.arange(w), np.arange(h))
    hatch = ((X + Yg) // 28) % 2 == 0
    img[hatch] += 4
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    # dashed frame
    m, dash, gap = 70, 26, 16
    col = (90, 110, 160)
    for x0 in range(m, w - m, dash + gap):
        d.line([(x0, m), (min(x0 + dash, w - m), m)], fill=col, width=3)
        d.line([(x0, h - m), (min(x0 + dash, w - m), h - m)], fill=col, width=3)
    for y0 in range(m, h - m, dash + gap):
        d.line([(m, y0), (m, min(y0 + dash, h - m))], fill=col, width=3)
        d.line([(w - m, y0), (w - m, min(y0 + dash, h - m))], fill=col, width=3)
    im.save(path)


def render_slate(E, seg, out):
    png = out.replace(".mp4", ".png")
    slate_bg(E, seg, png)
    run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", png, "-frames:v", str(seg["frames"]),
         "-r", str(E.FPS), "-vf", "format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-crf", "10",
         "-tune", "stillimage", out])


def smoothstep(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def render_endcard(E, seg, out):
    d = os.path.join(ROOT, "assets", "endcard")
    final = np.asarray(Image.open(os.path.join(d, "endcard_final.png")).convert("RGB")).astype(np.float32)
    clean = np.asarray(Image.open(os.path.join(d, "endcard_clean.png")).convert("RGB")).astype(np.float32)
    masks = {n: np.asarray(Image.open(os.path.join(d, f"mask_{n}.png"))).astype(np.float32)[..., None] / 255
             for n, *_ in E.ENDCARD_REVEAL}
    xs = np.arange(E.W, dtype=np.float32)[None, :, None]
    # background for the safe-area layout: the card's own tones, heavily blurred
    safe_bg = cv2.GaussianBlur(clean, (0, 0), 70) * 0.92
    edge_mask = np.zeros((E.H, E.W), np.float32)
    edge_mask[40:-40, 40:-40] = 1
    edge_mask = cv2.GaussianBlur(edge_mask, (0, 0), 22)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{E.W}x{E.H}", "-r", str(E.FPS), "-i", "-", "-vf", "format=yuv420p",
                          "-c:v", "libx264", "-preset", "fast", "-crf", "10", out], stdin=subprocess.PIPE)
    n = seg["frames"]
    for i in range(n):
        t = i / E.FPS
        A = np.zeros((E.H, E.W, 1), np.float32)
        for name, start, dur, mode in E.ENDCARD_REVEAL:
            if mode == "wipe_rtl":
                prog = smoothstep((t - start) / max(dur, 1e-3))
                edge = E.W + 60 - prog * (E.W + 120)
                a = np.clip((xs - edge) / 60 + 0.5, 0, 1) if t >= start else np.zeros_like(xs)
            else:
                a = np.float32(1.0 if dur == 0 and t >= start else smoothstep((t - start) / max(dur, 1e-3)))
            A = np.maximum(A, masks[name] * a)
        frame = clean * (1 - A) + final * A
        z = 1 + E.ENDCARD_PUSH * (t / seg["dur"])
        sfe = getattr(E, "ENDCARD_SAFE", None)
        if sfe:
            s = sfe["scale"] * z
            c_src = (sfe["content_top"] + sfe["content_bottom"]) / 2
            c_dst = (sfe["target_top"] + sfe["target_bottom"]) / 2
            M = np.float32([[s, 0, E.W / 2 - s * E.W / 2], [0, s, c_dst - s * c_src]])
            card = cv2.warpAffine(frame, M, (E.W, E.H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
            m = cv2.warpAffine(edge_mask, M, (E.W, E.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)[..., None]
            frame = card * m + safe_bg * (1 - m)
        else:
            M = cv2.getRotationMatrix2D((E.W / 2, E.H * 0.45), 0, z)
            frame = cv2.warpAffine(frame, M, (E.W, E.H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        p.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close()
    p.wait()


def render_endcard_v4(E, seg, out):
    """Two short clean cards: the yellow-brush fine print, then logo + tagline."""
    d = os.path.join(ROOT, "assets", "endcard")
    C = E.ENDCARD_V4
    bg = np.asarray(Image.open(os.path.join(d, "v4_bg.png")).convert("RGB")).astype(np.float32)
    if bg.shape[0] != E.H:  # other aspect ratios: take a band of the 9:16 background
        y0 = int(C.get("bg_y0", (bg.shape[0] - E.H) // 2))
        bg = np.ascontiguousarray(bg[y0:y0 + E.H, :E.W])

    def rgba(path, width=None):
        im = Image.open(path).convert("RGBA")
        if width:
            im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
        a = np.asarray(im).astype(np.float32)
        return a[..., :3], a[..., 3:4] / 255.0

    brush, brush_a = rgba(os.path.join(d, "v4_brush.png"), C["brush_width"])
    logo, logo_a = rgba(os.path.join(ROOT, "source", "images", "ainati_logo_original.webp"), C["logo_width"])
    tag, tag_a = rgba(os.path.join(d, C.get("tagline_file", "v4_tagline.png")))
    # soft gold glow behind the logo
    glow = np.zeros((E.H, E.W), np.float32)
    lx, ly = (E.W - logo.shape[1]) // 2, C["logo_y"] - logo.shape[0] // 2
    glow[ly:ly + logo.shape[0], lx:lx + logo.shape[1]] = logo_a[..., 0]
    glow = cv2.GaussianBlur(glow, (0, 0), 26)
    glow = (glow / (glow.max() + 1e-6))[..., None]
    gold = np.array([255, 186, 80], np.float32)

    def over(canvas, rgb, a, x, y, alpha=1.0, scale=1.0):
        if scale != 1.0:
            h, w = rgb.shape[:2]
            nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
            rgb = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_CUBIC)
            a = cv2.resize(a[..., 0], (nw, nh), interpolation=cv2.INTER_CUBIC)[..., None]
            x += (w - nw) // 2
            y += (h - nh) // 2
        h, w = rgb.shape[:2]
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(E.W, x + w), min(E.H, y + h)
        sub = canvas[y0:y1, x0:x1]
        aa = a[y0 - y:y1 - y, x0 - x:x1 - x] * alpha
        canvas[y0:y1, x0:x1] = sub * (1 - aa) + rgb[y0 - y:y1 - y, x0 - x:x1 - x] * aa
        return canvas

    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{E.W}x{E.H}", "-r", str(E.FPS), "-i", "-", "-vf", "format=yuv420p",
                            "-c:v", "libx264", "-preset", "fast", *INTERMEDIATE_Q(E), out], stdin=subprocess.PIPE)
    split, xf = C["card1_dur"], C["crossfade"]
    bx = (E.W - brush.shape[1]) // 2
    by = C["brush_y"] - brush.shape[0] // 2
    xs = np.arange(brush.shape[1], dtype=np.float32)[None, :, None]
    for i in range(seg["frames"]):
        t = i / E.FPS
        # card 1: brush painted in right-to-left, slow settle
        c1 = bg.copy()
        prog = smoothstep(t / C["wipe"])
        edge = brush.shape[1] * (1 - prog) - 40
        wipe = np.clip((xs - edge) / 40, 0, 1)
        c1 = over(c1, brush, brush_a * wipe, bx, by, scale=1.0 + 0.03 * min(t / split, 1))
        # card 2: logo, then tagline
        t2 = t - split
        c2 = bg.copy()
        if t2 > -xf:
            la = smoothstep((t2 + xf) / 0.35)
            c2 = c2 * (1 - 0.18 * glow * la) + gold * (0.18 * glow * la)
            c2 = over(c2, logo, logo_a, lx, ly, alpha=la, scale=0.96 + 0.04 * smoothstep((t2 + xf) / 0.6))
            ta = smoothstep((t2 - C["tagline_delay"]) / 0.35)
            c2 = over(c2, tag, tag_a, 0, C["tagline_y"] - tag.shape[0] // 2, alpha=ta)
        k = smoothstep((t - split + xf) / xf) if xf > 0 else float(t >= split)
        if t2 > -xf:  # slow 2% push on the logo card so it never sits frozen
            z2 = 1 + 0.02 * max(0.0, t2) / max(seg["dur"] - split, 1e-3)
            M2 = cv2.getRotationMatrix2D((E.W / 2, C["logo_y"]), 0, z2)
            c2 = cv2.warpAffine(c2, M2, (E.W, E.H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        frame = c1 * (1 - k) + c2 * k
        enc.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
    enc.stdin.close()
    enc.wait()


def _title_rgba(E, C):
    """White Heebo Black title, centred lines, soft shadow."""
    from PIL import ImageFont
    font = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", C.get("title_font", "Heebo-Black.ttf")), C["title_size"])
    lines = C["title_lines"]
    lh = int(C["title_size"] * C.get("title_leading", 1.12))
    hgt = lh * len(lines) + 40
    img = Image.new("RGBA", (E.W, hgt), (0, 0, 0, 0))
    sh = Image.new("RGBA", (E.W, hgt), (0, 0, 0, 0))
    d, ds = ImageDraw.Draw(img), ImageDraw.Draw(sh)
    for k, ln in enumerate(lines):
        y = 20 + lh * k + lh // 2
        ds.text((E.W // 2 + 3, y + 5), ln, font=font, fill=(0, 0, 0, 170), anchor="mm", direction="rtl", language="he")
        d.text((E.W // 2, y), ln, font=font, fill=(255, 255, 255, 255), anchor="mm", direction="rtl", language="he")
    sh = sh.filter(ImageFilter.GaussianBlur(7))
    out = Image.alpha_composite(sh, img)
    a = np.asarray(out).astype(np.float32)
    return a[..., :3], a[..., 3:4] / 255.0


def render_endcard_v7(E, seg, out):
    """Clean end slide: title -> (+brush_t) fine print wiped in -> crossfade to logo + tagline."""
    d = os.path.join(ROOT, "assets", "endcard")
    C = E.ENDCARD_V7
    bg = np.asarray(Image.open(os.path.join(d, "v4_bg.png")).convert("RGB")).astype(np.float32)

    def rgba(path, width=None):
        im = Image.open(path).convert("RGBA")
        if width:
            im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
        a = np.asarray(im).astype(np.float32)
        return a[..., :3], a[..., 3:4] / 255.0

    title, title_a = _title_rgba(E, C)
    brush, brush_a = rgba(os.path.join(d, C["brush_file"]), C["brush_width"])
    logo, logo_a = rgba(os.path.join(ROOT, "source", "images", "ainati_logo_original.webp"), C["logo_width"])
    tag, tag_a = rgba(os.path.join(d, C["tagline_file"]))
    glow = np.zeros((E.H, E.W), np.float32)
    lx, ly = (E.W - logo.shape[1]) // 2, C["logo_y"] - logo.shape[0] // 2
    glow[ly:ly + logo.shape[0], lx:lx + logo.shape[1]] = logo_a[..., 0]
    glow = cv2.GaussianBlur(glow, (0, 0), 26)
    glow = (glow / (glow.max() + 1e-6))[..., None]
    gold = np.array([255, 186, 80], np.float32)

    def over(canvas, rgb, a, x, y, alpha=1.0, scale=1.0):
        if scale != 1.0:
            h, w = rgb.shape[:2]
            nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
            rgb = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_CUBIC)
            a = cv2.resize(a[..., 0], (nw, nh), interpolation=cv2.INTER_CUBIC)[..., None]
            x += (w - nw) // 2
            y += (h - nh) // 2
        h, w = rgb.shape[:2]
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(E.W, x + w), min(E.H, y + h)
        aa = a[y0 - y:y1 - y, x0 - x:x1 - x] * alpha
        canvas[y0:y1, x0:x1] = canvas[y0:y1, x0:x1] * (1 - aa) + rgb[y0 - y:y1 - y, x0 - x:x1 - x] * aa
        return canvas

    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{E.W}x{E.H}", "-r", str(E.FPS), "-i", "-", "-vf", "format=yuv420p",
                            "-c:v", "libx264", "-preset", "fast", *INTERMEDIATE_Q(E), out], stdin=subprocess.PIPE)
    ty = C["title_y"] - title.shape[0] // 2
    bx, by = (E.W - brush.shape[1]) // 2, C["brush_y"] - brush.shape[0] // 2
    xs = np.arange(brush.shape[1], dtype=np.float32)[None, :, None]
    split, xf = C["card2_t"], C["crossfade"]
    for i in range(seg["frames"]):
        t = i / E.FPS
        c1 = bg.copy()
        tin = C.get("title_in", 0.12)
        ta = smoothstep(t / tin) if tin > 0 else 1.0
        c1 = over(c1, title, title_a, 0, ty, alpha=ta, scale=1.0 + 0.04 * (1 - smoothstep(t / 0.3)))
        tb = t - C["brush_t"]
        if tb > 0:
            prog = smoothstep(tb / C["wipe"])
            edge = brush.shape[1] * (1 - prog) - 40
            wipe = np.clip((xs - edge) / 40, 0, 1)
            c1 = over(c1, brush, brush_a * wipe, bx, by)
        t2 = t - split
        frame = c1
        if t2 > -xf:
            c2 = bg.copy()
            la = smoothstep((t2 + xf) / 0.35)
            c2 = c2 * (1 - 0.18 * glow * la) + gold * (0.18 * glow * la)
            c2 = over(c2, logo, logo_a, lx, ly, alpha=la, scale=0.96 + 0.04 * smoothstep((t2 + xf) / 0.6))
            tga = smoothstep((t2 - C["tagline_delay"]) / 0.3)
            c2 = over(c2, tag, tag_a, 0, C["tagline_y"] - tag.shape[0] // 2, alpha=tga)
            k = smoothstep((t2 + xf) / xf)
            frame = c1 * (1 - k) + c2 * k
        # slow push over the whole slide so it never sits frozen
        z = 1.0 + C.get("push", 0.025) * t / max(seg["dur"], 1e-3)
        M = cv2.getRotationMatrix2D((E.W / 2, C.get("push_y", 860)), 0, z)
        frame = cv2.warpAffine(np.ascontiguousarray(frame, dtype=np.float32), M, (E.W, E.H),
                               flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        enc.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
    enc.stdin.close()
    enc.wait()


def make_logo_png(E, path):
    logo = Image.open(os.path.join(ROOT, "source", "images", "ainati_logo_original.webp")).convert("RGBA")
    w = E.LOGO["width"]
    h = round(logo.height * w / logo.width)
    logo = logo.resize((w, h), Image.LANCZOS)
    pad = 12
    canvas = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    a = logo.split()[3]
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    shadow_alpha = Image.new("L", canvas.size, 0)
    shadow_alpha.paste(a, (pad + 2, pad + 3))
    shadow_alpha = shadow_alpha.filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(v * 0.55))
    sh.putalpha(shadow_alpha)
    canvas = Image.alpha_composite(canvas, sh)
    canvas.alpha_composite(logo, (pad, pad))
    op = E.LOGO["opacity"]
    alpha = canvas.split()[3].point(lambda v: int(v * op))
    canvas.putalpha(alpha)
    canvas.save(path)
    return pad


# ======================================================================= captions
def ass_time(t):
    t = max(0, t)
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


COL = {"yellow": "&H0000D4FF&", "red": "&H00303BFF&", "white": "&H00FFFFFF&"}


def tokenize(text):
    toks = []
    for part in text.replace("\\N", " \\N ").replace("\\P", " \\P ").split(" "):
        if part:
            toks.append(part)
    return toks


def word_weight(w):
    letters = len(re.sub(r"[^֐-׿A-Za-z0-9]", "", w))
    pause = 0.0
    if w.endswith("..."):
        pause = 0.35
    elif w.endswith(","):
        pause = 0.12
    elif w[-1:] in "!?.":
        pause = 0.05
    return 0.06 + 0.068 * letters, pause


def estimate_words(text, start):
    """Draft-only: estimated word onsets for a VO line (no narration available)."""
    times = []
    t = start
    for tok in tokenize(text):
        if tok in ("\\N", "\\P"):
            continue
        d, pause = word_weight(tok)
        times.append((tok, t, t + d))
        t += d + pause
    return times, t


def _caption_block_events(E, lines, blocks, cfg, cols, total):
    """V13 captions. A block is one or more consecutive narration lines stacked in one caption: the newest line is
    bright, the earlier ones dimmed, so the viewer reads at their own pace while the narrator goes on. Words still
    appear on the narrator's word onsets (never before). The block stays on the screen for `dwell` seconds counted
    from the moment its last word is FULLY visible (onset + the fade-in), or until `end` when given."""
    fade_s = (cfg.get("fade_in", 80) if cfg else 80) / 1000.0
    dim_colour = (cfg or {}).get("stack_dim_colour", "&H00C4C4C4&")
    big_sz, base_sz = (cfg or {}).get("big_size", 146), (cfg or {}).get("size", 100)
    big_b, base_b = (cfg or {}).get("outline", 5) + 2, (cfg or {}).get("outline", 5)
    events = []
    for blk in blocks:
        L = [lines[i] for i in blk["lines"]]
        toks = [[t for t in tokenize(l["text"])] for l in L]
        nwords = [sum(1 for t in tk if t not in ("\\N", "\\P")) for tk in toks]
        steps = []
        for j, l in enumerate(L):
            for st in range(nwords[j]):
                steps.append((l["words"][st][1], j, st))
        steps.sort()
        last_on = L[-1]["words"][-1][1]
        end = blk.get("end") or (last_on + fade_s + blk["dwell"])
        end = min(end, total)
        for k, (s0, j, st) in enumerate(steps):
            e0 = steps[k + 1][0] if k + 1 < len(steps) else end
            if e0 - s0 < 0.01:
                continue
            rows = []
            for jj, l in enumerate(L):
                big = l["opt"].get("big")
                parts, wi = [], 0
                for tok in toks[jj]:
                    if tok == "\\P":
                        continue
                    if tok == "\\N":
                        parts.append("\\N")
                        continue
                    colour = cols.get(l["hl"].get(tok, "white"), cols["white"])
                    if jj < j:
                        tag = "{\\alpha&H00&}"                       # older line: full opacity, a softer colour
                        if tok not in l["hl"]:
                            colour = dim_colour
                    elif jj > j or wi > st:
                        tag = "{\\alpha&HFF&}"
                    elif wi == st and fade_s > 0:
                        tag = "{\\alpha&HFF&\\t(0,%d,\\alpha&H00&)}" % int(fade_s * 1000)
                    else:
                        tag = "{\\alpha&H00&}"
                    parts.append(f"{tag}{{\\c{colour}}}{tok}")
                    wi += 1
                row = " ".join(parts).replace(" \\N ", "\\N")
                if big:
                    row = "{\\fs%d\\bord%d}" % (big_sz, big_b) + row + "{\\fs%d\\bord%d}" % (base_sz, base_b)
                rows.append(row)
            txt = "\\N".join(rows)
            if cfg and cfg.get("blur"):
                txt = "{\\blur%.1f}" % cfg["blur"] + txt
            events.append((s0, e0, "Cap", txt, 0))
    return events


def build_captions(E, by_id, total, words_override=None):
    lines = []
    for i, (seg, off, text, hl, opt) in enumerate(E.VO):
        start = at(by_id, seg, off)
        words, end = estimate_words(text, start)
        lines.append(dict(idx=i, text=text, hl=hl, opt=opt, start=start, end=end, words=words))
    if words_override:  # real word times (narration seconds) re-anchored to each line's placement
        for ln, real in zip(lines, words_override["lines"]):
            t0 = real[0]["start"]
            anchor = ln["start"]
            # captions lead the voice by CAPTIONS["lead"] seconds (default 2 frames); V11 uses 0: a word is never
            # on the screen before the narrator says it
            lead = (getattr(E, "CAPTIONS", None) or {}).get("lead", 0.066)
            ln["words"] = [(w["w"], anchor + w["start"] - t0 - lead, anchor + w["end"] - t0) for w in real]
            ln["end"] = anchor + real[-1]["end"] - t0
    events = []
    cfg = getattr(E, "CAPTIONS", None)
    cols = cfg["colors"] if cfg else COL
    blocks = getattr(E, "CAPTION_BLOCKS", None)
    if blocks:
        return _caption_block_events(E, lines, blocks, cfg, cols, total), lines
    shown = [l for l in lines if l["opt"].get("caption", True) and not l["opt"].get("drop")]
    cuts = sorted(sg["start"] for sg in by_id.values())
    for k, ln in enumerate(shown):
        # next caption's first word appears slightly before its line start (caption lead)
        nxt = min(w[1] for w in shown[k + 1]["words"]) if k + 1 < len(shown) else total
        # minimum display 0.7 s, but never into the next caption
        cap_end = min(nxt - 0.04, max(ln["end"] + ln["opt"].get("hold", 0.55), ln["start"] + 0.7))
        if cfg and cfg.get("stop_at_cuts"):  # never carry a caption over a cut into the next shot
            nc = next((c for c in cuts if c > ln["end"] - 0.01), None)
            if nc is not None:
                cap_end = min(cap_end, max(nc - 0.03, ln["end"] + 0.08))
        opt = ln["opt"]
        if opt.get("big"):
            style = "Big"
        elif opt.get("punch") and cfg:
            style = "Punch"
        else:
            style = "Cap"
        default = (cfg["punch_color"] if style == "Punch" else "white") if cfg else "white"
        mv = opt.get("marginv", 0)
        toks = tokenize(ln["text"])
        page, tok_page = 0, []
        for tok in toks:
            if tok == "\\P":
                page += 1
            tok_page.append(page)
        word_pages = [tp for tok, tp in zip(toks, tok_page) if tok not in ("\\N", "\\P")]
        onsets = [w[1] for w in ln["words"]]
        for step in range(len(onsets)):
            s = onsets[step]
            e = onsets[step + 1] if step + 1 < len(onsets) else cap_end
            if e - s < 0.01:
                continue
            parts = []
            wi = 0
            cur = word_pages[step]            # a long line can be split in pages (\\P): only the current page is shown
            for tok, tp in zip(toks, tok_page):
                if tok == "\\P":
                    continue
                if tok == "\\N":
                    if tp == cur:
                        parts.append("\\N")
                    continue
                if tp == cur:
                    colour = cols.get(ln["hl"].get(tok, default), cols["white"])
                    if wi > step:
                        tag = "{\\alpha&HFF&}"
                    elif wi == step and cfg and cfg.get("fade_in"):
                        tag = "{\\alpha&HFF&\\t(0,%d,\\alpha&H00&)}" % cfg["fade_in"]
                    else:
                        tag = "{\\alpha&H00&}"
                    parts.append(f"{tag}{{\\c{colour}}}{tok}")
                wi += 1
            txt = " ".join(parts).replace(" \\N ", "\\N")
            if style in ("Big", "Punch") and step == 0:
                txt = "{\\fscx76\\fscy76\\t(0,130,\\fscx100\\fscy100)}" + txt
            if cfg and cfg.get("blur"):
                txt = "{\\blur%.1f}" % cfg["blur"] + txt
            if opt.get("top"):  # caption anchored to the top (MarginV = distance from the top)
                txt = "{\\an8}" + txt
            events.append((s, e, style, txt, mv))
    return events, lines


def write_ass(E, segs, events, path, draft=True):
    cfg = getattr(E, "CAPTIONS", None)
    if cfg:
        o, sh = cfg["outline_color"], cfg["shadow_color"]
        cap_styles = (
            f"Style: Cap,{cfg['font']},{cfg['size']},&H00FFFFFF,&H00FFFFFF,{o},{sh},0,0,0,0,100,100,0,0,1,{cfg['outline']},{cfg['shadow']},2,{cfg['margin_l']},{cfg['margin_r']},{cfg['margin_v']},-1\n"
            f"Style: Punch,{cfg['font']},{cfg['punch_size']},&H00FFFFFF,&H00FFFFFF,{o},{sh},0,0,0,0,100,100,0,0,1,{cfg['outline'] + 1},{cfg['shadow']},2,{cfg['margin_l']},{cfg['margin_r']},{cfg['margin_v']},-1\n"
            f"Style: Big,{cfg['font']},{cfg['big_size']},&H00FFFFFF,&H00FFFFFF,{o},{sh},0,0,0,0,100,100,0,0,1,{cfg['outline'] + 2},{cfg['shadow'] + 1},2,{cfg['margin_l']},{cfg['margin_r']},{cfg['margin_v']},-1\n")
    else:
        cap_styles = ("Style: Cap,Heebo Black,76,&H00FFFFFF,&H00FFFFFF,&H00141414,&H96000000,0,0,0,0,100,100,0,0,1,6,3,2,110,170,520,-1\n"
                      "Style: Big,Heebo Black,118,&H00FFFFFF,&H00FFFFFF,&H00141414,&H96000000,0,0,0,0,100,100,0,0,1,8,4,2,110,170,520,-1\n")
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {E.W}
PlayResY: {E.H}
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
{cap_styles}Style: SlateTitle,Heebo Bold,56,&H00F0F0F0,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,80,80,0,-1
Style: SlateDesc,Heebo Medium,42,&H00C8B4A0,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,80,80,0,-1
Style: Draft,Heebo Bold,28,&H00FFFFFF,&H00FFFFFF,&H7A000000,&H7A000000,0,0,0,0,100,100,0,0,3,10,0,7,40,40,0,-1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    rows = []
    for s, e, style, txt, mv in events:
        rows.append(f"Dialogue: 1,{ass_time(s)},{ass_time(e)},{style},,0,0,{mv},,{txt}")
    for sg in segs:
        if sg["kind"] == "slate":
            s, e = sg["start"], sg["start"] + sg["dur"]
            rows.append(f"Dialogue: 0,{ass_time(s)},{ass_time(e)},SlateTitle,,0,0,0,,{{\\pos(540,700)}}{sg['title']}")
            desc = sg["desc"].replace("\n", "\\N")
            rows.append(f"Dialogue: 0,{ass_time(s)},{ass_time(e)},SlateDesc,,0,0,0,,{{\\pos(540,840)}}{desc}")
    if draft and E.DRAFT_LABEL:
        total = segs[-1]["start"] + segs[-1]["dur"]
        t_draft_end = next((sg["start"] for sg in segs if sg["kind"] in ("endcard", "endcard_v4", "endcard_v7", "endslate_v8", "endslate_v9", "endslate_v9_sq")), total)
        rows.append(f"Dialogue: 2,{ass_time(0)},{ass_time(t_draft_end)},Draft,,0,0,0,,{{\\an7\\pos(44,140)}}{E.DRAFT_LABEL}")
    with open(path, "w", encoding="utf-8") as f:
        f.write(hdr + "\n".join(rows) + "\n")


# ======================================================================= audio
def load_wav(path):
    x, sr = sf.read(path, always_2d=True)
    assert sr == SR, path
    if x.shape[1] == 1:
        x = np.repeat(x, 2, axis=1)
    return x


def db(g):
    return 10 ** (g / 20)


def mix_audio(E, by_id, total, narration=None, vo_spans=None, words=None):
    n = int(round((total + 0.5) * SR))
    music = np.zeros((n, 2))
    sfx = np.zeros((n, 2))
    cache = {}

    def get(kind, name):
        key = (kind, name)
        if key not in cache:
            cache[key] = load_wav(os.path.join(ROOT, "assets", kind, name + ".wav"))
        return cache[key]

    def put(buf, x, t0, gain, fin=0.0, fout=0.0):
        x = x.copy()
        if fin > 0:
            k = min(len(x), int(fin * SR))
            x[:k] *= np.linspace(0, 1, k)[:, None]
        if fout > 0:
            k = min(len(x), int(fout * SR))
            x[-k:] *= np.linspace(1, 0, k)[:, None] ** 2
        i0 = int(round(t0 * SR))
        i1 = min(n, i0 + len(x))
        buf[i0:i1] += x[: i1 - i0] * gain

    for ev in E.MUSIC:
        seg, off, cue, cfrom, stop, gdb, fin, fout = ev[:8]
        mopt = ev[8] if len(ev) > 8 else {}
        t0 = at(by_id, seg, off)
        full = get("music", cue)[int(cfrom * SR):]
        x = full
        if stop:
            t1 = at(by_id, *stop)
            L = int((t1 - t0) * SR)
            ts = mopt.get("tapestop", 0.0)
            if ts > 0:  # the music "runs down": playback speed falls from 1 to 0
                T = int(ts * SR)
                head = full[: L - T]
                tt = np.arange(T) / SR
                pos = (L - T) + (tt - tt ** 2 / (2 * ts)) * SR
                idx = np.arange(len(full))
                tail = np.stack([np.interp(pos, idx, full[:, c]) for c in range(2)], axis=1)
                tail *= np.linspace(1, 0.6, T)[:, None]
                x = np.concatenate([head, tail])
            else:
                x = full[:L]
        x = x.copy()
        if "lowpass" in mopt:  # muffled, as if playing in another room
            x = signal.sosfilt(signal.butter(4, mopt["lowpass"], fs=SR, output="sos"), x, axis=0)
        if "ramp" in mopt:  # gain build: (db_start, db_end, seconds)
            a, b, rd = mopt["ramp"]
            k = min(len(x), int(rd * SR))
            env = np.full(len(x), db(b))
            env[:k] = db(np.linspace(a, b, k))
            x *= env[:, None]
        put(music, x, t0, db(gdb), fin, fout)

    sfx_duck = np.zeros((n, 2))
    for ev in E.SFX:
        seg, off, name, gdb, frm, dur = ev[:6]
        sopt = ev[6] if len(ev) > 6 else {}
        t0 = at(by_id, seg, off)
        if name.startswith("@clip:"):
            x = clip_audio(name[6:], sopt)
        else:
            x = get("sfx", name)
        x = x[int(frm * SR):]
        if dur:
            x = x[: int(dur * SR)]
            fo = min(0.4, dur / 3) if not name.startswith("@clip:") else 0.03
        else:
            fo = 0.01
        fo = sopt.get("fout", fo)
        fi = sopt.get("fin", 0.01 if name.startswith("room") else 0.0)
        put(sfx_duck if sopt.get("duck") else sfx, x, t0, db(gdb), fi, fo)

    # ducking: music dips under the voice (real narration envelope, or the
    # estimated VO spans in draft mode so SFX/music balance matches the final)
    if narration is not None:
        vo = np.zeros((n, 2))
        prev_end = -1.0
        for i, (seg, off, _t, _h, opt) in enumerate(E.VO):
            if opt.get("drop"):
                continue
            c0, c1 = words["chunks"][i]
            w0 = words["lines"][i][0]["start"]
            t_place = at(by_id, seg, off) - (w0 - c0)
            speech_start = at(by_id, seg, off)
            if speech_start < prev_end + 0.05:
                print(f"  WARNING: VO line {i} starts {prev_end - speech_start:+.2f}s into the previous line's speech")
            w1 = words["lines"][i][-1]["end"]
            if getattr(E, "TIGHT_VO", False):
                # keep only as much breath/room around the words as the edit leaves free
                prev_gap = speech_start - prev_end if prev_end > 0 else 1.0
                nxt = next((j for j in range(i + 1, len(E.VO)) if not E.VO[j][4].get("drop")), None)
                next_gap = (at(by_id, E.VO[nxt][0], E.VO[nxt][1]) - (speech_start + w1 - w0)) if nxt is not None else 1.0
                c0 = max(c0, w0 - max(0.02, min(w0 - c0, prev_gap * 0.5)))
                c1 = min(c1, w1 + max(0.04, min(c1 - w1, next_gap * 0.6)))
                t_place = speech_start - (w0 - c0)
            chunk = narration[int(c0 * SR):int(c1 * SR)].copy() * db(opt.get("gain_db", 0.0))
            k = int(0.008 * SR)
            chunk[:k] *= np.linspace(0, 1, k)[:, None]
            k2 = int(0.015 * SR)
            chunk[-k2:] *= np.linspace(1, 0, k2)[:, None]
            i0 = int(round(t_place * SR))
            if i0 < 0:
                chunk = chunk[-i0:]
                i0 = 0
            vo[i0:i0 + len(chunk)] += chunk[: max(0, n - i0)]
            prev_end = speech_start + words["lines"][i][-1]["end"] - w0
        env = np.abs(signal.hilbert(vo.mean(1)))
        env = signal.sosfilt(signal.butter(2, 8, fs=SR, output="sos"), env)
        talk = (env > db(-38)).astype(float)
        for a, b in (vo_spans or []):  # extra dips (e.g. key SFX with no voice)
            talk[int(a * SR):int(b * SR)] = 1.0
    else:
        vo = np.zeros((n, 2))
        talk = np.zeros(n)
        for a, b in (vo_spans or []):
            talk[int(a * SR):int(b * SR)] = 1.0
    g = smooth_gate(talk, 0.03, 0.18)
    gain = db(DUCK_DB) ** g  # fixed dip under the voice
    if narration is not None:
        # dynamic part: keep the music at least VO_OVER_MUSIC_DB under the voice's short-term level
        rate = 100
        step = SR // rate
        nfr = n // step

        def env(x):
            p = (x.mean(1)[: nfr * step] ** 2).reshape(nfr, step).mean(1)
            k = 15  # 150 ms window
            p = np.convolve(p, np.ones(k) / k, mode="same")
            return np.sqrt(p + 1e-12)

        ve, me = env(vo), env(music * db(MUSIC_BUS_DB))
        ratio = np.full(nfr, VO_OVER_MUSIC_DB)
        for sg_, of_, du_, r_ in getattr(E, "DUCK_OVERRIDES", []):
            a_ = int(at(by_id, sg_, of_) * rate)
            ratio[a_:a_ + int(du_ * rate)] = r_
        req = np.clip(ve * db(-ratio) / me, 0.02, 1.0)
        req[ve < db(-50)] = 1.0
        # attack 30 ms / release 180 ms on the required gain
        out = np.empty_like(req)
        st = 1.0
        a_att, a_rel = np.exp(-1 / (0.03 * rate)), np.exp(-1 / (0.18 * rate))
        for i, v in enumerate(req):
            c = a_att if v < st else a_rel
            st = c * st + (1 - c) * v
            out[i] = st
        dyn = np.interp(np.arange(n) / step, np.arange(nfr), out)
        gain = np.minimum(gain, dyn)
    music *= gain[:, None]
    sfx += sfx_duck * gain[:, None]
    STEMS.update(vo=vo, music=music * db(MUSIC_BUS_DB), sfx=sfx * db(-3))
    return vo + music * db(MUSIC_BUS_DB) + sfx * db(-3)


STEMS = {}
DUCK_DB = -16.0  # music under the voice
MUSIC_BUS_DB = -7.0
VO_OVER_MUSIC_DB = 13.0


def clip_audio(rel_path, opt):
    """Original clip sound (e.g. effort sounds, foley) kept only where it has events:
    voice-band gate, band-limited. Background bed and music are dropped."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ROOT, rel_path), "-vn", "-ac", "2",
                          "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
    lo, hi = opt.get("band", (120, 9000))
    x = signal.sosfilt(signal.butter(4, [lo, hi], btype="band", fs=SR, output="sos"), x, axis=0)
    v = signal.sosfilt(signal.butter(4, [300, 3000], btype="band", fs=SR, output="sos"), x.mean(1))
    hop = int(0.01 * SR)
    nf = len(v) // hop
    e = 20 * np.log10(np.sqrt((v[: nf * hop] ** 2).reshape(nf, hop).mean(1)) + 1e-9)
    gate = (e > opt.get("gate_db", -26)).astype(float)
    gate = np.convolve(gate, np.ones(13), mode="same") > 0  # hold +-60 ms
    g = np.convolve(gate.astype(float), np.ones(3) / 3, mode="same")
    g = np.interp(np.arange(len(x)) / hop, np.arange(nf), g)
    return x * g[:, None]


def smooth_gate(target, att, rel, rate=1000):
    """Attack/release smoothing of a 0..1 gate, computed at a 1 kHz control rate."""
    step = SR // rate
    t = target[::step]
    a_att, a_rel = np.exp(-1 / (att * rate)), np.exp(-1 / (rel * rate))
    out = np.empty_like(t)
    st = 0.0
    for i, v in enumerate(t):
        c = a_att if v > st else a_rel
        st = c * st + (1 - c) * v
        out[i] = st
    return np.interp(np.arange(len(target)) / step, np.arange(len(out)), out)


def true_peak_limit(x, ceiling_db=-1.5, look_ms=5.0, release_ms=80.0):
    ceiling = db(ceiling_db)
    up = signal.resample_poly(x, 4, 1, axis=0)
    pk = np.abs(up).max(axis=1).reshape(-1, 4).max(axis=1)[: len(x)]
    pk = np.pad(pk, (0, len(x) - len(pk)), constant_values=0)
    need = np.minimum(1.0, ceiling / np.maximum(pk, 1e-9))
    la = int(look_ms / 1000 * SR)
    # lookahead: min over the upcoming window
    from scipy.ndimage import minimum_filter1d
    need = minimum_filter1d(need, size=2 * la + 1, origin=0)
    rel = np.exp(-1 / (release_ms / 1000 * SR))
    g = np.empty_like(need)
    s = 1.0
    for i in range(len(need)):
        s = need[i] if need[i] < s else rel * s + (1 - rel) * need[i]
        g[i] = s
    return x * g[:, None]


def measure_tp(x):
    up = signal.resample_poly(x, 4, 1, axis=0)
    return 20 * np.log10(np.abs(up).max() + 1e-12)


def master(mix, target=-14.0, ceiling=-2.0):
    meter = pyln.Meter(SR)
    for _ in range(4):
        L = meter.integrated_loudness(mix)
        mix = mix * db(target - L)
        mix = true_peak_limit(mix, ceiling)
    L = meter.integrated_loudness(mix)
    return mix, L, measure_tp(mix)


# ======================================================================= main
def main():
    edit_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "edit", "edit_v1.py")
    out_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "renders", "draft_v1.mp4")
    E = load_edit(edit_path)
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    segs, by_id, total = build_timeline(E)

    # narration (final version only)
    nar_path = os.path.join(ROOT, getattr(E, "NARRATION_WAV", "source/audio/narration.wav"))
    words_path = os.path.join(ROOT, getattr(E, "NARRATION_WORDS", "edit/narration_words.json"))
    narration, words = None, None
    if os.path.exists(nar_path) and os.path.exists(words_path):
        narration = load_wav(nar_path)
        words = json.load(open(words_path, encoding="utf-8"))
    draft = narration is None

    print(f"timeline {total:.2f}s, {len(segs)} segments, draft={draft}")
    parts = []
    import hashlib
    for i, sg in enumerate(segs):
        out = os.path.join(BUILD, f"seg_{i:02d}_{sg['id']}.mp4")
        # cache: skip segments whose picture recipe is unchanged since the last render
        recipe = json.dumps({k: v for k, v in sg.items() if k not in ("start", "start_f")}, sort_keys=True, default=str)
        recipe += json.dumps([E.W, E.H, E.FPS, getattr(E, "LOSSLESS_INTERMEDIATES", False),
                              getattr(E, "ENDCARD_V4", None), getattr(E, "ENDCARD_REVEAL", None),
                              getattr(E, "ENDCARD_V7", None), getattr(E, "ENDSLATE_V8", None),
                              # slate / hook settings only matter to their own segments (a tweak must not re-render the clips)
                              getattr(E, "ENDSLATE_V9", None) if sg["kind"] in ("endslate_v9", "endslate_v9_sq", "endcard_v7") or not (getattr(E, "HOOK_V11", None) or getattr(E, "HOOK_V12", None)) else None,
                              getattr(E, "HOOK_V11", None) if sg["kind"] == "hook_v11" else None,
                              getattr(E, "HOOK_V12", None) if sg["kind"] in ("hook_v12", "hook_v12_sq") else None,
                              getattr(E, "GRAPHICS_REV", 0)], default=str)
        key = hashlib.sha1(recipe.encode()).hexdigest()
        keyf = out + ".key"
        if os.path.exists(out) and os.path.exists(keyf) and open(keyf).read() == key:
            parts.append(out)
            print(f"  seg {sg['id']:>5}  {sg['start']:6.2f}s  {sg['dur']:5.2f}s  {sg['kind']}  (cached)")
            continue
        if sg["kind"] == "clip":
            if getattr(E, "PY_CLIPS", False) or any(k in sg for k in ("zoom_to", "cx_to", "cy_to", "patch")):
                render_clip_py(E, sg, out)
            else:
                render_clip(E, sg, out)
        elif sg["kind"] == "slate":
            render_slate(E, sg, out)
        elif sg["kind"] == "endcard_v4":
            render_endcard_v4(E, sg, out)
        elif sg["kind"] == "endcard_v7":
            render_endcard_v7(E, sg, out)
        elif sg["kind"] in ("hook_v12_sq", "endslate_v9_sq"):
            # the 9:16 card is rendered as designed, then a 1080x1080 window is cut out of it (crop_y = its top row)
            sys.path.insert(0, os.path.dirname(__file__))
            tmp = out + ".tall.mp4"
            if sg["kind"] == "hook_v12_sq":
                from overlays_v11 import render_hook_v12
                render_hook_v12(E, sg, tmp, INTERMEDIATE_Q(E))
            else:
                from overlays_v9 import render_endslate_v9
                render_endslate_v9(E, sg, tmp, INTERMEDIATE_Q(E))
            run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-vf", f"crop=1080:1080:0:{sg['crop_y']},format=yuv420p",
                 "-c:v", "libx264", "-preset", "fast", *INTERMEDIATE_Q(E), out])
            os.remove(tmp)
        elif sg["kind"] == "hook_v12":
            sys.path.insert(0, os.path.dirname(__file__))
            from overlays_v11 import render_hook_v12
            render_hook_v12(E, sg, out, INTERMEDIATE_Q(E))
        elif sg["kind"] == "hook_v11":
            sys.path.insert(0, os.path.dirname(__file__))
            from overlays_v11 import render_hook_v11
            render_hook_v11(E, sg, out, INTERMEDIATE_Q(E))
        elif sg["kind"] == "endslate_v9":
            sys.path.insert(0, os.path.dirname(__file__))
            from overlays_v9 import render_endslate_v9
            render_endslate_v9(E, sg, out, INTERMEDIATE_Q(E))
        elif sg["kind"] == "endslate_v8":
            sys.path.insert(0, os.path.dirname(__file__))
            from overlays_v8 import render_endslate_v8
            render_endslate_v8(E, sg, out, INTERMEDIATE_Q(E))
        else:
            render_endcard(E, sg, out)
        open(keyf, "w").write(key)
        parts.append(out)
        print(f"  seg {sg['id']:>5}  {sg['start']:6.2f}s  {sg['dur']:5.2f}s  {sg['kind']}"
              + (f"  scale x{sg.get('scale')}" if sg['kind'] == 'clip' else ""))

    lst = os.path.join(BUILD, "concat.txt")
    with open(lst, "w") as f:
        for p in parts:
            f.write(f"file '{p}'\n")
    concat = os.path.join(BUILD, "video_concat.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", concat])

    events, lines = build_captions(E, by_id, total, words)
    if words:  # SRT of the full narration (for platform captions / accessibility)
        def srt_t(t):
            ms = int(round(t * 1000))
            h, ms = divmod(ms, 3600000)
            m, ms = divmod(ms, 60000)
            s_, ms = divmod(ms, 1000)
            return f"{h:02d}:{m:02d}:{s_:02d},{ms:03d}"
        with open(os.path.splitext(out_path)[0] + ".srt", "w", encoding="utf-8") as f:
            for k, ln in enumerate([l for l in lines if not l["opt"].get("drop")], 1):
                txt = ln["text"].replace("\\P", " ").replace("\\N", "\n")
                kept = [l for l in lines if not l["opt"].get("drop")]
                nxt = kept[k]["start"] - 0.02 if k < len(kept) else total
                f.write(f"{k}\n{srt_t(ln['start'])} --> {srt_t(min(ln['end'] + 0.3, nxt))}\n{txt}\n\n")
    ass = os.path.join(BUILD, "captions.ass")
    write_ass(E, segs, events, ass, draft=draft)

    logo_png = os.path.join(BUILD, "logo_small.png")
    has_logo = bool(getattr(E, "LOGO", None))
    pad = make_logo_png(E, logo_png) if has_logo else 0
    t_end = next(sg["start"] for sg in segs if sg["kind"] in ("endcard", "endcard_v4", "endcard_v7", "endslate_v8", "endslate_v9", "endslate_v9_sq"))

    spans = [(l['start'] - 0.05, l['end'] + 0.1) for l in lines if not l['opt'].get('drop')]
    spans += [(at(by_id, sg, off), at(by_id, sg, off) + d) for sg, off, d in getattr(E, 'DUCK_EXTRA', [])]
    mix = mix_audio(E, by_id, total, narration, spans, words)
    mix = mix[: int(round(total * SR))]
    gain_pre = None
    mix, L, tp = master(mix, ceiling=getattr(E, "TP_CEILING", -2.0))
    if STEMS:  # loudness of each stem inside the final master (same gain the master applied)
        meter = pyln.Meter(SR)
        raw = sum(STEMS.values())[: len(mix)]
        g = np.sqrt(np.mean(mix ** 2) / (np.mean(raw ** 2) + 1e-12))
        for k, v in STEMS.items():
            v = v[: len(mix)] * g
            if np.max(np.abs(v)) > 1e-6:
                print(f"  stem {k:5s}: {meter.integrated_loudness(v):6.1f} LUFS")
        if np.max(np.abs(STEMS['vo'])) > 1e-6:
            sf.write(os.path.join(BUILD, "stem_vo.wav"), (STEMS['vo'][: len(mix)] * g).astype(np.float32), SR, subtype="PCM_24")
            sf.write(os.path.join(BUILD, "stem_bed.wav"), ((STEMS['music'] + STEMS['sfx'])[: len(mix)] * g).astype(np.float32), SR, subtype="PCM_24")
            sf.write(os.path.join(BUILD, "stem_music.wav"), (STEMS['music'][: len(mix)] * g).astype(np.float32), SR, subtype="PCM_24")
            sf.write(os.path.join(BUILD, "stem_sfx.wav"), (STEMS['sfx'][: len(mix)] * g).astype(np.float32), SR, subtype="PCM_24")
    wav = os.path.join(BUILD, "mix_master.wav")
    sf.write(wav, mix.astype(np.float32), SR, subtype="PCM_24")
    print(f"master: {L:.2f} LUFS, true peak {tp:.2f} dBTP (pre-encode)")

    fonts = os.path.join(ROOT, "assets", "fonts")
    logo_on = f"lt(t,{t_end:.3f})"
    for sg in segs:  # segments where the logo would cover text printed in the picture
        if sg.get("hide_logo"):
            logo_on += f"*not(between(t,{sg['start']:.3f},{sg['start'] + sg['dur'] - 0.001:.3f}))"
    finish = getattr(E, "FINISH_VF", "")
    base_in = f"[0:v]{finish}[v0];[v0]" if finish else "[0:v]"
    if has_logo:
        fc = (f"{base_in}[1:v]overlay=x={E.LOGO['x'] - pad}:y={E.LOGO['y'] - pad}:enable='{logo_on}'[v1];"
              f"[v1]ass={ass}:fontsdir={fonts}[v]")
        ins, amap = ["-i", concat, "-i", logo_png, "-i", wav], "2:a"
    else:  # no corner logo: the studio is branded at the end only
        fc = f"{base_in}ass={ass}:fontsdir={fonts}[v]"
        ins, amap = ["-i", concat, "-i", wav], "1:a"
    run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc,
         "-map", "[v]", "-map", amap, "-c:v", "libx264", "-preset", getattr(E, "FINAL_PRESET", "slow"), "-crf", str(getattr(E, "FINAL_CRF", 17)), "-profile:v", "high",
         "-pix_fmt", "yuv420p", "-r", str(E.FPS), "-g", str(E.FPS * 2),
         "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
         "-c:a", "aac", "-b:a", "320k", "-ar", str(SR), "-movflags", "+faststart", "-shortest", out_path])

    # timeline report for the edit sheet
    report = dict(total_sec=round(total, 3), draft=draft,
                  segments=[dict(id=s["id"], shot=s["shot"], kind=s["kind"], start=round(s["start"], 3),
                                 dur=round(s["dur"], 3), src=s.get("src"), tin=s.get("tin"), tout=s.get("tout"),
                                 zoom=s.get("zoom", 1.0)) for s in segs],
                  captions=[dict(start=round(l["start"], 2), end=round(l["end"], 2), text=l["text"],
                                 shown=l["opt"].get("caption", True)) for l in lines])
    with open(os.path.join(ROOT, "edit", "timeline_" + os.path.splitext(os.path.basename(out_path))[0] + ".json"),
              "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("wrote", out_path)


if __name__ == "__main__":
    main()
