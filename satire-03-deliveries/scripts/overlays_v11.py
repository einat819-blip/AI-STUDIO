# -*- coding: utf-8 -*-
"""V11 graphics.

  render_hook_v11  the opening: kinetic typography on a dark company-colour card, no logo.
                   "הידעתם? אשכול נמצאת בישראל." slams in word by word, then a whispered aside,
                   "רק אל תספרו / לחברות המשלוחים." typed after a held beat.
  sol_chip         the corporate "solution counter" (פתרון 1..4). Each chip is bigger and hotter than
                   the last: the absurdity meter that makes the escalation visible.

Type is Heebo, the same family as the captions. All hook times are seconds from the start of the hook.
"""
import cv2
import numpy as np
import subprocess
from PIL import Image, ImageDraw, ImageFilter

import overlays_v8 as V8
from overlays_v8 import comp, ease, font, to_np
from overlays_v9 import (_company_bg, _font, _line_layout, _particle_layer, _particles, _ss, _swoosh_draw, _text_layer)
from overlays_v10 import NAVY, NAVY_2, ORANGE, _plate

W, H = 1080, 1920
ORANGE_GRAD = ((255, 196, 108), (255, 116, 18))


def _pop(layer, t, t0, dur=0.16, s0=1.45, base_alpha=1.0):
    """(rgb, a, alpha, scale) of a layer that pops in at t0 (scale s0 -> 1, overshoot-free)."""
    k = ease((t - t0) / dur, "out")
    return k * base_alpha, 1.0 + (s0 - 1.0) * (1.0 - k)


def _place(f, layer, cx, cy, alpha, scale, dx=0, dy=0):
    rgb, a = layer[0], layer[1]
    if alpha <= 0.003:
        return f
    if abs(scale - 1.0) > 1e-3:
        rgb = cv2.resize(rgb, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        a = cv2.resize(a[..., 0], None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)[..., None]
    return comp(f, rgb, a, int(cx - rgb.shape[1] / 2 + dx), int(cy - rgb.shape[0] / 2 + dy), alpha)


def render_hook_v11(E, seg, out, intermediate_q):
    C = E.HOOK_V11
    n = seg["frames"]
    fps = E.FPS
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    bg = _company_bg() * C.get("bg_gain", 0.55)
    # a warm rim of light on the right, where the slammed word lands
    bg += np.exp(-(np.hypot((xx - 880) / 520, (yy - 900) / 700) ** 2) * 1.6)[..., None] * np.array([120, 60, 14], np.float32) * 0.22
    grain = np.random.default_rng(11).normal(0, 1.8, (H, W, 1)).astype(np.float32)
    parts = _particles(46, 21)

    f_q = _font("Heebo-Black.ttf", C["size_q"])
    f_k = _font("Heebo-Black.ttf", C["size_key"])
    f_s = _font("Heebo-Black.ttf", C["size_rest"])
    f_w = _font("Heebo-Bold.ttf", C["size_whisper"])
    f_p = _font("Heebo-Black.ttf", C["size_punch"])
    L_q = _text_layer("הידעתם?", f_q, color=(255, 255, 255), glow=0.0)
    L_k = _text_layer("אשכול", f_k, gradient=ORANGE_GRAD, glow=0.40)
    rest, _ = _line_layout(["נמצאת", "בישראל."], f_s, 540, C["y_rest"], int(C["size_rest"] * 0.26), color=(255, 255, 255))
    whisper, _ = _line_layout(["רק", "אל", "תספרו"], f_w, 540, C["y_whisper"], int(C["size_whisper"] * 0.28),
                              color=(168, 190, 238), shadow=0.4)
    punch, _ = _line_layout(["לחברות", "המשלוחים."], f_p, 540, C["y_punch"], int(C["size_punch"] * 0.26),
                            gradient=ORANGE_GRAD, glow=0.30)

    prev = getattr(E, "PREVIEW", None)
    enc = None if prev else subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(fps), "-i", "-", "-vf", "format=yuv420p", "-c:v", "libx264", "-preset", "fast",
         *intermediate_q, out], stdin=subprocess.PIPE)
    dur = n / fps
    for i in range(n):
        if prev is not None and i not in prev:
            continue
        t = i / fps
        f = bg * (0.94 + 0.06 * np.sin(0.8 * t))
        f = f + _particle_layer(parts, t, (200, 215, 255), 0.45)

        # --- "הידעתם?" is on the screen from the first frame
        a, s = _pop(L_q, t, C["t_q"], 0.16, 1.18)
        f = _place(f, L_q, 540, C["y_q"], a, s)

        # --- "אשכול": slams in, the whole card shakes for a moment, a flash
        tk = C["t_key"]
        a, s = _pop(L_k, t, tk, 0.13, 1.95)
        dt = t - tk
        shake = (np.sin(dt * 90) * 11 * np.exp(-dt * 11)) if dt > 0 else 0.0
        f = _place(f, L_k, 540, C["y_key"], a, s, dx=shake, dy=-shake * 0.6)
        if 0 < dt < 0.14:
            f = f + (1 - dt / 0.14) * 30.0

        # --- the company swoosh draws itself under the slammed word
        ku = ease((t - tk - 0.30) / 0.40)
        if ku > 0:
            f = _swoosh_draw(f, 540, C["y_key"] + C["size_key"] * 0.52, int(C["size_key"] * 2.45), ku)

        # --- "נמצאת בישראל."
        for (rgb, aa, x, y, w), tw in zip(rest, C["t_rest"]):
            k = ease((t - tw) / 0.22, "out")
            if k > 0:
                f = comp(f, rgb, aa, x, int(y + 34 * (1 - k)), k)

        # --- a thin rule, then the whispered aside
        kr = ease((t - C["t_rule"]) / 0.35)
        if kr > 0:
            half = int(190 * kr)
            yr = C["y_rule"]
            f[yr:yr + 3, 540 - half:540 + half] = f[yr:yr + 3, 540 - half:540 + half] * 0.4 + np.array(ORANGE, np.float32) * 0.6
        for (rgb, aa, x, y, w), tw in zip(whisper, C["t_whisper"]):
            k = ease((t - tw) / 0.20, "out")
            if k > 0:
                f = comp(f, rgb, aa, x, int(y + 14 * (1 - k)), k * 0.92)

        # --- the punch of the aside: pops in after the held beat, a two-frame colour split
        for j, ((rgb, aa, x, y, w), tw) in enumerate(zip(punch, C["t_punch"])):
            k = ease((t - tw) / 0.16, "out")
            if k <= 0:
                continue
            dt = t - tw
            if 0 <= dt < 0.07 and j == len(punch) - 1:        # glitch: red and blue ghosts
                r = rgb.copy()
                r[..., 1:] *= 0.15
                b = rgb.copy()
                b[..., :2] *= 0.15
                f = comp(f, r, aa, x - 9, int(y), 0.6)
                f = comp(f, b, aa, x + 9, int(y), 0.6)
            sc = 1.0 + 0.16 * (1 - k)
            f = _place(f, (rgb, aa), x + rgb.shape[1] / 2, y + rgb.shape[0] / 2, k, sc)

        f = f + grain
        z = 1.0 + 0.04 * (t / max(dur, 1e-3))
        M = cv2.getRotationMatrix2D((W / 2, 900), 0, z)
        f = cv2.warpAffine(np.ascontiguousarray(f, dtype=np.float32), M, (W, H), flags=cv2.INTER_CUBIC,
                           borderMode=cv2.BORDER_REFLECT)
        frame = np.clip(f, 0, 255).astype(np.uint8)
        if prev is not None:
            cv2.imwrite(prev[i], cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))
            continue
        enc.stdin.write(frame.tobytes())
    if enc is not None:
        enc.stdin.close()
        enc.wait()


