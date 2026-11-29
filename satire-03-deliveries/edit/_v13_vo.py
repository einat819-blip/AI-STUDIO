# -*- coding: utf-8 -*-
# Narration lines of V13 (V12 list; row breaks changed so that stacked captions stay short): the V9 list with old 6, 14 and 19 split in two (scripts/make_words_v12.py), the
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

# V13: lines that fit on ONE caption row at 96 px keep no manual break, so a stacked block is never taller than needed
_ONE_ROW = {"משלוח פעם\\Nבשבוע!": "משלוח פעם בשבוע!", "אנחנו גובים\\Nעליו.": "אנחנו גובים עליו.",
            "אבל אנחנו\\Nבישראל.": "אבל אנחנו בישראל.", "זה קצת\\Nיותר מורכב.": "זה קצת יותר מורכב."}
LINES = [(_ONE_ROW.get(t, t), h, o) for (t, h, o) in LINES]
