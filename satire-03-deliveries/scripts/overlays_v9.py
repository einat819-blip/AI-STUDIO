# -*- coding: utf-8 -*-
"""V9 end slate: a luxury commercial close.

  company scene   deep-navy cinematic light, the company logo drawn line by line,
                  the slogan revealed word by word with the narration, a gold sheen,
                  an asterisk that pops, then the fine print on the narrator's words
  transition      an anamorphic light streak + flash carries the picture into the
                  studio card (no cross-fade)
  studio card     original AINATI STUDIOS logo, bloom and a shimmer, the tagline

All times in the config (ENDSLATE_V9) are seconds from the start of the slate.
Type is Heebo, the same family as the captions.
"""
import os
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from overlays_v8 import comp, ease, to_np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FONTS = os.path.join(ROOT, "assets", "fonts")
W, H = 1080, 1920
GOLD_TOP, GOLD_BOT = (255, 240, 176), (226, 160, 52)
ORANGE_A, ORANGE_B = (255, 168, 40), (255, 112, 14)


def _font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def _ss(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ the company logo, as vectors
def company_logo(size, p_cube, p_ring, line=(255, 255, 255), ss=3, ring_rgb=None):
    """Isometric cube drawn stroke by stroke (p_cube 0..1) and the orange swoosh
    sweeping under it (p_ring 0..1). Returns float RGBA (size x size x 4, 0..255 / 0..1)."""
    S = size * ss
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy, R = S / 2, S * 0.46, S * 0.255
    ang = {"T": 90, "UR": 30, "LR": -30, "B": -90, "LL": -150, "UL": 150}
    P = {k: (cx + R * np.cos(np.radians(a)), cy - R * np.sin(np.radians(a))) for k, a in ang.items()}
    P["C"] = (cx, cy)
    path = [("UL", "T"), ("T", "UR"), ("UR", "LR"), ("LR", "B"), ("B", "LL"), ("LL", "UL"),
            ("C", "UL"), ("C", "UR"), ("C", "B")]
    total = p_cube * len(path)
    lw = int(R * 0.15)
    for i, (a, b) in enumerate(path):
        f = np.clip(total - i, 0, 1)
        if f <= 0:
            break
        x0, y0 = P[a]
        x1, y1 = P[b]
        xe, ye = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
        d.line([(x0, y0), (xe, ye)], fill=line + (255,), width=lw)
        r = lw / 2
        for (x, y) in ((x0, y0), (xe, ye)):  # round caps / joins
            d.ellipse((x - r, y - r, x + r, y + r), fill=line + (255,))
    # swoosh: tapered crescent under and behind the cube
    if p_ring > 0:
        n = 90
        rx, ry, tilt = R * 1.62, R * 0.70, np.radians(20)
        pts_l, pts_r = [], []
        u_end = p_ring
        for i in range(n + 1):
            u = u_end * i / n
            th = np.radians(192 + 150 * u)
            ex, ey = rx * np.cos(th), ry * np.sin(th)
            x = cx + ex * np.cos(tilt) - ey * np.sin(tilt)
            y = cy + R * 0.28 - (ex * np.sin(tilt) + ey * np.cos(tilt))
            w = R * 0.34 * (np.sin(np.pi * (0.14 + 0.86 * u)) ** 0.9)
            # normal from the numerical tangent
            th2 = np.radians(192 + 150 * min(1.0, u + 0.01))
            ex2, ey2 = rx * np.cos(th2), ry * np.sin(th2)
            x2 = cx + ex2 * np.cos(tilt) - ey2 * np.sin(tilt)
            y2 = cy + R * 0.28 - (ex2 * np.sin(tilt) + ey2 * np.cos(tilt))
            tx, ty = x2 - x, y2 - y
            L = max(np.hypot(tx, ty), 1e-6)
            nx, ny = -ty / L, tx / L
            pts_l.append((x + nx * w / 2, y + ny * w / 2))
            pts_r.append((x - nx * w / 2, y - ny * w / 2))
        poly = pts_l + pts_r[::-1]
        mask = Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).polygon(poly, fill=255)
        yy = np.linspace(0, 1, S)[:, None, None]
        col = np.array(ORANGE_A, np.float32) * (1 - yy) + np.array(ORANGE_B, np.float32) * yy
        if ring_rgb is not None:
            col = np.array(ring_rgb, np.float32) + 0 * yy
        col = np.broadcast_to(col, (S, S, 3))
        ar = np.asarray(im).astype(np.float32)
        m = np.asarray(mask).astype(np.float32)[..., None] / 255.0
        # the swoosh passes behind the cube strokes
        under = (1 - ar[..., 3:4] / 255.0)
        ar[..., :3] = ar[..., :3] * (ar[..., 3:4] / 255.0) + col * m * under
        ar[..., 3:4] = np.maximum(ar[..., 3:4], m * 255.0)
        im = Image.fromarray(np.clip(ar, 0, 255).astype(np.uint8), "RGBA")
    im = im.resize((size, size), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    return a[..., :3], a[..., 3:4] / 255.0


# ------------------------------------------------------------------ type
def _text_layer(text, fnt, gradient=None, color=(255, 255, 255), pad=36, shadow=0.55, glow=0.0):
    tmp = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    bb = tmp.textbbox((0, 0), text, font=fnt, direction="rtl", language="he")
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    im = Image.new("L", (w + 2 * pad, h + 2 * pad), 0)
    ImageDraw.Draw(im).text((pad - bb[0], pad - bb[1]), text, font=fnt, fill=255, direction="rtl", language="he")
    a = np.asarray(im).astype(np.float32) / 255.0
    hh, ww = a.shape
    if gradient:
        ys = np.linspace(0, 1, hh)[:, None, None]
        top, bot = np.array(gradient[0], np.float32), np.array(gradient[1], np.float32)
        rgb = np.broadcast_to(top * (1 - ys) + bot * ys, (hh, ww, 3)).copy()
    else:
        rgb = np.broadcast_to(np.array(color, np.float32), (hh, ww, 3)).copy()
    sh = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9))).astype(np.float32) / 255
    sh = np.roll(np.roll(sh, 6, axis=0), 3, axis=1) * shadow
    out_a = a + sh * (1 - a)
    out_rgb = (rgb * a[..., None]) / np.maximum(out_a[..., None], 1e-4)
    if glow > 0:  # soft light around the letters
        g = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(22))).astype(np.float32) / 255
        out_rgb = out_rgb * out_a[..., None] + np.array(gradient[1] if gradient else color, np.float32) * g[..., None] * glow
        out_a = np.clip(out_a + g * glow * 0.6, 0, 1)
        out_rgb = out_rgb / np.maximum(out_a[..., None], 1e-4)
    return np.clip(out_rgb, 0, 255), out_a[..., None], (w, h, pad)


