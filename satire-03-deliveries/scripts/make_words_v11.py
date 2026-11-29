# -*- coding: utf-8 -*-
"""V11: split two narration lines at a natural word boundary so the edit can hold a precise, comic
pause BEFORE the punch. The recording is untouched (no re-speed, no new audio): only the line
boundaries move, to the middle of the existing gap between two words.

  old line 14  "אתם עושים את המשלוח, | אנחנו גובים עליו."   split before "אנחנו"
  old line 19  "מבחינתנו, | זה קצת יותר מורכב."              split before "זה"

Writes edit/narration_v11_words.json (28 lines instead of 26).
"""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
d = json.load(open(os.path.join(ROOT, "edit", "narration_v8_words.json"), encoding="utf-8"))
SPLITS = {14: 4, 19: 1}            # old line -> index of the first word of the second half
lines, chunks, new_index = [], [], {}
for i, (ln, ch) in enumerate(zip(d["lines"], d["chunks"])):
    new_index[i] = len(lines)
    if i in SPLITS:
        k = SPLITS[i]
        mid = (ln[k - 1]["end"] + ln[k]["start"]) / 2
        lines += [ln[:k], ln[k:]]
        chunks += [[ch[0], mid], [mid, ch[1]]]
    else:
        lines.append(ln)
        chunks.append(ch)
d["lines"], d["chunks"] = lines, chunks
d["note"] = "V11: lines 14 and 19 of V8 split in two (see scripts/make_words_v11.py)"
json.dump(d, open(os.path.join(ROOT, "edit", "narration_v11_words.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(lines), "lines;", {k: v for k, v in new_index.items() if k in (13, 14, 15, 19, 20, 25)})
