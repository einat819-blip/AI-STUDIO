# -*- coding: utf-8 -*-
"""Audio QC: integrated loudness, true peak, and loudness JUMPS along the film.

  python3 scripts/qc_audio.py renders/V10.mp4 [--jump 5]

Uses ffmpeg's ebur128 filter (momentary loudness, 400 ms window, 10 Hz log). Reports
  - integrated loudness (LUFS), loudness range, true peak (dBTP)
  - a one-line-per-second profile of short-term loudness
  - every place where the momentary loudness moves by more than --jump LU within 0.5 s,
    ignoring the deliberate dead-stops (anything that falls below -45 LUFS counts as silence)
"""
import re
import subprocess
import sys

path = sys.argv[1]
jump = float(sys.argv[sys.argv.index("--jump") + 1]) if "--jump" in sys.argv else 5.0

r = subprocess.run(["ffmpeg", "-v", "verbose", "-nostats", "-i", path, "-vn", "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
rows = []
for m in re.finditer(r"t:\s*([\d.]+)\s+TARGET:\S+\s+LUFS\s+M:\s*(-?[\d.]+|-inf)\s+S:\s*(-?[\d.]+|-inf)", r):
    t = float(m.group(1))
    M = -120.0 if "inf" in m.group(2) else float(m.group(2))
    S = -120.0 if "inf" in m.group(3) else float(m.group(3))
    rows.append((t, M, S))
summ = r.split("Summary:")[-1]
print(summ.strip())
print(f"\n({len(rows)} loudness samples parsed)")
assert rows, "no loudness samples parsed"

print("\nprofile (short-term loudness, LUFS, once per second):")
if rows:
    sec = {}
    for t, M, S in rows:
        sec.setdefault(int(t), []).append(S)
    print("  " + "  ".join(f"{s:02d}:{v[-1]:6.1f}" for s, v in sorted(sec.items())))

print(f"\nshort-term (3 s) loudness moves > {jump} LU within 1 s (events; a side below -26 LUFS is a dead stop / silence, not counted):")
ev = []
for k in range(10, len(rows)):
    a, b = rows[k - 10][2], rows[k][2]          # short-term loudness (3 s window), compared 1 s apart
    if a > -26 and b > -26 and abs(b - a) > jump:
        if ev and rows[k][0] - ev[-1]["t1"] < 0.8 and (b - a) * ev[-1]["d"] > 0:
            ev[-1]["t1"] = rows[k][0]
            ev[-1]["b"] = b
        else:
            ev.append(dict(t0=rows[k - 10][0], t1=rows[k][0], a=a, b=b, d=b - a))
for e in ev:
    print(f"  {e['t0']:5.1f}-{e['t1']:5.1f}s  {e['a']:6.1f} -> {e['b']:6.1f} LUFS  ({e['b'] - e['a']:+.1f} LU)")
print("  none" if not ev else f"  {len(ev)} events")
