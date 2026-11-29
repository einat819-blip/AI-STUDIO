# -*- coding: utf-8 -*-
"""Motion graphics for V8, drawn on the 1080x1920 output frame.

All type is Heebo (the caption font), so the whole film shares one typographic
voice. Every overlay is given absolute times (film seconds); the renderer passes
the absolute time of each frame.

  tracker    delivery-tracking line "סין -> ישראל" for the China journey
  ceo_plate  the CEO's line rebuilt in two beats (orange bar, then dark bar)
  sheen      a soft light sweep (premium product-shot glint)
  render_endslate_v8  commercial end slate + disclaimer + AINATI STUDIOS sting
"""
import os
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FONTS = os.path.join(ROOT, "assets", "fonts")
GOLD = (255, 196, 40)
NAVY = (14, 22, 52)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def ease(p, kind="inout"):
    p = float(np.clip(p, 0, 1))
    if kind == "out":
        return 1 - (1 - p) ** 3
    return p * p * (3 - 2 * p)


def to_np(im):
    a = np.asarray(im).astype(np.float32)
    return a[..., :3], a[..., 3:4] / 255.0


def comp(fr, rgb, a, x, y, alpha=1.0):
    """alpha-composite rgb/a (float) onto fr (uint8 or float) at x, y; clipped."""
    h, w = rgb.shape[:2]
    H, W = fr.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or alpha <= 0:
        return fr
    aa = a[y0 - y:y1 - y, x0 - x:x1 - x] * alpha
    reg = fr[y0:y1, x0:x1].astype(np.float32)
    fr[y0:y1, x0:x1] = (reg * (1 - aa) + rgb[y0 - y:y1 - y, x0 - x:x1 - x] * aa).astype(fr.dtype)
    return fr


def text_width(draw, s, f):
    b = draw.textbbox((0, 0), s, font=f, direction="rtl", language="he")
    return b[2] - b[0]


