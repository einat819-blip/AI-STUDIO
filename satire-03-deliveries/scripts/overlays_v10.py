# -*- coding: utf-8 -*-
"""V10 overlays, all in the company's palette (navy / orange / white) and the cube logo.

  official_wipe  a navy panel with the cube logo sweeps off the frame (right to left):
                 the cut from the control room to the CEO feels like an official release
  ceo_title      TV-interview lower third: main title + sub title, slides in, holds, slides out
  eshkol_marker  glowing ring + label on the distribution map's marked zone (Eshkol, western Negev),
                 anchored to the marker as it is found in the footage, frame by frame
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import overlays_v8 as V8
from overlays_v8 import comp, ease, font, to_np
from overlays_v9 import company_logo, _text_layer

NAVY = (14, 24, 62)
NAVY_2 = (24, 44, 112)
ORANGE = (255, 122, 24)
W_, H_ = 1080, 1920


def _plate(w, h, radius=14, fill=NAVY, alpha=235, shadow=True):
    pad = 28
    im = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((pad + 4, pad + 8, pad + w + 4, pad + h + 8), radius=radius,
                                             fill=(0, 0, 0, 130))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(9)))
    ImageDraw.Draw(im).rounded_rectangle((pad, pad, pad + w, pad + h), radius=radius, fill=fill + (alpha,))
    return im, pad


# ------------------------------------------------------------------ official wipe
def official_wipe(fr, ov, t, cache):
    t0, hold, dur = ov["t0"], ov.get("hold", 0.14), ov.get("dur", 0.40)
    if t < t0 or t > t0 + hold + dur:
        return fr
    if "wipe" not in cache:
        yy = np.linspace(0, 1, H_)[:, None, None]
        panel = np.array(NAVY_2, np.float32) * (1 - yy) + np.array(NAVY, np.float32) * yy
        panel = np.broadcast_to(panel, (H_, W_, 3)).copy()
        yg, xg = np.mgrid[0:H_, 0:W_].astype(np.float32)
        panel += np.exp(-(((xg - 540) / 420) ** 2 + ((yg - 880) / 520) ** 2))[..., None] * np.array([40, 70, 150], np.float32) * 0.5
        lrgb, la = company_logo(420, 1.0, 1.0)
        cache["wipe"] = (panel, lrgb, la)
    panel, lrgb, la = cache["wipe"]
    k = ease((t - t0 - hold) / dur, "inout") if t > t0 + hold else 0.0
    edge = W_ * (1 - k)                     # the panel's right edge slides off to the left (Hebrew reading order)
    xs = np.arange(W_, dtype=np.float32)[None, :, None]
    m = np.clip((edge - xs) / 2.0, 0, 1)    # 1 where the panel still covers the picture
    pan = comp(panel.copy(), lrgb, la, int(edge - 540 - 210), 880 - 210 - 40, 1.0)
    out = fr.astype(np.float32) * (1 - m) + pan * m
    # thin orange trailing edge
    ex = int(edge)
    if 0 < ex < W_:
        x0, x1 = max(0, ex - 8), min(W_, ex + 2)
        out[:, x0:x1] = out[:, x0:x1] * 0.2 + np.array(ORANGE, np.float32) * 0.8
    return np.clip(out, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ CEO lower third
def ceo_title(fr, ov, t, cache):
    """TV / corporate-statement lower third. Options (all optional):
    size_title, size_sub, plate_w, plate_h, logo, tag (small orange chip above the plate)."""
    if "ct" not in cache:
        W = ov.get("plate_w", 920)
        Hh = ov.get("plate_h", 226)
        Ls = ov.get("logo", 150)
        rgb1, a1, (w1, h1, p1) = _text_layer(ov["title"], font("Heebo-Black.ttf", ov.get("size_title", 68)),
                                             color=(255, 255, 255), pad=10, shadow=0.0)
        rgb2, a2, (w2, h2, p2) = _text_layer(ov["sub"], font("Heebo-Medium.ttf", ov.get("size_sub", 46)),
                                             color=(255, 196, 120), pad=10, shadow=0.0)
        plate, pad = _plate(W, Hh, radius=16)
        base = np.asarray(plate).astype(np.float32)
        brgb, ba = base[..., :3], base[..., 3:4] / 255.0
        # orange bar on the right edge (Hebrew anchor) and the cube logo on the left end
        bar = np.zeros_like(brgb); bar[:] = ORANGE
        barA = np.zeros_like(ba); barA[pad:pad + Hh, pad + W - 14:pad + W] = 1.0
        brgb = brgb * (1 - barA) + bar * barA
        ba = np.maximum(ba, barA)
        if Ls:
            lrgb, la = company_logo(Ls, 1.0, 1.0)
            brgb = comp(brgb.copy(), lrgb, la, pad + 14, pad + Hh // 2 - Ls // 2 - int(Ls * 0.04), 1.0)
        # the two text lines (right-aligned to the orange bar)
        gap = ov.get("line_gap", 104)
        top = pad + (Hh - (h1 + 20 + (gap - h1 // 2) + h2)) // 2 if False else pad + 18
        tx1 = pad + W - 38 - rgb1.shape[1] + 10
        brgb = comp(brgb.copy(), rgb1, a1, tx1, top, 1.0)
        tx2 = pad + W - 38 - rgb2.shape[1] + 10
        brgb = comp(brgb.copy(), rgb2, a2, tx2, top + gap, 1.0)
        brgb = np.clip(brgb, 0, 255)
        if ov.get("tag"):    # small orange chip stuck to the top edge of the plate: "official statement"
            trgb, ta, (tw, th, tp) = _text_layer(ov["tag"], font("Heebo-Bold.ttf", 32), color=(255, 255, 255), pad=6,
                                                 shadow=0.0)
            cw, ch = tw + 40, th + 22
            chip = np.zeros((ch, cw, 3), np.float32); chip[:] = ORANGE
            chip = comp(chip, trgb, ta, (cw - trgb.shape[1]) // 2, (ch - trgb.shape[0]) // 2, 1.0)
            Hn = ba.shape[0] + ch - 10
            nrgb = np.zeros((Hn, ba.shape[1], 3), np.float32)
            na = np.zeros((Hn, ba.shape[1], 1), np.float32)
            nrgb[ch - 10:] = brgb
            na[ch - 10:] = ba
            x0 = pad + W - 14 - cw - 24
            nrgb[0:ch, x0:x0 + cw] = chip
            na[0:ch, x0:x0 + cw] = 1.0
            brgb, ba = np.clip(nrgb, 0, 255), na
        cache["ct"] = (brgb, ba, pad)
    rgb, a, pad = cache["ct"]
    t_in, t_out = ov["t_in"], ov["t_out"]
    kin = ease((t - t_in) / 0.30, "out")
    kout = ease((t - t_out) / 0.26)
    k = kin * (1 - kout)
    if k <= 0:
        return fr
    x = int(ov.get("cx", 520) - a.shape[1] / 2 + 160 * (1 - kin) + 160 * kout)   # slides in from / out to the right
    return comp(fr, rgb, a, x, int(ov["y"] - a.shape[0] / 2), k)


# ------------------------------------------------------------------ Eshkol marker
def eshkol_marker(fr, ov, t, cache):
    pos = ov.get("_pos")
    if pos is None or t < ov["t_on"]:
        return fr
    s = ov["_scale"]
    kk = ease((t - ov["t_on"]) / 0.30, "out")
    x, y = pos
    R = ov.get("radius_src", 44) * s
    layer = np.zeros((fr.shape[0], fr.shape[1], 4), np.uint8)
    im = Image.fromarray(layer, "RGBA")
    d = ImageDraw.Draw(im)
    ph = (t - ov["t_on"]) / 0.9
    for j in range(2):                                          # two soft pulses
        q = (ph - 0.35 * j) % 1.0
        if ph - 0.35 * j >= 0 and ph < 2.1:
            r = R * (1.15 + 0.9 * q)
            d.ellipse((x - r, y - r, x + r, y + r), outline=ORANGE + (int(210 * (1 - q)),), width=max(3, int(s * 2.2)))
    d.ellipse((x - R * 1.12, y - R * 1.12, x + R * 1.12, y + R * 1.12), outline=ORANGE + (255,), width=max(4, int(s * 3.0)))
    glow = im.filter(ImageFilter.GaussianBlur(10))
    im = Image.alpha_composite(glow, im)
    rgb, a = to_np(im)
    fr = comp(fr, rgb, a, 0, 0, kk)
    # label chip, tied to the ring by a leader line
    if "chip" not in cache:
        t1 = _text_layer(ov["label"], font("Heebo-Black.ttf", 52), color=(255, 255, 255), pad=8, shadow=0.0)
        w, h = t1[2][0] + 56, t1[2][1] + 34
        plate, pad = _plate(w, h, radius=12, alpha=240)
        b = np.asarray(plate).astype(np.float32)
        brgb, ba = b[..., :3].copy(), b[..., 3:4] / 255.0
        bar = np.zeros_like(brgb); bar[:] = ORANGE
        brgb[pad:pad + h, pad + w - 10:pad + w] = ORANGE
        brgb = comp(brgb, t1[0], t1[1], pad + (w - t1[0].shape[1]) // 2 - 2, pad + (h - t1[0].shape[0]) // 2, 1.0)
        cache["chip"] = (np.clip(brgb, 0, 255), ba, pad, w, h)
    brgb, ba, pad, w, h = cache["chip"]
    ox, oy = ov["label_off"]
    cx, cy = x + ox * s, y + oy * s
    ld = np.zeros((fr.shape[0], fr.shape[1], 4), np.uint8)
    li = Image.fromarray(ld, "RGBA")
    if cy < y:   # label above the ring: the leader runs from the ring's top to the chip's bottom edge
        p0, p1 = (x, y - R * 1.12), (cx, cy + h / 2)
    else:
        p0, p1 = (x, y + R * 1.12), (cx, cy - h / 2)
    ImageDraw.Draw(li).line([p0, p1], fill=ORANGE + (230,), width=max(3, int(s * 1.6)))
    lr, la_ = to_np(li)
    fr = comp(fr, lr, la_, 0, 0, kk)
    return comp(fr, brgb, ba, int(cx - ba.shape[1] / 2), int(cy - ba.shape[0] / 2 + 10 * (1 - kk)), kk)


# ------------------------------------------------------------------ light fall-off ("gobo")
def shade(fr, ov, t, cache):
    """Soft depth-of-field + warm light fall-off over a region (an ellipse with a flat core), fading out
    between t_fade0 and t_fade1. Used on the VIP shot so the background sign (a truck mark and clipped
    lettering) melts into a warm out-of-focus glow until the card covers it."""
    kf = 1.0
    if "t_fade0" in ov:
        kf = 1.0 - ease((t - ov["t_fade0"]) / max(ov["t_fade1"] - ov["t_fade0"], 1e-3), "inout")
    if "t_in0" in ov:
        kf *= ease((t - ov["t_in0"]) / max(ov["t_in1"] - ov["t_in0"], 1e-3), "inout")
    if kf <= 0.003:
        return fr
    mk = ("m", id(ov))
    if mk not in cache:
        cx, cy = ov["center"]
        rx, ry = ov["radii"]
        Hh_, Ww_ = fr.shape[:2]
        yg, xg = np.mgrid[0:Hh_, 0:Ww_].astype(np.float32)
        d = np.sqrt(((xg - cx) / rx) ** 2 + ((yg - cy) / ry) ** 2)
        m = np.clip((1.0 - d) * ov.get("core", 1.0), 0, 1)           # core > 1: a flat plateau, then the fall-off
        cache[mk] = (m * m * (3 - 2 * m))[..., None]
    m = cache[mk]
    out = fr.astype(np.float32)
    bl = ov.get("blur", 0)
    if bl:
        y1, x1 = ov.get("blur_box", (800, 800))
        reg = out[:y1, :x1]
        out[:y1, :x1] = reg + (cv2.GaussianBlur(reg, (0, 0), bl) - reg) * (m[:y1, :x1] * kf)
    k = ov.get("strength", 0.5) * kf
    tint = np.array(ov.get("tint", (26, 12, 6)), np.float32)
    out = out * (1 - m * k) + tint * (m * k)
    return np.clip(out, 0, 255).astype(np.uint8)


V8.OVERLAYS.update({"official_wipe": official_wipe, "ceo_title": ceo_title, "eshkol_marker": eshkol_marker,
                    "shade": shade})