def _line_layout(words, fnt, cx, cy, gap, **kw):
    """RTL line: first word at the right. Returns [(rgb, a, x, y, w)] with x, y the layer's top-left."""
    layers = [_text_layer(wd, fnt, **kw) for wd in words]
    widths = [l[2][0] for l in layers]
    total = sum(widths) + gap * (len(words) - 1)
    xr = cx + total / 2
    out = []
    for (rgb, a, (w, h, pad)) in layers:
        xc = xr - w / 2
        out.append((rgb, a, int(xc - rgb.shape[1] / 2), int(cy - rgb.shape[0] / 2), w))
        xr -= w + gap
    return out, total


# ------------------------------------------------------------------ light and atmosphere
def _company_bg():
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    ty = Y / H
    top, bot = np.array([10, 24, 70], np.float32), np.array([2, 6, 26], np.float32)
    bg = top * (1 - ty[..., None]) + bot * ty[..., None]
    r = np.hypot((X - 540) / 640, (Y - 780) / 760)
    bg += np.exp(-(r ** 2) * 1.6)[..., None] * np.array([26, 60, 140], np.float32)
    rw = np.hypot((X - 930) / 420, (Y - 130) / 380)
    bg += np.exp(-(rw ** 2) * 1.8)[..., None] * np.array([160, 88, 26], np.float32) * 0.42
    u = (X * np.cos(np.radians(-24)) + Y * np.sin(np.radians(-24)))
    for c0, wd, g in ((60, 70, 0.30), (330, 110, 0.22), (640, 80, 0.26)):
        beam = np.exp(-(((u - c0) % 900 - 450) / wd) ** 2) * np.clip(1.1 - ty * 1.1, 0, 1)
        bg += beam[..., None] * np.array([50, 78, 140], np.float32) * g
    vig = 1 - 0.62 * np.clip(np.hypot((X - 540) / 700, (Y - 900) / 1150), 0, 1.4) ** 2
    bg *= np.clip(vig, 0.25, 1)[..., None]
    return bg