# ------------------------------------------------------------------ tracker
def _tracker_base(ov):
    W = 1080
    x0, x1 = ov.get("x0", 110), ov.get("x1", 970)
    y0, y1 = ov.get("y0", 250), ov.get("y1", 392)
    im = Image.new("RGBA", (W, y1 - y0 + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x0, 10, x1, y1 - y0 + 10), radius=30, fill=NAVY + (190,), outline=(255, 255, 255, 60), width=2)
    sh = im.filter(ImageFilter.GaussianBlur(10))
    f_lab = font("Heebo-Bold.ttf", 40)
    f_small = font("Heebo-Medium.ttf", 26)
    d.text(((x0 + x1) // 2, 40), "מעקב משלוח", font=f_small, fill=(190, 200, 225, 255), anchor="mm",
           direction="rtl", language="he")
    lx_r, lx_l = x1 - 90, x0 + 90
    ly = (y1 - y0) // 2 + 38
    for x in range(lx_l, lx_r, 22):  # dashed route
        d.line([(x, ly), (min(x + 12, lx_r), ly)], fill=(200, 210, 235, 150), width=4)
    d.text((lx_r, ly - 44), "סין", font=f_lab, fill=(255, 255, 255, 255), anchor="mm", direction="rtl", language="he")
    d.text((lx_l, ly - 44), "ישראל", font=f_lab, fill=(255, 255, 255, 255), anchor="mm", direction="rtl",
           language="he")
    for x in (lx_r, lx_l):
        d.ellipse((x - 11, ly - 11, x + 11, ly + 11), outline=(255, 255, 255, 230), width=3)
    base = Image.alpha_composite(sh, im)
    rgb, a = to_np(base)
    return dict(rgb=rgb, a=a, y=y0 - 10, lx_r=lx_r, lx_l=lx_l, ly=ly, f_lab=f_lab)


def tracker(fr, ov, t, cache):
    if "trk" not in cache:
        cache["trk"] = _tracker_base(ov)
    B = cache["trk"]
    a_in = ease((t - ov["t_in"]) / 0.25)
    if a_in <= 0:
        return fr
    fr = comp(fr, B["rgb"], B["a"], 0, B["y"], a_in)
    p = ease((t - ov["t_go"]) / max(ov["t_arrive"] - ov["t_go"], 1e-3), "inout")
    xr, xl, ly = B["lx_r"], B["lx_l"], B["ly"] + B["y"]
    xp = xr - (xr - xl) * p
    layer = np.zeros((140, 1080, 4), np.uint8)
    im = Image.fromarray(layer, "RGBA")
    d = ImageDraw.Draw(im)
    cy = 70
    if p > 0:
        d.line([(xp, cy), (xr, cy)], fill=GOLD + (255,), width=7)
    arrived = t >= ov["t_arrive"]
    if arrived:  # destination reached: filled marker, check, pulse
        d.ellipse((xl - 16, cy - 16, xl + 16, cy + 16), fill=GOLD + (255,))
        d.line([(xl - 8, cy + 1), (xl - 2, cy + 8), (xl + 9, cy - 7)], fill=NAVY + (255,), width=5)
        k = (t - ov["t_arrive"]) / 0.45
        if k < 1:
            r = 16 + 34 * k
            d.ellipse((xl - r, cy - r, xl + r, cy + r), outline=GOLD + (int(255 * (1 - k)),), width=4)
    else:
        d.ellipse((xp - 13, cy - 13, xp + 13, cy + 13), fill=GOLD + (255,))
    glow = im.filter(ImageFilter.GaussianBlur(9))
    im = Image.alpha_composite(glow, im)
    rgb, a = to_np(im)
    return comp(fr, rgb, a, 0, ly - cy, a_in)


# ------------------------------------------------------------------ CEO plate
def _bar(text_parts, size, fill, pad=(34, 18), skew=-0.12, max_w=860):
    """text_parts: [(text, rgb), ...] right-to-left. Returns RGBA bar image."""
    f = font("Heebo-Black.ttf", size)
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    space = text_width(tmp, " א", f) - text_width(tmp, "א", f)
    widths = [text_width(tmp, s, f) for s, _ in text_parts]
    tw = sum(widths) + space * (len(text_parts) - 1)
    if tw + 2 * pad[0] > max_w:
        return _bar(text_parts, int(size * (max_w - 2 * pad[0]) / tw) - 1, fill, pad, skew, max_w)
    th = int(size * 1.25)
    W, H = tw + 2 * pad[0], th + 2 * pad[1]
    im = Image.new("RGBA", (W + 80, H + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((40, 10, 40 + W, 10 + H), radius=10, fill=fill)
    x = 40 + W - pad[0]
    for (s, col), w in zip(text_parts, widths):
        d.text((x, 10 + H // 2 + 2), s, font=f, fill=col + (255,), anchor="rm", direction="rtl", language="he")
        x -= w + space
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle((46, 18, 46 + W, 18 + H), radius=10, fill=(0, 0, 0, 120))
    sh = sh.filter(ImageFilter.GaussianBlur(8))
    im = Image.alpha_composite(sh, im)
    # italic-like shear, as in the clip's own graphic
    w2, h2 = im.size
    im = im.transform((w2, h2), Image.AFFINE, (1, skew, -skew * h2 / 2, 0, 1, 0), resample=Image.BICUBIC)
    return im


def ceo_plate(fr, ov, t, cache):
    if "ceo" not in cache:
        p1 = _bar([(ov["line1"], (255, 255, 255))], ov.get("size1", 58), (246, 104, 22, 255))
        parts2 = [(ov["line2a"], (255, 255, 255)), (ov["line2b"], GOLD)]
        p2 = _bar(parts2, ov.get("size2", 52), (16, 18, 26, 240))
        cache["ceo"] = [to_np(p1), to_np(p2)]
    cx = ov.get("cx", 510)
    for (rgb, a), t0, y in zip(cache["ceo"], (ov["t1"], ov["t2"]), (ov["y1"], ov["y2"])):
        k = ease((t - t0) / 0.28, "out")
        if k <= 0:
            continue
        x = int(cx - rgb.shape[1] / 2 + 70 * (1 - k))  # slides in from the right (Hebrew reads right to left)
        fr = comp(fr, rgb, a, x, int(y - rgb.shape[0] / 2), k)
    return fr


# ------------------------------------------------------------------ sheen
def sheen(fr, ov, t, cache):
    k = (t - ov["t0"]) / max(ov["t1"] - ov["t0"], 1e-3)
    if k <= 0 or k >= 1:
        return fr
    H, W = fr.shape[:2]
    if "sheen_grid" not in cache:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        cache["sheen_grid"] = xx + yy * 0.45
    g = cache["sheen_grid"]
    span = W + H * 0.45
    pos = span * (1 - ease(k)) - 150  # right to left
    band = np.exp(-((g - pos) / ov.get("width", 70)) ** 2) * ov.get("gain", 0.22) * np.sin(np.pi * k)
    y0, y1 = ov.get("y0", 0), ov.get("y1", H)
    band[:y0] = 0
    band[y1:] = 0
    f = fr.astype(np.float32) / 255.0
    f = 1 - (1 - f) * (1 - band[..., None])  # screen
    return (f * 255).astype(np.uint8)


OVERLAYS = {"tracker": tracker, "ceo_plate": ceo_plate, "sheen": sheen}


# ------------------------------------------------------------------ end slate
def blank_brush():
    p = os.path.join(ROOT, "assets", "endcard", "v8_brush_blank.png")
    if not os.path.exists(p):
        im = np.array(Image.open(os.path.join(ROOT, "assets", "endcard", "v4_brush.png")).convert("RGBA"))
        rgb, a = np.ascontiguousarray(im[..., :3]), im[..., 3]
        hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
        yellow = ((hsv[..., 0] > 12) & (hsv[..., 0] < 40) & (hsv[..., 1] > 110) & (hsv[..., 2] > 140)).astype(np.uint8)
        inside = cv2.erode(cv2.morphologyEx(yellow, cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8)), np.ones((7, 7), np.uint8))
        dark = ((hsv[..., 2] < 150) & (inside > 0)).astype(np.uint8)
        dark = cv2.dilate(dark, np.ones((7, 7), np.uint8))
        rgb = cv2.inpaint(rgb, dark, 9, cv2.INPAINT_TELEA)
        Image.fromarray(np.dstack([rgb, a]), "RGBA").save(p)
    return Image.open(p).convert("RGBA")


def _slate_assets(E, C):
    W, H = E.W, E.H
    yy = np.linspace(0, 1, H)[:, None, None]
    top, bot = np.array([28, 66, 180], np.float32), np.array([9, 24, 88], np.float32)
    bg = top * (1 - yy) + bot * yy
    bg = np.broadcast_to(bg, (H, W, 3)).copy()
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    glow = np.exp(-(((X - W / 2) / 520) ** 2 + ((Y - 820) / 620) ** 2))
    bg = bg + glow[..., None] * np.array([60, 80, 120], np.float32) * 0.55
    noise = np.random.default_rng(4).normal(0, 1.6, bg.shape).astype(np.float32)
    bg = np.clip(bg + noise, 0, 255)
    f_big = font("Heebo-Black.ttf", C["title_size"])
    f_sub = font("Heebo-Black.ttf", C["brush_text_size"])
    f_dis = font("Heebo-Bold.ttf", C["disclaimer_size"])
    # line 1: "משלוחים"
    im1 = Image.new("RGBA", (W, C["title_size"] + 80), (0, 0, 0, 0))
    d = ImageDraw.Draw(im1)
    d.text((W // 2, im1.height // 2), C["title1"], font=f_big, fill=(255, 255, 255, 255), anchor="mm",
           direction="rtl", language="he")
    sh = Image.new("RGBA", im1.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((W // 2 + 4, im1.height // 2 + 6), C["title1"], font=f_big, fill=(0, 0, 30, 140),
                            anchor="mm", direction="rtl", language="he")
    im1 = Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), im1)
    # line 2: yellow brush with navy text
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tw = text_width(tmp, C["title2"], f_sub)
    bw = min(tw + 150, 1000)
    brush = blank_brush().resize((bw, int(bw * 155 / 992 * 1.15)), Image.LANCZOS)
    d2 = ImageDraw.Draw(brush)
    d2.text((brush.width // 2 + 6, brush.height // 2 + 2), C["title2"], font=f_sub, fill=NAVY + (255,), anchor="mm",
            direction="rtl", language="he")
    # disclaimer
    im3 = Image.new("RGBA", (W, C["disclaimer_size"] + 60), (0, 0, 0, 0))
    ImageDraw.Draw(im3).text((W // 2, im3.height // 2), C["disclaimer"], font=f_dis, fill=(255, 255, 255, 255),
                             anchor="mm", direction="rtl", language="he")
    return bg, to_np(im1), to_np(brush), to_np(im3)


def render_endslate_v8(E, seg, out, intermediate_q):
    C = E.ENDSLATE_V8
    W, H = E.W, E.H
    bg, (r1, a1), (rb, ab), (r3, a3) = _slate_assets(E, C)
    logo = Image.open(os.path.join(ROOT, "source", "images", "ainati_logo_original.webp")).convert("RGBA")
    lw = C["logo_width"]
    logo = logo.resize((lw, round(logo.height * lw / logo.width)), Image.LANCZOS)
    rl, al = to_np(logo)
    tag = Image.open(os.path.join(ROOT, "assets", "endcard", C["tagline_file"])).convert("RGBA")
    rt, at = to_np(tag)
    dark = np.asarray(Image.open(os.path.join(ROOT, "assets", "endcard", "v4_bg.png")).convert("RGB")).astype(np.float32)
    lx, ly = (W - rl.shape[1]) // 2, C["logo_y"] - rl.shape[0] // 2
    gold = np.array([255, 186, 80], np.float32)
    lg = np.zeros((H, W), np.float32)
    lg[ly:ly + rl.shape[0], lx:lx + rl.shape[1]] = al[..., 0]
    lg = cv2.GaussianBlur(lg, (0, 0), 26)
    lg = (lg / (lg.max() + 1e-6))[..., None]
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(E.FPS), "-i", "-", "-vf", "format=yuv420p", "-c:v", "libx264", "-preset", "fast",
                            *intermediate_q, out], stdin=subprocess.PIPE)
    by, bx = C["brush_y"] - rb.shape[0] // 2, (W - rb.shape[1]) // 2
    xs = np.arange(rb.shape[1], dtype=np.float32)[None, :, None]
    for i in range(seg["frames"]):
        t = i / E.FPS
        # ---- company slate
        f = bg.copy()
        k1 = ease(t / 0.3, "out")
        f = comp(f, r1, a1, 0, int(C["title_y"] - r1.shape[0] / 2 + 30 * (1 - k1)), k1)
        kb = ease((t - 0.12) / 0.32)
        if kb > 0:
            edge = rb.shape[1] * (1 - kb) - 40
            f = comp(f, rb, ab * np.clip((xs - edge) / 40, 0, 1), bx, by)
        td = t - C["disclaimer_t"]
        if td > 0:
            kl = ease(td / 0.22)
            lw2 = int(620 * kl)
            y_line = C["disclaimer_y"] - 52
            if lw2 > 0:
                f[y_line:y_line + 3, W // 2 + 310 - lw2:W // 2 + 310] = 0.35 * f[y_line:y_line + 3, W // 2 + 310 - lw2:W // 2 + 310] + 0.65 * 255
            k3 = ease((td - 0.08) / 0.25, "out")
            f = comp(f, r3, a3, 0, int(C["disclaimer_y"] - r3.shape[0] / 2 + 26 * (1 - k3)), k3)
        z = 1 + 0.03 * min(t, C["logo_t"]) / max(C["logo_t"], 1e-3)
        M = cv2.getRotationMatrix2D((W / 2, 880), 0, z)
        f = cv2.warpAffine(np.ascontiguousarray(f, dtype=np.float32), M, (W, H), flags=cv2.INTER_CUBIC,
                           borderMode=cv2.BORDER_REFLECT)
        # ---- studio sting
        tl = t - C["logo_t"]
        if tl > -0.25:
            k = ease((tl + 0.25) / 0.25)
            g = dark.copy()
            kl2 = ease(tl / 0.45, "out")
            g = g * (1 - 0.16 * lg * kl2) + gold * (0.16 * lg * kl2)
            s = 0.94 + 0.06 * kl2 + 0.025 * max(0.0, tl - 0.45) / 1.5   # keeps breathing after it lands
            lr = cv2.resize(rl, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
            la = cv2.resize(al[..., 0], None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)[..., None]
            # gold shimmer across the letters
            ks = (tl - 0.35) / 0.6
            if 0 < ks < 1:
                xx = np.arange(lr.shape[1], dtype=np.float32)[None, :]
                band = np.exp(-((xx - lr.shape[1] * (1.2 - 1.4 * ks)) / 40) ** 2)[..., None] * 0.55
                lr = lr * (1 - band) + 255 * band
            g = comp(g, lr, la, (W - lr.shape[1]) // 2, C["logo_y"] - lr.shape[0] // 2, kl2)
            kt = ease((tl - 0.45) / 0.3)
            g = comp(g, rt, at, 0, C["tagline_y"] - rt.shape[0] // 2, kt)
            f = f * (1 - k) + g * k
        enc.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
    enc.stdin.close()
    enc.wait()
