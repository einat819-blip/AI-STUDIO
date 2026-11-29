# -*- coding: utf-8 -*-
"""Edit decision list, V10 (final polish of V9): "משלוחים לכל חלקי הארץ*".

Same scenes, same order, same narration, no new scenes.

1. Story continuity: audio bridges. The sound of the next scene starts 0.2-0.35 s BEFORE the cut
   (J-cuts: jingle returning under the forced smile, anthem swelling into the hero, room tones
   leading each scene) and the previous scene's sound runs 0.2 s into the next (L-cuts).
2. Agent: the shock close-up is shorter and less extreme (a measured push, no mugging); "אה..." is said
   over the forced smile; the truth close-up is a restrained push.
3. VIP card: ONE continuous shot of the original footage, framed so the whole lettering is in shot and
   no black / blurred floor is needed (the frame ends above the small-print panel of the source).
4. Brand: the cube mark is the company's identity. New graphics use it (tracker, CEO title, wipe, end
   slate); the truck icon on the VIP plaque is replaced by an engraved cube. The truck marks inside the
   moving AI footage (signs, shirts, wall) were tested and NOT replaced: they change shape every frame.
5. Map: the marked zone (western Negev, Eshkol) gets a glowing ring and a label, tracked to the marker.
6. China -> control room: success music ends on the hit, "אבל מכאן לאשכול?" is said over a dead stop;
   a system-error tone starts on the frozen frame, 0.1 s before the cut to the control room.
7. CEO: official-release transition (navy cube panel sweeping off), TV-style lower third
   (title + sub title, ~2 s, removed before the punchline), then the two lines revealed separately.
8. End slate: company palette (navy / orange / white), slogan word by word, the company swoosh draws
   under it, asterisk, fine print on the narrator's words, longer hold.
9. Studio card: bigger wordmark, stronger light and contrast, the full sentence at 84 px, longer hold.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _v11_vo import LINES  # noqa: E402

FPS = 30
W, H = 1080, 1920
DRAFT_LABEL = ""
PY_CLIPS = True
FINAL_CRF = 13
FINAL_PRESET = "veryslow"
LOSSLESS_INTERMEDIATES = True
TP_CEILING = -2.5
TIGHT_VO = True
GRAPHICS_REV = 12
FINISH_VF = "eq=contrast=1.03:saturation=1.03,vignette=angle=0.45"
GRADE_JSON = "grade_v10.json"          # same shots, same sources: the V10 colour match is reused
# no LOGO: no corner logo

NARRATION_WAV = "source/audio/narration_v6.wav"
NARRATION_TRANSCRIPT = "edit/narration_v6_transcript.json"
NARRATION_WORDS = "edit/narration_v11_words.json"   # V8 words, two lines split (scripts/make_words_v11.py)

_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
_W = json.load(open(os.path.join(_ROOT, NARRATION_WORDS), encoding="utf-8"))["lines"]
D = [l[-1]["end"] - l[0]["start"] for l in _W]
_score = json.load(open(os.path.join(_ROOT, "assets", "music", "score_v8_map.json")))
_face = json.load(open(os.path.join(_ROOT, "edit", "ceo_face_track.json")))   # (src s, face cx, face cy)


def word_at(i, k):
    return _W[i][k]["start"] - _W[i][0]["start"]


V, Eo = {}, {}


def say(i, t):
    V[i], Eo[i] = round(t, 3), round(t + D[i], 3)
    return Eo[i]


# ------------------------------------------------------------------ timeline (film seconds)
# V11 line numbers (V8 recording; old 14 and 19 are split in two):
#  0 slogan  3 where  4 eshkol  5 ah  6 special route  7 premium  8 weekly  9 which day  10 no commitment
# 11 home  12 courage fee  14 "you do the delivery,"  15 "we charge for it."  18 but we are in Israel
# 19 geographically yes  20 "for us,"  21 "it is a bit more complicated."  22 China  23 oceans  24 "but from here to Eshkol?"
# 25 "let's not exaggerate"  26 slogan (end)  27 fine print
HOOK = 4.1                                     # the typographic opening (no narration, no logo)
say(0, HOOK + 0.05)                            # "משלוחים לכל חלקי הארץ!"
cutOrder = V[0] + word_at(0, 2) - 0.03         # she orders, mid-slogan
cutAgent = Eo[0] + 0.04
say(3, cutAgent + 0.05)                        # "איפה אתם גרים?"
say(4, Eo[3] + 0.30)                           # a beat, then "אשכול?!" (a measured push, music dead)
cutSmile = Eo[4] + 0.36                        # let the reaction land, then the forced smile
say(5, cutSmile + 0.08)                        # "אה..." (said over the smile)
say(6, Eo[5] + 0.26)                           # "אז אתם במסלול המיוחד שלנו."
cutVIP = V[6] + word_at(6, 3) + 0.02           # the card arrives on "המיוחד" (the caption page changes on the cut)  (solution 1)
say(7, Eo[6] + 0.16)                           # "מסלול פרימיום לתושבי הפריפריה."
cutRibbon = Eo[7] + 0.20                       # accent on the ribbon (same shot): fanfare + light
cutPitch = cutRibbon + 0.78                    # back to the SAME agent take             (solution 2)
say(8, cutPitch + 0.04)                        # "משלוח פעם בשבוע!"
say(9, Eo[8] + 0.12)                           # "באיזה יום?"
say(10, Eo[9] + 0.55)                          # silence, then "אנחנו לא אוהבים להתחייב."
cutHero = Eo[10] + 0.45                        # hold on the grimace, then the hero    (solution 3)
say(11, cutHero + 0.15)                        # "משלוח עד הבית,"
say(12, Eo[11] + 0.45)                         # a beat, then "בתוספת תשלום על האומץ של הנהג."
cutPick = Eo[12] + 0.62                        # the surcharge lands, then the pickup point (solution 4)
say(14, cutPick + 0.10)                        # "אתם עושים את המשלוח,"
say(15, Eo[14] + 0.55)                         # held pause, then "אנחנו גובים עליו."
cutFlag = Eo[15] + 0.70                        # the punch lands before we move on
say(18, cutFlag + 0.06)                        # "אבל אנחנו בישראל."   (the callback to the opening)
cutMap = Eo[18] + 0.10
say(19, cutMap + 0.06)                         # "מבחינה גיאוגרפית, כן."
say(20, Eo[19] + 0.18)                         # "מבחינתנו,"
say(21, Eo[20] + 0.50)                         # held pause, then "זה קצת יותר מורכב."
cutChina = Eo[21] + 0.45                       # the ringed Eshkol stays a moment longer
say(22, cutChina + 0.04)                       # "החבילה שלכם יצאה מסין,"
cutPlane = V[22] + word_at(22, 2)
say(23, Eo[22] + 0.05)                         # "חצתה אוקיינוסים והגיעה לישראל!"
cutShip = V[23] - 0.03
cutGlobe = V[23] + word_at(23, 2) - 0.03
tHit = Eo[23] - 0.03                           # the end of "לישראל!" = the success hit, the freeze
say(24, tHit + 0.30)                           # the hit rings out; dead stop; "אבל מכאן לאשכול?"
cutCtrl = V[24] - 0.06                         # cut to the control room on "אבל"
tErr0 = cutCtrl - 0.10                         # the system-error tone starts on the frozen frame
say(25, Eo[24] + 0.46)                         # "בואו לא נגזים."
tError = Eo[25] + 0.10
cutCEO = Eo[25] + 0.72
tTitleIn = cutCEO + 0.55
tTitleOut = tTitleIn + 2.05                    # the title is on screen ~2 s, gone before the punchline
tCeo1 = tTitleOut + 0.25                       # "אנחנו מגיעים לכל מקום בארץ."
tCeo2 = tCeo1 + 1.30                           # comic pause, then "פשוט הגדרנו מחדש את המילה כל."
cutEnd = tCeo2 + 1.30                          # a moment for the smug smile
say(26, cutEnd + 0.30)                         # slogan on the end sequence
say(27, Eo[26] + 0.50)                         # fine print (after the asterisk's pause)
tTr = Eo[27] + 0.85                            # reading time for the fine print, then the light streak
tLogo = tTr + 0.22
TOTAL = round(tTr + 3.30, 3)

# the opening card: kinetic typography, seconds from the start of the film
HOOK_V11 = dict(
    size_q=150, size_key=270, size_rest=112, size_whisper=84, size_punch=96,
    y_q=640, y_key=880, y_rest=1140, t_q=-0.07, t_key=0.48, t_rest=[0.98, 1.26],
    t_rule=2.0, y_rule=1340, y_whisper=1450, t_whisper=[2.10, 2.30, 2.50],
    y_punch=1570, t_punch=[2.95, 3.22], bg_gain=0.55,
)

C = "source/clips/"
GOLD_ACC = [dict(h=(8, 40), s_min=90, v_min=110)]
_GJ = os.path.join(_ROOT, "edit", GRADE_JSON)
GRADES = json.load(open(_GJ)) if os.path.exists(_GJ) else {}
TRACKER = dict(kind="tracker", t_in=round(cutChina + 0.25, 3), t_go=round(cutPlane, 3), t_arrive=round(tHit, 3))

# colour match: which shots define the look, and how far each shot is pulled toward it
COLOR_REFERENCE = ["billboard", "order", "agent", "smile", "pitch", "pickup", "flag", "map", "box", "plane",
                   "ship", "globe"]
COLOR_DEFAULT = (0.55, 0.50, 0.60, 0.45)           # (lightness, contrast, chroma, temperature)
COLOR_STRENGTH = {
    "vip": (0.40, 0.30, 0.45, 0.30),               # keep the black-and-gold identity
    "hero": (1.0, 0.80, 0.80, 0.60), "ctrl": (0.75, 0.70, 0.70, 0.50), "ceo": (1.0, 0.80, 0.80, 0.60),
}

# the CEO take (S15 is 6.04 s): the film uses it from source 0.0 s (the pointing gesture runs under the title); the camera follows the face
_CEO_TIN = 0.0


def _face_x(src_t):
    pts = [(t, x) for t, x, y in _face]
    for (ta, xa), (tb, xb) in zip(pts, pts[1:]):
        if ta <= src_t <= tb:
            return xa + (xb - xa) * (src_t - ta) / (tb - ta)
    return pts[-1][1] if src_t > pts[-1][0] else pts[0][1]


def _ceo_keys(dur):
    ks, t = [], 0.0
    while t < dur - 0.01:
        # average over +-0.25 s so the move is smooth, +0.01: the face sits just right of the window centre
        xs = [_face_x(_CEO_TIN + t + d) for d in (-0.25, 0.0, 0.25)]
        ks.append((round(t, 2), 1.42, round(sum(xs) / 3 + 0.01, 3), 0.34))
        t += 0.5
    ks.append((round(dur, 2), 1.45, ks[-1][2], 0.34))
    return ks


# the "solution counter": a chip per solution, each bigger and hotter than the last (the absurdity meter)
def _chip(n, t_in, scale, hot=False, hold=1.9):
    return dict(kind="sol_chip", text=f"פתרון {n}", t_in=round(t_in, 3), t_out=round(t_in + hold, 3), scale=scale,
                hot=hot, y=190, cx=540)


CHIPS = [_chip(1, cutVIP + 0.45, 1.00), _chip(2, cutPitch + 0.15, 1.12), _chip(3, cutHero + 0.25, 1.26),
         _chip(4, cutPick + 0.25, 1.42, hot=True, hold=2.1)]

_PLAN = [
    ("hook", 0.0, dict(kind="hook_v11")),
    ("billboard", HOOK, dict(src=C + "S01_courier_billboard.mp4", tin=0.25, zoom=1.0, zoom_to=1.05, ease="linear")),
    ("order", cutOrder, dict(src=C + "S02_curly_orders_laptop.mp4", tin=3.95, zoom=1.06, zoom_to=1.10,
                             ease="linear")),
    # shock: a measured push on "אשכול?!" (no crash zoom, no wide-open-mouth hold)
    ("agent", cutAgent, dict(src=C + "S03_agent_shock_eshkol.mp4", tin=1.61, zoom=1.0, cx=0.60, cy=0.50,
                             zoom_to=1.17, cx_to=0.56, cy_to=0.42,
                             zoom_t0=round(V[4] - cutAgent - 0.20, 3), zoom_t1=round(V[4] - cutAgent + 0.25, 3),
                             ease="inout")),
    ("smile", cutSmile, dict(src=C + "S05a_agent_thumbs_up.mp4", tin=0.00, zoom=1.0, zoom_to=1.05, ease="linear")),
    # solution 1. The VIP card: ONE continuous shot of the original footage (first 1.85 s of S04, slowed 2.5x).
    ("vip", cutVIP, dict(src="source/derived/S04_vip_card_slow2.5x_long.mp4", tin=0.0, ease="linear",
                         keys=[(0.0, 1.365, 0.505, 0.366), (round(cutRibbon - cutVIP, 3), 1.372, 0.505, 0.368),
                               (round(cutPitch - cutVIP, 3), 1.395, 0.505, 0.372)],
                         patches=[dict(kind="logo_swap", rect=(288, 808, 422, 878), mask="dark", v_max=150,
                                       size=60, no_ring=True, color=(72, 40, 12), blur=0.5)],
                         overlays=[dict(kind="shade", center=(70, 300), radii=(520, 500), strength=0.45, blur=22, core=2.4,
                                        t_fade0=round(cutVIP + 2.3, 3), t_fade1=round(cutVIP + 3.1, 3)),
                                   dict(kind="shade", center=(70, 200), radii=(480, 300), strength=0.45, blur=22, core=3.0,
                                        t_in0=round(cutVIP + 1.2, 3), t_in1=round(cutVIP + 1.9, 3)),
                                   dict(kind="sheen", t0=round(cutRibbon - 0.10, 3), t1=round(cutRibbon + 0.85, 3),
                                        gain=0.20, width=60, y0=880, y1=1300), CHIPS[0]])),
    # solution 2. One continuous take: wide for the pitch, then a restrained push-in that lands on the grimace
    ("pitch", cutPitch, dict(src=C + "S05a_agent_thumbs_up.mp4", tin=round(4.14 - (V[10] - cutPitch), 3),   # the grimace stays on "לא אוהבים להתחייב"
                             keys=[(0.0, 1.0, 0.50, 0.50), (round(V[10] - cutPitch - 0.55, 3), 1.03, 0.50, 0.49),
                                   (round(V[10] - cutPitch + 0.05, 3), 1.32, 0.49, 0.36),
                                   (round(cutHero - cutPitch, 3), 1.37, 0.49, 0.35)],
                             overlays=[CHIPS[1]])),
    # solution 3. The hero: the push is steeper than the one before
    ("hero", cutHero, dict(src=C + "S06_hero_courier_departure.mp4", tin=0.40,
                           keys=[(0.0, 1.26, 0.58, 0.392), (round(cutPick - cutHero, 3), 1.46, 0.56, 0.36)],
                           patches=[dict(kind="reveal", rect=(20, 1090, 692, 1166), t=round(V[12] - cutHero, 3),
                                         wipe=0.35)],
                           lift=dict(rect=(0, 985, 704, 1185), accents=GOLD_ACC, keep_n=1, width=900, cx=500,
                                     y=1190),
                           overlays=[CHIPS[2]])),
    # solution 4. The pickup point: the biggest push of the four, and the chip turns orange
    ("pickup", cutPick, dict(src=C + "S07_pickup_point_boxes.mp4", tin=1.55, zoom=1.0, zoom_to=1.14,
                             ease="linear", overlays=[CHIPS[3]])),
    ("flag", cutFlag, dict(src=C + "S09_curly_israel_flag.mp4", tin=1.85, zoom=1.0, zoom_to=1.04, ease="linear")),
    # the map: the marked zone (western Negev, Eshkol) is emphasised, tracked to the marker in the footage
    ("map", cutMap, dict(src=C + "S10_agent_distribution_map.mp4", tin=0.53, zoom=1.12, cx=0.60, cy=0.48,
                         zoom_to=1.45, cx_to=0.66, cy_to=0.55,
                         zoom_t0=round(V[20] - cutMap - 0.10, 3), zoom_t1=round(V[20] - cutMap + 0.40, 3),
                         ease="inout",
                         overlays=[dict(kind="eshkol_marker", track="red_marker", roi=(420, 650, 545, 790),
                                        t_on=round(V[20] - 0.12, 3), label="אשכול", label_off=(34, -96),
                                        radius_src=40)])),
    ("box", cutChina, dict(src=C + "S11_package_world_journey.mp4", tin=0.00, zoom=1.0, zoom_to=1.08,
                           ease="linear", overlays=[TRACKER])),
    ("plane", cutPlane, dict(src=C + "S11_package_world_journey.mp4", tin=2.40, zoom=1.30, zoom_to=1.40, cx=0.22,
                             cy=0.20, ease="linear", overlays=[TRACKER])),
    ("ship", cutShip, dict(src=C + "S11_package_world_journey.mp4", tin=3.45, zoom=1.28, zoom_to=1.36, cx=0.45,
                           cy=0.32, ease="linear", overlays=[TRACKER])),
    ("globe", cutGlobe, dict(src=C + "S11_package_world_journey.mp4", tin=4.62, zoom=1.22, zoom_to=1.42, cx=0.70,
                             cy=0.14, ease="out", zoom_t0=0.0, zoom_t1=round(tHit - cutGlobe + 0.05, 3),
                             freeze_at=round(tHit - cutGlobe + 0.05, 3), drain_at=round(V[24] - cutGlobe - 0.06, 3),
                             drain=0.65, overlays=[TRACKER])),
    # control room: ONE shot, the error sign large and readable for the whole line, then the shrug
    ("ctrl", cutCtrl, dict(src=C + "S14_control_room.mp4", tin=2.60,
                           keys=[(0.00, 1.62, 0.70, 0.30), (round(V[25] - cutCtrl - 0.35, 3), 1.62, 0.70, 0.30),
                                 (round(V[25] - cutCtrl + 0.15, 3), 1.12, 0.57, 0.44),
                                 (round(cutCEO - cutCtrl, 3), 1.18, 0.59, 0.42)])),
    # the CEO: an official statement from management. Wipe, "management statement" tag, a big clear title with
    # its sub title (about 2 s, gone before the punch), then the two lines separately, then the smug smile
    ("ceo", cutCEO, dict(src=C + "S15_ceo_office.mp4", tin=_CEO_TIN, keys=_ceo_keys(cutEnd - cutCEO),
                         overlays=[dict(kind="official_wipe", t0=round(cutCEO, 3), hold=0.12, dur=0.40),
                                   dict(kind="ceo_title", title="מנכ״ל חברת המשלוחים", sub="מומחה בהבטחות לכל הארץ",
                                        tag="הצהרת הנהלה", size_title=76, size_sub=50, plate_w=1000, plate_h=262,
                                        logo=118, line_gap=118,
                                        t_in=round(tTitleIn, 3), t_out=round(tTitleOut, 3), y=1235, cx=540),
                                   dict(kind="ceo_plate", line1="אנחנו מגיעים לכל מקום בארץ.",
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
    # the opening card: a soft pad underneath (no dead air), the jingle comes in 0.22 s BEFORE the cut to the commercial
    (*at(0.0), "logo_pad", 0.0, at(HOOK - 0.04), -19.0, 1.0, 0.18),
    (*at(HOOK - 0.22), "jingle_commercial", 0.0, at(V[4]), 0.0, 0.10, 0.008),                 # the promise / dead on "אשכול"
    (*at(cutSmile - 0.22), "jingle_commercial", JB * 4, at(Eo[7]), -5.0, 0.20, 0.01),         # J-cut: "as if all is fine" returns under the cut
    (*at(cutRibbon - _score["fanfare_d_hit"]), "theme_fanfare_d", 0.0, at(cutPitch), -3.0, 0.0, 0.10),
    (*at(cutPitch - 0.20), "jingle_commercial", JB * 6, at(V[9]), -2.0, 0.15, 0.008),         # J-cut / dead on "באיזה יום?"
    (*at(cutHero - 0.35), "theme_anthem", 0.0, at(cutFlag), 0.0, 0.28, 0.06),                  # J-cut: the anthem swells into the hero
    (*at(cutMap - 0.15), "jingle_commercial", JB * 8, at(V[20]), -3.0, 0.12, 0.008),          # corporate again / dead on "מבחינתנו"
    (*at(tHit - _score["epic_hit"]), "theme_epic", 0.0, at(tErr0 + 0.01), 0.0, 0.0, 0.02),    # the journey, the hit on "לישראל"
    (*at(cutCtrl), "tension_control_room", 0.0, at(tError), -6.0, 0.05, 0.01),               # crisis
    (*at(cutCEO - 0.30), "jingle_commercial", JB * 2, at(cutEnd), -6.0, 0.30, 0.02, dict(lowpass=900)),  # J-cut: office muzak
    (*at(Eo[26] - _score["finale_hit"] - 0.03), "theme_finale", 0.0, at(V[27] - 0.02), -2.0, 0.0, 0.008),
    (*at(tTr + 0.05), "logo_pad", 0.0, None, -5.0, 0.05, 0.8),
]

CLIP7 = "@clip:" + C + "S07_pickup_point_boxes.mp4"
_H = HOOK_V11
SFX = [
    # opening card
    (*at(0.03), "click", -7, 0.0, None),
    (*at(_H["t_key"]), "hook_thud", -2, 0.0, None),
    (*at(_H["t_rest"][0]), "click", -14, 0.0, None),
    (*at(_H["t_rest"][1]), "click", -14, 0.0, None),
    (*at(_H["t_whisper"][0]), "typing", -17, 0.0, 0.8, dict(fout=0.15)),
    (*at(_H["t_punch"][0]), "hook_thud", -13, 0.0, None),
    # the commercial and its collapse
    (*at(cutOrder + 0.30), "click", -12, 0.0, None),
    (*at(cutOrder + 0.55), "order_confirm", -15, 0.0, 0.30),
    (*at(V[4]), "room_office", 0, 0.0, round(cutVIP - V[4], 3), dict(fout=0.15)),
    # the solution counter: a ding per chip, higher each time, the last one with weight
    (*at(CHIPS[0]["t_in"]), "ding_1", -14, 0.0, None),
    (*at(CHIPS[1]["t_in"]), "ding_2", -13, 0.0, None),
    (*at(CHIPS[2]["t_in"]), "ding_3", -12, 0.0, None),
    (*at(CHIPS[3]["t_in"]), "ding_4", -10, 0.0, None),
    (*at(V[9]), "clock_ticks", -14, 0.0, round(cutHero - V[9], 3)),
    (*at(V[9]), "room_office", 0, 0.0, round(cutHero - V[9], 3)),
    (*at(cutHero - 0.20), "applause", -19, 0.0, round(cutPick - cutHero + 0.10, 3), dict(duck=True, fin=0.25, fout=0.15)),   # ends with the scene: line 14 starts clean
    (*at(V[12] + word_at(12, 1) - 0.13), "cash_register", -19, 0.0, 0.7),
    (*at(cutPick), CLIP7, -15, 1.55, round(cutFlag - cutPick, 3), dict(duck=True, gate_db=-26)),
    (*at(cutPick - 0.25), "room_rural", -6, 0.0, round(cutFlag - cutPick + 0.25, 3), dict(fin=0.25)),
    (*at(cutFlag - 0.20), "room_rural", -2, 0.0, round(cutMap - cutFlag + 0.20, 3), dict(fin=0.20)),
    (*at(V[20]), "room_office", -2, 0.0, round(cutChina - V[20], 3)),
    (*at(cutPlane + 0.1), "plane_flyby", -22, 0.0, 2.2),
    (*at(cutShip + 0.15), "ship_horn", -22, 0.0, 1.6),
    (*at(tErr0), "computer_error", -6.5, 0.0, 0.6, dict(duck=True, fout=0.3)),               # the error, on the frozen frame
    (*at(V[24] - 0.30), "room_office", -6, 0.0, round(cutCtrl - V[24] + 0.30, 3)),
    (*at(cutCtrl), "alarm_beeps", -10.5, 0.0, 1.05, dict(duck=True)),
    (*at(cutCtrl + 0.15), "typing", -16, 0.0, round(V[25] - cutCtrl - 0.15, 3), dict(duck=True)),
    (*at(cutCtrl - 0.15), "room_office", -2, 0.0, round(cutCEO - cutCtrl + 0.15, 3), dict(fin=0.15)),
    (*at(tError), "computer_error", -11, 0.0, None),
    (*at(cutCEO - 0.12), "sting_official", -7, 0.0, None),                                   # the official-release sting
    (*at(cutCEO), "room_office", -4, 0.0, round(cutEnd - cutCEO, 3)),
]

DUCK_EXTRA = []
DUCK_OVERRIDES = [(*at(cutChina), round(V[24] - cutChina, 3), 9.0), (*at(cutHero), round(cutFlag - cutHero, 3), 11.0)]

CAPTIONS = dict(
    font="Heebo Black", size=100, punch_size=100, big_size=146,
    outline=5, shadow=2, outline_color="&H00180C06&", shadow_color="&H8A000000&",
    margin_l=110, margin_r=150, margin_v=500, blur=0.6,
    punch_color="yellow", fade_in=80, stop_at_cuts=True,
    lead=0.0,                                  # V11: a caption word never appears before the narrator says it
    colors={"white": "&H00FFFFFF&", "yellow": "&H0028C4FF&", "red": "&H0028C4FF&", "orange": "&H0028C4FF&"},
)

_te = lambda x: round(x - cutEnd, 3)          # film time -> seconds from the start of the end sequence
ENDSLATE_V9 = dict(
    size1=204, size2=114, size3=70, size_ast=150, y1=905, y2=1080, y3=1307, logo_y=580, logo_size=450,
    t_logo=0.04,
    title_t=[_te(V[26] + word_at(26, k) - 0.06) for k in range(4)],
    slogan_grad=((255, 196, 108), (255, 116, 18)),          # company orange
    rule_rgb=(255, 150, 60), underline=True, t_under=_te(Eo[26] - 0.45),
    t_sheen=_te(Eo[26] + 0.04), t_ast=_te(Eo[26] + 0.20), t_rule=_te(V[27] - 0.14),
    foot_t=[_te(V[27] + word_at(27, k) - 0.05) for k in range(3)],
    t_tr=_te(tTr), studio_logo_y=820, studio_logo_w=900, tag_size=74, tag_y=1085, tag_gap=100,
)

if __name__ == "__main__":
    for sid, t0, _d in _PLAN:
        print(f"{sid:>9} {t0:6.2f}")
    for i in sorted(V):
        print(f"VO {i:2d} {V[i]:6.2f}-{Eo[i]:6.2f} {LINES[i][0]}")
    print("hit", round(tHit, 2), "TOTAL", TOTAL)
