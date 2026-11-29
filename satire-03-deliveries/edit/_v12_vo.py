# -*- coding: utf-8 -*-
# Narration lines of V12: the V9 list with old 6, 14 and 19 split in two (scripts/make_words_v12.py), the
# second half of old 6 without a caption (it plays over the VIP card), and the geography line dropped
# (the opening already told the viewer that Eshkol is in Israel).
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _v9_vo import LINES as _V9  # noqa: E402

Y = "yellow"
LINES = []
for i, (txt, hl, opt) in enumerate(_V9):
    if i == 6:
        LINES += [("אז אתם במסלול", {}, {}), ("המיוחד שלנו.", {}, dict(caption=False))]
    elif i == 14:
        LINES += [("אתם עושים\\Nאת המשלוח,", {}, {}), ("אנחנו גובים\\Nעליו.", {"גובים": Y}, {})]
    elif i == 18:
        LINES.append((txt, hl, dict(opt, drop=True)))          # "מבחינה גיאוגרפית, כן." (not used)
    elif i == 19:
        LINES += [("מבחינתנו,", {}, {}), ("זה קצת\\Nיותר מורכב.", {"מורכב.": Y}, {})]
    else:
        LINES.append((txt, hl, opt))
