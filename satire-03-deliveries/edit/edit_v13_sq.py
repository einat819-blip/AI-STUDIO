# -*- coding: utf-8 -*-
"""V13, square 1:1 (1080x1080) for Facebook.

The same edit as edit_v13.py: narration, music, SFX, timing, scene order, caption text and the reading times are
inherited unchanged (the film is exactly as long). Only the framing changes. Each shot is reframed from the source
clip (ONE uniform scale, no stretching, no bars) so the face stays in the upper half and the captions have the
lower part of the square; the 9:16-only graphics are re-laid out:
  - the opening card and the end cards are rendered as designed and a 1080x1080 window is cut out of them
  - the hero plates, the CEO title and plates, the shipment tracker and the Eshkol marker move to square positions
  - the VIP card is framed on the card itself (the blurred background sign is out of the frame)
"""
import copy
import importlib.util
import os

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("edit_v13", os.path.join(_here, "edit_v13.py"))
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)
globals().update({k: copy.deepcopy(v) for k, v in vars(m).items() if k.isupper()})

W, H = 1080, 1080
V, Eo = m.V, m.Eo
_PLAN_BY_ID = {sid: d for sid, _t0, d in m._PLAN}

# ---------------------------------------------------------------------------- square framing per shot
# (zoom, centre x, centre y) as fractions of the source clip. The window is the same width as in 9:16 but only
# 56 percent as tall, so faces are kept in the upper half and the caption zone is the lower 38 percent.
SQ = {
    "billboard": dict(zoom=1.0, zoom_to=1.02, cx=0.5, cy=0.30, ease="linear"),
    "order": dict(zoom=1.04, zoom_to=1.10, cx=0.5, cy=0.38, ease="linear"),
    "agent": dict(zoom=1.0, cx=0.60, cy=0.36, zoom_to=1.08, cx_to=0.57, cy_to=0.34),
    "smile": dict(zoom=1.0, zoom_to=1.06, cx=0.5, cy=0.35, ease="linear"),
    # the card keeps rising in the clip, so the window follows it up: VIP stays whole, the ribbon is the punch
    "vip": dict(keys=[(0.0, 1.365, 0.505, 0.376), (round(m.cutRibbon - m.cutVIP - 0.05, 3), 1.37, 0.505, 0.350),
                      (round(m.cutRibbon - m.cutVIP + 0.50, 3), 1.39, 0.505, 0.322),
                      (round(m.cutPitch - m.cutVIP, 3), 1.40, 0.505, 0.308)]),
    "pitch": dict(keys=[(0.0, 1.02, 0.50, 0.37), (round(V[11] - m.cutPitch - 0.6, 3), 1.04, 0.50, 0.365),
                        (round(Eo[11] - m.cutPitch, 3), 1.10, 0.49, 0.36),
                        (round(m.cutHero - m.cutPitch, 3), 1.12, 0.49, 0.355)]),
    # the hero: the window stops above the baked plates (they are rebuilt as a static graphic at the bottom)
    "hero": dict(keys=[(0.0, 1.0, 0.54, 0.47), (round(m.cutPick - m.cutHero, 3), 1.03, 0.54, 0.47)]),
    "pickup": dict(zoom=1.0, cx=0.50, cy=0.30),                       # the sign stays whole in the frame
    "flag": dict(zoom=1.0, zoom_to=1.04, cx=0.5, cy=0.30, ease="linear"),
    "map": dict(zoom=1.0, cx=0.55, cy=0.52, zoom_to=1.20, cx_to=0.66, cy_to=0.61),
    "box": dict(zoom=1.0, zoom_to=1.08, cx=0.5, cy=0.62, ease="linear"),
    "plane": dict(zoom=1.12, zoom_to=1.22, cx=0.30, cy=0.22, ease="linear"),
    "ship": dict(zoom=1.12, zoom_to=1.20, cx=0.45, cy=0.40, ease="linear"),
    "globe": dict(zoom=1.08, zoom_to=1.40, cx=0.70, cy=0.22),
    "ctrl": dict(keys=[(0.00, 1.55, 0.70, 0.22), (round(V[26] - m.cutCtrl - 0.35, 3), 1.55, 0.70, 0.22),
                       (round(V[26] - m.cutCtrl + 0.15, 3), 1.10, 0.57, 0.40),
                       (round(m.cutCEO - m.cutCtrl, 3), 1.14, 0.59, 0.40)]),
    "ceo": dict(keys=[(t, round(1.14 + (z - 1.42) * 1.0, 3), cx, round(0.35 - 0.065 * t / (m.cutEnd - m.cutCEO), 3))
                      for (t, z, cx, cy) in m._ceo_keys(m.cutEnd - m.cutCEO)]),   # the head stays whole as he leans in
}
_new = []
for s in SEGMENTS:
    s = dict(s)
    sid = s["id"]
    if sid in SQ:
        for k in ("keys", "zoom", "zoom_to", "cx", "cx_to", "cy", "cy_to", "zoom_t0", "zoom_t1"):
            s.pop(k, None)
        s.update(SQ[sid])
        if sid in ("map", "globe", "agent"):                    # keep the shot's own zoom timing where it had one
            for k in ("zoom_t0", "zoom_t1"):
                if k in _PLAN_BY_ID[sid]:
                    s[k] = _PLAN_BY_ID[sid][k]
    _new.append(s)
SEGMENTS = _new
_by = {s["id"]: s for s in SEGMENTS}

# ---------------------------------------------------------------------------- 9:16 graphics laid out for the square
# the opening and the end: the 9:16 card is rendered as designed, then cropped
_by["hook"]["kind"] = "hook_v12_sq"
_by["hook"]["crop_y"] = 450                                     # the type sits between rows 610 and 1480
_by["end"]["kind"] = "endslate_v9_sq"
_by["end"]["crop_y"] = 300                                      # logo, slogan and fine print sit between 355 and 1340
ENDSLATE_V9["studio_logo_y"] = 760                              # the studio card is centred in the same window
ENDSLATE_V9["tag_y"] = 1000

# the VIP card: no blurred-sign shade (it is out of the frame), the sheen follows the ribbon
_by["vip"]["overlays"] = [dict(o, y0=380, y1=820) if o["kind"] == "sheen" else o
                          for o in _by["vip"]["overlays"] if o["kind"] != "shade"]
# the hero: the plates are rebuilt at the bottom of the square
_by["hero"]["lift"] = dict(_by["hero"]["lift"], width=820, cx=540, y=822)
# the shipment tracker at the top; the Eshkol marker keeps its tracked position and a label above the ring
for _n in ("box", "plane", "ship", "globe"):
    _by[_n]["overlays"] = [dict(o, y0=36, y1=178) for o in _by[_n]["overlays"]]
for o in _by["map"]["overlays"]:
    if o["kind"] == "eshkol_marker":
        o["label_off"] = (30, -78)
# the CEO: title and plates in the lower part of the square (the face stays above them)
for o in _by["ceo"]["overlays"]:
    if o["kind"] == "ceo_title":
        o.update(y=812, cx=490)
    if o["kind"] == "ceo_plate":
        o.update(y1=846, y2=958, cx=520)

# ---------------------------------------------------------------------------- captions
CAPTIONS["margin_v"] = 84                                       # above the Facebook player controls
CAPTIONS["margin_l"] = 70
CAPTIONS["margin_r"] = 70
CAPTIONS["size"] = CAPTIONS["punch_size"] = 90
CAPTIONS["big_size"] = 128