def render_hook_v12(E, seg, out, intermediate_q):
    """V12 opening: understood inside two seconds. Sentence 1 ("אשכול נמצאת בישראל.") is on the screen from the
    first frame, big, as one block. Sentence 2 ("רק אל תספרו / לחברות המשלוחים.") lands as one block 0.85 s
    later, the punch line with a two-frame colour split. No logo, no word-by-word reveal."""
    C = E.HOOK_V12
    n = seg["frames"]
    fps = E.FPS
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    bg = _company_bg() * C.get("bg_gain", 0.55)
    bg += np.exp(-(np.hypot((xx - 880) / 520, (yy - 900) / 700) ** 2) * 1.6)[..., None] * np.array([120, 60, 14], np.float32) * 0.22
    grain = np.random.default_rng(11).normal(0, 1.8, (H, W, 1)).astype(np.float32)
    parts = _particles(46, 21)

    L_k = _text_layer("אשכול", _font("Heebo-Black.ttf", C["size_key"]), gradient=ORANGE_GRAD, glow=0.40)
    L_r = _text_layer("נמצאת בישראל.", _font("Heebo-Black.ttf", C["size_rest"]), color=(255, 255, 255))
    L_w = _text_layer("רק אל תספרו", _font("Heebo-Bold.ttf", C["size_whisper"]), color=(176, 198, 244), shadow=0.4)
    L_p = _text_layer("לחברות המשלוחים.", _font("Heebo-Black.ttf", C["size_punch"]), gradient=ORANGE_GRAD, glow=0.30)

    prev = getattr(E, "PREVIEW", None)
    enc = None if prev else subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(fps), "-i", "-", "-vf", "format=yuv420p", "-c:v", "libx264", "-preset", "fast",
         *intermediate_q, out], stdin=subprocess.PIPE)
    dur = n / fps
    ta, tb = C["t_a"], C["t_b"]
    for i in range(n):
        if prev is not None and i not in prev:
            continue
        t = i / fps
        f = bg * (0.94 + 0.06 * np.sin(0.8 * t))
        f = f + _particle_layer(parts, t, (200, 215, 255), 0.45)

        # sentence 1: one block, slams in (already at 80 percent on frame 0), a short shake and flash
        a, s = _pop(L_k, t, ta, 0.13, 1.5)
        dt = t - ta
        shake = (np.sin(dt * 90) * 11 * np.exp(-dt * 11)) if dt > 0 else 0.0
        f = _place(f, L_k, 540, C["y_key"], a, s, dx=shake, dy=-shake * 0.6)
        a2, s2 = _pop(L_r, t, ta + 0.04, 0.14, 1.25)
        f = _place(f, L_r, 540, C["y_rest"], a2, s2, dx=shake * 0.7, dy=-shake * 0.4)
        if 0 < dt < 0.12:
            f = f + (1 - dt / 0.12) * 26.0
        ku = ease((t - ta - 0.10) / 0.30)
        if ku > 0:
            f = _swoosh_draw(f, 540, C["y_key"] + C["size_key"] * 0.52, int(C["size_key"] * 2.45), ku)

        # sentence 2: a thin rule, the whisper, then the punch (colour split for two frames)
        kr = ease((t - tb) / 0.25)
        if kr > 0:
            half = int(190 * kr)
            yr = C["y_rule"]
            f[yr:yr + 3, 540 - half:540 + half] = f[yr:yr + 3, 540 - half:540 + half] * 0.4 + np.array(ORANGE, np.float32) * 0.6
        kw = ease((t - tb) / 0.20, "out")
        if kw > 0:
            f = _place(f, L_w, 540, C["y_whisper"], kw * 0.95, 1.0, dy=14 * (1 - kw))
        tp = tb + C["gap_punch"]
        kp = ease((t - tp) / 0.16, "out")
        if kp > 0:
            dtp = t - tp
            if 0 <= dtp < 0.07:
                r = L_p[0].copy(); r[..., 1:] *= 0.15
                b = L_p[0].copy(); b[..., :2] *= 0.15
                for gh, dx_ in ((r, -9), (b, 9)):
                    f = comp(f, gh, L_p[1], int(540 - gh.shape[1] / 2 + dx_), int(C["y_punch"] - gh.shape[0] / 2), 0.6)
            f = _place(f, L_p, 540, C["y_punch"], kp, 1.0 + 0.14 * (1 - kp))

        f = f + grain
        z = 1.0 + 0.04 * (t / max(dur, 1e-3))
        M = cv2.getRotationMatrix2D((W / 2, 900), 0, z)
        f = cv2.warpAffine(np.ascontiguousarray(f, dtype=np.float32), M, (W, H), flags=cv2.INTER_CUBIC,
                           borderMode=cv2.BORDER_REFLECT)
        frame = np.clip(f, 0, 255).astype(np.uint8)
        if prev is not None:
            cv2.imwrite(prev[i], cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))
            continue
        enc.stdin.write(frame.tobytes())
    if enc is not None:
        enc.stdin.close()
        enc.wait()


