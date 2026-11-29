# -*- coding: utf-8 -*-
"""Reading-time QC for every caption and every piece of on-screen text.

  python3 scripts/qc_caption_dwell.py edit/edit_v13.py

1. Captions (build/captions.ass): consecutive Dialogue events are one caption BLOCK (word by word, stacked lines).
   For each block: start, the moment its LAST word is fully visible (last event start + fade), end, and the reading
   time = end - full. It must be >= the dwell the edit asked for. Also reports events that overlap in time (two
   captions competing) and captions that run across a cut.
2. In-picture text (plates, titles, the sign, the card, the slate): the window in which it is complete on the screen.
"""
import importlib.util
import re
import sys

spec = importlib.util.spec_from_file_location("e", sys.argv[1])
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)
FADE = 0.11


def ts(x):
    h, m, s = x.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


ev = []
for ln in open("build/captions.ass", encoding="utf-8"):
    if ln.startswith("Dialogue:") and ",Cap," in ln or ln.startswith("Dialogue:") and ",Big," in ln or ln.startswith("Dialogue:") and ",Punch," in ln:
        p = ln.split(",", 9)
        txt = p[9].strip()
        ev.append((ts(p[1]), ts(p[2]), txt))
ev.sort()
groups = []
for s, e, t in ev:
    if groups and s - groups[-1]["end"] < 0.03:
        g = groups[-1]
        g["end"] = max(g["end"], e)
        g["last_start"] = s
        g["txt"] = t
    else:
        groups.append(dict(start=s, end=e, last_start=s, txt=t))
cuts = sorted(sg["start"] for sg in E.SEGMENTS_STARTS) if hasattr(E, "SEGMENTS_STARTS") else sorted(E._starts.values())


def plain(t):
    t = re.sub(r"\{[^}]*\}", "", t.replace("\\N", " "))
    return t.strip()


need = [b["dwell"] for b in getattr(E, "CAPTION_BLOCKS", [])]
print(f"{'#':>2} {'start':>6} {'full':>6} {'end':>6} {'read':>5} {'need':>5}  text")
bad = 0
for k, g in enumerate(groups):
    full = g["last_start"] + FADE
    read = g["end"] - full
    nd = need[k] if k < len(need) else 2.0
    flag = "" if read >= nd - 0.06 else "  <-- SHORT"
    bad += bool(flag)
    # where do cuts fall while this block is on the screen? (informational: stacked blocks may cross a cut)
    inside = [round(c, 2) for c in cuts if g["start"] + 0.05 < c < g["end"] - 0.05]
    print(f"{k:2d} {g['start']:6.2f} {full:6.2f} {g['end']:6.2f} {read:5.2f} {nd:5.2f}  {plain(g['txt'])}"
          + (f"   (cut at {inside})" if inside else "") + flag)

print("\ncaptions that overlap in time (competing):")
ov = 0
for a, b in zip(groups, groups[1:]):
    if b["start"] < a["end"] - 0.02:
        ov += 1
        print(f"  block ending {a['end']:.2f} overlaps the one starting {b['start']:.2f}")
print("  none" if not ov else f"  {ov}")

print("\non-screen text (complete on the screen, seconds):")
items = [
    ("hook sentence 1", 0.2, E.HOOK),
    ("hook sentence 2", E.HOOK_V12["t_b"] + E.HOOK_V12["gap_punch"] + 0.2, E.HOOK),
    ("VIP card (no captions on it)", E._starts["vip"], E._starts["pitch"]),
    ("hero plate 2 (the fee)", E.V[13] + 0.35, E._starts["pickup"]),
    ("error sign", E._starts["ctrl"], E.V[26] - 0.35),
    ("CEO title", E.tTitleIn + 0.30, E.tTitleOut),
    ("CEO line 1", E.tCeo1 + 0.28, E.cutEnd),
    ("CEO punch", E.tCeo2 + 0.28, E.cutEnd),
    ("slate slogan", 0.0 + E.cutEnd, E.tTr),
    ("slate fine print", E.tFine, E.tTr),
    ("studio sentence", E.tTr + 1.0, E.TOTAL),
]
need_pic = {"hook sentence 1": 2.0, "hook sentence 2": 2.0, "VIP card (no captions on it)": 3.0, "hero plate 2 (the fee)": 3.0,
            "error sign": 2.4, "CEO title": 2.2, "CEO line 1": 2.0, "CEO punch": 2.5, "slate slogan": 3.0,
            "slate fine print": 2.0, "studio sentence": 3.2}
for name, a, b in items:
    d = b - a
    nd = need_pic[name]
    flag = "" if d >= nd - 0.06 else "  <-- SHORT"
    bad += bool(flag)
    print(f"  {name:32} {a:6.2f} -> {b:6.2f}  {d:5.2f} s  (need {nd}){flag}")
print("\nRESULT:", "all reading times met" if not bad and not ov else f"{bad} too short, {ov} overlaps")
