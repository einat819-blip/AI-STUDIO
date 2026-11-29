# -*- coding: utf-8 -*-
"""V12: split three narration lines of the V8 recording at a natural word boundary (no re-speed, no new audio):
  old 6   "אז אתם במסלול | המיוחד שלנו."          (the second half plays over the VIP card, so it has no caption)
  old 14  "אתם עושים את המשלוח, | אנחנו גובים עליו."   (held pause before the punch)
  old 19  "מבחינתנו, | זה קצת יותר מורכב."            (held pause before the punch)
Writes edit/narration_v12_words.json (29 lines)."""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
d = json.load(open(os.path.join(ROOT, "edit", "narration_v8_words.json"), encoding="utf-8"))
SPLITS = {6: 3, 14: 4, 19: 1}
lines, chunks, first = [], [], {}
for i, (ln, ch) in enumerate(zip(d["lines"], d["chunks"])):
    first[i] = len(lines)
    if i in SPLITS:
        k = SPLITS[i]
        mid = (ln[k - 1]["end"] + ln[k]["start"]) / 2
        lines += [ln[:k], ln[k:]]
        chunks += [[ch[0], mid], [mid, ch[1]]]
    else:
        lines.append(ln)
        chunks.append(ch)
d["lines"], d["chunks"] = lines, chunks
d["note"] = "V12: V8 lines 6, 14 and 19 split in two (scripts/make_words_v12.py)"
json.dump(d, open(os.path.join(ROOT, "edit", "narration_v12_words.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(lines), "lines; first new index of old lines:", first)
