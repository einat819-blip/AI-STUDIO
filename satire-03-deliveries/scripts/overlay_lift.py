# -*- coding: utf-8 -*-
"""Lift a static lower-third graphic out of a clip so it can be re-placed
higher in the frame (social-media safe area).

mask(): alpha of the graphic inside rect, from its coloured fill/outline:
  pixels of the graphic's accent colours -> closed -> holes filled
  (dark panels enclosed by an accent outline become part of the graphic).
"""
import cv2
import numpy as np


def graphic_mask(img, rect, accents, close=15, keep_n=None):
    x0, y0, x1, y1 = rect
    blk = np.ascontiguousarray(img[y0:y1, x0:x1])
    hsv = cv2.cvtColor(blk, cv2.COLOR_RGB2HSV)
    m = np.zeros(blk.shape[:2], np.uint8)
    for a in accents:
        h0, h1 = a.get("h", (0, 180))
        sel = (hsv[..., 0] >= h0) & (hsv[..., 0] <= h1)
        sel &= hsv[..., 1] >= a.get("s_min", 0)
        sel &= hsv[..., 1] <= a.get("s_max", 255)
        sel &= hsv[..., 2] >= a.get("v_min", 0)
        m |= sel.astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close, close)))
    # fill holes: everything not reachable from the rect border is inside the graphic
    inv = (1 - m).astype(np.uint8)
    ff = inv.copy()
    h, w = ff.shape
    flood = np.zeros((h + 2, w + 2), np.uint8)
    for x in range(w):
        for y in (0, h - 1):
            if ff[y, x] == 1:
                cv2.floodFill(ff, flood, (x, y), 2)
    for y in range(h):
        for x in (0, w - 1):
            if ff[y, x] == 1:
                cv2.floodFill(ff, flood, (x, y), 2)
    filled = ((m == 1) | (ff == 1)).astype(np.uint8)
    # keep only big components (the panels), drop specks
    n, lab, stats, _ = cv2.connectedComponentsWithStats(filled, 8)
    keep = np.zeros_like(filled)
    order = sorted(range(1, n), key=lambda k: -stats[k, cv2.CC_STAT_AREA])
    if keep_n:
        order = order[:keep_n]
    for k in order:
        if stats[k, cv2.CC_STAT_AREA] > 0.02 * h * w:
            keep[lab == k] = 1
    alpha = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 0.8)
    return alpha


