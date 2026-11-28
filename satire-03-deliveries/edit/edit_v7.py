# -*- coding: utf-8 -*-
"""Edit decision list, V7 (final cut): "משלוחים לכל חלקי הארץ*".

Built from v6_short. Same narration file, same scenes and order; no new footage.
The timeline is computed from the narration's real word timings: every line
plays whole at the narrator's pace, only the gaps between lines are edited.

What changed from v6_short (49.9 s -> ~45 s):
- open: tighter gaps, "אשכול?!" at ~5.7 s, music hard-stopped on the word
- VIP card: the card is complete on screen the whole time (first 1.6 s of the
  clip, slowed 2.5x with motion interpolation; see scripts/make_derived.py)
- colour/tone: the four realistic shots lifted toward the animated look
  (shadow lift, midtone gamma, saturation, warmth), per shot
- pickup point: cut to the length of the two lines
- control room: punch-in on "יעד שאפתני מדי: אשכול" with the alarm, then the
  team; only "בואו לא נגזים." is captioned; error tone, then silence
- CEO: face tracked to the centre of the frame; his line sits clear of the
  TikTok/Reels right rail; ends on the smug smile
- the old ending (her in uniform + "חוץ מהחלק שלכם. בהצלחה!") is removed
- new end slide: "משלוחים / לכל חלקי הארץ!" -> +0.5 s "הפריפריה נמכרת בנפרד."
  (narrated) -> logo + tagline. The narrator's second "משלוחים לכל חלקי הארץ!"
  (line 23) is not used: the slogan is on screen and said at the open, and the
  half-second beat before the punch would not fit its 2 s read.
- dry sound: no buzzer, no extra sparkle, one till only; silence and hard
  music stops carry the jokes
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _v6_vo import LINES  # noqa: E402

FPS = 30
W, H = 1080, 1920
DRAFT_LABEL = ""
PY_CLIPS = True
FINAL_CRF = 13
FINAL_PRESET = "veryslow"
LOSSLESS_INTERMEDIATES = True
TP_CEILING = -2.5
TIGHT_VO = True

NARRATION_WAV = "source/audio/narration_v6.wav"
NARRATION_TRANSCRIPT = "edit/narration_v6_transcript.json"
NARRATION_WORDS = "edit/narration_v6_words.json"

_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
_W = json.load(open(os.path.join(_ROOT, NARRATION_WORDS), encoding="utf-8"))["lines"]
D = [l[-1]["end"] - l[0]["start"] for l in _W]                      # spoken length of each line


def word_at(i, k):
    """offset of word k inside line i"""
    return _W[i][k]["start"] - _W[i][0]["start"]


# ------------------------------------------------------------------ timeline (output seconds)
V, Eo = {}, {}


def say(i, t):
    V[i] = round(t, 3)
    Eo[i] = round(t + D[i], 3)
    return Eo[i]


say(0, 0.05)
say(1, Eo[0] + 0.07)
cut2 = V[1] + word_at(1, 2) - 0.03                 # laptop on "ועד"
say(2, Eo[1] + 0.14)
cut3 = V[2] - 0.05                                  # agent: "רגע..."
say(3, Eo[2] + 0.12)                                # "אשכול?!"
say(4, Eo[3] + 0.45)                                # awkward silence, then "אה..."
say(5, Eo[4] + 0.25)
cut4a = V[5] + word_at(5, 2)                        # forced thumbs-up on "במסלול"
cutVIP = Eo[5] + 0.08
say(6, cutVIP + 0.22)
cut5a = Eo[6] + 0.38                                # time to read "הזכות להמתין"
say(7, cut5a + 0.10)
say(8, Eo[7] + 0.16)
cut5b = V[8] - 0.05
say(9, Eo[8] + 0.25)
cut5c = V[9] - 0.05
cutHero = Eo[9] + 0.12
say(10, cutHero + 0.18)
say(11, Eo[10] + 0.16)
cutPick = Eo[11] + 0.30
say(12, cutPick + 0.10)
say(13, Eo[12] + 0.12)
cutFlag = Eo[13] + 0.12
say(16, cutFlag + 0.08)
cutMap = Eo[16] + 0.12
say(17, cutMap + 0.08)
say(18, Eo[17] + 0.22)
cutChina = Eo[18] + 0.13
say(19, cutChina + 0.10)
cut11b = V[19] + word_at(19, 2)                     # plane on "יצאה"
say(20, Eo[19] + 0.13)
cut11c = V[20] - 0.03                               # ship on "חצתה"
cut11d = V[20] + word_at(20, 2) - 0.03              # globe/flag on "והגיעה"
cutCtrl = Eo[20] + 0.15                             # hard stop, alarm, the error message
cutCtrlWide = cutCtrl + 0.70
say(21, cutCtrlWide + 0.10)
say(22, Eo[21] + 0.25)
tError = Eo[22] + 0.08
cutCEO = Eo[22] + 0.50
cutEnd = cutCEO + 3.00
say(24, cutEnd + 0.50)                              # "הפריפריה נמכרת בנפרד." half a second after the title
tLogo = Eo[24] + 0.30
TOTAL = round(tLogo + 1.90, 3)

C = "source/clips/"
GOLD = [dict(h=(8, 40), s_min=90, v_min=110)]
ORANGE_WHITE = [dict(h=(0, 22), s_min=150, v_min=150), dict(s_max=40, v_min=200)]
# tone/colour of the realistic shots, lifted toward the animated shots (see README)
G_VIP = dict(black=0.03, gamma=0.72, sat=1.0, a=0.0, b=-1.0)
G_HERO = dict(black=0.03, gamma=0.83, sat=1.15, a=0.0, b=2.0)
G_CTRL = dict(black=0.03, gamma=0.78, sat=1.08, a=-2.0, b=3.0)
G_CEO = dict(black=0.03, gamma=0.85, sat=1.35, a=0.0, b=2.0)

_PLAN = [
    ("1", 0.0, dict(src=C + "S01_courier_billboard.mp4", tin=0.00)),
    ("2", cut2, dict(src=C + "S02_curly_orders_laptop.mp4", tin=3.75)),
    ("3", cut3, dict(src=C + "S03_agent_shock_eshkol.mp4", tin=1.00, zoom=1.0, cx=0.60, cy=0.50,
                     zoom_to=1.30, cx_to=0.53, cy_to=0.33,
                     zoom_t0=round(V[3] - cut3 - 0.16, 3), zoom_t1=round(V[3] - cut3 + 0.01, 3), ease="out")),
    ("4a", cut4a, dict(src=C + "S05a_agent_thumbs_up.mp4", tin=0.00, zoom=1.0, zoom_to=1.08, ease="linear")),
    ("vip", cutVIP, dict(src="source/derived/S04_vip_card_slow2.5x.mp4", tin=0.55, zoom=1.0, zoom_to=1.03,
                         cx=0.485, cy=0.42, ease="linear", grade=G_VIP,
                         patches=[dict(kind="soften", y0=880, feather=60, sigma=16, dark=0.45)])),
    ("5a", cut5a, dict(src=C + "S05a_agent_thumbs_up.mp4", tin=1.35)),
    ("5b", cut5b, dict(src=C + "S05a_agent_thumbs_up.mp4", tin=3.20)),
    ("5c", cut5c, dict(src=C + "S05a_agent_thumbs_up.mp4", tin=4.37, zoom=1.18, cx=0.47, cy=0.35)),
    ("hero", cutHero, dict(src=C + "S06_hero_courier_departure.mp4", tin=0.25, zoom=1.26, cx=0.58, cy=0.397,
                           zoom_to=1.30, ease="linear", grade=G_HERO,
                           patches=[dict(kind="reveal", rect=(20, 1090, 692, 1166), t=round(V[11] - cutHero, 3),
                                         wipe=0.35)],
                           lift=dict(rect=(0, 985, 704, 1185), accents=GOLD, keep_n=1, width=900, cx=500, y=1190))),
    ("7", cutPick, dict(src=C + "S07_pickup_point_boxes.mp4", tin=1.00)),
    ("9", cutFlag, dict(src=C + "S09_curly_israel_flag.mp4", tin=1.85)),
    ("10", cutMap, dict(src=C + "S10_agent_distribution_map.mp4", tin=0.53, zoom=1.12, cx=0.60, cy=0.48,
                        zoom_to=1.45, cx_to=0.66, cy_to=0.55,
                        zoom_t0=round(V[18] - cutMap - 0.10, 3), zoom_t1=round(V[18] - cutMap + 0.40, 3),
                        ease="inout")),
    ("11a", cutChina, dict(src=C + "S11_package_world_journey.mp4", tin=0.00, zoom=1.0, zoom_to=1.06,
                           ease="linear")),
    ("11b", cut11b, dict(src=C + "S11_package_world_journey.mp4", tin=2.40, zoom=1.30, zoom_to=1.38, cx=0.22,
                         cy=0.20, ease="linear")),
    ("11c", cut11c, dict(src=C + "S11_package_world_journey.mp4", tin=3.45, zoom=1.28, zoom_to=1.34, cx=0.45,
                         cy=0.32, ease="linear")),
    ("11d", cut11d, dict(src=C + "S11_package_world_journey.mp4", tin=4.62, zoom=1.22, zoom_to=1.42, cx=0.70,
                         cy=0.14, ease="out")),
    # control room: punch-in on the error message with the alarm, then the team
    ("14a", cutCtrl, dict(src=C + "S14_control_room.mp4", tin=2.04, zoom=1.55, zoom_to=1.62, cx=0.678,
                          cy=0.30, ease="linear", grade=G_CTRL, hide_logo=True)),
    ("14b", cutCtrlWide, dict(src=C + "S14_control_room.mp4", tin=2.74, zoom=1.0, zoom_to=1.06, cx=0.55,
                              cy=0.45, cx_to=0.60, cy_to=0.42, ease="linear", grade=G_CTRL, hide_logo=True)),
    # CEO: face tracked to the centre (measured from the clip), push-in on the smug smile
    ("15", cutCEO, dict(src=C + "S15_ceo_office.mp4", tin=2.65, grade=G_CEO, hide_logo=True,
                        keys=[(0.00, 1.42, 0.400, 0.34), (0.85, 1.42, 0.378, 0.34), (1.35, 1.42, 0.360, 0.34),
                              (1.90, 1.42, 0.450, 0.34), (2.35, 1.45, 0.465, 0.34), (3.00, 1.50, 0.455, 0.34)],
                        lift=dict(rect=(0, 882, 704, 1140), method="static", dark=(18, 20, 26), width=880,
                                  cx=500, y=1110))),
    ("end", cutEnd, dict(kind="endcard_v7")),
]

SEGMENTS = []
_starts = {}
for k, (sid, t0, d) in enumerate(_PLAN):
    t1 = _PLAN[k + 1][1] if k + 1 < len(_PLAN) else TOTAL
    f0, f1 = round(t0 * FPS), round(t1 * FPS)
    seg = dict(id=sid, shot=k + 1, kind=d.pop("kind", "clip"), **d)
    dur = (f1 - f0) / FPS
    if seg["kind"] == "clip":
        seg["tout"] = round(seg["tin"] + dur, 4)
    else:
        seg["dur"] = dur
    _starts[sid] = f0 / FPS
    SEGMENTS.append(seg)


def at(t):
    """absolute output time -> (segment id, offset)"""
    sid = max((s for s in _starts if _starts[s] <= t + 1e-6), key=lambda s: _starts[s])
    return sid, round(t - _starts[sid], 4)


# ------------------------------------------------------------------ narration + captions
_POS = {18: 430}                       # shot 10: above the red zone
_NO_CAPTION = {21}                     # control room: the screen says it ("יעד שאפתני מדי: אשכול")
_DROP = {14, 15, 23}                   # 14-15 cut in v6_short; 23 see docstring
VO = []
for i, (txt, hl, opt) in enumerate(LINES):
    opt = dict(opt)
    if i in _DROP:
        opt["drop"] = True
        VO.append(("1", 0.0, txt, hl, opt))
        continue
    if i in _POS:
        opt["marginv"] = _POS[i]
    if i in _NO_CAPTION:
        opt["caption"] = False
    VO.append((*at(V[i]), txt, hl, opt))

# ------------------------------------------------------------------ music
JB = 60 / 124 * 4
_epic_c = 20.0 - (cut11d - cutChina)          # epic section C downbeat lands on "והגיעה"
MUSIC = [
    (*at(0.0), "jingle_commercial", 0.0, at(V[3]), 0.0, 0.0, 0.008),                 # dead stop on "אשכול"
    (*at(cutVIP - 0.5), "fanfare_victory", 0.0, None, -2.0, 0.0, 0.3),                 # TAA on the VIP cut
    (*at(cut5a), "jingle_commercial", JB * 4, at(V[8]), 0.0, 0.03, 0.01),              # out on "באיזה יום?"
    (*at(cutHero), "epic_adventure", 20.0, at(cutPick), 0.0, 0.02, 0.12),             # heroic departure
    (*at(cutPick), "jingle_commercial", JB * 6, at(V[18]), 0.0, 0.03, 0.01),           # out on "מבחינתנו"
    (*at(cutChina), "epic_adventure", _epic_c, at(cutCtrl), 0.0, 0.0, 0.008,
     dict(ramp=(-8.0, 0.0, 3.3))),                                                     # builds, dead stop
    (*at(cutCtrlWide), "tension_control_room", 0.0, at(tError), -4.0, 0.15, 0.01),
    (*at(cutCEO), "jingle_commercial", JB * 2, at(cutEnd), -9.0, 0.25, 0.01, dict(lowpass=900)),  # office muzak
    (*at(cutEnd), "jingle_commercial", 0.0, at(V[24]), 0.0, 0.0, 0.008),               # sting, dead stop on the punch
]

# ------------------------------------------------------------------ sound
CLIP7 = "@clip:" + C + "S07_pickup_point_boxes.mp4"
SFX = [
    (*at(0.0), "sparkle", -7, 0.0, None),
    (*at(cut2 + 0.05), "click", -22, 0.0, None),
    (*at(cut2 + 0.22), "click", -23, 0.0, None),
    (*at(cut2 + 0.43), "click", -14, 0.0, None),
    (*at(cut2 + 0.88), "order_confirm", -12, 0.0, 0.32),
    (*at(V[3]), "room_office", 0, 0.0, round(cutVIP - V[3], 3)),
    (*at(cutVIP - 1.6), "riser", -9, 0.0, 1.62),
    (*at(V[8]), "clock_ticks", -12, 0.0, round(cutHero - V[8], 3)),
    (*at(cut5c), "room_office", 0, 0.0, round(cutHero - cut5c, 3)),
    (*at(cutHero), "applause", -17, 0.0, round(cutPick - cutHero, 3), dict(duck=True)),
    (*at(V[11] + word_at(11, 1) - 0.13), "cash_register", -15, 0.0, 0.7),            # bell on "תשלום"
    (*at(cutPick), "room_rural", -2, 0.0, round(cutFlag - cutPick, 3)),
    (*at(cutPick), CLIP7, -12, 1.00, round(cutFlag - cutPick, 3), dict(duck=True, gate_db=-26)),
    (*at(cutPick + 0.1), "cardboard_creak", -22, 0.0, round(cutFlag - cutPick - 0.1, 3)),
    (*at(cutFlag), "room_rural", -4, 0.0, round(cutMap - cutFlag, 3)),
    (*at(V[18]), "room_office", 0, 0.0, round(cutChina - V[18], 3)),
    (*at(cutChina + 0.15), "plane_flyby", -22, 0.0, 2.4),
    (*at(cut11c + 0.2), "ship_horn", -21, 0.0, 2.0),
    (*at(cutCtrl), "room_office", -2, 0.0, round(cutCEO - cutCtrl, 3)),
    (*at(cutCtrl), "alarm_beeps", -9, 0.0, 1.30, dict(duck=True)),
    (*at(cutCtrlWide + 0.1), "typing", -14, 0.0, round(V[22] - cutCtrlWide - 0.1, 3), dict(duck=True)),
    (*at(tError), "computer_error", -6, 0.0, None),
    (*at(cutCEO), "room_office", -4, 0.0, round(cutEnd - cutCEO, 3)),
    (*at(cutEnd), "room_rural", -12, 0.0, round(TOTAL - cutEnd, 3)),
]

DUCK_EXTRA = []
DUCK_OVERRIDES = [(*at(cutChina), round(cutCtrl - cutChina, 3), 10.0)]

CAPTIONS = dict(
    font="Heebo Black", size=91, punch_size=104, big_size=140,
    outline=7, shadow=3, outline_color="&H00401A0B&", shadow_color="&H90000000&",
    margin_l=100, margin_r=150, margin_v=520,
    punch_color="yellow", fade_in=90, stop_at_cuts=True,
    colors={"white": "&H00FFFFFF&", "yellow": "&H001EC8FF&", "red": "&H002B32E8&", "orange": "&H001F8AFF&"},
)

ENDCARD_V7 = dict(title_lines=["משלוחים", "לכל חלקי הארץ!"], title_size=118, title_y=700, title_in=0.12,
                  brush_file="v7_brush.png", brush_width=940, brush_y=962, brush_t=0.50, wipe=0.30,
                  card2_t=round(tLogo - cutEnd, 3), crossfade=0.25,
                  logo_width=640, logo_y=840, tagline_file="v5_tagline.png", tagline_y=1078, tagline_delay=0.30,
                  push=0.06, push_y=820)

LOGO = dict(width=200, x=800, y=132, opacity=0.92)

if __name__ == "__main__":
    for sid, t0, _d in _PLAN:
        print(f"{sid:>5} {t0:6.2f}")
    for i in sorted(V):
        print(f"VO {i:2d} {V[i]:6.2f}-{Eo[i]:6.2f} {LINES[i][0]}")
    print("TOTAL", TOTAL)