def _particles(n, seed, y_range=(0, H)):
    rng = np.random.default_rng(seed)
    return dict(x=rng.uniform(0, W, n), y=rng.uniform(*y_range, n), r=rng.uniform(1.6, 5.5, n),
                v=rng.uniform(10, 38, n), ph=rng.uniform(0, 6.28, n), a=rng.uniform(0.25, 0.8, n))


def _particle_layer(P, t, tint, gain=0.5):
    lay = np.zeros((H, W), np.float32)
    for x, y, r, v, ph, a in zip(P["x"], P["y"], P["r"], P["v"], P["ph"], P["a"]):
        yy = (y - v * t) % H
        xx = x + 16 * np.sin(0.6 * t + ph)
        al = a * (0.55 + 0.45 * np.sin(1.4 * t + ph))
        cv2.circle(lay, (int(xx), int(yy)), int(max(1, r)), float(al), -1, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 1.4)
    return lay[..., None] * np.array(tint, np.float32) * gain


def _screen(f, add):
    return 255 - (255 - f) * (1 - np.clip(add, 0, 1) / 1.0)


def _swoosh_draw(f, cx, cy, width, p):
    """tapered orange crescent (the company mark's swoosh), revealed left-to-right by p (0..1)"""
    n = 80
    xs = np.linspace(-width / 2, width / 2, n)
    u = np.linspace(0, 1, n)
    ys = cy + 26 * np.sin(np.pi * (u - 0.5) * 0.9) * -1 + 22 * (u - 0.5)
    thick = 16 * np.sin(np.pi * (0.06 + 0.94 * u)) ** 0.9 + 1.5
    upto = max(2, int(n * p))
    pts_t = [(cx + xs[i], ys[i] - thick[i] / 2) for i in range(upto)]
    pts_b = [(cx + xs[i], ys[i] + thick[i] / 2) for i in range(upto)][::-1]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).polygon(pts_t + pts_b, fill=ORANGE_B + (255,))
    g = lay.filter(ImageFilter.GaussianBlur(10))
    lay = Image.alpha_composite(g, lay)
    rgb, a = to_np(lay)
    return comp(f, rgb, a, 0, 0, 1.0)


