# -*- coding: utf-8 -*-
"""Derived sources (lossless), rebuilt from the original clips.

S04_vip_card_slow2.5x.mp4: the VIP card is fully inside the frame only in the first
1.6 s of the clip (after that it grows past the frame edges). That part is slowed
to 2.5x (3.87 s) with motion-compensated interpolation, so the whole card,
"הזכות להמתין" included, can stay on screen for the length of the line.

  python3 scripts/make_derived.py
"""
import os
import subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
src = os.path.join(ROOT, "source", "clips", "S04_vip_card.mp4")
out = os.path.join(ROOT, "source", "derived", "S04_vip_card_slow2.5x.mp4")
os.makedirs(os.path.dirname(out), exist_ok=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-t", "1.6", "-i", src, "-map", "0:v:0", "-vf",
                "minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,setpts=2.5*PTS",
                "-an", "-c:v", "libx264", "-qp", "0", "-preset", "veryslow", "-r", "24", out], check=True)
print("wrote", out)

# V10: the same slow-motion, but 1.9 s of the original (4.75 s): the VIP shot is ONE continuous take
# (card -> push toward the ribbon), so no cut to the oversized card is needed.
out2 = os.path.join(ROOT, "source", "derived", "S04_vip_card_slow2.5x_long.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-t", "1.9", "-i", src, "-map", "0:v:0", "-vf",
                "minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,setpts=2.5*PTS",
                "-an", "-c:v", "libx264", "-qp", "0", "-preset", "veryslow", "-r", "24", out2], check=True)
print("wrote", out2)
