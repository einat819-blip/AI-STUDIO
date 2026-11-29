# -*- coding: utf-8 -*-
"""Edit decision list, V9 (final polish of V8): "משלוחים לכל חלקי הארץ*".

Same scenes, same order, same narration; no new scenes, not longer than V8.

What changed from V8
- VIP card: no blurred areas. The card + velvet cushion + plaque stay sharp; everything
  below the cushion (the small-print panel of the source) is replaced by a clean dark
  velvet gradient that continues the cushion's colours. The ribbon punch-in is composed
  the same way.
- Agent: shorter. The shock shot ends right after "אה...", the forced smile is the START of
  the same take that later carries the pitch (the VIP card is a cutaway inside it), so he
  is seen in four scenes only: shock, smile/pitch, the truth close-up, the map.
- Colour: every shot is measured (Lab) and graded toward one shared look
  (scripts/color_match.py -> edit/grade_v9.json): exposure, contrast, saturation, temperature.
- No corner logo. The studio is branded in the end sequence only.
- Captions: 100 px (+19%), one font, one position, one accent colour, no duplicates;
  long lines are broken into pages (\\P) instead of getting smaller.
- China -> Israel is ~1.4 s shorter ("אבל מכאן לאשכול?" is now said over the control room,
  cut on "אבל"), and the control-room shot gets that time: the error sign is framed large and
  stays readable for the whole line, then the camera opens up to the shrug on "בואו לא נגזים".
- CEO: unchanged (two-beat reveal).
- End: new luxury commercial close (scripts/overlays_v9.py): company logo drawn in, slogan
  word by word, an asterisk pops after a short pause, the fine print on the narrator's words,
  a light streak into the AINATI STUDIOS logo with a bloom + tagline.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _v9_vo import LINES  # noqa: E402

FPS = 30
W, H = 1080, 1920
DRAFT_LABEL = ""
PY_CLIPS = True
FINAL_CRF = 13
FINAL_PRESET = "veryslow"
LOSSLESS_INTERMEDIATES = True
TP_CEILING = -2.5
TIGHT_VO = True
GRAPHICS_REV = 10
FINISH_VF = "eq=contrast=1.03:saturation=1.03,vignette=angle=0.45"
GRADE_JSON = "grade_v9.json"
# no LOGO: the corner logo is gone

NARRATION_WAV = "source/audio/narration_v6.wav"
NARRATION_TRANSCRIPT = "edit/narration_v6_transcript.json"
NARRATION_WORDS = "edit/narration_v8_words.json"

_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
_W = json.load(open(os.path.join(_ROOT, NARRATION_WORDS), encoding="utf-8"))["lines"]
D = [l[-1]["end"] - l[0]["start"] for l in _W]
_score = json.load(open(os.path.join(_ROOT, "assets", "music", "score_v8_map.json")))


def word_at(i, k):
    return _W[i][k]["start"] - _W[i][0]["start"]


V, Eo = {}, {}


def say(i, t):
    V[i], Eo[i] = round(t, 3), round(t + D[i], 3)
    return Eo[i]


# ------------------------------------------------------------------ timeline (film seconds)
say(0, 0.05)                                   # "משלוחים לכל חלקי הארץ!"
cutOrder = V[0] + word_at(0, 2) - 0.03         # she orders, mid-slogan
cutAgent = Eo[0] + 0.04
say(3, cutAgent + 0.05)                        # "איפה אתם גרים?"
say(4, Eo[3] + 0.08)                           # "אשכול?!"  (crash zoom, music dead)
say(5, Eo[4] + 0.34)                           # silence ... "אה..."
cutSmile = Eo[5] + 0.12                        # the forced smile: the cover-up
say(6, cutSmile + 0.06)                        # "אז אתם במסלול המיוחד שלנו."
cutVIP = V[6] + word_at(6, 3) - 0.07           # the card arrives on "המיוחד" (the 2nd caption page lands on the card)
say(7, Eo[6] + 0.16)                           # "מסלול פרימיום לתושבי הפריפריה."
cutRibbon = Eo[7] + 0.20                       # beat, then the punch-in on "הזכות להמתין"
cutPitch = cutRibbon + 0.88                    # back to the SAME take (S05a continues where the smile stopped)
say(8, cutPitch + 0.04)                        # "משלוח פעם בשבוע!"
say(9, Eo[8] + 0.12)                           # "באיזה יום?"
say(10, Eo[9] + 0.26)                          # silence, then "אנחנו לא אוהבים להתחייב." (slow push-in to the grimace)
cutHero = Eo[10] + 0.10
say(11, cutHero + 0.15)                        # "משלוח עד הבית,"
say(12, Eo[11] + 0.13)                         # "בתוספת תשלום על האומץ של הנהג."
cutPick = Eo[12] + 0.24
say(14, cutPick + 0.10)                        # "אתם עושים את המשלוח, אנחנו גובים עליו."
cutFlag = Eo[14] + 0.10
say(17, cutFlag + 0.06)                        # "אבל אנחנו בישראל."
cutMap = Eo[17] + 0.10
say(18, cutMap + 0.06)                         # "מבחינה גיאוגרפית, כן."
say(19, Eo[18] + 0.18)                         # "מבחינתנו, זה קצת יותר מורכב."
cutChina = Eo[19] + 0.04
say(20, cutChina + 0.04)                       # "החבילה שלכם יצאה מסין,"
cutPlane = V[20] + word_at(20, 2)
say(21, Eo[20] + 0.05)                         # "חצתה אוקיינוסים והגיעה לישראל!"
cutShip = V[21] - 0.03
cutGlobe = V[21] + word_at(21, 2) - 0.03
tHit = Eo[21] - 0.03                           # the end of "לישראל!" = the hit, the freeze
say(22, tHit + 0.30)                           # silence ... "אבל מכאן לאשכול?"
cutCtrl = V[22] - 0.06                         # cut on "אבל": the sign is on screen for the whole line
say(23, Eo[22] + 0.46)                         # "בואו לא נגזים."
tError = Eo[23] + 0.10
cutCEO = Eo[23] + 0.72
tCeo1, tCeo2 = cutCEO + 0.30, cutCEO + 1.85
cutEnd = cutCEO + 3.85
say(24, cutEnd + 0.30)                         # slogan on the end sequence
say(25, Eo[24] + 0.50)                         # fine print (after the asterisk's pause)
tTr = Eo[25] + 0.42                            # the light streak into the studio card
tLogo = tTr + 0.22
TOTAL = round(tTr + 2.55, 3)

C = "source/clips/"
GOLD_ACC = [dict(h=(8, 40), s_min=90, v_min=110)]
_GJ = os.path.join(_ROOT, "edit", GRADE_JSON)
GRADES = json.load(open(_GJ)) if os.path.exists(_GJ) else {}
FLOOR_VIP = dict(kind="fill_floor", y0=925, feather=190, color=(12, 2, 6))
TRACKER = dict(kind="tracker", t_in=round(cutChina + 0.25, 3), t_go=round(cutPlane, 3), t_arrive=round(tHit, 3))

# colour match: which shots define the look, and how far each shot is pulled toward it
COLOR_REFERENCE = ["billboard", "order", "agent", "smile", "pitch", "pickup", "flag", "map", "box",
                   "plane", "ship", "globe"]
COLOR_DEFAULT = (0.55, 0.50, 0.60, 0.45)           # (lightness, contrast, chroma, temperature)
COLOR_STRENGTH = {
    "vip": (0.40, 0.30, 0.45, 0.30), "ribbon": (0.40, 0.30, 0.45, 0.30),   # keep the black-and-gold identity
    "hero": (1.0, 0.80, 0.80, 0.60), "ctrl": (0.75, 0.70, 0.70, 0.50), "ceo": (1.0, 0.80, 0.80, 0.60),
}

_PLAN = [
    ("billboard", 0.0, dict(src=C + "S01_courier_billboard.mp4", tin=0.25, zoom=1.0, zoom_to=1.05, ease="linear")),
    ("order", cutOrder, dict(src=C + "S02_curly_orders_laptop.mp4", tin=3.95, zoom=1.06, zoom_to=1.10,
                             ease="linear")),
    ("agent", cutAgent, dict(src=C + "S03_agent_shock_eshkol.mp4", tin=1.61, zoom=1.0, cx=0.60, cy=0.50,
                             zoom_to=1.30, cx_to=0.53, cy_to=0.33,
                             zoom_t0=round(V[4] - cutAgent - 0.16, 3), zoom_t1=round(V[4] - cutAgent + 0.01, 3),
                             ease="out")),
    ("smile", cutSmile, dict(src=C + "S05a_agent_thumbs_up.mp4", tin=0.00, zoom=1.0, zoom_to=1.05, ease="linear")),
    ("vip", cutVIP, dict(src="source/derived/S04_vip_card_slow2.5x.mp4", tin=0.08, zoom=1.0, zoom_to=1.03,
                         cx=0.485, cy=0.508, pad_bottom=60, ease="linear", patches=[FLOOR_VIP],
                         overlays=[dict(kind="sheen", t0=round(cutVIP + 0.5, 3), t1=round(cutVIP + 1.4, 3),
                                        gain=0.16, width=70, y0=150, y1=1300)])),
    ("ribbon", cutRibbon, dict(src=C + "S04_vip_card.mp4", tin=4.40, zoom=1.14, zoom_to=1.18, cx=0.535, cy=0.43,
                               ease="out", patches=[dict(kind="fill_floor", y0=802, feather=230, ramp=11, ref_color=(20, 11, 13),
                                                     color=(9, 2, 5), glow=((170, 84, 26), 0.50, 300))])),
    # one continuous shot: wide for the pitch, then a slow push-in that lands on the grimace for the truth
    ("pitch", cutPitch, dict(src=C + "S05a_agent_thumbs_up.mp4", tin=round(cutVIP - cutSmile, 3),
                             keys=[(0.0, 1.0, 0.50, 0.50), (round(V[10] - cutPitch - 0.55, 3), 1.04, 0.50, 0.48),
                                   (round(V[10] - cutPitch + 0.05, 3), 1.52, 0.48, 0.31),
                                   (round(cutHero - cutPitch, 3), 1.60, 0.48, 0.30)])),
    ("hero", cutHero, dict(src=C + "S06_hero_courier_departure.mp4", tin=0.40,
                           keys=[(0.0, 1.26, 0.58, 0.392), (3.8, 1.42, 0.56, 0.36)],
                           patches=[dict(kind="reveal", rect=(20, 1090, 692, 1166), t=round(V[12] - cutHero, 3),
                                         wipe=0.35)],
                           lift=dict(rect=(0, 985, 704, 1185), accents=GOLD_ACC, keep_n=1, width=900, cx=500,
                                     y=1190))),
    ("pickup", cutPick, dict(src=C + "S07_pickup_point_boxes.mp4", tin=1.55, zoom=1.0, zoom_to=1.05,
                             ease="linear")),
    ("flag", cutFlag, dict(src=C + "S09_curly_israel_flag.mp4", tin=1.85, zoom=1.0, zoom_to=1.04, ease="linear")),
    ("map", cutMap, dict(src=C + "S10_agent_distribution_map.mp4", tin=0.53, zoom=1.12, cx=0.60, cy=0.48,
                         zoom_to=1.45, cx_to=0.66, cy_to=0.55,
                         zoom_t0=round(V[19] - cutMap - 0.10, 3), zoom_t1=round(V[19] - cutMap + 0.40, 3),
                         ease="inout")),
    ("box", cutChina, dict(src=C + "S11_package_world_journey.mp4", tin=0.00, zoom=1.0, zoom_to=1.08,
                           ease="linear", overlays=[TRACKER])),
    ("plane", cutPlane, dict(src=C + "S11_package_world_journey.mp4", tin=2.40, zoom=1.30, zoom_to=1.40, cx=0.22,
                             cy=0.20, ease="linear", overlays=[TRACKER])),
    ("ship", cutShip, dict(src=C + "S11_package_world_journey.mp4", tin=3.45, zoom=1.28, zoom_to=1.36, cx=0.45,
                           cy=0.32, ease="linear", overlays=[TRACKER])),
    ("globe", cutGlobe, dict(src=C + "S11_package_world_journey.mp4", tin=4.62, zoom=1.22, zoom_to=1.42, cx=0.70,
                             cy=0.14, ease="out", zoom_t0=0.0, zoom_t1=round(tHit - cutGlobe + 0.05, 3),
                             freeze_at=round(tHit - cutGlobe + 0.05, 3), drain_at=round(V[22] - cutGlobe - 0.06, 3),
                             drain=0.65, overlays=[TRACKER])),
    # control room: ONE shot. The error sign is framed large (readable) for the whole line,
    # then the frame opens up to the team's shrug on "בואו לא נגזים."
    ("ctrl", cutCtrl, dict(src=C + "S14_control_room.mp4", tin=2.60,
                           keys=[(0.00, 1.62, 0.70, 0.30), (round(V[23] - cutCtrl - 0.35, 3), 1.62, 0.70, 0.30),
                                 (round(V[23] - cutCtrl + 0.15, 3), 1.12, 0.57, 0.44),
                                 (round(cutCEO - cutCtrl, 3), 1.18, 0.59, 0.42)])),
    ("ceo", cutCEO, dict(src=C + "S15_ceo_office.mp4", tin=2.00,
                         keys=[(0.0, 1.42, 0.395, 0.34), (1.0, 1.42, 0.38, 0.34), (2.0, 1.42, 0.358, 0.34),
                               (2.5, 1.44, 0.448, 0.34), (3.0, 1.47, 0.468, 0.34), (4.0, 1.52, 0.455, 0.34)],
                         overlays=[dict(kind="ceo_plate", line1="אנחנו מגיעים לכל מקום בארץ.",
                                        line2a="פשוט הגדרנו מחדש את המילה", line2b="כל.",
                                        t1=round(tCeo1, 3), t2=round(tCeo2, 3), y1=1150, y2=1262, cx=505)])),
    ("end", cutEnd, dict(kind="endslate_v9")),
]

SEGMENTS, _starts = [], {}
for k, (sid, t0, d) in enumerate(_PLAN):
    t1 = _PLAN[k + 1][1] if k + 1 < len(_PLAN) else TOTAL
    f0, f1 = round(t0 * FPS), round(t1 * FPS)
    seg = dict(id=sid, shot=k + 1, kind=d.pop("kind", "clip"), **d)
    dur = (f1 - f0) / FPS
    if seg["kind"] == "clip":
        seg["tout"] = round(seg["tin"] + dur, 4)
        if sid in GRADES:
            seg["grade"] = GRADES[sid]
    else:
        seg["dur"] = dur
    _starts[sid] = f0 / FPS
    SEGMENTS.append(seg)


def at(t):
    sid = max((s for s in _starts if _starts[s] <= t + 1e-6), key=lambda s: _starts[s])
    return sid, round(t - _starts[sid], 4)


VO = []
for i, (txt, hl, opt) in enumerate(LINES):
    opt = dict(opt)
    if opt.get("drop") or i not in V:
        opt["drop"] = True
        VO.append(("billboard", 0.0, txt, hl, opt))
    else:
        VO.append((*at(V[i]), txt, hl, opt))

# ------------------------------------------------------------------ score: one theme, developing
JB = 60 / 124 * 4
MUSIC = [
    (*at(0.0), "jingle_commercial", 0.0, at(V[4]), 0.0, 0.0, 0.008),                      # the promise / dead on "אשכול"
    (*at(V[6] - 0.05), "jingle_commercial", JB * 4, at(Eo[7]), -2.0, 0.25, 0.01),          # cover-up: "as if all is fine"
    (*at(cutRibbon - _score["fanfare_d_hit"]), "theme_fanfare_d", 0.0, at(cutPitch), -3.0, 0.0, 0.05),
    (*at(cutPitch), "jingle_commercial", JB * 6, at(V[9]), 0.0, 0.03, 0.008),             # the pitch / dead on "באיזה יום?"
    (*at(cutHero), "theme_anthem", 0.0, at(cutFlag), 0.0, 0.0, 0.06),                      # mock-heroic anthem
    (*at(cutMap), "jingle_commercial", JB * 8, at(V[19]), -3.0, 0.15, 0.008),             # corporate again / dead on "מבחינתנו"
    (*at(tHit - _score["epic_hit"]), "theme_epic", 0.0, at(V[22] - 0.05), 0.0, 0.0, 0.01),  # the journey, hit on "לישראל"
    (*at(cutCtrl), "tension_control_room", 0.0, at(tError), -6.0, 0.05, 0.01),           # crisis
    (*at(cutCEO), "jingle_commercial", JB * 2, at(cutEnd), -10.0, 0.35, 0.02, dict(lowpass=900)),   # lounge
    (*at(Eo[24] - _score["finale_hit"] - 0.03), "theme_finale", 0.0, at(V[25] - 0.02), -1.0, 0.0, 0.008),
    (*at(tTr + 0.05), "logo_pad", 0.0, None, -9.0, 0.05, 0.6),
]

CLIP7 = "@clip:" + C + "S07_pickup_point_boxes.mp4"
SFX = [
    (*at(cutOrder + 0.30), "click", -12, 0.0, None),
    (*at(cutOrder + 0.55), "order_confirm", -15, 0.0, 0.30),
    (*at(V[4]), "room_office", 0, 0.0, round(cutVIP - V[4], 3)),
    (*at(V[9]), "clock_ticks", -14, 0.0, round(cutHero - V[9], 3)),
    (*at(V[9]), "room_office", 0, 0.0, round(cutHero - V[9], 3)),
    (*at(cutHero), "applause", -19, 0.0, round(cutPick - cutHero, 3), dict(duck=True)),
    (*at(V[12] + word_at(12, 1) - 0.13), "cash_register", -16, 0.0, 0.7),
    (*at(cutPick), CLIP7, -12, 1.55, round(cutFlag - cutPick, 3), dict(duck=True, gate_db=-26)),
    (*at(cutPick), "room_rural", -4, 0.0, round(cutFlag - cutPick, 3)),
    (*at(cutFlag), "room_rural", -2, 0.0, round(cutMap - cutFlag, 3)),
    (*at(V[19]), "room_office", -2, 0.0, round(cutChina - V[19], 3)),
    (*at(cutPlane + 0.1), "plane_flyby", -22, 0.0, 2.2),
    (*at(cutShip + 0.15), "ship_horn", -22, 0.0, 1.6),
    (*at(V[22] - 0.30), "room_office", -6, 0.0, round(cutCtrl - V[22] + 0.30, 3)),
    (*at(cutCtrl), "alarm_beeps", -9, 0.0, 1.05, dict(duck=True)),
    (*at(cutCtrl + 0.15), "typing", -16, 0.0, round(V[23] - cutCtrl - 0.15, 3), dict(duck=True)),
    (*at(cutCtrl), "room_office", -2, 0.0, round(cutCEO - cutCtrl, 3)),
    (*at(tError), "computer_error", -6, 0.0, None),
    (*at(cutCEO), "room_office", -6, 0.0, round(cutEnd - cutCEO, 3)),
]

DUCK_EXTRA = []
DUCK_OVERRIDES = [(*at(cutChina), round(V[22] - cutChina, 3), 9.0), (*at(cutHero), round(cutFlag - cutHero, 3), 11.0)]

CAPTIONS = dict(
    font="Heebo Black", size=100, punch_size=100, big_size=146,
    outline=5, shadow=2, outline_color="&H00180C06&", shadow_color="&H8A000000&",
    margin_l=110, margin_r=150, margin_v=500, blur=0.6,
    punch_color="yellow", fade_in=80, stop_at_cuts=True,
    colors={"white": "&H00FFFFFF&", "yellow": "&H0028C4FF&", "red": "&H0028C4FF&", "orange": "&H0028C4FF&"},
)

_te = lambda x: round(x - cutEnd, 3)          # film time -> seconds from the start of the end sequence
ENDSLATE_V9 = dict(
    size1=204, size2=114, size3=70, size_ast=150, y1=905, y2=1080, y3=1307, logo_y=580, logo_size=450,
    t_logo=0.04,
    title_t=[_te(V[24] + word_at(24, k) - 0.06) for k in range(4)],
    t_sheen=_te(Eo[24] + 0.04), t_ast=_te(Eo[24] + 0.20), t_rule=_te(V[25] - 0.14),
    foot_t=[_te(V[25] + word_at(25, k) - 0.05) for k in range(3)],
    t_tr=_te(tTr), studio_logo_y=820, studio_logo_w=920, tag_size=74, tag_y=1070, tag_gap=100,
)

if __name__ == "__main__":
    for sid, t0, _d in _PLAN:
        print(f"{sid:>9} {t0:6.2f}")
    for i in sorted(V):
        print(f"VO {i:2d} {V[i]:6.2f}-{Eo[i]:6.2f} {LINES[i][0]}")
    print("hit", round(tHit, 2), "TOTAL", TOTAL)