def static_graphic_mask(frames, rect, white_s_max=70, white_v_min=165, sd_thr=6.0):
    """Mask of a graphic that stays fixed while the picture behind it moves.

    frames: (n, H, W, 3) uint8 of the whole clip. Opaque parts (e.g. a coloured bar)
    are found as temporally static pixels (holes filled). A translucent panel whose
    inside changes with the background is recovered as the convex hull of its static
    white outline and lettering.
    """
    x0, y0, x1, y1 = rect
    reg = frames[:, y0:y1, x0:x1].astype(np.float32)
    sd = reg.std(axis=0).mean(axis=2)
    static = (sd < sd_thr).astype(np.uint8)
    static = cv2.morphologyEx(static, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    h, w = static.shape
    ff = static.copy()
    flood = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(ff, flood, (0, 0), 2)
    solid = (ff != 2).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(solid, 8)
    big = [k for k in range(1, n) if st[k, cv2.CC_STAT_AREA] > 0.03 * h * w]
    mask = np.isin(lab, big).astype(np.uint8)
    # translucent panel: hull of static white strokes/text not already covered
    hsv = cv2.cvtColor(np.ascontiguousarray(frames[len(frames) // 2, y0:y1, x0:x1]), cv2.COLOR_RGB2HSV)
    white = (sd < sd_thr) & (hsv[..., 1] < white_s_max) & (hsv[..., 2] > white_v_min) & (mask == 0)
    white = cv2.morphologyEx(white.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    pts = cv2.findNonZero(white)
    if pts is not None and len(pts) > 200:
        hull = cv2.convexHull(pts)
        cv2.fillConvexPoly(mask, hull, 1)
    return cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 0.8)


def static_graphic_rgba(frames, rect, dark=(18, 20, 26), pad=(18, 12), sd_thr=6.0, stroke=(235, 235, 235)):
    """Rebuild a fixed lower-third from a clip whose background moves behind it.

    Opaque parts (coloured bar, underline) and the white lettering are taken from the
    temporal median of the clip (they never change); a translucent panel behind the
    lettering is redrawn as a solid rotated box with a thin light outline, so no piece
    of the old background travels with the graphic. Returns (rgb uint8, alpha float).
    """
    x0, y0, x1, y1 = rect
    reg = frames[:, y0:y1, x0:x1]
    med = np.median(reg, axis=0).astype(np.uint8)
    sd = reg.astype(np.float32).std(axis=0).mean(axis=2)
    h, w = sd.shape
    static = cv2.morphologyEx((sd < sd_thr).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    ff = static.copy()
    flood = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(ff, flood, (0, 0), 2)
    solid = (ff != 2).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(solid, 8)
    opaque = np.isin(lab, [k for k in range(1, n) if st[k, cv2.CC_STAT_AREA] > 0.03 * h * w]).astype(np.uint8)
    hsv = cv2.cvtColor(med, cv2.COLOR_RGB2HSV)
    # thin static strokes (e.g. an orange underline) outside the big solid parts
    accent = ((sd < sd_thr) & (hsv[..., 1] > 140) & (hsv[..., 2] > 140)).astype(np.uint8) & (1 - opaque)
    text = ((sd < sd_thr) & (hsv[..., 1] < 70) & (hsv[..., 2] > 165)).astype(np.uint8) & (1 - opaque)
    text = cv2.morphologyEx(text, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    # letters only: drop thin fragments of the old panel outline
    n2, lab2, st2, _ = cv2.connectedComponentsWithStats(text, 8)
    text = np.isin(lab2, [k for k in range(1, n2) if st2[k, cv2.CC_STAT_AREA] >= 20
                          and min(st2[k, cv2.CC_STAT_HEIGHT], st2[k, cv2.CC_STAT_WIDTH]) >= 5]).astype(np.uint8)
    n3, lab3, st3, _ = cv2.connectedComponentsWithStats(accent, 8)
    accent = np.isin(lab3, [k for k in range(1, n3) if st3[k, cv2.CC_STAT_AREA] >= 40]).astype(np.uint8)
    rgb = np.zeros((h, w, 3), np.float32)
    alpha = np.zeros((h, w), np.float32)
    pts = cv2.findNonZero(cv2.bitwise_or(text, accent))
    if pts is not None and len(pts) > 200:
        (cx, cy), (rw, rh), ang = cv2.minAreaRect(pts)
        if rw < rh:
            rw, rh, ang = rh, rw, ang + 90
        box = cv2.boxPoints(((cx, cy), (rw + 2 * pad[0], rh + 2 * pad[1]), ang)).astype(np.int32)
        panel = np.zeros((h, w), np.uint8)
        cv2.fillConvexPoly(panel, box, 1)
        rgb[panel > 0] = dark
        alpha = np.maximum(alpha, panel.astype(np.float32))
        line = np.zeros((h, w), np.uint8)
        cv2.polylines(line, [box], True, 1, 2, cv2.LINE_AA)
        rgb[line > 0] = stroke
    for m in (text, accent):
        mm = cv2.GaussianBlur(cv2.dilate(m, np.ones((2, 2), np.uint8)).astype(np.float32), (0, 0), 0.6)[..., None]
        rgb = rgb * (1 - mm) + med.astype(np.float32) * mm
        alpha = np.maximum(alpha, mm[..., 0])
    om = cv2.GaussianBlur(opaque.astype(np.float32), (0, 0), 0.8)[..., None]
    rgb = rgb * (1 - om) + med.astype(np.float32) * om
    alpha = np.maximum(alpha, om[..., 0])
    return np.clip(rgb, 0, 255).astype(np.uint8), alpha
