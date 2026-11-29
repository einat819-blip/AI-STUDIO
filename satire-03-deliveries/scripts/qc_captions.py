# -*- coding: utf-8 -*-
"""Caption QC from build/captions.ass + the edit:

- every shown narration line has a caption, every caption matches its line's text
- reading time: time the complete line is on screen after its last word appears,
  and overall characters per second
- no two captions on screen at once, no caption running across a cut
- lines marked caption=False (text already in the picture) have no caption

  python3 scripts/qc_captions.py edit/edit_v7.py
"""
import importlib.util
import re
import sys

spec = importlib.util.spec_from_file_location("e", sys.argv[1])
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)


def ts(x):
    h, m, s = x.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


rows = re.findall(r"^Dialogue: 1,([0-9:.]+),([0-9:.]+),(\w+),,\d+,\d+,\d+,,(.*)$",
                  open("build/captions.ass", encoding="utf-8").read(), re.M)
events = []
for a, b, style, txt in rows:
    words = re.findall(r"\{(\\alpha&H(?:00|FF)&[^}]*)\}\{\\c&H[0-9A-F]+&\}([^{\\]+)", txt)
    # visible: alpha 00, or fading in to 00 (\t(...\alpha&H00&))
    words = [("00" if (tag.startswith("\\alpha&H00&") or "\\alpha&H00&)" in tag) else "FF", w) for tag, w in words]
    shown = [w.strip() for vis, w in words if vis == "00"]
    full = " ".join(w.strip() for _, w in words)
    events.append(dict(s=ts(a), e=ts(b), style=style, shown=shown, full=full, n=len(words)))

# group consecutive events of the same line
lines = []
for ev in events:
    if lines and lines[-1]["full"] == ev["full"] and abs(lines[-1]["e"] - ev["s"]) < 0.02:
        lines[-1]["e"] = ev["e"]
        lines[-1]["evs"].append(ev)
    else:
        lines.append(dict(full=ev["full"], s=ev["s"], e=ev["e"], evs=[ev], style=ev["style"]))

t, cuts = 0, []
for sg in E.SEGMENTS:
    d = (sg["tout"] - sg["tin"]) if sg["kind"] == "clip" else sg["dur"]
    t += round(d * E.FPS)
    cuts.append(t / E.FPS)

expected = [(page.replace("\\N", " "), opt) for _, _, txt, _, opt in E.VO
            if not opt.get("drop") and opt.get("caption", True) for page in txt.split("\\P")]
problems = 0
print(f"{'#':>2} {'on':>6} {'off':>6} {'full':>5} {'cps':>5}  text")
for k, ln in enumerate(lines):
    last_full = next((ev["s"] for ev in ln["evs"] if len(ev["shown"]) == ev["n"]), None)
    dwell = ln["e"] - last_full if last_full is not None else 0
    cps = len(ln["full"].replace(" ", "")) / max(ln["e"] - ln["s"], 1e-3)
    flags = []
    if k >= len(expected) or expected[k][0] != ln["full"]:
        flags.append("TEXT MISMATCH")
    if dwell < 0.40:
        flags.append("short dwell")
    if cps > 17:
        flags.append("fast")
    # a line may be spoken across a cut; its caption must not linger into the next shot
    if last_full is not None and any(last_full + 0.10 < c < ln["e"] - 0.02 for c in cuts):
        flags.append("tail crosses cut")
    if k and ln["s"] < lines[k - 1]["e"] - 0.01:
        flags.append("overlap")
    problems += bool(flags)
    print(f"{k:2d} {ln['s']:6.2f} {ln['e']:6.2f} {dwell:5.2f} {cps:5.1f}  {ln['full']}  {' '.join(flags)}")
if len(lines) != len(expected):
    print(f"COUNT MISMATCH: {len(lines)} captions, {len(expected)} expected")
    problems += 1
silent = [txt.replace("\\N", " ") for _, _, txt, _, opt in E.VO if not opt.get("drop") and not opt.get("caption", True)]
print("not captioned (text in picture / by design):", " | ".join(silent))
print("caption problems:", problems)