# ------------------------------------------------------------------ the solution counter
def sol_chip(fr, ov, t, cache):
    """ov: text, t_in, t_out, scale (1 = base), hot (False navy / True orange), y, cx"""
    t_in, t_out = ov["t_in"], ov["t_out"]
    kin = ease((t - t_in) / 0.22, "out")
    kout = ease((t - t_out) / 0.22)
    k = kin * (1 - kout)
    if k <= 0:
        return fr
    if "chip" not in cache:
        txt, ta, (tw, th, tp) = _text_layer(ov["text"], font("Heebo-Black.ttf", ov.get("size", 62)),
                                            color=(255, 255, 255), pad=8, shadow=0.0)
        w, h = tw + 84, th + 52
        plate, pad = _plate(w, h, radius=14, fill=ORANGE if ov.get("hot") else NAVY, alpha=242)
        pr = np.asarray(plate).astype(np.float32)
        brgb, ba = pr[..., :3].copy(), pr[..., 3:4] / 255.0
        bar_col = np.array((255, 255, 255) if ov.get("hot") else ORANGE, np.float32)
        brgb[pad:pad + h, pad + w - 12:pad + w] = bar_col
        brgb = comp(brgb, txt, ta, pad + (w - txt.shape[1]) // 2 - 4, pad + (h - txt.shape[0]) // 2, 1.0)
        cache["chip"] = (np.clip(brgb, 0, 255), ba)
    rgb, a = cache["chip"]
    s = ov.get("scale", 1.0) * (0.78 + 0.22 * kin + 0.07 * np.sin(np.pi * np.clip((t - t_in) / 0.3, 0, 1)))
    if abs(s - 1.0) > 1e-3:
        rgb = np.clip(cv2.resize(rgb, None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR), 0, 255)   # linear: no colour ringing at the glyph edges
        a = np.clip(cv2.resize(a[..., 0], None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR), 0, 1)[..., None]
    dy = -26 * kout
    return comp(fr, rgb, a, int(ov.get("cx", 540) - rgb.shape[1] / 2), int(ov["y"] - rgb.shape[0] / 2 + dy), k)


V8.OVERLAYS.update({"sol_chip": sol_chip})