# ------------------------------------------------------------------ the slate
def render_endslate_v9(E, seg, out, intermediate_q):
    C = E.ENDSLATE_V9
    n = seg["frames"]
    fps = E.FPS
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    diag = xx + 0.38 * yy

    bg_c = _company_bg()
    grain = np.random.default_rng(3).normal(0, 1.6, (H, W, 1)).astype(np.float32)
    studio_bg = np.asarray(Image.open(os.path.join(ROOT, "assets", "endcard", "v4_bg.png")).convert("RGB")).astype(np.float32)
    Y2, X2 = yy, xx
    glow_s = np.exp(-(np.hypot((X2 - 540) / 560, (Y2 - C["studio_logo_y"]) / 420) ** 2) * 1.5)[..., None]
    studio_bg = studio_bg + glow_s * np.array([84, 56, 18], np.float32) * 0.62
    parts_c = _particles(70, 5)
    parts_s = _particles(46, 9, (500, 1500))

    # --- company scene assets
    f1 = _font("Heebo-Black.ttf", C["size1"])
    f2 = _font("Heebo-Black.ttf", C["size2"])
    f3 = _font("Heebo-Bold.ttf", C["size3"])
    fa = _font("Heebo-Black.ttf", C["size_ast"])
    l1, _ = _line_layout(["משלוחים"], f1, 540, C["y1"], 0, color=(255, 255, 255), glow=0.35)
    sg = C.get("slogan_grad", (GOLD_TOP, GOLD_BOT))
    l2, w2 = _line_layout(["לכל", "חלקי", "הארץ!"], f2, 540, C["y2"], int(C["size2"] * 0.30),
                          gradient=sg, glow=0.28)
    ast = _text_layer("*", fa, gradient=sg, glow=0.5)
    ast_x = int(540 - w2 / 2 - ast[2][0] * 0.35 - ast[0].shape[1] / 2 - 22)
    ast_y = int(C["y2"] - C["size2"] * 0.40 - ast[0].shape[0] / 2)
    # fine print: asterisk (right) + three words
    fa2 = _font("Heebo-Black.ttf", int(C["size3"] * 1.25))
    ast3 = _text_layer("*", fa2, gradient=sg, shadow=0.4)
    l3, w3 = _line_layout(["הפריפריה", "נמכרת", "בנפרד."], f3, 540 - (ast3[2][0] + 14) / 2, C["y3"],
                          int(C["size3"] * 0.30), color=(246, 248, 255))
    ast3_x = int(540 + w3 / 2 + 14 - (ast3[2][0] + 14) / 2 + ast3[2][0] / 2 - ast3[0].shape[1] / 2 + 8)
    ast3_y = int(C["y3"] - C["size3"] * 0.12 - ast3[0].shape[0] / 2)
    title_alpha = np.zeros((H, W), np.float32)
    for rgb, a, x, y, w in l1 + l2:
        h_, w_ = a.shape[:2]
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(W, x + w_), min(H, y + h_)
        title_alpha[y0:y1, x0:x1] = np.maximum(title_alpha[y0:y1, x0:x1], a[y0 - y:y1 - y, x0 - x:x1 - x, 0])

    cube_S = C["logo_size"]

    # --- studio card assets
    logo = Image.open(os.path.join(ROOT, "source", "images", "ainati_logo_original.webp")).convert("RGBA")
    bbox = logo.split()[3].point(lambda v: 255 if v > 24 else 0).getbbox()   # the wordmark, without its transparent margins
    logo = logo.crop(bbox)
    lw = C["studio_logo_w"]
    logo = logo.resize((lw, round(logo.height * lw / logo.width)), Image.LANCZOS)
    rl, al = to_np(logo)
    ly0 = C["studio_logo_y"] - rl.shape[0] // 2
    lx0 = (W - lw) // 2
    bloom = np.zeros((H, W), np.float32)
    bloom[ly0:ly0 + rl.shape[0], lx0:lx0 + lw] = al[..., 0]
    bloom_a = cv2.GaussianBlur(bloom, (0, 0), 34)[..., None]
    bloom_b = cv2.GaussianBlur(bloom, (0, 0), 10)[..., None]
    tg1 = _text_layer("המציאות כותבת את התסריט.", _font("Heebo-Bold.ttf", C["tag_size"]), color=(246, 246, 246), shadow=0.5)
    tg2 = _text_layer("אני רק מנפישה אותה.", _font("Heebo-Bold.ttf", C["tag_size"]), color=(246, 246, 246), shadow=0.5)

    prev = getattr(E, "PREVIEW", None)  # {frame_index: png_path}: write stills instead of a video
    enc = None if prev else subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(fps), "-i", "-", "-vf", "format=yuv420p", "-c:v", "libx264", "-preset", "fast",
         *intermediate_q, out], stdin=subprocess.PIPE)
    logo_cache = {}
    t_tr = C["t_tr"]
    for i in range(n):
        if prev is not None and i not in prev:
            continue
        t = i / fps
        # ================= company scene
        if t < t_tr + 0.7:
            f = bg_c * (0.92 + 0.08 * np.sin(0.9 * t))
            f = f + _particle_layer(parts_c, t, (200, 215, 255), 0.55)
            # the logo draws itself
            pc = _ss((t - C["t_logo"]) / 0.75)
            pr = _ss((t - C["t_logo"] - 0.30) / 0.55)
            key = (int(pc * 24), int(pr * 24))
            if key not in logo_cache:
                logo_cache[key] = company_logo(cube_S, key[0] / 24, key[1] / 24)
            lrgb, la = logo_cache[key]
            lk = ease((t - C["t_logo"]) / 0.35)
            lxy = (int(540 - cube_S / 2), int(C["logo_y"] - cube_S / 2))
            if lk > 0:
                g = cv2.GaussianBlur(la[..., 0], (0, 0), 16)[..., None] * 0.55
                f = comp(f, np.ones_like(lrgb) * np.array([90, 130, 255], np.float32), g, lxy[0], lxy[1], lk)
                f = comp(f, lrgb, la, lxy[0], lxy[1], lk)
            # slogan, word by word on the narration
            for (rgb, a, x, y, w), tw in zip(l1 + l2, C["title_t"]):
                k = ease((t - tw) / 0.32, "out")
                if k > 0:
                    f = comp(f, rgb, a, x, int(y + 38 * (1 - k)), k)
            # the company swoosh draws itself under the slogan
            if C.get("underline"):
                ku = ease((t - C["t_under"]) / 0.55)
                if ku > 0:
                    f = _swoosh_draw(f, 540, C["y2"] + C["size2"] * 0.62, int(w2 * 0.92), ku)
            # sheen across the finished slogan
            ks = (t - C["t_sheen"]) / 0.9
            if 0 < ks < 1:
                pos = (W + H * 0.38 + 400) * (1 - ease(ks)) - 200
                band = np.exp(-((diag - pos) / 70.0) ** 2) * title_alpha * 0.85 * np.sin(np.pi * ks)
                f = f + band[..., None] * 255.0 * 0.75
            # asterisk pops after the pause
            ka = (t - C["t_ast"]) / 0.34
            if ka > 0:
                s = 1.0 + 0.55 * np.sin(np.pi * np.clip(ka, 0, 1)) * (1 - np.clip(ka - 0.2, 0, 1) * 0.6) if ka < 1 else 1.0
                rgb, a, _ = ast
                if s != 1.0:
                    rgb = cv2.resize(rgb, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
                    a = cv2.resize(a[..., 0], None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)[..., None]
                ox = int((ast[0].shape[1] - rgb.shape[1]) / 2)
                oy = int((ast[0].shape[0] - rgb.shape[0]) / 2)
                f = comp(f, rgb, a, ast_x + ox, ast_y + oy, ease(ka * 2.2))
                if 0 < ka < 1.2:  # a little flare on the asterisk
                    fl = np.exp(-(np.hypot(xx - (ast_x + ast[0].shape[1] / 2), yy - (ast_y + ast[0].shape[0] / 2)) / 90) ** 2)
                    f = f + fl[..., None] * np.array([255, 214, 120], np.float32) * 0.45 * np.sin(np.pi * np.clip(ka / 1.2, 0, 1))
            # fine print on the narrator's words
            kr = ease((t - C["t_rule"]) / 0.30)
            if kr > 0:
                half = int(250 * kr)
                yr = C["y3"] - 92
                f[yr:yr + 3, 540 - half:540 + half] = f[yr:yr + 3, 540 - half:540 + half] * 0.35 + np.array(C.get("rule_rgb", (232, 190, 100)), np.float32) * 0.65
            for (rgb, a, x, y, w), tw in zip(l3, C["foot_t"]):
                k = ease((t - tw) / 0.28, "out")
                if k > 0:
                    f = comp(f, rgb, a, x, int(y + 24 * (1 - k)), k)
            if t >= C["foot_t"][0] - 0.05:
                k = ease((t - C["foot_t"][0] + 0.05) / 0.25, "out")
                rgb, a, _ = ast3
                f = comp(f, rgb, a, ast3_x, ast3_y, k)
            f = f + grain
            z = 1.0 + 0.045 * (t / max(t_tr + 0.6, 1e-3))
            M = cv2.getRotationMatrix2D((W / 2, 900), 0, z)
            f = cv2.warpAffine(np.ascontiguousarray(f, dtype=np.float32), M, (W, H), flags=cv2.INTER_CUBIC,
                               borderMode=cv2.BORDER_REFLECT)
        else:
            f = None
        # ================= studio card
        s_card = None
        if t > t_tr - 0.02:
            ts = t - t_tr
            g = studio_bg.copy() * (0.96 + 0.04 * np.sin(0.8 * t))
            g = g + _particle_layer(parts_s, t, (255, 214, 130), 0.7)
            lk = ease((ts - 0.22) / 0.55, "out")
            if lk > 0:
                sc = 0.93 + 0.07 * lk + 0.03 * np.clip(ts - 1.0, 0, 3) / 3
                lr = cv2.resize(rl, None, fx=sc, fy=sc, interpolation=cv2.INTER_CUBIC)
                lal = cv2.resize(al[..., 0], None, fx=sc, fy=sc, interpolation=cv2.INTER_CUBIC)[..., None]
                bl = max(0.0, np.sin(np.pi * np.clip((ts - 0.2) / 1.4, 0, 1)))
                g = g + bloom_a * np.array([255, 196, 96], np.float32) * (0.50 + 0.30 * bl) * lk
                g = g + bloom_b * np.array([255, 224, 150], np.float32) * 0.22 * lk
                # gold shimmer sweeps once across the letters
                ksh = (ts - 0.85) / 0.65
                if 0 < ksh < 1:
                    xs = np.arange(lr.shape[1], dtype=np.float32)[None, :]
                    band = np.exp(-((xs - lr.shape[1] * (1.25 - 1.5 * ksh)) / 46) ** 2)[..., None] * 0.7
                    lr = lr * (1 - band) + 255 * band
                g = comp(g, lr, lal, (W - lr.shape[1]) // 2, C["studio_logo_y"] - lr.shape[0] // 2, lk)
            td = C.get("tag_delay", (0.95, 1.20))
            for (rgb, a, (w, h, pad)), delay, ycen in ((tg1, td[0], C["tag_y"]), (tg2, td[1], C["tag_y"] + C["tag_gap"])):
                k = ease((ts - delay) / 0.40, "out")
                if k > 0:
                    g = comp(g, rgb, a, int(540 - rgb.shape[1] / 2), int(ycen - rgb.shape[0] / 2 + 22 * (1 - k)), k)
            zs = 1.0 + 0.03 * np.clip(ts, 0, 4) / 4
            M = cv2.getRotationMatrix2D((W / 2, 860), 0, zs)
            g = cv2.warpAffine(np.ascontiguousarray(g, dtype=np.float32), M, (W, H), flags=cv2.INTER_CUBIC,
                               borderMode=cv2.BORDER_REFLECT)
            s_card = g
        # ================= the light-streak transition
        if f is not None and s_card is not None:
            ts = t - t_tr
            k = _ss((ts - 0.13) / 0.27)
            frame = f * (1 - k) + s_card * k
            flash = 0.34 * np.sin(np.pi * np.clip(ts / 0.62, 0, 1)) ** 2
            frame = frame + flash * 255.0 * 0.55
            yc = C["studio_logo_y"]
            L = W * 0.55 * ease(ts / 0.30, "out") + 40
            fade = 1 - ease((ts - 0.28) / 0.34)
            core = np.exp(-((yy - yc) / 5.5) ** 2) + 0.35 * np.exp(-((yy - yc) / 38.0) ** 2)
            hz = np.clip(1 - (np.abs(xx - 540) - (L - 120)) / 120.0, 0, 1)
            streak = (core * hz)[..., None] * np.array([255, 232, 170], np.float32) * fade * 1.2
            frame = frame + streak
        elif f is not None:
            frame = f
        else:
            frame = s_card
        if prev is not None:
            cv2.imwrite(prev[i], cv2.cvtColor(np.clip(frame, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR))
            continue
        enc.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
    if enc is not None:
        enc.stdin.close()
        enc.wait()
